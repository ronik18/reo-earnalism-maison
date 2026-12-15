"""Touch-up: local, deterministic repaint of small defects inside hand-placed boxes.

Free open generators keep drawing details a story forbids (a bindi or ear studs on a child
widow, a judge's moustache, overhead wires in an 1880s lane, corner signatures, fruit out of
season) and text-prompted masks miss them. A touch-up repaints only hand-placed boxes of an
imported still with OpenCV (Apache-2.0), on the CPU, with no model and no randomness:

  {"op": "inpaint", "box": [x0, y0, x1, y1], "radius": 3..15, "method": "telea"|"ns"}
  {"op": "recolor", "box": [...], "from": {"hue": [h0, h1], "sat_min": s}, "to": "#F4F1EA"}
  {"op": "fill", "box": [...], "sample": [x, y]}
  {"op": "clone", "box": [...], "from": [dx, dy]}
  {"op": "patch", "box": [...], "file": "touchup/patches/<name>.png", "sha256": "<hex>"}   (set the box to a
      hand-composited image of exactly the box's size, kept in the title and hash-checked; for a repaint the
      other ops cannot express, such as moving an object. The patch file is part of the job's evidence.)
  {"op": "bridge", "box": [...], "slope": s}   (repaint the box by blending the column just left of
      it into the column just right of it along lines of the given slope (dy/dx, -1..1), so a sloped
      wall edge, skirting or floor line runs straight through where an object was)
  {"op": "heal", "box": [...]}   (redraw the selection with retouch's fill: harmonic from its edge plus texture
      sampled from a ring of untouched pixels, seeded from the image's own sha256, so it is deterministic; for
      removing an object from a plain ground, such as a frame on a wall or a figure in an empty plate. Retouch's
      small-defect rule holds: one heal selection at most 3% of the image, an item's heal selections at most 6%.
      No op-specific keys.)

Boxes are source pixel coordinates, x1/y1 exclusive. Every op may narrow its box with
"mask": "box" (default) | "ellipse" (inscribed) | "color" ("target": "#RRGGBB", "tol": RGB
distance, "grow": px) | "line" ("line": [x0, y0, x1, y1], "width": px; a stick, wire or pole). Edits are feathered over "feather" px (default 3) inside the box, so
pixels outside every box stay byte-identical. Hues are degrees 0-360 (h0 > h1 wraps through
red); saturation (chroma: max - min channel) and lightness are 0-1. recolor keeps each
pixel's Lab lightness by default; "lightness": "shade" puts the target's lightness under the pixels' own shading instead (a
coloured sari edge to white without leaving a grey stripe).

An item may also carry "crop": {"box": [x0, y0, x1, y1], "size": [w, h]} (12 Dec 2026): after its ops (which may
then be empty) the box is cut out and scaled with Lanczos to w x h, for a 9:16 subject crop of a close-up that will
not outpaint. The box's aspect must match the size's within 1%, and the scale may not exceed 4x. The mask is cropped
and scaled the same way (nearest).
"""
from pathlib import Path

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover - reported by apply()
    cv2 = None

OPS = ("inpaint", "recolor", "fill", "clone", "bridge", "patch", "heal")
MASKS = ("box", "ellipse", "color", "line")
RADIUS = (3, 15)
FEATHER = (0, 20)
DEFAULT_FEATHER = 3
MAX_OPS = 40
CROP_MAX_SCALE = 4.0
CROP_ASPECT_TOL = 0.01
CROP_MAX_SIDE = 4096
_OP_KEYS = {"inpaint": {"radius", "method"}, "recolor": {"from", "to", "lightness"},
            "fill": {"sample"}, "clone": {"from"}, "bridge": {"slope"}, "patch": {"file", "sha256"},
            "heal": set()}
_COMMON = {"op", "box", "mask", "target", "tol", "grow", "feather", "line", "width", "note"}


def opencv_version() -> str:
    _need_cv2()
    return cv2.__version__


def _need_cv2():
    if cv2 is None:
        raise ValueError("touchup needs opencv-python-headless (software/requirements-touchup.txt)")


