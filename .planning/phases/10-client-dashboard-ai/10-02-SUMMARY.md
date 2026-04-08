---
phase: 10-client-dashboard-ai
plan: "02"
subsystem: backend
tags: [backend, api, client-dashboard, security, lgpd, fastapi]
dependency_graph:
  requires:
    - indicator_service.py (Plan 01)
    - schemas/client_dashboard.py (Plan 01)
    - score_repo.get_trend() (Plan 01)
    - ai_summary_repo.get_for_alerts_batch() (Plan 01)
  provides:
    - /api/client/dashboard/overview
    - /api/client/alerts
    - /api/client/reports + /{id}/pdf
    - /api/client/lgpd
    - /api/client/ai-summaries/daily + /monthly-advisor
    - /api/client/settings/profile + /notifications
  affects:
    - backend/app/api/client_api/__init__.py (6 new routers registered)
    - Plans 03-05 (frontend consumes these endpoints)
tech_stack:
  added: []
  patterns:
    - Client-scoped endpoint: all client_id from get_current_client_user JWT dependency, never from URL/body (SEC-01)
    - Batch query enrichment: ai_repo.get_for_alerts_batch() avoids N+1 on alerts page (Pitfall 2)
    - Three-state LGPD compliance: conforme/parcial/nao_conforme based on indicator status (Pitfall 7)
    - IDOR prevention via 404 masking: download_report_pdf returns 404 (not 403) for wrong-tenant reports (T-10-04)
    - PDF proxy via ReportDataService + PdfService.html_to_pdf_async() — same pattern as operator endpoint
key_files:
  created:
    - backend/app/api/client_api/dashboard.py
    - backend/app/api/client_api/alerts.py
    - backend/app/api/client_api/reports.py
    - backend/app/api/client_api/lgpd.py
    - backend/app/api/client_api/ai_summaries.py
    - backend/app/api/client_api/settings.py
    - backend/tests/test_client_dashboard.py
  modified:
    - backend/app/api/client_api/__init__.py
decisions:
  - "PDF download uses ReportDataService.collect_report_data() + PdfService.html_to_pdf_async() — plan specified generate_report_pdf() which does not exist; adapted to actual PdfService API (Rule 1 auto-fix)"
  - "alerts.py uses get_for_alerts_batch() from Plan 01 to enrich recommended_action with AI content, falling back to alert.recommended_action"
  - "lgpd.py derives ai_summary status as always 'ok' (informational-only), reports status as 'ok' if any published reports exist else 'pending'"
  - "LGPD_ARTICLE_MAPPING is module-level constant (not per-request) — avoids reconstruction overhead on every request"
metrics:
  duration: "~4min"
  completed_date: "2026-04-07"
  tasks_completed: 3
  files_changed: 8
---

# Phase 10 Plan 02: Client API Endpoints Summary

Criação de todos os 6 novos endpoints da API do cliente (dashboard/overview, alerts, reports+PDF, LGPD, AI summaries, settings) com segurança tenant-scoped via JWT, prevenção de IDOR, e registro completo no router do FastAPI.

## Tasks Completed

| Task | Description | Commit |
|------|-------------|--------|
| 1 | dashboard.py, alerts.py, reports.py — tenant-scoped endpoints | a5b4695 |
| 2 | lgpd.py, ai_summaries.py, settings.py + __init__.py router registration | 0af8127 |
| 3 | test_client_dashboard.py — 12 test stubs para todos os requirements | 40dca85 |

## What Was Built

### Client API Endpoints (13 rotas total)

**dashboard.py — `/api/client/dashboard/overview` (GET)**
Retorna em uma única response: score de segurança + tendência 30 dias, 4 indicadores de saúde (uptime/SSL/domain/blacklist), 5 alertas recentes, resumo AI mais recente, e greeting contextual baseado no score/alertas críticos. Importa as funções do `indicator_service.py` (Plan 01) sem duplicação.

**alerts.py — `/api/client/alerts` (GET)**
Lista alertas com filtro de severidade, paginação (limit/offset), e enrichment de `recommended_action` com conteúdo AI via `get_for_alerts_batch()` (evita N+1). Fallback para `alert.recommended_action` se nenhum resumo AI existir.

**reports.py — `/api/client/reports` (GET) + `/api/client/reports/{id}/pdf` (GET)**
Lista apenas relatórios `published` do tenant. Download de PDF via `ReportDataService + PdfService.html_to_pdf_async()` — mesmo padrão do endpoint do operador. IDOR prevention: retorna 404 (não 403) para relatórios de outros tenants (T-10-04).

