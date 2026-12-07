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
