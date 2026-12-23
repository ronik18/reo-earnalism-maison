"""The logo watermark rule: the emblem is cut from the approved lockup unchanged, and nothing else of the picture moves."""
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


def test_emblem_is_the_approved_pixels(tmp_path):
    assert hashlib.sha256(wm.LOCKUP.read_bytes()).hexdigest() == APPROVED
    paths, (lw, lh, x, y, box) = wm.assets(W, H, tmp_path)
    want = np.array(Image.open(wm.LOCKUP).convert("RGBA").crop(wm.EMBLEM).resize((lw, lh), Image.LANCZOS)).astype(float)
    got = np.array(Image.open(paths["emblem"])).astype(float)
    assert np.array_equal(got[..., :3], want[..., :3])                      # colours untouched
    assert np.abs(got[..., 3] - want[..., 3] * wm.OPACITY).max() <= 0.5     # only the opacity
    assert box == (x, y, lw, lh) and (lh, x + lw, y) == (74, W - 32, 32)    # 112 and 48 px on a 1080 short side
    a = np.array(Image.open(wm.LOCKUP).convert("RGBA"))[..., 3] > 24        # no lettering inside the cut
    assert not a[wm.EMBLEM[1]:wm.EMBLEM[3], wm.EMBLEM[2]:720].any() and a[:, :wm.EMBLEM[0] + 1].sum() < a.sum() * 0.01


def test_composite(tmp_path):
    paths, (lw, lh, x, y, _) = wm.assets(W, H, tmp_path)
    alpha = np.array(Image.open(paths["emblem"]))[..., 3]
    outside = np.ones((H, W), bool)
    outside[y:y + lh, x:x + lw] = False
    for name, colour in BACKGROUNDS.items():
        base, got = render(colour), render(colour, paths)
        for plane in range(3):                            # nothing outside the mark's box moves: no glow, no backing
            m = outside if plane == 0 else outside[::2, ::2]
            assert np.array_equal(got[plane][m], base[plane][m]), name
        seen = np.abs(got[0] - base[0])[y:y + lh, x:x + lw][alpha > 200]
        assert seen.mean() > 20, f"{name}: the emblem cannot be seen"


def test_mark_off_frames(tmp_path):
    assert wm.parse_ranges("2-3, 6") == [(2, 3), (6, 6)]
    paths, (lw, lh, x, y, _) = wm.assets(W, H, tmp_path)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x000000:s={W}x{H}:r=24",
           *wm.inputs(paths), "-filter_complex", wm.filtergraph(W, H, off=wm.parse_ranges("2-3")), "-map", "[wm]",
           "-frames:v", "5", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    f = np.frombuffer(subprocess.run(cmd, check=True, capture_output=True).stdout, np.uint8).reshape(5, H, W)
    lit = [bool(frame[y:y + lh, x:x + lw].max() > 60) for frame in f]
    assert lit == [True, True, False, False, True]


def test_a_size_change_reruns_the_clip_check():
    """LR-039: the clips were checked at one size. Change these figures only with film-check --stage clip watermark_clear
    rerun at the new size on every clip of every unfinished film."""
    assert (wm.HEIGHT_FRAC, wm.MARGIN_FRAC) == (112 / 1080, 48 / 1080), "the mark moved or grew: rerun watermark_clear on every clip (LR-039)"
    assert wm.layout(1920, 1080)[2:4] == (1760, 48) and wm.layout(1080, 1920)[:2] == wm.layout(1920, 1080)[:2]
