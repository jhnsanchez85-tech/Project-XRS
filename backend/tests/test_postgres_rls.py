import os
from uuid import uuid4
import pytest
from sqlalchemy import create_engine,text,select
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from app.db import Profile,Project,Scenario,ScenarioVersion,Study,Enrollment,ParticipantIdentity
from app.science import digest


@pytest.mark.skipif(not os.getenv('TEST_POSTGRES_URL'),reason='Dedicated migrated PostgreSQL test database is required')
def test_non_owner_database_role_enforces_row_isolation_and_immutable_versions():
    engine=create_engine(os.environ['TEST_POSTGRES_URL']);role='rls_fixture_'+uuid4().hex[:20]
    identifiers=[str(uuid4()) for _ in range(7)];alice,bob,project_a,project_b,scenario_id,study_id,enrollment_id=identifiers
    with engine.begin() as connection:
        # The identifiers are generated here, never taken from request data.
        connection.execute(text(f'CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS'))
        connection.execute(text(f'GRANT USAGE ON SCHEMA public,private_identity TO {role}'))
        connection.execute(text(f'GRANT SELECT,INSERT,UPDATE ON profiles,projects,scenarios,scenario_versions TO {role}'))
        connection.execute(text(f'GRANT SELECT ON private_identity.participant_links TO {role}'))
    try:
        with Session(engine) as db:
            db.add_all([Profile(id=alice,role='platform_user'),Profile(id=bob,role='platform_user')]);db.flush()
            db.add_all([Project(id=project_a,owner_id=alice,name='RLS fixture A'),Project(id=project_b,owner_id=bob,name='RLS fixture B')]);db.flush()
            db.add(Scenario(id=scenario_id,project_id=project_a,name='RLS fixture',context={},risks=[],constraints={}));db.flush()
            version=ScenarioVersion(scenario_id=scenario_id,number=1,payload={'test':'immutable serialization fixture'},payload_hash=digest({'test':'immutable serialization fixture'}));db.add(version)
            db.add(Study(id=study_id,name='RLS fixture study',protocol_version='test-only',status='closed',consent_version='test',consent_text='Serialization fixture only',instrument={}));db.flush()
            db.add(Enrollment(id=enrollment_id,study_id=study_id,pseudonym=uuid4().hex,consent_version='test',sequence='ABC'));db.flush()
            db.add(ParticipantIdentity(enrollment_id=enrollment_id,study_id=study_id,user_id=bob));db.commit()
        with engine.connect() as connection:
            connection.execute(text(f'SET ROLE {role}'));connection.commit()
            try:
                with connection.begin():
                    connection.execute(text("SELECT set_config('app.user_id',:user,true),set_config('app.role','platform_user',true)"),{'user':alice})
                    assert connection.execute(text('SELECT id FROM projects WHERE id IN (:a,:b)'),{'a':project_a,'b':project_b}).scalars().all()==[project_a]
                    assert connection.execute(text('UPDATE projects SET name=\'intrusion\' WHERE id=:id'),{'id':project_b}).rowcount==0
                    assert connection.execute(text('SELECT enrollment_id FROM private_identity.participant_links WHERE enrollment_id=:id'),{'id':enrollment_id}).fetchall()==[]
                with pytest.raises(DBAPIError),connection.begin():
                    connection.execute(text("SELECT set_config('app.user_id',:user,true)"),{'user':alice})
                    connection.execute(text('INSERT INTO projects(id,owner_id,name) VALUES(:id,:owner,\'intrusion\')'),{'id':str(uuid4()),'owner':bob})
                with pytest.raises(DBAPIError),connection.begin():
                    connection.execute(text("SELECT set_config('app.user_id',:user,true)"),{'user':alice})
                    connection.execute(text("UPDATE scenario_versions SET payload='{}' WHERE scenario_id=:id"),{'id':scenario_id})
            finally:
                connection.execute(text('RESET ROLE'));connection.commit()
    finally:
        with engine.begin() as connection:
            connection.execute(text('DELETE FROM private_identity.participant_links WHERE enrollment_id=:id'),{'id':enrollment_id})
            connection.execute(text('DELETE FROM enrollments WHERE id=:id'),{'id':enrollment_id})
            connection.execute(text('DELETE FROM studies WHERE id=:id'),{'id':study_id})
            connection.execute(text('DELETE FROM scenario_versions WHERE scenario_id=:id'),{'id':scenario_id})
            connection.execute(text('DELETE FROM scenarios WHERE id=:id'),{'id':scenario_id})
            connection.execute(text('DELETE FROM projects WHERE id IN (:a,:b)'),{'a':project_a,'b':project_b})
            connection.execute(text('DELETE FROM profiles WHERE id IN (:a,:b)'),{'a':alice,'b':bob})
            connection.execute(text(f'DROP OWNED BY {role}'))
            connection.execute(text(f'DROP ROLE {role}'))
        engine.dispose()
