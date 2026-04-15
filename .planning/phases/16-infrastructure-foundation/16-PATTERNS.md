# Phase 16: Infrastructure Foundation - Pattern Map

**Mapped:** 2026-04-15
**Files analyzed:** 4 (new/modified files)
**Analogs found:** 4 / 4

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `backend/fly.toml` | config | request-response + batch | `docker-compose.prod.yml` (process layout) | role-match |
| `backend/Dockerfile` | config | build | `backend/Dockerfile` (self - modification) | exact |
| `backend/entrypoint.sh` | utility | request-response | `backend/entrypoint.sh` (self - modification) | exact |
| `backend/.dockerignore` | config | build | `backend/.dockerignore` (self - enhancement) | exact |

## Pattern Assignments

### `backend/fly.toml` (config, NEW)

**Analog:** `docker-compose.prod.yml` (lines 1-89) + `docker-compose.yml` (lines 1-30)

This is a new file with no direct analog in the codebase. However, the existing `docker-compose.prod.yml` defines the same 3-process architecture (backend, celery-worker, celery-beat) that `fly.toml` must replicate. The fly.toml translates docker-compose service definitions into Fly.io process groups.

**Process mapping from docker-compose.prod.yml** (lines 16-59):
```yaml
# docker-compose.prod.yml defines these services that map to fly.toml [processes]:
backend:        # -> fly.toml processes.web
  build: ./backend
  mem_limit: 512m
  healthcheck:
    test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"]

celery-worker:  # -> fly.toml processes.worker
  command: celery -A app.celery_app worker --loglevel=info --concurrency=2
  mem_limit: 512m

celery-beat:    # -> fly.toml processes.beat
  command: celery -A app.celery_app beat --loglevel=info
  mem_limit: 128m
```

**Celery commands from docker-compose.yml** (lines 9-29):
```yaml
# These exact commands should be used in fly.toml [processes]
celery-worker:
  command: celery -A app.celery_app worker --loglevel=info --concurrency=2

celery-beat:
  command: celery -A app.celery_app beat --loglevel=info
```

**Health endpoint from main.py** (lines 75-81):
```python
@app.get("/health")
async def health_check_dedicated():
    """Dedicated health endpoint exempt from CF Access (Docker healthcheck)."""
    resp = {"status": "ok"}
    if not _is_prod:
        resp["version"] = "0.1.0"
    return resp
```
The fly.toml `[checks.health]` must target `path = "/health"` on `port = 8000`.

**Environment pattern from config.py** (lines 6-56):
```python
class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://..."
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "change-me-in-production-..."
    ENCRYPTION_KEY: str = ""
    # ... all env vars read from environment
    BACKEND_URL: str = "http://localhost:8000"
    CF_AUD_TAG: str = ""
    CF_TEAM_DOMAIN: str = ""
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    STRIPE_PRICE_ID_COMPLETO: str = ""
```
All of these must be set via `fly secrets set` (sensitive) or `[env]` (non-sensitive) in fly.toml. Only `BACKEND_URL` and `FRONTEND_URL` are safe for `[env]`.

**Production validation from config.py** (lines 66-115):
```python
def _validate_production_config():
    """Refuse to start in production with insecure configuration."""
    is_prod = not settings.BACKEND_URL.startswith("http://localhost")
    if is_prod:
        # Checks: SECRET_KEY, ENCRYPTION_KEY, CF_AUD_TAG, CF_TEAM_DOMAIN,
        #          STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET
        # Each missing var causes sys.exit(1)
```
The production detection uses `BACKEND_URL`. Setting `BACKEND_URL=https://cyphron-backend.fly.dev` in fly.toml `[env]` triggers production mode, which requires ALL checked secrets to be present via `fly secrets set` before first deploy.

---

### `backend/Dockerfile` (config, MODIFIED)

**Analog:** `backend/Dockerfile` (self, current state, lines 1-25)

**Current Dockerfile** (lines 1-25):
```dockerfile
FROM python:3.14-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium

COPY . .

RUN mkdir -p /app/data /app/reports \
    && chmod +x entrypoint.sh \
    && addgroup --system cyphron \
    && adduser --system --ingroup cyphron cyphron \
    && chown -R cyphron:cyphron /app

USER cyphron

EXPOSE 8000

CMD ["./entrypoint.sh"]
```

