---
phase: 11-signup-onboarding
plan: 03
subsystem: frontend-onboarding
tags: [activate-page, guided-tour, invite-dialog, route-wiring, react-joyride]
dependency_graph:
  requires: [invitation-service, supabase-auth, client-dashboard]
  provides: [activate-page, guided-tour, invite-dialog, route-wiring]
  affects: [App.tsx, ClientsPage, Overview, DashboardLayout]
tech_stack:
  added: [react-joyride]
  patterns: [state-machine-page, localStorage-persistence, data-tour-attributes]
key_files:
  created:
    - frontend/src/pages/client/ActivatePage.tsx
    - frontend/src/components/onboarding/GuidedTour.tsx
    - frontend/src/api/invitations.ts
  modified:
    - frontend/src/components/features/clients/InviteDialog.tsx
    - frontend/src/App.tsx
    - frontend/src/pages/dashboard/Overview.tsx
    - frontend/src/layouts/DashboardLayout.tsx
    - frontend/src/types/index.ts
decisions:
  - "ActivatePage uses 5-state machine: loading/valid/expired/invalid/used"
  - "GuidedTour uses react-joyride with 4 steps targeting data-tour attributes"
  - "Tour persistence via localStorage key cyphron_tour_completed"
  - "/signup redirects to /login via Navigate (D-03)"
  - "data-tour attributes on score, alerts, ai-summary (Overview) and settings (DashboardLayout)"
metrics:
  duration: 8min
  completed: "2026-04-08"
  tasks_completed: 2
  tasks_total: 2
  tests_passed: 320
  files_created: 3
  files_modified: 5
---

# Phase 11 Plan 03: Frontend Onboarding Flow Summary

Complete frontend onboarding: ActivatePage with state machine, GuidedTour with react-joyride, InviteDialog for operators, and route wiring.

## Completed Tasks

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 | Install react-joyride, API client, ActivatePage, InviteDialog, types | 4412249 | ActivatePage.tsx, GuidedTour.tsx, InviteDialog.tsx, invitations.ts |
| 2 | Route wiring, data-tour attributes, /signup removal, tour integration | 4412249 | App.tsx, Overview.tsx, DashboardLayout.tsx |

## Implementation Details

### ActivatePage (/activate/:token)
- 5-state machine: loading → valid (form) / expired / invalid / used
- On mount: validates token via GET /api/client/auth/validate-token
- Form: name + password + confirm password with client-side validation
- On submit: activates account, signs into Supabase, redirects to /dashboard
- Error states show branded cards with PT-BR copy and "Ir para login" link
- Visual: glassmorphism card on bg-[#0A1024], blue glow effect

### GuidedTour (react-joyride)
- 4 steps: score → alertas → resumos AI → configurações
- Targets: data-tour="score", data-tour="alerts", data-tour="ai-summary", data-tour="settings"
- PT-BR locale: "Próximo passo", "Pular tour", "Concluir"
- primaryColor: #0066FF, overlay: rgba(0,0,0,0.7)
- Persistence: localStorage cyphron_tour_completed, shows only on first visit
- 500ms delay on mount to let dashboard render

### InviteDialog
- shadcn Dialog with email input
- Calls POST /api/admin/invitations via apiClient (operator auth)
- Success toast + auto-close, error handling with inline messages

### Route Wiring
- /activate/:token → ActivatePage (public)
- /signup → Navigate to /login (D-03)
- InviteDialog rendered in ClientsPage with per-client state

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None - all paths fully wired.

## Self-Check: PASSED

- ActivatePage.tsx exists with 5 states + signInWithPassword
- GuidedTour.tsx exists with Joyride + 4 steps
- InviteDialog.tsx exists with createInvitation
- App.tsx has /activate/:token and /signup → /login
- Overview.tsx has 3 data-tour attributes + GuidedTour integration
- DashboardLayout.tsx has data-tour="settings" via dataTour property
- TypeScript compiles without errors
- 320 backend tests pass
