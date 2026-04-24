# Phase 18: Observability & Hardening - Context

**Gathered:** 2026-04-16
**Status:** Ready for planning

<domain>
## Phase Boundary

Deixar a produção (cyphronsec.com) **operacionalmente segura e observável** antes do primeiro cliente pagante. Três pilares:

1. **Observabilidade** — Sentry (erros backend + frontend) + Better Stack (uptime + hub central de alertas).
2. **Hardening** — CF Access escopado em admin, MFA admin, CORS estrito, rate limit diferenciado, branch protection, secret rotation documentada.
3. **Consolidação** — auth unificado em Supabase (remove dual system), schema cleanup, UI cleanup, dogfooding cyphronsec.com como primeiro cliente ativo.

Inclui validação ponta-a-ponta da **jornada do cliente** (landing → contato → ativação → dashboard → monitores → relatório) pra garantir que cada passo funciona antes de abrir pra cliente pagante.

Stripe live keys preparation entra como checklist passivo (só ativa quando CNPJ sair).

</domain>

<decisions>
## Implementation Decisions

### Escopo & Prioridades
- **D-01:** Escopo = **Grupo A (essencial) + Grupo B (dogfooding)**. Tudo em qualidade máxima, sem corte de canto. Sem pressão de tempo — prioriza bem feito.
- **D-02:** Schema cleanup `email_alerts_enabled` / `email_report_enabled` ENTRA. Consolidar em `email_notifications_enabled` único, atualizar 7 arquivos (`api/clients.py`, `services/client_service.py`, `services/alert_email_service.py`, `monitors/report_generator.py`, `api/reports.py`, `schemas/client.py`, `services/monitor_service.py`).
- **D-03:** UI cleanup — remover botão fantasma "Criar conta" de `/login` (cliente). Procurar em `frontend/src/pages/client/ClientLoginPage.tsx` ou `frontend/src/components/features/auth/ClientLoginForm.tsx`.
- **D-04:** Worker auto-start investigation ENTRA. Validar `auto_stop_machines` / `auto_start_machines` em `fly.toml`, testar que Celery beat consegue acordar workers sob demanda.
- **D-05:** Quota monitoring externa (Gemini, Stripe, Supabase, Upstash, CF, Vercel, Fly) DEFER pra pós-MVP. Documentar como OBS-05 no backlog formal. Implementar quando chegar 1º cliente pago.
- **D-06:** Dogfooding cyphronsec.com — criar invitation do próprio domínio como primeiro cliente no painel admin após schema cleanup. Ativar TODOS os monitores (uptime, SSL, DNS, CVE, headers). Usar como dashboard live pra [accelerator program]/LinkedIn.

### Auth Consolidation
- **D-07:** **Consolidar 100% em Supabase Auth**. Remove sistema bcrypt backend completamente.
- **D-08:** Migrar user `admin@example.com` de `public.users` (bcrypt) pra `auth.users` (Supabase). Password reset via Supabase para setar nova senha.
- **D-09:** Remover dependências `bcrypt` / `passlib` do `requirements.txt` backend após migração.
- **D-10:** `/admin/login` passa a usar Supabase JWT em vez de token backend. Reaproveitar middleware Supabase que já existe no fluxo cliente.
- **D-11:** Remover tabela `public.users` (ou deixar read-only) após migração validada.

### MFA Admin
- **D-12:** **MFA via Supabase nativo** (ativar em settings Supabase, não implementar TOTP custom).
- **D-13:** Fluxo primeiro login admin pós-MFA: senha → prompt TOTP → QR code setup (Google Authenticator / Authy / 1Password) → verificação → enrollment completo.
- **D-14:** Backup codes: seguir padrão Supabase (gera N códigos one-time use na configuração).
- **D-15:** MFA **obrigatório** para admin. Opcional para cliente (Supabase permite opt-in por user).

