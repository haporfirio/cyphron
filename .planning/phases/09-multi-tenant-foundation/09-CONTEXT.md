# Phase 9: Multi-Tenant Foundation - Context

**Gathered:** 2026-04-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Implementar isolamento de dados multi-tenant com RLS no PostgreSQL, autenticação self-service via Supabase Auth para clientes PME, e separação de roles admin (operador) / cliente no mesmo sistema. O `client_id` existente em ~18 tabelas é o tenant boundary. Backend continua com SQLAlchemy direto (sem SDK Supabase).

Não inclui: dashboard do cliente (Phase 10), onboarding wizard (Phase 11), painel admin (Phase 12), billing/Stripe (Phase 12), ou landing page.

</domain>

<decisions>
## Implementation Decisions

### Mapeamento User ↔ Tenant

- **D-01:** Nova tabela `tenant_users` mapeia `auth.uid()` (UUID do Supabase Auth) ao `client_id` (tenant). Vínculo no banco permite RLS verificar ownership diretamente. Suporta múltiplos usuários por tenant no futuro (MULTI-01/02 no v3.x).
- **D-02:** Signup cria conta Supabase Auth + registro Client (tenant) em operação atômica. Client começa com `setup_status='pending'`. Usuário nunca existe sem tenant — elimina janela de risco.

### Dual Auth no Backend

- **D-03:** Claude's Discretion: separação de rotas operador vs cliente (prefixo /api/client/* ou middleware único com role detection — Claude decide a melhor abordagem técnica).
- **D-04:** Admin (operador) NUNCA acessa dados de segurança dos clientes. Apenas métricas da plataforma (MRR, total clientes, saúde do sistema). Alinhado com LGPD Art. 46 e requisito ADMIN-03. Endpoints de segurança retornam 403 para role admin.
- **D-05:** Mesma app React com rotas separadas — /admin/login para operador, /login para cliente. Segurança é enforced no backend (JWT + RLS), não no frontend. Alinhado com decisão "site + app no mesmo domínio" do PROJECT.md.

### RLS Policies

- **D-06:** Claude's Discretion: mecanismo de identidade RLS — escolher entre `auth.uid()` + JOIN `tenant_users` ou `SET app.tenant_id` via backend. Critério: máxima segurança para isolamento de dados do cliente.
- **D-07:** Backend (API operador + Celery) conecta como role `postgres` que bypassa RLS automaticamente. Isolamento do operador é via código (`WHERE client_id = X`). RLS protege exclusivamente acesso via Supabase Auth (endpoints do cliente).
- **D-08:** RLS policies criadas via Alembic migration (versionado no git, reproduzível, mesmo padrão da migration 010 existente).

### Celery Tenant Isolation

- **D-09:** Celery mantém loop por `client_id` (padrão atual). Backend usa role `postgres` (bypassa RLS). Isolamento no código com filtro `WHERE client_id = X` em cada query. Sem mudança na arquitetura do scheduler para <50 clientes.
- **D-10:** Validação extra `assert client_id` antes de persistir resultados de monitoramento, relatórios e alertas. Defense in depth contra bugs de contaminação cruzada entre tenants.

### Claude's Discretion

- Mecanismo exato de identidade RLS (D-06)
- Arquitetura de separação de rotas backend (D-03)
- Schema da tabela `tenant_users` (campos, constraints, indexes)
- Supabase Auth configuration (custom access token hook, email templates)
- Alembic migration structure para RLS policies (quantas migrations, ordem)
- Middleware/dependency injection para validação JWT do Supabase Auth
- Email verification e password reset flow via Supabase Auth (configuração)
- Como o frontend detecta role do usuário (operador vs cliente) para routing

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — TENANT-01, TENANT-02, TENANT-03, TENANT-04, AUTH-01, AUTH-02, AUTH-03, AUTH-04, AUTH-05

