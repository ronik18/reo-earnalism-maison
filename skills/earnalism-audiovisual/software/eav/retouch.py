"""Deterministic local retouch of small defects in a still (numpy + Pillow only, $0).

The masked pixels are filled by harmonic (Laplace) inpainting from the boundary (red-black SOR
until converged or a fixed iteration cap), then given matched texture: high-pass residuals
sampled from a ring of untouched pixels around the mask, with a generator seeded from the
source still's sha256. The mask edge is feathered over FEATHER_PX pixels; every pixel beyond
the mask plus the feather band is copied byte for byte.
"""
import re

import numpy as np
from PIL import Image

METHOD = "harmonic-sor+ring-texture+feather"
METHOD_VERSION = 4
FEATHER_PX = 3          # alpha 0.75, 0.5, 0.25 on the three pixel rings outside the mask
RING_PX = 6             # width of the texture ring
BLUR_R = 2              # high-pass = image - (2*BLUR_R+1)^2 box blur
TOLERANCE = 0.01        # converged when no pixel moves more than this (0-255 units)
MAX_ITER = 6000
MAX_REGION_FRAC = 0.03
MAX_TOTAL_FRAC = 0.06
SHAPES = ("ellipse", "rect", "ink", "text")
# `ink` regions mask only the dark glyph strokes inside the box (stray lettering on a map), so the
# paper, route lines and rivers under the box stay untouched: ink = darker than the local paper
# (grey closing of radius INK_CLOSE_R) by INK_THRESHOLD or six robust deviations of the window's
# own grain, whichever is more, not a saturated red/blue line, in a
# connected stroke group no larger than INK_MAX_H x INK_MAX_W that does not run off the analysis
# window (a long coastline or border does), grown INK_GROW pixels to cover the anti-aliased halo.
INK_THRESHOLD = 14
INK_CLOSE_R = 7
INK_GROW = 2
INK_MAX_H = 60
INK_MAX_W = 200
INK_CONTEXT = 32
# `text` is ink with a fallback: when strokes are still left in the box afterwards (lettering that
# is red, or joined to a line so it could not be told from it), more than TEXT_RESIDUAL of the box
# is dark, and the whole box is masked like `rect`.
TEXT_RESIDUAL = 0.2
_REGION = re.compile(r"^\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?::\s*([a-z]+)\s*)?$")


def parse_region(text: str) -> dict:
    """'x,y,w,h[:ellipse|rect|ink|text]' in the still's own pixels."""
    m = _REGION.match(text or "")
    if not m:
        raise ValueError(f"region {text!r}: write x,y,w,h[:ellipse|rect|ink|text] in whole pixels")
    x, y, w, h = (int(v) for v in m.groups()[:4])
    shape = m.group(5) or "ellipse"
    if shape not in SHAPES:
        raise ValueError(f"region {text!r}: shape must be ellipse, rect, ink or text")
    if w <= 0 or h <= 0:
        raise ValueError(f"region {text!r}: width and height must be positive")
    return {"x": x, "y": y, "w": w, "h": h, "shape": shape}


def _grey_close(g: np.ndarray, r: int) -> np.ndarray:
    """Grey closing (max filter then min filter, window 2r+1, edges replicated)."""
    from numpy.lib.stride_tricks import sliding_window_view as win
    k = 2 * r + 1
    a = np.pad(g, r, mode="edge")
    a = win(a, k, axis=0).max(axis=-1)
    a = win(a, k, axis=1).max(axis=-1)
    a = np.pad(a, r, mode="edge")
    a = win(a, k, axis=0).min(axis=-1)
    a = win(a, k, axis=1).min(axis=-1)
    return a


