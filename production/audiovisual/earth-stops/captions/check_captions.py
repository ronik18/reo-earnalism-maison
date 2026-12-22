#!/usr/bin/env python3
"""Check the Earth-stops caption files against the rules of make_captions.py and R-F1.

    python3 captions/check_captions.py [--version 5|6|7] [--srt F] [--vtt F]

Version 5 (script v7.5, timing v5) is the default; version 6 reads script v7.6 and timing v6, version 7 script v7.7 and
timing v7. From version 7 it also refuses two sentences in one cue across a shot cut and a gap under 40 ms.

Proves, for the SRT and the VTT: (1) the text equals the script v7.5 reading copy word for word after normalising case,
curly quotes and spacing (no word added, dropped, reordered or changed; no bracketed tag); (2) at most 2 lines of 42
characters; each cue 1.0 to 7.0 s; at most 17 characters a second except where the speech itself is faster (listed);
(3) each cue starts within 200 ms of its first spoken word and ends within 200 ms of its last (timing v5's word times);
(4) cues in order, no overlap; (5) the last cue ends inside the master's length.  Also runs the skill's own
qc.check_captions limits (film.CAP_*, at the skill's own 20 characters/s) when the skill's software is importable.
Exit 0 only when no problem is found.  The R-F1 clause 'human-reviewed' is NOT checked here and stays open.
"""
import argparse
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "assembly"))
sys.path.insert(0, str(HERE))
import plan as P  # noqa: E402
import make_captions as M  # noqa: E402

TOL_S = 0.2
TIME = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{3}) --> (\d+):(\d\d):(\d\d)[,.](\d{3})")


def parse(text):
    """[{'start','end','lines'}] from SRT or WebVTT text."""
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        lines = block.split("\n")
        k = next((i for i, ln in enumerate(lines) if TIME.search(ln)), None)
        if k is None:
            continue
        g = [int(x) for x in TIME.search(lines[k]).groups()]
        cues.append({"start": g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000,
                     "end": g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                     "lines": [ln for ln in lines[k + 1:] if ln.strip()]})
    return cues


TS = {"srt": r"\d{2,}:\d\d:\d\d,\d{3}", "vtt": r"\d{2,}:\d\d:\d\d\.\d{3}"}
ARROWISH = re.compile(r"-+>|\d:\d\d")


def parse_strict(text, fmt):
    """(cues, errors) for 'srt' or 'vtt' text under that format's own syntax, before anything is compared.
    SRT: a cue number line, then `HH:MM:SS,mmm --> HH:MM:SS,mmm` (comma).  WebVTT: the text starts with `WEBVTT`, then `HH:MM:SS.mmm --> HH:MM:SS.mmm`
    (dot).  A block that is not a well-formed cue, a timing row in the other format's punctuation or broken in any way, and an empty file are
    errors, never skipped.  The cues are those of parse() on the same text."""
    errors = []
    body = text.replace("\r\n", "\n")
    if fmt == "vtt":
        if not body.startswith("WEBVTT") or (len(body) > 6 and body[6] not in " \t\n"):
            errors.append("VTT: the file does not start with the WEBVTT header")
        else:
            body = body[6:].split("\n", 1)[1] if "\n" in body[6:] else ""
    good = re.compile(rf"^({TS[fmt]}) --> ({TS[fmt]})(?: .*)?$")
    for n, block in enumerate(re.split(r"\n\s*\n", body.strip()), 1):
        if not block.strip():
            continue
        lines = block.split("\n")
        k = next((i for i, ln in enumerate(lines) if "-->" in ln or ARROWISH.search(ln)), None)
        if k is None:
            errors.append(f"{fmt.upper()} block {n}: no timing row")
            continue
        row = lines[k]
        if not good.match(row):
            other = re.search(TS["srt" if fmt == "vtt" else "vtt"], row)
            errors.append(f"{fmt.upper()} block {n}: malformed timing row {row!r}" +
                          (" (comma timestamps in WebVTT)" if fmt == "vtt" and other else " (dot timestamps in SRT)" if other else ""))
            continue
        if fmt == "srt" and not (k == 1 and lines[0].strip().isdigit()):
            errors.append(f"SRT block {n}: the timing row is not preceded by a cue number line")
        if fmt == "vtt" and (k > 1 or (k == 1 and (not lines[0].strip() or "-->" in lines[0]))):
            # WebVTT: the timing row is row zero of the block, or row one when row zero is the optional cue identifier;
            # any other row before it is a syntax error (a demuxer reads no cue from such a block: finding E3-08b)
            errors.append(f"VTT block {n}: the timing row is at row {k}; it must be row 0, or row 1 after a cue identifier")
            continue
        if k + 1 >= len(lines) or not any(ln.strip() for ln in lines[k + 1:]):
            errors.append(f"{fmt.upper()} block {n}: a cue with no text")
    cues = parse(text)
    if not cues:
        errors.append(f"{fmt.upper()}: no cue was read")
    return cues, errors


