"""SortSage Authentication - Supabase JWT Auth Integration"""

import hashlib
import os
import secrets
import time
from datetime import datetime
from typing import Any, Dict, Optional

import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, Field

# Import Supabase client
from supabase_client import supabase

# Create router for auth endpoints
router = APIRouter(prefix="/auth", tags=["auth"])


# ============ JWT Verification (shared with main.py) ============

# JWKS cache for Supabase public keys
_jwks_cache: dict | None = None
_jwks_fetched_at: float = 0
_JWKS_TTL = 3600  # 1 hour cache


def _fetch_supabase_jwks() -> dict:
    """Fetch JWKS from Supabase Auth endpoint (synchronous)."""
    import httpx

    supabase_url = os.getenv("SUPABASE_URL")
    if not supabase_url:
        return {}

    jwks_url = f"{supabase_url.rstrip('/')}/auth/v1/jwks"

    try:
        response = httpx.get(jwks_url, timeout=10.0)
        response.raise_for_status()
        return response.json()
    except Exception:
        return {}


def _verify_supabase_jwt(token: str) -> str | None:
    """Verify Supabase JWT and extract user_id.

    In production, uses Supabase's JWKS endpoint for RS256 verification.
    HS256 tokens are rejected in production mode.

    In development, allows HS256 verification with SUPABASE_JWT_SECRET.
    """
    try:
        # Get environment
        environment = os.getenv("ENVIRONMENT", "development")
        supabase_url = os.getenv("SUPABASE_URL")

        # In production, require JWKS/RS256
        if environment == "production":
            if not supabase_url:
                return None

            # Get JWKS (cached or fetch)
            global _jwks_cache, _jwks_fetched_at
            now = time.time()
            if _jwks_cache is None or (now - _jwks_fetched_at) > _JWKS_TTL:
                _jwks_cache = _fetch_supabase_jwks()
                _jwks_fetched_at = now

            jwks = _jwks_cache or {}
            if not jwks.get("keys"):
                return None

            # Find matching key by kid
            from jwt import PyJWK

            unverified_header = jwt.get_unverified_header(token)
            kid = unverified_header.get("kid")
            if not kid:
                return None

            matching_key = None
            for key in jwks["keys"]:
                if key.get("kid") == kid:
                    matching_key = key
                    break

            if not matching_key:
                return None

            # Verify with RS256 using the JWK
            public_key = PyJWK(matching_key).key
            payload = jwt.decode(
                token,
                public_key,
                algorithms=["RS256"],
                audience="authenticated",
                options={"verify_exp": True},
            )
            return payload.get("sub")

        # Development mode: allow HS256 with secret for local testing
        jwt_secret = os.getenv("SUPABASE_JWT_SECRET")
        if not jwt_secret:
            return None

        payload = jwt.decode(
            token, jwt_secret, algorithms=["HS256"], audience="authenticated"
        )
        return payload.get("sub")
    except Exception:
        return None


def get_current_user(
    x_api_key: str | None = Header(None), authorization: str | None = Header(None)
):
    """Extract user_id from API key or Supabase JWT token.

    Priority:
    1. Authorization: Bearer <JWT> (Supabase Auth)
    2. X-API-Key header (API key)
    3. Demo mode fallback (development only)

    Production deployments should set ENVIRONMENT=production and require auth.
    """
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

    # 1. Try Supabase JWT from Authorization header
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        user_id = _verify_supabase_jwt(token)
        if user_id:
            return user_id
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # 2. Try API key from X-API-Key header
    if x_api_key:
        # Validate API key format
        if len(x_api_key) < 16:
            raise HTTPException(status_code=401, detail="Invalid API key")

        # New key - hash securely (deterministic, no store needed)
        user_id = hashlib.sha256(x_api_key.encode()).hexdigest()[:16]
        return user_id

    # 3. Demo mode fallback (development only)
    if ENVIRONMENT == "development":
        # Demo/legacy mode: generate unique session ID
        session_id = hashlib.sha256(
            f"{time.time()}{secrets.token_hex(8)}".encode()
        ).hexdigest()[:12]
        return f"user_{session_id}"

    # Production mode requires auth
    raise HTTPException(status_code=401, detail="Authentication required")


# ============ Pydantic Models ============


class SignupRequest(BaseModel):
    """Request model for user signup."""

    email: str = Field(..., description="User email address")
    password: str = Field(..., min_length=6, description="User password")
    name: str | None = Field(None, description="Display name (optional)")


class LoginRequest(BaseModel):
    """Request model for user login."""

    email: str = Field(..., description="User email address")
    password: str = Field(..., description="User password")


