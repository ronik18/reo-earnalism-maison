#!/usr/bin/env python3
"""Is this exact video ready? Reads ready.json, the record references/ready-bar.md describes, measures the files it
names and prints READY, BELOW TARGET, HOLD or REVISE with every reason. Exit 0 only for READY.

    python3 software/ready_check.py <folder>/ready.json [--new KIND] [--json OUT]

It opens what can be opened (hashes, shape, frame rate, sound level, captions against the script, reading times, the
reviewers' independence, the arithmetic of the score). A video needs 95, or the mark the owner gave its series in
references/release-marks.json. It cannot see or hear the film: the reviews do that, and a part nobody judged stays
open. READY is not a rights clearance, a release decision or permission to publish."""
import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

SCHEMA = "eav.ready/1"
CHECKS = Path(__file__).resolve().parents[1] / "references" / "ready-checks.json"
MARKS = CHECKS.with_name("release-marks.json")     # a series the owner gave its own release mark
WEIGHTS = {"accuracy": 25, "visual": 20, "motion": 20, "storytelling": 15, "audio_captions": 10, "platform": 10}
TARGET, PASS_MARK, FLOOR, REVIEWS = Decimal(95), Decimal(90), Decimal(8), 3
SHAPES = {"wide": (1920, 1080), "upright": (1080, 1920)}
KINDS = {"film": ("wide",), "lesson": ("wide", "upright"), "short": ("upright",), "reel": ("upright",)}
LUFS = {"film": (-16, -14)}         # film-recipe.md R10 masters at -16; cinematic-direction.md and YouTube lines at -14
SEVERITIES = ("critical", "high", "medium", "low")
WEAK_BASIS = re.compile(r"well.known|common knowledge|standard practice|from memory|obvious", re.I)
DEAF = re.compile(r"^\W*$|\b(nobody|none|no one|n/?a|not heard|unheard|meter|lufs|loudness|transcript)\b", re.I)
STAMP = re.compile(r"(?<!\d)\d{1,2}:[0-5]\d(?!\d)")
VERDICTS = ("READY", "BELOW TARGET", "HOLD", "REVISE")


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def named(v) -> str:
    return " ".join(v.split()).casefold() if isinstance(v, str) else ""


def number(v):
    """A plain finite number, or None: a record's NaN, string or true is no measurement."""
    try:
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None
    except OverflowError:                          # a whole number too long to be a measurement
        return None


def many(v) -> list:
    return v if isinstance(v, list) else [] if v is None else [v]


def part(v) -> dict:
    return v if isinstance(v, dict) else {}


def probe(path) -> dict:
    """Width and height as shown, frames a second, seconds, whether there is sound, and its level. {} without ffmpeg."""
    if not (shutil.which("ffprobe") and shutil.which("ffmpeg")):
        return {}
    got = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                                    capture_output=True, text=True).stdout or "{}")
    video = next((s for s in got.get("streams", []) if s.get("codec_type") == "video"), {})
    num, _, den = str(video.get("r_frame_rate", "0/1")).partition("/")
    w, h = video.get("width") or 0, video.get("height") or 0
    if any(abs(int(d.get("rotation", 0))) % 180 == 90 for d in video.get("side_data_list", [])):
        w, h = h, w
    out = {"width": w, "height": h, "fps": float(num) / (float(den or 1) or 1),
           "seconds": float(got.get("format", {}).get("duration", 0)),
           "sound": any(s.get("codec_type") == "audio" for s in got.get("streams", []))}
    if out["sound"]:
        log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128=peak=true",
                              "-f", "null", "-"], capture_output=True, text=True).stderr
        tail = log[log.rfind("Summary:"):]
        for key, pattern in (("lufs", r"I:\s+(-?[\d.]+) LUFS"), ("range", r"LRA:\s+(-?[\d.]+) LU"),
                             ("peak", r"Peak:\s+(-?[\d.]+) dBFS")):
            m = re.search(pattern, tail)
            out[key] = float(m.group(1)) if m else None
    return out


