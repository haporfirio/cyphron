---
phase: 14-product-completeness
name: Product Completeness & Polish
depends_on: [13-stabilization-audit]
created: 2026-04-10
status: planned
origin: Descoberto durante verificacao humana da Fase 13 (plan 13-04) — gaps reais de valor do produto que impactam o pitch Blue Ocean e a percepcao do cliente
---

# Phase 14 — Product Completeness & Polish

## Contexto geral

A Fase 13 entregou a auditoria de seguranca e a estabilizacao (SEC-01/02/03/04 fechados, 22 testes OWASP, 8 testes pentest cross-tenant, 29 smoke tests de QA, landing page estabilizada, rate limiting completo, RLS em subscriptions). Durante a verificacao humana do plan 13-04, Henrique descobriu tres gaps de produto que nao sao regressoes — sao features ausentes ou semi-implementadas desde as Fases 10-12. Esses gaps afetam diretamente a percepcao de valor do produto:

> "Sinceramente, se o produto monitora apenas dominio e SSL, o cliente pode pensar: 'isso eu mesmo consigo acompanhar sem precisar pagar por essa solucao'. Agora, quando entra uma funcionalidade como identificar tecnologias expostas e relacionar possiveis CVEs, ai sim aparece um diferencial mais concreto e um valor mais forte para o produto."

A Fase 14 existe para fechar esses gaps antes do milestone de Deploy (v3.1 ou similar). E uma fase de **polimento de produto**, nao de features novas — a maior parte do codigo backend ja existe e precisa apenas ser exposta ou religada.

## Workstreams propostos

### Workstream 1: CVE no dashboard do cliente v3.0 (CRITICO — diferencial competitivo)

**Estado atual:**
- `backend/app/monitors/cve_scanner.py` — scanner completo com fingerprinting de tecnologias + lookup NVD. **Roda semanalmente** via `scan-cves-weekly` no Celery beat.
- Models `Technology` e `CveFinding` existem em `backend/app/models/`
- `backend/app/services/cve_service.py` — busca CVEs no NVD via API
- `backend/app/services/fingerprint_service.py` — detecta tecnologias expostas (headers HTTP, HTML, paths)
- Alertas HIGH/CRITICAL de CVEs ja aparecem na aba Alertas via pipeline normal
- Secao CVE existe no template de relatorio (`backend/app/templates/report/sections/cves.html`)
- Componentes frontend **antigos** existem em `frontend/src/components/features/dashboard/`: `CveListItem.tsx`, `CveMonitorBlock.tsx`, `SecurityScoreCard.tsx` — eram do dashboard v1/v2 do operador, hoje estao orfaos

**O que falta:**
- **Endpoint** `/api/client/cves` ou `/api/client/vulnerabilidades` em `backend/app/api/client_api/` — listar `CveFinding` filtrados por tenant (usa `client_user.client_id` do JWT), com filtros por severidade e tecnologia
- **Schema** em `backend/app/schemas/client_dashboard.py` — `ClientCveResponse`, `CveFindingData`
- **Pagina frontend** `/dashboard/vulnerabilidades` em `frontend/src/pages/dashboard/` — listagem de CVEs com filtros por severidade (CRITICAL/HIGH/MEDIUM/LOW) + agrupamento por tecnologia
- **Nav item** no `DashboardLayout.tsx` — adicionar entrada "Vulnerabilidades" com icone (sugerido: `ShieldAlert` do lucide-react)
- **5º card no Overview** (opcional) — card "CVE" com contagem de vulnerabilidades criticas/altas abertas, trocar grid-cols-4 para grid-cols-5 OR adicionar uma linha nova
- **Indicator service**: adicionar `compute_cve_indicator(results)` que retorna status ok/warn/crit baseado em contagem de CVEs abertas
- Considerar: aba detalhada deve mostrar `technology_name`, `cve_id`, `severity`, `cvss_score`, `description`, `fixed_version`, `remediation`, links para NVD

**Pitfalls a evitar:**
- Nao reutilizar o `CveMonitorBlock.tsx` antigo direto — ele foi feito para o dashboard antigo do OPERADOR com client_id na URL, nao para o dashboard v3.0 do CLIENTE. Construir componente novo que usa `/api/client/cves` (client_id do JWT).
- Garantir que o endpoint respeita RLS — `cve_findings` ja tem RLS habilitado (migracao 010/012), mas confirmar que a query usa `get_db_tenant` ou o session wrapper correto.
- Nao expor `technology.version` se for sensivel (e, mas valor de seguranca supera risco).