def ink_mask(arr: np.ndarray, region: dict, residual: bool = False):
    """HxW bool: the glyph-sized dark strokes inside the region's box (see INK_*). With
    residual=True returns (mask, fraction of the box that is dark but was not masked)."""
    H, W = arr.shape[:2]
    x, y, w, h = region["x"], region["y"], region["w"], region["h"]
    cx0, cy0 = max(0, x - INK_CONTEXT), max(0, y - INK_CONTEXT)
    cx1, cy1 = min(W, x + w + INK_CONTEXT), min(H, y + h + INK_CONTEXT)
    c = arr[cy0:cy1, cx0:cx1].astype(np.float64)
    if c.shape[2] >= 3:
        g = c[:, :, 0] * 0.299 + c[:, :, 1] * 0.587 + c[:, :, 2] * 0.114
        r_, g_, b_ = c[:, :, 0], c[:, :, 1], c[:, :, 2]
        top = c[:, :, :3].max(axis=2)
        line = (top >= 100) & (((r_ > 1.8 * g_) & (r_ > 1.8 * b_)) | ((b_ > r_ + 35) & (b_ >= g_ - 10)))
    else:
        g, line = c[:, :, 0], np.zeros(c.shape[:2], dtype=bool)
    g = _box_blur(g[:, :, None], 1)[:, :, 0]          # grain of the paper is not ink
    depth = _grey_close(g, INK_CLOSE_R) - g
    med = float(np.median(depth))
    mad = float(np.median(np.abs(depth - med)))
    # the stroke must stand out of this window's own paper grain (a rough paper needs more depth)
    deep = depth > max(INK_THRESHOLD, med + 6.0 * 1.4826 * mad)
    dark = deep & ~line
    # bold lettering that touches a map line is joined to it: its thick strokes (they survive a
    # 3x3 opening, a 1-2 px line does not) are grouped on their own and grown over the thin part
    thick = _opened(dark)
    keep = np.zeros(dark.shape, dtype=bool)
    for layer, grow in ((dark, INK_GROW), (thick, INK_GROW + 1)):
        keep |= _dilate(_small_groups(layer, cy0, cx0, cy1, cx1, H, W), grow)
    full = np.zeros((H, W), dtype=bool)
    full[cy0:cy1, cx0:cx1] = keep
    box = np.zeros((H, W), dtype=bool)
    box[max(0, y):y + h, max(0, x):x + w] = True
    if residual:
        every = np.zeros((H, W), dtype=bool)
        every[cy0:cy1, cx0:cx1] = deep
        left = every & box & ~(full & box)
        return full & box, float(left.sum()) / max(1, int(box.sum()))
    return full & box


def _opened(m: np.ndarray) -> np.ndarray:
    """Binary opening by a 3x3 square (erode then dilate)."""
    return _dilate(~_dilate(~m, 1), 1)


