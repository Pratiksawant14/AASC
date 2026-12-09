"""Interconnected Wholesale ERP transaction service.

Implements the end-to-end wholesale flows across Sales, CRM, Inventory, Warehouse,
Logistics, Accounting, Finance, Procurement, and Notifications.
"""
from datetime import datetime, timedelta, UTC
from sqlalchemy.orm import Session

from db.models import (
    Customer, Material, Warehouse, Inventory, Supplier, PurchaseOrder,
    SalesOrder, SalesOrderItem, SalesInvoice, GoodsReceiptNote,
    DeliveryOrder, StockTransfer, LedgerEntry, Notification,
)
from services.audit import log_event


class ERPError(Exception):
    pass


def create_sales_order(
    db: Session,
    customer_id: str,
    warehouse_id: str,
    items: list[dict],
    discount_pct: float = 0.0,
    actor_name: str = "System",
    auto_commit: bool = True,
) -> dict:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise ERPError(f"Customer {customer_id} not found")
    warehouse = db.get(Warehouse, warehouse_id)
    if not warehouse:
        raise ERPError(f"Warehouse {warehouse_id} not found")
    if not items:
        raise ERPError("At least one line item is required")

    subtotal = 0.0
    gst_amount = 0.0
    prepared_lines = []

    for item in items:
        mat = db.get(Material, item["material_id"])
        if not mat:
            raise ERPError(f"Material {item['material_id']} not found")
        qty = int(item["quantity"])
        if qty <= 0:
            raise ERPError("Quantity must be positive")

        inv = (
            db.query(Inventory)
            .filter(Inventory.material_id == mat.id, Inventory.warehouse_id == warehouse.id)
            .first()
        )
        available = inv.available_stock if inv else 0
        if available < qty:
            raise ERPError(
                f"Insufficient available stock for {mat.name} at {warehouse.name}: "
                f"requested {qty}, available {available}."
            )

        unit_price = mat.wholesale_price
        line_sub = unit_price * qty * (1.0 - discount_pct / 100.0)
        line_gst = line_sub * (mat.gst_rate / 100.0)
        subtotal += line_sub
        gst_amount += line_gst
        prepared_lines.append((mat, inv, qty, unit_price, line_sub))

    total_amount = round(subtotal + gst_amount, 2)
    subtotal = round(subtotal, 2)
    gst_amount = round(gst_amount, 2)

    # Credit limit check (CRM / Finance)
    if customer.outstanding_balance + total_amount > customer.credit_limit:
        raise ERPError(
            f"Credit limit exceeded for {customer.name}: "
            f"outstanding ₹{customer.outstanding_balance:,.0f} + order ₹{total_amount:,.0f} "
            f"> limit ₹{customer.credit_limit:,.0f}."
        )

    so = SalesOrder(
        customer_id=customer.id,
        warehouse_id=warehouse.id,
        status="Confirmed",
        payment_terms_days=customer.payment_terms_days,
        subtotal=subtotal,
        gst_amount=gst_amount,
        total_amount=total_amount,
    )
    db.add(so)
    db.flush()

    for mat, inv, qty, unit_price, line_sub in prepared_lines:
        db.add(SalesOrderItem(
            sales_order_id=so.id,
            material_id=mat.id,
            quantity=qty,
            unit_price=unit_price,
            discount_pct=discount_pct,
            line_total=round(line_sub, 2),
        ))
        inv.reserved_stock += qty
        if inv.available_stock < inv.reorder_point:
            db.add(Notification(
                title=f"Reorder Alert: {mat.name}",
                message=f"{warehouse.name} available stock ({inv.available_stock}) fell below reorder point ({inv.reorder_point}) after {so.id}.",
                severity="Warning",
                module="Procurement",
            ))

    inv_num = f"GST/26-27/{so.id[-6:]}"
    invoice = SalesInvoice(
        sales_order_id=so.id,
        customer_id=customer.id,
        invoice_number=inv_num,
        subtotal=subtotal,
        gst_amount=gst_amount,
        total_amount=total_amount,
        paid_amount=0.0,
        due_date=datetime.now(UTC) + timedelta(days=customer.payment_terms_days),
        status="Unpaid",
    )
    db.add(invoice)
    customer.outstanding_balance = round(customer.outstanding_balance + total_amount, 2)

    delivery = DeliveryOrder(
        sales_order_id=so.id,
        warehouse_id=warehouse.id,
        vehicle_number="TBD-ASSIGN",
        driver_name="Pending Dispatch",
        route=f"{warehouse.name} → {customer.city or 'Retailer'}",
        status="Packed",
        freight_cost=0.0,
        pod_confirmed=False,
    )
    db.add(delivery)

    # Double-entry accounting
    db.add_all([
        LedgerEntry(
            account_code="1200", account_name="Accounts Receivable", entry_type="Debit",
            amount=total_amount, reference_type="SalesInvoice", reference_id=inv_num,
            description=f"Credit sale {so.id} to {customer.name}",
        ),
        LedgerEntry(
            account_code="4000", account_name="Wholesale Sales Revenue", entry_type="Credit",
            amount=subtotal, reference_type="SalesInvoice", reference_id=inv_num,
            description=f"Revenue for {so.id}",
        ),
        LedgerEntry(
            account_code="2100", account_name="Output GST Payable", entry_type="Credit",
            amount=gst_amount, reference_type="SalesInvoice", reference_id=inv_num,
            description=f"Output GST for {inv_num}",
        ),
    ])

    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"SalesOrder {so.id}")
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="sales_order_created",
            title=f"Sales Order {so.id} Created",
            description=f"Order for {customer.name} (₹{total_amount:,.2f}, {customer.payment_terms_days}-day terms). Invoice {inv_num} & Delivery {delivery.id} generated.",
            new_status="Confirmed",
        )
    else:
        db.flush()
    return {"sales_order_id": so.id, "invoice_number": inv_num, "delivery_id": delivery.id, "total_amount": total_amount}


