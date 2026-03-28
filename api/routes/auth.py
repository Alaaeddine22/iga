"""
JWT Authentication
===================
Simple single-user auth using JWT tokens.

Setup:
  In .env set:
    AUTH_USERNAME=admin
    AUTH_PASSWORD=your_secret_password
    JWT_SECRET=a_random_secret_string
    AUTH_ENABLED=true   ← set false to disable completely

Usage:
  POST /api/auth/login  → returns {"access_token": "..."}
  Include in requests:  Authorization: Bearer <token>
"""

import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from jose import jwt, JWTError
from passlib.context import CryptContext
from loguru import logger
from dotenv import load_dotenv

load_dotenv()

# ── Config ────────────────────────────────────────────────────────
AUTH_ENABLED  = os.getenv("AUTH_ENABLED", "false").lower() == "true"
AUTH_USERNAME = os.getenv("AUTH_USERNAME", "admin")
AUTH_PASSWORD = os.getenv("AUTH_PASSWORD", "agentpassword")
JWT_SECRET    = os.getenv("JWT_SECRET", "supersecret_change_in_production_32chars+")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_H  = int(os.getenv("JWT_EXPIRY_HOURS", "24"))

router  = APIRouter()
bearer  = HTTPBearer(auto_error=False)
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Schemas ───────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    expires_in:   int


# ── Utilities ─────────────────────────────────────────────────────
def create_token(username: str) -> str:
    expire  = datetime.utcnow() + timedelta(hours=JWT_EXPIRY_H)
    payload = {"sub": username, "exp": expire, "iat": datetime.utcnow()}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_token(token: str) -> Optional[str]:
    try:
        payload  = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        username = payload.get("sub")
        return username
    except JWTError:
        return None


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> Optional[str]:
    """Dependency — returns username if auth is enabled and token is valid."""
    if not AUTH_ENABLED:
        return "user"   # Auth disabled — allow all

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username = verify_token(credentials.credentials)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return username


# ── Endpoints ─────────────────────────────────────────────────────
@router.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest):
    """
    Login with username + password, receive JWT token.
    Default credentials: admin / agentpassword (change in .env!)
    """
    if body.username != AUTH_USERNAME or body.password != AUTH_PASSWORD:
        logger.warning(f"[AUTH] Failed login attempt for: {body.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    token = create_token(body.username)
    logger.info(f"[AUTH] User '{body.username}' logged in")

    return TokenResponse(
        access_token=token,
        expires_in=JWT_EXPIRY_H * 3600,
    )


@router.get("/auth/me")
def get_me(user: str = Depends(get_current_user)):
    """Return current user info."""
    return {"username": user, "auth_enabled": AUTH_ENABLED}


@router.get("/auth/status")
def auth_status():
    """Check whether authentication is enabled."""
    return {"auth_enabled": AUTH_ENABLED, "message": "Auth is " + ("ON" if AUTH_ENABLED else "OFF (set AUTH_ENABLED=true in .env)")}
