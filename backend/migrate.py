"""Apply immutable ordered migrations using an operator-owned database connection."""
import os
import hashlib
from pathlib import Path
import psycopg
from sqlalchemy.engine import make_url


def migrate():
    raw=os.environ.get('MIGRATION_DATABASE_URL') or os.environ.get('DATABASE_URL')
    if not raw: raise SystemExit('Set MIGRATION_DATABASE_URL or DATABASE_URL; never put credentials in command arguments')
    url=make_url(raw).set(drivername='postgresql').render_as_string(hide_password=False)
    with psycopg.connect(url,autocommit=True) as db:
        db.execute('SELECT pg_advisory_lock(7183022)')
        try:
            db.execute('CREATE TABLE IF NOT EXISTS schema_migrations(name text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())')
            for path in sorted((Path(__file__).parent/'migrations').glob('*.sql')):
                source=path.read_bytes();sha=hashlib.sha256(source).hexdigest()
                existing=db.execute('SELECT sha256 FROM schema_migrations WHERE name=%s',(path.name,)).fetchone()
                if existing:
                    if existing[0]!=sha: raise RuntimeError('Applied migration checksum changed: '+path.name)
                    continue
                body=source.decode().strip()
                if body.startswith('BEGIN;'): body=body[len('BEGIN;'):]
                if body.endswith('COMMIT;'): body=body[:-len('COMMIT;')]
                with db.transaction():
                    db.execute(body,prepare=False)
                    db.execute('INSERT INTO schema_migrations(name,sha256) VALUES(%s,%s)',(path.name,sha))
                print('Applied '+path.name)
        finally: db.execute('SELECT pg_advisory_unlock(7183022)')


if __name__=='__main__': migrate()
