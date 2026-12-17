#!/usr/bin/env python3
"""Count and audit script-v7-proposed.md. Run: python3 -I check-script-v7.py   (from this folder, or from the repository root
   as python3 docs/media-studio/flagship/earth-stops/check-script-v7.py; files are opened relative to this file).
   Add --block to print the count block that closes script-v7-proposed.md.

Checks (exit 1 if any fails):
  - every sentence ends in a tag [ids, class]; class in S, D, P, M, meta, unknown (no X, no UNVERIFIED)
  - every F-/P- id in a tag is a row of sources.md with read = opened; every A2.n exists in sources.md
  - every factual sentence (S, D, P, M) carries at least one id; meta and unknown sentences carry none
  - spoken words 1,300 to 1,400 (tags, headings and front matter excluded)
  - at most three sentences tagged [unknown]
  - the phrase family "we have not worked out / computed / simulated / checked / calculated" is absent
  - the stop begins within the first 75 spoken words (about 30 s at 150 wpm)
  - narration keeps one unit system: no "metres a second", "miles an hour", "mph", "m/s"
  - number audit: every digit group spoken appears in sources.md, and every spoken number word
    is covered by an entry of NUMWORDS (phrase -> register basis)
  - pass 6 (review-v4 L13): every digit group spoken in a sentence also appears in the text of the rows
    and A2 items that sentence cites (stricter than the register-wide audit above, which is kept)
  - pass 7 (review-v5 N7): a spoken number must match a whole number token, never part of another number:
    "12" does not match "12.37" or "127", and "27" does not match "2.27" or "127"; URLs and ISO fetch dates are
    stripped from the searched text first (the "12" of 2026-12-16 must not count). The audit is still a
    coarse filter: it searches the whole cited row (notes included), not only its value column.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def strip_noise(text):
    """Remove URLs and ISO dates (fetch stamps such as 2026-12-16) so their digits cannot satisfy a spoken number."""
    text = re.sub(r'https?://\S+', ' ', text)
    return re.sub(r'\b\d{4}-\d{2}-\d{2}\b', ' ', text)

def has_number(plain, corpus):
    """True if `plain` occurs in `corpus` as a whole number token (not inside a longer number or a decimal)."""
    return re.search(r'(?<![\d.])' + re.escape(plain) + r'(?!\d|\.\d)', corpus) is not None

body = open(os.path.join(HERE, 'script-v7-proposed.md'), encoding='utf-8').read()
body = body[body.index('\n## HOOK'):]
body = body.split('\n## Count block')[0]
src = open(os.path.join(HERE, 'sources.md'), encoding='utf-8').read()
src_nocomma = strip_noise(re.sub(r'(?<=\d),(?=\d)', '', src[src.index('\n## Register'):]))   # register and arithmetic only, not the status headers
rows = {m.group(1): m.group(2) for m in re.finditer(r'^\| ((?:F|P)-\d+(?:\.\d+)?) \|.*?\| (opened|search-excerpt|not found) \|', src, re.M)}
a2 = set(re.findall(r'^A2\.(\d+)\b', src, re.M))
sent_re = re.compile(r'([^\[\]]+?)\s*\[([^\]]+)\]')
CLASSES = ('S', 'D', 'P', 'M', 'meta', 'unknown')
NOID = ('meta', 'unknown')

words = 0; classes = {}; problems = []; tagged = []; words_before_case_one = None
spoken = []   # all narration text, in order
for line in body.split('\n'):
    if line.startswith('## CASE ONE') and words_before_case_one is None:
        words_before_case_one = words
    if not line.strip() or line.startswith('#'):
        continue
    pos = 0
    for m in sent_re.finditer(line):
        text, tag = m.group(1).strip(), m.group(2)
        words += len(text.split())
        parts = [p.strip() for p in tag.split(',')]
        cls = parts[-1]
        classes[cls] = classes.get(cls, 0) + 1
        tagged.append((text, tag)); spoken.append(text)
        if 'UNVERIFIED' in tag: problems.append('UNVERIFIED: ' + text)
        if cls not in CLASSES: problems.append('no valid class: ' + text)
        for p in parts[:-1]:
            if p.startswith(('F-', 'P-')):
                if rows.get(p) != 'opened': problems.append(f'{p} not an opened row: {text[:50]}')
            elif p.startswith('A2.'):
                if p[3:] not in a2: problems.append(f'{p} missing in sources.md: {text[:50]}')
            else: problems.append(f'bad id {p}: {text[:50]}')
        if cls in NOID and len(parts) > 1: problems.append(f'{cls} with ids: ' + text[:50])
        if cls in ('S', 'D', 'P', 'M') and len(parts) < 2: problems.append('class without id: ' + text[:50])
        pos = m.end()
    if line[pos:].strip(): problems.append('untagged text: ' + line[pos:].strip()[:60])

fact = sum(v for k, v in classes.items() if k not in NOID)
unknown = classes.get('unknown', 0)
alltext = ' '.join(spoken)
low = alltext.lower()

# word range, unknown cap, banned phrases, early stop, units
if not 1300 <= words <= 1400: problems.append(f'word count {words} outside 1,300 to 1,400')
if unknown > 3: problems.append(f'{unknown} sentences tagged [unknown]; at most 3 allowed')
ban = re.compile(r"\b(we|i) (have|has|had|haven't|hasn't) ?(not|n't|yet to) (yet )?(been )?(worked out|computed|simulated|checked|calculated|modelled|modeled)|"
                 r"\bwe (have not|haven't) (worked|computed|simulated|checked|calculated)|"
                 r"\bnot (yet )?(worked out|computed) by us\b|\bwe could not find\b|\bwe have not\b", re.I)
for m in ban.finditer(alltext): problems.append('banned phrase: ' + m.group(0))
if words_before_case_one is None: problems.append('no "## CASE ONE" heading')
elif words_before_case_one > 75: problems.append(f'stop starts after {words_before_case_one} words (> 75, about 30 s)')
for u in (r'metres? a second', r'metres? per second', r'miles? an hour', r'\bmph\b', r'\bm/s\b', r'km/h'):
    for m in re.finditer(u, low): problems.append('unit outside kilometres an hour: ' + m.group(0))

# number audit: digits
for m in re.finditer(r'\d[\d,]*(?:\.\d+)?', alltext):
    tok = m.group(0).rstrip(',')
    plain = tok.replace(',', '')
    if not has_number(plain, src_nocomma):
        problems.append('spoken number not in sources.md: ' + tok)

# number audit (pass 6): digits against the rows and A2 items each sentence cites
def cited_text(ids):
    out = []
    for i in ids:
        if i.startswith(('F-', 'P-')):
            m = re.search(r'^\| ' + re.escape(i) + r' \|.*$', src, re.M)
            if m: out.append(m.group(0))
        elif i.startswith('A2.'):
            n = i[3:]
            out += re.findall(r'^A2\.' + re.escape(n) + r'(?!\d)\b.*$', src, re.M)
    return strip_noise(re.sub(r'(?<=\d),(?=\d)', '', ' '.join(out)))
for text, tag in tagged:
    ids = [p.strip() for p in tag.split(',')][:-1]
    if not ids: continue
    corpus = cited_text(ids)
    for m in re.finditer(r'\d[\d,]*(?:\.\d+)?', text):
        plain = m.group(0).rstrip(',').replace(',', '')
        if not has_number(plain, corpus):
            problems.append(f'spoken number {plain} not in the rows it cites ({", ".join(ids)}): {text[:50]}')

# number audit: words. phrase -> register basis. Matches are removed, then any leftover number word is flagged,
# except the idiomatic uses listed in IDIOM.
NUMWORDS = [
    (r'forty-five degrees', 'A2.1 (45 deg)'),
    (r'more than four times', 'A2.1, A2.10 (4.65)'),
    (r'twenty-four times', 'A2.10 (24.05)'),
    (r'a third of a percent', 'A2.2 (0.347 %)'),
    (r'about twenty-one kilometres', 'A2.3 (21.385 km)'),
    (r'twenty-two of today.s hours', 'F-10.7, F-10.8 (22.27 h; 21.9 h at 620 Ma)'),
    (r'six hundred million years ago', 'F-10.7, F-10.8 (620 Ma, 0.620 Ga)'),
    (r'twenty-nine and a half', 'F-15.3 (29.53 d)'),
    (r'about twelve times as long', 'A2.13 (12.37)'),
    (r'about half the year', 'A2.12 (0.5)'),
    (r'the other half', 'A2.12'),
    (r'a little less than one degree', 'A2.14 (0.9856 deg/day; F-32)'),
    (r'once in about 27 days', 'F-15.3 (27.3217 d)'),
    (r'two bulges', 'F-21.2'),
    (r'ten to the twenty-ninth', 'F-27, A2.8 (2.14e29 J)'),
    (r'two milliseconds', 'F-23 (86,400.002 s)'),
    (r'two thousandths of a second', 'F-35 (1.78 ms/cy, first-hand), F-23.8 (1.78 ms/cy), F-23.3 (1.7), F-10.5'),
    (r'24-hour day', 'F-02.2 (24.0000 h)'),
    (r'half a year', 'A2.4, A2.12'),
    (r'only once a year', 'A2.4 (365.256 d)'),
    (r'a day would last a year', 'A2.4'),
    (r'once in 23 hours', 'A2.5'),
    (r'360 million years', 'A2.8 (3.61e8 yr)'),
]
IDIOM = [r'\bone (spot|turn|calculation|estimate|on the|of)\b', r'\bno one\b', r'\bone on the near side and one on the far\b',
         r'\bthree cases\b', r'\bcase (one|two|three)\b', r'\btwo kinds\b', r'\bone side\b', r'\bone (that|which)\b',
         r'\bthe other half\b', r'\bone and\b', r'\bone to one\b', r'\bmeet one\b', r'\bthird law\b']
rest = low
for pat, basis in NUMWORDS: rest = re.sub(pat, ' ', rest)
for pat in IDIOM: rest = re.sub(pat, ' ', rest)
for m in re.finditer(r'\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|hundred|thousand|million|billion|half|third|quarter|percent|dozen|double|twice)\b', rest):
    problems.append('spoken number word not covered in NUMWORDS: ' + rest[max(0, m.start() - 25):m.end() + 25].strip())

print(f"spoken words: {words}")
print(f"tagged sentences: {len(tagged)}; factual: {fact}; meta: {classes.get('meta',0)}; unknown: {unknown}")
print("factual by class: " + ", ".join(f"{k} {classes.get(k,0)}" for k in 'SDPM'))
print(f"words before case one begins: {words_before_case_one} (limit 75, about 30 s)")
hook = body.split('## THE QUESTION')[0]
hook = '\n'.join(l for l in hook.split('\n') if not l.startswith('#'))
hw = sum(len(m.group(1).split()) for m in sent_re.finditer(hook))
print(f"hook words (first 15 s, at 150 wpm = 37 words): {hw}")
print("minutes at 150 wpm: %.1f" % (words / 150))
print("problems: " + ("none" if not problems else ""))
for p in problems: print("  -", p)

if '--block' in sys.argv:
    print()
    print("## Count block (produced by `check-script-v7.py --block`; rerun it from this folder after any edit)\n")
    print(f"- Spoken words: {words:,} (required 1,300 to 1,400; {words/150:.1f} min at 150 words per minute, {int(words/150)}:{int(round((words/150-int(words/150))*60)):02d}). Hook: {hw} words. The stop begins after {words_before_case_one} words (about {words_before_case_one/2.5:.0f} s).")
    print(f"- Tagged sentences: {len(tagged)}; factual: {fact}; [meta] framing: {classes.get('meta',0)}; [unknown] not-modelled statements: {unknown} (cap 3).")
    print(f"- Factual sentences by class: S sourced {classes.get('S',0)}; D derived {classes.get('D',0)}; P principle {classes.get('P',0)}; M named model {classes.get('M',0)}; X unsupported 0 (an X sentence is cut, never kept).")
    print("- Checks passed by the script: every sentence ends in a tag; every `F-`/`P-` id in a tag is a row of `sources.md` with `read = opened`; every `A2.n` exists in `sources.md`; no `UNVERIFIED`; every factual sentence carries at least one id and a class letter; `[meta]` and `[unknown]` sentences carry no id; word range; at most three `[unknown]`; no \"we have not worked out / computed\" family; stop within 75 words; kilometres an hour only; every spoken digit group is a whole number token in `sources.md` and in the rows and A2 items its own sentence cites (not part of a longer number, URL or date), and every spoken number word is covered by the audited list in the script.")
sys.exit(1 if problems else 0)
