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
TUTOR_ENGINE_PORT="${TUTOR_ENGINE_PORT:-8001}"

if [ -z "${TUTOR_ENGINE_DIR:-}" ]; then
  if [ -d "/data/Projects/tutorengine" ]; then
    TUTOR_ENGINE_DIR="/data/Projects/tutorengine"
  elif [ -d "${ROOT_DIR}/../tutorengine" ]; then
    TUTOR_ENGINE_DIR="$(cd "${ROOT_DIR}/../tutorengine" && pwd)"
  elif [ -d "${ROOT_DIR}/../../tutorengine" ]; then
    TUTOR_ENGINE_DIR="$(cd "${ROOT_DIR}/../../tutorengine" && pwd)"
  else
    TUTOR_ENGINE_DIR=""
  fi
fi

mkdir -p "${LOG_DIR}" "${PID_DIR}"

if [ ! -f "${ROOT_DIR}/backend/.env" ]; then
  cat > "${ROOT_DIR}/backend/.env" <<EOF
DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:${PG_PORT}/vidhwan?sslmode=disable
DATABASE_URL_DIRECT=postgresql://postgres:postgres@127.0.0.1:${PG_PORT}/vidhwan?sslmode=disable
AUTH_SHA_SECRET=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
TUTOR_ENGINE_URL=http://127.0.0.1:${TUTOR_ENGINE_PORT}
TUTOR_ENGINE_API_KEY=
TUTOR_ENGINE_AI_PROVIDER=auto
TUTOR_ENGINE_TIMEOUT_S=300
ONLINECOMPILER_API_KEY=
SARVAM_API_KEY=
EOF
  echo "[vidhwan] Created backend/.env for local PostgreSQL on port ${PG_PORT}."
fi

# Read effective TUTOR_ENGINE_URL from env or backend/.env
EFFECTIVE_TUTOR_URL="${TUTOR_ENGINE_URL:-}"
if [ -z "${EFFECTIVE_TUTOR_URL}" ] && [ -f "${ROOT_DIR}/backend/.env" ]; then
  EFFECTIVE_TUTOR_URL="$(grep -E '^TUTOR_ENGINE_URL=' "${ROOT_DIR}/backend/.env" | tail -1 | cut -d= -f2- | tr -d '\r' || true)"
fi
if [ -z "${EFFECTIVE_TUTOR_URL}" ]; then
  EFFECTIVE_TUTOR_URL="http://127.0.0.1:${TUTOR_ENGINE_PORT}"
fi

EFFECTIVE_TUTOR_KEY="${TUTOR_ENGINE_API_KEY:-}"
if [ -z "${EFFECTIVE_TUTOR_KEY}" ] && [ -f "${ROOT_DIR}/backend/.env" ]; then
  EFFECTIVE_TUTOR_KEY="$(grep -E '^TUTOR_ENGINE_API_KEY=' "${ROOT_DIR}/backend/.env" | tail -1 | cut -d= -f2- | tr -d '\r' || true)"
fi

# 1. Start PostgreSQL locally when host Postgres tools exist; otherwise expect Docker/Neon DATABASE_URL.
if command -v initdb >/dev/null 2>&1 && command -v pg_ctl >/dev/null 2>&1; then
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
else
  HAS_DB_URL="$(grep -E '^DATABASE_URL=' "${ROOT_DIR}/backend/.env" | tail -1 | cut -d= -f2- || true)"
  if [ -z "${HAS_DB_URL}" ]; then
    echo "[vidhwan] ERROR: Neither local PostgreSQL (initdb/pg_ctl) nor DATABASE_URL in backend/.env is configured."
    exit 1
  fi
  echo "[vidhwan] Host pg_ctl not found; using configured DATABASE_URL from backend/.env."
fi

