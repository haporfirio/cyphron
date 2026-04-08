# Testing Patterns

**Analysis Date:** 2026-04-06

## Test Framework

**Runner:**
- pytest with `pytest-asyncio` (asyncio_mode = "auto")
- Config: `backend/pyproject.toml` under `[tool.pytest.ini_options]`
- `testpaths = ["tests"]`, `timeout = 30`

**Assertion Library:**
- pytest built-in `assert` statements — no external assertion library

**HTTP Test Client:**
- `httpx.AsyncClient` with `ASGITransport(app=app)` for full ASGI integration tests
- Base URL: `"http://test"` (bypasses real network)

**Run Commands:**
```bash
# From /backend directory
pytest                          # Run all tests
pytest tests/test_auth.py       # Run a single file
pytest tests/e2e/               # Run E2E tests only
pytest -v                       # Verbose output
pytest -k "test_login"          # Run tests matching name pattern
```

No coverage target is currently enforced. No coverage run command is configured.

## Test File Organization

**Location:** `backend/tests/` — all tests co-located in a flat directory, except E2E tests in `backend/tests/e2e/`

**Naming:**
- Unit/integration test files: `test_{domain}.py` — e.g., `test_auth.py`, `test_monitors.py`
- E2E test files: `test_e2e_{flow}.py` — e.g., `test_e2e_onboarding.py`, `test_e2e_report.py`

**Structure:**
```
backend/tests/
├── conftest.py                  # Session-scoped fixtures: engine, session, client, auth_helper
├── test_auth.py
├── test_alerts.py
├── test_clients.py
├── test_monitors.py             # Unit tests using @patch (no DB)
├── test_monitor_service.py      # Service-layer tests with sync SQLite engine
├── test_encryption.py
├── test_input_validation.py
├── test_rate_limiting.py
├── test_security_headers.py
├── test_error_handling.py
├── test_config_validation.py
├── test_ai_summary_service.py
├── test_attack_detector.py
├── test_audit_log.py
├── test_chart_service.py
├── test_cloudflare_service.py
├── test_cve_scanner.py
├── test_dashboard.py
├── test_email_notify.py
├── test_fingerprint_service.py
├── test_log_analyzer.py
├── test_log_ingest.py
├── test_log_parser.py
├── test_log_repo_sparkline.py
├── test_models_report.py
├── test_reports.py
├── test_score_calculator.py
├── test_scores.py
└── e2e/
    ├── conftest.py              # E2E-specific fixtures: auth_cookies, alert_factory, mock_email
    ├── test_e2e_alert_email.py
    ├── test_e2e_onboarding.py
    └── test_e2e_report.py
```

No frontend tests detected. No Jest, Vitest, or Playwright config found in `frontend/`.

## Test Structure

**Async test functions** — all API tests are bare `async def` functions (no `@pytest.mark.asyncio` needed due to `asyncio_mode = "auto"`):
```python
async def test_login_success(async_client, auth_helper):
    """AUTH-01: Login with valid credentials returns session cookie."""
    response = await async_client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    assert response.status_code == 200
    assert "session_token" in response.cookies
```

**E2E tests** explicitly mark `@pytest.mark.asyncio` (redundant but present in e2e files):
```python
@pytest.mark.asyncio
async def test_wizard_creates_active_client(async_client, auth_cookies):
    """D-17: Create client via wizard API, confirm setup_status=active."""
```

**Unit test classes** group related sync tests for a single module:
```python
class TestUptimeMonitor:
    """Tests for backend/app/monitors/uptime.py"""

    @patch("app.monitors.uptime.httpx.get")
    @patch("app.monitors.uptime.store_result")
    def test_uptime_check_healthy_endpoint(self, mock_get, mock_store, ...):
        ...
```

**Docstring pattern:** Every test has a docstring with a spec code and plain description:
```python
"""HARD-04: Client name exceeding 255 chars is rejected."""
"""AUTH-03: Logout clears session, subsequent request returns 401."""
```

## Mocking

**Framework:** `unittest.mock` — `patch`, `MagicMock`, `AsyncMock`

**Decorator mocking pattern** for sync monitor unit tests (note: decorator order is reversed in parameters):
```python
@patch("app.monitors.uptime.auto_resolve_alerts")
@patch("app.monitors.uptime.create_or_escalate_alert")
@patch("app.monitors.uptime.store_result")
@patch("app.monitors.uptime.httpx.get")
def test_uptime_check_healthy_endpoint(self, mock_get, mock_store, mock_alert, mock_resolve):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.elapsed.total_seconds.return_value = 0.1
    mock_get.return_value = mock_response
    ...
```

**Context manager mocking** for E2E tests with async patches:
```python
with patch("app.api.clients._dispatch_initial_scans"):
    response = await async_client.post(...)
```

**AsyncMock pattern** for mocking async functions in fixtures:
```python
mock_instance.send_message = AsyncMock(return_value=None)
```

**What to mock:**
- External HTTP calls (`httpx.get`, `httpx.AsyncClient.get`)
- SMTP / email sending (`app.utils.email.FastMail`, `app.utils.email._get_mail_config`)
- Celery background tasks / initial scan dispatching (`_dispatch_initial_scans`)
- Third-party services (`DNSBLIpChecker`, Telegram, NVD API, OpenRouter)
- Time-sensitive operations when testing threshold logic

**What NOT to mock:**
- The database — tests use real SQLite in-memory (`sqlite+aiosqlite:///:memory:`)
- FastAPI app routing and middleware
- Pydantic validation

## Fixtures and Factories

Fixtures live in `backend/tests/conftest.py` (base) and `backend/tests/e2e/conftest.py` (E2E extensions).

