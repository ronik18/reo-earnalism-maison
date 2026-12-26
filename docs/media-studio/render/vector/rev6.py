#!/usr/bin/env python3
"""Revisions of two diagram shots for timing v6 (22 December 2026): shot 38 (shot-38-v6r1) and shot 60 (shot-60-v6r2; its
first revision, shot-60-v6r1, is kept as revision A). Maker's state: nothing here is accepted, and the accepted builds stand by hash.

  rev6.py N --retime | --check | --cues | --out DIR | --stills DIR --frame F [F ...]      [--spec FILE  another file of shots-v6/]

The accepted specs (shots/) and scenes (rollout.py, rollout2.py) are not edited. This module reads the revision's own spec from
shots-v6/, re-times it with retime.retime against timing-v6.json, validates it with spec.validate, and renders it with
pictures.render_frame and the encoder call of pictures.run, word for word (finish-params.json `encode`, finish.ENC_TAGS). Inside
`v6()` the two scenes of this file stand in for the accepted ones in rollout.SCENES; they are put back on exit.

  shot 38   the accepted scene (rollout2.scene_38) with one change of state: the outer core is liquid and its streaks move from the
            first frame (fill 1, flow 1), because shot 37 now ends on a liquid, moving outer core and the cut is direct. Every mark,
            label, colour and the camera are the accepted ones.
  shot 60   the day-length chart for the sentence of 22 December ("In 2015 the average day was about 1.3 milliseconds longer than
            86,400 seconds."): the same planet, day ring, seam and zoomed axis 0 to 3 ms; one bar to 1.3 labelled `about 1.3 ms`;
            the mark `2015` under the bar; the zoom note; a source line that names no agency. No timeline, no 1820, no `not exactly`.
            Revision 2 (independent review E6R-01): the corner tag is not `Today`, because 2015 is not the present and the average
            day of 2020 to 2025 was at or slightly under 86,400 s; the tag names what the bar is (`In 2015`, the spec's own
            `case_tag`, one declared exception to the lane's list of tags). The shot's length is the timing file's, never this
            file's. An optional second beat is a parameter of the spec and is off in revision 2: a string `later` shown by a cue
            `note` whose args give `range_ms` draws a small band under the zero row with that label (for a longer sentence that
            speaks of later years; nothing of it is drawn without both).
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pictures as P      # noqa: E402
import rollout as RO      # noqa: E402
import rollout2 as R2     # noqa: E402
import retime as RT       # noqa: E402
import spec as S          # noqa: E402
import finish as F        # noqa: E402
import grounds as G       # noqa: E402
import tokens as K        # noqa: E402

ROOT = RT.ROOT
TIMING6 = ROOT / "production/audiovisual/earth-stops/timing/timing-v6.json"
TIMING6_SHA256 = "5319d4d1967738514a8c0c6f633de3493b3ff3bb6d25981728beaa1f21aa0152"
SPECS = HERE / "shots-v6"
REVISIONS = {38: "shot-38-v6r1", 60: "shot-60-v6r2"}
SPEC_FILES = {38: "shot-38.json", 60: "shot-60-r2.json"}
KEPT = {"shot-60.json": "shot-60-v6r1"}      # revision A of shot 60 (corner tag `Today`): kept as built, not to be used (E6R-01)
TAG_EXCEPTIONS = {60: ("In 2015",)}   # corner tags outside tokens.CASE_TAGS that a revision may carry, by shot
W, H, FPS = P.W, P.H, P.FPS
T, L, D = P.T, P.L, P.D
fade, hs = P.fade, RO.hs
INK, INK2, DATA, AMBER = RO.INK, RO.INK2, RO.DATA, RO.AMBER
LEAD = RO.LEAD


def spec_path6(n: int, name: str | None = None) -> Path:
    return SPECS / (name or SPEC_FILES[n])


def revision_of(n: int, name: str | None = None) -> str:
    return KEPT.get(name, REVISIONS[n]) if name else REVISIONS[n]


def validate6(spec: dict) -> dict:
    """spec.validate with one declared exception: a corner tag listed in TAG_EXCEPTIONS for the shot. Every other problem stands."""
    tag = spec.get("case_tag")
    allowed = f"case tag {tag!r} is not one of {K.CASE_TAGS}"
    pr = [m for m in S.problems(spec) if not (m == allowed and tag in TAG_EXCEPTIONS.get(int(spec.get("shot", -1)), ()))]
    if pr:
        raise S.SpecError("; ".join(pr))
    return spec


# ------------------------------------------------------------------ shot 38
def scene_38(spec, t):
    """The accepted scene; the outer core is liquid and moving on every frame (contract v5 draft, es09: `shot 38 does not open on an
    empty or a still core`). With fill 1 and flow 1 the cut-away is the accepted picture's own state after its [columns] cue."""
    pr, _ = R2.scene_38(spec, t)
    return pr, {"fill": 1.0, "flow": 1.0, "t": t}


