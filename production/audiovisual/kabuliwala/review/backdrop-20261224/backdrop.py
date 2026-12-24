"""Kabuliwala plain backdrop, 24 Dec 2026: cut each figure out and put it on one plain wall and floor.
No generator runs. Usage (from the title root): python3 review/backdrop-20261224/backdrop.py MODEL.onnx"""
import hashlib, json, sys
from pathlib import Path
import cv2, numpy as np, onnxruntime as ort
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PICKS = {
    "anchor-mini-default": "edit/edit-kabuliwala-maskfix-pilot-rp-20261223/anchor-mini-default--c1.png",
    "anchor-mother-default": "edit/edit-kabuliwala-maskfix-round2-rp-20261224/anchor-mother-default--c2.png",
    "anchor-rahamat-after": "edit/edit-kabuliwala-maskfix-round2-rp-20261224/anchor-rahamat-after--c2.png",
}
MODEL_SHA = "f15622d853e8260172812b657053460e20806f04b9e05147d49af7bed31a6e99"
WALL, FLOOR, FLOOR_Y = np.float32([242, 239, 233]), np.float32([178, 84, 68]), 1300
# Mother only: residue of the old floor shadow beside her left foot, traced just outside her hem and foot outline.
TRIM = {"anchor-mother-default": [
    [(0, 1400), (322, 1400), (327, 1471), (343, 1488), (366, 1501), (357, 1517), (342, 1530), (320, 1539),
     (304, 1550), (297, 1561), (300, 1572), (313, 1582), (332, 1589), (360, 1592), (384, 1588), (392, 1664), (0, 1664)],
    [(420, 1521), (427, 1538), (425, 1551), (415, 1556), (395, 1561), (386, 1568), (383, 1590), (448, 1590), (448, 1521)],
]}


# Hand edits, 24 Dec 2026. Mini: the lowest of three bangles on each wrist is taken off (canon: two) and that short
# stretch of forearm is redrawn: flat skin, then the two outline strokes, traced from the source above and below.
# "left"/"right" are (x, y) points of the arm outline; "outer" is the x where her sari begins (never painted).
BANGLES = [
    {"origin": (240, 960), "zoom": 8, "skin": (162, 100, 79), "outer": 325,
     "left": [(277, 1010), (273, 1026), (268.5, 1040), (264, 1050), (260.5, 1058), (257.5, 1068)],
     "right": [(325, 1010), (322.5, 1022), (320, 1032), (318, 1046), (318.5, 1056), (319, 1068)],
     "poly": [(195, 535), (260, 540), (310, 585), (370, 620), (440, 645), (520, 655), (600, 655), (650, 642),
              (690, 640), (690, 700), (640, 715), (560, 720), (470, 712), (380, 692), (300, 662), (230, 620), (190, 590)]},
    {"origin": (580, 1000), "zoom": 8, "skin": (211, 136, 107), "outer": 700,
     "left": [(600, 1018), (604, 1028), (607.5, 1036), (611, 1048), (613, 1056), (611.5, 1064), (609.5, 1078)],
     "right": [(658, 1026), (660, 1034), (661.5, 1042), (663.5, 1050), (665.5, 1058), (668.5, 1068), (673, 1078)],
     "poly": [(215, 425), (265, 428), (330, 465), (430, 478), (540, 462), (620, 428), (670, 383), (725, 388),
              (725, 425), (670, 480), (570, 525), (430, 545), (300, 530), (230, 490), (215, 470)]},
]
STROKE = (96, 54, 42)
NOSE_MARK = (504, 367, 9)  # Rahamat: centre and radius of the reddish smudge on the bridge of the nose


