"""Offline checks of make.py's refusals. No ffmpeg and no clip; the picked still is read only by the last test."""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("g9_make", Path(__file__).resolve().parent / "make.py")
make = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make)

SHOT_AND_HANDLES = 114


def test_the_span_is_the_whole_shot_with_its_handles():
    assert make.want_frames() == SHOT_AND_HANDLES == len(make.span())
    assert (make.span()[0], make.span()[-1]) == (32223, 32336)
    assert make.progress(make.J_IN - 5) == 0.0 == make.progress(make.J_IN) and make.progress(make.J_OUT) == 1.0 == make.progress(make.J_OUT + 5)


def fixture_clip(tmp_path, monkeypatch, frames, digest=None):
    """A stand-in clip and its record; returns the list of paths that were decoded."""
    (tmp_path / "clips").mkdir()
    (tmp_path / "clips" / "x.mp4").write_bytes(b"clip")
    rec = {"id": "x", "file": "x.mp4", "frames": SHOT_AND_HANDLES, "sha256": digest or hashlib.sha256(b"clip").hexdigest()}
    (tmp_path / "results.json").write_text(json.dumps([rec]))
    decoded = []

    def decode(path):
        decoded.append(path)
        for i in range(frames):
            yield np.full((4, 4, 3), i, np.uint8)

    monkeypatch.setattr(make, "HERE", tmp_path)
    monkeypatch.setattr(make, "decode", decode)
    return decoded


def test_checks_pass_on_the_exact_clip(tmp_path, monkeypatch):
    fixture_clip(tmp_path, monkeypatch, SHOT_AND_HANDLES)
    make.cmd_checks()
    assert json.loads((tmp_path / "checks.json").read_text())[0]["decoded_frames"] == SHOT_AND_HANDLES


@pytest.mark.parametrize("frames", [113, 115, 60])
def test_checks_refuse_a_wrong_frame_count(tmp_path, monkeypatch, frames):
    fixture_clip(tmp_path, monkeypatch, frames)
    with pytest.raises(SystemExit):
        make.cmd_checks()
    assert not (tmp_path / "checks.json").exists()


def test_checks_refuse_a_wrong_digest_before_decoding(tmp_path, monkeypatch):
    decoded = fixture_clip(tmp_path, monkeypatch, SHOT_AND_HANDLES, digest="0" * 64)
    with pytest.raises(SystemExit):
        make.cmd_checks()
    assert not decoded and not (tmp_path / "checks.json").exists()


@pytest.mark.parametrize("declared", [113, 115, None])
def test_checks_refuse_a_wrong_declared_frame_count(tmp_path, monkeypatch, declared):
    fixture_clip(tmp_path, monkeypatch, SHOT_AND_HANDLES)
    rec = json.loads((tmp_path / "results.json").read_text())
    rec[0]["frames"] = declared
    (tmp_path / "results.json").write_text(json.dumps(rec))
    with pytest.raises(SystemExit):
        make.cmd_checks()
    assert not (tmp_path / "checks.json").exists()


@pytest.mark.parametrize("command", ["cmd_stills", "cmd_clips"])
def test_a_change_outside_the_mouth_box_writes_nothing(tmp_path, monkeypatch, command):
    still = np.zeros((768, 1344, 3), np.float32)

    def paint(s):
        out = s.copy()
        out[0, 0] = 1.0                          # one small change outside the box
        return out, None

    written = []
    monkeypatch.setattr(make, "HERE", tmp_path)
    monkeypatch.setattr(make, "load_still", lambda: still.copy())
    monkeypatch.setattr(make, "paint", paint)
    monkeypatch.setattr(make, "write_clip", lambda *a: written.append(a) or {})
    with pytest.raises(SystemExit):
        getattr(make, command)()
    assert not written and not list(tmp_path.iterdir())


@pytest.mark.parametrize("command", ["cmd_stills", "cmd_clips"])
def test_a_painter_that_writes_in_place_is_still_caught(tmp_path, monkeypatch, command):
    still = np.zeros((768, 1344, 3), np.float32)

    def paint(s):
        s[0, 0] = 1.0                            # changes its argument and hands the same array back
        return s, None

    written = []
    monkeypatch.setattr(make, "HERE", tmp_path)
    monkeypatch.setattr(make, "load_still", lambda: still)
    monkeypatch.setattr(make, "paint", paint)
    monkeypatch.setattr(make, "write_clip", lambda *a: written.append(a) or {})
    with pytest.raises(SystemExit):
        getattr(make, command)()
    assert not written and not list(tmp_path.iterdir())


def test_a_frame_that_changes_outside_the_mouth_is_refused(monkeypatch):
    monkeypatch.setattr(make, "span", lambda: range(make.J_IN, make.J_IN + 2))
    a = np.zeros((make.H, make.W, 3), np.uint8)
    x0, y0, x1, y1 = make.mouth_in_frame(make.J_IN)
    inside = a.copy()
    inside[(y0 + y1) // 2, (x0 + x1) // 2] = 200
    assert make.verify_frames(a, inside) > 0     # a change in the mouth passes
    outside = inside.copy()
    outside[40, 40] = 200
    with pytest.raises(SystemExit):
        make.verify_frames(a, outside)
    with pytest.raises(SystemExit):
        make.verify_frames(a, a)                 # and a clip with no repaint in it is refused too


def test_the_mouth_box_lies_where_the_painted_still_differs():
    still, pic = make.painted()
    cs, cp = make.glide.cover(still, make.W, make.H), make.glide.cover(pic, make.W, make.H)
    for j in (make.J_IN, make.SEEN_FROM, make.J_OUT):
        ys, xs = np.where((make.frame_at(cs, j) != make.frame_at(cp, j)).any(axis=2))
        x0, y0, x1, y1 = make.mouth_in_frame(j)
        assert x0 <= xs.min() and xs.max() < x1 and y0 <= ys.min() and ys.max() < y1
