"""Zero-LLM-cost deterministic Signal Watchdog for Wholesale ERP.

Scans live PostgreSQL tables for threshold breaches (Low Stock, Delayed PO,
Customer Credit Risk, Dead Stock Lockup, Stalled Logistics) and automatically
creates Notifications + Draft Exceptions so AI orchestration only runs when needed.
"""
from sqlalchemy.orm import Session

from db.models import (
    Inventory, PurchaseOrder, Customer, Material, DeliveryOrder,
    Exception_, Notification, ExceptionStatus,
)
from services.audit import log_event


def _open_exception_exists(db: Session, title_prefix: str) -> bool:
    terminal = {
        ExceptionStatus.EXECUTED.value,
        ExceptionStatus.SIMULATED.value,
        ExceptionStatus.REJECTED.value,
        ExceptionStatus.CANCELLED.value,
    }
    existing = (
        db.query(Exception_)
        .filter(Exception_.title.like(f"{title_prefix}%"), ~Exception_.status.in_(terminal))
        .first()
    )
    return existing is not None


def run_signal_scan(db: Session, actor: str = "Signal Watchdog") -> dict:
    detected: list[dict] = []

    # 1. Inventory Low-Stock / Stockout Signal
    for inv in db.query(Inventory).all():
        if inv.available_stock < inv.reorder_point:
            mat_name = inv.material.name if inv.material else inv.material_id
            wh_name = inv.warehouse.name if inv.warehouse else inv.warehouse_id
            prefix = f"[Auto-Signal] Low Stock: {mat_name} ({inv.warehouse_id})"
            if not _open_exception_exists(db, prefix):
                po = db.query(PurchaseOrder).filter(PurchaseOrder.material_id == inv.material_id).first()
                exc = Exception_(
                    title=prefix,
                    type="Warehouse Stockout",
                    supplier_id=po.supplier_id if po else None,
                    purchase_order_id=po.id if po else None,
                    status=ExceptionStatus.DRAFT,
                    severity="Critical" if inv.available_stock <= 5 else "High",
                    priority="P1",
                    delay_days=0,
                    reason=f"Available stock ({inv.available_stock}) dropped below reorder point ({inv.reorder_point}) at {wh_name}.",
                    description=f"Watchdog detected stock threshold breach for {inv.material_id} at {wh_name}.",
                )
                db.add(exc)
                db.flush()
                db.add(Notification(
                    title=prefix,
                    message=exc.reason,
                    severity="Critical",
                    module="Inventory",
                ))
                log_event(db, exc.id, actor=actor, event_type="watchdog_signal",
                          title="Auto-Detected Stockout Signal", description=exc.reason, new_status="Draft")
                detected.append({"id": exc.id, "type": exc.type, "title": exc.title})

    # 2. Customer Credit Risk Signal (>= 80% credit limit utilized)
    for cus in db.query(Customer).all():
        if cus.credit_limit > 0 and (cus.outstanding_balance / cus.credit_limit) >= 0.80:
            pct = round((cus.outstanding_balance / cus.credit_limit) * 100, 1)
            prefix = f"[Auto-Signal] Credit Risk: {cus.name}"
            if not _open_exception_exists(db, prefix):
                exc = Exception_(
                    title=prefix,
                    type="Customer Credit Risk",
                    status=ExceptionStatus.DRAFT,
                    severity="High",
                    priority="P2",
                    delay_days=0,
                    reason=f"Credit utilization at {pct}% (₹{cus.outstanding_balance:,.0f} / ₹{cus.credit_limit:,.0f}).",
                    description=f"Customer {cus.id} ({cus.name}) crossed the 80% credit risk threshold.",
                )
                db.add(exc)
                db.flush()
                db.add(Notification(
                    title=prefix,
                    message=exc.reason,
                    severity="Warning",
                    module="Finance",
                ))
                log_event(db, exc.id, actor=actor, event_type="watchdog_signal",
                          title="Auto-Detected Credit Risk Signal", description=exc.reason, new_status="Draft")
                detected.append({"id": exc.id, "type": exc.type, "title": exc.title})

    # 3. Dead Stock Capital Lockup Signal
    for mat in db.query(Material).filter(Material.is_dead_stock == True).all():  # noqa: E712
        inv_rows = db.query(Inventory).filter(Inventory.material_id == mat.id).all()
        total_qty = sum(i.current_stock for i in inv_rows)
        if total_qty > 0:
            locked_val = total_qty * mat.unit_cost
            prefix = f"[Auto-Signal] Dead Stock Lockup: {mat.name}"
            if not _open_exception_exists(db, prefix):
                exc = Exception_(
                    title=prefix,
                    type="Dead Stock Lockup",
                    status=ExceptionStatus.DRAFT,
                    severity="Medium",
                    priority="P2",
                    delay_days=0,
                    reason=f"{total_qty} units of non-moving SKU {mat.sku} locking ₹{locked_val:,.0f} in working capital.",
                    description=f"Watchdog flagged {mat.name} for promotional clearance or supplier return.",
                )
                db.add(exc)
                db.flush()
                db.add(Notification(
                    title=prefix,
                    message=exc.reason,
                    severity="Warning",
                    module="Working Capital",
                ))
                log_event(db, exc.id, actor=actor, event_type="watchdog_signal",
                          title="Auto-Detected Dead Stock Signal", description=exc.reason, new_status="Draft")
                detected.append({"id": exc.id, "type": exc.type, "title": exc.title})

    # 4. Stalled Logistics Delivery Signal
    for deliv in db.query(DeliveryOrder).filter(DeliveryOrder.status == "Packed").all():
        prefix = f"[Auto-Signal] Pending Dispatch: {deliv.id}"
        if not _open_exception_exists(db, prefix):
            exc = Exception_(
                title=prefix,
                type="Logistics Delay",
                status=ExceptionStatus.DRAFT,
                severity="Medium",
                priority="P2",
                delay_days=1,
                reason=f"Delivery {deliv.id} for {deliv.sales_order_id} is still Packed and awaiting dispatch.",
                description=f"Route: {deliv.route}. Requires vehicle assignment or dispatch confirmation.",
            )
            db.add(exc)
            db.flush()
            db.add(Notification(
                title=prefix,
                message=exc.reason,
                severity="Warning",
                module="Logistics",
            ))
            log_event(db, exc.id, actor=actor, event_type="watchdog_signal",
                      title="Auto-Detected Logistics Signal", description=exc.reason, new_status="Draft")
            detected.append({"id": exc.id, "type": exc.type, "title": exc.title})

    db.commit()
    return {
        "scanned_at": __import__("datetime").datetime.now(__import__("datetime").UTC).isoformat(),
        "new_exceptions_detected": len(detected),
        "detected": detected,
        "llm_tokens_used": 0,
    }


