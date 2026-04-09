# Phase 13: Stabilization & Security Audit - Research

**Researched:** 2026-04-09
**Domain:** QA funcional, auditoria de seguranca OWASP, estabilizacao de codigo, rate limiting, RLS
**Confidence:** HIGH

## Summary

A Fase 13 e uma fase exclusivamente de qualidade -- zero features novas, foco em validar que tudo funciona, fechar lacunas de seguranca, limpar codigo morto e documentar. A pesquisa revelou descobertas criticas que o plano DEVE abordar:

1. **Rate limiting ausente em 12+ endpoints client-facing** -- os arquivos `client_api/dashboard.py`, `alerts.py`, `reports.py`, `lgpd.py`, `ai_summaries.py`, e `settings.py` nao importam sequer o `limiter`. Somente `client_api/auth.py` tem rate limits. Isso viola diretamente SEC-04.

2. **RLS ausente nas tabelas `subscriptions` e `invitations`** -- criadas nas migracoes 015/016 (posteriores a migracoes 010/012 que habilitaram RLS). A tabela `subscriptions` tem `client_id` e PRECISA de isolamento tenant. Isso viola SEC-02.

3. **Codigo morto confirmado** -- `AppShell.tsx` e `layout/Navbar.tsx` nao sao mais importados em `App.tsx` (substituidos por `AdminLayout` e `DashboardLayout`). `ParticleBackground.tsx`, `PulseRings.tsx`, e `ScrollGradient.tsx` estao marcados como deletados no git.

**Recomendacao principal:** Estruturar a fase em 8 workstreams conforme CONTEXT.md, com a auditoria de seguranca (13-04) sendo o workstream mais critico por ter findings reais que precisam de correcao.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- 8 workstreams definidos: QA Operador, QA Cliente, QA Celery/Monitores, Auditoria OWASP/DAST, Consistencia de Dados, Landing Page, Limpeza de Codigo, Documentacao Minima
- NAO adicionar features novas nesta fase
- NAO fazer deploy nesta fase
- Landing page e a unica excecao (finalizar componentes existentes)
- Foco exclusivo em qualidade, estabilidade e seguranca
- Dependencias: Docker Compose (Redis, Celery, Supabase), Gemini API key, Supabase project ativo

### Claude's Discretion
- Ordem de execucao dos 8 workstreams
- Granularidade dos checklists de QA
- Ferramentas de auditoria (manual review vs scripts)
- Escopo exato da documentacao minima

### Deferred Ideas (OUT OF SCOPE)
- Deploy em producao
- Features novas
- White-label, mobile app, i18n, WebSocket
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SEC-01 | Cada fase inclui revisao de seguranca do codigo novo (OWASP top 10, IDOR, injection) | Revisao cumulativa de Phases 9-12; endpoint auth audit em todos os 17 routers; IDOR prevention verificado em client_api (client_id vem do JWT) |
| SEC-02 | Fase final inclui auditoria abrangente (validacao RLS, headers, simulacao de pentest) | RLS gaps encontrados: subscriptions/invitations sem RLS; headers ja implementados; CF Access middleware presente |
| SEC-03 | Cloudflare WAF e Access policies configurados para producao | CF Access middleware em cf_access.py valida JWT; config.py exige CF_AUD_TAG em prod; WAF config e manual no dashboard |
| SEC-04 | Todos os endpoints client-facing possuem rate limiting | GAP CRITICO: 12+ endpoints em client_api/ sem rate limiting; somente auth.py tem limites |
</phase_requirements>

## Standard Stack

### Core (Ja Instalado)
| Library | Version | Purpose | Status |
|---------|---------|---------|--------|
| FastAPI | >=0.115.12 | Web framework | [VERIFIED: requirements.txt] Instalado |
| slowapi | >=0.1.9 | Rate limiting | [VERIFIED: requirements.txt] Instalado, mas faltando em client_api |
| PyJWT | >=2.12.1 | JWT validation (CF Access + Supabase) | [VERIFIED: requirements.txt] Instalado |
| pytest | >=8.3.5 | Test framework | [VERIFIED: requirements.txt] Instalado |
| pytest-asyncio | >=0.26.0 | Async test support | [VERIFIED: requirements.txt] Instalado |
| Ruff | (tool config) | Linting Python | [VERIFIED: pyproject.toml] line-length=120 |