def _small_groups(dark: np.ndarray, cy0, cx0, cy1, cx1, H, W) -> np.ndarray:
    """The 8-connected groups of `dark` that are glyph-sized and stay inside the analysis window."""
    keep = np.zeros(dark.shape, dtype=bool)
    seen = np.zeros(dark.shape, dtype=bool)
    ch, cw = dark.shape
    for y0, x0 in zip(*np.nonzero(dark)):
        if seen[y0, x0]:
            continue
        stack, pts, seen[y0, x0] = [(y0, x0)], [], True
        while stack:
            py, px = stack.pop()
            pts.append((py, px))
            for ny in (py - 1, py, py + 1):
                for nx in (px - 1, px, px + 1):
                    if 0 <= ny < ch and 0 <= nx < cw and dark[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        ys = [p[0] for p in pts]
        xs = [p[1] for p in pts]
        bh, bw = max(ys) - min(ys) + 1, max(xs) - min(xs) + 1
        # a group that touches the analysis window's edge continues outside it (a line), unless
        # that edge is the image's own edge
        runs_off = ((min(ys) == 0 and cy0 > 0) or (max(ys) == ch - 1 and cy1 < H)
                    or (min(xs) == 0 and cx0 > 0) or (max(xs) == cw - 1 and cx1 < W))
        if bh <= INK_MAX_H and bw <= INK_MAX_W and not runs_off:
            for py, px in pts:
                keep[py, px] = True
    return keep


def region_mask(region: dict, size, arr: np.ndarray = None) -> np.ndarray:
    W, H = size
    m = np.zeros((H, W), dtype=bool)
    x, y, w, h = region["x"], region["y"], region["w"], region["h"]
    if region["shape"] in ("ink", "text"):
        if arr is None:
            raise ValueError(f"a {region['shape']} region needs the image to find its strokes")
        if region["shape"] == "ink":
            return ink_mask(arr, region)
        mask, left = ink_mask(arr, region, residual=True)
        if left <= TEXT_RESIDUAL:
            return mask
        m[max(0, y):y + h, max(0, x):x + w] = True
        return m
    if region["shape"] == "rect":
        m[y:y + h, x:x + w] = True
        return m
    yy, xx = np.mgrid[y:y + h, x:x + w]
    cx, cy = x + w / 2.0, y + h / 2.0
    inside = ((xx + 0.5 - cx) / (w / 2.0)) ** 2 + ((yy + 0.5 - cy) / (h / 2.0)) ** 2 <= 1.0
    m[y:y + h, x:x + w] = inside
    return m


def check_regions(regions: list, size, arr: np.ndarray = None) -> list:
    """Refuse a region outside the image, one over 3 % of its area, or a sum over 6 % (an ink
    region counts its stroke pixels, its box only has to stay under 12 %).
    Returns the per-region masked pixel counts."""
    W, H = size
    if not regions:
        raise ValueError("give at least one --region")
    area, counts = W * H, []
    for r in regions:
        if r["x"] < 0 or r["y"] < 0 or r["x"] + r["w"] > W or r["y"] + r["h"] > H:
            raise ValueError(f"region {r['x']},{r['y']},{r['w']},{r['h']} lies outside the "
                             f"{W}x{H} image")
        if r["shape"] in ("ink", "text") and r["w"] * r["h"] > 4 * MAX_REGION_FRAC * area:
            raise ValueError(f"region {r['x']},{r['y']},{r['w']},{r['h']}:ink has a box over "
                             f"{100 * 4 * MAX_REGION_FRAC:g}% of the image; draw it around the lettering")
        n = int(region_mask(r, size, arr).sum())
        if n == 0 and r["shape"] not in ("ink", "text"):   # an ink box may hold no stroke; the call as a whole must
            raise ValueError(f"region {r['x']},{r['y']},{r['w']},{r['h']} masks no pixel")
        if n > MAX_REGION_FRAC * area:
            raise ValueError(f"region {r['x']},{r['y']},{r['w']},{r['h']}:{r['shape']} covers "
                             f"{100 * n / area:.2f}% of the image; retouch is for small defects "
                             f"only (at most {100 * MAX_REGION_FRAC:g}% per region)")
        counts.append(n)
    if sum(counts) == 0:
        raise ValueError("the regions mask no pixel (no stroke found in any ink box)")
    if sum(counts) > MAX_TOTAL_FRAC * area:
        raise ValueError(f"the regions cover {100 * sum(counts) / area:.2f}% of the image together; "
                         f"retouch is for small defects only (at most {100 * MAX_TOTAL_FRAC:g}% in all)")
    return counts


def _dilate(m: np.ndarray, steps: int) -> np.ndarray:
    """Binary dilation by a 3x3 square, `steps` times."""
    out = m.copy()
    for _ in range(steps):
        p = np.pad(out, 1)
        out = (p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:] | p[1:-1, :-2] | p[1:-1, 1:-1]
               | p[1:-1, 2:] | p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:])
    return out


def _box_blur(a: np.ndarray, r: int) -> np.ndarray:
    """Mean over a (2r+1)^2 window, edges replicated; a is HxWxC."""
    p = np.pad(a, ((r, r), (r, r), (0, 0)), mode="edge")
    c = np.cumsum(np.cumsum(p, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0), (0, 0)))
    k = 2 * r + 1
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return s / (k * k)