### Observabilidade
- **D-16:** **Sentry free tier (Developer)** — 5k erros/mês + 10k performance events/mês. Monitorar crescimento e upgrar se estourar.
- **D-17:** **Better Stack free tier** — 10 monitores + alertas ilimitados.
- **D-18:** **Better Stack como hub central** — configurar webhook do Sentry → Better Stack. Alertas de erro (Sentry) + uptime (BS) concentrados em 1 dashboard.
- **D-19:** Canais de alerta: **Email + push (app mobile Better Stack)**. Sem SMS por ora (custo). Se push não for confiável, adicionar SMS depois.
- **D-20:** **PII Scrubbing agressivo** no Sentry — remover: passwords, tokens, emails de clientes, CPF, CNPJ, cartão, headers de Authorization. Compliance LGPD.
- **D-21:** Sentry environment tags: `production`, `staging` (se existir), `local`. Release tracking via git SHA (auto-inject no deploy).
- **D-22:** **Bitwarden** (gratuito) pra gerenciar senhas das 9 contas externas (Supabase, Vercel, Stripe, Cloudflare, Fly, Upstash, Sentry, Better Stack, GitHub). Reduz overhead mental de 9 logins.

### Hardening
- **D-23:** **CF Access reativar escopado** em `/api/admin/*` apenas. Rotas cliente (`/api/client/*`) e auth (`/api/auth/*`) ficam públicas atrás de WAF Cloudflare normal. Re-adicionar `CF_AUD_TAG` secret no Fly.io, ajustar middleware `CloudflareAccessMiddleware` pra só aplicar em rotas admin.
- **D-24:** Método de auth Cloudflare Access: Google OAuth (admin@example.com) + emergency fallback via one-time PIN por email.
- **D-25:** **Branch protection no master**: exige PR, CI passando, CODEOWNERS. Admin bypass desabilitado.
- **D-26:** `CODEOWNERS` cobrindo `backend/` e `frontend/` → `@haporfirio`.
- **D-27:** **Rate limit diferenciado por tipo de usuário**:
  - `/api/admin/login`: **5/15min** por IP (admin é alvo maior)
  - `/api/auth/login`: **7/15min** por IP (cliente pode ter usuário não-técnico errando senha)
  - Outros endpoints: manter limites atuais (revisar caso a caso).
- **D-28:** **CORS allowlist estrita**: apenas `https://cyphronsec.com` + `https://www.cyphronsec.com`. **REMOVER** qualquer fallback `*.vercel.app`. Preview deploys Vercel se precisarem testar backend, usam staging com CORS próprio (futuro).
- **D-29:** **Secret rotation documentada + schedule 6 meses**. Runbook (Fase 19) documenta como rotacionar cada secret (DATABASE_URL, STRIPE_*, FLY_API_TOKEN, SECRET_KEY, ENCRYPTION_KEY, GEMINI_API_KEY, SUPABASE_SERVICE_ROLE_KEY, UPSTASH_*, CF_AUD_TAG). Calendar reminder (Google Calendar) pra Henrique a cada 6 meses ou emergencial se vazar.

### Claude's Discretion
- Stripe live keys — preparar placeholders em Fly secrets mas deixar com valor dummy até CNPJ sair. Migration 018 já suporta `STRIPE_PRICE_ID_COMPLETO` via env var.
- Logging estruturado — usar logger Python padrão com formatter JSON se facilitar Sentry ingest. Não entra como decisão explícita mas Claude pode configurar.
- Sentry release tracking — integrar no `deploy-backend.yml` e Vercel build hook (inject git SHA).
- Better Stack monitor configuration — definir monitores de `/health` backend e landing page frontend. Claude decide timing (1min? 5min?) baseado em free tier limits.

</decisions>

<user_journey>
## Jornada do Cliente — Validação End-to-End

**Requisito do usuário (2026-04-16):** "quero entender TODO O FLUXO desde o cliente entrando no site, até todas as features que ele tem acesso FUNCIONANDO."

Cada passo abaixo precisa ser **validado manualmente + smoke test automatizado** nesta fase. Se qualquer passo falhar, é bug bloqueante.

### 1. Descoberta
- [ ] **Cliente acessa `https://cyphronsec.com`** → landing page carrega em <3s, sem erro console.
- [ ] Design consistente (cores Orbit Navy + Electric Blue), responsivo mobile.
- [ ] CTA "Solicitar proposta" / formulário contato visível.

