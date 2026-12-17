#!/usr/bin/env python3
"""Check the selected narration takes against the reading copy, from two recognisers' transcripts.

    python3 verify_narration.py --whisper W.json --parakeet P.json [--version 2|3] [--write]

W.json and P.json map a passage id ("p06") to what that recogniser heard in the SELECTED take of the
passage (selection: takes-20261217/takes-v2.json, key "selected"). The script text is passages-v2.json.
Version 3 reads passages-v4.json (script v7.3) and takes-v3.json and writes narration-verification-v3.json;
a passage whose selected take is "PENDING", or that a transcript file does not carry, gets the verdict
NOT-RECORDED, which is never a pass.

For each passage and recogniser the differences from the script are listed after the toolkit's
normalisation (eav.audiocheck.normalise). A difference is classed:
  form       both sides are a number, a unit or a spelling variant of the same words
  homophone  two spellings of one sound (HOMOPHONES below); a recogniser cannot tell them apart
  name       a proper name no recogniser knows (NAMES below): unverified by this check, for a listener
  content    anything else
form and homophone are never counted; every one is printed so a person can read them.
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
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "skills" / "earnalism-audiovisual" / "software"))
from eav.audiocheck import normalise  # noqa: E402

TAKES = HERE / "takes-20261217"
NUMBER = re.compile(r"\d")
NUMBER_WORDS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                   "sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety "
                   "hundred thousand million billion point half minus plus and a times x to the th "
                   "first second third fourth fifth sixth seventh eighth ninth tenth".split())
UNITS = set("km h kmh kilometres kilometers kilometre kilometer an hour per metres meters metre meter m s degrees "
            "degree celsius c percent cm centimetres centimeters mm".split())
VARIANTS = [("centre", "center"), ("metres", "meters"), ("kilometres", "kilometers"), ("colour", "color"),
            ("organise", "organize")]
HOMOPHONES = [{"brake", "break"}, {"brakes", "breaks"}, {"braking", "breaking"}, {"noaas", "noahs"},
              {"core", "corps"}]
NAMES = {"deguen", "lasbleis"}


def is_form(a, b):
    ta, tb = a.split(), b.split()
    if not ta or not tb:
        return False
    both = ta + tb
    if all(NUMBER.search(t) or t in NUMBER_WORDS or t in UNITS for t in both) and (
            any(NUMBER.search(t) for t in both) or all(t in UNITS for t in both)):
        return True
    x, y = " ".join(ta), " ".join(tb)
    for u, v in VARIANTS:
        x, y = x.replace(v, u), y.replace(v, u)
    return x.replace(" ", "").replace("-", "") == y.replace(" ", "").replace("-", "")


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
            "3": ("passages-v4.json", "takes-v3.json", "narration-verification-v3.json", "script-v7.3-reading.md")}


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
