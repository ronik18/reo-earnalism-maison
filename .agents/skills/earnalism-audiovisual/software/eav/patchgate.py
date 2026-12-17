"""The patch gate: where a local fill may be used, and what a local fix did to the picture (numpy + Pillow only, $0).

Why (15 Dec 2026): the touch-up `heal` op (retouch's harmonic fill with ring texture) was run on three plates of the first reference-v1 title and
all three were rejected at full size: a blurred rectangle across a sunlight edge, two grainy dark rectangles over a doorway,
two soft pillars where a candle and a lantern stood. A harmonic fill is fixed by its boundary alone: it reproduces a flat
or evenly graded ground and nothing else, so every edge, shadow line or glow that crosses the selection's boundary is
smeared into it, and the ring texture (single-pixel residuals drawn at random) carries the grain of whatever the ring
holds. The fault is therefore decided before the fill runs, by the ground just outside the selection.

`heal_eligibility(arr, mask)` measures that ground, on the band BAND_GAP..BAND_PX px outside the fill region (the mask grown
by the fill's own feather), of the picture lightly blurred so single-pixel grain does not count:

  plane_p95   the 95th percentile of the band's distance from its own best-fit plane (the largest of R, G, B, 8-bit levels):
              0 on a flat or evenly graded ground; an edge, a second surface or a glow raises it
  jump_p99    the 99th percentile of the band's local contrast (max - min of the 5x5-blurred picture among the band pixels
              within JUMP_WINDOW px): a structure that crosses the boundary anywhere, however short
  texture_p75 the band's mid-scale detail that plain grain does not explain: the 75th percentile of the picture against
              its own 9x9 mean, less GRAIN_SHARE of the same percentile of its single-pixel detail (independent grain
              of any strength puts 0.32 to 0.35 of its single-pixel detail at that scale, measured for sigma 1 to 10,
              so a grainy plain wall reads 0). Wood grain, planks, hatching and cloth weave stay: the fill's texture
              is single-pixel grain drawn at random and cannot draw a streak

and is "eligible" only when plane_p95 <= PLANE_MAX, jump_p99 <= JUMP_MAX, texture_p75 <= TEXTURE_MAX and the band holds
BAND_MIN_PX pixels.
`touchup.apply` refuses an ineligible heal before it draws anything (the source stays as it was; the route is a masked
edit, `job edit --refs` with "mask"), and the check line judges an imported touch-up's heal ops the same way (`replay`).

Calibration (references/calibration/heal-eligibility.json; `calibration()` reads it): the same fill's 89 recorded uses on
that title's film stills (74 kept, 15 undone with the reviewer's reason) and the 3 rejected plate heals (5 boxes), measured
per fill region. With PLANE_MAX 8 and JUMP_MAX 14 none of the 18 rejected pictures is eligible and 10 of the 74 kept ones
are: the rule keeps what has never been rejected and refuses the rest, which is the heal op's job (an object on a plain
ground). TEXTURE_MAX comes from a second set: 13 boxes the first two measures pass, healed on the title's real plates and
sheets and looked at full size by the engineer who wrote this (not an owner review): the three whose fill wiped a wood
grain or floor planks measure 0.89, 1.38 and 2.04, the ten clean ones 0.27 to 0.61, so the limit is 0.75; with it 8 of
the 74 kept ones stay eligible. It is deliberately strict; `retouch` (the older command for specks a few pixels wide) keeps its own limits and is not gated
by this.

What was tried and did not work, so it is not a gate: statistics of the filled pixels themselves (the sharpness and grain
inside the fill against the ring; the contrast lost just inside the boundary). On the same 92 pictures they flag kept and
rejected fills alike (at the best setting 22 of 74 kept against 8 of 15 undone), so `measures` reports them for the
reviewer and no verdict reads them.

`footprint(source, candidate)` is what a local fix changed, exactly: both pictures decoded, the same size and mode or it
says so; the changed pixels' count, share, bounding box and largest difference. `outside(source, candidate, allowed)` is
the same over the pixels a fix was not authorised to change (allowed False): any difference there is a fail. Both compare
every channel, alpha included; a mode or size mismatch is a fail, never a conversion.
"""
import json
from pathlib import Path

import numpy as np

