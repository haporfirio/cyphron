# Coding Conventions

**Analysis Date:** 2026-04-06

## Naming Patterns

**Files (Python backend):**
- Modules use `snake_case`: `auth_service.py`, `client_repo.py`, `monitor_service.py`
- Test files prefixed with `test_`: `test_auth.py`, `test_monitors.py`
- Migration files numbered sequentially: `001_initial_schema.py`, `010_enable_rls_all_tables.py`

**Files (TypeScript frontend):**
- React components use `PascalCase`: `ClientForm.tsx`, `ExpandedClientView.tsx`
- Hooks use `camelCase` with `use` prefix: `useAuth.ts`
- Stores use `camelCase` with `Store` suffix: `authStore.ts`
- API modules use `camelCase` by domain: `clients.ts`, `alerts.ts`
- Type definitions in a single barrel: `types/index.ts`

**Functions (Python):**
- `snake_case` throughout: `hash_password()`, `should_check_client()`, `create_or_escalate_alert()`
- Private/internal helpers prefixed with `_`: `_check_single_endpoint()`, `_send_smtp()`, `_get_store_result_status()`
- Module-level loggers: `logger = logging.getLogger(__name__)`

**Functions (TypeScript):**
- `camelCase` for utilities and hooks: `apiClient()`, `formatDateBRT()`, `useAuth()`
- React components exported as named `PascalCase` functions: `export function ClientRow(...)`
- No default exports on components (named exports only); `App` is the exception

**Variables/Constants (Python):**
- `UPPER_SNAKE_CASE` for module-level constants: `ESCALATION_MINUTES`, `FLAPPING_THRESHOLD`, `RESET_TOKEN_ALGORITHM`
- `snake_case` for local variables and function parameters

**Variables/Constants (TypeScript):**
- `camelCase` for local variables
- `PascalCase` for type/interface names: `AuthState`, `ClientFormProps`, `FormErrors`
- `camelCase` for type aliases: `AlertSeverity`, `AlertStatus`
- Object maps with `Record<K, V>` typing: `const severityColors: Record<string, string>`

**Classes (Python):**
- `PascalCase` for all classes: `AuthService`, `ClientRepository`, `TimestampMixin`
- Repository classes named `{Resource}Repository` or `{Resource}Repo`
- Service classes named `{Resource}Service`
- SQLAlchemy models named exactly as the domain entity: `Client`, `Alert`, `Domain`

## Code Style

**Formatting (Python):**
- Tool: ruff (configured in `backend/pyproject.toml`)
- Line length: 120 characters
- No trailing commas enforcement observed; imports grouped manually

**Formatting (TypeScript):**
- No Prettier config detected — formatting enforced via ESLint + TypeScript strict mode
- `tsconfig.app.json` in `frontend/` governs strictness

**Linting (TypeScript):**
- ESLint v9 flat config: `frontend/eslint.config.js`
- Extends: `@eslint/js` recommended, `typescript-eslint` recommended, `eslint-plugin-react-hooks`, `react-refresh/vite`
- Target files: `**/*.{ts,tsx}`
- `ecmaVersion: 2020`, browser globals

**Type annotations (Python):**
- Full type annotations used throughout: `async def authenticate(self, email: str, password: str) -> User | None`
- Union types use `X | None` (Python 3.10+ style), not `Optional[X]`
- `list[X]` and `dict[K, V]` lowercase generics (Python 3.9+)
- SQLAlchemy models use `Mapped[T]` with `mapped_column()` for all columns

**Type annotations (TypeScript):**
- Interfaces for all API shapes defined in `frontend/src/types/index.ts`
- Props typed via inline interface: `interface ClientFormProps { ... }`
- `React.ComponentProps<"button">` used for extending native element props
- Generics used on `apiClient<T>()` for typed responses

## Import Organization

**Python (observed order):**
1. Standard library (`import datetime`, `import logging`, `import hashlib`)
2. Third-party (`from fastapi import ...`, `from sqlalchemy import ...`, `import jwt`)
3. Internal application (`from app.config import settings`, `from app.models.client import Client`)

**TypeScript (observed order):**
1. React and framework (`import { useState } from "react"`)
2. Third-party libraries (`import { formatDistanceToNow } from "date-fns"`)
3. Internal `@/` path alias imports (components, types, hooks, api, lib)

**Path Aliases (TypeScript):**
- `@/` maps to `frontend/src/` — used consistently everywhere
- Examples: `@/lib/api-client`, `@/types`, `@/stores/authStore`, `@/components/ui/button`

