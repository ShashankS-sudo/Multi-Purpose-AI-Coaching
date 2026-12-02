#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PG_DATA="${ROOT_DIR}/.pgdata"
PID_DIR="${ROOT_DIR}/.pids"

[ -f "${PID_DIR}/frontend.pid" ] && kill "$(cat "${PID_DIR}/frontend.pid")" 2>/dev/null || true
[ -f "${PID_DIR}/backend.pid" ] && kill "$(cat "${PID_DIR}/backend.pid")" 2>/dev/null || true
[ -f "${PID_DIR}/tutor-engine.pid" ] && kill "$(cat "${PID_DIR}/tutor-engine.pid")" 2>/dev/null || true
rm -f "${PID_DIR}/frontend.pid" "${PID_DIR}/backend.pid" "${PID_DIR}/tutor-engine.pid"

if command -v pg_ctl >/dev/null 2>&1 && [ -f "${PG_DATA}/postmaster.pid" ]; then
  pg_ctl -D "${PG_DATA}" stop -m fast >/dev/null 2>&1 || true
fi

echo "[vidhwan] All local services stopped."
