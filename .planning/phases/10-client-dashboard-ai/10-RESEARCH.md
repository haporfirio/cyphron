# Phase 10: Client Dashboard & AI - Research

**Researched:** 2026-04-06
**Domain:** Client-facing dashboard (React + FastAPI), Supabase Auth profile management, AI summaries, LGPD compliance visualization
**Confidence:** HIGH

## Summary

Phase 10 builds the complete client-facing dashboard for PME customers. The existing codebase provides an exceptionally strong foundation: the operator dashboard (`backend/app/api/dashboard.py`) already computes all health indicators (uptime, SSL, domain, DNSBL, CVE, logs, Cloudflare, AI summaries, security scores) and the frontend has a static mockup (`Overview.tsx`) ready for dynamic data. The `clientApiClient` utility from Phase 9 handles Bearer token auth for all API calls. Repositories (score_repo, alert_repo, monitor_repo, ai_summary_repo, report_repo) are fully built with async queries that filter by `client_id` -- RLS provides defense-in-depth.

The work is primarily: (1) create new client API endpoints that mirror the operator dashboard logic but scoped to the authenticated client's `client_id`, (2) convert the static Overview.tsx to use TanStack Query for dynamic data, (3) build additional pages (Alerts, Reports, LGPD, AI Summaries, Settings) following the existing operator page patterns, and (4) implement profile/password management via Supabase Auth `updateUser()`. No new libraries are needed -- everything is already in `package.json`.

**Primary recommendation:** Follow the established pattern -- FastAPI routers in `backend/app/api/client_api/`, frontend pages in `frontend/src/pages/dashboard/`, TanStack Query for data fetching, and `clientApiClient` for authenticated API calls. Reuse indicator computation logic from `dashboard.py`. Build LGPD dashboard as a static mapping table with real-time status derived from monitor health indicators.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Navegacao via sidebar fixa com icones + labels. Secoes: Overview, Alertas, Relatorios, LGPD, Resumos AI, Configuracoes. Reutiliza padrao de sidebar do layout operador.
- **D-02:** Overview.tsx ja tem mockup estatico (Score Gauge + AI Summary + Monitor Cards + Alerts). Sera a base para a pagina Overview real com dados dinamicos via API.
- **D-03:** Resumo AI diario aparece como card na Overview (formato "O que aconteceu" + "O que fazer" em 3-5 frases simples em portugues nao-tecnico) E tambem em pagina dedicada com historico de resumos anteriores.
- **D-04:** Sugestoes de remediacao por finding sao inline nos alertas -- cada alerta/finding tem botao "O que fazer?" que expande a sugestao AI direto na lista, sem navegacao extra (REMED-02).
- **D-05:** Relatorios AI existentes do operador servem de base. Adaptar linguagem para PME sem time tecnico.
- **D-06:** Cards por artigo LGPD (46, 48, 37, 50) mostrando quais monitoramentos atendem cada artigo e status (conforme/parcial/nao conforme). Visual simples para PME entender rapido.
- **D-07:** Status de conformidade calculado em tempo real baseado nos monitoramentos ativos do cliente (LGPD-02).
- **D-08:** Lista de relatorios PDF gerados com download direto. Relatorios mensais auto-gerados aparecem automaticamente (DASH-05, DASH-06). Backend ja gera PDFs via Celery Beat.

