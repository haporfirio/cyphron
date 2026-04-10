"""Integration tests for GET /api/client/cves (Phase 14, D-02/D-04/D-05).

Notes on test strategy:
- Tests use SQLite in-memory so Postgres RLS cannot be exercised directly.
  Instead, the RLS "defense-in-depth" regression test performs:
    (a) functional isolation via dependency_overrides on get_current_client_user
        (different client_user => different data visible), and
    (b) source-code inspection guard that proves cves.py wires get_db_tenant
        (the same guard pattern as tests/test_rls_isolation.py).
  Both layers together validate BLOCKER 3: the endpoint both filters by
  client_id from JWT AND uses the RLS wrapper that would enforce isolation
  at the DB layer in production (where RLS policies from migrations 010/012
  are active).
- Fixtures reuse the project-wide async_client + test_engine from conftest.py.
"""
import inspect

import pytest
from httpx import AsyncClient
from sqlalchemy import text as sqltext
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.deps import get_current_client_user, get_db_tenant
from app.main import app
from app.models import Base, Client
from app.models.client_user import ClientUser, ClientUserRole
from app.models.cve_finding import CveFinding
from app.models.technology import Technology


async def _ensure_schema(engine):
    """Create all tables in the test engine (SQLite in-memory, per-test)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _seed_tenant(session, name: str, email: str, supabase_uid: str) -> tuple[Client, ClientUser]:
    """Seed a Client + ClientUser pair. Returns (client, client_user)."""
    client = Client(name=name, email=email)
    session.add(client)
    await session.flush()

    client_user = ClientUser(
        supabase_uid=supabase_uid,
        client_id=client.id,
        email=email,
        name=f"Owner of {name}",
        role=ClientUserRole.OWNER,
        is_active=True,
    )
    session.add(client_user)
    await session.commit()
    await session.refresh(client)
    await session.refresh(client_user)
    return client, client_user


async def _seed_cve(
    session,
    *,
    client_id: int,
    technology_name: str = "nginx",
    cve_id: str = "CVE-2024-0001",
    severity: str = "HIGH",
    cvss_score: float | None = 7.5,
) -> CveFinding:
    """Insert a Technology (if needed) + CveFinding for a tenant."""
    result = await session.execute(
        sqltext(
            "SELECT id FROM technologies WHERE client_id = :cid AND name = :name"
        ),
        {"cid": client_id, "name": technology_name},
    )
    row = result.first()
    if row is None:
        tech = Technology(
            client_id=client_id,
            name=technology_name,
            version="1.0",
            category="server",
            source="header",
        )
        session.add(tech)
        await session.flush()
        technology_id = tech.id
    else:
        technology_id = row[0]

    finding = CveFinding(
        client_id=client_id,
        technology_id=technology_id,
        cve_id=cve_id,
        description=f"Test CVE {cve_id} on {technology_name}",
        cvss_score=cvss_score,
        cvss_severity=severity.upper(),
        published="2024-01-01",
        nvd_url=f"https://nvd.nist.gov/vuln/detail/{cve_id}",
    )
    session.add(finding)
    await session.commit()
    await session.refresh(finding)
    return finding


def _make_override(client_user):
    """Build a FastAPI dependency override returning the given ClientUser.

    Also sets request.state.tenant_id so get_db_tenant (if called) can find it.
    """

    async def _override(request=None):  # type: ignore[override]
        if request is not None:
            request.state.tenant_id = client_user.client_id
        return client_user

    return _override


async def _override_db_tenant_noop(session_factory):
    """RLS set_config is a no-op on SQLite — yield a plain session instead.

    Returns an override function suitable for dependency_overrides[get_db_tenant].
    """

    async def _override():
        async with session_factory() as session:
            try:
                yield session
            finally:
                await session.close()

    return _override


# ---------------------------------------------------------------------------
# Auth requirement
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_client_cves_requires_auth(async_client: AsyncClient):
    response = await async_client.get("/api/client/cves")
    # No Authorization header -> 401 (or 500 in test env where JWKS fetch
    # fails when SUPABASE_URL is empty; the key invariant is NOT 200).
    assert response.status_code != 200
    assert response.status_code in (401, 403, 500)


# ---------------------------------------------------------------------------
# Tenant isolation (functional)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_client_cves_filters_by_client_from_jwt(test_engine):
    """Client A's override sees only client A's CVEs."""
    await _ensure_schema(test_engine)
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    # Seed two tenants with distinct CVEs
    async with session_factory() as session:
        client_a, client_user_a = await _seed_tenant(
            session, "Tenant A", "a@test.com", "uid-a"
        )
        client_b, _ = await _seed_tenant(
            session, "Tenant B", "b@test.com", "uid-b"
        )
        await _seed_cve(
            session,
            client_id=client_a.id,
            technology_name="nginx",
            cve_id="CVE-A-0001",
            severity="HIGH",
        )
        await _seed_cve(
            session,
            client_id=client_b.id,
            technology_name="apache",
            cve_id="CVE-B-0001",
            severity="HIGH",
        )

    # Override auth + db to impersonate tenant A
    app.dependency_overrides[get_current_client_user] = _make_override(client_user_a)
    app.dependency_overrides[get_db_tenant] = await _override_db_tenant_noop(session_factory)

    try:
        from httpx import ASGITransport, AsyncClient as HttpxAsyncClient

        transport = ASGITransport(app=app)
        async with HttpxAsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/client/cves",
                headers={"Authorization": "Bearer fake-jwt"},
            )

        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["total"] == 1
        assert len(data["groups"]) == 1
        assert data["groups"][0]["technology_name"] == "nginx"
        cve_ids = {f["cve_id"] for g in data["groups"] for f in g["findings"]}
        assert cve_ids == {"CVE-A-0001"}
        assert "CVE-B-0001" not in cve_ids
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_client_cves_filter_by_severity(test_engine):
    await _ensure_schema(test_engine)
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        client_a, client_user_a = await _seed_tenant(
            session, "Tenant A", "a@test.com", "uid-a"
        )
        await _seed_cve(session, client_id=client_a.id, cve_id="CVE-C1", severity="CRITICAL")
        await _seed_cve(session, client_id=client_a.id, cve_id="CVE-L1", severity="LOW")

    app.dependency_overrides[get_current_client_user] = _make_override(client_user_a)
    app.dependency_overrides[get_db_tenant] = await _override_db_tenant_noop(session_factory)

    try:
        from httpx import ASGITransport, AsyncClient as HttpxAsyncClient

        transport = ASGITransport(app=app)
        async with HttpxAsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/client/cves?severity=CRITICAL",
                headers={"Authorization": "Bearer fake-jwt"},
            )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["total"] == 1
        assert data["groups"][0]["findings"][0]["severity"] == "CRITICAL"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_client_cves_filter_by_technology_id(test_engine):
    await _ensure_schema(test_engine)
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        client_a, client_user_a = await _seed_tenant(
            session, "Tenant A", "a@test.com", "uid-a"
        )
        await _seed_cve(session, client_id=client_a.id, technology_name="nginx", cve_id="CVE-N1", severity="HIGH")
        await _seed_cve(session, client_id=client_a.id, technology_name="apache", cve_id="CVE-AP1", severity="HIGH")
        # Get the tech id for nginx
        result = await session.execute(
            sqltext("SELECT id FROM technologies WHERE name = 'nginx'")
        )
        nginx_id = result.scalar_one()

    app.dependency_overrides[get_current_client_user] = _make_override(client_user_a)
    app.dependency_overrides[get_db_tenant] = await _override_db_tenant_noop(session_factory)

    try:
        from httpx import ASGITransport, AsyncClient as HttpxAsyncClient

        transport = ASGITransport(app=app)
        async with HttpxAsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                f"/api/client/cves?technology_id={nginx_id}",
                headers={"Authorization": "Bearer fake-jwt"},
            )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["total"] == 1
        assert data["groups"][0]["technology_name"] == "nginx"
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Grouping + ordering
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_client_cves_orders_by_severity_within_group(test_engine):
    await _ensure_schema(test_engine)
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        client_a, client_user_a = await _seed_tenant(
            session, "Tenant A", "a@test.com", "uid-a"
        )
        await _seed_cve(session, client_id=client_a.id, technology_name="nginx", cve_id="CVE-LOW", severity="LOW")
        await _seed_cve(session, client_id=client_a.id, technology_name="nginx", cve_id="CVE-CRIT", severity="CRITICAL")
        await _seed_cve(session, client_id=client_a.id, technology_name="nginx", cve_id="CVE-HIGH", severity="HIGH")
        await _seed_cve(session, client_id=client_a.id, technology_name="nginx", cve_id="CVE-MED", severity="MEDIUM")

    app.dependency_overrides[get_current_client_user] = _make_override(client_user_a)
    app.dependency_overrides[get_db_tenant] = await _override_db_tenant_noop(session_factory)

    try:
        from httpx import ASGITransport, AsyncClient as HttpxAsyncClient

        transport = ASGITransport(app=app)
        async with HttpxAsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/client/cves",
                headers={"Authorization": "Bearer fake-jwt"},
            )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        findings = data["groups"][0]["findings"]
        assert [f["severity"] for f in findings] == ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Remediation synthesis (amendment 1)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_client_cves_includes_remediation_template(test_engine):
    await _ensure_schema(test_engine)
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        client_a, client_user_a = await _seed_tenant(
            session, "Tenant A", "a@test.com", "uid-a"
        )
        await _seed_cve(
            session,
            client_id=client_a.id,
            technology_name="nginx",
            cve_id="CVE-2024-9999",
            severity="HIGH",
        )

    app.dependency_overrides[get_current_client_user] = _make_override(client_user_a)
    app.dependency_overrides[get_db_tenant] = await _override_db_tenant_noop(session_factory)

    try:
        from httpx import ASGITransport, AsyncClient as HttpxAsyncClient

        transport = ASGITransport(app=app)
        async with HttpxAsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/client/cves",
                headers={"Authorization": "Bearer fake-jwt"},
            )
        assert resp.status_code == 200, resp.text
        finding = resp.json()["groups"][0]["findings"][0]
        assert "nginx" in finding["remediation"]
        assert "CVE-2024-9999" in finding["remediation"]
        assert finding["fixed_version"] is None
        # Indicator must come along
        assert "indicator" in resp.json()
        assert resp.json()["indicator"]["status"] in ("ok", "warn", "crit")
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# RLS defense-in-depth (BLOCKER 3)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_client_cves_rls_cross_tenant(test_engine):
    """D-05 regression: prove the endpoint uses get_db_tenant AND that the WHERE
    filter scopes results to the JWT client_user.client_id.

    SQLite does not support Postgres RLS, so we validate the two halves of the
    defense-in-depth guarantee:

    Step 1 (functional) — Client A's override sees only client A's CVEs, even
    when client B's CVEs are present in the same database.

    Step 2 (source inspection) — cves.py imports and uses get_db_tenant. In
    production (Postgres), that dependency runs set_config('app.current_tenant')
    which RLS policies (migrations 010/012) use to filter at the DB layer.
    """
    # Step 1 — functional isolation
    await _ensure_schema(test_engine)
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        client_a, client_user_a = await _seed_tenant(
            session, "Tenant A", "a@test.com", "uid-a"
        )
        client_b, _ = await _seed_tenant(
            session, "Tenant B", "b@test.com", "uid-b"
        )
        await _seed_cve(session, client_id=client_a.id, technology_name="nginx", cve_id="CVE-A-001", severity="HIGH")
        await _seed_cve(session, client_id=client_a.id, technology_name="nginx", cve_id="CVE-A-002", severity="LOW")
        await _seed_cve(session, client_id=client_b.id, technology_name="apache", cve_id="CVE-B-001", severity="HIGH")
        await _seed_cve(session, client_id=client_b.id, technology_name="apache", cve_id="CVE-B-002", severity="CRITICAL")

    app.dependency_overrides[get_current_client_user] = _make_override(client_user_a)
    app.dependency_overrides[get_db_tenant] = await _override_db_tenant_noop(session_factory)

    try:
        from httpx import ASGITransport, AsyncClient as HttpxAsyncClient

        transport = ASGITransport(app=app)
        async with HttpxAsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get(
                "/api/client/cves",
                headers={"Authorization": "Bearer fake-jwt"},
            )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["total"] == 2, f"Expected 2 CVEs for tenant A, got {data['total']}"
        cve_ids = {f["cve_id"] for g in data["groups"] for f in g["findings"]}
        assert cve_ids == {"CVE-A-001", "CVE-A-002"}
        assert "CVE-B-001" not in cve_ids
        assert "CVE-B-002" not in cve_ids
    finally:
        app.dependency_overrides.clear()

    # Step 2 — source inspection: cves.py must wire get_db_tenant (RLS wrapper)
    from app.api.client_api import cves as cves_module

    source = inspect.getsource(cves_module)
    assert "get_db_tenant" in source, (
        "client_api/cves.py must import and depend on get_db_tenant for RLS "
        "defense-in-depth (BLOCKER 3 / D-05)."
    )
    assert "Depends(get_db_tenant)" in source, (
        "client_api/cves.py must declare Depends(get_db_tenant) — not get_db."
    )
    # Must also still enforce explicit WHERE on client_id from JWT
    assert "client_user.client_id" in source, (
        "client_api/cves.py must still filter by client_user.client_id (belt-and-suspenders)."
    )
