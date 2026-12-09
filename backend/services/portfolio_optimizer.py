"""Working-Capital-Constrained Joint Action Portfolio Optimizer (Gaps 01, 05, 08, 10).

Uses Mixed-Integer Linear Programming (scipy.optimize.milp) to jointly select
the globally feasible combination of cross-departmental actions (collections,
dead-stock clearance, inter-warehouse transfers, procurement, supplier payables)
under limited operating cash and conservative (P10) inflow uncertainty.
"""
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from sqlalchemy.orm import Session

from db.models import (
    Inventory, Material, Customer, SalesInvoice, Supplier, DeliveryOrder,
)
from services.cash_forecast import build_cash_forecast, SEGMENT_COLLECTION_PROB
from services.simulator import simulate_action_plan


def _gather_candidate_actions(db: Session, conservative: bool = False) -> list[dict]:
    actions: list[dict] = []

    # 1. Receivable Collection Levers (Cash-Generating)
    for inv in db.query(SalesInvoice).filter(SalesInvoice.status != "Paid").all():
        bal = round(max(0.0, inv.total_amount - inv.paid_amount), 2)
        if bal <= 0:
            continue
        cus = db.get(Customer, inv.customer_id)
        prob = SEGMENT_COLLECTION_PROB.get(cus.segment if cus else "Regular", 0.75)
        if conservative:
            prob = max(0.15, prob - 0.30)
        expected_cash = round(bal * prob, 2)
        actions.append({
            "id": f"ACT-COL-{inv.id}",
            "department": "Receivables",
            "title": f"Accelerate collection on {inv.invoice_number} ({cus.name if cus else inv.customer_id})",
            "cash_impact": expected_cash,  # positive = cash inflow
            "business_value": round(expected_cash * 0.12 + 25000.0, 2),
            "probability": round(prob, 2),
            "tool_step": None,
        })

    # 2. Dead-Stock Liquidation Levers (Cash-Generating + Stops Depreciation)
    for mat in db.query(Material).filter(Material.is_dead_stock == True).all():  # noqa: E712
        qty = sum(i.current_stock for i in db.query(Inventory).filter(Inventory.material_id == mat.id).all())
        if qty > 0:
            est_recovery = round(qty * mat.unit_cost * 0.50, 2)  # conservative 50% sell-through in 14d
            actions.append({
                "id": f"ACT-LIQ-{mat.id}",
                "department": "Pricing & Working Capital",
                "title": f"15% promotional clearance on dead stock {mat.name} ({qty} units)",
                "cash_impact": est_recovery,
                "business_value": round(qty * (mat.wholesale_price * 0.85 - mat.unit_cost) * 0.50 + 40000.0, 2),
                "probability": 0.70,
                "tool_step": {"tool": "apply_promotional_discount", "params": {"material_id": mat.id, "discount_pct": 15}},
            })

    # 3. Zero-Cash Inter-Warehouse Transfers
    inv_rows = db.query(Inventory).all()
    by_mat: dict[str, list[Inventory]] = {}
    for row in inv_rows:
        by_mat.setdefault(row.material_id, []).append(row)

    for mat_id, rows in by_mat.items():
        short = [r for r in rows if r.available_stock < r.reorder_point]
        surplus = [r for r in rows if (r.available_stock - r.reorder_point) > 5]
        if short and surplus:
            dst, src = short[0], surplus[0]
            qty = min(dst.reorder_point - dst.available_stock, src.available_stock - src.reorder_point)
            if qty > 0:
                mat = db.get(Material, mat_id)
                margin = (mat.wholesale_price - mat.unit_cost) if mat else 5000.0
                actions.append({
                    "id": f"ACT-TRF-{mat_id}",
                    "department": "Warehouses",
                    "title": f"Transfer {qty}x {mat.name if mat else mat_id} ({src.warehouse.name} → {dst.warehouse.name})",
                    "cash_impact": 0.0,
                    "business_value": round(qty * margin + 35000.0, 2),
                    "probability": 0.95,
                    "tool_step": {
                        "tool": "transfer_stock",
                        "params": {
                            "material_id": mat_id, "from_warehouse_id": src.warehouse_id,
                            "to_warehouse_id": dst.warehouse_id, "quantity": qty,
                        },
                    },
                })

    # 4. Replenishment Purchase Orders (Cash-Consuming)
    for inv in inv_rows:
        if inv.available_stock < inv.reorder_point and inv.material:
            # Check if warehouse transfer already covers it; still offer PO as alternative/supplement
            need = max(5, inv.reorder_point - inv.available_stock)
            cost = round(need * inv.material.unit_cost, 2)
            margin = max(1000.0, inv.material.wholesale_price - inv.material.unit_cost)
            sup = db.query(Supplier).filter(Supplier.status == "Active").first()
            if sup:
                actions.append({
                    "id": f"ACT-PO-{inv.id}",
                    "department": "Procurement",
                    "title": f"Procure {need}x {inv.material.name} from {sup.name}",
                    "cash_impact": -cost,  # negative = cash outflow
                    "business_value": round(need * margin + 15000.0, 2),
                    "probability": round(sup.reliability_score / 100.0, 2),
                    "tool_step": {
                        "tool": "create_purchase_order",
                        "params": {"supplier_id": sup.id, "material_id": inv.material_id, "quantity": need},
                    },
                })

    # 5. Supplier Payable Settlements (Cash-Consuming)
    for sup in db.query(Supplier).filter(Supplier.outstanding_payable > 0).all():
        pay_amt = round(min(sup.outstanding_payable, 500000.0), 2)
        actions.append({
            "id": f"ACT-AP-{sup.id}",
            "department": "Payables",
            "title": f"Settle ₹{pay_amt:,.0f} payable to {sup.name}",
            "cash_impact": -pay_amt,
            "business_value": round(pay_amt * 0.08 + 20000.0, 2),
            "probability": 0.98,
            "tool_step": None,
        })

    # 6. Stalled Logistics Dispatch (Zero-Cash)
    for d in db.query(DeliveryOrder).filter(DeliveryOrder.status == "Packed").all():
        actions.append({
            "id": f"ACT-LOG-{d.id}",
            "department": "Logistics",
            "title": f"Dispatch packed delivery {d.id} ({d.sales_order_id})",
            "cash_impact": 0.0,
            "business_value": 30000.0,
            "probability": 0.95,
            "tool_step": {"tool": "update_delivery_status", "params": {"delivery_id": d.id, "new_status": "Dispatched"}},
        })

    return actions


