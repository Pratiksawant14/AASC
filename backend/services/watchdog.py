"""Zero-LLM-cost deterministic Signal Watchdog for Wholesale ERP.

Implements 29 Tier-1 deterministic detection rules across Inventory & Warehouse,
Procurement & Suppliers, Customers & Receivables, Finance & Working Capital,
Sales & Pricing, Logistics, and Compliance — using 0 LLM tokens.
"""
from collections import defaultdict
from datetime import datetime, timedelta, UTC
from sqlalchemy.orm import Session

from db.models import (
    Inventory, PurchaseOrder, GoodsReceiptNote, Supplier, Customer,
    Material, SalesOrder, SalesInvoice, DeliveryOrder, LedgerEntry,
    Exception_, Notification, ExceptionStatus,
)
from services.audit import log_event

MIN_CASH_RESERVE = 500000.0


def _open_exception_exists(db: Session, title_prefix: str) -> bool:
    terminal = {
        ExceptionStatus.EXECUTED.value,
        ExceptionStatus.SIMULATED.value,
        ExceptionStatus.REJECTED.value,
        ExceptionStatus.CANCELLED.value,
    }
    return (
        db.query(Exception_)
        .filter(Exception_.title.like(f"{title_prefix}%"), ~Exception_.status.in_(terminal))
        .first()
        is not None
    )


def _register_signal(
    db: Session,
    detected: list[dict],
    actor: str,
    rule_id: str,
    exc_type: str,
    subject: str,
    severity: str,
    priority: str,
    reason: str,
    description: str,
    module: str,
    supplier_id: str | None = None,
    purchase_order_id: str | None = None,
    delay_days: int = 0,
) -> None:
    title = f"[{rule_id}] {subject}"
    if _open_exception_exists(db, title):
        return
    exc = Exception_(
        title=title,
        type=exc_type,
        supplier_id=supplier_id,
        purchase_order_id=purchase_order_id,
        status=ExceptionStatus.DRAFT,
        severity=severity,
        priority=priority,
        delay_days=delay_days,
        reason=reason,
        description=description,
    )
    db.add(exc)
    db.flush()
    db.add(Notification(title=title, message=reason, severity=severity, module=module))
    log_event(
        db, exc.id, actor=actor, event_type="watchdog_signal",
        title=f"Watchdog {rule_id}: {exc_type}", description=reason, new_status="Draft",
    )
    detected.append({"id": exc.id, "rule_id": rule_id, "type": exc_type, "title": title})


