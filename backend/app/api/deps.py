import jwt as pyjwt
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
    try:
        payload = pyjwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except pyjwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    supabase_uid = payload.get("sub")
    if not supabase_uid:
        raise HTTPException(status_code=401, detail="Invalid token claims")

    # Check email is verified (T-09-04 mitigation)
    email_confirmed = payload.get("email_confirmed_at")
    if not email_confirmed:
        raise HTTPException(status_code=403, detail="Email not verified")

    # Lookup ClientUser by Supabase UUID
    result = await session.execute(
        select(ClientUser).where(ClientUser.supabase_uid == supabase_uid)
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