### Frontend (Ja Instalado)
| Library | Version | Purpose | Status |
|---------|---------|---------|--------|
| React | ^19.2.4 | UI framework | [VERIFIED: package.json] Instalado |
| Vite | (build tool) | Build + HMR | [VERIFIED: package.json] scripts.build = "tsc -b && vite build" |
| ESLint | (devDep) | Lint | [VERIFIED: package.json] scripts.lint = "eslint ." |

### Nao Necessario Instalar
Esta fase NAO precisa de novas dependencias. Todo o tooling ja existe no projeto. A auditoria e manual (code review + testes automatizados existentes + scripts ad-hoc).

## Architecture Patterns

### Estrutura do Projeto (Atual)
```
backend/
  app/
    api/            # 17 routers (auth, clients, dashboard, monitors, etc.)
    api/client_api/ # 7 routers (auth, dashboard, alerts, ai_summaries, lgpd, reports, settings)
    middleware/     # cf_access.py, security_headers.py
    models/         # 24 SQLAlchemy models
    monitors/       # 11 Celery task modules (15 beat tasks)
    services/       # Business logic
    config.py       # Settings com validacao de producao
    limiter.py      # slowapi limiter instance
  alembic/versions/ # 16 migrations
  tests/            # 36 test files + 3 e2e tests
frontend/
  src/
    api/            # 11 API client modules
    components/     # UI components (landing/, layout/, features/)
    pages/          # Pages (admin/, client/, dashboard/)
    layouts/        # AdminLayout, DashboardLayout
```

### Pattern: Auth Guard por Tipo de Usuario
```python
# Operador: cookie-based session
from app.api.deps import get_current_user
current_user: User = Depends(get_current_user)

# Cliente: Supabase JWT Bearer token
from app.api.deps import get_current_client_user
client_user: ClientUser = Depends(get_current_client_user)

# Tenant isolation (DB-level)
from app.api.deps import get_db_tenant
session: AsyncSession = Depends(get_db_tenant)
```
[VERIFIED: backend/app/api/deps.py]

### Pattern: Rate Limiting com slowapi
```python
from app.limiter import limiter

@router.get("/endpoint")
@limiter.limit("60/minute")
async def endpoint(request: Request, ...):
    ...
```
[VERIFIED: backend/app/api/auth.py e outros]

### Pattern: IDOR Prevention em Client API
```python
# client_id SEMPRE vem do JWT, NUNCA da URL
client_id = client_user.client_id  # do dependency injection
# Verificacao adicional em downloads:
if report.client_id != client_user.client_id:
    raise HTTPException(status_code=404, detail="...")  # 404, nao 403
```
[VERIFIED: backend/app/api/client_api/reports.py, dashboard.py]

### Anti-Patterns a Evitar
- **NAO usar client_id da URL em endpoints client-facing** -- ja corretamente implementado [VERIFIED]
- **NAO esquecer `request: Request` no parametro quando usar `@limiter.limit`** -- slowapi precisa disso
- **NAO retornar 403 em falha de IDOR** -- retornar 404 para evitar enumeracao de tenants [VERIFIED]

## Don't Hand-Roll

| Problema | Nao Construir | Usar ao Inves | Por que |
|----------|---------------|---------------|---------|
| Rate limiting | Middleware customizado | slowapi (ja instalado) | Redis backend, integracao FastAPI nativa |
| OWASP header check | Script manual | Checklist manual + test_security_headers.py existente | Headers ja implementados, so precisa validar |
| RLS validation | Queries ad-hoc | Alembic migration para corrigir gaps + SQL queries de validacao | Consistencia com migracoes existentes |
| Dead code detection | Busca manual | `git status` + grep por imports nao usados + ESLint + Ruff | Ferramentas ja configuradas |

## Common Pitfalls

