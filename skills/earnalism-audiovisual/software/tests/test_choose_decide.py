import json
from pathlib import Path

import pytest

from eav import choose_decide as cd
from eav import choose_policy
from eav.choose_evidence import Candidate

POLICY = choose_policy.load_policy()
SHA = "f" * 64
STILL_DIMS = ("composition", "anatomy", "period", "identity", "story")
ALL_DIMS = STILL_DIMS + ("motion",)


def request(labels=("A", "B", "C"), kind="still"):
    return {"schema": "eav.choose-request/1", "scope": "job-1", "kind": kind, "rubric": {},
            "labels": list(labels), "sheets": {}, "context": {}, "scale": [0, 4], "evidence_below": 3,
            "request_sha256": SHA}


def cand(key, eligible=True, kind="still", level=None):
    level = level or (None if eligible else "fail")
    return Candidate(key=key, label_hint=f"j--c{key}", files=[Path(f"{key}.png")], sha256={},
                     level=level, why=None if level is None else ("gate fail" if level == "fail" else "gate soft hands"),
                     eligible=eligible, kind=kind)


def review(reviewer="r1", role="critic", winner="A", scores=None, kind="still", **over):
    """scores: {label: int | (base, {dim: int})}; evidence is filled in for every score under 3."""
    dims = STILL_DIMS if kind == "still" else ALL_DIMS
    scores = scores or {"A": 4, "B": 2}
    full, ev = {}, {}
    for label, s in scores.items():
        base, over_ = s if isinstance(s, tuple) else (s, {})
        full[label] = {d: over_.get(d, base) for d in dims}
        low = {d: f"{d} problem in {label}" for d, v in full[label].items() if v < 3}
        if low:
            ev[label] = low
    doc = {"schema": cd.REVIEW_SCHEMA, "scope": "job-1", "request_sha256": SHA, "reviewer": reviewer, "role": role,
           "scores": full, "evidence": ev, "winner": winner, "runner_up_wins_if": "if the hands were fixed"}
    doc.update(over)
    return doc


LABELS = {"A": "k1", "B": "k2"}
CANDS = [cand("k1"), cand("k2")]


def test_clear_winner_two_reviewers_is_pick():
    adv = review("adv", role="devils_advocate", winner="B")
    d = cd.decide(CANDS, [review("r1"), review("r2"), adv], LABELS, POLICY, "still")
    assert d.status == "pick" and d.winner == "k1"
    assert d.scores == {"k1": 4.0, "k2": 2.0}
    assert d.margin == 2.0
    assert d.reasons == ["devil's advocate adv (winner B): if the hands were fixed"]


def test_single_reviewer_is_needs_owner():
    d = cd.decide(CANDS, [review("r1")], LABELS, POLICY, "still")
    assert d.status == "needs_owner" and d.winner is None
    assert any("reviewer" in r for r in d.reasons)


def test_reviewers_disagree_is_needs_owner():
    d = cd.decide(CANDS, [review("r1", winner="A"), review("r2", winner="B")], LABELS, POLICY, "still")
    assert d.status == "needs_owner"
    assert any("disagree" in r for r in d.reasons)


def test_margin_too_small_is_needs_owner():
    scores_b = {"A": (3, {"composition": 4}), "B": 3}  # A leads by 0.2222 only
    d = cd.decide(CANDS, [review("r1", scores=scores_b), review("r2", scores=scores_b)], LABELS, POLICY, "still")
    assert d.status == "needs_owner" and d.margin is not None and d.margin < POLICY["margin"]
    assert any("margin" in r for r in d.reasons)


def test_low_dimension_blocks_pick():
    scores = {"A": (4, {"anatomy": 1}), "B": 2}
    rs = [review("r1", scores=scores), review("r2", scores=scores)]
    d = cd.decide(CANDS, rs, LABELS, POLICY, "still")
    assert d.scores["k1"] > d.scores["k2"] + POLICY["margin"]
    assert d.status == "needs_owner" and d.winner is None
    assert any("anatomy" in r and "min_dimension" in r for r in d.reasons)


