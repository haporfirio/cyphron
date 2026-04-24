---
phase: 14-product-completeness
name: Product Completeness & Polish
depends_on: [13-stabilization-audit]
created: 2026-04-10
gathered: 2026-04-10
status: Ready for planning
origin: Descoberto durante verificacao humana da Fase 13 (plan 13-04) — gaps reais de valor do produto que impactam o pitch [accelerator program] e a percepcao do cliente
---

# Phase 14: Product Completeness & Polish — Context

**Gathered:** 2026-04-10
**Status:** Ready for planning
**Depends on:** 13-stabilization-audit

<domain>
## Phase Boundary

Fechar gaps de produto descobertos na verificacao humana da Fase 13-04. A maior parte do codigo backend ja existe (CVE scanner semanal, `ai_summary_service`, `BillingService`, componentes de relatorios) — a Fase 14 **expoe, religa e polimenta** essas features sem adicionar capacidade nova ao stack.

**Escopo da fase:**
1. CVE visivel no dashboard do cliente v3.0 (diferencial competitivo — hoje backend tem tudo mas cliente nao ve)
2. Monthly Advisor funcional (hoje endpoint existe mas nenhum codigo cria registros — aba sempre vazia)
3. Admin UI polish — pagina `/admin/relatorios` que monta componentes orfaos + botao "Ativar cliente" em `/admin/clientes`
4. Stripe config end-to-end — configurar chaves, linkar `stripe_price_id` via migracao, testar checkout + webhook
5. Consistencia e auditoria de metricas — auditar `session.flush()` sem `commit()`, remover seed "Demo Corp", validar labels ambiguos

**Fora do escopo (deferred para outros milestones):**
- Deploy para producao (proximo milestone dedicado)
- Formulario de contato, manual do produto, guia de deploy (pos-deploy)
- Refatoracao do sistema de alertas (sem problema conhecido)
- Novos monitores (TLS config, HSTS, etc.) — fase futura se for o caso
- Self-service troca de plano (ja descartado na Phase 12)

**E fase de polimento de produto, nao de features novas.** Nenhum workstream inventa capacidade nova — todos religam, expõem ou corrigem codigo existente.

</domain>

<decisions>
## Implementation Decisions

### CVE no dashboard do cliente v3.0

- **D-01:** CVE aparece **somente** na aba dedicada `/dashboard/vulnerabilidades`. Overview continua com `grid-cols-4` — NAO adicionar 5o card. Nav item "Vulnerabilidades" com icone `ShieldAlert` do lucide-react no `DashboardLayout.tsx`.
- **D-02:** Layout da pagina: agrupamento collapse **por tecnologia detectada** (cada tech vira uma secao colapsavel), CVEs ordenados por severity (`critical` → `high` → `medium` → `low`) dentro de cada grupo. Filtros disponiveis no topo: severidade, tecnologia. Detalhe por item inclui `technology_name`, `cve_id`, `severity`, `cvss_score`, `description`, `fixed_version`, `remediation`, link NVD.
- **D-03:** Threshold do `compute_cve_indicator(results)` (novo indicator no `indicator_service`):
  - `crit` se `>=1` critical OR `>=3` high
  - `warn` se `1-2` high OR `>=1` medium
  - `ok` caso contrario

  Racional: conservador mas nao histerico. Qualquer critical acende vermelho (CVSS critical = SLA curto). 1-2 high amarelo evita "mar amarelo" em stacks legadas.
- **D-04:** Endpoint novo `GET /api/client/cves` em `backend/app/api/client_api/` — lista `CveFinding` filtrados por `client_user.client_id` do JWT. **Nao reutilizar** `CveMonitorBlock.tsx` / `CveListItem.tsx` / `SecurityScoreCard.tsx` orfaos (eram do dashboard v1/v2 do operador). Construir componente novo em `frontend/src/pages/dashboard/Vulnerabilities.tsx` consumindo o endpoint do cliente.
- **D-05:** Schema: `ClientCveResponse` e `CveFindingData` em `backend/app/schemas/client_dashboard.py`. Confirmar que query usa o session wrapper RLS-aware (`cve_findings` ja tem RLS habilitado nas migracoes 010/012 — nao quebrar isso).

### Monthly Advisor funcional

- **D-06:** **Formato JSON estruturado** retornado pelo Gemini. Schema:
  ```json
  {
    "priorities": [
      {"rank": 1, "title": "...", "description": "...", "impact": "high|medium|low", "action": "..."}
    ],
    "summary": "resumo executivo do mes",
    "score_trajectory": "melhorando|estavel|piorando"
  }
  ```
  Validacao via Pydantic schema `MonthlyAdvisorContent` antes de salvar. Armazenado em `AiSummary.content` como string JSON (`summary_type="monthly_advisor"`).

  Racional: UX estruturada (cards com rank/impact/action/badges) supera prose, eficiencia (cache, validacao, consistencia de prompt), mesmo padrao de `generate_daily_summary` ja comprovado.