def _int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _hex(v, what):
    if not (isinstance(v, str) and len(v) == 7 and v[0] == "#"):
        raise ValueError(f"{what} must be a #RRGGBB colour, not {v!r}")
    try:
        return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        raise ValueError(f"{what} must be a #RRGGBB colour, not {v!r}") from None


def validate_crop(crop, size) -> dict:
    """Check an item's crop {"box": [x0, y0, x1, y1], "size": [w, h]} against an image size (w, h)."""
    w, h = size
    if not isinstance(crop, dict):
        raise ValueError('crop must be {"box": [x0, y0, x1, y1], "size": [w, h]}')
    extra = set(crop) - {"box", "size", "note"}
    if extra:
        raise ValueError(f"crop: unknown field(s) {', '.join(sorted(extra))}")
    box, out = crop.get("box"), crop.get("size")
    if not (isinstance(box, list) and len(box) == 4 and all(_int(v) for v in box)):
        raise ValueError("crop box must be [x0, y0, x1, y1] integers")
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
        raise ValueError(f"crop box {box} is not inside the {w}x{h} image")
    if not (isinstance(out, list) and len(out) == 2 and all(_int(v) and 0 < v <= CROP_MAX_SIDE for v in out)):
        raise ValueError(f"crop size must be [w, h] integers from 1 to {CROP_MAX_SIDE}")
    bw, bh = x1 - x0, y1 - y0
    if abs((bw / bh) / (out[0] / out[1]) - 1) > CROP_ASPECT_TOL:
        raise ValueError(f"crop box {bw}x{bh} does not have the aspect of size {out[0]}x{out[1]} "
                         f"(within {CROP_ASPECT_TOL:.0%})")
    if out[0] / bw > CROP_MAX_SCALE:
        raise ValueError(f"crop box {bw}x{bh} would upscale more than {CROP_MAX_SCALE:g}x to {out[0]}x{out[1]}")
    return crop


def _crop(arr: np.ndarray, crop, resample) -> np.ndarray:
    from PIL import Image
    x0, y0, x1, y1 = crop["box"]
    im = Image.fromarray(np.ascontiguousarray(arr[y0:y1, x0:x1]))
    return np.asarray(im.resize(tuple(crop["size"]), resample))


