from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4
import logging
from datetime import timezone
import hashlib
import hmac
import io
import json
from itertools import permutations
from fastapi import FastAPI, APIRouter, Depends, HTTPException, UploadFile, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func, text, delete
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from .config import settings
from .db import session, Project, Scenario, Enrollment, Trial, Event, Profile, ScenarioVersion, DecisionRun, ConsentRecord, Study, TaskPackage, ParticipantIdentity, now
from .auth import current_user, researcher, User
from .schemas import ProjectInput, ScenarioInput, Consent, StartTrial, Evaluation, EventInput
from .imports import parse_projects, MAX_BYTES
from .science import frozen, present, digest, ScienceUnavailable
from .deposited import ScienceInputError
from .instruments import instruments
from .research import enrollment_query
from .limits import BodyLimitMiddleware

request_logger=logging.getLogger('projectxrs.requests')
if not request_logger.handlers:
    request_logger.addHandler(logging.StreamHandler())
request_logger.setLevel(logging.INFO)
request_logger.propagate=False


@asynccontextmanager
async def lifespan(app):
    frozen.load()
    yield


app = FastAPI(title='ProjectXRS', version='0.2.0', lifespan=lifespan)
api_router = APIRouter()
app.add_middleware(BodyLimitMiddleware)
from .anonymous_limit import AnonymousLimitMiddleware
app.add_middleware(AnonymousLimitMiddleware)
allowed_origins=[settings().frontend_origin]
if settings().environment=='development' and settings().frontend_origin in ('http://localhost:3000','http://127.0.0.1:3000'):
    allowed_origins=['http://localhost:3000','http://127.0.0.1:3000']
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins,
                   allow_credentials=False, allow_methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
                   allow_headers=['Authorization', 'Content-Type'])


@app.middleware('http')
async def security_headers(request: Request, call_next):
    started=perf_counter();request_id=str(uuid4())
    request.state.request_id=request_id
    response = await call_next(request)
    elapsed=(perf_counter()-started)*1000
    response.headers['X-Request-ID']=request_id
    response.headers['Server-Timing']=f'api;dur={elapsed:.2f}'
    route=getattr(request.scope.get('route'),'path','unmatched')
    logging.getLogger('projectxrs.requests').info(json.dumps({'request_id':request_id,'route':route,'method':request.method,'status':response.status_code,'duration_ms':round(elapsed,2)}))
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['X-Frame-Options'] = 'DENY'
    return response


@app.exception_handler(ScienceUnavailable)
async def science_unavailable(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=503, content={'detail': str(exc), 'code': 'ENGINE_UNAVAILABLE'})


@app.exception_handler(ScienceInputError)
async def science_input_invalid(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=422, content={'detail': str(exc), 'code': 'ENGINE_INPUT_INVALID'})


@app.exception_handler(SQLAlchemyError)
async def database_unavailable(request,exc):
    from fastapi.responses import JSONResponse
    logging.getLogger('projectxrs.errors').warning(json.dumps({'request_id':getattr(request.state,'request_id',None),'error_type':type(exc).__name__}))
    return JSONResponse(status_code=503,content={'detail':'Database operation temporarily unavailable. Your request was not completed.','code':'DATABASE_UNAVAILABLE'})


from .access import own_project, own_scenario, scenario_payload, project_payload, add_version, audit


def active_enrollment(db, user):
    query=enrollment_query(user)
    if settings().study_id: query=query.where(Enrollment.study_id==settings().study_id)
    enrollment=db.scalar(query.order_by(Enrollment.consent_at.desc()).with_for_update())
    if not enrollment or enrollment.withdrawn_at:
        raise HTTPException(403,'Active informed consent is required')
    if enrollment.blocked_at: raise HTTPException(409,'Study session blocked after an integrity failure; contact the researcher')
    study=db.get(Study,enrollment.study_id) if enrollment.study_id else None
    if not study or study.status!='published' or enrollment.consent_version!=study.consent_version or enrollment.consent_hash!=digest(study.consent_text):
        raise HTTPException(409,'Approved study or consent version is unavailable')
    if digest(study.plan)!=study.plan_hash:
        enrollment.blocked_at=now();audit(db,user,'study.integrity_failed',enrollment.id);db.commit()
        raise HTTPException(409,'Study plan integrity check failed')
    return enrollment


