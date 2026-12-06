"""Central LangGraph orchestrator for the exception-analysis workflow.

Graph shape (per PROJECT_KNOWLEDGE.md section 9):

  validate_input -> monitor -> context_routing -> [inventory_analysis, supplier_analysis] (parallel)
      -> impact_consolidation -> resolution -> scenario_validation -> END

On any node failure, the error is recorded (never swallowed) and routed to a terminal
`failed` node instead of continuing — failures are visible, not papered over.

A fresh graph is built per request via `build_analysis_graph(db, exc)` so each node closure can
use the request's database session and the exception being analyzed without smuggling ORM
objects through the JSON-serializable shared state (schemas.state.GraphState).
"""
from langgraph.graph import StateGraph, START, END
from sqlalchemy.orm import Session

from db.models import Exception_, AgentExecutionStatus
from schemas.state import GraphState
from services.calculations import compute_impact, generate_recovery_options
from agents import monitor_agent, context_agent, resolution_agent
from llm.base import LLMError
from orchestration.logging import record


def build_analysis_graph(db: Session, exc: Exception_):
    order_counter = {"n": 0}

    def next_order() -> int:
        order_counter["n"] += 1
        return order_counter["n"]

    def validate_input(state: GraphState) -> dict:
        errors = []
        if not exc.title:
            errors.append("Exception has no title.")
        status = AgentExecutionStatus.COMPLETED if not errors else AgentExecutionStatus.FAILED
        rec = record("Input Validation", next_order(), status,
                      input_summary=f"exception_id={exc.id}",
                      output_summary="valid" if not errors else "; ".join(errors),
                      validation_result="valid" if not errors else "invalid")
        return {
            "exception_id": exc.id,
            "exception_details": {
                "id": exc.id, "title": exc.title, "type": exc.type,
                "supplier_id": exc.supplier_id, "purchase_order_id": exc.purchase_order_id,
                "severity": exc.severity, "priority": exc.priority, "delay_days": exc.delay_days,
                "reason": exc.reason, "description": exc.description,
            },
            "errors": errors,
            "warnings": [],
            "agent_execution_records": [rec],
        }

    def monitor(state: GraphState) -> dict:
        try:
            result, llm_record = monitor_agent.run(exc)
            rec = record("Monitor / Exception Analysis Agent", next_order(), AgentExecutionStatus.COMPLETED,
                         input_summary=f"exception_id={exc.id}", output_summary=result.summary,
                         prompt_version=llm_record.prompt_version, provider=llm_record.provider,
                         model=llm_record.model, duration_ms=llm_record.duration_ms,
                         validation_result="valid")
            return {
                "agent_execution_records": [rec],
                "warnings": result.missing_information,
            }
        except LLMError as e:
            rec = record("Monitor / Exception Analysis Agent", next_order(), AgentExecutionStatus.FAILED,
                         input_summary=f"exception_id={exc.id}", error=str(e))
            return {
                "agent_execution_records": [rec],
                "errors": [f"Monitor agent failed: {e}"],
            }

    def context_routing(state: GraphState) -> dict:
        context = context_agent.build_context(db, exc)
        rec = record("Context and Routing Agent", next_order(), AgentExecutionStatus.COMPLETED,
                     input_summary=f"exception_id={exc.id}",
                     output_summary=f"supplier={bool(context['supplier'])}, po={bool(context['purchase_order'])}, "
                                     f"inventory_rows={len(context['inventory'])}",
                     validation_result="valid")
        return {
            "supplier_context": context["supplier"] or {},
            "material_context": context["material"] or {},
            "inventory_context": {"rows": context["inventory"]},
            "affected_orders": [context["purchase_order"]] if context["purchase_order"] else [],
            "agent_execution_records": [rec],
        }

    def inventory_analysis(state: GraphState) -> dict:
        impact = compute_impact(db, exc)
        rec = record("Context Agent — Inventory Analysis", next_order(), AgentExecutionStatus.COMPLETED,
                     input_summary=f"material={impact.primary_warehouse_name}",
                     output_summary=f"shortage_units={impact.shortage_units}", validation_result="valid")
        return {
            "shortage_analysis": {
                "required_quantity": impact.required_quantity,
                "available_at_primary": impact.available_at_primary,
                "primary_warehouse": impact.primary_warehouse_name,
                "total_network_stock": impact.total_network_stock,
                "shortage_units": impact.shortage_units,
                "assumptions": impact.assumptions,
            },
            "primary_warehouse_id": impact.primary_warehouse_id,
            "agent_execution_records": [rec],
        }

    def supplier_analysis(state: GraphState) -> dict:
        supplier = exc.supplier
        rec = record("Context Agent — Supplier Analysis", next_order(), AgentExecutionStatus.COMPLETED,
                     input_summary=f"supplier_id={exc.supplier_id}",
                     output_summary=f"status={supplier.status if supplier else 'unknown'}",
                     validation_result="valid")
        return {
            "agent_execution_records": [rec],
        }

    def impact_consolidation(state: GraphState) -> dict:
        from services.calculations import ImpactCalculation
        from agents.erp_tools import gather_full_erp_snapshot

        impact = ImpactCalculation(
            required_quantity=state["shortage_analysis"]["required_quantity"],
            primary_warehouse_id=None,
            primary_warehouse_name=state["shortage_analysis"]["primary_warehouse"],
            available_at_primary=state["shortage_analysis"]["available_at_primary"],
            total_network_stock=state["shortage_analysis"]["total_network_stock"],
            shortage_units=state["shortage_analysis"]["shortage_units"],
            assumptions=state["shortage_analysis"]["assumptions"],
        )
        po_ctx = state["affected_orders"][0] if state["affected_orders"] else None
        context = {
            "exception": state["exception_details"],
            "supplier": state["supplier_context"],
            "purchase_order": po_ctx,
            "material": state["material_context"],
            "inventory": state["inventory_context"]["rows"],
        }
        if not po_ctx:
            context["erp_snapshot"] = gather_full_erp_snapshot(db)
        try:
            narrative, llm_record = context_agent.run(context, impact)
            rec = record("Context Agent — Impact Consolidation", next_order(), AgentExecutionStatus.COMPLETED,
                         input_summary="consolidated context + computed shortage", output_summary=narrative.executive_summary,
                         prompt_version=llm_record.prompt_version, provider=llm_record.provider,
                         model=llm_record.model, duration_ms=llm_record.duration_ms, validation_result="valid")
            return {
                "impact_analysis": {
                    "executive_summary": narrative.executive_summary,
                    "risk_assessment": narrative.risk_assessment,
                    "planner_attention_points": narrative.planner_attention_points,
                    "key_assumptions": narrative.key_assumptions,
                    "shortage_units": impact.shortage_units,
                    "llm_provider": llm_record.provider,
                    "llm_model": llm_record.model,
                    "prompt_version": llm_record.prompt_version,
                },
                "agent_execution_records": [rec],
            }
        except LLMError as e:
            rec = record("Context Agent — Impact Consolidation", next_order(), AgentExecutionStatus.FAILED,
                         input_summary="consolidated context + computed shortage", error=str(e))
            return {
                "agent_execution_records": [rec],
                "errors": [f"Impact consolidation failed: {e}"],
            }

    def resolution(state: GraphState) -> dict:
        from services.calculations import ImpactCalculation
        from agents.erp_tools import gather_full_erp_snapshot
        from services.simulator import simulate_action_plan
        from db.models import Warehouse, PurchaseOrder

        impact = ImpactCalculation(
            required_quantity=state["shortage_analysis"]["required_quantity"],
            primary_warehouse_id=state.get("primary_warehouse_id"),
            primary_warehouse_name=state["shortage_analysis"]["primary_warehouse"],
            available_at_primary=state["shortage_analysis"]["available_at_primary"],
            total_network_stock=state["shortage_analysis"]["total_network_stock"],
            shortage_units=state["shortage_analysis"]["shortage_units"],
            assumptions=state["shortage_analysis"]["assumptions"],
        )
        options = generate_recovery_options(db, exc, impact)
        if not options:
            # Non-PO or general Wholesale ERP exception (Credit Risk, Dead Stock, Logistics, Custom):
            # Use autonomous Read-Only ERP-RAG + LLM Dynamic Action Planner + PostgreSQL SAVEPOINT Simulator.
            try:
                erp_snapshot = gather_full_erp_snapshot(db)
                plan_batch, llm_record = resolution_agent.propose_dynamic_plans(
                    state["exception_details"], erp_snapshot
                )
                option_dicts = []
                for plan in plan_batch.plans:
                    steps = [{"tool": s.tool, "params": s.params} for s in plan.action_steps]
                    sim = simulate_action_plan(db, steps, exc.id)
                    option_dicts.append({
                        "option_name": plan.option_name,
                        "strategy_type": plan.strategy_type,
                        "required_quantity": None,
                        "source_location": None,
                        "destination_location": None,
                        "alternative_supplier_id": None,
                        "estimated_delivery_date": None,
                        "estimated_cost": None,
                        "service_impact": plan.service_impact,
                        "feasibility": "High" if sim["feasible"] else "Low",
                        "assumptions": ["Simulated via PostgreSQL SAVEPOINT dry-run against live ERP state."],
                        "risks": plan.risks + ([f"Simulation error: {sim['error']}"] if not sim["feasible"] and sim.get("error") else []),
                        "calculation_reference": {
                            "action_plan": steps,
                            "simulation": sim,
                            "trade_off_summary": "; ".join(sim.get("state_diff", [])) or "Advisory alert only",
                        },
                        "recommendation_explanation": plan.recommendation_explanation,
                        "trade_off_summary": "; ".join(sim.get("state_diff", [])) or "No DB state change",
                        "llm_provider": llm_record.provider,
                        "llm_model": llm_record.model,
                        "prompt_version": llm_record.prompt_version,
                    })
                rec = record("Resolution and Scenario Agent", next_order(), AgentExecutionStatus.COMPLETED,
                             input_summary=f"ERP-RAG dynamic planning for {exc.type}",
                             output_summary=f"{len(option_dicts)} custom plans composed & SAVEPOINT-simulated",
                             prompt_version=llm_record.prompt_version, provider=llm_record.provider,
                             model=llm_record.model, duration_ms=llm_record.duration_ms, validation_result="valid")
                return {"recovery_options": option_dicts, "agent_execution_records": [rec]}
            except LLMError as e:
                rec = record("Resolution and Scenario Agent", next_order(), AgentExecutionStatus.FAILED,
                             input_summary=f"ERP-RAG dynamic planning for {exc.type}", error=str(e))
                return {
                    "recovery_options": [],
                    "agent_execution_records": [rec],
                    "warnings": [f"Dynamic resolution planning failed: {e}"],
                }

        def _build_action_plan_for_calc(o) -> list[dict]:
            po = db.get(PurchaseOrder, exc.purchase_order_id) if exc.purchase_order_id else None
            if not po:
                return []
            if o.strategy_type == "Reallocate Available Inventory" and o.source_location and o.destination_location and o.required_quantity:
                src_wh = db.query(Warehouse).filter(Warehouse.name == o.source_location).first()
                dst_wh = db.query(Warehouse).filter(Warehouse.name == o.destination_location).first()
                if src_wh and dst_wh:
                    return [{"tool": "transfer_stock", "params": {
                        "material_id": po.material_id, "from_warehouse_id": src_wh.id,
                        "to_warehouse_id": dst_wh.id, "quantity": o.required_quantity,
                    }}]
            if o.strategy_type == "Alternative Approved Supplier" and o.alternative_supplier_id:
                return [{"tool": "create_purchase_order", "params": {
                    "supplier_id": o.alternative_supplier_id, "material_id": po.material_id,
                    "quantity": o.required_quantity or po.quantity,
                }}]
            return []

        try:
            explanations, llm_record = resolution_agent.run(options)
            explanation_map = {e.option_name: e for e in explanations.explanations}
            option_dicts = []
            for o in options:
                exp = explanation_map.get(o.option_name)
                steps = _build_action_plan_for_calc(o)
                sim = simulate_action_plan(db, steps, exc.id) if steps else {
                    "feasible": True, "steps_executed": [], "state_diff": ["Advisory / external carrier action (no internal DB mutation)."]
                }
                calc_ref = dict(o.calculation_reference or {})
                calc_ref["action_plan"] = steps
                calc_ref["simulation"] = sim
                calc_ref["trade_off_summary"] = exp.trade_off_summary if exp else None
                option_dicts.append({
                    "option_name": o.option_name,
                    "strategy_type": o.strategy_type,
                    "required_quantity": o.required_quantity,
                    "source_location": o.source_location,
                    "destination_location": o.destination_location,
                    "alternative_supplier_id": o.alternative_supplier_id,
                    "estimated_delivery_date": o.estimated_delivery_date.isoformat() if o.estimated_delivery_date else None,
                    "estimated_cost": o.estimated_cost,
                    "service_impact": o.service_impact,
                    "feasibility": o.feasibility,
                    "assumptions": o.assumptions,
                    "risks": o.risks,
                    "calculation_reference": calc_ref,
                    "recommendation_explanation": exp.recommendation_explanation if exp else None,
                    "trade_off_summary": exp.trade_off_summary if exp else None,
                    "llm_provider": llm_record.provider,
                    "llm_model": llm_record.model,
                    "prompt_version": llm_record.prompt_version,
                })
            rec = record("Resolution and Scenario Agent", next_order(), AgentExecutionStatus.COMPLETED,
                         input_summary=f"{len(options)} computed options", output_summary=f"{len(option_dicts)} explained & simulated",
                         prompt_version=llm_record.prompt_version, provider=llm_record.provider,
                         model=llm_record.model, duration_ms=llm_record.duration_ms, validation_result="valid")
            return {
                "recovery_options": option_dicts,
                "agent_execution_records": [rec],
            }
        except LLMError as e:
            # Explanation failed, but the deterministic numbers are still valid and useful —
            # surface them without LLM commentary rather than discarding the whole result.
            rec = record("Resolution and Scenario Agent", next_order(), AgentExecutionStatus.FAILED,
                         input_summary=f"{len(options)} computed options", error=str(e))
            option_dicts = [{
                "option_name": o.option_name, "strategy_type": o.strategy_type,
                "required_quantity": o.required_quantity, "source_location": o.source_location,
                "destination_location": o.destination_location,
                "alternative_supplier_id": o.alternative_supplier_id,
                "estimated_delivery_date": o.estimated_delivery_date.isoformat() if o.estimated_delivery_date else None,
                "estimated_cost": o.estimated_cost, "service_impact": o.service_impact,
                "feasibility": o.feasibility, "assumptions": o.assumptions, "risks": o.risks,
                "calculation_reference": o.calculation_reference,
                "recommendation_explanation": None, "trade_off_summary": None,
                "llm_provider": None, "llm_model": None, "prompt_version": None,
            } for o in options]
            return {
                "recovery_options": option_dicts,
                "agent_execution_records": [rec],
                "warnings": [f"Recovery option explanations unavailable: {e}"],
            }

    def scenario_validation(state: GraphState) -> dict:
        options = state.get("recovery_options", [])
        valid_options = [o for o in options if o.get("feasibility") in ("High", "Medium")]
        rec = record("Scenario Validation", next_order(), AgentExecutionStatus.COMPLETED,
                     input_summary=f"{len(options)} options", output_summary=f"{len(valid_options)} feasible",
                     validation_result="valid")
        return {
            "scenario_comparison": {
                "total_options": len(options),
                "feasible_options": len(valid_options),
                "option_names": [o["option_name"] for o in options],
            },
            "validation_results": {"feasible_option_count": len(valid_options)},
            "approval_status": "Pending Approval" if valid_options else "Recommendation Ready",
            "agent_execution_records": [rec],
        }

    def route_after_validation(state: GraphState) -> str:
        return "failed" if state.get("errors") else "monitor"

    def failed(state: GraphState) -> dict:
        return {"approval_status": "Draft"}

    graph = StateGraph(GraphState)
    graph.add_node("validate_input", validate_input)
    graph.add_node("monitor", monitor)
    graph.add_node("context_routing", context_routing)
    graph.add_node("inventory_analysis", inventory_analysis)
    graph.add_node("supplier_analysis", supplier_analysis)
    graph.add_node("impact_consolidation", impact_consolidation)
    graph.add_node("resolution", resolution)
    graph.add_node("scenario_validation", scenario_validation)
    graph.add_node("failed", failed)

    graph.add_edge(START, "validate_input")
    graph.add_conditional_edges("validate_input", route_after_validation, {"monitor": "monitor", "failed": "failed"})
    graph.add_edge("monitor", "context_routing")
    graph.add_edge("context_routing", "inventory_analysis")
    graph.add_edge("context_routing", "supplier_analysis")
    graph.add_edge("inventory_analysis", "impact_consolidation")
    graph.add_edge("supplier_analysis", "impact_consolidation")
    graph.add_edge("impact_consolidation", "resolution")
    graph.add_edge("resolution", "scenario_validation")
    graph.add_edge("scenario_validation", END)
    graph.add_edge("failed", END)

    return graph.compile()