# ------------------------------------------------------------------ shot 60
C60, R60, AX60, Y60_0, Y60_3, BAR60 = RO.C60, RO.R60, RO.AX60, RO.Y60_0, RO.Y60_3, RO.BAR60
YEAR_DY = 70.0                    # the mark `2015`: baseline under the 0 row, centred on the bar's place
SRC_X = 110.0                     # the source line: left edge (the tag's own), fixed to the screen
SRC_LEAD = 58.0
LATER_X = 900.0                   # the optional second beat: left edge of its band; its label stands to the right
LATER_W = 48.0
NOTE_XY = (1200.0, 290.0)
NOTE_GAP = 172.0                  # from the first clause's last baseline to the second clause's first: the bar's label has that row to itself


def scene_60(spec, t):
    c = P.cues(spec)
    pr = [P.tag(spec)]
    ch = spec["chart"]
    v_max = float(ch["axis_max"])
    val = float(ch["bars"][0]["value"])
    a_ax = fade(t, c["axis_and_note"], 0.5)
    k_am = hs((t - RO.cue_t(spec, "note_pulse")) / 0.5)
    pr.append(L([(AX60, Y60_0), (AX60, Y60_3)], INK2, 3, 0.9 * a_ax, caps=False, name="axis"))
    for k in range(4):
        yy = Y60_0 + (Y60_3 - Y60_0) * k / v_max
        pr.append(L([(AX60 - 14, yy), (AX60, yy)], INK2, 3, 0.9 * a_ax, caps=False, name="tick"))
        pr.append(T(spec, f"tick_{k}", "note", (AX60 - 30, yy + 15), INK, a_ax, align="right"))
    pr.append(T(spec, "axis_title", "note", (AX60 + 20, Y60_3 - 40), INK, a_ax))
    # the day ring (one turn, the whole day) and its seam, with the dashed line that feeds the zoomed axis; the ring brightens when
    # the narration says `86,400`
    pr.append(L(P.arc_pts(C60, R60 + 30, 0, 360, n=90), DATA, 2.2 + 1.0 * k_am, (0.55 + 0.4 * k_am) * a_ax, dash=(8, 10), caps=False, name="day-ring"))
    seam = (C60[0] + R60 + 30, C60[1])
    pr.append(D(seam, 7, INK, a_ax, glow=1.0, name="seam"))
    pr.append(L([(seam[0] + 14, seam[1] + 6), (AX60, Y60_0)], INK2, 2.2, 0.6 * a_ax, dash=(8, 9), caps=False, name="feed"))
    # the mark 2015, under the place where the bar grows
    bx, bw = BAR60
    pr.append(T(spec, "year", "label", (bx + bw / 2, Y60_0 + YEAR_DY), INK, fade(t, c["mark"] - LEAD, 0.35), align="centre"))
    # the bar: amber, from zero to the value, done before its figure is spoken; the label at its top
    t0, dur = RO.cue_t(spec, "bar_grow"), float(RO._cue_dur(spec, "bar_grow"))
    g = hs((t - t0) / dur)
    y_top = Y60_0 + (Y60_3 - Y60_0) * (val * g) / v_max
    if g > 0.001:
        pr.append(L([(bx + bw / 2, Y60_0), (bx + bw / 2, y_top)], AMBER, bw, 0.95, glow=0.7, glow_w=bw + 14.0, caps=False, name="bar"))
    a_lab = fade(t, c["bar_label"] - LEAD, 0.35)
    pr.append(T(spec, "bar_label", "label", (bx, Y60_0 + (Y60_3 - Y60_0) * val / v_max - 52), AMBER, a_lab))
    # the zoom note; `86,400 s` turns amber on the note_pulse cue and stays
    s_ = spec["strings"]["zoom_note"]
    words = s_.split(" ")
    lines = [" ".join(words[:2]), " ".join(words[2:6]), " ".join(words[6:9]), " ".join(words[9:])]
    assert " ".join(lines) == s_
    sub = "86,400 s"
    x_n, y_n = NOTE_XY
    ys_ = [y_n, y_n + 78, y_n + 78 + NOTE_GAP, y_n + 156 + NOTE_GAP]      # the second clause starts under the row of the bar's label
    for j, ln in enumerate(lines[:3]):
        pr.append(T(spec, "zoom_note", "note", (x_n, ys_[j]), INK, a_ax, shown=ln))
    l4 = lines[3]
    i_sub = l4.index(sub)
    pr.append(T(spec, "zoom_note", "note", (x_n, ys_[3]), INK, a_ax, shown=l4[:i_sub]))
    pr.append(T(spec, "zoom_note", "note", (x_n + P._advance(l4[:i_sub], "note"), ys_[3]), P.mix_hex(INK, AMBER, k_am), a_ax, shown=sub))
    # the source line: two lines, fixed to the screen, whole on the frame the bar's label is whole, to the last frame
    src = spec["strings"]["source"]
    cut = src.index("; ") + 1
    s1, s2 = src[:cut], src[cut + 1:]
    assert s1 + " " + s2 == src
    y_s = P.SAFE[3] - 22.0
    pr.append(T(spec, "source", "credit", (SRC_X, y_s - SRC_LEAD), INK2, a_lab, shown=s1, hud=True))
    pr.append(T(spec, "source", "credit", (SRC_X, y_s), INK2, a_lab, shown=s2, hud=True))
    # the optional second beat (off unless the spec has the string `later` and a `note` cue with args.range_ms): a band under the
    # zero row, to scale on the same axis, for years whose average day was shorter than 86,400 s
    if "later" in spec["strings"] and "note" in c:
        lo, hi = sorted(float(v) for v in next(x for x in spec["cues"] if x["action"] == "note")["args"]["range_ms"])
        assert lo < 0 and hi <= 0, "the second beat is for values at or under zero"
        a_l = fade(t, c["note"] - LEAD, 0.35)
        px = (Y60_3 - Y60_0) / v_max                                   # px per ms (negative: up is more)
        y_a, y_b = Y60_0 + px * hi, Y60_0 + px * lo
        pr.append(L([(AX60, Y60_0), (LATER_X + LATER_W + 16, Y60_0)], INK2, 2.2, 0.7 * a_l, dash=(8, 9), caps=False, name="zero-row"))
        pr.append(L([(LATER_X + LATER_W / 2, y_a), (LATER_X + LATER_W / 2, y_b)], INK2, LATER_W, 0.95 * a_l, caps=False, name="later-band"))
        ws = spec["strings"]["later"].split(": ")
        l1, l2 = (ws[0] + ":", ws[1]) if len(ws) == 2 else (spec["strings"]["later"], "")
        pr.append(T(spec, "later", "note", (LATER_X + LATER_W + 30, Y60_0 - 28), INK, a_l, shown=l1))
        if l2:
            pr.append(T(spec, "later", "note", (LATER_X + LATER_W + 30, Y60_0 + 46), INK, a_l, shown=l2))
    return pr, {"rot": RO.ROT60 * t}


