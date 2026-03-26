# Phase 6: Infrastructure - Research

**Researched:** 2026-03-26
**Domain:** Production infrastructure (Supabase, Cloudflare Tunnel/Access, Docker Compose, Alembic migrations)
**Confidence:** HIGH

## Summary

Phase 6 migrates Cyphron from a development-oriented Docker Compose stack (local Postgres, exposed ports) to a production infrastructure with zero-trust access (Cloudflare Tunnel + Access), a managed database (Supabase), and no inbound ports exposed. The phase also extends the Client model with email/status fields for downstream phases.

The technical stack is well-understood: cloudflared runs as a Docker container connecting outbound to Cloudflare's edge, nginx serves as internal reverse proxy (no host-exposed ports), backend validates CF Access JWTs using PyJWT (already installed with RS256 support), and Supabase connects via session pooler (port 5432, IPv4-compatible) to avoid asyncpg prepared statement issues. The Alembic migration chain is at revision 007; this phase adds revision 008 for Client model changes.

**Primary recommendation:** Structure implementation in three logical groups -- (1) Supabase migration + pool tuning + Alembic entrypoint, (2) Cloudflare Tunnel/Access/JWT middleware + rate limiting, (3) Client model extension. Keep dev compose untouched throughout.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** cloudflared roda como container no `docker-compose.prod.yml`, sem portas inbound. Conecta para fora (Cloudflare) e roteia trafego para nginx interno.
- **D-02:** nginx continua no compose de prod, mas sem `ports:` expostos ao host -- fica so na rede `internal`. cloudflared aponta para `nginx:80`.
- **D-03:** nginx roteia `/api/*` para `backend:8000` e `/*` para o build React estatico (arquivos em `/usr/share/nginx/html` dentro do container).
- **D-04:** Portas 80/443 do nginx sao removidas do `ports:` no compose de prod (mantidas apenas na rede Docker interna).
- **D-05:** Backend valida JWT do CF Access em todas as requests. Unico path isento: `/health` (usado pelo Docker healthcheck).
- **D-06:** Nao e necessario Service Token nem path bypass adicional para log ingest -- o Celery worker puxa dados da API do Cloudflare diretamente (sem webhook externo passando pelo Tunnel).
- **D-07:** PyJWT ja migrado na Fase 5 (RS256) -- reutilizar para validar o JWT do CF Access. CF Access usa RS256 com chaves publicas disponiveis via URL do certs endpoint.
- **D-08:** `limiter.py` atualizado para usar `CF-Connecting-IP` como chave quando o header estiver presente, com fallback para `get_remote_address`. Isso cobre INFRA-06 sem quebrar o ambiente de dev.
- **D-09:** Supabase conexao direta (port 5432, session mode) -- ja decidido no STATE.md para evitar erros de prepared statements do asyncpg.
- **D-10:** `docker-compose.prod.yml` remove o servico `postgres` local. `DATABASE_URL` no `.env.production` aponta para Supabase.
- **D-11:** Redis continua como container interno (sem managed alternative) -- sem portas expostas ao host.
- **D-12:** Backend ganha `entrypoint.sh` que executa `alembic upgrade head` automaticamente antes de subir o uvicorn. Migrations rodam no `docker compose up` sem intervencao manual.
- **D-13:** Dockerfile do backend atualizado para usar `entrypoint.sh` como CMD/ENTRYPOINT em vez de chamar uvicorn diretamente.
- **D-14:** `docker-compose.yml` (dev) permanece inalterado -- postgres local continua rodando para desenvolvimento.
- **D-15:** `contact_email` renomeado para `email` via migration Alembic. Uma unica fonte de verdade para o endereco do cliente.
- **D-16:** Novos campos adicionados ao modelo `Client`: `email_alerts_enabled: bool` (default False), `email_report_enabled: bool` (default False), `setup_status: str` enum `pending | active | suspended` (default `pending`).
- **D-17:** `setup_status` valores: pending (recem cadastrado), active (monitoramento ativo), suspended (pausado).