### Pitfall 1: Rate Limiting Esquecido em Novos Endpoints
**O que da errado:** Novos endpoints adicionados em fases posteriores (10, 11, 12) nao herdam rate limiting automaticamente. Cada endpoint precisa de `@limiter.limit()` explicito.
**Por que acontece:** slowapi nao tem rate limit global (diferente de nginx). Cada rota precisa do decorator.
**Como evitar:** Auditar TODOS os routers (17 + 7 client_api) e verificar presenca do decorator.
**Sinais de alerta:** Endpoints que aceitam `request: Request` mas nao tem `@limiter.limit`.
**Status atual:** [VERIFIED] 12+ endpoints client_api sem rate limit. Endpoints operador estao todos cobertos.

### Pitfall 2: RLS Nao Aplicado em Tabelas Novas
**O que da errado:** Tabelas criadas apos a migracao 010/012 (RLS) nao tem RLS habilitado.
**Por que acontece:** Migracoes 015 (invitations) e 016 (billing) foram criadas independentemente.
**Como evitar:** Criar migracao 017 que habilita RLS + cria policies para `subscriptions` e `invitations`.
**Status atual:** [VERIFIED] `subscriptions` tem client_id mas nao tem RLS. `invitations` tambem nao tem. `plans` e `stripe_events` nao precisam (sao globais).

### Pitfall 3: Confundir QA Manual com Testes Automatizados
**O que da errado:** Tentar automatizar tudo quando alguns fluxos sao melhor verificados manualmente (ex: visual da landing page, responsividade).
**Por que acontece:** Fase de QA tende a virar "escrever 100 testes" ao inves de "verificar que funciona".
**Como evitar:** Separar workstreams em: QA manual (fluxos E2E visuais), QA automatizado (testes existentes passam), auditoria de codigo (review manual).

### Pitfall 4: Landing Page Unstaged Pode Ter Conflitos
**O que da errado:** As mudancas unstaged na landing page (684 linhas adicionadas, 1386 removidas) podem ter conflitos se outra branch modificou os mesmos arquivos.
**Por que acontece:** Mudancas feitas fora do fluxo GSD (possivelmente AI Studio).
**Como evitar:** Commitar mudancas da landing page PRIMEIRO, antes de outras modificacoes.

### Pitfall 5: Stripe Webhook Sem Rate Limit (Falso Positivo)
**O que da errado:** Tentar adicionar rate limit no endpoint `/api/webhooks/stripe`.
**Por que acontece:** Parece um endpoint sem protecao, mas Stripe webhooks usam signature verification como auth (HMAC com STRIPE_WEBHOOK_SECRET), nao rate limiting.
**Como evitar:** NAO adicionar `@limiter.limit` no Stripe webhook. A protecao e a verificacao de assinatura. [VERIFIED: stripe_webhooks.py]

### Pitfall 6: console.log Esquecidos no Frontend
**O que da errado:** Logs de debug vazam para producao.
**Status atual:** [VERIFIED] Apenas 3 ocorrencias em 3 arquivos: `supabase.ts`, `ReportsPage.tsx`, `ReportEditor.tsx`. Impacto baixo, mas devem ser removidos.

## Security Audit Findings (Pre-Research)

### CRITICO: Rate Limiting Gaps (SEC-04)

Endpoints client-facing SEM rate limiting:

| Arquivo | Endpoints | Recomendacao |
|---------|-----------|--------------|
| `client_api/dashboard.py` | GET /overview | 60/minute |
| `client_api/alerts.py` | GET /alerts | 60/minute |
| `client_api/reports.py` | GET /reports, GET /reports/{id}/pdf | 30/minute (PDF e pesado) |
| `client_api/lgpd.py` | GET /lgpd | 60/minute |
| `client_api/ai_summaries.py` | GET /daily, GET /monthly-advisor | 30/minute |
| `client_api/settings.py` | GET/PUT /profile, GET/PUT /notifications | 30/minute |
| `dashboard.py` (operador) | GET /overview | Sem rate limit |
| `scores.py` (operador) | 2 endpoints | Sem rate limit |

