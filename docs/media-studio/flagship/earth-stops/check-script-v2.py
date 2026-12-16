#!/usr/bin/env python3
"""Count and audit script-v2.md. Run: python3 -I check-script-v2.py   (from this folder)
Counts spoken words (tags and headings excluded), tagged sentences by class, and
verifies every F-/P- id and A2.n item used in a tag exists in sources.md and
that no UNVERIFIED tag remains."""
import re, sys
body = open('script-v2.md', encoding='utf-8').read()
body = body[body.index('\n## HOOK'):]
body = body.split('\n## Count block')[0]
src = open('sources.md', encoding='utf-8').read()
rows = {m.group(1): m.group(2) for m in re.finditer(r'^\| ((?:F|P)-\d+(?:\.\d+)?) \|.*?\| (opened|search-excerpt|not found) \|', src, re.M)}
a2 = set(re.findall(r'^A2\.(\d+)\b', src, re.M))
sent_re = re.compile(r'([^\[\]]+?)\s*\[([^\]]+)\]')
words = 0; classes = {}; problems = []; tagged = []
for line in body.split('\n'):
    if not line.strip() or line.startswith('#'): continue
    pos = 0
    for m in sent_re.finditer(line):
        text, tag = m.group(1).strip(), m.group(2)
        words += len(text.split())
        parts = [p.strip() for p in tag.split(',')]
        cls = parts[-1]
        classes[cls] = classes.get(cls, 0) + 1
        tagged.append((text, tag))
        if 'UNVERIFIED' in tag: problems.append('UNVERIFIED: ' + text)
        if cls not in ('S', 'D', 'P', 'M', 'meta'): problems.append('no class: ' + text)
        for p in parts[:-1]:
            if p.startswith(('F-', 'P-')):
                if rows.get(p) != 'opened': problems.append(f'{p} not an opened row: {text[:50]}')
            elif p.startswith('A2.'):
                if p[3:] not in a2: problems.append(f'{p} missing in sources.md: {text[:50]}')
            else: problems.append(f'bad id {p}: {text[:50]}')
        if cls == 'meta' and len(parts) > 1: problems.append('meta with ids: ' + text[:50])
        if cls in 'SDPM' and cls != 'meta' and len(parts) < 2: problems.append('class without id: ' + text[:50])
        pos = m.end()
    if line[pos:].strip(): problems.append('untagged text: ' + line[pos:].strip()[:60])
fact = sum(v for k, v in classes.items() if k != 'meta')
print(f"spoken words: {words}")
print(f"tagged sentences: {len(tagged)}; factual: {fact}; meta: {classes.get('meta',0)}")
print("factual by class: " + ", ".join(f"{k} {classes.get(k,0)}" for k in 'SDPM'))
hook = body.split('## BEAT 1')[0]
hook = '\n'.join(l for l in hook.split('\n') if not l.startswith('#'))
hw = sum(len(m.group(1).split()) for m in sent_re.finditer(hook))
print(f"hook words (first 15 s, at 150 wpm = 37 words): {hw}")
print("minutes at 150 wpm: %.1f" % (words / 150))
print("problems: " + ("none" if not problems else ""))
for p in problems: print("  -", p)
sys.exit(1 if problems else 0)
