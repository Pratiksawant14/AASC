"""Universal PostgreSQL SAVEPOINT Dry-Run Simulator.

Simulates any AI-composed multi-step ERP Action Plan inside a nested database
transaction (SAVEPOINT), computes the exact Before vs. After state diff, and
rolls back so live ERP data is never modified until a human approves.
"""
from sqlalchemy.orm import Session

from db.models import (
    Inventory, PurchaseOrder, Material, Customer, DeliveryOrder,
    SalesOrder, SalesInvoice, LedgerEntry, Supplier,
)
from agents.erp_tools import dispatch_tool_call
from services.erp_service import ERPError


def _snapshot_kpis(db: Session) -> dict:
    inv_rows = db.query(Inventory).all()
    ledger = db.query(LedgerEntry).filter(LedgerEntry.account_code == "1010").all()
    cash = sum(e.amount for e in ledger if e.entry_type == "Debit") - sum(e.amount for e in ledger if e.entry_type == "Credit")
    return {
        "inventory_by_node": {
            f"{i.warehouse.name if i.warehouse else i.warehouse_id} — {i.material.name if i.material else i.material_id}": i.current_stock
            for i in inv_rows
        },
        "total_po_count": db.query(PurchaseOrder).filter(PurchaseOrder.status != "Cancelled").count(),
        "cancelled_po_count": db.query(PurchaseOrder).filter(PurchaseOrder.status == "Cancelled").count(),
        "total_po_value": round(sum(p.total_amount for p in db.query(PurchaseOrder).filter(PurchaseOrder.status != "Cancelled").all()), 2),
        "active_so_count": db.query(SalesOrder).filter(SalesOrder.status != "Cancelled").count(),
        "dead_stock_skus": db.query(Material).filter(Material.is_dead_stock == True).count(),  # noqa: E712
        "total_credit_limit": round(sum(c.credit_limit for c in db.query(Customer).all()), 2),
        "total_receivables": round(sum(max(0.0, i.total_amount - i.paid_amount) for i in db.query(SalesInvoice).filter(SalesInvoice.status != "Cancelled").all()), 2),
        "total_payables": round(sum(s.outstanding_payable or 0.0 for s in db.query(Supplier).all()), 2),
        "bank_cash": round(cash, 2),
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
            f"(Δ₹{after['total_po_value'] - before['total_po_value']:+,.0f})"
        )
    if before["cancelled_po_count"] != after["cancelled_po_count"]:
        changes.append(f"Cancelled Purchase Orders: {before['cancelled_po_count']} → {after['cancelled_po_count']}")
    if before["active_so_count"] != after["active_so_count"]:
        changes.append(f"Active Sales Orders: {before['active_so_count']} → {after['active_so_count']}")
    if before["dead_stock_skus"] != after["dead_stock_skus"]:
        changes.append(f"Dead-Stock Products Flagged: {before['dead_stock_skus']} → {after['dead_stock_skus']} (Cleared)")
    if before["total_credit_limit"] != after["total_credit_limit"]:
        changes.append(
            f"Total Customer Credit Limit: ₹{before['total_credit_limit']:,.0f} → ₹{after['total_credit_limit']:,.0f}"
        )
    if before["total_receivables"] != after["total_receivables"]:
        changes.append(f"Accounts Receivable: ₹{before['total_receivables']:,.0f} → ₹{after['total_receivables']:,.0f}")
    if before["bank_cash"] != after["bank_cash"]:
        changes.append(f"Operating Bank Cash: ₹{before['bank_cash']:,.0f} → ₹{after['bank_cash']:,.0f}")
    if before["delivered_count"] != after["delivered_count"]:
        changes.append(f"Completed Deliveries: {before['delivered_count']} → {after['delivered_count']}")
    return changes


def _active_watchdog_breaches(db: Session) -> set[str]:
    """Watchdog threshold check inside SAVEPOINT to detect secondary exceptions induced or resolved."""
    breaches: set[str] = set()
    for inv in db.query(Inventory).all():
        wh = inv.warehouse.name if inv.warehouse else inv.warehouse_id
        mat = inv.material.name if inv.material else inv.material_id
        if inv.available_stock < inv.reorder_point:
            breaches.add(f"Low Stock: {mat} at {wh}")
        if inv.reorder_point > 0 and inv.current_stock > inv.reorder_point * 3:
            breaches.add(f"Overstock: {mat} at {wh}")
    for mat in db.query(Material).filter(Material.is_dead_stock == True).all():  # noqa: E712
        breaches.add(f"Dead Stock: {mat.name}")
    for cus in db.query(Customer).all():
        if cus.credit_limit > 0 and (cus.outstanding_balance / cus.credit_limit) >= 0.80:
            breaches.add(f"Credit Risk: {cus.name}")
    for d in db.query(DeliveryOrder).filter(DeliveryOrder.status == "Packed").all():
        breaches.add(f"Pending Dispatch: {d.id}")
    ledger = db.query(LedgerEntry).filter(LedgerEntry.account_code == "1010").all()
    if ledger:
        cash = sum(e.amount for e in ledger if e.entry_type == "Debit") - sum(e.amount for e in ledger if e.entry_type == "Credit")
        payables = sum(s.outstanding_payable or 0.0 for s in db.query(Supplier).all())
        if cash < 500000.0:
            breaches.add("Low Cash Reserve")
        if payables > cash:
            breaches.add("Payables Exceed Available Cash")
    return breaches


def simulate_action_plan(db: Session, action_plan: list[dict], exception_id: str) -> dict:
    """Dry-runs an AI-composed action plan inside a SAVEPOINT and rolls it back."""
    if not action_plan:
        return {
            "feasible": True, "steps_executed": [],
            "state_diff": ["Advisory / escalation only (no DB mutation)."],
            "new_exceptions_induced": [], "exceptions_resolved": [],
        }

    before = _snapshot_kpis(db)
    breaches_before = _active_watchdog_breaches(db)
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
        breaches_after = _active_watchdog_breaches(db)
        diff = _compute_diff(before, after)
        induced = sorted(breaches_after - breaches_before)
        resolved = sorted(breaches_before - breaches_after)
        savepoint.rollback()
        return {
            "feasible": True,
            "steps_executed": executed_steps,
            "state_diff": diff,
            "new_exceptions_induced": induced,
            "exceptions_resolved": resolved,
        }
    except (ERPError, KeyError, ValueError, TypeError) as exc:
        savepoint.rollback()
        return {
            "feasible": False, "steps_executed": executed_steps,
            "state_diff": [], "new_exceptions_induced": [], "exceptions_resolved": [],
            "error": str(exc),
        }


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