def test_one_critic_below_min_dimension_blocks_pick_even_if_mean_is_fine():
    r1 = review("r1", scores={"A": (4, {"anatomy": 0}), "B": 2})
    r2 = review("r2", scores={"A": 4, "B": 2})
    d = cd.decide(CANDS, [r1, r2], LABELS, POLICY, "still")
    assert d.status == "needs_owner" and d.winner is None
    joined = " ".join(d.reasons)
    assert "r1" in joined and "anatomy" in joined and "0" in joined and "anatomy problem in A" in joined
    assert "r2" not in joined


def test_all_certain_fail_is_no_pick_redo():
    d = cd.decide([cand("k1", False), cand("k2", False)], [], {}, POLICY, "still")
    assert d.status == "no_pick_redo" and d.winner is None and d.margin is None
    assert d.reasons


def test_single_take_is_only_eligible():
    d = cd.decide([cand("k1"), cand("k2", False)], [], {"A": "k1"}, POLICY, "still")
    assert d.status == "only_eligible" and d.winner == "k1" and d.margin is None
    assert d.reasons
    d = cd.decide([cand("solo")], [], {}, POLICY, "still")
    assert d.status == "only_eligible" and d.winner == "solo"


def test_certain_fail_never_wins_even_if_scored_highest():
    cands = [cand("k1"), cand("k2"), cand("k3", eligible=False)]
    labels = {"A": "k1", "B": "k2", "C": "k3"}
    scores = {"A": 3, "B": 2, "C": 4}
    # reviewers name the certain-fail as winner: never a pick, never that winner
    rs = [review("r1", scores=scores, winner="C"), review("r2", scores=scores, winner="C")]
    d = cd.decide(cands, rs, labels, POLICY, "still")
    assert d.status == "needs_owner" and d.winner is None
    assert "k3" not in d.scores
    # reviewers name an eligible winner: the certain-fail is ignored in the scores
    rs = [review("r1", scores=scores, winner="A"), review("r2", scores=scores, winner="A"),
          review("adv", role="devils_advocate", scores=scores, winner="C")]
    d = cd.decide(cands, rs, labels, POLICY, "still")
    assert d.winner != "k3" and "k3" not in d.scores
    assert d.status == "pick" and d.winner == "k1"


def test_devils_advocate_may_differ_and_is_recorded():
    rs = [review("r1"), review("r2"),
          review("da", role="devils_advocate", winner="B", scores={"A": 2, "B": 4})]
    d = cd.decide(CANDS, rs, LABELS, POLICY, "still")
    assert d.status == "pick" and d.winner == "k1"
    assert d.scores == {"k1": 4.0, "k2": 2.0}  # the advocate's scores do not enter the mean
    assert len(d.reasons) == 1 and "if the hands were fixed" in d.reasons[0] and "da" in d.reasons[0]


def test_agreeing_advocate_note_is_still_recorded():
    rs = [review("r1"), review("r2"), review("da", role="devils_advocate", winner="A")]
    d = cd.decide(CANDS, rs, LABELS, POLICY, "still")
    assert d.status == "pick"
    assert len(d.reasons) == 1 and "if the hands were fixed" in d.reasons[0]


def test_advocate_low_score_for_leader_blocks_pick():
    rs = [review("r1"), review("r2"),
          review("da", role="devils_advocate", winner="B", scores={"A": (4, {"anatomy": 1}), "B": 4})]
    d = cd.decide(CANDS, rs, LABELS, POLICY, "still")
    assert d.status == "needs_owner" and d.winner is None
    joined = " ".join(d.reasons)
    assert "da" in joined and "anatomy" in joined and "1" in joined and "anatomy problem in A" in joined
    assert "if the hands were fixed" in joined


def test_devils_advocate_does_not_count_toward_quorum():
    rs = [review("r1"), review("da", role="devils_advocate", winner="B", scores={"A": 2, "B": 4})]
    d = cd.decide(CANDS, rs, LABELS, POLICY, "still")
    assert d.status == "needs_owner" and d.winner is None
    assert "critic" in d.reasons[0] and "min_reviewers" in d.reasons[0]


