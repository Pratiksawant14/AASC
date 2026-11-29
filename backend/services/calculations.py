"""Deterministic calculation layer for impact analysis and recovery scenarios.

Per project governance rules: the LLM never performs this arithmetic. Every number here is
either (a) read directly from the database, or (b) derived via an explicitly named, documented
business-rule constant below. Any value that cannot be grounded in either (a) or (b) is returned
as None and the caller must surface it as "unknown" / "unavailable" rather than guess.

Business-rule constants (not LLM-invented, but still assumptions — surfaced in every
calculation_reference so a planner can see and challenge them):
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, UTC

from sqlalchemy.orm import Session

from db.models import Exception_, Inventory, PurchaseOrder, Supplier, Material

# --- Business-rule constants (documented assumptions, not fabricated facts) ---
INTER_WAREHOUSE_TRANSFER_DAYS = 2
EXPEDITE_RECOVERY_FRACTION = 0.5  # assumes expediting recovers half of the reported delay


@dataclass
class ImpactCalculation:
    required_quantity: int
    primary_warehouse_id: str | None
    primary_warehouse_name: str | None
    available_at_primary: int | None
    total_network_stock: int
    shortage_units: int
    assumptions: list[str] = field(default_factory=list)


@dataclass
class RecoveryOptionCalc:
    option_name: str
    strategy_type: str
    required_quantity: int | None
    source_location: str | None
    destination_location: str | None
    alternative_supplier_id: str | None
    estimated_delivery_date: datetime | None
    estimated_cost: float | None
    service_impact: str
    feasibility: str
    assumptions: list[str]
    risks: list[str]
    calculation_reference: dict


def compute_impact(db: Session, exc: Exception_) -> ImpactCalculation:
    po = db.get(PurchaseOrder, exc.purchase_order_id) if exc.purchase_order_id else None
    if not po:
        return ImpactCalculation(
            required_quantity=0, primary_warehouse_id=None, primary_warehouse_name=None,
            available_at_primary=None, total_network_stock=0, shortage_units=0,
            assumptions=["No purchase order linked to this exception — impact cannot be quantified."],
        )

    inventory_rows = db.query(Inventory).filter(Inventory.material_id == po.material_id).all()
    total_network_stock = sum(i.current_stock for i in inventory_rows)

    assumptions = []
    if inventory_rows:
        # Demand location is not explicitly modeled on the purchase order, so we infer it as the
        # warehouse closest to its reorder point for this material — the most exposed location.
        primary = min(inventory_rows, key=lambda i: i.current_stock - i.reorder_point)
        assumptions.append(
            "Demand/destination warehouse is not recorded on the purchase order; inferred as the "
            "warehouse with the least surplus above its reorder point for this material."
        )
        available_at_primary = primary.current_stock
        primary_warehouse_id = primary.warehouse_id
        primary_warehouse_name = primary.warehouse.name
    else:
        available_at_primary = None
        primary_warehouse_id = None
        primary_warehouse_name = None
        assumptions.append("No inventory records found for this material in any warehouse.")

    required_quantity = po.quantity
    shortage_units = max(0, required_quantity - (available_at_primary or 0))

    return ImpactCalculation(
        required_quantity=required_quantity,
        primary_warehouse_id=primary_warehouse_id,
        primary_warehouse_name=primary_warehouse_name,
        available_at_primary=available_at_primary,
        total_network_stock=total_network_stock,
        shortage_units=shortage_units,
        assumptions=assumptions,
    )


def generate_recovery_options(db: Session, exc: Exception_, impact: ImpactCalculation) -> list[RecoveryOptionCalc]:
    options: list[RecoveryOptionCalc] = []
    po = db.get(PurchaseOrder, exc.purchase_order_id) if exc.purchase_order_id else None
    if not po:
        return options

    # --- Strategy 1: Reallocate from another warehouse (only if real surplus exists elsewhere) ---
    if impact.shortage_units > 0:
        other_rows = [
            i for i in db.query(Inventory).filter(Inventory.material_id == po.material_id).all()
            if i.warehouse_id != impact.primary_warehouse_id
        ]
        surplus_rows = [(i, i.current_stock - i.reorder_point) for i in other_rows]
        surplus_rows = [(i, s) for i, s in surplus_rows if s > 0]
        if surplus_rows:
            source, surplus = max(surplus_rows, key=lambda pair: pair[1])
            transfer_qty = min(impact.shortage_units, surplus)
            remaining_shortage = impact.shortage_units - transfer_qty
            options.append(RecoveryOptionCalc(
                option_name=f"Reallocate {transfer_qty} units from {source.warehouse.name}",
                strategy_type="Reallocate Available Inventory",
                required_quantity=transfer_qty,
                source_location=source.warehouse.name,
                destination_location=impact.primary_warehouse_name,
                alternative_supplier_id=None,
                estimated_delivery_date=datetime.now(UTC) + timedelta(days=INTER_WAREHOUSE_TRANSFER_DAYS),
                estimated_cost=None,
                service_impact=(
                    f"Covers {transfer_qty} of {impact.shortage_units} shortfall units; "
                    f"{remaining_shortage} units remain unfulfilled." if remaining_shortage > 0
                    else f"Fully covers the {impact.shortage_units}-unit shortfall."
                ),
                feasibility="High" if remaining_shortage == 0 else "Medium",
                assumptions=[
                    f"Inter-warehouse transfer lead time assumed to be {INTER_WAREHOUSE_TRANSFER_DAYS} days "
                    "(business-rule constant; not a real carrier quote).",
                    "Transportation cost for the transfer is not available in the current data model — "
                    "reported as unknown rather than estimated.",
                ],
                risks=[f"Depletes {source.warehouse.name}'s buffer for this material by {transfer_qty} units."],
                calculation_reference={
                    "source_warehouse_stock_before": source.current_stock,
                    "source_reorder_point": source.reorder_point,
                    "surplus_available": surplus,
                    "shortage_units": impact.shortage_units,
                    "transfer_qty": transfer_qty,
                    "remaining_shortage": remaining_shortage,
                },
            ))

    # --- Strategy 2: Alternative approved supplier (only if one has supplied this material before) ---
    alt_pos = (
        db.query(PurchaseOrder)
        .filter(PurchaseOrder.material_id == po.material_id, PurchaseOrder.supplier_id != po.supplier_id)
        .all()
    )
    if alt_pos:
        candidates = {}
        for alt_po in alt_pos:
            candidates.setdefault(alt_po.supplier_id, alt_po)  # first (most recent by seed order) PO as reference
        alt_supplier_id = max(
            candidates,
            key=lambda sid: db.get(Supplier, sid).reliability_score if db.get(Supplier, sid) else 0,
        )
        alt_po_ref = candidates[alt_supplier_id]
        alt_supplier = db.get(Supplier, alt_supplier_id)

        unit_cost_current = po.total_amount / po.quantity if po.quantity else None
        unit_cost_alt = alt_po_ref.total_amount / alt_po_ref.quantity if alt_po_ref.quantity else None
        estimated_cost = (unit_cost_alt * impact.required_quantity) if unit_cost_alt else None
        cost_delta = (
            estimated_cost - (unit_cost_current * impact.required_quantity)
            if estimated_cost is not None and unit_cost_current is not None else None
        )

        options.append(RecoveryOptionCalc(
            option_name=f"Switch to {alt_supplier.name}",
            strategy_type="Alternative Approved Supplier",
            required_quantity=impact.required_quantity,
            source_location=None,
            destination_location=impact.primary_warehouse_name,
            alternative_supplier_id=alt_supplier_id,
            estimated_delivery_date=datetime.now(UTC) + timedelta(days=alt_supplier.lead_time_days),
            estimated_cost=estimated_cost,
            service_impact=f"Full {impact.required_quantity}-unit order rerouted to an alternate supplier.",
            feasibility="High" if alt_supplier.status == "Active" else "Medium",
            assumptions=[
                f"Unit cost for {alt_supplier.name} inferred from their most recent purchase order for this "
                "material in the database, not a live quote.",
            ] if unit_cost_alt else [
                f"{alt_supplier.name} has supplied this material before, but no usable price data was found; "
                "cost is reported as unknown rather than estimated.",
            ],
            risks=[f"Lead time ({alt_supplier.lead_time_days} days) may differ from a live quote."],
            calculation_reference={
                "alt_supplier_reliability_score": alt_supplier.reliability_score,
                "alt_supplier_lead_time_days": alt_supplier.lead_time_days,
                "unit_cost_current_supplier": unit_cost_current,
                "unit_cost_alt_supplier": unit_cost_alt,
                "cost_delta": cost_delta,
            },
        ))

    # --- Strategy 3: Expedite current supplier shipment (deterministic business rule, documented) ---
    if exc.delay_days and exc.delay_days > 0:
        recovered_days = round(exc.delay_days * EXPEDITE_RECOVERY_FRACTION)
        net_delay_after = exc.delay_days - recovered_days
        options.append(RecoveryOptionCalc(
            option_name=f"Expedite shipment from {exc.supplier.name if exc.supplier else exc.supplier_id}",
            strategy_type="Expedite Supplier Shipment",
            required_quantity=impact.required_quantity,
            source_location=None,
            destination_location=impact.primary_warehouse_name,
            alternative_supplier_id=None,
            estimated_delivery_date=datetime.now(UTC) + timedelta(days=net_delay_after),
            estimated_cost=None,
            service_impact=f"Reduces the reported {exc.delay_days}-day delay to an estimated {net_delay_after} days.",
            feasibility="Medium",
            assumptions=[
                f"Business rule: expediting is assumed to recover {int(EXPEDITE_RECOVERY_FRACTION * 100)}% of the "
                "reported delay — not a verified carrier commitment.",
                "Expedite freight premium cost is not available in the current data model — reported as unknown.",
            ],
            risks=["Actual carrier/air-freight capacity on this route is not verified."],
            calculation_reference={
                "original_delay_days": exc.delay_days,
                "expedite_recovery_fraction": EXPEDITE_RECOVERY_FRACTION,
                "recovered_days": recovered_days,
                "net_delay_after_days": net_delay_after,
            },
        ))

    # --- Strategy 4: Partial fulfillment from on-hand stock (always computable if any stock exists) ---
    if impact.available_at_primary:
        fulfilled = min(impact.required_quantity, impact.available_at_primary)
        remaining = impact.required_quantity - fulfilled
        options.append(RecoveryOptionCalc(
            option_name=f"Partial fulfillment ({fulfilled} of {impact.required_quantity} units now)",
            strategy_type="Partial Fulfillment",
            required_quantity=fulfilled,
            source_location=impact.primary_warehouse_name,
            destination_location=impact.primary_warehouse_name,
            alternative_supplier_id=None,
            estimated_delivery_date=datetime.now(UTC),
            estimated_cost=None,
            service_impact=f"Ships {fulfilled} units immediately; {remaining} units remain backordered.",
            feasibility="High" if remaining == 0 else "Medium",
            assumptions=["Uses only currently on-hand stock at the primary warehouse; no transfer or purchase."],
            risks=[f"{remaining} units remain unfulfilled until the delayed PO or another option closes the gap."]
            if remaining > 0 else [],
            calculation_reference={
                "available_at_primary": impact.available_at_primary,
                "required_quantity": impact.required_quantity,
                "fulfilled": fulfilled,
                "remaining_shortage": remaining,
            },
        ))

    return options
