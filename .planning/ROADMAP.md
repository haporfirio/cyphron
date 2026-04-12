# Roadmap: Cyphron

## Milestones

- ✅ **v1.0 MVP** -- Phases 1-4 (shipped 2026-03-24) -- [archive](milestones/v1.0-ROADMAP.md)
- 🚧 **v2.0 Client-Ready** -- Phases 5-8 (in progress)
- 📋 **v3.0 SaaS Self-Service** -- Phases 9-13 (planned)

## Phases

<details>
<summary>✅ v1.0 MVP (Phases 1-4) -- SHIPPED 2026-03-24</summary>

- [x] Phase 1: Foundation (5/5 plans) -- Auth, client CRUD, dashboard shell
- [x] Phase 2: Simple Monitors (5/5 plans) -- Uptime, SSL, domain, blacklist
- [x] Phase 3: Deep Monitoring (9/9 plans) -- Log analysis, CVE scan, Cloudflare, AI summaries
- [x] Phase 4: Reports and Score (4/4 plans) -- PDF reports, security score 0-100

</details>

<details>
<summary>🚧 v2.0 Client-Ready (Phases 5-8) -- IN PROGRESS</summary>

- [x] Phase 5: Security Hardening (4/4 plans) -- Codebase seguro para dados reais
- [x] Phase 6: Infrastructure (3/3 plans) -- Supabase, Cloudflare Tunnel, zero-trust
- [ ] Phase 7: Reports (1/3 plans) -- PDF branding, LGPD, email delivery
- [x] Phase 8: Client Operations (4/4 plans) -- Onboarding wizard, alert emails, E2E

</details>

### 📋 v3.0 SaaS Self-Service

**Milestone Goal:** Transformar Cyphron de ferramenta interna para plataforma SaaS multi-tenant onde cada empresa PME acessa seu proprio dashboard com analises de seguranca da IA, sem intermediario tecnico.

- [ ] **Phase 9: Multi-Tenant Foundation** - Isolamento de dados com RLS, autenticacao self-service com Supabase Auth, e separacao de roles admin/cliente
- [x] **Phase 10: Client Dashboard & AI** - Dashboard do cliente com score, alertas, resumos AI em portugues, sugestoes de remediacao, LGPD compliance e configuracoes de conta (completed 2026-04-08)
- [ ] **Phase 11: Signup & Onboarding** - Landing page institucional, fluxo invite-only (convite + ativacao + tour guiado), validacao de dominio
- [ ] **Phase 12: Admin Panel & Billing** - Painel admin com metricas da plataforma, gestao de planos, integracao Stripe com PIX e feature gating
- [x] **Phase 13: Security Audit & Launch** - Auditoria de seguranca abrangente, validacao RLS cross-tenant, WAF producao, rate limiting final (completed 2026-04-10)
- [x] **Phase 14: Product Completeness & Polish** - CVE no dashboard do cliente, Monthly Advisor funcional, admin UI polish (relatorios + ativar cliente), Stripe config, consistencia de metricas (completed 2026-04-11)

## Phase Details

### Phase 9: Multi-Tenant Foundation
**Goal**: Cada query no banco e automaticamente restrita ao tenant autenticado, com isolamento garantido por RLS no PostgreSQL e autenticacao self-service separada do admin
**Depends on**: Phase 8 (v2.0 complete)
**Requirements**: TENANT-01, TENANT-02, TENANT-03, TENANT-04, AUTH-01, AUTH-02, AUTH-03, AUTH-04, AUTH-05
**Success Criteria** (what must be TRUE):
  1. Um usuario autenticado como cliente consegue consultar apenas seus proprios dados de monitoramento -- tentativa de acessar dados de outro tenant retorna 403 ou lista vazia
  2. Usuario pode criar conta com email/senha via signup publico e recebe email de verificacao antes de acessar o dashboard
  3. Usuario pode redefinir senha esquecida via link de email e a sessao persiste apos refresh do browser
  4. Tasks do Celery processam monitoramento de cada tenant isoladamente -- relatorio/alerta de um tenant nunca contem dados de outro
  5. Operador admin e usuario cliente usam fluxos de autenticacao separados com roles distintos no mesmo sistema