def optimize_working_capital_portfolio(db: Session, conservative: bool = False) -> dict:
    """Solves the global cash-constrained 0-1 MILP and compares against uncoordinated baselines."""
    forecast = build_cash_forecast(db)
    investable_cash = forecast["investable_cash"]
    candidates = _gather_candidate_actions(db, conservative=conservative)

    if not candidates:
        return {
            "investable_cash": investable_cash,
            "selected_actions": [],
            "rejected_actions": [],
            "net_cash_impact": 0.0,
            "projected_ending_cash": forecast["confirmed_cash"],
            "total_business_value": 0.0,
            "unconstrained_cash_breach": 0.0,
            "counterfactuals": {},
            "savepoint_verification": {"feasible": True, "state_diff": []},
        }

    n = len(candidates)
    # Maximize business_value -> minimize -business_value
    c = np.array([-a["business_value"] for a in candidates], dtype=float)
    # Constraint: sum(x_i * (-cash_impact_i)) <= investable_cash
    outflows = np.array([-a["cash_impact"] for a in candidates], dtype=float)
    constraints = LinearConstraint(outflows.reshape(1, -1), lb=-np.inf, ub=investable_cash)
    integrality = np.ones(n)
    bounds = Bounds(lb=0, ub=1)

    res = milp(c=c, integrality=integrality, bounds=bounds, constraints=constraints)
    chosen_mask = [bool(round(v)) for v in res.x] if res.success else [False] * n

    selected = [candidates[i] for i in range(n) if chosen_mask[i]]
    rejected = [candidates[i] for i in range(n) if not chosen_mask[i]]

    net_cash = round(sum(a["cash_impact"] for a in selected), 2)
    total_val = round(sum(a["business_value"] for a in selected), 2)

    # Baseline comparison: Independent Departmental (picks all value-positive actions ignoring cash)
    unconstrained_outflow = sum(max(0.0, -a["cash_impact"]) for a in candidates)
    unconstrained_breach = round(max(0.0, unconstrained_outflow - investable_cash), 2)

    # Verify executable tool steps inside PostgreSQL SAVEPOINT
    tool_steps = [a["tool_step"] for a in selected if a.get("tool_step")]
    sim = simulate_action_plan(db, tool_steps, "PORTFOLIO-SIM")

    return {
        "scenario_mode": "Conservative (P10)" if conservative else "Base (P50)",
        "confirmed_cash": forecast["confirmed_cash"],
        "min_operating_reserve": forecast["min_operating_reserve"],
        "investable_cash": investable_cash,
        "selected_actions": selected,
        "rejected_actions": rejected,
        "net_cash_impact": net_cash,
        "projected_ending_cash": round(forecast["confirmed_cash"] + net_cash, 2),
        "total_business_value": total_val,
        "unconstrained_cash_breach": unconstrained_breach,
        "counterfactuals": {
            "do_nothing": {"net_cash_impact": 0.0, "total_business_value": 0.0, "cash_breach": 0.0},
            "independent_departmental": {
                "total_outflow_demanded": round(unconstrained_outflow, 2),
                "cash_breach": unconstrained_breach,
            },
            "joint_milp_portfolio": {
                "net_cash_impact": net_cash,
                "total_business_value": total_val,
                "cash_breach": 0.0,
            },
        },
        "savepoint_verification": sim,
    }
