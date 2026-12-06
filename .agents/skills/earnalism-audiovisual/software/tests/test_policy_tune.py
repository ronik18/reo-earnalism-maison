"""Bounded tuning of the pick-judge policy (eav.policy_tune): proposals from the learning ledger, accepted only on a
backtest that does not get worse, always inside the hard bounds pinned in code."""
import copy
import json

import pytest

from eav import choose_policy, policy_tune as pt

DIMS = ("composition", "anatomy", "period", "identity", "motion", "story")


def _policy():
    return copy.deepcopy(choose_policy.load_policy())


def _row(n, *, overruled=False, rework=False, scores=None, status="observed", superseded=False, scope="stills-j/s1",
         version=1):
    return {"scope": scope, "key": f"s1-{n}", "decided_at": f"2026-12-0{n % 9 + 1}T00:00:00+00:00",
            "overruled": overruled, "rework": rework,
            "scores": {d: 3.5 for d in DIMS} if scores is None else scores,
            "winner": 1, "policy_version": version, "overall": 3.4, "status": status, "defects": [],
            "superseded": superseded, "observed_at": "2026-12-06T00:00:00+00:00"}


def _overruled_rows(n=4, version=1):
    return [_row(i, overruled=True, rework=True, version=version) for i in range(1, n + 1)]


def _in_hard(policy):
    assert pt.HARD_BOUNDS["margin"][0] <= policy["margin"] <= pt.HARD_BOUNDS["margin"][1]
    assert pt.HARD_BOUNDS["min_dimension"][0] <= policy["min_dimension"] <= pt.HARD_BOUNDS["min_dimension"][1]
    for w in policy["weights"].values():
        assert pt.HARD_BOUNDS["weight"][0] - 1e-9 <= w <= pt.HARD_BOUNDS["weight"][1] + 1e-9
    assert abs(sum(policy["weights"].values()) - 1.0) < 1e-6
    assert policy["min_reviewers"] >= 2


def test_proposal_stays_inside_bounds():
    # an edited file that widens its own bounds and sits at the top: nothing proposed may leave the pinned bounds
    pol = _policy()
    pol["bounds"] = {"margin": [0.0, 5.0], "min_dimension": [0, 9], "weight": [0.0, 1.0]}
    pol["margin"] = 0.85
    pol["min_dimension"] = 3
    rows = _overruled_rows(6)
    changes = pt.propose(rows, pol)
    assert changes
    for c in changes:
        assert set(c) == {"field", "old", "new", "why"} and c["why"]
    margin = [c for c in changes if c["field"] == "margin"]
    assert margin and margin[0]["new"] == pytest.approx(0.95)
    assert not [c for c in changes if c["field"] == "min_dimension"]       # already at the pinned top
    # evidence from v1 is spent once v2 is accepted: nothing more from the same rows, never past the pinned bounds
    cur = pt.accept(margin[0], pol, 0.5, 0.5)
    _in_hard(cur)
    assert cur["bounds"]["margin"][1] <= 1.0 and cur["bounds"]["weight"][1] <= 0.40
    assert pt.propose(rows, cur) == []
    # fresh rows stamped with the new version propose again, up to the pinned top and no further
    fresh = _overruled_rows(6, version=2)
    again = pt.propose(fresh, cur)
    assert [c["field"] for c in again] == ["margin"] and again[0]["new"] == 1.0
    cur = pt.accept(again[0], cur, 0.5, 0.5)
    assert cur["version"] == 3 and cur["margin"] == 1.0
    assert pt.propose(_overruled_rows(6, version=3), cur) == []
    # weight shift at a bound: story at 0.35 gains to 0.40 and stops, inside [0.05, 0.40], sum stays 1
    scored = []
    for i in range(1, 7):
        low = i <= 3
        scored.append(_row(i, rework=low, scores={**{d: 3.5 for d in DIMS}, "story": 1.0 if low else 3.5}))
    pol2 = _policy()
    pol2["weights"] = {"composition": 0.15, "anatomy": 0.20, "period": 0.15, "identity": 0.10, "motion": 0.05,
                       "story": 0.35}
    wch = [c for c in pt.propose(scored, pol2) if c["field"] == "weights"]
    assert wch and wch[0]["new"]["story"] == pytest.approx(0.40)
    for c in wch:
        assert all(0.05 - 1e-9 <= w <= 0.40 + 1e-9 for w in c["new"].values())
        assert abs(sum(c["new"].values()) - 1.0) < 1e-6
    cur = pt.accept(wch[0], pol2, 0.5, 0.5)
    _in_hard(cur)
    assert [c for c in pt.propose([_row(i, rework=i <= 3, version=2, scores={**{d: 3.5 for d in DIMS},
            "story": 1.0 if i <= 3 else 3.5}) for i in range(1, 7)], cur) if c["field"] == "weights"] == []


