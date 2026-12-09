"""Wholesale ERP endpoints for Sales, Procurement, Warehouses, Logistics, Customers,
Finance/Accounting, Reports/Analytics, Notifications, Users, and Audit Logs."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from db.session import get_db
from db.models import (
    Customer, Material, Warehouse, Inventory, Supplier, PurchaseOrder,
    SalesOrder, SalesInvoice, GoodsReceiptNote, DeliveryOrder,
    StockTransfer, LedgerEntry, Notification, AuditLogEntry, User,
)
from deps import get_current_user
from services.erp_service import (
    ERPError, create_sales_order, record_invoice_payment,
    create_purchase_order, receive_grn, create_stock_transfer, update_delivery_status,
)

router = APIRouter()


class SalesOrderItemIn(BaseModel):
    material_id: str
    quantity: int


class SalesOrderIn(BaseModel):
    customer_id: str
    warehouse_id: str
    items: list[SalesOrderItemIn]
    discount_pct: float = 0.0


class PaymentIn(BaseModel):
    amount: float


class PurchaseOrderIn(BaseModel):
    supplier_id: str
    material_id: str
    quantity: int


class GRNIn(BaseModel):
    purchase_order_id: str
    warehouse_id: str
    received_qty: int


class StockTransferIn(BaseModel):
    material_id: str
    from_warehouse_id: str
    to_warehouse_id: str
    quantity: int


class DeliveryStatusIn(BaseModel):
    status: str


# --- 1. Catalogue & Warehouses ---

@router.get("/materials")
async def list_materials(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return [
        {
            "id": m.id, "sku": m.sku, "name": m.name, "category": m.category,
            "brand": m.brand, "unit": m.unit, "unit_cost": m.unit_cost,
            "wholesale_price": m.wholesale_price, "gst_rate": m.gst_rate,
            "is_dead_stock": m.is_dead_stock,
        }
        for m in db.query(Material).all()
    ]


@router.get("/warehouses")
async def list_warehouses(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    warehouses = db.query(Warehouse).all()
    inv_rows = db.query(Inventory).all()
    transfers = db.query(StockTransfer).order_by(StockTransfer.created_at.desc()).all()
    out = []
    for w in warehouses:
        w_inv = [i for i in inv_rows if i.warehouse_id == w.id]
        out.append({
            "id": w.id, "name": w.name, "location": w.location,
            "sku_count": len(w_inv),
            "total_units": sum(i.current_stock for i in w_inv),
            "reserved_units": sum(i.reserved_stock or 0 for i in w_inv),
            "stock_value": sum(i.current_stock * (i.material.unit_cost if i.material else 0) for i in w_inv),
            "bins": [
                {
                    "inventory_id": i.id, "material_id": i.material_id,
                    "material_name": i.material.name if i.material else i.material_id,
                    "rack_bin": i.rack_bin or "GEN-01", "batch_number": i.batch_number or "N/A",
                    "current_stock": i.current_stock, "reserved_stock": i.reserved_stock or 0,
                    "available_stock": i.available_stock, "status": i.status,
                }
                for i in w_inv
            ],
        })
    return {
        "warehouses": out,
        "transfers": [
            {
                "id": t.id, "material_id": t.material_id,
                "material_name": t.material.name if t.material else t.material_id,
                "from_warehouse": t.from_warehouse.name if t.from_warehouse else t.from_warehouse_id,
                "to_warehouse": t.to_warehouse.name if t.to_warehouse else t.to_warehouse_id,
                "quantity": t.quantity, "status": t.status,
                "reference_exception_id": t.reference_exception_id,
                "created_at": t.created_at.isoformat(),
            }
            for t in transfers
        ],
    }


@router.post("/warehouses/transfers")
async def post_stock_transfer(
    data: StockTransferIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    try:
        trf = create_stock_transfer(
            db, data.material_id, data.from_warehouse_id, data.to_warehouse_id,
            data.quantity, actor_name=f"Warehouse ({user.name})",
        )
        return {"id": trf.id, "status": trf.status}
    except ERPError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- 2. Sales Management (Orders & Invoices) ---

@router.get("/sales/orders")
async def list_sales_orders(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    orders = db.query(SalesOrder).order_by(SalesOrder.created_at.desc()).all()
    return [
        {
            "id": o.id,
            "customer_id": o.customer_id,
            "customer_name": o.customer.name if o.customer else o.customer_id,
            "warehouse_name": o.warehouse.name if o.warehouse else "N/A",
            "status": o.status,
            "payment_terms_days": o.payment_terms_days,
            "subtotal": o.subtotal,
            "gst_amount": o.gst_amount,
            "total_amount": o.total_amount,
            "created_at": o.created_at.isoformat(),
            "items": [
                {
                    "material_id": it.material_id,
                    "material_name": it.material.name if it.material else it.material_id,
                    "quantity": it.quantity,
                    "unit_price": it.unit_price,
                    "line_total": it.line_total,
                }
                for it in o.items
            ],
        }
        for o in orders
    ]


@router.post("/sales/orders")
async def post_sales_order(
    data: SalesOrderIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    try:
        return create_sales_order(
            db, data.customer_id, data.warehouse_id,
            [i.model_dump() for i in data.items],
            discount_pct=data.discount_pct, actor_name=f"Sales ({user.name})",
        )
    except ERPError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- 3. Procurement Management (POs & GRNs) ---

@router.get("/procurement")
async def get_procurement(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    pos = db.query(PurchaseOrder).all()
    grns = db.query(GoodsReceiptNote).order_by(GoodsReceiptNote.received_at.desc()).all()
    reorder_alerts = [
        {
            "inventory_id": i.id, "material_id": i.material_id,
            "material_name": i.material.name if i.material else i.material_id,
            "warehouse_id": i.warehouse_id,
            "warehouse_name": i.warehouse.name if i.warehouse else i.warehouse_id,
            "available_stock": i.available_stock, "reorder_point": i.reorder_point,
        }
        for i in db.query(Inventory).all() if i.available_stock < i.reorder_point
    ]
    return {
        "purchase_orders": [
            {
                "id": p.id, "supplier_id": p.supplier_id,
                "supplier_name": p.supplier.name if p.supplier else p.supplier_id,
                "material_id": p.material_id,
                "material_name": p.material.name if p.material else p.material_id,
                "status": p.status, "quantity": p.quantity, "total_amount": p.total_amount,
                "expected_delivery_date": p.expected_delivery_date.isoformat() if p.expected_delivery_date else None,
            }
            for p in pos
        ],
        "grns": [
            {
                "id": g.id, "purchase_order_id": g.purchase_order_id,
                "warehouse_name": g.warehouse.name if g.warehouse else g.warehouse_id,
                "received_qty": g.received_qty, "status": g.status,
                "received_at": g.received_at.isoformat(),
            }
            for g in grns
        ],
        "reorder_alerts": reorder_alerts,
    }


@router.post("/procurement/orders")
async def post_purchase_order(
    data: PurchaseOrderIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    try:
        po = create_purchase_order(
            db, data.supplier_id, data.material_id, data.quantity, actor_name=f"Procurement ({user.name})"
        )
        return {"id": po.id, "status": po.status, "total_amount": po.total_amount}
    except ERPError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/procurement/grn")
async def post_grn(
    data: GRNIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    try:
        return receive_grn(
            db, data.purchase_order_id, data.warehouse_id, data.received_qty,
            actor_name=f"Warehouse ({user.name})",
        )
    except ERPError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- 4. Customers (CRM) ---

@router.get("/customers")
async def list_customers(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return [
        {
            "id": c.id, "name": c.name, "gstin": c.gstin, "city": c.city,
            "contact_email": c.contact_email, "phone": c.phone,
            "credit_limit": c.credit_limit, "payment_terms_days": c.payment_terms_days,
            "outstanding_balance": c.outstanding_balance, "segment": c.segment,
            "available_credit": max(0.0, c.credit_limit - c.outstanding_balance),
        }
        for c in db.query(Customer).all()
    ]


# --- 5. Logistics & Distribution ---

@router.get("/logistics/deliveries")
async def list_deliveries(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return [
        {
            "id": d.id, "sales_order_id": d.sales_order_id,
            "warehouse_name": d.warehouse.name if d.warehouse else d.warehouse_id,
            "vehicle_number": d.vehicle_number, "driver_name": d.driver_name,
            "route": d.route, "status": d.status, "freight_cost": d.freight_cost,
            "pod_confirmed": d.pod_confirmed,
            "dispatched_at": d.dispatched_at.isoformat() if d.dispatched_at else None,
        }
        for d in db.query(DeliveryOrder).order_by(DeliveryOrder.created_at.desc()).all()
    ]


@router.post("/logistics/deliveries/{delivery_id}/status")
async def change_delivery_status(
    delivery_id: str, data: DeliveryStatusIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    try:
        d = update_delivery_status(db, delivery_id, data.status, actor_name=f"Logistics ({user.name})")
        return {"id": d.id, "status": d.status, "pod_confirmed": d.pod_confirmed}
    except ERPError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- 6. Finance, Accounting, Receivables, Payables ---

@router.get("/finance/overview")
async def finance_overview(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    invoices = db.query(SalesInvoice).order_by(SalesInvoice.created_at.desc()).all()
    suppliers = db.query(Supplier).all()
    ledger = db.query(LedgerEntry).order_by(LedgerEntry.entry_date.desc()).all()

    cash_in = sum(e.amount for e in ledger if e.account_code == "1010" and e.entry_type == "Debit")
    cash_out = sum(e.amount for e in ledger if e.account_code == "1010" and e.entry_type == "Credit")
    cash_balance = cash_in - cash_out
    total_receivables = sum(max(0.0, i.total_amount - i.paid_amount) for i in invoices)
    total_payables = sum(s.outstanding_payable or 0.0 for s in suppliers)
    total_revenue = sum(i.subtotal for i in invoices)
    total_gst = sum(i.gst_amount for i in invoices)
    expenses = sum(e.amount for e in ledger if e.account_code.startswith("5"))

    return {
        "cash_balance": cash_balance,
        "total_receivables": total_receivables,
        "total_payables": total_payables,
        "working_capital": cash_balance + total_receivables - total_payables,
        "total_revenue": total_revenue,
        "total_gst": total_gst,
        "total_expenses": expenses,
        "net_profit_est": total_revenue - expenses,
        "invoices": [
            {
                "id": i.id, "invoice_number": i.invoice_number,
                "sales_order_id": i.sales_order_id,
                "customer_name": i.customer.name if i.customer else i.customer_id,
                "subtotal": i.subtotal, "gst_amount": i.gst_amount,
                "total_amount": i.total_amount, "paid_amount": i.paid_amount,
                "balance_due": round(i.total_amount - i.paid_amount, 2),
                "due_date": i.due_date.isoformat() if i.due_date else None,
                "status": i.status,
            }
            for i in invoices
        ],
        "payables": [
            {
                "supplier_id": s.id, "supplier_name": s.name,
                "payment_terms_days": s.payment_terms_days,
                "outstanding_payable": s.outstanding_payable or 0.0,
            }
            for s in suppliers
        ],
        "ledger": [
            {
                "id": l.id, "entry_date": l.entry_date.isoformat(),
                "account_code": l.account_code, "account_name": l.account_name,
                "entry_type": l.entry_type, "amount": l.amount,
                "reference_type": l.reference_type, "reference_id": l.reference_id,
                "description": l.description,
            }
            for l in ledger
        ],
    }


@router.post("/finance/invoices/{invoice_id}/pay")
async def pay_invoice(
    invoice_id: str, data: PaymentIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    try:
        return record_invoice_payment(db, invoice_id, data.amount, actor_name=f"Finance ({user.name})")
    except ERPError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- 7. Reports & Analytics / Working Capital / Forecasting ---

@router.get("/analytics")
async def analytics_overview(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    materials = db.query(Material).all()
    inv_rows = db.query(Inventory).all()
    invoices = db.query(SalesInvoice).all()

    sku_metrics = []
    for m in materials:
        m_inv = [i for i in inv_rows if i.material_id == m.id]
        stock = sum(i.current_stock for i in m_inv)
        margin_pct = round(((m.wholesale_price - m.unit_cost) / m.wholesale_price) * 100, 1) if m.wholesale_price else 0.0
        sku_metrics.append({
            "sku": m.sku, "name": m.name, "category": m.category, "brand": m.brand,
            "stock_units": stock, "stock_value": round(stock * m.unit_cost, 2),
            "unit_cost": m.unit_cost, "wholesale_price": m.wholesale_price,
            "margin_pct": margin_pct, "is_dead_stock": m.is_dead_stock,
        })

    return {
        "sku_metrics": sku_metrics,
        "total_inventory_value": sum(s["stock_value"] for s in sku_metrics),
        "dead_stock_value": sum(s["stock_value"] for s in sku_metrics if s["is_dead_stock"]),
        "total_billed": sum(i.total_amount for i in invoices),
        "collected": sum(i.paid_amount for i in invoices),
    }


# --- 8. Notifications, Users, Global Audit Logs ---

@router.get("/notifications")
async def list_notifications(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return [
        {
            "id": n.id, "title": n.title, "message": n.message,
            "severity": n.severity, "module": n.module,
            "is_read": n.is_read, "created_at": n.created_at.isoformat(),
        }
        for n in db.query(Notification).order_by(Notification.created_at.desc()).all()
    ]


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
):
    n = db.get(Notification, notification_id)
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.get("/users")
async def list_users(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return [
        {
            "id": u.id, "name": u.name, "email": u.email,
            "role": u.role, "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in db.query(User).all()
    ]


@router.get("/audit-logs")
async def list_all_audit_logs(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return [
        {
            "id": a.id, "exception_id": a.exception_id, "actor": a.actor,
            "event_type": a.event_type, "title": a.title, "description": a.description,
            "previous_status": a.previous_status, "new_status": a.new_status,
            "timestamp": a.timestamp.isoformat(),
        }
        for a in db.query(AuditLogEntry).order_by(AuditLogEntry.timestamp.desc()).limit(100).all()
    ]


@router.post("/watchdog/scan")
async def run_watchdog_scan(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from services.watchdog import run_signal_scan
    return run_signal_scan(db, actor=f"Watchdog ({user.name})")


@router.get("/decision-intelligence/causal-graph")
async def get_causal_graph(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    from db.models import Exception_, ExceptionLink
    from services.causal_engine import build_causal_links, score_exceptions
    build_causal_links(db)
    score_exceptions(db)
    db.commit()
    links = db.query(ExceptionLink).all()
    excs = {e.id: e for e in db.query(Exception_).all()}
    return {
        "links": [
            {
                "id": l.id,
                "parent_id": l.parent_exception_id,
                "parent_title": excs[l.parent_exception_id].title if l.parent_exception_id in excs else l.parent_exception_id,
                "child_id": l.child_exception_id,
                "child_title": excs[l.child_exception_id].title if l.child_exception_id in excs else l.child_exception_id,
                "relationship_type": l.relationship_type,
                "reason": l.reason,
            }
            for l in links
        ]
    }


@router.get("/finance/cash-forecast")
async def get_cash_forecast(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    from services.cash_forecast import build_cash_forecast
    return build_cash_forecast(db)


@router.get("/decision-intelligence/portfolio")
async def get_decision_portfolio(
    conservative: bool = False, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
):
    from services.portfolio_optimizer import optimize_working_capital_portfolio
    return optimize_working_capital_portfolio(db, conservative=conservative)


class OutcomeIn(BaseModel):
    entity_type: str
    entity_id: str
    metric_name: str
    predicted_value: float
    actual_value: float
    exception_id: str | None = None


@router.get("/decision-intelligence/economics")
async def get_economics(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    from services.electronics_economics import evaluate_economics
    return evaluate_economics(db)


@router.post("/decision-intelligence/outcomes")
async def post_outcome(
    data: OutcomeIn, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
):
    from services.electronics_economics import record_and_calibrate_outcome
    return record_and_calibrate_outcome(
        db, data.entity_type, data.entity_id, data.metric_name,
        data.predicted_value, data.actual_value, data.exception_id,
    )
