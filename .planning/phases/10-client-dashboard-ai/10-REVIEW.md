---
phase: 10-client-dashboard-ai
reviewed: 2026-04-07T12:00:00Z
depth: standard
files_reviewed: 41
files_reviewed_list:
  - backend/alembic/versions/011_add_notification_severity_threshold.py
  - backend/app/api/client_api/__init__.py
  - backend/app/api/client_api/ai_summaries.py
  - backend/app/api/client_api/alerts.py
  - backend/app/api/client_api/auth.py
  - backend/app/api/client_api/dashboard.py
  - backend/app/api/client_api/lgpd.py
  - backend/app/api/client_api/reports.py
  - backend/app/api/client_api/settings.py
  - backend/app/api/dashboard.py
  - backend/app/config.py
  - backend/app/models/client.py
  - backend/app/repositories/ai_summary_repo.py
  - backend/app/repositories/score_repo.py
  - backend/app/schemas/client_dashboard.py
  - backend/app/services/indicator_service.py
  - backend/app/utils/email.py
  - backend/tests/test_client_dashboard.py
  - frontend/index.html
  - frontend/package.json
  - frontend/src/App.tsx
  - frontend/src/api/client-auth.ts
  - frontend/src/api/client-dashboard.ts
  - frontend/src/components/features/auth/LoginForm.tsx
  - frontend/src/components/features/clients/ApiKeySection.tsx
  - frontend/src/components/layout/ClientProtectedRoute.tsx
  - frontend/src/components/layout/Navbar.tsx
  - frontend/src/layouts/DashboardLayout.tsx
  - frontend/src/pages/LoginPage.tsx
  - frontend/src/pages/client/ClientLoginPage.tsx
  - frontend/src/pages/client/ClientResetPasswordPage.tsx
  - frontend/src/pages/client/ClientSignupPage.tsx
  - frontend/src/pages/dashboard/AISummariesPage.tsx
  - frontend/src/pages/dashboard/AlertsPage.tsx
  - frontend/src/pages/dashboard/LGPDPage.tsx
  - frontend/src/pages/dashboard/Overview.tsx
  - frontend/src/pages/dashboard/ReportsPage.tsx
  - frontend/src/pages/dashboard/SettingsPage.tsx
  - frontend/src/styles/globals.css
  - frontend/src/types/index.ts
  - nginx/nginx.prod.conf
findings:
  critical: 2
  warning: 5
  info: 4
  total: 11
status: issues_found
---

# Phase 10: Code Review Report

**Reviewed:** 2026-04-07T12:00:00Z
**Depth:** standard
**Files Reviewed:** 41
**Status:** issues_found

## Summary

Phase 10 implements the client-facing dashboard with AI summaries, alerts, LGPD compliance, reports, and settings across both backend (FastAPI endpoints, repositories, schemas, migration) and frontend (React pages, API layer, types, routing). The architecture is sound: endpoints correctly derive `client_id` from JWT (preventing IDOR), batch queries avoid N+1 problems, the indicator service is properly shared between operator and client dashboards, and the LGPD compliance logic correctly implements three-state conformity.

Two critical bugs were found: (1) settings endpoints never commit database transactions, silently losing all profile and notification preference changes; (2) the password change flow collects the current password but never verifies it, creating a false sense of security. Five warnings address an invalid severity filter that silently fails, email desync between DB and Supabase Auth, non-deterministic batch query ordering, timezone fragility, and a blob URL leak pattern.

## Critical Issues

### CR-01: Settings endpoints never commit -- profile and notification changes are silently lost

