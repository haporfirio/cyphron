import json
import logging

import httpx
import jwt as pyjwt
from jwt.algorithms import ECAlgorithm
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.client_user import ClientUser
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.repositories.session_repo import SessionRepo
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)

# Cached JWKS public keys for ES256 verification
_jwks_keys: list = []


def _get_jwks_keys() -> list:
    """Fetch Supabase JWKS public keys for ES256 JWT verification."""
    global _jwks_keys
    jwks_url = f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json"
    resp = httpx.get(jwks_url, timeout=10)
    resp.raise_for_status()
    jwk_set = resp.json()
    keys = []
    for key_dict in jwk_set.get("keys", []):
        public_key = ECAlgorithm(ECAlgorithm.SHA256).from_jwk(json.dumps(key_dict))
        keys.append(public_key)
    _jwks_keys = keys
    return keys


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> User:
    """Auth guard dependency. Extracts session_token cookie, validates it,
    and returns the authenticated User. Raises 401 if invalid."""
    token = request.cookies.get("session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    user_repo = UserRepository(session)
    session_repo = SessionRepo(session)
    auth_service = AuthService(user_repo, session_repo)

    user = await auth_service.validate_session(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return user


async def get_current_client_user(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> ClientUser:
    """Validate Supabase Auth JWT from Authorization header.
    Returns ClientUser with client_id for tenant scoping.
    Per D-03: separate dependency from operator auth."""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = auth_header.split(" ", 1)[1]

    # Try HS256 first (legacy Supabase projects), then ES256 with JWKS
    payload = None
    try:
        payload = pyjwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
            leeway=30,
        )
    except pyjwt.PyJWTError:
        # Try ES256 with JWKS (newer Supabase projects)
        keys = _jwks_keys or _get_jwks_keys()
        for key in keys:
            try:
                payload = pyjwt.decode(
                    token,
                    key,
                    algorithms=["ES256"],
                    audience="authenticated",
                    leeway=30,
                )
                break
            except pyjwt.PyJWTError:
                continue

    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid token")

    supabase_uid = payload.get("sub")
    if not supabase_uid:
        raise HTTPException(status_code=401, detail="Invalid token claims")

    # Check email is verified (T-09-04 mitigation)
    # Supabase puts this in different fields depending on version
    email_confirmed = (
        payload.get("email_confirmed_at")
        or (payload.get("user_metadata") or {}).get("email_verified")
    )
    if not email_confirmed:
        raise HTTPException(status_code=403, detail="Email not verified")

    # Lookup ClientUser by Supabase UUID (eagerly load client for .client.name)
    from sqlalchemy.orm import selectinload
    result = await session.execute(
        select(ClientUser)
        .where(ClientUser.supabase_uid == supabase_uid)
        .options(selectinload(ClientUser.client))
    )
    client_user = result.scalar_one_or_none()
    if not client_user or not client_user.is_active:
        raise HTTPException(status_code=401, detail="User not found")

    # Attach tenant context to request state for downstream use
    request.state.tenant_id = client_user.client_id
    return client_user


async def get_db_tenant(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> AsyncSession:
    """Set tenant context in PostgreSQL session for RLS defense-in-depth.
    Must be used AFTER get_current_client_user has set request.state.tenant_id.
    Per Pitfall 2: uses true (transaction-local) to prevent leaking across pooled connections."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if tenant_id is None:
        raise HTTPException(status_code=500, detail="Tenant context not set")

    # set_config third param = true = local to current transaction
    await session.execute(
        text("SELECT set_config('app.current_tenant', :tid, true)"),
        {"tid": str(tenant_id)},
    )
    return session
