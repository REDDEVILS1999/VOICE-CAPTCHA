from fastapi import APIRouter, Depends, HTTPException
from app.schemas.config_write import ConfigWriteRequest
from app.services.jwt import require_admin
from app.services.config_writer import save_config


router = APIRouter(prefix="/api/v1", tags=["config-write"])

@router.post("/config")
def create_or_update_config(body: ConfigWriteRequest, user=Depends(require_admin)):
    # TOD: call your SQLite writer here
    save_config(body.model_dump())
    return {"status": "ok", "message": "Configuration saved"}

