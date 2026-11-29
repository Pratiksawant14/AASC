"""Shared state passed between orchestration nodes. Per spec section 7 — every field below
corresponds to a named requirement (exception_id, exception_details, supplier_context, ...)."""
import operator
from typing import TypedDict, Any, Annotated


class AgentRecord(TypedDict, total=False):
    agent_name: str
    execution_order: int
    status: str
    input_summary: str
    output_summary: str
    prompt_version: str
    llm_provider: str
    llm_model: str
    duration_ms: int
    validation_result: str
    error_details: str | None


class GraphState(TypedDict, total=False):
    exception_id: str
    exception_details: dict[str, Any]
    supplier_context: dict[str, Any]
    material_context: dict[str, Any]
    inventory_context: dict[str, Any]
    affected_orders: list[dict[str, Any]]
    impact_analysis: dict[str, Any]
    shortage_analysis: dict[str, Any]
    primary_warehouse_id: str | None
    recovery_options: list[dict[str, Any]]
    scenario_comparison: dict[str, Any]
    validation_results: dict[str, Any]
    selected_option: dict[str, Any] | None
    approval_status: str
    execution_status: str
    # Multiple parallel branches (inventory_analysis, supplier_analysis) can each append to these
    # in the same superstep, so they need an additive reducer instead of last-write-wins.
    agent_execution_records: Annotated[list[AgentRecord], operator.add]
    errors: Annotated[list[str], operator.add]
    warnings: Annotated[list[str], operator.add]