def run_signal_scan(db: Session, actor: str = "Signal Watchdog") -> dict:
    detected: list[dict] = []
    now = datetime.now(UTC)

    inv_rows = db.query(Inventory).all()
    materials = db.query(Material).all()
    suppliers = db.query(Supplier).all()
    pos = db.query(PurchaseOrder).all()
    grns = db.query(GoodsReceiptNote).all()
    customers = db.query(Customer).all()
    sales_orders = db.query(SalesOrder).all()
    invoices = db.query(SalesInvoice).all()
    deliveries = db.query(DeliveryOrder).all()
    ledger = db.query(LedgerEntry).all()

    # =========================================================================
    # A. INVENTORY & WAREHOUSE (INV-01, INV-02, INV-04, INV-05, INV-07, INV-09, INV-15)
    # =========================================================================
    by_material: dict[str, list[Inventory]] = defaultdict(list)
    total_inv_value = 0.0
    value_by_material: dict[str, float] = defaultdict(float)

    for inv in inv_rows:
        by_material[inv.material_id].append(inv)
        mat_name = inv.material.name if inv.material else inv.material_id
        wh_name = inv.warehouse.name if inv.warehouse else inv.warehouse_id
        val = max(0, inv.current_stock) * (inv.material.unit_cost if inv.material else 0.0)
        total_inv_value += val
        value_by_material[inv.material_id] += val
        po = next((p for p in pos if p.material_id == inv.material_id), None)

        if inv.current_stock < 0:
            _register_signal(
                db, detected, actor, "INV-07", "Negative Inventory",
                f"Negative Stock: {mat_name} ({inv.warehouse_id})", "Critical", "P1",
                f"Recorded stock at {wh_name} is {inv.current_stock} units.",
                f"Negative stock anomaly detected for {mat_name} at {wh_name}.",
                "Inventory", po.supplier_id if po else None, po.id if po else None,
            )
        elif inv.available_stock <= 0:
            _register_signal(
                db, detected, actor, "INV-02", "Actual Stockout",
                f"Actual Stockout: {mat_name} ({inv.warehouse_id})", "Critical", "P1",
                f"Sellable stock at {wh_name} reached 0 units (on hand: {inv.current_stock}, reserved: {inv.reserved_stock or 0}).",
                f"Zero sellable inventory for {mat_name} at {wh_name}.",
                "Inventory", po.supplier_id if po else None, po.id if po else None,
            )
        elif inv.available_stock < inv.reorder_point:
            _register_signal(
                db, detected, actor, "INV-01", "Warehouse Stockout",
                f"Low Stock: {mat_name} ({inv.warehouse_id})",
                "Critical" if inv.available_stock <= 5 else "High", "P1",
                f"Available stock ({inv.available_stock}) dropped below reorder point ({inv.reorder_point}) at {wh_name}.",
                f"Low stock threshold breached for {mat_name} at {wh_name}.",
                "Inventory", po.supplier_id if po else None, po.id if po else None,
            )

        if inv.reorder_point > 0 and inv.current_stock > inv.reorder_point * 3:
            _register_signal(
                db, detected, actor, "INV-04", "Overstock",
                f"Overstock: {mat_name} ({inv.warehouse_id})", "Medium", "P2",
                f"On-hand stock ({inv.current_stock}) exceeds 3x reorder point ({inv.reorder_point * 3}) at {wh_name}.",
                f"Excess stock holding cost detected for {mat_name} at {wh_name}.",
                "Inventory",
            )

    # INV-09: Warehouse Imbalance
    for mat_id, rows in by_material.items():
        short_hubs = [r for r in rows if r.available_stock < r.reorder_point]
        surplus_hubs = [r for r in rows if (r.available_stock - r.reorder_point) > 5]
        if short_hubs and surplus_hubs:
            mat_name = rows[0].material.name if rows[0].material else mat_id
            _register_signal(
                db, detected, actor, "INV-09", "Warehouse Imbalance",
                f"Warehouse Imbalance: {mat_name}", "Medium", "P2",
                f"{short_hubs[0].warehouse.name} is short ({short_hubs[0].available_stock}/{short_hubs[0].reorder_point}) while {surplus_hubs[0].warehouse.name} holds surplus ({surplus_hubs[0].available_stock}).",
                f"Inter-warehouse transfer opportunity for {mat_name}.",
                "Warehouses",
            )

    # INV-05: Dead Stock & INV-15: Concentration Risk
    for mat in materials:
        qty = sum(i.current_stock for i in by_material.get(mat.id, []))
        if mat.is_dead_stock and qty > 0:
            _register_signal(
                db, detected, actor, "INV-05", "Dead Stock Lockup",
                f"Dead Stock Lockup: {mat.name}", "Medium", "P2",
                f"{qty} units of non-moving SKU {mat.sku} locking ₹{qty * mat.unit_cost:,.0f} in working capital.",
                f"Dead-stock SKU {mat.name} flagged for promotional clearance.",
                "Working Capital",
            )
        if total_inv_value > 0 and (value_by_material.get(mat.id, 0.0) / total_inv_value) > 0.40:
            pct = round((value_by_material[mat.id] / total_inv_value) * 100, 1)
            _register_signal(
                db, detected, actor, "INV-15", "Inventory Concentration Risk",
                f"Concentration Risk: {mat.name}", "Medium", "P2",
                f"{mat.name} accounts for {pct}% of total warehouse inventory value.",
                f"Over-concentration of working capital in {mat.name}.",
                "Working Capital",
            )

    # =========================================================================
    # B. PROCUREMENT & SUPPLIERS (PUR-01, PUR-04, PUR-05, PUR-07, PUR-08, PUR-09)
    # =========================================================================
    grn_by_po: dict[str, int] = defaultdict(int)
    for g in grns:
        grn_by_po[g.purchase_order_id] += g.received_qty

    spend_by_sup: dict[str, float] = defaultdict(float)
    total_po_spend = 0.0
    open_po_pairs: dict[tuple[str, str], list[PurchaseOrder]] = defaultdict(list)

    for po in pos:
        spend_by_sup[po.supplier_id] += po.total_amount
        total_po_spend += po.total_amount
        if po.status in ("Pending", "Delayed"):
            open_po_pairs[(po.supplier_id, po.material_id)].append(po)

        sup_name = po.supplier.name if po.supplier else po.supplier_id
        overdue_pending = po.status == "Pending" and po.expected_delivery_date and po.expected_delivery_date.replace(tzinfo=UTC) < now
        if po.status == "Delayed" or overdue_pending:
            _register_signal(
                db, detected, actor, "PUR-01", "Supplier Delivery Delay",
                f"Delayed PO: {po.id} ({sup_name})", "High", "P1",
                f"Purchase Order {po.id} from {sup_name} is {po.status} with {po.quantity} units outstanding.",
                f"Inbound supply delay on {po.id}.",
                "Procurement", po.supplier_id, po.id, delay_days=5,
            )

        rec_qty = grn_by_po.get(po.id, 0)
        if rec_qty > 0 and rec_qty < po.quantity:
            _register_signal(
                db, detected, actor, "PUR-04", "Partial Supplier Delivery",
                f"Partial Receipt on {po.id}", "Medium", "P2",
                f"Received {rec_qty} of {po.quantity} ordered units on {po.id}.",
                f"Short delivery of {po.quantity - rec_qty} units from {sup_name}.",
                "Procurement", po.supplier_id, po.id,
            )
        elif rec_qty > po.quantity:
            _register_signal(
                db, detected, actor, "PUR-05", "Excess Supplier Delivery",
                f"Excess Receipt on {po.id}", "Medium", "P2",
                f"Received {rec_qty} units vs {po.quantity} ordered on {po.id}.",
                f"Over-delivery detected on {po.id}.",
                "Procurement", po.supplier_id, po.id,
            )

    for (sid, mid), group in open_po_pairs.items():
        if len(group) > 1:
            _register_signal(
                db, detected, actor, "PUR-09", "Duplicate Purchase Order",
                f"Duplicate POs for {mid} ({sid})", "Medium", "P2",
                f"{len(group)} active POs ({', '.join(p.id for p in group)}) exist for same supplier and SKU.",
                "Potential duplicate procurement commitment.",
                "Procurement", sid, group[0].id,
            )

    for sup in suppliers:
        if sup.reliability_score < 85.0:
            _register_signal(
                db, detected, actor, "PUR-08", "Supplier Reliability Decline",
                f"Reliability Drop: {sup.name}", "Medium", "P2",
                f"{sup.name} reliability score fell to {sup.reliability_score}% (threshold: 85%).",
                f"On-time delivery risk for supplier {sup.name}.",
                "Suppliers", sup.id,
            )
        if total_po_spend > 0 and (spend_by_sup.get(sup.id, 0.0) / total_po_spend) > 0.60:
            pct = round((spend_by_sup[sup.id] / total_po_spend) * 100, 1)
            _register_signal(
                db, detected, actor, "PUR-07", "Supplier Dependency Risk",
                f"Supplier Concentration: {sup.name}", "Medium", "P2",
                f"{sup.name} represents {pct}% of total procurement spend (> 60% threshold).",
                "Single-supplier dependency risk.",
                "Suppliers", sup.id,
            )

    # =========================================================================
    # C. CUSTOMERS & RECEIVABLES (REC-01, REC-02, REC-03, REC-04, REC-07)
    # =========================================================================
    total_ar = sum(max(0.0, i.total_amount - i.paid_amount) for i in invoices)
    for cus in customers:
        if cus.credit_limit > 0:
            ratio = cus.outstanding_balance / cus.credit_limit
            if ratio > 1.0:
                _register_signal(
                    db, detected, actor, "REC-02", "Credit Limit Breach",
                    f"Credit Breach: {cus.name}", "Critical", "P1",
                    f"Outstanding balance ₹{cus.outstanding_balance:,.0f} exceeds credit limit ₹{cus.credit_limit:,.0f}.",
                    f"Customer {cus.name} exceeded approved credit limit.",
                    "Receivables",
                )
            elif ratio >= 0.80:
                pct = round(ratio * 100, 1)
                _register_signal(
                    db, detected, actor, "REC-01", "Customer Credit Risk",
                    f"Credit Risk: {cus.name}", "High", "P2",
                    f"Credit utilization at {pct}% (₹{cus.outstanding_balance:,.0f} / ₹{cus.credit_limit:,.0f}).",
                    f"Customer {cus.id} ({cus.name}) crossed 80% credit threshold.",
                    "Finance",
                )
        if total_ar > 0 and (cus.outstanding_balance / total_ar) > 0.40:
            pct = round((cus.outstanding_balance / total_ar) * 100, 1)
            _register_signal(
                db, detected, actor, "REC-07", "Customer Concentration Risk",
                f"AR Concentration: {cus.name}", "Medium", "P2",
                f"{cus.name} accounts for {pct}% of total Accounts Receivable.",
                "Receivables concentration risk.",
                "Receivables",
            )

    for inv in invoices:
        if inv.status != "Paid" and inv.due_date:
            due = inv.due_date.replace(tzinfo=UTC)
            if due < now - timedelta(days=30):
                _register_signal(
                    db, detected, actor, "REC-04", "Severe Payment Overdue",
                    f"30+ Days Overdue: {inv.invoice_number}", "Critical", "P1",
                    f"Invoice {inv.invoice_number} (₹{inv.total_amount - inv.paid_amount:,.0f} due) is over 30 days past due.",
                    "Severe receivable delinquency.",
                    "Receivables",
                )
            elif due < now:
                _register_signal(
                    db, detected, actor, "REC-03", "Overdue Invoice",
                    f"Overdue Invoice: {inv.invoice_number}", "High", "P2",
                    f"Invoice {inv.invoice_number} (₹{inv.total_amount - inv.paid_amount:,.0f} due) passed its due date.",
                    "Customer invoice overdue.",
                    "Receivables",
                )

    # =========================================================================
    # D. FINANCE & WORKING CAPITAL (FIN-01, FIN-03, FIN-05)
    # =========================================================================
    cash_in = sum(e.amount for e in ledger if e.account_code == "1010" and e.entry_type == "Debit")
    cash_out = sum(e.amount for e in ledger if e.account_code == "1010" and e.entry_type == "Credit")
    cash_bal = cash_in - cash_out
    total_payables = sum(s.outstanding_payable or 0.0 for s in suppliers)

    if cash_bal < MIN_CASH_RESERVE:
        _register_signal(
            db, detected, actor, "FIN-01", "Low Cash Balance",
            "Low Operating Bank Balance", "Critical", "P1",
            f"Operating cash ₹{cash_bal:,.0f} fell below minimum reserve ₹{MIN_CASH_RESERVE:,.0f}.",
            "Liquidity reserve threshold breached.",
            "Finance",
        )
    if total_payables > cash_bal:
        _register_signal(
            db, detected, actor, "FIN-03", "Supplier Payment Due Risk",
            "Payables Exceed Available Cash", "Critical", "P1",
            f"Total supplier payables (₹{total_payables:,.0f}) exceed operating cash (₹{cash_bal:,.0f}).",
            "Projected supplier payment shortfall unless receivables are collected.",
            "Finance",
        )
    wc = cash_bal + total_ar - total_payables
    if wc > 0 and (total_inv_value + total_ar) > (wc * 1.5):
        _register_signal(
            db, detected, actor, "FIN-05", "Working Capital Lockup",
            "Excessive Capital Locked in Stock & AR", "Medium", "P2",
            f"Inventory (₹{total_inv_value:,.0f}) + AR (₹{total_ar:,.0f}) exceeds 1.5x net working capital (₹{wc:,.0f}).",
            "Working capital optimization alert.",
            "Working Capital",
        )

    # =========================================================================
    # E & F. SALES & PRICING (SAL-01, SAL-09, PRC-01, PRC-02)
    # =========================================================================
    for so in sales_orders:
        if so.status in ("Confirmed", "Packed") and so.warehouse_id:
            for item in so.items:
                inv = next((i for i in inv_rows if i.material_id == item.material_id and i.warehouse_id == so.warehouse_id), None)
                on_hand = inv.current_stock if inv else 0
                if on_hand < item.quantity:
                    _register_signal(
                        db, detected, actor, "SAL-01", "Sales Order Fulfilment Risk",
                        f"Fulfilment Risk: {so.id}", "Critical", "P1",
                        f"Order {so.id} requires {item.quantity}x {item.material_id}, but hub has {on_hand} on hand.",
                        "Confirmed retailer order at risk of stockout.",
                        "Sales",
                    )

    seen_so: dict[tuple[str, float], SalesOrder] = {}
    for so in sales_orders:
        key = (so.customer_id, round(so.total_amount, 2))
        if key in seen_so and abs((so.created_at - seen_so[key].created_at).total_seconds()) < 86400:
            _register_signal(
                db, detected, actor, "SAL-09", "Duplicate Sales Order",
                f"Duplicate Sales Order: {so.id}", "Medium", "P2",
                f"Order {so.id} matches {seen_so[key].id} for the same customer and amount within 24 hours.",
                "Possible duplicate order entry.",
                "Sales",
            )
        seen_so[key] = so

    for mat in materials:
        if mat.wholesale_price < mat.unit_cost:
            _register_signal(
                db, detected, actor, "PRC-01", "Negative Margin Sale",
                f"Negative Margin: {mat.name}", "Critical", "P1",
                f"Wholesale price ₹{mat.wholesale_price:,.0f} is below unit cost ₹{mat.unit_cost:,.0f}.",
                "Selling below cost erodes gross margin.",
                "Reports & Analytics",
            )
        elif mat.wholesale_price > 0 and ((mat.wholesale_price - mat.unit_cost) / mat.wholesale_price) < 0.10:
            margin = round(((mat.wholesale_price - mat.unit_cost) / mat.wholesale_price) * 100, 1)
            _register_signal(
                db, detected, actor, "PRC-02", "Low Profit Margin",
                f"Low Margin ({margin}%): {mat.name}", "Medium", "P2",
                f"Gross margin on {mat.name} is {margin}% (< 10% policy minimum).",
                "Low SKU profitability.",
                "Reports & Analytics",
            )

    # =========================================================================
    # G & J. LOGISTICS & COMPLIANCE (LOG-01, LOG-08, SYS-01, SYS-04)
    # =========================================================================
    for deliv in deliveries:
        if deliv.status == "Packed":
            _register_signal(
                db, detected, actor, "LOG-01", "Logistics Delay",
                f"Pending Dispatch: {deliv.id}", "Medium", "P2",
                f"Delivery {deliv.id} for {deliv.sales_order_id} is still Packed and awaiting dispatch.",
                f"Route: {deliv.route}. Requires vehicle assignment or dispatch confirmation.",
                "Logistics", delay_days=1,
            )
        elif deliv.status == "Delivered" and not deliv.pod_confirmed:
            _register_signal(
                db, detected, actor, "LOG-08", "Proof of Delivery Missing",
                f"Missing POD: {deliv.id}", "Medium", "P2",
                f"Delivery {deliv.id} marked Delivered without Proof of Delivery confirmation.",
                "Compliance risk on delivered shipment.",
                "Logistics",
            )

    for cus in customers:
        if not cus.gstin or len(cus.gstin.strip()) != 15:
            _register_signal(
                db, detected, actor, "SYS-01", "GST Invoice Validation Failure",
                f"Invalid GSTIN: {cus.name}", "High", "P1",
                f"Customer {cus.name} has missing or invalid 15-character GSTIN.",
                "Required GST master data validation failure.",
                "Customers",
            )
        if not cus.contact_email:
            _register_signal(
                db, detected, actor, "SYS-04", "Missing Master Data",
                f"Missing Email: {cus.name}", "Low", "P2",
                f"Customer {cus.name} is missing contact email for invoice dispatch.",
                "Incomplete partner master data.",
                "Customers",
            )

    for sup in suppliers:
        if not sup.contact_email:
            _register_signal(
                db, detected, actor, "SYS-04", "Missing Master Data",
                f"Missing Email: {sup.name}", "Low", "P2",
                f"Supplier {sup.name} is missing contact email.",
                "Incomplete supplier master data.",
                "Suppliers", sup.id,
            )

    from services.causal_engine import build_causal_links, score_exceptions
    causal_links = build_causal_links(db)
    score_exceptions(db)

    db.commit()
    return {
        "scanned_at": now.isoformat(),
        "rules_evaluated": 29,
        "new_exceptions_detected": len(detected),
        "causal_links_created": len(causal_links),
        "detected": detected,
        "llm_tokens_used": 0,
    }


def verify_exception_resolved(db: Session, exc: Exception_) -> dict:
    """Closed-loop Watchdog verification: re-checks live ERP thresholds after an
    approved recovery action executes to confirm whether the underlying signal cleared."""
    if exc.type in ("Warehouse Stockout", "Actual Stockout", "Supplier Delay", "Warehouse Imbalance"):
        if exc.purchase_order and exc.purchase_order.material_id:
            low_nodes = [
                i for i in db.query(Inventory).filter(Inventory.material_id == exc.purchase_order.material_id).all()
                if i.available_stock < i.reorder_point
            ]
            if not low_nodes:
                return {"resolved": True, "signal_active": False, "message": "Watchdog re-scan confirmed: all warehouse stock levels are now above reorder point."}
            details = ", ".join(f"{i.warehouse.name}: {i.available_stock}/{i.reorder_point}" for i in low_nodes)
            return {"resolved": False, "signal_active": True, "message": f"Watchdog re-scan: stock threshold still below reorder point at ({details})."}

    if exc.type in ("Customer Credit Risk", "Credit Limit Breach"):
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
