"""Admin invitation endpoints (Phase 11).

Operator-only endpoints for creating invitations and checking domain reachability.
All endpoints require admin authentication with AAL2 (Phase 18 Plan 18-07: Supabase MFA).
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import require_admin_aal2
from app.limiter import limiter
from app.repositories.client_repo import ClientRepository
from app.schemas.invitation import (
    CreateInvitationRequest,
    CreateInvitationResponse,
    DomainCheckRequest,
    DomainCheckResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin/invitations", tags=["admin-invitations"])


@router.post("/", response_model=CreateInvitationResponse, status_code=201)
@limiter.limit("10/minute")
async def create_invitation_endpoint(
    request: Request,
    data: CreateInvitationRequest,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Create an invitation for a client email (T-11-07: operator auth required)."""
    from app.services.invitation_service import create_invitation
    from app.config import settings

    # Validate client exists
    repo = ClientRepository(session)
    client = await repo.find_by_id(data.client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente nao encontrado")

    try:
        invitation, token, email_sent = await create_invitation(
            email=data.email,
            client_id=data.client_id,
            db=session,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return CreateInvitationResponse(
        message="Convite criado com sucesso",
        email=data.email,
        expires_at=invitation.expires_at,
        email_sent=email_sent,
    )


@router.post("/domain-check", response_model=DomainCheckResponse)
@limiter.limit("30/minute")
async def check_domain_reachability(
    request: Request,
    data: DomainCheckRequest,
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Check if a domain is reachable (DNS + HTTP) with SSRF protection."""
    from app.services.domain_validation_service import validate_domain_reachability

    reachable, error = await validate_domain_reachability(data.domain)
    return DomainCheckResponse(reachable=reachable, error=error)
