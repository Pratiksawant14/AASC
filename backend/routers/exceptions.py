from datetime import datetime, UTC

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from db.session import get_db
from db.models import (
    Exception_, Supplier, PurchaseOrder, ImpactAnalysis, RecoveryOption,
    ApprovalRecord, ExecutionRecord, AgentExecutionLog, User, ExceptionStatus, ApprovalDecision,
)
from deps import get_current_user
from services.audit import log_event
from services.status_machine import validate_transition, InvalidStatusTransitionError
from orchestration.graph import build_analysis_graph
from orchestration.logging import persist as persist_agent_record
from agents import execution_agent
from llm.base import LLMError

router = APIRouter()


def _exception_out(exc: Exception_) -> dict:
    return {
        "id": exc.id,
        "title": exc.title,
        "type": exc.type,
        "supplier_id": exc.supplier_id,
        "supplier_name": exc.supplier.name if exc.supplier else None,
        "purchase_order_id": exc.purchase_order_id,
        "status": exc.status,
        "severity": exc.severity,
        "priority": exc.priority,
        "delay_days": exc.delay_days,
        "reason": exc.reason,
        "description": exc.description,
        "selected_option_id": exc.selected_option_id,
        "created_at": exc.created_at.isoformat() if exc.created_at else None,
        "updated_at": exc.updated_at.isoformat() if exc.updated_at else None,
        "financial_exposure_inr": exc.financial_exposure_inr or 0.0,
        "impact_score": exc.impact_score or 0.0,
        "is_sample_data": exc.is_sample_data,
    }


def _get_exception_or_404(db: Session, exception_id: str) -> Exception_:
    exc = db.get(Exception_, exception_id)
    if not exc:
        raise HTTPException(status_code=404, detail="Exception not found")
    return exc


class ExceptionCreate(BaseModel):
    title: str
    supplier_id: str
    purchase_order_id: str
    delay_days: int
    severity: str
    priority: str
    reason: str
    description: Optional[str] = None


class GeneralExceptionCreate(BaseModel):
    title: str
    type: str = "Supplier Delay"
    supplier_id: Optional[str] = None
    purchase_order_id: Optional[str] = None
    delay_days: int = 0
    severity: str = "Medium"
    priority: str = "P2"
    reason: str
    description: Optional[str] = None


