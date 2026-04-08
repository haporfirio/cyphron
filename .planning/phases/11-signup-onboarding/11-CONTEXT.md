# Phase 11: Signup & Onboarding - Context

**Gathered:** 2026-04-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Fluxo completo de convite e ativação de cliente: operador convida via painel admin (link com token), cliente ativa conta (define senha), passa por tour guiado rápido, e acessa dashboard com dados já populados. Landing page institucional reescrita do zero como vitrine do produto com CTA "Solicitar demonstração". Validação de alcançabilidade de domínio no painel do operador.

Não inclui: self-service signup público (removido do escopo), planos/billing (Phase 12), painel admin completo (Phase 12), DNS TXT ownership verification (deferido para self-service futuro).

**Mudança importante vs ROADMAP.md:** O modelo mudou de self-service para invite-only. Os requirements ONBRD-01 a ONBRD-06 são reinterpretados nesse contexto. ONBRD-05 (DNS TXT) deferido.

</domain>

<decisions>
## Implementation Decisions

### Fluxo de Convite (Invite-Only)
- **D-01:** Operador convida cliente via painel admin: clica "Convidar cliente", preenche email + nome da empresa. Sistema envia email com link único (token com expiração de 48h). Cliente clica, define senha, ativa conta.
- **D-02:** Operador pré-configura TUDO antes de convidar: domínio, endpoints, monitors. Quando cliente ativa conta, dashboard já tem dados reais populados. Experiência "wow" no primeiro acesso — estratégico para retenção.
- **D-03:** Signup público removido. Página /signup será removida ou convertida para "Solicitar demonstração". Nenhum usuário anônimo consegue criar conta sozinho.

### Landing Page
- **D-04:** Landing page é vitrine institucional pública. Explica o Cyphron, gera credibilidade, CTA é "Solicitar demonstração" (formulário de contato ou link WhatsApp). NÃO tem signup/criar conta.
- **D-05:** Landing page existente (criada por AI Studio) será REESCRITA DO ZERO. Motivo: elementos não planejados ("14 dias grátis", signup público, preços) que conflitam com o modelo de negócio. Estrutura nova alinhada ao planejamento GSD.
- **D-06:** Conteúdo da landing: Hero com proposta de valor, features/pilares de segurança, como funciona (3 passos), FAQ sobre o produto, CTA final. Sem preços, sem trial, sem signup.

### Onboarding do Cliente
- **D-07:** Primeiro acesso = ativação simples (define senha via link) + tour guiado rápido (3-4 telas). Tour mostra highlights: "Seu score de segurança", "Seus alertas", "Resumos da IA", "Configurações". Após o tour, cliente cai no dashboard com dados reais.
- **D-08:** SEM wizard de configuração para o cliente. Tudo já foi configurado pelo operador. Cliente só consome dados, não configura monitors.

### Validação de Domínio
- **D-09:** Quando operador adiciona domínio no painel, sistema valida alcançabilidade (HTTP check + DNS resolve). Já existe infra similar no uptime monitor. Feedback imediato: "domínio acessível" ou "domínio inacessível".
- **D-10:** DNS TXT ownership verification (ONBRD-05) deferido para quando modelo mudar para self-service. Não necessário no invite-only pois operador é confiável.

### Claude's Discretion
- Design visual da landing page (componentes, layout, responsivo) — seguir paleta Orbit Navy #0A1024 + Electric Blue #0066FF
- Template do email de convite (HTML, texto, branding Cyphron)
- Implementação do tour guiado (biblioteca ou custom — ex: react-joyride, custom overlay, ou intro.js)
- Endpoint de convite (POST /api/admin/invitations) — schema, validação, expiração
- Tabela de invitations no banco (token, email, client_id, expires_at, used_at)
- Remoção/redirecionamento da página /signup existente

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — ONBRD-01 (landing), ONBRD-02 (plano — deferido), ONBRD-03 (wizard — adaptado pra tour), ONBRD-04 (validação domínio), ONBRD-05 (DNS TXT — deferido), ONBRD-06 (auto-start monitors — operador faz)

