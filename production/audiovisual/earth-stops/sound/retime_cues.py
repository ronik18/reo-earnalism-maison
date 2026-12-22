#!/usr/bin/env python3
"""Re-derive every time of the Earth-stops cue sheet from the measured narration timing.

  python3 -I retime_cues.py            print the computed tables (markdown) to stdout; writes nothing
  python3 -I retime_cues.py --write    rewrite the generated blocks of cue-sheet-v2.md in place
  python3 -I retime_cues.py --check    exit 0 only when cue-sheet-v2.md holds exactly the blocks this run computes
                                       from the timing file, the v1 times are reproduced from the plan grid, and no
                                       hard rule is broken; otherwise print what is stale or broken and exit 1
  python3 -I retime_cues.py --json     print every computed time as JSON (seconds), for a mixing script
  --timing FILE                        another timing file (default ../timing/timing-v1.json), e.g. after a re-take
  --sheet FILE                         the sheet --write and --check act on (default cue-sheet-v2.md); version 3 is
                                       python3 -I retime_cues.py --timing ../timing/timing-v4.json --sheet cue-sheet-v3.md
                                       --against ../timing/timing-v1.json --write
  --overrides FILE                     the timing file's overrides (default: timing-overrides-vN.json beside timing-vN.json,
                                       timing-overrides.json for timing-v1.json); its "anchors" map a plan cue's word that a
                                       later script no longer speaks to the word that took its place
  --against FILE                       an earlier timing file; with it the sheet also holds a generated block "moved"
                                       (what moved against that file). Without it the output is exactly what version 2 holds.

A cue whose anchor word is no longer spoken (script v7.2 to v7.4 replaced sentences) and has no override is placed on the
word at the plan's own position (0.4 s a word, the same nearest-offset rule) and listed as a NOTE; nothing is silent.

Nothing is typed by hand: each cue is an anchor (a shot's first word, a manifest cue at its plan offset, the start or
end of a measured pause, the end card) and its time is read from the timing file's word times. The same anchors
evaluated on the 150 words a minute plan grid (the timing file's plan_150_s per shot) give the v1 times; --check
requires them to match the times printed in cue-sheet-v1.md, which proves the anchors are v1's.

Reads: timing/timing-v1.json (schema earth-stops.timing/1), docs/media-studio/flagship/earth-stops/check-manifest.py
(only its table 2 cue rows, loaded as make_timing.py loads it), sound/cue-sheet-v1.md (--check only).
Writes: only the sheet named by --sheet (default sound/cue-sheet-v2.md), only with --write, only between its retime markers. Standard library only.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = HERE.parents[3]
TIMING = EARTH / "timing" / "timing-v1.json"
CHECKER = ROOT / "docs/media-studio/flagship/earth-stops/check-manifest.py"
SHEET = HERE / "cue-sheet-v2.md"
V1 = HERE / "cue-sheet-v1.md"

REST_S = 0.4          # v1: a 0.4 s music rest on "stops"
WHOOSH_S = 0.6        # v1: E2 sits in the last 0.6 s of P4, P5, P6, P8
TICK_MERGE_S = 2.0    # v1: two readouts less than 2 s apart share one tick
DUCK_BRIDGE_S = 1.7   # skills/earnalism-audiovisual/software/eav/cue.py:139 (pauses shorter than this keep the score down)
MUSIC_MAX_S = 240.0   # production/audiovisual/rates.json music.basis: cues up to 240 s


def norm(s):
    return re.sub(r"[^0-9a-z]", "", s.lower())


def mmss(sec):
    cs = int(round(sec * 100))
    return f"{cs // 6000}:{(cs % 6000) / 100:05.2f}"


def dur(sec):
    return f"{sec:.2f} s"


# ------------------------------------------------------------------ anchors
# ("zero",) ("end",) ("card",) ("fw", shot) ("cue", shot, plan_offset_s) ("ps", "P1") ("pe", "P1") ("off", anchor, delta_s)
ZERO, END, CARD = ("zero",), ("end",), ("card",)


def FW(n):
    return ("fw", n)


def CUE(n, off):
    return ("cue", n, off)


def PS(p):
    return ("ps", p)


def PE(p):
    return ("pe", p)


def OFF(a, d):
    return ("off", a, d)


# music cues: id, in, out, shots, energy steps [(label, anchor or None)]
CUES = [
    ("M01", ZERO, CUE(2, 1.6), "01-02", [("2", ZERO)]),
    ("M02", OFF(CUE(2, 1.6), REST_S), PS("P1"), "02-04", [("1", OFF(CUE(2, 1.6), REST_S))]),
    ("M03", PE("P1"), FW(13), "05-12", [("2", PE("P1")), ("1 (floor)", FW(10))]),
    ("M04", FW(14), PS("P2"), "14", [("1", FW(14)), ("2", CUE(14, 10.0))]),
    ("M05", PE("P2"), PS("P3"), "15-19", [("2", PE("P2")), ("falling to 1 (no anchor in v1)", None)]),
    ("M06", PE("P3"), FW(29), "20-28", [("1", PE("P3")), ("2", FW(21))]),
    ("M07", FW(30), FW(36), "30-35", [("1", FW(30))]),
    ("M08", FW(36), FW(42), "36-41", [("2", FW(36)), ("1", FW(39))]),
    ("M09", FW(43), FW(49), "43-48", [("2", FW(43)), ("1 (floor)", FW(48))]),
    ("M10", FW(49), FW(51), "49-50", [("2", FW(49))]),
    ("M11", FW(51), CUE(52, 6.0), "51-52", [("1", FW(51))]),
    ("M12", PE("P10"), FW(58), "53-57", [("2", FW(53))]),
    ("M13", FW(59), PS("P12"), "59-64", [("2", FW(59)), ("3", FW(60)), ("2", FW(63)), ("thinning to 0", FW(64))]),
    ("M14", CARD, END, "65", [("1 (optional), fading to 0", CARD)]),
]

# score sections (v1 section 2): name, first shot (None = the master's start), mood-free; the end is the next start
SECTIONS = [
    ("Hook", None, "01-02"), ("The question", 3, "03-04"), ("Case one: the ground stops", 5, "05-14"),
    ("Case two: the slow fade", 15, "15-19"), ("Case three opens", 20, "20"), ("Case three: the sky", 21, "21-32"),
    ("Case three: the weather", 33, "33-35"), ("Case three: the magnetic field", 36, "36-42"),
    ("Case three: the sea and the Moon", 43, "43-48"), ("Case three: the satellites", 49, "49-50"),
    ("Case three: could anything do this", 51, "51-52"), ("The answer", 53, "53-58"),
    ("The real Earth", 59, "59-63"), ("Ending", 64, "64-65"),
]
SECTION_ENERGY = {  # v1 section table, energy column
    "Hook": "2, then 1 after the rest", "The question": "1", "Case one: the ground stops": "2, 1, 0 (shot 13), 1 rising to 2 (shot 14)",
    "Case two: the slow fade": "2 falling to 1", "Case three opens": "1", "Case three: the sky": "2, 0 (shot 29), 1 (shots 30 to 32)",
    "Case three: the weather": "1", "Case three: the magnetic field": "2, 1, 0 (shot 42)",
    "Case three: the sea and the Moon": "2, then 1 from shot 48", "Case three: the satellites": "2",
    "Case three: could anything do this": "1, out from the card swap", "The answer": "2, 0 (shot 58)",
    "The real Earth": "up to 3, then 2", "Ending": "1 falling to 0"}

PAUSE_TREATMENT = {
    "P1": "fully off", "P2": "fully off", "P3": "fully off",
    "P4": "music at floor; one soft whoosh (E2) in the last 0.6 s", "P5": "music at floor; whoosh", "P6": "music at floor; whoosh",
    "P7": "inside the shot 42 music-out span; fully off, no whoosh", "P8": "music at floor; whoosh", "P9": "music at floor, no effect",
    "P10": "inside the shot 52 music-out span; fully off", "P11": "music at floor, no swell",
    "P12": "fully off: the silent closing hold"}
WHOOSH_PAUSES = {"P4": 21, "P5": 33, "P6": 36, "P8": 49}   # pause -> the shot whose title arrives (v1 section 4, E2)

# E3 (conditional low drone): v1's shot list, never in the music-out spans
E3_SHOTS = [20, 23, 24, 26, 27, 36, 40, 43, 44, 45, 46, 56, 57]

# E1 ticks: (shot, [plan offsets of the readouts it carries], which of a shared pair keeps the tick, label). These are
# v1's 31 ticks. A pair is two manifest cues that v1 gave one tick (v1 took the first for shot 30, the last for shot 45).
TICKS = [
    (1, [4.4], "first", "1,674 km/h"), (8, [4.0], "first", "1,184 km/h marker"), (10, [1.2], "first", "equator bar 465 m/s"),
    (10, [3.2], "first", '"more than 4x"'), (11, [4.0], "first", '"24 x"'), (12, [7.2], "first", '"about a third of a percent"'),
    (16, [4.0], "first", "6,378 km"), (16, [6.4], "first", "6,357 km"), (16, [9.6], "first", '"about 21 km"'),
    (21, [4.0], "first", "23 h 56 min"), (21, [7.2], "first", "24 h"), (25, [4.0], "first", "24-hour day (the check sum)"),
    (30, [7.6], "first", "29.5 days"), (30, [13.6, 14.8], "first", "-178 C and +117 C (one tick for the pair)"),
    (32, [2.4], "first", '"about 12 x"'), (39, [11.2], "first", "30,000 years"), (41, [1.6], "first", "243 Earth days"),
    (41, [7.2], "first", "59 Earth days"), (44, [6.0], "first", "every 12 h 25 min"),
    (45, [10.0, 11.6], "last", '"today" row and "about every 13.7 days" (one tick for the pair)'),
    (47, [4.8], "first", "3.8 cm a year"), (49, [2.4], "first", "altitude 35,786 km"), (50, [8.8], "first", "lap clock 23 h 56 min"),
    (51, [4.4], "first", "2.14 x 10^29 J"), (51, [8.0], "first", "roughly 360 million years"), (51, [12.4], "first", "at the 2024 rate"),
    (54, [6.8], "first", "1,674 km/h"), (60, [4.0], "first", "about 2 ms"), (60, [11.6], "first", "since around 1820"),
    (63, [2.0], "first", "1.78 ms per century"), (63, [10.0], "first", "1.09 ms per century"),
]

# From timing v6 (script v7.6 on) shot 60 speaks 1.3 milliseconds and no year 1820: its first tick is renamed and its
# second is dropped. Earlier timing files keep v1's ticks, so the recorded cue sheets still check.
SHOT60_FROM_V6 = (60, [4.0], "first", "about 1.3 ms")


def ticks_for(timing_name):
    m = re.fullmatch(r"timing-v(\d+)\.json", timing_name)
    if not m or int(m.group(1)) < 6:
        return TICKS
    return [SHOT60_FROM_V6 if t[0] == 60 and t[1] == [4.0] else t for t in TICKS if not (t[0] == 60 and t[1] == [11.6])]


# ------------------------------------------------------------------ timing
class Timing:
    def __init__(self, path, overrides=None):
        self.path = Path(path)
        self.fallbacks = {}               # (shot, offset) -> (anchor word, spoken word placed on)
        self.anchor_map = {}
        if overrides is None:
            m = re.fullmatch(r"timing-v(\d+)\.json", self.path.name)
            cand = self.path.parent / ("timing-overrides.json" if self.path.name == "timing-v1.json" else f"timing-overrides-v{m.group(1)}.json") if m else None
            overrides = cand if cand is not None and cand.is_file() else None
        self.overrides_name = None if overrides is None else Path(overrides).name
        if overrides is not None:
            self.anchor_map = (json.loads(Path(overrides).read_text(encoding="utf-8")).get("anchors") or {})
        raw = self.path.read_bytes()
        self.sha = hashlib.sha256(raw).hexdigest()
        d = json.loads(raw)
        if d.get("schema") != "earth-stops.timing/1":
            raise SystemExit(f"{path}: schema is {d.get('schema')!r}, not earth-stops.timing/1")
        self.d = d
        w = d["words"]
        self.text, self.ws, self.we = w["text"], w["start_s"], w["end_s"]
        self.shots = d["shots"]
        self.master_s = d["totals"]["master_s"]
        self.pauses = {p["id"]: p for p in d["pauses"]}
        self.ps = {}                      # plan grid: shot -> plan start (150 words a minute)
        acc = 0.0
        for s in self.shots:
            self.ps[s["shot"]] = acc
            acc += s["plan_150_s"]
        self.plan_total = acc
        self._cues = None

    def manifest_cues(self, shot):
        if self._cues is None:
            spec = importlib.util.spec_from_file_location("check_manifest", CHECKER)
            mod = importlib.util.module_from_spec(spec)
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    spec.loader.exec_module(mod)
                except SystemExit:            # the checker exits 1 on its own 140 words a minute finding
                    pass
            self._cues = {n: mod.cues(mod.rows2[n], 0, 0, False) for n in mod.rows2}
        return self._cues[shot]

    def shot(self, n):
        return self.shots[n - 1]

    def cue_time(self, n, off):
        """The master time of the manifest cue of shot n at plan offset `off`: a spoken anchor on the word nearest the
        plan's offset (make_timing.py's rule), an unspoken [t] cue at the shot's start plus the offset."""
        s = self.shot(n)
        rows = [q for q in self.manifest_cues(n) if abs(q[0] - off) < 1e-6]
        if not rows:
            raise KeyError(f"shot {n} has no manifest cue at offset {off}")
        _, anchor, _, _ = rows[0]
        if anchor == "t":
            return s["start_s"] + off
        w0, nw = s["first_word"] - 1, s["words"]
        spoken = (self.anchor_map.get(str(n)) or {}).get(anchor, {}).get("word", anchor)
        hits = [j for j in range(nw) if norm(self.text[w0 + j]) == norm(spoken)]
        if not hits:
            # the script no longer speaks the anchor word and no override names its successor: the word at the plan's position
            j = min(range(nw), key=lambda j: (abs(0.4 * j - off), j))
            self.fallbacks[(n, off)] = (anchor, self.text[w0 + j])
            return self.ws[w0 + j]
        j = min(hits, key=lambda j: (abs(0.4 * j - off), j))
        return self.ws[w0 + j]

    def pause(self, pid):
        p = self.pauses[pid]
        lw = p["last_word"]               # 0-based index of the last word before the pause
        start = self.we[lw]
        end = start + p["measured_ms"] / 1000 if p["kind"] == "closing" else self.ws[lw + 1]
        return start, end

    def at(self, a):
        k = a[0]
        if k == "zero":
            return 0.0
        if k == "end":
            return self.master_s
        if k == "card":
            return self.shots[-1]["start_s"]
        if k == "fw":
            return self.shot(a[1])["first_word_start_s"]
        if k == "cue":
            return self.cue_time(a[1], a[2])
        if k in ("ps", "pe"):
            return self.pause(a[1])[0 if k == "ps" else 1]
        if k == "off":
            return self.at(a[1]) + a[2]
        raise ValueError(a)

    def v1(self, a):
        """The same anchor on the 150 words a minute plan grid (what cue-sheet-v1.md printed)."""
        k = a[0]
        if k == "zero":
            return 0.0
        if k == "end":
            return self.plan_total
        if k == "card":
            return self.ps[65]
        if k == "fw":
            return self.ps[a[1]]
        if k == "cue":
            return self.ps[a[1]] + a[2]
        if k in ("ps", "pe"):
            p = self.pauses[a[1]]
            end = self.ps[p["shot"]] + self.shot(p["shot"])["plan_150_s"]
            return end - p["planned_ms"] / 1000 if k == "ps" else end
        if k == "off":
            return self.v1(a[1]) + a[2]
        raise ValueError(a)


