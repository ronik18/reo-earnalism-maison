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


# --- the face gate and the identity gate (final fix wave, I1) ---------------------------------------------------
def _face(path, doc=None, raw=None, sha=True):
    side = path.with_name(path.stem + ".face.json")
    if raw is not None:
        side.write_text(raw, encoding="utf-8")
    else:
        side.write_text(json.dumps({**({"sha256": hashlib.sha256(path.read_bytes()).hexdigest()} if sha else {}),
                                    **doc}), encoding="utf-8")


def test_face_red_is_a_certain_fail(tmp_path):
    p = _png(tmp_path, "a--c1", {"pass": True, "needs_review": False, "notes": []})
    _face(p, {"pass": False, "needs_review": False, "notes": ["double pupil"]})
    level, why = ce.face_level(p)
    assert level == "fail" and "double pupil" in why
    [c] = ce.stills_candidates({"k": {1: p}})["k"]
    assert c.level == "fail" and c.eligible is False and "face gate" in c.why


def test_face_amber_needs_review_but_stays_eligible(tmp_path):
    p = _png(tmp_path, "a--c1", {"pass": True, "needs_review": False, "notes": []})
    _face(p, {"pass": True, "needs_review": True, "notes": ["pupil asymmetry"]})
    [c] = ce.stills_candidates({"k": {1: p}})["k"]
    assert c.level == "review" and c.eligible and "pupil asymmetry" in c.why


def test_face_green_missing_and_not_judged_say_nothing(tmp_path):
    p = _png(tmp_path, "a--c1", {"pass": True, "needs_review": False, "notes": []})
    assert ce.face_level(p) == (None, None)                                   # no face.json: no verdict to read
    _face(p, {"pass": True, "needs_review": False, "notes": [], "not_judged": True})
    assert ce.face_level(p) == (None, None)
    [c] = ce.stills_candidates({"k": {1: p}}, gated=True)["k"]
    assert c.level is None and c.eligible


def test_face_unreadable_or_not_a_verdict_is_review(tmp_path):
    p = _png(tmp_path, "a--c1")
    for raw in ("{not json", json.dumps({"pass": "yes"}), json.dumps([1])):
        _face(p, raw=raw)
        level, why = ce.face_level(p)
        assert level == "review" and "face.json" in why


def test_face_sidecar_of_another_file_is_review_even_when_red(tmp_path):
    p = _png(tmp_path, "a--c1")
    _face(p, {"pass": False, "needs_review": False, "sha256": "0" * 64}, sha=False)
    level, why = ce.face_level(p)
    assert level == "review" and "another" in why
    _face(p, {"pass": True, "needs_review": False, "sha256": "0" * 64}, sha=False)
    assert ce.face_level(p)[0] == "review"


def test_clip_chain_takes_the_worst_of_motion_and_face(tmp_path):
    a = _mp4(tmp_path, "t", {"pass": True, "needs_review": False})
    b = _mp4(tmp_path, "t-c1", {"pass": True, "needs_review": False})
    _face(b, {"pass": False, "needs_review": False, "notes": ["melted eye"]})
    [c] = ce.clip_candidates([[a, b]])
    assert c.level == "fail" and not c.eligible and "t-c1" in c.why and "melted eye" in c.why


def _identity_report(d, media_sha, verdict, reasons=()):
    doc = {"schema": "earnalism.audiovisual-identity.v1", "scene": "s1", "not_run": None, "characters": {
        "mother": {"anchor": {}, "shots": [{"shot": 1, "verdict": verdict, "reasons": list(reasons),
                                            "media": [{"key": "k", "kind": "still", "path": "x.png",
                                                       "sha256": media_sha}]}]}}}
    d.mkdir(parents=True, exist_ok=True)
    (d / "s1.json").write_text(json.dumps(doc), encoding="utf-8")


