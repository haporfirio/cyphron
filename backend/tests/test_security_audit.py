"""Phase 13 Security Audit: automated invariant checks for OWASP Top 10 compliance.

These tests inspect source code to verify security patterns are consistently applied
across all API endpoints. They serve as permanent guardrails against regression.

Covers: SEC-01 (access control), SEC-02 (RLS/migrations), SEC-03 (CF Access),
SEC-04 (rate limiting), A01 (broken access control), A02 (crypto/secrets),
A05 (security misconfiguration), A08 (CSRF cookies).
"""
import inspect
import importlib
import os
import re
import glob


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _project_root():
    """Return absolute path to project root (parent of backend/)."""
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _backend_root():
    """Return absolute path to backend/ directory."""
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _client_api_dir():
    return os.path.join(_backend_root(), "app", "api", "client_api")


def _client_api_modules():
    """Yield (module_name, module_object, source_code) for each client_api module."""
    client_api_dir = _client_api_dir()
    for filepath in sorted(glob.glob(os.path.join(client_api_dir, "*.py"))):
        basename = os.path.basename(filepath)
        if basename.startswith("__"):
            continue
        module_name = basename.replace(".py", "")
        mod = importlib.import_module(f"app.api.client_api.{module_name}")
        source = inspect.getsource(mod)
        yield module_name, mod, source


# ---------------------------------------------------------------------------
# A01:2021 Broken Access Control
# ---------------------------------------------------------------------------

def test_all_client_api_endpoints_require_auth():
    """SEC-01/A01: Every client_api router must use get_current_client_user dependency.

    Public endpoints (signup, validate-token, activate) use get_db only -- but they
    are in auth.py which also has /me using get_current_client_user. All other
    modules must require auth on every endpoint.
    """
    for module_name, _mod, source in _client_api_modules():
        if module_name == "auth":
            # auth.py has public signup + activate endpoints alongside /me
            # /me must still use get_current_client_user
            assert "get_current_client_user" in source, \
                f"client_api/auth.py missing get_current_client_user (no authenticated endpoint)"
            continue
        assert "get_current_client_user" in source, \
            f"client_api/{module_name}.py has no auth dependency (get_current_client_user missing)"


def test_client_api_no_client_id_in_url_params():
    """SEC-01/A01: client_id must come from JWT, never from URL path params in client_api.

    Prevents IDOR by ensuring tenant scoping is always from the authenticated token.
    """
    for module_name, _mod, source in _client_api_modules():
        # client_id should never appear as a path parameter in route definitions
        assert "/{client_id}" not in source, \
            f"client_api/{module_name}.py exposes client_id in URL path (IDOR risk)"


def test_reports_idor_returns_404_not_403():
    """SEC-01/A01: IDOR failures in report download return 404 to prevent tenant enumeration.

    Per T-10-04: returning 403 would reveal that the report exists for another tenant.
    """
    from app.api.client_api import reports
    source = inspect.getsource(reports)
    # The IDOR check section
    assert "client_user.client_id" in source, \
        "Reports must compare report.client_id with client_user.client_id"
    assert "status_code=404" in source, \
        "Reports IDOR check should return 404"
    # Verify no 403 in the IDOR comparison section
    idor_section = source[source.index("client_user.client_id"):][:200]
    assert "status_code=403" not in idor_section, \
        "Reports should not return 403 for IDOR (reveals tenant existence)"


def test_dashboard_uses_client_id_from_jwt_only():
    """SEC-01/A01: Dashboard overview derives client_id from JWT, not request params."""
    from app.api.client_api import dashboard
    source = inspect.getsource(dashboard)
    assert "client_user.client_id" in source, \
        "Dashboard must derive client_id from client_user (JWT)"
    # Should not accept client_id from query or path
    assert "client_id:" not in source.replace("client_user.client_id", "").replace(
        "client_id=client_user.client_id", ""
    ).replace("client_id=client_id", "").split("async def")[0], \
        "Dashboard should not accept client_id as a parameter"


# ---------------------------------------------------------------------------
# A02:2021 Cryptographic Failures
# ---------------------------------------------------------------------------

def test_encryption_service_uses_fernet():
    """SEC-01/A02: At-rest encryption must use Fernet (AES-128-CBC + HMAC-SHA256)."""
    from app.services import encryption_service
    source = inspect.getsource(encryption_service)
    assert "Fernet" in source, "encryption_service must use Fernet"
    assert "from cryptography.fernet import Fernet" in source, \
        "encryption_service must import from cryptography.fernet"


def test_passwords_use_bcrypt():
    """SEC-01/A02: Password hashing must use bcrypt via pwdlib."""
    from app.utils import security
    source = inspect.getsource(security)
    assert "BcryptHasher" in source or "bcrypt" in source.lower(), \
        "Password utility must use bcrypt"
    assert "pwdlib" in source, \
        "Password utility must use pwdlib library"