**Modifications needed:**
1. Add `HEALTHCHECK` instruction (used by Fly.io and docker-compose.prod.yml healthcheck pattern)
2. Keep `CMD ["./entrypoint.sh"]` -- the entrypoint handles both default (dev) and argument-based (Fly.io process group) execution
3. Consider `ENTRYPOINT` vs `CMD` -- Fly.io process commands replace CMD but not ENTRYPOINT. Using `ENTRYPOINT ["./entrypoint.sh"]` with `CMD []` means Fly.io process commands become arguments to entrypoint.sh

**Healthcheck pattern from docker-compose.prod.yml** (lines 30-33):
```yaml
healthcheck:
  test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"]
  interval: 30s
  timeout: 5s
  retries: 3
```
Translate to Dockerfile `HEALTHCHECK` instruction:
```dockerfile
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
```

**ENTRYPOINT vs CMD decision for Fly.io multi-process:**
When Fly.io uses `[processes]`, it sets the command for each machine. With `CMD`, the fly.toml command REPLACES the CMD entirely. With `ENTRYPOINT ["./entrypoint.sh"]` + no CMD, the fly.toml command becomes ARGUMENTS to entrypoint.sh.

The RESEARCH.md pattern recommends `ENTRYPOINT` so the entrypoint.sh receives process commands as `$@`:
```dockerfile
ENTRYPOINT ["./entrypoint.sh"]
# No CMD -- fly.toml passes process command as arguments
```

---

### `backend/entrypoint.sh` (utility, MODIFIED)

**Analog:** `backend/entrypoint.sh` (self, current state, lines 1-8)