- **D-07:** Trigger duplo:
  1. **Beat schedule** — nova task Celery `generate_monthly_advisors` em `backend/app/monitors/ai_summary.py`, roda dia 1 de cada mes as 07:00 UTC (apos daily summaries das 06:00). Entrada nova no `beat_schedule` em `backend/app/celery_app.py`.
  2. **Botao manual no admin** — em `/admin/clientes/{id}` (quando essa tela existir, OU em modal no overview de clientes), botao "Gerar advisor agora" que dispara a task para um cliente especifico. **Nao** expor no frontend do cliente (evita abuso e reduz custo Gemini).
- **D-08:** Empty state do advisor (cliente novo, ainda sem registro): card amigavel com copy "Seu primeiro Monthly Advisor sera gerado em [proxima data dia 1 formatada]. Enquanto isso, acompanhe seus alertas diarios e o resumo da IA na aba Visao Geral." Aba continua visivel no nav (nao esconde).
- **D-09:** Nova funcao `generate_monthly_advisor(client_id, events_data)` em `backend/app/services/ai_summary_service.py`:
  - Coleta 30 dias de eventos (alerts + cve findings + score trend + score delta)
  - Prompt em PT-BR, tom profissional mas acessivel, mesmo padrao de `generate_daily_summary`
  - Rate limit consideration: delay entre clientes OU batch com `asyncio.sleep` para nao estourar Gemini quota
  - Custo estimado: Gemini 1.5 Flash barato mas calcular custo esperado por cliente/mes e documentar
- **D-10:** Atualizar `backend/tests/test_celery_beat_tasks.py` que afirma `len(beat_schedule) == 15` → `== 16` com a nova task registrada.

### Ativacao de cliente (botao admin UI)

- **D-11:** Botao "Ativar" dispara **TODOS** os scans iniciais: domain WHOIS + SSL + blacklist + CVE + fingerprint. Execucao via Celery task (async em background, endpoint retorna rapido). Cliente fica `setup_status = "active"` imediatamente. Primeiro scan completa em ~30-60s e popula dashboard (wow moment).
- **D-12:** UX: botao verde inline ("Ativar") na linha do cliente `pending` em `frontend/src/pages/admin/AdminClients.tsx`. Clique → loading spinner no botao → chamada `POST /api/clients/{id}/activate` → toast (sucesso ou aviso) → refetch da lista → badge muda de "Pendente" (amarelo) para "Ativo" (verde). Sem modal de confirmacao (baixo risco, reversivel).
- **D-13:** Tratamento de falha de scan: **ativar o cliente mesmo se algum scan especifico falhar**. Monitor afetado fica com status `error` no dashboard ate o proximo beat normal (que ja tenta de novo). Toast mostra "Ativado com avisos: [scan_name] falhou, sera reagendado". **Nao bloqueia operador** — monitoring e efemero por natureza, falha agora ≠ falha permanente. Erros logados para debug.

### Admin UI — Pagina de relatorios

- **D-14:** Nova pagina `frontend/src/pages/admin/AdminReports.tsx` usando `AdminLayout` como wrapper. Monta os componentes **orfaos** existentes (`CreateReportDialog`, `ReportList`, `ReportEditor`, `DeleteReportDialog` em `frontend/src/components/features/reports/`) — esses componentes ja funcionam, so precisam de uma pagina que os importe (a antiga `ReportsPage.tsx` foi deletada na Fase 13-04 como limpeza v1/v2).
- **D-15:** Adicionar rota em `frontend/src/App.tsx` dentro do bloco `/admin/*`: `<Route path="relatorios" element={<AdminReports />} />`. Adicionar nav item em `AdminLayout.tsx` navItems: `{ to: "/admin/relatorios", label: "Relatorios", icon: FileText }`.

### Stripe config end-to-end