def test_no_secrets_in_frontend():
    """SEC-01/A02: Frontend must not contain secret keys or private API keys."""
    frontend_dir = os.path.join(_project_root(), "frontend", "src")
    if not os.path.exists(frontend_dir):
        pytest.skip("Frontend source not available in test environment")
        return
    forbidden = [
        "SECRET_KEY", "ENCRYPTION_KEY", "STRIPE_SECRET",
        "OPENROUTER_API_KEY", "NVD_API_KEY", "TELEGRAM_BOT_TOKEN",
        "STRIPE_WEBHOOK_SECRET", "SUPABASE_SERVICE_KEY", "SUPABASE_JWT_SECRET",
        "GEMINI_API_KEY",
    ]
    for root, dirs, files in os.walk(frontend_dir):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".next", "dist")]
        for f in files:
            if f.endswith((".ts", ".tsx", ".js", ".jsx")):
                filepath = os.path.join(root, f)
                content = open(filepath, encoding="utf-8").read()
                for secret in forbidden:
                    assert secret not in content, \
                        f"{os.path.relpath(filepath, frontend_dir)} contains " \
                        f"forbidden secret reference: {secret}"


def test_env_in_gitignore():
    """SEC-01/A02: .env files must be in .gitignore."""
    gitignore_path = os.path.join(_project_root(), ".gitignore")
    content = open(gitignore_path, encoding="utf-8").read()
    assert ".env" in content, ".env not found in .gitignore"


# ---------------------------------------------------------------------------
# A05:2021 Security Misconfiguration
# ---------------------------------------------------------------------------

def test_openapi_disabled_in_production():
    """SEC-01/A05: OpenAPI docs must be disabled in production (BACKEND_URL not localhost)."""
    from app import main
    source = inspect.getsource(main)
    assert "openapi_url" in source, "main.py should configure openapi_url"
    # Must conditionally set to None
    assert "None" in source, "main.py should set openapi_url=None in production"
    assert "docs_url" in source, "main.py should configure docs_url"
    assert "redoc_url" in source, "main.py should configure redoc_url"


def test_generic_error_handler_no_stack_trace():
    """SEC-01/A05: Generic error handler must not expose internal details to client."""
    from app import main
    source = inspect.getsource(main)
    assert "Internal server error" in source, \
        "Generic error handler should return 'Internal server error'"
    assert "generic_exception_handler" in source, \
        "main.py must register a generic exception handler"


def test_health_endpoint_no_version_in_production():
    """SEC-01/A05: Health endpoint should not expose version info in production."""
    from app import main
    source = inspect.getsource(main)
    # Version should only be shown in dev (not _is_prod)
    assert "_is_prod" in source, \
        "main.py should use _is_prod flag to control info exposure"


# ---------------------------------------------------------------------------
# A08:2021 CSRF
# ---------------------------------------------------------------------------

def test_cookies_samesite_strict():
    """SEC-01/A08: Session cookies must use samesite=strict to prevent CSRF."""
    from app.api import auth
    source = inspect.getsource(auth)
    assert "samesite" in source.lower(), "Auth must set samesite on cookies"
    # Verify the actual value is "strict"
    assert '"strict"' in source.lower() or "'strict'" in source.lower(), \
        "Auth cookies must use samesite='strict'"


def test_cookies_httponly():
    """SEC-01/A08: Session cookies must be httponly to prevent XSS token theft."""
    from app.api import auth
    source = inspect.getsource(auth)
    assert "httponly=True" in source or "httponly = True" in source, \
        "Auth cookies must set httponly=True"


# ---------------------------------------------------------------------------
# SEC-03: CF Access Middleware
# ---------------------------------------------------------------------------

def test_cf_access_middleware_validates_jwt_rs256():
    """SEC-03: CF Access middleware must validate JWT with RS256 algorithm."""
    from app.middleware import cf_access
    source = inspect.getsource(cf_access)
    assert "RS256" in source, \
        "CF Access must validate JWT with RS256 algorithm"
    assert "RSAAlgorithm" in source, \
        "CF Access must use RSAAlgorithm for key parsing"


def test_cf_access_checks_audience_tag():
    """SEC-03: CF Access middleware must verify the audience tag."""
    from app.middleware import cf_access
    source = inspect.getsource(cf_access)
    assert "CF_AUD_TAG" in source, \
        "CF Access must reference CF_AUD_TAG"
    assert "audience" in source, \
        "CF Access must pass audience parameter to jwt.decode"


def test_cf_access_required_in_production_config():
    """SEC-03: Production config must require CF_AUD_TAG and CF_TEAM_DOMAIN."""
    from app import config
    source = inspect.getsource(config)
    assert "CF_AUD_TAG" in source, "Config must reference CF_AUD_TAG"
    assert "CF_TEAM_DOMAIN" in source, "Config must reference CF_TEAM_DOMAIN"
    # Must fail on missing
    assert "sys.exit" in source or "SystemExit" in source, \
        "Config must fail on missing production secrets"


# ---------------------------------------------------------------------------
# SEC-04: Rate Limiting
# ---------------------------------------------------------------------------

