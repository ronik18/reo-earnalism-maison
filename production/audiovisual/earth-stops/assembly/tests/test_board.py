"""Tests of the shot board (plan.board_state, plan.board_of), of per-build review dispositions, and of the real review-state.json."""
import json
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan as P  # noqa: E402
from test_assemble import SHOTS, edl_of, put_clip, ramp_clip, sha, state_of, world, write_manifest  # noqa: E402,F401


def review(w, rows):
    w["review"].write_text(json.dumps({"shots": rows}))


def board(w, edl=None, **kw):
    edl = edl or edl_of(w)
    t = json.loads(w["timing"].read_text())
    return P.board_of(edl, json.loads(w["review"].read_text()), timing=t, **kw)


def test_each_board_state_is_reached(world):
    p1 = put_clip(world, "diagram-clips-a", 1, 12)
    put_clip(world, "diagram-clips-b", 2, 10)
    p3 = put_clip(world, "diagram-clips-c", 3, 8)
    review(world, {"1": {"status": "ACCEPTED_AS_CLIP", "accepted_sha256": [sha(p1)], "evidence": "e"},
                   "3": {"status": "SENT_BACK", "accepted_sha256": [], "evidence": "e",
                         "builds": {sha(p3): {"disposition": "SENT_BACK", "note": "fixes needed"}}}})
    b = board(world)
    st = {r["shot"]: r["state"] for r in b["rows"]}
    assert st == {1: "READY-ACCEPTED", 2: "READY-UNREVIEWED", 3: "IN-FIX", 4: "MISSING"}
    assert b["counts"]["READY-ACCEPTED"] == 1 and b["counts"]["MISSING"] == 1 and b["counts"]["STALE"] == 0
    assert state_of(edl_of(world), 3)["state"] == "STALE"                  # the EDL keeps its four states; the board names the cause
    assert any("SENT_BACK" in x for x in b["rows"][2]["reasons"])


def test_stale_and_ambiguous_are_named_and_both_candidates_listed(world):
    put_clip(world, "diagram-clips-a", 1, 11)                              # a frame short
    put_clip(world, "diagram-clips-a2", 2, 10)
    d = world["media"] / "diagram-clips-b2"
    d.mkdir()
    ramp_clip(d / "shot-02-finished.mp4", 10, start=3)
    write_manifest(d)
    b = board(world)
    assert [r["state"] for r in b["rows"]] == ["STALE", "AMBIGUOUS", "MISSING", "MISSING"]
    assert [m["shot"] for m in b["frame_mismatches"]] == [1] and b["frame_mismatches"][0]["decoded"] == 11
    assert [a["shot"] for a in b["ambiguous"]] == [2] and len(b["ambiguous"][0]["candidates"]) == 2
    assert b["rows"][1]["source"] is None                                  # never picked silently


def test_several_builds_all_sent_back_make_an_in_fix_shot_not_an_ambiguous_one(world):
    p = put_clip(world, "diagram-clips-a", 1, 12)
    d = world["media"] / "diagram-clips-b"
    d.mkdir()
    ramp_clip(d / "shot-01-finished.mp4", 12, start=3)
    write_manifest(d)
    q = d / "shot-01-finished.mp4"
    review(world, {"1": {"status": "SENT_BACK", "accepted_sha256": [], "evidence": "e", "builds": {
        sha(p): {"disposition": "SENT_BACK"}, sha(q): {"disposition": "SENT_BACK"}}}})
    b = board(world)
    assert b["rows"][0]["state"] == "IN-FIX" and b["rows"][0]["source"] is None and b["ambiguous"] == []
    review(world, {"1": {"status": "SENT_BACK", "accepted_sha256": [], "evidence": "e", "builds": {sha(p): {"disposition": "SENT_BACK"}}}})
    assert board(world)["rows"][0]["state"] == "AMBIGUOUS"          # one build nobody has judged: still root's call


def test_a_review_without_a_clip_verdict_never_counts_as_accepted(world):
    p = put_clip(world, "diagram-clips-a", 1, 12)
    review(world, {"1": {"status": "WITH_REVIEWER", "accepted_sha256": [], "evidence": "e",
                         "builds": {sha(p): {"disposition": "REVIEWED_NOT_ACCEPTED", "note": "no clip verdict"}}}})
    r = board(world)["rows"][0]
    assert r["state"] == "READY-UNREVIEWED" and r["source"]["review"] == "REVIEWED_NOT_ACCEPTED"
    review(world, {"1": {"status": "WITH_REVIEWER", "accepted_sha256": [], "evidence": "e", "builds": {sha(p): {"disposition": "WITH_REVIEWER"}}}})
    assert board(world)["rows"][0]["source"]["review"] == "WITH_REVIEWER"


