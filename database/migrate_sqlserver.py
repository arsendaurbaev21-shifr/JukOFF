"""One-time, verified local cutover. Source SQLite and SQL backups are retained.

Never overwrites conflicting SQL rows, never drops a user's database. Config is
published atomically only after all seven tables compare exactly and SQL commits.
"""
import argparse
import json
import os
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jukoff.sqlserver import connect, SqlServerStore
from database.manage import backup

TABLES = ('users','locations','locker_slots','bookings','login_attempts',
          'booking_extensions','booking_notifications')
DEFAULT_CONFIG = {'backend':'sqlserver','server':'localhost','database':'JukOFF',
                  'driver':'ODBC Driver 18 for SQL Server'}


def run(db, sql, params=()):
    cursor = db.cursor()
    try:
        cursor.execute(sql, tuple(params))
        while cursor.description is None:
            if not cursor.nextset():
                return []
        return [tuple(row) for row in cursor.fetchall()]
    finally:
        cursor.close()


def snapshot_rows(source, table):
    columns = [row[1] for row in source.execute('PRAGMA table_info('+table+')')]
    return columns, [tuple(row) for row in source.execute('SELECT * FROM '+table)]


def compare(source, target):
    counts = {}
    for table in TABLES:
        columns, rows = snapshot_rows(source, table)
        sql_rows = run(target,'SELECT '+','.join('['+c+']' for c in columns)+' FROM dbo.['+table+']')
        if set(rows) != set(sql_rows) or len(rows) != len(sql_rows):
            raise RuntimeError('Data comparison failed: '+table+' (private values omitted)')
        counts[table] = len(rows)
    return counts


def import_rows(source, target):
    """Empty target or an exact older snapshot; conflicting/extra data is preserved by abort."""
    for table in TABLES:
        columns, rows = snapshot_rows(source, table)
        quoted = ','.join('['+c+']' for c in columns)
        existing = set(run(target,'SELECT '+quoted+' FROM dbo.['+table+']'))
        if not existing.issubset(set(rows)):
            raise RuntimeError('SQL data differs in '+table+'; no records overwritten. Reconcile before cutover.')
        for row in rows:
            if row not in existing:
                run(target,'INSERT INTO dbo.['+table+'] ('+quoted+') VALUES ('+','.join('?' for _ in columns)+')',row)


def create_schema(db):
    sql = (ROOT/'database/sqlserver_schema.sql').read_text(encoding='utf-8')
    run(db,sql)


def upgrade(db):
    version = run(db,"SELECT value FROM sys.extended_properties WHERE class=0 AND name='JukOFFSchemaVersion'")
    if version:
        if str(version[0][0]) != '1':
            raise RuntimeError('Unknown schema version')
        return
    for table in ('users','booking_extensions'):
        start = run(db,'SELECT COALESCE(MAX(id),0)+1 FROM dbo.'+table)[0][0]
        run(db,f'CREATE SEQUENCE dbo.{table}_ids AS int START WITH {start} INCREMENT BY 1')
        run(db,f'ALTER TABLE dbo.{table} ADD CONSTRAINT DF_{table}_id DEFAULT (NEXT VALUE FOR dbo.{table}_ids) FOR id')
    for sql in re.split(r'^GO\s*$', (ROOT/'database/sqlserver_live.sql').read_text(encoding='utf-8'), flags=re.M):
        if sql.strip():
            run(db,sql)
    run(db,"EXEC sys.sp_addextendedproperty @name=N'JukOFFSchemaVersion',@value=N'1'")
    description = 'Primary JukOFF application database. Users and bookings are written here directly; SQLite is retired.'
    if run(db,"SELECT 1 FROM sys.extended_properties WHERE class=0 AND name='JukOFFSource'"):
        run(db,"EXEC sys.sp_updateextendedproperty @name=N'JukOFFSource',@value=?",(description,))
    else:
        run(db,"EXEC sys.sp_addextendedproperty @name=N'JukOFFSource',@value=?",(description,))


def sql_backup(master, name):
    if not re.fullmatch(r'JukOFF[A-Za-z0-9_]*',name):
        raise ValueError('Expected JukOFF database')
    folder = run(master,"SELECT CAST(SERVERPROPERTY('InstanceDefaultBackupPath') AS nvarchar(4000))")[0][0]
    path = str(Path(folder)/(name+'-before-primary-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.bak'))
    run(master,'BACKUP DATABASE ['+name+'] TO DISK=? WITH COPY_ONLY,CHECKSUM',(path,))
    run(master,'RESTORE VERIFYONLY FROM DISK=? WITH CHECKSUM',(path,))
    return path


def migrate(data_dir):
    data_dir = Path(data_dir)
    config_path = data_dir/'database.json'
    if config_path.exists() and json.loads(config_path.read_text(encoding='utf-8')).get('backend')=='sqlserver':
        store = SqlServerStore(json.loads(config_path.read_text(encoding='utf-8')))
        store.db.close()
        return {'status':'already_primary','database':'JukOFF'}
    source_path = data_dir/'jukoff.sqlite3'
    saved = backup(source_path)
    source = sqlite3.connect(saved)
    # Hold the old file exclusively until config is published. Callers must close
    # running old app processes first; a locked file aborts before SQL changes.
    guard = sqlite3.connect(source_path,timeout=3)
    guard.execute('BEGIN EXCLUSIVE')
    if any(set(snapshot_rows(source,t)[1])!=set(snapshot_rows(guard,t)[1]) for t in TABLES):
        guard.close();source.close()
        raise RuntimeError('SQLite changed during backup; retry with app closed')
    master = connect(DEFAULT_CONFIG|{'database':'master'})
    sql_saved = None
    db = None
    try:
        exists = run(master,"SELECT is_read_only FROM sys.databases WHERE name='JukOFF'")
        if exists:
            sql_saved = sql_backup(master,'JukOFF')
            if exists[0][0]:
                run(master,'ALTER DATABASE [JukOFF] SET READ_WRITE WITH NO_WAIT')
        else:
            run(master,'CREATE DATABASE [JukOFF]')
        db = connect(DEFAULT_CONFIG)
        run(db,'BEGIN TRANSACTION')
        try:
            if not exists:
                create_schema(db)
            import_rows(source,db)
            counts = compare(source,db)
            upgrade(db)
            if run(db,'DBCC CHECKCONSTRAINTS WITH ALL_CONSTRAINTS'):
                raise RuntimeError('SQL Server constraint check failed')
            run(db,'COMMIT TRANSACTION')
        except Exception:
            run(db,'IF @@TRANCOUNT>0 ROLLBACK TRANSACTION')
            raise
        compare(source,db)
        check = SqlServerStore(DEFAULT_CONFIG)
        check.locations()
        check.db.close()
        pending = config_path.with_suffix('.json.tmp')
        pending.write_text(json.dumps(DEFAULT_CONFIG,indent=2),encoding='utf-8')
        pending.replace(config_path)
        Path(str(source_path)+'.migrated').write_text('Primary database: localhost / JukOFF. Original SQLite retained as backup.\n',encoding='utf-8')
        report = {'status':'primary','database':'JukOFF','compared':counts,
                  'sqlite_backup':str(saved),'sqlserver_backup':sql_saved,
                  'migrated_at':datetime.now().isoformat(timespec='seconds')}
        (ROOT/'.qa/sqlserver-primary-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        return report
    finally:
        if db is not None:
            db.close()
        master.close();guard.rollback();guard.close();source.close()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--data-dir',type=Path,default=ROOT/'data');args=parser.parse_args()
    print(json.dumps(migrate(args.data_dir),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
