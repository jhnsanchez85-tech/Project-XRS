import pytest
from app.auth import User, current_user
from app.main import app


def test_platform_user_cannot_access_research(client):
    app.dependency_overrides[current_user]=lambda:User('alice','platform_user')
    profile=client.get('/me').json()
    assert profile['role']=='platform_user'
    assert profile['capabilities']['standard_recommendations'] is True
    assert profile['capabilities']['research_administration'] is False
    assert profile['capabilities']['participate_in_study'] is False
    for path in ('/research/summary','/research/export','/research/export/aggregate'):
        assert client.get(path).status_code==403
    assert client.post('/study/consent',json={'accepted':True,'version':'test'}).status_code==403
    project=client.post('/projects',json={'name':'Own platform project'}).json()
    scenario=client.post('/projects/'+project['id']+'/scenarios',json={'name':'Own scenario'}).json()
    # Authentic engine missing: authorized platform access reaches the scientific gate.
    assert client.post('/scenarios/'+scenario['id']+'/recommendations').status_code==503


@pytest.mark.parametrize('role',['researcher','administrator'])
def test_researcher_has_research_access_without_becoming_participant(client,role):
    app.dependency_overrides[current_user]=lambda:User('alice',role)
    profile=client.get('/me').json()
    assert profile['capabilities']['research_administration'] is True
    assert profile['capabilities']['participate_in_study'] is False
    assert client.get('/research/summary').status_code==200
    assert client.get('/research/export').status_code==200
    assert client.post('/study/consent',json={'accepted':True,'version':'test'}).status_code==403


def test_participant_still_cannot_bypass_conditions(client):
    profile=client.get('/me').json()
    assert profile['capabilities']['participate_in_study'] is True
    assert profile['capabilities']['standard_recommendations'] is False
    assert client.post('/scenarios/anything/recommendations').status_code==403