def words(s) -> list:
    """The words of a line, for comparing captions with the voice: any script with its vowel signs, and the signs that
    change a number (₹499 is not $499, -178 is not 178)."""
    s = re.sub(r"<[^>]+>|\[[^\]]*\]", " ", s)
    s = unicodedata.normalize("NFC", s.casefold()).replace("’", "'").replace("−", "-")
    s = "".join(c for c in s if unicodedata.category(c) != "Cf")
    solid = lambda c: unicodedata.category(c)[0] in "LMN"
    out = []
    for i, c in enumerate(s):
        before, after = s[i - 1] if i else " ", s[i + 1] if i + 1 < len(s) else " "
        keep = solid(c) or c == "'" and solid(before) and solid(after) \
            or unicodedata.category(c) == "Sc" and (before.isdigit() or after.isdigit()) or c == "%" and before.isdigit() \
            or c in ".," and before.isdigit() and after.isdigit() \
            or c in "+-" and not solid(before) and (after.isdigit() or unicodedata.category(after) == "Sc")
        out.append(c if keep else " ")
    return "".join(out).split()


def cues(path) -> list:
    def seconds(s):
        return sum(float(p) * 60 ** i for i, p in enumerate(reversed(s.replace(",", ".").split(":"))))
    out = []
    for block in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig").replace("\r", "")):
        m = re.search(r"(\d[\d:]*[.,]?\d*)\s+-->\s+(\d[\d:]*[.,]?\d*)[^\n]*\n(.+)", block, re.S)
        if m:
            out.append((seconds(m.group(1)), seconds(m.group(2)), m.group(3).strip()))
    return out


def reading_seconds(card) -> float:
    """Words: max(2 s, words / 3 + 1 s) (cinematic-direction.md, section 6). Code: each name, number and sign counts."""
    if text(card.get("code")):
        return max(3.0, len(re.findall(r"\w+|[^\w\s]", card["code"])) / 4 + 1)
    return max(2.0, len(str(card.get("words")).split()) / 3 + 1)


class Report:
    def __init__(self):
        self.fix, self.open, self.notes, self.files = [], [], [], {}
        self.mark, self.series = TARGET, None      # the total this video needs, and the series that lowered it

    def totals(self) -> dict:
        return {name: sum(WEIGHTS[d] * m for d, m in parts.items()) / 10 for name, parts in self.files.items()
                if len(parts) == len(WEIGHTS)}

    @property
    def score(self):
        """The weaker file's total; None while anything is open, because then no total may be quoted."""
        totals = self.totals()
        return min(totals.values()) if totals and len(totals) == len(self.files) and not self.open else None

    def verdict(self) -> str:
        if self.fix:
            return "REVISE"
        if self.score is None:
            return "HOLD"
        if self.score < PASS_MARK or min(m for parts in self.files.values() for m in parts.values()) < FLOOR:
            return "REVISE"
        return "READY" if self.score >= self.mark else "BELOW TARGET"


def owners_mark(row) -> bool:
    """A usable row of release-marks.json: a mark from the FV-1 pass mark to the target, the owner's words and a real date."""
    row, mark = part(row), number(part(row).get("mark"))
    try:
        date.fromisoformat(row.get("date"))
    except (TypeError, ValueError):
        return False
    return mark is not None and PASS_MARK <= mark <= TARGET and text(row.get("owner_quote")) \
        and text(row.get("name")) and row["name"].isprintable()


def check_mark(doc, r):
    """The total this video needs: 95, or its series' own mark where release-marks.json quotes the owner giving one."""
    for key in ("mark", "release_mark", "target"):
        if key in doc:
            r.fix.append(f"{key}: a record can't set its own mark; only the owner's answers in {MARKS.name} do")
    try:
        rows = part(part(json.loads(MARKS.read_text(encoding="utf-8"))).get("series"))
    except (OSError, ValueError, RecursionError):
        rows = {}
    rows, series, title = {k: v for k, v in rows.items() if owners_mark(v)}, doc.get("series"), doc.get("title")
    known = ", ".join(f"{k} ({v['name']})" for k, v in rows.items()) or "none"
    if series is None:
        r.notes += [f"the title names {v['name']}: if the video belongs to that series, set series to {k!r}"
                    for k, v in rows.items() if named(v["name"]) in named(title)]
    elif not isinstance(series, str) or series not in rows:
        r.fix.append(f"series {series!r}: not an id with the owner's own release mark in {MARKS.name}; the ids there: {known}. "
                     f"A video of any other series leaves it null and needs {TARGET}")
    elif not text(title):
        r.fix.append(f"title: needed with a series, so that a reader can see the video belongs to {rows[series]['name']}")
    else:
        r.mark, r.series = Decimal(str(rows[series]["mark"])), rows[series]["name"]


