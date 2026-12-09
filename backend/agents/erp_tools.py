"""Read-Only ERP-RAG snapshot + Complete Typed ERP Action Tool Registry (13 Tools).

Every operational action a human can perform in the Wholesale ERP UI is exposed here
as a typed, constraint-checked Action Tool so LangGraph agents can compose, simulate
via PostgreSQL SAVEPOINTs, and execute complete multi-step human workflows after approval.
"""
from sqlalchemy.orm import Session

from db.models import (
    Supplier, Material, Warehouse, Inventory, PurchaseOrder,
    Customer, SalesOrder, SalesInvoice, DeliveryOrder, Notification, LedgerEntry,
)
from services.erp_service import (
    ERPError, create_stock_transfer, create_purchase_order, update_delivery_status,
    cancel_purchase_order, create_sales_order, cancel_sales_order,
    record_invoice_payment, receive_grn, pay_supplier_payable, adjust_inventory_stock,
)


ACTION_TOOL_SPEC = """
Available Typed ERP Action Tools (compose 1 to 4 steps per plan — covers ALL ERP operations):
1. transfer_stock: {"tool": "transfer_stock", "params": {"material_id": "<SKU>", "from_warehouse_id": "<WH>", "to_warehouse_id": "<WH>", "quantity": <int>}}
2. create_purchase_order: {"tool": "create_purchase_order", "params": {"supplier_id": "<SUP>", "material_id": "<SKU>", "quantity": <int>}}
3. cancel_purchase_order: {"tool": "cancel_purchase_order", "params": {"purchase_order_id": "<PO>", "reason": "<str>"}}
4. receive_grn: {"tool": "receive_grn", "params": {"purchase_order_id": "<PO>", "warehouse_id": "<WH>", "received_qty": <int>}}
5. create_sales_order: {"tool": "create_sales_order", "params": {"customer_id": "<CUS>", "warehouse_id": "<WH>", "items": [{"material_id": "<SKU>", "quantity": <int>}], "discount_pct": <float>}}
6. cancel_sales_order: {"tool": "cancel_sales_order", "params": {"sales_order_id": "<SO>", "reason": "<str>"}}
7. collect_invoice_payment: {"tool": "collect_invoice_payment", "params": {"invoice_id": "<INV-S>", "amount": <float>}}
8. pay_supplier_payable: {"tool": "pay_supplier_payable", "params": {"supplier_id": "<SUP>", "amount": <float>}}
9. apply_promotional_discount: {"tool": "apply_promotional_discount", "params": {"material_id": "<SKU>", "discount_pct": <float 5-30>}}
10. update_wholesale_price: {"tool": "update_wholesale_price", "params": {"material_id": "<SKU>", "new_wholesale_price": <float>}}
11. adjust_customer_credit_limit: {"tool": "adjust_customer_credit_limit", "params": {"customer_id": "<CUS>", "new_credit_limit": <float>}}
12. adjust_inventory_stock: {"tool": "adjust_inventory_stock", "params": {"material_id": "<SKU>", "warehouse_id": "<WH>", "stock_delta": <int>, "reason": "<str>"}}
13. update_delivery_status: {"tool": "update_delivery_status", "params": {"delivery_id": "<DEL>", "new_status": "Dispatched"|"In Transit"|"Delivered"}}
14. send_alert: {"tool": "send_alert", "params": {"title": "<str>", "message": "<str>", "severity": "Info"|"Warning"|"Critical", "module": "<str>"}}
""".strip()