### Claude's Discretion
- Formato exato do `entrypoint.sh` e tratamento de erros na migration
- Config do cloudflared (arquivo `config.yml` ou variaveis de ambiente no container)
- Middleware FastAPI para validacao do CF Access JWT (path onde e adicionado, ordem de middleware)
- Estrutura do `.env.production.example` atualizada com variaveis do CF Access (CF_AUD_TAG)
- nginx config interno (upstream, proxy_pass, headers)
- Tipo SQLAlchemy para `setup_status` (String com check constraint ou Enum)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INFRA-01 | Banco de dados migrado para Supabase com conexao direta (port 5432) e backups automaticos | Supabase session pooler (port 5432) supports IPv4, asyncpg compatible; pool_recycle/pool_pre_ping for WAN stability |
| INFRA-02 | Celery workers conectam ao Supabase com pool_recycle e pool_pre_ping para estabilidade WAN | database_sync.py already has pool_pre_ping; add pool_recycle=1800; database.py async engine needs same |
| INFRA-03 | Cloudflare Tunnel configurado via container cloudflared no Docker Compose sem portas inbound | cloudflare/cloudflared image with TUNNEL_TOKEN env var; `tunnel run` command |
| INFRA-04 | Cloudflare Access protege o dashboard com autenticacao zero-trust (email OTP) | CF Access configured via Zero Trust dashboard; backend validates JWT server-side |
| INFRA-05 | Backend valida JWT do Cloudflare Access server-side em todas as requests (exceto paths isentos) | PyJWT 2.12.1 + cryptography already installed; RS256 with certs endpoint; Cf-Access-Jwt-Assertion header |
| INFRA-06 | Rate limiting usa CF-Connecting-IP como chave quando atras do Tunnel | slowapi key_func accepts custom callable; Request.headers.get("CF-Connecting-IP") with fallback |
| INFRA-07 | Docker Compose de producao nao expoe portas de Postgres, Redis ou backend | Remove postgres service, remove nginx ports, redis already internal-only |
| INFRA-08 | Modelo Client estendido com campos email, email_alerts_enabled, email_report_enabled, setup_status | Alembic op.alter_column(new_column_name) for rename; op.add_column for new fields |
</phase_requirements>

## Standard Stack

### Core (already installed -- no new dependencies)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| PyJWT | 2.12.1 | CF Access JWT validation (RS256) | Already in requirements.txt; RSAAlgorithm verified available |
| cryptography | 46.0.5 | RSA key operations for PyJWT | Already installed as dependency of Fernet (HARD-07) |
| SQLAlchemy | 2.0.48 | ORM, async engine, pool config | Already core ORM; pool_recycle/pool_pre_ping supported |
| Alembic | 1.18.4 | Database migrations | Already configured with async env.py |
| slowapi | 0.1.9 | Rate limiting with custom key_func | Already used; key_func parameter accepts callable |
| asyncpg | 0.30.0+ | Async PostgreSQL driver | Already core driver; works with Supabase session pooler (port 5432) |
| psycopg | 3.3.3+ | Sync PostgreSQL driver (Celery) | Already used by database_sync.py for workers |
| httpx | 0.28.1+ | Fetch CF Access public keys | Already installed; used by cloudflare_monitor and fingerprint_service |

### Infrastructure (Docker images)

| Image | Tag | Purpose | Notes |
|-------|-----|---------|-------|
| cloudflare/cloudflared | latest | Cloudflare Tunnel connector | Official image; `tunnel run` with TUNNEL_TOKEN env var |
| nginx | 1.27-alpine | Internal reverse proxy | Already used in frontend Dockerfile Stage 2 |
| redis | 7-alpine | Task queue broker | Already in compose; no changes except removing host ports |

### No New pip Dependencies

This phase does NOT add any new Python packages. All required libraries (PyJWT, cryptography, httpx, SQLAlchemy, Alembic) are already installed.

## Architecture Patterns

### Production Docker Compose Topology

```
Internet -> Cloudflare Edge (CF Access auth) -> Cloudflare Tunnel
    -> cloudflared container (outbound only, no inbound ports)
        -> nginx:80 (internal Docker network only)
            -> /api/* -> backend:8000
            -> /*     -> React static files

backend -> Supabase (port 5432, WAN, session pooler)
backend -> redis:6379 (internal Docker network)
celery-worker -> Supabase (port 5432, WAN, session pooler)
celery-worker -> redis:6379 (internal Docker network)
```

### Pattern 1: CF Access JWT Middleware

**What:** FastAPI middleware that validates the `Cf-Access-Jwt-Assertion` header on every request, exempting only health check paths.

**When to use:** Every incoming HTTP request in production behind Cloudflare Access.