### Project Context
- `.planning/PROJECT.md` — Stack, UX simples PMEs, paleta Orbit Navy + Electric Blue
- `.planning/ROADMAP.md` §Phase 11 — Goal original (reinterpretar como invite-only)

### Prior Phase Context
- `.planning/phases/09-multi-tenant-foundation/09-CONTEXT.md` — Dual auth, signup atômico, Supabase Auth
- `.planning/phases/10-client-dashboard-ai/10-CONTEXT.md` — Dashboard client, sidebar, todas as páginas

### Código existente — base de implementação
- `frontend/src/pages/LandingPage.tsx` — Landing page atual (SERÁ REESCRITA, usar apenas como referência de estrutura)
- `frontend/src/components/landing/*` — Componentes landing atuais (SERÃO REESCRITOS)
- `frontend/src/components/features/clients/OnboardingWizard.tsx` — Wizard do operador (NÃO será usado pelo cliente, mas referência de padrão)
- `frontend/src/pages/client/ClientSignupPage.tsx` — Signup atual (SERÁ REMOVIDO ou convertido)
- `backend/app/api/client_api/auth.py` — Auth endpoints (signup será adaptado pra invite)
- `backend/app/services/supabase_service.py` — create_client_signup (base pra invite activation)
- `backend/app/monitors/domain_monitor.py` — WHOIS/domain check (referência pra validação)

### Memory (decisões do usuário)
- `feedback_client_flow.md` — Cliente NÃO pode criar conta sozinho, operador controla acesso
- `feedback_ai_studio_strict.md` — AI Studio NUNCA inventa funcionalidades, somente visual

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `OnboardingWizard.tsx`: Wizard multi-step com form state, validação async, error handling — padrão para tour guiado
- `supabase_service.py`: create_client_signup com criação atômica DB + Supabase Auth — base para invite activation
- `domain_monitor.py`: WHOIS + DNS checks — base para validação de alcançabilidade
- `backend/app/services/email_service.py`: Envio de email já implementado — usar para email de convite

### Established Patterns
- TanStack Query para data fetching no frontend (staleTime 5min)
- FastAPI + Pydantic schemas para endpoints
- Supabase Auth para autenticação de clientes (ES256 JWT)
- Rate limiting via slowapi em endpoints sensíveis

### Integration Points
- Painel operador: adicionar botão "Convidar cliente" na listagem de clientes
- Backend: novo endpoint POST /api/admin/invitations e GET /api/client/auth/activate
- Frontend: nova rota /activate/:token para ativação de conta
- Landing: rota / (raiz) renderiza landing page pública
- Remoção: /signup redireciona para /login ou landing

</code_context>

<specifics>
## Specific Ideas

- Cliente deve ter experiência "wow" no primeiro acesso — ver dados reais do seu domínio imediatamente
- Tour guiado rápido (3-4 telas) antes do dashboard: score, alertas, resumos AI, configurações
- Landing page como vitrine B2B: sem preços, sem trial, CTA "Solicitar demonstração"
- Email de convite deve ser profissional e branded (logo Cyphron, cores do produto)

</specifics>

<deferred>
## Deferred Ideas

- **Self-service signup** — Para quando tiver product-market fit e quiser escalar sem operador
- **Verificação DNS TXT** (ONBRD-05) — Necessário quando mudar para self-service
- **Seleção de plano no signup** (ONBRD-02) — Pertence à Phase 12 (Billing)
- **Preços na landing page** — Só quando tiver planos definidos (Phase 12)

### Reviewed Todos (not folded)
Nenhum todo pendente relacionado a esta fase.

</deferred>

---

*Phase: 11-signup-onboarding*
*Context gathered: 2026-04-08*
