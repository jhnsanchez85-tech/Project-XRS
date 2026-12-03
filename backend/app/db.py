from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import create_engine, String, DateTime, ForeignKey, JSON, UniqueConstraint, Integer, Date, Boolean, Float
from sqlalchemy.orm import Session as ORMSession
from sqlalchemy import event, text
from datetime import date
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from .config import settings


def now():
    return datetime.now(timezone.utc)


def uid():
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class Profile(Base):
    __tablename__ = 'profiles'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    role: Mapped[str] = mapped_column(String(20), default='platform_user')
    display_name: Mapped[str] = mapped_column(String(160), default='')
    preferences: Mapped[dict] = mapped_column(JSON, default=dict)
    terms_version: Mapped[str] = mapped_column(String(100), default='')
    terms_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    session_not_before: Mapped[int] = mapped_column(Integer, default=0)


class Project(Base):
    __tablename__ = 'projects'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    owner_id: Mapped[str] = mapped_column(ForeignKey('profiles.id'), index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(String(4000), default='')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    status: Mapped[str] = mapped_column(String(20), default='active', index=True)
    project_type: Mapped[str] = mapped_column(String(80), default='')
    phase: Mapped[str] = mapped_column(String(80), default='')
    objectives: Mapped[str] = mapped_column(String(4000), default='')
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    responsible: Mapped[str] = mapped_column(String(160), default='')
    operational_constraints: Mapped[dict] = mapped_column(JSON, default=dict)
    content_hash: Mapped[str | None] = mapped_column(String(64), index=True)


class Scenario(Base):
    __tablename__ = 'scenarios'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey('projects.id', ondelete='CASCADE'), index=True)
    name: Mapped[str] = mapped_column(String(160))
    context: Mapped[dict] = mapped_column(JSON)
    risks: Mapped[list] = mapped_column(JSON)
    constraints: Mapped[dict] = mapped_column(JSON)
    current_version: Mapped[int] = mapped_column(Integer, default=1)


class ScenarioVersion(Base):
    __tablename__ = 'scenario_versions'
    __table_args__ = (UniqueConstraint('scenario_id', 'number'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    scenario_id: Mapped[str] = mapped_column(ForeignKey('scenarios.id', ondelete='CASCADE'), index=True)
    number: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSON)
    payload_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DecisionRun(Base):
    __tablename__ = 'decision_runs'
    __table_args__ = (UniqueConstraint('owner_id','idempotency_key'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    owner_id: Mapped[str] = mapped_column(ForeignKey('profiles.id'), index=True)
    version_id: Mapped[str] = mapped_column(ForeignKey('scenario_versions.id'), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(100))
    request_hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default='requested')
    engine_fingerprint: Mapped[str | None] = mapped_column(String(64))
    results: Mapped[list | None] = mapped_column(JSON)
    identity: Mapped[str | None] = mapped_column(String(64))
    failure_code: Mapped[str | None] = mapped_column(String(40))
    ranking_seconds: Mapped[float | None] = mapped_column(Float)
    total_seconds: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Decision(Base):
    __tablename__ = 'decisions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    run_id: Mapped[str] = mapped_column(ForeignKey('decision_runs.id'), unique=True)
    action_id: Mapped[str] = mapped_column(String(160))
    justification: Mapped[str] = mapped_column(String(2000), default='')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ImportBatch(Base):
    __tablename__ = 'import_batches'
    __table_args__ = (UniqueConstraint('owner_id','file_hash'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    owner_id: Mapped[str] = mapped_column(ForeignKey('profiles.id'), index=True)
    file_hash: Mapped[str] = mapped_column(String(64))
    file_format: Mapped[str] = mapped_column(String(10))
    rows: Mapped[list] = mapped_column(JSON)
    project_ids: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(20), default='preview')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AuditLog(Base):
    __tablename__ = 'audit_log'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    actor_id: Mapped[str] = mapped_column(ForeignKey('profiles.id'), index=True)
    action: Mapped[str] = mapped_column(String(80))
    resource_id: Mapped[str | None] = mapped_column(String(100))
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AccountRequest(Base):
    __tablename__ = 'account_requests'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey('profiles.id'), index=True)
    status: Mapped[str] = mapped_column(String(40), default='requested')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Incident(Base):
    __tablename__ = 'incidents'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey('profiles.id'))
    summary: Mapped[str] = mapped_column(String(2000))
    status: Mapped[str] = mapped_column(String(20), default='open')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class TermsAcceptance(Base):
    __tablename__ = 'terms_acceptances'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey('profiles.id'))
    version: Mapped[str] = mapped_column(String(100))
    text_hash: Mapped[str] = mapped_column(String(64))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class RateBucket(Base):
    __tablename__ = 'rate_buckets'
    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    window: Mapped[int] = mapped_column(Integer, index=True)