### 2. Primeiro contato (lead capture)
- [ ] **Cliente preenche formulário contato** (nome, empresa, email, descrição).
- [ ] Webhook dispara (destino: TBD — memory `project_busca_webhook.md` aponta que Busca ainda falta configurar; pode ser email pra `admin@example.com` por enquanto).
- [ ] Cliente vê tela de sucesso "Recebemos seu contato, retornamos em 24h".

### 3. Admin qualifica e convida
- [ ] **Henrique loga em `/admin/login`** com email + senha + MFA TOTP.
- [ ] Dashboard admin mostra o lead (se implementado) ou Henrique cria cliente manual.
- [ ] Admin clica "Novo cliente" → preenche dados → clica "Gerar convite".
- [ ] Sistema gera link `/activate?token=...` com expiração (ex: 72h).
- [ ] Link é enviado por email ao cliente (via alert_email_service ou Supabase).

### 4. Cliente ativa conta
- [ ] **Cliente clica link de convite** → redireciona pra `/activate?token=...`.
- [ ] Página pede: senha nova (Supabase Auth cria user em `auth.users`).
- [ ] Cliente confirma → redireciona pra `/login`.
- [ ] Login funciona com senha nova + Supabase JWT.

### 5. Primeiro login e tour
- [ ] **Cliente faz login em `/login`** → autentica via Supabase.
- [ ] Primeira vez: tour guiado (onboarding) — se implementado (Phase 11 estava em 0/3, verificar).
- [ ] Cliente vê dashboard próprio com seus domínios (empty state se nenhum monitorado ainda).

### 6. Monitores ativos
- [ ] Admin configurou (ou cliente configurou) monitores (uptime, SSL, DNS, CVE, headers) via painel.
- [ ] **Celery beat agenda tasks** → **Celery worker acorda** (D-04 validation) → executa monitoramento.
- [ ] Resultados aparecem no dashboard cliente em tempo real (refresh ou polling).
- [ ] Se algum monitor detectar problema (uptime down, SSL expirando, CVE crítico) → alerta dispara.

### 7. Alertas e notificações
- [ ] Alert engine dispara email pro cliente quando monitor detecta issue.
- [ ] Rate limit de alertas (não spammar o cliente).
- [ ] Cliente recebe email com link direto pra dashboard contextual.

### 8. Relatório mensal (Monthly Advisor)
- [ ] Celery beat task roda no dia 1 de cada mês.
- [ ] Gera PDF com IA summary (Gemini) em português não-técnico.
- [ ] PDF renderizado via Playwright (memory `project_port_and_pdf.md`).
- [ ] Envio por email ao cliente + disponível no dashboard histórico.

### 9. Dogfooding (D-06)
- [ ] `cyphronsec.com` criado como cliente no painel admin com todos os monitores ativos.
- [ ] Dashboard live com dados REAIS — usar em pitch [accelerator program] + LinkedIn.

### 10. Recuperação de senha / logout
- [ ] Cliente esquece senha → `/login` → "Esqueci senha" → Supabase envia reset email → cliente define nova.
- [ ] Logout limpa sessão Supabase, redireciona pra `/login`.

**Smoke tests automatizados** (definir na fase de plan): cada passo 1-10 tem assertion mínima (Playwright E2E ou curl + assertion).

</user_journey>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Roadmap e requirements
- `.planning/ROADMAP.md` §Phase 18 — Goal, success criteria, requirements OBS-01..04 + HARD-01..04
- `.planning/REQUIREMENTS.md` — Acceptance criteria completas para OBS-* e HARD-*
- `.planning/STATE.md` — Estado atual pós-Fase 17

### Phase 17 handoff (base pra entender o que já está em prod)
- `.planning/phases/17-frontend-deploy-ci-cd/17-01-PLAN.md` até `17-05-PLAN.md` — Contexto deploy + bugs corrigidos
- `backend/fly-logs.txt` — Logs de produção recentes (pode ter sido atualizado)

