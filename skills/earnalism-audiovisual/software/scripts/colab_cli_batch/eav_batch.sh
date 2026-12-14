#!/bin/bash
# usage: eav_batch.sh SESSION BATCH_NOTEBOOK_PATH_ON_DRIVE SHA256 [TRIES] [GPU...]
# Runs on the owner's machine (colab CLI signed in). Asks Colab for each GPU in turn (default A100: 80 GB on the owner's
# Pro+ account, 14 Dec 2026; the batch GPU cell refuses a smaller card) every 90 s until one is assigned (TRIES rounds),
# mounts Drive (a browser consent page may open), runs the batch with eav_cli_batch.py, and ALWAYS stops the session.
# Launch detached so it outlives the shell:  nohup caffeinate -i /bin/bash eav_batch.sh ... > LOG 2>&1 &
set -u
S="$1"; NB="$2"; SHA="$3"; TRIES="${4:-80}"; shift 3; [ $# -gt 0 ] && shift
GPUS=("${@:-A100}")
D="$(cd "$(dirname "$0")" && pwd)"
export COLUMNS=200
got=""
for ((i=1; i<=TRIES; i++)); do
  for gpu in "${GPUS[@]}"; do
    if colab new -s "$S" --gpu "$gpu" --high-mem; then got="$gpu"; break 2; fi
    echo "$(date -u +%FT%TZ) round $i: no $gpu"
  done
  sleep 90
done
if [ -z "$got" ]; then echo "$(date -u +%FT%TZ) NO GPU after $TRIES rounds"; exit 3; fi
echo "$(date -u +%FT%TZ) ALLOCATED $got for $S"
trap 'colab stop -s "$S"; echo "$(date -u +%FT%TZ) session $S stopped"' EXIT
# Each new VM needs the owner's Google consent click (dfs_ephemeral): with no terminal the CLI reads stdin for "Enter after
# you have granted access", so stdin gets a delayed Enter (100 s: the VM's own mount gives up at 120 s) instead of /dev/null, which went on before any click and
# failed propagation with HTTP 400 (14 Dec 2026). drivemount exits 0 even then, so the mount is checked from inside the VM,
# and retried up to 8 times with a macOS notification each time.
mounted=""
for ((k=1; k<=8; k++)); do
  osascript -e "display notification \"Approve the Google Drive page in your browser within 4 minutes\" with title \"Colab A100 ready: $S\" sound name \"Glass\"" >/dev/null 2>&1
  colab drivemount -s "$S" < <(sleep 100; echo)
  chk="$(colab exec -s "$S" -f "$D/mount_check.py" --timeout 60 2>&1)"
  if echo "$chk" | grep -q "MOUNTED" && ! echo "$chk" | grep -q "NOT_MOUNTED"; then mounted=1; break; fi
  echo "$(date -u +%FT%TZ) drive mount try $k failed"
done
if [ -z "$mounted" ]; then echo "$(date -u +%FT%TZ) DRIVE NOT MOUNTED after 8 tries"; exit 4; fi
echo "$(date -u +%FT%TZ) DRIVE MOUNTED"
colab exec -s "$S" -f "$D/eav_cli_batch.py" --timeout 0 --env "EAV_BATCH_NB=$NB" --env "EAV_BATCH_SHA=$SHA"
echo "$(date -u +%FT%TZ) EXEC EXIT $?"