def record_invoice_payment(
    db: Session, invoice_id: str, amount: float, actor_name: str = "Finance", auto_commit: bool = True
) -> dict:
    inv = db.get(SalesInvoice, invoice_id)
    if not inv:
        raise ERPError("Invoice not found")
    if amount <= 0:
        raise ERPError("Payment amount must be positive")
    remaining = round(inv.total_amount - inv.paid_amount, 2)
    pay = min(round(amount, 2), remaining)
    if pay <= 0:
        raise ERPError("Invoice is already fully paid")

    inv.paid_amount = round(inv.paid_amount + pay, 2)
    inv.status = "Paid" if inv.paid_amount >= inv.total_amount - 0.01 else "Partial"

    customer = db.get(Customer, inv.customer_id)
    if customer:
        customer.outstanding_balance = max(0.0, round(customer.outstanding_balance - pay, 2))

    db.add_all([
        LedgerEntry(
            account_code="1010", account_name="HDFC Operating Bank", entry_type="Debit",
            amount=pay, reference_type="Payment", reference_id=inv.invoice_number,
            description=f"Payment received for {inv.invoice_number}",
        ),
        LedgerEntry(
            account_code="1200", account_name="Accounts Receivable", entry_type="Credit",
            amount=pay, reference_type="Payment", reference_id=inv.invoice_number,
            description=f"Receivable settled for {inv.invoice_number}",
        ),
    ])
    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"Payment {inv.invoice_number}")
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="payment_collected",
            title=f"Payment Collected on {inv.invoice_number}",
            description=f"Collected ₹{pay:,.2f}; invoice status is now {inv.status}.",
            new_status=inv.status,
        )
    else:
        db.flush()
    return {"invoice_id": inv.id, "paid_amount": inv.paid_amount, "status": inv.status}


