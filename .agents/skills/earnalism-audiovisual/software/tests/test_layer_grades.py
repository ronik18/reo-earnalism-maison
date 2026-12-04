"""Layer grades: present, memory and imagined each get their own colour grade (design 2026-11-27, layers of time)."""
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from eav import film


def _still(path: Path):
    from PIL import Image
    arr = np.zeros((108, 192, 3), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = 200, 120, 60   # a saturated warm picture
    Image.fromarray(arr).save(path)


def _mean_rgb(clip: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-frames:v", "1", "-vf", "scale=64:36",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 3).mean(axis=0)


def _saturation(rgb) -> float:
    return float((rgb.max() - rgb.min()) / max(1.0, rgb.max()))


def test_the_grade_file_covers_every_layer_with_distinct_looks():
    g = film.layer_grades()
    assert set(g) == {"present", "memory", "imagined"}
    assert g["present"] == "" and g["memory"] and g["imagined"] and g["memory"] != g["imagined"]


def test_a_bad_grade_file_is_refused(tmp_path):
    p = tmp_path / "g.json"
    p.write_text(json.dumps({"schema": "eav.layer-grades/1", "grades": {
        "present": {"filter": ""}, "memory": {"filter": "eq=saturation=0.8"}, "imagined": {"filter": "eq=saturation=0.8"}}}))
    with pytest.raises(ValueError, match="different grade"):
        film.layer_grades(p)
    p.write_text(json.dumps({"schema": "eav.layer-grades/1", "grades": {"present": {"filter": ""}}}))
    with pytest.raises(ValueError, match="no grade for layer"):
        film.layer_grades(p)


def test_each_layer_renders_with_its_own_look_and_present_is_untouched(tmp_path):
    img = tmp_path / "still.png"
    _still(img)
    out = {}
    for layer in ("present", "memory", "imagined"):
        shot = {"n": 1, "motion": "static", "seconds": 0.5, "layer": layer}
        out[layer] = film.render_shot(shot, {"image": img}, tmp_path / "cache")
    rgb = {k: _mean_rgb(v) for k, v in out.items()}
    assert len({v.name for v in out.values()}) == 3            # three cache entries
    assert _saturation(rgb["memory"]) < _saturation(rgb["present"]) - 0.05     # memory is muted
    assert rgb["imagined"][2] / rgb["imagined"][0] > rgb["present"][2] / rgb["present"][0]   # imagined is cooler
    assert float(np.abs(rgb["memory"] - rgb["imagined"]).max()) > 3.0
    # present has no grade in its cache key: the key is what it was before the grades existed
    key = film._shot_key({"n": 1, "motion": "static", "seconds": 0.5, "layer": "present"}, {"image": img}, film.SHOT_FPS)
    assert out["present"].stem == key
