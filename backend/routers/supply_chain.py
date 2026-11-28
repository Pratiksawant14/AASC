from fastapi import APIRouter
from data.seed import SUPPLIERS, INVENTORY

router = APIRouter()

@router.get("/suppliers")
async def get_suppliers():
    return SUPPLIERS

@router.get("/inventory")
async def get_inventory():
    return INVENTORY
