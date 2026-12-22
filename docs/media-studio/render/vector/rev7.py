#!/usr/bin/env python3
"""Revision of one diagram shot for timing v7 (22 December 2026): shot 60, revision shot-60-v7r1. Maker's state: nothing here is
accepted, and the accepted build and the timing v6 revisions (rev6.py, shots-v6/) stand by hash and are not edited.

  rev7.py 60 --retime | --check | --cues | --out DIR | --stills DIR --frame F [F ...]

The sentence (owner's choice of 22 December, the longer line): "In 2015 the average day was about 1.3 milliseconds longer than
86,400 seconds, but in several years since then it has averaged slightly shorter than that."

  first beat    rev6.scene_60, unchanged: the planet, day ring and seam, the zoomed axis 0 to 3 ms, one amber bar to 1.3 labelled
                `about 1.3 ms`, the mark `2015` under the bar, the zoom note, the source line, the corner tag `In 2015`.
  second beat   on `but`: the zero row runs on to the right of the 2015 bar, six year ticks stand on it and the label `2020 to 2025`
                comes in. For `slightly shorter`: one bar per year hangs under the zero row, drawn TO THE SAME SCALE as the 2015 bar
                (px per ms of the same axis; no magnification), in the data colour, never amber; and the label `slightly shorter`.
                The six values are the annual means of ledger row F-44 (arithmetic A2.22), carried by the spec's second `note` cue
                (`args.values_ms`). A value smaller on this scale than the zero row's own stroke is not drawn as an amount (2020:
                0.005 ms is 0.8 px): its tick stands on the row and nothing hangs under it. Nothing is drawn for 2016 to 2019 (longer
                than 86,400 s) and nothing joins the 2015 bar to the later group.

Word times: the spoken cues stand on the RECOGNISER's word starts on narration master v7 (the cue's `args.heard_s`, copied from
voice/pickups-20261222-v7.json, `recognisers.word_starts_in_master_s`), because the generator's word times of this take are not
acoustic after `2015` (review finding E6R-15). They are applied by re-timing against the timing file with those word starts put in
place of the generator's, so every rule of retime.retime (order, reading time before the end, log) holds as in the lane.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pictures as P      # noqa: E402
import rollout as RO      # noqa: E402
import retime as RT       # noqa: E402
import spec as S          # noqa: E402
import finish as F        # noqa: E402
import grounds as G       # noqa: E402
import rev6 as R6         # noqa: E402

ROOT = RT.ROOT
TIMING7 = ROOT / "production/audiovisual/earth-stops/timing/timing-v7.json"
TIMING7_SHA256 = "0eaf4895c05f99fde979d00dae9a10a0752f3e6be2ff549326805ebdf0cc6207"
HEARD = ROOT / "production/audiovisual/earth-stops/voice/pickups-20261222-v7.json"      # the recogniser's word starts (passage 12)
SPECS = HERE / "shots-v7"
REVISIONS = {60: "shot-60-v7r1"}
SPEC_FILES = {60: "shot-60.json"}
W, H, FPS = P.W, P.H, P.FPS
T, L = P.T, P.L
fade, hs = P.fade, RO.hs
INK, INK2, DATA = RO.INK, RO.INK2, RO.DATA
LEAD = RO.LEAD
AX60, Y60_0, Y60_3, BAR60 = R6.AX60, R6.Y60_0, R6.Y60_3, R6.BAR60

# the second beat: six bars under the zero row, to the right of the 2015 bar and apart from it
LATER_X0 = 1050.0          # left edge of the first year's bar: 242 px of empty zero row after the 2015 bar
LATER_W = 36.0             # one bar
LATER_GAP = 14.0           # between bars
ROW_W = 2.2                # stroke of the zero row
ROW_PAD = 12.0             # the row runs this far past the last bar
TICK_H = 9.0               # a year's tick, standing on the row
LATER_LAB_X = 1372.0       # left edge of the two labels: right of the bars, and right of where the source line ends
YEARS_Y = Y60_0 + 28.0     # baseline of `2020 to 2025`: level with the bars, 104 px under the zoom note's last line
SHORTER_Y = Y60_0 + 93.0  # baseline of `slightly shorter`: the next line
ROW_RUN = 0.5              # s: the zero row runs out to the right
MIN_DRAWN_PX = ROW_W       # a value under this many px on the axis's scale is not drawn as an amount


def spec_path7(n: int) -> Path:
    return SPECS / SPEC_FILES[n]


def px_per_ms(spec) -> float:
    """The axis's own scale: px for one millisecond (the 2015 bar is drawn with exactly this)."""
    return (Y60_0 - Y60_3) / float(spec["chart"]["axis_max"])