def require_study(db):
    cfg=settings()
    if not cfg.study_enabled or not cfg.study_id or len(cfg.pseudonym_secret)<32:
        raise HTTPException(503,'Study is closed pending approved protocol and consent configuration')
    study=db.get(Study,cfg.study_id)
    if not study or study.status!='published' or not study.approval_reference or not study.plan or study.plan_hash!=digest(study.plan):
        raise HTTPException(503,'A verified published study is required')
    if frozen.adapter is None or frozen.fingerprint!=study.engine_fingerprint:
        raise ScienceUnavailable(frozen.reason or 'Frozen study engine version mismatch')
    return study


@api_router.get('/health')
def health():
    return {'status': 'ok', 'engine_ready': frozen.adapter is not None, 'engine_version': '2.1' if frozen.adapter else None}


@api_router.get('/me')
def me(user: User = Depends(current_user),db:Session=Depends(session)):
    profile=db.get(Profile,user.id)
    return {'id': user.id, 'role': user.role, 'display_name':profile.display_name, 'preferences':profile.preferences, 'terms_required':bool(settings().terms_version and profile.terms_version!=settings().terms_version),'capabilities': {
        'manage_own_projects': True,
        'standard_recommendations': user.role in ('platform_user', 'researcher', 'administrator'),
        'participate_in_study': user.role == 'participant',
        'research_administration': user.role in ('researcher', 'administrator'),
    }}