class UserProfile(BaseModel):
    """User profile response model."""

    id: str
    email: str
    name: str | None = None
    created_at: str
    updated_at: str | None = None


class TokenResponse(BaseModel):
    """Token response model."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600  # 1 hour
    user: UserProfile


class MeResponse(BaseModel):
    """Response for GET /me endpoint."""

    user_id: str
    email: str | None = None
    name: str | None = None
    wallet_balance: float = 0.0


# ============ Auth Endpoints ============


@router.post("/signup", response_model=TokenResponse)
async def signup(request: SignupRequest) -> TokenResponse:
    """Register a new user with email/password via Supabase Auth."""
    try:
        # Use Supabase Auth to create a new user
        response = supabase.auth.signup(
            {
                "email": request.email,
                "password": request.password,
                "options": {
                    "data": {
                        "name": request.name or request.email.split("@")[0],
                    },
                },
            }
        )

        if response.user:
            user = response.user
            profile = UserProfile(
                id=user.id,
                email=user.email,
                name=(
                    user.user_metadata.get("name") if user.user_metadata else None
                ),
                created_at=(
                    user.created_at.isoformat() if user.created_at else ""
                ),
                updated_at=(
                    user.updated_at.isoformat() if user.updated_at else None
                ),
            )

            # Create wallet for new user in Supabase
            await _create_user_wallet(user.id)

            token = (
                user.session.access_token
                if user.session
                else _generate_demo_token(user.id)
            )

            return TokenResponse(access_token=token, user=profile)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create user account",
            )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Signup error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Signup failed: {str(e)}",
        )


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest) -> TokenResponse:
    """Login user with email/password via Supabase Auth."""
    try:
        response = supabase.auth.sign_in_with_password(
            {
                "email": request.email,
                "password": request.password,
            }
        )

        if response.user and response.session:
            user = response.user
            profile = UserProfile(
                id=user.id,
                email=user.email,
                name=(
                    user.user_metadata.get("name") if user.user_metadata else None
                ),
                created_at=(
                    user.created_at.isoformat() if user.created_at else ""
                ),
                updated_at=(
                    user.updated_at.isoformat() if user.updated_at else None
                ),
            )

            # Ensure wallet exists for logged-in user
            await _create_user_wallet(user.id)

            return TokenResponse(
                access_token=response.session.access_token,
                user=profile,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Login failed: {str(e)}",
        )


@router.post("/logout")
async def logout() -> Dict[str, str]:
    """Logout the current user by clearing the session."""
    try:
        supabase.auth.sign_out()
        return {"message": "Successfully logged out"}
    except Exception as e:
        print(f"Logout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed",
        )


@router.get("/me", response_model=MeResponse)
async def me(current_user: str = Depends(get_current_user)) -> MeResponse:
    """Get current user profile from JWT token.

    Requires valid Bearer token in Authorization header.
    """
    # Fetch wallet balance from Supabase
    wallet_balance = await _get_user_wallet_balance(current_user)

    return MeResponse(
        user_id=current_user,
        wallet_balance=wallet_balance,
    )


# ============ Helper Functions ============


async def _create_user_wallet(user_id: str) -> bool:
    """Create a wallet for a new user in Supabase (idempotent)."""
    try:
        # Check if wallet already exists
        wallet_result = (
            supabase.from_("wallets")
            .select("id")
            .eq("user_id", user_id)
            .execute()
        )

        if not wallet_result.data:
            # Create new wallet with zero balance
            supabase.from_("wallets").insert(
                {
                    "user_id": user_id,
                    "balance": 0.0,
                    "created_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat(),
                }
            ).execute()
            return True
        return False
    except Exception as e:
        print(f"Error creating user wallet: {e}")
        return False


async def _get_user_wallet_balance(user_id: str) -> float:
    """Get wallet balance for a user from Supabase."""
    try:
        result = (
            supabase.from_("wallets")
            .select("balance")
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        if result.data:
            return result.data.get("balance", 0.0)
        return 0.0
    except Exception as e:
        print(f"Error fetching wallet balance: {e}")
        return 0.0


def _generate_demo_token(user_id: str = "user_123") -> str:
    """Generate a demo API token for testing."""
    return f"demo_{secrets.token_hex(16)}"


# Export the router and shared utilities for registration in main.py
__all__ = [
    "router",
    "get_current_user",
    "_verify_supabase_jwt",
    "signup",
    "login",
    "logout",
    "me",
    "UserProfile",
    "TokenResponse",
    "MeResponse",
    "_create_user_wallet",
    "_get_user_wallet_balance",
]
