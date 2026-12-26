#!/usr/bin/env python3
"""English captions (SRT and WebVTT) for the Earth-stops flagship, from the reading script and the word times on timing v5.

    python3 captions/make_captions.py            write captions/earth-stops-v5.en.srt and .vtt
    python3 captions/make_captions.py --check    recompute and compare with the written files (exit 1 on a difference)
    python3 captions/make_captions.py --version 6 [--check]    the same from timing v6 and script v7.6 (PROPOSED); 5 is the default
    python3 captions/make_captions.py --version 7 [--check]    timing v7 and script v7.7 (PROPOSED), once timing v7 exists

Inputs (read only): timing/timing-v5.json (1,359 words, first and last word of the generator's own alignment, on the
master's clock) and docs/media-studio/flagship/earth-stops/script-v7.5-reading.md.  The caption text is the script's
words, in order, as the script prints them.  No audio tag is in the reading copy and none is added.

Rules (R-F1 and the house limits of the skill's film.CAP_*): at most 2 lines of 42 characters; each cue 1.0 to 7.0 s on
screen; at most 17 characters a second where the speech allows; a cue starts on its first word and ends on its last word
plus a hold of at most 0.15 s that never reaches the next cue; breaks at phrase ends (a full stop, colon, comma, then
before a conjunction) and never inside a number with its unit, a name or a fixed phrase.  The cue boundaries come from a
dynamic programme over all 1,359 words that minimises the sum of break costs plus a small cost per cue.  Deterministic.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "assembly"))
import plan as P  # noqa: E402

READING = P.ROOT / "docs/media-studio/flagship/earth-stops/script-v7.5-reading.md"
TIMING = P.ROOT / "production/audiovisual/earth-stops/timing/timing-v5.json"      # captions v4 were made from timing-v4.json; those files are kept
OUT_SRT, OUT_VTT = HERE / "earth-stops-v5.en.srt", HERE / "earth-stops-v5.en.vtt"
VERSIONS = {5: ("v7.5", "v5"), 6: ("v7.6", "v6"), 7: ("v7.7", "v7")}     # version: (script, timing and caption files)
STRICT_FROM = 7          # from this version: no two sentences in one cue across a shot cut, and every gap at least GAP_MIN
VERSION = 5


def configure(version):
    """Point the module at one version's reading script, timing and caption files (the check reads these too)."""
    global VERSION, READING, TIMING, OUT_SRT, OUT_VTT
    script, tag = VERSIONS[version]
    VERSION = version
    READING = P.ROOT / f"docs/media-studio/flagship/earth-stops/script-{script}-reading.md"
    TIMING = P.ROOT / f"production/audiovisual/earth-stops/timing/timing-{tag}.json"
    OUT_SRT, OUT_VTT = HERE / f"earth-stops-{tag}.en.srt", HERE / f"earth-stops-{tag}.en.vtt"


LINE_MAX, LINES_MAX = 42, 2
DUR_MIN, DUR_MAX = 1.0, 7.0
CPS_MAX = 17.0
HOLD_MAX = 0.15
GAP_MIN = 0.04            # a cue ends at least this long before the next begins
SPEECH_MIN = DUR_MIN - HOLD_MAX

UNITS = {"kilometres", "kilometre", "hours", "hour", "minutes", "minute", "days", "day", "years", "year", "seconds",
         "second", "milliseconds", "joules", "degrees", "per", "million", "billion", "thousand", "times", "metres",
         "Earth", "a", "and"}
LINK_AFTER = {"the", "a", "an", "of", "to", "in", "on", "at", "by", "for", "with", "from", "as", "its", "our", "their",
              "is", "are", "was", "were", "be", "not", "no", "than", "that", "this", "these", "those", "into", "over",
              "up", "so", "if", "and", "but", "or", "i", "you", "it", "we", "they", "he", "she", "his", "her", "my",
              "would", "could", "will", "can", "do", "does", "did", "has", "have", "had", "about", "only", "also",
              "more", "most", "very", "just", "each", "every", "any", "some", "all", "one", "two", "three", "how",
              "what", "when", "which", "while", "than", "because", "until", "unless", "against", "between"}
