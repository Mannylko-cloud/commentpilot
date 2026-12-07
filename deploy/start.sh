#!/bin/sh
# Container entrypoint: migrate the database, start the API, then the dashboard.
# The host (Render) sends traffic to the dashboard; the dashboard proxies to the
# API over localhost, so only one port is public.
set -eu

cd /app
echo "[start] running migrations"
alembic upgrade head

echo "[start] starting API on 127.0.0.1:8000"
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
API_PID=$!

cleanup() {
  kill "$API_PID" 2>/dev/null || true
}
trap cleanup INT TERM

echo "[start] waiting for API health"
i=0
while [ "$i" -lt 60 ]; do
  if python3 - <<'PY' 2>/dev/null
import urllib.request
urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2).read()
PY
  then
    echo "[start] API is healthy"
    break
  fi
  i=$((i + 1))
  sleep 1
done

cd /web
echo "[start] starting dashboard on port ${PORT:-3000}"
exec node server.js
