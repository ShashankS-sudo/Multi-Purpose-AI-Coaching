#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PG_DATA="${ROOT_DIR}/.pgdata"
PG_SOCK="${ROOT_DIR}/.pids/pgsock"
LOG_DIR="${ROOT_DIR}/.logs"
PID_DIR="${ROOT_DIR}/.pids"
PG_PORT="${PG_PORT:-5433}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"

mkdir -p "${LOG_DIR}" "${PID_DIR}"

if [ ! -f "${ROOT_DIR}/backend/.env" ]; then
  cat > "${ROOT_DIR}/backend/.env" <<EOF
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:${PG_PORT}/vidhwan?sslmode=disable
DATABASE_URL_DIRECT=postgresql://postgres:postgres@127.0.0.1:${PG_PORT}/vidhwan?sslmode=disable
AUTH_SHA_SECRET=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
ONLINECOMPILER_API_KEY=
SARVAM_API_KEY=
EOF
  echo "[vidhwan] Created backend/.env for local PostgreSQL on port ${PG_PORT}."
fi

if [ ! -f "${PG_DATA}/PG_VERSION" ]; then
  echo "[vidhwan] Initializing PostgreSQL data directory at .pgdata ..."
  mkdir -p "${PG_SOCK}"
  initdb -D "${PG_DATA}" -U postgres --auth=trust --encoding=UTF8 --locale=C.UTF-8 >/dev/null
fi
mkdir -p "${PG_SOCK}"

if ! pg_isready -h 127.0.0.1 -p "${PG_PORT}" -q 2>/dev/null; then
  pg_ctl -D "${PG_DATA}" -l "${LOG_DIR}/postgres.log" -o "-p ${PG_PORT} -k ${PG_SOCK} -h 127.0.0.1" start
fi
psql -h 127.0.0.1 -p "${PG_PORT}" -U postgres -tc "SELECT 1 FROM pg_database WHERE datname = 'vidhwan'" | grep -q 1 || \
  createdb -h 127.0.0.1 -p "${PG_PORT}" -U postgres vidhwan

PY_BIN="${ROOT_DIR}/backend/.venv/bin/python"
UVICORN_BIN="${ROOT_DIR}/backend/.venv/bin/uvicorn"
if [ ! -x "${UVICORN_BIN}" ]; then
  echo "[vidhwan] Creating backend/.venv and installing dependencies..."
  python3 -m venv "${ROOT_DIR}/backend/.venv"
  "${PY_BIN}" -m pip install -r "${ROOT_DIR}/backend/requirements.txt"
fi

echo "[vidhwan] Starting FastAPI backend on http://127.0.0.1:${BACKEND_PORT} ..."
AUTO_SEED_ON_STARTUP=true "${UVICORN_BIN}" main:app --app-dir "${ROOT_DIR}/backend" --host 127.0.0.1 --port "${BACKEND_PORT}" \
  > "${LOG_DIR}/backend.log" 2>&1 &
echo $! > "${PID_DIR}/backend.pid"

if [ ! -d "${ROOT_DIR}/frontend/node_modules" ]; then
  echo "[vidhwan] Installing frontend dependencies..."
  npm --prefix "${ROOT_DIR}/frontend" install
fi

echo "[vidhwan] Starting Next.js app on http://127.0.0.1:${FRONTEND_PORT} ..."
BACKEND_API_BASE="http://127.0.0.1:${BACKEND_PORT}" NEXT_PUBLIC_API_BASE="" \
  npm --prefix "${ROOT_DIR}/frontend" run dev -- --hostname 127.0.0.1 --port "${FRONTEND_PORT}" \
  > "${LOG_DIR}/frontend.log" 2>&1 &
echo $! > "${PID_DIR}/frontend.pid"

cleanup() {
  echo ""
  echo "[vidhwan] Stopping frontend, backend, and PostgreSQL..."
  [ -f "${PID_DIR}/frontend.pid" ] && kill "$(cat "${PID_DIR}/frontend.pid")" 2>/dev/null || true
  [ -f "${PID_DIR}/backend.pid" ] && kill "$(cat "${PID_DIR}/backend.pid")" 2>/dev/null || true
  pg_ctl -D "${PG_DATA}" stop -m fast >/dev/null 2>&1 || true
  rm -f "${PID_DIR}/frontend.pid" "${PID_DIR}/backend.pid"
}

trap cleanup INT TERM

echo ""
echo "=============================================================="
echo " Vidhwan Platform is running!"
echo "  Web App (Frontend + Proxy): http://localhost:${FRONTEND_PORT}"
echo "  Backend API Docs:           http://127.0.0.1:${BACKEND_PORT}/docs"
echo "  PostgreSQL:                 127.0.0.1:${PG_PORT}/vidhwan"
echo " Press Ctrl+C to stop services (or run ./stop.sh)."
echo "=============================================================="

wait