**Implementation approach:**
```python
# backend/app/middleware/cf_access.py
import json
import logging
import jwt
import httpx
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from app.config import settings

logger = logging.getLogger(__name__)

# Cache public keys in memory (refresh on key rotation failure)
_cached_public_keys = []

EXEMPT_PATHS = {"/", "/health"}  # Docker healthcheck

def _get_public_keys():
    """Fetch CF Access public keys from certs endpoint."""
    global _cached_public_keys
    certs_url = f"{settings.CF_TEAM_DOMAIN}/cdn-cgi/access/certs"
    resp = httpx.get(certs_url, timeout=10)
    resp.raise_for_status()
    jwk_set = resp.json()
    keys = []
    for key_dict in jwk_set["keys"]:
        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key_dict))
        keys.append(public_key)
    _cached_public_keys = keys
    return keys

class CloudflareAccessMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Skip validation in dev or for exempt paths
        if not settings.CF_AUD_TAG or request.url.path in EXEMPT_PATHS:
            return await call_next(request)

        token = request.headers.get("Cf-Access-Jwt-Assertion", "")
        if not token:
            # Also check cookie (browser requests)
            token = request.cookies.get("CF_Authorization", "")
        if not token:
            return JSONResponse(status_code=403, content={"detail": "Missing CF Access token"})

        keys = _cached_public_keys or _get_public_keys()
        for key in keys:
            try:
                jwt.decode(token, key=key, audience=settings.CF_AUD_TAG, algorithms=["RS256"])
                return await call_next(request)
            except jwt.ExpiredSignatureError:
                return JSONResponse(status_code=401, content={"detail": "Token expired"})
            except jwt.InvalidTokenError:
                continue

        # Keys may have rotated -- refresh once and retry
        keys = _get_public_keys()
        for key in keys:
            try:
                jwt.decode(token, key=key, audience=settings.CF_AUD_TAG, algorithms=["RS256"])
                return await call_next(request)
            except jwt.InvalidTokenError:
                continue

        return JSONResponse(status_code=403, content={"detail": "Invalid CF Access token"})
```

**Source:** [Cloudflare Access JWT validation docs](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/) and [FastAPI tutorial](https://developers.cloudflare.com/cloudflare-one/tutorials/fastapi/)

### Pattern 2: Custom Rate Limiter Key Function

**What:** slowapi key_func that prefers CF-Connecting-IP header over Docker internal IP.

**Implementation:**
```python
# backend/app/limiter.py
from starlette.requests import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

def _get_real_ip(request: Request) -> str:
    """Use CF-Connecting-IP when behind Cloudflare, fallback to remote address."""
    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_ip:
        return cf_ip
    return get_remote_address(request)

limiter = Limiter(key_func=_get_real_ip)
```

### Pattern 3: Entrypoint with Alembic Migration

**What:** Shell script that runs migrations before starting uvicorn.

**Implementation:**
```bash
#!/bin/sh
set -e

echo "Running database migrations..."
alembic upgrade head

echo "Starting uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

**Key detail:** Use `exec` to replace the shell process with uvicorn (proper signal handling). The `set -e` ensures the container fails fast if migrations error.

### Pattern 4: SQLAlchemy Pool Configuration for WAN

**What:** Adding pool_recycle to both async and sync engines for Supabase WAN stability.

**Current state:**
- `database.py` (async): has `pool_pre_ping=True`, missing `pool_recycle`
- `database_sync.py` (sync/Celery): has `pool_pre_ping=True`, missing `pool_recycle`

**Fix:**
```python
# database.py
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=1800,  # Recycle connections every 30 minutes (WAN stability)
)