SCHEMA = "eav.patch-gate/1"
VERSION = 1
BAND_GAP = 2            # px between the fill region and the band (the fill's own blend never reaches the band)
BAND_PX = 6             # the band's outer distance from the fill region
BAND_MIN_PX = 24        # fewer band pixels than this cannot be judged
JUMP_WINDOW = 6         # px: the neighbourhood a boundary jump is looked for in
PLANE_MAX = 8.0         # 8-bit levels
JUMP_MAX = 14.0         # 8-bit levels
TEXTURE_BLUR = 4        # px: the radius of the mean the band's mid-scale detail is measured against
GRAIN_SHARE = 0.34      # of the band's single-pixel detail: what independent grain alone puts at the texture scale
TEXTURE_MAX = 0.75      # 8-bit levels
CROP_PAD = BAND_PX + JUMP_WINDOW + 6
CALIBRATION = Path(__file__).resolve().parents[2] / "references" / "calibration" / "heal-eligibility.json"
ROUTE = ("use a masked edit instead (job edit --refs or --film with \"mask\": {\"boxes\": [...]}; "
         "references/reference-pipeline.md, Fixing a near-miss sheet or plate)")


def calibration() -> dict:
    """The recorded calibration of PLANE_MAX and JUMP_MAX (samples, counts, date); ValueError if it disagrees with the
    constants here, so the thresholds and their evidence cannot drift apart."""
    doc = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    t = doc.get("thresholds") or {}
    if (doc.get("schema") != "eav.heal-eligibility/1" or t.get("plane_max") != PLANE_MAX or t.get("jump_max") != JUMP_MAX
            or t.get("texture_max") != TEXTURE_MAX):
        raise ValueError(f"{CALIBRATION}: thresholds {t} are not patchgate's {PLANE_MAX}, {JUMP_MAX}, {TEXTURE_MAX}")
    return doc


def _dilate(m: np.ndarray, r: int) -> np.ndarray:
    """Binary dilation by a (2r+1) square, in r one-pixel steps (edges are not wrapped)."""
    out = m
    for _ in range(r):
        p = np.pad(out, 1)
        out = (p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:] | p[1:-1, :-2] | p[1:-1, 1:-1] | p[1:-1, 2:]
               | p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:])
    return out


