#!/usr/bin/env python3
"""X-C4 / X-EF-H4 on the revision 4 (V19) local repairs that carry into revision 5 unchanged. Run with python -B.

For each composite shot, the recorded driver (master-v19/composite/rev_v19.py) is applied again, in memory, to the
decoded frames of the clip it names as source. Every plane of every frame is compared with the source array before
the encoder: a pixel that differs outside the boxes the shot's manifest declares is counted. No claim is made about
the encoded x264 files (10-bit, CRF 10, lossy): the row asks for their own motion check instead."""
import hashlib, json, sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
ET = ROOT / "production/audiovisual/earth-stops"
sys.path.insert(0, str(ET / "master-v19/composite"))
import rev_v19 as V  # noqa: E402

SHOTS = [1, 2, 3, 18, 19, 23, 26, 27, 29, 31, 36, 40, 43, 45, 46, 53, 54, 56, 59, 61, 64]
W, H = V.W, V.H


def declared(ops):
    """The union of each declared box and the box its lettering is laid back into (same arithmetic as grow)."""
    m = np.zeros((H, W), bool)
    for o in ops:
        x0, y0, x1, y1 = V.even(o["box"])
        m[y0:y1, x0:x1] = True
        s = o["s"]
        if s:
            ax, ay = x0 + o["a"][0] * (x1 - x0), y0 + o["a"][1] * (y1 - y0)
            nx0 = int(round(ax + (x0 - ax) * s + o["d"][0])) & ~1
            ny0 = int(round(ay + (y0 - ay) * s + o["d"][1])) & ~1
            nw, nh = int(round((x1 - x0) * s)) & ~1, int(round((y1 - y0) * s)) & ~1
            nx0, ny0 = max(0, min(nx0, W - nw)), max(0, min(ny0, H - nh))
            m[ny0:ny0 + nh, nx0:nx0 + nw] = True
    return m


def main(shots):
    driver = hashlib.sha256(Path(V.__file__).read_bytes()).hexdigest()
    for shot in shots:
        man = json.loads((ET / f"media/composite-master-v19/shot-{shot:02d}.manifest.json").read_text())
        src, src_sha = V.current(shot)
        clip = V.Clip(src)
        ops = V.OPS.get(shot, [])
        g = V.gains(clip, ops) if ops else []
        extra, boxes, how = None, list(ops), "manifest note boxes and their laid-back boxes"
        if shot == 56:
            extra = V.dials_op(clip)
        if shot == 54:
            extra, info = V.panel_op(clip)
        mask = declared(boxes)
        if shot == 56:       # the two dial boxes, their enlarged boxes and the two words drawn beside them
            mask |= declared([{"box": (cx - V.DR, cy - V.DR, cx + V.DR, cy + V.DR), "s": V.DS, "a": (0.5, 0.5), "d": (0, 0)}
                              for (cx, cy), _ in V.DIALS])
            for (cx, cy), word in V.DIALS:
                b = V.R.layer_text([(word, 1750 - int(V.DR * V.DS) - 22, cy + 17, "right")], 48, V.R.INK, "Medium").getbbox()
                mask[b[1] & ~1:(b[3] + 1) & ~1, b[0] & ~1:(b[2] + 1) & ~1] = True
            how += "; plus the two dials and their words"
        if shot == 54:
            x0, y0, x1, y1 = V.PANEL
            mask[y0:info["foot"] + 8, x0:x1] = True
            how += "; plus the panel window down to its recorded foot"
        bad = total_out = changed_in = n = 0
        for i, planes in enumerate(clip.frames()):
            before = [p.copy() for p in planes]
            for o, k in zip(ops, g):
                if o.get("from", 0) <= i <= o.get("to", i):
                    V.grow(planes, o, k)
            if extra:
                extra(planes, i)
            for p, b in zip(planes, before):
                sx, sy = W // p.shape[1], H // p.shape[0]
                mm = mask[::sy, ::sx]
                assert p.shape == b.shape and p.dtype == b.dtype
                d = p != b
                bad += int((d & ~mm).sum())
                changed_in += int((d & mm).sum())
                total_out += int((~mm).sum())
            n += 1
        print(json.dumps({"shot": shot, "frames": n, "of": man["frames"], "source": man["source"]["file"],
                          "source_sha_matches_manifest": src_sha == man["source"]["sha256"],
                          "driver_sha_matches_manifest": driver == man["driver"]["sha256"],
                          "built_clip_sha256": man["clip_sha256"],
                          "built_file_matches_manifest": V.R.sha(ET / f"media/composite-master-v19/{man['clip']}") == man["clip_sha256"],
                          "mask": how, "mask_share": round(float(mask.mean()), 4),
                          "samples_outside_mask": total_out, "differing_outside_mask": bad,
                          "differing_inside_mask": changed_in}), flush=True)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or SHOTS)