def later_cue(spec, k):
    return [c for c in spec["cues"] if c["action"] == "note"][k]


def later_values(spec) -> list:
    """[(year, ms)] of the second beat, from the spec (the second `note` cue)."""
    return [(str(y), float(v)) for y, v in later_cue(spec, 1)["args"]["values_ms"]]


def later_bars(spec) -> list:
    """One entry per year, left to right: {year, ms, x (centre), depth_px (to scale), drawn}."""
    out = []
    for j, (year, ms) in enumerate(later_values(spec)):
        depth = -ms * px_per_ms(spec)
        out.append({"year": year, "ms": ms, "x": LATER_X0 + j * (LATER_W + LATER_GAP) + LATER_W / 2, "depth_px": depth,
                    "drawn": depth >= MIN_DRAWN_PX})
    return out


def scene_60(spec, t):
    pr, st = R6.scene_60(spec, t)                 # the first beat, as revision B draws it (its own optional band is off: no string `later`)
    bars = later_bars(spec)
    assert all(b["ms"] <= 0 for b in bars), "the second beat is for years at or under 86,400 s"
    c_years = float(later_cue(spec, 0)["t"])
    c_val, d_val = float(later_cue(spec, 1)["t"]), float(later_cue(spec, 1)["dur"])
    # on `but`: the zero row runs on, the year ticks stand on it, the years are named
    k_row = hs((t - (c_years - LEAD)) / ROW_RUN)
    x_end = bars[-1]["x"] + LATER_W / 2 + ROW_PAD
    x_grp = bars[0]["x"] - LATER_W / 2 - ROW_PAD
    if k_row > 0.001:
        x_now = AX60 + (x_end - AX60) * k_row
        pr.append(L([(AX60, Y60_0), (min(x_now, x_grp), Y60_0)], INK2, ROW_W, 0.7, dash=(8, 9), caps=False, name="zero-row"))
        if x_now > x_grp:
            pr.append(L([(x_grp, Y60_0), (x_now, Y60_0)], INK2, ROW_W, 0.9, caps=False, name="zero-row-years"))
    a_y = fade(t, c_years - LEAD, 0.35)
    for b in bars:
        pr.append(L([(b["x"], Y60_0 - TICK_H), (b["x"], Y60_0)], INK2, ROW_W, 0.9 * a_y, caps=False, name="year-tick"))
    pr.append(T(spec, "later_years", "note", (LATER_LAB_X, YEARS_Y), INK, a_y))
    # for `slightly shorter`: the bars hang under the row, to scale, whole before the word; the label with them
    g = hs((t - c_val) / d_val)
    if g > 0.001:
        for b in bars:
            if b["drawn"]:
                pr.append(L([(b["x"], Y60_0), (b["x"], Y60_0 + b["depth_px"] * g)], DATA, LATER_W, 0.95, caps=False, name="later-bar"))
    pr.append(T(spec, "later_label", "note", (LATER_LAB_X, SHORTER_Y), DATA, fade(t, c_val - LEAD, 0.35)))
    return pr, st


@contextlib.contextmanager
def v7():
    keep = RO.SCENES[60]
    RO.SCENES[60] = scene_60
    try:
        yield
    finally:
        RO.SCENES[60] = keep


def timing7() -> dict:
    if RT.sha256(TIMING7) != TIMING7_SHA256:
        raise SystemExit(f"{TIMING7.name} is not the file this revision was made for (sha256 differs)")
    return RT.load_timing(TIMING7)


def heard_timing(spec: dict, timing: dict) -> dict:
    """The timing file with the shot's cue words moved to the recogniser's starts (`args.heard_s` of a spoken cue, master seconds).
    Each such anchor must be exactly one word of the shot. Nothing else of the timing changes."""
    t = copy.deepcopy(timing)
    row = next(r for r in t["shots"] if r["shot"] == int(spec["shot"]))
    w0 = row["first_word"] - 1
    for c in spec["cues"]:
        heard = (c.get("args") or {}).get("heard_s")
        if heard is None:
            continue
        hits = [j for j in range(row["words"]) if RT.norm(t["words"]["text"][w0 + j]) == RT.norm(c["anchor"])]
        if len(hits) != 1:
            raise SystemExit(f"shot {spec['shot']}: anchor {c['anchor']!r} is {len(hits)} words of the shot, not one")
        if abs(float(heard) - t["words"]["start_s"][w0 + hits[0]]) > 0.25:
            raise SystemExit(f"shot {spec['shot']}: heard start of {c['anchor']!r} is over 0.25 s from the timing file's")
        t["words"]["start_s"][w0 + hits[0]] = float(heard)
    return t


