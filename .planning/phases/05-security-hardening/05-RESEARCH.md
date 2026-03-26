# Phase 5: Security Hardening - Research

**Researched:** 2026-03-26
**Domain:** Application security (headers, rate limiting, encryption, audit logging, JWT, error handling)
**Confidence:** HIGH

## Summary

Phase 5 hardens the Cyphron application for production use with real client data. The work covers 10 requirements (HARD-01 through HARD-10) spanning six security domains: HTTP security headers, expanded rate limiting, audit logging, at-rest credential encryption, JWT library migration, and production error suppression.

The existing codebase provides strong foundations: slowapi is already configured with rate limiting on auth endpoints, Pydantic settings loads from `.env`, SQLAlchemy async models follow a consistent pattern, and Alembic handles migrations. The primary risks are (1) the `api_key` encryption challenge -- this field is used as a SQL lookup key in `log_ingest.py`, requiring a hash+encrypt dual-column approach rather than naive Fernet encryption, and (2) CSP compatibility with shadcn/ui and Radix UI which inject inline styles requiring `'unsafe-inline'` for `style-src`.

**Primary recommendation:** Implement security hardening in service/middleware layers using existing patterns. Use Fernet for encryption, custom Starlette middleware for security headers, expand existing slowapi decorators for rate limiting, and add an `audit_logs` table via Alembic migration with a helper function called from endpoints.

<user_constraints>

## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Tabela `audit_logs` no mesmo banco (Supabase). Sem infra extra, consultavel via SQL.
- **D-02:** Somente acoes mutaveis geram log: CRUD de clientes, editar configuracao, resolver/acknowledge alerta, gerar relatorio, login/logout. Leituras nao sao logadas.
- **D-03:** Sem interface no dashboard. Logs consultaveis via SQL direto ou Supabase UI. UI de auditoria fica para milestone futuro se necessario.
- **D-04:** Retencao de 90 dias, alinhado com LOG_RETENTION_DAYS existente. Cleanup automatico via Celery Beat.
- **D-05:** ENCRYPTION_KEY como variavel de ambiente separada (nao derivada do SECRET_KEY). Gerar com `Fernet.generate_key()`. Isolamento entre autenticacao e criptografia.
- **D-06:** Aplicacao recusa iniciar em producao sem ENCRYPTION_KEY configurada (mesmo comportamento de HARD-06 para SECRET_KEY). Dev pode ter fallback.
- **D-07:** Campos afetados: `client.api_key` e `client.cloudflare_token`. Valores criptografados com Fernet, descriptografados on-read no service layer.
- **D-08:** Endpoints protegidos alem de auth: CRUD de clientes, configuracoes, geracao de relatorios. Endpoints de leitura (dashboard, listas, scores) ficam sem rate limit individual.
- **D-09:** Threshold de 60 req/min por IP para endpoints sensiveis. Auth mantem limites atuais mais restritivos (login 5/15min, forgot 3/15min, reset 5/15min).
- **D-10:** slowapi ja configurado -- expandir rate limits nos decorators dos endpoints relevantes.
- **D-11:** CSP moderado: bloqueia scripts externos e iframes, permite inline styles (necessario para shadcn/ui e Radix). CSP relaxado em dev (Vite HMR), moderado em prod.
- **D-12:** Todos os headers HARD-01: CSP, HSTS, X-Frame-Options (DENY), X-Content-Type-Options (nosniff).

### Claude's Discretion
- Estrategia de migracao dos valores em texto plano existentes (Alembic migration vs startup auto-migration)
- Local de aplicacao dos security headers (middleware FastAPI vs outro mecanismo)
- Detalhes tecnicos da implementacao Fernet (campo types, encoding)
- Profundidade da validacao de inputs Pydantic (HARD-04) -- definir limites de tamanho e regex patterns conforme necessidade de cada endpoint
- Formato exato do registro de audit log (campos, indices)
- Estrategia de supressao de stack traces em producao (HARD-10)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope

</user_constraints>