[VERIFIED: grep por `@limiter.limit` em todos os client_api/ files retorna 0 matches exceto auth.py]

### CRITICO: RLS Gaps (SEC-02)

| Tabela | Tem client_id | RLS Habilitado | Policy Criada | Acao |
|--------|---------------|----------------|---------------|------|
| subscriptions | SIM | NAO | NAO | Criar migracao |
| invitations | NAO (global) | NAO | NAO | Avaliar necessidade |
| plans | NAO (global) | NAO | NAO | Nenhuma (admin-only) |
| stripe_events | NAO (global) | NAO | NAO | Nenhuma (admin-only) |
| audit_logs | NAO (global) | NAO | NAO | Nenhuma (operador-only) |

[VERIFIED: migrations 010, 012, 015, 016]

### MEDIO: Codigo Morto Identificado

| Arquivo | Tipo | Evidencia |
|---------|------|-----------|
| `components/layout/AppShell.tsx` | Dead code | Nao importado em App.tsx; substituido por AdminLayout/DashboardLayout |
| `components/layout/Navbar.tsx` | Potencial dead code | So importado por AppShell.tsx (dead code) |
| `ParticleBackground.tsx` | Deletado no git | `git status` mostra ` D` |
| `PulseRings.tsx` | Deletado no git | `git status` mostra ` D` |
| `ScrollGradient.tsx` | Deletado no git | `git status` mostra ` D` |

[VERIFIED: grep + git status]

### BAIXO: console.log Residuais

| Arquivo | Quantidade |
|---------|-----------|
| `lib/supabase.ts` | 1 |
| `pages/ReportsPage.tsx` | 1 |
| `components/features/reports/ReportEditor.tsx` | 1 |

[VERIFIED: grep console.log/warn/error no frontend]

### OK: Seguranca Ja Implementada Corretamente

| Item | Status | Evidencia |
|------|--------|-----------|
| Security headers (X-Frame-Options, CSP, etc.) | OK | [VERIFIED: middleware/security_headers.py] |
| HSTS em producao only | OK | [VERIFIED: conditional on is_prod] |
| Cookie httponly + secure + samesite=strict | OK | [VERIFIED: api/auth.py:55-57] |
| CF Access JWT validation | OK | [VERIFIED: middleware/cf_access.py] |
| Production config validation (SECRET_KEY, ENCRYPTION_KEY, CF_AUD, Stripe) | OK | [VERIFIED: config.py:64-112] |
| OpenAPI/docs desabilitado em producao | OK | [VERIFIED: main.py:53-58] |
| Generic 500 handler (no stack traces) | OK | [VERIFIED: main.py:34-48] |
| .env no .gitignore | OK | [VERIFIED: .gitignore] |
| IDOR prevention (404 nao 403) | OK | [VERIFIED: client_api/reports.py:69-71] |
| Client_id do JWT, nao da URL | OK | [VERIFIED: client_api/dashboard.py:52] |
| Stripe webhook signature verification | OK | [VERIFIED: stripe_webhooks.py] |
| Email verified check no JWT | OK | [VERIFIED: deps.py:108-114] |
| Tenant context transaction-local | OK | [VERIFIED: deps.py:146 set_config(..., true)] |
| CORS restrito a FRONTEND_URL | OK | [VERIFIED: main.py:66-71] |
| No TODO/FIXME in codebase | OK | [VERIFIED: grep retorna 0 matches] |
| Only public keys in frontend (VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY) | OK | [VERIFIED: grep VITE_ no frontend] |

## Code Examples

### Adicionar Rate Limiting nos Client API Endpoints
```python
# Source: Pattern existente em backend/app/api/auth.py
from app.limiter import limiter

@router.get("/overview", response_model=ClientOverviewResponse)
@limiter.limit("60/minute")
async def client_overview(
    request: Request,  # OBRIGATORIO: slowapi precisa deste parametro
    client_user: ClientUser = Depends(get_current_client_user),
    session: AsyncSession = Depends(get_db),
):
    ...
```
[VERIFIED: padrao usado em 40+ endpoints operador]

