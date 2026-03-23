# Phase 1: Foundation - Research

**Researched:** 2026-03-19
**Domain:** Full-stack web application (Python API + React SPA) with auth, CRUD, and dashboard
**Confidence:** HIGH

## Summary

Phase 1 is a greenfield build of an internal security monitoring platform for 2 operators. The stack is Python + Celery on the backend (locked constraint) with a React SPA frontend. The architecture is a classic API-first approach: FastAPI serves a REST API, React consumes it as a single-page application. PostgreSQL stores all persistent data (users, clients, alerts). Authentication uses session tokens stored in httponly cookies with bcrypt password hashing.

The frontend is a dark-mode-only dashboard styled like Grafana/Datadog (SOC aesthetic). The layout uses a vertical expandable list (not card grid) for the multi-client dashboard. shadcn/ui with Tailwind CSS provides the component library. For an internal tool behind auth with no SEO needs, React + Vite is the right choice over Next.js -- lighter, faster dev experience, no unnecessary SSR complexity.

**Primary recommendation:** FastAPI + SQLAlchemy 2.0 async + PostgreSQL backend, React 19 + Vite + shadcn/ui + Tailwind CSS 4 frontend, connected via REST API with httponly cookie sessions.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Dashboard layout: Lista vertical com detalhes expansiveis (nao grid de cards, nao sidebar+detalhe). Cada cliente e uma linha colapsavel -- colapsado mostra nome + icones de status + score. Expandido mostra mini-dashboard embutido: sparklines de tendencia por indicador, metricas resumidas, ultimos alertas inline. Na Phase 1 os 4 indicadores (Uptime, SSL, CVE, Blacklist) aparecem em estado cinza "Aguardando" com icone de hourglass. Clicar no nome do cliente expandido leva pra pagina de detalhes completos.
- Tema visual: Dark mode exclusivo (sem toggle light/dark no MVP). Paleta: bg #0A1024 (slate-900), cards #1e293b (slate-800), text #e2e8f0 (slate-200). Cores de status: ok #22c55e (green-500), warn #f59e0b (amber-500), crit #ef4444 (red-500), accent #0066FF (blue-500). Estilo visual inspirado em Grafana/Datadog -- vibe de SOC/monitoramento.
- Auth model: Login com email/senha -- formulario minimalista (logo Cyphron + email + senha + botao "Entrar" + link "Esqueci minha senha"). Usuarios pre-cadastrados no banco (seed ou admin command), sem registro publico. Sessao longa de 7 dias, renovada automaticamente a cada acesso. Logout manual disponivel em todas as paginas. Reset de senha por email (flow completo: "esqueci senha" -> email com link -> nova senha). SMTP precisa ser configurado. Acesso identico para ambos operadores -- sem roles, sem hierarquia, sem RBAC. Rate limiting no login: bloqueia apos 5 tentativas falhas (lockout 15min). Senha com hash bcrypt, session token httponly+secure, HTTPS obrigatorio.
- Client management: Pagina separada /clientes (nao integrado ao dashboard). Navegacao principal: [Dashboard] [Clientes] [Alertas]. Dados do cliente: nome da empresa, email de contato, lista de dominios, lista de endpoints. Dominios e endpoints com campos dinamicos (botao "+" adiciona campo, "x" remove). Remocao com confirmacao por digitacao do nome do cliente (padrao GitHub/AWS). Todos os dados associados sao removidos junto com o cliente.
- Notification center (pagina /alertas): Pagina dedicada /alertas (nao dropdown, nao sidebar). Badge de contagem de nao-lidos no item "Alertas" do menu de navegacao. Abas por cliente no topo: [Todos (N)] [Cliente A (N)] [Cliente B (N)] ... Cada aba tem bloco de resumo: contagem por severidade (Critical/High/Info), nao-lidos, total ultimos 30 dias. Filtros abaixo do resumo: severidade (dropdown) + toggle todos/nao-lidos. Lista cronologica (mais recentes no topo). Cada alerta mostra: icone severidade, tipo, descricao curta, tempo relativo. Clique no alerta abre pagina dedicada /alertas/:id.
- Pagina de detalhe do alerta (/alertas/:id): Severidade com badge grande colorido no topo. Descricao completa do alerta. Dados tecnicos do alerta (dominio, IP, timestamps, valores detectados). Acao recomendada. Historico do alerta (timeline). Link direto pro dashboard/detalhes do cliente relacionado. Status: nao-lido -> lido -> resolvido (botao "Marcar como resolvido"). Campo de notas do operador. Secao de dados brutos colapsavel.

