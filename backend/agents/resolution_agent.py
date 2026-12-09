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


from pydantic import BaseModel, Field


class _UnbiasedSolution(BaseModel):
    option_name: str
    strategy_type: str
    service_impact: str
    recommendation_explanation: str
    risks: list[str] = Field(default_factory=list)


class _UnbiasedSolutionBatch(BaseModel):
    plans: list[_UnbiasedSolution]


def propose_dynamic_plans(exception_details: dict, erp_snapshot: dict) -> tuple[DynamicPlanBatch, LLMCallRecord]:
    """Two-stage unbiased planner:
    1) Tool-Blind Business Strategist: proposes optimal wholesale solutions WITHOUT seeing tool names
       so available tools never bias or restrict the business recommendation.
    2) ERP Action Compiler: maps each unbiased solution into concrete steps from the 14 ERP tools.
    """
    provider = get_llm_provider()

    # Stage 1: Tool-Blind Strategist (no ACTION_TOOL_SPEC shown, WITH Constraint Graph & Watchdog Rules!)
    strategist_prompt = (
        "You are an experienced Electronics Wholesale Operations & Finance Director. "
        "Given an operational exception, a live ERP snapshot, a pre-computed `constraint_graph` of headroom "
        "limits, and `watchdog_rules_summary`, propose 2 to 3 concrete, financially sound, human-practical "
        "recovery solutions.\n"
        "CRITICAL RULES:\n"
        "1. Solve the ROOT CAUSE of the exception (do not merely suggest sending a reminder if concrete "
        "operational/financial actions can fix the numbers).\n"
        "2. NEVER trigger a new Watchdog exception! Always check `constraint_graph` before proposing numbers:\n"
        "   - When moving/selling stock from a warehouse, stay <= `safe_removable_units` (never drop below `reorder_point`).\n"
        "   - When adding stock to a warehouse, stay <= `safe_addable_units` (avoid Overstock).\n"
        "   - When creating an order for a customer, keep order total (incl. 18% GST) <= `hard_new_order_headroom_100pct` "
        "(ideally <= `safe_new_order_headroom_80pct`). Split across multiple customers if needed.\n"
        "   - Only pay suppliers listed in `payable_suppliers_nonzero` with positive amounts, and only collect from "
        "`collectible_invoices_nonzero`.\n"
        "3. Use exact entity IDs from the ERP snapshot and write clear plain-English wholesale business explanations "
        "(3 to 4 sentences in `recommendation_explanation`, plus `service_impact` and `risks`).\n\n"
        "Return ONLY a JSON object matching this exact structure:\n"
        + json.dumps({
            "plans": [{
                "option_name": "Short title of the recovery plan",
                "strategy_type": "Category e.g. Cash Collection & Payable Settlement / Stock Transfer / Order Reallocation",
                "service_impact": "Expected operational impact in plain business language",
                "recommendation_explanation": "Why this plan solves the root cause and exact steps a manager would take",
                "risks": ["Risk 1"],
            }]
        }, indent=2)
    )
    user_payload = json.dumps({"exception": exception_details, "erp_snapshot": erp_snapshot}, default=str)
    unbiased_batch, strat_record = provider.generate_structured(
        system_prompt=strategist_prompt,
        user_prompt=user_payload,
        schema=_UnbiasedSolutionBatch,
        prompt_version="unbiased_strategist_v1",
        max_attempts=2,
    )

    # Stage 2: ERP Action Compiler (translates the unbiased business solutions into the 14 typed ERP tools)
    compiler_prompt = (
        "You are an ERP Action Compiler. You are given 2 to 3 already-decided business recovery solutions "
        "and a live ERP snapshot. Preserve each solution's `option_name`, `strategy_type`, `service_impact`, "
        "`recommendation_explanation`, and `risks` faithfully, and translate the exact operational actions "
        "described in each solution into 1 to 4 `action_steps` using ONLY the Typed ERP Action Tools below "
        "and ONLY valid IDs from `erp_snapshot`. Never invent IDs. "
        "Never emit `pay_supplier_payable` or `collect_invoice_payment` with `amount <= 0`.\n\n"
        + ACTION_TOOL_SPEC
        + "\n\nReturn ONLY a JSON object matching `DynamicPlanBatch` (`{\"plans\": [...]}` with `action_steps`)."
    )
    compiler_payload = json.dumps({
        "approved_business_solutions": [p.model_dump() for p in unbiased_batch.plans],
        "erp_snapshot": erp_snapshot,
    }, default=str)
    compiled_batch, comp_record = provider.generate_structured(
        system_prompt=compiler_prompt,
        user_prompt=compiler_payload,
        schema=DynamicPlanBatch,
        prompt_version="dynamic_planner_v2_unbiased",
        max_attempts=2,
    )
    comp_record.duration_ms = (strat_record.duration_ms or 0) + (comp_record.duration_ms or 0)
    return compiled_batch, comp_record