# ------------------------------------------------------------------ computation
def compute(T):
    R = {}
    R["basis"] = {"timing_file": T.path.name, "timing_sha256": T.sha, "master_s": T.master_s, "plan_total_s": T.plan_total,
                  "shots": len(T.shots), "words": len(T.text)}
    secs = []
    for i, (name, first, shots) in enumerate(SECTIONS):
        a = ZERO if first is None else FW(first)
        b = END if i + 1 == len(SECTIONS) else (FW(SECTIONS[i + 1][1]))
        secs.append({"name": name, "shots": shots, "start": T.at(a), "end": T.at(b), "v1_start": T.v1(a), "v1_end": T.v1(b)})
    R["sections"] = secs
    ps = []
    for pid in sorted(T.pauses, key=lambda x: int(x[1:])):
        p = T.pauses[pid]
        s, e = T.pause(pid)
        ps.append({"id": pid, "shot": p["shot"], "start": s, "end": e, "length": e - s, "planned": p["planned_ms"] / 1000,
                   "kind": p["kind"], "treatment": PAUSE_TREATMENT[pid], "v1_start": T.v1(PS(pid)), "v1_end": T.v1(PE(pid))})
    R["pauses"] = ps
    sil = [("Rest at \"stops\"", "shot 02", CUE(2, 1.6), OFF(CUE(2, 1.6), REST_S), "music rest (0.4 s)"),
           ("[unknown] S15", "shot 13", FW(13), FW(14), "music out"), ("[unknown] S33", "shot 29", FW(29), FW(30), "music out"),
           ("[unknown] S50", "shot 42", FW(42), FW(43), "music out (includes P7)"),
           ("Card swap", "shot 52", CUE(52, 6.0), PE("P10"), "music out (includes P10)"),
           ("\"None of this is a forecast\"", "shot 58", FW(58), FW(59), "music out"),
           ("End card", "shot 65", CARD, END, "optional soft tone, or silence")]
    R["silences"] = [{"name": n, "where": w, "start": T.at(a), "end": T.at(b), "length": T.at(b) - T.at(a), "treatment": t,
                      "v1_start": T.v1(a), "v1_end": T.v1(b)} for n, w, a, b, t in sil]
    cues = []
    for cid, a, b, shots, en in CUES:
        energy = [{"level": lab, "from": None if an is None else T.at(an)} for lab, an in en]
        cues.append({"id": cid, "start": T.at(a), "end": T.at(b), "length": T.at(b) - T.at(a), "shots": shots, "energy": energy,
                     "v1_start": T.v1(a), "v1_end": T.v1(b)})
    R["music"] = cues
    wh = []
    for pid, shot in WHOOSH_PAUSES.items():
        s, e = T.pause(pid)
        wh.append({"id": "E2", "pause": pid, "shot": shot, "time": e - WHOOSH_S, "v1_time": T.v1(OFF(PE(pid), -WHOOSH_S)),
                   "pause_length": e - s})
    R["whoosh"] = wh
    spans, cur = [], None
    for n in E3_SHOTS:
        if cur and cur["last"] == n - 1:
            cur["last"] = n
        else:
            cur = {"first": n, "last": n}
            spans.append(cur)
    R["e3"] = [{"shots": f"{c['first']:02d}" if c["first"] == c["last"] else f"{c['first']:02d}-{c['last']:02d}",
                "start": T.at(FW(c["first"])), "end": T.at(FW(c["last"] + 1)), "v1_start": T.v1(FW(c["first"])),
                "v1_end": T.v1(FW(c["last"] + 1))} for c in spans]
    ticks = []
    for shot, offs, keep, label in ticks_for(T.path.name):
        times = [T.cue_time(shot, o) for o in offs]
        v1t = [T.ps[shot] + o for o in offs]
        i = 0 if keep == "first" else -1
        ticks.append({"shot": shot, "offsets": offs, "label": label, "time": times[i], "v1_time": v1t[i], "members": times})
    ticks.sort(key=lambda t: t["time"])
    for i, t in enumerate(ticks, 1):
        t["n"] = i
    R["ticks"] = ticks
    R["findings"] = findings(T, R)
    return R