SCENES6 = {38: scene_38, 60: scene_60}


@contextlib.contextmanager
def v6():
    keep = {n: RO.SCENES[n] for n in SCENES6}
    RO.SCENES.update(SCENES6)
    try:
        yield
    finally:
        RO.SCENES.update(keep)


def timing6() -> dict:
    if RT.sha256(TIMING6) != TIMING6_SHA256:
        raise SystemExit(f"{TIMING6.name} is not the file these revisions were made for (sha256 differs)")
    return RT.load_timing(TIMING6)


def retimed(n: int, name: str | None = None) -> dict:
    """The spec file re-timed against timing v6 (pure): the length and every spoken cue come from the timing file."""
    return RT.retime(json.loads(spec_path6(n, name).read_text(encoding="utf-8")), timing6(), TIMING6_SHA256, TIMING6.name)


def load(n: int, name: str | None = None) -> dict:
    """The revision's spec: the file must already be its own re-timed form (run --retime after an edit), and must be valid."""
    on_disk = json.loads(spec_path6(n, name).read_text(encoding="utf-8"))
    if int(on_disk["shot"]) != n:
        raise SystemExit(f"{spec_path6(n, name).name} is not a spec of shot {n}")
    if retimed(n, name) != on_disk:
        raise SystemExit(f"shots-v6/{spec_path6(n, name).name} is out of date with {TIMING6.name}: run rev6.py {n} --retime")
    return validate6(on_disk)


