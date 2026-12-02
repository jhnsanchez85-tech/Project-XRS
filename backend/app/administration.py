from datetime import datetime,timezone
from typing import Literal
from pydantic import Field
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select,func,text
from sqlalchemy.orm import Session
from .auth import current_user,administrator,User
from .db import session,Profile,Enrollment,ParticipantIdentity,DecisionRun,AccountRequest,Incident,AuditLog,TermsAcceptance,now
from .schemas import Strict,RoleInput
from .access import audit
from .science import digest,frozen
from .config import settings

router=APIRouter()


class TermsInput(Strict):
    accepted: Literal[True]
    version: str = Field(max_length=100)


class IncidentInput(Strict):
    summary: str = Field(min_length=10,max_length=2000)


class ReviewInput(Strict):
    status: Literal['reviewing','awaiting_retention_review','resolved','rejected']


@router.get('/policies')
def policies():
    cfg=settings()
    return {'terms':{'version':cfg.terms_version,'text':cfg.terms_text},'privacy':{'version':cfg.privacy_version,'text':cfg.privacy_text},
            'local_evaluation':cfg.environment=='development' and cfg.local_evaluation,
            'registration_open':bool(cfg.terms_version and cfg.terms_text and cfg.privacy_version and cfg.privacy_text)}


@router.post('/me/terms',status_code=204)
def accept_terms(body:TermsInput,user:User=Depends(current_user),db:Session=Depends(session)):
    cfg=settings()
    if not cfg.terms_text or not cfg.terms_version: raise HTTPException(503,'Approved terms have not been configured')
    if body.version!=cfg.terms_version: raise HTTPException(409,'Read the current terms before accepting')
    profile=db.get(Profile,user.id)
    if profile.terms_version!=body.version:
        profile.terms_version=body.version;profile.terms_at=now()
        db.add(TermsAcceptance(user_id=user.id,version=body.version,text_hash=digest(cfg.terms_text)))
        audit(db,user,'account.terms_accepted',user.id,version=body.version);db.commit()


@router.post('/me/revoke-sessions',status_code=204)
def revoke_sessions(user:User=Depends(current_user),db:Session=Depends(session)):
    profile=db.get(Profile,user.id);profile.session_not_before=int(datetime.now(timezone.utc).timestamp())+1
    audit(db,user,'account.sessions_revoked',user.id);db.commit()


@router.post('/me/incidents',status_code=201)
def report_incident(body:IncidentInput,user:User=Depends(current_user),db:Session=Depends(session)):
    item=Incident(user_id=user.id,summary=body.summary);db.add(item);db.flush()
    audit(db,user,'incident.reported',item.id);db.commit()
    return {'id':item.id,'status':item.status}


@router.get('/admin/users')
def users(user:User=Depends(administrator),db:Session=Depends(session)):
    return [{'id':p.id,'display_name':p.display_name,'role':p.role} for p in db.scalars(select(Profile).order_by(Profile.id).limit(500))]


@router.patch('/admin/users/{identifier}/role')
def change_role(identifier:str,body:RoleInput,user:User=Depends(administrator),db:Session=Depends(session)):
    if identifier==user.id: raise HTTPException(409,'An administrator cannot change their own role through this endpoint')
    if db.bind.dialect.name=='postgresql': db.execute(text('SELECT pg_advisory_xact_lock(7183023)'))
    actor=db.get(Profile,user.id,populate_existing=True)
    if actor.role!='administrator': raise HTTPException(403,'Administrator access changed; sign in again')
    profile=db.scalar(select(Profile).where(Profile.id==identifier).with_for_update())
    if not profile: raise HTTPException(404,'Account not found')
    if profile.role=='administrator' and body.role!='administrator' and db.scalar(select(func.count()).select_from(Profile).where(Profile.role=='administrator'))<=1:
        raise HTTPException(409,'The last administrator cannot be removed')
    if db.scalar(select(ParticipantIdentity.enrollment_id).where(ParticipantIdentity.user_id==identifier)):
        raise HTTPException(409,'Study account roles are frozen after enrollment')
    if body.role=='participant' and db.scalar(select(DecisionRun.id).where(DecisionRun.owner_id==identifier).limit(1)):
        raise HTTPException(409,'Prior professional exposure requires protocol eligibility review')
    before=profile.role;profile.role=body.role;profile.session_not_before=int(datetime.now(timezone.utc).timestamp())+1
    audit(db,user,'admin.role_changed',identifier,previous_role=before,new_role=body.role);db.commit()
    return {'id':profile.id,'role':profile.role}


@router.get('/admin/requests')
def account_requests(user:User=Depends(administrator),db:Session=Depends(session)):
    return [{'id':r.id,'user_id':r.user_id,'status':r.status,'created_at':r.created_at} for r in db.scalars(select(AccountRequest).order_by(AccountRequest.created_at.desc()).limit(200))]


@router.patch('/admin/requests/{identifier}')
def review_request(identifier:str,body:ReviewInput,user:User=Depends(administrator),db:Session=Depends(session)):
    request=db.get(AccountRequest,identifier)
    if not request: raise HTTPException(404,'Account request not found')
    if body.status=='resolved': raise HTTPException(409,'Deletion must be executed and documented by the retention operator; this API cannot falsely mark it completed')
    request.status=body.status;audit(db,user,'admin.account_request_reviewed',identifier,status=body.status);db.commit()
    return {'id':request.id,'status':request.status}


@router.get('/admin/incidents')
def incidents(user:User=Depends(administrator),db:Session=Depends(session)):
    return [{'id':r.id,'summary':r.summary,'status':r.status,'created_at':r.created_at} for r in db.scalars(select(Incident).order_by(Incident.created_at.desc()).limit(200))]


@router.patch('/admin/incidents/{identifier}')
def resolve_incident(identifier:str,body:ReviewInput,user:User=Depends(administrator),db:Session=Depends(session)):
    item=db.get(Incident,identifier)
    if not item: raise HTTPException(404,'Incident not found')
    item.status=body.status;audit(db,user,'admin.incident_reviewed',identifier,status=body.status);db.commit()
    return {'id':item.id,'status':item.status}


@router.get('/admin/audit')
def audit_events(user:User=Depends(administrator),db:Session=Depends(session)):
    return [{'id':e.id,'actor_id':e.actor_id,'action':e.action,'resource_id':e.resource_id,'details':e.details,'at':e.at} for e in db.scalars(select(AuditLog).order_by(AuditLog.at.desc()).limit(500))]


@router.get('/ready')
def ready(db:Session=Depends(session)):
    from fastapi.responses import JSONResponse
    cfg=settings();database=False
    try: db.execute(text('SELECT 1'));database=True
    except Exception: db.rollback()
    auth=bool(cfg.supabase_url.startswith('https://') and cfg.supabase_publishable_key)
    approved_policies=bool(cfg.terms_version and cfg.terms_text and cfg.privacy_version and cfg.privacy_text)
    api_ready=database and auth and approved_policies
    return JSONResponse(status_code=200 if api_ready else 503,content={'api_ready':api_ready,'database_ready':database,'auth_configured':auth,
                        'policies_configured':approved_policies,'scientific_ready':frozen.adapter is not None,'environment':cfg.environment})
