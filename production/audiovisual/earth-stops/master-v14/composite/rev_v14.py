#!/usr/bin/env python3
"""V14 picture fixes for the findings of docs/media-studio/direction/earth/v13-independent-review-20261224.md.
Maker's state: nothing here is accepted. Layout only: no word of narration, figure or fact changes.

    rev_v14.py N --check | --still DIR --frame F ... | --out DIR      (N = 13, 24, 34, 37, 43, 50, 65; run with python -B)

Each shot is built by the same module as the clip V13 used.  Nothing under docs/media-studio/render is written: the changed
specs go to master-v14/composite/specs/ and the builder's spec path is pointed there for the run.

  13  the 'Not modelled' box is left aligned (V13-10)
  24  the NASA attribution 130 px higher, clear of viewer captions enlarged to 200 %
  34  the last line arrives at 4.25 s, not 4.75 s (2.0 s fully on screen, was 1.5 s); words unchanged
  37  the sentence in six lines, the globe and the cut-away moved right and reduced, the disclosure clear below it (V13-01).
      The footage is not enlarged: the source frame, whose edges are pure black, is padded with black so that the same window
      code can reduce the globe from 0.78 to 0.70 of the source and place its centre 72 px right.  'schematic, not to scale'
      stays clear of the leader, and 'electric currents' is 8 px higher so that the arrow under it no longer touches it.
  43  'far side' and its leader 30 px left, away from the emblem (V13-08)
  50  'Kepler's third law' 18 px lower and 14 px left (V13-09)
  65  the card's words arrive after shot 64's picture and labels have gone, so no text lies over text (V13-02).  Frames 19-191
      are the decoded frames of the clip V13 used, unchanged; the clip is stored without loss."""
import argparse
import contextlib
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RENDER = ROOT / "docs/media-studio/render"
RC = RENDER / "composite"
MEDIA = ROOT / "production/audiovisual/earth-stops/media"
SPECS = HERE / "specs"
sys.path.insert(0, str(RC))
import rev_v11 as R11       # noqa: E402

R11.OUTSPECS = SPECS
_V11_MOVES = R11.moves


