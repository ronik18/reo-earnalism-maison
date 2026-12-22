#!/usr/bin/env python3
"""Check the selected narration takes against the reading copy, from two recognisers' transcripts.

    python3 verify_narration.py --whisper W.json --parakeet P.json [--version 2|3|4|5] [--write]

W.json and P.json map a passage id ("p06") to what that recogniser heard in the SELECTED take of the
passage (selection: takes-20261217/takes-v2.json, key "selected"). The script text is passages-v2.json.
Version 3 reads passages-v4.json (script v7.3) and takes-v3.json and writes narration-verification-v3.json;
version 4 reads passages-v5.json (script v7.4) and takes-v4.json and writes narration-verification-v4.json;
version 5 reads passages-v6.json (script v7.5) and takes-v5.json and writes narration-verification-v5.json;
a passage whose selected take is "PENDING", or that a transcript file does not carry, gets the verdict
NOT-RECORDED, which is never a pass.

For each passage and recogniser the differences from the script are listed after the toolkit's
normalisation (eav.audiocheck.normalise). A difference is classed:
  form       both sides are a number, a unit or a spelling variant of the same words
  year       a four-digit year of the script after in, by, since or around, heard as its two spoken halves ("in 2015",
             "twenty fifteen"); the same halves only, so 2015 heard as "twenty fifty" stays content
  homophone  two spellings of one sound (HOMOPHONES below); a recogniser cannot tell them apart
  name       a proper name no recogniser knows (NAMES below): unverified by this check, for a listener
  content    anything else
form, year and homophone are never counted; every one is printed so a person can read them.
Verdict per passage: DEFECT when both recognisers hear the same content difference; ONE-RECOGNISER
when only one does (settled by a targeted re-make or a listener, never by silence); NAME-CHECK when
the only open differences are names; CLEAN otherwise.

Pace, pauses and level come from the generator's word times (pNN-tNN.scribe.json) and ffmpeg's
ebur128 meter. None of this is a hearing: a recogniser prefers likely words, and naturalness,
emotion and storytelling are not measured here at all.
"""
import argparse
import difflib
import json
import re
from fractions import Fraction
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "skills" / "earnalism-audiovisual" / "software"))
from eav.audiocheck import normalise  # noqa: E402

TAKES = HERE / "takes-20261217"
VARIANTS = [("centre", "center"), ("metres", "meters"), ("kilometres", "kilometers"), ("colour", "color"),
            ("organise", "organize")]
HOMOPHONES = [{"brake", "break"}, {"brakes", "breaks"}, {"braking", "breaking"}, {"noaas", "noahs"},
              {"core", "corps"}]
NAMES = {"deguen", "lasbleis"}


