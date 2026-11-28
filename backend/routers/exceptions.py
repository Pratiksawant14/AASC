from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from data.seed import EXCEPTIONS, PURCHASE_ORDERS, SUPPLIERS, AUDIT_LOGS, INVENTORY
import uuid

router = APIRouter()

def log_audit_event(exception_id, event_type, title, description, actor="System", previous_status=None, new_status=None, meta=None):
    event = {
        "id": f"EVT-{len(AUDIT_LOGS) + 1000 + 1}",
        "exception_id": exception_id,
        "event_type": event_type,
        "title": title,
        "description": description,
        "actor": actor,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "previous_status": previous_status,
        "new_status": new_status,
        "metadata": meta or {}
    }
    AUDIT_LOGS.append(event)
    return event

class ExceptionCreate(BaseModel):
    title: str
    supplier_id: str
    purchase_order_id: str
    delay_days: int
    severity: str
    priority: str
    reason: str
    description: Optional[str] = None

@router.get("/")
async def list_exceptions():
    return EXCEPTIONS

@router.get("/{exception_id}")
async def get_exception(exception_id: str):
    for exc in EXCEPTIONS:
        if exc["id"] == exception_id:
            return exc
    raise HTTPException(status_code=404, detail="Exception not found")

@router.post("/supplier-delay")
async def create_supplier_delay(data: ExceptionCreate):
    supplier = next((s for s in SUPPLIERS if s["id"] == data.supplier_id), None)
    
    new_exc = {
        "id": f"EXC-{len(EXCEPTIONS) + 1:03d}",
        "title": data.title,
        "type": "Supplier Delay",
        "supplier_id": data.supplier_id,
        "supplier_name": supplier["name"] if supplier else "Unknown",
        "purchase_order_id": data.purchase_order_id,
        "status": "Open",
        "severity": data.severity,
        "priority": data.priority,
        "delay_days": data.delay_days,
        "reason": data.reason,
        "description": data.description,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "updated_at": datetime.utcnow().isoformat() + "Z"
    }
    EXCEPTIONS.append(new_exc)
    
    log_audit_event(
        exception_id=new_exc["id"],
        event_type="exception_created",
        title="Exception Registered",
        description=new_exc["reason"],
        actor="Planner (UI)",
        new_status="Open"
    )
    
    return new_exc

@router.get("/{exception_id}/context")
async def get_exception_context(exception_id: str):
    exception = next((e for e in EXCEPTIONS if e["id"] == exception_id), None)
    if not exception:
        raise HTTPException(status_code=404, detail="Exception not found")
        
    po = next((p for p in PURCHASE_ORDERS if p["id"] == exception.get("purchase_order_id")), None)
    supplier = next((s for s in SUPPLIERS if s["id"] == exception.get("supplier_id")), None)
    
    inventory = []
    if po and "product_id" in po:
        inventory = [inv for inv in INVENTORY if inv["product_id"] == po["product_id"]]
        
    return {
        "exception_id": exception_id,
        "purchase_order": po,
        "supplier": supplier,
        "affected_inventory": inventory
    }

@router.post("/{exception_id}/analyze-impact")
async def analyze_impact(exception_id: str):
    exception = next((e for e in EXCEPTIONS if e["id"] == exception_id), None)
    if not exception:
        raise HTTPException(status_code=404, detail="Exception not found")
        
    # Simulate an AI generated structured response
    import time
    time.sleep(2) # Simulate LLM latency
    
    log_audit_event(
        exception_id=exception_id,
        event_type="impact_analyzed",
        title="Impact Analysis Generated",
        description="AI engine synthesized the supply chain graph and analyzed the impact.",
        actor="AI Orchestrator",
        previous_status=exception["status"],
        new_status=exception["status"]
    )
    
    return {
        "executive_summary": f"The delay of {exception.get('delay_days')} days from {exception.get('supplier_name')} creates a high risk of stockout for related assemblies. Immediate action is required to avoid manufacturing downtime.",
        "impacted_entities": [
            {"entity": "Purchase Order", "id": exception.get('purchase_order_id'), "status": "Delayed"},
            {"entity": "Manufacturing Line", "id": "Line A-1", "status": "At Risk"}
        ],
        "inventory_implications": "Current buffer stock will be depleted in 5 days, leaving a 9-day gap before the revised delivery date.",
        "risk_assessment": "High",
        "key_assumptions": [
            "No alternative suppliers can deliver within 5 days",
            "Current consumption rate remains stable"
        ],
        "planner_attention_points": [
            "Review alternative sourcing options immediately",
            "Consider reallocating inventory from Austin Hub",
            "Notify key customers of potential delay"
        ]
    }