def create_purchase_order(
    db: Session, supplier_id: str, material_id: str, quantity: int, actor_name: str = "Procurement", auto_commit: bool = True
) -> PurchaseOrder:
    supplier = db.get(Supplier, supplier_id)
    if not supplier:
        raise ERPError(f"Supplier {supplier_id} not found")
    material = db.get(Material, material_id)
    if not material:
        raise ERPError(f"Material {material_id} not found")
    if quantity <= 0:
        raise ERPError("Quantity must be positive")

    total = round(material.unit_cost * quantity, 2)
    po = PurchaseOrder(
        supplier_id=supplier.id,
        material_id=material.id,
        status="Pending",
        total_amount=total,
        quantity=quantity,
        expected_delivery_date=datetime.now(UTC) + timedelta(days=supplier.lead_time_days or 7),
    )
    db.add(po)

    inv = db.query(Inventory).filter(Inventory.material_id == material.id).first()
    if inv:
        inv.incoming_stock = (inv.incoming_stock or 0) + quantity

    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"PurchaseOrder {po.id}")
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="po_created",
            title=f"Purchase Order {po.id} Created",
            description=f"Ordered {quantity}x {material.name} from {supplier.name} (₹{total:,.2f}).",
            new_status="Pending",
        )
    else:
        db.flush()
    return po


def receive_grn(
    db: Session, purchase_order_id: str, warehouse_id: str, received_qty: int, actor_name: str = "Warehouse", auto_commit: bool = True
) -> dict:
    po = db.get(PurchaseOrder, purchase_order_id)
    if not po:
        raise ERPError("Purchase order not found")
    wh = db.get(Warehouse, warehouse_id)
    if not wh:
        raise ERPError("Warehouse not found")
    if received_qty <= 0:
        raise ERPError("Received quantity must be positive")

    grn = GoodsReceiptNote(
        purchase_order_id=po.id, warehouse_id=wh.id, received_qty=received_qty, status="Received"
    )
    db.add(grn)
    po.status = "Received"

    inv = (
        db.query(Inventory)
        .filter(Inventory.material_id == po.material_id, Inventory.warehouse_id == wh.id)
        .first()
    )
    if inv:
        inv.current_stock += received_qty
        inv.incoming_stock = max(0, (inv.incoming_stock or 0) - received_qty)
    else:
        db.add(Inventory(
            material_id=po.material_id, warehouse_id=wh.id,
            current_stock=received_qty, reorder_point=15,
        ))

    supplier = db.get(Supplier, po.supplier_id)
    if supplier:
        supplier.outstanding_payable = round((supplier.outstanding_payable or 0.0) + po.total_amount, 2)

    db.add_all([
        LedgerEntry(
            account_code="1300", account_name="Inventory Asset", entry_type="Debit",
            amount=po.total_amount, reference_type="GRN", reference_id=po.id,
            description=f"Goods received on {po.id} at {wh.name}",
        ),
        LedgerEntry(
            account_code="2000", account_name="Accounts Payable", entry_type="Credit",
            amount=po.total_amount, reference_type="GRN", reference_id=po.id,
            description=f"Supplier payable for {po.id}",
        ),
    ])
    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"GRN {grn.id}")
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="grn_received",
            title=f"GRN {grn.id} Recorded for {po.id}",
            description=f"Received {received_qty} units into {wh.name}; inventory & payables updated.",
            new_status="Received",
        )
    else:
        db.flush()
    return {"grn_id": grn.id, "purchase_order_id": po.id, "received_qty": received_qty}