<phase_requirements>

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| HARD-01 | Headers HTTP de seguranca em todas as respostas (CSP, HSTS, X-Frame-Options, X-Content-Type-Options) | SecurityHeadersMiddleware pattern; CSP must allow `'unsafe-inline'` for `style-src` due to shadcn/Radix |
| HARD-02 | Rate limiting em endpoints de autenticacao (max tentativas por IP/minuto) | Already implemented via slowapi decorators in `auth.py` (5/15min login, 3/15min forgot, 5/15min reset) |
| HARD-03 | Rate limiting em endpoints sensiveis (API, admin) | Expand slowapi `@limiter.limit("60/minute")` to client CRUD, configs, reports, scans |
| HARD-04 | Validacao de entradas com limites de tamanho e padroes regex nos modelos Pydantic | Use Pydantic v2 `Field(max_length=, pattern=)` and `constr()` in schemas |
| HARD-05 | Log de auditoria estruturado (usuario, IP, acao, timestamp) | New `audit_logs` table + helper function; Celery Beat cleanup at 90 days |
| HARD-06 | Aplicacao recusa iniciar se SECRET_KEY nao configurada ou for default | Startup validator in `config.py` checking against known default values |
| HARD-07 | Credenciais criptografadas at-rest com Fernet | Fernet encrypt/decrypt in service layer; `api_key` needs hash+encrypt dual approach for SQL lookups |
| HARD-08 | Sessoes invalidadas quando operador reseta senha | Add `delete_all_by_user_id()` to SessionRepo, call from `reset_password()` |
| HARD-09 | JWT usa PyJWT em vez de python-jose | Drop-in replacement: `import jwt` instead of `from jose import jwt`; `jwt.PyJWTError` instead of `JWTError` |
| HARD-10 | Respostas de erro em producao nao expoe stack traces | Global exception handler on `app` returning generic 500 message; log full traceback server-side |

</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| cryptography (Fernet) | 46.0.x (installed: 46.0.5) | At-rest encryption of api_key and cloudflare_token | Already a dependency via python-jose; Fernet is the standard symmetric encryption recipe in Python |
| PyJWT | 2.12.1 | JWT token encoding/decoding (replaces python-jose) | Actively maintained; python-jose abandoned since 2021; FastAPI docs updated to recommend PyJWT |
| slowapi | 0.1.9 (installed) | Rate limiting per endpoint via decorators | Already in use for auth endpoints; expand to additional routes |
| pydantic | 2.11.x (installed) | Input validation with Field constraints | Already used for all request schemas; add max_length/pattern constraints |
| SQLAlchemy | 2.0.x (installed) | AuditLog model and encryption column handling | Already the ORM; add new model for audit_logs table |
| Alembic | 1.15.x (installed) | Database migration for new tables and columns | Already managing migrations (5 existing); add migration 006 |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| starlette | (bundled with FastAPI) | BaseHTTPMiddleware for security headers | Custom middleware for response headers |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Custom middleware | Secweb / secure.py | External libraries add dependency for ~30 lines of custom middleware; not worth it |
| Fernet | AES-GCM directly | Fernet wraps AES-CBC+HMAC with simple API; AES-GCM is lower-level with more error surface |
| Helper function audit | Middleware-based audit | Middleware logs ALL requests; we only want mutating actions (D-02), making per-endpoint calls cleaner |

**Installation:**
```bash
pip install PyJWT>=2.12.1
# cryptography already installed (dependency of python-jose)
# Remove python-jose after migration
pip uninstall python-jose
```

**Version verification:** PyJWT 2.12.1 confirmed as latest via `pip index versions PyJWT`. cryptography 46.0.5 installed (46.0.6 available, minor patch).

## Architecture Patterns

### Recommended Changes to Project Structure
```
backend/app/
├── middleware/
│   └── security_headers.py   # NEW: SecurityHeadersMiddleware
├── utils/
│   ├── security.py            # EXISTING: add encryption helpers
│   └── audit.py               # NEW: audit log helper function
├── models/
│   └── audit_log.py           # NEW: AuditLog model
├── repositories/
│   └── audit_repo.py          # NEW: AuditLog repository
├── config.py                  # MODIFY: add ENCRYPTION_KEY, startup validation
├── main.py                    # MODIFY: add middleware, exception handler
└── services/
    ├── auth_service.py        # MODIFY: PyJWT migration + session invalidation
    └── encryption_service.py  # NEW: Fernet encrypt/decrypt service
```

