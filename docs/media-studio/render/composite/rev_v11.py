#!/usr/bin/env python3
"""V11 composite picture fixes. Maker's state: nothing here is accepted.

(a) labels moved out from under the logo watermark (docs/media-studio/direction/earth/watermark-collisions-20261223.md; the mark itself is
    never moved), (b) review finding V10-M2: shots 36, 42, 43, 45, 46, 57 stand on the V11 sea-ice plates (derive_sea_ice_v3.py).

  rev_v11.py N --check | --still DIR --frame F ... [--base] | --out DIR | --install-plates DIR DATA     (run with python -B)

Each shot is built by the module that built the accepted clip; that module and its spec are not edited: the changed spec is written to
shots-v11/ and the module's spec path is pointed at it for the run. --base renders the unchanged spec (to check the module still gives the
accepted picture)."""
import argparse
import contextlib
import copy
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import composite as C       # noqa: E402

ROOT = C.ROOT if hasattr(C, "ROOT") else HERE.parents[3]
OUTSPECS = HERE / "shots-v11"
PLATES = ROOT / "production/audiovisual/earth-stops/media/plates-4k-v11"
ICE_SHOTS = {36: "pl-16", 42: "pl-15", 43: "pl-06b", 45: "pl-17", 46: "pl-17", 57: "pl-06b"}
WM_SHOTS = (3, 16, 24, 37, 46, 56, 57, 59)
MARK_OFF = (1, 31, 43, 49, 50, 64)   # 43: title and "far side" have no place under the 5-row limit   # a label there has no clear place: the mark is left off for those frames (BC), recorded per clip


def el(s, i):
    return next(e for e in s["elements"] if e.get("id") == i)


def down(s, key, dy, i=None):
    p = el(s, i) if i else s["unit"]
    p[key] = [p[key][0], p[key][1] + dy]


def moves(n: int, s: dict) -> list:
    """Edit spec `s` of shot n in place; return the notes."""
    if n == 3:
        el(s, "sun")["c"] = [440, 480]
        el(s, "sun_label")["xy"] = [110, 492]
        s["unit"].update(xy=[110, 700], align="left")
        return ["struck Sun and 'not the Sun' moved to the left column under the title box; the plate credit to the lower left column"]
    if n == 16:
        s["inset"].update(c=[1640, 440], a=176.0, b=151.2)
        el(s, "poll")["xy"] = [1400, 320]
        el(s, "eql")["xy"] = [1664, 494]
        el(s, "ldr")["from"] = [1816, 440]
        el(s, "ldr")["to"] = [1812, 590]
        el(s, "diff")["xy"] = [1820, 634]
        el(s, "cap")["xy"] = [1580, 682]
        el(s, "rule")["y"] = 700
        return ["spheroid inset at 0.816 of its size, its centre 56 px right and 124 px lower; '6,357 km' beside its upper left, under the lockup"]
    if n == 24:
        ins = s["inset"]
        dx, dy = -1090, 110
        ins["box"] = [ins["box"][0] + dx, ins["box"][1] + dy, ins["box"][2] + dx, ins["box"][3] + dy]
        if "heading_baseline" in ins:
            ins["heading_baseline"] += dy
        for k in ("sets_xy", "year_xy", "heading_xy"):
            if k in ins:
                ins[k] = [ins[k][0] + dx, ins[k][1] + dy]
        for k in ("clock", "globe"):
            ins[k]["xy"] = [ins[k]["xy"][0] + dx, ins[k]["xy"][1] + dy]
        return ["schematic inset to the left, under the corner tag; the NASA photograph and its caption are not touched (R-E7)"]
    if n == 37:
        el(s, "sent").update(lines=["Liquid iron", "flowing in", "Earth's outer", "core drives", "electric", "currents, and", "those currents", "make most", "of our", "magnetic field"],
                             xy=[110, 232], align="left")
        return ["the outer-core sentence, word for word, moved to the empty left column under the corner tag (ten short lines); the core inset stays (it was not under the mark)"]
    if n == 46:
        down(s, "c", 230, "sunmark")
        return ["struck Sun icon down 230 px"]
    if n == 56:
        for k in ("dial", "clock"):
            s[k]["xy"] = [s[k]["xy"][0], s[k]["xy"][1] + 180]
        return ["speed dial and the year clock under it down 180 px"]
    if n == 57:
        el(s, "dir")["xy"] = [750, 150]
        return ["'direction only' 60 px left"]
    if n == 59:
        down(s, "xy", 214, "lapse")   # lapse y 318
        el(s, "lapse")["lines"] = ["time-lapse:", "about 1,400", "times real", "speed"]
        return ["'time-lapse' label down 214 px, in four narrower lines"]
    return []


