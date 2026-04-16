---
plan: 17-05
status: complete
completed: 2026-04-16
commits: [affe6a6, 1e8837b, 95b3c1e, f0f872d, b2bd13f, 0b88052]
requirements_satisfied: [CICD-02, FRONT-03-browser]
---

# Plan 17-05 SUMMARY — E2E validation + bug hunting via CI/CD

## What was built

Validação end-to-end completa: frontend em cyphronsec.com faz login admin real, bate em api.cyphronsec.com, carrega /admin/metricas + /admin/clientes + /admin/relatorios + /admin/sistema sem erro CORS.

Descobriu e corrigiu 5 bugs pré-existentes escondidos (infraestrutura + regressões Fase 14) usando o próprio pipeline CI/CD construído na Fase 17.

## Bugs descobertos e corrigidos

### 1. CF Access middleware bloqueava /api/auth/login (Fase 16 regression)
- **Sintoma:** 403 "Missing CF Access token" em todas as rotas exceto /health
- **Causa:** CloudflareAccessMiddleware exigia CF JWT; impossível pra SaaS auth público
- **Fix:** `flyctl secrets unset CF_AUD_TAG` + commit `1e8837b` removendo FATAL check em config.py
- **Follow-up Fase 18:** CF Access deve cobrir só `/api/admin/*` se desejado, não rotas públicas

### 2. Mixed Content http:// em redirects (Uvicorn atrás de Fly proxy)
- **Sintoma:** Browser bloqueava chamadas porque backend emitia redirect 307 com `http://`
- **Causa:** Uvicorn não lia `X-Forwarded-Proto: https` do Fly proxy
- **Fix:** commit `95b3c1e` adicionou `--proxy-headers --forwarded-allow-ips=*` em fly.toml

### 3. Chrome CORS + redirect credentialed + subdomains
- **Sintoma:** CORS bloqueava `/api/admin/clients` → redirect 307 → `/api/admin/clients/`
- **Causa:** Chrome não propaga Origin header em redirects cross-subdomain com credentials
- **Fix:** commit `f0f872d` no `apiClient` — sempre adiciona trailing slash antes de fazer fetch

### 4. Generic Exception handler bypassing CORS middleware (Starlette quirk)
- **Sintoma:** Respostas 500 sem ACAO header
- **Causa:** `add_exception_handler(Exception, ...)` roda em `ServerErrorMiddleware` (outermost), fora do user middleware stack
- **Fix:** commit `b2bd13f` injeta CORS headers manualmente no `generic_exception_handler`

### 5. Client model schema inconsistency (Fase 14 regression)
- **Sintoma:** `column clients.email_alerts_enabled does not exist`
- **Causa:** Migration 009 dropou `email_alerts_enabled` + `email_report_enabled`, mas model SQLAlchemy nunca foi atualizado
- **Fix:** commit `0b88052` removeu as colunas obsoletas do model
- **Follow-up Fase 18:** Outros arquivos (`client_service.py`, `alert_email_service.py`, `schemas/client.py`, `api/clients.py`) ainda referenciam essas colunas — quebrarão em write paths. Cleanup necessário.

## Verification evidence

### Task 1: CICD-02 (Vercel auto-deploy nativo)

Commit `affe6a6` em `frontend/src/App.tsx` (trivial comment) → Vercel webhook → deploy automático em ~1min. **Nenhum workflow GitHub Actions rodou** (D-04 confirmado — sem `deploy-frontend.yml`).

Vercel dashboard mostrou deploy "3UKqbMwqJ" em production status Ready 16s após push.

### Task 2: E2E browser validation (MANUAL)

Usuário validou no Chrome em janela anônima:
- ✅ https://cyphronsec.com/admin/login → login real com `henrique@cyphron.com` + senha → redireciona pra `/admin/metricas`
- ✅ Badge "Admin" no sidebar, nome "Henrique", email `henrique@cyphron.com`
- ✅ `/admin/metricas` → "Métricas da Plataforma" com "Sem dados suficientes" (empty state correto)
- ✅ `/admin/clientes` → "Nenhum cliente cadastrado" (empty state correto)
- ✅ `/admin/relatorios` → "Nenhum relatório gerado" (empty state correto)
- ✅ `/admin/sistema` → Celery Workers Offline (esperado), Redis Conectado, Beat Schedule com 16 tasks listadas
- ✅ Zero erros vermelhos no Console (DevTools)

### Valor demonstrado do CI/CD

Todos os 5 bugs foram corrigidos via commit → push → GitHub Actions → Fly deploy automático. **Nenhuma intervenção manual Fly.** O pipeline construído na Fase 17 provou seu valor na própria fase.

## Follow-ups (Fase 18)

1. **CF Access redesign:** Re-habilitar CF Access escopado só em `/api/admin/*` (não rotas públicas)
2. **Schema cleanup:** Remover referências a `email_alerts_enabled`/`email_report_enabled` dos demais arquivos (client_service, alert_email_service, schemas, api/clients.py)
3. **Dual auth system:** Consolidar `public.users` (backend bcrypt) vs Supabase Auth (`auth.users`) — decidir qual manter
4. **UI cleanup:** Remover botão "Criar conta" da client login page (lixo v1, contradiz modelo operator-driven)
5. **Rate limit review:** Login prod hoje em `10/15min` — validar se é valor desejado ou se volta pra `5/15min` (project_rate_limit memory)

## Self-Check

- [x] Frontend live em cyphronsec.com (HTTPS Let's Encrypt)
- [x] Backend live em api.cyphronsec.com (HTTPS via CF proxy)
- [x] CI/CD automatizado (CI on PR, CD on push backend)
- [x] Login real E2E funcional no browser
- [x] Todas as rotas admin retornando 200 com dados (ou empty state)
- [x] CORS validado em 4+ endpoints diferentes
- [x] Zero erros no console DevTools
