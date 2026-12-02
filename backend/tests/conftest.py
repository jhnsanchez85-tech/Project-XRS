import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from app.main import app
from app.db import Base, session, Profile
from app.auth import current_user, User


@pytest.fixture
def client():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool).execution_options(schema_translate_map={'private_identity':None})
    with engine.connect() as connection: connection.exec_driver_sql('PRAGMA foreign_keys=ON')
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as db:
        db.add_all([Profile(id='alice', role='participant'), Profile(id='bob', role='participant')])
        db.commit()
    def override_db():
        with factory() as db:
            yield db
    app.dependency_overrides[session] = override_db
    app.dependency_overrides[current_user] = lambda: User('alice', 'participant')
    with TestClient(app) as client:
        client.factory = factory
        yield client
    app.dependency_overrides.clear()
    engine.dispose()