- **D-16:** `STRIPE_PIX_ENABLED=true` em dev/test mode agora (nao esperar go-live). Phase 12 D-09 ja travou "PIX + cartao habilitados". Stripe Brasil aceita PIX em test mode — ligar agora confirma que o fluxo PIX end-to-end funciona **antes** do deploy (evita surpresa em producao). Se CNPJ/MEI ainda nao existe, operador continua testando com cartao 4242.
- **D-17:** Linkar `stripe_price_id` ao plano "Completo" via **migracao Alembic `018_seed_stripe_price_id.py`**. `price_id` lido de env var (nao hardcodar em codigo). Reproduzivel em qualquer ambiente (dev, staging, prod) via `alembic upgrade head`. Alternativa SQL manual rejeitada porque nao versiona e arrisca esquecer em outros ambientes.
- **D-18:** Configuracao `.env` a adicionar (documentar em `.env.example`, **nunca** commitar o `.env` real):
  ```
  STRIPE_SECRET_KEY=sk_test_...
  STRIPE_WEBHOOK_SECRET=whsec_...
  STRIPE_PIX_ENABLED=true
  STRIPE_PRICE_ID_COMPLETO=price_xxxxxxx
  FRONTEND_URL=http://localhost:5173
  OPERATOR_EMAIL=[redacted-email]
  ```
- **D-19:** Smoke test E2E obrigatorio: admin envia link → cliente recebe email → clica → Stripe Checkout → paga com cartao test (4242 4242 4242 4242) → webhook processa → subscription fica `active` → cliente acessa dashboard. Documentar no README como iniciar `stripe listen --forward-to localhost:8080/api/stripe/webhook` para desenvolvimento local.

### Consistencia e auditoria de dados

- **D-20:** Auditoria de `session.flush()` sem `session.commit()` fica **dentro da Fase 14 como workstream 5** (nao plan separado nem quick fix sem teste). Escopo:
  1. Grep em `backend/app/api/` por `session.flush(` isolado (sem `commit` na sequencia)
  2. Corrigir cada ocorrencia encontrada (seguir o padrao do fix de `settings.py` / `update_notifications` da Fase 13)
  3. Adicionar test de regressao que valida persistencia via reload (pattern: chama endpoint, consulta banco fresh, assert que valor persistiu)

  Racional: e gap de confiabilidade direto — o bug do profile update foi sintoma de um padrao que pode existir em outros lugares. Corrigir antes do deploy.
- **D-21:** **Remover "Demo Corp" do seed de vez**. Seed passa a criar apenas ZentraSec (cliente real) OU operador cria clientes de teste manualmente quando necessario. Evita poluicao de metricas admin (Recent Signups, MRR, client count, distribuicao de planos). Remover de `backend/app/db/seed.py` (ou onde esteja o seed de clientes) e de qualquer fixture de teste que ainda use.
- **D-22:** Validar "Recent Signups" no `backend/app/api/admin_metrics.py`:
  - Confirmar filtro correto de "recent" (30 dias)
  - Confirmar que `status` exibido bate com `setup_status` do cliente
  - Confirmar que `pending` vs `active` ficam visualmente distintos (badge amarelo vs verde)
- **D-23:** Validar dados reais do Celery vs cache/seed: rodar query SQL para ver `max(updated_at)` por tipo de `monitor_result` por cliente. Se tudo for antigo (seed), o Celery nao esta cobrindo algo. Documentar findings no plan 14-05.

### Claude's Discretion

Areas onde o planner/executor tem liberdade dentro das decisoes acima:

- **CVE pagina visual** — exact card/collapse design, cores por severity, animacoes de expand, empty state quando cliente nao tem CVEs abertos
- **Monthly Advisor card design** — layout dos cards de prioridade (icones de impact, badges, call-to-action)
- **Ativar cliente toast copy** — mensagem exata de sucesso/aviso, timing do refetch
- **Migracao `018_seed_stripe_price_id`** — estrutura interna (upgrade/downgrade), lookup do plano por slug "completo"
- **Grep pattern exato** para `session.flush` audit (pode usar `ast` parser Python OU ripgrep com context)
- **Labels UX improvements em cards ambiguos** — olhar critico em cada pagina do dashboard cliente para copy que pode confundir (similar ao "Dominio 66 dias" corrigido na 13). Decidir caso a caso.
- **Rate limit / batch strategy** do `generate_monthly_advisors` — delay fixo entre clientes vs batch com semaforo vs fila redis
- **AdminReports.tsx layout** — organizacao dos componentes orfaos na pagina (tabs? stack vertical? sidebar?)
- **Botao "Gerar advisor agora"** no admin — posicao exata (row action em AdminClients vs modal detalhe do cliente) fica a criterio

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project-level
- `.planning/PROJECT.md` — Stack (FastAPI + Celery + React + shadcn/ui), modelo de negocio (R$3000-4500 setup + R$600/mes), LGPD Art. 46 (admin nao ve dados de seguranca), operador solo, Supabase
- `.planning/REQUIREMENTS.md` — ler para cross-referencia antes de finalizar (REQ-IDs existentes: REMED-03 Monthly Advisor, ADMIN-xx, BILL-xx, VULN-xx)
- `.planning/ROADMAP.md` §Phase 14 — goal line, dependencies

