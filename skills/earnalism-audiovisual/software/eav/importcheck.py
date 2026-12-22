"""The import check of an edit job's candidates (lessons 1 and 9 of the Bengali pilot's 14 Dec 2026 batch).

Run on every edit job at import (and by `pick` when the report is missing), local, CPU and deterministic:

  ref_paste    the candidate is closer to one of its reference images than to its own source layout: the Pearson
               correlation of the 64x64 grey thumbnails, candidate against each ref, is at least REF_MIN and above the
               correlation against the source (image 1). Qwen-Image-Edit-2511, given a close-up face anchor as image 2
               for an identity fix, pasted the anchor whole (16 of 22 candidates of legs 05-08). On the 177 candidates
               of the 14 Dec batch with an independent canon review this flags 38 of the 42 reference leaks and no other
               candidate. A candidate with no refs passes. `pick` refuses a flagged candidate without a recorded
               `--override-ref-paste KEY="reason"` (a person looked).
  black_bands  a flat band along an edge: at least BAND_MIN_PX lines from the edge with a spread of at most BAND_SPREAD
               and a mean of at most BAND_DARK that stay within 6 of the first line, ending with a step of at least
               BAND_STEP into the picture before a quarter of the side (a dark painted wall has no step). This catches
               the dark 7-9 px bottom strip and the letterbox bars of the batch (f01s026-4, f01s027-5); qc's black_bars
               and film.still_band need 2% of the height (15 px here). The fix recipe is "centre_crop_rescale"
               (references/fix-recipes.json; film.trim_still_bands does it on CPU).
  mask_outside a masked edit (an item with "mask", reference fixes of 15 Dec 2026) changed only its grown, feathered
               boxes: every pixel the notebook's mask_alpha gives weight 0 equals the source's, exactly, in every
               channel. Both files are compared as decoded, never converted: a candidate of another size, mode
               (RGB against RGBA, say), bit depth or of a lossy format (anything but PNG) fails, because a conversion
               is a change outside the mask too (patchgate.outside; MASK_TOLERANCE is 0 and is not a setting). The row
               carries the leak's pixel count, share, bounding box and its distribution around the mask (by_side),
               and the mask's identity (its boxes, grow, feather, the sha256 of the rebuilt mask and of the helper
               block that built it). A masked item ALWAYS has this row: "unreviewed" when the check could not run
               (no source in inputs.zip, a mask that cannot be rebuilt), and only "pass" lets the candidate through
               `pick` (cli) or a reference freeze (refsheets); there is no override. A fail or an unreviewed row is
               also one `mask_leak` row of the defect ledger (`leak_row`; once per candidate sha256), written at
               import, or by `pick` / the freeze when an older report had none.

  guide_follow an item made from a registered geometry guide (its inputs.zip item carries "source_guide"; the guide's
               clay rendering is its source, refsheets.guide_source) kept the guide's shape: the overlap (intersection
               over union) of the candidate's figure with the guide's matte is at least GUIDE_MIN. The figure is what
               a flood from the picture's border does not reach (`foreground`), so the rule needs a plain ground; a
               candidate without one, of another size than its matte, or whose matte cannot be read is "unreviewed".
               The row never clears a ref_paste fail: a pasted reference has the reference's outline, not the
               guide's, so it fails here as well.
  guide_repaint the same item is not the grey rendering under added colour: inside the matte (a child's garment
               left out, since a white garment has no chroma) the median chroma (CIELAB) is at least the guide's own
               floor ("repaint_min_chroma" of its source_guide, REPAINT_MIN by default), and the lightness does not
               follow the clay's: the size of the correlation, candidate against clay, is below SHADING_MAX over the
               whole figure and as the median over small windows (a clay tinted in two regions keeps the render's
               shading inside each). "unreviewed" when either picture has no lightness spread to compare or the area
               is too small. The row says "not a plain tint of the rendering"; it is not proof that the surface was
               repainted, and a smooth figure lit as the clay was fails it. A reviewer answers that question.
  child_clothed an item whose guide shows a child (source_guide "child"): inside the guide's garment matte, the share
               of pixels that are the garment's colour and lightness (CLOTHED_AB, CLOTHED_L), sampled on the child's
               frozen sheet (a box the guide's registry row names), is at least CLOTHED_MIN and the share that is
               the sheet's skin colour is at most BARE_MAX. The tool has no clothing detector: this rule is a guard,
               not proof. It tells a white garment from grey clay, from black and from skin of the sampled tone; it
               CANNOT tell a near-white garment from pale skin of nearly the same colour, which is why a freeze also
               needs an independent reviewer's recorded answer on the very candidate
               (refsheets.answer_child_clothed). "unreviewed" when a matte, the sheet or a box cannot be read or the
               two sampled colours cannot be told apart.
  The three guide rows take no override: only "pass" lets a candidate through a reference freeze
  (refsheets._import_rows_hold, which also refuses on a ref_paste row that is not "pass").

`check_files(root, job_id, inputs_zip, files, resolve)` writes review/import-check-<job>.json (eav.import-check/1,
check_version CHECK_VERSION: per candidate key, file, sha256 and its verdicts) and appends one gate row per flagged candidate and kind to learning/defects.jsonl (features from the plan's
shot, when it has one). Nothing here contacts a network or changes an image.
"""
import hashlib
import io
import json
import time
import zipfile
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

from . import defects, patchgate

SCHEMA = "eav.import-check/1"
CHECK_VERSION = 4          # 4: the guide rows (guide_follow, guide_repaint, child_clothed); 3: exact outside check
#                            plus paired inside-patch review signals
LOSSLESS = ("PNG",)        # the formats a masked edit may be delivered in
LEAK_KIND = "mask_leak"    # references/defect-kinds.json
LEAK_RECOVERY = ("rerun the item (job edit with the same mask; a new seed), or widen the mask in the paper edit if the "
                 "fix needs more room; the source stays the reference until a candidate passes")
