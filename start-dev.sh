#!/usr/bin/env bash
#
# start-dev.sh — One-shot helper to bring up the Cyphron dev environment.
#
# Usage:
#   ./start-dev.sh          # normal start
#   ./start-dev.sh --check  # only run health checks, don't start anything
#
# What this script DOES:
#   1. Verifies Docker Desktop is running
#   2. Brings up redis + celery-worker + celery-beat via docker compose (-d)
#   3. Prints the exact commands to run the backend and frontend in 2 other
#      terminals (this script cannot spawn them portably on Windows + Git Bash)
#   4. Prints a Celery sanity check you can run after ~1 min to confirm the
#      monitors are ticking
#
# What this script does NOT do:
#   - Does not start uvicorn (backend) — must run in its own terminal
#   - Does not start vite (frontend) — must run in its own terminal
#   - Does not manage .env files
#
# Background context:
#   Without celery-worker + celery-beat running, monitors stop ticking and
#   the app looks "broken" in the dashboard even though backend and frontend
#   respond. This was discovered during Phase 14 HUMAN-UAT — see
#   .planning/phases/14-product-completeness/14-HUMAN-UAT.md gap "ops-docs".

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

CHECK_ONLY=false
if [[ "${1:-}" == "--check" ]]; then
  CHECK_ONLY=true
fi

echo ""
echo "================================================================"
echo "  Cyphron dev environment bootstrap"
echo "================================================================"
echo ""

# 1. Docker Desktop running?
if ! docker info >/dev/null 2>&1; then
  echo "✗ Docker is NOT running."
  echo "  Open Docker Desktop (tray icon) and wait for it to be 'Running',"
  echo "  then re-run this script."
  exit 1
fi
echo "✓ Docker daemon reachable"

# 2. docker compose services
if [[ "$CHECK_ONLY" == "false" ]]; then
  echo ""
  echo "Bringing up redis + celery-worker + celery-beat (detached)..."
  docker compose up -d redis celery-worker celery-beat
  echo ""
fi

# 3. Show current state
echo "Current container state:"
docker compose ps
echo ""

# 4. Instructions for the 2 manual terminals
if [[ "$CHECK_ONLY" == "false" ]]; then
  cat <<'EOF'
================================================================
  NEXT: open 2 more terminals and run these (one per terminal)
================================================================

TERMINAL 1 — backend (uvicorn on port 8080):
  cd backend
  uvicorn app.main:app --reload --port 8080

TERMINAL 2 — frontend (vite on port 5173):
  cd frontend
  npm run dev

Open in browser:
  Admin    : http://localhost:5173/admin/login
  Client   : http://localhost:5173/login
  Landing  : http://localhost:5173/

After ~1 minute, sanity-check Celery is ticking:
  cd backend && python check_monitors.py
  (uptime should be OK with age under 10 minutes)

If you see errors anywhere, check:
  docker compose logs -f celery-worker
  docker compose logs -f celery-beat

To stop everything later:
  docker compose down
================================================================
EOF
fi