def test_all_client_api_endpoints_have_rate_limiting():
    """SEC-04: Every client_api router module must import and use limiter."""
    for module_name, _mod, source in _client_api_modules():
        if module_name == "auth":
            # auth.py has rate limiting on signup and activate
            assert "limiter" in source, \
                f"client_api/auth.py missing limiter"
            continue
        assert "from app.limiter import limiter" in source, \
            f"client_api/{module_name}.py missing limiter import"
        assert "@limiter.limit" in source, \
            f"client_api/{module_name}.py has no rate limiting decorators"


def test_operator_auth_has_rate_limiting():
    """SEC-04: Operator login must have rate limiting to prevent brute force."""
    from app.api import auth
    source = inspect.getsource(auth)
    assert "@limiter.limit" in source, \
        "Operator auth must have rate limiting"
    # Login should have strict rate limit
    login_section = source[source.index("async def login"):][:500]
    assert "limiter.limit" in login_section or "@limiter.limit" in source[:source.index("async def login")], \
        "Login endpoint must have rate limiting"


# ---------------------------------------------------------------------------
# A09:2021 Security Logging & Monitoring
# ---------------------------------------------------------------------------

def test_audit_log_records_sensitive_actions():
    """SEC-01/A09: Auth module must record audit logs for login/logout/password changes."""
    from app.api import auth
    source = inspect.getsource(auth)
    assert "record_audit" in source, \
        "Auth module must use record_audit for sensitive actions"
    # Should log login, logout, and password change
    audit_actions = re.findall(r'action="(\w+)"', source)
    assert "login" in audit_actions, "Auth must audit login actions"
    assert "logout" in audit_actions, "Auth must audit logout actions"
    assert "change_password" in audit_actions, "Auth must audit password changes"


# ---------------------------------------------------------------------------
# CSP Headers (A07: XSS prevention support)
# ---------------------------------------------------------------------------

def test_csp_header_configured():
    """SEC-01/A07: Content-Security-Policy header must be configured in security middleware."""
    from app.middleware import security_headers
    source = inspect.getsource(security_headers)
    assert "Content-Security-Policy" in source, \
        "Security middleware must set CSP header"
    assert "frame-ancestors" in source, \
        "CSP must include frame-ancestors directive"
    assert "'none'" in source, \
        "CSP frame-ancestors should be 'none'"


# ---------------------------------------------------------------------------
# SEC-02: Migration Chain & RLS Coverage
# ---------------------------------------------------------------------------

def test_migration_chain_is_complete():
    """SEC-02: Migration chain from 001 to 017 has no gaps.

    Verifies that every migration's down_revision points to an existing revision,
    forming a complete linear chain with no orphaned or disconnected migrations.
    """
    migrations_dir = os.path.join(os.path.dirname(__file__), "..", "alembic", "versions")
    revisions = {}
    for filepath in sorted(glob.glob(os.path.join(migrations_dir, "*.py"))):
        if "__pycache__" in filepath:
            continue
        content = open(filepath, encoding="utf-8").read()
        rev_match = re.search(r'revision:\s*str\s*=\s*"(\d+)"', content)
        down_match = re.search(r'down_revision.*?=\s*"(\d+)"', content)
        if rev_match:
            rev = rev_match.group(1)
            down = down_match.group(1) if down_match else None
            revisions[rev] = down

    # Should have exactly 17 migrations
    assert len(revisions) == 17, \
        f"Expected 17 migrations, found {len(revisions)}: {sorted(revisions.keys())}"

    # Verify chain: each revision's down_revision should exist (except 001)
    for rev, down in revisions.items():
        if rev == "001":
            assert down is None, f"Migration 001 should have no down_revision, got {down}"
        else:
            assert down is not None, f"Migration {rev} has no down_revision"
            assert down in revisions, \
                f"Migration {rev} references non-existent down_revision {down}"

    # Verify chain is linear (each revision except last is exactly one other's down_revision)
    down_refs = [v for v in revisions.values() if v is not None]
    assert len(down_refs) == len(set(down_refs)), \
        "Migration chain has duplicate down_revisions (branching detected)"


def test_rls_covers_all_tenant_tables():
    """SEC-02: RLS must be enabled on all tables with client_id column.

    Scans RLS migration files (010, 012, 017) to verify that every table
    expected to have tenant data is covered by RLS policies.
    """
    # Tables that must have RLS (derived from models with client_id + Phase 9 additions)
    tenant_tables_with_rls = [
        "domains", "endpoints", "alerts", "monitor_results", "monitor_configs",
        "access_logs", "log_detections", "technologies", "cve_findings",
        "cloudflare_snapshots", "ai_summaries", "reports", "security_scores",
        "email_logs", "clients", "client_users", "subscriptions",
    ]
    migrations_dir = os.path.join(os.path.dirname(__file__), "..", "alembic", "versions")
    rls_files = [
        "010_enable_rls_all_tables.py",
        "012_rls_policies.py",
        "017_rls_subscriptions.py",
    ]
    all_rls_content = ""
    for f in rls_files:
        filepath = os.path.join(migrations_dir, f)
        if os.path.exists(filepath):
            all_rls_content += open(filepath, encoding="utf-8").read()

    for table in tenant_tables_with_rls:
        assert table in all_rls_content, \
            f"Table '{table}' with tenant data not covered by RLS migrations"


# Need pytest for skip
import pytest