THUMB = 64
REF_MIN = 0.4
BAND_MIN_PX = 4
BAND_SPREAD = 8.0
BAND_DARK = 64.0
BAND_STEP = 15.0
SIDES = ("top", "bottom", "left", "right")
MASK_TOLERANCE = 0
# The guide rows (22 Dec 2026). Readings these start values rest on, all on the CPU: a guide's clay rendering against
# its own matte overlaps at 0.99; six text-only pictures of the same subjects, drawn without a guide, at 0.34 to
# 0.55; a clay rendering reads a chroma of 0.0 and twelve painted pictures 22 to 42 inside the mattes; a clay tinted
# warm reads a lightness correlation of 0.9999 with itself and three painted pictures 0.05 to 0.30. All are start
# values until the first guided candidates exist.
GUIDE_SIDE = 332           # the longer side the silhouettes are compared at
GUIDE_MIN = 0.80           # the least overlap (intersection over union) of the figure with the guide's matte
GROUND_STEP = 4.0          # the largest step (RGB distance, 0-255) between neighbours that is still one ground
GROUND_NEAR = 12.0         # a border pixel seeds the flood when it is within this RGB distance of the border's tone
GROUND_TONES = 3           # the most ground tones a border may hold (a wall, a floor, one more)
GROUND_HOLD = 0.2          # a second or third tone is ground only when its flood covers this share of the border
GROUND_PLAIN = 0.5         # the least share of the border the floods must cover for the ground to be plain
REPAINT_MIN = 8.0          # the least median chroma (CIELAB) inside the matte of a repainted figure
SHADING_MAX = 0.95         # at or above this correlation of lightness with the clay, the render's shading is still there
SHADING_SPREAD = 0.1       # the least spread of CIELAB L a picture needs for that comparison: more than one grey level
SHADING_WINDOW = 32        # the side, at the comparison size, of the windows the correlation is also taken in
SHADING_WINDOW_PX = 64     # the least pixels of the area a window must hold to count
REPAINT_AREA_MIN = 200     # the least pixels, at the comparison size, the repaint row is judged on
SHADING_INSET = 2          # pixels, at the comparison size, the judged area is drawn in from the matte's outline
CLOTHED_AB = 12.0          # how far (CIELAB a, b) a pixel may lie from a sampled colour and still be that colour
CLOTHED_L = 20.0           # how far in lightness (CIELAB L) a pixel may lie from the garment's and still be the garment
# A clothed child's garment against the child's whole silhouette, from the geometry of a figure six heads tall or
# less in a garment from the shoulders to the knees: 0.58 (sleeveless, seated) to 0.75 (sleeved), and 0.56 to 0.60
# measured on a standing toddler in a sleeved smock; a top alone is about 0.30 and shorts alone about 0.15. The floor
# is midway between the largest partly clothed case and the smallest clothed one. A guide may raise it, never lower it.
GARMENT_SHARE_MIN = 0.45
# The other side: a garment is never the whole child. On the frozen sheet of a standing toddler the garment measures
# 0.56 to 0.60 of the figure and the head and hair above the neck 0.28, so a garment over everything below the neck
# would be 0.72. The ceiling allows a head half that size (1 - 0.14, rounded down); a garment matte that is the child
# matte, or within 0.15 of it, leaves no head and no hands and is a map of something else.
GARMENT_SHARE_MAX = 0.85
CHILD_ONE_REGION = 0.98    # the least share of a child's matte that is one connected region (stray pixels aside)
BOX_INSIDE = 0.95          # the least share of a sampling box that lies on the sheet's figure
BOX_STRAY = 0.05           # the most of the skin box that may be the garment's colour
CLOTHED_MIN = 0.60         # the least share of the garment matte that is the garment's colour
BARE_MAX = 0.25            # the most of the garment matte that may be the sheet's skin colour
GUIDE_ROWS = ("guide_follow", "guide_repaint")   # every guided item carries these; one that shows a child also CHILD_ROW
CHILD_ROW = "child_clothed"


def _vec(img) -> np.ndarray:
    g = img.convert("L").resize((THUMB, THUMB), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float64).ravel()
    a = a - a.mean()
    n = np.linalg.norm(a)
    return a / n if n else a


def similarity(a, b) -> float:
    """The Pearson correlation of two pictures' 64x64 grey thumbnails (-1 to 1)."""
    return float(np.dot(_vec(a), _vec(b)))


def ref_paste(candidate, source, refs) -> dict:
    """{"verdict": "fail" | "pass", "source_corr", "ref_corr", "ref"}: fail when the candidate is closer to a ref than
    to its source (ref_corr >= REF_MIN and ref_corr > source_corr). `refs` is [(name, image)]."""
    s = similarity(candidate, source)
    best = max(((similarity(candidate, img), name) for name, img in refs), default=(None, None))
    out = {"source_corr": round(s, 4), "ref_corr": None if best[0] is None else round(best[0], 4), "ref": best[1]}
    paste = best[0] is not None and best[0] >= REF_MIN and best[0] > s
    return {"verdict": "fail" if paste else "pass", **out}


