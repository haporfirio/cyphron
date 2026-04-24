# Phase 10: Client Dashboard & AI - Context

**Gathered:** 2026-04-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Dashboard completo do cliente PME com visão unificada de postura de segurança: score 0-100 com tendência, cards de monitoramento (uptime, SSL, domínio, DNSBL), alertas com severidade, resumos AI em português não-técnico com sugestões de remediação inline, relatórios PDF com download, dashboard LGPD interativo mapeando artigos 46/48/37/50, e gestão de conta (perfil, senha, preferências de notificação).

Não inclui: landing page/signup (Phase 11), painel admin (Phase 12), billing/Stripe (Phase 12), onboarding wizard (Phase 11).

</domain>

<decisions>
## Implementation Decisions

### Estrutura do Dashboard
- **D-01:** Navegação via sidebar fixa com ícones + labels. Seções: Overview, Alertas, Relatórios, LGPD, Resumos AI, Configurações. Reutiliza padrão de sidebar do layout operador.
- **D-02:** Overview.tsx já tem mockup estático (Score Gauge + AI Summary + Monitor Cards + Alerts). Será a base para a página Overview real com dados dinâmicos via API.

### Resumos AI & Remediação
- **D-03:** Resumo AI diário aparece como card na Overview (formato "O que aconteceu" + "O que fazer" em 3-5 frases simples em português não-técnico) E também em página dedicada com histórico de resumos anteriores.
- **D-04:** Sugestões de remediação por finding são inline nos alertas — cada alerta/finding tem botão "O que fazer?" que expande a sugestão AI direto na lista, sem navegação extra (REMED-02).
- **D-05:** Relatórios AI existentes do operador servem de base. Adaptar linguagem para PME sem time técnico.

### Dashboard LGPD
- **D-06:** Cards por artigo LGPD (46, 48, 37, 50) mostrando quais monitoramentos atendem cada artigo e status (conforme/parcial/não conforme). Visual simples para PME entender rápido.
- **D-07:** Status de conformidade calculado em tempo real baseado nos monitoramentos ativos do cliente (LGPD-02).

### Relatórios
- **D-08:** Lista de relatórios PDF gerados com download direto. Relatórios mensais auto-gerados aparecem automaticamente (DASH-05, DASH-06). Backend já gera PDFs via Celery Beat.

### Claude's Discretion
- Header do dashboard (branding, notificações, avatar, menu) — seguir melhores práticas SaaS
- AI Security Advisor mensal (REMED-03) — organização dentro da página de resumos AI ou seção própria
- Configurações de notificação — escopo simplificado para público PME (toggle email + severidade mínima recomendado)
- Edição de perfil e troca de senha — UX padrão com Supabase Auth
- Layout responsivo e micro-interações
- Esquema de cores e tipografia seguem paleta existente (Orbit Navy #0A1024 + Electric Blue #0066FF)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — DASH-01, DASH-02, DASH-03, DASH-04, DASH-05, DASH-06, REMED-01, REMED-02, REMED-03, LGPD-01, LGPD-02, AUTH-06, AUTH-07, AUTH-08

### Project Context
- `.planning/PROJECT.md` — Stack, UX simples PMEs, IA mastigada, LGPD como diferencial, paleta Orbit Navy + Electric Blue
- `.planning/ROADMAP.md` §Phase 10 — Goal, success criteria, 5 critérios de aceitação, SEC-01 applies, UI hint: yes

### Prior Phase Context
- `.planning/phases/09-multi-tenant-foundation/09-CONTEXT.md` — Dual auth, RLS, `get_current_client_user()`, tenant isolation, rotas separadas /login vs /admin/login

### Código existente — base de implementação
- `frontend/src/pages/dashboard/Overview.tsx` — Mockup estático do dashboard cliente (Score Gauge, AI Summary, Monitor Cards, Alerts)
- `frontend/src/stores/clientAuthStore.ts` — Zustand store para auth state do cliente com Supabase session
- `frontend/src/hooks/useClientAuth.ts` — Hook de auth do cliente
- `frontend/src/lib/supabase.ts` — Cliente Supabase configurado
- `backend/app/api/dashboard.py` — API dashboard operador com toda lógica de indicadores (thresholds, sparklines)
- `backend/app/api/client_api/auth.py` — Client auth endpoints (signup, me)
- `backend/app/api/deps.py` — `get_current_client_user()` dependency para endpoints do cliente
- `backend/app/repositories/score_repo.py` — Score de segurança queries
- `backend/app/repositories/alert_repo.py` — Alertas queries
- `backend/app/repositories/monitor_repo.py` — Monitor results queries
- `backend/app/repositories/ai_summary_repo.py` — Resumos AI queries
- `backend/app/repositories/report_repo.py` — Relatórios queries

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `Overview.tsx` — Mockup completo com ScoreGauge, AISummary, MonitorCard, AlertsTable. Converter de dados estáticos para dinâmicos.
- `backend/app/api/dashboard.py` — Toda lógica de indicator computation (uptime thresholds, SSL expiry, domain expiry, DNSBL). Adaptar para client API.
- Repositórios existentes (score_repo, alert_repo, monitor_repo, ai_summary_repo, report_repo) — Queries prontas, adicionar filtro por client_id via RLS.
- shadcn/ui components — card, badge, tabs, skeleton, dialog, dropdown-menu, switch, select todos disponíveis.
- Recharts — Já configurado para gráficos (usado no score trend do operador).
- clientAuthStore + useClientAuth — State management e hook de auth do cliente prontos.

### Established Patterns
- Dual auth: operador via cookie (`get_current_user`), cliente via Supabase JWT (`get_current_client_user`)
- Frontend client routing: `/login`, `/signup`, `/reset-password` já existem
- API client prefix: `backend/app/api/client_api/` com router dedicado
- RLS no banco garante isolamento automático por tenant

### Integration Points
- `frontend/src/App.tsx` — Adicionar rotas do dashboard cliente (sidebar + pages)
- `backend/app/api/client_api/` — Novos routers: dashboard, alerts, reports, lgpd, settings, ai-summaries
- `backend/app/main.py` — Registrar novos client routers
- `frontend/src/pages/dashboard/` — Novas páginas: Alerts, Reports, LGPD, AISummaries, Settings

</code_context>

<specifics>
## Specific Ideas

- Professor [FIAP mentor] (FIAP) validou: UX simples, IA mastigada, foco em PMEs sem time técnico
- Tom dos resumos AI: "O que aconteceu" + "O que fazer" — linguagem leiga, zero jargão técnico
- LGPD é argumento de venda principal — dashboard deve ser visualmente impactante e fácil de entender
- Design visual será refinado pelo usuário no Google AI Studio — Claude fornece estrutura/wireframes, não design final

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 10-client-dashboard-ai*
*Context gathered: 2026-04-06*