### Project Context
- `.planning/PROJECT.md` — Stack, Supabase decidido, dual auth (operator cookie + Supabase Auth JWT), LGPD como diferencial
- `.planning/ROADMAP.md` §Phase 9 — Goal, success criteria, 5 critérios de aceitação, SEC-01 applies

### State & Prior Decisions
- `.planning/STATE.md` — "Shared DB + RLS with existing client_id as tenant boundary", "Dual auth — operator cookie sessions + Supabase Auth JWT for clients", blocker: "Supabase custom access token hook requires manual dashboard config"

### Prior Phase Context (segurança e infra que devem ser preservados)
- `.planning/phases/05-security-hardening/05-CONTEXT.md` — CSP headers, rate limiting, ENCRYPTION_KEY, audit_logs, Fernet encryption
- `.planning/phases/06-infrastructure/06-CONTEXT.md` — Cloudflare Tunnel, CF Access JWT validation, Supabase direct connection (port 5432, session mode), entrypoint.sh com Alembic
- `.planning/phases/08-client-operations/08-CONTEXT.md` — Onboarding wizard decisions, email patterns, E2E test suite

### Código existente — base de implementação
- `backend/app/models/user.py` — User model atual (operador only: email, password_hash, is_active, sem role)
- `backend/app/models/client.py` — Client model = tenant entity (~18 tabelas com client_id FK)
- `backend/app/models/session.py` — Session model (cookie-based auth do operador)
- `backend/app/api/deps.py` — `get_current_user()` dependency (cookie session_token → User)
- `backend/alembic/versions/010_enable_rls_all_tables.py` — Migration existente que habilita RLS em todas as tabelas (sem policies)
- `backend/app/config.py` — Settings class com env vars
- `backend/app/services/auth_service.py` — Auth service do operador (login, logout, validate_session, reset_password)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/api/deps.py` — `get_current_user()` pattern. Criar `get_current_client_user()` análogo para Supabase Auth JWT.
- `backend/app/middleware/security_headers.py` — BaseHTTPMiddleware pattern. Reutilizar para Supabase JWT validation middleware.
- `backend/app/services/auth_service.py` — Auth service pattern. Criar `client_auth_service.py` análogo.
- `backend/alembic/versions/010_enable_rls_all_tables.py` — RLS enable pattern. Policies seguem a mesma estrutura.

### Established Patterns
- **Auth**: Cookie-based sessions em DB, `get_current_user` dependency no FastAPI
- **Models**: SQLAlchemy async com Mapped[] type annotations, Alembic migrations sequenciais
- **Config**: Pydantic BaseSettings com `.env`, singleton `settings`
- **Middleware**: BaseHTTPMiddleware com path whitelists
- **Client isolation**: Todas as queries já filtram por `client_id` (padrão estabelecido em 18+ tabelas)

### Integration Points
- `backend/app/api/deps.py` — Adicionar `get_current_client_user()` para auth JWT Supabase
- `backend/app/models/` — Nova model `tenant_user.py` (tabela tenant_users)
- `backend/app/models/user.py` — Possível adição de campo `role` ou modelo separado
- `backend/alembic/versions/` — Novas migrations: tenant_users table, RLS policies, indexes em tenant_id
- `backend/app/main.py` — Registro de novos middlewares e routers
- `frontend/src/` — Rotas separadas /login vs /admin/login, Supabase Auth client

</code_context>

<specifics>
## Specific Ideas

- Usuário prioriza **segurança máxima**: "Absolutamente ninguém pode acessar os dados do dashboard individual a não ser o cliente." Toda decisão de implementação deve favorecer isolamento sobre conveniência.
- Admin (Henrique) aceita não ver dados de segurança dos clientes — LGPD Art. 46 é argumento de venda, não apenas compliance.
- Mesma app React por simplicidade de deploy (VPS única), mas auth completamente separada no backend.
- Supabase Auth lida com email verification e password reset — backend não reimplementa esses fluxos.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 09-multi-tenant-foundation*
*Context gathered: 2026-04-06*