def retimed(n: int) -> dict:
    """The spec file re-timed against timing v7 with the heard word starts (pure)."""
    on_disk = json.loads(spec_path7(n).read_text(encoding="utf-8"))
    return RT.retime(on_disk, heard_timing(on_disk, timing7()), TIMING7_SHA256, TIMING7.name)


def load(n: int) -> dict:
    on_disk = json.loads(spec_path7(n).read_text(encoding="utf-8"))
    if int(on_disk["shot"]) != n:
        raise SystemExit(f"{spec_path7(n).name} is not a spec of shot {n}")
    if retimed(n) != on_disk:
        raise SystemExit(f"shots-v7/{spec_path7(n).name} is out of date with {TIMING7.name}: run rev7.py {n} --retime")
    return R6.validate6(on_disk)


def check(spec) -> list:
    with v7():
        return P.check(spec, G.load_params())


def rendered_strings(spec) -> list:
    seen = []
    with v7():
        for i in range(int(spec["frames"])):
            for p in P.scene(spec, i / FPS)[0]:
                if p["k"] == "text" and p["alpha"] > 0.02 and (p["key"], p["shown"]) not in seen:
                    seen.append((p["key"], p["shown"]))
    return seen


def states(spec) -> list:
    """Per frame: {name: (largest alpha, extent)} of every text key and named mark; extent is the drawn length of a line."""
    out = []
    with v7():
        for i in range(int(spec["frames"])):
            st = {}
            for p in P.scene(spec, i / FPS)[0]:
                name = p.get("key") if p["k"] == "text" else p.get("name")
                if not name:
                    continue
                ext = 0.0
                if p["k"] == "line":
                    pts = p["pts"]
                    ext = sum(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 for (x0, y0), (x1, y1) in zip(pts, pts[1:]))
                a, e = st.get(name, (0.0, 0.0))
                st[name] = (max(a, p["alpha"]), e + ext)
            out.append(st)
    return out


GROWS = ("bar", "later-bar", "zero-row", "zero-row-years")


def cue_table(spec) -> list:
    """For each text key and named mark: the first frame it shows (alpha 0.05 or more), the first frame it is whole (alpha 0.999, or
    its final alpha and its full length for a mark that grows), and the whole frames left to the cut."""
    nf = int(spec["frames"])
    sts = states(spec)
    last = sts[-1]
    first, whole = {}, {}
    for i, st in enumerate(sts):
        for name, (a, e) in st.items():
            if a >= 0.05:
                first.setdefault(name, i)
            fa, fe = last.get(name, (1.0, e))
            done = a >= fa - 1e-3 and (name not in GROWS or e >= fe - 0.5)
            if done and (a >= 0.999 or name in GROWS or name in ("axis", "tick", "feed", "day-ring", "year-tick")):
                whole.setdefault(name, i)
    return [{"element": name, "first_shown_frame": first[name], "whole_from_frame": whole.get(name),
             "whole_frames_to_the_cut": None if whole.get(name) is None else nf - whole[name]} for name in first]


def still_stretches(spec, eps_alpha=0.004, eps_px=0.25) -> dict:
    """The longest run of frames in which no mark or text enters, leaves, grows or changes colour (the planet's turning and the
    camera's drift are motion, not a change of the chart, and are not counted). From the scene's own primitives, frame by frame."""
    nf = int(spec["frames"])
    sig = []
    with v7():
        for i in range(nf):
            s = {}
            for p in P.scene(spec, i / FPS)[0]:
                name = (p.get("key"), p.get("shown")) if p["k"] == "text" else (p.get("name"), None)
                if name[0] is None or name[0] == "day-ring" and False:
                    continue
                ext = 0.0
                if p["k"] == "line":
                    pts = p["pts"]
                    ext = sum(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 for (x0, y0), (x1, y1) in zip(pts, pts[1:]))
                a, e, col = s.get(name, (0.0, 0.0, None))
                s[name] = (max(a, p["alpha"]), e + ext, p.get("colour"))
            sig.append(s)
    changed = [False]
    for a, b in zip(sig, sig[1:]):
        ch = set(a) != set(b)
        for k in set(a) & set(b):
            if abs(a[k][0] - b[k][0]) > eps_alpha or abs(a[k][1] - b[k][1]) > eps_px or a[k][2] != b[k][2]:
                ch = True
        changed.append(ch)
    runs, start = [], 0
    for i in range(1, nf + 1):
        if i == nf or changed[i]:
            if i - start > 1 or i == nf:
                runs.append((start, i - 1))
            start = i
    runs = [(a, b) for a, b in runs if b > a]
    longest = max(runs, key=lambda r: r[1] - r[0])
    return {"longest_frames": longest[1] - longest[0] + 1, "longest_s": round((longest[1] - longest[0] + 1) / FPS, 3),
            "from_frame": longest[0], "to_frame": longest[1],
            "still_runs": [(a, b) for a, b in runs if b - a + 1 >= FPS],
            "by_counted_cues_s": round(S.max_gap(spec), 4)}