def check_files(doc, root, r) -> dict:
    seen, kind = {}, doc.get("kind")
    for f in map(part, many(doc.get("files"))):
        name, shape = f.get("path"), f.get("shape")
        path = root / str(name)
        if not text(name) or not path.is_file():
            r.fix.append(f"file {name}: not found")
            continue
        real = sha256(path)
        seen[real] = f
        r.files[name] = {}
        if f.get("sha256") != real:
            r.fix.append(f"file {name}: its sha256 is {real[:12]}…, not the one recorded; the record is of another cut")
        if shape not in KINDS.get(kind, ()):
            r.fix.append(f"file {name}: shape is {shape!r}; a {kind} is {' and '.join(KINDS.get(kind, ()))}")
            continue
        got = probe(path)
        if not got:
            r.open.append(f"file {name}: ffmpeg is not here, so nothing was measured")
            continue
        w, h = SHAPES[shape]
        if got["width"] < w or got["height"] < h or abs(got["width"] * h - got["height"] * w) > w * 2:
            r.fix.append(f"file {name}: {got['width']}x{got['height']}; {shape} is at least {w}x{h}")
        if got["fps"] < 23.9:
            r.fix.append(f"file {name}: {got['fps']:g} frames a second; at least 24")
        cap = 540 if kind == "film" else 180
        longer = number(doc.get("max_seconds"))
        if kind == "film" and longer and text(doc.get("length_owner_quote")):
            cap = longer
        if got["seconds"] > cap:
            r.fix.append(f"file {name}: {got['seconds']:.0f} s; at most {cap:g}" + (
                " (a longer film needs max_seconds and length_owner_quote)" if kind == "film" else ""))
        if not got["sound"]:
            r.fix.append(f"file {name}: no sound track")
            continue
        aims = LUFS.get(kind, (-14,))
        if got.get("lufs") is None or all(abs(got["lufs"] - a) > 1 for a in aims):
            r.fix.append(f"file {name}: {got.get('lufs')} LUFS; {' or '.join(map(str, aims))} ±1")
        if got.get("peak") is None or got["peak"] > -1:
            r.fix.append(f"file {name}: true peak {got.get('peak')} dBTP; at most -1")
        if (got.get("range") or 0) < 0.5:
            r.fix.append(f"file {name}: the sound level never changes; is there a voice in it?")
        f["_seconds"] = got["seconds"]
    missing = [s for s in KINDS.get(kind, ()) if s not in {part(f).get("shape") for f in many(doc.get("files"))}]
    if missing and not (kind == "lesson" and text(doc.get("one_shape_owner_quote"))):
        r.fix.append(f"no {' or '.join(missing)} file" + (" (a lesson has both shapes, or quote the owner in "
                                                         "one_shape_owner_quote)" if kind == "lesson" else ""))
    return seen


def check_words(doc, root, files, r):
    cap, script = doc.get("captions"), doc.get("narration")
    if not (text(cap) and (root / cap).is_file() and text(script) and (root / script).is_file()):
        r.fix.append("captions and narration: name both files (the .srt, and the words spoken in the final mix)")
    else:
        rows = cues(root / cap)
        said, shown = words((root / script).read_text(encoding="utf-8-sig")), words(" ".join(c[2] for c in rows))
        if not said or not shown:
            r.fix.append("captions and narration: one of them has no words")
        elif said != shown:
            at = next((i for i, (a, b) in enumerate(zip(said, shown)) if a != b), min(len(said), len(shown)))
            r.fix.append(f"captions: not the spoken words; the first difference is after “{' '.join(said[max(0, at - 5):at])}”")
        ends = [f["_seconds"] for f in files.values() if "_seconds" in f]
        if rows and ends and rows[-1][1] > min(ends) + 0.5:
            r.fix.append(f"captions: run to {rows[-1][1]:.0f} s, past the end of the video")
        for i, (a, b, t) in enumerate(rows):
            n, most = len(t.replace("\n", " ")), 15 if re.search(r"[\u0980-\u09ff]", t) else 20
            if b <= a or n / (b - a) > most:
                r.fix.append(f"captions: cue {i + 1} at {a:.1f} s runs {n} characters in {b - a:.1f} s; at most {most} a second")
            if max(map(len, t.split("\n"))) > 42 or t.count("\n") > 1:
                r.fix.append(f"captions: cue {i + 1} is over 2 lines of 42 characters")
            if i and a < rows[i - 1][1] - 0.001:
                r.fix.append(f"captions: cue {i + 1} starts before the last one ends")
    if not isinstance(doc.get("cards"), list):
        r.fix.append("cards: list every text on screen with its words or code and its seconds fully visible ([] if none)")
    for c in map(part, many(doc.get("cards"))):
        at = c.get("at")
        if not (text(c.get("words")) or text(c.get("code"))):
            r.fix.append(f"card at {at}: has neither words nor code")
            continue
        need, has, high = reading_seconds(c), number(c.get("seconds")), number(c.get("cap_px"))
        if has is None or has + 1e-9 < need:
            r.fix.append(f"card at {at}: needs {need:.1f} s, has {c.get('seconds')}")
        if high is None or high < 30:
            r.fix.append(f"card at {at}: capitals {c.get('cap_px')} px high; at least 30")


