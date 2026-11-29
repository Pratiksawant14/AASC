"""Deterministic calculation tests. Covers master-spec test scenarios A, B, C, D, E."""
from datetime import datetime, timedelta, UTC

from db.models import Supplier, Material, Warehouse, Inventory, PurchaseOrder, Exception_, ExceptionStatus
from services.calculations import compute_impact, generate_recovery_options


def _base_entities(db_session):
    sup = Supplier(id="SUP-1", name="Acme Supplier", region="EU", status="Active",
                    lead_time_days=10, reliability_score=95.0)
    mat = Material(id="MAT-1", sku="MAT-1", name="Widget")
    wh1 = Warehouse(id="WH-1", name="Hamburg")
    wh2 = Warehouse(id="WH-2", name="Lyon")
    db_session.add_all([sup, mat, wh1, wh2])
    db_session.flush()
    return sup, mat, wh1, wh2


def _make_exception(db_session, po, delay_days=7):
    exc = Exception_(
        id="EXC-TEST", title="Test delay", type="Supplier Delay",
        supplier_id=po.supplier_id, purchase_order_id=po.id, status=ExceptionStatus.DRAFT,
        severity="High", priority="P1", delay_days=delay_days, reason="test",
    )
    db_session.add(exc)
    db_session.flush()
    return exc


def test_scenario_a_delay_with_insufficient_inventory(db_session):
    """Scenario A: supplier delayed 4+ days, insufficient inventory -> shortage computed, expedite option present."""
    sup, mat, wh1, wh2 = _base_entities(db_session)
    db_session.add(Inventory(material_id=mat.id, warehouse_id=wh1.id, current_stock=50, reorder_point=100))
    po = PurchaseOrder(id="PO-1", supplier_id=sup.id, material_id=mat.id, quantity=500, total_amount=5000)
    db_session.add(po)
    db_session.flush()
    exc = _make_exception(db_session, po, delay_days=4)

    impact = compute_impact(db_session, exc)
    assert impact.shortage_units == 450
    assert impact.available_at_primary == 50

    options = generate_recovery_options(db_session, exc, impact)
    strategies = {o.strategy_type for o in options}
    assert "Expedite Supplier Shipment" in strategies
    assert "Partial Fulfillment" in strategies
    # No surplus anywhere else, so reallocation must not be fabricated.
    assert "Reallocate Available Inventory" not in strategies


def test_scenario_b_reallocation_from_other_warehouse(db_session):
    """Scenario B: material available in another warehouse -> reallocation option generated."""
    sup, mat, wh1, wh2 = _base_entities(db_session)
    db_session.add(Inventory(material_id=mat.id, warehouse_id=wh1.id, current_stock=20, reorder_point=100))
    db_session.add(Inventory(material_id=mat.id, warehouse_id=wh2.id, current_stock=800, reorder_point=100))
    po = PurchaseOrder(id="PO-2", supplier_id=sup.id, material_id=mat.id, quantity=100, total_amount=1000)
    db_session.add(po)
    db_session.flush()
    exc = _make_exception(db_session, po, delay_days=3)

    impact = compute_impact(db_session, exc)
    options = generate_recovery_options(db_session, exc, impact)
    realloc = next((o for o in options if o.strategy_type == "Reallocate Available Inventory"), None)
    assert realloc is not None
    assert realloc.source_location == "Lyon"
    assert realloc.calculation_reference["transfer_qty"] == impact.shortage_units
    assert realloc.feasibility == "High"


def test_scenario_c_alternative_supplier_higher_cost(db_session):
    """Scenario C: an alternative supplier exists but at higher cost -> cost_delta is positive and real."""
    sup1 = Supplier(id="SUP-CHEAP", name="Cheap Co", region="EU", status="Active", lead_time_days=10, reliability_score=90.0)
    sup2 = Supplier(id="SUP-EXPENSIVE", name="Premium Co", region="EU", status="Active", lead_time_days=5, reliability_score=99.0)
    mat = Material(id="MAT-2", sku="MAT-2", name="Part")
    db_session.add_all([sup1, sup2, mat])
    db_session.flush()

    po_current = PurchaseOrder(id="PO-CUR", supplier_id=sup1.id, material_id=mat.id, quantity=100, total_amount=1000)  # $10/unit
    po_alt_history = PurchaseOrder(id="PO-ALT-HIST", supplier_id=sup2.id, material_id=mat.id, quantity=100, total_amount=1500)  # $15/unit
    db_session.add_all([po_current, po_alt_history])
    db_session.flush()
    exc = _make_exception(db_session, po_current, delay_days=5)

    impact = compute_impact(db_session, exc)
    options = generate_recovery_options(db_session, exc, impact)
    alt = next(o for o in options if o.strategy_type == "Alternative Approved Supplier")
    assert alt.alternative_supplier_id == "SUP-EXPENSIVE"
    assert alt.calculation_reference["cost_delta"] > 0
    assert alt.estimated_cost == 15 * impact.required_quantity


def test_scenario_d_some_options_fail_constraints(db_session):
    """Scenario D: several alternatives exist but some are infeasible for lack of data."""
    sup, mat, wh1, wh2 = _base_entities(db_session)
    # No inventory rows at all anywhere for this material.
    po = PurchaseOrder(id="PO-3", supplier_id=sup.id, material_id=mat.id, quantity=200, total_amount=2000)
    db_session.add(po)
    db_session.flush()
    exc = _make_exception(db_session, po, delay_days=6)

    impact = compute_impact(db_session, exc)
    options = generate_recovery_options(db_session, exc, impact)
    strategies = {o.strategy_type for o in options}
    # No stock anywhere -> no reallocation, no partial fulfillment possible.
    assert "Reallocate Available Inventory" not in strategies
    assert "Partial Fulfillment" not in strategies
    # Expedite is still a valid strategy regardless of inventory data.
    assert "Expedite Supplier Shipment" in strategies


def test_scenario_e_missing_inventory_data(db_session):
    """Scenario E: inventory data is missing entirely -> impact calc reports it, doesn't fabricate stock."""
    sup = Supplier(id="SUP-5", name="NoData Supplier", region="EU", status="Active", lead_time_days=10, reliability_score=90.0)
    mat = Material(id="MAT-5", sku="MAT-5", name="Ghost Part")
    db_session.add_all([sup, mat])
    db_session.flush()
    po = PurchaseOrder(id="PO-5", supplier_id=sup.id, material_id=mat.id, quantity=300, total_amount=3000)
    db_session.add(po)
    db_session.flush()
    exc = _make_exception(db_session, po, delay_days=2)

    impact = compute_impact(db_session, exc)
    assert impact.available_at_primary is None
    assert impact.shortage_units == 300
    assert any("No inventory records" in a for a in impact.assumptions)


def test_no_purchase_order_linked(db_session):
    """Exception with no linked PO -> impact cannot be quantified, reported not guessed."""
    sup = Supplier(id="SUP-6", name="X", region="EU", status="Active", lead_time_days=5, reliability_score=90.0)
    db_session.add(sup)
    db_session.flush()
    exc = Exception_(id="EXC-NOPO", title="No PO", type="Supplier Delay", supplier_id=sup.id,
                      purchase_order_id=None, status=ExceptionStatus.DRAFT, severity="Low", priority="P3", delay_days=1)
    db_session.add(exc)
    db_session.flush()

    impact = compute_impact(db_session, exc)
    assert impact.required_quantity == 0
    assert impact.shortage_units == 0
    assert "No purchase order" in impact.assumptions[0]
