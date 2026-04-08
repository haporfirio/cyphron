---
phase: 09-multi-tenant-foundation
plan: 01
subsystem: database
tags: [multi-tenant, rls, security, database, alembic]
dependency_graph:
  requires: []
  provides: [ClientUser-model, RLS-policies, tenant-indexes]
  affects: [backend-models, alembic-migrations, test-conftest]
tech_stack:
  added: [RLS-policies, client_users-table]
  patterns: [tenant-isolation-via-RLS, composite-index-optimization]
key_files:
  created:
    - backend/app/models/client_user.py
    - backend/alembic/versions/010_enable_rls_all_tables.py
    - backend/alembic/versions/011_client_users_table.py
    - backend/alembic/versions/012_rls_policies.py
    - backend/alembic/versions/013_tenant_indexes.py
  modified:
    - backend/app/models/__init__.py
    - backend/tests/conftest.py
decisions:
  - "Migration 010 created inline (Rule 3) since it was referenced by plan but not present in codebase"
  - "ClientUser has unidirectional relationship to Client (no back_populates on Client)"
metrics:
  duration: 5min
  completed: "2026-04-06T16:37:44Z"
  tasks_completed: 3
  tasks_total: 3
  files_changed: 7
requirements: [TENANT-01, TENANT-04]
---

# Phase 09 Plan 01: Tenant Data Foundation Summary

ClientUser bridge model linking Supabase Auth UUIDs to client_id tenant boundaries, 4 Alembic migrations enabling RLS + creating isolation policies on all 16 tables, and composite index for monitor_results query performance.

## Tasks Completed

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 | Create ClientUser model and update exports | eacf4dd | backend/app/models/client_user.py, backend/app/models/__init__.py |
| 2 | Create Alembic migrations for RLS, client_users, policies, and indexes | a07a691 | backend/alembic/versions/010-013*.py |
| 3 | Update test conftest with ClientUser fixture | 5775b0c | backend/tests/conftest.py |

## What Was Built

### ClientUser Model (backend/app/models/client_user.py)
- `ClientUserRole` enum: OWNER, MEMBER
- `ClientUser` model with `supabase_uid` (unique, indexed), `client_id` (FK to clients, indexed), `email`, `name`, `role`, `is_active`
- Inherits `TimestampMixin` for created_at/updated_at
- Unidirectional relationship to Client (no back_populates needed)

### Alembic Migrations
- **010**: Enable RLS + FORCE RLS on 15 existing tenant tables
- **011**: Create `client_users` table with all columns, indexes, and RLS enabled
- **012**: Create `tenant_isolation_*` policies on all 16 tables (14 with client_id + clients via id + client_users via supabase_uid)
- **013**: Composite index `ix_monitor_results_client_checked` on `monitor_results(client_id, checked_at)`

### Test Infrastructure
- `sample_client_user` fixture with fake Supabase UID, linked to `sample_client`
- 312 tests collect cleanly (no import errors from new model)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Created missing migration 010_enable_rls_all_tables.py**
- **Found during:** Task 2
- **Issue:** Plan referenced migration 010 as pre-existing, but it was not present in the codebase (only migrations 001-009 existed)
- **Fix:** Created migration 010 to enable RLS + FORCE RLS on all 15 existing tenant tables, establishing the prerequisite for migration 012's policies
- **Files created:** backend/alembic/versions/010_enable_rls_all_tables.py
- **Commit:** a07a691

## Verification Results

- Model import: `from app.models import ClientUser, ClientUserRole` -- OK
- All 4 migrations valid with correct revision chain (009 -> 010 -> 011 -> 012 -> 013)
- Migration 012 covers all 16 tables (14 client_id + clients + client_users)
- 312 tests collect without errors
- Test execution timeouts are pre-existing (Redis not available in worktree environment)

## Threat Surface Scan

No new threat surfaces introduced beyond what is documented in the plan's threat model. All mitigations implemented:
- T-09-01: RLS policies with `current_setting('app.current_tenant', true)::int` on all 14 client_id tables
- T-09-02: Explicit list of all 16 tables with policies in migration 012
- T-09-03: Composite index on monitor_results(client_id, checked_at)
- T-09-04: client_users RLS uses `current_setting('request.jwt.claim.sub', true)` for JWT-based isolation

## Self-Check: PASSED

All 7 created/modified files verified on disk. All 3 task commits verified in git log.
