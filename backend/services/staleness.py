"""Event-Driven Recommendation Staleness & Zero-LLM Re-Validation (Gap 09).

Whenever an ERP transaction mutates cash, inventory, or orders, active Pending Approval
recovery options are re-checked via PostgreSQL SAVEPOINT simulation at 0 LLM cost.
"""
from sqlalchemy.orm import Session

from db.models import Exception_, ExceptionStatus, RecoveryOption
from services.simulator import simulate_action_plan


def revalidate_pending_options(db: Session, trigger_event: str) -> int:
    """Re-simulates Pending Approval options; marks any newly-infeasible option as stale."""
    pending_excs = (
        db.query(Exception_)
        .filter(Exception_.status == ExceptionStatus.PENDING_APPROVAL)
        .all()
    )
    stale_count = 0
    for exc in pending_excs:
        options = db.query(RecoveryOption).filter(RecoveryOption.exception_id == exc.id).all()
        for opt in options:
            action_plan = (opt.calculation_reference or {}).get("action_plan")
            if not action_plan:
                continue
            sim = simulate_action_plan(db, action_plan, exc.id)
            if not sim.get("feasible", True):
                opt.is_stale = True
                opt.staleness_reason = f"Invalidated after {trigger_event}: {sim.get('error', 'Constraint failed')}"
                stale_count += 1
            else:
                opt.is_stale = False
                opt.staleness_reason = None
    if stale_count > 0:
        db.flush()
    return stale_count