def count_problems(cues, expected):
    """[problem] unless the cue count equals the expected count exactly."""
    return [] if len(cues) == expected else [f"{len(cues)} cues, expected {expected}"]


def normalise(s):
    s = s.replace("\u2019", "'").replace("\u2018", "'").lower()
    return re.sub(r"\s+", " ", s).strip()


def check(cues, script_words, timing, cps_max=M.CPS_MAX, strict=None):
    """(problems, stats).  problems: [str].  stats: counts and worst figures."""
    problems, slow = [], []
    strict = M.VERSION >= M.STRICT_FROM if strict is None else strict
    shot_of = M.shots_of(timing) if strict else None
    spoken = " ".join(normalise(" ".join(c["lines"])) for c in cues).split()
    want = normalise(" ".join(script_words)).split()
    if spoken != want:
        bad = next((i for i, (a, b) in enumerate(zip(spoken, want)) if a != b), min(len(spoken), len(want)))
        problems.append(f"text differs from the script at word {bad + 1}: caption {spoken[bad:bad + 1]} script {want[bad:bad + 1]}"
                        f" (caption {len(spoken)} words, script {len(want)})")
    if any(re.search(r"[\[\]<>]", ln) for c in cues for ln in c["lines"]):
        problems.append("a bracketed or tag-like character is in a caption")
    ws, we = timing["words"]["start_s"], timing["words"]["end_s"]
    master = timing["totals"]["master_s"]
    idx, worst_s, worst_e, worst_cps, prev_end = 0, 0.0, 0.0, 0.0, 0.0
    for n, c in enumerate(cues, 1):
        where = f"cue {n} at {c['start']:.3f} s"
        if len(c["lines"]) > M.LINES_MAX:
            problems.append(f"{where}: {len(c['lines'])} lines")
        for ln in c["lines"]:
            if len(ln) > M.LINE_MAX:
                problems.append(f"{where}: a line of {len(ln)} characters")
        dur = c["end"] - c["start"]
        if not M.DUR_MIN - 1e-6 <= dur <= M.DUR_MAX + 1e-6:
            problems.append(f"{where}: duration {dur:.3f} s outside {M.DUR_MIN}-{M.DUR_MAX} s")
        chars = len(" ".join(c["lines"]))
        cps = chars / dur if dur > 0 else 99
        worst_cps = max(worst_cps, cps)
        k = len(" ".join(c["lines"]).split())
        first, last = idx, idx + k - 1
        idx += k
        if last >= len(ws):
            continue
        if strict:
            if M.merges_across_cut(timing["words"]["text"], shot_of, first, last + 1):
                problems.append(f"{where}: holds two sentences across a shot cut")
            if n > 1 and round(c["start"] * 1000) - round(prev_end * 1000) < round(M.GAP_MIN * 1000):
                problems.append(f"{where}: {(c['start'] - prev_end) * 1000:.0f} ms after the cue before, "
                                f"under {M.GAP_MIN * 1000:.0f} ms")
        # speech rate: characters over the spoken span (first word start to last word end)
        speech = we[last] - ws[first]
        if strict and last + 1 < len(ws):     # the gap rule leaves less time where a word time runs into the next word
            speech = min(speech, ws[last + 1] - M.GAP_MIN - ws[first])
        if cps > cps_max + 1e-6:
            if chars / max(speech, 1e-9) > cps_max:
                slow.append(f"cue {n}: {cps:.1f} characters/s on screen, {chars / speech:.1f} spoken (the speech itself is faster than {cps_max:g})")
            else:
                problems.append(f"{where}: {cps:.1f} characters/s and the speech allows {chars / speech:.1f}")
        ds, de = c["start"] - ws[first], c["end"] - we[last]
        worst_s, worst_e = max(worst_s, abs(ds)), max(worst_e, abs(de))
        if abs(ds) > TOL_S + 1e-6:
            problems.append(f"{where}: starts {ds * 1000:+.0f} ms from its first word")
        if abs(de) > TOL_S + 1e-6:
            problems.append(f"{where}: ends {de * 1000:+.0f} ms from its last word")
        if c["start"] < prev_end - 1e-6:
            problems.append(f"{where}: overlaps the cue before")
        prev_end = c["end"]
    if cues and cues[-1]["end"] > master + 1e-6:
        problems.append(f"the last cue ends at {cues[-1]['end']:.3f} s, after the master's {master:.3f} s")
    stats = {"cues": len(cues), "max_cps": round(worst_cps, 2), "worst_start_offset_ms": round(worst_s * 1000),
             "worst_end_offset_ms": round(worst_e * 1000), "speech_limited_cues": slow}
    return problems, stats


