from datetime import timedelta,timezone
from time import perf_counter
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import csv
import io
import json
import hashlib
from fastapi import APIRouter,Depends,HTTPException,UploadFile
from fastapi.responses import Response
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from .db import session,Profile,Project,Scenario,ScenarioVersion,DecisionRun,Decision,ImportBatch,AccountRequest,Enrollment,now
from .auth import current_user,User
from .schemas import ProjectInput,ProjectImportInput,ImportConfirmation,ScenarioInput,ProfileInput,RunInput,DecisionInput
from .access import own_project,own_scenario,own_version,own_run,project_payload,project_fields,scenario_payload,add_version,audit
from .imports import parse_projects,MAX_BYTES
from .science import frozen,present,digest,ScienceUnavailable

router=APIRouter()


@router.patch('/me')
def update_profile(body:ProfileInput,user:User=Depends(current_user),db:Session=Depends(session)):
    try: ZoneInfo(body.timezone)
    except (ZoneInfoNotFoundError,ValueError): raise HTTPException(422,'Use a valid IANA time zone') from None
    profile=db.get(Profile,user.id)
    profile.display_name=body.display_name
    profile.preferences={'compact_view':body.compact_view,'timezone':body.timezone,'language':'en'}
    audit(db,user,'profile.updated',user.id)
    db.commit()
    return {'display_name':profile.display_name,'preferences':profile.preferences}


@router.post('/me/deletion-requests',status_code=201)
def request_deletion(user:User=Depends(current_user),db:Session=Depends(session)):
    db.scalar(select(Profile).where(Profile.id==user.id).with_for_update())
    existing=db.scalar(select(AccountRequest).where(AccountRequest.user_id==user.id,AccountRequest.status=='requested'))
    if not existing:
        existing=AccountRequest(user_id=user.id);db.add(existing);db.flush()
        audit(db,user,'account.deletion_requested',existing.id);db.commit()
    return {'id':existing.id,'status':existing.status,'message':'Request received. An administrator must apply the approved retention policy before deleting the account.'}


@router.get('/projects/{identifier}')
def project_detail(identifier:str,user:User=Depends(current_user),db:Session=Depends(session)):
    return project_payload(own_project(db,user,identifier))


@router.patch('/projects/{identifier}/status')
def project_status(identifier:str,status:str,user:User=Depends(current_user),db:Session=Depends(session)):
    if status not in ('active','archived'): raise HTTPException(422,'Status must be active or archived')
    project=own_project(db,user,identifier);project.status=status;project.updated_at=now()
    audit(db,user,'project.'+status,identifier);db.commit()
    return project_payload(project)


@router.put('/scenarios/{identifier}')
def edit_scenario(identifier:str,body:ScenarioInput,user:User=Depends(current_user),db:Session=Depends(session)):
    scenario=own_scenario(db,user,identifier)
    scenario=db.scalar(select(Scenario).where(Scenario.id==identifier).with_for_update().execution_options(populate_existing=True))
    if own_project(db,user,scenario.project_id).status!='active': raise HTTPException(409,'Restore the archived project before editing')
    if len(json.dumps(body.model_dump()))>32000: raise HTTPException(422,'Scenario exceeds 32 KB')
    for key,value in body.model_dump().items(): setattr(scenario,key,value)
    scenario.current_version+=1
    version=add_version(db,scenario)
    audit(db,user,'scenario.version_created',version.id,number=version.number);db.commit()
    return {'id':scenario.id,'version_id':version.id,'version':version.number,**scenario_payload(scenario)}


@router.get('/scenarios/{identifier}/versions')
def versions(identifier:str,user:User=Depends(current_user),db:Session=Depends(session)):
    scenario=own_scenario(db,user,identifier)
    # Transitional backfill for a pre-migration scenario without any version.
    if not db.scalar(select(ScenarioVersion.id).where(ScenarioVersion.scenario_id==identifier).limit(1)):
        add_version(db,scenario);db.commit()
    return [{'id':v.id,'number':v.number,'payload':v.payload,'hash':v.payload_hash,'created_at':v.created_at}
            for v in db.scalars(select(ScenarioVersion).where(ScenarioVersion.scenario_id==identifier).order_by(ScenarioVersion.number.desc()))]