def _lab(rgb) -> np.ndarray:
    """CIELAB (D65) of an (..., 3) sRGB array of 0-255 values."""
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = c @ np.array([[0.4124564, 0.2126729, 0.0193339], [0.3575761, 0.7151522, 0.1191920],
                        [0.1804375, 0.0721750, 0.9503041]])
    f = xyz / np.array([0.95047, 1.0, 1.08883])
    f = np.where(f > 216 / 24389, np.cbrt(f), (24389 / 27 * f + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def _small(img, mode, resample):
    """The picture at the comparison size: its longer side GUIDE_SIDE (never enlarged), as a float array."""
    w, h = img.size
    k = min(1.0, GUIDE_SIDE / max(w, h))
    size = (max(1, round(w * k)), max(1, round(h * k)))
    return np.asarray(img.convert(mode).resize(size, resample), dtype=np.float64)


def _flood(seeds, down, right):
    """The pixels a flood from `seeds` reaches, passing between neighbours wherever `down` / `right` allow the step."""
    reached = seeds
    while True:
        grown = reached.copy()
        grown[1:] |= reached[:-1] & down
        grown[:-1] |= reached[1:] & down
        grown[:, 1:] |= reached[:, :-1] & right
        grown[:, :-1] |= reached[:, 1:] & right
        if (grown == reached).all():
            return reached
        reached = grown


def foreground(img):
    """(figure, ground share of the border): True where a flood from the picture's border does not reach, at the
    comparison size. The flood starts on border pixels of the border's own tone (their median colour) and passes from
    a pixel to a neighbour while the step between them is at most GROUND_STEP, so it follows the soft gradient of a
    pale ground and stops at an outline or at a figure of another tone. Border pixels it did not reach may be a second
    ground (a floor under a wall): their own median tone is flooded the same way, up to GROUND_TONES tones in all, and
    a further tone counts only when its flood covers at least GROUND_HOLD of the border (a sleeve that enters from one
    edge does not). (None, share) when the floods cover less than GROUND_PLAIN of the border: the picture has no plain
    ground and its figure cannot be found this way."""
    a = _small(img, "RGB", Image.BILINEAR)
    h, w = a.shape[:2]
    edge = np.zeros((h, w), bool)
    edge[0], edge[-1], edge[:, 0], edge[:, -1] = True, True, True, True
    down = np.linalg.norm(a[1:] - a[:-1], axis=2) <= GROUND_STEP      # row r to row r + 1
    right = np.linalg.norm(a[:, 1:] - a[:, :-1], axis=2) <= GROUND_STEP
    reached = np.zeros((h, w), bool)
    for n in range(GROUND_TONES):
        left = edge & ~reached
        if not left.any():
            break
        tone = np.median(a[left], axis=0)
        seeds = left & (np.linalg.norm(a - tone, axis=2) <= GROUND_NEAR)
        if not seeds.any():
            break
        more = _flood(seeds, down, right) & ~reached
        if n and more[edge].sum() < GROUND_HOLD * edge.sum():
            break
        reached |= more
    share = round(float(reached[edge].mean()), 4)
    return (~reached, share) if share >= GROUND_PLAIN else (None, share)


def largest_region(mask) -> float:
    """The share of a boolean picture's True pixels that lie in its largest 4-connected region; 0.0 for none."""
    total, left, best = int(mask.sum()), mask.copy(), 0
    if not total:
        return 0.0
    down, right = mask[1:] & mask[:-1], mask[:, 1:] & mask[:, :-1]
    while left.any() and best < left.sum():
        seed = np.zeros_like(mask)
        seed[np.unravel_index(int(np.argmax(left)), mask.shape)] = True
        region = _flood(seed, down, right)
        best = max(best, int(region.sum()))
        left &= ~region
    return best / total


def _matte(matte, shape):
    """The matte as a boolean array of `shape` (rows, columns): True where it is lighter than mid grey."""
    m = matte.convert("L").resize((shape[1], shape[0]), Image.BILINEAR)
    return np.asarray(m, dtype=np.float64) > 127.5


def guide_follow(candidate, matte) -> dict:
    """{"verdict", "iou", "figure_share", "matte_share", "ground_share", "min"}: the overlap of the candidate's figure
    with its guide's matte (see the module doc). "unreviewed", never a pass, when the comparison cannot be made."""
    if candidate.size != matte.size:
        return {"verdict": "unreviewed", "detail": f"the candidate is {candidate.size[0]}x{candidate.size[1]} and its "
                                                   f"guide's matte {matte.size[0]}x{matte.size[1]}"}
    fg, share = foreground(candidate)
    if fg is None:
        return {"verdict": "unreviewed", "ground_share": share,
                "detail": "the candidate has no plain ground along its border: its figure cannot be outlined"}
    m = _matte(matte, fg.shape)
    union = int((fg | m).sum())
    if not m.any() or not union:
        return {"verdict": "unreviewed", "detail": "the guide's matte shows no figure"}
    iou = float((fg & m).sum() / union)
    return {"verdict": "pass" if iou >= GUIDE_MIN else "fail", "iou": round(iou, 4),
            "figure_share": round(float(fg.mean()), 4), "matte_share": round(float(m.mean()), 4),
            "ground_share": share, "min": GUIDE_MIN}


def _chroma(img, inside) -> float:
    lab = _lab(_small(img, "RGB", Image.BILINEAR))[inside]
    return float(np.median(np.hypot(lab[:, 1], lab[:, 2])))


def _shading(candidate, source, inside) -> dict:
    """How far the candidate's lightness follows the clay's inside an area: {"corr": the correlation over the whole
    area, "local": the median size of the correlation over SHADING_WINDOW windows (None when fewer than three windows
    can be read), "windows"}; None when either picture has no lightness spread there (nothing to compare)."""
    x, y = _lab(_small(candidate, "RGB", Image.BILINEAR))[..., 0], _lab(_small(source, "RGB", Image.BILINEAR))[..., 0]

    def corr(a, b):
        if a.std() < SHADING_SPREAD or b.std() < SHADING_SPREAD:
            return None
        a, b = a - a.mean(), b - b.mean()
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

    lo, hi = np.percentile(y[inside], (10, 90))   # the clay's own spread, its blended outline left out: a flat
    if hi - lo < SHADING_SPREAD:                  # figure is no rendering to compare with
        return None
    whole = corr(x[inside], y[inside])
    if whole is None:
        return None
    local = []
    for r in range(0, inside.shape[0], SHADING_WINDOW):
        for c in range(0, inside.shape[1], SHADING_WINDOW):
            w = inside[r:r + SHADING_WINDOW, c:c + SHADING_WINDOW]
            if w.sum() >= SHADING_WINDOW_PX:
                got = corr(x[r:r + SHADING_WINDOW, c:c + SHADING_WINDOW][w], y[r:r + SHADING_WINDOW, c:c + SHADING_WINDOW][w])
                if got is not None:
                    local.append(abs(got))
    return {"corr": round(whole, 4), "local": round(float(np.median(local)), 4) if len(local) >= 3 else None,
            "windows": len(local)}


def guide_repaint(candidate, source, matte, floor=None, exclude=None) -> dict:
    """{"verdict", "chroma", "source_chroma", "min", "shading_corr", "shading_local", "shading_max"}: is the figure
    still the grey rendering under added colour? Judged inside the matte, less `exclude` (a child's garment matte: a
    white garment has no chroma to read), drawn in SHADING_INSET pixels from its outline. Fail when the median chroma is below `floor` (REPAINT_MIN when None; a
    floor under REPAINT_MIN is not judged at all), or when the lightness follows the clay's: the SIZE of the
    correlation, candidate against clay, is SHADING_MAX or more over the whole area ("shading_corr"; a clay with its
    lightness turned over follows it too) or as the median over small windows ("shading_local": a clay tinted warm
    reads 0.9999 either way, and one tinted in two regions reads low over the whole and high in the windows).
    "unreviewed" when the area is under REPAINT_AREA_MIN pixels or either picture has no lightness spread in it.
    The row means "not a plain tint of the rendering", no more: a smooth figure lit as the clay was fails it, and
    whether the surface was repainted is a reviewer's answer."""
    floor = REPAINT_MIN if floor is None else floor
    if isinstance(floor, bool) or not isinstance(floor, (int, float)) or not REPAINT_MIN <= floor < 200:
        return {"verdict": "unreviewed", "detail": f"the guide's repaint floor {floor!r} is not a chroma of at least "
                                                   f"{REPAINT_MIN} (a guide may raise the floor, never lower it)"}
    if candidate.size != matte.size or source.size != matte.size or (exclude is not None and exclude.size != matte.size):
        return {"verdict": "unreviewed", "detail": "the candidate, its source and the guide's mattes differ in size"}
    shape = _small(candidate, "L", Image.BILINEAR).shape
    m = _matte(matte, shape)
    if not m.any():
        return {"verdict": "unreviewed", "detail": "the guide's matte shows no figure"}
    if exclude is not None:
        m = m & ~_matte(exclude, shape)
    for _ in range(SHADING_INSET):   # the outline's own pixels blend figure and ground in both pictures alike
        inner = m.copy()
        inner[1:] &= m[:-1]
        inner[:-1] &= m[1:]
        inner[:, 1:] &= m[:, :-1]
        inner[:, :-1] &= m[:, 1:]
        inner[[0, -1]] = False
        inner[:, [0, -1]] = False
        m = inner
    if m.sum() < REPAINT_AREA_MIN:
        return {"verdict": "unreviewed", "detail": f"the area to judge is {int(m.sum())} pixels at the comparison "
                                                   f"size, under {REPAINT_AREA_MIN}"}
    shading = _shading(candidate, source, m)
    if shading is None:
        return {"verdict": "unreviewed", "detail": "the candidate or the clay has no lightness spread inside the area, "
                                                   "so whether the render's shading is still there cannot be read"}
    got = _chroma(candidate, m)
    kept = abs(shading["corr"]) >= SHADING_MAX or (shading["local"] is not None and shading["local"] >= SHADING_MAX)
    return {"verdict": "pass" if got >= floor and not kept else "fail", "chroma": round(got, 2),
            "source_chroma": round(_chroma(source, m), 2), "min": float(floor), "shading_corr": shading["corr"],
            "shading_local": shading["local"], "shading_windows": shading["windows"], "shading_max": SHADING_MAX}


def pixels_sha256(img) -> str:
    """The sha256 of a picture's decoded pixels as 8-bit RGB with its size: the same for the same picture saved again
    under another encoding or as grey instead of colour, so a guide's map is known whatever file holds it."""
    a = np.asarray(img)
    if a.dtype != np.uint8:   # a 16-bit map: its high byte
        img = Image.fromarray((a.astype(np.int64) >> 8).clip(0, 255).astype(np.uint8))
    rgb = img.convert("RGB")
    return hashlib.sha256(f"{rgb.size[0]}x{rgb.size[1]}:".encode() + rgb.tobytes()).hexdigest()


def _box(img, box):
    """A box [x0, y0, x1, y1] of whole numbers inside the picture, as a tuple; None otherwise."""
    w, h = img.size
    if (not isinstance(box, (list, tuple)) or len(box) != 4
            or any(isinstance(v, bool) or not isinstance(v, int) for v in box)):
        return None
    x0, y0, x1, y1 = box
    return (x0, y0, x1, y1) if 0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h else None


def _box_lab(img, box):
    """The median (L, a, b) of a box of a picture at its full size, or None for a box outside it."""
    box = _box(img, box)
    if box is None:
        return None
    return np.median(_lab(np.asarray(img.convert("RGB").crop(box), dtype=np.float64)).reshape(-1, 3), axis=0)


def _garment_skin(lab, garment, skin):
    """(is the garment, is the skin) for an array of CIELAB pixels. The garment: within CLOTHED_AB of its colour, not
    nearer the skin's, and within CLOTHED_L of its lightness (grey clay and black have a white garment's colour and
    not its lightness). The skin: within CLOTHED_AB of its colour and nearer to it, at any lightness (skin in shadow
    is still skin)."""
    dg, ds = np.linalg.norm(lab[..., 1:] - garment[1:], axis=-1), np.linalg.norm(lab[..., 1:] - skin[1:], axis=-1)
    return ((dg <= CLOTHED_AB) & (dg <= ds) & (np.abs(lab[..., 0] - garment[0]) <= CLOTHED_L),
            (ds <= CLOTHED_AB) & (ds < dg))


def child_sheet(sheet, garment_box, skin_box, floor=None) -> dict:
    """Are the two sampling boxes the garment and the skin of the child on this frozen sheet? {"verdict": "pass" |
    "fail", "detail", readings}. The tool grows its own regions from the boxes' colours over the sheet's figure
    (`foreground`: the child's own matte on the sheet), so nothing here rests on a matte someone drew:

    - both boxes are whole numbers inside the sheet, do not overlap, and at least BOX_INSIDE of each lies on the figure
      (a box on the ground samples the ground);
    - the two colours are at least CLOTHED_AB apart;
    - the garment box lies in the garment's region (CLOTHED_MIN of it) and the skin box outside it (at most BOX_STRAY);
    - the garment's region covers at least `floor` (GARMENT_SHARE_MIN, or the guide's higher floor) of the figure and
      more of it than the skin's region does. A clothed child shows more garment than skin: boxes that were swapped
      name a face or a hand as the garment, and a face is no such share of a figure."""
    floor = GARMENT_SHARE_MIN if floor is None else floor
    if isinstance(floor, bool) or not isinstance(floor, (int, float)) or not GARMENT_SHARE_MIN <= floor < 1:
        return {"verdict": "fail", "detail": f"the garment floor {floor!r} is not a share from {GARMENT_SHARE_MIN} up "
                                             "to 1 (a guide may raise the floor, never lower it)"}
    gb, sb = _box(sheet, garment_box), _box(sheet, skin_box)
    if gb is None or sb is None:
        return {"verdict": "fail", "detail": "garment_box and skin_box must each be [x0, y0, x1, y1], whole numbers "
                                             "inside the child's sheet"}
    if gb[0] < sb[2] and sb[0] < gb[2] and gb[1] < sb[3] and sb[1] < gb[3]:
        return {"verdict": "fail", "detail": "garment_box and skin_box overlap; each samples one thing"}
    garment, skin = _box_lab(sheet, gb), _box_lab(sheet, sb)
    apart = float(np.linalg.norm(garment[1:] - skin[1:]))
    out = {"colours_apart": round(apart, 2), "min": float(floor)}
    figure, _ = foreground(sheet)
    if figure is None or not figure.any():
        return {"verdict": "fail", **out, "detail": "the child's sheet has no plain ground along its border, so its "
                                                    "figure cannot be found and the boxes cannot be placed on it"}
    lab = _lab(_small(sheet, "RGB", Image.BILINEAR))
    k = lab.shape[1] / sheet.size[0]

    def cells(box):
        x0, y0 = int(box[0] * k), int(box[1] * k)
        x1, y1 = max(x0 + 1, int(np.ceil(box[2] * k))), max(y0 + 1, int(np.ceil(box[3] * k)))
        return np.s_[y0:y1, x0:x1]

    on = {"garment_box": float(figure[cells(gb)].mean()), "skin_box": float(figure[cells(sb)].mean())}
    out.update({"garment_box_on_figure": round(on["garment_box"], 4), "skin_box_on_figure": round(on["skin_box"], 4)})
    off = [name for name, share in on.items() if share < BOX_INSIDE]
    if off:
        return {"verdict": "fail", **out, "detail": f"{' and '.join(off)} must lie on the child's own figure on the "
                f"sheet (at least {BOX_INSIDE} of the box); a box on the ground samples the ground"}
    if apart < CLOTHED_AB:
        return {"verdict": "fail", **out, "detail": f"the garment and the skin sampled on the sheet are {round(apart, 2)} "
                f"apart in colour, under {CLOTHED_AB}: the clothing rule could not tell them apart; choose other boxes"}
    is_garment, is_skin = _garment_skin(lab, garment, skin)
    g = float((is_garment & figure).sum() / figure.sum())
    s = float((is_skin & figure).sum() / figure.sum())
    in_g, stray = float(is_garment[cells(gb)].mean()), float(is_garment[cells(sb)].mean())
    out.update({"garment_share": round(g, 4), "skin_share": round(s, 4)})
    if in_g < CLOTHED_MIN or stray > BOX_STRAY:
        return {"verdict": "fail", **out, "detail": "the garment box must lie in the garment's own region of the sheet "
                f"and the skin box outside it (the garment's colour fills {round(in_g, 4)} of the garment box and "
                f"{round(stray, 4)} of the skin box)"}
    if g < floor or g <= s:
        return {"verdict": "fail", **out, "detail": f"the colour sampled as the garment covers {round(g, 4)} of the "
                f"child's figure on the sheet and the colour sampled as skin {round(s, 4)}; a clothed child's garment "
                f"covers at least {floor} of the figure and more than the skin does. The boxes are swapped, or the "
                "garment box is not on the child's garment"}
    return {"verdict": "pass", **out}


def child_clothed(candidate, garment_matte, sheet, garment_box, skin_box) -> dict:
    """{"verdict", "garment_share", "skin_share", "min", "max"} (see the module doc). `sheet` is the child's frozen
    sheet and the two boxes say where its garment and its skin are sampled; each pixel of the candidate inside the
    garment matte is counted as the garment or as skin by `_garment_skin`."""
    if candidate.size != garment_matte.size:
        return {"verdict": "unreviewed", "detail": "the candidate and the guide's garment matte differ in size"}
    garment, skin = _box_lab(sheet, garment_box), _box_lab(sheet, skin_box)
    if garment is None or skin is None:
        return {"verdict": "unreviewed", "detail": "a sampling box is not four whole numbers inside the child's sheet"}
    apart = float(np.linalg.norm(garment[1:] - skin[1:]))
    if apart < CLOTHED_AB:
        return {"verdict": "unreviewed", "colours_apart": round(apart, 2),
                "detail": "the garment and the skin sampled on the child's sheet are too alike in colour to tell apart"}
    a = _small(candidate, "RGB", Image.BILINEAR)
    m = _matte(garment_matte, a.shape[:2])
    if not m.any():
        return {"verdict": "unreviewed", "detail": "the guide's garment matte is empty"}
    is_garment, is_skin = _garment_skin(_lab(a)[m], garment, skin)
    g, k = float(is_garment.mean()), float(is_skin.mean())
    return {"verdict": "pass" if g >= CLOTHED_MIN and k <= BARE_MAX else "fail", "garment_share": round(g, 4),
            "skin_share": round(k, 4), "colours_apart": round(apart, 2), "min": CLOTHED_MIN, "max": BARE_MAX}


UNREADABLE = (OSError, KeyError, TypeError, ValueError, AttributeError, zipfile.BadZipFile, zlib.error)   # a member
#                that is absent, damaged or not a picture, or an item of the wrong shape: "unreviewed", never a crash


def inputs_identity(z, item) -> dict:
    """What an item's source and references were, as packed: {"source_sha256", "source_pixels_sha256", "ref_sha256":
    [...], "ref_pixels_sha256": [...]}, each left out when it cannot be read. The freeze compares them with every
    registered guide's maps: a guide's picture is no plain source and never a reference, under any name or encoding."""
    out = {}
    try:
        data = z.read(item["source"])
        out["source_sha256"] = hashlib.sha256(data).hexdigest()
        out["source_pixels_sha256"] = pixels_sha256(Image.open(io.BytesIO(data)))
    except UNREADABLE:
        pass
    try:
        datas = [z.read(r["member"]) for r in item.get("refs") or [] if r.get("member")]
        out["ref_sha256"] = [hashlib.sha256(d).hexdigest() for d in datas]
        out["ref_pixels_sha256"] = [pixels_sha256(Image.open(io.BytesIO(d))) for d in datas]
    except UNREADABLE:
        out.pop("ref_sha256", None)
    return out


def paste_row(z, item, candidate) -> dict:
    """The ref_paste row of one candidate against its item of an open inputs.zip."""
    if item is None or not item.get("source"):
        return {"verdict": "unreviewed", "detail": "the candidate has no item with a source in inputs.zip"}
    try:
        refs = [(r.get("member"), _open(z, r["member"])) for r in item.get("refs") or [] if r.get("member")]
        source = _open(z, item["source"])
    except (zipfile.BadZipFile, zlib.error) as e:   # a damaged member: not judged, and never a crash of the import
        return {"verdict": "unreviewed", "detail": f"the source or a reference in inputs.zip is damaged "
                                                   f"({type(e).__name__}: {e})"}
    return ref_paste(candidate, source, refs)


def guide_rows(z, item, candidate) -> dict:
    """The guide rows of one candidate, {} for an item that was not made from a guide. An item with "source_guide"
    ALWAYS gets guide_follow and guide_repaint, and child_clothed when its guide shows a child (or does not say): a
    row whose inputs cannot be read is "unreviewed", and only "pass" lets the candidate through a reference freeze.
    The block is refsheets.guide_source's: {"name", "matte": <zip member>, "repaint_min_chroma", "shows_child",
    "child": {"garment": <zip member>, "reference": {"member", "garment_box", "skin_box"}}, ...}."""
    g = (item or {}).get("source_guide")
    if g is None:
        return {}
    if not isinstance(g, dict):
        why = {"verdict": "unreviewed", "detail": "the item's source_guide is not an object"}
        return {"guided": True, "owes": [*GUIDE_ROWS, CHILD_ROW],
                **{name: dict(why) for name in (*GUIDE_ROWS, CHILD_ROW)}}
    child_owed = g.get("shows_child") is not False   # a guide that shows a child, or one that does not say
    out = {"guided": True, "guide": g.get("name"), "owes": [*GUIDE_ROWS, *((CHILD_ROW,) if child_owed else ())]}
    try:   # the guide's bytes as the job packed them: the freeze compares these two hashes with the registry's
        out["guide_sha256"] = hashlib.sha256(z.read(item["source"])).hexdigest()
        out["guide_matte_sha256"] = hashlib.sha256(z.read(g["matte"])).hexdigest()
        out["guide_row_sha256"] = g.get("row_sha256")
        matte, source = _open(z, g["matte"]), _open(z, item["source"])
        out["guide_follow"] = guide_follow(candidate, matte)
        garment = (g.get("child") or {}).get("garment") if isinstance(g.get("child"), dict) else None
        out["guide_repaint"] = guide_repaint(candidate, source, matte, g.get("repaint_min_chroma"),
                                             exclude=_open(z, garment) if garment else None)
    except UNREADABLE as e:
        why = {"verdict": "unreviewed", "detail": f"the guide's matte or clay cannot be read from inputs.zip "
                                                  f"({type(e).__name__}: {e})"}
        out.update({name: dict(why) for name in GUIDE_ROWS if name not in out})
    if child_owed:
        child = g.get("child")
        try:   # what the row was measured against, as packed: the freeze compares these with the registry's
            ref = child["reference"]
            out["child_facts"] = {"garment_sha256": hashlib.sha256(z.read(child["garment"])).hexdigest(),
                                  "reference_sha256": hashlib.sha256(z.read(ref["member"])).hexdigest(),
                                  "garment_box": ref["garment_box"], "skin_box": ref["skin_box"]}
            out[CHILD_ROW] = child_clothed(candidate, _open(z, child["garment"]), _open(z, ref["member"]),
                                           ref["garment_box"], ref["skin_box"])
        except UNREADABLE as e:
            out[CHILD_ROW] = {"verdict": "unreviewed",
                              "detail": "the guide shows a child (or does not say) and its garment matte, the child's "
                                        f"sheet or the sampling boxes cannot be read ({type(e).__name__}: {e})"}
    return out


def rows_hold(row: dict) -> list:
    """Why a candidate's import-check row keeps it out of a reference freeze: [] when ref_paste passed and, for a
    guided item, guide_follow and guide_repaint passed, and child_clothed too unless the row's "owes" list leaves it
    out (a guide that shows no child). A missing row is a reason, as a failed or an unreviewed one is."""
    why = []
    said = row.get("owes")   # the two guide rows are always owed; the child's row unless the list leaves it out
    owed = [*GUIDE_ROWS, *(() if isinstance(said, list) and CHILD_ROW not in said else (CHILD_ROW,))]
    for name in ("ref_paste", *(owed if row.get("guided") else ())):
        got = row.get(name)
        if not isinstance(got, dict):
            why.append(f"{name}: no row")
        elif got.get("verdict") != "pass":
            facts = ", ".join(f"{k} {got[k]}" for k in ("iou", "chroma", "garment_share", "skin_share", "ref_corr",
                                                          "source_corr", "min", "max", "shading_corr", "shading_local")
                              if got.get(k) is not None)
            why.append(f"{name}: {got.get('verdict')}" + (f" ({facts})" if facts else "")
                       + (f": {got['detail']}" if got.get("detail") else ""))
    return why


def bands(img) -> dict:
    """{side: px} of the flat dark bands along the picture's edges (see the module doc)."""
    y = np.asarray(img.convert("L"), dtype=np.float64)
    out = {}
    for name, lines in zip(SIDES, (y, y[::-1], y.T, y.T[::-1])):
        m, s = lines.mean(axis=1), lines.std(axis=1)
        cap = len(m) // 4
        n = 0
        while n < cap and s[n] <= BAND_SPREAD and m[n] <= BAND_DARK and abs(m[n] - m[0]) <= 6:
            n += 1
        if BAND_MIN_PX <= n < cap and m[n:n + 3].mean() - m[:n].mean() >= BAND_STEP:
            out[name] = n
    return out


def _mask_identity(size, mask, alpha=None) -> dict:
    """What a mask_outside row says about the mask it judged against: the spec, and (when it could be rebuilt) the
    sha256 of the allowed region and its size, with the sha256 of the helper block that rebuilt it."""
    from .colab_jobs import edit_cell_helper_sha256
    out = {k: mask.get(k) for k in ("boxes", "grow", "feather")} if isinstance(mask, dict) else {"spec": repr(mask)}
    out["size"] = list(size)
    out["helpers_sha256"] = edit_cell_helper_sha256()
    if alpha is not None:
        allowed = np.ascontiguousarray(alpha > 0)
        out["allowed_px"] = int(allowed.sum())
        out["sha256"] = hashlib.sha256(json.dumps([out["size"], out.get("boxes"), out.get("grow"), out.get("feather")])
                                       .encode("utf-8") + np.packbits(allowed).tobytes()).hexdigest()
    return out


def mask_outside(candidate, source, mask) -> dict:
    """{"verdict": "pass" | "fail" | "unreviewed", "max_diff", "pixels", "share", "bbox", "by_side", "mask", "detail"}:
    the candidate against its source outside a masked item's grown and feathered boxes (mask_alpha == 0), both as
    decoded (see the module doc). "unreviewed" only when the mask cannot be rebuilt from the item."""
    from .colab_jobs import edit_cell_helpers
    blank = {"max_diff": None, "pixels": None, "share": None, "bbox": None, "by_side": None, "tolerance": MASK_TOLERANCE}
    try:
        alpha = np.asarray(edit_cell_helpers()["mask_alpha"](source.size, mask["boxes"], int(mask["grow"]),
                                                             int(mask["feather"])))
    except (KeyError, TypeError, ValueError) as e:
        return {"verdict": "unreviewed", **blank, "mask": _mask_identity(source.size, mask),
                "detail": f"the item's mask cannot be rebuilt ({type(e).__name__}: {e})"}
    ident = _mask_identity(source.size, mask, alpha)
    fmt = getattr(candidate, "format", None)
    if fmt is not None and fmt not in LOSSLESS:
        return {"verdict": "fail", **blank, "mask": ident,
                "detail": f"the candidate is a {fmt} file; a masked edit is delivered as lossless {' or '.join(LOSSLESS)}"}
    res = patchgate.outside(source, candidate, alpha > 0)
    return {"verdict": res["verdict"], "max_diff": res["max_diff"], "pixels": res["pixels"], "share": res["share"],
            "bbox": res["bbox"], "by_side": res["by_side"], "tolerance": MASK_TOLERANCE, "mask": ident,
            **({"detail": res["detail"]} if res["detail"] else {})}


def leak_row(job_id, stem, sha, leak: dict, stage: str, shot=None, source_sha=None, model=None, at=None) -> dict:
    """The defect-ledger row of a masked edit that did not pass mask_outside (kind LEAK_KIND, source "gate"): the
    candidate and its source by sha256, the mask's identity, what leaked and where, the stage that refused it, the
    model configuration of the job, the reason, the recovery and the disposition. `leak` is the mask_outside row."""
    verdict = leak.get("verdict")
    reason = leak.get("detail") or (f"{leak.get('pixels')} pixel(s) outside the mask differ from the source (largest "
                                    f"difference {leak.get('max_diff')})" if verdict == "fail" else
                                    "the candidate has no passing mask_outside row")
    return {"kind": LEAK_KIND, "key": stem.rsplit("--c", 1)[0], "source": "gate", "at": at or _now(),
            "features": defects.features(shot or {}), "detector": "mask_outside", "sha256": sha, "job": job_id,
            "detail": {"candidate": stem, "candidate_sha256": sha, "source_sha256": source_sha,
                       "mask": leak.get("mask"), "check_version": CHECK_VERSION, "verdict": verdict,
                       "severity": "blocking", "pixels": leak.get("pixels"), "share": leak.get("share"),
                       "max_diff": leak.get("max_diff"), "bbox": leak.get("bbox"), "by_side": leak.get("by_side"),
                       "stage": stage, "model": model, "reason": reason, "recovery": LEAK_RECOVERY,
                       "disposition": "rejected: not pickable, not freezable; the source is unchanged"}}


def record_leak(root, row: dict) -> bool:
    """Append a leak_row once per candidate sha256 (whatever stage saw it first); True when it was written."""
    if any(r.get("source") == "gate" and r.get("detector") == "mask_outside" and r.get("sha256") == row["sha256"]
           for r in defects.read(root)):
        return False
    return defects.append(root, row)


def masked_stems(inputs_zip) -> dict:
    """{candidate stem: mask spec} of the items of an edit job's inputs.zip that carry a mask ({} for a job without)."""
    z, items = _items(inputs_zip)
    z.close()
    return {k: i["mask"] for k, i in items.items() if i.get("mask") is not None}


def _sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


def report_path(root, job_id) -> Path:
    return Path(root) / "review" / f"import-check-{job_id}.json"


def _items(inputs_zip) -> tuple:
    z = zipfile.ZipFile(inputs_zip)
    doc = json.loads(z.read("job.json"))
    if not isinstance(doc, dict) or not isinstance(doc.get("items") or [], list):
        raise ValueError("the job.json of inputs.zip is not an object with a list of items")
    return z, {i["key"]: i for i in doc.get("items") or [] if isinstance(i, dict) and isinstance(i.get("key"), str)}


def _open(z, member):
    return Image.open(io.BytesIO(z.read(member)))


def check_files(root, job_id, inputs_zip, files: dict, resolve=None, model=None) -> dict:
    """The eav.import-check/1 document of one edit job's candidates ({stem: path}); writes it and the defect rows.
    `model` is the job's recorded model configuration (its manifest's model block), kept on a mask-leak row."""
    root = Path(root)
    z, items = _items(inputs_zip)
    any_mask = any(i.get("mask") is not None for i in items.values())
    seen = {(r.get("sha256"), r.get("detector")) for r in defects.read(root) if r.get("source") == "gate"}
    out = []
    for stem, path in sorted(files.items()):
        item = items.get(stem)
        sha = _sha(path)
        cand = Image.open(path)
        row = {"key": stem, "file": Path(path).name, "sha256": sha}
        row["ref_paste"] = paste_row(z, item, cand)
        row.update(guide_rows(z, item, cand))
        row.update(inputs_identity(z, item))   # what its source and references were: the freeze reads these
        if item is None and any_mask:   # a file of a job with masked items that matches no item: masked or not is unknown
            row["masked"] = True
            row["mask_outside"] = {"verdict": "unreviewed",
                                   "detail": "the candidate matches no item of inputs.zip, in a job with masked items"}
        if item is not None and item.get("mask") is not None:   # a masked item always carries the row; only "pass" passes
            row["masked"] = True
            if not item.get("source"):
                row["mask_outside"] = {"verdict": "unreviewed", "mask": _mask_identity(cand.size, item["mask"]),
                                       "detail": "the masked item has no source in inputs.zip"}
            else:
                row["mask_outside"] = mask_outside(cand, _open(z, item["source"]), item["mask"])
                row["source_sha256"] = hashlib.sha256(z.read(item["source"])).hexdigest()
                try:
                    from .colab_jobs import edit_cell_helpers
                    source = _open(z, item["source"])
                    m = item["mask"]
                    alpha = edit_cell_helpers()["mask_alpha"](source.size, m["boxes"], int(m["grow"]), int(m["feather"]))
                    row["patch_inside"] = patchgate.inspect_patch(source, cand, np.asarray(alpha) > 0)
                except (KeyError, TypeError, ValueError):
                    row["patch_inside"] = {"verdict": "unreviewed", "detail": "the patch region cannot be rebuilt"}
        b = bands(cand)
        row["black_bands"] = ({"verdict": "fail", "sides": b, "recipe": "centre_crop_rescale"} if b
                              else {"verdict": "pass", "sides": {}})
        shot = resolve(stem) if resolve else None
        for det, kind in (("ref_paste", "ref_paste"), ("black_bands", "black_bands")):
            if row[det]["verdict"] == "fail" and (sha, det) not in seen:
                defects.append(root, {"kind": kind, "key": stem.rsplit("--c", 1)[0], "source": "gate", "at": _now(),
                                      "features": defects.features(shot or {}), "detector": det, "sha256": sha,
                                      "job": job_id, "detail": {k: v for k, v in row[det].items() if k != "verdict"}})
                seen.add((sha, det))
        leak = row.get("mask_outside")
        if leak is not None and leak["verdict"] != "pass":
            record_leak(root, leak_row(job_id, stem, sha, leak, "import", shot, row.get("source_sha256"), model))
        out.append(row)
    z.close()
    doc = {"schema": SCHEMA, "check_version": CHECK_VERSION, "job": job_id, "ref_min": REF_MIN, "candidates": out}
    path = report_path(root, job_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return doc


def load(root, job_id):
    """The job's report, or None when there is none or it is not an eav.import-check/1 document."""
    try:
        doc = json.loads(report_path(root, job_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and doc.get("schema") == SCHEMA else None


def by_sha(doc) -> dict:
    return {c["sha256"]: c for c in (doc or {}).get("candidates") or [] if isinstance(c, dict) and c.get("sha256")}