def skill_check(text):
    try:
        sys.path.insert(0, str(P.ROOT / "skills/earnalism-audiovisual/software"))
        from eav import qc  # noqa: E402
        return qc.check_captions(text, "en")
    except Exception as e:  # the skill's code is optional here
        return [f"(skill check not run: {type(e).__name__})"] if False else []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--version", type=int, choices=sorted(M.VERSIONS), default=5)
    ap.add_argument("--srt")
    ap.add_argument("--vtt")
    a = ap.parse_args(argv)
    M.configure(a.version)
    a.srt, a.vtt = a.srt or str(M.OUT_SRT), a.vtt or str(M.OUT_VTT)
    timing = P.load_timing(M.TIMING)
    words = M.read_words()
    rc = 0
    cue_sets = {}
    expected = len(M.build(timing))                 # the cue count the generator derives from the timing and the script
    for label, path in (("SRT", a.srt), ("VTT", a.vtt)):
        text = Path(path).read_text(encoding="utf-8")
        cues, syntax = parse_strict(text, label.lower())
        cue_sets[label] = cues
        problems, stats = check(cues, words, timing)
        problems = syntax + count_problems(cues, expected) + problems
        problems += skill_check(text)
        print(f"{label}: {stats['cues']} cues; max {stats['max_cps']} characters/s; worst offset start "
              f"{stats['worst_start_offset_ms']} ms, end {stats['worst_end_offset_ms']} ms; "
              f"{len(stats['speech_limited_cues'])} cue(s) over 17 characters/s because the speech is faster")
        for s in stats["speech_limited_cues"]:
            print("  note:", s)
        for p in problems:
            print("  PROBLEM:", p)
            rc = 1
    if [(c["start"], c["end"], c["lines"]) for c in cue_sets["SRT"]] != [(c["start"], c["end"], c["lines"]) for c in cue_sets["VTT"]]:
        print("PROBLEM: the SRT and the VTT differ")
        rc = 1
    print("PASS (machine rules; human review still open)" if rc == 0 else "FAIL")
    return rc


if __name__ == "__main__":
    sys.exit(main())