### Workstream 2: Monthly Advisor funcional (hoje e stub)

**Estado atual:**
- Endpoint `GET /api/client/ai-summaries/monthly-advisor` existe em `backend/app/api/client_api/ai_summaries.py`
- Repository `ai_summary_repo.get_monthly_advisors` filtra por `AiSummary.summary_type == "monthly_advisor"` — tecnica correta
- **NENHUM codigo cria registros com esse summary_type.** Celery beat tem apenas `generate-daily-summaries` (06:00 UTC). O service `ai_summary_service.py` tem `generate_daily_summary` e `generate_anomaly_summary`, mas **nao tem `generate_monthly_advisor`**.
- A aba no dashboard cliente sempre mostra lista vazia.

**O que falta:**
- **Nova funcao** `generate_monthly_advisor(events_data: dict) -> str | None` em `backend/app/services/ai_summary_service.py` — prompt Gemini especifico para gerar recomendacoes priorizadas com base em 30 dias de eventos (alerts + cve findings + score trend + score delta). Formato JSON estruturado com:
  - `priorities: list[{rank, title, description, impact, action}]` — 3-5 itens priorizados
  - `summary: str` — resumo executivo do mes
  - `score_trajectory: str` — analise da tendencia do score (melhorando/estavel/piorando)
- **Nova task Celery** `generate_monthly_advisors` em `backend/app/monitors/ai_summary.py` — para cada cliente, coletar 30 dias de eventos e gerar o advisor via Gemini
- **Entrada no beat schedule** em `backend/app/celery_app.py` — rodar dia 1 de cada mes as 07:00 UTC (apos generate-daily-summaries de 06:00)
- **Autodiscover update** — garantir que a task esta registrada (ai_summary ja esta no autodiscover, so precisa adicionar no beat_schedule)
- **Task manual** opcional — botao no dashboard cliente "Gerar advisor agora" (apenas primeira vez ou debug)
- **Migracao dos 15 → 16 beat tasks** — atualizar `test_celery_beat_tasks.py` que afirma `len == 15`

**Pitfalls a evitar:**
- Rate limit do Gemini API — com muitos clientes, gerar todos os advisors de uma vez pode estourar quota. Considerar batching ou delay entre clientes.
- Custo: Gemini 1.5 Flash e barato mas nao gratis. Calcular custo esperado por cliente por mes.
- Prompt em portugues do Brasil, tom profissional mas acessivel, sem jargao tecnico — seguir mesmo padrao de `generate_daily_summary`.
- Nao mostrar advisor vazio no frontend se lista esta vazia — mostrar estado "Aguardando fim do mes para gerar seu primeiro advisor" ou similar.

### Workstream 3: Admin UI polish — pagina de relatorios + botao ativar cliente

**Estado atual (reports):**
- Backend tem `POST /api/reports/` em `backend/app/api/reports.py` — gera relatorio manual com `ai_prefill: bool, send_email: bool`. **Funciona.**
- Celery task `generate-monthly-reports` roda dia 1 de cada mes as 08:00 UTC. **Funciona.**
- Template PDF via Playwright existe.
- Frontend componentes existem: `CreateReportDialog.tsx`, `ReportList.tsx`, `ReportEditor.tsx`, `DeleteReportDialog.tsx` em `frontend/src/components/features/reports/`
- **Nenhuma pagina os importa** — eram usados por `pages/ReportsPage.tsx` que foi deletada na Fase 13-04 como parte da limpeza de codigo v1/v2.

**Estado atual (ativar cliente):**
- Clientes nascem com `setup_status = "pending"` — so viram `"active"` quando o operador roda `POST /api/clients/{id}/activate` que dispara os scans iniciais (domain WHOIS, SSL, blacklist, CVE).
- **Nao ha botao no admin UI v3.0** — durante a verificacao, o Henrique viu ZentraSec "pending" sem entender por que. Nao existe botao "Ativar" em `/admin/clientes`.

**O que falta:**
- **Nova pagina** `/admin/relatorios` em `frontend/src/pages/admin/AdminReports.tsx` que monta os componentes orfaos (`CreateReportDialog` + `ReportList` + `ReportEditor`). Usar `AdminLayout` como wrapper.
- **Adicionar rota** em `frontend/src/App.tsx` dentro do bloco `/admin/*`:
  ```tsx
  <Route path="relatorios" element={<AdminReports />} />
  ```
- **Adicionar nav item** em `frontend/src/layouts/AdminLayout.tsx` navItems:
  ```tsx
  { to: "/admin/relatorios", label: "Relatorios", icon: FileText }
  ```
