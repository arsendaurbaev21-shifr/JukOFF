"""Create a NEW, read-only local SQL Server inspection copy. Never overwrites a database.

The application continues using SQLite. Data travels through parameter bindings;
password hashes, booking codes and account records are never written to SQL files/logs.
"""
import argparse,json,re,sqlite3,sys
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import QCoreApplication
from PySide6.QtSql import QSqlDatabase,QSqlQuery
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from database.manage import connect_readonly

TABLES=('users','locations','locker_slots','bookings','login_attempts','booking_extensions','booking_notifications')

def connection(database,name):
    db=QSqlDatabase.addDatabase('QODBC',name)
    db.setDatabaseName('DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE='+database+';Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;')
    if not db.open():raise RuntimeError('Local SQL Server connection failed: '+db.lastError().text())
    return db

def execute(db,sql):
    query=QSqlQuery(db)
    if not query.exec(sql):raise RuntimeError(query.lastError().text())
    return query

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--database',default='JukOFF');args=parser.parse_args()
    if not re.fullmatch(r'JukOFF[A-Za-z0-9_]*',args.database):raise ValueError('Use a JukOFF-prefixed database name')
    app=QCoreApplication([])
    # A consistent in-memory snapshot; the source is read-only and unchanged.
    source=connect_readonly();snapshot=sqlite3.connect(':memory:');source.backup(snapshot);source.close()
    master=connection('master','jukoff-copy-master')
    check=execute(master,"SELECT DB_ID(N'"+args.database+"')");check.next()
    if not check.isNull(0):raise RuntimeError('Database already exists. Nothing overwritten; choose a new --database name.')
    check.finish();execute(master,'CREATE DATABASE ['+args.database+']').finish()
    db=connection(args.database,'jukoff-copy-target');counts={}
    if not db.transaction():raise RuntimeError('Cannot begin SQL Server transaction')
    try:
        schema=(ROOT/'database/sqlserver_schema.sql').read_text(encoding='utf-8')
        for statement in schema.split(';'):
            if statement.strip():execute(db,statement).finish()
        for table in TABLES:
            columns=[r[1] for r in snapshot.execute('PRAGMA table_info('+table+')')]
            quoted=','.join('['+c+']' for c in columns)
            rows=snapshot.execute('SELECT * FROM '+table+' ORDER BY '+','.join(columns)).fetchall()
            query=QSqlQuery(db)
            if not query.prepare('INSERT INTO dbo.['+table+'] ('+quoted+') VALUES ('+','.join('?' for _ in columns)+')'):
                raise RuntimeError('Cannot prepare '+table+' import')
            for row in rows:
                for i,value in enumerate(row):query.bindValue(i,value)
                if not query.exec():raise RuntimeError('Import failed for '+table+'; private values omitted')
            query.finish()
            query=execute(db,'SELECT '+quoted+' FROM dbo.['+table+'] ORDER BY '+quoted)
            copied=[]
            while query.next():copied.append(tuple(None if query.isNull(i) else query.value(i) for i in range(len(columns))))
            if copied!=rows:raise RuntimeError('Value comparison failed for '+table+'; private values omitted')
            query.finish();counts[table]=len(rows)
        stamp=datetime.now().isoformat(timespec='seconds')
        execute(db,"EXEC sys.sp_addextendedproperty @name=N'JukOFFSource', @value=N'Read-only SQLite snapshot "+stamp+". The desktop app still uses data/jukoff.sqlite3; this copy does not auto-sync.'").finish()
        if not db.commit():raise RuntimeError('SQL Server commit failed')
    except Exception:
        db.rollback();db.close();raise
    db.close();snapshot.close()
    execute(master,'ALTER DATABASE ['+args.database+'] SET READ_ONLY WITH NO_WAIT').finish()
    q=execute(master,"SELECT CAST(SERVERPROPERTY('ServerName') AS nvarchar(128)),is_read_only FROM sys.databases WHERE name=N'"+args.database+"'");q.next()
    result={'server':q.value(0),'database':args.database,'read_only':bool(q.value(1)),'copied_and_compared':counts,'source':'data/jukoff.sqlite3','automatic_sync':False}
    q.finish();master.close()
    (ROOT/'.qa/sqlserver-copy-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
