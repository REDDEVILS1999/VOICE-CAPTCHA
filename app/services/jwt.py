import os
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

bearer = HTTPBearer(auto_error=False)

SECRET = os.getenv("JWT_SECRET", "mysecret")
ISSUER = "voice-captcha"
AUDIENCE = "voice-captcha-clients"

def verify_jwt(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

    token = credentials.credentials
    try:
        payload = jwt.decode(
            token,
            SECRET,
            algorithms=["HS256"],
            audience=AUDIENCE,
            issuer=ISSUER,
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def require_admin(payload: dict = Depends(verify_jwt)):
    role = payload.get("role")
    can_write = payload.get("config_write", False)

    if role != "admin" and not can_write:
        raise HTTPException(status_code=401, detail="Unauthorized")

    return payload