@api_router.get('/projects')
def projects(q: str = '', status: str = '', project_type: str = '', phase: str = '', user: User = Depends(current_user), db: Session = Depends(session)):
    query=select(Project).where(Project.owner_id==user.id)
    if len(q)>160: raise HTTPException(422,'Search is limited to 160 characters')
    if q: query=query.where(Project.name.ilike('%'+q.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%',escape='\\'))
    if status:
        if status not in ('active','archived'): raise HTTPException(422,'Unknown project status')
        query=query.where(Project.status==status)
    if project_type: query=query.where(Project.project_type==project_type)
    if phase: query=query.where(Project.phase==phase)
    return [project_payload(p) for p in db.scalars(query.order_by(Project.created_at.desc()).limit(500))]


@api_router.post('/projects', status_code=201)
def create_project(body: ProjectInput, user: User = Depends(current_user), db: Session = Depends(session)):
    project = Project(owner_id=user.id, content_hash=digest(body.model_dump(mode='json')), **body.model_dump())
    db.add(project)
    db.flush();audit(db,user,'project.created',project.id)
    db.commit()
    return project_payload(project)


@api_router.put('/projects/{identifier}')
def edit_project(identifier: str, body: ProjectInput, user: User = Depends(current_user), db: Session = Depends(session)):
    project = own_project(db, user, identifier)
    for key,value in body.model_dump().items(): setattr(project,key,value)
    project.content_hash=digest(body.model_dump(mode='json'))
    project.updated_at=now()
    audit(db,user,'project.updated',identifier)
    db.commit()
    return project_payload(project)


@api_router.delete('/projects/{identifier}', status_code=204)
def remove_project(identifier: str, user: User = Depends(current_user), db: Session = Depends(session)):
    project = own_project(db, user, identifier)
    linked_run = db.scalar(select(DecisionRun.id).join(ScenarioVersion).join(Scenario).where(Scenario.project_id==identifier).limit(1))
    if linked_run: raise HTTPException(409,'Archive projects with decision history instead of deleting them')
    linked = db.scalar(select(Trial.id).join(Scenario, Trial.scenario_id == Scenario.id).where(Scenario.project_id == identifier).limit(1))
    if linked:
        raise HTTPException(409, 'Project is referenced by a study trial; retained for protocol integrity')
    db.execute(delete(Scenario).where(Scenario.project_id == identifier))
    audit(db,user,'project.deleted',identifier)
    db.delete(project)
    db.commit()


@api_router.get('/projects/{identifier}/scenarios')
def scenarios(identifier: str, user: User = Depends(current_user), db: Session = Depends(session)):
    own_project(db, user, identifier)
    return [{'id': s.id, 'version':s.current_version, **scenario_payload(s)} for s in db.scalars(select(Scenario).where(Scenario.project_id == identifier))]


@api_router.post('/projects/{identifier}/scenarios', status_code=201)
def create_scenario(identifier: str, body: ScenarioInput, user: User = Depends(current_user), db: Session = Depends(session)):
    if own_project(db,user,identifier).status!='active': raise HTTPException(409,'Restore the archived project before editing')
    if len(json.dumps(body.model_dump())) > 32000:
        raise HTTPException(422, 'Scenario exceeds 32 KB')
    scenario = Scenario(project_id=identifier, **body.model_dump())
    db.add(scenario);db.flush()
    version=add_version(db,scenario)
    audit(db,user,'scenario.created',scenario.id)
    db.commit()
    return {'id': scenario.id, 'version_id':version.id, 'version':version.number, **scenario_payload(scenario)}


@api_router.post('/scenarios/{identifier}/recommendations')
def recommendations(identifier: str, user: User = Depends(current_user), db: Session = Depends(session)):
    if user.role not in ('platform_user', 'researcher', 'administrator'):
        raise HTTPException(403, 'Participants access recommendations through assigned study trials')
    scenario=own_scenario(db,user,identifier)
    version=db.scalar(select(ScenarioVersion).where(ScenarioVersion.scenario_id==identifier,ScenarioVersion.number==scenario.current_version))
    if version is None: version=add_version(db,scenario)
    if frozen.adapter is None: raise ScienceUnavailable(frozen.reason)
    from .professional import create_run
    from .schemas import RunInput
    from uuid import uuid4
    return create_run(RunInput(version_id=version.id,idempotency_key=str(uuid4())),user,db)


@api_router.get('/study/consent')
def consent_document(db:Session=Depends(session)):
    cfg=settings()
    study=db.get(Study,cfg.study_id) if cfg.study_id else None
    if not study or study.status!='published':
        return {'version':'','text':'','instrument':None,'open':False}
    opened=cfg.study_enabled and frozen.adapter is not None and study.engine_fingerprint==frozen.fingerprint and len(cfg.pseudonym_secret)>=32
    return {'study_id':study.id,'version':study.consent_version,'text':study.consent_text,'instrument':study.instrument,'open':opened}


@api_router.post('/study/consent',status_code=201)
def enroll(body:Consent,user:User=Depends(current_user),db:Session=Depends(session)):
    if user.role!='participant': raise HTTPException(403,'Participant account required')
    study=require_study(db)
    if body.version!=study.consent_version: raise HTTPException(409,'Read the current informed consent document')
    if db.bind.dialect.name=='postgresql': db.execute(text('SELECT pg_advisory_xact_lock(7183021)'))
    db.scalar(select(Study).where(Study.id==study.id).with_for_update())
    if db.scalar(enrollment_query(user).where(Enrollment.study_id==study.id)):
        raise HTTPException(409,'Already enrolled; withdrawn enrollment cannot be silently reactivated')
    count=db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.study_id==study.id))
    if count>=30: raise HTTPException(409,'Initial recruitment target reached')
    sequence=[''.join(p) for p in permutations('ABC')][count%6]
    pseudonym=hmac.new(settings().pseudonym_secret.encode(),f'{study.id}:{user.id}'.encode(),hashlib.sha256).hexdigest()
    enrollment=Enrollment(study_id=study.id,pseudonym=pseudonym,consent_version=body.version,consent_hash=digest(study.consent_text),sequence=sequence)
    db.add(enrollment);db.flush()
    db.add(ParticipantIdentity(enrollment_id=enrollment.id,user_id=user.id,study_id=study.id))
    db.add(ConsentRecord(enrollment_id=enrollment.id,decision='accepted',text_version=body.version,text_hash=enrollment.consent_hash,text_snapshot=study.consent_text))
    audit(db,user,'study.consented',enrollment.id,study_id=study.id);db.commit()
    return {'enrolled':True}


@api_router.get('/study/status')
def study_status(user: User = Depends(current_user), db: Session = Depends(session)):
    query=enrollment_query(user)
    if settings().study_id: query=query.where(Enrollment.study_id==settings().study_id)
    e=db.scalar(query.order_by(Enrollment.consent_at.desc()))
    return {'enrolled':bool(e),'withdrawn':bool(e and e.withdrawn_at),'blocked':bool(e and e.blocked_at),'period':e.period if e else 0,'total_periods':3}


