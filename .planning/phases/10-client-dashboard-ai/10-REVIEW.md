---
phase: 10-client-dashboard-ai
reviewed: 2026-04-07T00:00:00Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - frontend/src/App.tsx
  - frontend/src/api/client-dashboard.ts
  - frontend/src/layouts/DashboardLayout.tsx
  - frontend/src/pages/dashboard/AISummariesPage.tsx
  - frontend/src/pages/dashboard/AlertsPage.tsx
  - frontend/src/pages/dashboard/LGPDPage.tsx
  - frontend/src/pages/dashboard/Overview.tsx
  - frontend/src/pages/dashboard/ReportsPage.tsx
  - frontend/src/pages/dashboard/SettingsPage.tsx
  - frontend/src/types/index.ts
findings:
  critical: 1
  warning: 3
  info: 3
  total: 7
status: issues_found
---

# Phase 10: Code Review Report

**Reviewed:** 2026-04-07T00:00:00Z
**Depth:** standard
**Files Reviewed:** 10
**Status:** issues_found

## Summary

Review covers the full client dashboard frontend introduced in Phase 10: routing (`App.tsx`), API layer (`client-dashboard.ts`), layout (`DashboardLayout.tsx`), all six dashboard pages (Overview, Alerts, AI Summaries, LGPD, Reports, Settings), and the shared type definitions (`types/index.ts`).

The general code quality is high — consistent patterns, proper skeleton states, good use of React Query with staleTime, and correct auth token injection via `clientApiClient`. One critical security bug was found in the password-change flow: the `currentPassword` field is collected from the user but never sent to Supabase, making it a non-functional control. Additionally, a silent type collision in `index.ts` between Phase 3 and Phase 10 definitions of `AISummaryData` can cause subtle runtime mismatches.

---

## Critical Issues

### CR-01: Password change does not verify current password — re-authentication field is dead code

**File:** `frontend/src/pages/dashboard/SettingsPage.tsx:145-168`

**Issue:** `PasswordSection` collects `currentPassword` in state and gates the submit button on its non-empty value, creating the impression that the current password is verified before allowing a change. However, `supabase.auth.updateUser({ password: newPassword })` is called without the current password and without a prior `supabase.auth.signInWithPassword()` re-authentication step. Supabase's `updateUser` accepts any authenticated session — it does not verify the old password server-side by default. A user who has an active session (e.g., on a shared or stolen device with an open browser) can change the account password without knowing the current one. The `currentPassword` state variable is read only in `canSubmit` length check; it is never passed to any API call.

**Fix:** Re-authenticate the user before calling `updateUser`, or remove the field entirely and clearly document that no re-auth is required. The re-auth approach is strongly preferred for a security product:

```typescript
async function handlePasswordChange() {
  if (newPassword !== confirmPassword) {
    toast.error("As senhas nao conferem")
    return
  }
  if (newPassword.length < 8) {
    toast.error("A nova senha deve ter pelo menos 8 caracteres")
    return
  }
  setPasswordLoading(true)
  try {
    // Step 1: re-authenticate with current password
    const { data: { session }, error: signInError } = await supabase.auth.signInWithPassword({
      email: profile?.email ?? "",   // pass current email from profile query
      password: currentPassword,
    })
    if (signInError || !session) {
      toast.error("Senha atual incorreta.")
      return
    }

    // Step 2: update password
    const { error } = await supabase.auth.updateUser({ password: newPassword })
    if (error) throw error

    toast.success("Senha alterada com sucesso")
    setCurrentPassword("")
    setNewPassword("")
    setConfirmPassword("")
  } catch {
    toast.error("Nao foi possivel alterar a senha. Tente novamente.")
  } finally {
    setPasswordLoading(false)
  }
}
```

Note: `profile` from the `ProfileSection` query is not accessible inside `PasswordSection` as currently structured. You will need to either lift state, pass `email` as a prop, or read it from the Supabase session directly via `supabase.auth.getUser()`.

---

## Warnings

### WR-01: Duplicate `AISummaryData` interface silently shadows Phase 3 type

**File:** `frontend/src/types/index.ts:193` and `frontend/src/types/index.ts:327`

**Issue:** Two different interfaces share the name `AISummaryData` in the same file. The Phase 3 version (line 193) has shape `{ content, model_used, generated_at }`. The Phase 10 version (line 327) has shape `{ id, content, summary_type, generated_at, model_used | null }`. TypeScript resolves the duplicate by using the last declaration in the file, so any import of `AISummaryData` will resolve to the Phase 10 version. Code that was written against the Phase 3 definition (e.g., `Alert.ai_summary: AiSummaryData` at line 85, using the distinct `AiSummaryData` alias — note the lowercase `i`) happens to use a differently named alias and avoids the collision, but this is fragile. If any code imports `AISummaryData` intending the Phase 3 shape, it will silently use the wrong type.

**Fix:** Rename the Phase 10 type to avoid the collision:

```typescript
// Phase 10 version — rename to ClientAISummaryData
export interface ClientAISummaryData {
  id: number
  content: string
  summary_type: string
  generated_at: string
  model_used: string | null
}

// Update AISummaryHistoryResponse accordingly
export interface AISummaryHistoryResponse {
  summaries: ClientAISummaryData[]
}
```