### Claude's Discretion
- Escolha de framework frontend (pesquisa vai recomendar)
- Design exato dos sparklines e loading skeletons
- Tipografia e espacamento exatos
- Implementacao do sistema de email (SMTP provider)
- Estrutura de rotas e navegacao interna
- Design responsivo (mobile-friendly mas nao prioridade)

### Deferred Ideas (OUT OF SCOPE)
- Reutilizar AIOps/Cyphron no site da ZentraSec -- seria portal do cliente (v2, PORT-01/PORT-02 no REQUIREMENTS.md)
- Toggle dark/light mode -- v2, dark mode exclusivo no MVP
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| AUTH-01 | Operador pode fazer login com email e password | FastAPI + pwdlib bcrypt hashing + httponly session cookie + slowapi rate limiting |
| AUTH-02 | Sessao do operador persiste entre refreshes do browser | 7-day httponly cookie with session token stored in DB, auto-renewed on access |
| AUTH-03 | Operador pode fazer logout de qualquer pagina | DELETE /api/auth/session endpoint, clear cookie, React auth context |
| CLNT-01 | Operador pode adicionar novo cliente com nome, dominios e endpoints | FastAPI CRUD endpoint + SQLAlchemy models with JSON array columns for domains/endpoints |
| CLNT-02 | Operador pode editar configuracoes de um cliente existente | PUT /api/clients/{id} endpoint with Pydantic validation |
| CLNT-03 | Operador pode remover um cliente e seus dados associados | DELETE with cascade, confirmation handled client-side (type-name pattern) |
| CLNT-04 | Operador pode visualizar lista de todos os clientes com status resumido | GET /api/clients endpoint, React list component with status indicators |
| DASH-01 | Operador ve dashboard multi-cliente com cards de status por cliente | Expandable vertical list layout, each row collapses/expands with status icons |
| DASH-02 | Dashboard mostra health status consolidado (uptime, SSL, CVEs, blacklist) por cliente | Phase 1: gray "Aguardando" placeholder state with hourglass icon for all 4 indicators |
| DASH-03 | Dashboard tem centro de notificacoes com historico de alertas (read/unread) | /alertas page with tabs per client, summary blocks, chronological alert list |
| DASH-04 | Operador pode filtrar alertas por cliente e severidade | Client tabs + severity dropdown + read/unread toggle, all client-side filtering with TanStack Query |
</phase_requirements>

## Standard Stack

### Core - Backend

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.135.1 | REST API framework | Async-native, auto-docs (Swagger/ReDoc), type-safe with Pydantic, 38% Python dev adoption in 2025 |
| SQLAlchemy | 2.0.48 | ORM + async DB access | Mature, async support via asyncpg, Mapped type annotations, industry standard |
| asyncpg | 0.31.0 | PostgreSQL async driver | Purpose-built for asyncio + PostgreSQL, best performance |
| Alembic | 1.18.4 | Database migrations | Only production-grade migration tool for SQLAlchemy, auto-generates diffs |
| Pydantic | 2.12.5 | Request/response validation | Built into FastAPI, type-safe schemas, serialization |
| Uvicorn | 0.42.0 | ASGI server | Standard production server for FastAPI |
| Celery | 5.6.2 | Async task queue | Locked constraint from PROJECT.md -- used for background monitoring in later phases, set up now |
| Redis | (server) | Session store + Celery broker | Dual-purpose: fast session lookups + message broker for Celery |
| pwdlib | 0.3.0 | Password hashing (bcrypt) | Modern replacement for passlib (unmaintained since 2020, broken on Python 3.13). Use with bcrypt backend |
| slowapi | 0.1.9 | Rate limiting | Flask-limiter port for FastAPI/Starlette, decorator-based, production-proven |
| python-jose | 3.5.0 | JWT token generation | For password reset tokens (signed, expiring). Not for session auth (sessions use opaque tokens) |
| fastapi-mail | 1.6.2 | SMTP email sending | Async email via aiosmtplib, template support, built for FastAPI |

