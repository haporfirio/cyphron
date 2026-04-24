# Roadmap: Cyphron

## Milestones

- ✅ **v1.0 MVP** -- Phases 1-4 (shipped 2026-03-24) -- [archive](milestones/v1.0-ROADMAP.md)
- 🚧 **v2.0 Client-Ready** -- Phases 5-8 (in progress)
- ✅ **v3.0 SaaS Self-Service** -- Phases 9-15 (shipped 2026-04-12)
- 🚧 **v3.0 Production Deploy** -- Phases 16-19 (in progress)

## Phases

<details>
<summary>✅ v1.0 MVP (Phases 1-4) -- SHIPPED 2026-03-24</summary>

- [x] Phase 1: Foundation (5/5 plans) -- Auth, client CRUD, dashboard shell
- [x] Phase 2: Simple Monitors (5/5 plans) -- Uptime, SSL, domain, blacklist
- [x] Phase 3: Deep Monitoring (9/9 plans) -- Log analysis, CVE scan, Cloudflare, AI summaries
- [x] Phase 4: Reports and Score (4/4 plans) -- PDF reports, security score 0-100

</details>

<details>
<summary>🚧 v2.0 Client-Ready (Phases 5-8)</summary>

- [x] Phase 5: Security Hardening (4/4 plans) -- Codebase seguro para dados reais
- [x] Phase 6: Infrastructure (3/3 plans) -- Supabase, Cloudflare Tunnel, zero-trust
- [ ] Phase 7: Reports (1/3 plans) -- PDF branding, LGPD, email delivery
- [x] Phase 8: Client Operations (4/4 plans) -- Onboarding wizard, alert emails, E2E

</details>

<details>
<summary>✅ v3.0 SaaS Self-Service (Phases 9-15) -- SHIPPED 2026-04-12</summary>

- [x] Phase 9: Multi-Tenant Foundation (4/4 plans)
- [x] Phase 10: Client Dashboard & AI (5/5 plans)
- [ ] Phase 11: Signup & Onboarding (0/3 plans)
- [x] Phase 12: Admin Panel & Billing (5/6 plans)
- [x] Phase 13: Security Audit & Launch (5/5 plans)
- [x] Phase 14: Product Completeness & Polish (5/5 plans)
- [x] Phase 15: UI Polish & MVP Validation (3/3 plans)

</details>

### v3.0 Production Deploy

**Milestone Goal:** Colocar o Cyphron em producao no dominio cyphronsec.com com infra serverless/managed (Fly.io + Vercel + Supabase + Upstash + Cloudflare), observabilidade baseline (Sentry + Better Stack), CI/CD automatizado, e Stripe pronto para ativacao pos-CNPJ.

- [ ] **Phase 16: Infrastructure Foundation** - DNS no Cloudflare, Supabase prod, Upstash Redis, backend containerizado e deployado no Fly.io (FastAPI + Celery worker + Celery beat)
- [ ] **Phase 17: Frontend Deploy & CI/CD** - Frontend na Vercel com dominio cyphronsec.com, GitHub Actions pipeline, Alembic migrations automatizadas no deploy
- [ ] **Phase 18: Observability & Hardening** - Sentry para erros, Better Stack para uptime, rate limiting de producao, CORS restrito, secrets management, Stripe live keys
- [ ] **Phase 19: Validation & Handoff** - Smoke tests E2E em producao, runbook de operacao, guia de env vars

## Phase Details

<details>
<summary>v1.0 MVP Phase Details (Phases 1-4)</summary>

### Phase 1: Foundation
**Goal**: Auth, client CRUD, dashboard shell
**Plans**: 5/5 complete

### Phase 2: Simple Monitors
**Goal**: Uptime, SSL, domain, blacklist monitoring
**Plans**: 5/5 complete

### Phase 3: Deep Monitoring
**Goal**: Log analysis, CVE scan, Cloudflare, AI summaries
**Plans**: 9/9 complete

### Phase 4: Reports and Score
**Goal**: PDF reports, security score 0-100
**Plans**: 4/4 complete

</details>

<details>
<summary>v3.0 SaaS Self-Service Phase Details (Phases 9-15)</summary>