@api_router.delete('/study/consent', status_code=204)
def withdraw(user: User = Depends(current_user), db: Session = Depends(session)):
    # Withdrawal remains available when the study closes or consent wording changes.
    e=db.scalar(enrollment_query(user).order_by(Enrollment.consent_at.desc()).with_for_update())
    if not e:
        raise HTTPException(404, 'Enrollment not found')
    if not e.withdrawn_at:
        e.withdrawn_at=now()
        study=db.get(Study,e.study_id) if e.study_id else None
        db.add(ConsentRecord(enrollment_id=e.id,decision='withdrawn',text_version=e.consent_version,text_hash=e.consent_hash,text_snapshot=study.consent_text if study else ''))
        audit(db,user,'study.withdrawn',e.id)
    db.commit()


@api_router.post('/study/trials')
def start_trial(body:StartTrial,user:User=Depends(current_user),db:Session=Depends(session)):
    require_study(db);enrollment=active_enrollment(db,user)
    if enrollment.period>=3: raise HTTPException(409,'All study periods are complete')
    existing=db.scalar(select(Trial).where(Trial.enrollment_id==enrollment.id,Trial.period==enrollment.period))
    if existing:
        if existing.abandoned_at: raise HTTPException(409,'This task was abandoned; contact the researcher')
        return {'id':existing.id}
    study=db.get(Study,enrollment.study_id)
    package=db.get(TaskPackage,study.plan[enrollment.sequence][enrollment.period])
    if not package or package.study_id!=study.id or digest(package.snapshot)!=package.identity:
        enrollment.blocked_at=now();audit(db,user,'study.integrity_failed',enrollment.id);db.commit()
        raise HTTPException(409,'Frozen task integrity check failed')
    trial=Trial(enrollment_id=enrollment.id,period=enrollment.period,scenario_id=None,package_id=package.id,snapshot=package.snapshot,
                identity=package.identity,instrument_version=study.instrument['version'])
    db.add(trial);db.commit()
    return {'id':trial.id}


def owned_trial(db, user, identifier):
    e = active_enrollment(db, user)
    trial = db.scalar(select(Trial).where(Trial.id == identifier, Trial.enrollment_id == e.id))
    if not trial or trial.period != e.period or trial.completed_at or trial.abandoned_at:
        raise HTTPException(404, 'Active trial not found')
    package=db.get(TaskPackage,trial.package_id) if trial.package_id else None
    if digest(trial.snapshot)!=trial.identity or not package or package.identity!=trial.identity or digest(package.snapshot)!=package.identity:
        e.blocked_at=now();audit(db,user,'study.integrity_failed',e.id);db.commit()
        raise HTTPException(409,'Frozen task integrity check failed')
    return e,trial


@api_router.get('/study/trials/{identifier}')
def trial_view(identifier: str, user: User = Depends(current_user), db: Session = Depends(session)):
    require_study(db)
    e, trial = owned_trial(db, user, identifier)
    condition = e.sequence[e.period]
    package=db.get(TaskPackage,trial.package_id)
    return {'id':trial.id,'period':e.period,'condition':condition,'identity':trial.identity,'instruction':package.instruction,'paused':trial.paused_at is not None,
            'recommendations': present(trial.snapshot['recommendations'], condition)}


@api_router.post('/study/trials/{identifier}/events', status_code=204)
def event(identifier: str, body: EventInput, user: User = Depends(current_user), db: Session = Depends(session)):
    require_study(db)
    e, trial = owned_trial(db, user, identifier)
    if body.name in ('evidence_opened','counterfactual_opened') and e.sequence[e.period] != 'C':
        raise HTTPException(403, 'Interaction unavailable in this condition')
    if trial.paused_at: raise HTTPException(409,'Resume the task before interacting')
    if body.idempotency_key and db.scalar(select(Event.id).where(Event.trial_id==trial.id,Event.idempotency_key==body.idempotency_key)): return
    count = db.scalar(select(func.count()).select_from(Event).where(Event.trial_id == trial.id))
    if count >= 500:
        raise HTTPException(429, 'Trial interaction limit reached')
    db.add(Event(trial_id=trial.id,name=body.name,idempotency_key=body.idempotency_key))
    db.commit()