**File:** `backend/app/api/client_api/settings.py:60-61, 105-106`
**Issue:** Both `update_profile` (line 60) and `update_notifications` (line 105) call `session.flush()` but never `session.commit()`. The `get_db()` dependency in `database.py` yields a session and closes it in a `finally` block without committing. Every other mutation endpoint in the codebase calls `session.commit()` explicitly (e.g., `alerts.py:192`, `clients.py:236`, `supabase_service.py:79`). Because `flush()` writes to the DB within the transaction but does not commit, all changes are rolled back when the session closes. The API returns 200 with the "updated" data (from the flushed-but-uncommitted session), so the frontend shows success, but changes are lost on the next page load.
**Fix:**
```python
# In update_profile (after line 61, await session.refresh(client_user)):
await session.commit()

# In update_notifications (after line 106, await session.refresh(client)):
await session.commit()
```

### CR-02: Password change does not verify current password -- re-authentication field is dead code

**File:** `frontend/src/pages/dashboard/SettingsPage.tsx:140-172`
**Issue:** `PasswordSection` collects `currentPassword` (line 140) and gates the submit button on it being non-empty (lines 174-178), but it is never sent to any API. `supabase.auth.updateUser({ password: newPassword })` at line 157 requires only an active session, not the current password. For a cybersecurity platform, this means: (1) a hijacked or unattended session can change the password without knowing the original; (2) the user is misled into thinking current password validation occurs.
**Fix:** Re-authenticate the user before calling `updateUser`:
```typescript
// Step 1: verify current password
const { error: signInError } = await supabase.auth.signInWithPassword({
  email: /* get from profile or supabase.auth.getUser() */,
  password: currentPassword,
})
if (signInError) {
  toast.error("Senha atual incorreta.")
  return
}
// Step 2: update password
const { error } = await supabase.auth.updateUser({ password: newPassword })
```
Note: `profile` from `ProfileSection` is not accessible inside `PasswordSection`. Pass the email as a prop, or read it from `supabase.auth.getUser()`.

## Warnings

### WR-01: Invalid alert severity filter silently returns all alerts

**File:** `backend/app/api/client_api/alerts.py:39-40`
**Issue:** When a client passes an invalid `severity` query parameter (e.g., `?severity=banana`), the `ValueError` from `AlertSeverity(severity)` is caught with `pass`, silently setting the filter to `None` and returning all alerts. The client thinks they filtered by a specific severity but got everything. Other endpoints in the codebase (e.g., `settings.py:95-99`) properly return 400 for invalid inputs.
**Fix:**
```python
if severity:
    try:
        sev_filter = AlertSeverity(severity)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Severidade invalida: {severity}. Valores aceitos: critical, high, medium, low, info",
        )
```

### WR-02: Profile email update desynchronizes DB and Supabase Auth

**File:** `backend/app/api/client_api/settings.py:55-58` and `frontend/src/pages/dashboard/SettingsPage.tsx:65-69`
**Issue:** The `update_profile` endpoint updates `client_user.email` in the local database (line 58) but does not update the email in Supabase Auth. The docstring acknowledges this ("email change in Supabase Auth must be done client-side"), but the frontend `ProfileSection.handleSave()` sends the email change only to the backend endpoint -- it never calls `supabase.auth.updateUser({email})`. This causes the DB email and Supabase Auth email to diverge: the user logs in with the old email but sees the new email in their profile.
**Fix:** In `ProfileSection.handleSave()`, when email changes, also call `supabase.auth.updateUser({ email })` before or after the backend call. Alternatively, remove the email field from the profile form and direct users to a dedicated email-change flow with Supabase's confirmation mechanism.

### WR-03: `get_for_alerts_batch` returns non-deterministic summary when multiple exist per alert

