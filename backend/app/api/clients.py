"""Client management API.

Phase 1: CRUD for clients with domains and endpoints.
Phase 3: API key management, Cloudflare token validation, expected countries.
Phase 14: D-13 activate endpoint tolerates per-scan dispatch failures so
operator UI is never blocked by a transient Celery broker issue.
"""
import asyncio
import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.limiter import limiter
from app.services.encryption_service import encrypt_value, hash_value
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import require_admin_aal2
from app.repositories.client_repo import ClientRepository
from app.services.client_service import ClientService
from app.schemas.client import (
    ClientCreate,
    ClientUpdate,
    ClientResponse,
    ClientListResponse,
    EndpointValidateRequest,
    EndpointValidateResponse,
    ActivateResponse,
    ActivateWarning,
)
from app.schemas.auth import MessageResponse
from app.utils.audit import record_audit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/clients", tags=["clients"])


# --- Phase 3 request/response models ---

class CloudflareValidateRequest(BaseModel):
    token: str = Field(min_length=1, max_length=1024)

class CloudflareValidateResponse(BaseModel):
    valid: bool
    saved: bool = False
    zone_id: str | None = None
    zone_name: str | None = None

class ApiKeyResponse(BaseModel):
    api_key: str

class ExpectedCountriesRequest(BaseModel):
    countries: list[str] = Field(max_length=50)


# --- Phase 1: CRUD ---