class ApprovalCreate(BaseModel):
    option_id: str
    decision_summary: Optional[str] = None

@router.post("/{exception_id}/recovery-options")
async def generate_recovery_options(exception_id: str):
    exception = next((e for e in EXCEPTIONS if e["id"] == exception_id), None)
    if not exception:
        raise HTTPException(status_code=404, detail="Exception not found")
        
    import time
    time.sleep(2)
    
    log_audit_event(
        exception_id=exception_id,
        event_type="recovery_generated",
        title="Recovery Options Generated",
        description="AI engine evaluated operational constraints and generated recovery strategies.",
        actor="AI Orchestrator",
        previous_status=exception["status"],
        new_status=exception["status"]
    )
    
    return {
        "options": [
            {
                "id": "OPT-1",
                "title": "Expedite Air Freight",
                "strategy": "Expedite Supplier Shipment",
                "description": "Convert standard sea freight to air freight to recover 10 days of the delay.",
                "required_actions": ["Approve air freight premium", "Update 3PL booking"],
                "expected_benefit": "Recovers 10 days of delay",
                "estimated_cost": "$12,500 premium",
                "estimated_recovery_time": "4 days",
                "inventory_impact": "Prevents stockout, maintains 2-day buffer",
                "risks": "Air capacity constraints on this route",
                "feasibility": "High",
                "assumptions": ["Supplier has goods ready to pack"]
            },
            {
                "id": "OPT-2",
                "title": "Reallocate from Austin Hub",
                "strategy": "Reallocate Available Inventory",
                "description": "Transfer buffer stock from Austin Hub to cover the immediate shortage.",
                "required_actions": ["Trigger inter-warehouse transfer", "Arrange domestic priority freight"],
                "expected_benefit": "Immediate coverage of production needs",
                "estimated_cost": "$2,100 transport",
                "estimated_recovery_time": "2 days",
                "inventory_impact": "Depletes Austin buffer stock to critical levels",
                "risks": "Leaves North American fulfillment vulnerable",
                "feasibility": "Medium",
                "assumptions": ["Austin hub has physical stock available immediately"]
            }
        ]
    }

@router.post("/{exception_id}/approve-recovery")
async def approve_recovery(exception_id: str, data: ApprovalCreate):
    exception = next((e for e in EXCEPTIONS if e["id"] == exception_id), None)
    if not exception:
        raise HTTPException(status_code=404, detail="Exception not found")
        
    previous_status = exception["status"]
    exception["status"] = "Action Executed"
    exception["approved_option"] = data.option_id
    exception["approval_timestamp"] = datetime.utcnow().isoformat() + "Z"
    exception["decision_summary"] = data.decision_summary or "Option approved by planner."
    exception["updated_at"] = datetime.utcnow().isoformat() + "Z"
    
    log_audit_event(
        exception_id=exception_id,
        event_type="recovery_approved",
        title="Recovery Strategy Approved",
        description=exception["decision_summary"],
        actor="Planner",
        previous_status=previous_status,
        new_status="Action Executed",
        meta={"option_id": data.option_id}
    )
    
    return {"status": "success", "exception": exception}

@router.get("/{exception_id}/audit-history")
async def get_audit_history(exception_id: str):
    events = [e for e in AUDIT_LOGS if e["exception_id"] == exception_id]
    # Sort chronologically by timestamp
    events.sort(key=lambda x: x["timestamp"], reverse=True)
    return events