BEFORE_OK = {"and", "but", "so", "because", "that", "which", "though", "although", "while", "until", "if", "when",
             "where", "than", "to", "with", "from", "like", "instead", "yet", "or", "by"}
FIXED = [["twenty-nine", "and", "a", "half"], ["a", "half"], ["a", "third"], ["Newton's", "first", "law"], ["Kepler's", "third", "law"], ["Blue", "Marble"], ["Earth's", "spin"]]
NAMES = {"Newton's", "Kepler's", "Moon", "Sun", "Earth", "Earth's", "Moon's", "Venus", "Mars"}


def read_words(reading=None):
    lines = Path(reading or READING).read_text(encoding="utf-8").splitlines()
    body = [ln for ln in lines if ln.strip() and not ln.startswith("#")][1:]   # first paragraph is the file's note
    words = " ".join(body).split()
    return words


def norm(w):
    return re.sub(r"[^a-z0-9.]", "", w.lower().replace("’", "'")).strip(".")


def break_cost(words, k):
    """Cost of ending a cue after words[k] (None: forbidden).  k+1 < len(words)."""
    a, b = words[k], words[k + 1]
    end = a[-1]
    na, nb = norm(a), norm(b)
    if end in ".?!":
        return 0.0
    # glue: a number with the word that carries its unit, a fixed phrase, a name pair
    if re.search(r"\d", a) and end not in ",:;" and nb in UNITS:
        return None
    if re.fullmatch(r"[\d,.]+", a.strip(",:;")) and end not in ",:;" and re.search(r"[a-z]", b):
        return None
    for ph in FIXED:
        for i in range(len(ph) - 1):
            if words[max(0, k - i): k - i + len(ph)] == ph:
                return None
    if re.search(r"\d", b) and na in ("about", "around", "roughly", "by", "of", "to", "than", "in", "up", "minus", "plus", "from", "and"):
        return None
    if end in ":;":
        return 1.0
    if end == ",":
        return 1.5
    if na in LINK_AFTER:
        return 9.0
    if nb in BEFORE_OK:
        return 3.5
    return 6.0


def wrap(words):
    """Two lines (or one) of at most 42 characters: [line, ...] or None.  Best break by cost, then by balance."""
    text = " ".join(words)
    if len(text) <= LINE_MAX:
        return [text]
    best = None
    for k in range(len(words) - 1):
        l1, l2 = " ".join(words[:k + 1]), " ".join(words[k + 1:])
        if len(l1) > LINE_MAX or len(l2) > LINE_MAX:
            continue
        c = break_cost(words, k) if k < len(words) - 1 else 0.0
        if c is None:
            c = 7.0           # a glued break inside a cue's own two lines is allowed only as a last resort
            c += 20.0
        score = (c * 3.0 + abs(len(l1) - len(l2)) / 6.0)
        if best is None or score < best[0]:
            best = (score, [l1, l2])
    return best[1] if best else None


def shots_of(timing):
    """The shot number of each word, from the timing file's shot table."""
    out = [None] * len(timing["words"]["text"])
    for s in timing["shots"]:
        if s["first_word"]:
            for k in range(s["first_word"] - 1, s["last_word"]):
                out[k] = s["shot"]
    return out


def merges_across_cut(words, shot_of, i, j):
    """True if words[i:j] holds the end of one sentence and the start of the next, and a shot cut lies between them."""
    return any(words[q][-1] in ".?!" and shot_of[q] != shot_of[q + 1] for q in range(i, j - 1))