### Phase 9: Multi-Tenant Foundation
**Goal**: Cada query no banco e automaticamente restrita ao tenant autenticado, com isolamento garantido por RLS no PostgreSQL e autenticacao self-service separada do admin
**Depends on**: Phase 8
**Requirements**: TENANT-01, TENANT-02, TENANT-03, TENANT-04, AUTH-01, AUTH-02, AUTH-03, AUTH-04, AUTH-05
**Plans**: 4/4 complete

### Phase 10: Client Dashboard & AI
**Goal**: Cliente PME acessa dashboard proprio com visao completa de sua postura de seguranca, resumos AI em portugues nao-tecnico com sugestoes de remediacao
**Depends on**: Phase 9
**Requirements**: DASH-01, DASH-02, DASH-03, DASH-04, DASH-05, DASH-06, REMED-01, REMED-02, REMED-03, LGPD-01, LGPD-02, AUTH-06, AUTH-07, AUTH-08
**Plans**: 5/5 complete

### Phase 11: Signup & Onboarding
**Goal**: Operador pode convidar clientes via painel admin com link de ativacao, cliente ativa conta e ve tour guiado no primeiro acesso
**Depends on**: Phase 9, Phase 10
**Requirements**: ONBRD-01, ONBRD-02, ONBRD-03, ONBRD-04, ONBRD-05, ONBRD-06
**Plans**: 0/3 planned

### Phase 12: Admin Panel & Billing
**Goal**: Henrique gerencia a plataforma via painel admin com metricas de negocio, e clientes podem assinar e pagar via Stripe
**Depends on**: Phase 9, Phase 10
**Requirements**: ADMIN-01, ADMIN-02, ADMIN-03, ADMIN-04, BILL-01, BILL-02, BILL-03, BILL-04, BILL-05
**Plans**: 5/6 in progress

### Phase 13: Security Audit & Launch
**Goal**: Auditoria de seguranca abrangente validando isolamento, autenticacao e protecao
**Depends on**: Phase 12
**Requirements**: SEC-01, SEC-02, SEC-03, SEC-04
**Plans**: 5/5 complete

### Phase 14: Product Completeness & Polish
**Goal**: Fechar gaps de valor: CVE no dashboard, Monthly Advisor funcional, admin UI polish, Stripe config, consistencia
**Depends on**: Phase 13
**Plans**: 5/5 complete

### Phase 15: UI Polish & MVP Validation
**Goal**: Polimento visual da landing page para reuniao [accelerator program]
**Depends on**: Phase 14
**Plans**: 3/3 complete

</details>

### Phase 16: Infrastructure Foundation
**Goal**: Backend do Cyphron roda em producao no Fly.io com banco Supabase dedicado e Redis Upstash, acessivel via cyphronsec.com com SSL e WAF do Cloudflare
**Depends on**: Phase 15 (v3.0 SaaS codebase complete)
**Requirements**: DNS-01, DNS-02, DNS-03, BACK-01, BACK-02, BACK-03, BACK-04, BACK-05, BACK-06
**Success Criteria** (what must be TRUE):
  1. cyphronsec.com resolve via Cloudflare DNS com certificado SSL valido (HTTPS funciona no browser sem warnings)
  2. Cloudflare WAF free tier esta ativo protegendo contra DDoS e bots basicos (painel Cloudflare mostra regras ativas)
  3. Backend FastAPI responde no endpoint /health em producao (curl retorna 200 com body valido)
  4. Celery worker e Celery beat rodam como processos separados no Fly.io e executam tasks (logs do Fly.io mostram heartbeat e task execution)
  5. Backend conecta ao Supabase production (projeto separado de dev) e ao Upstash Redis sem erros (healthcheck confirma DB e broker)
**Plans**: 4 plans
Plans:
- [x] 16-01-PLAN.md -- Dockerfile, entrypoint, fly.toml, .dockerignore para Fly.io multi-process
- [ ] 16-02-PLAN.md -- Registro dominio cyphronsec.com + Cloudflare DNS/SSL/WAF
- [ ] 16-03-PLAN.md -- Supabase production project + Upstash Redis instance
- [ ] 16-04-PLAN.md -- Deploy backend no Fly.io (flyctl + secrets + deploy + DNS CNAME)

