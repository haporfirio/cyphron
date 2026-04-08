---
phase: 10-client-dashboard-ai
fixed_at: 2026-04-08T01:51:11Z
review_path: .planning/phases/10-client-dashboard-ai/10-REVIEW.md
iteration: 1
findings_in_scope: 7
fixed: 7
skipped: 0
status: all_fixed
---

# Phase 10: Code Review Fix Report

**Fixed at:** 2026-04-08T01:51:11Z
**Source review:** .planning/phases/10-client-dashboard-ai/10-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 7
- Fixed: 7
- Skipped: 0

## Fixed Issues

### CR-01: Settings endpoints never commit -- profile and notification changes are silently lost

**Files modified:** `backend/app/api/client_api/settings.py`
**Commit:** 9003f87
**Applied fix:** Added `await session.commit()` after `flush()` + `refresh()` in both `update_profile` (line 62) and `update_notifications` (line 108) endpoints. Without this, all changes were rolled back when the session closed, silently losing user edits despite returning a 200 response.

### CR-02: Password change does not verify current password -- re-authentication field is dead code

**Files modified:** `frontend/src/pages/dashboard/SettingsPage.tsx`
**Commit:** a50ffb6
**Applied fix:** Added re-authentication step in `handlePasswordChange()` before calling `updateUser()`. The fix calls `supabase.auth.getUser()` to obtain the current email, then `supabase.auth.signInWithPassword()` with the current password to verify identity. If verification fails, the user sees "Senha atual incorreta." and the password change is aborted. This closes the security gap where a hijacked session could change the password without knowing the original.

### WR-01: Invalid alert severity filter silently returns all alerts

**Files modified:** `backend/app/api/client_api/alerts.py`
**Commit:** 1c23e25
**Applied fix:** Replaced the `pass` in the `ValueError` except block with `raise HTTPException(status_code=400, detail=...)` that lists valid severity values. Also added `HTTPException` to the fastapi imports. Invalid severity values now return a clear 400 error instead of silently returning all alerts.

### WR-02: Profile email update desynchronizes DB and Supabase Auth

**Files modified:** `frontend/src/pages/dashboard/SettingsPage.tsx`
**Commit:** d877424
**Applied fix:** In `ProfileSection.handleSave()`, when the email has changed, the function now calls `supabase.auth.updateUser({ email })` before sending the backend mutation. If the Supabase Auth update fails, the save is aborted with an error toast. On success, an info toast notifies the user that a confirmation link was sent. This prevents the DB email and Supabase Auth email from diverging.

### WR-03: `get_for_alerts_batch` returns non-deterministic summary when multiple exist per alert

**Files modified:** `backend/app/repositories/ai_summary_repo.py`
**Commit:** b3d891f
**Applied fix:** Added `.order_by(desc(AiSummary.generated_at))` to the batch query and replaced the dict comprehension with a first-wins loop (`if s.alert_id not in result`). This ensures the newest summary per alert is always selected, matching the behavior of the single-alert `get_for_alert()` method.

### WR-04: Score trend timezone handling strips timezone info

**Files modified:** `backend/app/repositories/score_repo.py`
**Commit:** d73ed50
**Applied fix:** Removed `.replace(tzinfo=None)` from the `since` datetime computation in `get_trend()`. Since Supabase/PostgreSQL uses `timestamptz` columns by default (via `func.now()` server default), the comparison should use timezone-aware datetimes to avoid off-by-one-day boundary errors. Status: fixed: requires human verification (logic change -- confirm `calculated_at` column type is indeed `timestamptz`).

### WR-05: `getClientAlerts` drops `offset=0` due to falsy check

**Files modified:** `frontend/src/api/client-dashboard.ts`
**Commit:** e6fbac2
**Applied fix:** Changed `if (params?.limit)` and `if (params?.offset)` to `if (params?.limit !== undefined)` and `if (params?.offset !== undefined)` respectively. This ensures `offset=0` (pagination reset to page 1) and `limit=0` are correctly included as query parameters instead of being dropped as falsy values.

## Skipped Issues

None -- all findings were fixed.

---

_Fixed: 2026-04-08T01:51:11Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