And update the imports in `AISummariesPage.tsx` and `Overview.tsx` (`ai_summary` field on `ClientOverviewResponse` already uses the Phase 10 shape via `AISummaryData` — verify which version is intended there).

### WR-02: Blob URL memory leak in `downloadReportPdf` if DOM operations throw

**File:** `frontend/src/api/client-dashboard.ts:44-66`

**Issue:** `window.URL.createObjectURL(blob)` is called at line 58, and `window.URL.revokeObjectURL(url)` is called at line 65. Between these two calls, `document.body.appendChild(a)` and `a.click()` can throw (e.g., in sandboxed iframes, content security policy violations, or during test environments). If an exception occurs after `createObjectURL` but before or during `revokeObjectURL`, the object URL is never revoked and leaks for the lifetime of the document.

**Fix:** Wrap the DOM operations in a try/finally to guarantee revocation:

```typescript
export async function downloadReportPdf(reportId: number): Promise<void> {
  const { data: { session } } = await supabase.auth.getSession()
  if (!session?.access_token) throw new Error("Not authenticated")

  const API_BASE = import.meta.env.VITE_API_URL || ""
  const response = await fetch(`${API_BASE}/api/client/reports/${reportId}/pdf`, {
    headers: { Authorization: `Bearer ${session.access_token}` },
  })

  if (!response.ok) {
    throw new Error("Erro ao baixar o relatorio. Tente novamente em alguns instantes.")
  }

  const blob = await response.blob()
  const url = window.URL.createObjectURL(blob)
  try {
    const a = document.createElement("a")
    a.href = url
    a.download = `cyphron-relatorio-${reportId}.pdf`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
  } finally {
    window.URL.revokeObjectURL(url)
  }
}
```

### WR-03: `getClientAlerts` drops `offset=0` — pagination reset silently broken

**File:** `frontend/src/api/client-dashboard.ts:24-37`

**Issue:** The offset parameter is guarded by `if (params?.offset)`, which is falsy when `offset` is `0`. This means a paginated list reset to page 1 (offset=0) will not include the `offset` query param in the request. While most API servers default to 0, any server that treats missing `offset` differently from `offset=0` will behave incorrectly. More importantly, if pagination is added to `AlertsPage.tsx` later and a user navigates back to page 1, the reset to `offset=0` will silently omit the param, making the bug hard to trace.

**Fix:** Use an explicit `!== undefined` check:

```typescript
if (params?.limit !== undefined) searchParams.set("limit", String(params.limit))
if (params?.offset !== undefined) searchParams.set("offset", String(params.offset))
```

---

## Info

### IN-01: Operator routes missing `/admin/` prefix breaks D-05 convention

**File:** `frontend/src/App.tsx:57-61`

**Issue:** The comment at line 31 references "D-05" which specifies `/admin/*` prefix for operator routes. However, the operator routes at lines 57-61 use paths `/clientes`, `/alertas`, `/relatorios`, and `/configuracoes` without the `/admin/` prefix. These paths conflict visually with the client-side routes (e.g., a client route is `/dashboard/alertas` while the operator route is `/alertas`). Authentication is still enforced via `AppShell > ProtectedRoute`, so there is no security gap — this is a naming consistency issue.

**Fix:** Align operator paths with the D-05 naming convention:

```tsx
<Route path="/admin/clientes" element={<ClientsPage />} />
<Route path="/admin/alertas" element={<AlertsPage />} />
<Route path="/admin/alertas/:id" element={<AlertDetailPage />} />
<Route path="/admin/relatorios" element={<ReportsPage />} />
<Route path="/admin/configuracoes" element={<SettingsPage />} />
```

Update all `useNavigate` and `Link` usages in the affected operator pages accordingly.

### IN-02: `handleLogout` in `DashboardLayout` swallows sign-out errors silently

**File:** `frontend/src/layouts/DashboardLayout.tsx:36-39`

**Issue:** `supabase.auth.signOut()` is awaited but its return value (which includes an `error` field) is not checked. If the network is unavailable or Supabase returns an error, `navigate("/login")` still runs and the local session state may be inconsistent (user redirected to login but Supabase session not actually invalidated).

**Fix:**

```typescript
async function handleLogout() {
  const { error } = await supabase.auth.signOut()
  if (error) {
    console.error("Sign out error:", error)
    // Optionally: toast.error("Erro ao sair. Tente novamente.")
  }
  navigate("/login", { replace: true })
}
```

### IN-03: Hardcoded SVG gradient ID `scoreGradient` risks collision if component is reused

**File:** `frontend/src/pages/dashboard/Overview.tsx:144`

**Issue:** The `linearGradient` element uses `id="scoreGradient"` as a hardcoded string. SVG IDs must be unique within a document. If `ScoreTrendChart` is ever rendered in two places simultaneously (e.g., in a modal preview alongside the main overview), the second gradient would be ignored and both charts would share the first definition. This is not a bug today but is a fragile pattern.

**Fix:** Generate a stable unique ID per instance using `useId` from React:

```tsx
import { useId } from "react"

function ScoreTrendChart({ data }: { data: ScoreTrendPoint[] }) {
  const gradientId = useId().replace(/:/g, "") // sanitize for SVG id attribute
  // ...
  return (
    <defs>
      <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
        ...
      </linearGradient>
    </defs>
    // ...
    <Area fill={`url(#${gradientId})`} ... />
  )
}
```

---

_Reviewed: 2026-04-07T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
