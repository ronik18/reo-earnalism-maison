"""The logo watermark rule: the lockup's pixels are unchanged, its glow never darkens the picture, and only the
backings shaped by its lines' own letters may."""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
Image = pytest.importorskip("PIL.Image")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import watermark as wm  # noqa: E402

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and wm.LOCKUP.exists()),
                                reason="needs ffmpeg and the lockup (media store)")
W, H = 1280, 720
APPROVED = "951d21e89cbcab58e0f9aed60778a8966d920e2fba464d1cade7bc37fb3ee919"
BACKGROUNDS = {"black": "0x000000", "white": "0xffffff", "mid": "0x5a6e82"}


def render(colour, paths=None):
    """(Y, U, V) of one frame of a flat BT.709 limited-range background, with the watermark when paths is given."""
    src = f"color=c={colour}:s={W}x{H}:d=1:r=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", src]
    if paths:
        cmd += [*wm.inputs(paths), "-filter_complex", wm.filtergraph(W, H), "-map", "[wm]"]
    cmd += ["-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"]
    raw = np.frombuffer(subprocess.run(cmd, check=True, capture_output=True).stdout, np.uint8).astype(int)
    n = W * H
    return (raw[:n].reshape(H, W), raw[n:n + n // 4].reshape(H // 2, W // 2),
            raw[n + n // 4:].reshape(H // 2, W // 2))


def test_lockup_file_and_resample_unchanged(tmp_path):
    assert hashlib.sha256(wm.LOCKUP.read_bytes()).hexdigest() == APPROVED
    paths, (lw, lh, x, y, _) = wm.assets(W, H, tmp_path)
    want = Image.open(wm.LOCKUP).convert("RGBA").resize((lw, lh), Image.LANCZOS)
    got, want = np.array(Image.open(paths["lockup"])), np.array(want)
    opaque = want[..., 3] == 255
    assert np.array_equal(got[opaque], want[opaque])     # drawn over its shade, the lockup's own pixels are the same
    mark = Image.fromarray(want)
    back = np.array(wm.line_backings(mark))[..., 3]
    plain = (back == 0) & (want[..., 3] > 0)
    assert np.array_equal(got[plain], want[plain]) and not got[(back == 0) & (want[..., 3] == 0), 3].any()
    for layer in (wm.tagline_shade, wm.small_line_light):  # each follows its own line, right of the emblem: no box
        a = np.array(layer(mark))[..., 3]
        rows, cols = np.where(a.max(axis=1) > 0)[0] / lh, np.where(a.max(axis=0) > 0)[0] / lw
        assert rows.min() > 0.45 and rows.max() < 0.95 and cols.min() > 0.30 and (a > 128).mean() < 0.12
    gold = np.array(wm.tagline_shade(mark))[..., :3][0, 0]
    cream = np.array(wm.small_line_light(mark))[..., :3][0, 0]
    assert gold.max() < 40 and cream.min() > 180             # dark behind the gold line, light behind the dark-red one
    assert (lw, x + lw, y) == (244, W - 32, 32)          # 19% wide, 2.5% margin


def test_composite(tmp_path):
    paths, (lw, lh, x, y, (bx, by, bw, bh)) = wm.assets(W, H, tmp_path)
    alpha = np.array(Image.open(paths["lockup"]))[..., 3]
    opaque = np.zeros((H, W), bool)
    opaque[y:y + lh, x:x + lw] = alpha == 255
    outside = np.ones((H, W), bool)
    outside[by:by + bh, bx:bx + bw] = False
    lumas = []
    for name, colour in BACKGROUNDS.items():
        base, got = render(colour), render(colour, paths)
        covered = np.zeros((H, W), bool)
        covered[y:y + lh, x:x + lw] = alpha > 0
        lay = np.array(Image.open(paths["lockup"]))[..., 3]
        covered[y:y + lh, x:x + lw] |= lay > 0            # the lockup and its tagline's edge
        glow = ~covered
        assert (got[0] - base[0])[glow].min() >= 0, f"{name}: the glow darkened the picture"
        for plane in range(3):                            # nothing outside the glow box moves
            m = outside if plane == 0 else outside[::2, ::2]
            assert np.array_equal(got[plane][m], base[plane][m]), name
        lumas.append(got[0][opaque])
    assert opaque.sum() > 1000
    for other in lumas[1:]:                               # opaque lockup pixels: same whatever is behind
        assert np.array_equal(lumas[0], other)
    black = render(BACKGROUNDS["black"], paths)
    alpha_full = np.zeros((H, W), int)
    alpha_full[y:y + lh, x:x + lw] = alpha
    near = (black[0] > 16 + 60) & ~opaque
    assert near.sum() > 1000 and black[2][near[::2, ::2]].mean() > 132   # a visible, warm (golden) light
    lay_full = np.zeros((H, W), int)
    lay_full[y:y + lh, x:x + lw] = np.array(Image.open(paths["lockup"]))[..., 3]
    assert black[0][lay_full == 0].max() < 180                           # the glow itself: no bright sticker halo


def test_mark_off_frames(tmp_path):
    assert wm.parse_ranges("2-3, 6") == [(2, 3), (6, 6)]
    paths, (lw, lh, x, y, _) = wm.assets(W, H, tmp_path)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x000000:s={W}x{H}:r=24",
           *wm.inputs(paths), "-filter_complex", wm.filtergraph(W, H, off=wm.parse_ranges("2-3")), "-map", "[wm]",
           "-frames:v", "5", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    f = np.frombuffer(subprocess.run(cmd, check=True, capture_output=True).stdout, np.uint8).reshape(5, H, W)
    lit = [bool(frame[y:y + lh, x:x + lw].max() > 60) for frame in f]
    assert lit == [True, True, False, False, True]