### Pattern 1: Security Headers Middleware
**What:** A Starlette middleware that adds security headers to every HTTP response.
**When to use:** All responses from the FastAPI app.
**Example:**
```python
# Source: Starlette docs + FastAPI middleware patterns
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "  # Required for shadcn/Radix
            "img-src 'self' data:; "
            "font-src 'self'; "
            "frame-ancestors 'none'"
        )
        return response
```

### Pattern 2: Fernet Encryption Service
**What:** Centralized encrypt/decrypt functions using Fernet symmetric encryption.
**When to use:** Encrypting/decrypting `api_key` and `cloudflare_token` values.
**Example:**
```python
# Source: cryptography.io/en/latest/fernet/
from cryptography.fernet import Fernet, InvalidToken
from app.config import settings

_fernet = None

def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(settings.ENCRYPTION_KEY.encode())
    return _fernet

def encrypt_value(plaintext: str) -> str:
    """Encrypt a string value. Returns base64-encoded ciphertext."""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")

def decrypt_value(ciphertext: str) -> str:
    """Decrypt a Fernet token. Returns plaintext string."""
    return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
```

### Pattern 3: Audit Log Helper
**What:** A helper function called from endpoints to record audit entries.
**When to use:** After each mutating action (create, update, delete client; resolve alert; generate report; login/logout).
**Example:**
```python
# Audit helper function called from endpoint handlers
async def record_audit(
    session: AsyncSession,
    user_id: int,
    action: str,
    resource_type: str,
    resource_id: int | None,
    ip_address: str,
    details: dict | None = None,
) -> None:
    audit = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        details=details,
    )
    session.add(audit)
    # Committed as part of endpoint's transaction
```

### Pattern 4: PyJWT Drop-in Replacement
**What:** Replace python-jose imports with PyJWT equivalents.
**When to use:** In `auth_service.py` -- the only file using JWT.
**Example:**
```python
# BEFORE (python-jose):
from jose import jwt, JWTError
token = jwt.encode(payload, secret, algorithm="HS256")
payload = jwt.decode(token, secret, algorithms=["HS256"])

# AFTER (PyJWT):
import jwt
from jwt import InvalidTokenError
token = jwt.encode(payload, secret, algorithm="HS256")
payload = jwt.decode(token, secret, algorithms=["HS256"])
```

### Pattern 5: Global Exception Handler for Production
**What:** Catch unhandled exceptions, log full traceback, return generic 500 response.
**When to use:** Register on the FastAPI app for all unhandled exceptions.
**Example:**
```python
# Source: FastAPI docs - Handling Errors
import logging
import traceback
from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(
        "Unhandled exception: %s\n%s",
        str(exc),
        traceback.format_exc(),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )

# In main.py:
app.add_exception_handler(Exception, generic_exception_handler)
```

### Anti-Patterns to Avoid
- **Encrypting lookup keys without an index:** Fernet-encrypting `api_key` without a hash column makes `WHERE api_key = ?` impossible. Must store a hash for lookup.
- **Middleware-based audit logging for all requests:** Violates D-02 (only mutating actions). Use explicit helper calls from specific endpoints.
- **Hardcoding CSP in a single string:** Makes it hard to adjust per environment. Use a configurable approach (dev relaxed, prod strict).
- **Catching JWTError after PyJWT migration:** PyJWT uses `InvalidTokenError`, not `JWTError`. A silent import failure would cause unhandled exceptions.
- **Encrypting then using unique index:** Fernet produces different ciphertext each time for the same input (random IV). Cannot use unique constraint on encrypted columns.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Symmetric encryption | Custom AES implementation | `cryptography.fernet.Fernet` | Handles IV, padding, HMAC authentication automatically |
| Rate limiting | Custom request counter middleware | `slowapi` (already installed) | Handles key extraction, storage backends, header injection |
| Password hashing | Custom bcrypt calls | `pwdlib` (already installed) | Already in use; consistent approach |
| JWT tokens | Custom token format | `PyJWT` | Standard JWT format; interoperable with CF Access in Phase 6 |
| Security headers | Manual header setting per response | Starlette middleware | Applied uniformly to all responses |

**Key insight:** The `cryptography` library is already installed as a dependency of `python-jose`. After migrating to PyJWT, `python-jose` can be removed, but `cryptography` stays for Fernet.

