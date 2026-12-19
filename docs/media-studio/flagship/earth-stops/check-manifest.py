#!/usr/bin/env python3
"""Check direction-manifest-v4.md against script-v7.md.  Run:  python3 -I check-manifest.py
(from this folder, or from the repository root as python3 docs/media-studio/flagship/earth-stops/check-manifest.py;
files are opened relative to this file).  Standard library only.  Exit code 0 = every check passed, 1 = at least one failed.

What it reads: the tables of direction-manifest-v4.md (everything above the section 'Self-check') and script-v7.md.
What it checks and prints:
  - shot count and numbering; every one of the 75 sentences covered exactly once, in order, no gap or overlap, shots may split a
    sentence only at word ranges (S29:1-9); total spoken words (must be 1,393); each shot's words equal its span's words
  - durations: 0.4 s a word at 150 wpm and 60/140 s a word at 140 wpm, plus the stated pauses, plus the 4.5 s end card; the printed
    start and end times; master length at 150 and at 140 (R-D3: 8:00 to 10:00); the pace that gives exactly 10:00
  - R-D4 as written in the contract: a shot counts only when the rendered planet fills at least a third of the frame area and overlay
    panels cover less than half of the visible planet; the Counts column must follow from the Fill and Cover columns; counted share
    of the picture seconds must be at least 35 per cent at 150 wpm; shot fill may not be below the fill of the plate or clip it uses
  - still, moving, vector and card seconds; newly rendered moving seconds (clips table, cap 45 s); clip frame arithmetic and frame
    ranges used by the shots
  - R-D1: longest stretch without a real change (highlights, pulses and holds, marked ~, do not count; camera moves and card
    backgrounds are not counted either; a MOVING shot is continuous motion), must be at most 6.0 s at 150 and at 140
  - longest stretch in one visual mode and longest run with no rendered planet on screen (limit 40 s at both rates)
  - the still-plate rule: no STILL plate with a visible cloud layer under a sentence whose words say air or sea moves or today's
    Earth is seen turning (MOTION_SENTENCES below is this checker's own list)
  - references R01 to R06 each have a host shot that is a counted plate shot; R04 has a moving global host and a still global host
  - no generative lane, templates T1 to T9 only, one of four case tags on every shot
  - every number token in the on-screen text and cues appears in the on-screen numbers table or in the script
  - the ending: the last picture before the end card is a MOVING shot and 'not at a standstill' is on screen 3.0 s or more before the card
  - every review finding is mapped in the findings table
Nothing is weakened to pass: a failed check prints a line and is listed under 'problems'.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, 'direction-manifest-v4.md')
SCRIPT = os.path.join(HERE, 'script-v7.md')

problems = []
def bad(msg): problems.append(msg)

# ---------------------------------------------------------------- script
body = open(SCRIPT, encoding='utf-8').read()
body = body[body.index('\n## HOOK'):].split('\n## Count block')[0]
sent_re = re.compile(r'([^\[\]]+?)\s*\[([^\]]+)\]')
SENTS = []
for line in body.split('\n'):
    if not line.strip() or line.startswith('#'):
        continue
    for m in sent_re.finditer(line):
        SENTS.append(m.group(1).strip())
SWORDS = [s.split() for s in SENTS]
SCRIPT_TEXT = ' '.join(SENTS)

# ---------------------------------------------------------------- manifest tables
md = open(MANIFEST, encoding='utf-8').read()
md = md.split('\n## Self-check')[0]
LINES = md.split('\n')

def table(prefix):
    for i, l in enumerate(LINES):
        if l.startswith(prefix):
            head = [c.strip() for c in l.strip().strip('|').split('|')]
            rows = []
            j = i + 2
            while j < len(LINES) and LINES[j].startswith('|'):
                cells = [c.strip() for c in LINES[j].strip().strip('|').split('|')]
                if len(cells) != len(head):
                    bad(f'table "{prefix[:25]}": row with {len(cells)} cells, expected {len(head)}: {LINES[j][:60]}')
                else:
                    rows.append(dict(zip(head, cells)))
                j += 1
            return rows
    bad(f'table not found: {prefix}')
    return []

def tsec(s):
    m = re.fullmatch(r'(\d+):(\d+(?:\.\d+)?)', s.strip())
    return int(m.group(1)) * 60 + float(m.group(2))
def fmt(t):
    t = round(t + 1e-9, 1); m = int(t // 60)
    return f'{m}:{t - 60 * m:04.1f}'

T1 = table('| Shot | Span |')
T2 = table('| Shot | Template |')
PLATES = {r['Plate']: r for r in table('| Plate | Kind |')}
CLIPS = {r['Clip']: r for r in table('| Clip | Length (s) |')}
USES = table('| Shot | Clip | Seconds in the clip |')
BASIS = {int(r['Shot']): r for r in table('| Shot | Plate or clip | Fill (%) | Cover (%) |')}
REFS = {r['Ref']: r for r in table('| Ref | Subject | Host shots |')}
FIND = {r['Finding']: r for r in table('| Finding | Handled in v4 |')}
NUMS = table('| On screen | Row |')
PAUSE_ROWS = table('| Pause | After sentence |')

N = len(T1)
print(f'shots: {N}')

# ---------------------------------------------------------------- numbering and spans
ptr_s, ptr_w = 1, 1
shots = []
word_total = 0
splits = []
for i, r in enumerate(T1):
    n = int(r['Shot'])
    if n != i + 1:
        bad(f'shot numbering: row {i + 1} has number {n}')
    span = r['Span']
    w_expected = 0
    if span == '-':
        sents = []
    else:
        m = re.fullmatch(r'S(\d+)(?:-S(\d+))?', span)
        m2 = re.fullmatch(r'S(\d+):(\d+)-(\d+)', span)
        if m:
            a = int(m.group(1)); b = int(m.group(2) or m.group(1))
            if ptr_w != 1 or ptr_s != a:
                bad(f'shot {n:02d}: span {span} starts at S{ptr_s:02d} word {ptr_w}, not at the start of S{a:02d}')
            w_expected = sum(len(SWORDS[k - 1]) for k in range(a, b + 1))
            ptr_s, ptr_w = b + 1, 1
            sents = list(range(a, b + 1))
        elif m2:
            s_ = int(m2.group(1)); fw = int(m2.group(2)); lw = int(m2.group(3))
            if ptr_s != s_ or ptr_w != fw:
                bad(f'shot {n:02d}: span {span} starts at S{ptr_s:02d} word {ptr_w}')
            w_expected = lw - fw + 1
            if lw == len(SWORDS[s_ - 1]):
                ptr_s, ptr_w = s_ + 1, 1
            else:
                ptr_s, ptr_w = s_, lw + 1
                if s_ not in splits: splits.append(s_)
            sents = [s_]
        else:
            bad(f'shot {n:02d}: cannot read span {span}')
            sents = []
    w = int(r['Words'])
    if w != w_expected:
        bad(f'shot {n:02d}: Words {w} but span {span} has {w_expected}')
    word_total += w
    shots.append(dict(n=n, r=r, span=span, w=w, sents=sents, pause=float(r['Pause (s)']), card=(span == '-')))
if ptr_s != len(SENTS) + 1 or ptr_w != 1:
    bad(f'spans stop at S{ptr_s:02d} word {ptr_w}, script has {len(SENTS)} sentences')
script_words = sum(len(x) for x in SWORDS)
if word_total != script_words or word_total != 1393:
    bad(f'word total {word_total}, script {script_words}, required 1393')
print(f'sentences: {len(SENTS)} in script, each covered exactly once and in order: {not any("span" in p or "starts at" in p for p in problems)}; '
      f'word stream {word_total} = {script_words} (required 1393); splits inside a sentence: {sorted(splits)}')

# ---------------------------------------------------------------- timing
t150 = 0.0; t140 = 0.0
for s in shots:
    r = s['r']
    d150 = 0.4 * s['w'] + s['pause'] + (4.5 if s['card'] else 0)
    d140 = s['w'] * 60 / 140.0 + s['pause'] + (4.5 if s['card'] else 0)
    s.update(d150=d150, d140=d140, s150=t150, e150=t150 + d150, s140=t140, e140=t140 + d140)
    if abs(float(r['Dur 150 (s)']) - d150) > 0.051:
        bad(f'shot {s["n"]:02d}: Dur 150 {r["Dur 150 (s)"]} but rule gives {d150:.2f}')
    for col, val in (('Start 150', t150), ('End 150', t150 + d150), ('Start 140', t140), ('End 140', t140 + d140)):
        if abs(tsec(r[col]) - val) > 0.061:
            bad(f'shot {s["n"]:02d}: {col} {r[col]} but computed {fmt(val)}')
    t150 += d150; t140 += d140
M150, M140 = t150, t140
SP150 = 0.4 * word_total; SP140 = word_total * 60 / 140.0
PAUSES = sum(s['pause'] for s in shots)
print(f'shots: {N}; shot durations sum to {M150:.1f} s; master {M150:.1f} s ({fmt(M150)}) at 150 wpm, inside 8:00 to 10:00: {480 <= M150 <= 600}')
print(f'master at 140 wpm: {M140:.1f} s ({fmt(M140)}); inside 8:00 to 10:00: {480 <= M140 <= 600}'
      + ('' if M140 <= 600 else f'; over ten minutes by {M140 - 600:.1f} s'))
need = 600 - PAUSES - 4.5
pace = word_total * 60 / need
print(f'speech {SP150:.1f} s at 150 and {SP140:.1f} s at 140; pauses {PAUSES:.1f} s; end card 4.5 s; pace for exactly 10:00: {pace:.2f} wpm '
      f'(speech alone at 140 plus the end card: {fmt(SP140 + 4.5)})')
if not (480 <= M150 <= 600): bad(f'R-D3 at 150 wpm: master {fmt(M150)} outside 8:00 to 10:00')
if M140 < 480: bad(f'R-D3 at 140 wpm: master {fmt(M140)} under 8:00')
if M140 > 600: bad(f'R-D3 at 140 wpm: master {fmt(M140)} is over 10:00 by {M140 - 600:.1f} s (cannot be closed on paper: the speech alone plus the end card is {fmt(SP140 + 4.5)}; needs a pace of {pace:.1f} wpm or faster, or an owner cut)')

# pauses
psum = sum(float(r['Seconds']) for r in PAUSE_ROWS if re.fullmatch(r'P\d+', r['Pause']))
npause = sum(1 for s in shots if s['pause'] > 0)
if abs(psum - PAUSES) > 0.01: bad(f'pauses table sums to {psum}, shot column to {PAUSES}')
if PAUSES < 12.0: bad(f'pauses {PAUSES} s under the 12.0 s floor')
print(f'pauses: {PAUSES:.1f} s in {npause} pauses (need 12.0)')

# ---------------------------------------------------------------- lanes, modes, tags, templates
TAGS = {'Case 1: the ground stops', 'Case 2: a slow fade', 'Case 3: no spin left', 'Today'}
rows2 = {}
for r in T2:
    rows2[int(r['Shot'])] = r
if sorted(rows2) != list(range(1, N + 1)): bad('table 2 does not hold one row per shot')
for s in shots:
    n = s['n']; r = s['r']; r2 = rows2.get(n)
    if r['Lane'] not in ('earth-scene', 'manim', 'title-card'): bad(f'shot {n:02d}: lane {r["Lane"]} (no generative shot allowed)')
    if r['Mode'] not in ('P', 'V', 'C'): bad(f'shot {n:02d}: mode {r["Mode"]}')
    if (r['Mode'] == 'P') != (r['Lane'] == 'earth-scene'): bad(f'shot {n:02d}: mode {r["Mode"]} and lane {r["Lane"]} disagree')
    if r2:
        if r2['Case tag'] not in TAGS: bad(f'shot {n:02d}: case tag "{r2["Case tag"]}"')
        for t in re.findall(r'T(\d+)', r2['Template']):
            if not 1 <= int(t) <= 9: bad(f'shot {n:02d}: template T{t}')
        if re.search(r'generat|T10|Map', r2['Template']): bad(f'shot {n:02d}: template {r2["Template"]}')
print('lanes: only earth-scene, manim and title-card (no generative shot); case tags: every shot has exactly one of the four tags' if not any('case tag' in p or 'lane' in p for p in problems) else 'lanes or tags: see problems')

# ---------------------------------------------------------------- plate conditions (R-D4)
def fnum(x): return float(x)
plate_fill = {k: fnum(v['Frame fill (%)']) for k, v in PLATES.items()}
clip_fill = {k: fnum(v['Frame fill (%)']) for k, v in CLIPS.items()}
allfill = dict(plate_fill); allfill.update(clip_fill)
counted = []; noncounted = []
for s in shots:
    r = s['r']; n = s['n']
    if r['Mode'] == 'P':
        fl = fnum(r['Fill (%)']); cv = fnum(r['Cover (%)'])
        ids = re.findall(r'(?:PL|MV)-\d+', r['Plate or clip'])
        if not ids: bad(f'shot {n:02d}: plate shot without a plate or clip')
        for i_ in ids:
            if i_ not in allfill: bad(f'shot {n:02d}: unknown plate or clip {i_}')
        if ids and all(i_ in allfill for i_ in ids):
            floor = min(allfill[i_] for i_ in ids)
            if fl < floor - 0.051: bad(f'shot {n:02d}: fill {fl} is below the fill of {ids} ({floor})')
        should = 'yes' if (fl >= 100.0 / 3 and cv < 50) else 'no'
        if r['Counts'] != should: bad(f'shot {n:02d}: Counts says {r["Counts"]} but fill {fl} and cover {cv} give {should}')
        b = BASIS.get(n)
        if not b: bad(f'shot {n:02d}: no row in the fill and cover basis table')
        elif (b['Fill (%)'], b['Cover (%)'], b['Counts']) != (r['Fill (%)'], r['Cover (%)'], r['Counts']):
            bad(f'shot {n:02d}: basis table and table 1 disagree on fill, cover or counts')
        (counted if should == 'yes' else noncounted).append(s)
        s['planet'] = True
    else:
        s['planet'] = False
        if r['Counts'] != '-' or r['Fill (%)'] != '-': bad(f'shot {n:02d}: non-plate shot has fill or counts')
cs150 = sum(s['d150'] for s in counted); cs140 = sum(s['d140'] for s in counted)
share150 = cs150 / M150 * 100; share140 = cs140 / M140 * 100
plate_all = sum(s['d150'] for s in shots if s['planet'])
print(f'plate share (R-D4 as written): counted {cs150:.1f} s of {M150:.1f} s = {share150:.1f}% at 150 wpm (need 35.0%, i.e. {0.35 * M150:.1f} s; margin {cs150 - 0.35 * M150:.1f} s); '
      f'{share140:.1f}% at 140 wpm; all plate shots {plate_all:.1f} s = {plate_all / M150 * 100:.1f}%')
print('plate shots that do not count: ' + (', '.join(f'{s["n"]:02d} ({s["r"]["Fill (%)"]}% fill, {s["r"]["Cover (%)"]}% cover, {s["d150"]:.1f} s)' for s in noncounted) or 'none'))
if share150 < 35.0: bad(f'R-D4: counted plate share {share150:.1f}% at 150 wpm is under 35%')
if share140 < 35.0: bad(f'R-D4: counted plate share {share140:.1f}% at 140 wpm is under 35%')

# ---------------------------------------------------------------- kinds and clips
def rng(cell):
    return [(m.group(1), float(m.group(2)), float(m.group(3))) for m in re.finditer(r'(MV-\d+) ([\d.]+)-([\d.]+)', cell)]
mov = still = vec = card = 0.0
for s in shots:
    r = s['r']; k = r['Plate kind']
    rg = rng(r['Plate or clip'])
    if r['Mode'] == 'V': vec += s['d150']
    elif r['Mode'] == 'C': card += s['d150']
    elif k == 'MOVING':
        mov += s['d150']
        if len(rg) != 1: bad(f'shot {s["n"]:02d}: MOVING shot needs exactly one clip range, has {len(rg)}')
        else:
            if abs((rg[0][2] - rg[0][1]) - s['d150']) > 0.051: bad(f'shot {s["n"]:02d}: clip range {rg[0][2] - rg[0][1]:.1f} s but duration {s["d150"]:.1f} s')
            if rg[0][0] not in CLIPS: bad(f'shot {s["n"]:02d}: unknown clip {rg[0][0]}')
    elif k == 'STILL':
        still += s['d150']
        if rg: bad(f'shot {s["n"]:02d}: STILL shot with a clip range')
    else:
        bad(f'shot {s["n"]:02d}: plate kind {k}')
newly = 0.0
for c, row in CLIPS.items():
    ln = float(row['Length (s)']); newly += ln
    if int(row['Frames at 24 fps']) != int(round(ln * 24)): bad(f'{c}: frames {row["Frames at 24 fps"]} but {ln} s x 24 = {ln * 24:.1f}')
    ends = [b for s in shots for (cc, a, b) in rng(s['r']['Plate or clip']) if cc == c]
    if ends and abs(max(ends) - ln) > 0.051: bad(f'{c}: length {ln} s but the last frame used is at {max(ends)} s')
    own = sorted((float(u['Seconds in the clip'].split('-')[0]), float(u['Seconds in the clip'].split('-')[1])) for u in USES if u['Clip'] == c and u['Own or reuse'] == 'rendered')
    pos = 0.0
    for a, b in own:
        if abs(a - pos) > 0.051: bad(f'{c}: rendered ranges are not contiguous at {a}')
        pos = b
    if own and abs(pos - ln) > 0.051: bad(f'{c}: rendered ranges end at {pos}, clip is {ln} s')
    for u in USES:
        if u['Clip'] == c:
            a, b = (float(x) for x in u['Seconds in the clip'].split('-'))
            if b > ln + 0.051: bad(f'{c}: shot {u["Shot"]} uses seconds up to {b}, clip is {ln} s')
            fa, fb = int(round(a * 24)) + 1, int(round(b * 24))
            if u['Frames'] != f'{fa}-{fb}': bad(f'{c} shot {u["Shot"]}: frames {u["Frames"]}, expected {fa}-{fb}')
for s in shots:
    if s['r']['Plate kind'] == 'MOVING':
        hit = [u for u in USES if int(u['Shot']) == s['n']]
        cc, a, b = rng(s['r']['Plate or clip'])[0]
        if not hit or hit[0]['Clip'] != cc or hit[0]['Seconds in the clip'] != f'{a:.1f}-{b:.1f}':
            bad(f'shot {s["n"]:02d}: not in the frame-use table with the same range')
reused = sum(s['d150'] for s in shots if any(int(u['Shot']) == s['n'] and u['Own or reuse'] == 'reuse' for u in USES))
print(f'seconds at 150: still plate {still:.1f}, moving plate {mov:.1f} (of which reused frames {reused:.1f}), vector {vec:.1f}, card {card:.1f}; total {still + mov + vec + card:.1f}')
print(f'newly rendered moving seconds: {newly:.1f} (cap 45.0); clips: ' + ', '.join(f'{c} {CLIPS[c]["Length (s)"]} s = {CLIPS[c]["Frames at 24 fps"]} frames' for c in CLIPS)
      + f'; frames in all {sum(int(CLIPS[c]["Frames at 24 fps"]) for c in CLIPS)}')
if newly > 45.0 + 1e-9: bad(f'newly rendered moving seconds {newly:.1f} over the 45 s cap')

# ---------------------------------------------------------------- R-D1
def cues(r2, dur150, dur140, moving):
    out = []
    for q in [x.strip() for x in r2['Changes (offset s [anchor] what)'].split(';') if x.strip()]:
        m = re.fullmatch(r'([\d.]+) \[([^\]]*)\] (.*)', q)
        if not m:
            bad(f'shot {r2["Shot"]}: cannot read cue "{q[:50]}"'); continue
        o = float(m.group(1)); anchor = m.group(2); txt = m.group(3)
        out.append((o, anchor, txt, txt.startswith('~')))
    return out
worst150 = (0.0, 0); worst140 = (0.0, 0); ncue = 0; nhl = 0
for s in shots:
    n = s['n']; r2 = rows2.get(n)
    if not r2: continue
    cs = cues(r2, s['d150'], s['d140'], s['r']['Plate kind'] == 'MOVING')
    ncue += len(cs); nhl += sum(1 for c in cs if c[3])
    last = -1
    for o, a, t, h in cs:
        if o + 1e-9 < last: bad(f'shot {n:02d}: cue offsets not in order at {o}')
        last = o
        if o > s['d150'] + 0.051: bad(f'shot {n:02d}: cue at {o} s after the shot end {s["d150"]:.1f}')
    if s['r']['Plate kind'] == 'MOVING':
        continue   # the clip's own motion is continuous change
    real150 = sorted([0.0] + [o for o, a, t, h in cs if not h] + [s['d150']])
    k = s['d140'] / 1.0
    real140 = sorted([0.0] + [(o if a == 't' else o * 150.0 / 140.0) for o, a, t, h in cs if not h] + [s['d140']])
    g150 = max(b - a for a, b in zip(real150, real150[1:]))
    g140 = max(b - a for a, b in zip(real140, real140[1:]))
    if g150 > worst150[0]: worst150 = (g150, n)
    if g140 > worst140[0]: worst140 = (g140, n)
    if g150 > 6.0 + 1e-9: bad(f'R-D1: shot {n:02d} has {g150:.1f} s without a counted change at 150 wpm')
    if g140 > 6.0 + 1e-9: bad(f'R-D1: shot {n:02d} has {g140:.1f} s without a counted change at 140 wpm')
print(f'cues: {ncue} ({nhl} highlights, pulses or holds, not counted); longest stretch without a real change (limit 6.0 s): '
      f'{worst150[0]:.1f} s at 150 (shot {worst150[1]:02d}), {worst140[0]:.1f} s at 140 (shot {worst140[1]:02d}); MOVING shots are continuous motion and are not measured')

# ---------------------------------------------------------------- pacing
def runs(pred, key):
    best = (0.0, 0, 0); i = 0
    while i < N:
        if pred(shots[i]):
            j = i
            while j + 1 < N and pred(shots[j + 1]): j += 1
            tot = sum(x[key] for x in shots[i:j + 1])
            if tot > best[0]: best = (tot, shots[i]['n'], shots[j]['n'])
            i = j + 1
        else: i += 1
    return best
modes = {}
for key in ('d150', 'd140'):
    modes[key] = 0.0
    for i in range(N):
        j = i
        while j + 1 < N and shots[j + 1]['r']['Mode'] == shots[i]['r']['Mode']: j += 1
        modes[key] = max(modes[key], sum(x[key] for x in shots[i:j + 1]))
np150 = runs(lambda s: not s['planet'], 'd150'); np140 = runs(lambda s: not s['planet'], 'd140')
nc150 = runs(lambda s: s not in counted, 'd150'); nc140 = runs(lambda s: s not in counted, 'd140')
print(f'longest stretch in one visual mode: {modes["d150"]:.1f} s at 150, {modes["d140"]:.1f} s at 140 (limit 40)')
print(f'longest run with no rendered planet: {np150[0]:.1f} s at 150 (shots {np150[1]:02d} to {np150[2]:02d}), {np140[0]:.1f} s at 140 (shots {np140[1]:02d} to {np140[2]:02d}) (limit 40)')
print(f'longest run with no counted plate shot: {nc150[0]:.1f} s at 150 (shots {nc150[1]:02d} to {nc150[2]:02d}), {nc140[0]:.1f} s at 140 (printed, no limit)')
for key, rate in (('d150', 150), ('d140', 140)):
    if modes[key] > 40.0 + 1e-9: bad(f'visual-mode stretch {modes[key]:.1f} s at {rate} wpm is over 40 s')
for v, rate in ((np150, 150), (np140, 140)):
    if v[0] > 40.0 + 1e-9: bad(f'run with no rendered planet {v[0]:.1f} s at {rate} wpm (shots {v[1]:02d} to {v[2]:02d}) is over 40 s')

# ---------------------------------------------------------------- still-plate rule
MOTION_SENTENCES = {1, 2, 3, 6, 7, 8, 9, 11, 15, 16, 23, 26, 30, 39, 41, 44, 45, 53, 54, 55, 56, 57, 70, 71, 72, 73, 74, 75}
viol = []; checked = 0
for s in shots:
    r = s['r']
    if r['Plate kind'] != 'STILL': continue
    ids = re.findall(r'PL-\d+', r['Plate or clip'])
    cloudy = [i_ for i_ in ids if PLATES.get(i_, {}).get('Cloud layer', 'none').strip().lower() != 'none']
    if not cloudy: continue
    checked += 1
    hit = sorted(set(s['sents']) & MOTION_SENTENCES)
    if hit:
        viol.append(s['n'])
        bad(f'still-plate rule: shot {s["n"]:02d} is a STILL plate with a cloud layer ({", ".join(cloudy)}) under motion sentences ' + ', '.join(f'S{x:02d}' for x in hit))
moving_cloud = [s['n'] for s in shots if s['r']['Plate kind'] == 'MOVING']
print(f'still-plate rule: {checked} STILL shots carry a cloud layer, none of them under a sentence in the motion list ({len(MOTION_SENTENCES)} sentences): {not viol}; moving shots: ' + ', '.join(f'{x:02d}' for x in moving_cloud))

# ---------------------------------------------------------------- references
hostmsg = []
for ref in ('R01', 'R02', 'R03', 'R04', 'R05', 'R06'):
    row = REFS.get(ref)
    if not row: bad(f'reference {ref}: no row'); continue
    hosts = [int(x) for x in re.findall(r'\d+', row['Host shots'])]
    if not hosts: bad(f'reference {ref}: no host shot'); continue
    ok = []
    plate_id = row['Plate'].split()[0]
    for h in hosts:
        if h < 1 or h > N: bad(f'reference {ref}: host shot {h} does not exist'); continue
        s = shots[h - 1]
        if s['r']['Mode'] != 'P' or s['r']['Counts'] != 'yes': bad(f'reference {ref}: host shot {h:02d} is not a counted plate shot')
        else: ok.append(h)
        if plate_id not in s['r']['Plate or clip'] and not (ref == 'R01' and 'MV-3' in s['r']['Plate or clip']) and not (ref == 'R04' and ('MV-3' in s['r']['Plate or clip'] or 'PL-1' in s['r']['Plate or clip'])):
            bad(f'reference {ref}: host shot {h:02d} does not use {plate_id}')
    if ref == 'R04':
        gl = row['Global'].strip().lower() == 'yes'
        mv = [h for h in hosts if shots[h - 1]['r']['Plate kind'] == 'MOVING' and 'MV-3' in shots[h - 1]['r']['Plate or clip']]
        st = [h for h in hosts if shots[h - 1]['r']['Plate kind'] == 'STILL' and 'PL-1' in shots[h - 1]['r']['Plate or clip']]
        if not gl or not mv or not st: bad('reference R04: needs a global flag, a moving full-disc host (MV-3) and a still full-disc host (PL-1)')
        supp = [int(x) for x in re.findall(r'\d+', row['Supplementary'])]
        if set(supp) & set(hosts): bad('reference R04: supplementary host listed as a host')
    hostmsg.append(f'{ref} {",".join(f"{h:02d}" for h in ok)} ({sum(shots[h - 1]["d150"] for h in ok):.1f} s)')
print('references R01 to R06 exposed on counted plate shots: ' + '; '.join(hostmsg))

# ---------------------------------------------------------------- numbers (R-A2)
def strip_noise(t):
    t = re.sub(r'\bshots? [\d ,and]+', ' ', t)
    t = re.sub(r'\b(?:MV|PL|T|S|F|P|A1|A2)[-.]?\d+(?:\.\d+)?\b', ' ', t)
    return t
def tokens(t):
    t = strip_noise(t)
    return [x.rstrip('.').replace(',', '') for x in re.findall(r'\d[\d,]*(?:\.\d+)?', t)]
def has_number(plain, corpus):
    return re.search(r'(?<![\d.])' + re.escape(plain) + r'(?!\d|\.\d)', corpus) is not None
nums_text = ' '.join(r['On screen'] + ' ' + r['Row'] for r in NUMS).replace('^', ' ')
nums_text = re.sub(r'(?<=\d),(?=\d)', '', nums_text)
scr = re.sub(r'(?<=\d),(?=\d)', '', SCRIPT_TEXT)
uncovered = []
total_tokens = 0
for s in shots:
    r2 = rows2.get(s['n'])
    if not r2: continue
    txt = r2['On-screen content and text'] + ' ' + ' '.join(re.sub(r'^[\d.]+ \[[^\]]*\] ', '', q.strip()) for q in r2['Changes (offset s [anchor] what)'].split(';'))
    for tk in tokens(txt):
        total_tokens += 1
        if not (has_number(tk, nums_text) or has_number(tk, scr)):
            uncovered.append((s['n'], tk))
for n_, tk in uncovered:
    bad(f'R-A2: shot {n_:02d} shows the number {tk}, which is not in the on-screen numbers table or the script')
print(f'on-screen numbers: {total_tokens} number tokens in the on-screen text and cues, uncovered by the numbers table or the script: {len(uncovered)}')

# ---------------------------------------------------------------- ending
last = shots[-1]; before = shots[-2]
if not (last['card'] and last['r']['Lane'] == 'title-card'): bad('the last shot is not the end card')
if before['r']['Plate kind'] != 'MOVING': bad(f'the last picture before the end card (shot {before["n"]:02d}) is not a MOVING shot')
cs = cues(rows2[before['n']], before['d150'], before['d140'], True)
ns = [c for c in cs if 'not at a standstill' in c[2]]
if not ns: bad('no cue puts "not at a standstill" on screen in the last shot before the end card')
else:
    o = ns[0][0]
    lead150 = before['d150'] - o; lead140 = before['d140'] - o * 150.0 / 140.0
    if lead150 < 3.0 - 1e-9 or lead140 < 3.0 - 1e-9: bad(f'"not at a standstill" is on screen only {lead150:.1f} s (150) or {lead140:.1f} s (140) before the end card; need 3.0 s')
    print(f'ending: last picture before the end card is shot {before["n"]:02d} (MOVING); "not at a standstill" is on screen {lead150:.1f} s at 150 and {lead140:.1f} s at 140 before the end card (need 3.0)')

# ---------------------------------------------------------------- findings
need_f = ['N-%d' % i for i in range(1, 18)] + ['2-03', '2-07', '2-13', '2-14']
missing = [f for f in need_f if f not in FIND]
for f in missing: bad(f'finding {f} is not mapped in the findings table')
print(f'review findings mapped: {len(need_f) - len(missing)} of {len(need_f)}')

# ---------------------------------------------------------------- result
print('problems: ' + ('none' if not problems else f'{len(problems)}'))
for p in problems:
    print('  - ' + p)
sys.exit(1 if problems else 0)
