#!/bin/sh
# Real server/browser only; never use client data. Fail if port 8080 is occupied.
set -eu
cd "$(dirname "$0")/.."
python3 - <<'PY'
import socket
with socket.socket() as s:
    s.bind(('127.0.0.1',8080))
PY
work=$(mktemp -d)
pid=''
stop_server() {
  if [ -n "$pid" ]; then kill "$pid" 2>/dev/null || :; wait "$pid" 2>/dev/null || :; pid=''; fi
}
cleanup() {
  stop_server
  rm -r -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP
start_server() {
  ENERGYTWIN_HOST=127.0.0.1 ENERGYTWIN_PORT=8080 ENERGYTWIN_DATA_DIR="$1" ENERGYTWIN_STATIC_DIR="$(pwd)/apps/web/dist" services/api/target/release/energy-twin-api >"$work/server.log" 2>&1 &
  pid=$!
  python3 - <<'PY'
import time, urllib.request
for _ in range(60):
    try:
        with urllib.request.urlopen('http://127.0.0.1:8080/ready',timeout=1) as r:
            if r.status == 200: break
    except OSError: pass
    time.sleep(.25)
else: raise SystemExit('Server failed readiness check')
PY
  kill -0 "$pid"
}
mkdir -m 700 "$work/live"
start_server "$work/live"
npm run test:e2e --prefix apps/web
# Capture logical content, not just row counts, before restart/restore.
python3 scripts/recovery_evidence.py capture "$work/live/energytwin.sqlite" "$work/expected.json"
python3 scripts/backup.py backup "$work/live/energytwin.sqlite" "$work/backup"
stop_server
start_server "$work/live"
verify() {
  python3 scripts/recovery_evidence.py verify "$1/energytwin.sqlite" "$work/expected.json"
}
verify "$work/live"
stop_server
python3 scripts/backup.py restore "$work/backup" "$work/restored"
start_server "$work/restored"
verify "$work/restored"
echo 'PASS: actual server restart and backup/restore study visibility and logical table digests'
