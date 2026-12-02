"""Operator-only encrypted backup and disposable restoration drill. No credentials in arguments."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from cryptography.fernet import Fernet
import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url


def connection():
    raw=os.environ.get('MIGRATION_DATABASE_URL') or os.environ.get('DATABASE_URL')
    if not raw: raise SystemExit('An operator database URL is required in the environment')
    return make_url(raw)


def tool(name):
    root=os.environ.get('PG_BIN','')
    value=str(Path(root)/(name+'.exe' if os.name=='nt' else name)) if root else shutil.which(name)
    if not value or not Path(value).exists(): raise SystemExit('PostgreSQL client tool unavailable: '+name)
    return value


def cli_env(url):
    return dict(os.environ,PGHOST=url.host or 'localhost',PGPORT=str(url.port or 5432),PGUSER=url.username or '',PGPASSWORD=url.password or '',PGDATABASE=url.database or '',PGSSLMODE=url.query.get('sslmode','prefer'))


def backup(target):
    key=os.environ.get('BACKUP_ENCRYPTION_KEY')
    if not key: raise SystemExit('Set BACKUP_ENCRYPTION_KEY through secret management')
    cipher=Fernet(key.encode());url=connection()
    descriptor,name=tempfile.mkstemp(suffix='.dump');os.close(descriptor)
    temp=Path(name)
    try:
        subprocess.run([tool('pg_dump'),'--format=custom','--no-owner','--no-privileges','--file',str(temp)],env=cli_env(url),check=True,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        if temp.stat().st_size>512*1024*1024: raise SystemExit('Backup exceeds the 512 MiB encrypted archive limit; use the approved large-database backup system')
        destination=Path(target).resolve();destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.exists(): raise SystemExit('Refusing to overwrite an existing backup')
        destination.write_bytes(cipher.encrypt(temp.read_bytes()))
        print('Encrypted backup written; SHA-256 '+hashlib.sha256(destination.read_bytes()).hexdigest())
    finally: temp.unlink(missing_ok=True)


def restore_drill(source,name):
    if not name.startswith('projectxrs_restore_test_') or len(name)>60 or not name.replace('_','').isalnum():
        raise SystemExit('Restoration is limited to a new disposable database named projectxrs_restore_test_*')
    url=connection();admin=url.set(database='postgres',drivername='postgresql').render_as_string(hide_password=False)
    with psycopg.connect(admin,autocommit=True) as db:
        if db.execute('SELECT 1 FROM pg_database WHERE datname=%s',(name,)).fetchone(): raise SystemExit('Target database already exists; nothing was overwritten')
        db.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
    descriptor,temp_name=tempfile.mkstemp(suffix='.dump');os.close(descriptor);temp=Path(temp_name)
    try:
        temp.write_bytes(Fernet(os.environ['BACKUP_ENCRYPTION_KEY'].encode()).decrypt(Path(source).read_bytes()))
        subprocess.run([tool('pg_restore'),'--exit-on-error','--no-owner','--no-privileges','--dbname',name,str(temp)],env=cli_env(url.set(database=name)),check=True,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        restored=url.set(database=name,drivername='postgresql').render_as_string(hide_password=False)
        with psycopg.connect(restored) as db:
            tables=db.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema IN ('public','private_identity') AND table_type='BASE TABLE'").fetchone()[0]
            migrations=db.execute('SELECT count(*) FROM schema_migrations').fetchone()[0]
        print(f'Restored {tables} tables and {migrations} migration records to a new disposable database. No existing database was modified.')
    finally: temp.unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();commands=parser.add_subparsers(dest='command',required=True)
    one=commands.add_parser('backup');one.add_argument('--output',required=True)
    two=commands.add_parser('restore-drill');two.add_argument('--input',required=True);two.add_argument('--database',required=True)
    args=parser.parse_args()
    backup(args.output) if args.command=='backup' else restore_drill(args.input,args.database)
