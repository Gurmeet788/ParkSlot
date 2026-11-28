"""Authentication routes for registration and login."""

from datetime import datetime, timedelta, timezone
import os
from typing import Literal

import bcrypt
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, status
import jwt
from pydantic import BaseModel, Field

from services.db import get_supabase

load_dotenv()

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    """Input payload for user registration."""

    name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)
    role: Literal["owner", "driver"]


class LoginRequest(BaseModel):
    """Input payload for user login."""

    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)


def _get_jwt_secret() -> str:
    """Load JWT_SECRET from environment variables."""
    secret = os.getenv("JWT_SECRET", "").strip()
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="JWT_SECRET is not configured",
        )
    return secret


def _public_user(user: dict) -> dict:
    """Return user fields without password_hash."""
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    """Register a new owner or driver account."""
    sb = get_supabase()
    email = payload.email.strip().lower()

    existing = sb.table("users").select("id").eq("email", email).limit(1).execute()
    if existing.data:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    password_hash = bcrypt.hashpw(
        payload.password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    created = (
        sb.table("users")
        .insert(
            {
                "name": payload.name.strip(),
                "email": email,
                "password_hash": password_hash,
                "role": payload.role,
            }
        )
        .execute()
    )
    if not created.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user",
        )

    return {"user": _public_user(created.data[0])}


@router.post("/login")
def login(payload: LoginRequest):
    """Authenticate a user and return a 24-hour JWT."""
    sb = get_supabase()
    email = payload.email.strip().lower()

    result = (
        sb.table("users")
        .select("id, name, email, password_hash, role")
        .eq("email", email)
        .limit(1)
        .execute()
    )
    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user = result.data[0]
    if not bcrypt.checkpw(
        payload.password.encode("utf-8"),
        user["password_hash"].encode("utf-8"),
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": str(user["id"]),
            "user_id": user["id"],
            "role": user["role"],
            "iat": now,
            "exp": now + timedelta(hours=24),
        },
        _get_jwt_secret(),
        algorithm="HS256",
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _public_user(user),
    }


@router.post("/logout")
def logout():
    """Log out the current user."""
    return {"message": "Logged out"}
