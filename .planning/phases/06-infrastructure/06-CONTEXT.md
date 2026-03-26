# Phase 6: Infrastructure - Context

**Gathered:** 2026-03-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Migrar Cyphron para infraestrutura de produção profissional: banco gerenciado Supabase (sem postgres local em prod), acesso zero-trust via Cloudflare Tunnel + Access (sem portas inbound expostas), rate limiting com IP real do Cloudflare, validação JWT do CF Access no backend, e extensão do modelo Client com campos de email e setup_status para as fases seguintes.

Não inclui: UI nova, features de relatório, onboarding wizard (Fase 8), ou mudanças no fluxo de monitoramento.

</domain>

<decisions>
## Implementation Decisions

### Arquitetura Cloudflare Tunnel

- **D-01:** cloudflared roda como container no `docker-compose.prod.yml`, sem portas inbound. Conecta para fora (Cloudflare) e roteia tráfego para nginx interno.
- **D-02:** nginx continua no compose de prod, mas sem `ports:` expostos ao host — fica só na rede `internal`. cloudflared aponta para `nginx:80`.
- **D-03:** nginx roteia `/api/*` para `backend:8000` e `/*` para o build React estático (arquivos em `/usr/share/nginx/html` dentro do container).
- **D-04:** Portas 80/443 do nginx são removidas do `ports:` no compose de prod (mantidas apenas na rede Docker interna).

### CF Access JWT Validation

- **D-05:** Backend valida JWT do CF Access em todas as requests. Único path isento: `/health` (usado pelo Docker healthcheck).
- **D-06:** Pendência do STATE.md resolvida: não é necessário Service Token nem path bypass adicional para log ingest — o Celery worker puxa dados da API do Cloudflare diretamente (sem webhook externo passando pelo Tunnel).
- **D-07:** PyJWT já migrado na Fase 5 (RS256) — reutilizar para validar o JWT do CF Access. CF Access usa RS256 com chaves públicas disponíveis via URL do certs endpoint.

### Rate Limiting (CF-Connecting-IP)

- **D-08:** `limiter.py` atualizado para usar `CF-Connecting-IP` como chave quando o header estiver presente, com fallback para `get_remote_address`. Isso cobre INFRA-06 sem quebrar o ambiente de dev.

### Supabase (banco gerenciado)

- **D-09:** Supabase conexão direta (port 5432, session mode) — já decidido no STATE.md para evitar erros de prepared statements do asyncpg.
- **D-10:** `docker-compose.prod.yml` remove o serviço `postgres` local. `DATABASE_URL` no `.env.production` aponta para Supabase.
- **D-11:** Redis continua como container interno (sem managed alternative) — sem portas expostas ao host.

### Migrations Alembic

- **D-12:** Backend ganha `entrypoint.sh` que executa `alembic upgrade head` automaticamente antes de subir o uvicorn. Migrations rodam no `docker compose up` sem intervenção manual.
- **D-13:** Dockerfile do backend atualizado para usar `entrypoint.sh` como CMD/ENTRYPOINT em vez de chamar uvicorn diretamente.

### Separação dev vs prod

- **D-14:** `docker-compose.yml` (dev) permanece inalterado — postgres local continua rodando para desenvolvimento. Apenas `docker-compose.prod.yml` muda.

### Client model (INFRA-08)

- **D-15:** `contact_email` renomeado para `email` via migration Alembic. Uma única fonte de verdade para o endereço do cliente.
- **D-16:** Novos campos adicionados ao modelo `Client`:
  - `email_alerts_enabled: bool`, default `False`
  - `email_report_enabled: bool`, default `False`
  - `setup_status: str`, enum `pending | active | suspended`, default `pending`
- **D-17:** `setup_status` valores:
  - `pending` — cliente recém cadastrado, monitoramento não ativo
  - `active` — monitoramento ativo e cliente operacional
  - `suspended` — pausado temporariamente

### Claude's Discretion

