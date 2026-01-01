from fastapi import APIRouter
import jwt, time
import os

SECRET = os.getenv("JWT_SECRET", "mysecret")  # use env var in real deployment

router = APIRouter(prefix="/api/v1", tags=["auth"])

@router.post("/token")
def generate_token():
    payload = {
        "iss": "voice-captcha",
        "aud": "voice-captcha-clients",
        "sub": "client-123",
        "iat": int(time.time()),
        "exp": int(time.time()) + 900,  # 15 minutes
        "role": "admin",
        "config_write": True
    }
    token = jwt.encode(payload, SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}