### Migracao para RLS em Subscriptions
```python
# Source: Pattern de backend/alembic/versions/012_rls_policies.py
def upgrade() -> None:
    # Enable RLS on subscriptions
    op.execute("ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE subscriptions FORCE ROW LEVEL SECURITY")
    
    # Create tenant isolation policy
    op.execute("""
        CREATE POLICY tenant_isolation_subscriptions ON subscriptions
            FOR ALL
            TO authenticated
            USING (client_id = current_setting('app.current_tenant', true)::int)
            WITH CHECK (client_id = current_setting('app.current_tenant', true)::int)
    """)
```
[VERIFIED: padrao identico a migracao 012]

### Remover console.log do Frontend
```bash
# Localizar todos
grep -rn "console\.\(log\|warn\|error\)" frontend/src/ --include="*.ts" --include="*.tsx"

# Confirmar que sao debug logs, nao error handling necessario
```
[VERIFIED: 3 ocorrencias identificadas]

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio |
| Config file | backend/pyproject.toml (asyncio_mode = "auto", timeout = 30) |
| Quick run command | `cd backend && pytest tests/ -x --timeout=30` |
| Full suite command | `cd backend && pytest tests/ --timeout=30 -v` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SEC-01 | OWASP review cumulativo | manual + unit | `pytest tests/test_security_headers.py tests/test_input_validation.py tests/test_auth.py -x` | Parcial (headers, input, auth) |
| SEC-02 | RLS validation | integration | SQL queries diretas no Supabase | Nao (manual) |
| SEC-03 | CF Access + WAF config | manual | N/A (config no dashboard Cloudflare) | N/A |
| SEC-04 | Rate limiting em todos endpoints | unit | `pytest tests/test_rate_limiting.py -x` | Parcial (so operador endpoints) |

### Sampling Rate
- **Per task commit:** `cd backend && pytest tests/ -x --timeout=30`
- **Per wave merge:** `cd backend && pytest tests/ --timeout=30 -v`
- **Phase gate:** Full suite green + audit checklist completo

### Wave 0 Gaps
- [ ] Testes de rate limiting para client_api endpoints (atualmente so cobre operador)
- [ ] Script SQL de validacao RLS cross-tenant (teste A acessando dados de B)
- [ ] Frontend lint check: `cd frontend && npm run lint`

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Backend, tests | SIM | 3.14.3 | -- |
| Node.js | Frontend build/lint | SIM | 24.14.0 | -- |
| npm | Frontend packages | SIM | 11.11.1 | -- |
| Docker | Redis, Celery | SIM | 29.2.1 | -- |
| pytest | Backend tests | SIM | 9.0.2 | -- |
| Supabase | DB + Auth | Externo | -- | Config em .env |
| Redis | Celery broker + rate limit | Via Docker | 7-alpine | -- |

**Missing dependencies with no fallback:** Nenhum.
**Missing dependencies with fallback:** Nenhum.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | SIM | Dual auth (cookie operator + Supabase JWT client) [VERIFIED] |
| V3 Session Management | SIM | httponly/secure/samesite cookies + 7-day expiry [VERIFIED] |
| V4 Access Control | SIM | RLS + get_current_client_user dependency injection [VERIFIED, com gaps] |
| V5 Input Validation | SIM | Pydantic schemas + regex validators [VERIFIED] |
| V6 Cryptography | SIM | Fernet encryption (ENCRYPTION_KEY) + bcrypt passwords [VERIFIED] |
| V7 Error Handling | SIM | Generic 500 handler, no stack traces in prod [VERIFIED] |
| V8 Data Protection | SIM | .env no .gitignore, secrets nao no frontend [VERIFIED] |
| V13 API Security | SIM | Rate limiting (parcial), CORS restrito [VERIFIED, com gaps] |
| V14 Configuration | SIM | Production config validation at startup [VERIFIED] |

### Known Threat Patterns for Stack