### Claude's Discretion
- Header do dashboard (branding, notificacoes, avatar, menu) -- seguir melhores praticas SaaS
- AI Security Advisor mensal (REMED-03) -- organizacao dentro da pagina de resumos AI ou secao propria
- Configuracoes de notificacao -- escopo simplificado para publico PME (toggle email + severidade minima recomendado)
- Edicao de perfil e troca de senha -- UX padrao com Supabase Auth
- Layout responsivo e micro-interacoes
- Esquema de cores e tipografia seguem paleta existente (Orbit Navy #0A1024 + Electric Blue #0066FF)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DASH-01 | Cliente pode ver seu score de seguranca (0-100) com grafico de tendencia | score_repo.get_latest() exists; need new get_trend() for Recharts AreaChart; ScoreGauge component in Overview.tsx |
| DASH-02 | Cliente pode ver alertas ativos com indicadores de severidade | alert_repo.find_all() with client_id filter; AlertSeverity enum (info/high/critical) ready |
| DASH-03 | Cliente pode ver cards de status de monitoramento (uptime, SSL, dominio, DNSBL) | All indicator functions exist in dashboard.py (_uptime_indicator, _ssl_indicator, etc.); MonitorCard component in Overview.tsx |
| DASH-04 | Cliente pode ver o ultimo resumo AI em portugues nao-tecnico | ai_summary_repo.get_latest_daily() ready; AISummary component in Overview.tsx |
| DASH-05 | Cliente pode acessar lista de relatorios PDF gerados com download | report_repo.list_reports(client_id=X) ready; need signed URL or auth-proxied download |
| DASH-06 | Relatorios mensais sao auto-gerados e aparecem no dashboard do cliente | Celery Beat already auto-generates monthly reports; list_reports already filters by client_id |
| REMED-01 | Resumos AI para clientes sao escritos em portugues nao-tecnico | Existing AI summaries from ai_summary_service; may need client-specific prompt template adaptation |
| REMED-02 | Cliente pode ver sugestoes de remediacao por finding | Alert model has recommended_action field; ai_summary has on_demand type for per-alert summaries |
| REMED-03 | Cliente pode ver AI Security Advisor mensal com recomendacoes priorizadas | Can derive from monthly ai_summary or create new summary_type; discretion area |
| LGPD-01 | Cliente pode ver dashboard interativo mapeando monitoramentos aos artigos da LGPD (46, 48, 37, 50) | Existing LGPD template in lgpd.html provides article mapping; static structure, dynamic status |
| LGPD-02 | Dashboard LGPD mostra status de conformidade em tempo real baseado nos monitoramentos ativos | Computed from health_status indicators -- same logic as operator dashboard |
| AUTH-06 | Usuario pode editar informacoes de perfil (nome, email) | Supabase auth.updateUser({email}); backend needs endpoint to update ClientUser.name |
| AUTH-07 | Usuario pode alterar senha nas configuracoes da conta | Supabase auth.updateUser({password}) -- client-side only, no backend needed |
| AUTH-08 | Usuario pode configurar preferencias de notificacao (alertas por email, limites de severidade) | Client model has email_notifications_enabled; need new notification_preferences JSON or columns |
</phase_requirements>

## Standard Stack

### Core (Already Installed -- No New Dependencies)

| Library | Version (installed) | Latest | Purpose | Why Standard |
|---------|-------------------|--------|---------|--------------|
| React | 19.2.4 | 19.2.4 | UI framework | Already in use [VERIFIED: package.json] |
| react-router | 7.13.1 | 7.14.0 | Client-side routing | Already configured with DashboardLayout [VERIFIED: package.json] |
| @tanstack/react-query | 5.91.2 | 5.96.2 | Data fetching + caching | Already used in operator pages (AlertsPage, ReportsPage) [VERIFIED: package.json] |
| zustand | 5.0.12 | 5.0.12 | Client auth state | clientAuthStore already exists [VERIFIED: package.json] |
| recharts | 3.8.0 | 3.8.1 | Charts (score trend) | Already used for sparklines (UptimeSparkline.tsx) [VERIFIED: package.json] |
| @supabase/supabase-js | 2.101.1 | 2.101.1 | Auth (updateUser, password change) | Already configured in lib/supabase.ts [VERIFIED: package.json] |
| shadcn/ui (radix-ui) | 1.4.3 | - | UI components | 21 components already installed [VERIFIED: ls components/ui/] |
| lucide-react | 0.577.0 | 1.7.0 | Icons | Already used throughout [VERIFIED: package.json] |
| framer-motion | 12.38.0 | 12.38.0 | Animations/transitions | Already installed [VERIFIED: package.json] |
| date-fns | 4.1.0 | 4.1.0 | Date formatting | Already installed [VERIFIED: package.json] |
| FastAPI | - | - | Backend API | Already the backend framework [VERIFIED: codebase] |
| SQLAlchemy (async) | - | - | ORM + queries | All repositories built with async patterns [VERIFIED: codebase] |
| Pydantic | - | - | Request/response schemas | Established pattern in schemas/ [VERIFIED: codebase] |

### Supporting (Already Available)

| Library | Purpose | When to Use |
|---------|---------|-------------|
| sonner (Toaster) | Toast notifications | Profile update success/error feedback [VERIFIED: package.json] |
| class-variance-authority | Component variants | Severity badge variants (critical/high/info) [VERIFIED: package.json] |
| tailwind-merge | Class merging | Conditional styling [VERIFIED: package.json] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| recharts (AreaChart) | chart.js, nivo | Recharts already installed and used for sparklines -- no reason to add another charting lib |
| zustand | jotai, recoil | Zustand already in use for clientAuthStore -- consistency |
| TanStack Query | SWR | TanStack Query already used everywhere -- do not introduce SWR |

**Installation:**
```bash
# No new packages needed. Everything is already installed.
```

## Architecture Patterns

### Recommended Project Structure

```
backend/app/api/client_api/
  __init__.py          # Router aggregation (add new routers here)
  auth.py              # Already exists (signup, me)
  dashboard.py         # NEW: overview data (score, indicators, AI summary, alerts)
  alerts.py            # NEW: alerts list with remediation
  reports.py           # NEW: report list + PDF download proxy
  lgpd.py              # NEW: LGPD compliance status
  ai_summaries.py      # NEW: AI summary history + monthly advisor
  settings.py          # NEW: profile, password proxy, notification prefs

backend/app/schemas/
  client_dashboard.py  # NEW: response schemas for client endpoints

frontend/src/pages/dashboard/
  Overview.tsx         # EXISTS (convert static -> dynamic)
  AlertsPage.tsx       # NEW: client alerts with inline remediation
  ReportsPage.tsx      # NEW: report list + download
  LGPDPage.tsx         # NEW: LGPD compliance cards
  AISummariesPage.tsx  # NEW: AI summary history
  SettingsPage.tsx     # NEW: profile, password, notifications

frontend/src/api/
  client-dashboard.ts  # NEW: API functions using clientApiClient
```

### Pattern 1: Client API Endpoint (Mirrors Operator Pattern)
**What:** Each client endpoint uses `get_current_client_user` dependency which provides `ClientUser` with `client_id`. All queries filter by this `client_id`. RLS provides defense-in-depth. [VERIFIED: deps.py codebase]
**When to use:** Every client-facing endpoint
**Example:**
```python
# Source: backend/app/api/client_api/auth.py (existing pattern)
from app.api.deps import get_current_client_user

@router.get("/dashboard")
async def client_dashboard(
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    client_id = client_user.client_id
    # All queries automatically scoped to this tenant
    score = await score_repo.get_latest(client_id)
    alerts = await alert_repo.find_recent_by_client(client_id, limit=5)
    # ...
```

### Pattern 2: Frontend Data Fetching (TanStack Query + clientApiClient)
**What:** Use `clientApiClient` (already built in `api/client-auth.ts`) for all authenticated client API calls. Wrap in TanStack Query hooks for caching and loading states. [VERIFIED: client-auth.ts codebase]
**When to use:** Every dashboard page
**Example:**
```typescript
// Source: established pattern from api/client-auth.ts
import { clientApiClient } from "@/api/client-auth"
import { useQuery } from "@tanstack/react-query"

// API function
export function getClientDashboard() {
  return clientApiClient<ClientDashboardResponse>("/api/client/dashboard")
}

// In component
const { data, isLoading } = useQuery({
  queryKey: ["client-dashboard"],
  queryFn: getClientDashboard,
})
```

### Pattern 3: Inline Remediation (D-04 per CONTEXT.md)
**What:** Each alert in the alerts list has an expandable "O que fazer?" section showing the AI remediation suggestion inline -- no navigation to a separate page. [VERIFIED: D-04 in CONTEXT.md]
**When to use:** Alerts page
**Example:**
```typescript
// Collapsible remediation in alert row
function AlertRow({ alert }: { alert: ClientAlert }) {
  const [expanded, setExpanded] = useState(false)
  return (
    <div>
      <div className="flex items-center justify-between">
        <span>{alert.title}</span>
        <Button variant="ghost" size="sm" onClick={() => setExpanded(!expanded)}>
          O que fazer?
        </Button>
      </div>
      {expanded && (
        <div className="mt-2 p-4 bg-[#0066FF]/5 rounded-lg text-sm text-gray-300">
          {alert.remediation || alert.recommended_action}
        </div>
      )}
    </div>
  )
}
```

### Pattern 4: LGPD Compliance Status Computation
**What:** Static mapping of LGPD articles to monitor types, with dynamic status derived from health indicators. No complex logic -- just a lookup table. [VERIFIED: lgpd.html template in codebase]
**When to use:** LGPD dashboard page
**Example:**
```typescript
// Static LGPD article-to-monitor mapping
const LGPD_ARTICLES = [
  {
    article: "Art. 46",
    title: "Medidas de Seguranca Tecnicas",
    description: "Monitoramento ativo de vulnerabilidades, criptografia e protecao de borda.",
    monitors: ["ssl", "uptime", "dnsbl"],  // which monitors satisfy this article
  },
  {
    article: "Art. 48",
    title: "Comunicacao de Incidentes",
    description: "Registro de anomalias e alertas para analise forense.",
    monitors: ["uptime", "dnsbl"],
  },
  {
    article: "Art. 37",
    title: "Registro das Operacoes de Tratamento",
    description: "Relatorios mensais documentando atividades de monitoramento.",
    monitors: ["reports"],  // has published reports
  },
  {
    article: "Art. 50",
    title: "Governanca e Boas Praticas",
    description: "Security Score periodico e recomendacoes corretivas.",
    monitors: ["score", "ai_summary"],
  },
]

// Status derived from health indicators
function computeArticleStatus(article, healthStatus, hasReports, hasScore) {
  // "conforme" if all mapped monitors are "ok"
  // "parcial" if some are "ok" and some are "warn" or "pending"
  // "nao conforme" if any is "crit"
}
```

### Pattern 5: Supabase Auth Profile Management (AUTH-06, AUTH-07)
**What:** Password and email changes go through Supabase Auth client-side. Name changes need a backend endpoint to update ClientUser.name. [VERIFIED: Supabase docs + codebase]
**When to use:** Settings page
**Example:**
```typescript
// Source: https://supabase.com/docs/reference/javascript/auth-updateuser
// Password change (client-side only, no backend call needed)
const { error } = await supabase.auth.updateUser({ password: newPassword })

// Email change (sends confirmation email)
const { error } = await supabase.auth.updateUser({ email: newEmail })

// Name change (needs backend call to update ClientUser)
await clientApiClient("/api/client/settings/profile", {
  method: "PUT",
  body: JSON.stringify({ name: newName }),
})
```

### Anti-Patterns to Avoid
- **Calling operator dashboard API from client frontend:** Never use `/api/dashboard/` from client pages. It requires operator cookies and returns ALL clients' data. Create dedicated `/api/client/dashboard` endpoint. [VERIFIED: dashboard.py uses get_current_user not get_current_client_user]
- **Duplicating indicator computation logic:** Extract shared functions from `dashboard.py` into a service module (e.g., `services/indicator_service.py`) and import from both operator and client routers. Do NOT copy-paste 200+ lines of indicator logic.
- **Storing notification preferences in Supabase user_metadata only:** Backend needs to read these preferences when sending emails. Store in the database (Client or ClientUser model), not just in Supabase metadata.
- **Building real-time WebSocket updates:** Out of scope per REQUIREMENTS.md. PMEs check dashboards weekly. Use TanStack Query with `staleTime: 5 * 60 * 1000` (5 min) for reasonable freshness.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Score trend chart | Custom SVG/canvas chart | Recharts AreaChart | Already installed, used for sparklines, handles responsive resize |
| Auth token refresh | Manual token refresh logic | Supabase client `autoRefreshToken: true` | Already configured in lib/supabase.ts, handles edge cases |
| Password change flow | Custom password hashing/validation | `supabase.auth.updateUser({password})` | Supabase handles bcrypt, session invalidation, rate limiting |
| Email change confirmation | Custom email verification flow | `supabase.auth.updateUser({email})` | Sends confirmation to old+new email automatically |
| Loading skeletons | Custom shimmer components | shadcn/ui `<Skeleton />` | Already installed, consistent with design system |
| PDF download auth | Signed URL generation | Proxy download through backend with JWT auth | Backend already has report PDF endpoints; add client auth |
| Date formatting | Manual date string parsing | `date-fns` format/formatDistanceToNow | Already installed, locale-aware (pt-BR) |
| Toast notifications | Custom notification system | `sonner` (already configured with `<Toaster />` in App.tsx) | Global toast provider already in place |

**Key insight:** This phase is primarily integration work. Every data source, UI component library, chart library, and auth mechanism already exists. The risk is in unnecessary abstraction, not missing capabilities.

## Common Pitfalls

### Pitfall 1: IDOR on Client Endpoints (SEC-01)
**What goes wrong:** Client endpoint accepts `client_id` as URL parameter and attacker changes it to access another tenant's data.
**Why it happens:** Copy-pasting operator patterns that take client_id as a parameter.
**How to avoid:** NEVER accept client_id from the request. Always derive from `client_user.client_id` via `get_current_client_user` dependency. RLS is defense-in-depth but the API must not trust user input for tenant scoping. [VERIFIED: deps.py pattern]
**Warning signs:** Any endpoint with `/{client_id}/` in its path under `/api/client/`.

### Pitfall 2: N+1 Queries in Dashboard Overview
**What goes wrong:** Overview page makes individual queries for score, alerts, indicators, AI summary, sparkline -- leading to 8+ sequential DB queries.
**Why it happens:** Mirroring the operator dashboard which loops per-client.
**How to avoid:** Client dashboard only has ONE client (the authenticated one). Batch queries or use a single endpoint that returns all overview data in one response object. Consider using SQLAlchemy's `selectinload` for relationships. [VERIFIED: operator dashboard.py does 10+ queries per client]
**Warning signs:** Dashboard page making >3 API calls on load.

### Pitfall 3: Score Trend Missing Historical Data
**What goes wrong:** Score trend chart shows only the latest score or shows no data for new clients.
**Why it happens:** `score_repo.get_latest()` returns only one record. No trend query exists yet.
**How to avoid:** Add `get_trend(client_id, days=30)` to score_repo that returns list of (date, score) pairs. Handle empty state gracefully in the chart component (show "dados insuficientes" message). [VERIFIED: score_repo.py only has get_latest()]
**Warning signs:** Chart component receiving a single data point array.

### Pitfall 4: PDF Download Without Client Auth
**What goes wrong:** Report PDF download URL is guessable or doesn't verify the report belongs to the authenticated client.
**Why it happens:** Using direct file paths or unsigned URLs for PDF serving.
**How to avoid:** Proxy PDF download through a client API endpoint that verifies `report.client_id == client_user.client_id` before streaming the file. Never expose storage paths. [VERIFIED: report model has client_id FK]
**Warning signs:** PDF URLs that don't require Authorization header.

### Pitfall 5: Supabase updateUser Email Change Confusion
**What goes wrong:** User changes email via `supabase.auth.updateUser({email})` but the `ClientUser.email` in the backend database is now out of sync.
**Why it happens:** Supabase Auth is separate from the application database. Email change updates auth.users but not client_users.
**How to avoid:** After successful Supabase email update, call a backend endpoint to update `ClientUser.email` as well. Alternatively, use a Supabase Auth webhook or trigger to sync. For simplicity in v3.0 (<50 clients), a follow-up backend call is sufficient. [CITED: https://supabase.com/docs/reference/javascript/auth-updateuser]
**Warning signs:** ClientUser.email != Supabase auth.users.email after email change.

### Pitfall 6: Notification Preferences Without Backend Storage
**What goes wrong:** Notification preferences stored only in frontend state or Supabase metadata -- backend Celery tasks can't read them when sending alert emails.
**Why it happens:** Treating preferences as a UI-only concern.
**How to avoid:** Store preferences in database (new columns on Client or ClientUser model, or a dedicated notification_preferences table/JSON column). Backend email tasks read from DB. [VERIFIED: Client model has email_notifications_enabled but lacks severity threshold]
**Warning signs:** Alert email task hardcoding notification behavior instead of reading user preferences.

### Pitfall 7: LGPD Status Showing "Conforme" For New Clients
**What goes wrong:** New client with no monitoring data sees "conforme" status because no monitors are in "crit" state.
**Why it happens:** Treating "pending" (no data) as "ok".
**How to avoid:** Three-state logic: "conforme" (all ok), "parcial" (some warn/pending), "nao conforme" (any crit). Monitors in "pending" state count as "parcial", not "conforme".
**Warning signs:** Empty dashboard showing green "conforme" across all LGPD articles.

## Code Examples

### Client Dashboard API Endpoint
```python
# Source: derived from backend/app/api/dashboard.py (existing operator pattern)
# File: backend/app/api/client_api/dashboard.py

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_client_user
from app.models.client_user import ClientUser
from app.repositories.score_repo import ScoreRepository
from app.repositories.alert_repo import AlertRepository
from app.repositories.monitor_repo import MonitorRepository
from app.repositories.ai_summary_repo import AiSummaryRepository
# Import shared indicator functions (extract from dashboard.py)
from app.services.indicator_service import (
    compute_uptime_indicator,
    compute_ssl_indicator,
    compute_domain_indicator,
    compute_blacklist_indicator,
)

router = APIRouter(prefix="/dashboard", tags=["client-dashboard"])

@router.get("/overview")
async def client_overview(
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    """Single endpoint returning all overview data for the authenticated client."""
    client_id = client_user.client_id
    score_repo = ScoreRepository(session)
    alert_repo = AlertRepository(session)
    monitor_repo = MonitorRepository(session)
    ai_repo = AiSummaryRepository(session)

    # Gather all data for this single client
    score = await score_repo.get_latest(client_id)
    recent_alerts = await alert_repo.find_recent_by_client(client_id, limit=5)
    uptime = await monitor_repo.get_latest_result(client_id, "uptime")
    ssl = await monitor_repo.get_latest_result(client_id, "ssl")
    domain = await monitor_repo.get_latest_result(client_id, "domain")
    blacklist = await monitor_repo.get_latest_result(client_id, "blacklist")
    ai_summary = await ai_repo.get_latest_daily(client_id)

    return {
        "security_score": { ... },  # score data
        "health_status": {
            "uptime": compute_uptime_indicator(...),
            "ssl": compute_ssl_indicator(ssl),
            "domain": compute_domain_indicator(domain),
            "blacklist": compute_blacklist_indicator(blacklist),
        },
        "recent_alerts": [ ... ],
        "ai_summary": { ... },
    }
```

### Score Trend Query (New)
```python
# Source: extension of backend/app/repositories/score_repo.py
async def get_trend(self, client_id: int, limit: int = 30) -> list[SecurityScore]:
    """Get historical scores for trend chart, most recent first."""
    result = await self.session.execute(
        select(SecurityScore)
        .where(SecurityScore.client_id == client_id)
        .order_by(desc(SecurityScore.calculated_at))
        .limit(limit)
    )
    return list(result.scalars().all())
```

### Score Trend Chart with Recharts
```typescript
// Source: established pattern from UptimeSparkline.tsx
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from "recharts"

interface ScoreTrendProps {
  data: Array<{ date: string; score: number }>
}

export function ScoreTrend({ data }: ScoreTrendProps) {
  if (data.length < 2) {
    return <p className="text-xs text-gray-500">Dados insuficientes para tendencia</p>
  }

  return (
    <ResponsiveContainer width="100%" height={120}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0066FF" stopOpacity={0.3} />
            <stop offset="100%" stopColor="#0066FF" stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="#4b5563" />
        <YAxis domain={[0, 100]} hide />
        <Tooltip />
        <Area type="monotone" dataKey="score" stroke="#0066FF" fill="url(#scoreGrad)" />
      </AreaChart>
    </ResponsiveContainer>
  )
}
```

### Supabase Password Change
```typescript
// Source: https://supabase.com/docs/reference/javascript/auth-updateuser
import { supabase } from "@/lib/supabase"

async function changePassword(newPassword: string): Promise<{ success: boolean; error?: string }> {
  const { error } = await supabase.auth.updateUser({ password: newPassword })
  if (error) return { success: false, error: error.message }
  return { success: true }
}

// Email change (sends confirmation)
async function changeEmail(newEmail: string): Promise<{ success: boolean; error?: string }> {
  const { error } = await supabase.auth.updateUser({ email: newEmail })
  if (error) return { success: false, error: error.message }
  return { success: true }
  // Note: confirmation email sent to both old and new email by default
}
```

### DashboardLayout Sidebar Update (D-01)
```typescript
// Source: existing frontend/src/layouts/DashboardLayout.tsx
// Update navItems array to include all sections per D-01
const navItems = [
  { to: "/dashboard", label: "Visao Geral", icon: LayoutDashboard, end: true },
  { to: "/dashboard/alertas", label: "Alertas", icon: Bell },
  { to: "/dashboard/relatorios", label: "Relatorios", icon: FileText },
  { to: "/dashboard/lgpd", label: "LGPD", icon: Scale },
  { to: "/dashboard/resumos-ai", label: "Resumos AI", icon: BrainCircuit },
  { to: "/dashboard/configuracoes", label: "Configuracoes", icon: Settings },
]
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Recharts v2 (class components) | Recharts v3 (functional, tree-shakeable) | 2024 | Use individual component imports, not `*` [VERIFIED: UptimeSparkline.tsx uses named imports] |
| supabase-js v1 (auth.update) | supabase-js v2 (auth.updateUser) | 2023 | Method name changed; use `updateUser` not `update` [CITED: supabase docs] |
| react-router v6 (useNavigate) | react-router v7 (same API) | 2025 | Same patterns work; project already on v7 [VERIFIED: package.json] |
| TanStack Query v4 | TanStack Query v5 | 2024 | Already on v5; use object syntax for useQuery [VERIFIED: AlertsPage.tsx pattern] |

**Deprecated/outdated:**
- supabase.auth.update() -- replaced by supabase.auth.updateUser() in v2 [CITED: supabase docs]
- Recharts ResponsiveContainer must wrap all charts -- still required in v3 [VERIFIED: UptimeSparkline.tsx]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | ~~AI summaries have client-friendly language~~ **RESOLVED: FALSE.** Existing prompts target operators ("para o operador", "tom profissional"). Need new client-specific prompt template with "O que aconteceu" + "O que fazer" format, zero jargon. See Resolved Questions below. | Architecture Patterns | Phase 10 MUST create a new client-facing prompt variant in ai_summary_service.py |
| A2 | ~~Celery Beat creates reports as published~~ **RESOLVED: TRUE.** Auto-generated monthly reports use `status="published"` (report_generator.py line 142). Clients see them immediately. No operator intervention needed. | Phase Requirements (DASH-06) | No risk — DASH-06 is satisfied by existing behavior |
| A3 | ~~PDF files stored in accessible location~~ **RESOLVED: ON-THE-FLY.** PDFs are generated on-the-fly from DB JSON using Playwright (Chromium). Temporary files deleted after generation. No persistent storage. Download endpoint regenerates each time. | Common Pitfalls (Pitfall 4) | Client download endpoint must proxy through backend, regenerating PDF from report.sections JSON |
| A4 | Art. 37 LGPD mapping is valid (existing template only maps 46, 48, 50 -- CONTEXT.md adds 37) | Phase Requirements (LGPD-01) | Art. 37 may require different monitoring coverage; current template doesn't include it |

## Resolved Questions

All three open questions from initial research have been investigated and resolved:

### 1. AI Summary Language Adaptation — NEEDS NEW PROMPT
**Finding:** Existing prompts are NOT suitable for PME clients.
- **On-demand prompt** (`ai_summary_service.py:46-51`): "Você é um analista de segurança cibernética. Gere um resumo conciso..." — professional tone, no audience simplification.
- **Daily prompt** (`ai_summary_service.py:85-90`): Explicitly says "para o operador" — targets operators, not clients.
- Only two `summary_type` variants exist: `"daily"` and `"on_demand"`. No client-specific variant.
- **Action required:** Phase 10 must create a new client-facing prompt template with:
  - Format: "O que aconteceu" + "O que fazer" (per REMED-01, D-03)
  - Tone: linguagem leiga, zero jargão técnico
  - Length: 3-5 frases simples em português não-técnico
  - New `summary_type`: e.g., `"daily_client"` to distinguish from operator summaries
- **Files to modify:** `ai_summary_service.py` (new method or prompt variant), `ai_summary_repo.py` (new query for client type)

### 2. PDF Storage Location — ON-THE-FLY FROM DB JSON
**Finding:** PDFs are generated on-demand, never persisted.
- Report model (`models/report.py`) stores `sections` (JSON) and `score_breakdown` (JSON). No `file_path`, `pdf_data`, or `storage_url` field.
- `pdf_service.py` uses Playwright (Chromium) to render HTML→PDF via subprocess. Temporary files deleted immediately after (`os.unlink` in finally block).
- Download endpoint (`api/reports.py:243-275`): `GET /api/reports/{report_id}/pdf` regenerates PDF fresh from DB JSON on every request → returns `StreamingResponse`.
- Celery monthly task (`report_generator.py:156-161`) generates PDF in memory for logging (`pdf_size` bytes) but does NOT save it.
- No S3, MinIO, or Supabase Storage configured anywhere in codebase.
- **Action required:** Client download endpoint must:
  1. Fetch report from DB
  2. Verify `report.client_id == client_user.client_id` (IDOR prevention)
  3. Regenerate PDF via `PdfService` (same as operator endpoint)
  4. Stream as `application/pdf` response

### 3. Monthly Auto-Generated Report Status — PUBLISHED
**Finding:** Auto-generated reports are created with `status="published"`.
- `report_generator.py:137-142`: `Report(..., status="published")` — explicitly published, not draft.
- Manual reports via API (`report_service.py:125`) start as `status="draft"`.
- Operator UI (`ReportEditor.tsx:164-174`) shows "Publicar" button only for drafts.
- `report_repo.py:36-51`: `list_reports()` accepts optional `status` filter.
- **Action required:** Client reports endpoint should filter `status="published"` to avoid showing operator drafts. Auto-generated monthly reports are already visible — DASH-06 compliant out of the box.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest + httpx AsyncClient (backend) |
| Config file | `backend/pyproject.toml` ([tool.pytest.ini_options]) |
| Quick run command | `cd backend && python -m pytest tests/test_dual_auth.py -x` |
| Full suite command | `cd backend && python -m pytest tests/ -x --timeout=30` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DASH-01 | Client overview returns score with trend data | unit | `pytest tests/test_client_dashboard.py::test_overview_returns_score -x` | Wave 0 |
| DASH-02 | Client alerts endpoint returns alerts filtered by tenant | unit | `pytest tests/test_client_dashboard.py::test_alerts_filtered_by_tenant -x` | Wave 0 |
| DASH-03 | Client overview returns monitor health indicators | unit | `pytest tests/test_client_dashboard.py::test_overview_health_indicators -x` | Wave 0 |
| DASH-04 | Client overview returns latest AI summary | unit | `pytest tests/test_client_dashboard.py::test_overview_ai_summary -x` | Wave 0 |
| DASH-05 | Client reports endpoint lists reports for tenant | unit | `pytest tests/test_client_dashboard.py::test_reports_list_by_tenant -x` | Wave 0 |
| DASH-06 | Auto-generated reports appear in client report list | unit | `pytest tests/test_client_dashboard.py::test_auto_reports_visible -x` | Wave 0 |
| REMED-02 | Alert detail includes remediation suggestion | unit | `pytest tests/test_client_dashboard.py::test_alert_remediation -x` | Wave 0 |
| LGPD-01 | LGPD endpoint returns article mapping with status | unit | `pytest tests/test_client_dashboard.py::test_lgpd_mapping -x` | Wave 0 |
| LGPD-02 | LGPD status reflects monitor health in real-time | unit | `pytest tests/test_client_dashboard.py::test_lgpd_realtime_status -x` | Wave 0 |
| AUTH-06 | Client can update profile name | unit | `pytest tests/test_client_dashboard.py::test_profile_update -x` | Wave 0 |
| AUTH-08 | Client can update notification preferences | unit | `pytest tests/test_client_dashboard.py::test_notification_prefs -x` | Wave 0 |
| SEC-01 | Client endpoints reject cross-tenant access | unit | `pytest tests/test_client_dashboard.py::test_idor_prevention -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_client_dashboard.py -x --timeout=30`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x --timeout=30`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_client_dashboard.py` -- covers DASH-01 through DASH-06, REMED-02, LGPD-01/02, AUTH-06/08, SEC-01
- [ ] Test fixtures: sample_client_user fixture already exists in conftest.py; may need JWT mock helper for client endpoint tests

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | Supabase Auth JWT validation via `get_current_client_user` (existing) |
| V3 Session Management | yes | Supabase `autoRefreshToken: true`, session persistence (existing) |
| V4 Access Control | **yes -- critical** | All client endpoints derive client_id from JWT, never from request params (IDOR prevention) |
| V5 Input Validation | yes | Pydantic schemas for all request bodies (established pattern) |
| V6 Cryptography | no | No new crypto operations in this phase |

### Known Threat Patterns for This Phase

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| IDOR on client dashboard endpoints | Tampering | Derive client_id from JWT only, never from URL/body; RLS defense-in-depth |
| Cross-tenant data leakage in LGPD status | Information Disclosure | LGPD computation uses only the authenticated client's health data |
| PDF download without authorization | Information Disclosure | Proxy PDF through authenticated endpoint, verify report.client_id == user.client_id |
| Profile update modifying other user's data | Elevation of Privilege | `get_current_client_user` returns the specific ClientUser; update only their record |
| Notification preference injection | Tampering | Pydantic validation on severity threshold values (enum, not freetext) |
| Password change without reauthentication | Spoofing | Supabase handles password change security; consider requiring current password confirmation in UI |

## Sources

### Primary (HIGH confidence)
- **Codebase analysis** -- backend/app/api/dashboard.py, backend/app/api/client_api/auth.py, backend/app/api/deps.py, frontend/src/pages/dashboard/Overview.tsx, frontend/src/api/client-auth.ts, frontend/src/layouts/DashboardLayout.tsx, backend/app/repositories/*.py, backend/app/models/*.py, frontend/package.json
- **Supabase Auth docs** -- https://supabase.com/docs/reference/javascript/auth-updateuser (updateUser for password/email)

### Secondary (MEDIUM confidence)
- **Recharts docs** -- https://recharts.github.io/ (AreaChart, LineChart API confirmed via existing UptimeSparkline.tsx usage pattern)
- **npm registry** -- version verification for all packages [VERIFIED: npm view commands]

### Tertiary (LOW confidence)
- **Supabase reauthentication** -- https://supabase.com/docs/reference/javascript/auth-reauthentication (may be needed for password change UX but not confirmed as required)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all libraries already installed and used in the codebase, versions verified against npm registry
- Architecture: HIGH -- patterns directly derived from existing operator dashboard code and Phase 9 client auth implementation
- Pitfalls: HIGH -- derived from actual codebase analysis (e.g., score_repo missing trend query, IDOR risk from operator pattern copy-paste)
- LGPD mapping: MEDIUM -- Art. 37 not in existing template, mapping is a reasonable interpretation but should be validated with user

**Research date:** 2026-04-06
**Valid until:** 2026-05-06 (stable -- no fast-moving dependencies)