def source(e, root, videos):
    """What one line of evidence is: ("file", path), ("page", host) or None when nobody could open it."""
    if not text(e):
        return None
    if e.startswith("https://"):
        host = urlsplit(e).hostname or ""
        return ("page", host.removeprefix("www.")) if "." in host else None
    p = root / e
    return ("file", str(p)) if p.is_file() and p.stat().st_size and sha256(p) not in videos else None


def check_facts(doc, root, videos, r):
    makers, facts = {named(m) for m in many(doc.get("makers"))}, many(doc.get("facts"))
    if not facts and not (doc.get("kind") in ("film", "reel") and text(doc.get("no_claims_because"))):
        r.fix.append("facts: no claim record (a story with no claims says so in no_claims_because)")
    for f in map(part, facts):
        fid, basis = f.get("id"), f.get("basis")
        got = [(e, source(e, root, videos)) for e in many(f.get("evidence"))]
        gone = [e for e, s in got if not s]
        if not text(f.get("says")) or not many(f.get("where")):
            r.fix.append(f"fact {fid}: needs the claim and every place it appears (voice, screen, description)")
        if basis not in ("run", "primary", "secondary"):
            r.fix.append(f"fact {fid}: basis is {basis!r}; it must be run, primary or secondary")
        if not got or any(not text(e) or WEAK_BASIS.search(e) for e in gone):
            r.fix.append(f"fact {fid}: no evidence anyone can open")
        elif gone:
            r.fix.append(f"fact {fid}: evidence {', '.join(gone)} is missing, empty or not evidence")
        elif basis == "run" and not any(s[0] == "file" for _, s in got):
            r.fix.append(f"fact {fid}: a run needs its saved output")
        elif basis == "secondary" and len({s for _, s in got}) < 2:
            r.fix.append(f"fact {fid}: a secondary source needs a second one from somewhere else")
        if f.get("result") != "holds":
            r.fix.append(f"fact {fid}: result is {f.get('result')!r}, not “holds”; correct the video or cut the claim")
        if not named(f.get("checked_by")) or named(f.get("checked_by")) in makers:
            r.fix.append(f"fact {fid}: not checked by someone who didn't make the video")


def check_answers(doc, r, catalogue):
    makers, answers = {named(m) for m in many(doc.get("makers"))}, part(doc.get("checks"))
    for c in (c for c in catalogue if doc.get("kind") in c["kinds"]):
        a = part(answers.get(c["id"]))
        proof = text(a.get("evidence")) and len(re.findall(r"\w", a["evidence"])) > 2
        if a.get("answer") == "no":
            r.fix.append(f"check {c['id']}: no. {c['ask']}")
        elif a.get("answer") == "not applicable" and c.get("can_skip") and proof:
            continue
        elif a.get("answer") != "yes" or not proof:
            r.open.append(f"check {c['id']}: not answered with evidence. {c['ask']}")
        elif c.get("independent") and (not named(a.get("by")) or named(a["by"]) in makers):
            r.open.append(f"check {c['id']}: answered by a maker; someone else must look. {c['ask']}")
    r.fix += [f"check {k}: not a known check" for k in sorted(set(answers) - {c["id"] for c in catalogue})]