def run_payload(run):
    return {'id':run.id,'version_id':run.version_id,'status':run.status,'engine_fingerprint':run.engine_fingerprint,
            'identity':run.identity,'recommendations':present(run.results or [],'C') if run.status=='completed' else [],
            'failure_code':run.failure_code,'created_at':run.created_at,'completed_at':run.completed_at,
            'timings':{'ranking_seconds':run.ranking_seconds,'total_seconds':run.total_seconds},
            'limits':'Scores are engine-specific ranking values, not probabilities. Counterfactuals describe model sensitivity, not causal effects. Assess operational feasibility independently.'}


@router.post('/runs',status_code=201)
def create_run(body:RunInput,user:User=Depends(current_user),db:Session=Depends(session)):
    if user.role not in ('platform_user','researcher','administrator'): raise HTTPException(403,'Participants must use their assigned study tasks')
    db.scalar(select(Profile).where(Profile.id==user.id).with_for_update())
    version,scenario=own_version(db,user,body.version_id)
    request_hash=digest({'version_id':version.id})
    previous=db.scalar(select(DecisionRun).where(DecisionRun.owner_id==user.id,DecisionRun.idempotency_key==body.idempotency_key))
    if previous:
        if previous.request_hash!=request_hash: raise HTTPException(409,'Idempotency key already belongs to a different request')
        return run_payload(previous)
    if own_project(db,user,scenario.project_id).status!='active': raise HTTPException(409,'Restore the archived project before evaluating')
    if digest(version.payload)!=version.payload_hash: raise HTTPException(409,'Scenario integrity check failed')
    run=DecisionRun(owner_id=user.id,version_id=version.id,idempotency_key=body.idempotency_key,request_hash=request_hash,status='processing')
    db.add(run);db.flush();start=perf_counter()
    try:
        ranking_start=perf_counter();results=frozen.recommend(version.payload)
        run.ranking_seconds=perf_counter()-ranking_start
        run.results=results;run.engine_fingerprint=frozen.fingerprint
        run.identity=digest({'input_hash':version.payload_hash,'engine':run.engine_fingerprint,'recommendations':results})
        run.status='completed'
    except ScienceUnavailable:
        run.status='failed';run.failure_code='ENGINE_UNAVAILABLE'
    run.total_seconds=perf_counter()-start;run.completed_at=now()
    audit(db,user,'run.'+run.status,run.id)
    db.commit()
    # Failure is an explicit persisted run, never a successful recommendation.
    return run_payload(run)


@router.get('/runs/{identifier}')
def run_detail(identifier:str,user:User=Depends(current_user),db:Session=Depends(session)):
    if user.role=='participant': raise HTTPException(403,'Use the assigned study task')
    run=own_run(db,user,identifier)
    version,scenario=own_version(db,user,run.version_id)
    if run.status=='completed':
        expected=digest({'input_hash':version.payload_hash,'engine':run.engine_fingerprint,'recommendations':run.results})
        if expected!=run.identity: raise HTTPException(409,'Stored result integrity check failed')
    decision=db.scalar(select(Decision).where(Decision.run_id==run.id))
    return {**run_payload(run),'project_id':scenario.project_id,'scenario_id':scenario.id,'decision':{'action_id':decision.action_id,'justification':decision.justification,'created_at':decision.created_at} if decision else None}


@router.get('/projects/{identifier}/runs')
def history(identifier:str,user:User=Depends(current_user),db:Session=Depends(session)):
    own_project(db,user,identifier)
    if user.role=='participant': raise HTTPException(403,'Use the assigned study task')
    return [run_payload(run) for run in db.scalars(select(DecisionRun).join(ScenarioVersion).join(Scenario)
            .where(Scenario.project_id==identifier,DecisionRun.owner_id==user.id).order_by(DecisionRun.created_at.desc()))]