def create_stock_transfer(
    db: Session,
    material_id: str,
    from_warehouse_id: str,
    to_warehouse_id: str,
    quantity: int,
    actor_name: str = "Warehouse",
    reference_exception_id: str | None = None,
    auto_commit: bool = True,
) -> StockTransfer:
    if from_warehouse_id == to_warehouse_id:
        raise ERPError("Source and destination warehouse cannot be the same")
    if quantity <= 0:
        raise ERPError("Transfer quantity must be positive")

    src = (
        db.query(Inventory)
        .filter(Inventory.material_id == material_id, Inventory.warehouse_id == from_warehouse_id)
        .first()
    )
    if not src or src.available_stock < quantity:
        avail = src.available_stock if src else 0
        raise ERPError(f"Insufficient available stock at source warehouse (available: {avail})")

    dst = (
        db.query(Inventory)
        .filter(Inventory.material_id == material_id, Inventory.warehouse_id == to_warehouse_id)
        .first()
    )
    src.current_stock -= quantity
    if dst:
        dst.current_stock += quantity
    else:
        db.add(Inventory(
            material_id=material_id, warehouse_id=to_warehouse_id,
            current_stock=quantity, reorder_point=15,
        ))

    trf = StockTransfer(
        material_id=material_id,
        from_warehouse_id=from_warehouse_id,
        to_warehouse_id=to_warehouse_id,
        quantity=quantity,
        status="Completed",
        reference_exception_id=reference_exception_id,
    )
    db.add(trf)
    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"StockTransfer {trf.id}")
        db.commit()
        log_event(
            db, reference_exception_id, actor=actor_name, event_type="stock_transfer",
            title=f"Stock Transfer {trf.id} Completed",
            description=f"Transferred {quantity} units of {material_id} from {from_warehouse_id} to {to_warehouse_id}.",
            new_status="Completed",
        )
    else:
        db.flush()
    return trf


def update_delivery_status(
    db: Session, delivery_id: str, new_status: str, actor_name: str = "Logistics", auto_commit: bool = True
) -> DeliveryOrder:
    delivery = db.get(DeliveryOrder, delivery_id)
    if not delivery:
        raise ERPError("Delivery order not found")

    prev = delivery.status
    delivery.status = new_status
    if new_status == "Dispatched" and not delivery.dispatched_at:
        delivery.dispatched_at = datetime.now(UTC)
    if new_status == "Delivered":
        delivery.pod_confirmed = True
        so = db.get(SalesOrder, delivery.sales_order_id)
        if so and so.status != "Delivered":
            so.status = "Delivered"
            for item in so.items:
                inv = (
                    db.query(Inventory)
                    .filter(Inventory.material_id == item.material_id, Inventory.warehouse_id == delivery.warehouse_id)
                    .first()
                )
                if inv:
                    inv.current_stock = max(0, inv.current_stock - item.quantity)
                    inv.reserved_stock = max(0, inv.reserved_stock - item.quantity)

    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"DeliveryOrder {delivery.id}")
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="delivery_updated",
            title=f"Delivery {delivery.id} → {new_status}",
            description=f"Shipment for {delivery.sales_order_id} updated from {prev} to {new_status}.",
            previous_status=prev, new_status=new_status,
        )
    else:
        db.flush()
    return delivery


def cancel_purchase_order(
    db: Session, purchase_order_id: str, reason: str, actor_name: str = "Procurement", auto_commit: bool = True
) -> PurchaseOrder:
    po = db.get(PurchaseOrder, purchase_order_id)
    if not po:
        raise ERPError(f"Purchase order {purchase_order_id} not found")
    if po.status in ("Received", "Cancelled"):
        raise ERPError(f"Cannot cancel purchase order {po.id} in status '{po.status}'")
    prev = po.status
    po.status = "Cancelled"
    inv = db.query(Inventory).filter(Inventory.material_id == po.material_id).first()
    if inv:
        inv.incoming_stock = max(0, (inv.incoming_stock or 0) - po.quantity)
    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"Cancelled PO {po.id}")
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="po_cancelled",
            title=f"Purchase Order {po.id} Cancelled",
            description=f"Cancelled {po.id} ({po.quantity} units): {reason}",
            previous_status=prev, new_status="Cancelled",
        )
    else:
        db.flush()
    return po


