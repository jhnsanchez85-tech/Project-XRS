from fastapi import HTTPException
from sqlalchemy import select
from .db import Project, Scenario, ScenarioVersion, DecisionRun
from .schemas import ProjectInput
from .science import digest


def own_project(db,user,identifier):
    item=db.scalar(select(Project).where(Project.id==identifier,Project.owner_id==user.id))
    if item is None: raise HTTPException(404,'Project not found')
    return item


def own_scenario(db,user,identifier):
    item=db.get(Scenario,identifier)
    if item is None: raise HTTPException(404,'Scenario not found')
    own_project(db,user,item.project_id)
    return item


def own_version(db,user,identifier):
    item=db.get(ScenarioVersion,identifier)
    if item is None: raise HTTPException(404,'Scenario version not found')
    scenario=own_scenario(db,user,item.scenario_id)
    return item,scenario


def own_run(db,user,identifier):
    item=db.scalar(select(DecisionRun).where(DecisionRun.id==identifier,DecisionRun.owner_id==user.id))
    if item is None: raise HTTPException(404,'Decision run not found')
    return item


def project_fields(item):
    return {name:getattr(item,name) for name in ProjectInput.model_fields}


def project_payload(item):
    return {'id':item.id,**project_fields(item),'status':item.status,'created_at':item.created_at,'updated_at':item.updated_at}


def scenario_payload(item):
    return {'name':item.name,'context':item.context,'risks':item.risks,'constraints':item.constraints}


def add_version(db,scenario):
    payload=scenario_payload(scenario)
    version=ScenarioVersion(scenario_id=scenario.id,number=scenario.current_version,payload=payload,payload_hash=digest(payload))
    db.add(version);db.flush()
    return version


def audit(db,user,action,identifier=None,**details):
    from .db import AuditLog
    db.add(AuditLog(actor_id=user.id,action=action,resource_id=identifier,details=details))