### Origem dos gaps
- `.planning/phases/13-stabilization-audit/13-04-SUMMARY.md` — onde os 5 gaps foram descobertos durante verificacao humana
- `.planning/phases/13-stabilization-audit/13-VERIFICATION.md` — warnings sobre cf_access post-deploy
- `.planning/phases/13-stabilization-audit/13-CONTEXT.md` — escopo da estabilizacao anterior, bugs corrigidos (session.flush em settings/notifications)

### Decisoes de fases anteriores que aplicam
- `.planning/phases/09-multi-tenant-foundation/09-CONTEXT.md` — D-04: admin NUNCA acessa dados de seguranca dos clientes. Dual auth: operador cookie + cliente Supabase JWT. RLS em 16 tabelas.
- `.planning/phases/10-client-dashboard-ai/10-CONTEXT.md` — paleta Orbit Navy #0A1024 + Electric Blue #0066FF, estrutura DashboardLayout v3.0
- `.planning/phases/11-signup-onboarding/11-CONTEXT.md` — invite-only, cliente nao cria conta sozinho, operador pre-configura
- `.planning/phases/12-admin-panel-billing/12-CONTEXT.md` — D-08 venda consultiva, D-09 PIX + cartao habilitados, D-10 Stripe test mode em dev, D-11 webhooks lifecycle, D-12 grace period 7 dias, BillingService patterns, admin_invitations.py como padrao `/api/admin/*`

### CVE workstream
- `backend/app/monitors/cve_scanner.py` — scanner completo com fingerprinting + NVD, roda semanalmente via `scan-cves-weekly`
- `backend/app/services/cve_service.py` — busca CVEs no NVD
- `backend/app/services/fingerprint_service.py` — detecta tecnologias (headers HTTP, HTML, paths)
- `backend/app/models/technology.py` — model Technology
- `backend/app/models/cve_finding.py` — model CveFinding
- `backend/app/api/client_api/` — padrao de rotas do dashboard cliente (client_id do JWT)
- `backend/app/schemas/client_dashboard.py` — schemas existentes para adicionar ClientCveResponse
- `backend/app/templates/report/sections/cves.html` — secao CVE no relatorio PDF (referencia de campos expostos)
- `backend/alembic/versions/010_*`, `012_*` — migracoes que ativaram RLS em `cve_findings`
- `frontend/src/layouts/DashboardLayout.tsx` — adicionar nav item "Vulnerabilidades"
- `frontend/src/pages/dashboard/` — onde criar `Vulnerabilities.tsx` nova
- `frontend/src/components/features/dashboard/CveMonitorBlock.tsx` — ORFAO do v1/v2, **NAO reutilizar**, apenas referencia visual

### Monthly Advisor workstream
- `backend/app/services/ai_summary_service.py` — adicionar `generate_monthly_advisor`, referencia de `generate_daily_summary` e `generate_anomaly_summary`
- `backend/app/monitors/ai_summary.py` — adicionar nova task Celery `generate_monthly_advisors`
- `backend/app/celery_app.py` — adicionar entrada `beat_schedule` para dia 1 mensal 07:00 UTC
- `backend/app/api/client_api/ai_summaries.py` — endpoint `monthly-advisor` ja existe (so aguarda dados)
- `backend/app/repositories/ai_summary_repo.py` — `get_monthly_advisors` ja filtra por `summary_type`
- `backend/app/models/ai_summary.py` — campo `summary_type` existente
- `backend/tests/test_celery_beat_tasks.py` — atualizar assertion `len == 15` → `len == 16`

### Admin UI + Ativacao workstream
- `backend/app/api/reports.py` — `POST /api/reports/` manual, ja funciona
- `backend/app/api/clients.py` — `POST /api/clients/{id}/activate` existente (dispara scans iniciais)
- `frontend/src/components/features/reports/CreateReportDialog.tsx` — orfao a remontar
- `frontend/src/components/features/reports/ReportList.tsx` — orfao a remontar
- `frontend/src/components/features/reports/ReportEditor.tsx` — orfao a remontar
- `frontend/src/components/features/reports/DeleteReportDialog.tsx` — orfao a remontar
- `frontend/src/pages/admin/AdminClients.tsx` — adicionar botao "Ativar" inline
- `frontend/src/layouts/AdminLayout.tsx` — adicionar nav item "Relatorios"
- `frontend/src/App.tsx` — adicionar rota `/admin/relatorios`