**Plans**: 4 plans

Plans:
- [x] 09-01-PLAN.md -- Data layer: ClientUser model, RLS policies (16 tables), composite indexes
- [x] 09-02-PLAN.md -- Backend auth: Supabase config, JWT deps, CF Access exemption, signup endpoint
- [x] 09-03-PLAN.md -- Frontend auth: Supabase client, auth store/hook, login/signup/reset pages
- [x] 09-04-PLAN.md -- Celery hardening: assert guards, per-client try/except, dual auth tests

**Note**: SEC-01 applies -- security review of all new code in this phase (OWASP top 10, IDOR, injection)

### Phase 10: Client Dashboard & AI
**Goal**: Cliente PME acessa dashboard proprio com visao completa de sua postura de seguranca, resumos AI em portugues nao-tecnico com sugestoes de remediacao, conformidade LGPD interativa e gerenciamento de conta
**Depends on**: Phase 9
**Requirements**: DASH-01, DASH-02, DASH-03, DASH-04, DASH-05, DASH-06, REMED-01, REMED-02, REMED-03, LGPD-01, LGPD-02, AUTH-06, AUTH-07, AUTH-08
**Success Criteria** (what must be TRUE):
  1. Cliente pode ver seu score de seguranca (0-100) com grafico de tendencia e cards de status dos 4 monitoramentos (uptime, SSL, dominio, DNSBL) em um dashboard unificado
  2. Cliente pode ver alertas ativos com severidade, ler o ultimo resumo AI em portugues nao-tecnico ("O que aconteceu" + "O que fazer"), e acessar sugestoes de remediacao por finding
  3. Cliente pode acessar lista de relatorios PDF gerados com download, e relatorios mensais aparecem automaticamente no dashboard
  4. Cliente pode ver dashboard LGPD interativo mapeando monitoramentos ativos aos artigos da LGPD (46, 48, 37, 50) com status de conformidade em tempo real
  5. Cliente pode editar perfil (nome, email), alterar senha e configurar preferencias de notificacao (alertas por email, limites de severidade)
**Plans**: 5 plans

Plans:
- [x] 10-01-PLAN.md -- Backend data layer: indicator service extraction, schemas, score trend, notification migration
- [x] 10-02-PLAN.md -- Backend client API: dashboard, alerts, reports, LGPD, AI summaries, settings endpoints
- [x] 10-03-PLAN.md -- Frontend core: API client module, types, sidebar update (D-01), Overview dynamic conversion
- [x] 10-04-PLAN.md -- Frontend pages: AlertsPage (inline remediation), ReportsPage (PDF download), LGPDPage (article cards)
- [x] 10-05-PLAN.md -- Frontend pages: AISummariesPage (tabs), SettingsPage (profile/password/notifications), route wiring

**UI hint**: yes
**Note**: SEC-01 applies. Frontend: structure/wireframes by Claude, visual design by user via Google AI Studio

### Phase 11: Signup & Onboarding
**Goal**: Operador pode convidar clientes via painel admin com link de ativacao, cliente ativa conta e ve tour guiado no primeiro acesso, landing page institucional serve como vitrine publica do produto
**Depends on**: Phase 9 (auth system), Phase 10 (dashboard exists to land on)
**Requirements**: ONBRD-01, ONBRD-02, ONBRD-03, ONBRD-04, ONBRD-05, ONBRD-06
**Success Criteria** (what must be TRUE):
  1. Visitante pode ver landing page institucional com features, como funciona, FAQ e CTA "Solicitar Demonstracao"
  2. Operador pode convidar cliente via painel admin (email + empresa), cliente recebe email branded com link de ativacao
  3. Cliente pode ativar conta via link (define senha + nome), e apos ativacao ve tour guiado de 4 passos no dashboard
  4. Dominio e validado por alcancabilidade (DNS + HTTP) quando operador adiciona no painel
**Plans**: 3 plans

Plans:
- [ ] 11-01-PLAN.md -- Backend: invitation model, endpoints (create/activate), email template, domain validation, tests
- [ ] 11-02-PLAN.md -- Frontend: landing page rewrite (7 components, institutional, no signup/pricing)
- [ ] 11-03-PLAN.md -- Frontend: ActivatePage, GuidedTour, InviteDialog, route wiring, human verification