### Core - Frontend

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| React | 19 | UI framework | Largest ecosystem, most component libraries, shadcn/ui built on it |
| Vite | 7+ | Build tool + dev server | Sub-second HMR, zero-config TypeScript, ideal for SPAs without SSR needs |
| TypeScript | 5.9 | Type safety | Catches bugs at compile time, better IDE support, industry standard |
| Tailwind CSS | 4.2 | Utility-first CSS | Dark mode via `dark:` variants, no config file needed in v4, inline theming |
| shadcn/ui | CLI v4 | Component library | Copy-paste components built on Radix UI + Tailwind, fully customizable, dark mode native |
| React Router | 7.13 | Client-side routing | SPA mode, file-based or programmatic routing, most popular React router |
| TanStack Query | 5.91 | Server state / data fetching | Caching, background updates, stale-while-revalidate, eliminates manual fetch logic |
| Zustand | 5.0 | Client state management | 3KB, minimal boilerplate, perfect for auth state + UI state (sidebar, modals) |
| Recharts | 3.8 | Charts / sparklines | Built on D3 + React, 1M+ weekly downloads, sparkline components for Phase 1 placeholders |
| lucide-react | 0.577 | Icons | Clean icon set, tree-shakeable, used by shadcn/ui |
| next-themes | 0.4 | Theme management | Works with any React app (not Next.js only), handles dark class on html element |

### Core - Testing

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pytest | 9.0.2 | Python test framework | Industry standard, fixture system, plugin ecosystem |
| pytest-asyncio | 1.3.0 | Async test support | Required for testing async FastAPI endpoints and SQLAlchemy |
| httpx | 0.28.1 | Async HTTP client for tests | FastAPI recommends AsyncClient from httpx for testing |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| React + Vite | Next.js 16 | Next.js adds SSR/SSG complexity unnecessary for an internal auth-gated dashboard. Vite is lighter, faster DX, deploys anywhere |
| React + Vite | SvelteKit | SvelteKit has smaller bundles but much smaller ecosystem. shadcn/ui (React) provides the Grafana-style components needed. Hiring pool for React is 10x larger |
| pwdlib | passlib | passlib is unmaintained since 2020, breaks on Python 3.13+. pwdlib is the modern replacement endorsed by FastAPI ecosystem |
| Zustand | Redux Toolkit | Redux is overkill for 2 operators and simple UI state. Zustand is 3KB vs 40KB+ |
| Recharts | Tremor | Tremor is built ON Recharts but higher-level with less customization. Phase 1 needs only sparkline placeholders; Recharts gives more control for Phase 2+ real data |
| slowapi | Custom middleware | slowapi handles edge cases (distributed rate limiting, storage backends, per-route limits) that hand-rolled solutions miss |

### Installation

**Backend:**
```bash
pip install "fastapi[standard]" sqlalchemy[asyncio] asyncpg alembic pydantic uvicorn celery[redis] redis pwdlib[bcrypt] slowapi python-jose[cryptography] fastapi-mail
```

**Frontend:**
```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install tailwindcss @tailwindcss/vite
npx shadcn@latest init
npm install react-router zustand @tanstack/react-query recharts lucide-react next-themes
```

## Architecture Patterns

### Recommended Project Structure

