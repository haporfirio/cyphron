---
phase: 10-client-dashboard-ai
plan: "01"
subsystem: backend
tags: [backend, refactor, schemas, repositories, migration]
dependency_graph:
  requires: []
  provides:
    - indicator_service.py (shared indicator computation)
    - schemas/client_dashboard.py (all client API response contracts)
    - score_repo.get_trend() (30-day score history)
    - ai_summary_repo.get_daily_history/get_monthly_advisors/get_for_alerts_batch()
    - migration 011 (notification_severity_threshold column)
  affects:
    - backend/app/api/dashboard.py (imports refactored)
    - Plans 02-05 (consume these contracts)
tech_stack:
  added: []
  patterns:
    - Shared service module for pure computation functions (indicator_service.py)
    - Pydantic v2 ConfigDict(from_attributes=True) for ORM-compatible schemas
    - SQLAlchemy async select with timedelta filtering for trend queries
key_files:
  created:
    - backend/app/services/indicator_service.py
    - backend/app/schemas/client_dashboard.py
    - backend/alembic/versions/011_add_notification_severity_threshold.py
  modified:
    - backend/app/api/dashboard.py
    - backend/app/repositories/score_repo.py
    - backend/app/repositories/ai_summary_repo.py
    - backend/app/models/client.py
decisions:
  - "Renamed _private functions to compute_public style in indicator_service.py to signal shared/stable API"
  - "get_trend() returns list ordered by calculated_at.asc() (oldest first) for Recharts AreaChart chronological rendering"
  - "get_daily_history() matches both 'daily' and 'daily_client' summary_type to support future client-specific AI summaries"
  - "notification_severity_threshold uses String(20) not Enum to avoid Alembic enum migration complexity on Supabase"
metrics:
  duration: "~8min"
  completed_date: "2026-04-07"
  tasks_completed: 2
  files_changed: 7
---

# Phase 10 Plan 01: Data Layer & Shared Contracts Summary

Extração das funções de indicador para módulo compartilhado, criação de todos os schemas Pydantic para a API do dashboard do cliente, adição de queries de tendência de score e histórico de resumos AI, e migração da coluna de preferência de notificação.

## Tasks Completed

| Task | Description | Commit |
|------|-------------|--------|
| 1 | Extract indicator service + update operator dashboard imports | 88f24ba |
| 2 | Client dashboard schemas + score trend query + notification prefs migration | 4a3085f |

## What Was Built

### indicator_service.py
Módulo puro com 4 funções de computação de indicadores extraídas de `dashboard.py`:
- `compute_uptime_indicator()` — threshold: >=99% ok, >=95% warn, else crit
- `compute_ssl_indicator()` — threshold: >30d ok, 14-30d warn, <14d crit
- `compute_domain_indicator()` — threshold: >60d ok, 14-60d warn, <14d crit
- `compute_blacklist_indicator()` — binary: clean=ok, listed=crit

O dashboard do operador (`dashboard.py`) foi atualizado para importar do módulo compartilhado — sem mudança de comportamento.

### schemas/client_dashboard.py
14 schemas Pydantic v2 cobrindo toda a superfície da API do cliente:
- `ClientOverviewResponse` — overview completo com score, trend, health, alerts, AI
- `ClientAlertsResponse` / `ClientAlertData` — lista paginada de alertas com recommended_action
- `ClientReportsResponse` / `ClientReportData` — lista de PDFs gerados
- `LGPDComplianceResponse` / `LGPDArticleStatus` / `LGPDMonitorMapping` — dashboard LGPD por artigo
- `AISummaryHistoryResponse` — histórico de resumos diários
- `MonthlyAdvisorResponse` — AI Security Advisor mensal
- `ProfileResponse` / `ProfileUpdateRequest` / `NotificationPreferencesRequest/Response` — perfil e configurações

### Repositórios
- `ScoreRepository.get_trend(client_id, days=30)` — scores dos últimos N dias ordenados cronologicamente para Recharts AreaChart
- `AiSummaryRepository.get_daily_history(client_id, limit=30)` — histórico de resumos diários (daily + daily_client)
- `AiSummaryRepository.get_monthly_advisors(client_id, limit=12)` — AI Security Advisor mensal
- `AiSummaryRepository.get_for_alerts_batch(alert_ids)` — batch fetch evitando N+1 queries

### Migration 011
Adiciona coluna `notification_severity_threshold VARCHAR(20) DEFAULT 'all'` à tabela `clients`. Encadeia corretamente após revisão `010`.

## Deviations from Plan

None — plano executado exatamente como especificado.

## Known Stubs

None — este plano cria contratos de dados (schemas e queries), não renderiza UI. Os schemas serão consumidos pelos endpoints do Plan 02.

## Threat Flags

None — nenhuma nova superfície de rede introduzida. O modelo de ameaça T-10-01 (validação do campo `notification_severity_threshold`) está endereçado no schema via `str` tipado; a validação de enum será aplicada no endpoint do Plan 02 conforme planejado.

## Self-Check: PASSED

- [x] backend/app/services/indicator_service.py — criado e importável
- [x] backend/app/schemas/client_dashboard.py — criado com ClientOverviewResponse, LGPDArticleStatus, ProfileResponse
- [x] backend/app/repositories/score_repo.py — get_trend() adicionado
- [x] backend/app/repositories/ai_summary_repo.py — get_daily_history(), get_monthly_advisors(), get_for_alerts_batch() adicionados
- [x] backend/app/models/client.py — notification_severity_threshold presente
- [x] backend/alembic/versions/011_add_notification_severity_threshold.py — criado com revision 011
- [x] Commit 88f24ba — Task 1 (indicator service)
- [x] Commit 4a3085f — Task 2 (schemas + repos + migration)
- [x] python -c "from app.services.indicator_service import compute_uptime_indicator" — OK
- [x] python -c "from app.schemas.client_dashboard import ClientOverviewResponse" — OK