@router.post('/runs/{identifier}/decision',status_code=201)
def record_decision(identifier:str,body:DecisionInput,user:User=Depends(current_user),db:Session=Depends(session)):
    if user.role=='participant': raise HTTPException(403,'Use the assigned study task')
    run=own_run(db,user,identifier)
    db.scalar(select(DecisionRun).where(DecisionRun.id==identifier).with_for_update())
    if run.status!='completed' or body.action_id not in {r['id'] for r in run.results or []}: raise HTTPException(422,'Select an action from this completed recommendation run')
    version,_=own_version(db,user,run.version_id)
    if digest({'input_hash':version.payload_hash,'engine':run.engine_fingerprint,'recommendations':run.results})!=run.identity: raise HTTPException(409,'Stored result integrity check failed')
    previous=db.scalar(select(Decision).where(Decision.run_id==identifier))
    if previous:
        if previous.action_id!=body.action_id or previous.justification!=body.justification: raise HTTPException(409,'A decision has already been recorded for this run')
        return {'id':previous.id}
    decision=Decision(run_id=identifier,**body.model_dump());db.add(decision);db.flush()
    audit(db,user,'decision.recorded',decision.id);db.commit()
    return {'id':decision.id}


@router.get('/projects/{identifier}/export')
def export_project(identifier:str,user:User=Depends(current_user),db:Session=Depends(session)):
    project=own_project(db,user,identifier)
    if user.role=='participant': raise HTTPException(403,'Participant exports require the study retention procedure')
    scenarios=db.scalars(select(Scenario).where(Scenario.project_id==identifier)).all()
    data={'schema_version':1,'project':project_payload(project),'scenarios':[],'runs':[]}
    for scenario in scenarios:
        data['scenarios'].append({'id':scenario.id,'versions':versions(scenario.id,user,db)})
    for run in db.scalars(select(DecisionRun).join(ScenarioVersion).join(Scenario).where(Scenario.project_id==identifier,DecisionRun.owner_id==user.id)):
        data['runs'].append(run_detail(run.id,user,db))
    audit(db,user,'project.exported',identifier);db.commit()
    return Response(json.dumps(data,default=str),media_type='application/json',headers={'Content-Disposition':'attachment; filename=projectxrs-project.json'})


@router.get('/imports/template')
def import_template(format:str='csv',user:User=Depends(current_user)):
    row={'name':'Fictional software delivery project','description':'Synthetic example. Replace this row with your project.',
         'project_type':'Software','phase':'Planning','objectives':'Deliver a test milestone',
         'responsible':'Test team','start_date':'2026-01-01','end_date':'2026-12-31',
         'status':'active','operational_constraints':'{"budget":"Synthetic limit"}'}
    if format=='json': return Response(json.dumps([{**row,'operational_constraints':json.loads(row['operational_constraints'])}],indent=2),media_type='application/json',headers={'Content-Disposition':'attachment; filename=projectxrs-template.json'})
    if format=='xlsx':
        from openpyxl import Workbook
        workbook=Workbook();workbook.active.append(list(row));workbook.active.append(list(row.values()));out=io.BytesIO();workbook.save(out);workbook.close()
        return Response(out.getvalue(),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename=projectxrs-template.xlsx'})
    if format!='csv': raise HTTPException(422,'Use csv, xlsx or json')
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=list(row));writer.writeheader();writer.writerow(row)
    return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=projectxrs-template.csv'})


@router.post('/imports/preview',status_code=201)
@router.post('/imports',status_code=201,include_in_schema=False)
async def preview_import(file:UploadFile,user:User=Depends(current_user),db:Session=Depends(session)):
    content=await file.read(MAX_BYTES+1);await file.close()
    rows=parse_projects(file.filename or '',content)
    sha=hashlib.sha256(content).hexdigest()
    db.scalar(select(Profile).where(Profile.id==user.id).with_for_update())
    batch=db.scalar(select(ImportBatch).where(ImportBatch.owner_id==user.id,ImportBatch.file_hash==sha))
    if not batch:
        batch=ImportBatch(owner_id=user.id,file_hash=sha,file_format=(file.filename or '').rsplit('.',1)[-1].lower(),
                          rows=[row.model_dump(mode='json') for row in rows],expires_at=now()+timedelta(hours=24))
        db.add(batch);db.flush();audit(db,user,'import.previewed',batch.id,row_count=len(rows));db.commit()
    elif batch.status=='preview':
        expires=batch.expires_at if batch.expires_at.tzinfo else batch.expires_at.replace(tzinfo=timezone.utc)
        if now()>expires:
            batch.rows=[row.model_dump(mode='json') for row in rows];batch.expires_at=now()+timedelta(hours=24)
            audit(db,user,'import.preview_refreshed',batch.id,row_count=len(rows));db.commit()
    return {'id':batch.id,'status':batch.status,'rows':batch.rows,'expires_at':batch.expires_at,
            'conflicts':import_conflicts(batch.rows,user,db),'already_imported':batch.status=='confirmed'}


