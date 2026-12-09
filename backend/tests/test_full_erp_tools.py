"""Tests for Full 14-Tool Human-Parity ERP Action Registry & SAVEPOINT Simulation."""
from db.models import (
    Supplier, Material, Warehouse, Inventory, PurchaseOrder,
    Customer, SalesOrder, SalesOrderItem, SalesInvoice, LedgerEntry,
)
from services.simulator import simulate_action_plan, execute_action_plan


def test_human_like_multi_step_workflow_transfer_and_cancel_delayed_po(db_session):
    """Simulates & executes the exact human procedure:
    1) Transfer stock from Delhi to Mumbai
    2) Cancel the delayed PO-5921
    3) Replenish Delhi with a fresh PO to a reliable supplier
    """
    db_session.add(LedgerEntry(id="LED-1", account_code="1010", account_name="Bank", entry_type="Debit", amount=2500000.0))
    db_session.add(Supplier(id="SUP-1", name="Samsung", lead_time_days=10, status="Active"))
    db_session.add(Supplier(id="SUP-2", name="Redington", lead_time_days=3, status="Active"))
    db_session.add(Material(id="SKU-TV", sku="SKU-TV", name="QLED TV", unit_cost=40000.0, wholesale_price=55000.0))
    db_session.add(Warehouse(id="WH-MUM", name="Mumbai Hub"))
    db_session.add(Warehouse(id="WH-DEL", name="Delhi Hub"))
    db_session.add(Inventory(id="INV-M", material_id="SKU-TV", warehouse_id="WH-MUM", current_stock=5, incoming_stock=40, reorder_point=20))
    db_session.add(Inventory(id="INV-D", material_id="SKU-TV", warehouse_id="WH-DEL", current_stock=55, reorder_point=15))
    db_session.add(PurchaseOrder(id="PO-DELAY", supplier_id="SUP-1", material_id="SKU-TV", status="Delayed", quantity=40, total_amount=1600000.0))
    db_session.commit()

    plan = [
        {"tool": "transfer_stock", "params": {"material_id": "SKU-TV", "from_warehouse_id": "WH-DEL", "to_warehouse_id": "WH-MUM", "quantity": 20}},
        {"tool": "cancel_purchase_order", "params": {"purchase_order_id": "PO-DELAY", "reason": "Delayed 10d; fulfilled from Delhi"}},
        {"tool": "create_purchase_order", "params": {"supplier_id": "SUP-2", "material_id": "SKU-TV", "quantity": 20}},
    ]

    sim = simulate_action_plan(db_session, plan, "EXC-1")
    assert sim["feasible"] is True
    assert len(sim["steps_executed"]) == 3
    assert any("Cancelled Purchase Orders: 0 → 1" in d for d in sim["state_diff"])
    # Live DB must still be untouched after SAVEPOINT rollback
    db_session.expire_all()
    assert db_session.get(PurchaseOrder, "PO-DELAY").status == "Delayed"
    assert db_session.get(Inventory, "INV-M").current_stock == 5

    # Execute for real after approval
    execute_action_plan(db_session, plan, "Planner", "EXC-1")
    db_session.commit()
    assert db_session.get(PurchaseOrder, "PO-DELAY").status == "Cancelled"
    assert db_session.get(Inventory, "INV-M").current_stock == 25


def test_collect_payment_and_pay_supplier_and_cancel_so(db_session):
    db_session.add(LedgerEntry(id="LED-1", account_code="1010", account_name="Bank", entry_type="Debit", amount=200000.0))
    db_session.add(Supplier(id="SUP-1", name="LG", outstanding_payable=300000.0, lead_time_days=5))
    db_session.add(Material(id="SKU-RF", sku="SKU-RF", name="LG Fridge", unit_cost=30000.0, wholesale_price=36000.0))
    db_session.add(Warehouse(id="WH-1", name="Mumbai"))
    db_session.add(Inventory(id="INV-1", material_id="SKU-RF", warehouse_id="WH-1", current_stock=20, reserved_stock=5, reorder_point=10))
    db_session.add(Customer(id="CUS-1", name="Croma", credit_limit=500000.0, outstanding_balance=250000.0))
    db_session.add(SalesOrder(id="SO-1", customer_id="CUS-1", warehouse_id="WH-1", status="Confirmed", total_amount=250000.0))
    db_session.add(SalesOrderItem(id="SOI-1", sales_order_id="SO-1", material_id="SKU-RF", quantity=5, unit_price=36000.0, line_total=180000.0))
    db_session.add(SalesInvoice(id="INV-S1", sales_order_id="SO-1", customer_id="CUS-1", invoice_number="GST/1", total_amount=250000.0, paid_amount=0.0, status="Unpaid"))
    db_session.commit()

    plan = [
        {"tool": "collect_invoice_payment", "params": {"invoice_id": "INV-S1", "amount": 250000.0}},
        {"tool": "pay_supplier_payable", "params": {"supplier_id": "SUP-1", "amount": 300000.0}},
    ]
    sim = simulate_action_plan(db_session, plan, "EXC-2")
    assert sim["feasible"] is True
    assert any("Operating Bank Cash: ₹200,000 → ₹150,000" in d for d in sim["state_diff"])