SMALL = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen".split())}
TENS = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
SCALES = {"thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9}
ORDINALS = {w: i + 1 for i, w in enumerate(
    "first second third fourth fifth sixth seventh eighth ninth tenth".split())}
UNIT_ATOMS = {"km": ("km",), "kilometres": ("km",), "kilometers": ("km",), "kilometre": ("km",), "kilometer": ("km",),
              "kmh": ("km", "h"), "h": ("h",), "hour": ("h",), "m": ("m",), "metres": ("m",), "meters": ("m",),
              "metre": ("m",), "meter": ("m",), "s": ("s",), "cm": ("cm",), "centimetres": ("cm",),
              "centimeters": ("cm",), "mm": ("mm",), "degrees": ("deg",), "degree": ("deg",), "celsius": ("c",),
              "c": ("c",), "percent": ("%",)}
UNIT_LINKS = {"an", "per", "a"}
DIGITS = re.compile(r"[-+]?\d+(\.\d+)?$")


def _cardinal(tokens):
    """Value of a spoken or written cardinal as a Fraction, or None when the words are not one number."""
    if not tokens:
        return None
    if DIGITS.match(tokens[0]):
        value, rest = Fraction(tokens[0]), tokens[1:]
        while rest and rest[0] in SCALES and value >= 0:
            value, rest = value * SCALES[rest[0]], rest[1:]
        return value if not rest else None
    total = current = Fraction(0)
    seen = False
    last = None                       # what the previous number word was: "small", "tens", or None after a boundary
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in SMALL:
            if last == "small" or (last == "tens" and not 1 <= SMALL[t] <= 9):
                return None           # "nineteen sixty", "twenty twelve": two numbers said in a row, not one
            current, seen, last = current + SMALL[t], True, "small"
        elif t in TENS:
            if last is not None:
                return None           # "twenty twenty", "nine twenty"
            current, seen, last = current + TENS[t], True, "tens"
        elif t == "hundred" and last == "small" and 1 <= current <= 9:
            current, last = current * 100, None
        elif t in SCALES and seen and current > 0:
            total, current, last = total + current * SCALES[t], Fraction(0), None
        elif t == "and" and seen and tokens[i + 1:i + 3] == ["a", "half"] and i + 3 == len(tokens):
            return total + current + Fraction(1, 2)
        elif t == "and" and seen and i + 1 < len(tokens) and (tokens[i + 1] in SMALL or tokens[i + 1] in TENS):
            pass
        elif t == "point" and seen and i + 1 < len(tokens):
            digits = tokens[i + 1:]
            if not all(d in SMALL and SMALL[d] < 10 for d in digits):
                return None
            return total + current + Fraction("0." + "".join(str(SMALL[d]) for d in digits))
        else:
            return None
        i += 1
    return total + current if seen else None


def quantity(phrase):
    """(kind, value, units) of a number-and-unit phrase, or None when it cannot be read as exactly one quantity.

    kind is "n" (cardinal), "ord" (ordinal), "sci" (a power of ten: "times ten to the twenty ninth", "x 10 29") or
    "unit" (units only, value None). A phrase this cannot read is never treated as a spelling form of another."""
    t = phrase.split()
    units = []
    while t and (t[-1] in UNIT_ATOMS or (t[-1] in UNIT_LINKS and units)):
        if t[-1] in UNIT_ATOMS:
            units[:0] = UNIT_ATOMS[t[-1]]
        t = t[:-1]
    units = tuple(units)
    if not t:
        return ("unit", None, units) if units else None
    if t[0] in ("times", "x") and len(t) >= 3 and t[1] in ("ten", "10"):
        rest = [w for w in t[2:] if w not in ("to", "the")]
        q = quantity(" ".join(rest))
        return ("sci", q[1], units) if q and q[0] in ("n", "ord") and not q[2] else None
    sign = 1
    if t[0] in ("minus", "plus") and len(t) > 1:
        sign, t = (-1 if t[0] == "minus" else 1), t[1:]
        if t[0][0] in "+-":
            return None
    if t[-1] == "th" and len(t) == 2 and DIGITS.match(t[0]):
        return ("ord", sign * Fraction(t[0]), units)
    if t[-1] in ORDINALS:
        head = _cardinal(t[:-1]) if len(t) > 1 else Fraction(0)
        if head is None or (len(t) > 1 and head % 10 != 0):
            return None
        return ("ord", sign * (head + ORDINALS[t[-1]]), units)
    value = _cardinal(t)
    return None if value is None else ("n", sign * value, units)


def is_form(a, b):
    """True only when `a` and `b` are two ways of writing the same thing: the same number with the same unit, or
    the same word in another spelling. Two different numbers are never a form of each other (finding VN-01)."""
    ta, tb = a.split(), b.split()
    if not ta or not tb:
        return False
    qa, qb = quantity(a), quantity(b)
    if qa is not None and qb is not None:
        return qa == qb
    if re.search(r"\d", a + b):
        return False                  # a number that cannot be read as one quantity is never waved through
    x, y = " ".join(ta), " ".join(tb)
    for u, v in VARIANTS:
        x, y = x.replace(v, u), y.replace(v, u)
    return x.replace(" ", "").replace("-", "") == y.replace(" ", "").replace("-", "")


YEAR_BEFORE = {"in", "by", "since", "around"}


def is_year(script, heard, before):
    """True when a four-digit year of the script, after a word that takes a year, was heard as its two spoken halves.

    Kept apart from is_form: without that word before it "twenty twenty" may be two numbers, and is_form says so."""
    t = heard.split()
    if before not in YEAR_BEFORE or not re.fullmatch(r"1[1-9]\d\d|20\d\d", script) or not 2 <= len(t) <= 4:
        return False
    first, last = int(script[:2]), int(script[2:])
    return last >= 10 and any(_cardinal(t[:i]) == first and _cardinal(t[i:]) == last for i in range(1, len(t)))


def differences(script, heard):
    a, b = normalise(script), normalise(heard)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        s, h = " ".join(a[i1:i2]), " ".join(b[j1:j2])
        ctx = " ".join(a[max(0, i1 - 3):i1]) + " [" + s + "] " + " ".join(a[i2:i2 + 3])
        if is_form(s, h):
            cls = "form"
        elif is_year(s, h, a[i1 - 1] if i1 else ""):
            cls = "year"
        elif {s, h} in HOMOPHONES:
            cls = "homophone"
        elif s and set(s.split()) <= NAMES:
            cls = "name"
        else:
            cls = "content"
        out.append({"script": s, "heard": h, "class": cls, "context": ctx.strip()})
    return out, len(a)


def loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f",
                        "null", "-"], capture_output=True, text=True)
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    lra = re.findall(r"LRA:\s+(-?[\d.]+) LU", r.stderr)
    pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    return (float(i[-1]) if i else None, float(lra[-1]) if lra else None, float(pk[-1]) if pk else None)


