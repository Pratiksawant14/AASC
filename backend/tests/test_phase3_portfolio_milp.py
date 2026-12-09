"""Phase 3 Tests: Joint Working-Capital-Constrained MILP Portfolio Optimizer."""
from db.models import (
    LedgerEntry, Material, Warehouse, Inventory, Supplier, Customer, SalesOrder, SalesInvoice,
)
from services.portfolio_optimizer import optimize_working_capital_portfolio


def test_milp_portfolio_respects_cash_constraint_and_coordinates_collections(db_session):
    # Bank cash = ₹6,00,000 -> min reserve ₹5,00,000 -> investable cash = ₹1,00,000
    db_session.add(LedgerEntry(id="LED-1", account_code="1010", account_name="Bank", entry_type="Debit", amount=600000.0))
    db_session.add(Supplier(id="SUP-1", name="Samsung", status="Active", lead_time_days=5, reliability_score=95.0, outstanding_payable=500000.0))
    db_session.add(Material(id="SKU-TV", sku="SKU-TV", name="QLED TV", unit_cost=40000.0, wholesale_price=55000.0, is_dead_stock=False))
    db_session.add(Warehouse(id="WH-MUM", name="Mumbai Hub"))
    db_session.add(Warehouse(id="WH-DEL", name="Delhi Hub"))
    # Mumbai short (5 < 20), Delhi has surplus (35 > 10) -> zero-cash transfer is available!
    db_session.add(Inventory(id="INV-1", material_id="SKU-TV", warehouse_id="WH-MUM", current_stock=5, reorder_point=20))
    db_session.add(Inventory(id="INV-2", material_id="SKU-TV", warehouse_id="WH-DEL", current_stock=35, reorder_point=10))
    db_session.add(Customer(id="CUS-1", name="Reliance", segment="High-Value", credit_limit=1000000.0))
    db_session.add(SalesOrder(id="SO-1", customer_id="CUS-1", status="Confirmed", total_amount=400000.0))
    db_session.add(SalesInvoice(id="INV-S1", sales_order_id="SO-1", customer_id="CUS-1", invoice_number="GST/1", total_amount=400000.0, paid_amount=0.0, status="Unpaid"))
    db_session.commit()

    res = optimize_working_capital_portfolio(db_session, conservative=False)
    assert res["investable_cash"] == 100000.0
    # Unconstrained departmental actions demand > ₹1,00,000 (₹6L PO + ₹5L AP = ₹11L)
    assert res["unconstrained_cash_breach"] > 0
    # Joint MILP portfolio MUST stay within cash constraint (cash_breach == 0)
    assert res["counterfactuals"]["joint_milp_portfolio"]["cash_breach"] == 0.0
    assert res["projected_ending_cash"] >= res["min_operating_reserve"]
    # Zero-cash transfer & receivable collection should be selected
    selected_ids = {a["id"] for a in res["selected_actions"]}
    assert "ACT-TRF-SKU-TV" in selected_ids
    assert "ACT-COL-INV-S1" in selected_ids
    assert res["savepoint_verification"]["feasible"] is True