### Stripe workstream
- `backend/app/services/billing_service.py` — BillingService (create_checkout_session, ensure_stripe_customer, create_portal_session, get_billing_info, send_checkout_link) ja completo
- `backend/app/api/stripe_webhooks.py` — handler de webhooks ja existe
- `backend/app/models/subscription.py` — model Subscription + RLS ja existem
- `backend/app/models/plan.py` — model Plan (tem `stripe_price_id` nullable)
- `backend/alembic/versions/016_*` — seed do plano "Completo" (stripe_price_id = NULL)
- `backend/app/config.py` — Settings class (adicionar STRIPE_PRICE_ID_COMPLETO se fizer sentido)
- `backend/.env.example` — atualizar com todas as vars Stripe
- `backend/alembic/versions/018_seed_stripe_price_id.py` — **nova migracao a criar**

### Consistencia / auditoria workstream
- `backend/app/api/` — alvo do grep `session.flush(` sem `session.commit(`
- `backend/app/api/client_api/settings.py` — exemplo do fix ja aplicado na Fase 13 (`update_profile`, `update_notifications`)
- `backend/app/api/admin_metrics.py` — validar Recent Signups filter
- `backend/app/db/seed.py` (ou equivalente) — remover Demo Corp
- `backend/tests/` — adicionar test de regressao de persistencia

### State & blockers
- `.planning/STATE.md` — consultar para flags de sessao
- `~/.claude/projects/C--Users-jails-Downloads-cyphron/memory/project_post_phase13.md` — contexto pos-fase-13 (pendencias de deploy, pocs, gaps)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **CVE scanner + service + models:** 100% funcional, so precisa de endpoint + UI cliente (D-01 a D-05)
- **`ai_summary_service.py` patterns:** `generate_daily_summary` e `generate_anomaly_summary` sao templates para `generate_monthly_advisor` (D-09)
- **`BillingService`:** completo — send_checkout_link, create_checkout_session, webhook handler, Subscription model + RLS. Nada a codar em Python para Stripe; so configurar env + seed + smoke test (D-16 a D-19)
- **Reports components orfaos:** `CreateReportDialog`, `ReportList`, `ReportEditor`, `DeleteReportDialog` em `frontend/src/components/features/reports/` ja funcionam — so falta uma pagina que os importe (D-14)
- **Padrao `/api/admin/*`:** `admin_invitations.py` e padrao de rota + `get_current_user()` (replicar para quaisquer novos endpoints admin, embora esta fase nao precise de novos)
- **Padrao `/api/client/*`:** rotas em `backend/app/api/client_api/` usam `client_user.client_id` do JWT — replicar para `/api/client/cves`
- **`indicator_service`:** existe e computa status ok/warn/crit para cada monitor — adicionar `compute_cve_indicator(results)` seguindo o mesmo shape (D-03)
- **Fix pattern `session.flush` → `session.commit`:** ja aplicado na Fase 13 em `settings.py` / `update_notifications` — replicar em qualquer outro lugar encontrado (D-20)

### Established Patterns
- **Dual auth:** operador via cookie (`get_current_user`), cliente via Supabase JWT (`get_current_client_user`) — RESPEITAR estritamente
- **RLS via session wrapper:** `cve_findings` ja tem RLS (migracao 010/012) — query do novo endpoint `/api/client/cves` deve usar `get_db_tenant` ou session wrapper correto para preservar isolamento
- **API layered:** router → service → repository
- **Pydantic schemas** para I/O (validar `MonthlyAdvisorContent` antes de salvar)
- **Rate limiting via slowapi** — aplicar em `/api/client/cves` e no botao manual "Gerar advisor agora"
- **v3.0 routing:** `/` Landing, `/login` cliente, `/admin/*` AdminLayout, `/dashboard/*` DashboardLayout — **NAO ressuscitar AppShell/v1**
- **Cliente NAO cria conta sozinho** — operador controla acesso (invite-only)
- **Backend porta 8080** em dev

### Integration Points
- **Novo endpoint CVE:** `backend/app/api/client_api/cves.py` (arquivo novo) → registrar em `main.py`
- **Nova pagina CVE:** `frontend/src/pages/dashboard/Vulnerabilities.tsx` (arquivo novo) → rota no `App.tsx` dentro de `/dashboard/*` → nav item no `DashboardLayout.tsx`
- **Nova funcao advisor:** `backend/app/services/ai_summary_service.py` (arquivo existente) → nova task em `monitors/ai_summary.py` → beat entry em `celery_app.py` → test update em `test_celery_beat_tasks.py`
- **Botao Ativar:** `frontend/src/pages/admin/AdminClients.tsx` (arquivo existente) — adicionar row action inline
- **Nova pagina admin reports:** `frontend/src/pages/admin/AdminReports.tsx` (arquivo novo) → rota no `App.tsx` dentro de `/admin/*` → nav item no `AdminLayout.tsx`
- **Nova migracao Stripe seed:** `backend/alembic/versions/018_seed_stripe_price_id.py` (arquivo novo) → env var nova em `config.py` (opcional) e `.env.example`