def _box_blur(a: np.ndarray, r: int) -> np.ndarray:
    """Mean over a (2r+1) square of an HxWxC float array, edges replicated."""
    k = 2 * r + 1
    p = np.pad(a, ((r, r), (r, r), (0, 0)), mode="edge")
    c = np.cumsum(np.cumsum(np.pad(p, ((1, 0), (1, 0), (0, 0))), axis=0), axis=1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / float(k * k)


def _local_range(g: np.ndarray, band: np.ndarray, w: int) -> np.ndarray:
    """Per band pixel: the largest (max - min) of any channel of `g` among the band pixels within w px."""
    from numpy.lib.stride_tricks import sliding_window_view as win
    k = 2 * w + 1
    out = np.zeros(band.shape)
    for c in range(g.shape[2]):
        ch = g[:, :, c]
        hi = np.pad(np.where(band, ch, -np.inf), w, constant_values=-np.inf)
        lo = np.pad(np.where(band, ch, np.inf), w, constant_values=np.inf)
        mx = win(win(hi, k, axis=0).max(axis=-1), k, axis=1).max(axis=-1)
        mn = win(win(lo, k, axis=0).min(axis=-1), k, axis=1).min(axis=-1)
        out = np.maximum(out, mx - mn)
    return out[band]


def _rgb(arr: np.ndarray) -> np.ndarray:
    a = np.asarray(arr)
    if a.ndim == 2:
        a = a[:, :, None]
    return a[:, :, :3].astype(np.float64) if a.shape[2] >= 3 else np.repeat(a[:, :, :1], 3, axis=2).astype(np.float64)


def band_measures(arr: np.ndarray, region: np.ndarray):
    """{"plane_p95", "jump_p99", "texture_p75", "band_px"} of the ground just outside `region` (HxW bool) in `arr`, or
    None when the region selects nothing. Works on a crop around the region; the picture is never changed."""
    region = np.asarray(region, dtype=bool)
    if not region.any():
        return None
    ys, xs = np.nonzero(region)
    H, W = region.shape
    y0, y1 = max(0, ys.min() - CROP_PAD), min(H, ys.max() + CROP_PAD + 1)
    x0, x1 = max(0, xs.min() - CROP_PAD), min(W, xs.max() + CROP_PAD + 1)
    r = region[y0:y1, x0:x1]
    raw = _rgb(arr)[y0:y1, x0:x1]
    img = _box_blur(raw, 1)
    band = _dilate(r, BAND_PX) & ~_dilate(r, BAND_GAP)
    n = int(band.sum())
    if n < BAND_MIN_PX:
        return {"plane_p95": None, "jump_p99": None, "texture_p75": None, "band_px": n}
    yy, xx = np.nonzero(band)
    A = np.c_[xx, yy, np.ones(n)]
    v = img[band]
    coef, *_ = np.linalg.lstsq(A, v, rcond=None)
    plane = float(np.percentile(np.abs(v - A @ coef).max(axis=1), 95))
    jump = float(np.percentile(_local_range(_box_blur(img, 2), band, JUMP_WINDOW), 99))
    mid = float(np.percentile(np.abs(img - _box_blur(img, TEXTURE_BLUR)).max(axis=2)[band], 75))
    fine = float(np.percentile(np.abs(raw - img).max(axis=2)[band], 75))
    texture = max(0.0, mid - GRAIN_SHARE * fine)
    return {"plane_p95": round(plane, 2), "jump_p99": round(jump, 2), "texture_p75": round(texture, 2), "band_px": n}


def fill_region(mask: np.ndarray, feather_px: int) -> np.ndarray:
    """The pixels a fill of `mask` may change: the mask grown by the fill's feather."""
    return _dilate(np.asarray(mask, dtype=bool), int(feather_px))


def heal_eligibility(arr: np.ndarray, mask: np.ndarray, feather_px: int = 3) -> dict:
    """{"verdict": "eligible" | "ineligible", "measures", "reasons": [...], "thresholds"} for a heal of `mask` (HxW bool)
    in `arr`: see the module doc. `feather_px` is the fill's own feather (retouch.FEATHER_PX). No pixel is changed."""
    m = band_measures(arr, fill_region(mask, feather_px))
    limits = {"plane_max": PLANE_MAX, "jump_max": JUMP_MAX, "texture_max": TEXTURE_MAX, "band_min_px": BAND_MIN_PX,
              "version": VERSION}
    if m is None:
        return {"verdict": "ineligible", "measures": None, "reasons": ["the selection is empty"], "thresholds": limits}
    reasons = []
    if m["plane_p95"] is None:
        reasons.append(f"only {m['band_px']} px of ground surround the selection: too few to judge "
                       f"(at least {BAND_MIN_PX})")
    else:
        if m["plane_p95"] > PLANE_MAX:
            reasons.append(f"the ground around it is not flat or evenly graded (plane distance {m['plane_p95']:g} > "
                           f"{PLANE_MAX:g}): an edge, a second surface, a shadow or a glow")
        if m["jump_p99"] > JUMP_MAX:
            reasons.append(f"a structure crosses its boundary (local contrast {m['jump_p99']:g} > {JUMP_MAX:g})")
        if m["texture_p75"] > TEXTURE_MAX:
            reasons.append(f"the ground is textured (mid-scale detail {m['texture_p75']:g} > {TEXTURE_MAX:g}): wood "
                           f"grain, planks, hatching or weave the fill cannot draw")
    return {"verdict": "ineligible" if reasons else "eligible", "measures": m, "reasons": reasons, "thresholds": limits}


def refusal(op_no: int, report: dict) -> str:
    """The message of a refused heal op: what was measured and the route to take instead."""
    return (f"op {op_no} (heal) is refused before any pixel is drawn: " + "; ".join(report["reasons"])
            + ". The harmonic fill only suits an object on flat, evenly lit, low-texture ground; " + ROUTE)


# --- what a local fix changed -------------------------------------------------------------------------------------------

def _decoded(image):
    """(array HxWxC, mode) of a PIL image or an array, decoded as stored: no mode conversion."""
    if isinstance(image, np.ndarray):
        a = image if image.ndim == 3 else image[:, :, None]
        return a, f"array{a.shape[2]}"
    a = np.asarray(image)
    return (a if a.ndim == 3 else a[:, :, None]), image.mode


def _bbox(mask: np.ndarray):
    ys, xs = np.nonzero(mask)
    return None if not ys.size else [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def footprint(source, candidate) -> dict:
    """{"comparable": bool, "detail", "pixels", "share", "bbox", "max_diff", "changed": HxW bool | None}: the pixels of
    `candidate` that differ from `source` in any channel (alpha included). Not comparable (a different size, mode or
    bit depth) is reported, never converted away."""
    s, sm = _decoded(source)
    c, cm = _decoded(candidate)
    if s.shape[:2] != c.shape[:2]:
        return {"comparable": False, "changed": None, "pixels": None, "share": None, "bbox": None, "max_diff": None,
                "detail": f"the candidate is {c.shape[1]}x{c.shape[0]}, its source {s.shape[1]}x{s.shape[0]}"}
    if sm != cm or s.shape[2] != c.shape[2] or s.dtype != c.dtype:
        return {"comparable": False, "changed": None, "pixels": None, "share": None, "bbox": None, "max_diff": None,
                "detail": f"the candidate is {cm} ({c.dtype}, {c.shape[2]} channel(s)), its source {sm} ({s.dtype}, "
                          f"{s.shape[2]} channel(s)): a fix keeps the source's mode"}
    diff = np.abs(c.astype(np.int64) - s.astype(np.int64)).max(axis=2)
    changed = diff > 0
    n = int(changed.sum())
    return {"comparable": True, "detail": None, "changed": changed, "pixels": n, "share": round(n / changed.size, 6),
            "bbox": _bbox(changed), "max_diff": int(diff.max()) if diff.size else 0}


def outside(source, candidate, allowed: np.ndarray) -> dict:
    """{"verdict": "pass" | "fail", "pixels", "share", "max_diff", "bbox", "by_side", "detail"}: the candidate against its
    source where a fix was NOT allowed to change it (`allowed` HxW bool, True = may change). Exact: one differing pixel
    in any channel fails. `by_side` counts the unauthorised pixels left, right, above and below the allowed region's
    bounding box (and inside it), so a leak can be located without opening the picture."""
    fp = footprint(source, candidate)
    if not fp["comparable"]:
        return {"verdict": "fail", "pixels": None, "share": None, "max_diff": None, "bbox": None, "by_side": None,
                "detail": fp["detail"]}
    allowed = np.asarray(allowed, dtype=bool)
    if allowed.shape != fp["changed"].shape:
        return {"verdict": "fail", "pixels": None, "share": None, "max_diff": None, "bbox": None, "by_side": None,
                "detail": f"the mask is {allowed.shape[1]}x{allowed.shape[0]}, the picture "
                          f"{fp['changed'].shape[1]}x{fp['changed'].shape[0]}"}
    leak = fp["changed"] & ~allowed
    n = int(leak.sum())
    if not n:
        return {"verdict": "pass", "pixels": 0, "share": 0.0, "max_diff": 0, "bbox": None, "by_side": None, "detail": None}
    s, _ = _decoded(source)
    c, _ = _decoded(candidate)
    worst = int(np.abs(c.astype(np.int64) - s.astype(np.int64)).max(axis=2)[leak].max())
    box = _bbox(allowed) or [0, 0, 0, 0]
    ys, xs = np.nonzero(leak)
    sides = {"left": int((xs < box[0]).sum()), "right": int((xs >= box[2]).sum()),
             "above": int(((ys < box[1]) & (xs >= box[0]) & (xs < box[2])).sum()),
             "below": int(((ys >= box[3]) & (xs >= box[0]) & (xs < box[2])).sum())}
    sides["within_bbox"] = n - sum(sides.values())
    return {"verdict": "fail", "pixels": n, "share": round(n / leak.size, 6), "max_diff": worst, "bbox": _bbox(leak),
            "by_side": sides, "detail": None}


def measures(source, candidate, region: np.ndarray) -> dict:
    """Advisory numbers about one fixed region of `candidate` for the reviewer (no verdict reads them; see the module
    doc): {"px", "min_side", "sharpness_ratio", "boundary_lost"}. sharpness_ratio is the median Laplacian magnitude
    inside the region over the same in the 12 px ring around it (below 1: softer than its surroundings; above 1:
    grainier); boundary_lost is the contrast that crosses the boundary in the source's band and is gone 4-9 px inside
    the candidate's region (an edge that stops at the patch)."""
    region = np.asarray(region, dtype=bool)
    if not region.any():
        return {"px": 0, "min_side": 0, "sharpness_ratio": None, "boundary_lost": None}
    ys, xs = np.nonzero(region)
    H, W = region.shape
    pad = CROP_PAD + 12
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad + 1)
    x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + pad + 1)
    r = region[y0:y1, x0:x1]
    s = _box_blur(_rgb(_decoded(source)[0])[y0:y1, x0:x1], 1)
    cand = _rgb(_decoded(candidate)[0])[y0:y1, x0:x1]
    o = _box_blur(cand, 1)
    g = cand.mean(axis=2)
    p = np.pad(g, 1, mode="edge")
    lap = np.abs(4 * g - p[:-2, 1:-1] - p[2:, 1:-1] - p[1:-1, :-2] - p[1:-1, 2:])
    inner = ~_dilate(~r, 4)
    core = inner if inner.sum() >= 16 else r
    ring = _dilate(r, 12) & ~_dilate(r, BAND_GAP)
    sharp = None if not ring.any() else round((float(np.median(lap[core])) + 0.5) / (float(np.median(lap[ring])) + 0.5), 3)
    band = _dilate(r, BAND_PX) & ~_dilate(r, BAND_GAP)
    deep = inner & _dilate(~r, 9)   # the ring 4-9 px inside the region's edge
    lost = None
    if band.sum() >= BAND_MIN_PX and deep.sum() >= BAND_MIN_PX:
        out_j = float(np.percentile(_local_range(_box_blur(s, 2), band, JUMP_WINDOW), 99))
        in_j = float(np.percentile(_local_range(_box_blur(o, 2), deep, JUMP_WINDOW), 99))
        lost = round(out_j - in_j, 2)
    return {"px": int(region.sum()), "min_side": int(min(ys.max() - ys.min() + 1, xs.max() - xs.min() + 1)),
            "sharpness_ratio": sharp, "boundary_lost": lost}


