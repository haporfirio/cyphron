---
phase: 12-admin-panel-billing
plan: 04
subsystem: admin-frontend
tags: [admin-panel, layout, metrics, clients, sidebar, recharts, shadcn-table]
dependency_graph:
  requires:
    - "12-02: Admin backend endpoints (metrics, clients, plans, system health)"
  provides:
    - admin-layout-sidebar
    - admin-metrics-page
    - admin-clients-page
    - admin-api-module
    - metric-card-component
    - subscription-badge-component
    - send-checkout-button-component
  affects: [admin-plans-page, admin-system-page, admin-navigation]
tech_stack:
  added: [shadcn-table]
  patterns: [admin-sidebar-layout, cookie-auth-api-module, recharts-pie-chart, subscription-status-badges]
key_files:
  created:
    - frontend/src/layouts/AdminLayout.tsx
    - frontend/src/api/admin.ts
    - frontend/src/components/admin/MetricCard.tsx
    - frontend/src/components/admin/SubscriptionBadge.tsx
    - frontend/src/components/admin/SendCheckoutButton.tsx
    - frontend/src/pages/admin/AdminMetrics.tsx
    - frontend/src/pages/admin/AdminClients.tsx
    - frontend/src/components/ui/table.tsx
  modified:
    - frontend/src/types/index.ts
    - frontend/src/App.tsx
decisions:
  - "AdminLayout uses ProtectedRoute wrapper (not AppShell) to avoid double navigation rendering -- sidebar replaces top navbar for admin pages"
  - "MRR trend chart shows placeholder text when no historical data exists -- chart will render when 2+ months of data are available"
  - "ProtectedRoute redirects to /login for unauthenticated admin users -- acceptable since operator login is at /admin/login and redirect is a known pattern"
metrics:
  duration: 7min
  completed: "2026-04-09T19:31:00Z"
  tasks: 2
  files: 10
---

# Phase 12 Plan 04: Admin Frontend (Metrics + Clients) Summary

**AdminLayout with 4-item sidebar navigation, AdminMetrics page with 4 KPI cards + Recharts PieChart + signups table, AdminClients page with overview table + SendCheckoutButton, admin API module using cookie auth (apiClient), and route registration in App.tsx**

## Performance

- **Duration:** 7 min
- **Started:** 2026-04-09T19:23:47Z
- **Completed:** 2026-04-09T19:31:00Z
- **Tasks:** 2
- **Files modified:** 10

## Accomplishments

### Task 1: AdminLayout, admin API module, types, and components (3da4b4b)