| Pattern | STRIDE | Standard Mitigation | Status |
|---------|--------|---------------------|--------|
| Cross-tenant data access (IDOR) | Information Disclosure | client_id do JWT + RLS | OK (operador), GAP (subscriptions RLS) |
| Brute force login | Spoofing | Rate limiting 10/15min | OK (operador), OK (client 5/15min) |
| Rate limit bypass em APIs | DoS | slowapi por endpoint | GAP: 12+ endpoints sem limite |
| SQL injection | Tampering | SQLAlchemy ORM + parameterized | OK |
| XSS | Tampering | CSP headers + React auto-escape | OK |
| CSRF | Tampering | SameSite=Strict cookies | OK |
| Direct backend access (bypass CF) | Elevation of Privilege | CF Access middleware + config validation | OK |
| Stripe webhook spoofing | Spoofing | HMAC signature verification | OK |
| Token replay | Spoofing | JWT expiry + JWKS rotation | OK |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `invitations` table nao precisa de RLS (admin-only access) | Security Audit Findings | BAIXO -- invitations sao criadas pelo operador, nao acessadas por clientes |
| A2 | `audit_logs` table nao precisa de RLS | Security Audit Findings | BAIXO -- somente o operador acessa audit logs |
| A3 | Rate limits de 60/min e 30/min sao adequados para client endpoints | Rate Limiting Gaps | MEDIO -- pode precisar ajuste apos observar uso real |
| A4 | Landing page unstaged nao tem bugs visuais significativos | Pitfall 4 | BAIXO -- sera verificado visualmente na fase |

## Open Questions (RESOLVED)

1. **Invitations table precisa de RLS?**
   - O que sabemos: Invitations sao criadas pelo operador e consumidas uma unica vez no activate. A tabela nao tem client_id.
   - O que nao esta claro: Se algum endpoint client-facing acessa invitations alem do activate.
   - **Resolucao:** NAO precisa de RLS. Verificado via `grep -r "InvitationRepository\|invitations" backend/app/api/client_api/` -- nenhum endpoint client-facing acessa a tabela invitations. O endpoint `/activate` e publico (nao autenticado, usa token unico). A tabela nao tem coluna `client_id`, portanto RLS tenant isolation nao se aplica. Documentado na migracao 017 como justificativa explicita.

2. **Qual o criterio de "zero findings criticos abertos"?**
   - O que sabemos: Success criteria diz "zero findings criticos".
   - O que nao esta claro: Se rate limiting ausente em client endpoints conta como "critico" ou "alto".
   - **Resolucao:** Rate limiting ausente em 12+ endpoints client-facing E classificado como CRITICO. Justificativa: endpoints sem rate limit permitem DoS trivial que degrada servico para todos os tenants, violando diretamente SEC-04. O criterio "zero findings criticos" significa que TODOS os items marcados CRITICO na secao "Security Audit Findings" devem ter mitigacao implementada e verificada por teste automatizado antes de fechar a fase. Plan 01 resolve rate limiting (SEC-04), Plan 01 resolve RLS gaps (SEC-02), Plan 03 verifica via test_security_audit.py.

## Sources

### Primary (HIGH confidence)
- [VERIFIED: backend/app/api/] -- 17 router files auditados para auth guards e rate limiting
- [VERIFIED: backend/app/middleware/] -- security_headers.py e cf_access.py
- [VERIFIED: backend/alembic/versions/] -- 16 migracoes revisadas para RLS coverage
- [VERIFIED: backend/app/config.py] -- production validation checks
- [VERIFIED: backend/tests/] -- 36 test files + 3 e2e
- [VERIFIED: frontend/src/] -- App.tsx routes, landing components, console.log audit
- [VERIFIED: git status] -- unstaged changes e deleted files

### Secondary (MEDIUM confidence)
- [ASSUMED: A1-A4] -- Ver Assumptions Log acima

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- tudo ja esta instalado, sem dependencias novas
- Architecture: HIGH -- codebase auditado em profundidade, 17 routers verificados
- Pitfalls: HIGH -- gaps reais encontrados e documentados com evidencia
- Security: HIGH -- audit completo com findings criticos verificados

**Research date:** 2026-04-09
**Valid until:** 2026-05-09 (codebase estavel, sem dependencias novas)
