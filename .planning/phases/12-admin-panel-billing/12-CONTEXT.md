# Phase 12: Admin Panel & Billing - Context

**Gathered:** 2026-04-09
**Status:** Ready for planning

<domain>
## Phase Boundary

Painel admin dedicado em /admin/* para Henrique gerenciar a plataforma (métricas de negócio, overview de clientes, gestão de planos, saúde do sistema) SEM acesso a dados de segurança de clientes. Integração Stripe Checkout com PIX + cartão de crédito para cobrança recorrente automática após ativação de conta. Feature gating simples com 1 plano completo inicial e estrutura flexível para múltiplos tiers futuros. Cliente vê seu plano e uso nas configurações com acesso ao Stripe Customer Portal.

Não inclui: landing page (Phase 11), dashboard do cliente (Phase 10), onboarding/convite (Phase 11), security audit (Phase 13). Criação de conta Stripe + CNPJ/MEI são pré-requisitos de go-live, não de desenvolvimento.

</domain>

<decisions>
## Implementation Decisions

### Painel Admin — Navegação e Layout
- **D-01:** Admin em rotas próprias /admin/* com login dedicado /admin/login. Segurança máxima, zero interferência na landing page e experiência do cliente. Cloudflare Access protege /admin/* a nível de rede.
- **D-02:** 4 seções no admin: métricas de negócio (MRR, total clientes, distribuição planos, signups recentes), saúde do sistema (Celery tasks, status monitors, erros), overview de clientes (nome, plano, status — SEM dados de segurança), gestão de planos (CRUD de tiers).
- **D-03:** Refresh manual (dados carregam no page load + botão refresh). Sem polling ou WebSocket. Suficiente para operador solo <50 clientes.

### Domínio e Acesso
- **D-04:** Claude's Discretion: mesmo domínio com paths — `cyphron.com.br/` (landing), `/login` (cliente), `/admin/login` (operador). Deploy único, landing limpa sem botão login (invite-only, Phase 11), Cloudflare Access protege /admin. Path na URL não é falha de segurança — proteção é server-side (CF Access + auth + rate limit).

### Planos e Tiers
- **D-05:** Modelo de Plan flexível no banco que suporta N planos com limites configuráveis (domínios, endpoints, frequência, features). Estrutura pronta para múltiplos tiers futuros.
- **D-06:** Começa com 1 plano "Completo" (R$4.500 setup + R$600/mês). Acesso total a todas as features. [accelerator program] definirá pricing e tiers adicionais depois — banco já suporta.
- **D-07:** Admin pode criar, editar limites e desativar planos via CRUD no painel (ADMIN-02).

### Modelo Comercial & Integração Stripe
- **D-08:** ~~Stripe Checkout integrado ao fluxo self-service~~ **ATUALIZADO:** Venda consultiva — com ticket de R$4.500 setup + R$600/mês, preço NÃO é exposto na landing page. Fluxo: Henrique negocia (WhatsApp/call/email) → fecha → cria cliente no admin → clica "Enviar link de pagamento" → cliente recebe link Stripe Checkout por email → paga. Operador inicia o checkout, não o cliente.
- **D-08b:** Landing page (Phase 11) usa CTA tipo "Agendar demonstração" ou WhatsApp, não "Ver planos/preços". Alinha com modelo invite-only já decidido.
- **D-08c:** Wow moment continua: cliente é convidado → vê dashboard com dados reais → recebe link de pagamento separadamente. Valor percebido antes do pagamento.
- **D-09:** Métodos de pagamento: PIX + cartão de crédito. Ambos habilitados no Stripe Checkout como flags de configuração.
- **D-10:** Desenvolvimento usa Stripe em modo teste (test API keys). Conta Stripe Brasil + CNPJ (MEI mínimo) são pré-requisitos para go-live, não para desenvolvimento. [accelerator program] orienta estrutura jurídica.
- **D-11:** Webhooks Stripe para lifecycle de subscription: `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`, `invoice.payment_failed`. Atualizam status do cliente no banco automaticamente.

### Feature Gating e Inadimplência
- **D-12:** Quando subscription falha (payment_failed), cliente tem 7 dias de grace period. Durante o grace, monitors continuam rodando e Stripe envia lembretes automáticos. Após 7 dias, acesso ao dashboard é bloqueado — cliente vê página "Sua assinatura está inativa" com botão para Stripe Customer Portal.
- **D-13:** Cliente vê "Meu Plano" na página de configurações: nome do plano, próxima cobrança, botão para Stripe Customer Portal (gerenciar pagamento/cartão). Atende BILL-03.
- **D-14:** Feature gating simples por enquanto: plano único = acesso total. Estrutura no banco permite limites por plano (max_domains, max_endpoints, monitor_interval_minutes, etc.) para enforcement futuro quando tiver múltiplos tiers.

### Claude's Discretion
- Layout visual das páginas admin (cards, tabelas, gráficos de métricas)
- Schema das tabelas Plan e Subscription no banco (campos, constraints, indexes)
- Endpoints admin: /api/admin/metrics, /api/admin/clients, /api/admin/plans, /api/admin/system-health, /api/admin/clients/{id}/send-checkout-link
- Endpoints billing: /api/client/billing/portal-session, /api/webhooks/stripe
- Stripe Customer Portal configuration (quais ações o cliente pode fazer)
- Lógica de cálculo de MRR e distribuição de planos
- Página de bloqueio por inadimplência (design e copy)
- Enforcement de feature limits no middleware/dependency injection
- UX do botão "Enviar link de pagamento" no overview do cliente no admin

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — ADMIN-01, ADMIN-02, ADMIN-03, ADMIN-04, BILL-01, BILL-02, BILL-03, BILL-04, BILL-05

### Project Context
- `.planning/PROJECT.md` — Stack, modelo de negócio (R$4.500 setup + R$600/mês), LGPD Art. 46 (admin não vê dados clientes), Cloudflare Tunnel + Access
- `.planning/ROADMAP.md` §Phase 12 — Goal, success criteria, PIX verification flag, SEC-01 applies, UI hint: yes

### Prior Phase Context
- `.planning/phases/09-multi-tenant-foundation/09-CONTEXT.md` — D-04: Admin NUNCA acessa dados de segurança dos clientes. D-05: Mesma app React com rotas separadas. Dual auth (cookie operador + Supabase JWT cliente).
- `.planning/phases/10-client-dashboard-ai/10-CONTEXT.md` — Dashboard cliente com sidebar, Overview, configurações. Paleta Orbit Navy #0A1024 + Electric Blue #0066FF.
- `.planning/phases/11-signup-onboarding/11-CONTEXT.md` — Modelo invite-only. Landing page sem login. Email de convite. Tour guiado. Operador pré-configura tudo.

### Código existente — base de implementação
- `backend/app/api/admin_invitations.py` — Único endpoint admin existente (convites, Phase 11). Padrão de rota /api/admin/* com `get_current_user()`.
- `backend/app/api/dashboard.py` — Dashboard operador com lógica de métricas. Referência de como computar indicadores.
- `backend/app/api/deps.py` — `get_current_user()` dependency para endpoints de operador.
- `backend/app/models/client.py` — Client model (tenant). Não tem campo plan_id ainda.
- `backend/app/config.py` — Settings class com env vars. Adicionar Stripe keys aqui.
- `backend/app/services/email_service.py` — Email já implementado. Referência para notificações de billing.

### State & Blockers
- `.planning/STATE.md` — "Stripe Checkout + Customer Portal para eliminar billing UI custom", "PIX Automático needs Stripe Brazil account verification"

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `admin_invitations.py`: Padrão de rota /api/admin/* com `get_current_user()` — reutilizar para todos os endpoints admin.
- `dashboard.py`: Lógica de computação de métricas (thresholds, sparklines) — referência para métricas de plataforma.
- `client_repo.py`: ClientRepository com queries de clientes — base para overview de clientes no admin.
- shadcn/ui components (card, table, badge, tabs) — disponíveis para layout admin.
- Recharts — já configurado para gráficos (MRR trend, distribuição planos).

### Established Patterns
- Dual auth: operador via cookie (`get_current_user`), cliente via Supabase JWT (`get_current_client_user`)
- API layered: router → service → repository
- Pydantic schemas para I/O
- Rate limiting via slowapi
- Config via Pydantic BaseSettings + .env

### Integration Points
- `backend/app/models/` — Novas models: Plan, Subscription (ou StripeSubscription)
- `backend/app/api/` — Novos routers: admin_metrics.py, admin_plans.py, admin_clients.py, admin_system.py, client_billing.py, stripe_webhooks.py
- `backend/app/main.py` — Registrar novos routers
- `frontend/src/pages/admin/` — Novas páginas admin (não existem ainda)
- `frontend/src/App.tsx` — Adicionar rotas /admin/*
- `backend/app/config.py` — Adicionar STRIPE_SECRET_KEY, STRIPE_PUBLISHABLE_KEY, STRIPE_WEBHOOK_SECRET
- `backend/app/models/client.py` — Adicionar FK para Plan e campos de subscription status

</code_context>

<specifics>
## Specific Ideas

- Admin NUNCA vê dados de segurança — LGPD Art. 46 é argumento de venda, não só compliance
- [accelerator program] está acompanhando o projeto de perto e vai ajudar a definir pricing/tiers — estrutura no banco precisa ser flexível
- Usuário quer ir ao ar o quanto antes — focar em funcional, seguro e leve
- Stripe em modo teste primeiro, conta real + CNPJ quando perto do go-live
- PIX é prioridade para PMEs brasileiras, cartão de crédito como complemento
- Grace period de 7 dias antes de bloquear — equilibra firmeza com relacionamento PME
- Wow moment: cliente vê dados reais antes de pagar (ativação → dashboard → link de pagamento enviado pelo operador)
- Ticket alto (R$4.500+R$600/mês) exige venda consultiva — preço não fica exposto na landing page, operador negocia antes e gera link de checkout pelo admin

</specifics>

<deferred>
## Deferred Ideas

- **Criação de CNPJ/MEI** — Pré-requisito de go-live, [accelerator program] orienta estrutura jurídica
- **Verificação PIX Automático** — Depende de conta Stripe Brasil verificada
- **Múltiplos tiers de plano** — Banco suporta, [accelerator program] define pricing e limites por tier
- **Preços na landing page** — Descartado: venda consultiva, preço não exposto publicamente. CTA é "Agendar demonstração"
- **Self-service troca de plano** — Out of scope (REQUIREMENTS.md), admin altera manualmente para <50 clientes

None — discussion stayed within phase scope

</deferred>

---

*Phase: 12-admin-panel-billing*
*Context gathered: 2026-04-09*