def validate_ops(ops, size, allow_empty=False) -> list:
    """Check an op list against an image size (w, h); returns the ops unchanged or raises."""
    w, h = size
    low = 0 if allow_empty else 1
    if not isinstance(ops, list) or not low <= len(ops) <= MAX_OPS:
        raise ValueError(f"ops must be a list of {low} to {MAX_OPS} ops")
    for i, op in enumerate(ops):
        where = f"op {i + 1}"
        if not isinstance(op, dict) or op.get("op") not in OPS:
            raise ValueError(f"{where}: op must be one of {', '.join(OPS)}")
        kind = op["op"]
        extra = set(op) - _COMMON - _OP_KEYS[kind]
        if extra:
            raise ValueError(f"{where} ({kind}): unknown field(s) {', '.join(sorted(extra))}")
        box = op.get("box")
        if not (isinstance(box, list) and len(box) == 4 and all(_int(v) for v in box)):
            raise ValueError(f"{where}: box must be [x0, y0, x1, y1] integers")
        x0, y0, x1, y1 = box
        if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
            raise ValueError(f"{where}: box {box} is not inside the {w}x{h} image")
        mask = op.get("mask", "box")
        if mask not in MASKS:
            raise ValueError(f"{where}: mask must be one of {', '.join(MASKS)}")
        if mask == "color":
            _hex(op.get("target"), f"{where} target")
            if not _num(op.get("tol")) or not 0 < op["tol"] <= 442:
                raise ValueError(f"{where}: a color mask needs tol (RGB distance 1-442)")
        elif "target" in op or "tol" in op:
            raise ValueError(f"{where}: target/tol belong to mask \"color\"")
        if mask == "line":
            ln, wd = op.get("line"), op.get("width")
            if not (isinstance(ln, list) and len(ln) == 4 and all(_int(v) for v in ln)
                    and 0 <= ln[0] < w and 0 <= ln[2] < w and 0 <= ln[1] < h and 0 <= ln[3] < h):
                raise ValueError(f"{where}: a line mask needs line [x0, y0, x1, y1] inside the image")
            if not _int(wd) or not 1 <= wd <= 40:
                raise ValueError(f"{where}: a line mask needs width 1-40 px")
        elif "line" in op or "width" in op:
            raise ValueError(f"{where}: line/width belong to mask \"line\"")
        if "grow" in op and (not _int(op["grow"]) or not 0 <= op["grow"] <= 10):
            raise ValueError(f"{where}: grow must be 0-10 px")
        f = op.get("feather", DEFAULT_FEATHER)
        if not _int(f) or not FEATHER[0] <= f <= FEATHER[1]:
            raise ValueError(f"{where}: feather must be {FEATHER[0]}-{FEATHER[1]} px")
        if kind == "inpaint":
            r = op.get("radius")
            if not _int(r) or not RADIUS[0] <= r <= RADIUS[1]:
                raise ValueError(f"{where}: inpaint radius must be {RADIUS[0]}-{RADIUS[1]}")
            if op.get("method", "telea") not in ("telea", "ns"):
                raise ValueError(f"{where}: inpaint method must be telea or ns")
        elif kind == "recolor":
            src = op.get("from")
            if not isinstance(src, dict) or set(src) - {"hue", "sat_min", "light_min", "light_max"}:
                raise ValueError(f"{where}: recolor from must be {{hue, sat_min[, light_min, light_max]}}")
            hue = src.get("hue")
            if not (isinstance(hue, list) and len(hue) == 2 and all(_num(v) and 0 <= v <= 360 for v in hue)):
                raise ValueError(f"{where}: recolor from.hue must be [h0, h1] degrees 0-360")
            for k in ("sat_min", "light_min", "light_max"):
                if k in src and (not _num(src[k]) or not 0 <= src[k] <= 1):
                    raise ValueError(f"{where}: recolor from.{k} must be 0-1")
            if "sat_min" not in src:
                raise ValueError(f"{where}: recolor from needs sat_min")
            _hex(op.get("to"), f"{where} to")
            if op.get("lightness", "keep") not in ("keep", "shade"):
                raise ValueError(f"{where}: recolor lightness must be keep or shade")
        elif kind == "fill":
            s = op.get("sample")
            if not (isinstance(s, list) and len(s) == 2 and all(_int(v) for v in s)
                    and 0 <= s[0] < w and 0 <= s[1] < h):
                raise ValueError(f"{where}: fill sample must be [x, y] inside the image")
        elif kind == "bridge":
            sl = op.get("slope", 0)
            if not _num(sl) or not -1 <= sl <= 1:
                raise ValueError(f"{where}: bridge slope must be a number -1 to 1 (dy per dx)")
            if not (x0 >= 1 and x1 < w):
                raise ValueError(f"{where}: a bridge box needs a column of pixels on each side (x0 >= 1, x1 < {w})")
        elif kind == "patch":
            f, digest = op.get("file"), op.get("sha256")
            if not (isinstance(f, str) and f and not f.startswith("/") and ".." not in Path(f).parts
                    and f.endswith(".png")):
                raise ValueError(f"{where}: patch file must be a relative .png path inside the title")
            if not (isinstance(digest, str) and len(digest) == 64
                    and all(c in "0123456789abcdef" for c in digest)):
                raise ValueError(f"{where}: patch sha256 must be 64 lowercase hex characters")
        elif kind == "clone":
            d = op.get("from")
            if not (isinstance(d, list) and len(d) == 2 and all(_int(v) for v in d)) or d == [0, 0]:
                raise ValueError(f"{where}: clone from must be a non-zero [dx, dy] offset")
            if not (0 <= x0 + d[0] and x1 + d[0] <= w and 0 <= y0 + d[1] and y1 + d[1] <= h):
                raise ValueError(f"{where}: clone source box {[x0 + d[0], y0 + d[1], x1 + d[0], y1 + d[1]]} "
                                 f"is not inside the {w}x{h} image")
    return ops