@router.post("/", response_model=ClientResponse, status_code=201)
@limiter.limit("60/minute")
async def create_client(
    request: Request,
    data: ClientCreate,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Create a new client with domains and endpoints.

    Phase 18-12 D-FU3: scan dispatch removed from create — the wizard
    immediately calls POST /{client_id}/activate which is the documented
    D-04 dispatch point. Calling .delay() six times here too caused the
    request to hang for minutes when Upstash Redis was slow (Celery's
    default broker_connection retry is many minutes), and double-firing
    every scan on every new client was wasteful regardless.
    """
    service = ClientService(ClientRepository(session))
    client = await service.create_client(data)
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="create", resource_type="client", resource_id=client.id, ip_address=request.client.host if request.client else "unknown", details={"name": data.name})

    return client


def _dispatch_initial_scans(client_id: int) -> tuple[list[str], list[ActivateWarning]]:
    """Fire-and-forget initial monitor scans for a newly created client.

    D-13 (Phase 14): never raise on per-scan dispatch failure. If the Celery
    broker is unreachable or a monitor task fails to enqueue, log the error
    and append a generic warning so the operator UI can surface the partial
    result without leaking internal exception strings (T-14-03-B).

    Returns:
        (scans_dispatched, warnings) where scans_dispatched lists scan names
        that enqueued successfully and warnings lists ActivateWarning entries
        for any scan whose .delay() raised.
    """
    from app.monitors.uptime import check_client_endpoints
    from app.monitors.ssl_monitor import check_client_certificates
    from app.monitors.domain_monitor import check_client_domains
    from app.monitors.blacklist import check_client_ips
    from app.monitors.cve_scanner import scan_single_client
    from app.monitors.score_calculator import calculate_all_scores, calculate_score_for_client
    from app.monitors.ai_summary import generate_initial_daily_summary_for_client

    dispatched: list[str] = []
    warnings: list[ActivateWarning] = []

    # 900s (15 min) gives the six scans above time to finish before the
    # initial AI summary is generated, so it has real data to summarize
    # (or falls back to a baseline text when nothing was detected).
    #
    # Score recalculations at +5min and +15min produce extra data points so
    # the dashboard's trend chart has enough history to render a line on
    # day 1 instead of "dados insuficientes" (the 06:30 UTC daily beat
    # otherwise emits only one point per day).
    scan_plan: list[tuple[str, callable]] = [
        ("uptime", lambda: check_client_endpoints.delay(client_id)),
        ("ssl", lambda: check_client_certificates.delay(client_id)),
        ("domain", lambda: check_client_domains.delay(client_id)),
        ("blacklist", lambda: check_client_ips.delay(client_id)),
        ("cve", lambda: scan_single_client.delay(client_id)),
        ("score", lambda: calculate_all_scores.apply_async(countdown=30)),
        ("score_5min", lambda: calculate_score_for_client.apply_async(args=[client_id], countdown=300)),
        ("score_15min", lambda: calculate_score_for_client.apply_async(args=[client_id], countdown=900)),
        ("initial_summary", lambda: generate_initial_daily_summary_for_client.apply_async(args=[client_id], countdown=900)),
    ]

    for scan_name, dispatch in scan_plan:
        try:
            dispatch()
            dispatched.append(scan_name)
        except Exception as exc:
            # T-14-03-B: log full exception server-side, surface only generic
            # "dispatch failed" string to operator.
            logger.error(
                "Failed to dispatch %s scan for client %s: %s",
                scan_name,
                client_id,
                exc,
                exc_info=True,
            )
            warnings.append(ActivateWarning(scan=scan_name, reason="dispatch failed"))

    return dispatched, warnings


@router.get("/", response_model=list[ClientListResponse])
async def list_clients(
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """List all clients with domain/endpoint counts."""
    service = ClientService(ClientRepository(session))
    clients = await service.list_clients()
    return [
        ClientListResponse(
            id=c.id,
            name=c.name,
            email=c.email,
            email_notifications_enabled=c.email_notifications_enabled,
            setup_status=c.setup_status,
            domain_count=len(c.domains),
            endpoint_count=len(c.endpoints),
            created_at=c.created_at,
        )
        for c in clients
    ]


@router.get("/{client_id}/", response_model=ClientResponse)
async def get_client(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Get client detail with domains and endpoints."""
    service = ClientService(ClientRepository(session))
    return await service.get_client(client_id)


@router.put("/{client_id}/", response_model=ClientResponse)
@limiter.limit("60/minute")
async def update_client(
    request: Request,
    client_id: int,
    data: ClientUpdate,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Update an existing client."""
    service = ClientService(ClientRepository(session))
    result = await service.update_client(client_id, data)
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="update", resource_type="client", resource_id=client_id, ip_address=request.client.host if request.client else "unknown")
    return result


@router.delete("/{client_id}/", response_model=MessageResponse)
@limiter.limit("60/minute")
async def delete_client(
    request: Request,
    client_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Delete a client and all associated data."""
    service = ClientService(ClientRepository(session))
    await service.delete_client(client_id)
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="delete", resource_type="client", resource_id=client_id, ip_address=request.client.host if request.client else "unknown")
    return MessageResponse(message="Client deleted")


# --- Phase 8: Onboarding Wizard ---


def _is_url_safe(url: str) -> tuple[bool, str]:
    """Resolve hostname and reject private/reserved/loopback/link-local/metadata IPs."""
    import ipaddress
    import socket
    from urllib.parse import urlparse

    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return False, "URL invalida"

        addr_infos = socket.getaddrinfo(hostname, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
        if not addr_infos:
            return False, "DNS nao resolveu"

        for info in addr_infos:
            ip = ipaddress.ip_address(info[4][0])
            if (
                ip.is_private
                or ip.is_reserved
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_unspecified
            ):
                return False, "URL aponta para endereco de rede interno ou reservado"

        return True, ""
    except (socket.gaierror, ValueError) as e:
        return False, f"Nao foi possivel resolver o hostname: {str(e)[:100]}"


@router.post("/validate-endpoint/", response_model=EndpointValidateResponse)
@limiter.limit("30/minute")
async def validate_endpoint(
    request: Request,
    data: EndpointValidateRequest,
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Validate that an endpoint URL is reachable. Used by onboarding wizard (D-03)."""
    safe, reason = await asyncio.to_thread(_is_url_safe, data.url)
    if not safe:
        return EndpointValidateResponse(reachable=False, error=reason)

    import httpx
    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            follow_redirects=False,
            headers={"User-Agent": "CyphronMonitor/1.0"},
        ) as client:
            resp = await client.get(data.url)
            return EndpointValidateResponse(reachable=True, status_code=resp.status_code)
    except httpx.TimeoutException:
        return EndpointValidateResponse(reachable=False, error="Timeout: servidor nao respondeu em 10 segundos")
    except httpx.ConnectError:
        return EndpointValidateResponse(reachable=False, error="Conexao recusada ou DNS invalido")
    except Exception as e:
        return EndpointValidateResponse(reachable=False, error=str(e)[:200])


@router.post("/{client_id}/activate/", response_model=ActivateResponse)
@limiter.limit("60/minute")
async def activate_client(
    request: Request,
    client_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Activate a client after wizard completion (D-04 / D-11 / D-13).

    Changes setup_status pending -> active and dispatches all initial scans
    in a fire-and-forget fashion. Per Phase 14 D-13, individual scan dispatch
    failures never block activation: the client is always flipped to active,
    and any failed dispatches are surfaced to the operator via the
    `warnings` field (generic "dispatch failed" string only; raw exception
    strings are logged server-side per T-14-03-B).
    """
    repo = ClientRepository(session)
    client = await repo.find_by_id(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    if client.setup_status != "pending":
        raise HTTPException(status_code=409, detail=f"Client is already {client.setup_status}")
    client.setup_status = "active"
    await session.commit()
    await record_audit(
        session=session, user_id=admin_payload.get("sub"), action="activate",
        resource_type="client", resource_id=client_id,
        ip_address=request.client.host if request.client else "unknown",
    )
    # Phase 18-12 D-FU2: thread-pool wrap to keep async loop unblocked.
    dispatched, warnings = await asyncio.to_thread(_dispatch_initial_scans, client_id)
    return ActivateResponse(
        setup_status="active",
        scans_dispatched=dispatched,
        warnings=warnings,
    )


# --- Phase 3: API Key Management ---


@router.post("/{client_id}/api-key/", response_model=ApiKeyResponse)
@limiter.limit("60/minute")
async def generate_api_key(
    request: Request,
    client_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Generate a new API key for a client. Fails if client already has one."""
    repo = ClientRepository(session)
    client = await repo.find_by_id(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    if client.api_key_hash:
        raise HTTPException(status_code=409, detail="Client already has an API key. Use regenerate endpoint.")

    api_key = secrets.token_hex(32)
    client.api_key_hash = hash_value(api_key)
    client.api_key_encrypted = encrypt_value(api_key)
    await session.commit()
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="generate", resource_type="api_key", resource_id=client_id, ip_address=request.client.host if request.client else "unknown")
    return ApiKeyResponse(api_key=api_key)


@router.post("/{client_id}/api-key/regenerate/", response_model=ApiKeyResponse)
@limiter.limit("60/minute")
async def regenerate_api_key(
    request: Request,
    client_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Regenerate the API key for a client (replaces existing)."""
    repo = ClientRepository(session)
    client = await repo.find_by_id(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")

    api_key = secrets.token_hex(32)
    client.api_key_hash = hash_value(api_key)
    client.api_key_encrypted = encrypt_value(api_key)
    await session.commit()
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="generate", resource_type="api_key", resource_id=client_id, ip_address=request.client.host if request.client else "unknown", details={"regenerated": True})
    return ApiKeyResponse(api_key=api_key)


# --- Phase 3: Cloudflare Token ---


@router.post("/{client_id}/cloudflare/validate/", response_model=CloudflareValidateResponse)
@limiter.limit("60/minute")
async def validate_cloudflare_token(
    request: Request,
    client_id: int,
    data: CloudflareValidateRequest,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Validate a Cloudflare API token AND persist it on success.

    The previous split ("validate only" followed by an implicit save elsewhere)
    left the UI reporting "Token validado" without anything being written to
    the client row — the modal closed, the token vanished on page refresh.
    This single endpoint now: (1) strips whitespace, (2) verifies via
    /user/tokens/verify, (3) lists zones the token can see to pick a zone_id
    (monitor requires it), (4) encrypts and stores both on the Client.
    """
    from app.services.cloudflare_service import validate_token, fetch_zones
    from app.services.encryption_service import encrypt_value

    cleaned = (data.token or "").strip()
    if not cleaned:
        return CloudflareValidateResponse(valid=False)

    valid = await asyncio.to_thread(validate_token, cleaned)
    if not valid:
        return CloudflareValidateResponse(valid=False)

    # Find a zone id to bind this client to. For scoped tokens (Zone
    # Resources → Include → Specific zone) the result is a single entry.
    zones = await asyncio.to_thread(fetch_zones, cleaned)
    zone_id = zones[0]["id"] if zones else None
    zone_name = zones[0].get("name") if zones else None

    repo = ClientRepository(session)
    client = await repo.find_by_id(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    client.cloudflare_token_encrypted = encrypt_value(cleaned)
    if zone_id:
        client.cloudflare_zone_id = zone_id
    await session.commit()

    await record_audit(
        session=session,
        user_id=admin_payload.get("sub"),
        action="save",
        resource_type="cloudflare_token",
        resource_id=client_id,
        ip_address=request.client.host if request.client else "unknown",
    )

    return CloudflareValidateResponse(
        valid=True,
        saved=True,
        zone_id=zone_id,
        zone_name=zone_name,
    )


@router.delete("/{client_id}/cloudflare/", response_model=MessageResponse)
@limiter.limit("60/minute")
async def remove_cloudflare_token(
    request: Request,
    client_id: int,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Remove the Cloudflare token from a client."""
    repo = ClientRepository(session)
    client = await repo.find_by_id(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")

    client.cloudflare_token_encrypted = None
    client.cloudflare_zone_id = None
    await session.commit()
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="delete", resource_type="cloudflare_token", resource_id=client_id, ip_address=request.client.host if request.client else "unknown")
    return MessageResponse(message="Cloudflare token removed")


# --- Phase 3: Expected Countries ---


@router.put("/{client_id}/countries/", response_model=MessageResponse)
@limiter.limit("60/minute")
async def update_expected_countries(
    request: Request,
    client_id: int,
    data: ExpectedCountriesRequest,
    session: AsyncSession = Depends(get_db),
    admin_payload: dict = Depends(require_admin_aal2),
):
    """Update the expected countries list for geo-anomaly detection."""
    repo = ClientRepository(session)
    client = await repo.find_by_id(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")

    client.expected_countries = data.countries
    await session.commit()
    await record_audit(session=session, user_id=admin_payload.get("sub"), action="update", resource_type="config", resource_id=client_id, ip_address=request.client.host if request.client else "unknown", details={"countries": data.countries})
    return MessageResponse(message="Expected countries updated")
