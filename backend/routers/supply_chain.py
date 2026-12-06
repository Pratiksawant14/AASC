from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from db.session import get_db
from db.models import Supplier, Inventory, User
from deps import get_current_user

router = APIRouter()


@router.get("/suppliers")
async def get_suppliers(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    suppliers = db.query(Supplier).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "region": s.region,
            "contact_email": s.contact_email,
            "payment_terms_days": s.payment_terms_days,
            "outstanding_payable": s.outstanding_payable,
            "status": s.status,
            "lead_time_days": s.lead_time_days,
            "reliability_score": s.reliability_score,
        }
        for s in suppliers
    ]


@router.get("/inventory")
async def get_inventory(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    items = db.query(Inventory).all()
    return [
        {
            "id": i.id,
            "product_id": i.material_id,
            "name": i.material.name,
            "category": i.material.category,
            "brand": i.material.brand,
            "unit_cost": i.material.unit_cost,
            "wholesale_price": i.material.wholesale_price,
            "warehouse": i.warehouse.name,
            "warehouse_id": i.warehouse_id,
            "rack_bin": i.rack_bin,
            "batch_number": i.batch_number,
            "current_stock": i.current_stock,
            "reserved_stock": i.reserved_stock or 0,
            "available_stock": i.available_stock,
            "incoming_stock": i.incoming_stock or 0,
            "reorder_point": i.reorder_point,
            "status": i.status,
        }
        for i in items
    ]