### Phase 17: Frontend Deploy & CI/CD
**Goal**: Frontend esta live na Vercel com dominio cyphronsec.com, deploys sao automatizados via GitHub Actions, e migrations rodam no pipeline de deploy
**Depends on**: Phase 16 (backend running, DNS configured)
**Requirements**: FRONT-01, FRONT-02, FRONT-03, CICD-01, CICD-02, CICD-03, BACK-07
**Success Criteria** (what must be TRUE):
  1. cyphronsec.com carrega a landing page do Cyphron no browser (Vercel serve o frontend com env vars de producao apontando para o backend Fly.io)
  2. Push to main no GitHub dispara deploy automatico do frontend na Vercel E do backend no Fly.io (GitHub Actions logs mostram success)
  3. PR no GitHub dispara lint + type-check automaticamente (Actions check aparece no PR com status pass/fail)
  4. Alembic migrations rodam automaticamente no deploy do backend com STRIPE_PRICE_ID_COMPLETO injetado (migration 018 executa sem erro)
**Plans**: 5 plans
Plans:
- [ ] 17-01-PLAN.md -- CORS update backend/app/main.py + deploy + validar migration 018 (BACK-07)
- [ ] 17-02-PLAN.md -- Vercel custom domain cyphronsec.com + Cloudflare DNS (proxy OFF) + smoke curl
- [ ] 17-03-PLAN.md -- GitHub Actions ci.yml (lint frontend + ruff backend) em PR (CICD-01)
- [ ] 17-04-PLAN.md -- GitHub Actions deploy-backend.yml (flyctl deploy push master) + FLY_API_TOKEN secret (CICD-03)
- [ ] 17-05-PLAN.md -- E2E validation, Vercel auto-deploy verify (CICD-02), final SUMMARY
**UI hint**: yes

### Phase 18: Observability & Hardening
**Goal**: Producao tem monitoramento de erros e uptime, seguranca de producao ativa (rate limiting, CORS, secrets), e Stripe pronto para ativacao quando CNPJ chegar
**Depends on**: Phase 17 (all services deployed and accessible)
**Requirements**: OBS-01, OBS-02, OBS-03, OBS-04, HARD-01, HARD-02, HARD-03, HARD-04
**Success Criteria** (what must be TRUE):
  1. Erro no backend aparece no Sentry com stack trace, request context e tags de environment (verificavel provocando um erro de teste)
  2. Erro no frontend React aparece no Sentry com component tree e user context (verificavel provocando um erro de teste)
  3. Better Stack alerta quando /health do backend ou landing page do frontend ficam indisponiveis (verificavel parando o servico temporariamente)
  4. Login com credenciais erradas 6 vezes em 15 minutos retorna 429 Too Many Requests (rate limit de producao: 5/15min)
  5. Request de origem diferente de cyphronsec.com e rejeitada pelo CORS, e todas as variaveis sensiveis estao em secrets do Fly.io/Vercel (nenhuma em .env commitado)