def test_only_advocates_is_needs_owner():
    rs = [review("da1", role="devils_advocate"), review("da2", role="devils_advocate")]
    d = cd.decide(CANDS, rs, LABELS, POLICY, "still")
    assert d.status == "needs_owner"


def test_clip_scores_motion_and_still_does_not():
    rs = [review("r1", kind="clip", scores={"A": (4, {"motion": 1}), "B": 2}),
          review("r2", kind="clip", scores={"A": (4, {"motion": 1}), "B": 2})]
    cands = [cand("k1", kind="clip"), cand("k2", kind="clip")]
    d = cd.decide(cands, rs, LABELS, POLICY, "clip")
    assert d.status == "needs_owner"
    assert any("motion" in r for r in d.reasons)
    d = cd.decide(CANDS, [review("r1", scores={"A": 4, "B": 3}), review("r2", scores={"A": 4, "B": 3})],
                  LABELS, POLICY, "still")
    assert d.scores == {"k1": 4.0, "k2": 3.0}


def test_duplicate_reviewer_rejected():
    with pytest.raises(cd.ReviewError, match="r1"):
        cd.decide(CANDS, [review("r1"), review("r1")], LABELS, POLICY, "still")


def test_module_is_pure():
    import ast
    tree = ast.parse(Path(cd.__file__).read_text("utf-8"))
    imported = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)}
    imported |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not imported & {"subprocess", "socket", "urllib", "requests", "shutil", "tempfile", "os"}
    calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert not calls & {"write_text", "write_bytes", "mkdir", "open", "unlink"}
    names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert not names & {"open", "exec", "eval", "compile", "__import__"}
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id == "print" and any(k.arg == "file" for k in n.keywords)]


def write(tmp_path, doc):
    p = tmp_path / "review.json"
    p.write_text(json.dumps(doc), "utf-8")
    return p


def test_load_review_ok(tmp_path):
    doc = review("r1")
    assert cd.load_review(write(tmp_path, doc), request(("A", "B"))) == doc


def test_missing_evidence_rejected_by_load_review(tmp_path):
    doc = review("r1")
    del doc["evidence"]["B"]["composition"]
    with pytest.raises(cd.ReviewError, match="B.*composition"):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))
    doc = review("r1")
    doc["evidence"]["B"]["composition"] = "  "
    with pytest.raises(cd.ReviewError, match="B.*composition"):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))


@pytest.mark.parametrize("block, match", [
    ({"vibes": "looks fine"}, "vibes.*not a judged dimension"),            # not a dimension of the rubric
    ({"motion": "a still has no motion"}, "motion.*not a judged dimension"),  # a still does not judge motion
    ({"anatomy": 5}, "anatomy.*must be text"),                              # not a string
    ({"anatomy": ["the hand"]}, "anatomy.*must be text"),
    ("looks fine", "must be an object"),                                    # not {dimension: text}
])
def test_evidence_must_be_text_keyed_by_a_judged_dimension(tmp_path, block, match):
    doc = review("r1")
    doc["evidence"]["A"] = block
    with pytest.raises(cd.ReviewError, match=match):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))


def test_evidence_for_a_clip_may_name_motion(tmp_path):
    doc = review("r1", kind="clip")
    doc["evidence"]["A"] = {"motion": "the join at 0:04 is clean"}
    assert cd.load_review(write(tmp_path, doc), request(("A", "B"), kind="clip")) == doc


def test_unknown_label_rejected(tmp_path):
    doc = review("r1", scores={"A": 4, "B": 2, "Z": 4})
    with pytest.raises(cd.ReviewError, match="Z"):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))
    doc = review("r1", winner="Z")
    with pytest.raises(cd.ReviewError, match="Z"):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))
    doc = review("r1")
    doc["evidence"]["Q"] = {"anatomy": "x"}
    with pytest.raises(cd.ReviewError, match="Q"):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))


def test_wrong_request_sha_rejected(tmp_path):
    with pytest.raises(cd.ReviewError, match="request_sha256"):
        cd.load_review(write(tmp_path, review("r1", request_sha256="0" * 64)), request(("A", "B")))


