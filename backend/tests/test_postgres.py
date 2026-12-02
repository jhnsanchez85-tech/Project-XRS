import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from types import SimpleNamespace
import pytest
from sqlalchemy import create_engine, text, select
from sqlalchemy.orm import sessionmaker
from app import main
from app.db import Base, Profile, Enrollment, Study
from app.auth import User
from app.schemas import Consent


@pytest.mark.skipif(not os.getenv('TEST_POSTGRES_URL'), reason='Dedicated PostgreSQL test database not configured')
def test_concurrent_balanced_enrollment(monkeypatch):
    engine = create_engine(os.environ['TEST_POSTGRES_URL'])
    schema = 'test_' + uuid4().hex
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA {schema}'))
    scoped = engine.execution_options(schema_translate_map={None:schema,'private_identity':schema})
    factory = sessionmaker(scoped, expire_on_commit=False)
    Base.metadata.create_all(scoped)
    with factory() as db:
        study=Study(name='Concurrency test fixture',protocol_version='test',status='published',consent_version='test',consent_text='test-only',instrument={'version':'test'});db.add(study);db.commit();study_id=study.id
    monkeypatch.setattr(main,'require_study',lambda db:db.get(Study,study_id))
    monkeypatch.setattr(main,'settings',lambda:SimpleNamespace(consent_version='test',pseudonym_secret='x'*32,study_id=study_id))
    try:
        with factory() as db:
            db.add_all([Profile(id=str(i),role='participant') for i in range(31)]);db.commit()
        def enroll(i):
            with factory() as db:
                return main.enroll(Consent(accepted=True,version='test'),User(str(i),'participant'),db)
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(enroll,range(30)))
        with factory() as db:
            rows = db.scalars(select(Enrollment)).all()
            assert len(rows)==30
            assert all(sum(e.sequence==sequence for e in rows)==5 for sequence in ('ABC','ACB','BAC','BCA','CAB','CBA'))
        with pytest.raises(main.HTTPException) as error:
            enroll(30)
        assert error.value.status_code==409
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA {schema} CASCADE'))
        engine.dispose()