**lgpd.py — `/api/client/lgpd` (GET)**
`LGPD_ARTICLE_MAPPING` estático com 4 artigos (Art. 46/48/37/50), cada um mapeando tipos de monitor. Status de conformidade em tempo real derivado dos indicadores de saúde. Lógica three-state: `conforme` (todos ok), `parcial` (mix ok/warn/pending), `nao_conforme` (qualquer crit). Monitor `pending` = `parcial` (não `conforme`), per Pitfall 7.

**ai_summaries.py — `/api/client/ai-summaries/daily` + `/monthly-advisor` (GET)**
Histórico de resumos diários (REMED-01) e AI Security Advisor mensal (REMED-03) via repositórios criados no Plan 01.

**settings.py — `/api/client/settings/profile` + `/notifications` (GET/PUT)**
Perfil (name/email sync com Supabase) e preferências de notificação. `VALID_SEVERITY_THRESHOLDS = {"all", "critical", "high", "medium"}` valida threshold antes de gravar no DB (T-10-06). Senha alterada client-side via `supabase.auth.updateUser({password})` — sem endpoint backend necessário (AUTH-07).

### Test Stubs
12 funções `async def` cobrindo: DASH-01..06, REMED-02, LGPD-01/02, AUTH-06/08, SEC-01 (IDOR).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] PdfService.generate_report_pdf() não existe**
- **Found during:** Task 1 (reports.py)
- **Issue:** Plano especificava `pdf_service.generate_report_pdf(report, session)` mas o método não existe em `PdfService`. O método real é `html_to_pdf_async(render_html(report, report_data))` e requer `ReportDataService` para coletar os dados.
- **Fix:** Adaptado para usar `ReportDataService.collect_report_data()` + `PdfService.html_to_pdf_async(pdf_svc.render_html(report, report_data))` — padrão idêntico ao endpoint do operador em `backend/app/api/reports.py`.
- **Files modified:** backend/app/api/client_api/reports.py
- **Commit:** a5b4695

## Known Stubs

Nenhum — este plano cria endpoints de API, não renderiza UI. Os dados retornados são lidos diretamente do banco via repositórios. O frontend (Plans 03-05) consumirá esses endpoints.

## Threat Flags

Nenhuma nova superfície introduzida além do escopo do threat model do plano. Todas as mitigações T-10-03 a T-10-06 implementadas:
- T-10-03 (Tampering/dashboard): client_id sempre de `client_user.client_id` — implementado em todos os 6 endpoints
- T-10-04 (IDOR/reports): download_report_pdf retorna 404 para reports de outros tenants — implementado
- T-10-05 (EoP/settings): update_profile modifica apenas o `client_user` autenticado — implementado
- T-10-06 (Tampering/settings): notification_severity_threshold validado contra `VALID_SEVERITY_THRESHOLDS` — implementado

## Self-Check: PASSED

- [x] backend/app/api/client_api/dashboard.py — criado com `async def client_overview` e `Depends(get_current_client_user)`
- [x] backend/app/api/client_api/alerts.py — criado com `async def client_alerts` e `client_user.client_id`
- [x] backend/app/api/client_api/reports.py — criado com `async def download_report_pdf` e IDOR check
- [x] backend/app/api/client_api/lgpd.py — criado com `LGPD_ARTICLE_MAPPING` (4 artigos) e `_compute_article_compliance`
- [x] backend/app/api/client_api/ai_summaries.py — criado com `daily_summaries` e `monthly_advisors`
- [x] backend/app/api/client_api/settings.py — criado com `update_profile`, `update_notifications`, `VALID_SEVERITY_THRESHOLDS`
- [x] backend/app/api/client_api/__init__.py — 6 novos routers registrados (13 rotas total)
- [x] backend/tests/test_client_dashboard.py — 12 funções de teste
- [x] Commit a5b4695 — Task 1 (dashboard, alerts, reports)
- [x] Commit 0af8127 — Task 2 (lgpd, ai_summaries, settings, __init__)
- [x] Commit 40dca85 — Task 3 (test stubs)
- [x] python -c "from app.api.client_api import router; ..." — 13 rotas OK
- [x] python -c "from app.main import app; ..." — /api/client/* registrado no main.py
- [x] Todos os acceptance criteria verificados programaticamente