- Formato exato do `entrypoint.sh` e tratamento de erros na migration
- Config do cloudflared (arquivo `config.yml` ou variáveis de ambiente no container)
- Middleware FastAPI para validação do CF Access JWT (path onde é adicionado, ordem de middleware)
- Estrutura do `.env.production.example` atualizada com variáveis do CF Access (CF_AUD_TAG)
- nginx config interno (upstream, proxy_pass, headers)
- Tipo SQLAlchemy para `setup_status` (String com check constraint ou Enum)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — INFRA-01 through INFRA-08 (todos os 8 requisitos desta fase)

### Project Context
- `.planning/PROJECT.md` — Stack decisions, Hetzner VPS, Cloudflare Tunnel + Access planejados, Supabase decidido
- `.planning/ROADMAP.md` §Phase 6 — Goal, success criteria, 5 critérios de aceitação

### State & Prior Decisions
- `.planning/STATE.md` — "Supabase direct connection (port 5432, session mode)", PyJWT migration (Fase 5), CF Access concerns anotados

### Phase 5 Context (segurança que este phase deve preservar)
- `.planning/phases/05-security-hardening/05-CONTEXT.md` — CSP headers, rate limiting pattern, ENCRYPTION_KEY, PyJWT

### Infraestrutura existente
- `docker-compose.yml` — compose de dev (referência do que NÃO muda)
- `docker-compose.prod.yml` — compose de prod atual (base para as modificações)
- `.env.production.example` — variáveis de ambiente de prod (adicionar CF_AUD_TAG, remover POSTGRES_PASSWORD)
- `backend/Dockerfile` — base para adicionar entrypoint.sh
- `backend/app/config.py` — Settings class (adicionar CF_AUD_TAG)
- `backend/app/limiter.py` — key_func a ser atualizada para CF-Connecting-IP
- `backend/app/models/client.py` — modelo atual (base para migration INFRA-08)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/app/limiter.py` — Limiter com `get_remote_address`. Atualizar key_func para preferir `CF-Connecting-IP` header.
- `backend/app/config.py` — Settings class com `_validate_production_config()`. Adicionar `CF_AUD_TAG: str = ""` e validar em prod.
- `backend/app/middleware/security_headers.py` — padrão de middleware BaseHTTPMiddleware já estabelecido. CF Access JWT middleware seguirá o mesmo padrão.
- `backend/app/models/client.py` — modelo com `contact_email` (a ser renomeado). Já tem padrão de campos nullable.
- `backend/Dockerfile` — CMD atual: `["uvicorn", ...]` — será trocado por entrypoint.sh.

### Established Patterns
- **Middleware**: BaseHTTPMiddleware com `_DOCS_PATHS` whitelist (security_headers.py) — padrão para CF Access middleware
- **Config validation**: `_validate_production_config()` em config.py verifica variáveis obrigatórias em prod
- **Rate limiting**: `@limiter.limit()` decorator por endpoint, key_func global em limiter.py
- **Alembic migrations**: cadeia de `down_revision` sequencial (006 foi inserida entre 005 e 007 na Fase 5)

### Integration Points
- `backend/app/main.py` — registro de middlewares. CF Access middleware será adicionado aqui.
- `backend/app/limiter.py:3` — `key_func=get_remote_address` → trocar para função que prefere CF-Connecting-IP
- `backend/app/models/client.py:13` — `contact_email` → `email` (migration rename)
- `docker-compose.prod.yml` — remover serviço `postgres`, remover `ports:` do nginx, adicionar serviço `cloudflared`

</code_context>

<specifics>
## Specific Ideas

- Usuário não tem familiaridade com Alembic ou Supabase — planner deve gerar comandos explícitos e documentar o processo de primeira migration em prod
- Keep it simple: entrypoint.sh deve ser mínimo (migration + uvicorn), sem lógica complexa de retry
- CF Access AUD tag: variável de ambiente `CF_AUD_TAG` adicionada ao config.py e validada em prod

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 06-infrastructure*
*Context gathered: 2026-03-26*