**UI hint**: yes
**Note**: SEC-01 applies. Frontend: structure/wireframes by Claude, visual design by user via Google AI Studio. Modelo mudou de self-service para invite-only (ver 11-CONTEXT.md). ONBRD-02 e ONBRD-05 deferidos.

### Phase 12: Admin Panel & Billing
**Goal**: Henrique gerencia a plataforma via painel admin com metricas de negocio (SEM acesso a dados de seguranca de clientes), e clientes podem assinar e pagar via Stripe com suporte a PIX
**Depends on**: Phase 9 (tenant model), Phase 10 (client features exist)
**Requirements**: ADMIN-01, ADMIN-02, ADMIN-03, ADMIN-04, BILL-01, BILL-02, BILL-03, BILL-04, BILL-05
**Success Criteria** (what must be TRUE):
  1. Admin pode ver metricas da plataforma (total clientes, MRR estimado, distribuicao de planos, signups recentes) e saude do sistema (tasks Celery, status de monitoramento)
  2. Admin pode gerenciar planos/tiers e ver overview de clientes (nome, plano, status) sem NUNCA acessar dados de seguranca dos clientes -- endpoints de seguranca retornam 403 para role admin
  3. Plano do cliente determina limites de acesso a features (dominios, endpoints, frequencia) e cliente pode ver seu plano atual e uso
  4. Cliente pode assinar e pagar via Stripe Checkout com suporte a PIX, e lifecycle de subscription e gerenciado via webhooks (created, updated, deleted, invoice.paid, payment_failed)
**Plans**: 6 plans

Plans:
- [x] 12-01-PLAN.md -- Data layer: Plan, Subscription, StripeEvent models, migration, repos, schemas, Stripe SDK
- [x] 12-02-PLAN.md -- Admin backend: metrics, clients, plans, system-health endpoints + plan service
- [x] 12-03-PLAN.md -- Billing backend: Stripe Checkout, Portal, webhook handler, feature gate
- [x] 12-04-PLAN.md -- Admin frontend: AdminLayout, MetricCard, AdminMetrics page, AdminClients page
- [x] 12-05-PLAN.md -- Admin frontend: AdminPlans page (PlanDialog CRUD), AdminSystemHealth page
- [ ] 12-06-PLAN.md -- Client billing UI: BillingSection in Settings, SubscriptionInactive page, subscription gate

**UI hint**: yes
**Note**: SEC-01 applies. Frontend: structure/wireframes by Claude, visual design by user via Google AI Studio. Research flags verification of PIX Automatico support in Stripe Brazil account before billing implementation.

### Phase 13: Security Audit & Launch
**Goal**: Plataforma passa por auditoria de seguranca abrangente validando que todos os mecanismos de isolamento, autenticacao e protecao funcionam corretamente, com QA funcional completo e limpeza de codigo
**Depends on**: Phase 12 (all features complete)
**Requirements**: SEC-01, SEC-02, SEC-03, SEC-04
**Success Criteria** (what must be TRUE):
  1. Auditoria valida que RLS impede acesso cross-tenant em 100% dos endpoints -- teste de penetracao simulado com usuario A tentando acessar dados do usuario B falha em todos os cenarios
  2. Cloudflare WAF e Access policies estao configurados para producao -- requisicoes diretas ao backend (bypass Cloudflare) sao rejeitadas
  3. Todos os endpoints client-facing possuem rate limiting configurado e testado -- burst de requests retorna 429 antes de degradar o servico
  4. Revisao de seguranca cumulativa do codigo de todas as fases v3.0 contra OWASP top 10 esta completa com zero findings criticos abertos
**Plans**: 5 plans

Plans:
- [x] 13-01-PLAN.md -- Security fixes: rate limiting em 14+ endpoints, RLS migration para subscriptions
- [x] 13-02-PLAN.md -- Code cleanup: remover dead code, console.log, estabilizar landing page
- [x] 13-03-PLAN.md -- Security audit: test_security_audit.py OWASP, pentest cross-tenant, migration chain, RLS coverage
- [x] 13-04-PLAN.md -- QA functional: smoke tests de rotas, verificacao humana E2E
- [x] 13-05-PLAN.md -- Celery QA + docs: verificacao 15 beat tasks, README com setup/credenciais/endpoints