```
cyphron/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app creation, middleware, CORS
│   │   ├── config.py               # Settings from env vars (pydantic-settings)
│   │   ├── database.py             # AsyncEngine, AsyncSessionMaker, get_db dependency
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   │   ├── __init__.py
│   │   │   ├── base.py             # DeclarativeBase
│   │   │   ├── user.py             # User model
│   │   │   ├── client.py           # Client, Domain, Endpoint models
│   │   │   ├── alert.py            # Alert model
│   │   │   └── session.py          # Session model (auth tokens)
│   │   ├── schemas/                # Pydantic request/response schemas
│   │   │   ├── auth.py
│   │   │   ├── client.py
│   │   │   └── alert.py
│   │   ├── api/                    # Route handlers (thin layer)
│   │   │   ├── __init__.py
│   │   │   ├── auth.py             # POST /login, DELETE /session, POST /forgot-password, POST /reset-password
│   │   │   ├── clients.py          # CRUD /clients
│   │   │   └── alerts.py           # GET /alerts, PATCH /alerts/:id
│   │   ├── services/               # Business logic
│   │   │   ├── auth_service.py     # Login, session management, password reset
│   │   │   ├── client_service.py   # Client CRUD logic
│   │   │   └── alert_service.py    # Alert queries, mark read/resolved
│   │   ├── repositories/           # Data access layer
│   │   │   ├── user_repo.py
│   │   │   ├── client_repo.py
│   │   │   ├── session_repo.py
│   │   │   └── alert_repo.py
│   │   └── utils/
│   │       ├── security.py         # Password hashing, token generation
│   │       └── email.py            # SMTP email sending
│   ├── alembic/                    # Database migrations
│   │   ├── alembic.ini
│   │   └── versions/
│   ├── seeds/                      # Seed data (operators, sample clients/alerts)
│   │   └── seed_operators.py
│   ├── tests/
│   │   ├── conftest.py             # Fixtures: async client, test DB session
│   │   ├── test_auth.py
│   │   ├── test_clients.py
│   │   └── test_alerts.py
│   ├── requirements.txt
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── main.tsx                # App entry, providers (QueryClient, Router, ThemeProvider)
│   │   ├── App.tsx                 # Route definitions
│   │   ├── api/                    # API client functions (fetch wrappers)
│   │   │   ├── auth.ts
│   │   │   ├── clients.ts
│   │   │   └── alerts.ts
│   │   ├── components/
│   │   │   ├── ui/                 # shadcn/ui primitives (Button, Input, Card, etc.)
│   │   │   ├── layout/             # AppShell, Navbar, Sidebar
│   │   │   └── features/           # Feature-specific components
│   │   │       ├── auth/           # LoginForm, ForgotPasswordForm
│   │   │       ├── dashboard/      # ClientRow, ExpandedClientView, StatusIndicator
│   │   │       ├── clients/        # ClientForm, ClientList, DeleteConfirmDialog
│   │   │       └── alerts/         # AlertList, AlertDetail, AlertSummary, SeverityBadge
│   │   ├── hooks/                  # Custom hooks
│   │   │   ├── useAuth.ts          # Auth state + login/logout
│   │   │   └── useAlerts.ts        # Alert queries with TanStack Query
│   │   ├── stores/                 # Zustand stores
│   │   │   └── authStore.ts        # Auth state (isAuthenticated, user)
│   │   ├── lib/                    # Utilities
│   │   │   ├── api-client.ts       # Axios/fetch wrapper with auth interceptor
│   │   │   └── utils.ts            # cn() helper, date formatting
│   │   ├── pages/                  # Route page components
│   │   │   ├── LoginPage.tsx
│   │   │   ├── ForgotPasswordPage.tsx
│   │   │   ├── ResetPasswordPage.tsx
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── ClientsPage.tsx
│   │   │   └── AlertsPage.tsx
│   │   │   └── AlertDetailPage.tsx
│   │   └── styles/
│   │       └── globals.css         # Tailwind directives + custom CSS vars (dark palette)
│   ├── index.html
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── package.json
├── docker-compose.yml              # PostgreSQL + Redis for local dev
└── .env.example
```

### Pattern 1: Layered Backend Architecture (Router -> Service -> Repository)

**What:** Separate API handlers (thin), business logic (services), and data access (repositories) into distinct layers.
**When to use:** Always. Keeps routes testable, logic reusable, and DB queries isolated.

```python
# api/clients.py (thin route handler)
@router.post("/clients", response_model=ClientResponse, status_code=201)
async def create_client(
    data: ClientCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ClientService(ClientRepository(session))
    return await service.create_client(data)

# services/client_service.py (business logic)
class ClientService:
    def __init__(self, repo: ClientRepository):
        self.repo = repo

    async def create_client(self, data: ClientCreate) -> Client:
        # Validate business rules
        existing = await self.repo.find_by_name(data.name)
        if existing:
            raise HTTPException(409, "Client with this name already exists")
        return await self.repo.create(data)

# repositories/client_repo.py (data access)
class ClientRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ClientCreate) -> Client:
        client = Client(**data.model_dump())
        self.session.add(client)
        await self.session.commit()
        await self.session.refresh(client)
        return client
```

### Pattern 2: Cookie-Based Session Authentication

**What:** Opaque session tokens stored in httponly+secure cookies, validated against DB/Redis on each request.
**When to use:** For this project -- session-based auth is simpler than JWT for a 2-operator internal tool.

```python
# utils/security.py
import secrets
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

password_hash = PasswordHash((BcryptHasher(),))

def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)

def generate_session_token() -> str:
    return secrets.token_urlsafe(32)

# api/auth.py
@router.post("/auth/login")
@limiter.limit("5/15minutes")  # Rate limiting per CONTEXT.md
async def login(request: Request, data: LoginRequest, ...):
    user = await auth_service.authenticate(data.email, data.password)
    if not user:
        raise HTTPException(401, "Invalid credentials")
    token = await auth_service.create_session(user.id)
    response = JSONResponse({"user": UserResponse.model_validate(user)})
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=7 * 24 * 60 * 60,  # 7 days
    )
    return response
```

### Pattern 3: React Auth Guard with Zustand + TanStack Query

**What:** Zustand stores auth state, TanStack Query handles server data, protected routes redirect to login.
**When to use:** All authenticated pages.

```typescript
// stores/authStore.ts
import { create } from 'zustand';

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  setUser: (user: User | null) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  setUser: (user) => set({ user, isAuthenticated: !!user }),
  logout: () => set({ user: null, isAuthenticated: false }),
}));

// components/layout/ProtectedRoute.tsx
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuthStore();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}
```