@api_router.post('/study/trials/{identifier}/evaluation', status_code=204)
def evaluate(identifier: str, body: Evaluation, user: User = Depends(current_user), db: Session = Depends(session)):
    require_study(db)
    e, trial = owned_trial(db, user, identifier)
    if trial.paused_at: raise HTTPException(409,'Resume the task before submitting')
    if (e.period == 2) != (body.sus is not None):
        raise HTTPException(422, 'Ten SUS responses required only in the final period')
    trial.evaluation = body.model_dump()
    trial.completed_at = now()
    e.period += 1
    db.commit()


@api_router.get('/research/summary')
def summary(study_id:str='',user: User = Depends(researcher), db: Session = Depends(session)):
    query=select(Enrollment)
    if study_id: query=query.where(Enrollment.study_id==study_id)
    enrollments = db.scalars(query).all()
    return {'target': 30, 'enrolled': len(enrollments), 'withdrawn': sum(e.withdrawn_at is not None for e in enrollments),
            'completed': sum(e.period == 3 and not e.withdrawn_at for e in enrollments),
            'sequences': {''.join(s): sum(e.sequence == ''.join(s) for e in enrollments) for s in permutations('ABC')},
            'engine_ready': frozen.adapter is not None}


@api_router.get('/research/export')
def export(format:str='json',study_id:str='',user:User=Depends(researcher),db:Session=Depends(session)):
    # Anonymized export: omit identity mapping, project text, scenario data and exact timestamps.
    # This is pseudonymized longitudinal data; treat it as restricted research data.
    rows = db.execute(select(Enrollment, Trial).join(Trial, Trial.enrollment_id == Enrollment.id)
                      .where(Enrollment.withdrawn_at.is_(None),Enrollment.blocked_at.is_(None),Trial.completed_at.is_not(None))).all()
    if study_id: rows=[(e,t) for e,t in rows if e.study_id==study_id]
    if len({e.study_id for e,t in rows})>1 and not study_id: raise HTTPException(409,'Select a study to avoid pooling different protocols')
    data = []
    for e, t in rows:
        if digest(t.snapshot)!=t.identity: raise HTTPException(409,'Result integrity failed; export blocked')
        start = t.started_at.replace(tzinfo=timezone.utc) if t.started_at.tzinfo is None else t.started_at
        finish = t.completed_at.replace(tzinfo=timezone.utc) if t.completed_at.tzinfo is None else t.completed_at
        ratings = dict(t.evaluation)
        sus = ratings.get('sus')
        data.append({'participant': e.pseudonym, 'sequence': e.sequence, 'period': t.period + 1,
                     'condition': e.sequence[t.period], 'duration_seconds': round(max(0,(finish-start).total_seconds()-t.paused_seconds),1),
                     'recommendation_identity':t.identity,'evaluation':ratings,'instrument_version':t.instrument_version,'study_id':e.study_id,
                     'sus_score': sum(v - 1 if i % 2 == 0 else 5 - v for i, v in enumerate(sus)) * 2.5 if sus else None,
                     'interaction_count': db.scalar(select(func.count()).select_from(Event).where(Event.trial_id == t.id))})
    if format not in ('json','csv'): raise HTTPException(422,'Use json or csv')
    if format=='csv':
        import csv
        out=io.StringIO();columns=['participant','study_id','sequence','period','condition','duration_seconds','instrument_version','recommendation_identity','sus_score','interaction_count','evaluation']
        writer=csv.DictWriter(out,fieldnames=columns);writer.writeheader()
        for record in data:
            flat={key:json.dumps(value,separators=(',',':')) if isinstance(value,(dict,list)) else value for key,value in record.items()}
            writer.writerow({key:("'"+str(value) if isinstance(value,str) and value.startswith(('=','+','-','@')) else value) for key,value in flat.items()})
        payload=out.getvalue().encode()
    else: payload=json.dumps({'schema_version':2,'records':data}).encode()
    audit(db,user,'research.exported',None,format=format,sha256=hashlib.sha256(payload).hexdigest(),record_count=len(data));db.commit()
    return StreamingResponse(io.BytesIO(payload),
                             media_type='text/csv' if format=='csv' else 'application/json',headers={'Content-Disposition':f'attachment; filename=projectxrs-research.{format}'})


