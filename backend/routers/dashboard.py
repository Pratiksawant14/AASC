from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.session import get_db
from db.models import (
    Supplier, Inventory, Exception_, AuditLogEntry, ExceptionStatus, User,
    SalesOrder, SalesInvoice, LedgerEntry, Notification,
)
from deps import get_current_user

router = APIRouter()

_TERMINAL_STATUSES = {
    ExceptionStatus.EXECUTED.value,
    ExceptionStatus.REJECTED.value,
    ExceptionStatus.CANCELLED.value,
    ExceptionStatus.FAILED.value,
}


@router.get("/metrics")
async def get_dashboard_metrics(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    total_suppliers = db.query(Supplier).count()
    active_exceptions = db.query(Exception_).filter(~Exception_.status.in_(_TERMINAL_STATUSES)).count()

    inventory_items = db.query(Inventory).all()
    healthy = sum(1 for i in inventory_items if i.status == "Healthy")
    inventory_health = round((healthy / len(inventory_items)) * 100, 1) if inventory_items else None
    low_stock_count = sum(1 for i in inventory_items if i.status in ("Low Stock", "Critical"))
    stock_value = sum(i.current_stock * (i.material.unit_cost if i.material else 0) for i in inventory_items)

    invoices = db.query(SalesInvoice).all()
    sales_revenue = sum(i.subtotal for i in invoices)
    receivables = sum(max(0.0, i.total_amount - i.paid_amount) for i in invoices)
    payables = sum(s.outstanding_payable or 0.0 for s in db.query(Supplier).all())

    ledger = db.query(LedgerEntry).all()
    cash_in = sum(e.amount for e in ledger if e.account_code == "1010" and e.entry_type == "Debit")
    cash_out = sum(e.amount for e in ledger if e.account_code == "1010" and e.entry_type == "Credit")

    orders = db.query(SalesOrder).all()
    pending_orders = sum(1 for o in orders if o.status in ("Confirmed", "Packed"))
    delivered_orders = sum(1 for o in orders if o.status == "Delivered")
    unread_notifications = db.query(Notification).filter(Notification.is_read == False).count()  # noqa: E712

    return {
        "total_suppliers": total_suppliers,
        "active_exceptions": active_exceptions,
        "inventory_health": inventory_health,
        "sales_revenue": round(sales_revenue, 2),
        "cash_balance": round(cash_in - cash_out, 2),
        "receivables": round(receivables, 2),
        "payables": round(payables, 2),
        "stock_value": round(stock_value, 2),
        "low_stock_count": low_stock_count,
        "pending_orders": pending_orders,
        "delivered_orders": delivered_orders,
        "unread_notifications": unread_notifications,
    }


@router.get("/activity")
async def get_dashboard_activity(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    events = (
        db.query(AuditLogEntry)
        .order_by(AuditLogEntry.timestamp.desc())
        .limit(10)
        .all()
    )
    return [
        {
            "id": e.id,
            "timestamp": e.timestamp.isoformat(),
            "description": e.description or e.title,
            "type": e.event_type,
            "exception_id": e.exception_id,
        }
        for e in events
    ]