def test_identity_verdicts_are_read_by_media_sha(tmp_path):
    p1, p2, p3 = (_png(tmp_path, f"a--c{i}", {"pass": True, "needs_review": False, "notes": []}) for i in (1, 2, 3))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    idir = tmp_path / "qc" / "identity"
    _identity_report(idir, sha(p1), "fail", ["ear_ratio off vs anchor"])
    doc = json.loads((idir / "s1.json").read_text())
    for p, v in ((p2, "review"), (p3, "pass")):
        doc["characters"]["mother"]["shots"].append({"shot": 2, "verdict": v, "reasons": ["torso drift"],
                                                      "media": [{"key": "k", "sha256": sha(p)}]})
    (idir / "s1.json").write_text(json.dumps(doc))
    index = ce.identity_index(idir)
    c1, c2, c3 = ce.stills_candidates({"k": {1: p1, 2: p2, 3: p3}}, identity=index)["k"]
    assert c1.level == "fail" and not c1.eligible and "identity gate" in c1.why and "mother" in c1.why
    assert c2.level == "review" and c2.eligible and "torso drift" in c2.why
    assert c3.level is None and c3.eligible


def test_identity_dir_absent_or_unreadable_says_nothing(tmp_path):
    assert ce.identity_index(tmp_path / "nowhere") == {}
    d = tmp_path / "qc" / "identity"
    d.mkdir(parents=True)
    (d / "bad.json").write_text("{nope")
    (d / "other.json").write_text(json.dumps({"schema": "something-else"}))
    assert ce.identity_index(d) == {}
    p = _png(tmp_path, "a--c1")
    assert ce.stills_candidates({"k": {1: p}}, identity=ce.identity_index(d))["k"][0].level is None


def test_identity_applies_to_clip_segments(tmp_path):
    a = _mp4(tmp_path, "t")
    idir = tmp_path / "qc" / "identity"
    _identity_report(idir, hashlib.sha256(a.read_bytes()).hexdigest(), "review", ["no face found"])
    [c] = ce.clip_candidates([[a]], identity=ce.identity_index(idir))
    assert c.level == "review" and "no face found" in c.why and c.eligible


# --- face verdicts the film pipeline writes under qc/faces/<scene>/<key>.face.json (P2) -------------------------
def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _qc_face(faces, scene, key, media_sha, doc=None, raw=None):
    d = faces / scene if scene else faces
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{key}.face.json"
    out.write_text(raw if raw is not None else json.dumps({"sha256": media_sha, **doc}), encoding="utf-8")
    return out


RED = {"pass": False, "needs_review": False, "notes": ["double pupil"]}
AMBER = {"pass": True, "needs_review": True, "notes": ["pupil asymmetry"]}


def test_face_index_red_verdict_elsewhere_makes_the_still_ineligible(tmp_path):
    p = _png(tmp_path, "a--c1")
    faces = tmp_path / "qc" / "faces"
    _qc_face(faces, "s1", "s1-1", _sha(p), RED)
    assert not p.with_name("a--c1.face.json").exists()                          # nothing beside the file
    index = ce.face_index(faces)
    assert [lv for lv, _ in index[_sha(p)]] == ["fail"] and "double pupil" in index[_sha(p)][0][1]
    [c] = ce.stills_candidates({"k": {1: p}}, faces=index)["k"]
    assert c.level == "fail" and c.eligible is False and "double pupil" in c.why and "s1-1.face.json" in c.why
    assert ce.stills_candidates({"k": {1: p}})["k"][0].level is None             # without the index: unchanged


def test_face_index_needs_review_gives_review_and_clean_says_nothing(tmp_path):
    a, b = _png(tmp_path, "a--c1"), _png(tmp_path, "a--c2")
    faces = tmp_path / "qc" / "faces"
    _qc_face(faces, "s1", "s1-1", _sha(a), AMBER)
    _qc_face(faces, "s1", "s1-2", _sha(b), {"pass": True, "needs_review": False, "notes": []})
    index = ce.face_index(faces)
    assert _sha(b) not in index
    c1, c2 = ce.stills_candidates({"k": {1: a, 2: b}}, faces=index)["k"]
    assert c1.level == "review" and c1.eligible and "pupil asymmetry" in c1.why
    assert c2.level is None and c2.eligible


