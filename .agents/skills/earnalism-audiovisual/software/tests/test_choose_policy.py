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
    with pytest.raises(ValueError, match="margin"):
        cp.load_policy(_write(tmp_path, doc))


def test_missing_key_and_bad_weight_sum_and_weight_bound(tmp_path):
    doc = _doc()
    del doc["min_reviewers"]
    with pytest.raises(ValueError, match="min_reviewers"):
        cp.load_policy(_write(tmp_path, doc))
    doc = _doc()
    doc["weights"]["story"] = 0.20
    with pytest.raises(ValueError, match="weights"):
        cp.load_policy(_write(tmp_path, doc))
    doc = _doc()
    doc["weights"]["composition"], doc["weights"]["anatomy"] = 0.45, 0.0
    with pytest.raises(ValueError, match="weights"):
        cp.load_policy(_write(tmp_path, doc))
    doc = _doc()
    doc["min_dimension"] = 4
    with pytest.raises(ValueError, match="min_dimension"):
        cp.load_policy(_write(tmp_path, doc))