@router.get("/")
async def list_exceptions(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return [_exception_out(e) for e in db.query(Exception_).order_by(Exception_.impact_score.desc(), Exception_.created_at.desc()).all()]


@router.get("/{exception_id}")
async def get_exception(exception_id: str, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return _exception_out(_get_exception_or_404(db, exception_id))


@router.post("/supplier-delay")
async def create_supplier_delay(
    data: ExceptionCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    supplier = db.get(Supplier, data.supplier_id)
    if not supplier:
        raise HTTPException(status_code=404, detail=f"Supplier {data.supplier_id} not found")
    po = db.get(PurchaseOrder, data.purchase_order_id)
    if not po:
        raise HTTPException(status_code=404, detail=f"Purchase order {data.purchase_order_id} not found")

    exc = Exception_(
        title=data.title,
        type="Supplier Delay",
        supplier_id=data.supplier_id,
        purchase_order_id=data.purchase_order_id,
        status=ExceptionStatus.DRAFT,
        severity=data.severity,
        priority=data.priority,
        delay_days=data.delay_days,
        reason=data.reason,
        description=data.description,
        created_by=user.id,
    )
    db.add(exc)
    db.commit()

    log_event(db, exc.id, actor=f"Planner ({user.name})", event_type="exception_created",
              title="Exception Registered", description=exc.reason, new_status=exc.status)

    return _exception_out(exc)


@router.post("/register")
async def create_general_exception(
    data: GeneralExceptionCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    if data.supplier_id and not db.get(Supplier, data.supplier_id):
        raise HTTPException(status_code=404, detail=f"Supplier {data.supplier_id} not found")
    if data.purchase_order_id and not db.get(PurchaseOrder, data.purchase_order_id):
        raise HTTPException(status_code=404, detail=f"Purchase order {data.purchase_order_id} not found")

    exc = Exception_(
        title=data.title,
        type=data.type,
        supplier_id=data.supplier_id or None,
        purchase_order_id=data.purchase_order_id or None,
        status=ExceptionStatus.DRAFT,
        severity=data.severity,
        priority=data.priority,
        delay_days=data.delay_days,
        reason=data.reason,
        description=data.description,
        created_by=user.id,
    )
    db.add(exc)
    db.commit()
    log_event(db, exc.id, actor=f"Planner ({user.name})", event_type="exception_created",
              title=f"{data.type} Registered", description=exc.reason, new_status=exc.status)
    return _exception_out(exc)


@router.get("/{exception_id}/context")
async def get_exception_context(
    exception_id: str, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
):
    exc = _get_exception_or_404(db, exception_id)
    from agents.context_agent import build_context
    context = build_context(db, exc)
    return {"exception_id": exception_id, **context}


@router.get("/{exception_id}/impact-analysis")
async def get_impact_analysis(
    exception_id: str, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
):
    _get_exception_or_404(db, exception_id)
    latest = (
        db.query(ImpactAnalysis)
        .filter(ImpactAnalysis.exception_id == exception_id)
        .order_by(ImpactAnalysis.created_at.desc())
        .first()
    )
    if not latest:
        raise HTTPException(status_code=404, detail="No impact analysis has been run for this exception yet")
    return {
        "executive_summary": latest.executive_summary,
        "risk_assessment": latest.risk_assessment,
        "shortage_units": latest.shortage_units,
        "key_assumptions": latest.key_assumptions,
        "planner_attention_points": latest.planner_attention_points,
        "missing_information": latest.missing_information,
    }


@router.post("/{exception_id}/analyze-impact")
async def analyze_impact(
    exception_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    exc = _get_exception_or_404(db, exception_id)

    try:
        validate_transition(exc.status, ExceptionStatus.ANALYSIS_IN_PROGRESS.value)
    except InvalidStatusTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))

    previous_status = exc.status
    exc.status = ExceptionStatus.ANALYSIS_IN_PROGRESS
    db.commit()

    graph = build_analysis_graph(db, exc)
    result = graph.invoke({})

    for rec in result.get("agent_execution_records", []):
        persist_agent_record(db, exception_id, rec)

    if result.get("errors"):
        validate_transition(exc.status, ExceptionStatus.FAILED.value)
        exc.status = ExceptionStatus.FAILED
        db.commit()
        log_event(db, exception_id, actor="AI Orchestrator", event_type="analysis_failed",
                  title="Impact Analysis Failed", description="; ".join(result["errors"]),
                  previous_status=previous_status, new_status=exc.status)
        raise HTTPException(status_code=502, detail={"message": "Analysis failed", "errors": result["errors"]})

    impact = result.get("impact_analysis")
    if impact:
        db.add(ImpactAnalysis(
            exception_id=exception_id,
            executive_summary=impact["executive_summary"],
            impacted_entities=[],
            inventory_implications=None,
            shortage_units=impact["shortage_units"],
            risk_assessment=impact["risk_assessment"],
            key_assumptions=impact["key_assumptions"],
            planner_attention_points=impact["planner_attention_points"],
            missing_information=result.get("warnings", []),
            llm_provider=impact.get("llm_provider"),
            llm_model=impact.get("llm_model"),
            prompt_version=impact.get("prompt_version"),
        ))

    new_status = ExceptionStatus(result.get("approval_status", ExceptionStatus.RECOMMENDATION_READY.value))
    validate_transition(exc.status, new_status.value)
    exc.status = new_status
    db.commit()

    # Persist the recovery options computed in this same graph run so the follow-up
    # /recovery-options call reads them back instead of re-running the whole pipeline
    # (and burning another round of free-tier LLM calls).
    saved_options = _persist_recovery_options(db, exception_id, result.get("recovery_options", []))

    log_event(db, exception_id, actor="AI Orchestrator", event_type="impact_analyzed",
              title="Impact Analysis Generated",
              description="Multi-agent pipeline computed shortage figures deterministically and generated an LLM-authored narrative.",
              previous_status=previous_status, new_status=exc.status,
              prompt_version=impact.get("prompt_version") if impact else None)

    return {
        "executive_summary": impact["executive_summary"] if impact else None,
        "risk_assessment": impact["risk_assessment"] if impact else "Unknown",
        "shortage_units": impact["shortage_units"] if impact else None,
        "key_assumptions": impact["key_assumptions"] if impact else [],
        "planner_attention_points": impact["planner_attention_points"] if impact else [],
        "missing_information": result.get("warnings", []),
        "shortage_analysis": result.get("shortage_analysis"),
        "recovery_option_count": len(saved_options),
    }


@router.post("/{exception_id}/recovery-options")
async def generate_recovery_options_endpoint(
    exception_id: str, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
):
    exc = _get_exception_or_404(db, exception_id)

    existing = (
        db.query(RecoveryOption)
        .filter(RecoveryOption.exception_id == exception_id)
        .order_by(RecoveryOption.created_at.desc())
        .all()
    )
    if existing:
        return {"options": [_option_out(o) for o in existing]}

    # No prior analysis found for this exception — run the full pipeline now (idempotent fallback).
    graph = build_analysis_graph(db, exc)
    result = graph.invoke({})
    for rec in result.get("agent_execution_records", []):
        persist_agent_record(db, exception_id, rec)

    saved = _persist_recovery_options(db, exception_id, result.get("recovery_options", []))

    log_event(db, exception_id, actor="AI Orchestrator", event_type="recovery_generated",
              title="Recovery Options Generated",
              description=f"Deterministic calculation service produced {len(saved)} feasible option(s); "
                           "LLM explained trade-offs for each.")

    return {"options": [_option_out(o) for o in saved]}


def _persist_recovery_options(db: Session, exception_id: str, options: list[dict]) -> list[RecoveryOption]:
    saved: list[RecoveryOption] = []
    for rank, opt in enumerate(options, start=1):
        row = RecoveryOption(
            exception_id=exception_id,
            option_name=opt["option_name"],
            strategy_type=opt["strategy_type"],
            required_quantity=opt["required_quantity"],
            source_location=opt["source_location"],
            destination_location=opt["destination_location"],
            alternative_supplier_id=opt["alternative_supplier_id"],
            estimated_delivery_date=datetime.fromisoformat(opt["estimated_delivery_date"]) if opt["estimated_delivery_date"] else None,
            estimated_cost=opt["estimated_cost"],
            service_impact=opt["service_impact"],
            feasibility=opt["feasibility"],
            assumptions=opt["assumptions"],
            risks=opt["risks"],
            calculation_reference=opt["calculation_reference"],
            recommendation_explanation=opt.get("recommendation_explanation"),
            rank=rank,
            llm_provider=opt.get("llm_provider"),
            llm_model=opt.get("llm_model"),
            prompt_version=opt.get("prompt_version"),
        )
        db.add(row)
        saved.append(row)
    db.commit()
    return saved


def _option_out(o: RecoveryOption) -> dict:
    return {
        "id": o.id,
        "title": o.option_name,
        "strategy": o.strategy_type,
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
        "calculation_reference": o.calculation_reference,
        "recommendation_explanation": o.recommendation_explanation,
        "trade_off_summary": (o.calculation_reference or {}).get("trade_off_summary"),
        "is_stale": bool(o.is_stale),
        "staleness_reason": o.staleness_reason,
    }


class ApprovalCreate(BaseModel):
    option_id: str
    decision_summary: Optional[str] = None


class RejectionCreate(BaseModel):
    rejection_reason: str


@router.post("/{exception_id}/approve-recovery")
async def approve_recovery(
    exception_id: str, data: ApprovalCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    exc = _get_exception_or_404(db, exception_id)
    option = db.get(RecoveryOption, data.option_id)
    if not option or option.exception_id != exception_id:
        raise HTTPException(status_code=404, detail="Recovery option not found for this exception")

    try:
        validate_transition(exc.status, ExceptionStatus.APPROVED.value)
    except InvalidStatusTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))

    previous_status = exc.status

    db.add(ApprovalRecord(
        exception_id=exception_id, option_id=option.id, approver_user_id=user.id,
        decision=ApprovalDecision.APPROVED, decision_summary=data.decision_summary or "Option approved by planner.",
    ))
    exc.status = ExceptionStatus.APPROVED
    exc.selected_option_id = option.id
    db.commit()
    log_event(db, exception_id, actor=f"Planner ({user.name})", event_type="recovery_approved",
              title="Recovery Strategy Approved", description=data.decision_summary,
              previous_status=previous_status, new_status=exc.status, meta={"option_id": option.id})

    # Execution Governance Agent: prepare the rationale, then move to a SIMULATED execution record.
    # No ERP integration exists, so this can never become a real external transaction.
    from services.calculations import RecoveryOptionCalc
    option_calc = RecoveryOptionCalc(
        option_name=option.option_name, strategy_type=option.strategy_type,
        required_quantity=option.required_quantity, source_location=option.source_location,
        destination_location=option.destination_location, alternative_supplier_id=option.alternative_supplier_id,
        estimated_delivery_date=option.estimated_delivery_date, estimated_cost=option.estimated_cost,
        service_impact=option.service_impact, feasibility=option.feasibility,
        assumptions=option.assumptions, risks=option.risks, calculation_reference=option.calculation_reference,
    )
    governance_notes = []
    try:
        recommendation, llm_record = execution_agent.run(option_calc)
        governance_notes = recommendation.governance_notes
        persist_agent_record(db, exception_id, {
            "agent_name": "Execution and Governance Agent", "execution_order": 99,
            "status": "Completed", "input_summary": option.option_name,
            "output_summary": recommendation.rationale, "prompt_version": llm_record.prompt_version,
            "llm_provider": llm_record.provider, "llm_model": llm_record.model,
            "duration_ms": llm_record.duration_ms, "validation_result": "valid", "error_details": None,
        })
    except LLMError as e:
        persist_agent_record(db, exception_id, {
            "agent_name": "Execution and Governance Agent", "execution_order": 99,
            "status": "Failed", "input_summary": option.option_name, "output_summary": "",
            "prompt_version": None, "llm_provider": None, "llm_model": None,
            "duration_ms": None, "validation_result": "invalid", "error_details": str(e),
        })

    validate_transition(exc.status, ExceptionStatus.EXECUTION_PREPARED.value)
    exc.status = ExceptionStatus.EXECUTION_PREPARED
    db.commit()

    validate_transition(exc.status, ExceptionStatus.SIMULATED.value)
    exc.status = ExceptionStatus.SIMULATED
    erp_effects: list[str] = []

    # Reflect approved recovery strategy into the Wholesale ERP tables so Inventory, Warehouses,
    # Procurement, and Notifications stay synchronized with planner decisions.
    try:
        from db.models import Warehouse, Notification
        from services.erp_service import create_stock_transfer, create_purchase_order
        from services.simulator import execute_action_plan

        action_plan = (option.calculation_reference or {}).get("action_plan")
        if action_plan:
            erp_effects.extend(
                execute_action_plan(db, action_plan, actor_name=f"AI Recovery ({user.name})", exception_id=exception_id)
            )
        else:
            po = db.get(PurchaseOrder, exc.purchase_order_id) if exc.purchase_order_id else None
            if po and option.strategy_type == "Reallocate Available Inventory" and option.source_location and option.destination_location:
                src_wh = db.query(Warehouse).filter(Warehouse.name == option.source_location).first()
                dst_wh = db.query(Warehouse).filter(Warehouse.name == option.destination_location).first()
                if src_wh and dst_wh and option.required_quantity:
                    trf = create_stock_transfer(
                        db, po.material_id, src_wh.id, dst_wh.id, option.required_quantity,
                        actor_name=f"AI Recovery ({user.name})", reference_exception_id=exception_id,
                    )
                    erp_effects.append(f"StockTransfer {trf.id} ({option.required_quantity} units {src_wh.id} → {dst_wh.id})")
            elif po and option.strategy_type == "Alternative Approved Supplier" and option.alternative_supplier_id:
                new_po = create_purchase_order(
                    db, option.alternative_supplier_id, po.material_id,
                    option.required_quantity or po.quantity, actor_name=f"AI Recovery ({user.name})",
                )
                erp_effects.append(f"Backup PurchaseOrder {new_po.id} created")

        db.add(Notification(
            title=f"Recovery Approved for {exception_id}",
            message=f"Strategy '{option.option_name}' approved by {user.name}. " + ("; ".join(erp_effects) if erp_effects else "Recorded in ERP."),
            severity="Info",
            module="Exceptions & Risks",
        ))
    except Exception:
        # Never block governance approval if optional ERP sync hits a constraint
        pass

    execution_record = ExecutionRecord(
        exception_id=exception_id, option_id=option.id, status=ExceptionStatus.SIMULATED,
        is_simulated=True, details={"governance_notes": governance_notes, "erp_effects": erp_effects},
        completed_at=datetime.now(UTC),
    )
    db.add(execution_record)
    db.commit()

    # Closed-loop Signal Watchdog verification: re-check ERP thresholds after applying actions
    from services.watchdog import verify_exception_resolved
    verification = verify_exception_resolved(db, exc)
    if verification["resolved"] and erp_effects:
        validate_transition(exc.status, ExceptionStatus.EXECUTED.value)
        exc.status = ExceptionStatus.EXECUTED
        execution_record.status = ExceptionStatus.EXECUTED
        execution_record.is_simulated = False
        db.commit()

    log_event(db, exception_id, actor="Signal Watchdog (Closed-Loop)", event_type="execution_simulated",
              title="Execution Applied & Watchdog Verified" if verification["resolved"] else "Execution Applied (Signal Still Active)",
              description=f"{verification['message']}" + (f" Actions: {'; '.join(erp_effects)}." if erp_effects else ""),
              previous_status=ExceptionStatus.APPROVED.value, new_status=exc.status)

    return {
        "status": "success",
        "exception": _exception_out(exc),
        "execution_record_id": execution_record.id,
        "erp_effects": erp_effects,
        "verification": verification,
    }


@router.post("/{exception_id}/reject-recovery")
async def reject_recovery(
    exception_id: str, data: RejectionCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    exc = _get_exception_or_404(db, exception_id)
    try:
        validate_transition(exc.status, ExceptionStatus.REJECTED.value)
    except InvalidStatusTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))

    previous_status = exc.status
    db.add(ApprovalRecord(
        exception_id=exception_id, option_id=exc.selected_option_id or "", approver_user_id=user.id,
        decision=ApprovalDecision.REJECTED, rejection_reason=data.rejection_reason,
    ))
    exc.status = ExceptionStatus.REJECTED
    db.commit()
    log_event(db, exception_id, actor=f"Planner ({user.name})", event_type="recovery_rejected",
              title="Recovery Strategy Rejected", description=data.rejection_reason,
              previous_status=previous_status, new_status=exc.status)

    return {"status": "success", "exception": _exception_out(exc)}


@router.get("/{exception_id}/audit-history")
async def get_audit_history(exception_id: str, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    from db.models import AuditLogEntry
    events = (
        db.query(AuditLogEntry)
        .filter(AuditLogEntry.exception_id == exception_id)
        .order_by(AuditLogEntry.timestamp.desc())
        .all()
    )
    return [
        {
            "id": e.id, "exception_id": e.exception_id, "event_type": e.event_type, "title": e.title,
            "description": e.description, "actor": e.actor, "timestamp": e.timestamp.isoformat(),
            "previous_status": e.previous_status, "new_status": e.new_status, "metadata": e.metadata_json,
        }
        for e in events
    ]


@router.get("/{exception_id}/agent-trace")
async def get_agent_trace(exception_id: str, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    logs = (
        db.query(AgentExecutionLog)
        .filter(AgentExecutionLog.exception_id == exception_id)
        .order_by(AgentExecutionLog.execution_order.asc())
        .all()
    )
    return [
        {
            "id": l.id, "agent_name": l.agent_name, "execution_order": l.execution_order,
            "input_summary": l.input_summary, "output_summary": l.output_summary,
            "prompt_version": l.prompt_version, "llm_provider": l.llm_provider, "llm_model": l.llm_model,
            "status": l.status, "duration_ms": l.duration_ms, "validation_result": l.validation_result,
            "error_details": l.error_details, "retry_count": l.retry_count,
            "started_at": l.started_at.isoformat() if l.started_at else None,
            "completed_at": l.completed_at.isoformat() if l.completed_at else None,
        }
        for l in logs
    ]