def test_face_index_verdict_of_another_file_does_not_touch_this_candidate(tmp_path):
    a, b = _png(tmp_path, "a--c1"), _png(tmp_path, "a--c2")
    faces = tmp_path / "qc" / "faces"
    _qc_face(faces, "s1", "s1-2", _sha(b), RED)
    c1, c2 = ce.stills_candidates({"k": {1: a, 2: b}}, faces=ce.face_index(faces))["k"]
    assert c1.level is None and c1.eligible
    assert c2.level == "fail" and not c2.eligible


def test_face_index_unreadable_or_shaless_files_mark_nothing_and_do_not_crash(tmp_path):
    a = _png(tmp_path, "a--c1")
    faces = tmp_path / "qc" / "faces"
    _qc_face(faces, "s1", "bad", None, raw="{not json")
    _qc_face(faces, "s1", "list", None, raw="[1]")
    _qc_face(faces, "s1", "nosha", None, raw=json.dumps(RED))                   # a red verdict with no sha256
    _qc_face(faces, "s1", "numsha", None, raw=json.dumps({**RED, "sha256": 7}))
    (faces / "s2").mkdir()
    (faces / "s2" / "empty.face.json").write_bytes(b"")
    index = ce.face_index(faces)
    assert index == {}
    assert ce.face_index(tmp_path / "nowhere") == {} and ce.face_index(None) == {}
    [c] = ce.stills_candidates({"k": {1: a}}, faces=index)["k"]
    assert c.level is None and c.eligible


def test_face_index_reads_files_directly_in_the_folder_too(tmp_path):
    a = _png(tmp_path, "a--c1")
    faces = tmp_path / "qc" / "faces"
    _qc_face(faces, None, "loose", _sha(a), RED)
    assert ce.stills_candidates({"k": {1: a}}, faces=ce.face_index(faces))["k"][0].level == "fail"


def test_face_index_red_segment_excludes_the_clip_chain(tmp_path):
    a = _mp4(tmp_path, "t", {"pass": True, "needs_review": False})
    b = _mp4(tmp_path, "t-c1", {"pass": True, "needs_review": False})
    other = _mp4(tmp_path, "u")
    faces = tmp_path / "qc" / "faces"
    _qc_face(faces, "s1", "s1-1-c1", _sha(b), RED)
    index = ce.face_index(faces)
    bad, fine = ce.clip_candidates([[a, b], [other]], faces=index)
    assert bad.level == "fail" and not bad.eligible and "t-c1" in bad.why and "double pupil" in bad.why
    assert fine.level is None and fine.eligible


def test_worst_of_beside_file_index_and_identity_wins(tmp_path):
    p1, p2, p3 = (_png(tmp_path, f"a--c{i}", {"pass": True, "needs_review": False, "notes": []}) for i in (1, 2, 3))
    faces = tmp_path / "qc" / "faces"
    _face(p1, AMBER)                                                           # beside: review ...
    _qc_face(faces, "s1", "x1", _sha(p1), RED)                                 # ... index: fail
    _qc_face(faces, "s1", "x2", _sha(p2), AMBER)                               # index: review ...
    _identity_report(tmp_path / "qc" / "identity", _sha(p2), "fail", ["ear_ratio off"])   # ... identity: fail
    _face(p3, RED)                                                             # beside: fail ...
    _qc_face(faces, "s1", "x3", _sha(p3), AMBER)                               # ... index: review
    c1, c2, c3 = ce.stills_candidates({"k": {1: p1, 2: p2, 3: p3}}, faces=ce.face_index(faces),
                                      identity=ce.identity_index(tmp_path / "qc" / "identity"))["k"]
    assert (c1.level, c2.level, c3.level) == ("fail", "fail", "fail")
    assert "double pupil" in c1.why and "identity gate" in c2.why and "face gate failed" in c3.why