### Pattern 4: Dark Mode Theme Setup (Tailwind CSS 4)

**What:** Dark-mode-only theme using CSS custom properties in globals.css.
**When to use:** Entire application.

```css
/* globals.css */
@import "tailwindcss";

@theme {
  --color-bg-primary: #0A1024;    /* slate-900 */
  --color-bg-card: #1e293b;       /* slate-800 */
  --color-bg-hover: #334155;      /* slate-700 */
  --color-text-primary: #e2e8f0;  /* slate-200 */
  --color-text-muted: #94a3b8;    /* slate-400 */
  --color-status-ok: #22c55e;     /* green-500 */
  --color-status-warn: #f59e0b;   /* amber-500 */
  --color-status-crit: #ef4444;   /* red-500 */
  --color-accent: #0066FF;        /* blue-500 */
}
```

### Anti-Patterns to Avoid

- **Fat route handlers:** Never put business logic in FastAPI route functions. Routes validate input and call services.
- **Direct SQL in routes:** Always go through repositories. This enables testing with mocked repos.
- **Client-side token storage in localStorage:** Session tokens in localStorage are vulnerable to XSS. Use httponly cookies only.
- **Base.metadata.create_all() in production:** Always use Alembic migrations. create_all skips migration history and causes drift.
- **Synchronous Celery setup blocking FastAPI:** Celery workers run as separate processes. Never import Celery task execution into the FastAPI event loop directly.
- **Inline styles for the dark theme:** Use Tailwind CSS custom properties and utility classes. Never hardcode hex colors in component JSX.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Password hashing | Custom hash functions | pwdlib with BcryptHasher | Timing attacks, salt management, cost factor tuning -- all handled |
| Rate limiting | Custom counter middleware | slowapi | Distributed counting, per-route limits, storage backends, reset handling |
| Form components | Custom input/select/dialog | shadcn/ui | Accessibility (ARIA), keyboard navigation, focus management -- years of edge cases |
| Data fetching + caching | Custom fetch + useState | TanStack Query | Cache invalidation, background refetch, stale-while-revalidate, retry logic, deduplication |
| Database migrations | Manual SQL scripts | Alembic | Version tracking, rollback, auto-diff from models, team collaboration |
| Email sending | Raw SMTP with smtplib | fastapi-mail | Async, template support, connection pooling, error handling |
| Session token generation | uuid4 or similar | secrets.token_urlsafe(32) | Cryptographically secure randomness, URL-safe encoding |
| Date/time display | Manual relative time | date-fns or dayjs | "5 minutes ago", "2 days ago" -- locale-aware, edge cases (DST, timezones) |

**Key insight:** Every "simple" auth/security feature has 10x the edge cases you expect. Rate limiting alone needs: distributed counting, sliding windows, per-IP vs per-user, lockout duration, header feedback. Use slowapi.

## Common Pitfalls

### Pitfall 1: Async SQLAlchemy Lazy Loading Trap
**What goes wrong:** Accessing a relationship attribute (e.g., `client.domains`) outside of an async session context raises `MissingGreenlet` error.
**Why it happens:** SQLAlchemy lazy loading tries to issue a synchronous query inside an async session.
**How to avoid:** Always use eager loading: `selectinload(Client.domains)` in queries. Or use `relationship(..., lazy="selectin")` on the model.
**Warning signs:** `MissingGreenlet` or `greenlet_spawn has not been called` errors at runtime.

### Pitfall 2: CORS Misconfiguration Between Vite Dev Server and FastAPI
**What goes wrong:** Frontend on `localhost:5173` cannot reach FastAPI on `localhost:8000` -- browser blocks requests.
**Why it happens:** Missing CORS middleware configuration or wrong origin.
**How to avoid:** Add `CORSMiddleware` to FastAPI with `allow_origins=["http://localhost:5173"]` in dev. In production, use the actual domain.
**Warning signs:** Browser console shows "CORS policy" errors.

### Pitfall 3: Cookie Not Sent Cross-Origin
**What goes wrong:** httponly cookie set by FastAPI is not included in frontend fetch requests.
**Why it happens:** `credentials: "include"` missing from fetch/axios config, or `SameSite` cookie attribute is too restrictive.
**How to avoid:** Set `credentials: "include"` on all API calls. Set `SameSite=Lax` on cookies. Set `allow_credentials=True` in CORS middleware.
**Warning signs:** Login succeeds but subsequent requests return 401.

