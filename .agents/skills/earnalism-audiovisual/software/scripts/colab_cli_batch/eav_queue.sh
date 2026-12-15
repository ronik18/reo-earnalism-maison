#!/bin/bash
# usage: eav_queue.sh SESSION NB1 SHA1 [NB2 SHA2 ...]
# Runs Colab batch notebooks one after another on one A100 80 GB (the owner's Pro+ account holds one A100 at a time: a
# second request is refused with HTTP 412 "precondition failed", measured 14 Dec 2026).
# A GPU is requested only while the owner is active at this Mac (keyboard/mouse idle under 10 minutes), because every new
# VM needs the owner's Google Drive consent click. After a GPU arrives: a macOS notification and the consent page, an Enter
# at 100 s (the VM's own mount gives up after 120 s), the mount checked inside the VM, up to 8 tries (once the owner has
# approved, the next try mounts at once); if still not mounted the session is stopped (no idle GPU) and the queue waits
# for the owner again. Every session is always stopped at the end. Run it detached: nohup caffeinate -i bash eav_queue.sh ...
set -u
S="$1"; shift
D="$(cd "$(dirname "$0")" && pwd)"
export COLUMNS=200
idle() { ioreg -c IOHIDSystem | awk '/HIDIdleTime/ {print int($NF/1000000000); exit}'; }
log() { echo "$(date -u +%FT%TZ) $*"; }
trap 'colab stop -s "$S" >/dev/null 2>&1; log "queue exit, session $S stopped"' EXIT
while [ $# -ge 2 ]; do
  NB="$1"; SHA="$2"; shift 2
  log "BATCH $NB"
  done_batch=""
  while [ -z "$done_batch" ]; do
    if [ "$(idle)" -gt 600 ]; then sleep 60; continue; fi
    # 15 Dec 2026, owner: try an H100 (80 GB) when no A100 80 GB (high-mem shape) is free. A plain A100 is the 40 GB
    # card, too small for Qwen-Image bf16; the batch notebook refuses any GPU under 70 GB before it downloads anything.
    gpu=""
    if colab new -s "$S" --gpu A100 --high-mem; then gpu="A100"; else log "no A100 80 GB"; if colab new -s "$S" --gpu H100; then gpu="H100"; else log "no H100"; fi; fi
    if [ -z "$gpu" ]; then sleep 90; continue; fi
    log "ALLOCATED $gpu for $S"
    mounted=""
    # Process substitution, not a pipe, so the delayed Enter does not hold an idle GPU once the mount is done.
    for ((k=1; k<=8; k++)); do
      osascript -e "display notification \"Approve the newest Google Drive page in your browser\" with title \"Colab GPU ready: $S\" sound name \"Glass\"" >/dev/null 2>&1
      colab drivemount -s "$S" < <(sleep 100; echo)
      chk="$(colab exec -s "$S" -f "$D/mount_check.py" --timeout 60 2>&1)"
      if echo "$chk" | grep -q "MOUNTED" && ! echo "$chk" | grep -q "NOT_MOUNTED"; then mounted=1; break; fi
      log "drive mount try $k failed"
    done
    if [ -z "$mounted" ]; then colab stop -s "$S"; log "no consent: session stopped, waiting for the owner"; continue; fi
    log "DRIVE MOUNTED"
    colab exec -s "$S" -f "$D/eav_cli_batch.py" --timeout 0 --env "EAV_BATCH_NB=$NB" --env "EAV_BATCH_SHA=$SHA"
    log "EXEC EXIT $?"
    colab stop -s "$S"; log "session $S stopped"
    done_batch=1
  done
done
log "QUEUE FINISHED"
