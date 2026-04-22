# Phase 14: Product Completeness & Polish — Research

**Researched:** 2026-04-10
**Domain:** FastAPI + Celery + React + Stripe + Gemini (polimento transversal, 5 workstreams)
**Confidence:** HIGH (a grande maioria dos padrões necessários já existe no código ou é verificável via grep)

## Summary

A Fase 14 é uma fase de **religação e polimento** — a imensa maioria do código backend já existe (CVE scanner, BillingService, ai_summary_service, componentes de relatórios órfãos) e só precisa ser exposta, conectada ou configurada. O risco de pesquisa não está em "como fazer X", e sim em (a) descobrir mismatches entre o que o CONTEXT.md assume e o que o código realmente expõe, e (b) garantir que os padrões de RLS, commit, rate-limit e routing v3.0 sejam respeitados.

Esta pesquisa levantou três mismatches materiais que o planner **precisa endereçar** antes de criar plans:

1. **`CveFinding` model não tem `fixed_version` nem `remediation`.** D-02 afirma que o detalhe exibido por CVE inclui esses campos — ou o planner adiciona colunas via Alembic (com scanner populando), ou o API layer omite/computa esses campos e o plan deixa isso explícito.
2. **`google-genai` NÃO está em `requirements.txt`** mesmo sendo importado em `ai_summary_service.py`. O ambiente local tem `1.71.0` instalado, mas a dependência está implícita. A Fase 14 deve fixar `google-genai>=1.71.0` no `requirements.txt` (ou Phase 13 já era para ter feito isso — estado frágil).
3. **`test_celery_beat_tasks.py` usa `EXPECTED_TASKS` parametrizado** além do `len == 15` — D-10 só menciona atualizar o count. O planner precisa atualizar **duas coisas**: o `assert len == 16` E a lista `EXPECTED_TASKS` adicionando a nova tupla `("generate-monthly-advisors", "app.monitors.ai_summary.generate_monthly_advisors")`.

**Primary recommendation:** Criar 5 plans (um por workstream) com o seguinte prefácio em cada: as decisões D-01..D-23 do CONTEXT.md são **imutáveis** (usuário travou 23 decisões), e research só identifica padrões técnicos para implementar essas decisões. Nenhum plan deve propor alternativas às decisões travadas.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

Copiadas literalmente de `.planning/phases/14-product-completeness/14-CONTEXT.md`:

**CVE no dashboard do cliente v3.0:**
- **D-01:** CVE aparece **somente** na aba dedicada `/dashboard/vulnerabilidades`. Overview continua com `grid-cols-4` — NAO adicionar 5o card. Nav item "Vulnerabilidades" com icone `ShieldAlert` do lucide-react no `DashboardLayout.tsx`.
- **D-02:** Layout da pagina: agrupamento collapse **por tecnologia detectada** (cada tech vira uma secao colapsavel), CVEs ordenados por severity (`critical` → `high` → `medium` → `low`) dentro de cada grupo. Filtros disponiveis no topo: severidade, tecnologia. Detalhe por item inclui `technology_name`, `cve_id`, `severity`, `cvss_score`, `description`, `fixed_version`, `remediation`, link NVD.
- **D-03:** Threshold do `compute_cve_indicator(results)` (novo indicator no `indicator_service`):
  - `crit` se `>=1` critical OR `>=3` high
  - `warn` se `1-2` high OR `>=1` medium
  - `ok` caso contrario
- **D-04:** Endpoint novo `GET /api/client/cves` em `backend/app/api/client_api/` — lista `CveFinding` filtrados por `client_user.client_id` do JWT. **Nao reutilizar** `CveMonitorBlock.tsx` / `CveListItem.tsx` / `SecurityScoreCard.tsx` orfaos (eram do dashboard v1/v2 do operador). Construir componente novo em `frontend/src/pages/dashboard/Vulnerabilities.tsx` consumindo o endpoint do cliente.
- **D-05:** Schema: `ClientCveResponse` e `CveFindingData` em `backend/app/schemas/client_dashboard.py`. Confirmar que query usa o session wrapper RLS-aware (`cve_findings` ja tem RLS habilitado nas migracoes 010/012 — nao quebrar isso).

**Monthly Advisor funcional:**
- **D-06:** Formato JSON estruturado retornado pelo Gemini. Schema com `priorities[]`, `summary`, `score_trajectory`. Validacao via Pydantic schema `MonthlyAdvisorContent` antes de salvar. Armazenado em `AiSummary.content` como string JSON (`summary_type="monthly_advisor"`).
- **D-07:** Trigger duplo: (1) Beat schedule `generate_monthly_advisors` dia 1 mensal 07:00 UTC; (2) botao manual no admin "Gerar advisor agora". **Nao** expor no frontend do cliente.
- **D-08:** Empty state do advisor com copy amigavel indicando proxima data dia 1. Aba continua visivel no nav.
- **D-09:** Nova funcao `generate_monthly_advisor(client_id, events_data)` em `ai_summary_service.py` seguindo padrao de `generate_daily_summary`. Rate limit consideration. Documentar custo Gemini.
- **D-10:** Atualizar `backend/tests/test_celery_beat_tasks.py` de `len == 15` para `len == 16` com a nova task registrada.

**Ativacao de cliente (botao admin UI):**
- **D-11:** Botao "Ativar" dispara TODOS os scans iniciais (domain, SSL, blacklist, CVE, fingerprint). Async em background. `setup_status = "active"` imediatamente.
- **D-12:** Botao verde inline em `AdminClients.tsx`. Clique → spinner → `POST /api/clients/{id}/activate` → toast → refetch → badge muda.
- **D-13:** **Ativar mesmo se algum scan especifico falhar**. Toast mostra "Ativado com avisos: [scan_name] falhou". Monitoring e efemero.

**Admin UI — Pagina de relatorios:**
- **D-14:** Nova pagina `frontend/src/pages/admin/AdminReports.tsx` montando componentes orfaos (`CreateReportDialog`, `ReportList`, `ReportEditor`, `DeleteReportDialog`).
- **D-15:** Rota `<Route path="relatorios" element={<AdminReports />} />` em App.tsx dentro de `/admin/*`. Nav item em `AdminLayout.tsx`: `{ to: "/admin/relatorios", label: "Relatorios", icon: FileText }`.

**Stripe config end-to-end:**
- **D-16:** `STRIPE_PIX_ENABLED=true` em dev/test mode agora.
- **D-17:** Linkar `stripe_price_id` ao plano "Completo" via migracao Alembic `018_seed_stripe_price_id.py`. `price_id` lido de env var (nao hardcodar). Alternativa SQL manual **rejeitada**.
- **D-18:** Config `.env` a documentar em `.env.example`: `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PIX_ENABLED=true`, `STRIPE_PRICE_ID_COMPLETO=price_xxxxxxx`, `FRONTEND_URL`, `OPERATOR_EMAIL`.
- **D-19:** Smoke test E2E: admin envia link → cliente recebe email → checkout → cartao 4242 → webhook processa → subscription `active` → cliente acessa dashboard. README documenta `stripe listen --forward-to localhost:8080/api/webhooks/stripe`.

**Consistencia e auditoria de dados:**
- **D-20:** Auditoria de `session.flush()` sem `session.commit()` como workstream 5. Grep → corrigir → test de regressao com reload.
- **D-21:** **Remover "Demo Corp" do seed de vez**. Alternativa `is_demo` flag **rejeitada**.
- **D-22:** Validar "Recent Signups" em `admin_metrics.py` (30 dias? status consistente?).
- **D-23:** Validar dados reais do Celery via `max(updated_at)` por tipo de monitor por cliente. Documentar findings em 14-05.

### Claude's Discretion

- **CVE pagina visual:** card/collapse design, cores por severity, animacoes, empty state
- **Monthly Advisor card design:** layout dos cards de prioridade (icones impact, badges, CTA)
- **Ativar cliente toast copy:** mensagem exata, timing do refetch
- **Migracao `018_seed_stripe_price_id`:** estrutura interna (upgrade/downgrade), lookup por slug "completo"
- **Grep pattern exato** para `session.flush` audit (ast parser OU ripgrep)
- **Labels UX improvements em cards ambiguos** — olhar critico por pagina do dashboard cliente
- **Rate limit / batch strategy** do `generate_monthly_advisors` — delay fixo vs semaforo vs fila redis
- **AdminReports.tsx layout** — tabs? stack vertical? sidebar?
- **Botao "Gerar advisor agora"** no admin — posicao exata (row action em AdminClients vs modal detalhe)

### Deferred Ideas (OUT OF SCOPE)

Capturado em CONTEXT.md, explicitamente fora do escopo da Fase 14:

- **5o card CVE no Overview (grid-cols-5)** — rejeitado em D-01
- **Botao "Gerar advisor" no frontend do cliente** — rejeitado em D-07
- **Esconder aba Advisor ate ter primeiro registro** — rejeitado em D-08
- **Tela detalhada `/admin/clientes/{id}`** — nao existe hoje, aumentaria escopo
- **Rollback de ativacao se scan falhar** — rejeitado em D-13
- **Modal de confirmacao ou progresso por scan na ativacao** — rejeitado em D-12
- **flag `clients.is_demo` no banco** — rejeitado em D-21
- **Script Python standalone `scripts/seed_stripe_price.py`** — rejeitado em D-17
- **Plan separado "Data Integrity Audit" fora da Fase 14** — rejeitado em D-20
- **Novos monitores (TLS config, HSTS, etc.)** — fase futura
- **Formulario de contato, manual do produto, guia de deploy** — pos-deploy
- **Refatoracao do sistema de alertas** — sem problema conhecido
- **Self-service troca de plano** — rejeitado em Phase 12
- **Deploy producao** — proximo milestone separado

