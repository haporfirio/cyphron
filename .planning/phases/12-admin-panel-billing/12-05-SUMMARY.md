---
phase: 12-admin-panel-billing
plan: 05
subsystem: admin-frontend
tags: [admin-panel, plans-crud, system-health, plan-dialog, routes]
dependency_graph:
  requires:
    - "12-02: Admin backend endpoints (plans CRUD, system health)"
    - "12-04: AdminLayout, admin API module, types"
  provides:
    - admin-plans-page
    - plan-dialog-component
    - admin-system-health-page
    - complete-admin-routing
  affects: [admin-navigation, plan-management]
tech_stack:
  added: []
  patterns: [plan-card-grid, crud-dialog-pattern, health-status-dots, index-redirect]
key_files:
  created:
    - frontend/src/components/admin/PlanDialog.tsx
    - frontend/src/pages/admin/AdminPlans.tsx
    - frontend/src/pages/admin/AdminSystemHealth.tsx
  modified:
    - frontend/src/App.tsx
decisions:
  - "PlanDialog uses controlled state with useEffect reset on open/close to handle create vs edit mode cleanly"
  - "Slug auto-generation only in create mode, manual edit allowed in edit mode"
  - "Plan cards use inline Badge components for status instead of SubscriptionBadge since plan status is binary (active/inactive)"
metrics:
  duration: 4min
  completed: "2026-04-09T19:38:35Z"
  tasks: 2
  files: 4
---

# Phase 12 Plan 05: Admin Plans & System Health Frontend Summary

**AdminPlans page with plan card grid, PlanDialog for create/edit with slug auto-generation, deactivation with confirmation dialog, and AdminSystemHealth page with Celery/Redis/Beat status cards using color-coded pulse indicators, plus complete admin route registration with index redirect to metrics.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-04-09T19:34:26Z
- **Completed:** 2026-04-09T19:38:35Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

### Task 1: PlanDialog component and AdminPlans page (89f6021)

- **PlanDialog** (`frontend/src/components/admin/PlanDialog.tsx`): Full CRUD dialog with create/edit modes:
  - Props: open, onOpenChange, plan (null = create, PlanData = edit), onSuccess
  - 8 form fields: name, slug (auto-generated from name in create mode), monthly_price_cents (with R$ preview), setup_fee_cents (with R$ preview), max_domains (min 1), max_endpoints (min 1), monitor_interval_minutes (Select: 1/3/5/10/15), is_active (Switch)
  - Titles: "Criar Plano" / "Editar Plano", buttons: "Criar Plano" / "Salvar Alteracoes"
  - Save button with bg-[#00C853] accent color, loading spinner
  - useMutation calling createPlan or updatePlan, toast success/error

- **AdminPlans** (`frontend/src/pages/admin/AdminPlans.tsx`): Plan management page:
  - Page title "Gestao de Planos" with Refresh + "+ Criar Plano" (bg-[#00C853]) buttons
  - useQuery with ["admin-plans"], staleTime 5min
  - Loading: 3 Skeleton cards h-48
  - Empty state: "Nenhum plano configurado" / "Crie seu primeiro plano..."
  - Plan card grid (grid-cols-1/2/3): bg-[#0D1117], border hover effect, plan name (20px), price (24px), setup fee, separator, limits list with bullets, status badge (Ativo/Inativo)
  - Edit button opens PlanDialog pre-filled, Desativar button (red variant) opens confirmation dialog
  - Deactivation dialog: "Desativar Plano" / "Tem certeza que deseja desativar o plano '{name}'? Clientes existentes nao serao afetados..."
  - useMutation for deactivatePlan with toast feedback

### Task 2: AdminSystemHealth page and route registration (55b6e0c)

- **AdminSystemHealth** (`frontend/src/pages/admin/AdminSystemHealth.tsx`): System health dashboard:
  - Page title "Saude do Sistema" + Refresh button
  - useQuery with ["admin-system-health"], staleTime 30s (time-sensitive)
  - 3-column card grid:
    - Celery Workers: status dot (green+pulse if online, red if offline), worker count, active tasks, error display
    - Redis: status dot, "Conectado" / "Desconectado"
    - Beat Schedule: task count subtitle, list up to 10 tasks with "... e N mais" overflow

- **Route registration** (`frontend/src/App.tsx`):
  - Added imports for AdminPlans and AdminSystemHealth
  - Added index redirect: /admin -> /admin/metricas
  - Added routes: /admin/planos -> AdminPlans, /admin/sistema -> AdminSystemHealth
  - All 4 admin routes now registered and navigable

## Task Commits

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | PlanDialog component and AdminPlans page | 89f6021 | PlanDialog.tsx, AdminPlans.tsx |
| 2 | AdminSystemHealth page and route registration | 55b6e0c | AdminSystemHealth.tsx, App.tsx |

## Decisions Made

1. **Controlled state with useEffect reset**: PlanDialog resets all form fields via useEffect on open/close, ensuring clean state transitions between create and edit modes without stale data.
2. **Slug auto-generation only in create mode**: In create mode, slug is derived from name (lowercase, normalized, hyphenated). In edit mode, slug is displayed and manually editable but not auto-generated to prevent breaking existing URLs.
3. **Inline Badge for plan status**: Plan cards use inline Badge components for active/inactive status rather than SubscriptionBadge, since plan status is a simple binary (is_active) unlike subscription status which has 6 states.

## Deviations from Plan

None -- plan executed exactly as written.

## Known Stubs

None -- all components are fully wired to the admin API module. All pages have complete loading, error, and empty states.

## Threat Flags

None -- all security surfaces match the plan's threat model:
- T-12-16: PlanDialog performs frontend validation (convenience only); backend Pydantic schema validates all fields.
- T-12-17: System health page is admin-only with rate limiting; Celery inspect has 5s timeout on backend.

## Verification Results

```
npx tsc --noEmit: PASS (exit code 0)
PlanDialog: Dialog, Criar Plano, Editar Plano, Salvar Alteracoes, createPlan, updatePlan -- OK
PlanDialog fields: monthly_price_cents, setup_fee_cents, max_domains, max_endpoints, monitor_interval_minutes, is_active -- OK
AdminPlans: Gestao de Planos, getAdminPlans, PlanDialog, deactivatePlan -- OK
AdminPlans: Desativar Plano, Tem certeza, Clientes existentes nao serao afetados -- OK
AdminPlans: Nenhum plano configurado (empty state) -- OK
AdminSystemHealth: Saude do Sistema, getSystemHealth, Celery Workers, Redis, Beat Schedule -- OK
AdminSystemHealth: animate-pulse, #10B981, #EF4444, Conectado, Desconectado -- OK
App.tsx: AdminPlans, AdminSystemHealth, planos, sistema routes -- OK
App.tsx: Navigate to="/admin/metricas" index redirect -- OK
```

## Self-Check: PASSED

All 4 created/modified files exist on disk. Both commits (89f6021, 55b6e0c) verified in git log. SUMMARY.md created.

---
*Phase: 12-admin-panel-billing*
*Completed: 2026-04-09*
