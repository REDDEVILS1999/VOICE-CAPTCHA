from fastapi import APIRouter
from .auth import router as auth_router
from .auth_enhanced import router as auth_enhanced_router
from .config import router as config_router
from .config_write import router as config_write_router

# Main API router that combines all endpoints
router = APIRouter(prefix="/api/v1")

# Include all sub-routers
router.include_router(auth_router)
router.include_router(auth_enhanced_router)
router.include_router(config_router)
router.include_router(config_write_router)