</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| **VULN-01** (novo) | Cliente pode ver CVEs em `/dashboard/vulnerabilidades` agrupados por tecnologia, ordenados por severity | `CveFinding` model ja existe; `cve_scanner.py` popula registros semanalmente; endpoint novo em `client_api/cves.py`; padrao RLS via `get_db_tenant` |
| **REMED-03** | Cliente pode ver AI Security Advisor mensal com recomendacoes priorizadas | `ai_summary_service.generate_daily_summary` serve como template; `google-genai` SDK suporta `response_json_schema` via `model_json_schema()`; repo `get_monthly_advisors` ja filtra por `summary_type="monthly_advisor"` |
| **ADMIN-03** (parcial) | Admin pode ativar cliente via UI (hoje so via API) | `POST /api/clients/{id}/activate` ja existe e dispara scans async via `_dispatch_initial_scans`; frontend adiciona botao inline em `AdminClients.tsx` |
| **ADMIN-05** (novo) | Admin pode gerar relatorio manual via pagina `/admin/relatorios` | `POST /api/reports/` ja funciona; 4 componentes orfaos (`CreateReportDialog`, `ReportList`, `ReportEditor`, `DeleteReportDialog`) ja existem em `components/features/reports/` |
| **BILL-04** | Integracao Stripe permite processamento automatizado | `BillingService` + `stripe_webhooks.py` + migracoes 016/017 completos; so falta env var + migracao 018 seed price_id + smoke test E2E |
| **BILL-05** | Cliente pode assinar e pagar via Stripe Checkout (suporte a PIX) | `create_checkout_session` ja passa `pix` em `payment_method_types` quando `STRIPE_PIX_ENABLED=true`; Stripe Brasil aceita PIX em test mode para **pagamentos unicos**; subscription recurring via PIX (Pix Automatico) e **invite-only** pelo Stripe Brasil, mas o checkout session com `mode=subscription` funciona em test mode independente da liberacao de Pix Automatico — ver Open Questions |
| **DATA-01** (novo) | `session.commit()` presente em todos endpoints UPDATE/DELETE | Audit ja verificado: somente `stripe_webhooks.py` usa `session.flush()` em API layer, e ambas ocorrencias tem `session.commit()` downstream na mesma transacao. `session.flush()` em **repositories** e padrao intencional (commit fica no API layer) |
| **DATA-02** (novo) | Seed nao cria "Demo Corp" polindo metricas | `backend/seeds/seed_monitor_data.py` linha 33 tem `DEMO_CLIENT = {"name": "Demo Corp", ...}` — alvo do remove |

**Nota:** Os IDs `VULN-01`, `ADMIN-05`, `DATA-01`, `DATA-02` nao existem em `REQUIREMENTS.md` (arquivo atual so tem requirements v3.0 com traceability para Fases 9-13). O planner deve **adicionar** esses REQ-IDs a `REQUIREMENTS.md` antes de escrever os plans, e atualizar a tabela Traceability com "Phase 14".

</phase_requirements>

## Project Constraints (from CLAUDE.md)

`./CLAUDE.md` **nao existe** na raiz do projeto — sem diretivas globais de projeto alem das ja capturadas em CONTEXT.md (dual auth, RLS, rota v3.0, porta 8080, pt-BR, Supabase, feedback_security_review memory).

## Standard Stack

**Nenhuma biblioteca nova e introduzida na Fase 14.** O objetivo e religar e configurar o que ja existe.

### Core (ja instalado, versoes verificadas via pip show)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `google-genai` | 1.71.0 | Gemini 1.5 Flash client para summaries e advisor | [VERIFIED: `pip show google-genai`] — importado em `ai_summary_service.py` linha 11. **NAO presente em `requirements.txt`**, estado fragil a corrigir |
| `stripe` | 15.0.1 | Checkout + webhooks + PIX | [VERIFIED: `pip show stripe`] — `requirements.txt` tem `stripe>=15.0.0`; `BillingService` e `stripe_webhooks.py` ja usam |
| `alembic` | 1.18.4 | Migracoes | [VERIFIED: `pip show alembic`] — padrao de projeto, 17 migracoes aplicadas (001..017) |
| `nvdlib` | 0.8.3 | Busca CVEs no NVD | [VERIFIED: `pip show nvdlib`] — ja usado em `cve_service.py` |
| `pydantic` | 2.11.3 | Validacao de `MonthlyAdvisorContent` schema | [VERIFIED: `requirements.txt`] — usado em todos os schemas |
| `slowapi` | 0.1.9 | Rate limit do novo endpoint `/api/client/cves` | [VERIFIED: `requirements.txt`] — padrao `@limiter.limit("30/minute")` |
| `fastapi` | 0.115.12 | Endpoint novo | [VERIFIED: `requirements.txt`] |
| `sqlalchemy[asyncio]` | 2.0.40 | Query RLS-aware | [VERIFIED: `requirements.txt`] |

### Frontend (versoes a verificar antes de usar)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `lucide-react` | [ASSUMED current via package.json] | Icone `ShieldAlert` para nav CVE, `FileText` para Relatorios | Ja usado em `DashboardLayout.tsx` e `AdminLayout.tsx` |
| `@tanstack/react-query` | [ASSUMED current via package.json] | `useQuery` para fetch do endpoint `/api/client/cves` | Padrao de todas as paginas v3.0 |
| `react-router` | [ASSUMED current via package.json] | Rotas nova em App.tsx | Padrao v3.0 |
| `shadcn/ui` (Collapsible, Badge, Select) | — | UI da pagina Vulnerabilities.tsx | Padrao v3.0 |
| `sonner` (via `@/components/ui/sonner`) | [VERIFIED: `frontend/src/App.tsx` importa Toaster] | Toast do botao "Ativar" | Padrao v3.0 |

**Ação requerida antes de plan:** `cat frontend/package.json | grep -E "lucide-react|react-query|react-router"` para fixar versoes especificas.

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `google-genai` com `response_json_schema` | `instructor` lib que reforca Pydantic em multiplos LLMs | Adiciona dependencia; `google-genai` nativo ja suporta — rejeitar |
| Alembic 018 seed migration | Script Python standalone `scripts/seed_stripe_price.py` | **Ja rejeitado em D-17** — nao versiona, arrisca ambientes |
| FastAPI background task para scans | Celery `.delay()` | Ja padrao em `_dispatch_initial_scans` em `clients.py` — manter |
| Redis semaforo para rate limit Gemini | `asyncio.sleep` fixo entre clientes | Fase 14 tem 1-5 clientes reais, delay fixo suficiente — simplicidade |

**Installation (nenhuma nova):**
```bash
# Adicionar uma linha ao requirements.txt (faltante mesmo sendo usado)
echo "google-genai>=1.71.0" >> backend/requirements.txt
```

## Architecture Patterns

### Recommended Project Structure (ja existente, workstream adiciona arquivos)

```
backend/
├── app/
│   ├── api/
│   │   ├── client_api/
│   │   │   ├── cves.py              # NOVO (W1)
│   │   │   └── __init__.py          # atualizar com novo router
│   │   └── clients.py                # Ja tem /activate endpoint
│   ├── services/
│   │   ├── ai_summary_service.py    # adicionar generate_monthly_advisor (W2)
│   │   └── indicator_service.py     # adicionar compute_cve_indicator (W1)
│   ├── monitors/
│   │   └── ai_summary.py            # adicionar task generate_monthly_advisors (W2)
│   ├── celery_app.py                 # adicionar beat_schedule entry (W2)
│   ├── schemas/
│   │   └── client_dashboard.py      # adicionar ClientCveResponse + MonthlyAdvisorContent
│   └── models/
│       └── cve_finding.py            # POSSIVEL adicionar fixed_version + remediation (D-02)
└── alembic/versions/
    └── 018_seed_stripe_price_id.py  # NOVO (W4)

frontend/
├── src/
│   ├── pages/
│   │   ├── admin/
│   │   │   └── AdminReports.tsx     # NOVO (W3)
│   │   └── dashboard/
│   │       └── Vulnerabilities.tsx  # NOVO (W1)
│   ├── layouts/
│   │   ├── AdminLayout.tsx          # adicionar nav item Relatorios (W3)
│   │   └── DashboardLayout.tsx      # adicionar nav item Vulnerabilidades (W1)
│   └── App.tsx                       # adicionar 2 rotas (W1 + W3)
```

### Pattern 1: Endpoint client_api com RLS defense-in-depth

**What:** Novo endpoint `/api/client/cves` deve seguir o padrao de `dashboard.py` + `get_db_tenant` para honrar RLS da tabela `cve_findings` (ativada em migracoes 010/012).

**When to use:** Qualquer novo endpoint client-facing que consulta tabelas com RLS habilitada.