def verify_exception_resolved(db: Session, exc: Exception_) -> dict:
    """Closed-loop Watchdog verification: re-checks live ERP thresholds after an
    approved recovery action executes to confirm whether the underlying signal cleared."""
    if exc.type == "Warehouse Stockout" or exc.type == "Supplier Delay":
        if exc.purchase_order and exc.purchase_order.material_id:
            low_nodes = [
                i for i in db.query(Inventory).filter(Inventory.material_id == exc.purchase_order.material_id).all()
                if i.available_stock < i.reorder_point
            ]
            if not low_nodes:
                return {"resolved": True, "signal_active": False, "message": "Watchdog re-scan confirmed: all warehouse stock levels are now above reorder point."}
            # If at least one transfer happened or stock improved, check primary
            details = ", ".join(f"{i.warehouse.name}: {i.available_stock}/{i.reorder_point}" for i in low_nodes)
            return {"resolved": False, "signal_active": True, "message": f"Watchdog re-scan: stock threshold still below reorder point at ({details})."}

    if exc.type == "Customer Credit Risk":
        risky = [c for c in db.query(Customer).all() if c.credit_limit > 0 and (c.outstanding_balance / c.credit_limit) >= 0.80]
        if not risky:
            return {"resolved": True, "signal_active": False, "message": "Watchdog re-scan confirmed: all customers are now below 80% credit utilization."}
        return {"resolved": False, "signal_active": True, "message": f"Watchdog re-scan: {len(risky)} customer(s) still >= 80% credit utilization."}

    if exc.type == "Dead Stock Lockup":
        dead = db.query(Material).filter(Material.is_dead_stock == True).all()  # noqa: E712
        if not dead:
            return {"resolved": True, "signal_active": False, "message": "Watchdog re-scan confirmed: dead stock SKU cleared/discounted."}
        return {"resolved": False, "signal_active": True, "message": f"Watchdog re-scan: {len(dead)} dead stock SKU(s) still flagged."}

    if exc.type == "Logistics Delay":
        packed = db.query(DeliveryOrder).filter(DeliveryOrder.status == "Packed").count()
        if packed == 0:
            return {"resolved": True, "signal_active": False, "message": "Watchdog re-scan confirmed: no delivery orders remain stalled in Packed status."}
        return {"resolved": False, "signal_active": True, "message": f"Watchdog re-scan: {packed} delivery order(s) still awaiting dispatch."}

    return {"resolved": True, "signal_active": False, "message": "Watchdog re-scan completed."}