</code_context>

<specifics>
## Specific Ideas

- **"Dominio monitora apenas dominio e SSL, o cliente pode pensar: 'isso eu mesmo consigo'. Quando entra identificar tecnologias expostas e relacionar possiveis CVEs, ai aparece um diferencial mais concreto e valor mais forte para o produto."** — citacao direta do Henrique que motiva o workstream CVE. O pitch [accelerator program] depende disso.
- **Wow moment preservado:** cliente ativado ve dashboard popular imediatamente (scans async em background). Falhas transitorias de scan nao bloqueiam ativacao.
- **LGPD como diferencial de venda:** admin NUNCA ve dados de seguranca (Phase 9 D-04). Reforcar esse isolamento ao adicionar o botao "Gerar advisor agora" — o botao dispara a geracao mas admin nao LE o conteudo do advisor.
- **Deploy e o proximo milestone:** Fase 14 e ultima de produto, depois criar milestone "Deploy v3.1" separado (nao misturar features com infra).
- **Auditoria continua:** session.flush audit e parte de "estabilizacao + seguranca em cada fase" (feedback_security_review memory).
- **Custo Gemini:** advisor mensal com ~10-50 clientes e Gemini 1.5 Flash barato, mas calcular e documentar. Rate limit + delay entre clientes evita estourar quota.
- **Agir como senior cyber SaaS:** nunca bloquear operador por falha transitoria de scan; sempre deixar falha visivel mas acionavel; monitoring e efemero.

</specifics>

<deferred>
## Deferred Ideas

Capturado aqui para nao perder, explicitamente fora do escopo da Fase 14:

- **5o card CVE no Overview (grid-cols-5)** — rejeitado em D-01, Overview continua `grid-cols-4`. Se fizer sentido depois com feedback de cliente, revisitar.
- **Botao "Gerar advisor" no frontend do cliente** — rejeitado em D-07 (risco de abuso + custo Gemini). Manter admin-only.
- **Esconder aba Advisor ate ter primeiro registro** — rejeitado em D-08, preferir empty state explicativo.
- **Tela detalhada `/admin/clientes/{id}`** — nao existe hoje, aumentaria escopo. Se necessario para o botao "Gerar advisor agora" ou outras acoes, abrir plan dedicado ou adicionar a backlog.
- **Rollback de ativacao se scan falhar** — rejeitado em D-13, ativacao nunca bloqueada por falha transitoria.
- **Modal de confirmacao ou progresso por scan na ativacao** — rejeitado em D-12, UX simples inline.
- **flag `clients.is_demo` no banco** — rejeitado em D-21, prefere remover Demo Corp de vez ao inves de adicionar coluna schema.
- **Script Python standalone `scripts/seed_stripe_price.py`** — rejeitado em D-17, migracao Alembic e o canal versionado correto.
- **Plan separado "Data Integrity Audit" fora da Fase 14** — rejeitado em D-20, entra como workstream 5 da mesma fase.
- **Novos monitores (TLS config check, HSTS, etc.)** — nova capacidade, fase futura.
- **Formulario de contato na landing, manual do produto, guia de deploy** — pos-deploy, nao Fase 14.
- **Refatoracao do sistema de alertas** — sem problema conhecido, fora do escopo.
- **Self-service troca de plano** — ja rejeitado na Phase 12.

</deferred>

---

## Scope Breakdown — Workstreams

Referencia detalhada para o planner dividir em plans (14-01 a 14-05). Decisoes acima aplicam.

### Workstream 1: CVE no dashboard do cliente v3.0 (CRITICO — diferencial competitivo)

**Estado atual:**
- `backend/app/monitors/cve_scanner.py` — scanner completo com fingerprinting + NVD. Roda semanalmente via `scan-cves-weekly` no Celery beat.
- Models `Technology` e `CveFinding` existem em `backend/app/models/`
- `backend/app/services/cve_service.py` — busca CVEs no NVD
- `backend/app/services/fingerprint_service.py` — detecta tecnologias (headers, HTML, paths)
- Alertas HIGH/CRITICAL de CVEs ja aparecem na aba Alertas via pipeline normal
- Secao CVE existe no template de relatorio (`backend/app/templates/report/sections/cves.html`)
- Componentes frontend **orfaos** em `frontend/src/components/features/dashboard/`: `CveListItem.tsx`, `CveMonitorBlock.tsx`, `SecurityScoreCard.tsx` (v1/v2, **NAO reutilizar** — D-04)