**Example (verificado em `backend/app/api/deps.py` + `client_api/dashboard.py`):**
```python
# Source: backend/app/api/deps.py linhas 132-148 + client_api/dashboard.py linhas 49-58
from fastapi import APIRouter, Depends, Query
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.limiter import limiter
from app.database import get_db
from app.api.deps import get_current_client_user, get_db_tenant
from app.models.client_user import ClientUser
from app.models.cve_finding import CveFinding

router = APIRouter(prefix="/cves", tags=["client-cves"])

@router.get("", response_model=ClientCveResponse)
@limiter.limit("30/minute")
async def list_client_cves(
    request: Request,
    severity: str | None = Query(None),
    technology_id: int | None = Query(None),
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db_tenant),  # <-- RLS session wrapper
):
    stmt = select(CveFinding).where(CveFinding.client_id == client_user.client_id)
    if severity:
        stmt = stmt.where(CveFinding.cvss_severity == severity.upper())
    if technology_id:
        stmt = stmt.where(CveFinding.technology_id == technology_id)
    result = await session.execute(stmt)
    return ClientCveResponse(cves=[CveFindingData.model_validate(c) for c in result.scalars().all()])
```

**Observacao critica:** `get_db_tenant` **depende de** `get_current_client_user` ter rodado antes para setar `request.state.tenant_id`. A ordem dos `Depends()` no FastAPI nao garante execucao, mas desde que ambos estejam presentes, FastAPI resolve as dependencias na ordem necessaria. O padrao usado em `client_api/dashboard.py` hoje **nao usa `get_db_tenant`** — usa `get_db` direto, confiando em `client_id` filter no WHERE. O planner precisa **decidir** se mantem paridade com `dashboard.py` (filter-only) ou introduz `get_db_tenant` no endpoint CVE (mais seguro, mas inconsistente com o restante). Recomendacao: **usar `get_db_tenant`** porque `cve_findings` e tabela de dado sensivel e RLS e defense-in-depth.

### Pattern 2: Gemini structured JSON output com Pydantic

**What:** Forcar Gemini 1.5 Flash a retornar JSON validavel por Pydantic schema via `response_mime_type` + `response_json_schema`.

**When to use:** `generate_monthly_advisor` onde D-06 exige schema rigido com `priorities[]`, `summary`, `score_trajectory`.

**Example (verificado em docs Gemini + SDK 1.71.0):**
```python
# Source: https://ai.google.dev/gemini-api/docs/structured-output
# + Pydantic docs para MonthlyAdvisorContent
from pydantic import BaseModel, Field
from google import genai
from typing import Literal

class AdvisorPriority(BaseModel):
    rank: int = Field(ge=1, le=10)
    title: str
    description: str
    impact: Literal["high", "medium", "low"]
    action: str

class MonthlyAdvisorContent(BaseModel):
    priorities: list[AdvisorPriority]
    summary: str
    score_trajectory: Literal["melhorando", "estavel", "piorando"]

def generate_monthly_advisor(client_name: str, events_data: dict) -> MonthlyAdvisorContent | None:
    client = _get_client()
    if not client:
        return None

    system_prompt = (
        "Voce e um consultor senior de seguranca cibernetica gerando um "
        "Monthly Security Advisor em portugues brasileiro. Analise os eventos "
        "dos ultimos 30 dias e retorne um objeto JSON com ate 5 prioridades "
        "ordenadas por rank (1 = mais urgente), um resumo executivo e a "
        "trajetoria do score (melhorando/estavel/piorando). Tom profissional, "
        "acessivel para PME sem time de seguranca."
    )
    user_content = json.dumps({"client": client_name, "events": events_data}, ensure_ascii=False, default=str)

    try:
        response = client.models.generate_content(
            model=settings.AI_MODEL,
            contents=f"{system_prompt}\n\n{user_content}",
            config={
                "response_mime_type": "application/json",
                "response_schema": MonthlyAdvisorContent,
            },
        )
        # SDK retorna texto JSON; validar com Pydantic (falha gera ValidationError)
        return MonthlyAdvisorContent.model_validate_json(response.text)
    except ValidationError as e:
        logger.error(f"Gemini returned invalid schema for client {client_name}: {e}")
        return None
    except Exception as e:
        logger.error(f"Gemini call failed for client {client_name}: {e}")
        return None
```

**Storage:** `AiSummary.content` e `Text` — armazenar como `advisor.model_dump_json()` (string JSON). Frontend faz `JSON.parse(content)` ao renderizar.

### Pattern 3: Celery beat monthly crontab

**What:** Nova entry em `celery_app.py` `beat_schedule`.

**When to use:** `generate_monthly_advisors` dia 1 as 07:00 UTC (apos daily summaries das 06:00 e score calculator das 06:30).

**Example (verificado em `backend/app/celery_app.py`):**
```python
# Source: backend/app/celery_app.py linhas 75-78 (padrao ja usado para generate-monthly-reports)
"generate-monthly-advisors": {
    "task": "app.monitors.ai_summary.generate_monthly_advisors",
    "schedule": crontab(day_of_month=1, hour=7, minute=0),
},
```

**Pitfall mitigado:** `celery_app.conf.timezone="UTC"` e `enable_utc=True` ja configurados no arquivo (linhas 12-13), entao **nao ha risco de DST ou TZ drift**. O padrao de `generate-monthly-reports` (dia 1 as 08:00 UTC) prova que o modelo funciona em producao.

### Pattern 4: Alembic data-only migration lendo env var

**What:** Migracao 018 que `UPDATE plans SET stripe_price_id = :price_id WHERE slug = 'completo'`.

**When to use:** Linkar `stripe_price_id` sem hardcodar o valor no codigo (D-17).

**Example (padrao Alembic + pattern de 016 upgrade/downgrade):**
```python
# Source: backend/alembic/versions/016_create_billing_tables.py (pattern de upgrade/downgrade)
# + https://alembic.sqlalchemy.org/en/latest/cookbook.html (op.execute com parametros)
"""Seed stripe_price_id for Completo plan from env var.

Revision ID: 018
Revises: 017
Create Date: 2026-04-10

Reads STRIPE_PRICE_ID_COMPLETO from environment at upgrade time.
If env var is empty or missing, migration is a no-op (safe for dev
environments without Stripe test keys configured).
Reversible downgrade clears stripe_price_id back to NULL.
"""
import os
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "018"
down_revision: Union[str, None] = "017"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    price_id = os.getenv("STRIPE_PRICE_ID_COMPLETO", "").strip()
    if not price_id:
        # No-op: env var not set, skip seed (dev without Stripe keys)
        print("018: STRIPE_PRICE_ID_COMPLETO not set, skipping seed")
        return

    # Idempotent: UPDATE WHERE slug = 'completo' runs safely multiple times
    op.execute(
        sa.text("UPDATE plans SET stripe_price_id = :pid WHERE slug = 'completo'")
        .bindparams(pid=price_id)
    )
    print(f"018: Updated plans.stripe_price_id for slug='completo' -> {price_id}")


def downgrade() -> None:
    # Reset to NULL (reversible)
    op.execute("UPDATE plans SET stripe_price_id = NULL WHERE slug = 'completo'")
```

**Pitfalls mitigados:**
- `op.execute(sa.text(...).bindparams(...))` usa parameterized SQL — protege contra SQL injection caso env var contenha aspas
- Env var vazia = no-op (nao quebra `alembic upgrade head` em dev sem Stripe)
- Idempotente: pode rodar N vezes sem erro

### Pattern 5: Dispatch Celery task from API endpoint

**What:** Botao "Gerar advisor agora" precisa dispatch `generate_monthly_advisors_for_client.delay(client_id)` assincrono.

**When to use:** Qualquer endpoint admin que dispara trabalho de background (pattern ja usado por `clients.py` `_dispatch_initial_scans`).

**Example (verificado em `backend/app/api/clients.py` linhas 72-87):**
```python
# Source: backend/app/api/clients.py linhas 221-244 (activate_client pattern)
@router.post("/{client_id}/generate-advisor", status_code=202)
@limiter.limit("10/minute")  # Rate-limit to prevent abuse + Gemini cost
async def trigger_monthly_advisor(
    request: Request,
    client_id: int,
    current_user: User = Depends(get_current_user),  # operator cookie auth
    session: AsyncSession = Depends(get_db),
):
    """Dispatch monthly advisor generation for one client (admin only, D-07)."""
    # Validate client exists
    client = await session.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Cliente nao encontrado")

    # Import task locally to avoid circular import
    from app.monitors.ai_summary import generate_monthly_advisor_for_client
    generate_monthly_advisor_for_client.delay(client_id)

    await record_audit(
        session=session,
        user_id=current_user.id,
        action="generate_monthly_advisor",
        resource_type="client",
        resource_id=client_id,
        ip_address=request.client.host if request.client else "unknown",
    )
    return {"status": "dispatched"}
```

**LGPD consideration (D-04 Fase 9 + specifics):** O endpoint admin dispara a geracao mas o admin **nao le** o conteudo do advisor. O retorno e so `{"status": "dispatched"}` — admin nunca ve o texto. Isso preserva o isolamento LGPD Art. 46 (admin nao acessa dados de seguranca).

### Anti-Patterns to Avoid

