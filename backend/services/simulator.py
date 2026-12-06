"""Universal PostgreSQL SAVEPOINT Dry-Run Simulator.

Simulates any AI-composed multi-step ERP Action Plan inside a nested database
transaction (SAVEPOINT), computes the exact Before vs. After state diff, and
rolls back so live ERP data is never modified until a human approves.
"""
from sqlalchemy.orm import Session

from db.models import Inventory, PurchaseOrder, Material, Customer, DeliveryOrder
from agents.erp_tools import dispatch_tool_call
from services.erp_service import ERPError


def _snapshot_kpis(db: Session) -> dict:
    inv_rows = db.query(Inventory).all()
    return {
        "inventory_by_node": {
            f"{i.warehouse.name if i.warehouse else i.warehouse_id} — {i.material.name if i.material else i.material_id}": i.current_stock
            for i in inv_rows
        },
        "total_po_count": db.query(PurchaseOrder).count(),
        "total_po_value": round(sum(p.total_amount for p in db.query(PurchaseOrder).all()), 2),
        "dead_stock_skus": db.query(Material).filter(Material.is_dead_stock == True).count(),  # noqa: E712
        "total_credit_limit": round(sum(c.credit_limit for c in db.query(Customer).all()), 2),
        "delivered_count": db.query(DeliveryOrder).filter(DeliveryOrder.status == "Delivered").count(),
    }


def _compute_diff(before: dict, after: dict) -> list[str]:
    changes: list[str] = []
    for label, after_val in after["inventory_by_node"].items():
        before_val = before["inventory_by_node"].get(label, 0)
        if before_val != after_val:
            changes.append(f"{label} stock: {before_val} → {after_val} units")
    if before["total_po_count"] != after["total_po_count"]:
        changes.append(
            f"Active Purchase Orders: {before['total_po_count']} → {after['total_po_count']} "
            f"(+₹{after['total_po_value'] - before['total_po_value']:,.0f})"
        )
    if before["dead_stock_skus"] != after["dead_stock_skus"]:
        changes.append(f"Dead-Stock Products Flagged: {before['dead_stock_skus']} → {after['dead_stock_skus']} (Cleared)")
    if before["total_credit_limit"] != after["total_credit_limit"]:
        changes.append(
            f"Total Customer Credit Limit: ₹{before['total_credit_limit']:,.0f} → ₹{after['total_credit_limit']:,.0f}"
        )
    if before["delivered_count"] != after["delivered_count"]:
        changes.append(f"Completed Deliveries: {before['delivered_count']} → {after['delivered_count']}")
    return changes


def simulate_action_plan(db: Session, action_plan: list[dict], exception_id: str) -> dict:
    """Dry-runs an AI-composed action plan inside a SAVEPOINT and rolls it back."""
    if not action_plan:
        return {"feasible": True, "steps_executed": [], "state_diff": ["Advisory / escalation only (no DB mutation)."]}

    before = _snapshot_kpis(db)
    savepoint = db.begin_nested()
    executed_steps: list[str] = []
    try:
        for step in action_plan:
            summary = dispatch_tool_call(
                db, step["tool"], step.get("params", {}),
                actor_name="Dry-Run Simulator", reference_exception_id=exception_id,
            )
            executed_steps.append(summary)
        db.flush()
        after = _snapshot_kpis(db)
        diff = _compute_diff(before, after)
        savepoint.rollback()
        return {"feasible": True, "steps_executed": executed_steps, "state_diff": diff}
    except (ERPError, KeyError, ValueError, TypeError) as exc:
        savepoint.rollback()
        return {"feasible": False, "steps_executed": executed_steps, "state_diff": [], "error": str(exc)}


def execute_action_plan(db: Session, action_plan: list[dict], actor_name: str, exception_id: str) -> list[str]:
    """Commits an approved AI action plan to PostgreSQL for real."""
    effects: list[str] = []
    for step in action_plan:
        summary = dispatch_tool_call(
            db, step["tool"], step.get("params", {}),
            actor_name=actor_name, reference_exception_id=exception_id,
        )
        effects.append(summary)
    return effects
