import hashlib
import json

from eav import choose_evidence as ce


def _png(d, name, gate=None, raw=None):
    p = d / f"{name}.png"
    p.write_bytes(b"png-" + name.encode())
    if gate is not None:
        (d / f"{name}.gate.json").write_text(json.dumps(gate), encoding="utf-8")
    if raw is not None:
        (d / f"{name}.gate.json").write_text(raw, encoding="utf-8")
    return p


def _mp4(d, name, motion=None, raw=None):
    p = d / f"{name}.mp4"
    p.write_bytes(b"mp4-" + name.encode())
    if motion is not None:
        (d / f"{name}.motion.json").write_text(json.dumps(motion), encoding="utf-8")
    if raw is not None:
        (d / f"{name}.motion.json").write_text(raw, encoding="utf-8")
    return p


def test_still_fail_when_gate_pass_false(tmp_path):
    p = _png(tmp_path, "a--c1", {"pass": False, "needs_review": False, "notes": ["extra finger"]})
    level, why = ce.still_level(p)
    assert level == "fail" and "extra finger" in why


def test_still_review_when_needs_review(tmp_path):
    p = _png(tmp_path, "a--c1", {"pass": True, "needs_review": True, "notes": ["odd lamp"]})
    level, why = ce.still_level(p)
    assert level == "review" and "odd lamp" in why
    # pass false WITH needs_review is advisory, not a certain fail
    p2 = _png(tmp_path, "a--c2", {"pass": False, "needs_review": True})
    assert ce.still_level(p2)[0] == "review"


def test_still_clean_pass_is_none(tmp_path):
    p = _png(tmp_path, "a--c1", {"pass": True, "needs_review": False})
    assert ce.still_level(p) == (None, None)


def test_missing_gate_json_is_none_when_ungated(tmp_path):
    p = _png(tmp_path, "a--c1")
    assert ce.still_level(p) == (None, None)
    m = _mp4(tmp_path, "x")
    assert ce.clip_level(m) == (None, None)


def test_unreadable_sidecar_is_review(tmp_path):
    p = _png(tmp_path, "a--c1", raw="{not json")
    assert ce.still_level(p)[0] == "review"
    p2 = _png(tmp_path, "a--c2", raw=json.dumps({"pass": "yes"}))
    assert ce.still_level(p2)[0] == "review"
    m = _mp4(tmp_path, "x", raw="[]")
    assert ce.clip_level(m)[0] == "review"
    m2 = _mp4(tmp_path, "y", raw="garbage")
    assert ce.clip_level(m2)[0] == "review"


def test_clip_level_single(tmp_path):
    assert ce.clip_level(_mp4(tmp_path, "a", {"pass": False, "needs_review": False, "notes": ["jump"]}))[0] == "fail"
    assert ce.clip_level(_mp4(tmp_path, "b", {"pass": True, "needs_review": True}))[0] == "review"
    assert ce.clip_level(_mp4(tmp_path, "c", {"pass": True, "needs_review": False})) == (None, None)


def test_clip_chain_level_is_worst_segment(tmp_path):
    s1 = _mp4(tmp_path, "X", {"pass": True, "needs_review": True})
    s2 = _mp4(tmp_path, "X-c1", {"pass": False, "needs_review": False})
    [cand] = ce.clip_candidates([[s1, s2]])
    assert cand.level == "fail" and cand.eligible is False
    assert cand.key == "X-c1" and cand.kind == "clip"
    assert cand.files == [s1, s2]
    assert cand.why and "X-c1" in cand.why
    # review beats clean, fail beats review regardless of order
    s3 = _mp4(tmp_path, "Y", {"pass": True, "needs_review": False})
    s4 = _mp4(tmp_path, "Y-c1", {"pass": True, "needs_review": True})
    [c2] = ce.clip_candidates([[s3, s4]])
    assert c2.level == "review" and c2.eligible is True


def test_ineligible_candidate_excluded_from_eligible_set(tmp_path):
    good = _png(tmp_path, "k--c1", {"pass": True, "needs_review": False})
    bad = _png(tmp_path, "k--c2", {"pass": False, "needs_review": False})
    warn = _png(tmp_path, "k--c3", {"pass": True, "needs_review": True})
    out = ce.stills_candidates({"k": {3: warn, 1: good, 2: bad}})
    assert [c.key for c in out["k"]] == ["1", "2", "3"]
    assert [c.eligible for c in out["k"]] == [True, False, True]
    assert [c.key for c in out["k"] if c.eligible] == ["1", "3"]
    assert all(c.kind == "still" for c in out["k"])


def test_sha256_maps_each_file(tmp_path):
    p = _png(tmp_path, "k--c1")
    [c] = ce.stills_candidates({"k": {1: p}})["k"]
    assert c.files == [p]
    assert c.sha256 == {str(p): hashlib.sha256(p.read_bytes()).hexdigest()}
    s1 = _mp4(tmp_path, "T")
    s2 = _mp4(tmp_path, "T-c1")
    [cc] = ce.clip_candidates([[s1, s2]])
    assert set(cc.sha256) == {str(s1), str(s2)}
    assert cc.sha256[str(s2)] == hashlib.sha256(s2.read_bytes()).hexdigest()


def test_clip_candidates_one_per_chain_in_order(tmp_path):
    a = _mp4(tmp_path, "X")
    b = _mp4(tmp_path, "X-t2")
    c = _mp4(tmp_path, "X-t2-c1")
    out = ce.clip_candidates([[a], [b, c]])
    assert [x.key for x in out] == ["X", "X-t2-c1"]
    assert out[0].level is None and out[0].why is None and out[0].eligible


def test_gated_missing_sidecar_is_review(tmp_path):
    p = _png(tmp_path, "k--c1")
    assert ce.still_level(p, gated=True) == ("review", "gate result missing")
    [c] = ce.stills_candidates({"k": {1: p}}, gated=True)["k"]
    assert c.level == "review" and c.eligible is True and c.why == "gate result missing"


def test_ungated_missing_sidecar_is_none(tmp_path):
    p = _png(tmp_path, "k--c1")
    assert ce.still_level(p, gated=False) == (None, None)
    [c] = ce.stills_candidates({"k": {1: p}}, gated=False)["k"]
    assert c.level is None


def test_gated_present_pass_is_none(tmp_path):
    p = _png(tmp_path, "k--c1", {"pass": True, "needs_review": False})
    assert ce.still_level(p, gated=True) == (None, None)
    [c] = ce.stills_candidates({"k": {1: p}}, gated=True)["k"]
    assert c.level is None


def test_stale_motion_sidecar_sha_mismatch_is_review(tmp_path):
    m = _mp4(tmp_path, "x", {"pass": True, "needs_review": False, "sha256": "0" * 64})
    level, why = ce.clip_level(m)
    assert level == "review" and "another clip" in why
    # even a recorded clean verdict of another clip must not hide behind pass=False either
    m2 = _mp4(tmp_path, "y", {"pass": False, "needs_review": False, "sha256": "f" * 64})
    assert ce.clip_level(m2)[0] == "review"


def test_matching_motion_sha_passes_through(tmp_path):
    m = _mp4(tmp_path, "x", {"pass": True, "needs_review": False})
    sha = hashlib.sha256(m.read_bytes()).hexdigest()
    (tmp_path / "x.motion.json").write_text(json.dumps({"pass": True, "needs_review": False, "sha256": sha}))
    assert ce.clip_level(m) == (None, None)
    (tmp_path / "x.motion.json").write_text(json.dumps({"pass": False, "needs_review": False, "sha256": sha}))
    assert ce.clip_level(m)[0] == "fail"
