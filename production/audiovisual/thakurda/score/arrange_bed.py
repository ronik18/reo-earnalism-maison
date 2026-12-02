"""Arrange the eight ACE-Step cues (Bengali chamber palette, specs/music-film-01.json) into the one chapter bed for bundle-audio.

Cue i covers its stretch of the story (scene groups 1-3, 4-7, 8-10, 11-14, 15-17, 18-21, 22-24, 25-28, the spec's own split), placed on
the MEASURED scene boundaries of the imported narration (measured-timing.json), crossfaded into the next cue over XFADE_S (a long,
smooth transition, not a cut), levelled to one common loudness so the colour changes but the level does not jump, with the four
authored silences at the literary turns (1 s shoulders) and trailing silence so the bed outlasts the narration.
bundle-audio plays the bed from bed time 0 = narration time SHIFT (mix.INTRO_BED_AFTER_S - mix.BED_RELEASE_S = 2.5 s), as compose_bed.py.
No narration audio is read. No network. Usage:
  python3 arrange_bed.py <out_bed.wav> <cue1.wav> ... <cue8.wav>
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = ['/home/user/reo-earnalism-maison/skills/earnalism-audiovisual/software']
from eav import mix

SHIFT = mix.INTRO_BED_AFTER_S - mix.BED_RELEASE_S      # 2.5 s
XFADE_S = 4.0                                          # smooth transition between cues (mix.CROSSFADE_S is 1 s)
PAD_S = 40.0                                           # trailing silence: the bed must cover intro window + narration
TARGET_LUFS = -30.0                                    # every cue levelled to this before mixing (the bundle sets the bed's final level)
SHOULDER_S = 1.0
# the spec's split of the 28 scenes into eight cues (1-based first scene of each cue)
CUE_FIRST_SCENE = [1, 4, 8, 11, 15, 18, 22, 25]
# purposeful silences in NARRATION time (start, end): the chapter break, the turn, "I sat a long while in silence", the old man weeps
SILENCES = [(741.0, 744.7), (1277.0, 1321.2), (1484.6, 1488.3), (1578.0, 1583.0)]


def lufs(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    for line in reversed(out.splitlines()):
        if line.strip().startswith('I:'):
            return float(line.split()[1])
    raise SystemExit(f'could not measure {path}')


def gain_expr():
    """Product of the four silences' gates: 1 outside, 0 inside, linear shoulders of SHOULDER_S."""
    terms = []
    for a, b in SILENCES:
        a, b = a - SHIFT, b - SHIFT
        s = SHOULDER_S
        terms.append(f"if(lt(t,{a - s:.3f}),1,if(lt(t,{a:.3f}),({a:.3f}-t)/{s},if(lt(t,{b:.3f}),0,if(lt(t,{b + s:.3f}),(t-{b:.3f})/{s},1))))")
    return '*'.join(terms)


def main():
    out, cues = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
    if len(cues) != len(CUE_FIRST_SCENE):
        raise SystemExit(f'need {len(CUE_FIRST_SCENE)} cue files in order, got {len(cues)}')
    m = json.loads((HERE / 'measured-timing.json').read_text())
    N = m['narration_end_s']
    starts = {i: s['start'] for i, s in enumerate(m['scenes'], 1)}
    bounds = [max(0.0, starts[i] - SHIFT) for i in CUE_FIRST_SCENE]
    total = N - SHIFT + PAD_S
    gains = {}
    for c in cues:
        gains[c] = TARGET_LUFS - lufs(c)
        print(f'{c.name}: {lufs(c):.1f} LUFS -> gain {gains[c]:+.1f} dB')
    args, parts, labels = [], [], []
    for i, cue in enumerate(cues):
        end = bounds[i + 1] if i + 1 < len(bounds) else total
        last = i == len(cues) - 1
        xf = min(XFADE_S, (end - bounds[i]) / 2)
        length = end - bounds[i] + (0 if last else xf)
        args += ['-i', str(cue)]
        # a cue shorter than its stretch is extended by crossfading it into itself (a smooth seam, never a hard loop)
        parts.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[s{i}a][s{i}b]')
        f = (f'[s{i}a][s{i}b]acrossfade=d={XFADE_S:.3f}:c1=tri:c2=tri,volume={gains[cue]:.2f}dB,'
             f'atrim=0:{length:.3f},asetpts=PTS-STARTPTS')
        if i > 0:
            f += f',afade=t=in:d={min(XFADE_S, (bounds[i] - bounds[i - 1]) / 2):.3f}'
        if not last:
            f += f',afade=t=out:st={length - xf:.3f}:d={xf:.3f}'
        f += f',adelay={int(round(bounds[i] * 1000))}:all=1[a{i}]'
        parts.append(f)
        labels.append(f'[a{i}]')
    chain = (''.join(labels) + f'amix=inputs={len(cues)}:normalize=0:duration=longest,'
             f"volume=eval=frame:volume='{gain_expr()}',apad=whole_dur={total:.3f},atrim=0:{total:.3f}")
    parts.append(chain + '[o]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *args, '-filter_complex', ';'.join(parts), '-map', '[o]', '-ar', '48000', '-ac', '2',
                    '-c:a', 'pcm_s16le', str(out)], check=True)
    print('bed', out, 'bounds', [round(b, 1) for b in bounds], 'total', round(total, 1))


main()