def check_finding(g, who, current, makers, r):
    severity, status = named(g.get("severity")), named(g.get("status"))
    at = f"finding {g.get('id')} by {who} at {g.get('at')}"
    if severity not in SEVERITIES:
        r.fix.append(f"{at}: severity is {g.get('severity')!r}, not one of {', '.join(SEVERITIES)}")
    elif severity == "low":
        return
    elif status == "not a fault" and text(g.get("why")) and named(g.get("by")) not in makers | {"", named(who)}:
        return                     # a second independent reviewer looked and disagreed, with the reason
    elif status == "fixed" and current:
        r.fix.append(f"{at}: marked FIXED, but it was found in this very file")
    elif status != "fixed":
        r.fix.append(f"{at} ({severity}): {g.get('status') or 'OPEN'}")


def standing(v, makers, r):
    """The parts this review may score, or None when it does not stand at all."""
    who, seen, why = v.get("reviewer"), part(v.get("inspected")), []
    if not named(who) or named(who) in makers:
        why.append("the reviewer made part of the video")
    if v.get("told") != []:
        why.append("`told` must be []: no target, earlier score or maker's note before the first view")
    if not (all(seen.get(k) is True for k in ("whole_film", "every_cut", "full_size", "phone_size"))
            and (number(seen.get("frames_per_second")) or 0) >= 2):
        why.append("the whole film at 2 or more frames a second, every cut, full size and phone size were not all inspected")
    if why:
        r.open.append(f"review by {who}: does not count; " + "; ".join(why))
        return None
    tests = {}
    for c in map(part, many(v.get("controls"))):
        tests.setdefault(c.get("dimension"), []).append(c.get("caught") is True)
    allowed = {d for d in WEIGHTS if all(tests.get(d, [True]))}
    if "visual" in allowed and "visual" not in tests:
        allowed.discard("visual")
    if "audio_captions" not in tests or not text(seen.get("heard_by")) or DEAF.search(seen["heard_by"]):
        allowed.discard("audio_captions")
    return allowed


def check_reviews(doc, files, r):
    makers, votes = {named(m) for m in many(doc.get("makers"))}, {h: {} for h in files}
    for v in map(part, many(doc.get("reviews"))):
        who, of = v.get("reviewer"), many(v.get("file_sha256"))
        for g in many(v.get("findings")):
            check_finding(part(g), who, any(h in files for h in of), makers, r)
        if len(of) != 1:
            r.fix.append(f"review by {who}: one review is of one file; give it that file's sha256")
            continue
        if of[0] not in files:
            continue               # an earlier cut's review: its findings are carried above, its scores are not
        allowed = standing(v, makers, r)
        if allowed is None:
            continue
        mine = votes[of[0]].setdefault(named(who), {})
        for d, s in part(v.get("scores")).items():
            if s is None or d not in allowed:
                continue
            if d not in WEIGHTS or number(s) is None or not 0 <= s <= 10:
                r.fix.append(f"review by {who}: {d} is {s!r}, not 0 to 10")
            elif not STAMP.search(" ".join(map(str, many(part(v.get("evidence")).get(d))))):
                r.open.append(f"review by {who}: {d} has no timed evidence, so it doesn't count")
            else:                  # the same reviewer twice on one file is one vote, the lower
                mine[d] = min(mine.get(d, Decimal(10)), Decimal(str(s)))
    for h, people in votes.items():
        name = files[h].get("path")
        for d in WEIGHTS:
            need = 1 if d == "audio_captions" else REVIEWS
            got = sorted([p[d] for p in people.values() if d in p][:REVIEWS])    # the first three: no shopping for a fourth
            if len(got) < need:
                r.open.append(f"file {name}: {d} has {len(got)} score(s) that count; {need} needed" + (
                    " from something tested that can hear" if d == "audio_captions" else ""))
            if got:
                mid = len(got) // 2
                r.files[name][d] = got[mid] if len(got) % 2 else (got[mid - 1] + got[mid]) / 2
                if len(got) >= need and r.files[name][d] < FLOOR:
                    r.fix.append(f"file {name}: {d} is {r.files[name][d]}; every part needs at least {FLOOR}")