def test_weights_off_a_two_decimal_grid_still_tune():
    rows = []
    for i in range(1, 7):
        low = i <= 3
        rows.append(_row(i, rework=low, scores={**{d: 3.5 for d in DIMS}, "story": 1.0 if low else 3.5}))
    pol = _policy()
    pol["weights"] = {"composition": 0.123456, "anatomy": 0.226544, "period": 0.2, "identity": 0.15, "motion": 0.1,
                      "story": 0.2}
    ch = [c for c in pt.propose(rows, pol) if c["field"] == "weights"]
    assert ch and abs(sum(ch[0]["new"].values()) - 1.0) < 1e-6
    assert pt.accept(ch[0], pol, 0.5, 0.5)["version"] == 2


def test_rows_of_another_policy_version_are_history():
    pol = _policy()
    assert pt.propose(_overruled_rows(6, version=2), pol) == []            # decided under a policy not being tuned
    bad = _overruled_rows(6)
    for r, v in zip(bad, (None, "1", True, 1.0, 0, "x")):
        r["policy_version"] = v
    assert pt.propose(bad, pol) == []
    for r in bad:
        del r["policy_version"]
    assert pt.propose(bad, pol) == []
    assert pt.propose(_overruled_rows(2, version=1), pol)


def test_policy_without_a_whole_version_is_refused():
    for v in (None, 1.5, True, "1", 0):
        pol = _policy()
        pol["version"] = v
        with pytest.raises(pt.TuningRefused, match="version"):
            pt.propose(_overruled_rows(), pol)
        with pytest.raises(pt.TuningRefused, match="version"):
            pt.accept({"field": "margin", "old": 0.4, "new": 0.5, "why": "x"}, pol, 0.5, 0.9)
    pol = _policy()
    del pol["version"]
    with pytest.raises(pt.TuningRefused, match="version"):
        pt.propose(_overruled_rows(), pol)


def test_accept_takes_one_step_at_a_time():
    pol = _policy()
    for bad in ({"field": "margin", "old": 0.4, "new": 1.0, "why": "x"},
                {"field": "margin", "old": 0.4, "new": 0.51, "why": "x"}):
        with pytest.raises(pt.TuningRefused, match="step"):
            pt.accept(bad, pol, 0.5, 0.9)
    w = dict(pol["weights"])
    for new in ({**w, "anatomy": 0.35, "composition": 0.10},                                   # 0.10 from one to one
                {**w, "anatomy": 0.35, "composition": 0.15, "identity": 0.10}):                # two sources
        assert abs(sum(new.values()) - 1.0) < 1e-9
        with pytest.raises(pt.TuningRefused, match="one step"):
            pt.accept({"field": "weights", "old": w, "new": new, "why": "x"}, pol, 0.5, 0.9)
    small = {**w, "anatomy": 0.28, "composition": 0.17}                                         # a smaller step is allowed
    assert pt.accept({"field": "weights", "old": w, "new": small, "why": "x"}, pol, 0.5, 0.9)["version"] == 2
    pol4 = _policy()
    pol4["min_dimension"] = 2
    pol4["bounds"]["min_dimension"] = [2, 3]
    assert pt.accept({"field": "min_dimension", "old": 2, "new": 3, "why": "x"}, pol4, 0.5, 0.9)["min_dimension"] == 3


def test_proposal_widens_weight_toward_predictive_dimension():
    rows = []
    for i in range(1, 7):
        low = i <= 3
        rows.append(_row(i, rework=low, scores={**{d: 3.5 for d in DIMS}, "story": 1.0 if low else 3.5}))
    pol = _policy()
    ch = [c for c in pt.propose(rows, pol) if c["field"] == "weights"]
    assert len(ch) == 1
    assert ch[0]["new"]["story"] > pol["weights"]["story"]
    assert abs(sum(ch[0]["new"].values()) - 1.0) < 1e-6


def test_worse_backtest_refuses():
    pol = _policy()
    ch = pt.propose(_overruled_rows(), pol)[0]
    with pytest.raises(pt.TuningRefused, match="backtest"):
        pt.accept(ch, pol, 0.8, 0.79)
    with pytest.raises(pt.TuningRefused):
        pt.accept(ch, pol, 0.8, float("nan"))
    with pytest.raises(pt.TuningRefused):
        pt.accept(ch, pol, "0.8", 0.9)
    pt.accept(ch, pol, 0.8, 0.8)          # not worse is accepted


def test_accept_refuses_a_change_outside_the_bounds():
    pol = _policy()
    pol["bounds"] = {"margin": [0.0, 5.0], "min_dimension": [0, 9], "weight": [0.0, 1.0]}
    for bad in ({"field": "margin", "old": 0.4, "new": 1.5, "why": "x"},
                {"field": "min_dimension", "old": 2, "new": 4, "why": "x"},
                {"field": "weights", "old": pol["weights"], "why": "x",
                 "new": {**pol["weights"], "anatomy": 0.5, "composition": -0.05}}):
        with pytest.raises(pt.TuningRefused):
            pt.accept(bad, pol, 0.5, 0.9)