**File:** `backend/app/repositories/ai_summary_repo.py:90-100`
**Issue:** The batch query fetches all `AiSummary` records matching alert IDs without `ORDER BY`. The dict comprehension `{s.alert_id: s for s in ...}` keeps whichever record is iterated last when duplicates exist. The single-alert method `get_for_alert` (line 48-60) correctly orders by `desc(generated_at)` and takes `.limit(1)`, but the batch method does not follow this pattern.
**Fix:**
```python
async def get_for_alerts_batch(self, alert_ids: list[int]) -> dict[int, AiSummary]:
    if not alert_ids:
        return {}
    stmt = (
        select(AiSummary)
        .where(AiSummary.alert_id.in_(alert_ids))
        .order_by(desc(AiSummary.generated_at))
    )
    rows = await self.session.execute(stmt)
    result: dict[int, AiSummary] = {}
    for s in rows.scalars().all():
        if s.alert_id is not None and s.alert_id not in result:
            result[s.alert_id] = s  # first encountered = newest
    return result
```

### WR-04: Score trend timezone handling strips timezone info

**File:** `backend/app/repositories/score_repo.py:34`
**Issue:** `get_trend` computes `since` with `datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)`, stripping timezone to match a presumably naive `calculated_at` column. If the database uses `timestamptz` (PostgreSQL/Supabase default), this comparison may produce off-by-one-day boundary errors. The `.replace(tzinfo=None)` is a code smell indicating a timezone mismatch.
**Fix:** Determine whether `calculated_at` is `timestamp` or `timestamptz`. If `timestamptz`, keep the timezone: `since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)`. If naive, use `datetime.datetime.utcnow()` and document the convention.

### WR-05: `getClientAlerts` drops `offset=0` due to falsy check

**File:** `frontend/src/api/client-dashboard.ts:32`
**Issue:** The offset parameter is guarded by `if (params?.offset)`, which is falsy when `offset === 0`. A pagination reset to page 1 (offset=0) silently omits the query param. While the backend defaults to 0, this makes the code fragile if pagination is added to `AlertsPage.tsx` later.
**Fix:**
```typescript
if (params?.limit !== undefined) searchParams.set("limit", String(params.limit))
if (params?.offset !== undefined) searchParams.set("offset", String(params.offset))
```

## Info

### IN-01: Duplicate type names `AiSummaryData` and `AISummaryData` in types/index.ts

**File:** `frontend/src/types/index.ts:193, 327`
**Issue:** Two interfaces with near-identical names exist: `AiSummaryData` (line 193, operator dashboard, no `id` field) and `AISummaryData` (line 327, client dashboard, has `id` and `summary_type`). While they serve different purposes and TypeScript can distinguish them by exact case, the naming is confusing and error-prone for developers.
**Fix:** Rename to `OperatorAiSummaryData` and `ClientAISummaryData` respectively.

### IN-02: All 12 test functions in test_client_dashboard.py are empty stubs

**File:** `backend/tests/test_client_dashboard.py:13-105`
**Issue:** All test functions are `pass` stubs with TODO comments. There is zero coverage for the new endpoints, including the critical IDOR prevention test (`test_idor_prevention`, line 102) and the LGPD compliance three-state logic (`_compute_article_compliance`).
**Fix:** Prioritize implementing `test_idor_prevention` (SEC-01) and unit tests for `_compute_article_compliance` (three-state branching logic). These test the most important security and correctness invariants.

### IN-03: `rememberMe` checkbox collected but never used

**File:** `frontend/src/pages/client/ClientLoginPage.tsx:14, 127-134`
**Issue:** The `rememberMe` state is rendered as a checkbox but never passed to `supabase.auth.signInWithPassword()`. Supabase handles session persistence internally, so this checkbox has no effect.
**Fix:** Remove the checkbox, or implement session persistence configuration in the Supabase client init.

### IN-04: Hardcoded SVG gradient ID `scoreGradient` risks collision if component is rendered twice

**File:** `frontend/src/pages/dashboard/Overview.tsx:144`
**Issue:** The `linearGradient` element uses `id="scoreGradient"` as a hardcoded string. SVG IDs must be unique within a document. If `ScoreTrendChart` is rendered in two places simultaneously, the second gradient would be ignored.
**Fix:** Use React's `useId()` hook to generate a unique ID per instance.

---

_Reviewed: 2026-04-07T12:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
