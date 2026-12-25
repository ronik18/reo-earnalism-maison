#!/bin/sh
# The release assembly of master V22 (version 7): mix 7, no unreviewed-clip override.
# Run take_rows.py once the three lanes have handed off; this script does not run it.
#   sh release_build.sh REVIEW.md [REVIEW.md ...]     (the independent reviews that accept the re-rendered clips)
# It refuses while any clip is still pending, so the override can never be used by this route.
cd /home/user/reo-earnalism-maison || exit 1
E=production/audiovisual/earth-stops
V=$E/master-v22
S="${EAV_SCRATCH:?set EAV_SCRATCH to a scratch folder holding work/watermark/emblem.png}"
PY="${EAV_PY:-python3}"
export PYTHONDONTWRITEBYTECODE=1
$PY -B $V/check_contract.py || exit 1        # the pinned contract must be frozen and must allow this revision
$PY -B $V/apply_verdicts.py accept "$@" || exit 1
$PY -B $V/take_rows.py --require || exit 1     # an unimported staging copy has no pending rows and must not pass
$PY -I -c "import json,sys; p=json.load(open('$V/inputs/picture-fixes.json'))['pending']; sys.exit('REFUSED: clips still pending a verdict: %s' % [r['shot'] for r in p] if p else 0)" || exit 1
mkdir -p $S/work
free=$(df --output=avail -k $S | tail -1)   # a full disk broke the 24 December build part way through (lessons, PI-0203)
[ "$free" -ge 3000000 ] || { echo "REFUSED: under 3 GB free for the build"; exit 1; }
M=$V/media/private-master-v22.mp4
R=$V/records/check-master-v22.json
stamp=$S/release.stamp
: > $stamp
$PY -B $V/run_master.py --work $S/work --build > $S/release-master.log 2>&1
rc=$?
[ "$rc" -eq 0 ] || { echo "REFUSED: build or release check failed, exit $rc; nothing was uploaded"; tail -20 $S/release-master.log; exit 1; }
$PY -B $V/take_rows.py --require --edl $V/edl/edl-v22-master.json || exit 1
grep -q "film-check assembly did not pass" $S/release-master.log && { echo "REFUSED: film-check assembly did not pass; nothing was uploaded"; exit 1; }
for f in $M $M.sidecar.json $V/media/private-master-v22.sidecar.json $R; do
  case $f in *.json) [ -f $f ] || continue ;; *) [ -f $f ] || { echo "REFUSED: no master"; exit 1; } ;; esac
  [ $f -nt $stamp ] || { echo "REFUSED: $(basename $f) is older than this build"; exit 1; }
done
$PY -I - $V/media $R <<'PYEOF' || exit 1
import json, sys
from pathlib import Path
side = [p for p in Path(sys.argv[1]).glob("private-master-v22*.sidecar.json")]
if not side or not all(json.loads(p.read_text()).get("release_master") is True for p in side):
    sys.exit("REFUSED: no sidecar that states this is a release master")
if not Path(sys.argv[2]).is_file():
    sys.exit("REFUSED: no technical check report")
PYEOF
if grep -q "NOT A RELEASE MASTER" $M.sidecar.json $V/media/private-master-v22.sidecar.json 2>/dev/null; then echo "REFUSED: the sidecar is labelled not a release master"; exit 1; fi
errs=$(ffmpeg -v error -nostdin -i $M -map 0:v -map 0:a -f null - 2>&1 | wc -l)
sum=$(sha256sum $M | cut -c1-64)
frames=$(ffprobe -v error -select_streams v -count_packets -show_entries stream=nb_read_packets -of csv=p=0 $M)
echo "sha256 $sum frames $frames decode_errors $errs bytes $(stat -c %s $M)" | tee $S/release.status
[ "$errs" -eq 0 ] && [ "$frames" = 13323 ] || { echo "REFUSED: decode errors or frame count; nothing was uploaded"; exit 1; }
# R-D4 is measured on this master itself: the build check's figure is a shot-plan tally (lesson LR-062)
$PY -B $V/measure_rd4.py $M --edl $V/edl/edl-v22-master.json --json $V/records/rd4-v22.json > $S/release-rd4.log 2>&1 \
  || { tail -8 $S/release-rd4.log; echo "REFUSED: the planet-share measure (R-D4) does not pass; nothing was uploaded"; exit 1; }
tail -2 $S/release-rd4.log | tee -a $S/release.status
PYTHONPATH=skills/earnalism-audiovisual/software $PY -m eav.cli media-push --root $E $V/media > $S/release-push.log 2>&1
push=$?
sed -E 's#(r2|s3)://[^ /]+#\1://<store>#g; s#[Bb]ucket[ =:"]+[^ ,"]+#bucket <hidden>#g' $S/release-push.log | tail -3 | tee -a $S/release.status
[ "$push" -eq 0 ] || { echo "REFUSED: the upload to private storage failed, exit $push"; exit 1; }