def _windows(m: np.ndarray):
    """Bounding windows (y0, y1, x0, x1; one pixel of fixed boundary kept around each) of the
    separate patches of m: windows that touch are merged, so no two windows share a masked
    pixel and each can be solved on its own."""
    ys, xs = np.nonzero(m)
    if ys.size == 0:
        return []
    h, w = m.shape
    rows = np.unique(ys)
    boxes = []
    # split the mask into 8-connected patches by a flood fill over a coarse run structure
    seen = np.zeros(m.shape, dtype=bool)
    for y, x in zip(ys, xs):
        if seen[y, x]:
            continue
        stack, y0, y1, x0, x1 = [(y, x)], y, y, x, x
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            y0, y1, x0, x1 = min(y0, cy), max(y1, cy), min(x0, cx), max(x1, cx)
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        boxes.append([max(0, y0 - 1), min(h, y1 + 2), max(0, x0 - 1), min(w, x1 + 2)])
    merged = True
    while merged:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]:
                    boxes[i] = [min(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), max(a[3], b[3])]
                    del boxes[j]
                    merged = True
                    break
            if merged:
                break
    return boxes


def _harmonic(u: np.ndarray, m: np.ndarray):
    """Solve Laplace's equation for u on mask m (never on the array border), boundary fixed.
    Each separate patch is solved on its own window (the equations are independent); returns
    (largest iteration count, all converged)."""
    iters, ok = 0, True
    for y0, y1, x0, x1 in _windows(m):
        it, conv = _harmonic_window(u[y0:y1, x0:x1], m[y0:y1, x0:x1])
        iters, ok = max(iters, it), ok and conv
    return iters, ok


def _harmonic_window(u: np.ndarray, m: np.ndarray):
    """Red-black SOR on one window (u is a view, so the solution lands in the caller's array)."""
    h, w = m.shape
    ys, xs = np.nonzero(m)
    n = max(ys.max() - ys.min() + 1, xs.max() - xs.min() + 1)
    omega = 2.0 / (1.0 + np.sin(np.pi / (n + 2)))
    yy, xx = np.mgrid[0:h, 0:w]
    inner = m[1:-1, 1:-1]
    colours = [inner & ((yy + xx)[1:-1, 1:-1] % 2 == p) for p in (0, 1)]
    for it in range(1, MAX_ITER + 1):
        biggest = 0.0
        for sel in colours:
            if not sel.any():
                continue
            nb = (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) * 0.25
            core = u[1:-1, 1:-1]
            d = nb[sel] - core[sel]
            core[sel] += omega * d
            biggest = max(biggest, float(np.abs(d).max()))
        if biggest < TOLERANCE:
            return it, True
    return MAX_ITER, False


def seed_from_sha(sha256: str) -> int:
    return int(sha256[:16], 16)


def retouch(img: Image.Image, regions: list, seed: int):
    """(retouched image, method record). The image keeps its mode (L, LA, RGB or RGBA; any
    other mode is converted to RGB first)."""
    if img.mode not in ("L", "LA", "RGB", "RGBA"):
        img = img.convert("RGB")
    W, H = img.size
    src = np.asarray(img)
    if src.ndim == 2:
        src = src[:, :, None]
    check_regions(regions, (W, H), src)
    mask = np.zeros((H, W), dtype=bool)
    for r in regions:
        mask |= region_mask(r, (W, H), src)
    out, method = fill_mask(src, mask, seed)
    if out.shape[2] == 1:
        out = out[:, :, 0]
    order = list(method)   # the record keeps its keys in the order it always had ("mode" after "noise")
    order.insert(order.index("noise") + 1, "mode")
    method = {k: img.mode if k == "mode" else method[k] for k in order}
    return Image.fromarray(out, mode=img.mode), method