### Código que será tocado (Auth consolidation)
- `backend/app/api/auth.py` — Remover bcrypt login endpoint
- `backend/app/api/admin_auth.py` (ou equivalente) — Migrar pra Supabase JWT
- `backend/app/core/security.py` — Remover hash bcrypt
- `backend/app/models/user.py` — Deprecar `public.users`, mover pra `auth.users`
- `backend/app/deps.py` ou `auth_middleware.py` — Unificar middleware JWT Supabase
- `backend/requirements.txt` — Remover `bcrypt`, `passlib`
- `frontend/src/pages/admin/AdminLoginPage.tsx` — Ajustar fluxo pra MFA Supabase
- `frontend/src/pages/client/ClientLoginPage.tsx` — Remover botão "Criar conta"

### Código que será tocado (Schema cleanup)
- `backend/app/models/client.py` — Já limpo na Fase 17, confirmar
- `backend/app/api/clients.py:144-145`
- `backend/app/services/client_service.py:19-22`
- `backend/app/services/alert_email_service.py:151`
- `backend/app/monitors/report_generator.py:174`
- `backend/app/api/reports.py:101, 358`
- `backend/app/schemas/client.py:36-37, 52-53, 69-70`
- `backend/app/services/monitor_service.py:229`

### Código que será tocado (Observabilidade)
- `backend/app/main.py` — Adicionar Sentry SDK init + middleware
- `backend/app/core/logging.py` (criar se não existir) — Configurar scrubbing PII
- `frontend/src/main.tsx` ou `frontend/src/App.tsx` — Sentry React SDK init
- `frontend/src/components/ErrorBoundary.tsx` (criar se não existir) — Capturar erros React
- `fly.toml` — Confirmar `auto_start_machines` / `auto_stop_machines` pros workers

### Código que será tocado (Hardening)
- `backend/app/middleware/cloudflare_access.py` — Restringir aplicação a `/api/admin/*` apenas
- `backend/app/main.py` — CORS allowlist estrita
- `backend/app/api/auth.py` e `admin_auth.py` — Rate limit diferenciado (5 admin / 7 cliente)
- `.github/workflows/ci.yml` — Garantir que CI bloqueia merge quando falha
- `CODEOWNERS` (criar na raiz) — Mapear ownership

### Documentação externa
- **Sentry Python SDK**: docs oficiais pra FastAPI integration + PII scrubbing
- **Sentry React SDK**: docs pra error boundary + session replay (opcional free tier)
- **Better Stack uptime**: docs pra monitor setup + webhook Sentry
- **Supabase Auth MFA**: docs pra habilitar em settings + React hook `useMFA` se existir
- **Cloudflare Access**: docs pra Application setup escopado a path

### Memórias relevantes do usuário (contexto, não código)
- `memory/project_phase18_backlog.md` — Lista completa do backlog discutido
- `memory/project_phase17_complete.md` — Estado pós-Fase 17
- `memory/project_cloudflare_narrative.md` — Gap: integração CF nunca testada em real → dogfooding D-06 resolve
- `memory/feedback_overwhelm_pace.md` — Apresentar um passo de cada vez durante execução
- `memory/feedback_token_efficiency.md` — Executor deve ser tight no uso de tokens

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Supabase JWT middleware** — já existe pra cliente; estender pra admin (consolidation).
- **`rate_limit` decorators** — já estão em uso com SlowAPI ou similar; ajustar valores (5 admin / 7 cliente).
- **`CORSMiddleware`** — FastAPI nativo; só ajustar allowlist.
- **`CloudflareAccessMiddleware`** — existe mas desabilitado (CF_AUD_TAG removido); reativar com path filter.
- **Alembic migrations** — pipeline funcional pra migração `user_mfa` (se precisar) ou drop `public.users`.
- **Better Stack + Sentry** — ainda não existem, greenfield install.

