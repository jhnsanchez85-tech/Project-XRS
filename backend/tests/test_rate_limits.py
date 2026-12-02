import os
from uuid import uuid4
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine,text
from app.rate_limit import check_rate_limit


@pytest.mark.skipif(not os.getenv('TEST_POSTGRES_URL'),reason='Dedicated migrated PostgreSQL database required')
def test_authenticated_quota_is_durable_and_resets_without_unbounded_rows():
    engine=create_engine(os.environ['TEST_POSTGRES_URL']);user='quota-fixture-'+uuid4().hex
    key=user+':heavy'
    try:
        for _ in range(20): check_rate_limit(engine,user,heavy=True)
        with pytest.raises(HTTPException) as failure: check_rate_limit(engine,user,heavy=True)
        assert failure.value.status_code==429
        with engine.begin() as db:
            assert db.execute(text('SELECT count(*) FROM rate_buckets WHERE key=:key'),{'key':key}).scalar_one()==1
            db.execute(text('UPDATE rate_buckets SET "window"="window"-1 WHERE key=:key'),{'key':key})
        check_rate_limit(engine,user,heavy=True)
        with engine.begin() as db: assert db.execute(text('SELECT count FROM rate_buckets WHERE key=:key'),{'key':key}).scalar_one()==1
    finally:
        with engine.begin() as db: db.execute(text('DELETE FROM rate_buckets WHERE key=:key'),{'key':key})
        engine.dispose()