**Note**: SEC-01 culminates here. This phase validates that per-phase security reviews from Phases 9-12 were effective.

## Progress

**Execution Order:**
Phases execute in order: 9 -> 10 -> 11 -> 12 -> 13
(Phases 11 and 12 may partially overlap after Phase 10 completes)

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
| 9. Multi-Tenant Foundation | v3.0 | 4/4 | Complete | - |
| 10. Client Dashboard & AI | v3.0 | 5/5 | Complete   | 2026-04-08 |
| 11. Signup & Onboarding | v3.0 | 0/3 | Planned | - |
| 12. Admin Panel & Billing | v3.0 | 5/6 | In Progress|  |
| 13. Security Audit & Launch | v3.0 | 5/5 | Complete    | 2026-04-10 |
| 14. Product Completeness & Polish | v3.0 | 5/5 | Complete    | 2026-04-11 |
| 15. UI Polish & MVP Validation | v3.0 | 3/3 | Complete    | 2026-04-12 |

### Phase 14: Product Completeness & Polish

**Goal:** Fechar os gaps de valor descobertos na verificacao humana da Fase 13 — CVE exposto no dashboard do cliente, Monthly Advisor funcional (nao mais stub), admin UI polish (pagina de relatorios + botao ativar cliente), Stripe config end-to-end, e auditoria de consistencia dos dados exibidos no dashboard
**Requirements**: VULN-01, REMED-03, ADMIN-03, ADMIN-05, BILL-04, BILL-05, DATA-01, DATA-02, DASH-01, DASH-02, REMED-01, DASH-05, SEC-01, TENANT-02, D-01..D-23
**Depends on:** Phase 13
**Plans:** 5/5 plans complete

Plans:
- [x] 14-01-PLAN.md — CVE no dashboard do cliente v3.0 (endpoint + indicator + Vulnerabilities page) [Wave 1]
- [x] 14-02-PLAN.md — Monthly Advisor funcional (schema + service + Celery tasks + admin trigger + empty state) [Wave 1]
- [x] 14-03-PLAN.md — Admin UI polish: Ativar cliente button + AdminReports page [Wave 1]
- [x] 14-04-PLAN.md — Stripe config end-to-end (env + Alembic 018 + smoke test E2E) [Wave 2, human-verify]
- [x] 14-05-PLAN.md — Consistencia e auditoria: session.flush audit + Demo Corp removal + recent signups + Celery freshness [Wave 2]

Wave 1 (parallel, autonomous): 14-01, 14-02, 14-03
Wave 2 (depends on Wave 1): 14-04 (smoke test gates), 14-05 (audit covers Wave 1 changes)

See `.planning/phases/14-product-completeness/14-CONTEXT.md` for full scope discussion.

### Phase 15: UI Polish & MVP Validation

**Goal:** Polimento visual da landing page para reuniao Blue Ocean (2026-04-15): remover WhatsApp, substituir mockup por screenshots reais com tabs interativas, otimizar performance de animacoes, e corrigir 2 bugs pendentes (botao Novo cliente + 500 em /api/reports/)
**Requirements**: D-01, D-02, D-03, D-04, D-05, D-06, D-07, D-08, D-09, D-10, D-11
**Depends on:** Phase 14
**Plans:** 3/3 plans complete

Plans:
- [x] 15-01-PLAN.md — Remover WhatsApp + otimizar animacoes framer-motion (D-01..D-03, D-09) [Wave 1]
- [x] 15-02-PLAN.md — ProductPreview rewrite: tabs interativas com screenshots reais (D-04..D-08) [Wave 1, human-action]
- [x] 15-03-PLAN.md — Bug fixes: botao Novo cliente + fix 500 /api/reports/ (D-10, D-11) [Wave 1]

Wave 1 (all parallel): 15-01, 15-02, 15-03
Note: 15-02 has human-action checkpoint (screenshot capture).

See `.planning/phases/15-ui-polish-mvp-validation/15-CONTEXT.md` for full scope discussion.