def test_accept_refuses_stale_unknown_and_loosening_changes():
    pol = _policy()
    for bad in ({"field": "margin", "old": 0.3, "new": 0.5, "why": "x"},          # old does not match the policy
                {"field": "margin", "old": 0.4, "new": 0.3, "why": "x"},          # loosens
                {"field": "min_dimension", "old": 2, "new": 2.5, "why": "x"},     # not whole
                {"field": "min_reviewers", "old": 2, "new": 1, "why": "x"},
                {"field": "scale", "old": [0, 4], "new": [0, 5], "why": "x"},
                {"field": "margin", "old": 0.4, "new": 0.5},                      # no why
                "margin"):
        with pytest.raises(pt.TuningRefused):
            pt.accept(bad, pol, 0.5, 0.9)
    pol3 = _policy()
    pol3["min_dimension"] = 3
    with pytest.raises(pt.TuningRefused):
        pt.accept({"field": "min_dimension", "old": 3, "new": 2, "why": "x"}, pol3, 0.5, 0.9)


def test_min_reviewers_floor():
    pol = _policy()
    pol["min_reviewers"] = 1
    with pytest.raises(pt.TuningRefused, match="min_reviewers"):
        pt.propose(_overruled_rows(), pol)
    with pytest.raises(pt.TuningRefused, match="min_reviewers"):
        pt.accept({"field": "margin", "old": 0.4, "new": 0.5, "why": "x"}, pol, 0.5, 0.9)
    good = _policy()
    assert pt.accept({"field": "margin", "old": 0.4, "new": 0.5, "why": "x"}, good, 0.5, 0.9)["min_reviewers"] == 2
    assert pt.MIN_REVIEWERS_FLOOR == 2


def test_accept_increments_version():
    pol = _policy()
    before = copy.deepcopy(pol)
    ch = pt.propose(_overruled_rows(), pol)[0]
    new = pt.accept(ch, pol, 0.6, 0.7)
    assert pol == before                                   # the input is not touched
    assert new["version"] == pol["version"] + 1 == 2
    assert new[ch["field"]] == ch["new"]
    assert new["schema"] == choose_policy.POLICY_SCHEMA
    for k in ("weights", "min_dimension", "margin", "min_reviewers", "evidence_below", "scale", "bounds"):
        if k != ch["field"]:
            assert new[k] == (pol["bounds"] if k == "bounds" else pol[k])
    choose_policy._validate(new, "tuned")                  # the loader's own validation passes
    assert pt.propose(_overruled_rows(), new) == []       # v1 evidence is spent
    again = pt.accept(pt.propose(_overruled_rows(version=2), new)[0], new, 0.7, 0.7)
    assert again["version"] == 3


def test_accept_writes_no_file_and_the_tooling_row_has_decide_shape(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    pol = _policy()
    ch = pt.propose(_overruled_rows(), pol)[0]
    new = pt.accept(ch, pol, 0.6, 0.7)
    assert list(tmp_path.iterdir()) == []
    row = pt.tooling_row(ch, pol, new, 0.6, 0.7, at="2026-12-06T10:00:00+00:00")
    assert row["kind"] == "tooling" and row["at"] == "2026-12-06T10:00:00+00:00"
    assert "version 1" in row["what"] and "version 2" in row["what"] and ch["field"] in row["what"]
    assert "0.6" in row["evidence"] and "0.7" in row["evidence"]
    assert row["authority"]
    json.dumps(row)


def test_overrule_never_loosens_thresholds():
    # any mix of rows with owner overrules: no proposal lowers margin or min_dimension, and overrules raise them
    for margin, mind in ((0.4, 2), (0.2, 2), (0.6, 3), (1.0, 3)):
        pol = _policy()
        pol["margin"], pol["min_dimension"] = margin, mind
        for rows in (_overruled_rows(1), _overruled_rows(2), _overruled_rows(8),
                     _overruled_rows(3) + [_row(i) for i in range(10, 20)]):
            for c in pt.propose(rows, pol):
                if c["field"] in ("margin", "min_dimension"):
                    assert c["new"] > c["old"] == pol[c["field"]]
    pol = _policy()
    by = {c["field"]: c for c in pt.propose(_overruled_rows(3), pol)}
    assert by["margin"]["new"] == pytest.approx(0.5)
    assert by["min_dimension"]["new"] == 3
    # a clean history with no overrule and no rework proposes no threshold change at all
    clean = [_row(i) for i in range(1, 8)]
    assert not [c for c in pt.propose(clean, pol) if c["field"] in ("margin", "min_dimension")]


def test_propose_ignores_superseded_pending_and_old_rows():
    pol = _policy()
    ignored = [_row(i, overruled=True, rework=True, superseded=True) for i in range(1, 5)]
    ignored += [_row(i, overruled=True, rework=True, status="pending", scope="stills-k/s2") for i in range(1, 5)]
    assert pt.propose(ignored, pol) == []
    # only the newest line of a decision counts: a pending line then an observed one
    pend = _row(1, status="pending")
    obs = dict(_row(1, overruled=True, rework=True))
    assert [c["field"] for c in pt.propose([pend, obs], pol)].count("margin") == 1
    assert pt.propose([obs, pend], pol) == []              # the newest line is pending: not judged
    assert pt.propose([], pol) == [] and pt.propose([{"x": 1}, "junk", None], pol) == []