**Plans**: 13 plans
Plans:
- [x] 18-01-PLAN.md -- Schema cleanup atomic (email_notifications_enabled) — fix regression 500 em /api/admin/clients/
- [x] 18-02-PLAN.md -- Wave 0 test harness (6 test files: Sentry init, rate limit, CORS, CF Access path, Supabase JWT, schema cleanup regression)
- [x] 18-03-PLAN.md -- Backend Sentry init + PII scrubbing + release tagging (OBS-01)
- [x] 18-04-PLAN.md -- Frontend Sentry + ErrorBoundary + ErrorFallback UI-SPEC §Flow C (OBS-02)
- [x] 18-05-PLAN.md -- require_admin_aal2 dep em deps.py (AAL + ADMIN_EMAILS check)
- [x] 18-06-PLAN.md -- MFA admin UI (OtpInput + MfaEnrollPage + MfaChallengePage + rotas) — closed 2026-04-19 with E2E enroll + challenge in prod
- [x] 18-07-PLAN.md -- Auth consolidation: migrate henrique → Supabase + drop public.users + remove bcrypt (HARD-01)
- [x] 18-08-PLAN.md -- CORS strict allowlist + CF Access path-scope /api/admin/* (HARD-02)
- [x] 18-09-PLAN.md -- Rate limit tuning 5/15min admin + 7/15min cliente + Redis storage (HARD-01)
- [x] 18-10-PLAN.md -- CODEOWNERS + branch protection + Stripe live placeholders + secrets audit (HARD-03, HARD-04)
- [x] 18-11-PLAN.md -- Better Stack monitors /health + landing + Sentry→BS webhook + push alerts (OBS-03, OBS-04)
- [~] 18-12-PLAN.md -- Dogfooding zentrasec.com + journey validation (D-06) — closed PARTIAL 2026-04-19; admin side fully validated through Stripe Checkout webhook; customer-side login + dashboard BLOCKED by missing post-payment Supabase user provisioning (Phase 11 gap, never wired). Captured as Phase 19 first plan. See 18-12-JOURNEY.md.
- [x] 18-13-PLAN.md -- UI cleanup "Criar conta" removal + worker auto_stop validation (D-03, D-04)

### Phase 19: Validation & Handoff
**Goal**: Producao e validada end-to-end com smoke tests e documentacao operacional permite que Henrique opere, diagnostique e faca rollback sem depender do Claude
**Depends on**: Phase 18 (production fully configured)
**Requirements**: VAL-01, VAL-02, VAL-03, VAL-04, DOC-01, DOC-02
**Success Criteria** (what must be TRUE):
  1. Landing page carrega em producao e formulario de contato envia lead com sucesso (smoke test passa)
  2. Operador consegue fazer login em producao, ver dashboard com clientes, e monitores executam gerando alertas (smoke test passa)
  3. Cliente consegue fazer login via Supabase Auth em producao e ver seu dashboard (smoke test passa)
  4. Runbook documenta: como ver logs (Fly.io), como reiniciar servicos, como fazer rollback de deploy, como rotacionar secrets
  5. Guia de env vars lista todas as variaveis de cada servico (Fly.io, Vercel, Supabase, Upstash, Stripe, Sentry, Better Stack) com descricao e instrucoes de rotacao

## Progress

**Execution Order:**
Phases execute in order: 16 -> 17 -> 18 -> 19

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Foundation | v1.0 | 5/5 | Complete | 2026-03-20 |
| 2. Simple Monitors | v1.0 | 5/5 | Complete | 2026-03-21 |
| 3. Deep Monitoring | v1.0 | 9/9 | Complete | 2026-03-22 |
| 4. Reports and Score | v1.0 | 4/4 | Complete | 2026-03-24 |
| 5. Security Hardening | v2.0 | 4/4 | Complete | 2026-03-26 |
| 6. Infrastructure | v2.0 | 3/3 | Complete | 2026-03-27 |
| 7. Reports | v2.0 | 1/3 | In progress | - |
| 8. Client Operations | v2.0 | 4/4 | Complete | 2026-03-28 |
| 9. Multi-Tenant Foundation | v3.0 SaaS | 4/4 | Complete | - |
| 10. Client Dashboard & AI | v3.0 SaaS | 5/5 | Complete | 2026-04-08 |
| 11. Signup & Onboarding | v3.0 SaaS | 0/3 | Planned | - |
| 12. Admin Panel & Billing | v3.0 SaaS | 5/6 | In Progress | - |
| 13. Security Audit & Launch | v3.0 SaaS | 5/5 | Complete | 2026-04-10 |
| 14. Product Completeness | v3.0 SaaS | 5/5 | Complete | 2026-04-11 |
| 15. UI Polish & MVP Validation | v3.0 SaaS | 3/3 | Complete | 2026-04-12 |
| 16. Infrastructure Foundation | v3.0 Deploy | 1/4 | In Progress|  |
| 17. Frontend Deploy & CI/CD | v3.0 Deploy | 0/? | Not started | - |
| 18. Observability & Hardening | v3.0 Deploy | 10/13 | In Progress|  |
| 19. Validation & Handoff | v3.0 Deploy | 0/? | Not started | - |
