#!/usr/bin/env python3
"""V10 diagram corrections (FV-1 reviews of V8 and V9: V8-03, V8-04, V8-07, V8-09).  Maker's state: nothing here is accepted.

  rev_v10.py N --out DIR | --check | --stills DIR --frame F [F ...]      (run with the render venv's python, -B)

One module for all 29 diagram shots.  Each shot keeps the recipe of its accepted build (base, rev6, rev7, rev8, rev_v9_63); no
earlier module or spec is edited.  Changes:
  all     finish grain.luma_sigma 0.015 -> 0.004 (V8-04; finish-params.json is not edited, the value is changed in memory).
  6       V8-07: the block starts inside the frame (the whole of its path is 250 px further east).
  28      V8-07: sky ring, stars and Sun stand from frame 0.
  41      V8-07: divider, Venus, its disc and `schematic` stand from frame 0.
  52      V8-07: the first line stands from frame 0.
  58      V8-07: the card stands from frame 0.
  17      V8-03: the label `today's continents` beside the globe, on every frame.
  60      V8-09: everything but the corner tag stands 72 px higher, so the source note ends near y 845 (caption zone from 929).
No narration, length, cue time, figure or camera key changes."""
import argparse
import contextlib
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pictures as P        # noqa: E402
import rollout as RO        # noqa: E402
import rollout2 as R2       # noqa: E402
import spec as S            # noqa: E402
import finish as F          # noqa: E402
import grounds as G         # noqa: E402

ROOT = HERE.parents[3]
SHOTS = (6, 9, 10, 11, 12, 14, 17, 20, 21, 22, 25, 28, 30, 32, 33, 35, 38, 39, 41, 44, 47, 48, 51, 52, 55, 58, 60, 62, 63)
LUMA_SIGMA = 0.004
BLOCK_DX6 = 250.0
RAISE60 = 72.0
LABEL17, LABEL17_XY = "today's continents", (800.0, 330.0)
FINDINGS = {6: ["V8-07"], 28: ["V8-07"], 41: ["V8-07"], 52: ["V8-07"], 58: ["V8-07"], 17: ["V8-03"], 60: ["V8-09"]}


def params_v10() -> dict:
    params = G.load_params()
    params["grain"] = dict(params["grain"], luma_sigma=LUMA_SIGMA)
    return params


def raised(prim, dy):
    if prim["k"] == "text" and prim["key"] == "case_tag":
        return prim
    q = dict(prim)
    for key in ("xy", "c"):
        if key in q:
            q[key] = (q[key][0], q[key][1] - dy)
    if "pts" in q:
        q["pts"] = [(x, y - dy) for x, y in q["pts"]]
    return q


def standing(scene, pick, t_ref, state_keys=()):
    """The primitives that `pick` names keep, before t_ref, the alpha they have at t_ref: present from frame 0."""
    def wrapped(spec, t):
        pr, st = scene(spec, t)
        if t < t_ref:
            ref, ref_st = scene(spec, t_ref)
            alpha = {(p["k"], p.get("key"), p.get("name"), p.get("shown")): p["alpha"] for p in ref if pick(p)}
            seen = set()
            out = []
            for p in pr:
                k = (p["k"], p.get("key"), p.get("name"), p.get("shown"))
                if pick(p) and k in alpha:
                    seen.add(k)
                    p = dict(p, alpha=alpha[k])
                out.append(p)
            pr = out
            for key in state_keys:
                st = dict(st, **{key: ref_st[key]})
        return pr, st
    return wrapped