def inside(t, a, b):
    return a - 1e-9 <= t <= b + 1e-9


def findings(T, R):
    """Conflicts between a v1 instruction and the measured timing, and rule checks. Informational lines start with
    'CONFLICT', 'NOTE' or 'RULE'; a line starting 'HARD' fails --check."""
    out = []
    pauses = {p["id"]: p for p in R["pauses"]}
    for p in R["pauses"]:
        short = p["planned"] - p["length"]
        if short > 0.05:
            out.append(f"CONFLICT {p['id']} (shot {p['shot']:02d}): v1 plans {p['planned']:.1f} s and treats it as \"{p['treatment']}\"; "
                       f"the measured gap is {p['length']:.2f} s ({short:.2f} s short), so there is no pause to hold the music at its floor in.")
        if p["length"] > DUCK_BRIDGE_S:
            out.append(f"NOTE {p['id']}: {p['length']:.2f} s is longer than the {DUCK_BRIDGE_S} s the `cue` ducker bridges (cue.py:139), "
                       "so a score left running would start to rise in it; v1 treats it as fully off, which the arrangement must do itself.")
        if p["length"] > p["planned"] + 0.05 and p["kind"] != "closing":
            out.append(f"NOTE {p['id']}: measured {p['length']:.2f} s is longer than planned {p['planned']:.1f} s.")
        if p["kind"] == "closing" and abs(p["length"] - p["planned"]) > 0.05:
            out.append(f"NOTE {p['id']}: the closing hold is {p['length']:.2f} s against v1's {p['planned']:.1f} s (root's override in "
                       "timing-overrides.json); v1's \"fully off\" holds, only longer.")
    for w in R["whoosh"]:
        if w["pause_length"] < WHOOSH_S:
            out.append(f"CONFLICT E2 at {w['pause']}: the pause is {w['pause_length']:.2f} s, shorter than the {WHOOSH_S} s whoosh.")
    off_windows = [("P1", pauses["P1"]), ("P2", pauses["P2"]), ("P3", pauses["P3"]), ("P10", pauses["P10"]), ("P12", pauses["P12"])]
    spans = [(s["name"], s["start"], s["end"]) for s in R["silences"] if s["name"].startswith(("[unknown]", "Card swap", "\"None"))]
    any_pause = [(p["id"], p["start"], p["end"]) for p in R["pauses"]]
    for t in R["ticks"]:
        for nm, a, b in spans:
            if inside(t["time"], a, b):
                out.append(f"CONFLICT tick {t['n']} ({t['label']}, shot {t['shot']:02d}) at {mmss(t['time'])} falls inside {nm} "
                           f"({mmss(a)} to {mmss(b)}); v1: the three silences hold no tick.")
        for nm, a, b in any_pause:
            if inside(t["time"], a, b):
                out.append(f"CONFLICT tick {t['n']} ({t['label']}, shot {t['shot']:02d}) at {mmss(t['time'])} falls inside {nm}; "
                           "v1: no tick sits in a pause.")
    for a, b in zip(R["ticks"], R["ticks"][1:]):
        if b["time"] - a["time"] < TICK_MERGE_S - 1e-9:
            out.append(f"RULE ticks {a['n']} and {b['n']} ({a['label']} / {b['label']}) are {b['time'] - a['time']:.2f} s apart, under v1's "
                       f"{TICK_MERGE_S:.0f} s: v1's rule says they share one tick; v1 does not say which time the shared tick takes "
                       "(it kept the first in shot 30 and the last in shot 45). Not merged here; root decides.")
    for c in R["music"]:
        if c["length"] > MUSIC_MAX_S:
            out.append(f"HARD {c['id']} is {c['length']:.1f} s, longer than the {MUSIC_MAX_S:.0f} s one `job music` item may run.")
        if c["length"] <= 0:
            out.append(f"HARD {c['id']} has no length ({mmss(c['start'])} to {mmss(c['end'])}).")
    for a, b in zip(R["music"], R["music"][1:]):
        if a["end"] > b["start"] + 1e-9:
            out.append(f"HARD {a['id']} ends at {mmss(a['end'])}, after {b['id']} starts at {mmss(b['start'])}.")
    for (n, off), (anchor, word) in sorted(T.fallbacks.items()):
        out.append(f"NOTE shot {n:02d} cue at plan offset {off:.1f} s: its anchor word {anchor!r} is no longer spoken and no override names "
                   f"its successor; placed on {word!r}, the word at the plan's own position (0.4 s a word). Root may name the word in timing-overrides.")
    longest = max(R["music"], key=lambda c: c["length"])
    out.append(f"RULE longest music cue {longest['id']} {longest['length']:.2f} s; limit {MUSIC_MAX_S:.0f} s per `job music` item.")
    shortest = min(R["music"][:-1], key=lambda c: c["length"])
    out.append(f"RULE shortest music cue before the end card {shortest['id']} {shortest['length']:.2f} s.")
    return out