def segment(words, start, end, hold_cap=HOLD_MAX, shot_of=None):
    """Cue boundaries by dynamic programme.  start/end: per-word seconds.  Returns [(i, j)] half-open word ranges."""
    n = len(words)
    INF = float("inf")
    cost = [INF] * (n + 1)
    back = [0] * (n + 1)
    cost[0] = 0.0
    for j in range(1, n + 1):
        last = j - 1
        bc = 0.0
        if j < n:
            bc = break_cost(words, last)
            if bc is None:
                continue
        for i in range(j - 1, -1, -1):
            if len(" ".join(words[i:j])) > LINE_MAX * LINES_MAX + 1:
                break
            speech = end[last] - start[i]
            if speech > DUR_MAX - 1e-9:
                break
            if cost[i] == INF or speech < SPEECH_MIN:
                continue
            if wrap(words[i:j]) is None:
                continue
            if shot_of is not None and merges_across_cut(words, shot_of, i, j):
                continue
            chars = len(" ".join(words[i:j]))
            disp = min(DUR_MAX, max(speech + hold_cap, DUR_MIN))
            if shot_of is not None and j < n:      # strict rules: the cue ends GAP_MIN before the next one starts
                disp = min(disp, start[j] - GAP_MIN - start[i])
                if disp < DUR_MIN:
                    continue
            cps = chars / disp
            c = cost[i] + bc + 3.5
            if cps > CPS_MAX:
                c += 40.0 * (cps - CPS_MAX)
            if len(wrap(words[i:j])) == 2:
                c += 0.5
            for q in range(i, last):               # a cue that holds the end of one sentence and the start of the next
                if words[q][-1] in ".?!":
                    c += 7.0
            # a cue that runs on past a long silence is a bad cue: the picture of a speaker who has stopped
            for q in range(i, last):
                if start[q + 1] - end[q] > 0.8:
                    c += 30.0
            if c < cost[j]:
                cost[j], back[j] = c, i
    if cost[n] == INF:
        raise SystemExit("no segmentation satisfies the rules")
    cues, j = [], n
    while j > 0:
        cues.append((back[j], j))
        j = back[j]
    return cues[::-1]


def build(timing=None, words=None, strict=None):
    timing = timing or P.load_timing(TIMING)
    strict = VERSION >= STRICT_FROM if strict is None else strict
    tw = timing["words"]
    script = words if words is not None else read_words()
    if script != tw["text"]:
        bad = next(i for i, (a, b) in enumerate(zip(script, tw["text"])) if a != b)
        raise SystemExit(f"the reading script and timing v{VERSION} differ at word {bad + 1}: {script[bad]!r} / {tw['text'][bad]!r}")
    start, end = tw["start_s"], tw["end_s"]
    ranges = segment(script, start, end, shot_of=shots_of(timing) if strict else None)
    master = timing["totals"]["master_s"]
    cues = []
    for n, (i, j) in enumerate(ranges):
        s = start[i]
        nxt = start[ranges[n + 1][0]] if n + 1 < len(ranges) else master
        e = end[j - 1] + min(HOLD_MAX, max(0.0, nxt - GAP_MIN - end[j - 1]))
        if e - s < DUR_MIN:                        # extend to the minimum when the next cue allows it
            e = min(s + DUR_MIN, max(e, nxt - GAP_MIN)) if nxt - GAP_MIN - s >= DUR_MIN else e
        if strict:                                 # the gap rule beats a word time that runs into the next cue
            e = min(e, (round(nxt * 1000) - round(GAP_MIN * 1000)) / 1000) if n + 1 < len(ranges) else e
        cues.append({"n": n + 1, "start": round(s, 3), "end": round(e, 3), "lines": wrap(script[i:j]),
                     "first_word": i + 1, "last_word": j})
    return cues


def ts(sec, comma=True):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{',' if comma else '.'}{ms:03d}"


def srt(cues):
    return "".join(f"{c['n']}\n{ts(c['start'])} --> {ts(c['end'])}\n" + "\n".join(c["lines"]) + "\n\n" for c in cues)


def vtt(cues):
    return "WEBVTT\n\n" + "".join(f"{c['n']}\n{ts(c['start'], False)} --> {ts(c['end'], False)}\n" + "\n".join(c["lines"]) + "\n\n" for c in cues)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--version", type=int, choices=sorted(VERSIONS), default=5)
    a = ap.parse_args(argv)
    configure(a.version)
    cues = build()
    s, v = srt(cues), vtt(cues)
    if a.check:
        ok = OUT_SRT.read_text(encoding="utf-8") == s and OUT_VTT.read_text(encoding="utf-8") == v
        print("captions match" if ok else "captions DIFFER")
        return 0 if ok else 1
    OUT_SRT.write_text(s, encoding="utf-8")
    OUT_VTT.write_text(v, encoding="utf-8")
    cps = [len(" ".join(c["lines"])) / (c["end"] - c["start"]) for c in cues]
    print(f"{len(cues)} cues; max {max(cps):.1f} characters/s; wrote {OUT_SRT.name}, {OUT_VTT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