# ------------------------------------------------------------------ plates of the ice shots
def install_plates(src: Path, data: Path) -> None:
    PLATES.mkdir(parents=True, exist_ok=True)
    rec = {"schema": "earth-stops.plates-v11/1", "state": "maker's state, not accepted", "finding": "V10-M2",
           "maps": json.loads((data / "sea-ice-v3.json").read_text(encoding="utf-8")),
           "renderer": {"path": "docs/media-studio/render/earth_scene.py", "sha256": C.sha256(ROOT / "docs/media-studio/render/earth_scene.py")}, "plates": {}}
    for stem in sorted(set(ICE_SHOTS.values())):
        d4, d1 = PLATES / f"{stem}.png", PLATES / f"{stem}-1080.png"
        shutil.copyfile(src / f"{stem}_0001.png", d4)
        Image.open(d4).convert("RGB").resize((1920, 1080), Image.LANCZOS).save(d1)
        a = np.asarray(Image.open(d4).convert("RGB"))
        if any(e.any() for e in (a[:, :64], a[:, -64:], a[:64], a[-64:])):
            raise RuntimeError(f"{stem}: the sky is not black on every edge")
        sf = HERE / "shots-v7" / "v10" / "plates" / f"{stem}.json"
        rec["plates"][stem] = {"sha256": C.sha256(d4), "sha1080_sha256": C.sha256(d1), "shot_file_sha256": C.sha256(sf)}
    (PLATES / "plates.record.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")


def new_plate(s: dict, stem: str) -> None:
    rec = json.loads((PLATES / "plates.record.json").read_text(encoding="utf-8"))["plates"][stem]
    rel = str(PLATES.relative_to(ROOT))
    s["plate"].update(path=f"{rel}/{stem}.png", sha256=rec["sha256"], sha1080_file=f"{rel}/{stem}-1080.png", sha1080_sha256=rec["sha1080_sha256"])


# ------------------------------------------------------------------ one adapter per builder
def write_spec(n: int, orig: Path, base: bool, variant: str = "") -> Path:
    s = json.loads(orig.read_text(encoding="utf-8"))
    if not base:
        notes = moves(n, s)
        if n in ICE_SHOTS:
            new_plate(s, ICE_SHOTS[n])
            notes.append("V11 sea-ice plate (V10-M2)")
        if isinstance(s.get("notes"), list):
            s["notes"] = s["notes"] + [f"V11: {x}." for x in notes]
    OUTSPECS.mkdir(exist_ok=True)
    p = OUTSPECS / (("base-" if base else "") + orig.name)
    p.write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8")
    return p


