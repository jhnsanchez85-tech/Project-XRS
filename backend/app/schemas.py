from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from datetime import date

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class ProjectInput(Strict):
    name: Name
    description: str = Field(default='', max_length=4000)
    project_type: str = Field(default='', max_length=80)
    phase: str = Field(default='', max_length=80)
    objectives: str = Field(default='', max_length=4000)
    start_date: date | None = None
    end_date: date | None = None
    responsible: str = Field(default='', max_length=160)
    operational_constraints: dict[str,str] = Field(default_factory=dict, max_length=30)

    @model_validator(mode='after')
    def dates_in_order(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError('End date must not precede start date')
        return self


class Risk(Strict):
    name: Name
    probability: float = Field(ge=0, le=1, allow_inf_nan=False)
    impact: float = Field(ge=0, le=1, allow_inf_nan=False)


class ScenarioInput(Strict):
    name: Name
    context: dict[str, str] = Field(default_factory=dict, max_length=30)
    risks: list[Risk] = Field(default_factory=list, max_length=30)
    constraints: dict[str, str] = Field(default_factory=dict, max_length=30)


class Consent(Strict):
    accepted: Literal[True]
    version: str = Field(max_length=100)


class StartTrial(Strict):
    pass


Rating = Annotated[int, Field(ge=1, le=7)]


class Evaluation(Strict):
    language: Literal['en', 'es'] = 'en'
    confidence: Rating
    trust: Rating
    understanding: Rating
    usefulness: Rating
    actionability: Rating
    mental_effort: Rating
    completed: bool
    # Collected after all three periods, rather than after each condition.
    sus: list[Annotated[int, Field(ge=1, le=5)]] | None = Field(default=None, min_length=10, max_length=10)


class EventInput(Strict):
    name: Literal['recommendation_opened', 'evidence_opened', 'counterfactual_opened','task_error']
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=100)


class ProfileInput(Strict):
    display_name: str = Field(max_length=160)
    compact_view: bool = False
    timezone: str = Field(default='UTC', max_length=80)
    language: Literal['en'] = 'en'


class RunInput(Strict):
    version_id: str
    idempotency_key: str = Field(min_length=8, max_length=100)


class DecisionInput(Strict):
    action_id: str = Field(min_length=1, max_length=160)
    justification: str = Field(default='', max_length=2000)


class RoleInput(Strict):
    role: Literal['platform_user','participant','researcher','administrator']