def gather_full_erp_snapshot(db: Session) -> dict:
    """Autonomous Read-Only ERP-RAG + Constraint Graph: pulls live operational state
    plus pre-computed headroom nodes & Watchdog signal rules so the AI never suggests
    actions that violate constraints or trigger secondary exceptions."""
    inv_rows = db.query(Inventory).all()
    sup_rows = db.query(Supplier).all()
    cus_rows = db.query(Customer).all()
    inv_open = db.query(SalesInvoice).filter(SalesInvoice.status != "Paid", SalesInvoice.status != "Cancelled").all()
    ledger_cash = db.query(LedgerEntry).filter(LedgerEntry.account_code == "1010").all()
    operating_cash = round(
        sum(e.amount for e in ledger_cash if e.entry_type == "Debit")
        - sum(e.amount for e in ledger_cash if e.entry_type == "Credit"),
        2,
    )
    total_payables = round(sum(s.outstanding_payable or 0.0 for s in sup_rows), 2)

    constraint_graph = {
        "cash_and_payables": {
            "operating_cash_inr": operating_cash,
            "min_cash_reserve_inr": 500000.0,
            "spendable_cash_above_reserve_inr": round(max(0.0, operating_cash - 500000.0), 2),
            "total_supplier_payables_inr": total_payables,
            "cash_shortfall_vs_payables_inr": round(max(0.0, total_payables - operating_cash), 2),
            "payable_suppliers_nonzero": [
                {"id": s.id, "name": s.name, "outstanding_payable": round(s.outstanding_payable, 2)}
                for s in sup_rows if (s.outstanding_payable or 0.0) > 0
            ],
            "collectible_invoices_nonzero": [
                {
                    "id": inv.id, "customer_id": inv.customer_id,
                    "balance_due": round(inv.total_amount - inv.paid_amount, 2),
                }
                for inv in inv_open if (inv.total_amount - inv.paid_amount) > 0
            ],
        },
        "inventory_headroom_nodes": [
            {
                "material_id": i.material_id,
                "warehouse_id": i.warehouse_id,
                "available_stock": i.available_stock,
                "reorder_point": i.reorder_point,
                "max_stock_level": (i.reorder_point * 3) if i.reorder_point > 0 else 500,
                "safe_removable_units": max(0, i.available_stock - i.reorder_point),
                "safe_addable_units": max(0, ((i.reorder_point * 3) if i.reorder_point > 0 else 500) - i.current_stock),
                "currently_in_shortage": i.available_stock < i.reorder_point,
                "currently_in_overstock": i.reorder_point > 0 and i.current_stock > (i.reorder_point * 3),
            }
            for i in inv_rows
        ],
        "customer_credit_nodes": [
            {
                "customer_id": c.id,
                "name": c.name,
                "credit_limit": c.credit_limit,
                "outstanding_balance": c.outstanding_balance,
                "utilization_pct": round((c.outstanding_balance / c.credit_limit) * 100, 1) if c.credit_limit > 0 else 0.0,
                "safe_new_order_headroom_80pct": round(max(0.0, (0.80 * c.credit_limit) - c.outstanding_balance), 2),
                "hard_new_order_headroom_100pct": round(max(0.0, c.credit_limit - c.outstanding_balance), 2),
            }
            for c in cus_rows
        ],
    }

    watchdog_rules_summary = [
        "INV-01 Low Stock: available_stock MUST stay >= reorder_point at source warehouses (never remove more than safe_removable_units).",
        "INV-04 Overstock: available_stock SHOULD stay <= max_stock_level at destination warehouses (never add more than safe_addable_units).",
        "INV-09 Warehouse Imbalance: resolve simultaneous shortage + surplus via inter-warehouse transfer rather than new POs.",
        "REC-01/REC-02 Customer Credit: new sales order total (including 18% GST) MUST NOT exceed hard_new_order_headroom_100pct (and ideally stay within safe_new_order_headroom_80pct).",
        "FIN-01/FIN-03 Cash & Payables: operating_cash must remain >= 500000 reserve and ideally >= total_supplier_payables. Only pay suppliers in payable_suppliers_nonzero (amount > 0) and only collect invoices in collectible_invoices_nonzero (amount > 0).",
        "LOG-01 Logistics: Packed deliveries waiting dispatch trigger Pending Dispatch alerts until marked Dispatched/Delivered.",
    ]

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
            for i in inv_rows
        ],
        "suppliers": [
            {
                "id": s.id, "name": s.name, "lead_time_days": s.lead_time_days,
                "reliability_score": s.reliability_score, "outstanding_payable": s.outstanding_payable,
                "status": s.status,
            }
            for s in sup_rows
        ],
        "customers": [
            {
                "id": c.id, "name": c.name, "credit_limit": c.credit_limit,
                "outstanding_balance": c.outstanding_balance, "segment": c.segment,
            }
            for c in cus_rows
        ],
        "open_sales_orders": [
            {"id": o.id, "customer_id": o.customer_id, "warehouse_id": o.warehouse_id, "status": o.status, "total_amount": o.total_amount}
            for o in db.query(SalesOrder).all()
        ],
        "unpaid_invoices": [
            {"id": inv.id, "invoice_number": inv.invoice_number, "customer_id": inv.customer_id, "balance_due": round(inv.total_amount - inv.paid_amount, 2), "status": inv.status}
            for inv in inv_open
        ],
        "deliveries": [
            {"id": d.id, "sales_order_id": d.sales_order_id, "status": d.status, "route": d.route}
            for d in db.query(DeliveryOrder).all()
        ],
        "purchase_orders": [
            {"id": p.id, "supplier_id": p.supplier_id, "material_id": p.material_id, "quantity": p.quantity, "status": p.status}
            for p in db.query(PurchaseOrder).all()
        ],
        "constraint_graph": constraint_graph,
        "watchdog_rules_summary": watchdog_rules_summary,
    }


