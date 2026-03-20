---
phase: 01-foundation
plan: 03
subsystem: ui
tags: [react, typescript, zustand, tanstack-react-query, react-router, shadcn, tailwindcss, auth-ui, api-client]

# Dependency graph
requires:
  - phase: 01-foundation-01
    provides: React + Vite + shadcn/ui scaffold with dark theme, 13 UI components
  - phase: 01-foundation-02
    provides: Backend REST API for auth, clients, alerts, dashboard with all endpoints
provides:
  - TypeScript interfaces matching all backend Pydantic schemas
  - API client with httponly cookie auth (credentials: include)
  - API functions for auth, clients, alerts, and dashboard endpoints
  - Zustand auth store with session state management
  - useAuth hook with session persistence check on mount
  - Login page with Portuguese copy per UI-SPEC
  - Forgot password and reset password flows
  - Navbar with Dashboard/Clientes/Alertas navigation and unread alert badge
  - ProtectedRoute auth guard redirecting unauthenticated users
  - AppShell wrapping protected pages with navbar and 1200px content area
  - React Router v7 routes for all Phase 1 pages
affects: [01-04, 01-05]

# Tech tracking
tech-stack:
  added: []
  patterns: [api-client-credentials-include, zustand-auth-store, protected-route-guard, app-shell-layout-with-outlet, navlink-active-styling, query-polling-for-unread-count]

key-files:
  created:
    - frontend/src/types/index.ts
    - frontend/src/lib/api-client.ts
    - frontend/src/api/auth.ts
    - frontend/src/api/clients.ts
    - frontend/src/api/alerts.ts
    - frontend/src/api/dashboard.ts
    - frontend/src/stores/authStore.ts
    - frontend/src/hooks/useAuth.ts
    - frontend/src/components/features/auth/LoginForm.tsx
    - frontend/src/components/features/auth/ForgotPasswordForm.tsx
    - frontend/src/components/features/auth/ResetPasswordForm.tsx
    - frontend/src/components/layout/Navbar.tsx
    - frontend/src/components/layout/ProtectedRoute.tsx
    - frontend/src/components/layout/AppShell.tsx
    - frontend/src/pages/LoginPage.tsx
    - frontend/src/pages/ForgotPasswordPage.tsx
    - frontend/src/pages/ResetPasswordPage.tsx
  modified:
    - frontend/src/App.tsx
    - frontend/src/main.tsx

key-decisions:
  - "ApiError class uses explicit field assignment instead of constructor parameter property due to erasableSyntaxOnly tsconfig flag"
  - "Dashboard API client unwraps {clients: [...]} wrapper to return DashboardClient[] directly"
  - "NavLink render function used for Alertas item to conditionally show unread badge with active/inactive styling"

patterns-established:
  - "API client: fetch wrapper with credentials include, ApiError class for status-aware error handling"
  - "Auth flow: Zustand store (isAuthenticated, isLoading) + useAuth hook (session check on mount)"
  - "Route protection: ProtectedRoute checks auth store, shows skeleton while loading, redirects to /login"
  - "App shell: AppShell wraps Outlet with Navbar + ProtectedRoute, public routes stand alone"
  - "Unread alert badge: TanStack Query with 60s polling interval on /api/alerts/unread-count"

requirements-completed: [AUTH-01, AUTH-02, AUTH-03]

# Metrics
duration: 5min
completed: 2026-03-20
---

# Phase 01 Plan 03: Frontend Auth & App Shell Summary

**React login flow with Portuguese UI-SPEC copy, Zustand auth state with session persistence, navbar with unread alert badge, protected route guard, and full API client layer covering all backend endpoints**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-20T02:31:01Z
- **Completed:** 2026-03-20T02:36:17Z
- **Tasks:** 2
- **Files modified:** 19

## Accomplishments
- Complete frontend auth flow: login with error handling (401/429), forgot password, reset password with 2-second redirect
- API client layer with TypeScript types matching all backend Pydantic schemas and credentials: include for httponly cookies
- Navbar with Dashboard/Clientes/Alertas navigation, active link highlighting, unread alert count badge (60s polling), and Sair logout button
- Protected route guard with loading skeleton and redirect to /login for unauthenticated users
- React Router v7 routes with AppShell wrapping protected pages and standalone auth pages

## Task Commits

