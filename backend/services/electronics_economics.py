"""Electronics Depreciation, Manufacturer Incentives & Outcome Learning (Gaps 06, 07, 12, 16)."""
from sqlalchemy.orm import Session

from db.models import (
    Material, Inventory, SupplierIncentive, OutcomeTracking, Customer, Supplier,
)


def evaluate_economics(db: Session) -> dict:
    materials = db.query(Material).all()
    inv_rows = db.query(Inventory).all()
    by_mat: dict[str, int] = {}
    for i in inv_rows:
        by_mat[i.material_id] = by_mat.get(i.material_id, 0) + max(0, i.current_stock)

    depreciation_risks = []
    total_gst_itc_locked = 0.0
    for m in materials:
        qty = by_mat.get(m.id, 0)
        stock_val = qty * m.unit_cost
        total_gst_itc_locked += stock_val * (m.gst_rate / 100.0)
        monthly_erosion = round(stock_val * (m.monthly_depreciation_rate or 0.03), 2)
        market_drop = 0.0
        if m.market_price is not None and m.market_price < m.unit_cost:
            market_drop = round((m.unit_cost - m.market_price) * qty, 2)
        depreciation_risks.append({
            "material_id": m.id,
            "name": m.name,
            "qty": qty,
            "stock_value": round(stock_val, 2),
            "monthly_depreciation_risk_inr": monthly_erosion,
            "market_price_erosion_inr": market_drop,
        })

    incentives = []
    for inc in db.query(SupplierIncentive).filter(SupplierIncentive.claimed == False).all():  # noqa: E712
        mat = db.get(Material, inc.material_id) if inc.material_id else None
        est_gain = round((mat.unit_cost * inc.min_qty * (inc.reward_pct / 100.0)), 2) if mat else 0.0
        holding_risk = round((mat.unit_cost * inc.min_qty * (mat.monthly_depreciation_rate or 0.03)), 2) if mat else 0.0
        incentives.append({
            "id": inc.id,
            "supplier_id": inc.supplier_id,
            "incentive_type": inc.incentive_type,
            "reward_pct": inc.reward_pct,
            "estimated_gain_inr": est_gain,
            "holding_depreciation_cost_inr": holding_risk,
            "net_benefit_inr": round(est_gain - holding_risk, 2),
        })

    return {
        "total_gst_itc_locked_inr": round(total_gst_itc_locked, 2),
        "depreciation_risks": depreciation_risks,
        "unclaimed_incentives": incentives,
    }


def record_and_calibrate_outcome(
    db: Session,
    entity_type: str,
    entity_id: str,
    metric_name: str,
    predicted_value: float,
    actual_value: float,
    exception_id: str | None = None,
) -> dict:
    """Logs predicted vs. actual outcome and calibrates Customer/Supplier probability via EMA."""
    variance = round(actual_value - predicted_value, 4)
    row = OutcomeTracking(
        exception_id=exception_id,
        entity_type=entity_type,
        entity_id=entity_id,
        metric_name=metric_name,
        predicted_value=predicted_value,
        actual_value=actual_value,
        variance=variance,
    )
    db.add(row)

    calibrated_to = None
    if entity_type == "Customer" and predicted_value > 0:
        cus = db.get(Customer, entity_id)
        if cus:
            observed_ratio = max(0.0, min(1.0, actual_value / predicted_value))
            cus.on_time_payment_prob = round(0.7 * (cus.on_time_payment_prob or 0.8) + 0.3 * observed_ratio, 3)
            calibrated_to = cus.on_time_payment_prob
    elif entity_type == "Supplier" and predicted_value > 0:
        sup = db.get(Supplier, entity_id)
        if sup:
            observed_score = max(0.0, min(100.0, (predicted_value / max(1.0, actual_value)) * 100.0))
            sup.reliability_score = round(0.7 * sup.reliability_score + 0.3 * observed_score, 2)
            calibrated_to = sup.reliability_score

    db.commit()
    return {
        "outcome_id": row.id,
        "variance": variance,
        "calibrated_value": calibrated_to,
    }