class Study(Base):
    __tablename__ = 'studies'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(160))
    protocol_version: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default='draft')
    approval_reference: Mapped[str] = mapped_column(String(1000), default='')
    consent_version: Mapped[str] = mapped_column(String(100))
    consent_text: Mapped[str] = mapped_column(String(32000))
    instrument: Mapped[dict] = mapped_column(JSON)
    engine_fingerprint: Mapped[str | None] = mapped_column(String(64))
    plan: Mapped[dict] = mapped_column(JSON, default=dict)
    plan_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class TaskPackage(Base):
    __tablename__ = 'task_packages'
    __table_args__ = (UniqueConstraint('study_id','scientific_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    study_id: Mapped[str] = mapped_column(ForeignKey('studies.id'))
    scientific_id: Mapped[str] = mapped_column(String(160))
    instruction: Mapped[str] = mapped_column(String(8000))
    snapshot: Mapped[dict] = mapped_column(JSON)
    identity: Mapped[str] = mapped_column(String(64))


class Enrollment(Base):
    __tablename__ = 'enrollments'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    pseudonym: Mapped[str] = mapped_column(String(64), unique=True)
    consent_version: Mapped[str] = mapped_column(String(100))
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sequence: Mapped[str] = mapped_column(String(3))
    period: Mapped[int] = mapped_column(Integer, default=0)
    study_id: Mapped[str | None] = mapped_column(ForeignKey('studies.id'), index=True)
    blocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consent_hash: Mapped[str] = mapped_column(String(64), default='')


class ParticipantIdentity(Base):
    __tablename__ = 'participant_links'
    __table_args__ = (UniqueConstraint('user_id','study_id'), {'schema':'private_identity'})
    enrollment_id: Mapped[str] = mapped_column(ForeignKey('enrollments.id'), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('profiles.id'), index=True)
    study_id: Mapped[str | None] = mapped_column(ForeignKey('studies.id'))


class Trial(Base):
    __tablename__ = 'trials'
    __table_args__ = (UniqueConstraint('enrollment_id', 'period'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    enrollment_id: Mapped[str] = mapped_column(ForeignKey('enrollments.id'))
    period: Mapped[int] = mapped_column(Integer)
    scenario_id: Mapped[str | None] = mapped_column(ForeignKey('scenarios.id'))
    # Private, immutable server snapshot. Never returned directly.
    snapshot: Mapped[dict] = mapped_column(JSON)
    identity: Mapped[str] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    evaluation: Mapped[dict | None] = mapped_column(JSON)
    package_id: Mapped[str | None] = mapped_column(ForeignKey('task_packages.id'))
    instrument_version: Mapped[str] = mapped_column(String(100), default='')
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    paused_seconds: Mapped[float] = mapped_column(Float, default=0)
    abandoned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Event(Base):
    __tablename__ = 'events'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    trial_id: Mapped[str] = mapped_column(ForeignKey('trials.id'))
    name: Mapped[str] = mapped_column(String(40))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    idempotency_key: Mapped[str | None] = mapped_column(String(100))
    __table_args__ = (UniqueConstraint('trial_id','idempotency_key'),)


class ConsentRecord(Base):
    __tablename__ = 'consent_records'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    enrollment_id: Mapped[str] = mapped_column(ForeignKey('enrollments.id'), index=True)
    decision: Mapped[str] = mapped_column(String(20))
    text_version: Mapped[str] = mapped_column(String(100))
    text_hash: Mapped[str] = mapped_column(String(64))
    text_snapshot: Mapped[str] = mapped_column(String(32000))
    language: Mapped[str] = mapped_column(String(2), default='en')
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


engine = create_engine(settings().database_url, pool_pre_ping=True,
                       **({'pool_size': 3, 'max_overflow': 2, 'pool_timeout': 10}
                          if settings().database_url.startswith('postgresql') else {}))
Session = sessionmaker(engine, expire_on_commit=False)


@event.listens_for(ORMSession, 'after_begin')
def security_context(db, transaction, connection):
    if connection.dialect.name == 'postgresql' and db.info.get('user_id'):
        connection.execute(text("SELECT set_config('app.user_id', :user_id, true), set_config('app.role', :role, true)"),
                           {'user_id':db.info['user_id'], 'role':db.info.get('role','')})


def session():
    with Session() as db:
        yield db