def check(spec) -> list:
    with v6():
        return P.check(spec, G.load_params())


def rendered_strings(spec) -> list:
    """Every string a frame of the shot draws with alpha over 0.02, as (key, shown text), in first-seen order."""
    seen = []
    with v6():
        for i in range(int(spec["frames"])):
            for p in P.scene(spec, i / FPS)[0]:
                if p["k"] == "text" and p["alpha"] > 0.02 and (p["key"], p["shown"]) not in seen:
                    seen.append((p["key"], p["shown"]))
    return seen


def cue_table(spec) -> list:
    """For each text key and named mark: the first frame it shows (alpha 0.05 or more) and the first frame it is whole (0.999), beside
    the cue's frame; for a mark that grows (the bar) the frame it reaches its full length."""
    nf = int(spec["frames"])
    first, whole = {}, {}
    with v6():
        for i in range(nf):
            prims, _ = P.scene(spec, i / FPS)
            best = {}
            for p in prims:
                name = p.get("key") if p["k"] == "text" else p.get("name")
                if name:
                    best[name] = max(best.get(name, 0.0), p["alpha"])
            for name, a in best.items():
                if a >= 0.05:
                    first.setdefault(name, i)
                if a >= 0.999 or (a >= 0.89 and name in ("axis", "tick", "bar", "feed", "day-ring")):
                    whole.setdefault(name, i)
    rows = []
    for name in first:
        rows.append({"element": name, "first_shown_frame": first[name], "whole_from_frame": whole.get(name),
                     "whole_frames_to_the_cut": None if whole.get(name) is None else nf - whole[name]})
    return rows


def run(n: int, out_dir: Path, stills=None, name: str | None = None):
    """pictures.run for a revision spec: the same frame function and the same encoder call."""
    spec = load(n, name)
    rev = revision_of(n, name)
    params = G.load_params()
    with v6():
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
           "size": [W, H], "spec": str(spec_path6(n, name).relative_to(ROOT)), "spec_sha256": RT.sha256(spec_path6(n, name)),
           "timing": str(TIMING6.relative_to(ROOT)), "timing_sha256": TIMING6_SHA256, "encode": enc,
           "state": "maker's revision for timing v6; not accepted; the accepted build stands by hash",
           "cues": [{k: c[k] for k in ("action", "anchor", "t") if k in c} for c in spec["cues"]],
           "retime_log": spec.get("retime_log", []), "cue_table": cue_table(spec),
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
    ap.add_argument("--spec", help="a file name in shots-v6/ other than the shot's current revision (a kept revision)")
    a = ap.parse_args(argv)
    rev = revision_of(a.shot, a.spec)
    if a.retime:
        new = retimed(a.shot, a.spec)
        validate6(new)
        spec_path6(a.shot, a.spec).write_text(RT.dumps(new), encoding="utf-8")
        print(json.dumps({"frames": new["frames"], "cues": [(c["action"], c["t"]) for c in new["cues"]], "retime_log": new.get("retime_log", [])}))
        return 0
    spec = load(a.shot, a.spec)
    if a.check:
        errs = check(spec)
        for e in errs[:20]:
            print("rev6 check:", e)
        print(f"shot {a.shot} ({rev}): {'FAILED' if errs else 'ok'}")
        return 1 if errs else 0
    if a.cues:
        print(json.dumps({"cues": [(c["action"], c["anchor"], c["t"], round(c["t"] * FPS, 1)) for c in spec["cues"]],
                          "cue_table": cue_table(spec), "rendered_strings": rendered_strings(spec)}, indent=1))
        return 0
    if a.stills:
        for p in run(a.shot, a.stills, a.frame, a.spec):
            print(p)
        return 0
    if a.out:
        p = run(a.shot, a.out, name=a.spec)
        print(json.dumps({"revision": rev, "clip": p.name, "sha256": RT.sha256(p)}))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