- **Botao "Ativar cliente"** em `frontend/src/pages/admin/AdminClients.tsx` — para clientes com `setup_status === "pending"`, mostrar botao verde "Ativar" que chama `POST /api/clients/{id}/activate` e depois refaz o fetch. Feedback visual (toast de sucesso + badge muda de amarelo para verde).

### Workstream 4: Stripe config end-to-end (bloqueante para demonstrar billing)

**Estado atual:**
- Backend completo: `BillingService` com `send_checkout_link`, `create_checkout_session`, `ensure_stripe_customer`, `create_portal_session`, `get_billing_info`. Stripe webhook handler. Subscription model + migracao + RLS.
- **`backend/.env` nao tem STRIPE_SECRET_KEY** — `stripe.api_key = ""` no startup.
- Plano "Completo" (seed migracao 016) tem `stripe_price_id = NULL`.
- Toast de erro corrigido na Fase 13: mostra "Plano ativo sem stripe_price_id configurado" em vez de "verifique email cadastrado".

**O que falta (nao e codigo, e configuracao + smoke test):**
- **Criar conta Stripe test** (se nao existir)
- **Criar produto "Completo"** no Stripe Dashboard + price recorrente R$600/mes → copiar `price_xxxxxxx`
- **Configurar backend/.env**:
  ```
  STRIPE_SECRET_KEY=sk_test_...
  STRIPE_WEBHOOK_SECRET=whsec_...
  STRIPE_PIX_ENABLED=false  # por enquanto
  FRONTEND_URL=http://localhost:5173
  OPERATOR_EMAIL=henriqueaporfirio@gmail.com
  ```
- **Rodar SQL** para linkar o plano ao Stripe:
  ```sql
  UPDATE plans SET stripe_price_id = 'price_xxxxxxx' WHERE slug = 'completo';
  ```
  **ALTERNATIVA**: criar migracao `018_seed_stripe_price_id.py` que faz esse UPDATE (preferivel para versioning)
- **Testar fluxo E2E**: admin → enviar link → cliente recebe email → clica → Stripe Checkout → paga com cartao test (4242 4242 4242 4242) → webhook processa → subscription fica active → cliente acessa dashboard
- **Configurar webhook endpoint** para receber eventos do Stripe em desenvolvimento (usar `stripe listen --forward-to localhost:8080/api/stripe/webhook` ou ngrok)

**Pitfalls a evitar:**
- NUNCA commitar o `.env` real com chaves do Stripe. `.env.example` ja existe como referencia.
- Stripe CLI precisa estar instalado para desenvolvimento local. Documentar no README.
- Verificar que `STRIPE_WEBHOOK_SECRET` bate com o secret do stripe listen.

### Workstream 5: Consistencia e auditoria de metricas do dashboard

**Estado atual:**
- Henrique reportou durante a verificacao humana da Fase 13 alguns dados que "parecem incoerentes":
  - Uptime 100% com alertas de lentidao (foi explicado: uptime mede disponibilidade, lentidao e metrica separada; fix aplicado — subtitle agora mostra tempo medio de resposta)
  - "Dominio 66 dias" (foi explicado: e dias ate o registro expirar no Registro.br; fix aplicado — subtitle agora mostra "Registrar - Expira em DD/MM/YYYY")
  - Ainda precisa validacao: sao dados reais do Celery ou cache/seed?
  - **Admin Dashboard - Recent Signups**: ZentraSec aparece como "pending" sendo o unico cliente em uso (explicado acima: falta rodar activate)
- Bug corrigido na Fase 13: client profile update nao persistia (`session.flush()` sem `commit()` em `client_api/settings.py`). Mesmo bug existia em `update_notifications`. Ambos corrigidos.

**O que falta auditar nesta fase:**
- **Auditoria completa de endpoints que fazem UPDATE/DELETE no banco** — garantir que todos chamam `session.commit()`. O bug do profile e um padrao que pode existir em outros lugares. Grep `session.flush` sem `session.commit` no projeto.
- **Validar Recent Signups** — ver o endpoint que gera essa metrica no admin_metrics.py. Confirmar que o filtro de "recent" esta correto (last 30 days?) e que o status exibido e consistente.
- **Validar dados reais do Celery vs seed** — rodar query SQL para ver quando foi o ultimo `monitor_result` por tipo para cada cliente. Se todos forem do seed (datas antigas), o Celery nao esta rodando ou nao esta cobrindo.
- **Verificar que "Demo Corp" nao esta causando confusao** — o seed cria um cliente "Demo Corp" que pode aparecer em metricas. Decidir: manter para dev / remover / flag como "demo".
- **Label UX improvements** — outros cards ou paginas podem ter copy ambiguo similar ao "Dominio 66 dias". Fazer uma passada com olho critico em cada pagina.

