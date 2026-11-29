import json

from llm.base import LLMCallRecord
from llm.factory import get_llm_provider
from schemas.agent_io import ExecutionRecommendation
from services.calculations import RecoveryOptionCalc
from agents.prompts import execution_agent_prompt


def run(option: RecoveryOptionCalc) -> tuple[ExecutionRecommendation, LLMCallRecord]:
    """Execution and Governance Agent: prepares the explanation that supports a human approval
    decision. Never decides approval itself and never claims live ERP execution."""
    payload = {
        "option_name": option.option_name,
        "strategy_type": option.strategy_type,
        "required_quantity": option.required_quantity,
        "estimated_cost": option.estimated_cost,
        "service_impact": option.service_impact,
        "feasibility": option.feasibility,
        "assumptions": option.assumptions,
        "risks": option.risks,
    }
    user_prompt = (
        "Prepare the approval-support rationale for this selected recovery option.\n\n"
        + json.dumps(payload, default=str)
    )
    provider = get_llm_provider()
    result, record = provider.generate_structured(
        system_prompt=execution_agent_prompt.SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ExecutionRecommendation,
        prompt_version=execution_agent_prompt.VERSION,
    )
    return result, record
