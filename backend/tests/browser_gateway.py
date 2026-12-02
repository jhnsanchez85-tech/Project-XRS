"""Loopback-only browser-test provider transport. Never included in the production Docker image.

JWT cryptography, API authorization, PostgreSQL RLS and application services remain real.
Only the external Supabase transport is replaced for controlled browser integration tests.
No recommendation algorithm or scientific output is supplied by this fixture.
"""
import os
if os.environ.get('XRS_BROWSER_FIXTURE')!='1': raise SystemExit('Browser fixture requires explicit XRS_BROWSER_FIXTURE=1 and a disposable database')
from datetime import datetime,timedelta,timezone
from uuid import uuid4
from types import SimpleNamespace
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from sqlalchemy import select
from app import auth
from app.config import settings
from app.db import Session,Profile
from app.main import app

if 'testing' not in settings().database_url: raise SystemExit('Browser fixture refuses non-test databases')
key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
users={}
with Session() as db:
    for role in ('platform_user','researcher','administrator','participant'):
        identifier=str(uuid4())
        db.add(Profile(id=identifier,role=role,display_name='Browser fixture '+role))
        users[role]={'id':identifier,'email':role+'@example.invalid','role':'authenticated','email_confirmed_at':'2026-01-01T00:00:00Z','app_metadata':{'provider':'email'},'user_metadata':{},'created_at':'2026-01-01T00:00:00Z'}
    db.commit()
auth._jwks=SimpleNamespace(get_signing_key_from_jwt=lambda token:SimpleNamespace(key=key.public_key()))
def provider_get(url,headers,timeout):
    token=headers.get('Authorization','').removeprefix('Bearer ')
    claims=jwt.decode(token,key.public_key(),algorithms=['RS256'],audience='authenticated',issuer=settings().supabase_url+'/auth/v1')
    account=next((u for u in users.values() if u['id']==claims['sub']),None)
    if not account: raise ValueError('Unknown browser fixture account')
    return SimpleNamespace(raise_for_status=lambda:None,json=lambda:account)
auth.httpx.get=provider_get

@app.get('/__browser_fixture/session')
def fixture_session(role:str='platform_user'):
    if role not in ('platform_user','researcher','administrator','participant'): raise HTTPException(404,'Unknown fixture role')
    identifier=str(uuid4())
    user={'id':identifier,'email':role+'@example.invalid','role':'authenticated','email_confirmed_at':'2026-01-01T00:00:00Z','app_metadata':{'provider':'email'},'user_metadata':{},'created_at':'2026-01-01T00:00:00Z'}
    users[identifier]=user
    with Session() as db:
        db.add(Profile(id=identifier,role=role,display_name='Browser fixture '+role));db.commit()
    now=datetime.now(timezone.utc)
    token=jwt.encode({'sub':user['id'],'email':user['email'],'aud':'authenticated','iss':settings().supabase_url+'/auth/v1','iat':int(now.timestamp()),'exp':int((now+timedelta(hours=1)).timestamp())},key,algorithm='RS256',headers={'kid':'test-only'})
    return {'access_token':token,'token_type':'bearer','expires_in':3600,'expires_at':int((now+timedelta(hours=1)).timestamp()),'refresh_token':'browser-fixture-refresh-'+role,'user':user}