def sentence_times(text, words):
    """Per sentence: (first word start, last word end, word count), walking the word list in order."""
    sents = [s for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s]
    out, k = [], 0
    for s in sents:
        n = len(s.split())
        chunk = words[k:k + n]
        k += n
        if chunk:
            out.append((chunk[0]["start"], chunk[-1]["end"], n))
    return out


VERSIONS = {"2": ("passages-v2.json", "takes-v2.json", "narration-verification-v2.json", "script-v7.1-reading.md"),
            "3": ("passages-v4.json", "takes-v3.json", "narration-verification-v3.json", "script-v7.3-reading.md"),
            "4": ("passages-v5.json", "takes-v4.json", "narration-verification-v4.json", "script-v7.4-reading.md"),
            "5": ("passages-v6.json", "takes-v5.json", "narration-verification-v5.json", "script-v7.5-reading.md"),
            # version 7 (22 Dec 2026): the passages joined in PCM are wav files; the recognisers heard the built master
            "7": ("passages-v8.json", "takes-v7.json", "narration-verification-v7.json", "script-v7.7-reading.md")}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--whisper", required=True)
    ap.add_argument("--parakeet", required=True)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--version", choices=sorted(VERSIONS), default="2")
    args = ap.parse_args(argv)
    passages_name, takes_name, out_name, script_name = VERSIONS[args.version]
    heard = {"whisper-small.en": json.loads(Path(args.whisper).read_text()),
             "parakeet-tdt-0.6b-v2": json.loads(Path(args.parakeet).read_text())}
    passages = json.loads((HERE / passages_name).read_text(encoding="utf-8"))
    passages = passages["passages"] if isinstance(passages, dict) else passages
    selected = json.loads((TAKES / takes_name).read_text(encoding="utf-8"))["selected"]
    report, total_words, total_span = {}, 0, 0.0
    for p in passages:
        pid, take = p["id"], selected[p["id"]]
        if take == "PENDING" or any(pid not in h for h in heard.values()):
            report[pid] = {"take": take, "verdict": "NOT-RECORDED"}
            print(f"{pid} {take} NOT-RECORDED")
            continue
        row = {"take": take, "recognisers": {}}
        content, names = {}, set()
        for name, h in heard.items():
            diffs, n = differences(p["text"], h[pid])
            row["script_words"] = n
            row["recognisers"][name] = {"heard_text": h[pid], "differences": diffs}
            content[name] = {(d["script"], d["heard"]) for d in diffs if d["class"] == "content"}
            names |= {d["script"] for d in diffs if d["class"] == "name"}
        a, b = list(content.values())
        both = {s for s, _ in a} & {s for s, _ in b}
        row["verdict"] = "DEFECT" if both else ("ONE-RECOGNISER" if (a or b) else ("NAME-CHECK" if names else "CLEAN"))
        row["names_unverified"] = sorted(names)
        row["content_differences_heard_by_both"] = sorted(both)
        mp3 = TAKES / f"{pid}-{take}.mp3"
        if not mp3.exists():
            mp3 = mp3.with_suffix(".wav")
        scribe = TAKES / f"{pid}-{take}.scribe.json"
        if mp3.exists():
            row["lufs_i"], row["lra_lu"], row["peak_dbfs"] = loudness(mp3)
        if scribe.exists():
            words = json.loads(scribe.read_text(encoding="utf-8"))
            words = words["words"] if isinstance(words, dict) else words
            words = [w for w in words if w.get("type", "word") == "word"]
            st = sentence_times(p["text"], words)
            paces = [round(n / ((e - s) / 60.0), 1) for s, e, n in st if e > s and n >= 4]
            gaps = [round(st[i + 1][0] - st[i][1], 2) for i in range(len(st) - 1)]
            span = st[-1][1] - st[0][0] if st else 0.0
            nw = sum(n for _, _, n in st)
            total_words += nw
            total_span += span
            row.update({"wpm": round(nw / (span / 60.0), 1) if span else None,
                        "sentence_wpm_min": min(paces) if paces else None,
                        "sentence_wpm_max": max(paces) if paces else None,
                        "pause_between_sentences_s_min": min(gaps) if gaps else None,
                        "pause_between_sentences_s_max": max(gaps) if gaps else None,
                        "pause_between_sentences_s_median": sorted(gaps)[len(gaps) // 2] if gaps else None})
        report[pid] = row
        line = f"{pid} {take} {row['verdict']:14s} wpm {row.get('wpm')} LUFS {row.get('lufs_i')} peak {row.get('peak_dbfs')}"
        print(line)
        for name, r in row["recognisers"].items():
            for d in r["differences"]:
                print(f"    {name:22s} {d['class']:7s} script {d['script']!r} heard {d['heard']!r}   ...{d['context']}")
    lufs = [r["lufs_i"] for r in report.values() if r.get("lufs_i") is not None]
    summary = {"passages": len(report), "verdicts": {v: sum(1 for r in report.values() if r["verdict"] == v)
                                                   for v in ("CLEAN", "NAME-CHECK", "ONE-RECOGNISER", "DEFECT", "NOT-RECORDED")
                                                   if v != "NOT-RECORDED" or args.version != "2"},
               "overall_wpm": round(total_words / (total_span / 60.0), 1) if total_span else None,
               "lufs_i_min": min(lufs) if lufs else None, "lufs_i_max": max(lufs) if lufs else None}
    print(json.dumps(summary))
    if args.write:
        doc = {"schema": "earth-stops.narration-verification/2", "script": script_name,
               "selection": selected, "summary": summary, "passages": report,
               "limits": "Two recognisers are two models, not a listener. Pace, pauses and level are measured; "
                         "naturalness, emotional expression and storytelling are not measured by anything here."}
        (TAKES / out_name).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n",
                                                               encoding="utf-8")
    return 1 if summary["verdicts"]["DEFECT"] or summary["verdicts"].get("NOT-RECORDED") else 0


if __name__ == "__main__":
    sys.exit(main())