@contextlib.contextmanager
def recipe(n: int):
    """(spec) of shot n with the accepted recipe's modules in place and the V10 change on top."""
    ctx = contextlib.nullcontext()
    if n in (33, 35, 39, 41):
        import rev8
        rev8.install()
        spec = S.load_valid(n)
    elif n == 38:
        import rev6
        spec, ctx = rev6.load(38), rev6.v6()
    elif n == 60:
        import rev7
        spec, ctx = rev7.load(60), rev7.v7()
    else:
        if n == 63:
            import rev_v9_63  # noqa: F401  (installs the accepted V9 scene)
        spec = S.load_valid(n)
    with ctx:
        saved = (dict(RO.SCENES), dict(RO.PICTURES), RO.block_x06)
        try:
            if n == 6:
                base_x = saved[2]
                RO.block_x06 = lambda s, t: base_x(s, t) + BLOCK_DX6
            elif n == 28:
                RO.SCENES[28] = standing(RO.SCENES[28], lambda p: p.get("name") in ("sky-ring", "star", "sun"), 0.6)
            elif n == 41:
                cue = P.cues(spec)["venus"]
                RO.SCENES[41] = standing(RO.SCENES[41], lambda p: p.get("name") == "divider" or p.get("key") in ("venus", "schematic"),
                                         max(cue + 0.6, 0.8), state_keys=("a_v",))
            elif n == 52:
                RO.SCENES[52] = standing(RO.SCENES[52], lambda p: p.get("key") == "s1", P.cues(spec)["to"] + 0.6)
            elif n == 58:
                RO.SCENES[58] = standing(RO.SCENES[58], lambda p: p.get("key") == "none", 0.6)
            elif n == 17:
                spec["strings"]["continents"] = LABEL17
                base17 = RO.SCENES[17]

                def scene_17(s, t):
                    pr, st = base17(s, t)
                    pr.append(P.T(s, "continents", "note", LABEL17_XY, RO.INK2, 1.0))
                    return pr, st
                RO.SCENES[17] = scene_17
            elif n == 60:
                base60 = RO.SCENES[60]

                def scene_60(s, t):
                    pr, st = base60(s, t)
                    return [raised(p, RAISE60) for p in pr], st

                def picture_60(s, st, i, nf, params, prev=None):
                    return RO.picture_pole(s, st, i, nf, params, (RO.C60[0], RO.C60[1] - RAISE60), RO.R60, 160.0)
                RO.SCENES[60], RO.PICTURES[60] = scene_60, picture_60
            yield spec
        finally:
            RO.SCENES.clear()
            RO.SCENES.update(saved[0])
            RO.PICTURES.clear()
            RO.PICTURES.update(saved[1])
            RO.block_x06 = saved[2]


def frame(spec, params, i, vig):
    prev = P.scene(spec, max(0, i - P.SHUTTER) / P.FPS)[1] if i else None
    return P.render_frame(spec, params, i, int(spec["frames"]), vig, prev)[0]


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def render(n: int, out_dir: Path) -> Path:
    params = params_v10()
    t0 = time.time()
    with recipe(n) as spec:
        errs = P.check(spec, params)
        if errs:
            raise F.FinishError("; ".join(errs[:8]))
        nf, enc = int(spec["frames"]), params["encode"]
        vig = F.vignette_mask(float(params["vignette"]["strength"]))
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"shot-{n:02d}-finished.mp4"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{P.W}x{P.H}", "-r",
                               str(P.FPS), "-i", "-", "-frames:v", str(nf), "-c:v", enc["codec"], "-preset", enc["preset"], "-crf",
                               str(enc["crf"]), *F.ENC_TAGS, "-pix_fmt", enc["pix_fmt"], "-r", str(P.FPS), "-movflags",
                               "+faststart", str(path)], stdin=subprocess.PIPE)
        for i in range(nf):
            ff.stdin.write(frame(spec, params, i, vig).tobytes())
        ff.stdin.close()
        if ff.wait() != 0:
            raise F.FinishError("ffmpeg failed")
    code = {str(Path(m.__file__).resolve().relative_to(ROOT)): sha(m.__file__) for m in list(sys.modules.values())
            if getattr(m, "__file__", None) and Path(m.__file__).resolve().is_relative_to(HERE)}
    code.setdefault(str((HERE / "rev_v10.py").relative_to(ROOT)), sha(HERE / "rev_v10.py"))
    man = {"shot": n, "clip": path.name, "clip_sha256": sha(path), "bytes": path.stat().st_size, "frames": nf, "fps": P.FPS,
           "size": [P.W, P.H], "spec_frames": nf, "timing_sha256_named_in_spec": spec.get("timing_sha256"),
           "grain_luma_sigma": LUMA_SIGMA, "finish_params_sha256": sha(HERE / "finish-params.json"), "encode": enc,
           "findings": ["V8-04"] + FINDINGS.get(n, []), "code": dict(sorted(code.items())),
           "wall_seconds": round(time.time() - t0), "state": "maker's build; not accepted"}
    (out_dir / f"shot-{n:02d}.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, choices=SHOTS)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stills", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    a = ap.parse_args(argv)
    params = params_v10()
    if a.check or a.stills:
        with recipe(a.shot) as spec:
            if a.check:
                errs = P.check(spec, params)
                print(f"shot {a.shot:02d}:", errs[:8] or "ok")
                return 1 if errs else 0
            from PIL import Image
            vig = F.vignette_mask(float(params["vignette"]["strength"]))
            a.stills.mkdir(parents=True, exist_ok=True)
            for i in a.frame:
                Image.fromarray(frame(spec, params, i, vig)).save(a.stills / f"shot-{a.shot:02d}-f{i:04d}.png")
        return 0
    path = render(a.shot, a.out)
    print(path, sha(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
