from datetime import timedelta
from app import main
from app.auth import current_user,User
from app.db import Trial,Enrollment,Event,ConsentRecord,AuditLog,now
from .test_study import enrollment


def test_tampered_trial_blocks_session_and_records_no_response(client,enrollment,monkeypatch):
    monkeypatch.setattr(main,'require_study',lambda db:None)
    e_id,_,trial_id=enrollment
    with client.factory() as db:
        trial=db.get(Trial,trial_id);trial.snapshot={**trial.snapshot,'tampered':True};db.commit()
    assert client.get('/v1/study/trials/'+trial_id).status_code==409
    with client.factory() as db:
        assert db.get(Enrollment,e_id).blocked_at is not None
        assert db.get(Trial,trial_id).evaluation is None
    assert client.post('/v1/study/trials/'+trial_id+'/events',json={'name':'recommendation_opened'}).status_code==409


def test_pause_excludes_explicit_idle_time_and_deduplicates_events(client,enrollment,monkeypatch):
    monkeypatch.setattr(main,'require_study',lambda db:None)
    _,_,trial_id=enrollment
    endpoint='/v1/study/trials/'+trial_id
    event={'name':'recommendation_opened','idempotency_key':'same-interaction'}
    assert client.post(endpoint+'/events',json=event).status_code==204
    assert client.post(endpoint+'/events',json=event).status_code==204
    with client.factory() as db: assert db.query(Event).filter(Event.trial_id==trial_id).count()==1
    assert client.post(endpoint+'/pause').status_code==204
    assert client.post(endpoint+'/events',json={'name':'task_error'}).status_code==409
    with client.factory() as db: db.get(Trial,trial_id).paused_at=now()-timedelta(seconds=20);db.commit()
    assert client.post(endpoint+'/resume').status_code==204
    with client.factory() as db: assert db.get(Trial,trial_id).paused_seconds>=20


def test_research_cannot_accept_user_selected_scenario_and_withdrawal_is_append_only(client,enrollment,monkeypatch):
    monkeypatch.setattr(main,'require_study',lambda db:None)
    assert client.post('/v1/study/trials',json={'scenario_id':'operational-project-scenario'}).status_code==422
    assert client.delete('/v1/study/consent').status_code==204
    assert client.delete('/v1/study/consent').status_code==204
    with client.factory() as db: assert db.query(ConsentRecord).filter(ConsentRecord.decision=='withdrawn').count()==1


def test_export_logs_hash_and_omits_response_values_from_audit(client,enrollment):
    _,_,trial_id=enrollment
    with client.factory() as db:
        trial=db.get(Trial,trial_id);trial.completed_at=now();trial.evaluation={'sus':None,'completed':True};db.commit()
    main.app.dependency_overrides[current_user]=lambda:User('alice','researcher')
    response=client.get('/v1/research/export?format=csv')
    assert response.status_code==200 and response.headers['content-type'].startswith('text/csv')
    assert 'participant,study_id' in response.text
    with client.factory() as db:
        event=db.query(AuditLog).filter(AuditLog.action=='research.exported').one()
        assert event.details['record_count']==1 and len(event.details['sha256'])==64
        assert 'evaluation' not in event.details