def _hard(img, op) -> np.ndarray:
    """The op's selection (bool, whole image size), inside its box only."""
    h, w = img.shape[:2]
    x0, y0, x1, y1 = op["box"]
    m = np.zeros((h, w), np.uint8)
    mode = op.get("mask", "box")
    if mode == "box":
        m[y0:y1, x0:x1] = 1
    elif mode == "ellipse":
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        cx, cy, rx, ry = (x0 + x1 - 1) / 2, (y0 + y1 - 1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        m[y0:y1, x0:x1] = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
    elif mode == "line":  # a thick straight stroke (a stick, wire or pole), clipped to the box
        x_0, y_0, x_1, y_1 = op["line"]
        cv2.line(m, (x_0, y_0), (x_1, y_1), 1, thickness=op["width"], lineType=cv2.LINE_8)
    else:
        t = np.array(_hex(op["target"], "target"), np.float32)
        d = np.sqrt(((img[y0:y1, x0:x1].astype(np.float32) - t) ** 2).sum(axis=2))
        m[y0:y1, x0:x1] = d <= op["tol"]
    grow = op.get("grow", 2 if mode == "color" else 0)
    if grow and m.any():
        m = cv2.dilate(m, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    box = np.zeros_like(m)
    box[y0:y1, x0:x1] = 1
    return (m & box).astype(bool)


def _alpha(hard, feather) -> np.ndarray:
    """Feathered weight: 0 outside the selection, ramping to 1 over `feather` px inside it."""
    if not hard.any():
        return np.zeros(hard.shape, np.float32)
    if feather <= 0:
        return hard.astype(np.float32)
    # distance to the nearest unselected pixel; pad so the image border does not count as one
    pad = cv2.copyMakeBorder(hard.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_REPLICATE)
    dist = cv2.distanceTransform(pad, cv2.DIST_L2, 5)[1:-1, 1:-1]
    return np.clip(dist / float(feather), 0.0, 1.0).astype(np.float32) * hard


def _recolor_target(img, op, hard):
    """(edited image, selection) for recolor: matching pixels moved to the target colour."""
    hls = cv2.cvtColor(img, cv2.COLOR_RGB2HLS_FULL).astype(np.float32)
    hue = hls[..., 0] * 360.0 / 256.0
    # saturation as chroma (max - min channel): HLS saturation explodes near white and black
    f = img.astype(np.float32)
    light, sat = hls[..., 1] / 255.0, (f.max(axis=2) - f.min(axis=2)) / 255.0
    src = op["from"]
    h0, h1 = src["hue"]
    in_hue = (hue >= h0) & (hue <= h1) if h0 <= h1 else (hue >= h0) | (hue <= h1)
    sel = hard & in_hue & (sat >= src["sat_min"])
    if "light_min" in src:
        sel &= light >= src["light_min"]
    if "light_max" in src:
        sel &= light <= src["light_max"]
    matched = sel
    grow = op.get("grow", 1)
    if grow and sel.any():  # take in the anti-aliased rim of the matched pixels
        k = np.ones((2 * grow + 1, 2 * grow + 1), np.uint8)
        sel = cv2.dilate(sel.astype(np.uint8), k).astype(bool) & hard
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    tgt = np.array([[_hex(op["to"], "to")]], np.uint8)
    t_lab = cv2.cvtColor(tgt, cv2.COLOR_RGB2LAB).astype(np.float32)[0, 0]
    new = lab.copy()
    new[..., 1], new[..., 2] = t_lab[1], t_lab[2]
    if op.get("lightness", "keep") == "shade" and matched.any():
        # the target lightness, with the matched pixels' own shading (deviation from their
        # brightest tone) kept, so folds and line art survive; never brighter than the pixel
        # or the target already is (the rim stays as light as it was)
        ref = np.percentile(lab[..., 0][matched], 90)
        new[..., 0] = np.clip(t_lab[0] + (lab[..., 0] - ref), 0, np.maximum(lab[..., 0], t_lab[0]))
    edited = cv2.cvtColor(np.clip(new, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    return edited, sel


def _patch(img, op, root):
    """The box replaced by the recorded patch image (hash-checked, exactly the box's size)."""
    import hashlib
    from PIL import Image
    if root is None:
        raise ValueError("a patch op needs the title root to find its file")
    path = Path(root) / op["file"]
    if not path.is_file():
        raise ValueError(f"patch file {op['file']} is not in the title")
    if hashlib.sha256(path.read_bytes()).hexdigest() != op["sha256"]:
        raise ValueError(f"patch file {op['file']} differs from the sha256 in the op")
    x0, y0, x1, y1 = op["box"]
    with Image.open(path) as im:
        patch = np.asarray(im.convert("RGB"))
    if patch.shape[:2] != (y1 - y0, x1 - x0):
        raise ValueError(f"patch {op['file']} is {patch.shape[1]}x{patch.shape[0]}, the box is {x1 - x0}x{y1 - y0}")
    out = img.copy()
    out[y0:y1, x0:x1] = patch
    return out


def _heal(img, hard) -> np.ndarray:
    """The selection redrawn by retouch.fill_mask (the image is RGB uint8); the seed is the image's own sha256, so
    the same picture and boxes always heal to the same pixels."""
    import hashlib
    from . import retouch
    seed = retouch.seed_from_sha(hashlib.sha256(np.ascontiguousarray(img).tobytes()).hexdigest())
    out, _ = retouch.fill_mask(img, hard, seed)
    return out


def _heal_limits(hard, used, op_no) -> int:
    """Retouch's small-defect rule for heal: a selection of at most MAX_REGION_FRAC of the image and at most
    MAX_TOTAL_FRAC for all of an item's heal selections together; returns the heal pixels counted so far."""
    from . import retouch
    area, n = hard.size, int(hard.sum())
    if n > retouch.MAX_REGION_FRAC * area:
        raise ValueError(f"op {op_no} (heal) selects {n} px, {100 * n / area:.2f}% of the image; heal is for small "
                         f"defects only (at most {100 * retouch.MAX_REGION_FRAC:g}% per op)")
    if used + n > retouch.MAX_TOTAL_FRAC * area:
        raise ValueError(f"the heal ops select {used + n} px together, {100 * (used + n) / area:.2f}% of the image; "
                         f"heal is for small defects only (at most {100 * retouch.MAX_TOTAL_FRAC:g}% in all)")
    return used + n


class HealRefused(ValueError):
    """A heal op whose ground is not one a harmonic fill can reproduce (patchgate.heal_eligibility): nothing was drawn.
    `report` is the eligibility report, `op_no` the op's number from 1."""

    def __init__(self, op_no: int, report: dict):
        from . import patchgate
        super().__init__(patchgate.refusal(op_no, report))
        self.op_no, self.report = op_no, report


def _heal_eligible(img, hard, op_no) -> dict:
    """The eligibility report of a heal of `hard` in `img` (the picture as the ops before it left it); HealRefused when
    it is not eligible. Runs before the fill, so a refused heal costs nothing and changes nothing."""
    from . import patchgate, retouch
    report = patchgate.heal_eligibility(img, hard, retouch.FEATHER_PX)
    if report["verdict"] != "eligible":
        raise HealRefused(op_no, report)
    return report


def _edited(img, op, hard, root=None):
    kind = op["op"]
    if kind == "heal":
        return _heal(img, hard), hard
    if kind == "patch":
        return _patch(img, op, root), hard
    if kind == "inpaint":
        flag = cv2.INPAINT_TELEA if op.get("method", "telea") == "telea" else cv2.INPAINT_NS
        return cv2.inpaint(img, hard.astype(np.uint8) * 255, op["radius"], flag), hard
    if kind == "recolor":
        return _recolor_target(img, op, hard)
    if kind == "fill":
        x, y = op["sample"]
        h, w = img.shape[:2]
        patch = img[max(0, y - 1):min(h, y + 2), max(0, x - 1):min(w, x + 2)].reshape(-1, 3)
        colour = np.median(patch, axis=0).round().astype(np.uint8)
        return np.broadcast_to(colour, img.shape).copy(), hard
    if kind == "bridge":
        return _bridge(img, op), hard
    dx, dy = op["from"]
    x0, y0, x1, y1 = op["box"]
    out = img.copy()
    out[y0:y1, x0:x1] = img[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
    return out, hard


def _bridge(img, op) -> np.ndarray:
    """The box repainted from its two side columns (x0 - 1 and x1), blended left to right along
    lines of slope dy/dx; samples between rows are linearly interpolated and clamped to the image."""
    h, w = img.shape[:2]
    x0, y0, x1, y1 = op["box"]
    s = float(op.get("slope", 0))
    xl, xr = x0 - 1, x1
    out = img.copy()
    f = img.astype(np.float32)
    ys = np.arange(y0, y1, dtype=np.float32)

    def column(x, yq):
        yq = np.clip(yq, 0, h - 1)
        lo = np.floor(yq).astype(int)
        hi = np.minimum(lo + 1, h - 1)
        t = (yq - lo)[:, None]
        return f[lo, x] * (1 - t) + f[hi, x] * t

    for x in range(x0, x1):
        t = (x - xl) / float(xr - xl)
        left = column(xl, ys - s * (x - xl))
        right = column(xr, ys + s * (xr - x))
        out[y0:y1, x] = np.clip(np.rint(left * (1 - t) + right * t), 0, 255).astype(np.uint8)
    return out


def apply(img: np.ndarray, ops: list, root=None, crop=None, heal_reports: list = None):
    """Apply ops in order to an RGB uint8 image; returns (edited image, mask uint8 0-255).

    Each op reads the result of the ops before it. The mask is the maximum feathered weight
    of every op (review only; it never enters the film). With a crop, the ops may be empty
    (or None) and both results are then cut to the crop box and scaled to its size.

    A heal op is drawn only on ground it can reproduce (flat, evenly lit, low texture around the selection:
    patchgate.heal_eligibility); otherwise HealRefused (a ValueError) before any pixel of that op is drawn, and the
    caller keeps the source. `heal_reports`, when a list, receives {"op": n, "measures", "thresholds"} per heal drawn."""
    _need_cv2()
    if img.dtype != np.uint8 or img.ndim != 3 or img.shape[2] != 3:
        raise ValueError("touchup works on RGB uint8 images")
    size = (img.shape[1], img.shape[0])
    if crop is not None:
        validate_crop(crop, size)
        ops = [] if ops is None else ops
    validate_ops(ops, size, allow_empty=crop is not None)
    out = np.ascontiguousarray(img.copy())
    weight = np.zeros(img.shape[:2], np.float32)
    healed = 0
    for i, op in enumerate(ops):
        hard = _hard(out, op)
        if op["op"] == "heal":
            healed = _heal_limits(hard, healed, i + 1)
            if not hard.any():
                continue
            report = _heal_eligible(out, hard, i + 1)
            if heal_reports is not None:
                heal_reports.append({"op": i + 1, "measures": report["measures"], "thresholds": report["thresholds"]})
        edited, sel = _edited(out, op, hard, root)
        a = _alpha(sel, op.get("feather", DEFAULT_FEATHER))
        if not a.any():
            continue
        x0, y0, x1, y1 = op["box"]
        a = a[y0:y1, x0:x1, None]
        cur = out[y0:y1, x0:x1].astype(np.float32)
        mixed = cur + (edited[y0:y1, x0:x1].astype(np.float32) - cur) * a
        region = np.where(a > 0, np.clip(np.rint(mixed), 0, 255), cur).astype(np.uint8)
        out[y0:y1, x0:x1] = region
        weight[y0:y1, x0:x1] = np.maximum(weight[y0:y1, x0:x1], a[..., 0])
    mask = np.rint(weight * 255).astype(np.uint8)
    if crop is not None:
        from PIL import Image
        return _crop(out, crop, Image.LANCZOS), _crop(mask, crop, Image.NEAREST)
    return out, mask