def cancel_sales_order(
    db: Session, sales_order_id: str, reason: str, actor_name: str = "Sales", auto_commit: bool = True
) -> SalesOrder:
    so = db.get(SalesOrder, sales_order_id)
    if not so:
        raise ERPError(f"Sales order {sales_order_id} not found")
    if so.status in ("Delivered", "Cancelled"):
        raise ERPError(f"Cannot cancel sales order {so.id} in status '{so.status}'")
    prev = so.status
    so.status = "Cancelled"
    for item in so.items:
        if so.warehouse_id:
            inv = db.query(Inventory).filter(
                Inventory.material_id == item.material_id, Inventory.warehouse_id == so.warehouse_id
            ).first()
            if inv:
                inv.reserved_stock = max(0, (inv.reserved_stock or 0) - item.quantity)
    inv_doc = db.query(SalesInvoice).filter(SalesInvoice.sales_order_id == so.id).first()
    if inv_doc and inv_doc.paid_amount == 0:
        unpaid = inv_doc.total_amount
        inv_doc.status = "Cancelled"
        cus = db.get(Customer, so.customer_id)
        if cus:
            cus.outstanding_balance = max(0.0, round(cus.outstanding_balance - unpaid, 2))
    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"Cancelled SO {so.id}")
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="so_cancelled",
            title=f"Sales Order {so.id} Cancelled",
            description=f"Cancelled {so.id}: {reason}",
            previous_status=prev, new_status="Cancelled",
        )
    else:
        db.flush()
    return so


def pay_supplier_payable(
    db: Session, supplier_id: str, amount: float, actor_name: str = "Finance", auto_commit: bool = True
) -> dict:
    sup = db.get(Supplier, supplier_id)
    if not sup:
        raise ERPError(f"Supplier {supplier_id} not found")
    if amount <= 0:
        raise ERPError("Payment amount must be positive")
    pay = min(round(amount, 2), round(sup.outstanding_payable or 0.0, 2))
    if pay <= 0:
        raise ERPError(f"No outstanding payable for {sup.name}")

    cash_entries = db.query(LedgerEntry).filter(LedgerEntry.account_code == "1010").all()
    if cash_entries:
        avail_cash = sum(e.amount for e in cash_entries if e.entry_type == "Debit") - sum(
            e.amount for e in cash_entries if e.entry_type == "Credit"
        )
        if pay > avail_cash:
            raise ERPError(f"Cash constraint violated: payment ₹{pay:,.0f} exceeds bank cash ₹{avail_cash:,.0f}")

    sup.outstanding_payable = round((sup.outstanding_payable or 0.0) - pay, 2)
    db.add_all([
        LedgerEntry(
            account_code="2000", account_name="Accounts Payable", entry_type="Debit",
            amount=pay, reference_type="SupplierPayment", reference_id=sup.id,
            description=f"Payable settled to {sup.name}",
        ),
        LedgerEntry(
            account_code="1010", account_name="HDFC Operating Bank", entry_type="Credit",
            amount=pay, reference_type="SupplierPayment", reference_id=sup.id,
            description=f"Bank transfer to {sup.name}",
        ),
    ])
    if auto_commit:
        from services.staleness import revalidate_pending_options
        revalidate_pending_options(db, f"SupplierPayment {sup.id}")
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="supplier_paid",
            title=f"Paid ₹{pay:,.0f} to {sup.name}",
            description=f"Remaining payable: ₹{sup.outstanding_payable:,.0f}",
            new_status="Paid",
        )
    else:
        db.flush()
    return {"supplier_id": sup.id, "paid": pay, "remaining_payable": sup.outstanding_payable}


def adjust_inventory_stock(
    db: Session, material_id: str, warehouse_id: str, stock_delta: int, reason: str,
    actor_name: str = "Warehouse", auto_commit: bool = True,
) -> Inventory:
    inv = db.query(Inventory).filter(
        Inventory.material_id == material_id, Inventory.warehouse_id == warehouse_id
    ).first()
    if not inv:
        raise ERPError(f"Inventory record not found for {material_id} at {warehouse_id}")
    new_stock = inv.current_stock + int(stock_delta)
    if new_stock < 0:
        raise ERPError(f"Adjustment would result in negative stock ({new_stock})")
    inv.current_stock = new_stock
    if auto_commit:
        db.commit()
        log_event(
            db, None, actor=actor_name, event_type="stock_adjusted",
            title=f"Stock Adjusted ({material_id} @ {warehouse_id})",
            description=f"Delta {stock_delta:+d} units ({reason}). New stock: {new_stock}",
            new_status=inv.status,
        )
    else:
        db.flush()
    return inv
