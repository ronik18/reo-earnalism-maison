#!/usr/bin/env python3
"""V17, shot 54 (review defects D03, D09, D10).  Maker's state: nothing here accepts a clip.

  D03  the panel's flat glyphs are the lit models of rev_v17_sprites.py on a lit ground strip with contact shadows; the card is a
       graded glass panel with a soft shadow; the arrows glow
  D09  the card and everything on it stand 26 px lower, so its corner is clear of the emblem and the emblem can stay on
  D10  'air', 'sea', 'core' are set at the label size (cap 49 px; they were cap 30 px)

Words, cues, motion, plate and camera are the accepted shot's.  The spec is written to specs/v17/ from the fv1 spec; the voluntary
credit lines stay removed (labels_v15.py builds it).

    rev_v17_54.py OUTDIR | --check | --stills DIR FRAME...      (python -B)
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
COMP = ROOT / "docs/media-studio/render/composite"
sys.path[:0] = [str(HERE), str(COMP), str(COMP.parent / "vector")]
SRC = COMP / "shots-v7/fv1/shot-54.json"
SPEC = HERE / "specs/v17/shot-54.json"
DOWN = 26


def make_spec() -> None:
    s = json.loads(SRC.read_text(encoding="utf-8"))
    el = {e["id"]: e for e in s["elements"]}
    el["card"]["box"] = [1230, 150 + DOWN, 1810, 796]
    el["lbl"]["xy"] = [1520, 220 + DOWN]
    el["gbar"]["y"] = 382 + DOWN
    el["gl"]["bottom"] = 372 + DOWN + 3
    el["rd"]["xy"] = [1520, 560 + DOWN]
    el["ret"]["y"] = 470 + DOWN
    el["back"]["xy"] = [1492, 456 + DOWN]
    for arrow, y in zip(el["layers"]["arrows"], (632, 694, 756)):
        arrow["y"] = y
    s["notes"] = s["notes"] + ["V17 (D03, D09, D10): card and contents 26 px lower, card to y 796, layer arrows 62 px apart at y 632, 694, 756 "
                               "with their words at the label size; drawn by master-v15/composite/rev_v17_54.py."]
    SPEC.parent.mkdir(parents=True, exist_ok=True)
    SPEC.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def core(argv) -> int:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    import composite as C
    import pkgc as L
    import pictures as P
    import tokens as K
    import rev_v17_stage as ST
    ST.sprite_record()
    S2 = L.S2
    L.spec_path = lambda k: SPEC
    L.ENCODER = "x264-10bit"

    def over(cv, box, rgb, alpha):
        """Straight-alpha composite of float rgb (0..255) and alpha (0..1), both given at 2x canvas pixels over box (output px)."""
        L.put(cv, box, rgb, alpha)

    def draw_card(cv, spec, e, t):
        a = L.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        x0, y0, x1, y1 = e["box"]
        pad = 34
        bx = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
        w, h = (bx[2] - bx[0]) * S2, (bx[3] - bx[1]) * S2
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([pad * S2, pad * S2, w - pad * S2, h - pad * S2], radius=26 * S2, fill=255)
        m = np.asarray(mask, np.float32) / 255.0
        sh = np.asarray(mask.filter(ImageFilter.GaussianBlur(13 * S2)), np.float32) / 255.0
        sh = np.roll(sh, (10 * S2, 4 * S2), axis=(0, 1))
        over(cv, bx, np.zeros((h, w, 3), np.float32), sh * (1 - m) * 0.55 * a)
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
        panel = np.array(P.hexrgb(K.PANEL), np.float32)
        lift = (1 - yy) ** 1.6 * 0.85 + (1 - xx) * 0.25
        rgb = panel[None, None, :] + lift[..., None] * np.array([17, 25, 40], np.float32) - (yy ** 2)[..., None] * np.array([5, 7, 11], np.float32)
        over(cv, bx, rgb, m * 0.95 * a)
        inner = Image.new("L", (w, h), 0)
        ImageDraw.Draw(inner).rounded_rectangle([pad * S2 + 3, pad * S2 + 3, w - pad * S2 - 3, h - pad * S2 - 3], radius=26 * S2 - 3, fill=255)
        rim = np.clip(m - np.asarray(inner, np.float32) / 255.0, 0, 1)
        line = np.array(P.hexrgb(K.LINE), np.float32)
        edge = line + ((1 - yy) * (1 - 0.5 * xx))[..., None] * np.array([80, 112, 160], np.float32)
        over(cv, bx, edge * np.ones((h, w, 3), np.float32), rim * 0.85 * a)

    def draw_bar(cv, spec, e, t):
        """The stopped ground: a lit strip of soil under the grey 'stopped' edge."""
        a = L.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        x0, x1, y = e["x0"], e["x1"], e["y"]
        bx = (x0 - 8, y - 4, x1 + 8, y + 36)
        w, h = (bx[2] - bx[0]) * S2, (bx[3] - bx[1]) * S2
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        ox, oy = xx / S2 - 8, yy / S2 - 4                                # output px from (x0, y)
        depth = np.clip(oy / 30.0, 0, 1)
        n = (ST._noise(81, ox / 13.0, oy / 4.5) - 0.5) + 0.7 * (ST._noise(82, ox / 4.0, oy / 2.0) - 0.5)
        soil = np.array([112, 87, 60], np.float32) * (1 - depth)[..., None] + np.array([34, 27, 24], np.float32) * depth[..., None]
        rgb = soil * (1 + 0.55 * n)[..., None]
        ends = np.clip(np.minimum(ox + 6, (x1 - x0) + 6 - ox) / 14.0, 0, 1)
        al = np.clip(oy + 0.5, 0, 1) * np.clip((31 - oy) / 6.0, 0, 1) * ends
        over(cv, bx, rgb, al * a)
        L.poly(cv, [(x0, y), (x1, y)], e.get("colour", K.STOPPED), a * 0.85, 7)

    def sprite(kind, w, h):
        arr = ST.sprite(kind, w, h)
        return Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")

    def draw_glyphs(cv, spec, e, t):
        a = L.alpha_of(spec, e, t)
        if a <= 0.003:
            return
        sl = L.slide_px(spec, e, t)
        for g in e["items"]:
            w, h = L.sprite_size(g["k"], e["scale"])
            x = g["x"] + sl
            bw = int(w) + 40
            bx = (int(x) - 20, e["bottom"] - 10, int(x) - 20 + bw, e["bottom"] + 12)
            yy, xx = np.mgrid[0:(bx[3] - bx[1]) * S2, 0:bw * S2].astype(np.float32)
            ox, oy = bx[0] + xx / S2, bx[1] + yy / S2
            cx = x + w / 2 + 3
            sh = np.exp(-(((ox - cx) / (w * 0.52)) ** 4 + ((oy - e["bottom"] - 1.5) / 4.5) ** 2))
            over(cv, bx, np.zeros((*sh.shape, 3), np.float32), sh * 0.75 * a)
            im = sprite(g["k"], int(round(w * S2)), int(round(h * S2)))
            if a < 0.999:
                al = np.asarray(im.getchannel("A"), np.float32) * a
                im.putalpha(Image.fromarray(al.astype(np.uint8), "L"))
            cv.alpha_composite(im, dest=(int(round(S2 * x)), int(round(S2 * (e["bottom"] - h)))))

    base_layers = L.draw_layers
    font = P.font("label", S2)

    def draw_layers(cv, spec, e, t):
        a = L.alpha_of(spec, e, t)
        g = P.ease((t - L.cue(spec, e["cue"])) / 0.8)
        if a > 0.003 and g > 0.003:
            for ar in e["arrows"]:                                          # a soft glow of the arrow's own colour under it
                x1 = ar["x0"] + (ar["x1"] - ar["x0"]) * g
                bx = (ar["x0"] - 30, ar["y"] - 30, int(x1) + 30, ar["y"] + 30)
                w, h = (bx[2] - bx[0]) * S2, 60 * S2
                lay = Image.new("L", (w, h), 0)
                ImageDraw.Draw(lay).line([(30 * S2, 30 * S2), (w - 30 * S2, 30 * S2)], fill=255, width=16 * S2)
                gl = np.asarray(lay.filter(ImageFilter.GaussianBlur(9 * S2)), np.float32) / 255.0
                over(cv, bx, np.ones((h, w, 3), np.float32) * np.array(P.hexrgb(ar["colour"]), np.float32), gl * 0.55 * a)
        base_layers(cv, spec, e, t)
        for word, arrow in zip(("air", "sea", "core"), e["arrows"]):          # M-03's names, now at the label size (D10)
            on = a * L.X.ease_in(t, L.word_t(spec, "w:" + word))
            if on > 0.003:
                d = ImageDraw.Draw(cv)
                xy = (1594 * S2, (arrow["y"] + 17) * S2)
                d.text(xy, word, font=font, anchor="ls", fill=L.col(arrow["colour"], on))

    L.draw_card, L.draw_bar, L.draw_glyphs, L.draw_layers = draw_card, draw_bar, draw_glyphs, draw_layers
    L.DRAWERS.update(card=draw_card, bar=draw_bar, glyphs=draw_glyphs, layers=draw_layers)
    base_check = L.check

    def check(spec):
        """The spec's standing credit unit is never drawn (labels_v15.py, section BW), and the card now covers its old slot: the
        engine's problems about that unit are about text that is not in the picture.  Every other problem stands."""
        return [x for x in base_check(spec) if not x.split(": ", 1)[-1].startswith("unit ")]
    L.check = check
    spec = L.load(54)
    if argv[0] == "--check":
        errs = L.check(spec)
        print("shot 54:", errs[:12] or "ok")
        return 1 if errs else 0
    if argv[0] == "--stills":
        out = Path(argv[1])
        out.mkdir(parents=True, exist_ok=True)
        for f in argv[2:]:
            Image.fromarray(L.render_frame(spec, int(f))).save(out / f"shot-54-f{int(f):04d}.png")
        return 0
    out = Path(argv[0]).resolve()
    m = L.build(spec, out)
    for png in out.glob("shot-54-f*.png"):
        png.unlink()
    clip = Path(m["clip"])
    rec = {"shot": 54, "state": "maker's state, not accepted", "file": clip.name, "bytes": clip.stat().st_size, "sha256": C.sha256(clip),
           "spec": {"path": str(SPEC.relative_to(ROOT)), "sha256": C.sha256(SPEC)}, "driver_sha256": C.sha256(__file__),
           "stage_sha256": C.sha256(ST.__file__), "sprites": ST.sprite_record()["sprites"], "findings": ["D03", "D09", "D10"]}
    (out / "shot-54.record.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(m["clip"], m["clip_sha256"])
    return 0


def main(argv) -> int:
    if argv[0] == "--core":                      # run by labels_v15 (argv: --core OUT), with its text filter installed
        return core([argv[-1]])
    make_spec()
    if argv[0] in ("--check", "--stills"):
        return core(argv)
    import labels_v15 as LV
    LV.DRIVER[54] = (Path(__file__).resolve(), ["--core"])
    sys.argv = ["labels_v15.py", "54", argv[0]]
    LV.main()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