**Current entrypoint.sh** (lines 1-8):
```bash
#!/bin/sh
set -e

echo "Running database migrations..."
alembic upgrade head

echo "Starting uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

**Modifications needed:**
1. Add argument detection (`if [ $# -gt 0 ]`) to support Fly.io process commands
2. Move migrations to Fly.io `release_command` -- the entrypoint should NOT run migrations when called with arguments (worker/beat processes would each try to migrate)
3. Keep default behavior (migrations + uvicorn) for docker-compose dev mode (no arguments passed)

**Pattern from RESEARCH.md** (Pattern 2):
```bash
#!/bin/sh
set -e

# If arguments provided (fly.toml process command), execute them directly
if [ $# -gt 0 ]; then
    exec "$@"
fi

# Fallback: default behavior for dev/docker-compose
echo "Running database migrations..."
alembic upgrade head

echo "Starting uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

**docker-compose.yml command pattern** (lines 11, 21):
```yaml
# These commands are passed as arguments when services override the entrypoint:
celery-worker:
  command: celery -A app.celery_app worker --loglevel=info --concurrency=2
celery-beat:
  command: celery -A app.celery_app beat --loglevel=info
```
In docker-compose, `command:` overrides `CMD` but not `ENTRYPOINT`. With the new `ENTRYPOINT ["./entrypoint.sh"]`, docker-compose `command:` values become arguments to entrypoint.sh -- same as Fly.io. This ensures consistent behavior across both environments.

---

### `backend/.dockerignore` (config, ENHANCED)

**Analog:** `backend/.dockerignore` (self, current state) + `.gitignore` (root)

**Current .dockerignore** (all 13 lines):
```
__pycache__/
*.py[cod]
.venv/
venv/
.env
.env.local
.env.production
.pytest_cache/
htmlcov/
.coverage
*.egg-info/
celerybeat-schedule*
```

**Root .gitignore patterns to add** (from `.gitignore` lines 1-47):
```gitignore
# Missing from .dockerignore but present in .gitignore or backend/:
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store
Thumbs.db
*.log

# Backend-specific files that should NOT be in Docker image:
tests/
*.log
celery-worker.log
celerybeat.log
uvicorn_debug.log
uvicorn_full.log
uvicorn_stdout.log
check_*.py        # debug scripts (check_client_users.py, check_monitors.py, check_subs.py)
seeds/            # seed data (not needed in production)
start.bat         # Windows dev script
=1.40.0           # spurious file in backend/
.env.example
```

**Files visible in backend/ that should be excluded** (from `ls -la backend/`):
```
# These files exist in backend/ and waste Docker build context:
celery-worker.log        (30KB)
celerybeat.log           (7KB)
uvicorn_debug.log        (0B)
uvicorn_full.log         (470B)
uvicorn_stdout.log       (2.4MB)  # significant size
check_client_users.py    # debug script
check_monitors.py        # debug script
check_subs.py            # debug script
start.bat                # Windows dev
=1.40.0                  # spurious file
seeds/                   # seed data directory
```

**Docker build optimization note:**
The Dockerfile copies `requirements.txt` first, then `COPY . .`. The `.dockerignore` must exclude all non-essential files to:
1. Reduce Docker build context transfer time
2. Prevent cache invalidation (changing a .log file would invalidate the `COPY . .` layer)
3. Prevent secrets (.env files) from entering the image

---

## Shared Patterns

### Production Detection
**Source:** `backend/app/config.py` lines 51, 68
**Apply to:** fly.toml `[env]` section, secrets configuration
```python
# Production mode is triggered by BACKEND_URL not starting with "http://localhost"
_is_prod = not settings.BACKEND_URL.startswith("http://localhost")

# In fly.toml [env]:
#   BACKEND_URL = "https://cyphron-backend.fly.dev"  <-- triggers production mode
```
Setting `BACKEND_URL` in fly.toml `[env]` to any non-localhost URL activates production mode, which:
- Disables /docs, /redoc, /openapi.json (main.py lines 56-58)
- Hides version from /health response (main.py line 79-80)
- Runs `_validate_production_config()` checks (config.py lines 66-115)

### Required Secrets for Production Startup
**Source:** `backend/app/config.py` lines 66-115
**Apply to:** `fly secrets set` command before first deploy
```python
# These 6 vars are checked at import time -- app crashes with sys.exit(1) if missing:
SECRET_KEY          # Must NOT be default value
ENCRYPTION_KEY      # Must NOT be empty
CF_AUD_TAG          # Must NOT be empty
CF_TEAM_DOMAIN      # Must NOT be empty
STRIPE_SECRET_KEY   # Must NOT be empty
STRIPE_WEBHOOK_SECRET  # Must NOT be empty
```
Additionally, these are required by services but not checked at startup:
```python
DATABASE_URL        # Required by database.py for async engine
REDIS_URL           # Required by celery_app.py for broker/backend
SUPABASE_URL        # Required by Supabase client
SUPABASE_ANON_KEY   # Required by Supabase client
SUPABASE_SERVICE_KEY  # Required by Supabase admin operations
SUPABASE_JWT_SECRET   # Required by JWT validation
GEMINI_API_KEY      # Required by AI features
```

### Celery App Module Path
**Source:** `backend/app/celery_app.py` line 6, `docker-compose.yml` lines 11, 21
**Apply to:** fly.toml `[processes]` worker and beat commands
```python
# The Celery app is at:
celery_app = Celery("cyphron", ...)

# Referenced in commands as:
# celery -A app.celery_app worker ...
# celery -A app.celery_app beat ...
```
The module path `app.celery_app` must match in fly.toml process commands.

### Database Migration Path
**Source:** `backend/alembic.ini` line 2, `backend/entrypoint.sh` line 5
**Apply to:** fly.toml `[deploy] release_command`
```ini
# alembic.ini
[alembic]
script_location = alembic
```
```bash
# Current entrypoint runs:
alembic upgrade head
```
The `release_command` in fly.toml must run `alembic upgrade head` from the `/app` workdir.

### Uvicorn Startup Pattern
**Source:** `backend/entrypoint.sh` line 8
**Apply to:** fly.toml `[processes] web` command
```bash
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```
The host must be `0.0.0.0` (not `127.0.0.1`) for Fly.io proxy to reach the app. Port `8000` must match `[http_service] internal_port`.

---

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `backend/fly.toml` | config | multi-process orchestration | No Fly.io configuration exists yet. Use RESEARCH.md Pattern 1 as the template. The docker-compose.prod.yml provides process layout reference only. |

---

## Metadata

**Analog search scope:** `backend/`, root project directory
**Files scanned:** Dockerfile, entrypoint.sh, .dockerignore, docker-compose.yml, docker-compose.prod.yml, deploy.sh, .gitignore, app/config.py, app/celery_app.py, app/database.py, app/main.py, alembic.ini, requirements.txt
**Pattern extraction date:** 2026-04-15
