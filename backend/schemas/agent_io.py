"""Structured I/O schemas for each agent. These are validated with Pydantic on every LLM call —
an invalid output never silently proceeds to the next stage (see llm/base.py generate_structured)."""
from pydantic import BaseModel, Field


class ExceptionClassification(BaseModel):
    """Output of the Monitor / Exception Analysis Agent."""
    exception_type: str
    severity: str = Field(description="One of: Low, Medium, High, Critical")
    summary: str
    missing_information: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)


class ImpactNarrative(BaseModel):
    """LLM-authored explanation layer over deterministically-computed impact numbers.
    The LLM receives the computed shortage/stock figures and explains them — it does not
    produce the numbers itself."""
    executive_summary: str
    risk_assessment: str = Field(description="One of: Low, Medium, High, Critical")
    planner_attention_points: list[str] = Field(default_factory=list)
    key_assumptions: list[str] = Field(default_factory=list)


class RecoveryExplanation(BaseModel):
    """LLM explanation for a single deterministically-calculated recovery option."""
    option_name: str
    recommendation_explanation: str
    trade_off_summary: str


class RecoveryExplanationBatch(BaseModel):
    explanations: list[RecoveryExplanation]


class ExecutionRecommendation(BaseModel):
    """Output of the Execution and Governance Agent's explanation step."""
    recommended_option_name: str
    rationale: str
    governance_notes: list[str] = Field(default_factory=list)


class ActionStep(BaseModel):
    tool: str
    params: dict = Field(default_factory=dict)


class DynamicActionPlan(BaseModel):
    option_name: str
    strategy_type: str
    service_impact: str
    recommendation_explanation: str
    risks: list[str] = Field(default_factory=list)
    action_steps: list[ActionStep] = Field(default_factory=list)


class DynamicPlanBatch(BaseModel):
    plans: list[DynamicActionPlan]
