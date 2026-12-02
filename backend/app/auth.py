from dataclasses import dataclass
from uuid import UUID
import jwt
import httpx
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from .config import settings
from .db import Profile, session

bearer = HTTPBearer(auto_error=False)
_jwks = None


@dataclass
class User:
    id: str
    role: str


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(session), request: Request = None):
    global _jwks
    cfg = settings()
    if not credentials or not cfg.supabase_url.startswith('https://'):
        raise HTTPException(401, 'Authentication required')
    try:
        if _jwks is None:
            _jwks = jwt.PyJWKClient(f'{cfg.supabase_url}/auth/v1/.well-known/jwks.json', cache_keys=True)
        key = _jwks.get_signing_key_from_jwt(credentials.credentials)
        claims = jwt.decode(credentials.credentials, key.key, algorithms=['ES256', 'RS256'],
                            issuer=f'{cfg.supabase_url}/auth/v1', audience=cfg.supabase_audience,
                            options={'require': ['exp', 'iat', 'sub', 'aud', 'iss']})
        identifier = str(UUID(claims['sub']))
        # Supabase JWT claims alone do not reliably include email confirmation.
        # Check the authoritative user record and fail closed on provider errors.
        response = httpx.get(f'{cfg.supabase_url}/auth/v1/user', timeout=8,
                             headers={'Authorization': f'Bearer {credentials.credentials}',
                                      'apikey': cfg.supabase_publishable_key})
        response.raise_for_status()
        account = response.json()
        if account.get('id') != identifier or not account.get('email_confirmed_at'):
            raise ValueError('Verified email required')
    except Exception:
        raise HTTPException(401, 'Invalid or expired session') from None
    db.info['user_id'] = identifier
    profile = db.get(Profile, identifier)
    if not profile:
        profile = Profile(id=identifier, role='platform_user')
        db.add(profile)
        try:
            db.commit()
        except IntegrityError:
            # Parallel first requests may both provision the same confirmed account.
            db.rollback()
            profile = db.get(Profile, identifier)
            if profile is None:
                raise HTTPException(503, 'Account provisioning is temporarily unavailable') from None
    # Roles are database controlled, never accepted from user_metadata or a request body.
    db.info['role'] = profile.role
    if claims['iat'] < profile.session_not_before:
        raise HTTPException(401,'Session revoked. Sign in again.')
    path=request.url.path.removeprefix('/v1') if request else '/me'
    if request:
        from .rate_limit import check_rate_limit
        check_rate_limit(db.bind,identifier,heavy=request.method=='POST' and (path=='/runs' or path.startswith('/imports')))
    if getattr(cfg,'terms_version','') and getattr(cfg,'terms_text','') and profile.terms_version!=cfg.terms_version and path not in ('/me','/me/terms','/me/deletion-requests','/me/revoke-sessions'):
        raise HTTPException(428,'Accept the current platform terms in your profile before continuing')
    if db.bind.dialect.name == 'postgresql':
        from sqlalchemy import text
        db.execute(text("SELECT set_config('app.role', :role, true)"), {'role':profile.role})
    return User(identifier, profile.role)


def researcher(user: User = Depends(current_user)):
    if user.role not in ('researcher', 'administrator'):
        raise HTTPException(403, 'Researcher access required')
    return user


def administrator(user: User = Depends(current_user)):
    if user.role != 'administrator':
        raise HTTPException(403, 'Administrator access required')
    return user
