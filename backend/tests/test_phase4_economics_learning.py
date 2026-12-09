"""Phase 4 Tests: Electronics Depreciation, Incentives, GST ITC Exposure & Outcome Calibration."""
from db.models import Material, Warehouse, Inventory, Supplier, Customer, SupplierIncentive
from services.electronics_economics import evaluate_economics, record_and_calibrate_outcome


def test_electronics_depreciation_gst_itc_and_incentive_net_benefit(db_session):
    db_session.add(Supplier(id="SUP-1", name="Samsung", lead_time_days=7))
    db_session.add(Material(
        id="SKU-SP", sku="SKU-SP", name="Smartphone X", unit_cost=20000.0,
        wholesale_price=24000.0, gst_rate=18.0, market_price=18000.0, monthly_depreciation_rate=0.05,
    ))
    db_session.add(Warehouse(id="WH-1", name="Mumbai"))
    db_session.add(Inventory(id="INV-1", material_id="SKU-SP", warehouse_id="WH-1", current_stock=200, reorder_point=20))
    db_session.add(SupplierIncentive(
        id="INC-1", supplier_id="SUP-1", material_id="SKU-SP",
        incentive_type="Rebate", reward_pct=4.0, min_qty=100, claimed=False,
    ))
    db_session.commit()

    res = evaluate_economics(db_session)
    # 200 * 20000 * 18% = ₹7,20,000 GST ITC locked
    assert res["total_gst_itc_locked_inr"] == 720000.0
    dep = res["depreciation_risks"][0]
    # (20000 - 18000) * 200 = ₹4,00,000 market price erosion
    assert dep["market_price_erosion_inr"] == 400000.0
    assert res["unclaimed_incentives"][0]["net_benefit_inr"] < res["unclaimed_incentives"][0]["estimated_gain_inr"]


def test_outcome_learning_calibrates_customer_payment_probability(db_session):
    db_session.add(Customer(id="CUS-1", name="Metro Mart", on_time_payment_prob=0.80))
    db_session.commit()

    # Predicted ₹2,00,000 collection, actual ₹50,000 (25% collected)
    out = record_and_calibrate_outcome(
        db_session, "Customer", "CUS-1", "collection_amount",
        predicted_value=200000.0, actual_value=50000.0, exception_id="EXC-1",
    )
    assert out["variance"] == -150000.0
    # EMA: 0.7 * 0.80 + 0.3 * 0.25 = 0.635
    assert out["calibrated_value"] == 0.635
    assert db_session.get(Customer, "CUS-1").on_time_payment_prob == 0.635
