import json

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
from eav import edgegate as eg


def _frame(outline=1.0, shift=0, size=(360, 640)):
    """A warm flat scene with outlined shapes; `outline` 0..1 fades the dark outline into the fill."""
    h, w = size
    img = np.full((h, w, 3), (170, 200, 225), np.uint8)
    col = tuple(int(c * outline + f * (1 - outline)) for c, f in zip((20, 25, 40), (120, 150, 190)))
    for r in range(3):
        for c in range(3):
            x, y = c * w // 3 + 40 + shift, r * h // 3 + 25
            cv2.rectangle(img, (x, y), (x + 90, y + 55), (120, 150, 190), -1)
            cv2.rectangle(img, (x, y), (x + 90, y + 55), col, 5)
    return img


def _write(path, frames, fps=24):
    h, w = frames[0].shape[:2]
    vw = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    for f in frames:
        vw.write(f)
    vw.release()


def test_steady_outline_passes(tmp_path):
    p = tmp_path / "ok.mp4"
    _write(p, [_frame(shift=i % 3) for i in range(48)])
    res = eg.check_clip(p)
    assert res["verdict"] == "pass" and res["pass"] and not res["needs_review"]
    assert res["thresholds_calibrated"] is False


def test_outline_lost_for_a_stretch_fails(tmp_path):
    p = tmp_path / "lost.mp4"
    frames = [_frame() for _ in range(20)] + [_frame(0.0) for _ in range(16)] + [_frame() for _ in range(12)]
    _write(p, frames)
    res = eg.check_clip(p)
    assert res["verdict"] == "fail" and not res["pass"]
    assert any(f["kind"] == "outline_loss" and f["severity"] == "fail" for f in res["findings"])
    assert (tmp_path / "lost.edges.png").is_file()


def test_gradual_fade_is_flagged(tmp_path):
    p = tmp_path / "fade.mp4"
    _write(p, [_frame(max(1.0 - i / 40, 0.0)) for i in range(48)])
    res = eg.check_clip(p)
    assert res["verdict"] in ("needs_review", "fail")
    assert any(f["kind"] in ("fade", "outline_loss") for f in res["findings"])


def test_a_cut_is_not_flicker():
    base = {"cells": [0.05] * 9, "sharp": 100.0}
    other = {"cells": [0.2] * 9, "sharp": 100.0}
    samples = [base] * 6 + [other] * 6
    res = eg.judge(samples)
    assert not any(f["kind"] == "flicker" for f in res["findings"])


def test_flicker_in_a_few_cells_is_flagged():
    a = {"cells": [0.05] * 9, "sharp": 100.0}
    b = {"cells": [0.20, 0.20, 0.20] + [0.05] * 6, "sharp": 100.0}
    res = eg.judge([a, b] * 6)
    assert any(f["kind"] == "flicker" for f in res["findings"]) and res["needs_review"]


def test_smear_is_flagged():
    cells = [0.05] * 9
    samples = [{"cells": cells, "sharp": 100.0}] * 6 + [{"cells": cells, "sharp": 30.0}] * 4 + [{"cells": cells, "sharp": 100.0}] * 6
    res = eg.judge(samples)
    assert any(f["kind"] == "smear" for f in res["findings"])


def test_empty_and_unreadable_never_pass(tmp_path):
    assert eg.judge([])["needs_review"]
    bad = tmp_path / "bad.mp4"
    bad.write_bytes(b"not a video")
    res = eg.check_clip(bad)
    assert res["needs_review"] and res["verdict"] == "needs_review"


def test_still_against_reference():
    ref = [0.05] * 9
    assert eg.judge([{"cells": [0.05] * 9, "sharp": 90.0}], ref)["verdict"] == "pass"
    assert eg.judge([{"cells": [0.01] * 9, "sharp": 90.0}], ref)["verdict"] == "fail"
    assert eg.judge([{"cells": [0.05] * 9, "sharp": 90.0}])["advisory"]


def test_gate_clip_writes_and_reuses(tmp_path):
    p = tmp_path / "c.mp4"
    _write(p, [_frame() for _ in range(24)])
    a = eg.gate_clip(p)
    out = tmp_path / "c.edges.json"
    assert out.is_file() and json.loads(out.read_text())["sha256"] == a["sha256"]
    b = eg.gate_clip(p)
    assert b == a


def test_state_mapping():
    assert eg.state({"pass": False}) == "fail"
    assert eg.state({"pass": True, "needs_review": True}) == "review"
    assert eg.state({"pass": True, "needs_review": False}) == "pass"
    assert eg.state(None) == "review"


def test_shotscore_edge_fail_is_review_until_calibrated(tmp_path, monkeypatch):
    from eav import shotscore
    clip = tmp_path / "k1.mp4"
    clip.write_bytes(b"x")
    monkeypatch.setattr(eg, "gate_clip", lambda p: {"pass": False, "needs_review": True})
    assert shotscore.EDGES_CAN_FAIL is False
    assert shotscore.edges_state(clip, {}) == "review"
    monkeypatch.setattr(shotscore, "EDGES_CAN_FAIL", True)
    assert shotscore.edges_state(clip, {}) == "fail"
    assert shotscore.edges_state(clip, {"k1": "owner looked"}) == "review"