def inspect_patch(source, candidate, region) -> dict:
    """Paired boundary/detail signals, NOT an acceptance classifier (CPU, no image mutation).

    Compare the same pixels before/after, rather than comparing dissimilar ground
    inside/outside a patch. Legitimate object removal also removes edges: all changed
    patches require visual review even when no signal fires. Thresholds are synthetic
    negative-control thresholds, not a validated production-quality calibration.
    """
    fp = footprint(source, candidate)
    if not fp["comparable"]:
        return {"verdict": "unreviewed", "detail": fp["detail"], "flags": [], "measures": None}
    r = np.asarray(region, dtype=bool)
    if r.shape != fp["changed"].shape or not r.any():
        return {"verdict": "unreviewed", "detail": "no valid nonempty patch region", "flags": [], "measures": None}
    if not (fp["changed"] & r).any():
        return {"verdict": "pass", "detail": "no pixel inside this region changed; not a visual quality verdict",
                "flags": [], "measures": {"changed_px": 0}}
    # Crop before filtering to bound work on large production pictures. Pad retains all filter neighbours.
    ys, xs = np.nonzero(r)
    y0, y1 = max(0, ys.min() - 4), min(r.shape[0], ys.max() + 5)
    x0, x1 = max(0, xs.min() - 4), min(r.shape[1], xs.max() + 5)
    r = r[y0:y1, x0:x1]
    s = _rgb(_decoded(source)[0])[y0:y1, x0:x1]
    c = _rgb(_decoded(candidate)[0])[y0:y1, x0:x1]
    seams = []
    for axis in (0, 1):
        a, b = (r[:-1], r[1:]) if axis == 0 else (r[:, :-1], r[:, 1:])
        cross = a != b
        if cross.any():
            sg = np.abs(np.diff(s, axis=axis)).max(axis=2)
            cg = np.abs(np.diff(c, axis=axis)).max(axis=2)
            seams.extend(np.maximum(0, cg[cross] - sg[cross]).tolist())
    core = r & ~_dilate(~r, 3)
    n = int(core.sum())
    before = after = ratio = None
    if n >= 16:
        before = float(np.sqrt(np.mean((s - _box_blur(s, 2))[core] ** 2)))
        after = float(np.sqrt(np.mean((c - _box_blur(c, 2))[core] ** 2)))
        ratio = (after + 0.25) / (before + 0.25)
    excess = float(np.percentile(seams, 95)) if len(seams) >= 16 else None
    flags = []
    if excess is not None and excess > 12: flags.append("new_boundary_seam")
    if ratio is not None and before >= 1 and ratio < 0.35: flags.append("detail_loss_or_blur")
    if ratio is not None and after >= 2 and ratio > 2.5: flags.append("texture_excess")
    m = {"changed_px": int((fp["changed"][y0:y1, x0:x1] & r).sum()), "boundary_pairs": len(seams),
         "seam_excess_p95": excess, "core_px": n, "source_detail_rms": before,
         "candidate_detail_rms": after, "detail_ratio": ratio}
    return {"verdict": "review", "detail": "inspect the full-size patch, texture and boundary; "
            + (", ".join(flags) if flags else "no heuristic signal; visual acceptance still required"),
            "flags": flags, "measures": m, "version": 1,
            "limits": {"seam_excess_p95": 12, "detail_ratio_low": 0.35, "detail_ratio_high": 2.5}}
