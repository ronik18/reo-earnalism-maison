"""VCSL editorial score bed for the title's one chapter unit (earnalism-video editorial_score.py, CC0 VCSL piano/harp).

Cues sit on the MEASURED scene boundaries of the imported narration (measured-timing.json). bundle-audio plays the
bed under the voice from bed time 0 = narration time SHIFT (see eav.mix.master_audiobook: under bed starts at
head_end - release = voice_start + INTRO_BED_AFTER_S - BED_RELEASE_S), so bed time = narration time - SHIFT.
No narration audio is read; speech intervals are timestamps only. Usage:
  python3 compose_bed.py <compose_dir> <final_bed.wav> [--test SECONDS]"""
import json, sys, subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = ['/home/user/reo-earnalism-maison/skills/earnalism-video/software',
                '/home/user/reo-earnalism-maison/skills/earnalism-audiovisual/software']
from eav import mix
import editorial_score

SHIFT = mix.INTRO_BED_AFTER_S - mix.BED_RELEASE_S   # 2.5 s
PAD_S = 40.0   # silence appended after the composed bed so it comfortably exceeds intro window + narration (2 Dec 2026: the opening no longer restarts the bed, so the bed must cover both)

# one cue kind per scene (editorial_score scene diagrams: harmony set + phrase), alternating colour; the literary turns
# are authored as silences below
KINDS = {1: 'sunlight', 2: 'orbit', 3: 'cycle', 4: 'sunlight', 5: 'phases', 6: 'orbit', 7: 'sunlight', 8: 'cycle',
         9: 'orbit', 10: 'phases', 11: 'sunlight', 12: 'orbit', 13: 'sunlight', 14: 'cycle', 15: 'orbit', 16: 'phases',
         17: 'sunlight', 18: 'cycle', 19: 'orbit', 20: 'cycle', 21: 'orbit', 22: 'sunlight', 23: 'cycle', 24: 'eclipse',
         25: 'orbit', 26: 'sunlight', 27: 'cycle', 28: 'sunlight'}
# purposeful silences, in NARRATION time (start, end, why); 1 s smooth shoulders are added by the composer
SILENCES = [
    (741.0, 744.7, 'chapter break: end of the first chapter and the heading of the second (f01s012/f01s013-001)'),
    (1277.0, 1321.2, 'the turn: he laughs, then sees Kusum weeping; her outburst (f01s023-002..004)'),
    (1484.6, 1488.3, '"I sat a long while in silence" (f01s027-002)'),
    (1578.0, 1583.0, 'the old man weeps (f01s028-004)'),
]


def main():
    comp_dir, final = Path(sys.argv[1]), Path(sys.argv[2])
    test = float(sys.argv[sys.argv.index('--test') + 1]) if '--test' in sys.argv else None
    m = json.loads((HERE / 'measured-timing.json').read_text())
    N = m['narration_end_s']
    scenes = []
    for i, s in enumerate(m['scenes'], 1):
        start = max(0.0, s['start'] - SHIFT)
        scenes.append({'start': round(start, 3), 'end': round(s['end'] - SHIFT, 3), 'diagram': KINDS[i], 'scene_id': s['scene_id']})
    speech = [(round(max(0.0, a - SHIFT), 3), round(b - SHIFT, 3)) for _, a, b in m['unit_intervals'] if b - SHIFT > 0]
    quiet = [(round(a - SHIFT, 3), round(b - SHIFT, 3)) for a, b, _ in SILENCES]
    # the composer places its closing D-open-ninth at seconds-5.4 and the harp tonic at seconds-3.2; the under bed ends
    # about 1 s before the narration end (bed time), so compose to N-1.2 and pad with silence to N+PAD_S-1.2 (>= N)
    seconds = round(N - 1.2, 3)
    if test:
        scenes = [s for s in scenes if s['end'] < test]
        speech = [x for x in speech if x[1] < test]
        quiet = [q for q in quiet if q[1] < test]
        seconds = test
    comp_dir.mkdir(parents=True, exist_ok=False)
    raw = comp_dir / 'composed.wav'
    prov = editorial_score.compose(raw, seconds, quiet_intervals=quiet, scenes=scenes, speech_intervals=speech)
    print('composed', raw, 'events', len(prov['events']), 'seconds', seconds)
    if test:
        return
    subprocess.run(['ffmpeg', '-v', 'error', '-n', '-i', str(raw), '-af', f'apad=pad_dur={PAD_S}', '-c:a', 'pcm_s16le', str(final)], check=True)
    print('final', final)


main()
