"""sketch_reveal: the pen-reveal is monotonic, complete, seed-deterministic and reaches every component (tiny drawings)."""
import hashlib, importlib.util, shutil
from pathlib import Path

import cv2
import numpy as np
import pytest

_spec = importlib.util.spec_from_file_location("sketch_reveal", Path(__file__).resolve().parent.parent / "scripts" / "sketch_reveal.py")
sr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sr)

SIZE, SECONDS, FPS = (160, 90), 2.0, 8


@pytest.fixture()
def drawing(tmp_path):
    """Dark ink on white: a ring and, apart from it, a diagonal bar (two separate components)."""
    im = np.full((120, 200, 3), 255, np.uint8)
    cv2.circle(im, (50, 60), 30, (10, 10, 10), 5, cv2.LINE_AA)
    cv2.line(im, (130, 20), (180, 100), (10, 10, 10), 5, cv2.LINE_AA)
    p = tmp_path / "two.png"
    cv2.imwrite(str(p), im)
    return p


def make(path, seed=1):
    return sr.Sketch(path, SIZE, SECONDS, FPS, None, "aged", seed)


def test_reveal_is_monotonic(drawing):
    sk = make(drawing)
    alphas = [sk.ink_alpha(i) for i in range(sk.n)]
    counts = [int((a > 0.5).sum()) for a in alphas]
    assert counts[0] < counts[-1]
    assert all(b >= a for a, b in zip(counts, counts[1:]))
    assert all((nxt >= cur - 1e-6).all() for cur, nxt in zip(alphas, alphas[1:]))


def test_last_frame_holds_the_whole_drawing(drawing):
    sk = make(drawing)
    assert np.allclose(sk.ink_alpha(sk.n - 1), sk.s)
    last = sk.frame(sk.n - 1).astype(np.float32).mean(-1)
    solid = sk.s > 0.9
    assert solid.sum() > 100
    assert (last[solid] < 100).all()                      # ink-dark everywhere the drawing is solid
    assert np.median(last[~(sk.s > 0.05)]) > 150          # and paper-light elsewhere


def test_same_seed_same_bytes_other_seed_differs(drawing):
    a, b, c = make(drawing, 5), make(drawing, 5), make(drawing, 6)
    for i in (0, a.n - 1):
        assert a.frame(i).tobytes() == b.frame(i).tobytes()
    assert a.frame(0).tobytes() != c.frame(0).tobytes()


def test_two_components_are_both_revealed(drawing):
    sk = make(drawing)
    n, lab = cv2.connectedComponents((sk.s > 0.05).astype(np.uint8), connectivity=8)
    assert n - 1 == 2 and len(sk.paths) == 2
    first, last = sk.ink_alpha(3), sk.ink_alpha(sk.n - 1)
    for k in (1, 2):
        assert (last[lab == k] > 0.5).sum() > 50
        assert np.allclose(last[lab == k], sk.s[lab == k])
    assert (first > 0.5).sum() < (last > 0.5).sum()      # mid-way not everything is drawn yet


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_cli_writes_a_deterministic_mp4(drawing, tmp_path, capsys):
    out = tmp_path / "o.mp4"
    args = [str(drawing), str(out), "--seconds", "1.5", "--fps", "8", "--size", "160x90", "--label", "A NAME", "--seed", "3"]
    sr.main(args)
    first = hashlib.sha256(out.read_bytes()).hexdigest()
    sr.main(args)
    assert first == hashlib.sha256(out.read_bytes()).hexdigest()
    assert first in capsys.readouterr().out


# ---- photo mode: a photograph becomes a graphite portrait, drawn contour first, then tones, then darks

PH_SIZE = (192, 108)


def _face(mode):
    """A synthetic, face-like shaded image: a lit ellipse with a dark socket pair and a mouth line, on a mid-grey ground."""
    yy, xx = np.mgrid[0:150, 0:120].astype(np.float32)
    r = np.sqrt(((xx - 60) / 40) ** 2 + ((yy - 75) / 55) ** 2)
    g = np.where(r < 1, 0.85 - 0.45 * np.clip(xx - 40, 0, 80) / 80 - 0.2 * r, 0.35)
    for cx in (45, 75):
        g -= 0.5 * np.exp(-(((xx - cx) / 7) ** 2 + ((yy - 62) / 4) ** 2))
    g -= 0.4 * np.exp(-(((xx - 60) / 14) ** 2 + ((yy - 100) / 2) ** 2))
    g = np.clip(g, 0, 1)
    u8 = (g * 255).astype(np.uint8)
    if mode == "L":
        return u8
    rgb = np.dstack([u8, u8, u8])
    if mode == "RGB":
        return rgb
    alpha = np.full((150, 120), 255, np.uint8)
    alpha[:12, :12] = 0                                   # transparent corner
    return np.dstack([rgb, alpha])


@pytest.fixture()
def photo(tmp_path):
    from PIL import Image
    paths = {}
    for mode in ("L", "RGB", "RGBA"):
        paths[mode] = tmp_path / f"face-{mode}.png"
        Image.fromarray(_face(mode)).save(paths[mode])
    return paths


def make_photo(path, seed=1):
    return sr.PhotoSketch(path, PH_SIZE, SECONDS, FPS, None, "aged", seed, 0.3)


def test_photo_mode_is_deterministic_and_complete(photo):
    a, b, c = make_photo(photo["L"], 4), make_photo(photo["L"], 4), make_photo(photo["L"], 5)
    assert a.n == round(SECONDS * FPS) == len(list(a.frames()))
    for i in (0, a.n // 2, a.n - 1):
        assert a.frame(i).tobytes() == b.frame(i).tobytes()
    assert a.frame(a.n - 1).tobytes() != c.frame(a.n - 1).tobytes()
    assert a.frame(0).shape == (PH_SIZE[1], PH_SIZE[0], 3)


def test_photo_first_frame_blank_last_frame_is_the_finished_sketch(photo):
    sk = make_photo(photo["L"])
    assert sk.ink_alpha(0).max() == 0
    last = sk.ink_alpha(sk.n - 1)
    box = (slice(sk.top, sk.top + sk.bh), slice(sk.left, sk.left + sk.bw))
    assert np.allclose(last[box], sk.s) and last.sum() == pytest.approx(sk.s.sum(), rel=1e-5)
    assert sk.s.max() > 0.3 and (sk.s > 0.1).mean() > 0.05               # there is a real drawing
    assert 0 < sk.ink_alpha(sk.n // 4).sum() < last.sum()                # and it builds up
    lum = sk.frame(sk.n - 1).astype(np.float32).mean(-1)
    assert lum[box][sk.s > 0.5].mean() < np.median(lum) - 20              # the ink is darker than the paper


@pytest.mark.parametrize("mode", ["L", "RGB", "RGBA"])
def test_photo_mode_accepts_grayscale_rgb_and_transparent_input(photo, mode):
    sk = make_photo(photo[mode])
    assert sk.frame(sk.n - 1).dtype == np.uint8 and sk.s.max() > 0.3


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_photo_cli_writes_an_mp4(photo, tmp_path, capsys):
    out = tmp_path / "p.mp4"
    sr.main([str(photo["RGB"]), str(out), "--photo", "--seconds", "1.5", "--fps", "8", "--size", "192x108",
             "--label", "A NAME|pencil illustration", "--crop", "0,0,1,1", "--seed", "2"])
    assert out.stat().st_size > 0 and "12 frames" in capsys.readouterr().out
