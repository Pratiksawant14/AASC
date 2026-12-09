"""30-Day Rolling Cash-Flow & Uncertainty Projector (Gaps 04 & 08).

Distinguishes confirmed bank cash from probability-weighted customer collections
(Base P50 vs Conservative P10) and projects 7/14/30-day liquidity shortfalls.
"""
from datetime import datetime, timedelta, UTC
from sqlalchemy.orm import Session

from db.models import LedgerEntry, SalesInvoice, Supplier, PurchaseOrder, Customer, Material, Inventory

SEGMENT_COLLECTION_PROB = {
    "High-Value": 0.90,
    "Regular": 0.75,
    "Risky": 0.45,
}
MIN_OPERATING_RESERVE = 500000.0


def build_cash_forecast(db: Session) -> dict:
    now = datetime.now(UTC)
    ledger = db.query(LedgerEntry).all()
    cash_in = sum(e.amount for e in ledger if e.account_code == "1010" and e.entry_type == "Debit")
    cash_out = sum(e.amount for e in ledger if e.account_code == "1010" and e.entry_type == "Credit")
    confirmed_cash = round(cash_in - cash_out, 2)

    invoices = db.query(SalesInvoice).filter(SalesInvoice.status != "Paid").all()
    suppliers = db.query(Supplier).all()
    pending_pos = db.query(PurchaseOrder).filter(PurchaseOrder.status.in_(["Pending", "Delayed"])).all()

    horizons = [7, 14, 30]
    projections = []

    for days in horizons:
        cutoff = now + timedelta(days=days)
        inflow_p50 = 0.0
        inflow_p10 = 0.0
        for inv in invoices:
            due = inv.due_date.replace(tzinfo=UTC) if inv.due_date else now + timedelta(days=30)
            if due <= cutoff:
                bal = max(0.0, inv.total_amount - inv.paid_amount)
                cus = db.get(Customer, inv.customer_id)
                prob = SEGMENT_COLLECTION_PROB.get(cus.segment if cus else "Regular", 0.75)
                inflow_p50 += bal * prob
                inflow_p10 += bal * max(0.15, prob - 0.30)

        # Outflows: supplier payables + pending POs due within horizon
        ap_outflow = sum(
            (s.outstanding_payable or 0.0) for s in suppliers
            if (s.payment_terms_days or 30) <= days or days >= 30
        )
        po_outflow = sum(
            p.total_amount for p in pending_pos
            if p.expected_delivery_date and p.expected_delivery_date.replace(tzinfo=UTC) <= cutoff
        )
        total_outflow = round(ap_outflow + po_outflow, 2)

        proj_p50 = round(confirmed_cash + inflow_p50 - total_outflow, 2)
        proj_p10 = round(confirmed_cash + inflow_p10 - total_outflow, 2)
        shortfall_p10 = round(max(0.0, MIN_OPERATING_RESERVE - proj_p10), 2)

        projections.append({
            "horizon_days": days,
            "confirmed_cash": confirmed_cash,
            "expected_inflows_p50": round(inflow_p50, 2),
            "conservative_inflows_p10": round(inflow_p10, 2),
            "committed_outflows": total_outflow,
            "projected_cash_p50": proj_p50,
            "projected_cash_p10": proj_p10,
            "reserve_shortfall_p10": shortfall_p10,
        })

    # Actionable liquidity levers
    dead_stock_val = 0.0
    for mat in db.query(Material).filter(Material.is_dead_stock == True).all():  # noqa: E712
        qty = sum(i.current_stock for i in db.query(Inventory).filter(Inventory.material_id == mat.id).all())
        dead_stock_val += qty * mat.unit_cost * 0.85

    return {
        "confirmed_cash": confirmed_cash,
        "min_operating_reserve": MIN_OPERATING_RESERVE,
        "investable_cash": round(max(0.0, confirmed_cash - MIN_OPERATING_RESERVE), 2),
        "projections": projections,
        "liquidity_levers": {
            "collectable_receivables": round(sum(max(0.0, i.total_amount - i.paid_amount) for i in invoices), 2),
            "recoverable_dead_stock_est": round(dead_stock_val, 2),
            "deferrable_po_commitments": round(sum(p.total_amount for p in pending_pos), 2),
        },
    }
