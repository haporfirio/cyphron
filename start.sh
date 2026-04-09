#!/bin/bash
# Cyphron - Start all services
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "[Cyphron] Subindo Docker (redis, celery)..."
cd "$ROOT" && docker compose up -d

echo "[Cyphron] Iniciando backend na porta 8080..."
cd "$ROOT/backend" && python -m uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload &
BACK_PID=$!

echo "[Cyphron] Iniciando frontend..."
cd "$ROOT/frontend" && npm run dev &
FRONT_PID=$!

echo ""
echo "========================================="
echo "  Backend:  http://localhost:8080"
echo "  Frontend: http://localhost:5173"
echo "========================================="
echo "  Ctrl+C para parar tudo"
echo ""

trap "kill $BACK_PID $FRONT_PID 2>/dev/null; docker compose -f $ROOT/docker-compose.yml stop; exit" INT TERM
wait
