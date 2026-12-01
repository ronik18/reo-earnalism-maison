#!/usr/bin/env bash
# Play story browser acceptance on a fresh local replica (plan Task 11). Loopback and local PostgreSQL only.
#   e2e/local/run-play-story.sh [work dir]
# Builds the client, collects static, recreates the local database maison_play_story_t11 on 127.0.0.1:55433, seeds it
# (e2e/local/seed_play_story.py), starts two servers on 127.0.0.1 (8791, and 8792 with trusted territory BR), runs
# e2e/local/play-story.spec.mjs (which writes the evidence and screenshots) and stops the servers.
set -euo pipefail
cd "$(dirname "$0")/../.."
WORK=${1:-$(mktemp -d)}
DB=maison_play_story_t11
PY=.venv/bin/python
export MAISON_ENV=local
export DATABASE_URL="postgres://maison@127.0.0.1:55433/${DB}?sslmode=disable"
export MAISON_AUDIO=true MAISON_VIDEO=true MAISON_VIDEO_PROVIDER=r2 MAISON_FREE_ACCESS=false
export CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8791,http://127.0.0.1:8792
case "$DATABASE_URL" in postgres://maison@127.0.0.1:55433/*) ;; *) echo "local database only" >&2; exit 2;; esac

npm run build >"$WORK/build.log" 2>&1
$PY manage.py collectstatic --noinput >"$WORK/collectstatic.log" 2>&1
psql -h 127.0.0.1 -p 55433 -U maison -d maison -qc "drop database if exists ${DB}" -c "create database ${DB}"
$PY manage.py migrate --noinput >"$WORK/migrate.log" 2>&1
PUBLIC_BASE_URL=http://127.0.0.1:8791 PLAY_STORY_SEED_OUT="$WORK/seed.json" \
  $PY manage.py shell -c "exec(open('e2e/local/seed_play_story.py').read())" >"$WORK/seed.log" 2>&1

PUBLIC_BASE_URL=http://127.0.0.1:8791 $PY manage.py runserver 127.0.0.1:8791 --noreload --insecure >"$WORK/server.log" 2>&1 &
MAIN=$!
PUBLIC_BASE_URL=http://127.0.0.1:8792 DJANGO_SETTINGS_MODULE=e2e.local.br_settings \
  $PY manage.py runserver 127.0.0.1:8792 --noreload --insecure >"$WORK/server-br.log" 2>&1 &
BR=$!
trap 'kill $MAIN $BR 2>/dev/null || true' EXIT
for port in 8791 8792; do
  for _ in $(seq 60); do curl -fs -o /dev/null "http://127.0.0.1:${port}/api/v1/health/live" && break; sleep 0.5; done
done
PLAY_STORY_SEED="$WORK/seed.json" PLAY_STORY_CODE="$(git rev-parse HEAD)" node e2e/local/play-story.spec.mjs 2>&1 | tee "$WORK/run.log"
