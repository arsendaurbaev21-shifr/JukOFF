"""Inspect and back up the actual JukOFF SQLite database without exposing credentials."""
import argparse,json,os,sqlite3,sys
from contextlib import closing
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parent.parent
DEFAULT_DB=ROOT/'data/jukoff.sqlite3'

def connect_readonly(path=DEFAULT_DB):
    path=Path(path).resolve()
    if not path.is_file():raise FileNotFoundError('SQLite database is missing: '+str(path))
    db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    db.execute('PRAGMA query_only=ON');db.execute('PRAGMA foreign_keys=ON')
    return db

def overview(db):
    names=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    return {'version':db.execute('PRAGMA user_version').fetchone()[0],
        'integrity':db.execute('PRAGMA integrity_check').fetchone()[0],
        'foreign_key_errors':len(db.execute('PRAGMA foreign_key_check').fetchall()),
        'tables':{name:db.execute('SELECT count(*) FROM "'+name.replace('"','""')+'"').fetchone()[0] for name in names}}

def backup(path=DEFAULT_DB,destination=None):
    destination=Path(destination) if destination else Path(os.environ['LOCALAPPDATA'])/'JukOFF/backups'/('database-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
    if destination.exists():raise FileExistsError('Backup already exists; nothing overwritten')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with closing(connect_readonly(path)) as source:
        target=sqlite3.connect(destination)
        try:source.backup(target)
        finally:target.close()
    return destination

def export_schema(db,directory):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    statements=[r[0] for r in db.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 ELSE 2 END,name")]
    version=db.execute('PRAGMA user_version').fetchone()[0]
    schema='-- JukOFF SQLite schema. Contains no user records, passwords or booking codes.\nPRAGMA foreign_keys=ON;\nBEGIN TRANSACTION;\n\n'+';\n\n'.join(statements)+f';\n\nPRAGMA user_version={version};\nCOMMIT;\n'
    (directory/'schema.sql').write_text(schema,encoding='utf-8')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=('check','backup','init','schema'))
    parser.add_argument('--db',type=Path,default=DEFAULT_DB);parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.command=='init':
        sys.path.insert(0,str(ROOT));from jukoff.store import Store
        store=Store(args.db);store.db.close()
    if args.command=='backup':print(backup(args.db,args.output));return
    db=connect_readonly(args.db)
    try:
        if args.command=='schema':export_schema(db,args.output or ROOT/'database')
        else:print(json.dumps(overview(db),ensure_ascii=False,indent=2))
    finally:db.close()

if __name__=='__main__':main()