Each task was committed atomically:

1. **Task 1: TypeScript types, API client, and auth state management** - `041bf49` (feat)
2. **Task 2: Login pages, app shell with navbar, and protected route guard** - `5a8d648` (feat)

## Files Created/Modified
- `frontend/src/types/index.ts` - TypeScript interfaces for User, Client, Alert, Dashboard matching backend schemas
- `frontend/src/lib/api-client.ts` - Fetch wrapper with credentials: include and ApiError class
- `frontend/src/api/auth.ts` - Login, logout, getMe, forgotPassword, resetPassword API functions
- `frontend/src/api/clients.ts` - listClients, getClient, createClient, updateClient, deleteClient
- `frontend/src/api/alerts.ts` - listAlerts (with query params), getAlert, updateAlert, getAlertSummary, getUnreadCount
- `frontend/src/api/dashboard.ts` - getDashboardData (unwraps {clients} wrapper)
- `frontend/src/stores/authStore.ts` - Zustand store with user, isAuthenticated, isLoading state
- `frontend/src/hooks/useAuth.ts` - useAuth hook with session check on mount via getMe, login/logout actions
- `frontend/src/components/features/auth/LoginForm.tsx` - Login form with email/password, error handling for 401/429, Portuguese copy
- `frontend/src/components/features/auth/ForgotPasswordForm.tsx` - Email input, success message, link back to login
- `frontend/src/components/features/auth/ResetPasswordForm.tsx` - New password/confirm fields, token from URL, auto-redirect on success
- `frontend/src/components/layout/Navbar.tsx` - Fixed top nav with Cyphron logo, Dashboard/Clientes/Alertas links, unread badge, user name, Sair button
- `frontend/src/components/layout/ProtectedRoute.tsx` - Auth guard with loading skeleton and redirect
- `frontend/src/components/layout/AppShell.tsx` - ProtectedRoute + Navbar + 1200px max-width content Outlet
- `frontend/src/pages/LoginPage.tsx` - Centered card with Cyphron title and subtitle
- `frontend/src/pages/ForgotPasswordPage.tsx` - Centered card with ForgotPasswordForm
- `frontend/src/pages/ResetPasswordPage.tsx` - Centered card with ResetPasswordForm
- `frontend/src/App.tsx` - React Router routes for auth pages and protected AppShell routes with placeholder pages
- `frontend/src/main.tsx` - BrowserRouter, QueryClientProvider, dark class on html

## Decisions Made
- **ApiError field assignment:** Used explicit `this.status = status` instead of TypeScript constructor parameter property because `erasableSyntaxOnly: true` in tsconfig.app.json disallows runtime-semantic TypeScript syntax.
- **Dashboard API unwrapping:** Backend returns `{clients: [...]}` wrapper; dashboard API function unwraps it to return `DashboardClient[]` directly for cleaner consumer code.
- **NavLink render function for Alertas:** Used NavLink render prop to access `isActive` state for conditional unread badge styling (solid accent when active, accent/20 when inactive).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] ApiError class parameter property incompatible with erasableSyntaxOnly**
- **Found during:** Task 2 (build verification)
- **Issue:** `tsc -b` failed with TS1294 on `public status: number` constructor parameter because tsconfig.app.json has `erasableSyntaxOnly: true`
- **Fix:** Changed ApiError class to use explicit field declaration (`status: number`) and assignment in constructor body (`this.status = status`) instead of TypeScript parameter property shorthand
- **Files modified:** frontend/src/lib/api-client.ts
- **Verification:** `npm run build` succeeds (exit 0)
- **Committed in:** 5a8d648 (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (Rule 3 - blocking)
**Impact on plan:** Minor syntax adjustment for TypeScript strict mode. No scope creep.

## Issues Encountered
None beyond the deviation documented above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Frontend auth flow complete -- operators can log in, see protected app shell, and navigate between pages
- Placeholder pages ready for Plan 04 (Dashboard, Clientes, Alertas feature implementation)
- API client layer fully typed and ready for TanStack Query integration in feature pages
- Unread alert badge already wired to backend endpoint with polling

## Self-Check: PASSED

All 19 claimed files verified present. Both commit hashes (041bf49, 5a8d648) verified in git log.

---
*Phase: 01-foundation*
*Completed: 2026-03-20*