## Error Handling

**Python (API layer):**
- `HTTPException` raised directly in endpoints for HTTP-level errors: `raise HTTPException(status_code=401, detail="Invalid credentials")`
- Service-layer validation errors raised as `ValueError`, caught in endpoints and converted to `HTTPException`
- Generic unhandled exceptions caught by `generic_exception_handler` in `backend/app/main.py` — always returns `{"detail": "Internal server error"}` with no stack trace exposed
- Pattern in endpoints:
  ```python
  try:
      await service.do_thing(...)
  except ValueError as e:
      raise HTTPException(status_code=400, detail=str(e))
  ```

**Python (service/monitor layer):**
- Monitors log errors with `logger.error(...)` and continue — no exception propagation to callers
- `try/except Exception` used in Celery tasks to prevent task crashes from killing the worker

**TypeScript (frontend):**
- `ApiError` class (`frontend/src/lib/api-client.ts`) carries HTTP status code
- API calls in components caught with `.catch()` or `try/catch` inside event handlers
- Toast notifications via `sonner` used for user-facing error display

## Logging

**Framework:** Python standard `logging` module

**Pattern:** Module-level logger instantiated at top of each file:
```python
logger = logging.getLogger(__name__)
```

**Usage:**
- `logger.info(...)` for monitor run milestones
- `logger.error(...)` for failures, exceptions, and unexpected states
- `logger.warning(...)` for non-fatal config issues
- Celery tasks log start and completion of batch runs

## Comments

**Python docstrings:**
- Module-level docstrings on all files that have non-trivial logic — describe purpose, key behaviors, and design decisions
- Example from `backend/app/services/monitor_service.py`:
  ```python
  """Monitor service: alert deduplication, escalation, auto-resolve, anti-flapping,
  per-client interval guards (D-15), and Telegram notification dispatch (ALRT-01).
  Per D-01: First failure -> HIGH alert. Escalate to CRITICAL after 10 min...
  """
  ```
- Function docstrings describe behavior and design decisions, not just the signature
- Inline comments reference design decision codes: `# HARD-07`, `# D-01`, `# Per Pitfall 8`

**Python test comments:**
- Each test has a docstring with a spec code and plain-English description:
  ```python
  """AUTH-01: Login with valid credentials returns session cookie."""
  ```

**TypeScript:**
- JSDoc rarely used; inline comments explain non-obvious behavior
- Comments use `//` style, often referencing phase numbers: `// Phase 3: API Key management`

## Function Design

**Size:** Functions are single-responsibility and short. Business logic extracted to service classes. Repository methods do one DB operation each.

**Parameters:** Async FastAPI endpoints follow a consistent signature pattern:
```python
async def endpoint_name(
    request: Request,
    data: SchemaClass,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
```

**Return Values (Python):**
- Repositories return ORM model instances or `None`: `Client | None`
- Services return domain objects or raise `ValueError`
- API endpoints return Pydantic schema instances for auto-serialization

**Return Values (TypeScript):**
- API module functions return typed `Promise<T>` via `apiClient<T>()`
- React hooks return plain objects, never tuples (exception: `useState`)

## Module Design

**Python Exports:**
- Each module exposes functions/classes via top-level definition; no explicit `__all__`
- `backend/app/models/__init__.py` re-exports all models for convenient import in tests

**Pydantic Schemas:**
- Separate `Create`, `Update`, and `Response` schemas per resource
- Response schemas set `model_config = {"from_attributes": True}` for ORM compatibility
- Input validation done entirely in schema `Field(...)` declarations — no manual validation in endpoints

**Frontend Barrel Exports:**
- Types: single `frontend/src/types/index.ts` exports all types
- UI components: individual files, no barrel index
- Feature components: individual files per component, no barrel index

## SQLAlchemy Model Conventions

- All models extend `Base` from `backend/app/models/base.py`
- `TimestampMixin` provides `created_at`/`updated_at` for models needing it (not all models use it — `Client` defines timestamps inline)
- Relationships always define `back_populates` and `cascade="all, delete-orphan"` where appropriate
- Encrypted fields stored as two columns: `*_hash` (SHA-256 for lookup) + `*_encrypted` (Fernet for retrieval)
- Sensitive decryption done lazily via `@property` on the model using `encryption_service.decrypt_value()`

---

*Convention analysis: 2026-04-06*
