from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from app import auth


@pytest.fixture
def provider(monkeypatch):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    user_id = str(uuid4())
    cfg = SimpleNamespace(supabase_url='https://test.supabase.co',supabase_audience='authenticated',supabase_publishable_key='public-test-key')
    monkeypatch.setattr(auth,'settings',lambda:cfg)
    monkeypatch.setattr(auth,'_jwks',SimpleNamespace(get_signing_key_from_jwt=lambda token:SimpleNamespace(key=key.public_key())))
    monkeypatch.setattr(auth.httpx,'get',lambda *a,**k:SimpleNamespace(raise_for_status=lambda:None,json=lambda:{'id':user_id,'email_confirmed_at':'test-confirmed'}))
    claims={'sub':user_id,'iss':cfg.supabase_url+'/auth/v1','aud':'authenticated','iat':datetime.now(timezone.utc),'exp':datetime.now(timezone.utc)+timedelta(minutes=5)}
    return key,claims


def test_verified_identity_and_database_role(client,provider):
    key,claims=provider
    # A user-controlled role claim cannot grant researcher privileges.
    claims['user_metadata']={'role':'administrator'}
    token=jwt.encode(claims,key,algorithm='RS256')
    with client.factory() as db:
        user=auth.current_user(HTTPAuthorizationCredentials(scheme='Bearer',credentials=token),db)
        assert user.id==claims['sub']
        assert user.role=='platform_user'


@pytest.mark.parametrize('change',[{'aud':'wrong'},{'iss':'https://attacker.invalid'},{'exp':0}])
def test_invalid_claims_rejected(client,provider,change):
    key,claims=provider;claims.update(change)
    token=jwt.encode(claims,key,algorithm='RS256')
    with client.factory() as db,pytest.raises(HTTPException) as error:
        auth.current_user(HTTPAuthorizationCredentials(scheme='Bearer',credentials=token),db)
    assert error.value.status_code==401


def test_unverified_email_rejected(client,provider,monkeypatch):
    key,claims=provider
    monkeypatch.setattr(auth.httpx,'get',lambda *a,**k:SimpleNamespace(raise_for_status=lambda:None,json=lambda:{'id':claims['sub'],'email_confirmed_at':None}))
    token=jwt.encode(claims,key,algorithm='RS256')
    with client.factory() as db,pytest.raises(HTTPException) as error:
        auth.current_user(HTTPAuthorizationCredentials(scheme='Bearer',credentials=token),db)
    assert error.value.status_code==401