### Pitfall 4: Alembic Async Engine Configuration
**What goes wrong:** Alembic cannot run migrations because it uses a sync engine by default.
**Why it happens:** Alembic's default `env.py` uses synchronous SQLAlchemy.
**How to avoid:** Configure Alembic's `env.py` with `run_async()` wrapper using `connectable = create_async_engine(...)` and `async with connectable.connect() as connection: await connection.run_sync(do_run_migrations)`.
**Warning signs:** Alembic commands hang or throw "cannot use async engine" errors.

### Pitfall 5: Vite Proxy vs CORS in Development
**What goes wrong:** Developers configure both Vite proxy AND CORS, causing double-handling confusion.
**Why it happens:** Two solutions to the same problem (cross-origin requests in dev).
**How to avoid:** Pick ONE approach. Recommended: use CORS middleware on FastAPI (simpler, mirrors production). Avoid Vite proxy -- it hides CORS issues that will surface in production.
**Warning signs:** Requests work in dev but fail in production deployment.

### Pitfall 6: Password Reset Token Expiry and Single-Use
**What goes wrong:** Password reset tokens can be reused or never expire, creating security vulnerabilities.
**Why it happens:** Forgetting to invalidate tokens after use or not setting expiry.
**How to avoid:** Use python-jose to create JWTs with short expiry (15 minutes). Store used tokens in a blocklist or delete the reset record from DB after use.
**Warning signs:** Reset link works multiple times, or works days after being sent.

## Code Examples

### Database Session Dependency (FastAPI)

```python
# database.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

engine = create_async_engine(
    settings.DATABASE_URL,  # postgresql+asyncpg://user:pass@localhost/cyphron
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

### SQLAlchemy Model with Relationships

```python
# models/client.py
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base
import datetime

class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    contact_email: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime.datetime] = mapped_column(default=datetime.datetime.utcnow)
    updated_at: Mapped[datetime.datetime] = mapped_column(
        default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )

    domains: Mapped[list["Domain"]] = relationship(
        back_populates="client", cascade="all, delete-orphan", lazy="selectin"
    )
    endpoints: Mapped[list["Endpoint"]] = relationship(
        back_populates="client", cascade="all, delete-orphan", lazy="selectin"
    )
    alerts: Mapped[list["Alert"]] = relationship(
        back_populates="client", cascade="all, delete-orphan", lazy="selectin"
    )


class Domain(Base):
    __tablename__ = "domains"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    domain: Mapped[str] = mapped_column(String(255))

    client: Mapped["Client"] = relationship(back_populates="domains")


class Endpoint(Base):
    __tablename__ = "endpoints"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(String(2048))

    client: Mapped["Client"] = relationship(back_populates="endpoints")
```

### Alert Model

```python
# models/alert.py
from sqlalchemy import String, ForeignKey, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
import datetime

class AlertSeverity(str, enum.Enum):
    INFO = "info"
    HIGH = "high"
    CRITICAL = "critical"

class AlertStatus(str, enum.Enum):
    UNREAD = "unread"
    READ = "read"
    RESOLVED = "resolved"

class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    severity: Mapped[AlertSeverity] = mapped_column(Enum(AlertSeverity))
    status: Mapped[AlertStatus] = mapped_column(Enum(AlertStatus), default=AlertStatus.UNREAD)
    alert_type: Mapped[str] = mapped_column(String(100))  # e.g., "ssl_expiring", "uptime_down"
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[str] = mapped_column(Text)
    technical_data: Mapped[dict | None] = mapped_column(type_=JSON, nullable=True)
    recommended_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    operator_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(default=datetime.datetime.utcnow)
    read_at: Mapped[datetime.datetime | None] = mapped_column(nullable=True)
    resolved_at: Mapped[datetime.datetime | None] = mapped_column(nullable=True)

    client: Mapped["Client"] = relationship(back_populates="alerts")
```

### Expandable Client Row Component (Dashboard)

```typescript
// components/features/dashboard/ClientRow.tsx
import { ChevronDown, ChevronRight, Hourglass } from "lucide-react";
import { cn } from "@/lib/utils";

interface ClientRowProps {
  client: Client;
  isExpanded: boolean;
  onToggle: () => void;
}

const INDICATORS = ["Uptime", "SSL", "CVE", "Blacklist"] as const;