def remove_bangle(im, alpha, spec):
    H, W, _ = im.shape
    pts = np.float32(spec["poly"]) / spec["zoom"] + np.float32(spec["origin"])
    big = np.zeros((H * 4, W * 4), np.uint8)
    cv2.fillPoly(big, [(pts * 4).astype(np.int32)], 255)
    big = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    mix = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    where = mix > 0
    left, right = np.float32(spec["left"]), np.float32(spec["right"])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xl, xr = np.interp(yy, left[:, 1], left[:, 0]), np.interp(yy, right[:, 1], right[:, 0])
    inside = (xx >= xl) & (xx <= xr)
    skin = np.float32(spec["skin"])
    fill = np.tile(skin, (H, W, 1))
    # fade from the skin just above the patch, so the bangle shadow left above does not end in a hard step
    for x in np.nonzero(where.any(axis=0))[0]:
        top = int(np.argmax(where[:, x]))
        above = im[top - 1, x]
        if np.abs(above - skin).max() < 28:
            t = np.clip((np.arange(H) - top) / 5.0, 0, 1)[:, None]
            fill[:, x] = above * (1 - t) + skin * t
    stroke = np.zeros((H * 4, W * 4), np.uint8)
    for line in (left, right):
        cv2.polylines(stroke, [(line * 4).astype(np.int32)], False, 255, 7, cv2.LINE_AA)
    ink = cv2.resize(stroke, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    new = fill * (1 - ink[..., None]) + np.float32(STROKE) * ink[..., None]
    new_alpha = np.maximum(inside.astype(np.float32), ink)
    paint = mix * (xx < spec["outer"])
    return (im * (1 - paint[..., None]) + new * paint[..., None], alpha * (1 - paint) + new_alpha * paint, where)


# Second hand pass (bd4, redone as bd5 for the mother after the review), the medium faults left after the owner
# accepted the hands. Mother: each oversized white bangle is painted out, the wrist and the sari behind it are redrawn
# in flat colour, and the new white bangle is the red one below it, recoloured by its own shading.
WRISTS = [
    {"box": (247, 806, 332, 866), "outside_left": "wall", "red_box": (258, 858, 326, 904), "shift": (-3, -41),
     "left": [(259.5, 795), (260.5, 803), (261.5, 810), (265, 830), (268, 850), (270.5, 866), (271.5, 872)],
     "right": [(313, 795), (311.5, 803), (310.5, 810), (309.3, 830), (309.3, 850), (310.3, 866), (312, 872)],
     "cloth": (243, 233, 222), "grey": (209, 198, 188), "above_line": (312, 840, -0.48), "folds": [((312, 840), (334, 829))]},
    {"box": (588, 808, 668, 868), "outside_left": (242, 233, 221), "red_box": (590, 866, 656, 912), "shift": (2, -45),
     "left": [(599.3, 795), (599.6, 803), (600.6, 810), (604, 840), (607.5, 866), (608.5, 874)],
     "right": [(651.8, 795), (651, 803), (650, 810), (646.3, 840), (644, 866), (643.6, 874)],
     "cloth": (241, 232, 221), "grey": (201, 192, 182), "strip_to": 655.5, "folds": []},
]
MOTHER_SKIN = (192, 126, 100)


def smooth_line(shape, points, width, closed=False):
    """A smooth (Catmull-Rom) stroke through the points, as coverage 0..1."""
    H, W = shape
    p = np.float32(points)
    q = np.vstack([p[:1], p, p[-1:]])
    path = []
    for k in range(1, len(q) - 2):
        a, b, c, d = q[k - 1], q[k], q[k + 1], q[k + 2]
        for t in np.linspace(0, 1, 16):
            path.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    big = np.zeros((H * 4, W * 4), np.uint8)
    cv2.polylines(big, [(np.float32(path) * 4).astype(np.int32)], closed, 255, int(round(width * 4)), cv2.LINE_AA)
    return cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def thin_white_bangle(im, alpha, spec):
    H, W, _ = im.shape
    before = im.copy()
    r, g, b = before[..., 0], before[..., 1], before[..., 2]
    lum = before @ np.float32([0.299, 0.587, 0.114])
    bx0, by0, bx1, by1 = spec["red_box"]
    red = ((r[by0:by1, bx0:bx1] > 90) & (r[by0:by1, bx0:bx1] - g[by0:by1, bx0:bx1] > 75)
           & (g[by0:by1, bx0:bx1] < 90)).astype(np.uint8)
    _, lab, st, _ = cv2.connectedComponentsWithStats(red, 8)
    red = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    red = cv2.morphologyEx(np.pad(red, 4), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))[4:-4, 4:-4]
    edge = (cv2.dilate(red, np.ones((5, 5), np.uint8)) > 0) & (red == 0) & (lum[by0:by1, bx0:bx1] < 90)
    keep_red = np.zeros((H, W), np.uint8)
    keep_red[by0:by1, bx0:bx1] = red | edge
    x0, y0, x1, y1 = spec["box"]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    box = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1) & (keep_red == 0)
    left, right = np.float32(spec["left"]), np.float32(spec["right"])
    xl, xr = np.interp(yy, left[:, 1], left[:, 0]), np.interp(yy, right[:, 1], right[:, 0])
    out, out_alpha = im.copy(), alpha.copy()
    inside = box & (xx >= xl) & (xx <= xr)
    out[inside], out_alpha[inside] = MOTHER_SKIN, 1
    if spec["outside_left"] == "wall":
        out_alpha[box & (xx < xl)] = 0
    else:
        out[box & (xx < xl)], out_alpha[box & (xx < xl)] = spec["outside_left"], 1
    beyond = box & (xx > xr)
    out[beyond], out_alpha[beyond] = spec["cloth"], 1
    if "above_line" in spec:
        px, py, slope = spec["above_line"]
        out[beyond & (yy < py + slope * (xx - px))] = spec["grey"]
    if "strip_to" in spec:
        out[beyond & (xx < spec["strip_to"])] = spec["grey"]
    for a, c in spec["folds"]:
        f = smooth_line((H, W), [a, c], 1.4) * (xx > xr + 1) * (keep_red == 0)
        out = out * (1 - f[..., None]) + np.float32((140, 130, 122)) * f[..., None]
    for line in (left, right):
        ink = smooth_line((H, W), line, 2.0) * ((yy >= y0 - 3) & (yy < y1 + 2) & (keep_red == 0))
        out = out * (1 - ink[..., None]) + np.float32(STROKE) * ink[..., None]
        out_alpha = np.maximum(out_alpha, ink)
    # the new bangle: the red one's own shape and shading, turned white, moved up the arm
    shade = np.interp(lum[by0:by1, bx0:bx1], [0, 30, 45, 70, 100, 150, 255], [150, 170, 208, 233, 246, 253, 255])
    look = np.dstack([shade - 2, shade, shade + 2]).clip(0, 255)
    h, w = red.shape
    shape4 = (cv2.resize(cv2.GaussianBlur((red | edge).astype(np.float32), (0, 0), 0.8), (w * 4, h * 4),
                         interpolation=cv2.INTER_CUBIC) > 0.5).astype(np.uint8)
    contours, _ = cv2.findContours(shape4, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    rim4 = np.zeros_like(shape4)
    cv2.drawContours(rim4, contours, -1, 255, 6, cv2.LINE_AA)
    rim = cv2.resize(rim4, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    inner = cv2.dilate(look.astype(np.float32), np.ones((3, 3), np.uint8))
    look = np.where((red > 0)[..., None], look, inner) * (1 - rim[..., None]) + np.float32((98, 82, 76)) * rim[..., None]
    cover_part = np.maximum(cv2.resize(shape4.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA), rim)
    dx, dy = spec["shift"]
    region = (slice(by0 + dy, by1 + dy), slice(bx0 + dx, bx1 + dx))
    layer, cover = np.zeros_like(im), np.zeros((H, W), np.float32)
    layer[region], cover[region] = look, cover_part
    out = out * (1 - cover[..., None]) + layer * cover[..., None]
    out_alpha = np.maximum(out_alpha, cover)
    painted = box | (np.abs(out - before).max(axis=2) > 0.5)
    return out, out_alpha, painted


VEIL_PATH = [(346, 428), (353, 395), (361, 355), (369, 305), (376, 265), (382, 238), (391, 208), (404, 186), (422, 171),
             (444, 161), (464, 158), (486, 161), (506, 170), (524, 184), (539, 203), (550, 228), (557, 258), (558, 295),
             (557, 325), (555, 370), (553, 393), (551, 412)]


def crisp_veil_border(im):
    """Mother's veil: the faded pink stripes go, and one smooth red border runs along the veil's inner edge,
    down both sides of her face and over the crown. It is painted on veil cloth only, never on hair or skin."""
    H, W, _ = im.shape
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    zone = np.zeros((H, W), bool)
    zone[150:440, 330:392] = True
    zone[150:440, 536:575] = True
    path = VEIL_PATH
    zone &= smooth_line((H, W), path, 18.0) > 0
    pink = zone & (r > 205) & (g > 130) & (r - g > 16)
    out = im.copy()
    out[cv2.dilate(pink.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & zone & (r > 200) & (g > 130)] = (241, 232, 222)
    cloth = (out[..., 0] > 165) & (out[..., 1] > 155) & (out[..., 2] > 145)
    band = smooth_line((H, W), path, 4.6) * cloth
    out = out * (1 - band[..., None]) + np.float32((189, 52, 60)) * band[..., None]
    return out, (band > 0) | pink | (np.abs(out - im).max(axis=2) > 0.5)


def finish_neckline(im):
    """Mini: close the collar line across the soft wedge of skin that bled into the sari."""
    H, W, _ = im.shape
    big = np.zeros((H * 4, W * 4), np.uint8)
    wedge = [(481, 738), (490, 734), (500, 729), (510, 723), (517, 719), (522, 727), (512, 740), (503, 755), (494, 757), (485, 748)]
    cv2.fillPoly(big, [np.array(wedge) * 4], 255)
    mix = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    out = im * (1 - mix[..., None]) + np.float32((246, 188, 91)) * mix[..., None]
    stroke = np.zeros((H * 4, W * 4), np.uint8)
    cv2.polylines(stroke, [np.array([(478, 739), (489, 734), (500, 729), (510, 723), (518, 718)]) * 4], False, 255, 8, cv2.LINE_AA)
    ink = cv2.resize(stroke, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    return out * (1 - ink[..., None]) + np.float32((128, 70, 40)) * ink[..., None], (mix > 0) | (ink > 0)


def drop_loose_strands(im, alpha):
    """Mini: the thin strands that float off her hair, beside the face only, are removed."""
    lum = im @ np.float32([0.299, 0.587, 0.114])
    mass = cv2.morphologyEx((lum < 100).astype(np.uint8), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    near = cv2.dilate(mass, np.ones((5, 5), np.uint8)) > 0
    skin = (im[..., 0] - im[..., 2] > 40)
    zone = np.zeros(lum.shape, bool)
    zone[240:530, :322] = True
    zone[240:530, 596:] = True
    zone[240:330, 500:596] = True
    gone = zone & ~near & ~skin & (alpha > 0)
    out = alpha.copy()
    out[gone] = 0
    return out, gone


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(model):
    assert sha(Path(model)) == MODEL_SHA, "not the recorded model"
    sess = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
    record = {}
    for key, rel in PICKS.items():
        src = Image.open(ROOT / rel).convert("RGB")
        x = np.asarray(src.resize((1024, 1024), Image.LANCZOS), np.float32) / 255.0
        out = sess.run(None, {sess.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
        out = (out - out.min()) / (out.max() - out.min() + 1e-8)
        m = np.asarray(Image.fromarray((out * 255).astype(np.uint8)).resize(src.size, Image.LANCZOS), np.float32) / 255.0
        im = np.asarray(src, np.float32)
        H, W, _ = im.shape
        _, lab, st, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8), 8)
        hard = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
        alpha = np.clip((m - 0.35) / 0.4, 0, 1) * cv2.dilate(hard, np.ones((3, 3), np.uint8))
        if key in TRIM:
            big = np.zeros((H * 4, W * 4), np.uint8)
            for poly in TRIM[key]:
                cv2.fillPoly(big, [np.array(poly) * 4], 255)
            outside = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
            alpha, hard = alpha * (1 - outside), hard & (outside < 0.5)
        alpha = cv2.erode(alpha, np.ones((2, 2), np.uint8))
        luma = im @ np.float32([0.299, 0.587, 0.114])
        if key == "anchor-mini-default":
            # near-white source wall kept between her hair and its loose strands. Beside the face only
            # (x < 320 or x > 640), so her eyes and teeth are never touched.
            pale = luma > 222
            pale[720:] = False
            pale[:, 320:641] = False
            alpha[pale] = 0
        # give back drawn outline strokes the cut shaved off (dark pixels within 3 px, upper wall only)
        near = cv2.distanceTransform(1 - hard.astype(np.uint8), cv2.DIST_L2, 3) <= 3
        line = np.clip((185.0 - luma) / 70.0, 0, 1) * near
        line[1200:] = 0
        alpha = np.maximum(alpha, line).astype(np.float32)
        original = im.copy()
        edited = np.zeros((H, W), bool)
        if key == "anchor-mini-default":
            for spec in BANGLES:
                im, alpha, where = remove_bangle(im, alpha, spec)
                edited |= where
        if key == "anchor-rahamat-after":
            x, y, r = NOSE_MARK
            where = np.zeros((H, W), np.uint8)
            cv2.circle(where, (x, y), r, 255, -1)
            im = cv2.inpaint(im.astype(np.uint8), where, 3, cv2.INPAINT_TELEA).astype(np.float32)
            edited |= where > 0
        if key == "anchor-mini-default":
            alpha, gone = drop_loose_strands(im, alpha)
            im, neck = finish_neckline(im)
            edited |= gone | neck
        if key == "anchor-mother-default":
            im, veil = crisp_veil_border(im)
            edited |= veil
            for spec in WRISTS:
                im, alpha, where = thin_white_bangle(im, alpha, spec)
                edited |= where
        bg = np.zeros((H, W, 3), np.float32)
        bg[:FLOOR_Y], bg[FLOOR_Y:] = WALL, FLOOR
        ys, xs = np.nonzero(hard)
        foot = xs[ys > ys.max() - 60]
        shade = np.zeros((H, W), np.float32)
        cv2.ellipse(shade, (int((foot.min() + foot.max()) / 2), int(ys.max() - 8)),
                    (int((foot.max() - foot.min()) / 2) + 22, 22), 0, 0, 360, 1.0, -1)
        bg = bg * (1 - cv2.GaussianBlur(shade, (0, 0), 11)[..., None] * 0.28)
        done = np.clip(im * alpha[..., None] + bg * (1 - alpha[..., None]) + 0.5, 0, 255).astype(np.uint8)
        dest = HERE / f"{key}--bd5.png"
        Image.fromarray(done).save(dest)
        solid = (alpha >= 1) & ~edited
        record[key] = {"source": rel, "source_sha256": sha(ROOT / rel), "output": dest.name,
                       "output_sha256": sha(dest), "figure_pixels_kept": int(solid.sum()),
                       "figure_pixels_changed_outside_hand_edits": int((done[solid] != original.astype(np.uint8)[solid]).any(axis=1).sum()),
                       "hand_edit_pixels": int(edited.sum())}
    (HERE / "record-bd5.json").write_text(json.dumps({
        "made": "2026-12-24", "generator": None,
        "cut_out_model": {"repo": "skytnt/anime-seg", "file": "isnetis.onnx", "sha256": MODEL_SHA},
        "backdrop": {"wall_rgb": WALL.tolist(), "floor_rgb": FLOOR.tolist(), "floor_y": FLOOR_Y},
        "pictures": record}, indent=1) + "\n")
    for k, v in record.items():
        print(k, "changed figure pixels:", v["figure_pixels_changed_outside_hand_edits"], "hand-edit pixels:", v["hand_edit_pixels"])


if __name__ == "__main__":
    main(sys.argv[1])