def test_a_build_taken_as_the_clip_by_ruling_is_ready_but_never_accepted(world):
    p = put_clip(world, "diagram-clips-a", 1, 12)
    review(world, {"1": {"status": "TAKEN_AS_CLIP", "accepted_sha256": [], "evidence": "e", "builds": {sha(p): {"disposition": "TAKEN_AS_CLIP"}}}})
    r = board(world)["rows"][0]
    assert r["state"] == "READY-TAKEN" and r["source"]["review"] == "TAKEN_AS_CLIP"


def test_review_of_dispositions_and_the_unnamed_build():
    s = {"shots": {"7": {"status": "ACCEPTED_AS_CLIP", "accepted_sha256": ["a"], "evidence": "e", "builds": {
        "a": {"disposition": "ACCEPTED_AS_CLIP"}, "b": {"disposition": "SUPERSEDED", "note": "n"}, "c": {"disposition": "SENT_BACK"}}},
        "8": {"status": "SENT_BACK", "accepted_sha256": [], "evidence": "e", "builds": {"x": {"disposition": "SENT_BACK"}}}}}
    assert P.review_of(7, "a", s)[0] == "ACCEPTED"
    assert P.review_of(7, "b", s)[:2] == ("NOT_ACCEPTED", "SUPERSEDED")
    assert P.review_of(7, "c", s)[:2] == ("NOT_ACCEPTED", "SENT_BACK")
    assert P.review_of(7, "z", s)[:2] == ("NOT_ACCEPTED", "NOT_THE_ACCEPTED_BUILD")        # rebuilt after the review
    assert P.review_of(8, "z", s)[:2] == ("NOT_ACCEPTED", "NOT_A_NAMED_BUILD")             # a row that names builds but not this one
    assert P.review_of(9, "z", s)[0] == "NOT_REVIEWED"
    assert "SENT_BACK" not in P.REBUILT_CODES and "SUPERSEDED" not in P.REBUILT_CODES      # a sent-back clip is never played as 'rebuilt'
    assert "NOT_A_NAMED_BUILD" in P.REBUILT_CODES


def test_the_container_packet_count_is_checked_beside_the_decoded_count(world):
    put_clip(world, "diagram-clips-a", 1, 12)
    put_clip(world, "composite-b", 2, 10, "prores")
    b = board(world)
    assert [r["source"]["frames_packets"] for r in b["rows"][:2]] == [12, 10] and b["frame_mismatches"] == []
    b = board(world, packets=lambda p: 13)                                                   # a container that disagrees
    assert [m["shot"] for m in b["frame_mismatches"]] == [1, 2] and b["frame_mismatches"][0]["packets"] == 13


def test_moving_rows_carry_clip_span_and_size(world):
    b = board(world)
    m1, m2 = b["rows"][0]["moving"], b["rows"][1]["moving"]
    assert (m1["clip"], m1["file_numbers"], m1["frames"], m1["clip_size"]) == ("MV-1", [1, 12], 12, [1920, 1080])
    assert (m2["file_numbers"], m2["frames"]) == ([13, 22], 10)
    assert b["moving_clips"]["MV-1"]["frames_timing_needs"] == 22


def test_the_real_review_state_agrees_with_itself_and_the_stored_manifests():
    rs = json.loads(P.REVIEW_STATE.read_text())
    stored = {}
    for mf in P.MEDIA.rglob(".media.json"):
        for name, e in json.loads(mf.read_text())["files"].items():
            stored.setdefault(e["sha256"], []).append(f"{mf.parent.name}/{name}")
    for n, row in rs["shots"].items():
        assert 1 <= int(n) <= 65
        for h, b in row.get("builds", {}).items():          # the two ways of saying 'accepted' never disagree
            assert (b["disposition"] == "ACCEPTED_AS_CLIP") == (h in row["accepted_sha256"]), f"shot {n}: {h[:12]} accepted_sha256 and builds disagree"
        for h in list(row["accepted_sha256"]) + list(row.get("builds", {})):
            assert h in stored, f"shot {n}: {h[:12]} is in no stored media manifest"
            assert any(f"shot-{int(n):02d}" in s for s in stored[h]), f"shot {n}: {h[:12]} is another shot's file {stored[h]}"
        for b in row.get("builds", {}).values():
            assert b["disposition"] in P.BUILD_DISPOSITIONS
        if row["status"] == "ACCEPTED_AS_CLIP":
            assert row["accepted_sha256"]
        else:
            assert not row["accepted_sha256"], f"shot {n} is {row['status']} but lists an accepted build"
    assert rs["never_reviewed_shots"] == [n for n in range(1, 66) if str(n) not in rs["shots"]]
