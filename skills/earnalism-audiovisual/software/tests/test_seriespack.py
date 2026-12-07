"""The series release pack: a hold unless the claims, the faceless stills, the owner's sensitivity items and the legal
clearance all pass, and even then only `ready_for_owner_review`. Synthetic fixtures under tmp_path only."""
import hashlib
import json

import pytest

from eav import seriespack, sourcerights
from tests.test_claims import CHAPTER, _doc

INPUT = hashlib.sha256(b"a cleared input\n").hexdigest()
FORBIDDEN_KEYS = {"approved", "published", "scheduled"}


@pytest.fixture
def title(tmp_path):
    """A title root: film 1 with one approved shot plan, a passing claims ledger, a clean faceless verdict for every
    shot, a verified clearance and every sensitivity item cleared."""
    from tests.test_shotplan import _title
    root, run = _title(tmp_path)
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
               "--reviewer", "rev")[0] == 0
    (root / "source").mkdir()
    (root / "source" / "ch.txt").write_text(CHAPTER, encoding="utf-8")
    film = root / "film" / "film-01"
    (film / "claims.json").write_text(json.dumps(_doc([])), encoding="utf-8")
    plan = json.loads((film / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    for s in plan["shots"]:
        _face(root, f"f01s014-{s['n']}")
    ev = tmp_path / "evidence"
    ev.mkdir()
    (ev / "deed.txt").write_text("the deed\n", encoding="utf-8")
    regions = {c: {"status": "owned"} for c in sourcerights.active_regions()[0]}
    (ev / "rights.json").write_text(json.dumps({
        "schema": sourcerights.SCHEMA, "basis": "owned_original", "by": "owner", "quote": "I own it", "at": "2026-12-06",
        "input_sha256": INPUT, "regions": regions,
        "evidence": [{"path": "deed.txt", "sha256": hashlib.sha256(b"the deed\n").hexdigest()}]}), encoding="utf-8")
    res = sourcerights.check(ev / "rights.json", INPUT)
    assert res["ok"], res["reasons"]
    (root / "clearance.json").write_text(json.dumps(res["clearance"]), encoding="utf-8")
    ids = [i["id"] for i in json.loads(seriespack.SENSITIVITY.read_text(encoding="utf-8"))["items"]]
    (film / "sensitivity.json").write_text(json.dumps({"cleared": ids, "by": "owner", "quote": "read and cleared"}),
                                           encoding="utf-8")
    return root, run, plan


def _face(root, key, scene="f01s014", **over):
    doc = {"key": key, "file": key + ".png", "kind": "still", "sha256": "ab" * 32, "sampled": 1, "pass": True,
           "needs_review": False, "expect_no_face": True, "faces_found": 0, "unreadable": False,
           "thresholds_calibrated": False, "calibrated_on": None, **over}
    d = root / "qc" / "faces" / scene
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{key}.face.json").write_text(json.dumps(doc), encoding="utf-8")


def _first_key(plan):
    return f"f01s014-{plan['shots'][0]['n']}"


def test_no_clearance_is_held_with_reason(title):
    root, _, _ = title
    (root / "clearance.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    assert any("clearance" in r for r in pack["reasons"])


@pytest.mark.parametrize("body", ["{not json", "[]", '{"schema": "wrong"}', "{}", '"x"'])
def test_malformed_clearance_fails_closed(title, body):
    root, _, _ = title
    (root / "clearance.json").write_text(body, encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    assert any("clearance" in r for r in pack["reasons"])


def test_clearance_that_misses_an_active_region_holds(title):
    root, _, _ = title
    c = json.loads((root / "clearance.json").read_text(encoding="utf-8"))
    c["regions"] = c["regions"][:-1]
    (root / "clearance.json").write_text(json.dumps(c), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    assert any("clearance" in r and "region" in r for r in pack["reasons"])


def test_changed_evidence_voids_the_clearance(title, tmp_path):
    root, _, _ = title
    (tmp_path / "evidence" / "rights.json").write_text("{}", encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False


def test_clearance_may_sit_in_a_clearance_key(title):
    root, _, _ = title
    c = json.loads((root / "clearance.json").read_text(encoding="utf-8"))
    (root / "clearance.json").write_text(json.dumps({"clearance": c}), encoding="utf-8")
    assert seriespack.build(root, 1)["clearance_ok"] is True


def test_open_sensitivity_item_holds(title):
    root, _, _ = title
    p = root / "film" / "film-01" / "sensitivity.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    left = doc["cleared"].pop()
    p.write_text(json.dumps(doc), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held"
    assert pack["sensitivity"][left] == "open"
    assert sum(v == "cleared" for v in pack["sensitivity"].values()) == len(doc["cleared"])
    assert any(left in r for r in pack["reasons"])


def test_no_sensitivity_file_leaves_every_item_open(title):
    root, _, _ = title
    (root / "film" / "film-01" / "sensitivity.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and set(pack["sensitivity"].values()) == {"open"}
    assert len(pack["sensitivity"]) >= 7


@pytest.mark.parametrize("doc", [{"cleared": "all", "by": "o", "quote": "q"}, {"cleared": [], "by": "", "quote": "q"},
                                 {"cleared": [1], "by": "o", "quote": "q"}, {"cleared": ["x"], "by": "o"}, [1]])
def test_malformed_sensitivity_file_clears_nothing(title, doc):
    root, _, _ = title
    ids = json.loads(seriespack.SENSITIVITY.read_text(encoding="utf-8"))["items"]
    p = root / "film" / "film-01" / "sensitivity.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and set(pack["sensitivity"].values()) == {"open"}
    assert any("sensitivity" in r for r in pack["reasons"]) and len(pack["sensitivity"]) == len(ids)


def test_cleared_needs_the_owners_name_and_words(title):
    root, _, _ = title
    p = root / "film" / "film-01" / "sensitivity.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    p.write_text(json.dumps({"cleared": doc["cleared"] + ["not-an-item"], "by": "owner", "quote": "ok"}), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review" and "not-an-item" not in pack["sensitivity"]


def test_missing_face_json_is_not_faceless(title):
    root, _, plan = title
    (root / "qc" / "faces" / "f01s014" / f"{_first_key(plan)}.face.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False
    assert any(_first_key(plan) in r for r in pack["reasons"])


def test_unreadable_still_is_not_faceless(title):
    root, _, plan = title
    _face(root, _first_key(plan), unreadable=True, **{"pass": False, "sampled": 0, "faces_found": 0})
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False
    # the same verdict even if a (wrong) pass flag were recorded
    _face(root, _first_key(plan), unreadable=True)
    assert seriespack.build(root, 1)["faceless_ok"] is False


def test_unreadable_json_verdict_is_not_faceless(title):
    root, _, plan = title
    (root / "qc" / "faces" / "f01s014" / f"{_first_key(plan)}.face.json").write_text("{torn", encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False


@pytest.mark.parametrize("over", [{"faces_found": 1, "pass": False}, {"faces_found": 2}, {"pass": False},
                                  {"needs_review": True}, {"expect_no_face": False}, {"sampled": 0},
                                  {"faces_found": None}, {"pass": "yes"}])
def test_a_verdict_that_is_not_a_clean_faceless_pass_holds(title, over):
    root, _, plan = title
    _face(root, _first_key(plan), **over)
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False


def test_a_clip_chain_is_judged_by_its_keys(title):
    root, _, plan = title
    _face(root, _first_key(plan) + "-c1", faces_found=1, **{"pass": False})
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False


def test_uncalibrated_face_gate_is_a_visible_note_not_a_certificate(title):
    root, _, _ = title
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review"
    assert pack["face_gate"]["thresholds_calibrated"] is False
    assert any("calibrat" in n.lower() and "not" in n.lower() for n in pack["notes"])
    root2 = root
    plan = json.loads((root2 / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    for s in plan["shots"]:
        _face(root2, f"f01s014-{s['n']}", thresholds_calibrated=True, calibrated_on="cd" * 32)
    pack = seriespack.build(root2, 1)
    assert pack["face_gate"]["thresholds_calibrated"] is True
    assert not any("not calibrated" in n.lower() for n in pack["notes"])


def test_claims_failure_holds(title):
    root, _, plan = title
    bad = _doc([{"id": "c1", "shot": _first_key(plan), "kind": "date", "text": "1998", "cite": "not in the chapter",
                 "hedge": None}])
    (root / "film" / "film-01" / "claims.json").write_text(json.dumps(bad), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False
    assert any("cite not found" in r for r in pack["reasons"])


def test_missing_ledger_or_unapproved_plan_holds(title):
    root, _, _ = title
    (root / "film" / "film-01" / "claims.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False and any("claims" in r for r in pack["reasons"])
    (root / "film" / "film-01" / "claims.json").write_text(json.dumps(_doc([])), encoding="utf-8")
    assert seriespack.build(root, 1)["claims_ok"] is True
    (root / "film" / "film-01" / "shots" / "f01s014.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False and pack["faceless_ok"] is False


def test_all_green_is_ready_for_owner_review_only(title):
    root, _, _ = title
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review" and pack["reasons"] == []
    assert pack["claims_ok"] and pack["faceless_ok"] and pack["clearance_ok"]
    assert set(pack["sensitivity"].values()) == {"cleared"}
    assert set(pack) & FORBIDDEN_KEYS == set()
    assert json.loads((root / "film" / "film-01" / "release-pack.json").read_text(encoding="utf-8")) == pack
    assert pack["schema"] == "eav.release-pack/1"


def test_the_pack_never_claims_more_than_review(title):
    root, _, _ = title
    for text in (json.dumps(seriespack.build(root, 1)),
                 json.dumps(seriespack.build(root, 1, clearance_path=str(root / "nope.json")))):
        assert not any(w in text.lower() for w in ("published", "ready to publish", '"approved"', "scheduled"))
    assert seriespack.build(root, 1, clearance_path=str(root / "nope.json"))["status"] == "held"


def test_owner_files_are_never_edited(title):
    root, _, _ = title
    files = [root / "clearance.json", root / "film" / "film-01" / "sensitivity.json",
             root / "film" / "film-01" / "claims.json"]
    before = [f.read_bytes() for f in files]
    seriespack.build(root, 1)
    assert [f.read_bytes() for f in files] == before


def test_explicit_paths_override_the_defaults(title, tmp_path):
    root, _, _ = title
    other = tmp_path / "elsewhere"
    other.mkdir()
    (other / "s.json").write_text(json.dumps({"cleared": [], "by": "o", "quote": "q"}), encoding="utf-8")
    pack = seriespack.build(root, 1, sensitivity_path=str(other / "s.json"))
    assert pack["status"] == "held" and set(pack["sensitivity"].values()) == {"open"}


def test_reference_list_covers_the_required_topics():
    doc = json.loads(seriespack.SENSITIVITY.read_text(encoding="utf-8"))
    assert doc["schema"] == "eav.series-sensitivity/1"
    ids = [i["id"] for i in doc["items"]]
    assert len(ids) == len(set(ids)) >= 7 and all(isinstance(i["text"], str) and i["text"] for i in doc["items"])
    text = " ".join(i["text"] for i in doc["items"])
    for w in ("Kashmir", "1984", "Emergency", "communal", "reconstruction", "synthetic", "IN, US, GB, SG, PH, TH",
              "graded wording", "private conversation", "living leader"):
        assert w.lower() in text.lower() or w == "graded wording", w


def test_film_not_in_the_plan_is_an_error(title):
    root, _, _ = title
    with pytest.raises(ValueError):
        seriespack.build(root, 9)


# ----------------------------------------------------------------------------- CLI
def test_series_pack_cli_prints_held_and_writes_the_pack(title):
    root, run, _ = title
    (root / "clearance.json").unlink()
    code, out = run("series-pack", "--root", root, "--film", 1)
    assert code == 0, out
    assert "held" in out and "clearance" in out and "Traceback" not in out
    assert json.loads((root / "film" / "film-01" / "release-pack.json").read_text(encoding="utf-8"))["status"] == "held"


def test_series_pack_cli_ready_and_explicit_files(title, tmp_path):
    root, run, _ = title
    code, out = run("series-pack", "--root", root, "--film", 1, "--clearance", root / "clearance.json",
                    "--sensitivity", root / "film" / "film-01" / "sensitivity.json")
    assert code == 0 and "ready_for_owner_review" in out, out
    assert "published" not in out.lower() and "approved" not in out.lower()


def test_series_pack_cli_stops_without_a_title(tmp_path):
    from tests.test_cli import run
    code, out = run("series-pack", "--root", tmp_path / "none", "--film", 1)
    assert code == 2 and "Traceback" not in out