def check(doc, root, catalogue=None) -> Report:
    r, root = Report(), Path(root)
    catalogue = catalogue if catalogue is not None else json.loads(CHECKS.read_text(encoding="utf-8"))["checks"]
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or doc.get("kind") not in KINDS:
        r.fix.append(f"not a record of this tool: schema must be {SCHEMA!r} and kind one of {', '.join(KINDS)}")
        return r
    makers = doc.get("makers")
    if not isinstance(makers, list) or not makers or not all(text(m) for m in makers):
        r.fix.append("makers: a list of names, everyone who made any part of the video")
    check_mark(doc, r)
    try:
        files = check_files(doc, root, r)
        check_words(doc, root, files, r)
        check_facts(doc, root, files, r)
        check_answers(doc, r, catalogue)
        check_reviews(doc, files, r)
    except (TypeError, ValueError, AttributeError, KeyError, OSError) as e:
        r.fix.append(f"the record could not be read to the end ({type(e).__name__}: {e}); compare it with ready-bar.md")
    return r


def blank(kind, catalogue=None) -> dict:
    """A record to fill in. Nothing in it is an answer, so it can only print REVISE or HOLD."""
    catalogue = catalogue if catalogue is not None else json.loads(CHECKS.read_text(encoding="utf-8"))["checks"]
    extra = {"lesson": {"one_shape_owner_quote": None}, "reel": {"no_claims_because": None},
             "film": {"no_claims_because": None, "max_seconds": None, "length_owner_quote": None}}.get(kind, {})
    return {"schema": SCHEMA, "kind": kind, "title": "", "series": None, "makers": [], **extra,
            "files": [{"path": f"{s}.mp4", "shape": s, "sha256": ""} for s in KINDS[kind]],
            "captions": "captions.srt", "narration": "spoken-words.txt", "cards": None,
            "facts": [{"id": 1, "says": "", "where": [], "basis": "", "evidence": [], "result": "", "checked_by": ""}],
            "checks": {c["id"]: {"ask": c["ask"], "how": c["how"], "answer": "", "by": "", "evidence": ""}
                       for c in catalogue if kind in c["kinds"]},
            "reviews": []}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("record")
    ap.add_argument("--json", dest="out", help="also write the result here")
    ap.add_argument("--new", choices=sorted(KINDS), metavar="KIND", help=f"write a blank record first ({', '.join(KINDS)})")
    a = ap.parse_args(argv)
    path = Path(a.record)
    if a.out and Path(a.out).resolve() == path.resolve():
        ap.error("--json would write over the record")
    if a.out:
        Path(a.out).unlink(missing_ok=True)        # an old result never stands in for this one
    if a.new:
        if path.exists():
            ap.error(f"{path} exists; it is not written over")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(blank(a.new), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if not path.is_file():
        print(f"ready-check: HOLD\nopen  no record at {path}; start one with --new KIND. Without a record it is not ready")
        return 1
    try:
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, RecursionError) as e:
        doc, problem = None, f" ({e})"
    else:
        problem = ""
    r = check(doc, path.resolve().parent)
    if problem:
        r.fix = [f"{path} is not readable JSON{problem}"]
    verdict = r.verdict()
    shown = lambda d: format(d.quantize(Decimal("0.01"), rounding="ROUND_FLOOR"), "f")
    print(f"ready-check: {verdict}")
    if r.score is None:
        print("score: none; something is unjudged, so no total may be quoted")
    else:
        print(f"score: {shown(r.score)} of 100 (release mark {r.mark}{f' for {r.series}' if r.series else ''}, target {TARGET}, "
              f"pass mark {PASS_MARK}, at least {FLOOR} in each part)")
        if verdict == "READY" and r.score < TARGET:
            print(f"say   {doc['title']!r} is ready at {shown(r.score)}, by the owner's mark for {r.series}; "
                  f"it is under the {TARGET} target, so it is not 9.5")
        for name, total in r.totals().items():
            print(f"  {name}: {shown(total)}; " + ", ".join(f"{d} {m}" for d, m in r.files[name].items()))
    print("".join(f"note  {x}\n" for x in r.notes) + "".join(f"fix   {x}\n" for x in r.fix) + "".join(f"open  {x}\n" for x in r.open), end="")
    if a.out:
        Path(a.out).write_text(json.dumps({
            "schema": "eav.ready-result/1", "verdict": verdict, "score": shown(r.score) if r.score is not None else None,
            "title": part(doc).get("title"), "series": part(doc).get("series"), "release_mark": str(r.mark),
            "target_met": verdict == "READY" and r.score >= TARGET,
            "files": {n: {d: str(m) for d, m in p.items()} for n, p in r.files.items()} if r.score is not None else {},
            "fix": r.fix, "open": r.open, "notes": r.notes}, indent=1) + "\n", encoding="utf-8")
    return 0 if verdict == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
