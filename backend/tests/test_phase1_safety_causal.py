"""Phase 1 Tests: Cash/Margin Guards, SAVEPOINT Secondary-Exception Detection, Causal Graph & Impact Scoring."""
import pytest
from db.models import (
    Supplier, Material, Warehouse, Inventory, PurchaseOrder,
    LedgerEntry, Exception_, ExceptionStatus, Customer,
)
from agents.erp_tools import dispatch_tool_call
from services.erp_service import ERPError
from services.simulator import simulate_action_plan
from services.causal_engine import build_causal_links, score_exceptions


def test_margin_guard_blocks_discount_below_unit_cost(db_session):
    db_session.add(Material(
        id="MAT-1", sku="MAT-1", name="Test Phone", unit_cost=31000.0, wholesale_price=36000.0, is_dead_stock=True
    ))
    db_session.commit()
    with pytest.raises(ERPError, match="Margin guard violated"):
        dispatch_tool_call(
            db_session, "apply_promotional_discount",
            {"material_id": "MAT-1", "discount_pct": 30}, actor_name="Test",
        )


def test_cash_guard_blocks_po_exceeding_available_cash(db_session):
    db_session.add(Supplier(id="SUP-1", name="Sup 1", lead_time_days=5))
    db_session.add(Material(id="MAT-1", sku="MAT-1", name="Test TV", unit_cost=50000.0, wholesale_price=58000.0))
    db_session.add(LedgerEntry(id="LED-1", account_code="1010", account_name="Bank", entry_type="Debit", amount=100000.0))
    db_session.commit()

    with pytest.raises(ERPError, match="Cash constraint violated"):
        dispatch_tool_call(
            db_session, "create_purchase_order",
            {"supplier_id": "SUP-1", "material_id": "MAT-1", "quantity": 10}, actor_name="Test",
        )


def test_savepoint_detects_secondary_exception_induced_by_transfer(db_session):
    db_session.add(Material(id="MAT-TV", sku="MAT-TV", name="QLED TV", unit_cost=40000.0, wholesale_price=50000.0))
    db_session.add(Warehouse(id="WH-1", name="Hub 1"))
    db_session.add(Warehouse(id="WH-2", name="Hub 2"))
    # Hub 1 is at 25 (reorder 20 -> healthy); transferring 10 drops Hub 1 to 15 (< 20 -> induces Low Stock!)
    db_session.add(Inventory(id="INV-1", material_id="MAT-TV", warehouse_id="WH-1", current_stock=25, reorder_point=20))
    db_session.add(Inventory(id="INV-2", material_id="MAT-TV", warehouse_id="WH-2", current_stock=5, reorder_point=20))
    db_session.commit()

    sim = simulate_action_plan(
        db_session,
        [{"tool": "transfer_stock", "params": {"material_id": "MAT-TV", "from_warehouse_id": "WH-1", "to_warehouse_id": "WH-2", "quantity": 10}}],
        "EXC-TEST",
    )
    assert sim["feasible"] is True
    assert "Low Stock: QLED TV at Hub 1" in sim["new_exceptions_induced"]
    # Verify rollback left Hub 1 untouched
    db_session.expire_all()
    assert db_session.get(Inventory, "INV-1").current_stock == 25


def test_causal_links_and_impact_scoring(db_session):
    db_session.add(Supplier(id="SUP-1", name="Samsung", lead_time_days=10))
    db_session.add(Material(id="SKU-TV", sku="SKU-TV", name="Samsung TV", unit_cost=40000.0, wholesale_price=50000.0))
    db_session.add(PurchaseOrder(id="PO-1", supplier_id="SUP-1", material_id="SKU-TV", status="Delayed", total_amount=800000.0, quantity=20))
    db_session.add(Customer(id="CUS-1", name="Metro Mart", credit_limit=500000.0, outstanding_balance=450000.0))
    db_session.add(Exception_(
        id="EXC-P", title="[PUR-01] Delayed PO: PO-1", type="Supplier Delivery Delay",
        supplier_id="SUP-1", purchase_order_id="PO-1", status=ExceptionStatus.DRAFT,
        severity="High", priority="P1", delay_days=10, reason="Delay",
    ))
    db_session.add(Exception_(
        id="EXC-S", title="[INV-01] Low Stock: Samsung TV (WH-MUM)", type="Warehouse Stockout",
        supplier_id="SUP-1", purchase_order_id="PO-1", status=ExceptionStatus.DRAFT,
        severity="Critical", priority="P1", delay_days=0, reason="Low stock",
    ))
    db_session.commit()

    links = build_causal_links(db_session)
    score_exceptions(db_session)
    db_session.commit()

    assert len(links) == 1
    assert links[0]["parent_id"] == "EXC-P"
    assert links[0]["child_id"] == "EXC-S"
    assert links[0]["relationship_type"] == "verified_causal"
    exc_p = db_session.get(Exception_, "EXC-P")
    assert exc_p.financial_exposure_inr == 800000.0
    assert exc_p.impact_score > 0
