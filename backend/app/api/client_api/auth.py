"""Client authentication endpoints (Phase 9).

Handles signup proxy (backend creates DB records + Supabase Auth user atomically)
and authenticated user info endpoint.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.schemas.client_auth import ClientSignupRequest, ClientSignupResponse, ClientMeResponse
from app.limiter import limiter
from app.services.supabase_service import create_client_signup

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["client-auth"])


@router.post("/signup", response_model=ClientSignupResponse, status_code=201)
@limiter.limit("5/15minutes")
async def client_signup(
    request: Request,
    data: ClientSignupRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create client account: DB records + Supabase Auth user atomically (D-02)."""
    try:
        client, client_user = await create_client_signup(
            email=data.email,
            password=data.password,
            name=data.name,
            company_name=data.company_name,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return ClientSignupResponse(
        message="Account created. Please check your email to verify your account.",
        client_id=client.id,
        email=data.email,
    )


@router.get("/me", response_model=ClientMeResponse)
async def client_me(
    client_user: ClientUser = Depends(get_current_client_user),
):
    """Return authenticated client user info."""
    return ClientMeResponse(
        id=client_user.id,
        email=client_user.email,
        name=client_user.name,
        client_id=client_user.client_id,
        role=client_user.role.value,
        company_name=client_user.client.name,
    )
