#!/bin/sh
# The release assembly of master V17 (revision 2): mix 6, description v7, no unreviewed-clip override.
#   sh release_build.sh REVIEW.md [REVIEW.md ...]     (the independent reviews that accept the re-rendered clips)
# It refuses while any clip is still pending, so the override can never be used by this route.
cd /home/user/reo-earnalism-maison || exit 1
E=production/audiovisual/earth-stops
V=$E/master-v17
S="${EAV_SCRATCH:?set EAV_SCRATCH to a scratch folder holding work/watermark/emblem.png}"
PY="${EAV_PY:-python3}"
export PYTHONDONTWRITEBYTECODE=1
$PY -B $V/apply_verdicts.py accept "$@" || exit 1
$PY -I -c "import json,sys; p=json.load(open('$V/inputs/picture-fixes.json'))['pending']; sys.exit('REFUSED: clips still pending a verdict: %s' % [r['shot'] for r in p] if p else 0)" || exit 1
mkdir -p $S/work
free=$(df --output=avail -k $S | tail -1)   # a full disk broke the 24 December build part way through (lessons, PI-0203)
[ "$free" -ge 3000000 ] || { echo "REFUSED: under 3 GB free for the build"; exit 1; }
$PY -B $V/run_master.py --work $S/work --build > $S/release-master.log 2>&1
rc=$?
M=$V/media/private-master-v17.mp4
if grep -q "NOT A RELEASE MASTER" $M.sidecar.json $V/media/private-master-v17.sidecar.json 2>/dev/null; then echo "REFUSED: the sidecar is labelled not a release master"; exit 1; fi
[ -f $M ] || { echo "no master, exit $rc"; tail -20 $S/release-master.log; exit 1; }
errs=$(ffmpeg -v error -nostdin -i $M -map 0:v -map 0:a -f null - 2>&1 | wc -l)
sum=$(sha256sum $M | cut -c1-64)
frames=$(ffprobe -v error -select_streams v -count_packets -show_entries stream=nb_read_packets -of csv=p=0 $M)
echo "exit $rc sha256 $sum frames $frames decode_errors $errs bytes $(stat -c %s $M)" | tee $S/release.status
PYTHONPATH=skills/earnalism-audiovisual/software $PY -m eav.cli media-push --root $E $V/media 2>&1 | sed -E 's#(r2|s3)://[^ /]+#\1://<store>#g; s#[Bb]ucket[ =:"]+[^ ,"]+#bucket <hidden>#g' | tail -3 | tee -a $S/release.status