def test_wrong_scope_or_schema_rejected(tmp_path):
    with pytest.raises(cd.ReviewError, match="scope"):
        cd.load_review(write(tmp_path, review("r1", scope="other")), request(("A", "B")))
    with pytest.raises(cd.ReviewError, match="schema"):
        cd.load_review(write(tmp_path, review("r1", schema="x/1")), request(("A", "B")))


@pytest.mark.parametrize("bad", [5, -1, 2.5, True, "3"])
def test_score_outside_scale_rejected(tmp_path, bad):
    doc = review("r1")
    doc["scores"]["A"]["anatomy"] = bad
    with pytest.raises(cd.ReviewError, match="A.*anatomy"):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))


def test_missing_dimension_rejected_and_kind_decides_motion(tmp_path):
    doc = review("r1")
    del doc["scores"]["A"]["story"]
    with pytest.raises(cd.ReviewError, match="A.*story"):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))
    # a clip needs motion, a still does not
    with pytest.raises(cd.ReviewError, match="motion"):
        cd.load_review(write(tmp_path, review("r1")), request(("A", "B"), kind="clip"))
    cd.load_review(write(tmp_path, review("r1", kind="clip")), request(("A", "B"), kind="clip"))


def test_role_reviewer_winner_required(tmp_path):
    with pytest.raises(cd.ReviewError, match="role"):
        cd.load_review(write(tmp_path, review("r1", role="judge")), request(("A", "B")))
    with pytest.raises(cd.ReviewError, match="reviewer"):
        cd.load_review(write(tmp_path, review("")), request(("A", "B")))
    doc = review("r1")
    del doc["winner"]
    with pytest.raises(cd.ReviewError, match="winner"):
        cd.load_review(write(tmp_path, doc), request(("A", "B")))


def test_unreadable_file_is_review_error(tmp_path):
    p = tmp_path / "r.json"
    p.write_text("{nope", "utf-8")
    with pytest.raises(cd.ReviewError):
        cd.load_review(p, request(("A", "B")))
    with pytest.raises(cd.ReviewError):
        cd.load_review(tmp_path / "missing.json", request(("A", "B")))


def test_request_must_carry_sha_scope_and_kind(tmp_path):
    for key in ("request_sha256", "scope", "kind"):
        req = request(("A", "B"))
        req[key] = "" if key != "kind" else "movie"
        with pytest.raises(cd.ReviewError, match=key):
            cd.load_review(write(tmp_path, review("r1")), req)
        del req[key]
        with pytest.raises(cd.ReviewError, match=key):
            cd.load_review(write(tmp_path, review("r1")), req)
    # None == None must not pass
    req = request(("A", "B"))
    req["request_sha256"] = None
    doc = review("r1")
    doc["request_sha256"] = None
    with pytest.raises(cd.ReviewError, match="request_sha256"):
        cd.load_review(write(tmp_path, doc), req)


def test_scale_and_evidence_threshold_are_constants_pinned_to_policy(tmp_path):
    assert POLICY["scale"] == [0, cd.SCORE_MAX] and POLICY["evidence_below"] == cd.EVIDENCE_BELOW
    req = request(("A", "B"))
    req["scale"], req["evidence_below"] = [0, 9], 0   # a request cannot loosen the rules
    doc = review("r1")
    doc["scores"]["A"]["anatomy"] = 5
    with pytest.raises(cd.ReviewError, match="A.*anatomy"):
        cd.load_review(write(tmp_path, doc), req)
    doc = review("r1")
    del doc["evidence"]["B"]["composition"]
    with pytest.raises(cd.ReviewError, match="B.*composition"):
        cd.load_review(write(tmp_path, doc), req)


def test_load_review_keeps_sha_and_scope(tmp_path):
    doc = cd.load_review(write(tmp_path, review("r1")), request(("A", "B")))
    assert doc["request_sha256"] == SHA and doc["scope"] == "job-1"


