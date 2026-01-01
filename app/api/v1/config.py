from fastapi import APIRouter, Depends, HTTPException
from app.schemas.config import ConfigResponse
from app.services.jwt import bearer, verify_jwt
from config_store import get_config
import sqlite3

router = APIRouter(prefix="/api/v1", tags=["config"])

# Dependency wrapper for JWT verification
def jwt_dependency(credentials = Depends(bearer)):
    return verify_jwt(credentials)

@router.get("/config", response_model=ConfigResponse)
def get_config_endpoint(_claims = Depends(jwt_dependency)):
    try:
        print("DEBUG: Attempting to get config...")
        cfg = get_config()
        print("DEBUG: Config result:", cfg)
    except Exception as e:
        # Log the error for debugging
        print("Database error:", str(e))
        print("Error type:", type(e))
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Database read error")

    if cfg is None:
        print("DEBUG: Config is None")
        raise HTTPException(status_code=404, detail="Config not found")

    print("DEBUG: Returning config:", cfg)
    # FastAPI will validate dict against ConfigResponse
    return cfg