# ------------------------------------------------------------------ markdown
def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"] +
                     ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def shift(a, b):
    d = a - b
    return f"{d:+.2f}"


def blocks(R):
    B = {}
    b = R["basis"]
    B["basis"] = (f"Timing file `{b['timing_file']}` sha256 `{b['timing_sha256'][:16]}`; {b['shots']} shots, {b['words']} words; "
                  f"master {b['master_s']:.2f} s = {mmss(b['master_s'])} (the 150 words a minute plan was {b['plan_total_s']:.2f} s = {mmss(b['plan_total_s'])}). "
                  "Every time below is a master time read from the word times; \"v1\" is the same anchor on the 150 words a minute grid, "
                  "and \"shift\" is measured minus v1.")
    B["sections"] = table(["Section", "Shots", "Start", "End", "Length", "Energy (v1 design level)", "v1 start", "shift"],
                          [[s["name"], s["shots"], mmss(s["start"]), mmss(s["end"]), dur(s["end"] - s["start"]), SECTION_ENERGY[s["name"]],
                            mmss(s["v1_start"]), shift(s["start"], s["v1_start"])] for s in R["sections"]])
    B["pauses"] = table(["Mark", "Shot", "Start", "End", "Measured", "v1 plan", "Treatment (music and effects), v1"],
                        [[p["id"], f"{p['shot']:02d}", mmss(p["start"]), mmss(p["end"]), dur(p["length"]), dur(p["planned"]), p["treatment"]]
                         for p in R["pauses"]])
    B["silences"] = table(["Mark", "Where", "Start", "End", "Length", "Treatment", "v1 start"],
                          [[s["name"], s["where"], mmss(s["start"]), mmss(s["end"]), dur(s["length"]), s["treatment"], mmss(s["v1_start"])]
                           for s in R["silences"]])
    B["music"] = table(["Cue", "In", "Out", "Length", "Shots", "Energy (level from time)", "v1 in", "v1 out"],
                       [[c["id"], mmss(c["start"]), mmss(c["end"]), dur(c["length"]), c["shots"],
                         ", ".join(e["level"] + ("" if e["from"] is None else f" from {mmss(e['from'])}") for e in c["energy"]),
                         mmss(c["v1_start"]), mmss(c["v1_end"])] for c in R["music"]])
    B["whoosh"] = table(["Id", "Time", "In pause", "Shot title arriving", "Pause length", "v1 time"],
                        [[w["id"], mmss(w["time"]), w["pause"], f"{w['shot']:02d}", dur(w["pause_length"]), mmss(w["v1_time"])]
                         for w in R["whoosh"]])
    B["e3"] = table(["Id", "Shots", "Start", "End", "v1 start"],
                    [["E3 (only if the score has no drone)", e["shots"], mmss(e["start"]), mmss(e["end"]), mmss(e["v1_start"])] for e in R["e3"]])
    B["ticks"] = table(["#", "Time", "Shot", "Readout", "v1 time", "shift"],
                       [[t["n"], mmss(t["time"]), f"{t['shot']:02d}", t["label"], mmss(t["v1_time"]), shift(t["time"], t["v1_time"])]
                        for t in R["ticks"]])
    B["findings"] = "\n".join(f"- {f}" for f in R["findings"])
    return B


