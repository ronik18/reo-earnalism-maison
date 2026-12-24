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
        bg = np.zeros((H, W, 3), np.float32)
        bg[:FLOOR_Y], bg[FLOOR_Y:] = WALL, FLOOR
        ys, xs = np.nonzero(hard)
        foot = xs[ys > ys.max() - 60]
        shade = np.zeros((H, W), np.float32)
        cv2.ellipse(shade, (int((foot.min() + foot.max()) / 2), int(ys.max() - 8)),
                    (int((foot.max() - foot.min()) / 2) + 22, 22), 0, 0, 360, 1.0, -1)
        bg = bg * (1 - cv2.GaussianBlur(shade, (0, 0), 11)[..., None] * 0.28)
        done = np.clip(im * alpha[..., None] + bg * (1 - alpha[..., None]) + 0.5, 0, 255).astype(np.uint8)
        dest = HERE / f"{key}--bd3.png"
        Image.fromarray(done).save(dest)
        solid = (alpha >= 1) & ~edited
        record[key] = {"source": rel, "source_sha256": sha(ROOT / rel), "output": dest.name,
                       "output_sha256": sha(dest), "figure_pixels_kept": int(solid.sum()),
                       "figure_pixels_changed_outside_hand_edits": int((done[solid] != original.astype(np.uint8)[solid]).any(axis=1).sum()),
                       "hand_edit_pixels": int(edited.sum())}
    (HERE / "record-bd3.json").write_text(json.dumps({
        "made": "2026-12-24", "generator": None,
        "cut_out_model": {"repo": "skytnt/anime-seg", "file": "isnetis.onnx", "sha256": MODEL_SHA},
        "backdrop": {"wall_rgb": WALL.tolist(), "floor_rgb": FLOOR.tolist(), "floor_y": FLOOR_Y},
        "pictures": record}, indent=1) + "\n")
    for k, v in record.items():
        print(k, "changed figure pixels:", v["figure_pixels_changed_outside_hand_edits"], "hand-edit pixels:", v["hand_edit_pixels"])


if __name__ == "__main__":
    main(sys.argv[1])
