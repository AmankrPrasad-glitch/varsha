from fastapi import APIRouter
from app.api.v1 import activity, aois, health, settlements

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health.router)
api_v1_router.include_router(aois.router)
api_v1_router.include_router(settlements.router)
api_v1_router.include_router(activity.router)
