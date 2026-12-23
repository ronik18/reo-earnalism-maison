#!/usr/bin/env bash
# Whole-site browser pass of the Thread and Tongues design on fresh local replicas. Loopback and local PostgreSQL only.
#   e2e/local/run-tt-pages.sh [work dir] [playwright arguments]
# Builds the client, makes two throwaway databases (the second with 120-character titles), seeds them
# (e2e/local/seed_tt_pages.py), serves each on 127.0.0.1 (8793 and 8794), runs e2e/local/tt-pages.spec.mjs, stops the
# servers and drops the databases. Screenshots and logs go to the work dir, which has to be outside the repository.
#   PY            the Python to use (default .venv/bin/python)
#   TT_PAGES_PG   the local server, user and password (default postgres://maison@127.0.0.1:55433)
set -euo pipefail
cd "$(dirname "$0")/../.."
WORK=$(realpath -m "${1:-$(mktemp -d)}")
shift || true
case "$WORK/" in "$PWD"/*) echo "the work dir has to be outside the repository" >&2; exit 2;; esac
PY=${PY:-.venv/bin/python}
PG=${TT_PAGES_PG:-postgres://maison@127.0.0.1:55433}
[[ "$PG" =~ ^postgres://[^@/]+@127\.0\.0\.1:[0-9]+$ ]] || { echo "local database only" >&2; exit 2; }
export MAISON_ENV=local MAISON_DESIGN=tt MAISON_FREE_ACCESS=true DJANGO_SETTINGS_MODULE=e2e.local.tt_settings
DATABASES=(maison_tt_pages maison_tt_pages_long)
PORTS=(8793 8794)
SERVERS=()
mkdir -p "$WORK"
rm -f "$WORK"/session-*.json

finish() {
  [ $? -eq 0 ] || echo "not everything passed; the logs are in $WORK" >&2
  for pid in "${SERVERS[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
  for name in "${DATABASES[@]}"; do psql "$PG/maison" -qc "drop database if exists $name" 2>/dev/null || true; done
}
trap finish EXIT

npm run build >"$WORK/build.log" 2>&1
for i in 0 1; do
  name=${DATABASES[$i]} port=${PORTS[$i]}
  psql "$PG/maison" -qc "drop database if exists $name" -c "create database $name" 2>/dev/null
  export DATABASE_URL="$PG/$name?sslmode=disable" TT_PAGES_WORK="$WORK/$name" PUBLIC_BASE_URL="http://127.0.0.1:$port"
  export CSRF_TRUSTED_ORIGINS="$PUBLIC_BASE_URL" TT_PAGES_SEED_OUT="$WORK/$name.json" TT_PAGES_LONG=$i
  mkdir -p "$TT_PAGES_WORK"
  $PY manage.py migrate --noinput >"$WORK/$name-migrate.log" 2>&1
  $PY manage.py shell -c "exec(open('e2e/local/seed_tt_pages.py').read())" >"$WORK/$name-seed.log" 2>&1
  $PY manage.py runserver "127.0.0.1:$port" --noreload --insecure >"$WORK/$name-server.log" 2>&1 &
  SERVERS+=($!)
done
for port in "${PORTS[@]}"; do
  for _ in $(seq 60); do curl -fs -o /dev/null "http://127.0.0.1:$port/api/v1/health/live" && break; sleep 0.5; done
done
TT_PAGES_WORK="$WORK" npx playwright test e2e/local/tt-pages.spec.mjs --trace off --workers 1 --reporter list --output "$WORK/results" "$@"