## Critical Architecture Decision: api_key Encryption

**Problem:** The `api_key` field serves dual purposes:
1. **Lookup key** in `log_ingest.py`: `SELECT ... WHERE client.api_key = :incoming_key`
2. **Stored credential** that should be encrypted at rest

Fernet encryption is non-deterministic (random IV per encryption), so the same plaintext produces different ciphertexts. This means you cannot do SQL `WHERE encrypted_column = encrypt(input)`.

**Recommended approach -- Hash + Encrypt dual column:**

| Column | Type | Purpose |
|--------|------|---------|
| `api_key_hash` | `String(64)` | SHA-256 hash of the plaintext API key for lookup (indexed, unique) |
| `api_key_encrypted` | `Text` | Fernet-encrypted plaintext API key (for display/return to operator) |

- On **generate/regenerate**: hash the key with SHA-256, encrypt with Fernet, store both
- On **lookup** (log_ingest): hash the incoming `X-Api-Key` header, query `WHERE api_key_hash = :hashed_key`
- On **display** (client response): decrypt `api_key_encrypted` with Fernet
- On **truthiness check** (dashboard): check `api_key_hash IS NOT NULL`

**For `cloudflare_token`:** Simpler -- only needs encrypt/decrypt since it's never used as a lookup key. Replace the `cloudflare_token` column with `cloudflare_token_encrypted` (Text type), decrypt on read in service layer.