- **Nao reutilizar `CveMonitorBlock.tsx`, `CveListItem.tsx`, `SecurityScoreCard.tsx`** — sao v1/v2 do operador, foram marcadas como orfas em CONTEXT D-04. Construir `Vulnerabilities.tsx` zero.
- **Nao hardcoded `stripe_price_id`** — D-17 rejeita SQL manual, exige env var lida em tempo de upgrade.
- **Nao expor botao "Gerar advisor" para cliente** — D-07 rejeita explicitamente (risco de abuso + custo Gemini). Admin-only.
- **Nao adicionar `await session.commit()` em repositories** — pattern do projeto e flush() em repo, commit() em API layer. Nao "corrigir" repositories durante audit D-20 — o alvo do audit e **API routes**, nao repos.
- **Nao bloquear ativacao por falha de scan individual** — D-13 exige continuar e mostrar "Ativado com avisos".
- **Nao ressuscitar AppShell/v1** — aviso geral v3.0 routing em CONTEXT code_context.
- **Nao adicionar 5o card CVE no Overview** — D-01 rejeitou, `grid-cols-4` fica.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON schema enforcement do Gemini | Regex/parser customizado | `response_mime_type="application/json"` + `response_schema=MonthlyAdvisorContent` + `model_validate_json()` | SDK Google nativo garante JSON sintatico valido; Pydantic valida semantica |
| Rate limit client-side Gemini | Loop `time.sleep` hardcoded | `asyncio.sleep(2)` entre clientes no loop da task | Task roda em Celery worker (ha workers suficientes); 1-10 clientes iniciais nao precisam de redis semaforo |
| Stripe webhook idempotency | Dedup em memoria | `stripe_events` table + unique constraint (JA EXISTE em migracao 016) | Persistente, sobrevive reinicio do worker |
| Envio de webhook test do Stripe para localhost | ngrok + handling manual | `stripe listen --forward-to localhost:8080/api/webhooks/stripe` | Stripe CLI gera proprio `whsec_` de sessao, forward assinado |
| Grep de `session.flush()` sem commit | Python AST walker customizado | `grep -rn "session\.flush(" backend/app/api/ \| grep -v "_repo\|webhooks"` + manual review | 7 arquivos total em api/, audit manual e mais rapido que AST |
| Hardcoded `price_id` no codigo | Migracao com string literal | Migracao lendo `os.getenv("STRIPE_PRICE_ID_COMPLETO")` | D-17 travou isso; versionamento via Alembic |
| Tests de beat_schedule por inspecao manual | Print + olho humano | `test_celery_beat_tasks.py` ja existe com `len == X` + `EXPECTED_TASKS` parametrize | Atualizar os dois lugares (D-10) |
| Test de persistencia de endpoint UPDATE | Assert HTTP 200 apenas | Chamar endpoint → `await session.close()` + nova session → `session.get(Model, id)` + assert campo persistiu | Pattern reproduz o bug D-20 que rodava no dev |

**Key insight:** A Fase 14 tem ZERO necessidade de biblioteca nova. Todos os padroes ja estao no codigo ou na documentacao oficial. O trabalho e conectar pecas existentes, nao construir capacidade.

## Runtime State Inventory

Fase 14 e fase de polimento — nao envolve rename/refactor em massa. Apesar disso, duas categorias tem state impactado:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | **"Demo Corp"** como seed em `backend/seeds/seed_monitor_data.py` linha 33 (`DEMO_CLIENT = {"name": "Demo Corp", ...}`) — se o seed ja foi rodado, existe cliente no banco | (1) Code edit: remover/comentar `DEMO_CLIENT` block no seed; (2) Data migration: SQL cleanup `DELETE FROM clients WHERE email = 'admin@demo.com.br'` — usar query manual OU nova migracao Alembic; CASCADE deve limpar domains/endpoints/monitor_results/alerts |
| Stored data | `plans.stripe_price_id = NULL` para `slug='completo'` (seed migracao 016 deixou nulo) | Data migration via Alembic 018 (D-17) lendo env var |
| Live service config | Stripe Dashboard test mode — produto "Completo" + price recorrente R$600/mes precisa ser criado manualmente no Stripe Dashboard ANTES da migracao 018 rodar | Manual: operador cria no https://dashboard.stripe.com test mode → copia `price_xxxxxxx` → cola em `.env` → roda migracao |
| OS-registered state | Nenhum — Cyphron nao tem task scheduler OS-level (Celery e in-process) | Nenhum |
| Secrets/env vars | `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_ID_COMPLETO`, `STRIPE_PIX_ENABLED=true` a adicionar em `backend/.env` (nao commitar) + `.env.example` (commitar) | Edit `.env.example`, documentar README |
| Build artifacts | Nenhum artefato de build afetado por esta fase | Nenhum |

**Canonical question answered:** Apos todas as edicoes de codigo, o Stripe Dashboard ainda precisa ter o produto criado manualmente (state externo ao repo), e o banco ainda precisa da linha `Demo Corp` limpa caso o seed ja tenha rodado.

## Common Pitfalls

### Pitfall 1: `session.flush()` sem `commit()` em API layer
**What goes wrong:** Endpoint UPDATE retorna 200 OK mas mudanca desaparece apos reload.
**Why it happens:** `get_db()` em `database.py` **nao auto-commita** — apenas `close()`. Se o endpoint so chamou `flush()`, a transacao e descartada ao fechar a session.
**How to avoid:** Todo endpoint UPDATE/DELETE em `backend/app/api/**.py` (nao repositories) deve terminar com `await session.commit()` antes do `return`.
**Warning signs:** Grep `session.flush(` em `backend/app/api/` revela so `stripe_webhooks.py` (ja protegido por commit downstream na mesma transacao). **O resto ja esta correto.** D-20 audit e preventivo: documentar zero achados em 14-05 e adicionar test de regressao.

### Pitfall 2: `get_db_tenant` so funciona apos `get_current_client_user`
**What goes wrong:** Endpoint usa `get_db_tenant` mas nao tem `get_current_client_user` → `HTTPException(500, "Tenant context not set")`.
**Why it happens:** `get_db_tenant` le `request.state.tenant_id` que so e setado por `get_current_client_user` (linha 128 de `deps.py`).
**How to avoid:** Sempre que `get_db_tenant` aparece na assinatura do endpoint, `get_current_client_user` **tambem** deve aparecer como dependencia (mesmo que o endpoint nao use a variavel).
**Warning signs:** Erro 500 "Tenant context not set" no primeiro request ao endpoint.

### Pitfall 3: Gemini retorna JSON com aspas invalidas (Unicode smart quotes)
**What goes wrong:** LLM gera JSON com `"` (U+201C) ao inves de `"` (U+0022) em strings → `json.JSONDecodeError`.
**Why it happens:** Modelo e treinado em texto natural; ocasionalmente gera typography chars.
**How to avoid:** Usar `response_mime_type="application/json"` + `response_schema=MonthlyAdvisorContent` — com essas config o Gemini forca grammar-guided decoding e nao emite unicode quote chars.
**Warning signs:** Log `"Gemini returned invalid schema for client X: ..."` — se aparecer uma vez para cliente novo mas nao repetir, investigar o input `events_data`.

### Pitfall 4: Alembic migracao 018 lendo env var na hora da importacao vs upgrade
**What goes wrong:** `price_id = os.getenv(...)` no topo do arquivo e avaliado no `alembic upgrade` inicio (pre-lock), pode ler env diferente do esperado.
**Why it happens:** `upgrade()` e funcao mas variaveis de modulo sao avaliadas na importacao.
**How to avoid:** Ler o env var **dentro** da funcao `upgrade()` — ver exemplo acima linha "def upgrade() -> None: price_id = os.getenv(...)".
**Warning signs:** Migracao roda sem erro mas `plans.stripe_price_id` continua NULL → confirmar que env var foi setado antes de `alembic upgrade head`.

### Pitfall 5: Stripe PIX + subscription mode
**What goes wrong:** Tentar usar PIX em `mode=subscription` pode falhar porque **Pix Automatico (recurring PIX) e invite-only no Stripe Brasil**.
**Why it happens:** PIX tradicional e one-time; recurring PIX precisa de mandato separado.
**How to avoid:** O `BillingService.create_checkout_session` atual passa `payment_method_types=["card", "pix"]` em subscription mode — **verificar no smoke test se Stripe aceita ou retorna erro**. Se erro, descer para `["card"]` quando `mode="subscription"` em dev e reabilitar PIX so quando Pix Automatico for liberado.
**Warning signs:** Erro `stripe.error.InvalidRequestError: pix is not supported for this mode` no checkout session creation.
**Recommendation:** Smoke test E2E (D-19) deve cobrir **cartao 4242 primeiro**; PIX e bonus — se falhar, descer para cartao-only e documentar como Open Question.

### Pitfall 6: Rate limit NVD quando ativando cliente novo
**What goes wrong:** Botao "Ativar cliente" dispara `scan_single_client.delay(client_id)` → CVE scanner → NVD API → `nvdlib.searchCVE` por cada tecnologia detectada. Sem NVD_API_KEY, delay = 6s por query × 20 tecnologias = 2 minutos por cliente.
**Why it happens:** NVD rate limit: 0.6s com chave, 6s sem chave. `.env` tem `NVD_API_KEY=` vazio.
**How to avoid:** Nao bloqueia o UI (scans sao async via Celery `.delay()`), mas o "wow moment" de popular o dashboard em 30-60s depende da chave NVD. Documentar no README que dev pode rodar sem chave mas CVE scan demora ~2min.
**Warning signs:** Toast "Ativado com avisos: cve scan demora ~2min" ou similar no frontend.

