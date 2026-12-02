from typing import Literal
from itertools import permutations
from pydantic import Field
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .db import session,Study,TaskPackage,ParticipantIdentity,Enrollment,AuditLog,now
from .auth import researcher,administrator,User
from .schemas import Strict,Name
from .science import frozen,digest
from .access import audit

router=APIRouter()
SEQUENCES=[''.join(p) for p in permutations('ABC')]


def enrollment_query(user):
    return select(Enrollment).join(ParticipantIdentity,ParticipantIdentity.enrollment_id==Enrollment.id).where(ParticipantIdentity.user_id==user.id)


def validate_instrument(data):
    try:
        items=data['sus']['en']
        if not data['version'] or not data['approved_by'] or not data['source'] or len(items)!=10 or not all(isinstance(q,str) and 5<=len(q)<=1000 for q in items): raise ValueError()
        return {'version':str(data['version']),'approved_by':str(data['approved_by']),'source':str(data['source']),'sus':{'en':items}}
    except (KeyError,TypeError,ValueError): raise HTTPException(422,'An approved English SUS instrument with ten items, version and source is required') from None


class StudyInput(Strict):
    name: Name
    protocol_version: str = Field(min_length=1,max_length=100)
    consent_version: str = Field(min_length=1,max_length=100)
    consent_text: str = Field(min_length=50,max_length=32000)
    instrument: dict


class PublishInput(Strict):
    approval_reference: str = Field(min_length=10,max_length=1000)


@router.get('/research/studies')
def studies(user:User=Depends(researcher),db:Session=Depends(session)):
    return [{'id':s.id,'name':s.name,'status':s.status,'protocol_version':s.protocol_version,'approval_reference':s.approval_reference,
             'consent_version':s.consent_version,'instrument_version':s.instrument.get('version'),'engine_fingerprint':s.engine_fingerprint} for s in db.scalars(select(Study).order_by(Study.created_at.desc()))]


@router.post('/research/studies',status_code=201)
def draft_study(body:StudyInput,user:User=Depends(researcher),db:Session=Depends(session)):
    instrument=validate_instrument(body.instrument)
    study=Study(**body.model_dump(exclude={'instrument'}),instrument=instrument,status='draft')
    db.add(study);db.flush();audit(db,user,'study.drafted',study.id,protocol_version=study.protocol_version);db.commit()
    return {'id':study.id,'status':study.status}


@router.post('/research/studies/{identifier}/publish')
def publish_study(identifier:str,body:PublishInput,user:User=Depends(administrator),db:Session=Depends(session)):
    study=db.scalar(select(Study).where(Study.id==identifier).with_for_update())
    if not study: raise HTTPException(404,'Study not found')
    if study.status!='draft': raise HTTPException(409,'Only a draft study can be published; published protocols are immutable')
    artifact=frozen.verified_artifact('study-packages.json')
    if artifact.get('protocol_version')!=study.protocol_version or artifact.get('instrument_version')!=study.instrument['version']:
        raise HTTPException(409,'Frozen protocol or instrument version does not match the study')
    packages={};pending=[]
    try:
        for source in artifact['packages']:
            snapshot={'input':source['input'],'recommendations':frozen.validate(source['recommendations']),'engine_fingerprint':frozen.fingerprint}
            if not snapshot['recommendations'] or digest(snapshot)!=source['recommendation_signature_sha256']: raise ValueError()
            key=source['scientific_id']
            if key in packages or not isinstance(source['instruction'],str) or not 1<=len(source['instruction'])<=8000: raise ValueError()
            item=TaskPackage(study_id=study.id,scientific_id=key,instruction=source['instruction'],snapshot=snapshot,identity=digest(snapshot))
            packages[key]=item;pending.append(item)
        sequences=artifact['sequences']
        if set(sequences)!=set(SEQUENCES): raise ValueError()
        for sequence,keys in sequences.items():
            if len(keys)!=3 or any(k not in packages for k in keys): raise ValueError()
            # Fail closed if an unapproved plan changes recommendation identity between conditions.
            if len({packages[k].identity for k in keys})!=1: raise ValueError()
    except (KeyError,TypeError,ValueError): raise HTTPException(409,'Frozen task plan or signature is invalid; scientific review is required') from None
    db.add_all(pending);db.flush()
    study.plan={key:[packages[k].id for k in values] for key,values in sequences.items()}
    study.plan_hash=digest(study.plan);study.engine_fingerprint=frozen.fingerprint
    study.status='published';study.approval_reference=body.approval_reference
    audit(db,user,'study.published',study.id,plan_hash=study.plan_hash,engine_fingerprint=study.engine_fingerprint);db.commit()
    return {'id':study.id,'status':study.status,'plan_hash':study.plan_hash}


@router.post('/research/studies/{identifier}/close',status_code=204)
def close_study(identifier:str,user:User=Depends(administrator),db:Session=Depends(session)):
    study=db.get(Study,identifier)
    if not study: raise HTTPException(404,'Study not found')
    study.status='closed';audit(db,user,'study.closed',identifier);db.commit()


@router.get('/research/variable-dictionary')
def variable_dictionary(user:User=Depends(researcher)):
    return {'schema_version':2,'privacy':'Longitudinal records are pseudonymized, not certified irreversibly anonymous.',
            'variables':{'participant':'Study-scoped HMAC pseudonym; identity mapping excluded','sequence':'ABC/ACB/BAC/BCA/CAB/CBA',
                         'period':'1..3','condition':'Server-assigned A/B/C','duration_seconds':'Server elapsed time excluding explicit paused intervals',
                         'evaluation.confidence':'1..7; approved instrument wording/version governs interpretation',
                         'evaluation.trust':'1..7','evaluation.understanding':'1..7','evaluation.usefulness':'1..7','evaluation.actionability':'1..7',
                         'evaluation.mental_effort':'1..7','evaluation.completed':'Self-reported task completion, not objectively adjudicated',
                         'evaluation.sus':'Ten 1..5 responses in canonical alternating order, final period only',
                         'sus_score':'0..100 SUS score, not a percentage','interaction_count':'Deduplicated allowlisted interaction count',
                         'instrument_version':'Approved instrument version recorded with the trial','study_id':'Published protocol cohort identifier'}}
