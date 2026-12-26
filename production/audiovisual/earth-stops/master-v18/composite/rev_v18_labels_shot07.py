#!/usr/bin/env python3
"""Revision 3, shot 07 (review of b8f9d20d: D09, N11).  Maker's build.

The top-right speed card is taken off and its words join the source note at the foot, so the logo emblem can stay on for the
whole shot.  The picture behind the card is recovered from the sister render E (same globe, same frames, no card there): E is
brought to E+'s display curve by a per-channel table fitted, frame by frame, on a part of the globe that carries no lettering
in either clip.  Nothing is generated.

    rev_v18_labels_shot07.py                          build media/composite-master-v18/shot-07.mov
    rev_v18_labels_shot07.py --stills DIR FRAME ...   composed frames as PNG, nothing built
(run with python -B)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import rev_v18_labels as R

SISTER = R.MEDIA / "received-ws-e-shot07-20261222/shot-07-E.mov"
SISTER_SHA = None                          # read from the folder's SHA256SUMS below
CARD = (1208, 60, 1842, 206)               # the speed card of E+ (x 1222-1826, rows 72-194) with a margin
FIT = (400, 520, 1850, 790)                # globe without lettering in E+ and in E
NOTE = (92, 800, 1702, 938)                # the foot box of E+, whose exact place the merged note takes
FS = 44                                    # Inter cap height 32 px at 1080p, 6.5 px at 390 px wide
LINE1 = "rendered from satellite data, not a live view or a photograph"
LINE2 = "cloud drift: time-lapse illustration, not a model"
RATE = "; about 1,400\u00d7 real speed"    # comes in with the fade the speed card had


def rgb(pl, box):
    x0, y0, x1, y1 = box
    y = (pl[0][y0:y1, x0:x1].astype(np.float32) - 64) / 876
    u = (pl[1][y0:y1, x0:x1].astype(np.float32) - 512) / 896
    v = (pl[2][y0:y1, x0:x1].astype(np.float32) - 512) / 896
    r, b = y + 1.5748 * v, y + 1.8556 * u
    return np.stack([r, (y - 0.2126 * r - 0.0722 * b) / 0.7152, b], -1)


def table(src, dst):
    q = np.clip(((src + 0.25) * 1000).astype(np.int64), 0, 1599).ravel()
    n = np.bincount(q, minlength=1600)
    t = np.bincount(q, weights=dst.ravel().astype(np.float64), minlength=1600)
    x = np.where(n > 2)[0]
    return lambda v: np.interp((v + 0.25) * 1000, x, t[x] / n[x])


def recovered(own, sister):
    """(the CARD box of own without the card, as yuv planes, float; the part of the box the card changes, 0..255 levels)."""
    a, b = rgb(own, FIT), rgb(sister, FIT)
    s = rgb(sister, CARD)
    got = np.stack([table(b[..., c], a[..., c])(s[..., c]) for c in range(3)], -1).astype(np.float32)
    diff = float(np.abs(got - rgb(own, CARD)).mean() * 255)
    r, g, bl = got[..., 0], got[..., 1], got[..., 2]
    y = 0.2126 * r + 0.7152 * g + 0.0722 * bl
    return [64 + 876 * y, 512 + 896 * (bl - y) / 1.8556, 512 + 896 * (r - y) / 1.5748], diff


def note_layer(extra):
    im = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(NOTE, radius=14, fill=(6, 14, 24, 255))
    f = R.font(FS)
    d.text((108, 856), LINE1, font=f, fill=R.INK, anchor="ls")
    d.text((108, 916), LINE2, font=f, fill=R.INK, anchor="ls")
    if extra:
        x = 108 + d.textlength(LINE2, font=f)
        d.text((x, 916), RATE, font=f, fill=R.INK, anchor="ls")
    assert 108 + max(d.textlength(LINE1, font=f), d.textlength(LINE2 + RATE, font=f)) < NOTE[2] - 16
    return im


def main():
    src, src_sha = R.current_source(7)
    listed = dict(reversed(ln.split()) for ln in (SISTER.parent / "SHA256SUMS.txt").read_text().splitlines() if ln.strip())
    sister_sha = R.sha(SISTER)
    want = next(h for name, h in listed.items() if name.endswith(SISTER.name))
    if sister_sha != want:
        raise SystemExit("REFUSED: the E render is not the file its folder lists")
    clip, sister = R.Clip(src), R.Clip(SISTER)
    assert clip.pix == sister.pix == "yuv444p10le" and clip.n == sister.n

    # first pass: how strongly the card shows in each frame (its fade)
    diffs = [recovered(a, b)[1] for a, b in zip(clip.frames(), sister.frames())]
    floor = max(diffs[:110])                               # frames before the card: the recovery's own error
    top = max(diffs)
    assert top > 6 * floor, (floor, top)
    fade = [float(np.clip((d - floor * 1.5) / (top * 0.97 - floor * 1.5), 0, 1)) for d in diffs]
    first = next(i for i, a in enumerate(fade) if a > 0)
    print(f"card from frame {first}; recovery error before it {floor:.2f} levels of 255, card {top:.1f}")

    base, with_rate = note_layer(False), note_layer(True)
    x0, y0, x1, y1 = CARD
    yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(np.float32)
    edge = np.clip(np.minimum.reduce([xx, x1 - x0 - 1 - xx, yy, y1 - y0 - 1 - yy]) / 5.0, 0, 1)

    args = sys.argv[1:]
    stills = (Path(args[1]), [int(x) for x in args[2:]]) if args[:1] == ["--stills"] else None
    pairs = zip(sorted(stills[1]), sister.frames(sorted(stills[1]))) if stills else enumerate(sister.frames())

    def apply(planes, i):
        j, other = next(pairs)
        assert i == j
        if i >= first:
            got, _ = recovered(planes, other)
            for plane, g in zip(planes, got):
                reg = plane[y0:y1, x0:x1]
                reg[:] = np.clip(np.rint(reg * (1 - edge) + g * edge), 0, 1023)
        R.paint(planes, base)
        if fade[i] > 0:
            x, y = 108 + int(R.font(FS).getlength(LINE2)), 870
            box = (x, y, NOTE[2], 934)
            part = Image.new("RGBA", (R.W, R.H), (0, 0, 0, 0))
            part.paste(with_rate.crop(box), box)
            R.paint(planes, part, fade[i])

    R.write_clip(7, clip, src_sha, apply,
                 {"D09": "speed card removed; picture behind it recovered from the E render", "sister": {
                     "file": str(SISTER.relative_to(R.EARTH)), "sha256": sister_sha},
                  "N11": [LINE1, LINE2 + RATE], "card_first_frame": first}, stills,
                 extra_driver=[__file__])


if __name__ == "__main__":
    main()
