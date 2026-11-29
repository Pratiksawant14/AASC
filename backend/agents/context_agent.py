import json

from sqlalchemy.orm import Session

from db.models import Exception_, Supplier, PurchaseOrder, Inventory
from llm.base import LLMCallRecord
from llm.factory import get_llm_provider
from schemas.agent_io import ImpactNarrative
from services.calculations import ImpactCalculation
from agents.prompts import context_agent_prompt


def build_context(db: Session, exc: Exception_) -> dict:
    """Deterministic retrieval and relationship traversal — no LLM involved. Per spec, the Context
    Agent must not invent relationships; every entity here is read directly from the database."""
    supplier = db.get(Supplier, exc.supplier_id) if exc.supplier_id else None
    po = db.get(PurchaseOrder, exc.purchase_order_id) if exc.purchase_order_id else None
    inventory_rows = db.query(Inventory).filter(Inventory.material_id == po.material_id).all() if po else []

    return {
        "supplier": {
            "id": supplier.id, "name": supplier.name, "region": supplier.region,
            "status": supplier.status, "lead_time_days": supplier.lead_time_days,
            "reliability_score": supplier.reliability_score,
        } if supplier else None,
        "purchase_order": {
            "id": po.id, "material_id": po.material_id, "quantity": po.quantity,
            "status": po.status, "total_amount": po.total_amount,
        } if po else None,
        "material": {
            "id": po.material.id, "sku": po.material.sku, "name": po.material.name,
        } if po else None,
        "inventory": [
            {
                "warehouse": i.warehouse.name, "current_stock": i.current_stock,
                "reorder_point": i.reorder_point, "status": i.status,
            }
            for i in inventory_rows
        ],
    }


def run(context: dict, impact: ImpactCalculation) -> tuple[ImpactNarrative, LLMCallRecord]:
    """LLM explanation layer over the deterministic context + impact numbers. Must not invent
    entities or numbers beyond what is passed in."""
    payload = {
        "context": context,
        "computed_impact": {
            "required_quantity": impact.required_quantity,
            "available_at_primary_warehouse": impact.available_at_primary,
            "primary_warehouse": impact.primary_warehouse_name,
            "total_network_stock": impact.total_network_stock,
            "shortage_units": impact.shortage_units,
            "assumptions": impact.assumptions,
        },
    }
    user_prompt = (
        "Summarize the following supply-chain context and pre-computed impact numbers for a "
        "planner. Use only the data given.\n\n" + json.dumps(payload, default=str)
    )
    provider = get_llm_provider()
    result, record = provider.generate_structured(
        system_prompt=context_agent_prompt.SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ImpactNarrative,
        prompt_version=context_agent_prompt.VERSION,
    )
    return result, record