# database_sync.py
sync_engine = create_engine(
    SYNC_DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=1800,
)
```

**Source:** [SQLAlchemy Connection Pooling docs](https://docs.sqlalchemy.org/en/20/core/pooling.html)

### Middleware Registration Order in main.py

FastAPI middleware executes in LIFO order (last added = first to execute on request). Current order:
1. `CORSMiddleware` (added first)
2. `SecurityHeadersMiddleware` (added second)

For CF Access, the recommended order (in `add_middleware` call sequence):
1. `CORSMiddleware` (first added = last to execute on request = processes response first)
2. `CloudflareAccessMiddleware` (second added = executes on request before SecurityHeaders)
3. `SecurityHeadersMiddleware` (third added = first to execute on request)

This means SecurityHeaders processes the request first, then CF Access validates the JWT, then CORS processes the response. This is correct because:
- SecurityHeaders should set headers on ALL responses (including 403 from CF Access)
- CF Access should block unauthenticated requests before they reach route handlers
- CORS needs to process the final response

### Anti-Patterns to Avoid
- **Exposing TUNNEL_TOKEN in docker-compose.yml:** Always use env_file or environment variable substitution from `.env.production`.
- **Using transaction pooler (port 6543) with asyncpg:** Breaks prepared statements. Session pooler (port 5432) is correct.
- **Hardcoding CF team domain or AUD tag:** These must be environment variables so dev mode works without CF Access.
- **Running Alembic with asyncpg URL:** Alembic env.py already handles this correctly (uses the async engine), but the entrypoint.sh must ensure DATABASE_URL is set before running.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JWT RS256 verification | Custom RSA signature validation | PyJWT `jwt.decode()` with `RSAAlgorithm.from_jwk()` | Key parsing, expiry checks, audience validation all built-in |
| JWK key fetching | Manual HTTP + JSON parsing | `httpx.get()` + `jwt.algorithms.RSAAlgorithm.from_jwk()` | Standard JWK format, PyJWT handles conversion |
| IP extraction for rate limiting | Custom header parsing chain | slowapi's `key_func` parameter with simple callable | Already handles Request object; one-line header check |
| Database connection pool management | Custom reconnect logic | SQLAlchemy `pool_pre_ping=True` + `pool_recycle=1800` | Engine handles reconnection, stale connection detection transparently |
| Cloudflare Tunnel routing | Custom reverse proxy | cloudflared container with `TUNNEL_TOKEN` | Official client handles reconnection, multiplexing, edge protocol |

**Key insight:** Every piece of this infrastructure relies on existing, well-documented configuration of tools already in the stack. No new libraries are needed.

## Common Pitfalls

### Pitfall 1: Health Check Path Mismatch
**What goes wrong:** The current health endpoint is `GET /` (returns `{"status": "ok"}`), but CONTEXT.md says `/health` is the exempt path. If the middleware exempts `/health` but Docker healthcheck hits `/`, the healthcheck will fail because CF Access JWT validation blocks it.
**Why it happens:** Naming assumption in discussion phase vs actual code.
**How to avoid:** Either (a) create a dedicated `/health` endpoint and update Docker healthcheck to use it, OR (b) exempt `/` in the CF Access middleware. Recommendation: Create `/health` as a dedicated endpoint (cleaner separation; `/` can return the dashboard in prod).
**Warning signs:** Docker container restart loops after deploying CF Access middleware.

### Pitfall 2: Alembic Runs with asyncpg URL Against Supabase
**What goes wrong:** Alembic env.py creates an async engine with `settings.DATABASE_URL`. In production, this URL points to Supabase WAN. If Supabase is unreachable during container startup, the migration fails and the container crashes.
**Why it happens:** WAN connections are less reliable than localhost.
**How to avoid:** The `set -e` in entrypoint.sh handles this correctly -- the container will fail fast and Docker's `restart: unless-stopped` will retry. Supabase session pooler is stable enough for this pattern. Do NOT add complex retry logic (CONTEXT.md says keep it simple).
**Warning signs:** Container restart loops on first deployment if Supabase project is not yet created.

### Pitfall 3: CF-Connecting-IP Header Forgery in Dev
**What goes wrong:** In development (no Cloudflare), any client can send a fake `CF-Connecting-IP` header to bypass rate limiting.
**Why it happens:** The rate limiter trusts the header unconditionally.
**How to avoid:** This is acceptable per D-08 -- the header is only trusted when present, and in dev there's no attack surface concern. In prod, Cloudflare strips and re-sets the header, preventing forgery. No code change needed.
**Warning signs:** None in prod; dev is intentionally permissive.

### Pitfall 4: Supabase Session Pooler vs Direct Connection (IPv4)
**What goes wrong:** Supabase direct connections default to IPv6. Hetzner VPS may only have IPv4 configured.
**Why it happens:** Supabase assigns IPv6 addresses by default.
**How to avoid:** Use Supabase **session pooler** connection string (format: `postgres://postgres.[ref]:[password]@aws-0-[region].pooler.supabase.com:5432/postgres`) which supports IPv4. This is still port 5432 and supports prepared statements, satisfying D-09. Alternatively, enable the Supabase IPv4 add-on for direct connections.
**Warning signs:** "could not translate host name" or connection timeout errors from the VPS.