- **AdminLayout** (`frontend/src/layouts/AdminLayout.tsx`): Sidebar layout with 4 nav items (Metricas, Clientes, Planos, Sistema) using lucide icons (BarChart3, Users, CreditCard, Activity). Follows DashboardLayout pattern with w-60 fixed sidebar, bg-[#030712], "Admin" badge in header area. NavLink with isActive pattern (accent green active state). Footer with operator name from useAuthStore + logout button.

- **Admin API module** (`frontend/src/api/admin.ts`): 8 API functions using `apiClient` (cookie auth, NOT clientApiClient): getAdminMetrics, getAdminClients, sendCheckoutLink, getAdminPlans, createPlan, updatePlan, deactivatePlan, getSystemHealth.

- **TypeScript types** (`frontend/src/types/index.ts`): Added AdminMetricsResponse, AdminClientRow, PlanData, SystemHealthResponse, BillingInfo interfaces for type-safe admin API calls.

- **MetricCard** (`frontend/src/components/admin/MetricCard.tsx`): Display card with 32px bold heading font, icon, uppercase label with tracking-wider, optional trend indicator (up/down).

- **SubscriptionBadge** (`frontend/src/components/admin/SubscriptionBadge.tsx`): Badge component with 6 status mappings: active (Ativo, green), trialing (Trial, blue), past_due (Inadimplente, amber), canceled (Cancelado, red), pending (Pendente, slate), null (Sem plano, slate).

- **SendCheckoutButton** (`frontend/src/components/admin/SendCheckoutButton.tsx`): Button with confirmation Dialog. Calls sendCheckoutLink via useMutation. Success/error toasts per Copywriting Contract.

- **shadcn table** installed via `npx shadcn@latest add table`.

### Task 2: AdminMetrics page, AdminClients page, route registration (abee858)

- **AdminMetrics** (`frontend/src/pages/admin/AdminMetrics.tsx`): Page with 4 MetricCard KPIs (Total Clientes, MRR Estimado, Novos 30d, Planos Ativos), 2-column chart area (MRR trend placeholder + PieChart for plan distribution using Recharts), recent signups table with date formatting. Loading/error/empty states per UI-SPEC. useQuery with 5min staleTime + Refresh button.

- **AdminClients** (`frontend/src/pages/admin/AdminClients.tsx`): Full-width table with columns Empresa, Plano, Status, Desde, Acoes. Uses SubscriptionBadge for status column, SendCheckoutButton in Acoes column. NEVER shows security_score, alert_count, or any monitoring data (T-12-14 mitigated). Loading skeleton, error state, empty state per UI-SPEC.

- **Route registration** (`frontend/src/App.tsx`): Added `/admin` route block with ProtectedRoute + AdminLayout wrapping `/admin/metricas` and `/admin/clientes` child routes.

## Task Commits

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | AdminLayout, admin API module, types, and components | 3da4b4b | AdminLayout.tsx, admin.ts, index.ts, MetricCard.tsx, SubscriptionBadge.tsx, SendCheckoutButton.tsx, table.tsx |
| 2 | AdminMetrics page, AdminClients page, route registration | abee858 | AdminMetrics.tsx, AdminClients.tsx, App.tsx |

## Decisions Made

1. **ProtectedRoute instead of AppShell**: AdminLayout has its own sidebar navigation, so wrapping in AppShell would render BOTH the operator top-navbar AND the admin sidebar. Used ProtectedRoute directly to get auth gating without double navigation.
2. **MRR trend placeholder**: Chart area shows "Dados de tendencia disponiveis apos 2+ meses" text since historical MRR data requires time to accumulate. This is the correct empty state, not a stub.
3. **PieChart for plan distribution**: Uses Recharts PieChart with chart-1 through chart-5 CSS variable colors, matching existing Recharts usage patterns in the codebase.

## Deviations from Plan

None -- plan executed exactly as written.

## Known Stubs

None -- all components are fully wired to the admin API module. The MRR trend chart placeholder is an intentional empty state for data that doesn't exist yet (not a development stub).

## Threat Flags

None -- all security surfaces match the plan's threat model:
- T-12-14: AdminClients.tsx renders only name, email, plan, status, date. Zero security data columns.
- T-12-15: Admin routes wrapped in ProtectedRoute (operator cookie auth check).

## Verification Results

```
npx tsc --noEmit: PASS (0 errors)
AdminLayout: w-60, bg-[#030712], BarChart3, Users, CreditCard, Activity, Outlet, Admin badge -- OK
admin.ts: apiClient (not clientApiClient), getAdminMetrics, getAdminClients, sendCheckoutLink, getAdminPlans, getSystemHealth -- OK
types/index.ts: AdminMetricsResponse, AdminClientRow, PlanData, SystemHealthResponse, BillingInfo -- OK
MetricCard: text-[32px], font-heading, font-bold, tracking-wider -- OK
SubscriptionBadge: Ativo, Inadimplente, Cancelado, Pendente, #10B981, #F59E0B, #EF4444 -- OK
SendCheckoutButton: sendCheckoutLink, Dialog, "Link de pagamento enviado" -- OK
AdminMetrics: TOTAL CLIENTES, MRR ESTIMADO, NOVOS (30D), PLANOS ATIVOS, PieChart -- OK
AdminClients: Table, Empresa, Plano, Status, Desde, Acoes, no security_score -- OK
App.tsx: AdminLayout, AdminMetrics, AdminClients, metricas, clientes routes -- OK
```

## Self-Check: PASSED

All 9 created files exist on disk. Both commits (3da4b4b, abee858) verified in git log. SUMMARY.md created.

---
*Phase: 12-admin-panel-billing*
*Completed: 2026-04-09*