def import_conflicts(rows,user,db):
    projects=list(db.scalars(select(Project).where(Project.owner_id==user.id)))
    hashes={p.content_hash or digest(ProjectInput.model_validate(project_fields(p)).model_dump(mode='json')) for p in projects}
    names={p.name.casefold() for p in projects}
    conflicts=[]
    for index,row in enumerate(rows,1):
        body=ProjectImportInput.model_validate(row)
        sha=digest(body.model_dump(mode='json',exclude={'status'}))
        kind='exact_duplicate' if sha in hashes else 'same_name' if body.name.casefold() in names else None
        if kind: conflicts.append({'row':index,'kind':kind,'message':
            'Identical project content already exists or repeats in this file; it will be skipped.' if kind=='exact_duplicate' else
            'A different project has this name. Skip this row, or explicitly keep it as a separate project.'})
        hashes.add(sha);names.add(body.name.casefold())
    return conflicts


@router.post('/imports/{identifier}/confirm')
def confirm_import(identifier:str,body:ImportConfirmation|None=None,user:User=Depends(current_user),db:Session=Depends(session)):
    db.scalar(select(Profile).where(Profile.id==user.id).with_for_update())
    batch=db.scalar(select(ImportBatch).where(ImportBatch.id==identifier,ImportBatch.owner_id==user.id).with_for_update())
    if not batch: raise HTTPException(404,'Import preview not found')
    if batch.status=='confirmed': return {'project_ids':batch.project_ids,'imported':0,'already_imported':True}
    expires=batch.expires_at if batch.expires_at.tzinfo else batch.expires_at.replace(tzinfo=timezone.utc)
    if now()>expires: raise HTTPException(409,'Preview expired. Upload the file again to review it')
    # Validate every row before creating anything, including previews stored before a schema update.
    validated=[ProjectImportInput.model_validate(row) for row in batch.rows]
    selection=body or ImportConfirmation()
    selected=set(selection.selected_rows) if selection.selected_rows is not None else set(range(1,len(validated)+1))
    allowed=set(selection.allow_name_conflicts)
    if not selected.issubset(set(range(1,len(validated)+1))) or not allowed.issubset(selected):
        raise HTTPException(422,'Select only rows shown in this preview.')
    conflicts=import_conflicts(batch.rows,user,db)
    unresolved=[c['row'] for c in conflicts if c['kind']=='same_name' and c['row'] in selected and c['row'] not in allowed]
    if unresolved: raise HTTPException(409,'Resolve same-name conflicts before confirming: rows '+', '.join(map(str,unresolved)))
    existing={p.content_hash or digest(ProjectInput.model_validate(project_fields(p)).model_dump(mode='json')):p.id
              for p in db.scalars(select(Project).where(Project.owner_id==user.id))}
    ids=[];added=0
    for index,project_body in enumerate(validated,1):
        if index not in selected: continue
        sha=digest(project_body.model_dump(mode='json',exclude={'status'}))
        identifier=existing.get(sha)
        if not identifier:
            item=Project(owner_id=user.id,content_hash=sha,**project_body.model_dump());db.add(item);db.flush()
            identifier=item.id;existing[sha]=identifier;added+=1
        ids.append(identifier)
    batch.project_ids=ids;batch.status='confirmed';audit(db,user,'import.confirmed',batch.id,imported=added,duplicates=len(ids)-added)
    db.commit()
    duplicates=sum(c['kind']=='exact_duplicate' for c in conflicts)
    return {'project_ids':ids,'imported':added,'duplicates':duplicates,
            'skipped':max(0,len(validated)-added-duplicates),'already_imported':False}