# 2. Start standalone tutor-engine first if targeting localhost and not already running
STARTED_TUTOR="false"
if echo "${EFFECTIVE_TUTOR_URL}" | grep -qE '^https?://(127\.0\.0\.1|localhost)(:[0-9]+)?(/.*)?$'; then
  if curl -sf --noproxy '*' "${EFFECTIVE_TUTOR_URL%/}/api/health" >/dev/null 2>&1; then
    echo "[vidhwan] Tutor Engine already running at ${EFFECTIVE_TUTOR_URL}."
  elif [ -n "${TUTOR_ENGINE_DIR}" ] && [ -x "${TUTOR_ENGINE_DIR}/.venv/bin/python" ]; then
    echo "[vidhwan] Starting standalone Tutor Engine on http://127.0.0.1:${TUTOR_ENGINE_PORT} ..."
    (
      cd "${TUTOR_ENGINE_DIR}"
      APP_HOST=127.0.0.1 \
      APP_PORT="${TUTOR_ENGINE_PORT}" \
      SERVE_DEMO_UI=false \
      INTERNAL_API_KEY="${EFFECTIVE_TUTOR_KEY}" \
      "${TUTOR_ENGINE_DIR}/.venv/bin/python" -m app.main > "${LOG_DIR}/tutor-engine.log" 2>&1
    ) &
    echo $! > "${PID_DIR}/tutor-engine.pid"
    STARTED_TUTOR="true"
    for _ in $(seq 1 30); do
      if curl -sf --noproxy '*' "http://127.0.0.1:${TUTOR_ENGINE_PORT}/api/health" >/dev/null 2>&1; then
        break
      fi
      sleep 1
    done
  else
    echo "[vidhwan] Note: Tutor Engine directory/venv not found; backend will use configured direct LLM fallback."
  fi
else
  echo "[vidhwan] Using remote Tutor Engine at ${EFFECTIVE_TUTOR_URL}."
fi

# 3. Start Vidhwan FastAPI Backend
PY_BIN="${ROOT_DIR}/backend/.venv/bin/python"
UVICORN_BIN="${ROOT_DIR}/backend/.venv/bin/uvicorn"
if [ ! -x "${UVICORN_BIN}" ]; then
  echo "[vidhwan] Creating backend/.venv and installing dependencies..."
  python3 -m venv "${ROOT_DIR}/backend/.venv"
  "${PY_BIN}" -m pip install -r "${ROOT_DIR}/backend/requirements.txt"
fi

echo "[vidhwan] Starting FastAPI backend on http://127.0.0.1:${BACKEND_PORT} ..."
AUTO_SEED_ON_STARTUP=true TUTOR_ENGINE_URL="${EFFECTIVE_TUTOR_URL}" \
  "${UVICORN_BIN}" main:app --app-dir "${ROOT_DIR}/backend" --host 127.0.0.1 --port "${BACKEND_PORT}" \
  > "${LOG_DIR}/backend.log" 2>&1 &
echo $! > "${PID_DIR}/backend.pid"

# 4. Start Vidhwan Next.js Frontend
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
  echo "[vidhwan] Stopping frontend, backend, Tutor Engine, and PostgreSQL..."
  [ -f "${PID_DIR}/frontend.pid" ] && kill "$(cat "${PID_DIR}/frontend.pid")" 2>/dev/null || true
  [ -f "${PID_DIR}/backend.pid" ] && kill "$(cat "${PID_DIR}/backend.pid")" 2>/dev/null || true
  if [ "${STARTED_TUTOR}" = "true" ] && [ -f "${PID_DIR}/tutor-engine.pid" ]; then
    kill "$(cat "${PID_DIR}/tutor-engine.pid")" 2>/dev/null || true
  fi
  if command -v pg_ctl >/dev/null 2>&1 && [ -f "${PG_DATA}/postmaster.pid" ]; then
    pg_ctl -D "${PG_DATA}" stop -m fast >/dev/null 2>&1 || true
  fi
  rm -f "${PID_DIR}/frontend.pid" "${PID_DIR}/backend.pid" "${PID_DIR}/tutor-engine.pid"
}

trap cleanup INT TERM

echo ""
echo "=============================================================="
echo " Vidhwan Platform is running!"
echo "  Web App (Frontend + Proxy): http://localhost:${FRONTEND_PORT}"
echo "  Backend API Docs:           http://127.0.0.1:${BACKEND_PORT}/docs"
echo "  Tutor Engine (AI/Speech):   ${EFFECTIVE_TUTOR_URL}"
echo "  PostgreSQL port:            ${PG_PORT}"
echo " Press Ctrl+C to stop services (or run ./stop.sh)."
echo "=============================================================="

wait