def moved_block(R, P):
    """What moved between two computations of the same sheet (P = the earlier one)."""
    rows = []

    def add(kind, ident, a, b):
        if a is not None and b is not None:
            rows.append((kind, ident, a, b))
    for c0, c1 in zip(P["music"], R["music"]):
        add("music in", c1["id"], c0["start"], c1["start"])
        add("music out", c1["id"], c0["end"], c1["end"])
    for p0, p1 in zip(P["pauses"], R["pauses"]):
        add("pause start", p1["id"], p0["start"], p1["start"])
    for s0, s1 in zip(P["silences"], R["silences"]):
        add("silence start", s1["name"], s0["start"], s1["start"])
    for w0, w1 in zip(P["whoosh"], R["whoosh"]):
        add("whoosh", w1["pause"], w0["time"], w1["time"])
    pt = {(t["shot"], tuple(t["offsets"])): t for t in P["ticks"]}
    for t1 in R["ticks"]:
        t0 = pt.get((t1["shot"], tuple(t1["offsets"])))
        if t0:
            add("tick", f"{t1['label']} (shot {t1['shot']:02d})", t0["time"], t1["time"])
    head = ["Kind", "Item", "Earlier", "Now", "Moved"]
    body = table(head, [[k, i, mmss(a), mmss(b), shift(b, a)] for k, i, a, b in rows])
    mx = max(rows, key=lambda r: abs(r[3] - r[2]))
    mn = [r for r in rows if abs(r[3] - r[2]) < 0.005]
    summary = (f"{len(rows)} times compared; {len(mn)} unchanged; largest move {shift(mx[3], mx[2])} s ({mx[0]} {mx[1]}); "
               f"master {P['basis']['master_s']:.2f} s to {R['basis']['master_s']:.2f} s ({shift(R['basis']['master_s'], P['basis']['master_s'])} s).")
    return summary + "\n\n" + body


