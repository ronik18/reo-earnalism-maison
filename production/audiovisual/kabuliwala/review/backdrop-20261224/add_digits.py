"""Version bd6: give the four-digit hands and the four-toed foot their fifth digit by drawing crease lines.

The formal review of 24 Dec 2026 rated a missing digit high, so the owner-approved bd5 sheets could not be
frozen; the owner then asked for the missing digits to be added. Free, local and deterministic: reads the three
bd5 pictures, checks their recorded hashes and writes bd6. Run from the title root.
"""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).parent

# per picture: line paths to draw, paths of old lines to paint out first (source pixel coordinates)
EDITS = {
    "anchor-mini-default": {
        "draw": [[(280.5, 1098), (283.5, 1106), (288, 1114), (294, 1122), (301, 1128.5)]],
        "erase": [],
    },
    "anchor-mother-default": {
        "draw": [[(609, 965.5), (606.5, 973), (604, 980), (601.5, 985.5), (599, 988.5)]],
        "erase": [],
    },
    "anchor-rahamat-after": {
        "draw": [[(301, 1035), (305, 1045), (307.5, 1055), (310, 1066), (313, 1072.5), (316, 1076)],
                 [(313.5, 1034), (317.5, 1045), (320.5, 1056), (323.5, 1064.5), (327, 1070), (331.5, 1073.5)],
                 [(610, 1535), (616, 1538), (620.5, 1542.5), (623, 1547), (623.5, 1552.5)]],
        "outline": [[(316, 1075.8), (319, 1075), (322, 1074.4), (325.5, 1074.6)]],
        "erase": [[(306.5, 1034), (310, 1040), (312.5, 1049), (315, 1059), (317.5, 1066), (320, 1070.5), (321.5, 1072)]],
    },
}


def stroke(shape, points, width, taper=True):
    """A smooth (Catmull-Rom) stroke through the points, as coverage 0..1; its first end is thinner."""
    H, W = shape
    p = np.float32(points)
    q = np.vstack([p[:1], p, p[-1:]])
    path = []
    for k in range(1, len(q) - 2):
        a, b, c, d = q[k - 1], q[k], q[k + 1], q[k + 2]
        for t in np.linspace(0, 1, 16):
            path.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                               + (-a + 3 * b - 3 * c + d) * t ** 3))
    big = np.zeros((H * 8, W * 8), np.uint8)
    for n in range(len(path) - 1):
        w = width * (min(1.0, 0.4 + 0.6 * n / (0.3 * len(path))) if taper else 1.0)
        a, b = [tuple(int(v) for v in np.round(path[i] * 8)) for i in (n, n + 1)]
        cv2.line(big, a, b, 255, max(1, int(round(w * 8))), cv2.LINE_AA)
    return cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def line_colour(rgb, points):
    """The darkness of the picture's own lines near a path: the median of the darkest pixels around it."""
    x0, y0 = np.floor(np.min(points, axis=0) - 6).astype(int)
    x1, y1 = np.ceil(np.max(points, axis=0) + 6).astype(int)
    px = rgb[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32)
    lum = px @ np.float32([0.299, 0.587, 0.114])
    return np.median(px[lum <= np.percentile(lum, 6)], axis=0)


def main():
    record = json.loads((HERE / "record-bd5.json").read_text(encoding="utf-8"))
    rows = record["items"] if "items" in record else record
    out_record = {}
    for key, edit in EDITS.items():
        source = HERE / f"{key}--bd5.png"
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        assert digest in json.dumps(rows), f"{source.name} is not the recorded bd5 picture"
        rgb = np.asarray(Image.open(source).convert("RGB"))
        work, shape = rgb.copy(), rgb.shape[:2]
        for path in edit["erase"]:
            mask = (stroke(shape, path, 4.6, taper=False) > 0.05).astype(np.uint8) * 255
            work = cv2.inpaint(work, mask, 3, cv2.INPAINT_TELEA)
        out = work.astype(np.float32)
        for path in edit["draw"]:
            ink = stroke(shape, path, 1.7)[..., None]
            out = out * (1 - ink) + line_colour(rgb, np.float32(path)) * ink
        for path in edit.get("outline", []):
            ink = stroke(shape, path, 1.1, taper=False)[..., None]
            out = out * (1 - ink) + line_colour(rgb, np.float32(path)) * ink
        out = np.clip(np.round(out), 0, 255).astype(np.uint8)
        dest = HERE / f"{key}--bd6.png"
        Image.fromarray(out).save(dest)
        changed = np.any(out != rgb, axis=2)
        out_record[key] = {"source": source.name, "source_sha256": digest, "output": dest.name,
                           "output_sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
                           "changed_pixels": int(changed.sum()), "lines_drawn": len(edit["draw"]),
                           "lines_painted_out": len(edit["erase"])}
        print(key, "changed pixels:", int(changed.sum()))
    (HERE / "record-bd6.json").write_text(json.dumps(out_record, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