**Entregaveis (aplicando D-01 a D-05):**
- **Endpoint novo** `GET /api/client/cves` em `backend/app/api/client_api/cves.py` — usa `client_user.client_id` do JWT, filtros por severidade e tecnologia, respeita RLS
- **Schema** `ClientCveResponse` e `CveFindingData` em `backend/app/schemas/client_dashboard.py`
- **Pagina frontend** `frontend/src/pages/dashboard/Vulnerabilities.tsx` — collapse por tecnologia, ordenacao por severity, filtros no topo
- **Nav item** em `DashboardLayout.tsx` — "Vulnerabilidades" com icone `ShieldAlert` (lucide-react)
- **Rota** em `App.tsx` dentro de `/dashboard/*`
- **Indicator novo** `compute_cve_indicator(results)` em `indicator_service` (D-03 thresholds)
- **Detalhe por CVE:** `technology_name`, `cve_id`, `severity`, `cvss_score`, `description`, `fixed_version`, `remediation`, link NVD

### Workstream 2: Monthly Advisor funcional

**Estado atual:**
- Endpoint `GET /api/client/ai-summaries/monthly-advisor` existe
- Repository `ai_summary_repo.get_monthly_advisors` filtra por `summary_type == "monthly_advisor"`
- **NENHUM codigo cria registros com esse `summary_type`** — aba sempre vazia
- Celery beat tem apenas `generate-daily-summaries` (06:00 UTC)
- `ai_summary_service.py` tem `generate_daily_summary` e `generate_anomaly_summary`, mas **nao tem** `generate_monthly_advisor`

**Entregaveis (aplicando D-06 a D-10):**
- **Nova funcao** `generate_monthly_advisor(client_id, events_data)` em `ai_summary_service.py` — formato JSON estruturado (D-06), prompt PT-BR
- **Schema Pydantic** `MonthlyAdvisorContent` para validar output antes de salvar
- **Nova task Celery** `generate_monthly_advisors` em `monitors/ai_summary.py`
- **Entrada no beat schedule** em `celery_app.py` — dia 1, 07:00 UTC
- **Botao manual** no admin UI para forcar geracao (D-07) — posicao a definir em Claude's Discretion
- **Empty state card** (D-08) na aba Monthly Advisor do cliente
- **Update** `test_celery_beat_tasks.py` → `len == 16`
- **Rate limit / batch strategy** para nao estourar quota Gemini

### Workstream 3: Admin UI polish — relatorios + botao ativar cliente

**Estado atual (reports):**
- Backend `POST /api/reports/` em `backend/app/api/reports.py` — funciona
- Celery task `generate-monthly-reports` roda dia 1 as 08:00 UTC — funciona
- Template PDF via Playwright existe
- Componentes existem orfaos: `CreateReportDialog`, `ReportList`, `ReportEditor`, `DeleteReportDialog`
- **Nenhuma pagina os importa** — `pages/ReportsPage.tsx` foi deletada na Fase 13-04

**Estado atual (ativar cliente):**
- Clientes nascem `setup_status = "pending"` — so viram `"active"` quando operador roda `POST /api/clients/{id}/activate` (dispara domain WHOIS, SSL, blacklist, CVE)
- **Nao ha botao no admin UI v3.0** — ZentraSec "pending" sem como entender

**Entregaveis (aplicando D-11 a D-15):**
- **Nova pagina** `frontend/src/pages/admin/AdminReports.tsx` com `AdminLayout` — monta os 4 componentes orfaos
- **Rota** em `App.tsx` dentro de `/admin/*`: `<Route path="relatorios" element={<AdminReports />} />`
- **Nav item** em `AdminLayout.tsx`: `{ to: "/admin/relatorios", label: "Relatorios", icon: FileText }`
- **Botao "Ativar cliente"** em `AdminClients.tsx` — verde inline, dispara `POST /api/clients/{id}/activate`, loading + toast + refetch (D-12), tratamento "ativado com avisos" (D-13)

### Workstream 4: Stripe config end-to-end

**Estado atual:**
- Backend completo: `BillingService`, webhook handler, Subscription model + migracao + RLS
- **`backend/.env` nao tem `STRIPE_SECRET_KEY`** — `stripe.api_key = ""` no startup
- Plano "Completo" (seed migracao 016) tem `stripe_price_id = NULL`
- Toast de erro corrigido na Fase 13