**Core fixtures (`conftest.py`):**

```python
@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Resets slowapi limiter before and after every test to prevent state leakage."""
    limiter.reset()
    yield
    limiter.reset()

@pytest.fixture(scope="session")
def event_loop():
    """Single event loop shared for the entire test session."""

@pytest.fixture
async def test_engine():
    """In-memory SQLite async engine — created and disposed per test."""

@pytest.fixture
async def test_session(test_engine):
    """Creates tables, yields an AsyncSession, drops tables after test."""

@pytest.fixture
async def async_client(test_engine):
    """httpx.AsyncClient connected to FastAPI app with DB dependency overridden."""

@pytest.fixture
async def auth_helper(async_client, test_engine):
    """Creates user operator@cyphron.com / TestPass123! in DB, returns user dict."""

@pytest.fixture
async def sample_client(test_engine):
    """Creates a Client with 2 domains + 2 endpoints."""

@pytest.fixture
async def sample_alerts(test_engine, sample_client):
    """Creates 3 alerts: 1 CRITICAL, 1 HIGH, 1 INFO on sample_client."""
```

**E2E fixtures (`e2e/conftest.py`):**

```python
@pytest.fixture
async def auth_cookies(async_client, auth_helper):
    """Logs in via API and returns cookies dict for authenticated requests."""

@pytest.fixture
async def active_client(test_engine, auth_cookies, async_client):
    """Creates and activates a client through the wizard API flow."""

@pytest.fixture
async def alert_factory(test_engine):
    """Returns a callable for creating Alert instances directly in the DB.
    Usage: alert = await alert_factory(client_id=1, severity=AlertSeverity.CRITICAL)
    """

@pytest.fixture
def mock_email_send():
    """Patches app.utils.email.FastMail to prevent SMTP calls."""

@pytest.fixture
def mock_smtp_config():
    """Patches _get_mail_config to return a mock with no TEMPLATE_FOLDER."""
```

**Monitor service tests** define their own local sync fixtures in `test_monitor_service.py`:
```python
@pytest.fixture
def sync_engine():
    """In-memory SQLite sync engine for testing sync-session-based monitor functions."""

@pytest.fixture
def db(sync_engine):
    """Sync Session for monitor service tests."""

@pytest.fixture
def test_client(db):
    """Test Client ORM instance."""
```

**Test data uses Brazilian Portuguese strings** — domain names, company names, alert titles, and recommended_action values all use pt-BR content (e.g., `"Empresa Teste"`, `"Certificado SSL expirado"`, `"Verificar o servidor de aplicacao"`).

## Coverage

**Requirements:** None enforced. No `--cov` flag in pyproject.toml.

**View coverage (manual):**
```bash
pytest --cov=app --cov-report=html
```

## Test Types

**Unit Tests:**
- Scope: Individual monitor functions (`_check_single_endpoint`, `_check_single_certificate`), pure service logic, encryption, parsing
- Location: `backend/tests/test_monitors.py`, `backend/tests/test_monitor_service.py`, `backend/tests/test_encryption.py`, `backend/tests/test_log_parser.py`
- Approach: Heavy use of `@patch` to isolate external calls; sync engine for service tests

**Integration Tests:**
- Scope: Full HTTP request/response cycle through FastAPI with real SQLite DB
- Location: Most `backend/tests/test_*.py` files
- Approach: `async_client` fixture makes real HTTP calls to the app; `auth_helper` + cookie-based auth for protected endpoints

**E2E Tests:**
- Scope: Multi-step user flows (onboarding wizard, alert email notification, report generation)
- Location: `backend/tests/e2e/`
- Approach: Uses full API flow with `auth_cookies` fixture, patches only Celery tasks and SMTP

**Frontend Tests:**
- Not present. No test runner configured in `frontend/`.

## Common Patterns

**Login helper pattern** (used in many integration test files):
```python
async def _login(client, auth_helper) -> dict:
    """Helper to login and return cookies."""
    resp = await client.post(
        "/api/auth/login",
        json={"email": auth_helper["email"], "password": auth_helper["password"]},
    )
    return resp.cookies
```

**Asserting alert content by position vs kwargs:**
```python
# For functions called with positional args:
alert_args, alert_kwargs = mock_alert.call_args
assert alert_args[2] == "ssl_expiry_30d"
assert "30 dias" in alert_kwargs["title"]
```

**Direct DB query in tests** (for verifying storage behavior):
```python
async with session_factory() as session:
    result = await session.execute(
        text("SELECT api_key_hash, api_key_encrypted FROM clients WHERE id = :id"),
        {"id": client_id},
    )
    row = result.fetchone()
```

**Async error testing:**
```python
async def test_unhandled_exception_returns_generic_500(async_client):
    response = await async_client.get("/test-unhandled-error")
    assert response.status_code == 500
    assert response.json()["detail"] == "Internal server error"
    assert "secret internal error" not in str(response.json())
```

**Config/startup validation testing** (patching `settings`):
```python
def test_default_secret_key_rejected_in_production():
    with patch("app.config.settings") as mock_settings:
        mock_settings.BACKEND_URL = "https://cyphron.example.com"
        mock_settings.SECRET_KEY = "change-me-in-production-use-secrets-token-urlsafe-32"
        from app.config import _validate_production_config
        with pytest.raises(SystemExit):
            _validate_production_config()
```

**Source code inspection test** (verifying library usage):
```python
def test_pyjwt_is_used():
    import app.services.auth_service as auth_mod
    import inspect
    source = inspect.getsource(auth_mod)
    assert "from jose" not in source
    assert "import jwt" in source
```

---

*Testing analysis: 2026-04-06*
