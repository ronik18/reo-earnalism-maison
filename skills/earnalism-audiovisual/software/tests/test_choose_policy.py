"""The pick-judge policy file (eav.choose-policy/1) and its loader."""
import copy
import json

import pytest

from eav import choose_policy as cp

DIMS = ("composition", "anatomy", "period", "identity", "motion", "story")


def _doc():
    return copy.deepcopy(cp.load_policy())


def _write(tmp_path, doc):
    p = tmp_path / "policy.json"
    p.write_text(json.dumps(doc), "utf-8")
    return p


def test_default_policy_loads_version_1():
    pol = cp.load_policy()
    assert pol["schema"] == cp.POLICY_SCHEMA == "eav.choose-policy/1"
    assert pol["version"] == 1
    assert tuple(pol["weights"]) == DIMS
    assert pol["margin"] == 0.4 and pol["min_dimension"] == 2 and pol["min_reviewers"] == 2
    assert pol["evidence_below"] == 3
    assert pol["bounds"]["margin"] == [0.2, 1.0]


def test_weights_sum_to_one_for_still_and_clip():
    pol = cp.load_policy()
    clip, still = cp.weights_for(pol, "clip"), cp.weights_for(pol, "still")
    assert "motion" not in still and "motion" in clip
    assert sum(clip.values()) == pytest.approx(1.0)
    assert sum(still.values()) == pytest.approx(1.0)
    assert still["anatomy"] == pytest.approx(0.25 / 0.90)
    with pytest.raises(ValueError, match="kind"):
        cp.weights_for(pol, "audio")


def test_out_of_bounds_margin_rejected(tmp_path):
    doc = _doc()
    doc["margin"] = 1.5
    with pytest.raises(ValueError, match=r"margin: 1\.5 is outside its bounds \[0\.2, 1\.0\]"):
        cp.load_policy(_write(tmp_path, doc))


def test_missing_key_and_bad_weight_sum_and_weight_bound(tmp_path):
    doc = _doc()
    del doc["min_reviewers"]
    with pytest.raises(ValueError, match="min_reviewers: missing"):
        cp.load_policy(_write(tmp_path, doc))
    doc = _doc()
    doc["weights"]["story"] = 0.20
    with pytest.raises(ValueError, match=r"weights: must sum to 1\.0"):
        cp.load_policy(_write(tmp_path, doc))
    doc = _doc()
    doc["weights"]["composition"], doc["weights"]["anatomy"] = 0.45, 0.0
    with pytest.raises(ValueError, match=r"weights\.composition: 0\.45 is outside its bounds"):
        cp.load_policy(_write(tmp_path, doc))
    doc = _doc()
    doc["min_dimension"] = 4
    with pytest.raises(ValueError, match=r"min_dimension: 4 is outside its bounds \[2, 3\]"):
        cp.load_policy(_write(tmp_path, doc))


# --- the hard limits (final fix wave, I3) ---------------------------------------------------------------------
@pytest.mark.parametrize("n", [1, 0, 1.5])
def test_min_reviewers_under_two_is_refused(tmp_path, n):
    doc = _doc()
    doc["min_reviewers"] = n
    with pytest.raises(ValueError, match="min_reviewers: must be a whole number of at least 2"):
        cp.load_policy(_write(tmp_path, doc))
    with pytest.raises(ValueError, match="min_reviewers: must be a whole number of at least 2"):
        cp.save_policy(doc, tmp_path / "out.json")
    assert not (tmp_path / "out.json").exists()


@pytest.mark.parametrize("key,wide", [("margin", [0.1, 1.0]), ("margin", [0.2, 1.5]), ("min_dimension", [1, 3]),
                                      ("min_dimension", [2, 4]), ("weight", [0.01, 0.40]), ("weight", [0.05, 0.60])])
def test_a_file_cannot_widen_the_pinned_bounds(tmp_path, key, wide):
    doc = _doc()
    doc["bounds"][key] = wide
    with pytest.raises(ValueError, match=rf"bounds\.{key}: .* is wider than the pinned limits"):
        cp.load_policy(_write(tmp_path, doc))


def test_a_file_may_narrow_the_pinned_bounds(tmp_path):
    doc = _doc()
    doc["bounds"]["margin"] = [0.3, 0.8]
    assert cp.load_policy(_write(tmp_path, doc))["bounds"]["margin"] == [0.3, 0.8]
    doc["margin"] = 0.9                                         # inside the pinned limits, outside the narrowed ones
    with pytest.raises(ValueError, match=r"margin: 0\.9 is outside its bounds \[0\.3, 0\.8\]"):
        cp.load_policy(_write(tmp_path, doc))


# --- a hand-edited file: NaN / Infinity and an evidence_below outside the scale ----------------------------------------
def _field(doc, path, value):
    node = doc
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = value


@pytest.mark.parametrize("path", [("margin",), ("min_dimension",), ("min_reviewers",), ("evidence_below",),
                                  ("weights", "story"), ("scale",), ("bounds", "margin"), ("bounds", "weight")])
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_nan_and_infinity_are_refused_by_field(tmp_path, path, bad):
    doc = _doc()
    _field(doc, path, [0, bad] if path[0] in ("scale", "bounds") else bad)
    p = tmp_path / "policy.json"
    p.write_text(json.dumps(doc), "utf-8")           # json.dumps writes NaN / Infinity, which json.loads reads back
    name = ".".join(path)
    with pytest.raises(ValueError, match=rf"{name}: must be a finite number"):
        cp.load_policy(p)
    with pytest.raises(ValueError, match=rf"{name}: must be a finite number"):
        cp.save_policy(doc, tmp_path / "out.json")
    assert not (tmp_path / "out.json").exists()


@pytest.mark.parametrize("value", [-1, 5, 4.5])
def test_evidence_below_outside_the_scale_is_refused(tmp_path, value):
    doc = _doc()
    doc["evidence_below"] = value
    with pytest.raises(ValueError, match=r"evidence_below: .* is outside the scale \[0, 4\]"):
        cp.load_policy(_write(tmp_path, doc))


@pytest.mark.parametrize("value", [0, 3, 4])
def test_evidence_below_inside_the_scale_loads(tmp_path, value):
    doc = _doc()
    doc["evidence_below"] = value
    assert cp.load_policy(_write(tmp_path, doc))["evidence_below"] == value