### Pitfall 5: contact_email Rename Breaks Frontend
**What goes wrong:** Renaming `contact_email` to `email` in the backend model/schema changes the API response field name. Frontend TypeScript types, forms, and list components all reference `contact_email`.
**Why it happens:** Field rename touches many layers: model, schema, repo, API handler, tests, seeds, frontend types, frontend components.
**How to avoid:** The migration must be atomic across all layers. Update: (1) Alembic migration, (2) SQLAlchemy model, (3) Pydantic schemas, (4) Repository, (5) API handlers, (6) Frontend types, (7) Frontend components, (8) All test files, (9) Seed scripts. Use the grep output as checklist.
**Warning signs:** 422 Unprocessable Entity from Pydantic validation or TypeScript compile errors.

### Pitfall 6: CF Access Key Rotation (6-week cycle)
**What goes wrong:** Cloudflare rotates CF Access signing keys every 6 weeks. If the backend caches the public keys and never refreshes, JWT validation breaks after rotation.
**Why it happens:** Stale key cache.
**How to avoid:** The middleware pattern above handles this: try cached keys first, on failure refresh from certs endpoint and retry. Previous keys remain valid for 7 days post-rotation.
**Warning signs:** Sudden 403 errors for all users after weeks of working fine.

### Pitfall 7: nginx Not Forwarding CF Headers
**What goes wrong:** nginx strips or doesn't pass `Cf-Access-Jwt-Assertion`, `CF-Connecting-IP`, and `CF_Authorization` cookie to the backend.
**Why it happens:** Default nginx proxy_pass passes most headers, but CF-specific headers may need explicit `proxy_set_header` directives.
**How to avoid:** Add explicit header forwarding in the nginx config for the `/api/` location block. Note: nginx DOES forward most request headers by default via proxy_pass, but being explicit prevents surprises.
**Warning signs:** Backend receives empty CF headers; JWT validation fails even though CF Access is configured.

## Code Examples

### Alembic Migration 008: Client Model Extension (INFRA-08)

```python
"""Extend Client model: rename contact_email to email, add email preferences and setup_status (INFRA-08).

Revision ID: 008
Revises: 007
Create Date: 2026-03-26
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Rename contact_email -> email
    op.alter_column("clients", "contact_email", new_column_name="email")

    # Add new boolean fields with defaults
    op.add_column("clients", sa.Column("email_alerts_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("clients", sa.Column("email_report_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False))

    # setup_status as String with check constraint (not Python Enum -- simpler for Alembic)
    op.add_column("clients", sa.Column("setup_status", sa.String(20), server_default="pending", nullable=False))
    op.create_check_constraint(
        "ck_clients_setup_status",
        "clients",
        sa.column("setup_status").in_(["pending", "active", "suspended"]),
    )

def downgrade() -> None:
    op.drop_constraint("ck_clients_setup_status", "clients", type_="check")
    op.drop_column("clients", "setup_status")
    op.drop_column("clients", "email_report_enabled")
    op.drop_column("clients", "email_alerts_enabled")
    op.alter_column("clients", "email", new_column_name="contact_email")
```