**Migration strategy (Claude's discretion -- recommendation):** Use Alembic migration to:
1. Add new columns (`api_key_hash`, `api_key_encrypted`, `cloudflare_token_encrypted`)
2. Run data migration step that encrypts existing plaintext values
3. Drop old columns (`api_key`, `cloudflare_token`)

This is preferred over startup auto-migration because:
- It's auditable and reversible (Alembic downgrade)
- It runs once, not on every startup
- It follows the established migration pattern (5 existing Alembic migrations)

## Common Pitfalls

### Pitfall 1: Fernet Key Format
**What goes wrong:** `Fernet(key)` expects a URL-safe base64-encoded 32-byte key. Passing a random string or hex key causes `ValueError`.
**Why it happens:** Developers generate keys with `secrets.token_hex()` instead of `Fernet.generate_key()`.
**How to avoid:** Always use `Fernet.generate_key()` for key generation. Document this in `.env.example`.
**Warning signs:** `ValueError: Fernet key must be 32 url-safe base64-encoded bytes` at startup.

### Pitfall 2: Fernet Ciphertext Size
**What goes wrong:** Fernet ciphertext is larger than the plaintext input. A 64-char API key encrypted with Fernet produces ~150+ char output.
**Why it happens:** Fernet adds IV (16 bytes), HMAC (32 bytes), timestamp, and base64 encoding overhead.
**How to avoid:** Use `Text` column type instead of `String(255)` for encrypted values. Never apply max_length constraints on encrypted columns.
**Warning signs:** SQLAlchemy data truncation errors on INSERT.

### Pitfall 3: CSP Breaking shadcn/Radix Components
**What goes wrong:** Dropdown menus, tooltips, scroll areas, and other Radix primitives stop rendering.
**Why it happens:** Radix UI injects inline styles via JavaScript. A strict CSP without `'unsafe-inline'` in `style-src` blocks these.
**How to avoid:** Use `style-src 'self' 'unsafe-inline'` in CSP. This is a known Radix limitation (GitHub issue #2057).
**Warning signs:** Console errors: "Refused to apply inline style because it violates CSP directive."

### Pitfall 4: PyJWT Returns String, python-jose Returns String
**What goes wrong:** Assuming API differences that don't exist for basic HS256 usage.
**Why it happens:** Over-reading migration guides that focus on RSA/JWK edge cases.
**How to avoid:** For HS256 (the only algorithm used in this codebase), PyJWT is a true drop-in. Only change: `from jose import jwt, JWTError` becomes `import jwt` and `from jwt import InvalidTokenError`.
**Warning signs:** N/A -- this is a simplicity reminder.

### Pitfall 5: Rate Limiting Requires `request: Request` Parameter
**What goes wrong:** slowapi silently fails to apply rate limiting if the endpoint function does not have a `request: Request` parameter.
**Why it happens:** slowapi needs the Request object to extract the client IP.
**How to avoid:** Ensure every rate-limited endpoint has `request: Request` as a parameter. Several endpoints in `clients.py` and `reports.py` currently lack this parameter.
**Warning signs:** Rate limits not being applied despite decorator being present.

### Pitfall 6: HSTS in Development
**What goes wrong:** HSTS header on localhost forces browser to use HTTPS, breaking dev workflow.
**Why it happens:** HSTS is added unconditionally by middleware.
**How to avoid:** Only add HSTS header when `settings.BACKEND_URL` does not start with `http://localhost`. Similar pattern already used for cookie `secure` flag in `auth.py:49`.
**Warning signs:** Browser refuses to load `http://localhost:5173` after testing with HSTS headers.

### Pitfall 7: Exception Handler Ordering
**What goes wrong:** Custom exception handler catches FastAPI's own `HTTPException`, replacing structured 4xx errors with generic 500.
**Why it happens:** `Exception` handler catches everything including `HTTPException`.
**How to avoid:** Only register handler for `Exception` (catches unhandled), FastAPI's built-in HTTPException handler takes priority because it's more specific. Verify by testing 401/404 responses.
**Warning signs:** Login returning 500 instead of 401 on invalid credentials.

### Pitfall 8: Audit Log in Same Transaction
**What goes wrong:** Audit log insert fails, rolling back the actual business operation.
**Why it happens:** Audit log is in the same DB transaction as the business operation.
**How to avoid:** This is actually the desired behavior -- if the audit log fails, the operation should fail too (audit trail integrity). But keep audit log inserts simple and unlikely to fail.
**Warning signs:** N/A -- this is by design per D-01.

## Code Examples

### Startup Validation (HARD-06 + D-06)
```python
# In config.py - add after Settings class definition
import sys
import os

_DEFAULT_SECRET_KEYS = {
    "change-me-in-production-use-secrets-token-urlsafe-32",
    "dev-secret-key-change-in-production-32chars",
}

def _validate_production_config():
    """Refuse to start in production with insecure configuration."""
    is_prod = not settings.BACKEND_URL.startswith("http://localhost")

    if is_prod:
        if settings.SECRET_KEY in _DEFAULT_SECRET_KEYS:
            print("FATAL: SECRET_KEY is set to a default value. Set a secure SECRET_KEY for production.", file=sys.stderr)
            sys.exit(1)

        if not getattr(settings, 'ENCRYPTION_KEY', None):
            print("FATAL: ENCRYPTION_KEY is not set. Generate one with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"", file=sys.stderr)
            sys.exit(1)

settings = Settings()
_validate_production_config()
```

### AuditLog Model
```python
# backend/app/models/audit_log.py
import datetime
from sqlalchemy import String, Integer, JSON, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    action: Mapped[str] = mapped_column(String(50))  # "create", "update", "delete", "login", "logout"
    resource_type: Mapped[str] = mapped_column(String(50))  # "client", "alert", "report", "config", "session"
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45))  # IPv6 max length
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        server_default=func.now(), index=True
    )
```

### Session Invalidation on Password Reset (HARD-08)
```python
# In session_repo.py -- add method:
async def delete_all_by_user_id(self, user_id: int) -> int:
    result = await self.session.execute(
        delete(Session).where(Session.user_id == user_id)
    )
    await self.session.commit()
    return result.rowcount

# In auth_service.py reset_password() -- add after password update:
await self.session_repo.delete_all_by_user_id(user_id)
```

### Endpoints Needing Rate Limiting (HARD-03, per D-08/D-09)
```python
# Endpoints to add @limiter.limit("60/minute") decorator:
# All need `request: Request` parameter added if missing

# clients.py:
#   POST   /api/clients/              (create_client) -- NEEDS request param
#   PUT    /api/clients/{id}          (update_client) -- NEEDS request param
#   DELETE /api/clients/{id}          (delete_client) -- NEEDS request param
#   POST   /api/clients/{id}/api-key  (generate_api_key) -- NEEDS request param
#   POST   /api/clients/{id}/api-key/regenerate -- NEEDS request param
#   POST   /api/clients/{id}/cloudflare/validate -- NEEDS request param
#   DELETE /api/clients/{id}/cloudflare -- NEEDS request param
#   PUT    /api/clients/{id}/countries -- NEEDS request param

# settings.py:
#   PUT    /api/settings/             (update_operator_settings) -- NEEDS request param
#   POST   /api/settings/telegram-test -- NEEDS request param

# reports.py:
#   POST   /api/reports/              (create_report)  -- NEEDS request param
#   PATCH  /api/reports/{id}          (update_report)  -- NEEDS request param
#   DELETE /api/reports/{id}          (delete_report)  -- NEEDS request param

# alerts.py:
#   PATCH  /api/alerts/{id}           (update_alert)   -- NEEDS request param
#   DELETE /api/alerts/{id}           (delete_alert)    -- NEEDS request param
#   POST   /api/alerts/bulk-delete    (bulk_delete)     -- NEEDS request param

# monitors.py:
#   PUT    /api/monitors/config/{id}  (update_monitor_config) -- NEEDS request param
#   POST   /api/monitors/scan-all/{id} -- NEEDS request param
#   POST   /api/monitors/cve/scan/{id} -- NEEDS request param
```

### Pydantic Input Validation Hardening (HARD-04)
```python
# Example constraints for client schemas:
from pydantic import BaseModel, EmailStr, Field

class ClientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    contact_email: EmailStr
    domains: list[DomainCreate] = Field(default=[], max_length=50)
    endpoints: list[EndpointCreate] = Field(default=[], max_length=100)

class DomainCreate(BaseModel):
    domain: str = Field(min_length=1, max_length=255, pattern=r'^[a-zA-Z0-9]([a-zA-Z0-9-]*\.)+[a-zA-Z]{2,}$')

class EndpointCreate(BaseModel):
    url: str = Field(min_length=1, max_length=2048, pattern=r'^https?://')

# Auth schemas:
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class ResetPasswordRequest(BaseModel):
    token: str = Field(max_length=1024)
    new_password: str = Field(min_length=8, max_length=128)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| python-jose for JWT | PyJWT (actively maintained) | python-jose abandoned ~2021; FastAPI docs updated 2024 | Must migrate; python-jose has unpatched vulnerabilities |
| No CSP headers | CSP + HSTS + X-Frame-Options + X-Content-Type-Options as standard | Always been standard; enforcement increasing | Required for production security |
| Plaintext credentials in DB | Encrypt at rest with Fernet | Standard practice | Required for client data protection |
| Stack traces in error responses | Generic error messages + server-side logging | Always been best practice | Required for production |

**Deprecated/outdated:**
- `python-jose` (3.5.0 installed): Last release 2021. Wrapper around PyJWT. Remove after migration.
- `regex` parameter in Pydantic v1: Renamed to `pattern` in Pydantic v2. Already using v2.

## Open Questions

1. **Fernet Key Rotation Strategy**
   - What we know: `MultiFernet` supports key rotation by trying decryption with multiple keys in order
   - What's unclear: Whether key rotation is needed for v2.0 or can be deferred
   - Recommendation: Defer to future milestone. Single key is sufficient for launch. Document MultiFernet as upgrade path.

2. **CSP Nonce for shadcn/Radix**
   - What we know: Radix primitives inject inline styles; Base UI (future Radix evolution) will support nonces
   - What's unclear: Timeline for Radix CSP-safe primitives
   - Recommendation: Use `'unsafe-inline'` for `style-src` only. This is the current community standard for shadcn/Radix apps. Do NOT use `'unsafe-inline'` for `script-src`.

3. **Audit Log Cleanup Implementation**
   - What we know: D-04 specifies 90-day retention via Celery Beat. `LOG_RETENTION_DAYS` already exists as a config value. `purge-old-logs-daily` task already exists for access logs.
   - What's unclear: Whether to add a separate Celery task or extend the existing `purge_old_logs` task
   - Recommendation: Add a new dedicated `purge-old-audit-logs` Celery Beat task to keep concerns separated. Reuse `LOG_RETENTION_DAYS` config value.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 0.26.0 |
| Config file | `backend/pyproject.toml` ([tool.pytest.ini_options]) |
| Quick run command | `cd backend && python -m pytest tests/ -x --timeout=30` |
| Full suite command | `cd backend && python -m pytest tests/ --timeout=30` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| HARD-01 | Security headers present on all responses | integration | `pytest tests/test_security_headers.py -x` | Wave 0 |
| HARD-02 | Auth rate limiting blocks excess attempts | integration | `pytest tests/test_auth.py::test_login_rate_limit -x` | Existing |
| HARD-03 | Sensitive endpoints rate-limited at 60/min | integration | `pytest tests/test_rate_limiting.py -x` | Wave 0 |
| HARD-04 | Input validation rejects oversized/malformed data | unit | `pytest tests/test_input_validation.py -x` | Wave 0 |
| HARD-05 | Mutating actions create audit log entries | integration | `pytest tests/test_audit_log.py -x` | Wave 0 |
| HARD-06 | App refuses to start with default SECRET_KEY in prod | unit | `pytest tests/test_config_validation.py -x` | Wave 0 |
| HARD-07 | Credentials encrypted at rest; decrypted on read | unit + integration | `pytest tests/test_encryption.py -x` | Wave 0 |
| HARD-08 | Password reset invalidates all sessions | integration | `pytest tests/test_auth.py::test_password_reset_invalidates_sessions -x` | Wave 0 |
| HARD-09 | JWT uses PyJWT (import check + functional) | unit | `pytest tests/test_auth.py::test_jwt_pyjwt -x` | Wave 0 |
| HARD-10 | Unhandled exceptions return generic 500 in prod | integration | `pytest tests/test_error_handling.py -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/ -x --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ --timeout=30`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_security_headers.py` -- covers HARD-01
- [ ] `tests/test_rate_limiting.py` -- covers HARD-03
- [ ] `tests/test_input_validation.py` -- covers HARD-04
- [ ] `tests/test_audit_log.py` -- covers HARD-05
- [ ] `tests/test_config_validation.py` -- covers HARD-06
- [ ] `tests/test_encryption.py` -- covers HARD-07
- [ ] `tests/test_error_handling.py` -- covers HARD-10
- [ ] Additional test functions in existing `tests/test_auth.py` -- covers HARD-08, HARD-09

## Sources

### Primary (HIGH confidence)
- [cryptography.io/en/latest/fernet/](https://cryptography.io/en/latest/fernet/) -- Fernet API, key generation, encrypt/decrypt methods, MultiFernet rotation
- [PyJWT 2.12.1 on PyPI](https://pypi.org/project/PyJWT/) -- Latest version, confirmed via pip index
- [jpadilla/pyjwt#942](https://github.com/jpadilla/pyjwt/issues/942) -- python-jose to PyJWT migration guide: import changes, exception mapping
- [FastAPI docs - Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/) -- Exception handler registration pattern
- [FastAPI docs - Middleware](https://fastapi.tiangolo.com/tutorial/middleware/) -- Starlette middleware integration
- [Starlette middleware docs](https://starlette.dev/middleware/) -- BaseHTTPMiddleware dispatch pattern
- [Pydantic v2 Fields docs](https://docs.pydantic.dev/2.0/usage/fields/) -- Field(max_length=, pattern=) constraints

### Secondary (MEDIUM confidence)
- [shadcn-ui/ui#4901](https://github.com/shadcn-ui/ui/discussions/4901) -- CSP + inline styles issue with shadcn components
- [radix-ui/primitives#2057](https://github.com/radix-ui/primitives/issues/2057) -- Radix inline styles require `'unsafe-inline'` in CSP
- [fastapi/fastapi#11345](https://github.com/fastapi/fastapi/discussions/11345) -- Community discussion confirming python-jose abandonment
- [slowapi GitHub](https://github.com/laurentS/slowapi) -- Decorator pattern, Request parameter requirement

### Tertiary (LOW confidence)
- None -- all findings verified with primary or secondary sources

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All libraries already in use or well-documented; versions verified against pip index
- Architecture: HIGH - Patterns based on existing codebase conventions; Fernet API verified with official docs
- Pitfalls: HIGH - CSP/Radix issue confirmed via GitHub issues; Fernet key format from official docs; rate limiter Request requirement from slowapi source

**Research date:** 2026-03-26
**Valid until:** 2026-04-26 (stable security domain; libraries change slowly)
