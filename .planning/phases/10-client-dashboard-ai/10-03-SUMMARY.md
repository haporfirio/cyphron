---
phase: 10-client-dashboard-ai
plan: "03"
subsystem: frontend
tags: [frontend, api-client, tanstack-query, recharts, dashboard, sidebar]
dependency_graph:
  requires:
    - /api/client/dashboard/overview (Plan 02)
    - /api/client/alerts (Plan 02)
    - /api/client/reports (Plan 02)
    - /api/client/lgpd (Plan 02)
    - /api/client/ai-summaries/* (Plan 02)
    - /api/client/settings/* (Plan 02)
    - clientApiClient (Phase 9)
  provides:
    - frontend/src/api/client-dashboard.ts (11 typed API functions)
    - DashboardLayout with 6 sidebar nav items (D-01)
    - Overview.tsx with dynamic data via TanStack Query
  affects:
    - Plans 04-05 (consume API module, add new dashboard pages)
tech_stack:
  added: []
  patterns:
    - TanStack Query for data fetching with staleTime 5min and refetchOnWindowFocus
    - Recharts AreaChart with gradient fill for score trend visualization
    - date-fns ptBR locale for relative time formatting
    - Skeleton components for loading states per UI-SPEC loading contract
    - Score gauge SVG arc with dynamic stroke color based on score thresholds
key_files:
  created:
    - frontend/src/api/client-dashboard.ts
  modified:
    - frontend/src/types/index.ts
    - frontend/src/layouts/DashboardLayout.tsx
    - frontend/src/pages/dashboard/Overview.tsx
decisions:
  - "Reused existing MonitorHealthIndicator type alias instead of redefining HealthIndicator to avoid duplicate type"
  - "API_BASE for PDF download uses empty string default (same as clientApiClient) instead of hardcoded localhost:8080"
  - "Score trend chart hidden when fewer than 2 data points with 'Dados insuficientes' message"
  - "Sidebar footer uses useQuery(client-me) instead of Supabase session metadata for accurate company_name/email"
metrics:
  duration: "~6min"
  completed_date: "2026-04-08"
  tasks_completed: 2
  files_changed: 4
---

# Phase 10 Plan 03: Frontend API Client & Dynamic Overview Summary

Modulo API client do frontend com 11 funcoes tipadas para todos os endpoints do dashboard do cliente, sidebar atualizada de 4 para 6 items de navegacao (D-01), e Overview.tsx convertido de dados estaticos para dinamicos com TanStack Query, Recharts AreaChart, e estados de loading/empty/error.

## Tasks Completed

| Task | Description | Commit |
|------|-------------|--------|
| 1 | Create client-dashboard API module and TypeScript types | ced620d |
| 2 | Update DashboardLayout sidebar (D-01) + convert Overview.tsx to dynamic data | a8ea8c3 |

## What Was Built

### client-dashboard.ts (API Module)
11 funcoes tipadas exportadas cobrindo toda a superficie da API do cliente:
- `getClientOverview()` -- overview com score, trend, health, alerts, AI summary
- `getClientAlerts(params?)` -- lista paginada com filtro de severidade
- `getClientReports()` -- lista de relatorios publicados
- `downloadReportPdf(reportId)` -- download direto de PDF via fetch com Bearer token
- `getClientLGPD()` -- status de conformidade LGPD por artigo
- `getClientAISummaries(limit?)` -- historico de resumos diarios
- `getClientMonthlyAdvisors(limit?)` -- AI Security Advisor mensal
- `getClientProfile()` / `updateClientProfile(data)` -- perfil do usuario
- `getClientNotifications()` / `updateClientNotifications(data)` -- preferencias de notificacao

Todas as funcoes usam `clientApiClient` que adiciona Bearer JWT do Supabase automaticamente. `downloadReportPdf` usa fetch direto para lidar com blob response.

### TypeScript Types (types/index.ts)
14 novas interfaces adicionadas sem quebrar tipos existentes:
- `ScoreData`, `ScoreTrendPoint` -- score de seguranca e tendencia
- `AISummaryData`, `ClientAlertData` -- resumos AI e alertas do cliente
- `ClientOverviewResponse` -- response completa do overview
- `ClientAlertsResponse`, `ClientReportsResponse`, `ClientReportData`
- `LGPDComplianceResponse`, `LGPDArticleStatus`, `LGPDMonitorMapping`
- `AISummaryHistoryResponse`, `MonthlyAdvisorResponse`, `MonthlyAdvisorData`
- `ProfileResponse`, `NotificationPreferencesResponse`

### DashboardLayout (Sidebar D-01)
Sidebar atualizada de 4 para 6 items de navegacao:
1. Visao Geral (LayoutDashboard)
2. Alertas (Bell)
3. Resumos AI (BrainCircuit) -- NOVO
4. LGPD (ShieldCheck) -- NOVO
5. Relatorios (FileText)
6. Configuracoes (Settings)

Footer dinamico: `useQuery(["client-me"])` busca dados do perfil via `/api/client/auth/me` com staleTime de 10 minutos. Exibe company_name, email, e inicial do avatar dinamicamente.

### Overview.tsx (Pagina Dinamica)
Reescrita completa removendo todos os dados hardcoded. Componentes:
- **ScoreGauge**: SVG arc com cor dinamica (verde >= 80, amber 50-79, vermelho < 50), quality_label da API
- **ScoreTrendChart**: Recharts AreaChart com gradiente azul (#0066FF), Tooltip estilizado, eixos ocultos
- **AISummaryCard**: conteudo da API com tempo relativo via date-fns ptBR
- **MonitorCard**: 4 cards (uptime/SSL/domain/DNSBL) mapeados de health_status com badges de status (OK/Atencao/Critico/Pendente)
- **AlertsTable**: ultimos 5 alertas com badges de severidade em 5 niveis (critical/high/medium/low/info)
- **OverviewSkeleton**: skeletons para gauge, AI summary, 4 monitor cards, 3 rows de alertas
- **ErrorState**: mensagem de erro com botao "Tentar novamente"
- **Empty states**: score nao calculado, AI summary pendente, nenhum alerta ativo

TanStack Query: `staleTime: 5min`, `refetchOnWindowFocus: true`.

## Deviations from Plan

None -- plano executado exatamente como especificado.

## Known Stubs

None -- todas as funcoes API estao wired para endpoints reais do Plan 02. Overview.tsx consome dados da API sem mocks.

## Threat Flags

None -- nenhuma nova superficie de rede introduzida. Todas as chamadas API passam por `clientApiClient` que requer sessao Supabase ativa (T-10-09 mitigado). Sidebar mostra dados do usuario autenticado via token validado (T-10-10 aceito conforme threat model).

## Self-Check: PASSED

- [x] frontend/src/api/client-dashboard.ts -- criado com 11 funcoes exportadas
- [x] frontend/src/types/index.ts -- 14 interfaces Phase 10 adicionadas
- [x] frontend/src/layouts/DashboardLayout.tsx -- 6 navItems, BrainCircuit, ShieldCheck, useQuery client-me
- [x] frontend/src/pages/dashboard/Overview.tsx -- useQuery, getClientOverview, AreaChart, Skeleton, sem SCORE hardcoded
- [x] Commit ced620d -- Task 1 (API module + types)
- [x] Commit a8ea8c3 -- Task 2 (sidebar + dynamic Overview)
- [x] TypeScript compilation: zero errors