@api_router.get('/research/export/aggregate')
def aggregate_export(study_id:str='',user: User = Depends(researcher), db: Session = Depends(session)):
    """Identity-free condition aggregates, suppressing groups below five people."""
    rows = db.execute(select(Enrollment, Trial).join(Trial, Trial.enrollment_id == Enrollment.id)
                      .where(Enrollment.withdrawn_at.is_(None),Enrollment.blocked_at.is_(None),Trial.completed_at.is_not(None))).all()
    if study_id: rows=[(e,t) for e,t in rows if e.study_id==study_id]
    if len({e.study_id for e,t in rows})>1 and not study_id: raise HTTPException(409,'Select a study to avoid pooling different protocols')
    if any(digest(t.snapshot)!=t.identity for _,t in rows): raise HTTPException(409,'Result integrity failed; export blocked')
    groups = []
    metrics = ('confidence', 'trust', 'understanding', 'usefulness', 'actionability', 'mental_effort')
    for condition in 'ABC':
        group = [(e, t) for e, t in rows if e.sequence[t.period] == condition]
        if len({e.id for e, _ in group}) < 5:
            continue
        groups.append({'condition': condition, 'participants': len({e.id for e, _ in group}),
                       'mean_ratings': {metric: round(sum(t.evaluation[metric] for _, t in group) / len(group), 2) for metric in metrics},
                       'task_completion_rate': round(sum(bool(t.evaluation['completed']) for _, t in group) / len(group), 3)})
    # SUS is collected once after all periods; it must not be attributed to one condition.
    sus_by_participant={e.id:t.evaluation['sus'] for e,t in rows if t.period==2 and len(t.evaluation.get('sus') or [])==10}
    usability=None
    if len(sus_by_participant)>=5:
        scores=[sum(v-1 if i%2==0 else 5-v for i,v in enumerate(values))*2.5 for values in sus_by_participant.values()]
        usability={'participants':len(scores),'mean_sus_score':round(sum(scores)/len(scores),2),'scope':'Overall after all three conditions; not condition-specific'}
    payload = {'schema_version': 2, 'minimum_group_size': 5, 'grouping': 'condition', 'groups': groups,'usability':usability}
    encoded=json.dumps(payload).encode()
    audit(db,user,'research.aggregate_exported',None,sha256=hashlib.sha256(encoded).hexdigest(),group_count=len(groups));db.commit()
    return StreamingResponse(io.BytesIO(encoded),media_type='application/json',
                             headers={'Content-Disposition': 'attachment; filename=projectxrs-aggregate.json'})


@api_router.post('/study/trials/{identifier}/pause',status_code=204)
def pause_trial(identifier:str,user:User=Depends(current_user),db:Session=Depends(session)):
    require_study(db);_,trial=owned_trial(db,user,identifier)
    if trial.paused_at is None: trial.paused_at=now();db.commit()


@api_router.post('/study/trials/{identifier}/resume',status_code=204)
def resume_trial(identifier:str,user:User=Depends(current_user),db:Session=Depends(session)):
    require_study(db);_,trial=owned_trial(db,user,identifier)
    if trial.paused_at:
        paused=trial.paused_at if trial.paused_at.tzinfo else trial.paused_at.replace(tzinfo=timezone.utc)
        trial.paused_seconds+=max(0,(now()-paused).total_seconds());trial.paused_at=None;db.commit()


@api_router.post('/study/trials/{identifier}/abandon',status_code=204)
def abandon_trial(identifier:str,user:User=Depends(current_user),db:Session=Depends(session)):
    require_study(db);_,trial=owned_trial(db,user,identifier)
    trial.abandoned_at=now();audit(db,user,'study.task_abandoned',trial.id);db.commit()


from .professional import router as professional_router
api_router.include_router(professional_router)
from .administration import router as administration_router
api_router.include_router(administration_router)
from .research import router as research_router
api_router.include_router(research_router)
# Versioned OpenAPI contract; unversioned routes are compatibility aliases only.
app.include_router(api_router, prefix='/v1')
app.include_router(api_router, include_in_schema=False)
