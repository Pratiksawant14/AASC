from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.session import get_db
from db.models import Supplier, Inventory, Exception_, AuditLogEntry, ExceptionStatus, User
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

    return {
        "total_suppliers": total_suppliers,
        "active_exceptions": active_exceptions,
        "inventory_health": inventory_health,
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
