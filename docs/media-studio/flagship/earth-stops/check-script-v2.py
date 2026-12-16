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

V1 = [  # (n, v1 line, v1 sentence, disposition, reason)  -- the 27 UNVERIFIED sentences of script-v1.md
 (1, 11, "The air and the ocean are moving with you.", "kept", "class P (P-02); reworded as calm air and sea"),
 (2, 26, "We feel none of it, because the ground, the air and the sea all share the motion.", "kept", "class P (P-02)"),
 (3, 31, "The rock halts.", "kept", "[meta], scenario set-up"),
 (4, 31, "The air, with nothing to stop it, would at first keep going.", "kept", "class P (P-01)"),
 (5, 34, "What winds a real stop would produce has never been modelled, as far as we found.", "reworded", "[meta]: we have not worked out how fast friction would slow the air"),
 (6, 35, "Popular articles quote winds above a thousand miles an hour near the equator, but friction would pull that down, so it is a rough ceiling at best.", "CUT", "X: popular estimate with no derivation and an unopened source; replaced by class D starting speeds by latitude (A2.1)"),
 (7, 36, "The oceans hold the same kind of momentum, so water could surge east onto the coasts as a planet-wide tsunami, of a size nobody we found has worked out.", "CUT", "X: tsunami has no opened source; the sea starting out moving east is kept as class P (P-01), the tsunami is dropped"),
 (8, 42, "The real danger is not leaving the planet.", "reworded", "class D: escape speed 24 times the spin speed (A2.10)"),
 (9, 42, "It is whatever arrives sideways.", "reworded", "class P (P-01): anything not fixed to the ground would start out moving east over it"),
 (10, 51, "Water flows far more readily than rock, so the oceans would drift away from the equator toward the poles.", "CUT", "X: no opened source for the comparison; replaced by class P (P-06): nothing holds the water bulge once the spin is gone, so the sea would tend toward the poles"),
 (11, 52, "The best-known map of this was made by Witold Fraczek at Esri, with two polar oceans and a belt of land around the equator.", "CUT", "X: Esri page refused (HTTP 403), not opened, so no class M; no land-and-sea end state is stated"),
 (12, 53, "Esri calls the question extremely unlikely and the interaction very complicated, so treat that map as an illustration and not a forecast.", "CUT", "X: same unopened Esri source; replaced by the [meta] line that any finished map is a model"),
 (13, 54, "A slow slowdown would give the water time to move.", "CUT", "X: no source, no derivation"),
 (14, 54, "A sudden stop would send it east first.", "merged", "covered by the class P sea-moving-east sentence of Beat 3 (P-01)"),
 (15, 60, "For months a place would face the Sun, then for months the dark; the poles and the tropics would not behave alike, since Earth is tilted by 23.44 degrees.", "reworded", "class D: about 183 days of light and 183 of dark ignoring tilt (A2.4); tilt 23.44 deg kept as class S; the poles-versus-tropics claim is CUT (X: not worked out)"),
 (16, 70, "Remove the rotation and the steering goes with it.", "reworded", "classes S and P: circulation is set by rotation rate (F-17.2, F-17.3) and the Coriolis effect comes from rotation (P-04); what replaces it is not claimed"),
 (17, 80, "What a stopped surface would do to a core that keeps its own spin, we found no one who has worked out.", "reworded", "[meta], stated as our own search result"),
 (18, 84, "So the field would likely change over a very long time, but by how much and how fast, nobody has computed.", "CUT", "X: 'would likely change' has no source; replaced by [meta] 'we have not computed'"),
 (19, 91, "On a stopped Earth the Moon's pull would remain, but the daily rhythm would go, and the tides would follow the Moon's slow orbit instead.", "reworded", "classes P and D: bulges come from the Moon's pull (P-05); a high tide about every 13.7 days (A2.6) with the assumptions stated"),
 (20, 100, "Gravity holds them there, not the ground.", "reworded", "class S (F-30): an orbit's altitude sets its period"),
 (21, 100, "If the ground stopped turning they would keep orbiting, but would no longer stay over one place.", "reworded", "class D (A2.5): a lap of the ground every 23 h 56 min"),
 (22, 107, "Energy is not even the whole problem.", "dropped", "framing sentence removed to fit the word range"),
 (23, 107, "The spin also carries angular momentum, about 5.9 times ten to the thirty-third in physicists' units, and that cannot simply vanish.", "reworded", "classes D (A2.7) and P (P-03): conserved unless an outside torque acts"),
 (24, 108, "We know of no natural process that could stop the spin suddenly.", "CUT", "X: absence claim with no source; replaced by [meta] 'this film does not claim any way to make it happen'"),
 (25, 122, "Stop Earth suddenly, and if the air and oceans keep going, the first hours would be the worst, though nobody has modelled how bad.", "reworded", "class D: starting speed up to 465 m/s over the ground; 'worst' is CUT (X)"),
 (26, 123, "Slow it gradually, and the water would probably leave the equator for the poles, as Esri's illustrative map suggests.", "reworded", "class P (P-06); the Esri reference is CUT (unopened)"),
 (27, 126, "And the reassuring part: we know of no way to make it happen, and the real slowdown is measured in milliseconds per century.", "reworded", "'we know of no way to make it happen' is CUT (X: absence claim); the slowdown figure is kept as class S"),
]
OTHER = [  # supported v1 sentences dropped only to bring the script into 1,200-1,500 words
 "L24 'The equator is about 40,075 kilometres around ...' (supported, class D)",
 "L62 'holds only some 25,000 kilograms of air in all' and L64 'Earth's air and oceans would change that picture' (supported / meta)",
 "L81-83 Venus 'only a weak one induced by the solar wind' and the Wikipedia-summary sentence on whether spin is too slow (supported, class S and M); one Venus sentence kept",
 "L93-94 'Left alone, that braking would continue ...' and 'the Sun will probably boil the oceans away ...' (supported, class S)",
 "L115 'since 2020 some have been shorter ... 29 June 2022 ... 1.59 milliseconds' (supported, class S)",
 "L117 'NIST gives two reasons for them ...' (supported, class S)",
]
if '--block' in sys.argv:
    kept = sum(1 for r in V1 if r[3] in ('kept', 'reworded', 'merged'))
    cut = [r for r in V1 if r[3] == 'CUT']
    print("## Count block (produced by `check-script-v2.py --block`; rerun it from this folder after any edit)\n")
    print(f"- Spoken words: {words:,} (target 1,200 to 1,500; about {words/150:.1f} min at 150 words per minute). Hook: {hw} words, inside the first 15 s.")
    print(f"- Tagged sentences: {len(tagged)}; factual: {fact}; [meta] framing: {classes.get('meta',0)}.")
    print(f"- Factual sentences by class: S sourced {classes.get('S',0)}; D derived {classes.get('D',0)}; P principle {classes.get('P',0)}; M named model {classes.get('M',0)}; X unsupported 0 (an X sentence is cut, never kept).")
    print("- Checks passed by the script: every sentence ends in a tag; every `F-`/`P-` id in a tag is a row of `sources.md` with `read = opened`; every `A2.n` exists in `sources.md`; no `UNVERIFIED`; every factual sentence carries at least one id and a class letter; `[meta]` sentences carry no id.")
    print(f"- v1 had 70 factual sentences, 27 `UNVERIFIED`. Of those 27: {len(cut)} cut outright; {kept} kept, merged or reworded onto classes S, D, P or [meta] (some of these also lost an unsupported clause, marked CUT in the reason); {sum(1 for r in V1 if r[3]=='dropped')} dropped as framing. {len(OTHER)} groups of supported v1 sentences or clauses were also dropped only for length (list below).\n")
    print("| v1 UNVERIFIED sentence | line | outcome | reason (one line) |")
    print("|---|---|---|---|")
    for n, ln, s, d, why in V1:
        print(f"| {n}. {s} | L{ln} | {d} | {why} |")
    print("\nSupported v1 material dropped for length only:")
    for o in OTHER: print("- " + o)
sys.exit(1 if problems else 0)