export function ClientRow({ client, isExpanded, onToggle }: ClientRowProps) {
  return (
    <div className="border border-slate-700 rounded-lg bg-bg-card mb-2">
      {/* Collapsed row */}
      <button
        onClick={onToggle}
        className="w-full flex items-center justify-between px-4 py-3 hover:bg-bg-hover transition-colors"
      >
        <div className="flex items-center gap-3">
          {isExpanded ? <ChevronDown size={18} /> : <ChevronRight size={18} />}
          <span className="font-medium text-text-primary">{client.name}</span>
        </div>
        <div className="flex gap-4">
          {INDICATORS.map((indicator) => (
            <div key={indicator} className="flex items-center gap-1 text-slate-500">
              <Hourglass size={14} />
              <span className="text-xs">{indicator}</span>
            </div>
          ))}
        </div>
      </button>

      {/* Expanded mini-dashboard */}
      {isExpanded && (
        <div className="px-4 pb-4 border-t border-slate-700">
          {/* Sparkline placeholders, recent alerts, etc. */}
        </div>
      )}
    </div>
  );
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| passlib for password hashing | pwdlib | 2024-2025 | passlib broke on Python 3.13, unmaintained. pwdlib is the FastAPI-endorsed replacement |
| Flask for Python APIs | FastAPI | 2020-present | FastAPI surpassed Flask in new project adoption (38% vs declining). Async-native, auto-docs |
| SQLAlchemy 1.x (legacy query style) | SQLAlchemy 2.0 (select() style) | 2023 | New Mapped annotations, async-first, type-safe. Old Query API is deprecated |
| Create React App (CRA) | Vite | 2023-present | CRA is officially dead (Jan 2025). Vite is the React team-recommended alternative |
| tailwind.config.js | Tailwind CSS v4 inline theming | 2025 | No config file needed, CSS-first configuration, faster builds |
| Redux for all state | Zustand/Jotai for client state + TanStack Query for server state | 2023-present | Separation of client vs server state. 3KB vs 40KB+. Less boilerplate |
| shadcn/ui CLI v3 | shadcn/ui CLI v4 | March 2026 | Supports Vite templates, AI agent context, design system presets |

**Deprecated/outdated:**
- **passlib:** Unmaintained since 2020, breaks on Python 3.13+. Use pwdlib instead.
- **Create React App:** Officially dead (January 2025). Use Vite.
- **SQLAlchemy Query API (session.query(...)):** Deprecated. Use select() statements.
- **tailwind.config.js:** Replaced by CSS-first configuration in Tailwind CSS v4.

## Open Questions

1. **SMTP Provider for Password Reset**
   - What we know: fastapi-mail supports any SMTP server. Common options: Gmail SMTP (free, 500/day limit), AWS SES (cheap at scale), Mailgun, Resend.
   - What's unclear: Which SMTP provider the team will use in production.
   - Recommendation: Use environment variables for SMTP config. Test with a free provider (Gmail SMTP or Mailtrap for dev). Document required env vars: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`.

2. **PostgreSQL Hosting for Production**
   - What we know: Docker Compose for local dev. Production needs a managed PostgreSQL instance.
   - What's unclear: Hosting decision (Vercel Postgres, AWS RDS, Supabase, Railway).
   - Recommendation: Use Docker Compose locally. Production hosting is Phase 1 deployment concern, not blocking implementation. Database URL is an env var.

3. **Seed Data Strategy**
   - What we know: Operators are pre-registered (no public signup). Need a seed script for initial users.
   - What's unclear: Whether to also seed sample clients and alerts for testing/demo.
   - Recommendation: Create a seed script that inserts operator accounts. Also seed 2-3 sample clients with mock alerts so the dashboard is not empty during development and testing.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 1.3.0 |
| Config file | backend/pyproject.toml (pytest section) -- Wave 0 |
| Quick run command | `cd backend && python -m pytest tests/ -x --timeout=30` |
| Full suite command | `cd backend && python -m pytest tests/ -v --timeout=60` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| AUTH-01 | Login with email/password returns session cookie | integration | `pytest tests/test_auth.py::test_login_success -x` | Wave 0 |
| AUTH-01 | Login with wrong password returns 401 | integration | `pytest tests/test_auth.py::test_login_wrong_password -x` | Wave 0 |
| AUTH-01 | Rate limiting blocks after 5 failed attempts | integration | `pytest tests/test_auth.py::test_login_rate_limit -x` | Wave 0 |
| AUTH-02 | Session persists across requests with valid cookie | integration | `pytest tests/test_auth.py::test_session_persistence -x` | Wave 0 |
| AUTH-03 | Logout clears session | integration | `pytest tests/test_auth.py::test_logout -x` | Wave 0 |
| CLNT-01 | Create client with name, domains, endpoints | integration | `pytest tests/test_clients.py::test_create_client -x` | Wave 0 |
| CLNT-02 | Update existing client | integration | `pytest tests/test_clients.py::test_update_client -x` | Wave 0 |
| CLNT-03 | Delete client cascades associated data | integration | `pytest tests/test_clients.py::test_delete_client_cascade -x` | Wave 0 |
| CLNT-04 | List all clients | integration | `pytest tests/test_clients.py::test_list_clients -x` | Wave 0 |
| DASH-01 | Dashboard endpoint returns clients with status | integration | `pytest tests/test_dashboard.py::test_dashboard_clients -x` | Wave 0 |
| DASH-03 | Alerts endpoint returns alerts with read/unread state | integration | `pytest tests/test_alerts.py::test_list_alerts -x` | Wave 0 |
| DASH-03 | Mark alert as read | integration | `pytest tests/test_alerts.py::test_mark_alert_read -x` | Wave 0 |
| DASH-04 | Filter alerts by client and severity | integration | `pytest tests/test_alerts.py::test_filter_alerts -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/ -x --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ -v --timeout=60`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/conftest.py` -- async test DB session fixture, test client fixture, auth helper
- [ ] `backend/tests/test_auth.py` -- covers AUTH-01, AUTH-02, AUTH-03
- [ ] `backend/tests/test_clients.py` -- covers CLNT-01, CLNT-02, CLNT-03, CLNT-04
- [ ] `backend/tests/test_alerts.py` -- covers DASH-03, DASH-04
- [ ] `backend/tests/test_dashboard.py` -- covers DASH-01
- [ ] `backend/pyproject.toml` -- pytest configuration (asyncio_mode = "auto")
- [ ] Framework install: `pip install pytest pytest-asyncio httpx` -- test dependencies
- [ ] DASH-02 is visual (placeholder gray indicators) -- manual verification only, no automated test needed

## Sources

### Primary (HIGH confidence)
- PyPI: FastAPI 0.135.1, SQLAlchemy 2.0.48, Alembic 1.18.4, Celery 5.6.2, Pydantic 2.12.5, Uvicorn 0.42.0, pwdlib 0.3.0, slowapi 0.1.9, fastapi-mail 1.6.2, asyncpg 0.31.0, pytest 9.0.2, pytest-asyncio 1.3.0, httpx 0.28.1 -- all version-verified via PyPI pages
- npm registry: next@16.2.0, tailwindcss@4.2.2, typescript@5.9.3, recharts@3.8.0, react-router@7.13.1, @tanstack/react-query@5.91.2, zustand@5.0.12, lucide-react@0.577.0, next-themes@0.4.6, shadcn@4.1.0 -- all version-verified via npm view
- [FastAPI official docs: Security](https://fastapi.tiangolo.com/reference/security/) -- auth patterns
- [FastAPI official docs: SQL Databases](https://fastapi.tiangolo.com/tutorial/sql-databases/) -- SQLAlchemy integration
- [FastAPI official docs: Async Tests](https://fastapi.tiangolo.com/advanced/async-tests/) -- testing with httpx AsyncClient
- [shadcn/ui CLI v4 changelog (March 2026)](https://ui.shadcn.com/docs/changelog/2026-03-cli-v4) -- latest CLI features
- [React Router SPA mode](https://reactrouter.com/how-to/spa) -- client-side routing without SSR

### Secondary (MEDIUM confidence)
- [Vite vs Next.js comparison 2026](https://designrevision.com/blog/vite-vs-nextjs) -- Vite is recommended for SPAs/dashboards without SSR needs
- [pwdlib introduction by François Voron](https://www.francoisvoron.com/blog/introducing-pwdlib-a-modern-password-hash-helper-for-python) -- passlib replacement rationale
- [FastAPI + Celery integration guide (TestDriven.io)](https://testdriven.io/blog/fastapi-and-celery/) -- Celery worker setup patterns
- [FastAPI project structure 2026 (Zestminds)](https://www.zestminds.com/blog/fastapi-project-structure/) -- layered architecture patterns
- [Next.js 15 + shadcn/ui setup (dev.to)](https://dev.to/darshan_bajgain/setting-up-2025-nextjs-15-with-shadcn-tailwind-css-v4-no-config-needed-dark-mode-5kl) -- Tailwind v4 dark mode setup
- [Tremor sparklines](https://www.tremor.so/docs/visualizations/spark-chart) -- sparkline component reference

### Tertiary (LOW confidence)
- None -- all findings verified against primary or secondary sources.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all versions verified via PyPI/npm, framework choices backed by multiple current sources
- Architecture: HIGH -- layered backend pattern is well-documented for FastAPI, React SPA with Vite is the community standard for internal tools
- Pitfalls: HIGH -- async SQLAlchemy, CORS, and cookie issues are extensively documented in community resources

**Research date:** 2026-03-19
**Valid until:** 2026-04-19 (stable stack, 30-day validity)