### Pitfall 7: `google-genai` ausente em requirements.txt
**What goes wrong:** Clean install em novo ambiente (CI, docker build, prod) falha porque `ai_summary_service.py` importa `from google import genai` mas `pip install -r requirements.txt` nao instala.
**Why it happens:** Dependencia foi instalada manualmente via `pip install google-genai` em dev, mas nao foi commitada ao requirements.txt.
**How to avoid:** Adicionar `google-genai>=1.71.0` ao `requirements.txt` como primeiro ato da Fase 14 Workstream 2 (ou Workstream 5 como item de dividas tecnicas).
**Warning signs:** `ImportError: No module named 'google.genai'` em CI/docker build. **Ja quebraria a Fase 13 test suite** se nao estivesse instalado no dev box; o estado atual e fragil.

### Pitfall 8: `test_celery_beat_tasks.py` tem DUAS assercoes a atualizar
**What goes wrong:** D-10 menciona so `len == 15` → `len == 16`, mas o arquivo tambem tem `EXPECTED_TASKS` parametrize list que vai disparar test error "test_expected_task_registered[generate-monthly-advisors-...]" se nao for atualizada sincronizada.
**Why it happens:** O arquivo tem dois estilos de validacao redundantes (contagem + enumeracao).
**How to avoid:** Plan 14-02 (W2) deve **explicitamente** mencionar editar **duas** coisas: (1) `assert len(schedule) == 15` → `== 16` na linha 21 e (2) `EXPECTED_TASKS` list (linha 89) adicionando tupla `("generate-monthly-advisors", "app.monitors.ai_summary.generate_monthly_advisors")`.
**Warning signs:** Test suite passa para o `test_beat_schedule_has_15_tasks` renomeado mas falha em `test_expected_task_registered[...]` porque a nova task nao esta na lista expected.

### Pitfall 9: `CveFinding.fixed_version` e `.remediation` nao existem no model
**What goes wrong:** D-02 lista esses campos como obrigatorios no detalhe da pagina Vulnerabilities.tsx. O schema atual de `CveFinding` (verificado em `backend/app/models/cve_finding.py`) tem so: `cve_id`, `description`, `cvss_score`, `cvss_severity`, `published`, `nvd_url`, `found_at`, `last_checked`, `technology_id`.
**Why it happens:** Scanner e NVD API nao populam esses dois campos; model foi projetado sem eles.
**How to avoid:** **Decisao de planner/usuario necessaria** — tres opcoes:
  1. **Adicionar colunas via nova migracao** (`019_cve_finding_remediation.py`) + atualizar `cve_scanner.py` para popular — mas NVD API nao retorna `fixed_version` consistentemente, precisaria inferir da descricao
  2. **Omitir os campos** do endpoint `/api/client/cves` e atualizar D-02 para refletir realidade (mostrar so `description` e `nvd_url` como "recomendacao: atualizar para a versao mais recente, consultar NVD")
  3. **Computar `remediation` no API layer** como string template "Atualize {technology_name} para a versao mais recente. Consulte o link NVD para detalhes." e omitir `fixed_version`
**Recommendation:** Opcao 3 — minimo esforco, consistente com o alert message ja usado em `cve_scanner.py` linhas 158-162. Plan 14-01 deve documentar isso explicitamente e ajustar D-02 expectations.
**Warning signs:** Frontend renderiza `undefined` onde `fixed_version` deveria estar.

## Code Examples

### Add beat_schedule entry (Workstream 2)
```python
# Source: backend/app/celery_app.py padrao linhas 75-78
# Adicionar dentro de celery_app.conf.beat_schedule dict:
"generate-monthly-advisors": {
    "task": "app.monitors.ai_summary.generate_monthly_advisors",
    "schedule": crontab(day_of_month=1, hour=7, minute=0),
},
```

### Monthly advisor Celery task skeleton
```python
# Source: backend/app/monitors/ai_summary.py padrao de generate_daily_summaries
import asyncio
import json

@celery_app.task(name="app.monitors.ai_summary.generate_monthly_advisors")
def generate_monthly_advisors():
    """Monthly advisor for all clients. Runs day 1 at 07:00 UTC."""
    with get_sync_db() as db:
        clients = get_all_clients_with_relations(db)
        for idx, client in enumerate(clients):
            try:
                _generate_client_monthly_advisor(db, client)
                # Rate limit: 2s delay between clients to avoid Gemini quota spike
                if idx < len(clients) - 1:
                    import time
                    time.sleep(2)
            except Exception as e:
                logger.error(f"Monthly advisor failed for client {client.id}: {e}")
                continue  # Continue with next client on error

@celery_app.task(name="app.monitors.ai_summary.generate_monthly_advisor_for_client")
def generate_monthly_advisor_for_client(client_id: int):
    """Single-client trigger for admin 'Gerar agora' button (D-07)."""
    with get_sync_db() as db:
        client = db.execute(select(Client).where(Client.id == client_id)).scalar_one_or_none()
        if client:
            _generate_client_monthly_advisor(db, client)

def _generate_client_monthly_advisor(db, client):
    """Gather 30d events, call Gemini with JSON schema, store as monthly_advisor."""
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    since = now - timedelta(days=30)

    events_data = {
        "alerts": [...],           # Alert query scoped by client_id + since
        "cve_findings": [...],     # CveFinding query scoped by client_id + since
        "score_trend": [...],      # SecurityScore trend last 30 days
        "score_delta": 0,          # Latest - 30d ago
    }

    advisor = generate_monthly_advisor(client.name, events_data)
    if not advisor:
        logger.warning(f"Monthly advisor generation failed for client {client.name}")
        return

    # Store as JSON string in AiSummary.content
    ai_summary = AiSummary(
        client_id=client.id,
        summary_type="monthly_advisor",
        content=advisor.model_dump_json(),
        model_used=settings.AI_MODEL,
    )
    db.add(ai_summary)
    logger.info(f"Monthly advisor generated for client {client.name}")
```

### AdminReports.tsx skeleton (Workstream 3)
```typescript
// Source: frontend/src/pages/admin/AdminClients.tsx structure pattern
// + components already in frontend/src/components/features/reports/
import { useState } from "react";
import { CreateReportDialog } from "@/components/features/reports/CreateReportDialog";
import { ReportList } from "@/components/features/reports/ReportList";
import { ReportEditor } from "@/components/features/reports/ReportEditor";
import { DeleteReportDialog } from "@/components/features/reports/DeleteReportDialog";

export function AdminReports() {
  const [selectedReportId, setSelectedReportId] = useState<number | null>(null);

  return (
    <div className="flex flex-col gap-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold font-heading text-white">Relatorios</h1>
        <CreateReportDialog />
      </div>
      <ReportList onSelect={setSelectedReportId} />
      {selectedReportId && (
        <ReportEditor
          reportId={selectedReportId}
          onClose={() => setSelectedReportId(null)}
        />
      )}
    </div>
  );
}
```