def wrap(name, body):
    return f"<!-- retime:begin {name} -->\n{body}\n<!-- retime:end {name} -->"


BLOCK = re.compile(r"<!-- retime:begin (\w+) -->\n(.*?)\n<!-- retime:end \1 -->", re.S)


def v1_selfcheck(T, R):
    """Every v1 time the anchors reproduce must be printed in cue-sheet-v1.md."""
    text = V1.read_text(encoding="utf-8")
    want = set()
    for s in R["sections"]:
        want |= {s["v1_start"]}
    for p in R["pauses"]:
        want |= {p["v1_start"], p["v1_end"]}
    for s in R["silences"]:
        want |= {s["v1_start"], s["v1_end"]}
    for c in R["music"]:
        want |= {c["v1_start"], c["v1_end"]}
    for w in R["whoosh"]:
        want.add(w["v1_time"])
    # E3's times are not printed in v1 (it lists shots only), so they are not checked against it
    for t in R["ticks"]:
        want.add(t["v1_time"])
    missing = sorted({f"{int(round(x * 10)) // 600}:{(int(round(x * 10)) % 600) / 10:04.1f}" for x in want} - set(re.findall(r"\b\d:\d\d\.\d\b", text)))
    return missing


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--timing", default=str(TIMING))
    ap.add_argument("--sheet", default=str(SHEET))
    ap.add_argument("--overrides", default=None)
    ap.add_argument("--against", default=None)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    g.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    T = Timing(a.timing, a.overrides)
    sheet = Path(a.sheet)
    try:
        R = compute(T)
        P = compute(Timing(a.against)) if a.against else None
    except KeyError as e:
        print(f"HARD anchor not found: {e}")
        return 1
    B = blocks(R)
    if P is not None:
        B["moved"] = moved_block(R, P)
    if a.json:
        print(json.dumps(R, indent=1, ensure_ascii=False))
        return 0
    if a.write:
        if not sheet.is_file():
            print(f"{sheet} does not exist: write its prose and the retime markers first")
            return 1
        text = sheet.read_text(encoding="utf-8")
        have = {m.group(1) for m in BLOCK.finditer(text)}
        if have != set(B):
            print(f"{sheet.name} has blocks {sorted(have)}, this script writes {sorted(B)}")
            return 1
        sheet.write_text(BLOCK.sub(lambda m: wrap(m.group(1), B[m.group(1)]), text), encoding="utf-8")
        print(f"wrote {len(B)} blocks into {sheet.name} from {T.path.name}")
        return 0
    if a.check:
        bad = []
        if not sheet.is_file():
            print(f"{sheet.name} is missing")
            return 1
        have = {m.group(1): m.group(2) for m in BLOCK.finditer(sheet.read_text(encoding="utf-8"))}
        for name, body in B.items():
            if name not in have:
                bad.append(f"block {name} is missing from {sheet.name}")
            elif have[name] != body:
                bad.append(f"block {name} is stale (the timing file or this script changed): rerun with --write")
        missing = v1_selfcheck(T, R)
        if missing:
            bad.append("v1 times these anchors give that cue-sheet-v1.md does not print: " + ", ".join(missing))
        bad += [f for f in R["findings"] if f.startswith("HARD")]
        for line in bad:
            print("FAIL " + line)
        print(f"{'FAIL' if bad else 'OK'}: {len(B)} blocks, {len(R['music'])} music cues, {len(R['ticks'])} ticks, "
              f"{len(R['pauses'])} pauses, {sum(f.startswith('CONFLICT') for f in R['findings'])} conflict(s) with v1 listed in the sheet")
        return 1 if bad else 0
    for name, body in B.items():
        print(f"## {name}\n\n{body}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