def dispatch_tool_call(
    db: Session, tool_name: str, params: dict, actor_name: str, reference_exception_id: str | None = None
) -> str:
    """Executes one typed ERP action tool against the active SQLAlchemy session (no commit)."""
    if tool_name == "transfer_stock":
        mat = db.get(Material, params["material_id"])
        src = db.get(Warehouse, params["from_warehouse_id"])
        dst = db.get(Warehouse, params["to_warehouse_id"])
        trf = create_stock_transfer(
            db, params["material_id"], params["from_warehouse_id"], params["to_warehouse_id"],
            int(params["quantity"]), actor_name=actor_name,
            reference_exception_id=reference_exception_id, auto_commit=False,
        )
        return (
            f"Transfer {params['quantity']} units of {mat.name if mat else params['material_id']} "
            f"from {src.name if src else params['from_warehouse_id']} to {dst.name if dst else params['to_warehouse_id']} "
            f"(Transfer ID: {trf.id})"
        )

    if tool_name == "create_purchase_order":
        sup = db.get(Supplier, params["supplier_id"])
        mat = db.get(Material, params["material_id"])
        qty = int(params["quantity"])
        if mat:
            est_cost = float(mat.unit_cost or 0.0) * qty
            cash_entries = db.query(LedgerEntry).filter(LedgerEntry.account_code == "1010").all()
            if cash_entries:
                avail_cash = sum(e.amount for e in cash_entries if e.entry_type == "Debit") - sum(
                    e.amount for e in cash_entries if e.entry_type == "Credit"
                )
                if est_cost > avail_cash:
                    raise ERPError(
                        f"Cash constraint violated: PO requires ₹{est_cost:,.0f}, exceeding available operating cash ₹{avail_cash:,.0f}."
                    )
        po = create_purchase_order(
            db, params["supplier_id"], params["material_id"], qty, actor_name=actor_name, auto_commit=False
        )
        return f"Place Purchase Order {po.id} for {qty} units of {mat.name if mat else params['material_id']} with {sup.name if sup else params['supplier_id']} (Total: ₹{po.total_amount:,.0f})"

    if tool_name == "cancel_purchase_order":
        po = cancel_purchase_order(
            db, params["purchase_order_id"], str(params.get("reason", "Superseded by recovery plan")),
            actor_name=actor_name, auto_commit=False,
        )
        return f"Cancel Purchase Order {po.id} ({po.quantity} units): {params.get('reason', 'Superseded')}"

    if tool_name == "receive_grn":
        res = receive_grn(
            db, params["purchase_order_id"], params["warehouse_id"], int(params["received_qty"]),
            actor_name=actor_name, auto_commit=False,
        )
        return f"Record Goods Receipt Note {res['grn_id']} for {res['purchase_order_id']} ({res['received_qty']} units)"

    if tool_name == "create_sales_order":
        res = create_sales_order(
            db, params["customer_id"], params["warehouse_id"], params["items"],
            float(params.get("discount_pct", 0.0)), actor_name=actor_name, auto_commit=False,
        )
        return f"Create Sales Order {res['sales_order_id']} (₹{res['total_amount']:,.0f}, Invoice {res['invoice_number']})"

    if tool_name == "cancel_sales_order":
        so = cancel_sales_order(
            db, params["sales_order_id"], str(params.get("reason", "Cancelled per recovery plan")),
            actor_name=actor_name, auto_commit=False,
        )
        return f"Cancel Sales Order {so.id} and release reserved stock: {params.get('reason', '')}"

    if tool_name == "collect_invoice_payment":
        res = record_invoice_payment(
            db, params["invoice_id"], float(params["amount"]), actor_name=actor_name, auto_commit=False
        )
        return f"Collect payment on invoice {res['invoice_id']} (Status: {res['status']}, Paid: ₹{res['paid_amount']:,.0f})"

    if tool_name == "pay_supplier_payable":
        res = pay_supplier_payable(
            db, params["supplier_id"], float(params["amount"]), actor_name=actor_name, auto_commit=False
        )
        return f"Pay ₹{res['paid']:,.0f} to supplier {res['supplier_id']} (Remaining payable: ₹{res['remaining_payable']:,.0f})"

    if tool_name == "apply_promotional_discount":
        mat = db.get(Material, params["material_id"])
        if not mat:
            raise ERPError(f"Material {params['material_id']} not found")
        pct = float(params["discount_pct"])
        if pct <= 0 or pct > 50:
            raise ERPError("Discount must be between 1% and 50%")
        old_price = mat.wholesale_price
        new_price = round(old_price * (1.0 - pct / 100.0), 2)
        if mat.unit_cost and new_price < mat.unit_cost:
            raise ERPError(
                f"Margin guard violated: {pct}% discount lowers {mat.name} price to ₹{new_price:,.0f}, below unit cost ₹{mat.unit_cost:,.0f}."
            )
        mat.wholesale_price = new_price
        mat.is_dead_stock = False
        return f"Apply {pct}% clearance discount on {mat.name}: ₹{old_price:,.0f} → ₹{mat.wholesale_price:,.0f}"

    if tool_name == "update_wholesale_price":
        mat = db.get(Material, params["material_id"])
        if not mat:
            raise ERPError(f"Material {params['material_id']} not found")
        new_price = float(params["new_wholesale_price"])
        if mat.unit_cost and new_price < mat.unit_cost:
            raise ERPError(f"Margin guard violated: new price ₹{new_price:,.0f} is below unit cost ₹{mat.unit_cost:,.0f}")
        old_price = mat.wholesale_price
        mat.wholesale_price = new_price
        return f"Update wholesale price of {mat.name}: ₹{old_price:,.0f} → ₹{new_price:,.0f}"

    if tool_name == "adjust_customer_credit_limit":
        cus = db.get(Customer, params["customer_id"])
        if not cus:
            raise ERPError(f"Customer {params['customer_id']} not found")
        old_limit = cus.credit_limit
        cus.credit_limit = float(params["new_credit_limit"])
        return f"Update {cus.name} credit limit: ₹{old_limit:,.0f} → ₹{cus.credit_limit:,.0f}"

    if tool_name == "adjust_inventory_stock":
        inv = adjust_inventory_stock(
            db, params["material_id"], params["warehouse_id"], int(params["stock_delta"]),
            str(params.get("reason", "Inventory audit adjustment")), actor_name=actor_name, auto_commit=False,
        )
        return f"Adjust inventory for {params['material_id']} at {params['warehouse_id']} by {int(params['stock_delta']):+d} (New stock: {inv.current_stock})"

    if tool_name == "update_delivery_status":
        d = update_delivery_status(db, params["delivery_id"], params["new_status"], actor_name=actor_name, auto_commit=False)
        return f"Update delivery {d.id} status to {d.status}"

    if tool_name == "send_alert":
        db.add(Notification(
            title=str(params.get("title", "AI Action Alert")),
            message=str(params.get("message", "")),
            severity=str(params.get("severity", "Info")),
            module=str(params.get("module", "Exceptions & Risks")),
        ))
        return f"Post ERP alert: {params.get('title')}"

    raise ERPError(f"Unknown ERP tool '{tool_name}'")
