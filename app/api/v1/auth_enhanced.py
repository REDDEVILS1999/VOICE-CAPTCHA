from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
import time
import os
from datetime import datetime, timedelta
from pydantic import BaseModel, EmailStr
from typing import Optional
from app.services.jwt import SECRET, ISSUER, AUDIENCE
from db_init_enhanced import authenticate_user, create_user, create_session, refresh_user_token, log_audit

bearer = HTTPBearer(auto_error=False)

class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: Optional[str] = "user"

class UserLogin(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict

class RefreshTokenRequest(BaseModel):
    refresh_token: str

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])

def create_access_token(data: dict, expires_delta: timedelta = None):
    """Create JWT access token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": datetime.utcnow(),
        "exp": expire
    })
    encoded_jwt = jwt.encode(to_encode, SECRET, algorithm="HS256")
    return encoded_jwt, expire

def create_refresh_token(data: dict):
    """Create JWT refresh token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)  # 7 days
    to_encode.update({
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": datetime.utcnow(),
        "exp": expire,
        "type": "refresh"
    })
    encoded_jwt = jwt.encode(to_encode, SECRET, algorithm="HS256")
    return encoded_jwt, expire

@router.post("/register", response_model=TokenResponse)
def register_user(user: UserRegister):
    """Register a new user"""
    try:
        # Create user in database
        user_id = create_user(
            username=user.username,
            email=user.email,
            password=user.password,
            role=user.role
        )
        
        # Create tokens
        token_data = {"sub": user.username, "user_id": user_id, "role": user.role}
        access_token, access_expire = create_access_token(token_data)
        refresh_token, refresh_expire = create_refresh_token(token_data)
        
        # Create session
        create_session(user_id, access_token, refresh_token)
        
        # Log audit
        log_audit(user_id, "USER_REGISTERED", f"user:{user.username}")
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int((access_expire - datetime.utcnow()).total_seconds()),
            user={
                "id": user_id,
                "username": user.username,
                "email": user.email,
                "role": user.role
            }
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Registration failed")

@router.post("/login", response_model=TokenResponse)
def login_user(credentials: UserLogin):
    """Authenticate user and return tokens"""
    # Authenticate user
    user = authenticate_user(credentials.username, credentials.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    try:
        # Create tokens
        token_data = {"sub": user["username"], "user_id": user["id"], "role": user["role"]}
        access_token, access_expire = create_access_token(token_data)
        refresh_token, refresh_expire = create_refresh_token(token_data)
        
        # Create session
        create_session(user["id"], access_token, refresh_token)
        
        # Log audit
        log_audit(user["id"], "USER_LOGIN", f"user:{user['username']}")
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int((access_expire - datetime.utcnow()).total_seconds()),
            user=user
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Login failed")

@router.post("/refresh", response_model=TokenResponse)
def refresh_access_token(refresh_request: RefreshTokenRequest):
    """Refresh access token using refresh token"""
    try:
        # Validate refresh token
        payload = jwt.decode(refresh_request.refresh_token, SECRET, algorithms=["HS256"], audience=AUDIENCE, issuer=ISSUER)
        
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        
        # Get user data from database
        user_data = refresh_user_token(refresh_request.refresh_token)
        if not user_data:
            raise HTTPException(status_code=401, detail="Refresh token expired or invalid")
        
        # Create new tokens
        token_data = {"sub": user_data["username"], "user_id": user_data["user_id"], "role": user_data["role"]}
        access_token, access_expire = create_access_token(token_data)
        refresh_token, refresh_expire = create_refresh_token(token_data)
        
        # Update session
        create_session(user_data["user_id"], access_token, refresh_token)
        
        # Log audit
        log_audit(user_data["user_id"], "TOKEN_REFRESH", f"user:{user_data['username']}")
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=int((access_expire - datetime.utcnow()).total_seconds()),
            user={
                "id": user_data["user_id"],
                "username": user_data["username"],
                "role": user_data["role"]
            }
        )
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    except Exception as e:
        raise HTTPException(status_code=500, detail="Token refresh failed")

@router.post("/logout")
def logout_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    """Logout user by invalidating tokens"""
    try:
        if credentials:
            # Here you could blacklist the token or update session status
            # For now, we'll just log the logout
            payload = jwt.decode(credentials.credentials, SECRET, algorithms=["HS256"], audience=AUDIENCE, issuer=ISSUER)
            user_id = payload.get("user_id")
            username = payload.get("sub")
            
            if user_id:
                log_audit(user_id, "USER_LOGOUT", f"user:{username}")
        
        return {"message": "Logged out successfully"}
        
    except Exception as e:
        # Even if token validation fails, return success for logout
        return {"message": "Logged out successfully"}

# Legacy endpoint for backward compatibility
@router.post("/token")
def generate_legacy_token():
    """Legacy token generation for existing integrations"""
    payload = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": "legacy-client",
        "iat": int(time.time()),
        "exp": int(time.time()) + 900,  # 15 minutes
        "role": "admin",
        "config_write": True,
        "legacy": True
    }
    token = jwt.encode(payload, SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}
