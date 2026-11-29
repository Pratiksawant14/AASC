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
            "warehouse": i.warehouse.name,
            "current_stock": i.current_stock,
            "reorder_point": i.reorder_point,
            "status": i.status,
        }
        for i in items
    ]