def run(n: int, out_dir: Path, stills=None):
    """pictures.run for the revision spec: the same frame function and the same encoder call."""
    spec = load(n)
    rev = REVISIONS[n]
    params = G.load_params()
    with v7():
        errs = P.check(spec, params)
        if errs:
            raise F.FinishError("; ".join(errs[:8]))
        nf = int(spec["frames"])
        vig = F.vignette_mask(float(params["vignette"]["strength"]))
        enc = params["encode"]
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"shot-{n:02d}-finished.mp4"
        ff = None
        if stills is None:
            ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                                   str(FPS), "-i", "-", "-frames:v", str(nf), "-c:v", enc["codec"], "-preset", enc["preset"],
                                   "-crf", str(enc["crf"]), *F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(FPS), "-movflags",
                                   "+faststart", str(path)], stdin=subprocess.PIPE)
        written = []
        for i in sorted(stills or range(nf)):
            prev = P.scene(spec, max(0, i - P.SHUTTER) / FPS)[1] if i else None
            frame, _ = P.render_frame(spec, params, i, nf, vig, prev)
            if ff:
                ff.stdin.write(frame.tobytes())
            else:
                p = out_dir / f"{rev}-f{i:04d}.png"
                Image.fromarray(frame).save(p)
                written.append(p)
        if not ff:
            return written
        ff.stdin.close()
        if ff.wait() != 0:
            raise F.FinishError("ffmpeg failed")
    code = {}
    for mod in list(sys.modules.values()):
        f = getattr(mod, "__file__", None)
        if f and Path(f).resolve().is_relative_to(HERE):
            code[str(Path(f).resolve().relative_to(ROOT))] = RT.sha256(Path(f))
    man = {"revision": rev, "shot": n, "clip": path.name, "clip_sha256": RT.sha256(path), "frames": nf, "fps": FPS,
           "size": [W, H], "spec": str(spec_path7(n).relative_to(ROOT)), "spec_sha256": RT.sha256(spec_path7(n)),
           "timing": str(TIMING7.relative_to(ROOT)), "timing_sha256": TIMING7_SHA256,
           "heard_word_starts": {"file": str(HEARD.relative_to(ROOT)), "sha256": RT.sha256(HEARD),
                                 "cues": {c["anchor"]: c["args"]["heard_s"] for c in spec["cues"] if (c.get("args") or {}).get("heard_s") is not None}},
           "encode": enc, "state": "maker's revision for timing v7 (proposed); not accepted; the accepted build stands by hash",
           "cues": [{k: c[k] for k in ("action", "anchor", "t", "dur") if k in c} for c in spec["cues"]],
           "retime_log": spec.get("retime_log", []), "cue_table": cue_table(spec), "still_stretches": still_stretches(spec),
           "later_bars": later_bars(spec), "px_per_ms": px_per_ms(spec),
           "rendered_strings": [s for _, s in rendered_strings(spec)], "code": dict(sorted(code.items()))}
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, choices=sorted(REVISIONS))
    ap.add_argument("--retime", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--cues", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--stills", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    a = ap.parse_args(argv)
    rev = REVISIONS[a.shot]
    if a.retime:
        new = retimed(a.shot)
        R6.validate6(new)
        spec_path7(a.shot).write_text(RT.dumps(new), encoding="utf-8")
        print(json.dumps({"frames": new["frames"], "cues": [(c["action"], c["anchor"], c["t"], round(c["t"] * FPS, 1)) for c in new["cues"]],
                          "retime_log": new.get("retime_log", [])}))
        return 0
    spec = load(a.shot)
    if a.check:
        errs = check(spec)
        for e in errs[:20]:
            print("rev7 check:", e)
        print(f"shot {a.shot} ({rev}): {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.cues:
        print(json.dumps({"cues": [(c["action"], c["anchor"], c["t"], round(c["t"] * FPS, 1)) for c in spec["cues"]],
                          "cue_table": cue_table(spec), "still_stretches": still_stretches(spec),
                          "later_bars": later_bars(spec), "rendered_strings": rendered_strings(spec)}, indent=1))
        return 0
    if a.stills:
        for p in run(a.shot, a.stills, a.frame):
            print(p)
        return 0
    if a.out:
        p = run(a.shot, a.out)
        print(json.dumps({"revision": rev, "clip": p.name, "sha256": RT.sha256(p)}))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
