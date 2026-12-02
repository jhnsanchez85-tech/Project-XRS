from datetime import timedelta
import pytest
from app import main
from app.db import Enrollment, Trial, Project, Scenario, Event, Study, TaskPackage, ParticipantIdentity, now
from app.science import digest
from app.auth import current_user, User


@pytest.fixture
def enrollment(client):
    # Fixed serializer fixture only. No research recommendation computation occurs.
    output = [{'id': 'serialization-fixture', 'title': 'fixture', 'score': 0,
               'decomposition': {}, 'explanation': 'public', 'evidence': [],
               'contrastive': 'public', 'counterfactual': 'public'}]
    with client.factory() as db:
        project = Project(owner_id='alice', name='test fixture');db.add(project);db.flush()
        scenario = Scenario(project_id=project.id, name='test fixture', context={}, risks=[], constraints={});db.add(scenario);db.flush()
        study=Study(name='test-only',protocol_version='test',status='published',consent_version='',consent_text='test-only consent',instrument={'version':'test-only'});db.add(study);db.flush()
        e=Enrollment(study_id=study.id,pseudonym='test-only',consent_version='',consent_hash=digest(study.consent_text),sequence='ABC');db.add(e);db.flush()
        db.add(ParticipantIdentity(enrollment_id=e.id,user_id='alice',study_id=study.id))
        snapshot = {'recommendations': output, 'engine_fingerprint':'test-only', 'input':{}}
        package=TaskPackage(study_id=study.id,scientific_id='serializer-only',instruction='Serialization fixture only',snapshot=snapshot,identity=digest(snapshot));db.add(package);db.flush()
        study.plan={sequence:[package.id]*3 for sequence in ('ABC','ACB','BAC','BCA','CAB','CBA')};study.plan_hash=digest(study.plan)
        trial=Trial(enrollment_id=e.id,period=0,scenario_id=None,package_id=package.id,snapshot=snapshot,identity=digest(snapshot),instrument_version='test-only')
        db.add(trial);db.commit()
        return e.id, scenario.id, trial.id


def test_no_research_records_before_consent(client, monkeypatch):
    monkeypatch.setattr(main, 'require_study', lambda db=None: None)
    assert client.post('/study/trials',json={}).status_code == 403
    assert client.post('/study/trials/missing/events',json={'name':'recommendation_opened'}).status_code == 403
    with client.factory() as db:
        assert db.query(Trial).count() == db.query(Event).count() == 0


def test_condition_isolation_and_immutable_identity(client, enrollment, monkeypatch):
    monkeypatch.setattr(main, 'require_study', lambda db=None: None)
    e_id, scenario_id, trial_id = enrollment
    first = client.get('/study/trials/'+trial_id).json()
    assert first['condition'] == 'A'
    assert list(first['recommendations'][0]) == ['id','title']
    assert client.post('/study/trials/'+trial_id+'/events',json={'name':'evidence_opened'}).status_code == 403
    evaluation = {key:4 for key in ('confidence','trust','understanding','usefulness','actionability','mental_effort')}
    evaluation['completed'] = True
    assert client.post('/study/trials/'+trial_id+'/evaluation',json=evaluation).status_code == 204
    assert client.get('/study/trials/'+trial_id).status_code == 404
    second_id = client.post('/study/trials',json={}).json()['id']
    second = client.get('/study/trials/'+second_id).json()
    assert second['condition'] == 'B'
    assert 'score' in second['recommendations'][0]
    assert 'evidence' not in second['recommendations'][0]
    assert second['identity'] == first['identity']
    assert client.post('/study/trials/'+second_id+'/evaluation',json=evaluation).status_code == 204
    third_id = client.post('/study/trials',json={}).json()['id']
    third = client.get('/study/trials/'+third_id).json()
    assert third['condition'] == 'C'
    assert 'evidence' in third['recommendations'][0]
    assert third['identity'] == first['identity']
    assert client.post('/study/trials/'+third_id+'/evaluation',json=evaluation).status_code == 422
    evaluation['sus'] = [3]*10
    assert client.post('/study/trials/'+third_id+'/evaluation',json=evaluation).status_code == 204
    assert client.post('/study/trials',json={}).status_code == 409


def test_withdrawal_prevents_collection_and_export(client, enrollment, monkeypatch):
    monkeypatch.setattr(main, 'require_study', lambda db=None: None)
    _, _, trial_id = enrollment
    assert client.delete('/study/consent').status_code == 204
    assert client.post('/study/trials/'+trial_id+'/events',json={'name':'recommendation_opened'}).status_code == 403
    assert client.get('/study/trials/'+trial_id).status_code == 403


def test_export_omits_identity_and_project_text_and_excludes_withdrawn(client,enrollment):
    e_id,_,trial_id=enrollment
    with client.factory() as db:
        trial=db.get(Trial,trial_id)
        trial.completed_at=now()
        trial.evaluation={'sus':None,'completed':True}
        db.commit()
    main.app.dependency_overrides[current_user]=lambda:User('alice','researcher')
    response=client.get('/research/export')
    assert response.status_code==200
    records=response.json()['records']
    assert len(records)==1
    serialized=response.text
    assert 'alice' not in serialized
    assert 'test fixture' not in serialized
    assert 'scenario_id' not in serialized
    assert 'consent_at' not in serialized
    assert 'snapshot' not in serialized
    with client.factory() as db:
        db.get(Enrollment,e_id).withdrawn_at=now();db.commit()
    assert client.get('/research/export').json()['records']==[]


def test_aggregate_export_suppresses_small_groups(client,enrollment):
    _,_,trial_id=enrollment
    with client.factory() as db:
        trial=db.get(Trial,trial_id);trial.completed_at=now()
        trial.evaluation={key:4 for key in ('confidence','trust','understanding','usefulness','actionability','mental_effort')}
        trial.evaluation={**trial.evaluation,'completed':True,'sus':None};db.commit()
    main.app.dependency_overrides[current_user]=lambda:User('alice','researcher')
    result=client.get('/research/export/aggregate')
    assert result.status_code==200
    assert result.json()['groups']==[]
    assert result.json()['usability'] is None
    assert 'test-only' not in result.text
    assert 'alice' not in result.text
