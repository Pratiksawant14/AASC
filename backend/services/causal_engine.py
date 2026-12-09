"""Causal Cascade Clustering & Dynamic Business-Impact Scoring Engine (Gaps 02 & 14).

Links related Watchdog/manual exceptions into verified causal chains (via shared FKs)
and suspected financial correlations (via shared cash-pool pressure), and ranks
exceptions by real INR financial exposure and urgency rather than static severity tags.
"""
from sqlalchemy.orm import Session

from db.models import (
    Exception_, ExceptionLink, ExceptionStatus, PurchaseOrder,
    Inventory, Customer, Material, SalesOrderItem,
)

_TERMINAL = {
    ExceptionStatus.EXECUTED.value,
    ExceptionStatus.REJECTED.value,
    ExceptionStatus.CANCELLED.value,
}


def compute_exception_exposure(db: Session, exc: Exception_) -> tuple[float, float]:
    """Returns (financial_exposure_inr, impact_score) grounded in live ERP records."""
    exposure = 0.0
    urgency = 1.0

    if exc.purchase_order_id:
        po = db.get(PurchaseOrder, exc.purchase_order_id)
        if po:
            exposure += float(po.total_amount or 0.0)
            so_items = db.query(SalesOrderItem).filter(SalesOrderItem.material_id == po.material_id).all()
            exposure += sum(float(i.line_total or 0.0) for i in so_items)

    if exc.type in ("Dead Stock Lockup", "Overstock", "Inventory Concentration Risk"):
        for mat in db.query(Material).all():
            if mat.name in exc.title or mat.sku in exc.title:
                qty = sum(i.current_stock for i in db.query(Inventory).filter(Inventory.material_id == mat.id).all())
                exposure = max(exposure, float(qty * mat.unit_cost))
                break

    if exc.type in ("Customer Credit Risk", "Credit Limit Breach", "Customer Concentration Risk", "Overdue Invoice", "Severe Payment Overdue"):
        for cus in db.query(Customer).all():
            if cus.name in exc.title:
                exposure = max(exposure, float(cus.outstanding_balance or 0.0))
                break

    if exc.type in ("Supplier Payment Due Risk", "Low Cash Balance", "Working Capital Lockup"):
        exposure = max(exposure, 500000.0)

    if exc.priority == "P1" or exc.severity == "Critical":
        urgency = 1.5
    elif exc.priority == "P2" or exc.severity == "High":
        urgency = 1.2

    if exc.delay_days and exc.delay_days > 0:
        urgency += min(0.5, exc.delay_days * 0.03)

    # Impact score scaled in Lakhs * urgency + downstream link bonus
    child_count = db.query(ExceptionLink).filter(ExceptionLink.parent_exception_id == exc.id).count()
    score = round((exposure / 100000.0) * urgency + (child_count * 2.5), 2)
    return round(exposure, 2), score


def score_exceptions(db: Session) -> None:
    open_excs = db.query(Exception_).filter(~Exception_.status.in_(_TERMINAL)).all()
    for exc in open_excs:
        exp, score = compute_exception_exposure(db, exc)
        exc.financial_exposure_inr = exp
        exc.impact_score = score
    db.flush()


def _link_exists(db: Session, parent_id: str, child_id: str) -> bool:
    return (
        db.query(ExceptionLink)
        .filter(
            ExceptionLink.parent_exception_id == parent_id,
            ExceptionLink.child_exception_id == child_id,
        )
        .first()
        is not None
    )


def build_causal_links(db: Session) -> list[dict]:
    """Identifies verified causal chains and suspected cash-pool correlations among open exceptions."""
    open_excs = db.query(Exception_).filter(~Exception_.status.in_(_TERMINAL)).all()
    created: list[dict] = []

    def add_link(parent: Exception_, child: Exception_, rel_type: str, reason: str):
        if parent.id == child.id or _link_exists(db, parent.id, child.id):
            return
        lnk = ExceptionLink(
            parent_exception_id=parent.id,
            child_exception_id=child.id,
            relationship_type=rel_type,
            reason=reason,
        )
        db.add(lnk)
        created.append({
            "parent_id": parent.id, "child_id": child.id,
            "relationship_type": rel_type, "reason": reason,
        })

    # 1. Verified Causal: Supplier/PO Delay -> Warehouse Stockout / Sales Fulfilment Risk
    po_delays = [e for e in open_excs if e.purchase_order_id and e.type in ("Supplier Delay", "Supplier Delivery Delay", "Shipment Disruption")]
    stock_risks = [e for e in open_excs if e.type in ("Warehouse Stockout", "Actual Stockout", "Warehouse Imbalance", "Sales Order Fulfilment Risk")]
    for p in po_delays:
        po = db.get(PurchaseOrder, p.purchase_order_id)
        if not po:
            continue
        mat_name = po.material.name if po.material else po.material_id
        for s in stock_risks:
            if s.purchase_order_id == p.purchase_order_id or mat_name in s.title or po.material_id in (s.reason or ""):
                add_link(p, s, "verified_causal", f"Shared delayed material {mat_name} ({po.id}).")

    # 2. Suspected Financial Correlation: Customer Credit/Overdue -> Cash / Payables Pressure -> Supply Hold
    receivable_risks = [e for e in open_excs if e.type in ("Customer Credit Risk", "Credit Limit Breach", "Overdue Invoice", "Severe Payment Overdue")]
    cash_risks = [e for e in open_excs if e.type in ("Low Cash Balance", "Supplier Payment Due Risk", "Working Capital Lockup")]
    for r in receivable_risks:
        for c in cash_risks:
            add_link(r, c, "suspected_correlation", "Uncollected retailer receivables tighten operating cash available for supplier payables.")

    for c in cash_risks:
        for p in po_delays:
            add_link(c, p, "suspected_correlation", "Cash/payable constraint can delay supplier release or emergency replenishment.")

    db.flush()
    return created
