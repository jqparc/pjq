from fastapi import APIRouter

from app.features.auth.router import router as auth_router
from app.features.health.router import router as health_router


api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router, prefix="/auth")
