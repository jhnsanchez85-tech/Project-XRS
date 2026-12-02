import os
import shutil
import subprocess
import sys
from uuid import uuid4
from pathlib import Path
import tempfile
import pytest
import psycopg
from psycopg import sql
from cryptography.fernet import Fernet
from sqlalchemy.engine import make_url


@pytest.mark.skipif(not os.getenv('TEST_POSTGRES_URL') or not (os.getenv('PG_BIN') or shutil.which('pg_dump')),reason='Dedicated database and PostgreSQL client tools required for encrypted restore drill')
def test_encrypted_backup_restores_migrations_and_policies():
    database='projectxrs_restore_test_'+uuid4().hex[:16]
    url=make_url(os.environ['TEST_POSTGRES_URL']);env=dict(os.environ,MIGRATION_DATABASE_URL=os.environ['TEST_POSTGRES_URL'],BACKUP_ENCRYPTION_KEY=Fernet.generate_key().decode())
    descriptor,name=tempfile.mkstemp(suffix='.fernet');os.close(descriptor);archive=Path(name);archive.unlink()
    backend=Path(__file__).resolve().parents[1]
    try:
        subprocess.run([sys.executable,str(backend/'operations.py'),'backup','--output',str(archive)],env=env,check=True,capture_output=True)
        assert archive.read_bytes().startswith(b'gAAAA')
        subprocess.run([sys.executable,str(backend/'operations.py'),'restore-drill','--input',str(archive),'--database',database],env=env,check=True,capture_output=True)
        with psycopg.connect(url.set(database=database,drivername='postgresql').render_as_string(hide_password=False)) as restored:
            assert restored.execute('SELECT count(*) FROM schema_migrations').fetchone()[0]>=4
            assert restored.execute("SELECT relrowsecurity FROM pg_class WHERE relname='projects'").fetchone()[0] is True
    finally:
        archive.unlink(missing_ok=True)
        with psycopg.connect(url.set(database='postgres',drivername='postgresql').render_as_string(hide_password=False),autocommit=True) as admin:
            # Only the fresh disposable target generated in this test can be removed.
            assert database.startswith('projectxrs_restore_test_') and database!=url.database
            admin.execute(sql.SQL('DROP DATABASE IF EXISTS {}').format(sql.Identifier(database)))
