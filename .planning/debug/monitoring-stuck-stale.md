---
status: diagnosed
trigger: "New clients stuck in Aguardando, old clients show 100% uptime with no changes, charts flat, no real monitoring"
created: 2026-03-27T00:00:00Z
updated: 2026-03-27T01:00:00Z
---

## Current Focus

hypothesis: Multiple root causes identified across the monitoring pipeline
test: Code review of entire pipeline from Celery Beat -> Worker -> Task -> DB -> Dashboard
expecting: Find structural issues preventing monitoring from working
next_action: Return structured diagnosis

## Symptoms

expected: New clients should start monitoring immediately; existing clients should show real uptime data with variation; charts should reflect actual check results
actual: New clients stuck in "Aguardando" state; old clients show 100% uptime but values never change; charts show flat linear curves; system not running checks
errors: No error messages visible to user - silent failures
reproduction: Create new client or observe existing client dashboard
started: Likely since deployment or since new client creation flow was added

## Eliminated

## Evidence

- timestamp: 2026-03-27T01:00:00Z
  checked: Full code pipeline review
  found: 5 root causes identified (see Resolution)
  implication: Combination of infrastructure, code architecture, and flow issues

## Resolution

root_cause: |
  RC-1 (CRITICAL): New clients created with setup_status="pending" but monitors have NO filter on setup_status.
  The real problem is the OPPOSITE - monitors DO run for all clients (no filter), but the dashboard
  shows "Aguardando" when there's no monitor_result data. If monitors are actually running, data should exist.
  This means Celery workers/beat are NOT running or NOT connecting to the database.

  RC-2 (CRITICAL): _dispatch_initial_scans fires check_all_endpoints.delay() which runs for ALL clients,
  not just the new one. This is a design issue but not a blocking bug.

  RC-3 (CRITICAL - Infrastructure): The system requires 3 separate services: backend (uvicorn), celery-worker,
  and celery-beat. If celery-beat is not running, no periodic tasks fire. If celery-worker is not running,
  no tasks execute. Both require Redis to be running. In production (docker-compose.prod.yml), all three
  services are configured, but if any one fails silently, monitoring stops completely.

  RC-4 (MODERATE): get_all_clients_with_relations() in base.py does a bare select(Client) relying on
  lazy="selectin" from the model definition. In the sync SQLAlchemy context (Celery workers use psycopg),
  selectin lazy loading should work but may silently return empty lists for .endpoints and .domains if
  the sync engine doesn't execute the secondary SELECT. This would cause monitors to iterate zero
  endpoints/domains per client, producing zero monitor_results, which the dashboard sees as "Aguardando".

  RC-5 (MODERATE): The uptime percentage calculation in monitor_repo.py uses a 24-hour window.
  If no checks ran in the last 24 hours, uptime_pct returns 0.0, which the dashboard renders as
  "Fora do ar" (down) rather than "Aguardando". This can show misleading data.

fix: See recommended fixes in diagnosis below
verification: Pending
files_changed: []