**Source:** [Alembic Operation Reference](https://alembic.sqlalchemy.org/en/latest/ops.html)

### Docker Compose Production (updated)

```yaml
services:
  redis:
    image: redis:7-alpine
    restart: unless-stopped
    networks:
      - internal
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build: ./backend
    restart: unless-stopped
    env_file: .env.production
    environment:
      REDIS_URL: redis://redis:6379/0
    volumes:
      - reports:/app/reports
    networks:
      - internal
    depends_on:
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 5s
      retries: 3

  celery-worker:
    build: ./backend
    restart: unless-stopped
    command: celery -A app.celery_app worker --loglevel=info --concurrency=2
    env_file: .env.production
    environment:
      REDIS_URL: redis://redis:6379/0
    volumes:
      - reports:/app/reports
    networks:
      - internal
    depends_on:
      redis:
        condition: service_healthy

  celery-beat:
    build: ./backend
    restart: unless-stopped
    command: celery -A app.celery_app beat --loglevel=info
    env_file: .env.production
    environment:
      REDIS_URL: redis://redis:6379/0
    networks:
      - internal
    depends_on:
      redis:
        condition: service_healthy

  nginx:
    build: ./frontend
    restart: unless-stopped
    volumes:
      - ./nginx/nginx.prod.conf:/etc/nginx/conf.d/cyphron.conf:ro
    networks:
      - internal
    depends_on:
      - backend

  cloudflared:
    image: cloudflare/cloudflared:latest
    restart: unless-stopped
    command: tunnel run
    environment:
      TUNNEL_TOKEN: ${TUNNEL_TOKEN}
    networks:
      - internal
    depends_on:
      - nginx

volumes:
  reports:

networks:
  internal:
    driver: bridge
```

### nginx Production Config

```nginx
upstream backend {
    server backend:8000;
}

server {
    listen 80;
    server_name _;

    client_max_body_size 10m;

    location /api/ {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        # Pass Cloudflare headers to backend
        proxy_set_header CF-Connecting-IP $http_cf_connecting_ip;
        proxy_set_header Cf-Access-Jwt-Assertion $http_cf_access_jwt_assertion;
        proxy_read_timeout 120s;
    }

    location /health {
        proxy_pass http://backend;
        proxy_set_header Host $host;
    }

    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        root /usr/share/nginx/html;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

### Files Referencing contact_email (Rename Checklist)

Comprehensive grep results -- ALL these files must be updated when renaming to `email`:

**Backend Python:**
- `backend/app/models/client.py:14` -- SQLAlchemy model field
- `backend/app/schemas/client.py:32,39,47,61` -- Pydantic schemas (ClientCreate, ClientUpdate, ClientResponse, ClientListResponse)
- `backend/app/repositories/client_repo.py:16,75,76` -- Repository create/update
- `backend/app/api/clients.py:99` -- API handler list_clients mapping
- `backend/tests/conftest.py:119` -- sample_client fixture
- `backend/tests/test_clients.py:14,23` -- Client CRUD tests
- `backend/tests/test_audit_log.py:63,104` -- Audit log tests
- `backend/tests/test_input_validation.py:18,29,42,57,73,87,118` -- Input validation tests
- `backend/tests/test_log_ingest.py:40` -- Log ingest test
- `backend/tests/test_encryption.py:62,106` -- Encryption tests
- `backend/tests/test_monitor_service.py:63` -- Monitor service test
- `backend/tests/test_log_analyzer.py:30` -- Log analyzer test
- `backend/tests/test_rate_limiting.py:21,28` -- Rate limiting tests
- `backend/seeds/seed_monitor_data.py:34,52` -- Monitor data seed
- `backend/seeds/seed_sample_data.py:35,44,50,179` -- Sample data seed

**Frontend TypeScript:**
- `frontend/src/types/index.ts:31,43,51,58` -- Type definitions
- `frontend/src/components/features/clients/ClientForm.tsx:17,27,42,71,73,96,163,164,166,167` -- Form component
- `frontend/src/components/features/clients/ClientList.tsx:82` -- List component

**Note:** `backend/alembic/versions/001_initial_schema.py` references `contact_email` in the initial migration but does NOT need updating (it creates the original schema; the rename migration 008 handles the transition).

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| cloudflared config file + credentials JSON | TUNNEL_TOKEN env var (remotely managed) | 2023+ | Simpler Docker setup; tunnel config managed in CF dashboard |
| PostgreSQL local container for prod | Managed Supabase with session pooler | Project decision | Backups, scaling, no container management for DB |
| Certbot + exposed ports 80/443 | Cloudflare Tunnel (no inbound ports) | Project decision | Zero-trust architecture; no cert management needed |
| get_remote_address for rate limiting | CF-Connecting-IP header extraction | When behind CF Tunnel | Accurate IP identification; Docker internal IP is same for all |

## Open Questions

1. **Supabase IPv4 availability on Hetzner**
   - What we know: Supabase session pooler (pooler.supabase.com:5432) supports IPv4. Direct connections (db.[ref].supabase.co:5432) default to IPv6.
   - What's unclear: Whether Hetzner VPS has IPv6 enabled. Most Hetzner VPS plans include IPv6, but it depends on configuration.
   - Recommendation: Use session pooler connection string (confirmed IPv4 compatible). The STATE.md already says "session mode" which aligns with this. If session pooler has issues, the Supabase IPv4 add-on ($4/month) is the fallback.

2. **CF Access AUD tag and Team Domain discovery**
   - What we know: These are created in the Cloudflare Zero Trust dashboard when setting up the Access application.
   - What's unclear: Whether the user has already created these in Cloudflare.
   - Recommendation: Document the step-by-step in `.env.production.example` comments. The planner should include a task that explains where to find CF_AUD_TAG and CF_TEAM_DOMAIN in the CF dashboard.

3. **Backend healthcheck endpoint path**
   - What we know: Current health endpoint is `GET /` returning `{"status": "ok"}`. CONTEXT says exempt `/health`.
   - Recommendation: Create a dedicated `GET /health` endpoint (simple). Keep `GET /` for backward compatibility in dev.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.3.5 + pytest-asyncio 0.26.0 |
| Config file | `backend/pytest.ini` (if exists) or pyproject.toml |
| Quick run command | `cd backend && python -m pytest tests/ -x --timeout=30` |
| Full suite command | `cd backend && python -m pytest tests/ --timeout=60` |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INFRA-01 | DATABASE_URL points to Supabase; pool_recycle set | unit | `python -m pytest tests/test_config_validation.py -x` | Exists (extend) |
| INFRA-02 | Sync engine has pool_recycle and pool_pre_ping | unit | `python -m pytest tests/test_database_sync.py -x` | Wave 0 |
| INFRA-03 | docker-compose.prod.yml has cloudflared service | manual-only | Visual inspection of YAML | N/A |
| INFRA-04 | CF Access configured in dashboard | manual-only | Verify via browser OTP flow | N/A |
| INFRA-05 | CF Access JWT middleware rejects invalid tokens | unit | `python -m pytest tests/test_cf_access_middleware.py -x` | Wave 0 |
| INFRA-06 | Rate limiter uses CF-Connecting-IP when present | unit | `python -m pytest tests/test_rate_limiting.py -x` | Exists (extend) |
| INFRA-07 | Prod compose has no exposed ports | manual-only | Inspect docker-compose.prod.yml | N/A |
| INFRA-08 | Client model has email, email_alerts_enabled, email_report_enabled, setup_status | unit | `python -m pytest tests/test_clients.py -x` | Exists (extend) |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/ -x --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ --timeout=60`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_cf_access_middleware.py` -- covers INFRA-05 (JWT validation logic, exempt paths, key rotation retry)
- [ ] Extend `backend/tests/test_rate_limiting.py` -- covers INFRA-06 (CF-Connecting-IP header preference)
- [ ] Extend `backend/tests/test_clients.py` -- covers INFRA-08 (new fields in create/update/response)
- [ ] Extend `backend/tests/test_config_validation.py` -- covers INFRA-01 (CF_AUD_TAG required in prod)

## Sources

### Primary (HIGH confidence)
- [Cloudflare Access JWT Validation docs](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/) -- JWT header name, certs endpoint, RS256, key rotation
- [Cloudflare FastAPI tutorial](https://developers.cloudflare.com/cloudflare-one/tutorials/fastapi/) -- PyJWT integration pattern, RSAAlgorithm.from_jwk()
- [SQLAlchemy Connection Pooling docs](https://docs.sqlalchemy.org/en/20/core/pooling.html) -- pool_recycle, pool_pre_ping behavior
- [Alembic Operation Reference](https://alembic.sqlalchemy.org/en/latest/ops.html) -- alter_column new_column_name, add_column
- [Supabase Connecting to Postgres docs](https://supabase.com/docs/guides/database/connecting-to-postgres) -- Session pooler format, IPv4 support, port 5432

### Secondary (MEDIUM confidence)
- [slowapi GitHub](https://github.com/laurentS/slowapi) -- Custom key_func parameter, Request object access
- [cloudflare/cloudflared Docker Hub](https://hub.docker.com/r/cloudflare/cloudflared) -- Image tags, tunnel run command
- [Supabase IPv4/IPv6 troubleshooting](https://supabase.com/docs/guides/troubleshooting/enabling-ipv4-addon) -- Session pooler IPv4 compatibility

### Tertiary (LOW confidence)
- None -- all findings verified against official documentation

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- zero new dependencies; all libraries already installed and verified
- Architecture: HIGH -- Cloudflare official docs provide Python examples; SQLAlchemy pool config is well-documented
- Pitfalls: HIGH -- IPv4/IPv6 issue documented by Supabase; key rotation documented by Cloudflare; contact_email rename scope verified via grep
- Docker topology: HIGH -- cloudflared Docker pattern is widely documented with working examples

**Research date:** 2026-03-26
**Valid until:** 2026-04-26 (stable infrastructure patterns; CF Access API is stable)
