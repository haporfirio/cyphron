"""Client authentication endpoints (Phase 9 + Phase 11).

Handles signup proxy (backend creates DB records + Supabase Auth user atomically),
authenticated user info, and invite-only account activation.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.schemas.client_auth import ClientSignupRequest, ClientSignupResponse, ClientMeResponse
from app.schemas.invitation import (
    ActivateAccountRequest,
    ActivateAccountResponse,
    ValidateTokenResponse,
)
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
        role=client_user.role,
        company_name=client_user.client.name,
    )


# --- Phase 11: Invite-only activation ---


@router.get("/validate-token", response_model=ValidateTokenResponse)
@limiter.limit("20/15minutes")
async def validate_invitation_token(
    request: Request,
    token: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_db),
):
    """Validate invitation token without consuming it (public, no auth).

    Returns token validity, email, and company name for the activation form.
    T-11-03: server-side expiry check on BOTH validate-token AND activate.
    """
    from app.services.invitation_service import validate_token

    valid, email, company_name, error_state = await validate_token(token, db)
    return ValidateTokenResponse(
        valid=valid,
        email=email,
        company_name=company_name,
        error_state=error_state,
    )


@router.post("/activate", response_model=ActivateAccountResponse)
@limiter.limit("5/15minutes")
async def activate_account_endpoint(
    request: Request,
    data: ActivateAccountRequest,
    db: AsyncSession = Depends(get_db),
):
    """Activate account with invitation token (public, no auth).

    Sets Supabase password and activates ClientUser.
    T-11-01: 256-bit token + rate limit 5/15min prevents brute force.
    T-11-03: server-side expiry check.
    """
    from app.services.invitation_service import activate_account

    try:
        email = await activate_account(
            token=data.token,
            password=data.password,
            name=data.name,
            db=db,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return ActivateAccountResponse(
        message="Conta ativada com sucesso",
        email=email,
    )