### Established Patterns
- **Deploy automático**: push `backend/**` → GitHub Actions → Fly deploy (em ~4min). Usar pra iterar Sentry/BS config.
- **Frontend deploy**: push → Vercel auto (~1min).
- **Secrets via Fly CLI**: `flyctl secrets set SENTRY_DSN=...` sem rebuild.
- **Supabase Auth flow**: já em uso em `/login` cliente — replicar pra admin.
- **PII scrubbing LGPD**: projeto já tem preocupação LGPD (Phase 10 REQ LGPD-01, LGPD-02); manter consistência.

### Integration Points
- **Sentry backend**: plug no `main.py` antes de middlewares, captura exceptions automaticamente.
- **Sentry frontend**: plug no `main.tsx` antes de `<App />`; ErrorBoundary envolve rotas.
- **Better Stack monitor**: external HTTP probe em `https://api.cyphronsec.com/health` e `https://cyphronsec.com/`.
- **Cloudflare Access**: configurado via painel Cloudflare → Zero Trust → Applications → "Cyphron Admin" escopado a `api.cyphronsec.com/api/admin/*`.
- **MFA Supabase**: ativar em Project Settings → Authentication → MFA → TOTP enabled. Frontend usa `supabase.auth.mfa.*` methods.

</code_context>

<specifics>
## Specific Ideas

- **"Quero tudo BEM feito, sem gargalos"** — explicit signal de priorizar qualidade sobre velocidade nesta fase. Planner deve refletir isso em task breakdown: testar cada passo antes de avançar, não acumular débitos.
- **"Quero entender TODO O FLUXO"** — seção `<user_journey>` foi criada especificamente pra essa request. Na fase de execução, Claude deve guiar o usuário pela jornada validando cada passo com demonstração (screenshot, curl, browser test).
- **Overhead de 9 contas preocupa o usuário** — Better Stack como hub central + Bitwarden foram adicionados explicitamente pra endereçar isso (D-18, D-22).
- **[accelerator program] pitch em 2026-04-15 (já passou em 2026-04-16 hoje)** — dogfooding dá dashboard real pra mostrar em próximas iterações.
- **Priorização pessoal Red Hat** (memory `project_priorities_apr14.md`) — fase 18 pode paralelizar com curso Red Hat se for bem planejada (blocos curtos de trabalho).

</specifics>

<deferred>
## Deferred Ideas

Itens que surgiram mas ficam pra outras fases (mantidos documentados pra não perder):

### Pós-Fase 18 / Fase 19
- **Runbook operacional completo** — como ver logs Fly, reiniciar serviços, rollback deploy, rotacionar secrets. Entra em Fase 19 (VAL/DOC-01).
- **Guia completo de env vars** — planilha com TODAS as variáveis de cada service + instruções rotação. Fase 19 (DOC-02).
- **Smoke tests E2E automatizados** — Playwright rodando os 10 passos da jornada. Fase 19 (VAL-01..04).

### Pós-MVP (depois do 1º cliente pago)
- **Quota monitoring externa** — Gemini, Stripe, Supabase, Upstash, Cloudflare, Vercel, Fly. Task Celery diária + dashboard. Quando chegar 1º cliente real (pós-[accelerator program]).
- **Sentry Team tier upgrade** — US$26/mês quando receita existir. Ganha session replay (vídeo do que usuário fez antes do erro).
- **SMS alerts (Better Stack paid)** — se email + push não forem confiáveis.
- **Self-hosted Sentry** — considerar se custo Sentry pago estourar orçamento com escala.
- **Automação de secret rotation** — Celery task mensal com dual-key window. Hoje fica manual a cada 6 meses.
- **CSRF protection + CSP headers** — hardening extra não discutido mas recomendado pra compliance audit.
- **Backup Supabase estratégia** — PITR + export diário pra S3. Quando dados de clientes crescer.
- **Disaster recovery playbook** — "se Fly.io cair por N horas, plano de contingência".

### Escopo de outras milestones
- **Multi-region deploy** (Fly.io) — se latência LATAM virar issue.
- **Stripe subscription lifecycle completo** — webhooks, dunning, trial, upgrade/downgrade. Fase separada pós-CNPJ.

</deferred>

---

*Phase: 18-observability-hardening*
*Context gathered: 2026-04-16*