(Layout exato — tabs/stack/sidebar — e Claude's Discretion. O importante e que os 4 componentes orfaos sejam referenciados.)

### DashboardLayout nav item addition (Workstream 1)
```typescript
// Source: frontend/src/layouts/DashboardLayout.tsx linhas 17-24
// Adicionar import + entry
import {
  LayoutDashboard, Bell, FileText, Settings, LogOut,
  BrainCircuit, ShieldCheck,
  ShieldAlert,  // <-- NEW
} from "lucide-react";

const navItems = [
  { to: "/dashboard", label: "Vis\u00e3o Geral", icon: LayoutDashboard, end: true },
  { to: "/dashboard/alertas", label: "Alertas", icon: Bell },
  { to: "/dashboard/vulnerabilidades", label: "Vulnerabilidades", icon: ShieldAlert },  // <-- NEW (D-01)
  { to: "/dashboard/resumos-ai", label: "Resumos AI", icon: BrainCircuit },
  { to: "/dashboard/lgpd", label: "LGPD", icon: ShieldCheck },
  { to: "/dashboard/relatorios", label: "Relat\u00f3rios", icon: FileText },
  { to: "/dashboard/configuracoes", label: "Configura\u00e7\u00f5es", icon: Settings, dataTour: "settings" as const },
];
```

### App.tsx route additions (Workstream 1 + 3)
```typescript
// Source: frontend/src/App.tsx linhas 52-59 (dashboard block) + 62-71 (admin block)
// Dentro do <Route path="/dashboard" ...>:
<Route path="vulnerabilidades" element={<Vulnerabilities />} />  // W1

// Dentro do <Route path="/admin" ...>:
<Route path="relatorios" element={<AdminReports />} />  // W3
```

### session.flush audit grep
```bash
# Source: Phase 13-04 fix pattern + project structure
grep -rn "session\.flush(" backend/app/api/ | grep -v "_repo\|stripe_webhooks"
# Expected output: zero matches (stripe_webhooks.py has outer commit, repos are allowed)
# If matches found: add session.commit() before return, add regression test
```

### Regression test for persistence (D-20)
```python
# Source: backend/tests/conftest.py pattern + Phase 13-04 fix motivation
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

@pytest.mark.asyncio
async def test_profile_update_persists_across_sessions(async_client, test_engine, auth_helper):
    # Setup: login as client_user
    client_token = await _login_client_user(async_client, auth_helper)

    # Act: update profile via endpoint
    response = await async_client.put(
        "/api/client/settings/profile",
        json={"name": "New Name"},
        headers={"Authorization": f"Bearer {client_token}"},
    )
    assert response.status_code == 200

    # Assert: fresh session sees the new value (reproduces D-20 bug)
    session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as fresh_session:
        from app.models.client_user import ClientUser
        result = await fresh_session.execute(
            select(ClientUser).where(ClientUser.email == auth_helper["client_email"])
        )
        user = result.scalar_one()
        assert user.name == "New Name"  # Would fail if endpoint only called flush()
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Gemini com regex parsing do JSON | `response_mime_type="application/json"` + `response_schema=PydanticModel` | Google lancou structured output Sept 2024 (`google-genai >= 0.3`) | 99% menos falhas de parse; JSON sintatico garantido por grammar-guided decoding |
| Stripe PIX invite-only Brasil | PIX one-time publicly available, Pix Automatico ainda invite-only | 2025-04-30 per changelog Stripe | Subscription via PIX continua restrito; cartao + one-time PIX funciona |
| Alembic `op.execute("UPDATE ...")` com f-string | `op.execute(sa.text(...).bindparams(...))` | Padrao Alembic 1.5+ | Protecao contra SQL injection se env var contaminada |
| Celery beat `timezone="America/Sao_Paulo"` | `timezone="UTC"` + converter na aplicacao | Best practice Celery 5.x | Evita DST drift — ja aplicado em `celery_app.py` |
| `pip install` manual sem trackar | Fixar em `requirements.txt` | Forever | `google-genai` atualmente **nao esta** trackado — **FIX NECESSARIO** |

**Deprecated/outdated:**
- **OpenRouter API** (mencao em `ai_summary.py` comment linha 18) — foi substituido por Gemini na Phase 12. Comment obsoleto, nao impacta codigo.
- **`OPENROUTER_API_KEY=`** em `.env.example` — obsoleto, remover (oportunidade de polimento em W5 labels).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `google-genai 1.71.0` suporta `response_schema=PydanticClass` direto (nao precisa `model_json_schema()`) | Pattern 2 | MEDIUM — se versao mais antiga, usar `response_json_schema=MonthlyAdvisorContent.model_json_schema()` como fallback. Mitigacao: smoke test `generate_monthly_advisor` em dev antes de commitar |
| A2 | Stripe test mode aceita `payment_method_types=["card", "pix"]` em `mode="subscription"` sem CNPJ verification | Pitfall 5 | MEDIUM — se falhar, descer para `["card"]` em subscription e documentar como Open Question. Smoke test D-19 cobre |
| A3 | Nenhum endpoint API em `backend/app/api/` alem de `client_api/settings.py` tinha bug de `flush()` sem commit (Phase 13 ja cobriu o que importava) | Pitfall 1 | LOW — grep verificado em backend/app/api/, so `stripe_webhooks.py` aparece e esta correto. Audit W5 e preventivo |
| A4 | `AI_MODEL = "gemini-3.1-flash-lite-preview"` suporta `response_schema` structured output | Pattern 2 | MEDIUM — modelos Gemini 3.x devem herdar o recurso 2.5+, mas versao em config.py e "preview" e pode ter limitacoes. Fallback: trocar para `gemini-2.5-flash` se schema rejeitado |
| A5 | Pipeline de alertas HIGH/CRITICAL CVE em `cve_scanner.py` ja manda para aba Alertas sem necessitar mudanca | CVE workstream specifics | HIGH confidence (verified in cve_scanner.py linhas 144-170) — nao precisa mudar. Novo endpoint `/api/client/cves` so adiciona view detalhada |
| A6 | "Demo Corp" seed so existe em `backend/seeds/seed_monitor_data.py` (nao em outros seeds) | Runtime State Inventory | LOW — grep confirmou 1 arquivo. Se outro seed referencia, adicionar remove |
| A7 | Frontend `package.json` tem `lucide-react` + `@tanstack/react-query` em versoes compativeis com v3.0 | Standard Stack | LOW — uso ja existente em `DashboardLayout.tsx`, `AdminLayout.tsx`, `AdminClients.tsx`. Verificar com `cat frontend/package.json` antes de plan |
| A8 | `NVD_API_KEY` no `.env` de dev pode estar vazio (scan demora mas funciona) | Pitfall 6 | LOW — cve_service.py ja trata None case. Documentar em README |
| A9 | `get_db_tenant` + `get_current_client_user` em cadeia no novo endpoint funcionam sem modificar `deps.py` | Pattern 1 | MEDIUM — padrao nao e usado em `client_api/dashboard.py` (usa `get_db` + filter). E a primeira vez que um client_api endpoint usa `get_db_tenant`. Testar no smoke test |
| A10 | Test `test_celery_beat_tasks.py` pode ser renomeado/atualizado sem quebrar CI | Pitfall 8 | LOW — arquivo isolado, so assertions a trocar. Review manual do diff resolve |

## Open Questions (RESOLVED)

1. **Stripe PIX em subscription mode funciona em test mode sem verification Brasil?**
   - What we know: `BillingService.create_checkout_session` ja passa `pix` em `payment_method_types` quando flag ligada. Stripe docs dizem PIX recurring e invite-only.
   - What's unclear: Se `mode="subscription"` com `payment_method_types=["card", "pix"]` no checkout retorna erro ou silenciosamente ignora PIX em test mode.
   - Recommendation: Smoke test E2E (D-19) testa cartao primeiro. Se PIX falhar, plan 14-04 descer para `["card"]` em subscription e documentar que PIX fica pendente de Pix Automatico invite.
   - **RESOLVED:** Plan 14-04 Task 5 (smoke test) validara com cartao 4242 primeiro. Se PIX falhar em test mode, fallback documentado: setar `STRIPE_PIX_ENABLED=false` e rodar apenas com `payment_method_types=["card"]`. Instrucoes de fallback ja presentes nas instrucoes do checkpoint human-verify do smoke test (14-04 Task 5). PIX reativa apenas quando Pix Automatico invite for liberado pela Stripe.

2. **`CveFinding.fixed_version` + `.remediation` — adicionar colunas ou usar template string?**
   - What we know: Schema atual nao tem esses campos. D-02 lista como obrigatorios.
   - What's unclear: Se o planner/usuario quer adicionar migracao nova ou usar template.
   - Recommendation: **Opcao 3** (template string no API layer). Pergunta ao usuario em /gsd-plan-phase se preferir migracao.
   - **RESOLVED:** Orchestrator amendment 1 locked "template string no API layer". `/api/client/cves` sintetiza `remediation` via template `f"Atualize {technology_name}..."` e expoe `fixed_version: null` (campo existe no schema Pydantic, valor sempre None). Zero migracao, zero coluna nova no model `CveFinding`. Implementacao em plan 14-01 Task 1 sub-step 1a (_build_remediation helper).

3. **`test_celery_beat_tasks.py` — atualizar `EXPECTED_TASKS` e trocar nome do test?**
   - What we know: D-10 so fala do count.
   - What's unclear: Se o nome do test deve mudar de `test_beat_schedule_has_15_tasks` para `test_beat_schedule_has_16_tasks`.
   - Recommendation: Renomear + atualizar lista. Cosmetica mas evita confusao futura.
   - **RESOLVED:** Manter o nome do test function generico (ou atualizar o numero no nome apenas se ja estiver hardcoded) — NAO renomear gratuitamente. Apenas atualizar o valor da assertion (`== 15` -> `== 16`) + adicionar nova tupla em `EXPECTED_TASKS`. Renomear funcoes de teste quebra historia de IDE test discovery sem beneficio real. Plan 14-02 Task 2 amendment 2 cobre a dupla edicao (assertion + lista parametrize).

4. **Empty state do Monthly Advisor — calcular "proxima data" em frontend ou backend?**
   - What we know: D-08 exige copy com "proxima data formatada dia 1".
   - What's unclear: Se calculo e client-side (date-fns) ou backend retorna o campo.
   - Recommendation: Frontend (date-fns ja usado em `AdminClients.tsx`), simplicidade.
   - **RESOLVED:** Frontend calcula via `new Date(year, month+1, 1)` + `toLocaleDateString("pt-BR", ...)` como fallback puro, OU via date-fns `addMonths + startOfMonth + format` se ja estiver no package.json. Sem backend call extra — a proxima execucao do beat e deterministica (dia 1 do proximo mes as 07:00 UTC) e pode ser computada client-side. Implementacao em plan 14-02 Task 3 sub-step 3e (MonthlyAdvisorEmptyState component).

5. **"Recent Signups" 30d — filter ja esta correto em `admin_metrics.py` linha 73-78?**
   - What we know: Codigo verificado: `datetime.utcnow() - timedelta(days=30)` → `Client.created_at >= thirty_days_ago`.
   - What's unclear: D-22 pediu validar. A query esta correta, mas **o frontend pode estar exibindo diferente**. Checar `AdminMetrics.tsx` para garantir que badge "Pendente"/"Ativo" bate com `setup_status`.
   - Recommendation: Plan 14-05 verifica no frontend AdminMetrics.tsx (nao so backend).
   - **RESOLVED:** Plan 14-05 Task 3 audita ambos os lados (backend query em `admin_metrics.py` via 3 integration tests + frontend `AdminMetrics.tsx` via grep + manual badge rendering check) para confirmar distincao pending/active. Se o schema backend nao expoe `setup_status`, 14-05 Task 3 adiciona o campo in-line. Se o frontend usa badge errado (generico para todos os status), 14-05 Task 3 corrige com badge keyed-off em `client.setup_status`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.14 | All backend | ✓ | 3.14 (verified via `python --version` in Bash call) | — |
| `google-genai` | Gemini SDK | ✓ (manual install) | 1.71.0 | **Fragil — nao esta em requirements.txt**, adicionar em W2 |
| `stripe` | Billing | ✓ | 15.0.1 | — |
| `alembic` | Migracoes | ✓ | 1.18.4 | — |
| `nvdlib` | CVE service | ✓ | 0.8.3 | — |
| Stripe CLI | `stripe listen` para webhook local | ? (nao testado no box dev) | — | Instalar via https://docs.stripe.com/stripe-cli/install — winget `stripe/stripe-cli/stripe` ou Chocolatey |
| Stripe Dashboard account (test mode) | Criar produto "Completo" + price | ? (operador deve criar) | — | **Pre-requisito manual para D-17** — sem Price ID, migracao 018 no-ops |
| Gemini API key (`GEMINI_API_KEY`) | Monthly advisor + daily summary | ? (dev box pode ter) | — | Sem chave, `_get_client()` retorna None → task loga warning e pula |
| `NVD_API_KEY` | CVE scanner rate | ? (likely empty) | — | Sem chave, delay 6s por query — scan demora mas funciona |

**Missing dependencies with no fallback:**
- Stripe Dashboard account test mode com produto "Completo" criado — **D-19 smoke test nao roda sem isso**

**Missing dependencies with fallback:**
- Stripe CLI — instalar antes do smoke test
- GEMINI_API_KEY — obrigatorio para W2; sem ele task loga warning e monthly advisor nunca gera (entao empty state de D-08 fica permanente — UX degradada mas nao quebra)
- NVD_API_KEY — aumenta tempo de scan mas nao bloqueia

**Blocking actions before plan execution:**
1. Operador cria Stripe Dashboard account test mode (5 min via https://dashboard.stripe.com/register?test=true)
2. Operador cria Product "Completo" + recurring Price R$600/mes em test mode
3. Operador copia `price_xxxxxxx` para `STRIPE_PRICE_ID_COMPLETO` em `backend/.env`
4. Operador instala Stripe CLI via winget (Windows) ou download direto
5. Operador garante `GEMINI_API_KEY` valido em `backend/.env` para W2

## Validation Architecture

**`nyquist_validation: true`** em `.planning/config.json` → incluir esta secao.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 8.3.5` + `pytest-asyncio 0.26.0` + `httpx 0.28.1` (ASGITransport) |
| Config file | `backend/pyproject.toml` (pytest section) + `backend/tests/conftest.py` (fixtures) |
| Quick run command | `cd backend && pytest tests/test_celery_beat_tasks.py -x` |
| Full suite command | `cd backend && pytest` |

### Decision → Test Map

| D-XX | Behavior | Test Type | Automated Command | File Exists? |
|------|----------|-----------|-------------------|--------------|
| D-01 | Nav item "Vulnerabilidades" em DashboardLayout | manual UX (frontend visual) | `pnpm --filter frontend test` ou visual verification | Wave 0: no frontend smoke test for nav |
| D-02 | Endpoint `/api/client/cves` retorna CveFindings agrupados/filtrados por tech + severity | integration | `pytest backend/tests/test_client_cves.py -x` | ❌ criar em Wave 0 |
| D-03 | `compute_cve_indicator` retorna `crit`/`warn`/`ok` conforme thresholds | unit | `pytest backend/tests/test_indicator_service.py::test_cve_indicator -x` | ❌ criar em Wave 0 (arquivo `test_indicator_service.py` pode nao existir ainda) |
| D-04 | Endpoint filtra por `client_user.client_id` do JWT, 401 sem token, 200 com token valido | integration (security) | `pytest backend/tests/test_client_cves.py::test_auth_isolation -x` | ❌ criar em Wave 0 |
| D-05 | Query usa RLS via `get_db_tenant`, tenant diferente nao ve CVEs | integration (RLS) | `pytest backend/tests/test_client_cves.py::test_rls_isolation -x` | ❌ criar em Wave 0 |
| D-06 | `MonthlyAdvisorContent` Pydantic schema valida JSON com priorities[]/summary/score_trajectory | unit | `pytest backend/tests/test_ai_summary_service.py::test_monthly_advisor_schema -x` | ❌ criar em Wave 0 (arquivo pode ja existir) |
| D-07 | Nova task Celery `generate_monthly_advisors` registrada + schedule dia 1 07:00 UTC | unit (beat_schedule) | `pytest backend/tests/test_celery_beat_tasks.py -x` | ✅ existe — atualizar assertions |
| D-08 | Empty state do advisor renderiza copy com proxima data | manual UX | — | Wave 0: visual check |
| D-09 | `generate_monthly_advisor(client_id, events_data)` callable sem erro com mock Gemini | unit (mock) | `pytest backend/tests/test_ai_summary_service.py::test_monthly_advisor_generation -x` | ❌ criar em Wave 0 |
| D-10 | `beat_schedule` tem 16 entries + `EXPECTED_TASKS` parametrize inclui nova task | unit | `pytest backend/tests/test_celery_beat_tasks.py -x` | ✅ existe — atualizar tanto o `len==15` quanto a lista `EXPECTED_TASKS` |
| D-11 | `POST /api/clients/{id}/activate` nao bloqueia em falha de scan individual | integration (mock scan failure) | `pytest backend/tests/test_clients.py::test_activate_tolerates_scan_failure -x` | ❌ criar em Wave 0 (arquivo `test_clients.py` pode existir) |
| D-12 | Botao "Ativar" em AdminClients.tsx — frontend | manual UX | — | Wave 0: visual + manual click test |
| D-13 | Scans disparam async via Celery `.delay()`, endpoint retorna 200 em < 500ms | integration (timing) | `pytest backend/tests/test_clients.py::test_activate_response_time -x` | ❌ criar em Wave 0 |
| D-14 | `AdminReports.tsx` renderiza sem erro importando os 4 componentes orfaos | manual UX | — | Wave 0: visual + `pnpm --filter frontend build` |
| D-15 | Rota `/admin/relatorios` + nav item aparecem no AdminLayout | manual UX | — | Wave 0: visual check |
| D-16 | `STRIPE_PIX_ENABLED=true` passa `pix` em `payment_method_types` | unit | `pytest backend/tests/test_billing_service.py::test_pix_enabled -x` | ✅ provavelmente ja existe em test_billing_service.py |
| D-17 | Migracao 018 UPDATE `stripe_price_id` quando env var setada, no-op quando vazia | integration (alembic + dbfixture) | `pytest backend/tests/test_migrations.py::test_018_seed_stripe -x` | ❌ criar em Wave 0 |
| D-18 | `.env.example` tem todas as keys documentadas | manual verification | `grep -E "STRIPE_(SECRET_KEY\|WEBHOOK_SECRET\|PIX_ENABLED\|PRICE_ID)" backend/.env.example` | Wave 0: grep check |
| D-19 | Smoke test E2E: admin envia link → checkout → webhook → active | **manual-only (Stripe CLI)** | `stripe trigger payment_intent.succeeded` OR manual via browser | Wave 0: documentar playbook em README |
| D-20 | Zero `session.flush()` sem commit em `backend/app/api/` UPDATE endpoints + regression test persiste apos reload | unit + integration | `pytest backend/tests/test_settings_persistence.py -x` + grep audit | ❌ criar em Wave 0 |
| D-21 | Seed nao cria Demo Corp | unit (seed smoke) | `pytest backend/tests/test_seeds.py::test_no_demo_corp -x` | ❌ criar em Wave 0 |
| D-22 | `admin_metrics.recent_clients` tem campo `setup_status` e filter 30d | integration | `pytest backend/tests/test_admin_metrics.py::test_recent_signups_filter -x` | ❌ criar em Wave 0 (arquivo pode existir) |
| D-23 | Audit SQL de `max(updated_at)` documentado em 14-05 plan | **manual SQL + doc-only** | — | Nao automatizavel — verification output vai para plan summary |

### Sampling Rate
- **Per task commit:** `pytest backend/tests/test_celery_beat_tasks.py backend/tests/test_client_cves.py backend/tests/test_ai_summary_service.py -x`
- **Per wave merge:** `cd backend && pytest -x` (full suite)
- **Phase gate:** Full backend suite green + manual Stripe E2E executado + visual check de 4 novas paginas antes de `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_client_cves.py` — endpoint + RLS + auth isolation (D-02, D-04, D-05)
- [ ] `backend/tests/test_indicator_service.py::test_cve_indicator` — compute_cve_indicator thresholds (D-03)
- [ ] `backend/tests/test_ai_summary_service.py::test_monthly_advisor_*` — schema validation + generation mock (D-06, D-09)
- [ ] `backend/tests/test_clients.py::test_activate_*` — scan tolerance + timing (D-11, D-13)
- [ ] `backend/tests/test_migrations.py::test_018_seed_stripe` — alembic migration (D-17)
- [ ] `backend/tests/test_settings_persistence.py` — regression test reloading session (D-20)
- [ ] `backend/tests/test_seeds.py::test_no_demo_corp` — smoke (D-21)
- [ ] `backend/tests/test_admin_metrics.py::test_recent_signups_filter` — metric correctness (D-22)
- [ ] Update `backend/tests/test_celery_beat_tasks.py`: `len == 15` → `== 16` + add to `EXPECTED_TASKS` (D-07, D-10)
- [ ] README section: "Testing Stripe webhook locally with stripe listen" (D-19)

## Security Domain

`security_enforcement` nao esta explicitamente `false` em config.json → **incluir**.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | **yes** | Novo endpoint `/api/client/cves` usa `get_current_client_user` (Supabase JWT ES256/HS256); novo endpoint admin `POST /api/clients/{id}/generate-advisor` usa `get_current_user` (cookie operador) |
| V3 Session Management | **yes** | `session_token` cookie http-only + `expires_at` check em `AuthService.validate_session` — ja ativo |
| V4 Access Control | **yes** | RLS via `get_db_tenant` para `cve_findings` + `client_id` filter no WHERE (belt-and-suspenders); LGPD Art. 46 — admin "Gerar advisor" endpoint NAO retorna conteudo, so dispatch status |
| V5 Input Validation | **yes** | Pydantic schemas para request body (`ClientCveResponse`, `MonthlyAdvisorContent`, migration env var sanitizada via `.strip()`); Query params `severity` e `technology_id` usar Pydantic `Query` |
| V6 Cryptography | **yes** | Stripe webhook signature verification via `stripe.Webhook.construct_event` (ja implementado); `STRIPE_WEBHOOK_SECRET` em env — nunca hard-coded; env var `STRIPE_PRICE_ID_COMPLETO` nao e segredo, mas tratada com SQL bindparams (nao f-string) para defense-in-depth contra injection |
| V7 Error Handling | **yes** | Nao expor stack traces no frontend — toast mostra `ApiError.message` (padrao ja usado em Phase 13-04 fix) |
| V8 Data Protection | **yes** | LGPD Art. 46 — admin nao le conteudo do Monthly Advisor; novo endpoint cliente retorna so CVEs do proprio client_id |
| V9 Communication | no | HTTPS/TLS handled by Cloudflare Tunnel em prod — nao escopo da Fase 14 |
| V10 Malicious Code | no | Nao aplicavel a esta fase |
| V11 Business Logic | **yes** | Rate limit em `/api/client/cves` (30/min) e novo endpoint admin advisor (10/min) para prevenir abuse; ativacao de cliente nao pode bloquear operador (D-13) |
| V12 Files and Resources | **yes** | Componentes orfaos de reports (PDF via Playwright) — verificar que CreateReportDialog valida input antes de dispatch |
| V13 API and Web Service | **yes** | Novos endpoints seguem padrao `/api/client/*` (Supabase JWT) vs `/api/admin/*` (operator cookie); OpenAPI spec atualizado automaticamente |
| V14 Configuration | **yes** | `.env.example` nao pode conter chaves reais; migracao 018 no-op se env var vazia (fail-safe) |

### Known Threat Patterns for FastAPI + Stripe + Gemini

| Pattern | STRIPE | Standard Mitigation |
|---------|--------|---------------------|
| Broken tenant isolation (IDOR) em `/api/client/cves` | Information Disclosure | `client_id` filter **sempre** do JWT (`client_user.client_id`), nunca do query param; `get_db_tenant` defense-in-depth via RLS |
| Stripe webhook replay / forgery | Tampering | Ja mitigado: `stripe_events` table + signature verification (stripe_webhooks.py) |
| Gemini prompt injection (events_data vindos do banco) | Tampering (downstream) | `events_data` e dict controlado pelo servidor, nao entrada do usuario direta; risco baixo. **Nao concatenar** user input diretamente no prompt |
| Stripe price_id manipulation via env var | Tampering | Usar `op.execute(text(...).bindparams(...))` ao inves de f-string — ja recomendado acima |
| CVE data leak via error messages | Information Disclosure | Endpoint retorna 500 generico, nao expoe detalhes de SQL/RLS |
| Admin triggered advisor exposing client data in audit log | Data protection (LGPD) | `record_audit` logga so `action=generate_monthly_advisor` e `resource_id=client_id` — NUNCA o conteudo gerado |
| `generate-advisor` DoS via rapid dispatch | DoS (+ Gemini cost) | Rate limit `10/minute` + audit log permite bloqueio manual |
| Stripe checkout URL leakage via log | Confidentiality | Logger ja inclui `client.email` mas nao o `checkout_url` em nivel info (verificar billing_service.py) |
| Demo Corp leftover exposing fake data as real | Info integrity | D-21 remove seed + DELETE query para limpar linha residual |

**Nota LGPD Art. 46 (critico):** O botao "Gerar advisor agora" no admin UI **deve retornar** apenas `{"status": "dispatched"}` — NUNCA o conteudo do advisor. Operador nao ve dados de seguranca. Plan 14-02 deve explicitamente documentar isso em requirements do endpoint.

## Sources

### Primary (HIGH confidence)
- `backend/app/celery_app.py` linhas 22-83 — beat_schedule atual, padrao `crontab` monthly via `generate-monthly-reports`
- `backend/app/monitors/ai_summary.py` linhas 28-118 — padrao da task + `_generate_client_daily_summary` estrutura
- `backend/app/services/ai_summary_service.py` linhas 17-102 — `_get_client()` singleton, `generate_daily_summary` como template
- `backend/app/api/client_api/dashboard.py` linhas 49-150 — padrao client_api endpoint com `get_current_client_user`
- `backend/app/api/deps.py` linhas 132-148 — `get_db_tenant` RLS session wrapper implementation
- `backend/app/api/clients.py` linhas 221-244 — `activate_client` endpoint + `_dispatch_initial_scans` async pattern
- `backend/app/models/cve_finding.py` — schema verification (CONFIRMOU gap: no fixed_version/remediation columns)
- `backend/alembic/versions/016_create_billing_tables.py` + `017_rls_subscriptions.py` — padrao upgrade/downgrade
- `backend/app/services/indicator_service.py` linhas 1-160 — shape retornado por compute_*_indicator
- `backend/app/services/billing_service.py` linhas 77-110 — `create_checkout_session` atual com PIX
- `backend/app/api/stripe_webhooks.py` — verificado que session.flush() em W5 tem commit downstream
- `backend/tests/test_celery_beat_tasks.py` linhas 16-121 — `EXPECTED_TASKS` parametrize pattern
- `backend/tests/conftest.py` linhas 33-79 — pytest fixtures + `test_session` + `async_client` overrides
- `frontend/src/App.tsx` linhas 52-71 — v3.0 routing block structure
- `frontend/src/layouts/DashboardLayout.tsx` linhas 15-24 — navItems list structure
- `frontend/src/layouts/AdminLayout.tsx` linhas 15-21 — admin navItems list structure
- `frontend/src/pages/admin/AdminClients.tsx` — table + action cell pattern
- `.planning/phases/14-product-completeness/14-CONTEXT.md` — 23 locked decisions
- `.planning/phases/13-stabilization-audit/13-04-SUMMARY.md` — origem dos gaps + fix pattern de session.flush
- [Gemini Structured Output docs](https://ai.google.dev/gemini-api/docs/structured-output) — `response_mime_type` + `response_schema` API

### Secondary (MEDIUM confidence)
- `pip show google-genai stripe alembic nvdlib` — versoes instaladas verificadas
- [Stripe PIX docs](https://docs.stripe.com/payments/pix) — PIX subscription mode limitations (Pix Automatico invite-only)
- [Stripe testing docs](https://docs.stripe.com/testing) — cartao 4242 e Visa test, funciona em subscription mode
- [Stripe CLI docs](https://docs.stripe.com/stripe-cli) — stripe listen usage
- [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) — upgrade/downgrade + `op.execute`

### Tertiary (LOW confidence)
- [WebSearch "stripe listen forward-to localhost whsec"](https://github.com/stripe/stripe-cli/wiki/listen-command) — whsec_ format + session persistence behavior
- [WebSearch "celery beat crontab monthly UTC pitfall"](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html) — DST pitfalls (nao afeta Cyphron por usar UTC)

## Metadata

**Confidence breakdown:**
- Standard stack: **HIGH** — todas as bibliotecas ja instaladas e usadas; versoes verificadas via `pip show`
- Architecture: **HIGH** — todos os padroes ja existem no codigo (apenas 1 exceção: `get_db_tenant` seria primeira vez usado em `client_api/`)
- Pitfalls: **HIGH** — 9 pitfalls concretos derivados de grep + read do codigo real, nao de training data
- Stripe PIX specifics: **MEDIUM** — docs publicas confirmam invite-only de Pix Automatico mas nao clarificam test mode behavior; smoke test resolvera
- `fixed_version`/`remediation` gap: **HIGH** — verificado diretamente no model file
- `google-genai` missing from requirements.txt: **HIGH** — verificado diretamente no arquivo
- Test infrastructure (pytest): **HIGH** — `conftest.py` lido integralmente

**Research date:** 2026-04-10
**Valid until:** 2026-05-10 (30 days — stack estavel, sem API changes previstas nos SDKs usados)
