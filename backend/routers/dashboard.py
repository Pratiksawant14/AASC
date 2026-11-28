from fastapi import APIRouter
from data.seed import METRICS, ACTIVITY

router = APIRouter()

@router.get("/metrics")
async def get_dashboard_metrics():
    return METRICS

@router.get("/activity")
async def get_dashboard_activity():
    return ACTIVITY