def _by_path(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


el = R11.el

# ------------------------------------------------------------------ shot 37
PAD = (240, 135)                       # black added left/right and top/bottom of the 2560 x 1440 source
NATIVE = (2560, 1440)
PADDED = (NATIVE[0] + 2 * PAD[0], NATIVE[1] + 2 * PAD[1])
SCALE37, CENTRE37 = 0.70, (1040.0, 546.0)      # source-to-delivery scale and where the globe's centre stands
GLOBE_SRC = (1290.0, 720.0)                    # globe centre in the source frame (lit limb 53..1387, right limb 1949)


def window37():
    z = PADDED[0] * SCALE37 / 1920.0
    x = GLOBE_SRC[0] + PAD[0] - CENTRE37[0] / SCALE37
    y = GLOBE_SRC[1] + PAD[1] - CENTRE37[1] / SCALE37
    return {"zoom": round(z, 6), "origin": [round(x, 2), round(y, 2)]}


def moves37(s):
    s["source"].update(size=list(PADDED), window=window37(),
                       padding={"left_right": PAD[0], "top_bottom": PAD[1], "colour": "black",
                                "note": "the source frame's outermost rows and columns are 0 on every frame used; checked at read"})
    el(s, "sent").update(lines=["Liquid iron flowing", "in Earth's outer core", "drives electric", "currents, and those",
                                "currents make most", "of our magnetic field"])
    el(s, "core").update(box=[1542, 406, 1820, 684], c=[1681, 545], r=131)
    el(s, "cap")["xy"] = [1516, 726]          # 1530 left 13 px between the comma and the leader
    el(s, "curleader").update({"from": [1812, 798], "to": [1681, 564]})
    el(s, "currents")["xy"] = [1820, 836]     # 8 px higher, arrow 1 px higher and 1 px shorter at its head: it touched 'currents'
    el(s, "chain").update({"from": [1669, 850], "to": [1669, 877]})


_PAD = {}


def patch_input(M):
    """moving.input_frame for a padded source: the stored frame is verified as before, then black is added round it."""
    orig = M.input_frame

    def padded(spec, i):
        if tuple(spec["source"]["size"]) != PADDED:
            return orig(spec, i)
        key = M.input_file(spec, i)
        if key not in _PAD:
            native = dict(spec, source=dict(spec["source"], size=list(NATIVE)))
            arr, rec = orig(native, i)
            edge = max(int(arr[:4].max()), int(arr[-4:].max()), int(arr[:, :4].max()), int(arr[:, -4:].max()))
            if edge:
                raise M.SourceError(f"frame {key}: the sky is not black on every edge (max {edge})")
            out = np.zeros((PADDED[1], PADDED[0], 3), np.uint8)
            out[PAD[1]:PAD[1] + NATIVE[1], PAD[0]:PAD[0] + NATIVE[0]] = arr
            if len(_PAD) > 3:
                _PAD.clear()
            _PAD[key] = (out, rec)
        return _PAD[key]
    M.input_frame = padded
    return orig


# ------------------------------------------------------------------ the other shots
def moves(n, s):
    wm = _by_path("composite_rev_v11_wm", RC / "rev_v11_wm.py")
    if n == 37:
        _V11_MOVES(37, s)
        moves37(s)
        return ["V14 (V13-01): sentence in six lines; globe reduced to 0.70 of the source and moved right; cut-away 0.92; disclosure clear below"]
    if n == 43:                                 # rev_v11_emblem's move (86 px left) plus 30 more; that module is not imported
        el(s, "far")["xy"][0] -= 86 + 30        # not lower: 40 px down the label meets the Moon's ring (6 px, lane floor 24)
        el(s, "farl")["from"][0] -= 86 + 30
        return ["V14: 'far side' and the start of its leader 30 px left of V11's place, away from the emblem"]
    if n == 50:
        wm.moves(50, s)
        el(s, "kep")["xy"] = [96, 218]          # title-safe edge: 24 px lower at x 110 comes 13 px from the orbit ring
        return ["V14: 'Kepler's third law' 18 px lower and 14 px left, one line"]
    raise SystemExit(f"no V14 move for shot {n}")


@contextlib.contextmanager
def adapter(n):
    """yield (check, frame, build)."""
    SPECS.mkdir(parents=True, exist_ok=True)
    R11.moves = moves
    if n == 13:
        import moving as M
        keep = M.spec_path
        s = json.loads(keep(13).read_text(encoding="utf-8"))
        for i in ("nm1", "nm2"):
            el(s, i)["xy"][0] -= 218                 # line 1 starts where line 2 starts
        s["notes"] = list(s.get("notes") or []) + ["V14 (V13-10): the box's two lines left aligned (nm1, nm2 218 px left); words unchanged."]
        p = SPECS / "shot-13.json"
        p.write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8")
        M.spec_path = lambda k: p if int(k) == 13 else keep(k)
        try:
            spec = M.load(13)
            yield (lambda: M.check(spec), lambda i: M.render_frame(spec, i), lambda out: M.build(spec, out))
        finally:
            M.spec_path = keep
    elif n == 37:
        import moving as M
        orig = patch_input(M)
        try:
            with R11.adapter(37, False) as got:
                yield got
        finally:
            M.input_frame = orig
    elif n in (43, 50):
        with R11.adapter(n, False) as got:
            yield got
    else:
        raise SystemExit(f"no V14 adapter for shot {n}")


# ------------------------------------------------------------------ shot 65
OLD65 = MEDIA / "composite-master-v11-card/shot-65-finished.mp4"
OLD65_SHA = "26f6bf78560257f38c51bf1f9e24a000bb3496bde0512061ce9dff915766bf9e"
INK_FROM, INK_FRAMES, N65 = 12, 8, 192          # the dissolve ends on frame 11; the words are whole from frame 19
CHANGED65 = INK_FROM + INK_FRAMES - 1           # frames 0..CHANGED65-1 are drawn again


def card65():
    """(frame function of the re-drawn opening, the V11 card module)."""
    import rev_v11_65 as R
    sys.path.insert(1, str(RENDER / "vector"))
    v = _by_path("vrev8", RENDER / "vector/rev8.py")
    v.install()
    state = {"a": 1.0}

    def card_frame(spec, i):
        c = R.O.card_setup(spec)
        ro = c["RO"]
        keep = ro.SCENES[65]
        ro.SCENES[65] = lambda sp, t: ([], {})
        try:
            ground = R._card(spec, i).astype(np.float32)
        finally:
            ro.SCENES[65] = keep
        a = min(max((i - INK_FROM + 1) / float(INK_FRAMES), 0.0), 1.0)
        for ink, alpha in R.layers():
            k = alpha * a
            ground = ground * (1.0 - k) + np.array(ink, np.float32) * k
        return np.clip(np.rint(ground), 0, 255).astype(np.uint8)
    R.O.card_frame = card_frame
    spec = R.O.load(65)
    return (lambda i: R.O.frame_65(spec, i, "review")[0]), R


def yuv(rgb_frames):
    """rgb24 frames to the card clip's yuv420p bt709 tv, as its encoder converted them."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "24", "-i", "-",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"],
                       input=b"".join(np.ascontiguousarray(f).tobytes() for f in rgb_frames), capture_output=True, check=True)
    return p.stdout


def build65(out: Path):
    if sha(OLD65) != OLD65_SHA:
        raise SystemExit("REFUSED: the V11 card clip is not the recorded file")
    frame, R = card65()
    errs = R.check()
    if errs:
        raise SystemExit("; ".join(errs))
    old = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(OLD65), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                         capture_output=True, check=True).stdout
    size = 1920 * 1080 * 3 // 2
    assert len(old) == size * N65
    head = yuv(frame(i) for i in range(CHANGED65))
    assert len(head) == size * CHANGED65
    raw = head + old[size * CHANGED65:]
    out.mkdir(parents=True, exist_ok=True)
    clip = out / "shot-65-finished.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", "24",
                    "-i", "-", "-c:v", "libx264", "-preset", "medium", "-qp", "0", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip)],
                   input=raw, check=True)
    back = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(clip), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                          capture_output=True, check=True).stdout
    if back != raw:
        raise SystemExit("REFUSED: the stored clip does not decode to the frames written")
    man = {"shot": 65, "state": "maker's state, not accepted", "finding": "V13-02", "clip": str(clip.relative_to(ROOT)),
           "clip_sha256": sha(clip), "frames": N65, "fps": 24, "size": [1920, 1080],
           "encoder": "libx264 -qp 0 (lossless) yuv420p bt709 tv",
           "from_clip": {"path": str(OLD65.relative_to(ROOT)), "sha256": OLD65_SHA,
                         "frames_kept": f"{CHANGED65}-{N65 - 1}, decoded samples identical"},
           "redrawn": f"frames 0-{CHANGED65 - 1}: the same dissolve from shot 64; the card's words and rule fade in over frames "
                      f"{INK_FROM}-{INK_FROM + INK_FRAMES - 1}, after shot 64's picture and labels are gone",
           "driver": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha(__file__)}}
    (out / "shot-65.manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(man["clip_sha256"])


# ------------------------------------------------------------------ shots 24 and 34 (photo.py), the other reviewer's two checks
CAP24_UP = 130          # shot 24's attribution up, clear of viewer captions enlarged to 200 % (two lines start near row 818)
TAIL34_DAY = 2.25       # shot 34's nine-word last line: cue at 4.25 s (0.44 s after the strike), 2.0 s fully on screen, was 1.5 s


def photo24():
    import photo as M
    spec = json.loads((ROOT / "docs/media-studio/render/composite/shots-v13/shot-24.json").read_text(encoding="utf-8"))
    spec["caption"]["baselines"] = [y - CAP24_UP for y in spec["caption"]["baselines"]]
    SPECS.mkdir(parents=True, exist_ok=True)
    (SPECS / "shot-24.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    M.SPEC_PATH = SPECS / "shot-24.json"
    s = M.load()
    return (lambda: M.check(s)), (lambda i: M.render_frame(s, i)), (lambda out: M.build(s, out))


def photo34():
    import photo as M
    RU = M.RU
    plain = RU.tail_for
    RU.tail_for = lambda spec, action: TAIL34_DAY if spec.get("shot") == 34 and action == "day" else plain(spec, action)
    s = M.load34()
    day = next(c for c in s["cues"] if c["action"] == "day")
    assert abs(day["t"] - (s["duration"] - TAIL34_DAY)) < 1e-6
    s["retime_log"] = [x for x in s["retime_log"] if "(day)" not in x] + [
        f"V14: cue (day) at {day['t']} s: its nine-word line gets a {TAIL34_DAY} s reading tail (house rule 1.75 s); word at {day['word_t']}"]
    return (lambda: M.check34(s)), (lambda i: M.render_frame34(s, i)), (lambda out: M.build34(s, out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    n = a.shot
    if n == 65:
        if a.still:
            frame, _ = card65()
            a.still.mkdir(parents=True, exist_ok=True)
            for i in a.frame:
                Image.fromarray(frame(i)).save(a.still / f"65-f{i:04d}.png")
        elif a.out:
            build65(a.out.resolve())
        return 0
    with (contextlib.nullcontext({24: photo24, 34: photo34}[n]()) if n in (24, 34) else adapter(n)) as (check, frame, build):
        if a.check:
            errs = check()
            print(f"shot {n}:", errs[:8] if errs else "ok")
            return 1 if errs else 0
        if a.still:
            a.still.mkdir(parents=True, exist_ok=True)
            if frame is None:
                import composite as C
                C.run(n, a.still, stills=a.frame)
                return 0
            for i in a.frame:
                fr = frame(i)
                Image.fromarray(fr[0] if isinstance(fr, tuple) else fr).save(a.still / f"{n:02d}-f{i:04d}.png")
            return 0
        build(a.out.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