def fill_mask(arr: np.ndarray, mask: np.ndarray, seed: int):
    """(filled HxWxC uint8 copy of arr, method record): the masked pixels redrawn by the harmonic fill with ring
    texture, the mask's FEATHER_PX band blended, every other pixel copied byte for byte. Shared by `retouch` and the
    touch-up `heal` op (a plate's object removal), so both fill a hole the same deterministic way; it checks no size
    limit of its own (each caller holds its small-defect rule)."""
    src = arr if arr.ndim == 3 else arr[:, :, None]
    H, W = mask.shape
    if not mask.any():
        raise ValueError("the mask selects no pixel to fill")
    # work on a crop around the mask: feather + blur + ring + a border for the solver
    margin = FEATHER_PX + RING_PX + BLUR_R + 2
    ys, xs = np.nonzero(mask)
    y0, y1 = max(0, ys.min() - margin), min(H, ys.max() + margin + 1)
    x0, x1 = max(0, xs.min() - margin), min(W, xs.max() + margin + 1)
    orig = src[y0:y1, x0:x1].astype(np.float64)
    m = mask[y0:y1, x0:x1]
    # the fill covers the mask and its feather band; alpha falls 1 -> 0 across the band
    bands = [m]
    for _ in range(FEATHER_PX):
        bands.append(_dilate(bands[-1], 1))
    fill_m = bands[-1].copy()
    alpha = np.zeros(m.shape)
    alpha[m] = 1.0
    for d in range(1, FEATHER_PX + 1):
        alpha[bands[d] & ~bands[d - 1]] = 1.0 - d / (FEATHER_PX + 1)
    # a fill pixel on the crop border (mask touching the image edge) cannot be solved there:
    # pad by replicating the edge so the solver always has a fixed boundary
    u = np.pad(orig, ((1, 1), (1, 1), (0, 0)), mode="edge")
    fm = np.pad(fill_m, 1)
    clean = _dilate(fill_m, BLUR_R)  # pixels whose blur window would see the defect
    ring = _dilate(fill_m, BLUR_R + RING_PX) & ~clean
    if not ring.any():
        raise ValueError("no untouched pixels around the regions to take texture from")
    ring_mean = orig[ring].mean(axis=0)
    u[fm] = ring_mean
    iters, converged = _harmonic(u, fm)
    smooth = u[1:-1, 1:-1]
    residual = (orig - _box_blur(orig, BLUR_R))[ring]
    # Grain only: drop outliers (highlights, edges, specks of the defect's neighbours), which
    # would otherwise be copied into the fill as visible speckles.
    mag = np.sqrt((residual ** 2).sum(axis=1))
    limit = min(np.percentile(mag, 80), 3.0 * float(np.median(mag)) + 1e-6)
    kept = residual[mag <= limit]
    if kept.shape[0]:
        residual = kept
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, residual.shape[0], size=int(fill_m.sum()))
    filled = smooth.copy()
    filled[fill_m] += residual[picks]
    a = alpha[:, :, None]
    out_crop = np.where(fill_m[:, :, None], a * filled + (1.0 - a) * orig, orig)
    out = src.copy()
    patch = np.clip(np.rint(out_crop), 0, 255).astype(np.uint8)
    keep = ~fill_m  # untouched pixels are copied, never round-tripped
    patch[keep] = src[y0:y1, x0:x1][keep]
    out[y0:y1, x0:x1] = patch
    method = {"name": METHOD, "version": METHOD_VERSION, "iterations": iters,
              "converged": converged, "max_iterations": MAX_ITER, "tolerance": TOLERANCE,
              "feather_px": FEATHER_PX, "ring_px": RING_PX, "highpass_box_radius": BLUR_R,
              "noise_seed": seed, "noise": "ring high-pass residuals, sampled with numpy "
              "default_rng(noise_seed)",
              "masked_pixels": int(m.sum()), "changed_pixels_max": int(fill_m.sum())}
    return out, method


def changed_mask(regions: list, size, arr: np.ndarray = None):
    """The only pixels a retouch may change: the mask plus its feather band (an ink region needs
    the source image `arr`)."""
    W, H = size
    mask = np.zeros((H, W), dtype=bool)
    for r in regions:
        mask |= region_mask(r, size, arr)
    return _dilate(mask, FEATHER_PX)