@contextlib.contextmanager
def adapter(n: int, base: bool):
    """yield (check() -> problems, frame(i) -> uint8 array, build(out) -> manifest)."""
    if n in (1, 3):
        import openend as M
        keep = M.rev_path
        p = write_spec(n, keep(n), base)
        M.rev_path = lambda k: p if int(k) == n else keep(k)
        try:
            spec = M.load(n)
            yield (lambda: M.check(spec), lambda i: M.final_frame(spec, i, "review")[0], lambda out: M.build(spec, {"review": out}))
        finally:
            M.rev_path = keep
    elif n in (36, 42, 43, 45, 46, 57):
        import rev_v10_globe as G
        import pkge as E
        import pkgb as B
        orig = G.spec_path(n, G.VARIANT.get(n))
        p = write_spec(n, orig, base)
        with G.v10():
            B.spec_path = lambda k, variant=None, _p=G.spec_path: p if int(k) == n else _p(k, variant)
            G._forget()
            spec = E.load(n, G.VARIANT.get(n))
            E.band_for(spec)
            yield (lambda: E.check(spec) + G.geometry_problems(spec), lambda i: G.B.render_frame(spec, i), lambda out: E.build(spec, out))
    elif n == 37:
        import rev_v10_37 as R
        orig = R.SPECS10 / "shot-37.json"
        p = write_spec(n, orig, base)
        keep = R.SPECS10
        R.SPECS10 = p.parent
        if p.name != "shot-37.json":
            raise RuntimeError("base spec of 37: not supported")
        try:
            def build(out):
                return R.build(out)
            with R.v10():
                spec = R.R6.load(37)
                yield (lambda: R.R6.card_problems(spec) + R.M.check(spec), lambda i: R.M.render_frame(spec, i), build)
        finally:
            R.SPECS10 = keep
    elif n in (16, 49, 50, 56, 59, 64):
        import importlib
        M = importlib.import_module({16: "pkgc", 49: "pkgc", 50: "pkgc", 56: "limbshots", 59: "moving", 64: "moving"}[n])
        keep = M.spec_path
        orig = keep(n)
        p = write_spec(n, orig, base)
        M.spec_path = lambda k: p if int(k) == n else keep(k)
        B = getattr(M, "B", None)
        keepb = B.spec_path if B is not None else None
        if B is not None:
            B.spec_path = M.spec_path
        try:
            spec = M.load(n)
            yield (lambda: M.check(spec), lambda i: M.render_frame(spec, i), lambda out: M.build(spec, out))
        finally:
            M.spec_path = keep
            if B is not None:
                B.spec_path = keepb
    elif n == 24:
        import photo as M
        keep = M.spec_path if hasattr(M, "spec_path") else None
        orig = HERE / "shots" / "shot-24.json"
        p = write_spec(n, orig, base)
        kp = {k: v for k, v in vars(M).items() if isinstance(v, Path) and v == orig}
        for k in kp:
            setattr(M, k, p)
        if keep:
            M.spec_path = lambda k=24: p
        try:
            spec = M.load()
            yield (lambda: M.check(spec), lambda i: M.render_frame(spec, i), lambda out: M.build(spec, out))
        finally:
            for k, v in kp.items():
                setattr(M, k, v)
            if keep:
                M.spec_path = keep
    elif n == 31:
        orig = HERE / "shots" / "shot-31.json"
        p = write_spec(n, orig, base)
        keep = C.SHOTS
        for f in orig.parent.glob("pl-*.json"):
            pass
        class _S:                          # composite.load_raw reads SHOTS / f"shot-{n:02d}.json"
            def __truediv__(self, name):
                return p if name == "shot-31.json" else keep / name
        C.SHOTS = _S()
        try:
            spec = C.load(31)
            params, cams = C.params_cams(spec) if hasattr(C, "params_cams") else (None, None)
            yield (lambda: C.check(spec), None, lambda out: C.run(31, out))
        finally:
            C.SHOTS = keep
    else:
        raise SystemExit(f"no adapter for shot {n}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, nargs="?")
    ap.add_argument("--base", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    ap.add_argument("--out", type=Path)
    ap.add_argument("--install-plates", type=Path, nargs=2)
    a = ap.parse_args(argv)
    if a.install_plates:
        install_plates(*a.install_plates)
        return 0
    n = a.shot
    with adapter(n, a.base) as (check, frame, build):
        if a.check:
            errs = check()
            print(f"shot {n}:", errs[:6] if errs else "ok")
            return 1 if errs else 0
        if a.still:
            a.still.mkdir(parents=True, exist_ok=True)
            if frame is None:
                C.run(n, a.still, stills=a.frame)
            else:
                for i in a.frame:
                    fr = frame(i)
                    Image.fromarray(fr[0] if isinstance(fr, tuple) else fr).save(a.still / f"{'base-' if a.base else ''}{n:02d}-f{i:04d}.png")
            return 0
        build(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
