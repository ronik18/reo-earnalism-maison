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
        line = near & (luma < 170)
        line[1200:] = False
        alpha[line] = 1
        bg = np.zeros((H, W, 3), np.float32)
        bg[:FLOOR_Y], bg[FLOOR_Y:] = WALL, FLOOR
        ys, xs = np.nonzero(hard)
        foot = xs[ys > ys.max() - 60]
        shade = np.zeros((H, W), np.float32)
        cv2.ellipse(shade, (int((foot.min() + foot.max()) / 2), int(ys.max() - 8)),
                    (int((foot.max() - foot.min()) / 2) + 22, 22), 0, 0, 360, 1.0, -1)
        bg = bg * (1 - cv2.GaussianBlur(shade, (0, 0), 11)[..., None] * 0.28)
        done = np.clip(im * alpha[..., None] + bg * (1 - alpha[..., None]) + 0.5, 0, 255).astype(np.uint8)
        dest = HERE / f"{key}--bd2.png"
        Image.fromarray(done).save(dest)
        solid = alpha >= 1
        record[key] = {"source": rel, "source_sha256": sha(ROOT / rel), "output": dest.name,
                       "output_sha256": sha(dest), "figure_pixels_kept": int(solid.sum()),
                       "figure_pixels_changed": int((done[solid] != im.astype(np.uint8)[solid]).any(axis=1).sum())}
    (HERE / "record-bd2.json").write_text(json.dumps({
        "made": "2026-12-24", "generator": None,
        "cut_out_model": {"repo": "skytnt/anime-seg", "file": "isnetis.onnx", "sha256": MODEL_SHA},
        "backdrop": {"wall_rgb": WALL.tolist(), "floor_rgb": FLOOR.tolist(), "floor_y": FLOOR_Y},
        "pictures": record}, indent=1) + "\n")
    for k, v in record.items():
        print(k, "changed figure pixels:", v["figure_pixels_changed"])


if __name__ == "__main__":
    main(sys.argv[1])
