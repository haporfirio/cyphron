"""Client CVE listing endpoint (Phase 14 — D-02/D-04/D-05).

GET /api/client/cves — returns CveFindings for the authenticated client,
grouped by detected technology and ordered by severity within each group.

Security (threat model T-14-01-A — triple defense):
1. `client_id` is sourced ONLY from `client_user.client_id` (JWT via
   `get_current_client_user`), never from query string or path parameters.
2. Explicit `WHERE CveFinding.client_id == client_id` in the SQLAlchemy stmt.
3. `Depends(get_db_tenant)` applies Postgres RLS at the session level via
   `set_config('app.current_tenant', ...)`. Migrations 010/012 install RLS
   policies on `cve_findings`, so even if the WHERE filter were removed or
   bypassed, the DB would still scope results to the tenant.

Amendment 1 (orchestrator, Phase 14):
   The CveFinding model has no `fixed_version` or `remediation` columns. This
   endpoint synthesizes `remediation` as a template string and exposes
   `fixed_version` as None. Zero schema migration, zero scanner change.
"""
import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

from app.api.deps import get_current_client_user, get_db_tenant
from app.limiter import limiter
from app.models.client_user import ClientUser
from app.models.cve_finding import CveFinding
from app.models.technology import Technology
from app.schemas.client_dashboard import (
    ClientCveResponse,
    CveFindingData,
    HealthIndicator,
    TechnologyCveGroup,
)
from app.services.indicator_service import compute_cve_indicator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/cves", tags=["client-cves"])

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def _build_remediation(technology_name: str, cve_id: str) -> str:
    """Template string per Phase 14 orchestrator amendment 1.

    CveFinding model does not store remediation — synthesized at API layer.
    """
    return (
        f"Atualize {technology_name} para a versao mais recente. "
        f"Consulte NVD {cve_id} para detalhes do fix."
    )


@router.get("", response_model=ClientCveResponse)
@limiter.limit("30/minute")
async def list_client_cves(
    request: Request,
    severity: str | None = Query(
        None, description="Filtrar por severidade (CRITICAL/HIGH/MEDIUM/LOW)"
    ),
    technology_id: int | None = Query(
        None, description="Filtrar por id de tecnologia detectada"
    ),
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db_tenant),  # D-05: RLS defense-in-depth
) -> ClientCveResponse:
    """List CVE findings for the authenticated client, grouped by technology.

    Uses `get_db_tenant` (not `get_db`) so the Postgres session has
    `app.current_tenant` set — RLS on `cve_findings` enforces per-tenant
    isolation at the DB layer even if the WHERE filter were bypassed.
    """
    client_id = client_user.client_id

    # Query CveFinding joined to Technology (for technology.name + filter).
    # Belt-and-suspenders: WHERE filter AND RLS session context.
    stmt = (
        select(CveFinding, Technology)
        .join(Technology, CveFinding.technology_id == Technology.id)
        .where(CveFinding.client_id == client_id)
    )

    if severity:
        stmt = stmt.where(CveFinding.cvss_severity == severity.upper())
    if technology_id is not None:
        stmt = stmt.where(CveFinding.technology_id == technology_id)

    result = await session.execute(stmt)
    rows = result.all()

    # Build flat list of CveFindingData with synthesized remediation
    findings_data: list[CveFindingData] = []
    raw_findings: list[CveFinding] = []
    for finding, technology in rows:
        raw_findings.append(finding)
        findings_data.append(
            CveFindingData(
                id=finding.id,
                cve_id=finding.cve_id,
                description=finding.description,
                cvss_score=finding.cvss_score,
                severity=(finding.cvss_severity or "LOW").upper(),
                published=finding.published,
                nvd_url=finding.nvd_url,
                technology_id=technology.id,
                technology_name=technology.name,
                fixed_version=None,  # amendment 1: column does not exist
                remediation=_build_remediation(technology.name, finding.cve_id),
                found_at=finding.found_at,
                last_checked=finding.last_checked,
            )
        )

    # Group by technology_id
    groups_map: dict[int, TechnologyCveGroup] = {}
    for fd in findings_data:
        if fd.technology_id not in groups_map:
            groups_map[fd.technology_id] = TechnologyCveGroup(
                technology_id=fd.technology_id,
                technology_name=fd.technology_name,
                critical_count=0,
                high_count=0,
                medium_count=0,
                low_count=0,
                findings=[],
            )
        group = groups_map[fd.technology_id]
        group.findings.append(fd)
        if fd.severity == "CRITICAL":
            group.critical_count += 1
        elif fd.severity == "HIGH":
            group.high_count += 1
        elif fd.severity == "MEDIUM":
            group.medium_count += 1
        elif fd.severity == "LOW":
            group.low_count += 1

    # Sort findings inside each group by severity (critical -> high -> medium -> low)
    groups: list[TechnologyCveGroup] = []
    for group in groups_map.values():
        group.findings.sort(key=lambda f: SEVERITY_ORDER.get(f.severity, 99))
        groups.append(group)

    # Sort groups by most severe first (critical_count desc, then high_count desc)
    groups.sort(key=lambda g: (-g.critical_count, -g.high_count, -g.medium_count))

    indicator_data = compute_cve_indicator(raw_findings)
    indicator = HealthIndicator(
        status=indicator_data["status"],
        label=indicator_data["label"],
        value=str(indicator_data["value"]),
        details=None,
    )

    return ClientCveResponse(
        total=len(findings_data),
        groups=groups,
        indicator=indicator,
    )
