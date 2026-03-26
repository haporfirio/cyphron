# Phase 5: Security Hardening - Context

**Gathered:** 2026-03-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Tornar a aplicacao segura o suficiente para processar dados reais de clientes. Cobre: headers HTTP de seguranca, rate limiting ampliado, validacao de inputs, audit logging, criptografia de credenciais at-rest, startup validation, migracao python-jose -> PyJWT, session invalidation no reset de senha, e supressao de stack traces em producao. Nao inclui infraestrutura (Phase 6), UI nova, ou features de cliente.

</domain>

<decisions>
## Implementation Decisions

### Audit Log
- **D-01:** Tabela `audit_logs` no mesmo banco (Supabase). Sem infra extra, consultavel via SQL.
- **D-02:** Somente acoes mutaveis geram log: CRUD de clientes, editar configuracao, resolver/acknowledge alerta, gerar relatorio, login/logout. Leituras nao sao logadas.
- **D-03:** Sem interface no dashboard. Logs consultaveis via SQL direto ou Supabase UI. UI de auditoria fica para milestone futuro se necessario.
- **D-04:** Retencao de 90 dias, alinhado com LOG_RETENTION_DAYS existente. Cleanup automatico via Celery Beat.

### Criptografia de Credenciais
- **D-05:** ENCRYPTION_KEY como variavel de ambiente separada (nao derivada do SECRET_KEY). Gerar com `Fernet.generate_key()`. Isolamento entre autenticacao e criptografia.
- **D-06:** Aplicacao recusa iniciar em producao sem ENCRYPTION_KEY configurada (mesmo comportamento de HARD-06 para SECRET_KEY). Dev pode ter fallback.
- **D-07:** Campos afetados: `client.api_key` e `client.cloudflare_token`. Valores criptografados com Fernet, descriptografados on-read no service layer.

### Rate Limiting
- **D-08:** Endpoints protegidos alem de auth: CRUD de clientes, configuracoes, geracao de relatorios. Endpoints de leitura (dashboard, listas, scores) ficam sem rate limit individual.
- **D-09:** Threshold de 60 req/min por IP para endpoints sensiveis. Auth mantem limites atuais mais restritivos (login 5/15min, forgot 3/15min, reset 5/15min).
- **D-10:** slowapi ja configurado — expandir rate limits nos decorators dos endpoints relevantes.

### Headers de Seguranca
- **D-11:** CSP moderado: bloqueia scripts externos e iframes, permite inline styles (necessario para shadcn/ui e Radix). CSP relaxado em dev (Vite HMR), moderado em prod.
- **D-12:** Todos os headers HARD-01: CSP, HSTS, X-Frame-Options (DENY), X-Content-Type-Options (nosniff).

### Claude's Discretion
- Estrategia de migracao dos valores em texto plano existentes (Alembic migration vs startup auto-migration)
- Local de aplicacao dos security headers (middleware FastAPI vs outro mecanismo)
- Detalhes tecnicos da implementacao Fernet (campo types, encoding)
- Profundidade da validacao de inputs Pydantic (HARD-04) — definir limites de tamanho e regex patterns conforme necessidade de cada endpoint
- Formato exato do registro de audit log (campos, indices)
- Estrategia de supressao de stack traces em producao (HARD-10)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — HARD-01 through HARD-10 (all 10 security hardening requirements for this phase)

### Project Context
- `.planning/PROJECT.md` — Security constraints, stack decisions, "codigo vibecoded, hardening obrigatorio"
- `.planning/ROADMAP.md` §Phase 5 — Goal, success criteria, dependency on Phase 4

### State & Prior Decisions
- `.planning/STATE.md` — PyJWT replaces python-jose (also needed for CF Access RS256 in Phase 6), Supabase direct connection decision

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/limiter.py` — slowapi Limiter already configured with `get_remote_address`. Expand to more endpoints.
- `backend/app/api/auth.py` — Rate limit decorators pattern (`@limiter.limit("5/15minutes")`) already established. Follow same pattern.
- `backend/app/config.py` — Settings class with env var loading. Add ENCRYPTION_KEY here.
- `backend/app/main.py` — Middleware registration pattern (CORSMiddleware). Add SecurityHeadersMiddleware similarly.

### Established Patterns
- **Rate limiting**: `@limiter.limit()` decorator per endpoint, slowapi with FastAPI integration
- **Config**: Pydantic BaseSettings with `.env` file, singleton `settings` object
- **Auth**: Cookie-based sessions stored in DB, `get_current_user` dependency
- **Models**: SQLAlchemy async with Mapped[] type annotations, Alembic migrations

### Integration Points
- `backend/app/services/auth_service.py:4` — `from jose import jwt` needs replacement with `import jwt` (PyJWT)
- `backend/app/services/auth_service.py:78-89` — `reset_password()` needs to invalidate all user sessions after password change
- `backend/app/models/client.py:20,26` — `api_key` and `cloudflare_token` fields need encryption layer
- `backend/app/config.py:7` — SECRET_KEY has hardcoded default value that must be rejected in production
- `backend/app/main.py` — No security headers middleware exists; needs to be added
- `backend/requirements.txt:12` — `python-jose[cryptography]>=3.4.0` needs replacement with `PyJWT>=2.x`

</code_context>

<specifics>
## Specific Ideas

- Usuario quer abordagem "menos complexa de entender e eficiente ao mesmo tempo" para criptografia — priorizar simplicidade sobre sofisticacao
- Rate limits generosos (60/min) para nao atrapalhar uso normal do operador solo
- CSP deve funcionar sem quebrar shadcn/ui components que usam inline styles

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 05-security-hardening*
*Context gathered: 2026-03-26*