**Entregaveis (aplicando D-16 a D-19):**
- **Criar conta Stripe test** (se nao existir)
- **Criar produto "Completo"** no Stripe Dashboard + price recorrente R$600/mes → copiar `price_xxxxxxx`
- **Nova migracao** `backend/alembic/versions/018_seed_stripe_price_id.py` — le `STRIPE_PRICE_ID_COMPLETO` do env e faz `UPDATE plans SET stripe_price_id = ? WHERE slug = 'completo'`
- **Atualizar `.env.example`** com todas as chaves Stripe + `STRIPE_PIX_ENABLED=true`
- **Configurar `backend/.env`** local com chaves Stripe test
- **Smoke test E2E:** admin → enviar link → email → checkout → 4242... → webhook → subscription active → cliente acessa
- **Documentar no README** como rodar `stripe listen --forward-to localhost:8080/api/stripe/webhook`

**Pitfalls:**
- NUNCA commitar `.env` real
- Stripe CLI precisa estar instalado
- `STRIPE_WEBHOOK_SECRET` deve bater com o secret do `stripe listen`

### Workstream 5: Consistencia e auditoria de metricas do dashboard

**Estado atual:**
- Henrique reportou dados "incoerentes" durante verificacao humana da 13 (uptime 100% com alertas de lentidao, "Dominio 66 dias" ambiguo, ZentraSec "pending" no Recent Signups sem entender)
- Parte dos labels ja corrigidos na Fase 13
- Bug `session.flush()` sem `commit()` corrigido em 2 lugares (settings, notifications) mas pode existir em mais

**Entregaveis (aplicando D-20 a D-23):**
- **Grep exaustivo** em `backend/app/api/` por `session.flush(` sem `commit` seguinte
- **Corrigir** cada ocorrencia no padrao do fix da Fase 13
- **Test de regressao** — pattern: chama endpoint → consulta banco fresh → assert que persistiu
- **Validar** `admin_metrics.py` Recent Signups filter (30 dias? status consistente com `setup_status`?)
- **Validar** dados reais do Celery via query `max(updated_at)` por tipo de monitor por cliente
- **Remover** "Demo Corp" do seed (D-21)
- **Labels UX pass** — olhar critico em cada pagina do dashboard cliente, corrigir labels ambiguos (Claude's Discretion)

---

## Requirements a considerar

Cross-referenciar com `.planning/REQUIREMENTS.md` antes de finalizar plans. Fase 14 provavelmente fecha/introduz:

- **VULN-xx:** CVE visivel no dashboard do cliente (diferencial competitivo)
- **REMED-03:** Monthly AI Security Advisor — ja existe mas esta incompleto (so tem endpoint, falta geracao)
- **ADMIN-xx:** Operador consegue gerar relatorio manual via UI
- **ADMIN-xx:** Operador consegue ativar cliente via UI
- **BILL-xx:** Stripe configurado e billing E2E funcional (smoke test passa)
- **UX-xx:** Dashboards exibem dados consistentes e labels claros
- **DATA-xx:** Persistencia garantida em todos endpoints UPDATE/DELETE (session.commit audit)

---

## Criterio de sucesso geral

**Operador pode:**
1. Logar no painel admin
2. Convidar um novo cliente
3. **Ativar o cliente via botao no UI** (nao so API) — com feedback visual e tratamento de falha transitoria
4. **Gerar um relatorio manual** pela pagina `/admin/relatorios`
5. **Enviar link de pagamento do Stripe** — checkout funcional, webhook processa, subscription vira active
6. **Forcar geracao de advisor** para um cliente especifico via botao no admin

**Cliente pode:**
1. Logar no dashboard
2. **Ver seus CVEs** na aba `/dashboard/vulnerabilidades` (agrupados por tech, ordenados por severity, com recomendacoes)
3. Ver seu Monthly Advisor preenchido (apos dia 1 do proximo mes OU apos operador forcar)
4. Ver empty state explicativo do advisor enquanto nao tem dados
5. Ver metricas consistentes e labels claros no Overview
6. Atualizar seu perfil/notificacoes e ver a mudanca persistir apos reload (D-20 audit preveniu regressao)

**Plataforma:**
1. Stripe test mode E2E funciona com PIX habilitado
2. Seed limpo sem "Demo Corp" poluindo metricas
3. Nenhum `session.flush()` sem `commit()` em endpoints de UPDATE/DELETE
4. 16 tasks Celery beat agendadas (antes 15)

---

## Proximos comandos sugeridos

```
/gsd-research-phase 14    # Opcional — maior parte ja mapeada neste CONTEXT
/gsd-plan-phase 14        # Criar os 5 plans (14-01 a 14-05, um por workstream)
/gsd-execute-phase 14     # Executar
```

Apos Fase 14: **criar milestone pequeno de Deploy de producao** separado (nao misturar features de produto com infraestrutura).

---

*Phase: 14-product-completeness*
*Context gathered: 2026-04-10*