## Requirements a considerar (definir em /gsd-discuss-phase)

Esta fase provavelmente introduz novas requirements ou fecha requirements existentes mas nao validados:

- **VULN-xx**: CVE visivel no dashboard do cliente (fecha diferencial competitivo)
- **REMED-03**: Monthly AI Security Advisor — ja existe no REQUIREMENTS.md mas esta incompleto (so tem endpoint, falta geracao)
- **ADMIN-xx**: Operador consegue gerar relatorio manual via UI
- **ADMIN-xx**: Operador consegue ativar cliente via UI (nao so via API)
- **BILL-xx**: Stripe configurado e billing E2E funcional
- **UX-xx**: Dashboards exibem dados consistentes e labels claros

Ler `.planning/REQUIREMENTS.md` e cross-referenciar com o estado atual antes de finalizar.

## Decisoes de escopo pendentes (para /gsd-discuss-phase)

1. **CVE no Overview ou so em pagina dedicada?** — trocar grid-cols-4 para grid-cols-5 no Overview? Ou manter 4 cards e adicionar so a aba?
2. **Monthly Advisor em portugues?** — confirmar formato JSON vs texto livre. Guardar no AiSummary.content como JSON string?
3. **Ativar cliente dispara quais scans?** — tudo ou so domain+ssl inicialmente? Tempo de inicializacao importante.
4. **Stripe PIX enabled ou nao?** — produto hoje tem `STRIPE_PIX_ENABLED: bool = False`. Ligar para brasileiros?
5. **Migracao 018_seed_stripe_price_id.py** ou update manual via SQL? Versionar no Alembic e mais limpo.
6. **Auditoria de `session.flush` sem commit** — incluir nesta fase ou abrir plan dedicado?

## Nao-metas (fora do escopo da Fase 14)

- **Deploy para producao** — e o proximo milestone, nao esta fase
- **Formulario de contato na landing page** — quick win, pode ser pos-deploy
- **Manual do produto** — doc, pos-deploy
- **Refatoracao do sistema de alertas** — nao tem problema conhecido, fora do escopo
- **Novos monitores** (ex: TLS config check, HSTS, etc) — fase futura se for o caso

## Prerequisitos

- Fase 13 completa (feito em 2026-04-10)
- Backend e frontend rodando localmente
- Acesso ao Supabase para rodar SQL/migrations
- Conta Stripe test (criar se nao tiver)
- Gemini API key configurada (ja esta em producao)

## Criterio de sucesso geral

Um operador pode:
1. Logar no painel admin
2. Convidar um novo cliente
3. **Ativar o cliente via botao no UI** (nao so API)
4. **Gerar um relatorio manual** pela pagina `/admin/relatorios`
5. **Enviar link de pagamento do Stripe** com sucesso (checkout funcional, webhook processa)

Um cliente pode:
1. Logar no dashboard
2. **Ver seus CVEs** na aba Vulnerabilidades (com severidade e recomendacoes)
3. Ver seu Monthly Advisor preenchido (apos o dia 1 do proximo mes)
4. Ver metricas consistentes e labels claros no Overview
5. Atualizar seu perfil e ver a mudanca persistir apos reload

## Referencias cruzadas

- Fase 13 Stabilization: `.planning/phases/13-stabilization-audit/`
- Fase 13-04 Summary (onde os gaps foram descobertos): `.planning/phases/13-stabilization-audit/13-04-SUMMARY.md`
- Fase 13 Verification (warnings sobre cf_access post-deploy): `.planning/phases/13-stabilization-audit/13-VERIFICATION.md`
- Memoria pos-fase-13: `~/.claude/projects/C--Users-jails-Downloads-cyphron/memory/project_post_phase13.md`

## Proximos comandos sugeridos

```
/gsd-discuss-phase 14      # Conversa interativa para alinhar escopo e decisoes
/gsd-research-phase 14     # Research tecnico (opcional — maior parte ja esta neste CONTEXT)
/gsd-plan-phase 14         # Criar os plans
/gsd-execute-phase 14      # Executar
```

Apos a Fase 14: **criar novo milestone pequeno para Deploy de producao** — separado para nao misturar features de produto com infraestrutura.
