---
phase: 09-multi-tenant-foundation
plan: 03
subsystem: frontend-auth
tags: [supabase, auth, client-portal, zustand, react-router]
dependency_graph:
  requires: [supabase-service, client-auth-endpoints, ClientUser-model]
  provides: [supabase-js-client, client-auth-store, client-auth-pages, client-route-wiring]
  affects: [App.tsx, ProtectedRoute, Navbar, ForgotPasswordForm, ResetPasswordForm, LoginForm]
tech_stack:
  added: ["@supabase/supabase-js@2.101.1"]
  patterns: [zustand-client-auth-store, supabase-onAuthStateChange, bearer-token-injection, route-namespace-separation]
key_files:
  created:
    - frontend/src/lib/supabase.ts
    - frontend/src/stores/clientAuthStore.ts
    - frontend/src/hooks/useClientAuth.ts
    - frontend/src/api/client-auth.ts
    - frontend/src/pages/client/ClientLoginPage.tsx
    - frontend/src/pages/client/ClientSignupPage.tsx
    - frontend/src/pages/client/ClientResetPasswordPage.tsx
  modified:
    - frontend/src/App.tsx
    - frontend/src/components/layout/ProtectedRoute.tsx
    - frontend/src/components/layout/Navbar.tsx
    - frontend/src/components/features/auth/ForgotPasswordForm.tsx
    - frontend/src/components/features/auth/ResetPasswordForm.tsx
    - frontend/src/components/features/auth/LoginForm.tsx
    - frontend/package.json
decisions:
  - "Supabase client singleton with autoRefreshToken and detectSessionInUrl for email confirmation redirect flow"
  - "Client auth store (Zustand) fully separate from operator auth store -- different state shape (Session vs User)"
  - "Signup calls backend proxy (not Supabase directly) for atomic DB+Auth user creation per D-02"
  - "Operator routes moved to /admin/* prefix per D-05; client routes at root paths /login, /signup, /reset-password"
  - "LoginForm.tsx /forgot-password link updated to /admin/forgot-password (Rule 1 auto-fix -- would break operator flow)"
metrics:
  duration: 5min
  completed: "2026-04-06T17:24:45Z"
  tasks_completed: 2
  tasks_total: 2
  files_created: 7
  files_modified: 7
---

# Phase 09 Plan 03: Client Frontend Auth Summary

Supabase JS client auth layer with Zustand store, session lifecycle hook, Bearer token API helper, 3 client auth pages (login/signup/reset-password), and full React Router rewiring per D-05 namespace separation.

## What Was Done

### Task 1: Supabase client, auth store, auth hook, and API helper (753a170)

Installed `@supabase/supabase-js@2.101.1` and created the foundational client auth infrastructure:

- **`frontend/src/lib/supabase.ts`**: Supabase client singleton with `autoRefreshToken`, `persistSession`, and `detectSessionInUrl` enabled. Graceful fallback with console.warn when env vars not set.
- **`frontend/src/stores/clientAuthStore.ts`**: Zustand store for client Session state, fully separate from operator `useAuthStore`. Manages session, isAuthenticated, isLoading state.
- **`frontend/src/hooks/useClientAuth.ts`**: React hook that calls `supabase.auth.getSession()` on mount and subscribes to `onAuthStateChange` for login/logout/token refresh events. Cleans up subscription on unmount.
- **`frontend/src/api/client-auth.ts`**: API helper with `clientSignup()` (calls backend POST /api/client/auth/signup), `clientApiClient()` (injects Bearer token from Supabase session), and `getClientMe()` (calls GET /api/client/auth/me).

### Task 2: Client auth pages and route wiring per D-05 (1968fe9)

Created 3 client-facing auth pages and rewired all React Router routes:

- **`ClientLoginPage.tsx`**: Email/password login using `supabase.auth.signInWithPassword()`. Handles AuthApiError for unverified emails. Links to /signup and /reset-password. Portuguese copy ("Acessar Dashboard", "Entrar").
- **`ClientSignupPage.tsx`**: 4-field form (name, email, company, password). Calls backend `clientSignup()` for atomic DB+Auth creation. Success redirects to /login with toast. Min 8 character password hint.
- **`ClientResetPasswordPage.tsx`**: Email-only form using `supabase.auth.resetPasswordForEmail()` with redirectTo for password update flow. Always shows success message (security: doesn't reveal email existence).
- **App.tsx updated**: Operator routes moved to `/admin/login`, `/admin/forgot-password`, `/admin/reset-password`. Client routes wired at `/login`, `/signup`, `/reset-password`.
- **6 operator files updated**: ProtectedRoute, Navbar, ForgotPasswordForm, ResetPasswordForm, LoginForm all now reference `/admin/login` instead of `/login`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed LoginForm.tsx forgot-password link**
- **Found during:** Task 2
- **Issue:** LoginForm.tsx (used by operator LoginPage at /admin/login) had `to="/forgot-password"` which would break since operator forgot-password moved to `/admin/forgot-password`
- **Fix:** Updated link to `to="/admin/forgot-password"`
- **Files modified:** frontend/src/components/features/auth/LoginForm.tsx
- **Commit:** 1968fe9

## Verification Results

- `npm ls @supabase/supabase-js` shows v2.101.1 installed
- All 7 new files exist under frontend/src/
- `npx tsc --noEmit` passes with zero errors
- Supabase client uses autoRefreshToken + detectSessionInUrl
- Client auth store is separate from operator auth store
- App.tsx has 3 client routes (/login, /signup, /reset-password) and 3 operator routes (/admin/login, /admin/forgot-password, /admin/reset-password)
- No file in components/layout/ or components/features/auth/ references bare "/login"

## Self-Check: PASSED

All 7 created files verified. Both task commits (753a170, 1968fe9) found in git log.
