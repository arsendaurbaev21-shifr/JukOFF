"""SQL Server persistence for the shared domain, using Windows integrated auth.

Queries return detached rows, so repeated inventory reads leave no open cursors.
Writes are atomic and serialize before reading availability, including across
application processes. SQL constraints/triggers also protect direct SQL writes.
"""
import re
import sqlite3
from collections.abc import Sequence
import pyodbc
from .store import Store

CONNECTION_ERROR = ('SQL Server-ге қосылу мүмкін болмады. SQL Server (MSSQLSERVER) '
                    'қызметін тексеріп, қосымшаны қайта ашыңыз. Деректер SQLite-ке көшірілмейді.')


class DatabaseError(ValueError):
    pass


class IntegrityError(sqlite3.IntegrityError, ValueError):
    """A common integrity error understood by the existing account and UI code."""


class Row(Sequence):
    def __init__(self, names, values):
        self.names, self.values = tuple(names), tuple(values)
        self.lookup = {name.lower(): i for i, name in enumerate(names)}

    def __getitem__(self, key):
        return self.values[self.lookup[key.lower()]] if isinstance(key, str) else self.values[key]

    def __len__(self):
        return len(self.values)

    def keys(self):
        return self.names


class Result:
    def __init__(self, names=(), rows=(), rowcount=-1, lastrowid=None):
        self.rows = [Row(names, row) for row in rows]
        self.position = 0
        self.rowcount, self.lastrowid = rowcount, lastrowid

    def fetchone(self):
        if self.position >= len(self.rows):
            return None
        row = self.rows[self.position]
        self.position += 1
        return row

    def fetchall(self):
        rows = self.rows[self.position:]
        self.position = len(self.rows)
        return rows

    def __iter__(self):
        return iter(self.fetchall())


def connect(config):
    # Connection values are config, never interpolated user input. Brace escaping
    # prevents semicolons in configuration from becoming extra ODBC attributes.
    def value(key, default):
        return '{' + str(config.get(key, default)).replace('}', '}}') + '}'
    server = config.get('server', 'localhost')
    if server.lower() not in ('localhost', '.', '(local)', 'arsen'):
        raise DatabaseError('Бұл баптау тек осы компьютердегі SQL Server үшін арналған.')
    connection_string = (
        'DRIVER=' + value('driver', 'ODBC Driver 18 for SQL Server') + ';'
        'SERVER=' + value('server', 'localhost') + ';'
        'DATABASE=' + value('database', 'JukOFF') + ';'
        'Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;APP=JukOFF;')
    try:
        db = pyodbc.connect(connection_string, autocommit=True, timeout=5)
        db.timeout = 15
        db.execute('SET XACT_ABORT ON; SET NOCOUNT ON; SET LOCK_TIMEOUT 10000;').close()
        return db
    except pyodbc.Error:
        raise DatabaseError(CONNECTION_ERROR) from None


class Connection:
    def __init__(self, config):
        self.raw = connect(config)
        self.in_transaction = False

    def begin(self):
        if self.in_transaction:
            raise DatabaseError('Транзакция әлі аяқталмады.')
        try:
            self.raw.execute('BEGIN TRANSACTION').close()
            self.in_transaction = True
            cursor = self.raw.execute("""DECLARE @result int;
                EXEC @result=sys.sp_getapplock @Resource=N'JukOFF.write',
                  @LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=10000;
                SELECT @result;""")
            result = cursor.fetchone()[0]
            cursor.close()
            if result < 0:
                raise DatabaseError('База бос емес. Бірнеше секундтан кейін қайталаңыз.')
        except (pyodbc.Error, DatabaseError):
            self.rollback()
            raise DatabaseError('База бос емес немесе байланыс үзілді. Қайта көріңіз.') from None

    def execute(self, sql, params=()):
        if sql.strip().upper() == 'BEGIN IMMEDIATE':
            self.begin()
            return Result()
        write = bool(re.match(r'\s*(INSERT|UPDATE|DELETE)\b', sql, re.I))
        inserted_user = bool(re.match(r'\s*INSERT\s+INTO\s+users\s*\(', sql, re.I))
        if write and not self.in_transaction:
            self.begin()
        if inserted_user:
            sql = re.sub(r'\)\s*VALUES', ') OUTPUT INSERTED.id VALUES', sql, count=1, flags=re.I)
        elif write:
            sql = sql.rstrip().rstrip(';') + '; SELECT @@ROWCOUNT AS affected;'
        cursor = self.raw.cursor()
        try:
            cursor.execute(sql, tuple(params))
            while cursor.description is None:
                if not cursor.nextset():
                    return Result()
            names = [c[0] for c in cursor.description]
            rows = cursor.fetchall()
            if inserted_user:
                return Result(rowcount=len(rows), lastrowid=rows[0][0])
            if write:
                return Result(rowcount=rows[0][0])
            return Result(names, rows)
        except pyodbc.Error as error:
            # Never expose SQL/parameter values (including duplicate contact data).
            text = str(error)
            if error.args[0].startswith('23') or any(f'({code})' in text for code in (50001, 50002, 50003)):
                raise IntegrityError('Деректер шарты бұзылды немесе ұяшық бос емес.') from None
            raise DatabaseError('SQL Server сұранысы орындалмады. Байланысты тексеріп, қайталаңыз.') from None
        finally:
            cursor.close()

    def commit(self):
        if self.in_transaction:
            try:
                self.raw.execute('COMMIT TRANSACTION').close()
            except pyodbc.Error:
                self.rollback()
                raise DatabaseError('Сақтау расталмады. Деректерді қайта ашып тексеріңіз.') from None
            finally:
                self.in_transaction = False

    def rollback(self):
        if self.in_transaction:
            try:
                self.raw.execute('IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION').close()
            except pyodbc.Error:
                pass
            self.in_transaction = False

    def close(self):
        self.rollback()
        self.raw.close()

    def __enter__(self):
        self.begin()
        return self

    def __exit__(self, kind, value, traceback):
        if kind is None:
            self.commit()
        else:
            self.rollback()


class SqlServerStore(Store):
    backend = 'sqlserver'

    def __init__(self, config):
        self.db = Connection(config)
        self._user_id = None
        try:
            row = self.db.execute("SELECT CAST(value AS nvarchar(100)) FROM sys.extended_properties WHERE class=0 AND name='JukOFFSchemaVersion'").fetchone()
            if row is None or row[0] != '1':
                raise DatabaseError('SQL Server базасы дайын емес. Миграцияны аяқтау керек.')
            if self.db.execute("SELECT DATABASEPROPERTYEX(DB_NAME(),'Updateability')").fetchone()[0] != 'READ_WRITE':
                raise DatabaseError('SQL Server базасы тек оқуға ашылған.')
        except Exception:
            self.db.close()
            raise
