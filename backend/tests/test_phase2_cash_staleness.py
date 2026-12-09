"""Phase 2 Tests: 30-Day Probabilistic Cash Forecast & Event-Driven Staleness Re-Validation."""
from datetime import datetime, timedelta, UTC
from db.models import (
    LedgerEntry, Customer, SalesOrder, SalesInvoice, Supplier,
    PurchaseOrder, Material, Warehouse, Inventory, Exception_,
    ExceptionStatus, RecoveryOption,
)
from services.cash_forecast import build_cash_forecast
from services.staleness import revalidate_pending_options


def test_cash_forecast_distinguishes_confirmed_and_p10_inflows(db_session):
    db_session.add(LedgerEntry(id="LED-1", account_code="1010", account_name="Bank", entry_type="Debit", amount=800000.0))
    db_session.add(Customer(id="CUS-1", name="Risky Mart", segment="Risky", credit_limit=500000.0, outstanding_balance=200000.0))
    db_session.add(SalesOrder(id="SO-1", customer_id="CUS-1", status="Confirmed", total_amount=200000.0))
    db_session.add(SalesInvoice(
        id="INV-1", sales_order_id="SO-1", customer_id="CUS-1", invoice_number="GST/1",
        total_amount=200000.0, paid_amount=0.0, due_date=datetime.now(UTC) + timedelta(days=5), status="Unpaid",
    ))
    db_session.add(Supplier(id="SUP-1", name="OEM", payment_terms_days=7, outstanding_payable=600000.0))
    db_session.commit()

    forecast = build_cash_forecast(db_session)
    assert forecast["confirmed_cash"] == 800000.0
    assert forecast["investable_cash"] == 300000.0
    p7 = next(p for p in forecast["projections"] if p["horizon_days"] == 7)
    assert p7["expected_inflows_p50"] > p7["conservative_inflows_p10"]
    assert p7["reserve_shortfall_p10"] > 0


def test_event_driven_staleness_marks_option_stale_at_zero_llm_cost(db_session):
    db_session.add(Material(id="SKU-TV", sku="SKU-TV", name="QLED TV", unit_cost=40000.0, wholesale_price=50000.0))
    db_session.add(Warehouse(id="WH-DEL", name="Delhi"))
    db_session.add(Warehouse(id="WH-MUM", name="Mumbai"))
    inv_del = Inventory(id="INV-1", material_id="SKU-TV", warehouse_id="WH-DEL", current_stock=30, reorder_point=10)
    db_session.add(inv_del)
    db_session.add(Inventory(id="INV-2", material_id="SKU-TV", warehouse_id="WH-MUM", current_stock=5, reorder_point=20))
    db_session.add(Exception_(
        id="EXC-1", title="Stockout", type="Warehouse Stockout",
        status=ExceptionStatus.PENDING_APPROVAL, severity="High", priority="P1", reason="Low",
    ))
    db_session.add(RecoveryOption(
        id="OPT-1", exception_id="EXC-1", option_name="Transfer 25 from Delhi",
        strategy_type="Reallocate Available Inventory", feasibility="High",
        calculation_reference={"action_plan": [{"tool": "transfer_stock", "params": {
            "material_id": "SKU-TV", "from_warehouse_id": "WH-DEL", "to_warehouse_id": "WH-MUM", "quantity": 25
        }}]},
    ))
    db_session.commit()

    # Initially valid
    assert revalidate_pending_options(db_session, "Initial check") == 0

    # Simulate another sales order depleting Delhi stock down to 10
    inv_del.current_stock = 10
    db_session.commit()

    stale_cnt = revalidate_pending_options(db_session, "SalesOrder SO-99")
    assert stale_cnt == 1
    opt = db_session.get(RecoveryOption, "OPT-1")
    assert opt.is_stale is True
    assert "SalesOrder SO-99" in opt.staleness_reason
