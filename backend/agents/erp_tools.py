"""Read-Only ERP-RAG snapshot + Typed ERP Action Tool Registry.

Read-only tools let the AI inspect live PostgreSQL ERP state automatically (zero manual
context pasting). Typed Action Tools let the AI compose custom multi-step plans for any
exception type, which are simulated via PostgreSQL SAVEPOINTs before human approval.
"""
from sqlalchemy.orm import Session

from db.models import (
    Supplier, Material, Warehouse, Inventory, PurchaseOrder,
    Customer, SalesOrder, DeliveryOrder, Notification,
)
from services.erp_service import (
    ERPError, create_stock_transfer, create_purchase_order, update_delivery_status,
)


ACTION_TOOL_SPEC = """
Available Typed ERP Action Tools (compose 1 to 3 steps per plan):
1. transfer_stock: {"tool": "transfer_stock", "params": {"material_id": "<SKU>", "from_warehouse_id": "<WH>", "to_warehouse_id": "<WH>", "quantity": <int>}}
2. create_purchase_order: {"tool": "create_purchase_order", "params": {"supplier_id": "<SUP>", "material_id": "<SKU>", "quantity": <int>}}
3. apply_promotional_discount: {"tool": "apply_promotional_discount", "params": {"material_id": "<SKU>", "discount_pct": <float 5-30>}}
4. adjust_customer_credit_limit: {"tool": "adjust_customer_credit_limit", "params": {"customer_id": "<CUS>", "new_credit_limit": <float>}}
5. update_delivery_status: {"tool": "update_delivery_status", "params": {"delivery_id": "<DEL>", "new_status": "Dispatched"|"In Transit"|"Delivered"}}
6. send_alert: {"tool": "send_alert", "params": {"title": "<str>", "message": "<str>", "severity": "Info"|"Warning"|"Critical", "module": "<str>"}}
""".strip()


def gather_full_erp_snapshot(db: Session) -> dict:
    """Autonomous Read-Only ERP-RAG: pulls live operational state across all ERP modules."""
    return {
        "warehouses": [
            {"id": w.id, "name": w.name, "location": w.location}
            for w in db.query(Warehouse).all()
        ],
        "materials": [
            {
                "id": m.id, "name": m.name, "category": m.category,
                "unit_cost": m.unit_cost, "wholesale_price": m.wholesale_price,
                "is_dead_stock": m.is_dead_stock,
            }
            for m in db.query(Material).all()
        ],
        "inventory": [
            {
                "material_id": i.material_id, "warehouse_id": i.warehouse_id,
                "current_stock": i.current_stock, "reserved_stock": i.reserved_stock or 0,
                "available_stock": i.available_stock, "reorder_point": i.reorder_point,
                "status": i.status,
            }
            for i in db.query(Inventory).all()
        ],
        "suppliers": [
            {
                "id": s.id, "name": s.name, "lead_time_days": s.lead_time_days,
                "reliability_score": s.reliability_score, "status": s.status,
            }
            for s in db.query(Supplier).all()
        ],
        "customers": [
            {
                "id": c.id, "name": c.name, "credit_limit": c.credit_limit,
                "outstanding_balance": c.outstanding_balance, "segment": c.segment,
            }
            for c in db.query(Customer).all()
        ],
        "open_sales_orders": [
            {"id": o.id, "customer_id": o.customer_id, "warehouse_id": o.warehouse_id, "status": o.status, "total_amount": o.total_amount}
            for o in db.query(SalesOrder).all()
        ],
        "deliveries": [
            {"id": d.id, "sales_order_id": d.sales_order_id, "status": d.status, "route": d.route}
            for d in db.query(DeliveryOrder).all()
        ],
        "purchase_orders": [
            {"id": p.id, "supplier_id": p.supplier_id, "material_id": p.material_id, "quantity": p.quantity, "status": p.status}
            for p in db.query(PurchaseOrder).all()
        ],
    }


def dispatch_tool_call(db: Session, tool_name: str, params: dict, actor_name: str, reference_exception_id: str | None = None) -> str:
    """Executes one typed ERP action tool against the active SQLAlchemy session (no commit)."""
    if tool_name == "transfer_stock":
        mat = db.get(Material, params["material_id"])
        src = db.get(Warehouse, params["from_warehouse_id"])
        dst = db.get(Warehouse, params["to_warehouse_id"])
        trf = create_stock_transfer(
            db,
            params["material_id"],
            params["from_warehouse_id"],
            params["to_warehouse_id"],
            int(params["quantity"]),
            actor_name=actor_name,
            reference_exception_id=reference_exception_id,
            auto_commit=False,
        )
        m_name = mat.name if mat else params["material_id"]
        s_name = src.name if src else params["from_warehouse_id"]
        d_name = dst.name if dst else params["to_warehouse_id"]
        return f"Transfer {params['quantity']} units of {m_name} from {s_name} to {d_name} (Transfer ID: {trf.id})"

    if tool_name == "create_purchase_order":
        sup = db.get(Supplier, params["supplier_id"])
        mat = db.get(Material, params["material_id"])
        po = create_purchase_order(
            db,
            params["supplier_id"],
            params["material_id"],
            int(params["quantity"]),
            actor_name=actor_name,
            auto_commit=False,
        )
        m_name = mat.name if mat else params["material_id"]
        sup_name = sup.name if sup else params["supplier_id"]
        return f"Place Purchase Order {po.id} for {params['quantity']} units of {m_name} with {sup_name} (Total: ₹{po.total_amount:,.0f})"

    if tool_name == "apply_promotional_discount":
        mat = db.get(Material, params["material_id"])
        if not mat:
            raise ERPError(f"Material {params['material_id']} not found")
        pct = float(params["discount_pct"])
        if pct <= 0 or pct > 50:
            raise ERPError("Discount must be between 1% and 50%")
        old_price = mat.wholesale_price
        mat.wholesale_price = round(old_price * (1.0 - pct / 100.0), 2)
        mat.is_dead_stock = False
        return f"Applied {pct}% clearance discount on {mat.name}: ₹{old_price:,.0f} -> ₹{mat.wholesale_price:,.0f}"

    if tool_name == "adjust_customer_credit_limit":
        cus = db.get(Customer, params["customer_id"])
        if not cus:
            raise ERPError(f"Customer {params['customer_id']} not found")
        old_limit = cus.credit_limit
        cus.credit_limit = float(params["new_credit_limit"])
        return f"Updated {cus.name} credit limit: ₹{old_limit:,.0f} -> ₹{cus.credit_limit:,.0f}"

    if tool_name == "update_delivery_status":
        d = update_delivery_status(db, params["delivery_id"], params["new_status"], actor_name=actor_name, auto_commit=False)
        return f"Updated delivery {d.id} to {d.status}"

    if tool_name == "send_alert":
        db.add(Notification(
            title=str(params.get("title", "AI Action Alert")),
            message=str(params.get("message", "")),
            severity=str(params.get("severity", "Info")),
            module=str(params.get("module", "Exceptions & Risks")),
        ))
        return f"Posted alert: {params.get('title')}"

    raise ERPError(f"Unknown ERP tool '{tool_name}'")
