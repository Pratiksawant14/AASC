import json

from llm.base import LLMCallRecord
from llm.factory import get_llm_provider
from schemas.agent_io import RecoveryExplanationBatch, DynamicPlanBatch
from services.calculations import RecoveryOptionCalc
from agents.prompts import resolution_agent_prompt
from agents.erp_tools import ACTION_TOOL_SPEC


def run(options: list[RecoveryOptionCalc]) -> tuple[RecoveryExplanationBatch, LLMCallRecord]:
    """Resolution and Scenario Agent: explains deterministically-computed recovery options.
    Never recomputes or invents the underlying numbers."""
    payload = [
        {
            "option_name": o.option_name,
            "strategy_type": o.strategy_type,
            "required_quantity": o.required_quantity,
            "estimated_delivery_date": o.estimated_delivery_date.isoformat() if o.estimated_delivery_date else None,
            "estimated_cost": o.estimated_cost,
            "service_impact": o.service_impact,
            "feasibility": o.feasibility,
            "assumptions": o.assumptions,
            "risks": o.risks,
        }
        for o in options
    ]
    user_prompt = (
        "Explain each of the following pre-computed recovery options in plain business language.\n\n"
        + json.dumps(payload, default=str)
    )
    provider = get_llm_provider()
    result, record = provider.generate_structured(
        system_prompt=resolution_agent_prompt.SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=RecoveryExplanationBatch,
        prompt_version=resolution_agent_prompt.VERSION,
    )
    return result, record


def propose_dynamic_plans(exception_details: dict, erp_snapshot: dict) -> tuple[DynamicPlanBatch, LLMCallRecord]:
    """Allows the LLM to compose custom multi-step ERP Action Plans for ANY exception type
    using live read-only ERP-RAG state and the typed Action Tool Registry."""
    system_prompt = (
        "You are an autonomous Wholesale ERP Resolution Planner. Given an operational exception and "
        "a live read-only snapshot of the ERP database, propose 2 to 3 concrete recovery plans. "
        "Each plan MUST use only valid IDs from the ERP snapshot and compose 1 to 3 steps from the "
        "Typed ERP Action Tools below. Never invent IDs. Return JSON matching DynamicPlanBatch.\n\n"
        + ACTION_TOOL_SPEC
    )
    user_prompt = json.dumps({"exception": exception_details, "erp_snapshot": erp_snapshot}, default=str)
    provider = get_llm_provider()
    return provider.generate_structured(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        schema=DynamicPlanBatch,
        prompt_version="dynamic_planner_v1",
    )
