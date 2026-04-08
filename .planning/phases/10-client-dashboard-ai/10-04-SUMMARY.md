---
phase: 10-client-dashboard-ai
plan: "04"
subsystem: frontend
tags: [frontend, pages, alerts, reports, lgpd, client-dashboard]
dependency_graph:
  requires:
    - client-dashboard.ts API module (Plan 03 parallel — created locally for compilation)
    - ClientAlertData/ClientReportsResponse/LGPDComplianceResponse types (Plan 03 parallel — added locally)
    - /api/client/alerts endpoint (Plan 02)
    - /api/client/reports endpoint (Plan 02)
    - /api/client/lgpd endpoint (Plan 02)
  provides:
    - AlertsPage.tsx (client alerts with inline remediation)
    - ReportsPage.tsx (client reports with PDF download)
    - LGPDPage.tsx (LGPD compliance dashboard with 4 article cards)
  affects:
    - Plan 03 (parallel — types/index.ts and client-dashboard.ts may need merge reconciliation)
    - Plan 05 (AI summaries and settings pages complete the dashboard)
tech_stack:
  added: []
  patterns:
    - Inline severity badges with 5-level config map (critical/high/medium/low/info)
    - Collapsible remediation pattern per D-04 (shadcn Collapsible + "O que fazer?" trigger)
    - PDF download via blob URL with immediate revocation (T-10-11 mitigation)
    - LGPD 3-state compliance badges (conforme/parcial/nao_conforme) with icon + color
    - Progress bar color thresholds (green>=100%, amber>=50%, red<50%)
key_files:
  created:
    - frontend/src/pages/dashboard/AlertsPage.tsx
    - frontend/src/pages/dashboard/ReportsPage.tsx
    - frontend/src/pages/dashboard/LGPDPage.tsx
    - frontend/src/api/client-dashboard.ts
  modified:
    - frontend/src/types/index.ts
decisions:
  - "Inline severity badges instead of reusing SeverityBadge component — existing component only supports 3 levels (critical/high/info), plan requires 5 levels (critical/high/medium/low/info)"
  - "Created client-dashboard.ts API module locally since Plan 03 (parallel wave) creates same file — orchestrator merge will reconcile"
  - "Added client dashboard types (ClientAlertData, ClientReportsResponse, LGPDComplianceResponse etc.) to types/index.ts locally for same reason"
  - "Progress bar color customization via data-slot CSS selector targeting radix Progress indicator"
metrics:
  duration: "~6min"
  completed_date: "2026-04-08"
  tasks_completed: 2
  files_changed: 5
---

# Phase 10 Plan 04: Alerts, Reports & LGPD Pages Summary

Tres paginas adicionais do dashboard do cliente com alertas com remediacao inline, relatorios com download PDF, e conformidade LGPD com cards por artigo e status em tempo real.

## Tasks Completed

| Task | Description | Commit |
|------|-------------|--------|
| 1 | AlertsPage with severity filter and inline remediation | 2f32258 |
| 2 | ReportsPage with PDF download + LGPDPage with compliance cards | 89ded31 |

## What Was Built

### AlertsPage.tsx
Pagina de alertas do cliente com:
- **Filtro de severidade** via Select dropdown com 6 opcoes (Todos/Critico/Alto/Medio/Baixo/Info)
- **Severity badges** inline com 5 niveis usando mapa de configuracao (cores distintas por nivel)
- **Remediacao inline (D-04):** botao "O que fazer?" usando shadcn Collapsible, expande secao com fundo `bg-[#0066FF]/5` mostrando `recommended_action` do alerta ou fallback pt-BR
- **Timestamps relativos** em pt-BR via date-fns formatDistanceToNow
- **Loading state:** 5 skeletons de linha de alerta
- **Empty state:** "Nenhum alerta ativo" com mensagem positiva sobre infraestrutura
- TanStack Query com queryKey ["client-alerts", severityFilter] e 5-min staleTime

### ReportsPage.tsx (ClientReportsPage)
Pagina de relatorios do cliente com:
- **Cards de relatorio** com icone FileText, titulo, data de geracao formatada em pt-BR
- **Badge "Automatico"** para relatorios auto-gerados (is_auto_generated)
- **Download PDF** via botao "Baixar PDF" com spinner de loading por relatorio
- **Blob URL revogado** apos download (URL.revokeObjectURL) per T-10-11
- **Toast de erro** em pt-BR via sonner quando download falha
- **Loading state:** 3 skeletons de card
- **Empty state:** "Nenhum relatorio disponivel" com explicacao sobre geracao automatica mensal
- TanStack Query com queryKey ["client-reports"] e 5-min staleTime

### LGPDPage.tsx
Dashboard de conformidade LGPD com:
- **Grid 2x2** de cards de artigos LGPD (Art. 46/48/37/50)
- **Badge de compliance 3-state:** Conforme (verde + Check), Parcial (amber + AlertTriangle), Nao Conforme (vermelho + XCircle)
- **Status dots por monitor** com cores (ok=verde, warn=amber, crit=vermelho, pending=cinza+pulse) e tooltips
- **Progress bar** mostrando compliance_percentage com cor condicional (verde>=100%, amber>=50%, vermelho<50%)
- **Tooltip** em cada monitor mostrando descricao do status
- **Loading state:** 4 skeletons de card
- **Empty state:** "Monitoramento em preparacao" explicando que status aparece quando monitors estao ativos
- TanStack Query com queryKey ["client-lgpd"] e 5-min staleTime

### Infra criada (para compilacao paralela)
- **client-dashboard.ts:** API module com getClientAlerts, getClientReports, downloadReportPdf, getClientLGPD
- **types/index.ts:** ClientAlertData, ClientAlertsResponse, ClientReportData, ClientReportsResponse, LGPDMonitorMapping, LGPDArticleStatus, LGPDComplianceResponse

## Deviations from Plan

None — plano executado exatamente como especificado. A criacao local do client-dashboard.ts e tipos foi necessaria para compilacao TypeScript no worktree paralelo, nao constitui desvio funcional.

## Known Stubs

None — todas as paginas consomem dados reais via API endpoints (Plan 02) atraves de TanStack Query. Nenhum dado hardcoded ou placeholder que flui para UI.

## Threat Flags

None — mitigacoes T-10-11 (blob URL revocation) e T-10-12 (read-only severity filter) implementadas conforme threat model do plano.

## Self-Check: PASSED

- [x] frontend/src/pages/dashboard/AlertsPage.tsx — criado com export function AlertsPage
- [x] frontend/src/pages/dashboard/ReportsPage.tsx — criado com export function ClientReportsPage
- [x] frontend/src/pages/dashboard/LGPDPage.tsx — criado com export function LGPDPage
- [x] frontend/src/api/client-dashboard.ts — criado com getClientAlerts, downloadReportPdf, getClientLGPD
- [x] Commit 2f32258 — Task 1 (AlertsPage)
- [x] Commit 89ded31 — Task 2 (ReportsPage + LGPDPage)
- [x] TypeScript compila sem erros (tsc --noEmit exit 0)