def test_decide_rejects_reviews_of_different_requests():
    with pytest.raises(cd.ReviewError, match="request_sha256"):
        cd.decide(CANDS, [review("r1"), review("r2", request_sha256="0" * 64)], LABELS, POLICY, "still")
    with pytest.raises(cd.ReviewError, match="scope"):
        cd.decide(CANDS, [review("r1"), review("r2", scope="other")], LABELS, POLICY, "still")


def test_duplicate_reviewer_is_normalised():
    with pytest.raises(cd.ReviewError):
        cd.decide(CANDS, [review("Claude "), review("claude")], LABELS, POLICY, "still")


def test_labels_must_be_one_to_one():
    with pytest.raises(cd.ReviewError, match="k1"):
        cd.decide(CANDS, [review("r1"), review("r2")], {"A": "k1", "B": "k1"}, POLICY, "still")


# --- a pick needs an advocate; a gate that asks for a look needs a reviewer's look (final fix wave, I2 and I4) ----
def _advocate(name="adv", **kw):
    return review(name, role="devils_advocate", winner="B", **kw)


def test_two_critics_without_an_advocate_is_not_a_pick():
    d = cd.decide(CANDS, [review("r1"), review("r2")], LABELS, POLICY, "still")
    assert d.status == "needs_owner" and d.winner is None
    assert "devil's advocate" in d.reasons[0]
    d = cd.decide(CANDS, [review("r1"), review("r2"), _advocate()], LABELS, POLICY, "still")
    assert d.status == "pick" and d.winner == "k1"


def test_a_real_problem_is_named_before_the_missing_advocate():
    d = cd.decide(CANDS, [review("r1", winner="A"), review("r2", winner="B")], LABELS, POLICY, "still")
    assert d.status == "needs_owner" and "disagree" in d.reasons[0]


def test_lone_eligible_candidate_that_needs_review_goes_to_the_owner():
    d = cd.decide([cand("k1", level="review"), cand("k2", False)], [], {"A": "k1"}, POLICY, "still")
    assert d.status == "needs_owner" and d.winner is None
    assert "only eligible" in d.reasons[0] and "needs review" in d.reasons[0] and "soft hands" in d.reasons[0]
    d = cd.decide([cand("solo", level="review")], [], {}, POLICY, "still")
    assert d.status == "needs_owner"
    d = cd.decide([cand("k1"), cand("k2", False)], [], {"A": "k1"}, POLICY, "still")
    assert d.status == "only_eligible"                      # a clean or ungated lone candidate is unchanged


def _review_cands():
    return [cand("k1", level="review"), cand("k2")]


def test_a_winner_that_needs_review_requires_reviewer_evidence_about_it():
    rs = [review("r1"), review("r2"), _advocate()]
    d = cd.decide(_review_cands(), rs, LABELS, POLICY, "still")
    assert d.status == "needs_owner" and d.winner is None
    assert "needs review" in d.reasons[0] and "soft hands" in d.reasons[0] and "evidence" in d.reasons[0]


def test_evidence_about_the_review_winner_lets_the_pick_stand():
    rs = [review("r1"), review("r2"), _advocate()]
    rs[0]["evidence"] = {"A": {"anatomy": "the left hand reads soft at 0:00 but holds at film size"}}
    d = cd.decide(_review_cands(), rs, LABELS, POLICY, "still")
    assert d.status == "pick" and d.winner == "k1"
    rs = [review("r1"), review("r2"), _advocate()]
    rs[0]["evidence"] = {"B": {"anatomy": "evidence about another label is not about the winner"}}
    assert cd.decide(_review_cands(), rs, LABELS, POLICY, "still").status == "needs_owner"
    rs[0]["evidence"] = {"A": {"anatomy": "   "}}
    assert cd.decide(_review_cands(), rs, LABELS, POLICY, "still").status == "needs_owner"


def test_winner_evidence_under_a_non_dimension_key_is_not_a_look_at_the_winner():
    rs = [review("r1"), review("r2"), _advocate()]
    rs[0]["evidence"] = {"A": {"vibes": "a perfectly reasonable sentence about the winner"}}
    d = cd.decide(_review_cands(), rs, LABELS, POLICY, "still")
    assert d.status == "needs_owner" and "no reviewer gave evidence" in d.reasons[0]
