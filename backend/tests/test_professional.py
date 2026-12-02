import io
import json
import pytest
from app.main import app
from app.auth import current_user,User
from app.db import Project,ScenarioVersion,DecisionRun,AuditLog,Profile,AccountRequest
from app.science import FrozenEngine


def platform(): app.dependency_overrides[current_user]=lambda:User('alice','platform_user')


def test_versioned_contract_and_filters(client):
    platform()
    p=client.post('/v1/projects',json={'name':'Bridge plan','project_type':'Infrastructure','phase':'Planning','objectives':'Test objective','start_date':'2026-01-01','end_date':'2026-12-31'}).json()
    assert p['phase']=='Planning'
    assert len(client.get('/v1/projects?q=Bridge&phase=Planning').json())==1
    assert client.get('/v1/projects?q=Nonexistent').json()==[]
    assert client.patch('/v1/projects/'+p['id']+'/status?status=archived').json()['status']=='archived'
    assert client.get('/v1/projects?status=active').json()==[]
    assert client.post('/v1/projects/'+p['id']+'/scenarios',json={'name':'Archived scenario'}).status_code==409
    assert client.patch('/v1/projects/'+p['id']+'/status?status=active').status_code==200
    assert client.post('/v1/projects',json={'name':'Wrong dates','start_date':'2026-12-31','end_date':'2026-01-01'}).status_code==422
    paths=client.get('/openapi.json').json()['paths']
    assert '/v1/runs' in paths and '/projects' not in paths


def test_scenario_versions_and_failed_runs_are_persistent_idempotent(client):
    platform()
    p=client.post('/v1/projects',json={'name':'Version test'}).json()
    s=client.post('/v1/projects/'+p['id']+'/scenarios',json={'name':'Initial','context':{'phase':'Planning'}}).json()
    versions=client.get('/v1/scenarios/'+s['id']+'/versions').json()
    assert versions[0]['number']==1
    updated=client.put('/v1/scenarios/'+s['id'],json={'name':'Revised','context':{'phase':'Execution'}}).json()
    versions=client.get('/v1/scenarios/'+s['id']+'/versions').json()
    assert [v['number'] for v in versions]==[2,1]
    assert versions[1]['payload']['context']['phase']=='Planning'
    body={'version_id':s['version_id'],'idempotency_key':'fixture-idempotency-1'}
    first=client.post('/v1/runs',json=body).json()
    assert first['status']=='failed' and first['recommendations']==[] and first['failure_code']=='ENGINE_UNAVAILABLE'
    assert client.post('/v1/runs',json=body).json()['id']==first['id']
    assert client.post('/v1/runs',json={**body,'version_id':updated['version_id']}).status_code==409
    assert len(client.get('/v1/projects/'+p['id']+'/runs').json())==1
    assert client.post('/v1/runs/'+first['id']+'/decision',json={'action_id':'invented'}).status_code==422
    exported=client.get('/v1/projects/'+p['id']+'/export').json()
    assert len(exported['scenarios'][0]['versions'])==2
    assert exported['runs'][0]['status']=='failed'
    assert client.delete('/v1/projects/'+p['id']).status_code==409


def test_preview_has_no_writes_and_confirmation_deduplicates(client):
    platform()
    content=b'[{"name":"Import example"},{"name":"Import example"}]'
    result=client.post('/v1/imports/preview',files={'file':('p.json',content,'application/json')})
    assert result.status_code==201
    preview=result.json()
    assert client.get('/v1/projects').json()==[]
    assert len(preview['rows'])==2
    assert client.post('/v1/imports/'+preview['id']+'/confirm').json()['imported']==1
    assert client.post('/v1/imports/'+preview['id']+'/confirm').json()['imported']==0
    assert client.post('/v1/imports/preview',files={'file':('same.json',content,'application/json')}).json()['already_imported'] is True
    other=b'[{"name":"Import example"}]'
    second=client.post('/v1/imports/preview',files={'file':('other.json',other,'application/json')}).json()
    assert client.post('/v1/imports/'+second['id']+'/confirm').json()['duplicates']==1
    assert len(client.get('/v1/projects').json())==1


def test_preview_errors_identify_row_and_field_and_do_not_persist(client):
    bad=client.post('/v1/imports/preview',files={'file':('bad.csv',b'name,description\n,missing name','text/csv')})
    assert bad.status_code==422
    assert bad.json()['detail'][0]['loc']==['body','rows',2,'name']
    assert client.get('/v1/projects').json()==[]


def test_import_preview_and_versions_enforce_ownership(client):
    preview=client.post('/v1/imports/preview',files={'file':('p.json',b'[{"name":"Private"}]','application/json')}).json()
    p=client.post('/v1/projects',json={'name':'Private'}).json()
    s=client.post('/v1/projects/'+p['id']+'/scenarios',json={'name':'Private scenario'}).json()
    app.dependency_overrides[current_user]=lambda:User('bob','platform_user')
    assert client.post('/v1/imports/'+preview['id']+'/confirm').status_code==404
    assert client.get('/v1/scenarios/'+s['id']+'/versions').status_code==404
    assert client.put('/v1/scenarios/'+s['id'],json={'name':'Intrusion'}).status_code==404
    assert client.post('/v1/runs',json={'version_id':s['version_id'],'idempotency_key':'intrusion-key'}).status_code==404
    assert client.get('/v1/projects/'+p['id']+'/export').status_code==404


def test_profile_preferences_and_deletion_request(client):
    profile=client.patch('/v1/me',json={'display_name':'Test user','compact_view':True,'timezone':'America/Bogota','language':'en'})
    assert profile.status_code==200
    assert client.get('/v1/me').json()['preferences']['compact_view'] is True
    assert client.patch('/v1/me',json={'display_name':'Test','timezone':'invented','language':'en'}).status_code==422
    assert client.patch('/v1/me',json={'display_name':'Test','timezone':'UTC','language':'es'}).status_code==422
    first=client.post('/v1/me/deletion-requests').json()
    assert client.post('/v1/me/deletion-requests').json()['id']==first['id']
    with client.factory() as db: assert db.query(AccountRequest).count()==1


def test_admin_role_management_and_audit_are_restricted(client):
    assert client.get('/v1/admin/users').status_code==403
    app.dependency_overrides[current_user]=lambda:User('alice','researcher')
    assert client.patch('/v1/admin/users/bob/role',json={'role':'administrator'}).status_code==403
    app.dependency_overrides[current_user]=lambda:User('alice','administrator')
    with client.factory() as db: db.get(Profile,'alice').role='administrator';db.commit()
    assert client.patch('/v1/admin/users/alice/role',json={'role':'platform_user'}).status_code==409
    assert client.patch('/v1/admin/users/bob/role',json={'role':'researcher'}).status_code==200
    logs=client.get('/v1/admin/audit').json()
    assert any(log['action']=='admin.role_changed' for log in logs)
    assert 'email' not in client.get('/v1/admin/users').text


def test_five_is_an_upper_bound_without_filling_candidates():
    assert FrozenEngine.validate([])==[]
    item={'id':'serializer-fixture','title':'Serialization only','score':0,'decomposition':{},'explanation':'','evidence':[],'contrastive':'','counterfactual':''}
    assert len(FrozenEngine.validate([item]))==1
    with pytest.raises(ValueError): FrozenEngine.validate([item,item])
    with pytest.raises(ValueError): FrozenEngine.validate([{**item,'id':str(i)} for i in range(6)])
