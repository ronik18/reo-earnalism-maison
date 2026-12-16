"""defectmap: the reviewer-vocabulary map (references/defect-map.json), the unclassified store and the backfill.

Before it (15 Dec 2026) 450 of the 554 reviewer defects of the three reviewed titles were printed as "not learned" and
lost. Every test here works in a temporary folder; nothing under production/ is read or written."""
import copy
import json
import types
from pathlib import Path

import pytest

from eav import checkline, cli, defectmap, defects, learnrules, lessons_registry, stillreview

FIXTURE = Path(__file__).parent / "fixtures" / "reviewer-vocabulary.json"
AT = "2026-12-15T09:14:22Z"
REG = {"schema": "eav.lessons-registry/1", "lessons": []}


def sha(n) -> str:
    return f"{n:064x}"


def defect(kind, detail, severity="medium", **kw):
    return {"severity": severity, "kind": kind, "detail": detail, "source": "review", **kw}


def review_file(root, records) -> dict:
    """Write review/still-review.json from [(sha, key, media kind, [defects])], through stillreview itself."""
    review = stillreview.load(root)
    for s, key, media, found in records:
        stillreview.put(review, s, key, media, "defect" if found else "clean", found, "canon-review-subagent", at=AT)
    stillreview.save(root, review)
    return review


def tree(root) -> dict:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


RECORDS = [
    (sha(1), "anchor-father-default--c1", "still", [defect("off-canon", "A collared waistcoat, not the plain white vest."),
                                                    defect("composition", "Framed at mid-thigh; the feet are cut off.")]),
    (sha(2), "anchor-father-default--c2", "still", [defect("off-canon", "A collared waistcoat again.", "low")]),
    (sha(3), "plate-lane-day--c1", "still", [defect("people", "An old man looks out of the doorway at left.", "high"),
                                              defect("object", "Overhead wires cross the sky.", "high"),
                                              defect("geometry", "The safe's keyhole reads like an eye.", "low")]),
    (sha(4), "plate-lane-day--c2", "still", [defect("faces", "The door has cartoon eyes drawn on it.", "high"),
                                              defect("other", "Something about the lane looks wrong.", "low")]),
    (sha(5), "f01s004-2", "still", [defect("hands", "Six fingers on the left hand.", "high"),
                                    defect("extra-figure", "A third horse behind the pair.", "high")]),
    (sha(6), "f01s004-3-t1", "clip", [defect("motion", "The face edge tears in the glide.", "high")]),
    (sha(7), "anchor-kusum-default--c1", "still", []),
]


# ---- the map file ---------------------------------------------------------------------------------------------------

def test_the_shipped_map_loads_and_is_versioned():
    doc = defectmap.load()
    assert doc["schema"] == "eav.defect-map/1" and doc["version"] >= 1
    assert doc["changes"][-1]["version"] == doc["version"]        # every change of the rules is a new version, logged
    assert defectmap.version_of(doc) == f"eav.defect-map/1#{doc['version']}"
    ids = [r["id"] for r in doc["rules"]]
    assert len(ids) == len(set(ids)) and not set(ids) & set(defectmap.BUILT_IN)
    for r in doc["rules"]:
        assert r["why"].strip() and (r["kind"] is None or r["kind"] in defects.kinds())
    assert defectmap._SHEET.pattern == checkline.SHEET.pattern    # one definition of a reference sheet's key
    assert defectmap.SCOPES == learnrules.SCOPES == ("anchor", "plate", "still", "clip")


def test_a_malformed_map_is_refused(tmp_path):
    good = defectmap.load()

    def refused(match, **change):
        doc = copy.deepcopy(good)
        change.pop("mutate", lambda d: None)(doc)
        doc.update(change)
        p = tmp_path / "map.json"
        p.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(ValueError, match=match):
            defectmap.load(p)

    refused("not an eav.defect-map/1", schema="eav.defect-map/9")
    refused("version", version=0)
    refused("version", version=True)
    refused("repeated", mutate=lambda d: d["rules"].append(dict(d["rules"][0])))
    refused("built-in", mutate=lambda d: d["rules"][0].update(id="taxonomy-exact"))
    refused("not a kind", mutate=lambda d: d["rules"][0].update(kind="sparkles"))
    refused("why is empty", mutate=lambda d: d["rules"][0].update(why=" "))
    refused("scope", mutate=lambda d: d["rules"][0].update(scope=["poster"]))
    refused("regular expression", mutate=lambda d: d["rules"][0].update(detail="(unclosed"))
    refused("reviewer", mutate=lambda d: d["rules"][0].update(reviewer=[]))
    refused("unknown field", mutate=lambda d: d["rules"][0].update(severity="high"))
    refused("null to keep", mutate=lambda d: d["rules"][0].pop("kind"))


# ---- classify: reviewer kind, scope, detail ----------------------------------------------------------------------------

def test_scope_comes_from_the_key_then_the_media():
    assert defectmap.scope_of("anchor-father-default--c3", "still") == "anchor"
    assert defectmap.scope_of("plate-lane-day", "still") == "plate"
    assert defectmap.scope_of("f01s004-2", "still") == "still" and defectmap.scope_of("f01s004-3-t1", "clip") == "clip"
    assert defectmap.scope_of("f01s004-2") == "still" and defectmap.scope_of("anchor", "still") == "still"


def test_rules_use_scope_and_detail_and_the_first_match_decides():
    c = defectmap.classify
    v = defectmap.version_of(defectmap.load())
    assert c("people", "plate", "An old man peers out of a hut") == {"kind": "extra_figure", "rule": "people-on-plate",
                                                                    "map_version": v}
    assert c("people", "still", "an extra man at the left edge")["rule"] == "people-extra"
    assert c("people", "anchor", "A second, uninvited figure stands behind her")["kind"] == "extra_figure"
    assert c("people", "still", "they look younger than the canon says") == {"kind": None, "rule": "people-other",
                                                                             "map_version": v}
    assert c("People", "plate", "x")["rule"] == "people-on-plate"                    # the kind is folded, like the taxonomy's
    assert c("faces", "plate", "The moon has a cartoon eye and nose")["kind"] == "face_in_object"
    assert c("face", "anchor", "an anthropomorphic knot in the wood")["rule"] == "faces-in-objects"
    assert c("face", "anchor", "Two stacked dots on the forehead") == {"kind": None, "rule": "face-other", "map_version": v}
    assert c("object", "anchor", "a long cane, not a short staff")["kind"] == "prop_object"
    for kind in ("other", "geometry"):
        assert c(kind, "plate", "anything") == {"kind": None, "rule": "other", "map_version": v}
    # version 2: a kind that names nothing is classified by the detail's own wording, and only by it
    assert c("geometry", "plate", "The keyhole reads like a cartoon eye") == {
        "kind": "face_in_object", "rule": "face-in-object-by-wording", "map_version": v}
    for kind, detail in (("other", "A locket rather than a plain plate"), ("face", "Two dots instead of one small bindi"),
                         ("other", "Street setting despite 'plain background'")):
        assert c(kind, "anchor", detail) == {"kind": "off_canon", "rule": "departs-from-brief", "map_version": v}
    assert c("other", "anchor", "The keyhole reads like an eye")["kind"] is None      # no rule's words: still kept
    assert c("people", "still", "a boy instead of the old man")["rule"] == "people-other"   # other kinds keep their rules
    # version 3: the two words a masked-edit review uses
    assert c("seam", "anchor", "a flat blurred line at the box edge") == {"kind": "edge_tear", "rule": "edit-seam",
                                                                         "map_version": v}
    assert c("Instruction", "anchor", "sleeves still rolled")["rule"] == "edit-instruction-missed"
    assert c("instruction", "plate", "the nail is still there")["kind"] == "off_canon"
    # version 4: a face shown on a character sheet whose brief forbids it departs from the brief
    for detail in ("The right view shows the rider's face in profile although the brief says rider and mule are seen "
                   "only from behind.", "Both views show the old man's face although the face must never be shown."):
        assert c("face", "anchor", detail) == {"kind": "off_canon", "rule": "face-shown-where-forbidden", "map_version": v}
    for detail in ("right view shows the eye and lashes at the side of the face; head not turned away",
                   "middle view is a left-facing profile; canon requires no face",
                   "right view turns to profile showing eye, nose and moustache; subject requires the face never shown"):
        assert c("faces", "anchor", detail)["rule"] == "face-shown-where-forbidden"
    assert c("faces", "anchor", "grey stubble shading on chin and jaw in middle and right views")["rule"] == "face-other"
    assert c("face", "anchor", "The right view shows a strip of his profile with the cheek.")["rule"] == "face-other"
    assert c("face", "plate", "a face although the brief says the plate is empty")["rule"] == "face-other"   # anchors only
    # no rule: the taxonomy's exact match (separators folded), then its whole words, else nothing; never a substring
    for text in ("off-canon", "off_canon", "Off Canon"):
        assert c(text, "anchor", "x") == {"kind": "off_canon", "rule": "taxonomy-exact", "map_version": v}
    assert c("extra-figure", "plate", "x")["kind"] == "extra_figure" and c("anatomy", "still", "x")["kind"] == "limbs"
    assert c("a sixth finger on the hand", "still", "x") == {"kind": "hands", "rule": "taxonomy-words", "map_version": v}
    for text in ("sparkles", "objects of desire", "peoples", "stylebook", ""):
        assert c(text, "still", "an extra figure in the detail does not classify an unknown kind")["kind"] is None, text
    assert c("sparkles", "still", "x")["rule"] == "no-rule"


def test_real_reviewer_vocabulary_is_learned_or_kept(tmp_path):
    """The regression fixture: every kind the reviewers really used goes to its kind, or is kept unclassified."""
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]
    assert {c["reviewer"] for c in cases} >= {"off-canon", "object", "composition", "people", "style", "extra-figure",
                                              "faces", "other", "face", "geometry"}   # the ten that were not learned
    state, kept, learned = {}, 0, 0
    for n, c in enumerate(cases):
        got = defectmap.classify(c["reviewer"], defectmap.scope_of(c["key"], c["media"]), c["detail"])
        assert (got["kind"], got["rule"]) == (c["kind"], c["rule"]), c
        out = defectmap.learn(tmp_path, c["key"], [defect(c["reviewer"], c["detail"], c["severity"])], sha(100 + n), AT,
                              media=c["media"], state=state)
        assert out[0]["status"] == ("unclassified" if c["kind"] is None else "learned"), c
        kept += c["kind"] is None
        learned += c["kind"] is not None
    assert len(defects.read(tmp_path)) == learned and len(defectmap.read_unclassified(tmp_path)) == kept
    assert kept + learned == len(cases) and kept == 1            # nothing is dropped: every case is in one of the two
    for r in defects.read(tmp_path):                              # every classification can be read back
        assert r["reviewer_kind"] and r["map_rule"] and r["map_version"].startswith("eav.defect-map/1#")
        assert r["scope"] in defectmap.SCOPES and r["source"] == "review" and "--c" not in r["key"]


# ---- learn: rows, unknown kinds kept, idempotent, surfaced, resolved ------------------------------------------------------

def test_learn_writes_auditable_symptom_rows(tmp_path):
    out = defectmap.learn(tmp_path, "plate-lane-day--c1", RECORDS[2][3], sha(3), AT, media="still", job="sheets-x-l1")
    assert [(o["reviewer_kind"], o["kind"], o["rule"], o["status"]) for o in out] == [
        ("people", "extra_figure", "people-on-plate", "learned"), ("object", "prop_object", "object", "learned"),
        ("geometry", None, "other", "unclassified")]
    rows = defects.read(tmp_path)
    assert [r["kind"] for r in rows] == ["extra_figure", "prop_object"]
    r = rows[0]
    assert (r["key"], r["sha256"], r["source"], r["at"], r["severity"], r["job"]) == \
        ("plate-lane-day", sha(3), "review", AT, "high", "sheets-x-l1")
    assert (r["reviewer_kind"], r["scope"], r["map_rule"]) == ("people", "plate", "people-on-plate")
    assert r["map_version"] == defectmap.version_of(defectmap.load()) and "backfilled_from" not in r
    assert "verified_cause" not in r and defects.verified_causes(rows) == {}     # a symptom: no cause is inferred
    kept = defectmap.read_unclassified(tmp_path)
    assert len(kept) == 1
    e = kept[0]
    assert (e["reviewer_kind"], e["detail"], e["key"], e["item"]) == \
        ("geometry", "The safe's keyhole reads like an eye.", "plate-lane-day", "plate-lane-day--c1")
    assert (e["sha256"], e["at"], e["record"], e["scope"], e["map_rule"], e["severity"], e["job"]) == \
        (sha(3), AT, f"review/still-review.json#{sha(3)}", "plate", "other", "low", "sheets-x-l1")
    assert e["ref"] == defectmap.ref_of(sha(3), "geometry", e["detail"], "review")


def test_learning_the_same_review_twice_writes_nothing_more(tmp_path):
    for _ in range(3):
        last = defectmap.learn(tmp_path, "plate-lane-day--c1", RECORDS[2][3], sha(3), AT, media="still")
    assert [o["status"] for o in last] == ["present", "present", "retained"]
    assert len(defects.read(tmp_path)) == 2 and len(defectmap.read_unclassified(tmp_path)) == 1
    before = tree(tmp_path)
    later = defectmap.learn(tmp_path, "plate-lane-day--c1", RECORDS[2][3], sha(3), "2026-12-16T00:00:00Z", media="still")
    assert [o["status"] for o in later] == ["present", "present", "retained"] and tree(tmp_path) == before
    # another file of the same sheet is another row and the same incident
    defectmap.learn(tmp_path, "plate-lane-day--c2", [defect("object", "Overhead wires cross the sky.", "high")], sha(9), AT)
    rows = defects.read(tmp_path)
    assert len(rows) == 3 and len({defects.incident(r) for r in rows if r["kind"] == "prop_object"}) == 1


def test_unknown_kinds_are_kept_surfaced_and_resolved_when_a_rule_is_added(tmp_path):
    review_file(tmp_path, RECORDS)
    assert defectmap.backfill(tmp_path, apply=True)["status"]["unclassified"] == 2
    rep = defectmap.report(tmp_path, registry=REG)
    un = rep["unclassified"]
    assert (un["open"], un["resolved"]) == (2, 0) and list(un["by_reviewer"]) == ["geometry", "other"]
    assert un["by_reviewer"]["geometry"] == {"open": 1, "scopes": {"plate": 1}, "keys": 1,
                                             "sample": "The safe's keyhole reads like an eye."}
    before = (tmp_path / defectmap.REL_UNCLASSIFIED).read_bytes()
    # a person adds a rule for it (and raises the version): the same replay now classifies it
    doc = copy.deepcopy(defectmap.load())
    doc["version"] += 1
    doc["rules"].insert(0, {"id": "keyhole-eye", "reviewer": ["geometry"], "scope": ["plate"],
                            "detail": r"\breads like an eye\b", "kind": "face_in_object",
                            "why": "a keyhole drawn as an eye is a face in an object (test)"})
    dry = defectmap.backfill(tmp_path, doc=doc)
    assert dry["status"]["resolved"] == 1 and dry["status"]["retained"] == 1 and dry["applied"] is False
    assert (tmp_path / defectmap.REL_UNCLASSIFIED).read_bytes() == before            # a dry run resolves nothing
    got = defectmap.backfill(tmp_path, apply=True, doc=doc)
    assert got["status"]["resolved"] == 1 and got["by_reviewer"]["geometry"] == {"resolved": 1}
    after = (tmp_path / defectmap.REL_UNCLASSIFIED).read_bytes()
    assert after.startswith(before)                                # the entry stays; a resolving row is appended
    rows = defectmap.read_unclassified(tmp_path)
    entry = next(r for r in rows if r.get("reviewer_kind") == "geometry")
    done = rows[-1]
    assert done == {"resolves": entry["ref"], "kind": "face_in_object", "map_rule": "keyhole-eye",
                    "map_version": defectmap.version_of(doc), "at": AT}
    assert [r["reviewer_kind"] for r in defectmap.open_unclassified(rows)] == ["other"]
    new = [r for r in defects.read(tmp_path) if r.get("map_rule") == "keyhole-eye"]
    assert len(new) == 1 and new[0]["kind"] == "face_in_object" and new[0]["reviewer_kind"] == "geometry"
    un = defectmap.report(tmp_path)["unclassified"]
    assert (un["open"], un["resolved"]) == (1, 1) and list(un["by_reviewer"]) == ["other"]
    again = defectmap.backfill(tmp_path, apply=True, doc=doc)       # and it stays done
    assert again["status"]["resolved"] == 0 and again["by_reviewer"]["geometry"] == {"present": 1}
    assert defectmap.resolve(tmp_path, entry["ref"], "face_in_object", "keyhole-eye", "v", AT) is False
    with pytest.raises(ValueError, match="resolved to a kind"):
        defectmap.resolve(tmp_path, entry["ref"], "sparkles", "x", "v", AT)
    with pytest.raises(ValueError, match="non-empty"):
        defectmap.retain(tmp_path, {"ref": "x", "detail": "d"})


def test_the_unclassified_store_refuses_a_damaged_line(tmp_path):
    defectmap.learn(tmp_path, "plate-a-day--c1", [defect("other", "x")], sha(1), AT)
    with open(tmp_path / defectmap.REL_UNCLASSIFIED, "a", encoding="utf-8") as f:
        f.write("{not json\n")
    with pytest.raises(ValueError, match="not JSON"):
        defectmap.read_unclassified(tmp_path)
    with pytest.raises(ValueError, match="not JSON"):
        defectmap.learn(tmp_path, "plate-b-day--c1", [defect("other", "y")], sha(2), AT)


# ---- backfill ---------------------------------------------------------------------------------------------------------

def test_backfill_is_a_dry_run_by_default_and_apply_is_idempotent(tmp_path):
    review_file(tmp_path, RECORDS)
    before = tree(tmp_path)
    dry = defectmap.backfill(tmp_path)
    assert tree(tmp_path) == before and not (tmp_path / "learning").exists()         # nothing written, nothing created
    assert dry["applied"] is False and dry["records"] == 7 and dry["defects"] == 11
    assert dry["status"] == {"learned": 9, "resolved": 0, "reclassified": 0, "present": 0, "retired": 0, "differs": 0,
                             "unclassified": 2, "retained": 0}
    assert dry["by_kind"]["off_canon"] == {"learned": 2} and dry["by_kind"]["(unclassified)"] == {"unclassified": 2}
    assert dry["by_reviewer"]["people"] == {"learned": 1} and dry["by_reviewer"]["extra-figure"] == {"learned": 1}
    got = defectmap.backfill(tmp_path, apply=True)
    assert got["applied"] is True and got["status"] == dry["status"]                 # the dry run told the truth
    rows = defects.read(tmp_path)
    assert len(rows) == 9 and len(defectmap.read_unclassified(tmp_path)) == 2
    assert all(r["backfilled_from"] == f"review/still-review.json#{r['sha256']}" and r["at"] == AT for r in rows)
    by = {r["reviewer_kind"]: r for r in rows}
    assert (by["motion"]["kind"], by["motion"]["scope"], by["motion"]["key"]) == ("edge_tear", "clip", "f01s004-3-t1")
    assert (by["faces"]["kind"], by["faces"]["map_rule"]) == ("face_in_object", "faces-in-objects")
    assert by["off-canon"]["key"] == "anchor-father-default"
    assert len({defects.incident(r) for r in rows if r["kind"] == "off_canon"}) == 1  # two candidates, one incident
    assert (tmp_path / "review" / "still-review.json").read_bytes() == before["review/still-review.json"]
    once = tree(tmp_path)
    again = defectmap.backfill(tmp_path, apply=True)
    assert tree(tmp_path) == once                                  # twice is the same as once, byte for byte
    assert again["status"]["present"] == 9 and again["status"]["retained"] == 2
    assert sum(again["status"].values()) == 11 == sum(dry["status"].values())
    assert defectmap.backfill(tmp_path)["status"] == again["status"]


def test_backfill_finds_rows_written_before_the_map_and_can_take_one_scope(tmp_path):
    review_file(tmp_path, RECORDS)
    old = defects.make_row("hands", "f01s004-2", "review", {}, AT, detail="Six fingers on the left hand.",
                           severity="high", sha256=sha(5))       # as `still-review record` wrote it before 15 Dec
    defects.append(tmp_path, old)
    sheets = defectmap.backfill(tmp_path, scopes=["anchor", "plate"])
    assert sheets["defects"] == 8 and {o["scope"] for o in sheets["outcomes"]} == {"anchor", "plate"}
    got = defectmap.backfill(tmp_path, apply=True)
    assert got["by_reviewer"]["hands"] == {"present": 1} and got["status"]["learned"] == 8
    assert sum(1 for r in defects.read(tmp_path) if r["kind"] == "hands") == 1
    with pytest.raises(ValueError, match="scopes"):
        defectmap.backfill(tmp_path, scopes=["poster"])
    assert defectmap.backfill(tmp_path / "no-review-here")["defects"] == 0          # a title without a review: nothing


def test_a_row_a_person_retired_is_not_restored_by_a_replay(tmp_path):
    review_file(tmp_path, RECORDS[:1])
    defectmap.backfill(tmp_path, apply=True)
    target = next(r for r in defects.read(tmp_path) if r["kind"] == "composition")
    defects.retire(tmp_path, target, "the reviewer misread the crop", "2026-12-15T12:00:00Z", source="review")
    got = defectmap.backfill(tmp_path, apply=True)
    assert got["by_reviewer"]["composition"] == {"retired": 1}
    assert [r["kind"] for r in defects.live(defects.read(tmp_path))] == ["off_canon"]
    # a reviewer who records the same defect again, later, is heard again
    out = defectmap.learn(tmp_path, "anchor-father-default--c1", RECORDS[0][3][1:], sha(1), "2026-12-16T08:00:00Z")
    assert out[0]["status"] == "learned"


def test_reclassify_is_explicit_and_reversible_and_never_touches_an_owner_row(tmp_path):
    mine = defect("people", "A man leans out of the window.", "high")
    owner = defect("people", "Extra fellow in the doorway.", "high", source="owner")
    review_file(tmp_path, [(sha(1), "plate-lane-day--c1", "still", [mine])])
    review = stillreview.load(tmp_path)
    stillreview.flag(review, sha(1), "plate-lane-day--c1", "still", owner)
    stillreview.save(tmp_path, review)
    defectmap.backfill(tmp_path, apply=True)
    assert sorted((r["kind"], r["source"]) for r in defects.read(tmp_path)) == [("extra_figure", "owner"), ("extra_figure", "review")]
    doc = copy.deepcopy(defectmap.load())                          # the map changes its mind about people on a plate
    doc["version"] += 1
    next(r for r in doc["rules"] if r["id"] == "people-on-plate")["kind"] = "face_in_object"
    seen = defectmap.backfill(tmp_path, apply=True, doc=doc)
    assert seen["status"]["differs"] == 2 and len(defects.read(tmp_path)) == 2       # reported, nothing changed
    before = (tmp_path / defects.REL_LEDGER).read_bytes()
    assert defectmap.backfill(tmp_path, reclassify=True, doc=doc)["status"]["reclassified"] == 1
    assert (tmp_path / defects.REL_LEDGER).read_bytes() == before                    # a dry run
    got = defectmap.backfill(tmp_path, apply=True, reclassify=True, doc=doc)
    assert got["status"]["reclassified"] == 1 and got["status"]["differs"] == 1      # the owner's row stays
    assert (tmp_path / defects.REL_LEDGER).read_bytes().startswith(before)           # appended, never rewritten
    rows = defects.read(tmp_path)
    retiring = next(r for r in rows if r.get("supersedes"))
    assert retiring["reason"].startswith("reclassified by people-on-plate") and "extra_figure -> face_in_object" in retiring["reason"]
    assert sorted((r["kind"], r["source"]) for r in defects.live(rows)) == [("extra_figure", "owner"), ("face_in_object", "review")]
    again = defectmap.backfill(tmp_path, apply=True, reclassify=True, doc=doc)
    assert again["status"]["reclassified"] == 0 and again["status"]["present"] == 1
    back = defectmap.backfill(tmp_path, apply=True, reclassify=True)                 # and back, under the shipped map
    assert back["status"]["reclassified"] == 1
    live = defects.live(defects.read(tmp_path))
    assert sorted((r["kind"], r["source"]) for r in live) == [("extra_figure", "owner"), ("extra_figure", "review")]
    put_back = next(r for r in live if r["source"] == "review")      # a new line that names the row it replaces
    assert put_back["reclassified_from"] == defects.row_hash(next(r for r in rows if r["kind"] == "face_in_object"))
    assert defectmap.backfill(tmp_path, apply=True, reclassify=True)["status"]["reclassified"] == 0


# ---- what is learned: guards, basis, owed, playbook -----------------------------------------------------------------------

def test_rules_from_the_new_kinds_say_what_they_rest_on(tmp_path):
    review_file(tmp_path, RECORDS)
    defectmap.backfill(tmp_path, apply=True)
    rules = learnrules.derive(learnrules.rows_of(tmp_path))
    assert set(rules["guards"]) == {"hands", "extra_figure", "face_in_object", "edge_tear", "off_canon", "prop_object"}
    assert all(set(g) == {"positive", "negative"} for g in rules["guards"].values())   # refsheets takes nothing else
    assert "composition" not in learnrules.GUARDS and "style" not in learnrules.GUARDS  # no fixed clause fits every shot
    assert all(b["basis"] == "symptom" and b["verified_incidents"] == 0 for b in rules["basis"].values())
    assert rules["basis"]["off_canon"]["scopes"] == {"anchor": 1} and rules["basis"]["off_canon"]["recurring"] is False
    assert rules["basis"]["extra_figure"] == {"incidents": 2, "basis": "symptom", "verified_incidents": 0, "causes": {},
                                              "scopes": {"plate": 1, "still": 1}, "recurring": True}
    assert rules["lint"] == []                                      # nothing here has an action word of its own
    assert any(x.startswith("composition (seen 1x): check the framing") for x in rules["review_lines"])
    for k in ("off_canon", "prop_object", "composition", "style", "mask_leak", "heal_patch"):
        assert learnrules.REVIEW[k]
    # one incident each: nothing is owed; the kinds seen twice with no enforced gate are
    assert defects.owed(tmp_path, REG) == [] and defects.owed(tmp_path, REG, pipeline="reference-v1") == ["extra_figure"]
    rep = defectmap.report(tmp_path, registry=REG, pipeline="reference-v1")
    assert rep["owed"] == ["extra_figure"] and rep["ledger"]["prop_object"]["basis"] == "symptom"
    assert rep["ledger"]["extra_figure"]["gate"] == "checkline" and rep["ledger"]["extra_figure"]["enforced"] is False
    assert rep["ledger"]["off_canon"] == {"rows": 2, "incidents": 1, "basis": "symptom", "verified_incidents": 0,
                                          "causes": {}, "scopes": {"anchor": 1}, "gate": None, "enforced": False}


def test_gate_kinds_name_their_gate_and_stay_out_of_owed(tmp_path):
    feats = defects.features({})
    for n in range(3):                                             # rows as the gates write them, many incidents
        defects.append(tmp_path, {"kind": "mask_leak", "key": f"anchor-x{n}-default", "source": "gate", "at": AT,
                                  "features": feats, "detector": "mask_outside", "sha256": sha(n),
                                  "detail": {"pixels": 12, "verdict": "fail"}})
        defects.append(tmp_path, {"kind": "heal_patch", "key": f"plate-y{n}-day", "source": "gate", "at": AT,
                                  "features": feats, "detector": "heal_eligibility", "sha256": sha(10 + n),
                                  "detail": {"reason": "an edge crosses the selection"}})
    for pipeline in (None, "legacy", "reference-v1"):
        assert defects.owed(tmp_path, REG, pipeline=pipeline) == []
    for kind, gate, name in (("mask_leak", "importcheck", "mask-outside"), ("heal_patch", "patchgate", "heal-eligibility")):
        m = learnrules.mapping(kind, "reference-v1")
        assert (m["gate"], m["gate_name"], m["enforced"], m["guard"]) == (gate, name, True, None)
        assert m["review"] and m["regenerate"][-1] == "swap_shot" and m["playbook"]["routing"]
    rules = learnrules.derive(defects.read(tmp_path))
    assert rules["guards"] == {} and rules["lint"] == [] and len(rules["review_lines"]) == 2
    assert [e["named_gate"] for e in rules["registry"]] == ["importcheck", "patchgate"]
    rep = defectmap.report(tmp_path, registry=REG)                  # a gate row's detail is an object: it still reads
    assert rep["ledger"]["mask_leak"]["incidents"] == 3 and rep["ledger"]["mask_leak"]["enforced"] is True


def test_every_new_kind_maps_to_constraint_prompt_reference_routing_gate_recipe_and_fixture():
    assert learnrules.playbook_problems() == []
    book = learnrules.playbook()
    assert set(book) == {"off_canon", "prop_object", "composition", "style", "mask_leak", "heal_patch"}
    kinds = defects.load()["kinds"]
    for k, e in book.items():
        m = learnrules.mapping(k)
        assert m["kind"] == k and m["about"] and m["review"] and m["playbook"] == e
        assert all(e[f].strip() for f in learnrules.PLAYBOOK_FIELDS) and set(e["scope"]) <= set(defectmap.SCOPES)
        assert m["regenerate"] == checkline.recipes()["recipes"][k] + ["swap_shot"]
        assert checkline.next_fix(k, 1) == checkline.recipes()["recipes"][k][0]
        assert e["gate"].lower().startswith("no automated gate") == (kinds[k]["gate"] is None)   # told truthfully
    assert learnrules.mapping("off-canon")["guard"]["positive"].startswith("costume, props")
    assert learnrules.mapping("composition")["guard"] is None and learnrules.mapping("hands")["playbook"] is None
    assert learnrules.mapping("identity", "reference-v1")["unenforced_why"] and learnrules.mapping("identity")["enforced"]
    with pytest.raises(ValueError, match="not one of"):
        learnrules.mapping("sparkles")
    assert checkline.recipes()["schema"] == "eav.fix-recipes/1"     # checkline still reads the file as it did


def test_a_playbook_that_claims_a_gate_or_a_fixture_it_does_not_have_is_a_problem(monkeypatch):
    doc = copy.deepcopy(checkline.recipes())
    book = doc["playbook"]["kinds"]
    book["off_canon"]["gate"] = "checkline catches it"            # a fake gate
    book["style"]["fixture"] = "tests/test_defectmap.py::test_no_such_test"
    book["composition"]["routing"] = " "
    book["sparkles"] = dict(book["style"])
    book["prop_object"]["scope"] = ["poster"]
    monkeypatch.setattr(checkline, "recipes", lambda: doc)
    bad = learnrules.playbook_problems()
    for want in ("off_canon: its gate text and references/defect-kinds.json disagree", "style: fixture",
                 "composition: routing is empty", "sparkles: not a kind", "prop_object: scope"):
        assert any(m.startswith(want) for m in bad), (want, bad)


# ---- the commands -----------------------------------------------------------------------------------------------------

def test_still_review_wiring_keeps_unknown_kinds_instead_of_dropping_them(tmp_path, capsys):
    review_file(tmp_path, RECORDS[2:3] + RECORDS[5:6])
    rec = types.SimpleNamespace(root=tmp_path)
    unlearned = cli._learn_review(rec, "plate-lane-day--c1", RECORDS[2][3], sha(3), AT, job="sheets-x-l1")
    assert unlearned == ["geometry"]
    assert cli._learn_review(rec, "f01s004-3-t1", RECORDS[5][3], sha(6), AT) == []
    rows = defects.read(tmp_path)
    assert [(r["kind"], r["scope"]) for r in rows] == [("extra_figure", "plate"), ("prop_object", "plate"), ("edge_tear", "clip")]
    assert rows[0]["features"]["cast_count"] == 0 and rows[0]["job"] == "sheets-x-l1"
    assert [e["reviewer_kind"] for e in defectmap.read_unclassified(tmp_path)] == ["geometry"]
    cli._print_unlearned(unlearned)
    out = capsys.readouterr().out
    assert "learning/unclassified.jsonl" in out and "geometry" in out and "learn-report" in out
    cli._print_unlearned([])
    assert capsys.readouterr().out == ""


def test_learn_commands(tmp_path, capsys):
    review_file(tmp_path, RECORDS)
    root = str(tmp_path)
    assert cli.main(["learn-backfill", "--root", root]) == 0
    out = capsys.readouterr().out
    assert "dry run: nothing written" in out and "learned 9" in out and "unclassified 2" in out
    assert "reviewer kind off-canon: learned 2" in out and "learn-backfill --root" in out and "--apply" in out
    assert not (tmp_path / "learning").exists()
    assert cli.main(["learn-backfill", "--root", root, "--scope", "anchor", "--scope", "plate"]) == 0
    assert "8 reviewer defect(s) of scope anchor, plate" in capsys.readouterr().out
    assert cli.main(["learn-backfill", "--root", root, "--apply"]) == 0
    assert "APPLIED" in capsys.readouterr().out
    ledger = (tmp_path / defects.REL_LEDGER).read_bytes()
    assert cli.main(["learn-backfill", "--root", root, "--apply"]) == 0
    assert "present 9" in capsys.readouterr().out and (tmp_path / defects.REL_LEDGER).read_bytes() == ledger

    assert cli.main(["learn-report", "--root", root]) == 0
    out = capsys.readouterr().out
    assert "2 reviewer defect(s) unclassified, 0 resolved" in out
    assert "unclassified 'geometry': 1 on 1 key(s) (plate 1)" in out and "unclassified 'other': 1" in out
    assert "references/defect-map.json" in out and "off_canon: 1 incident(s) in 2 row(s), symptom only, no gate; anchor 1" in out
    assert "owed (two incidents or more" in out and out.count("symptom only") == 7

    assert cli.main(["learn", "--root", root]) == 0
    out = capsys.readouterr().out
    assert "from symptoms alone (no verified cause): hands, extra_figure" in out and "2 reviewer defect(s) are unclassified" in out
    rules = json.loads((tmp_path / "learning" / "rules.json").read_text(encoding="utf-8"))
    assert rules["basis"]["prop_object"]["basis"] == "symptom" and "off_canon" in rules["guards"]

    target = next(r for r in defects.read(tmp_path) if r["kind"] == "prop_object")
    h = defects.row_hash(target)
    (tmp_path / "review" / "wires.md").write_text("the plate prompt named no sky; the model drew telegraph wires\n")
    base = ["learn-cause", "--root", root, "--cause", "prompt_wording", "--verified-by", "root"]
    assert cli.main(base + ["--row", h[:12], "--evidence", "review/missing.md"]) == 2
    assert "names no file" in capsys.readouterr().out
    assert cli.main(base + ["--row", "deadbeefdead", "--evidence", "review/wires.md"]) == 2
    assert "names 0 live symptom row(s)" in capsys.readouterr().out
    assert cli.main(base + ["--row", h[:4], "--evidence", "review/wires.md"]) == 2      # too short to name a row
    capsys.readouterr()
    assert cli.main(["learn-cause", "--root", root, "--row", h[:12], "--cause", "a hunch", "--verified-by", "root",
                     "--evidence", "review/wires.md"]) == 2
    assert "not one of" in capsys.readouterr().out
    assert defects.verified_causes(defects.read(tmp_path)) == {}
    assert cli.main(base + ["--row", h[:12], "--evidence", "review/wires.md", "--note", "no sky named",
                            "--at", "2026-12-15T11:00:00+00:00"]) == 0
    assert "cause prompt_wording, verified by root" in capsys.readouterr().out
    assert defects.verified_causes(defects.read(tmp_path))[h][0]["evidence"] == "review/wires.md"
    assert cli.main(["learn-report", "--root", root, "--kind", "prop_object"]) == 0
    out = capsys.readouterr().out
    assert "prop_object: 1 incident(s) in 1 row(s), verified cause on 1 (prompt_wording 1), no gate; plate 1" in out
    assert f"row {h[:12]} plate-lane-day (review, {AT}); cause prompt_wording: Overhead wires" in out
    assert '"regenerate"' in out and "local_heal_if_eligible" in out
    assert cli.main(["learn", "--root", root]) == 0
    capsys.readouterr()
    rules = json.loads((tmp_path / "learning" / "rules.json").read_text(encoding="utf-8"))
    assert rules["basis"]["prop_object"] == {"incidents": 1, "basis": "verified_cause", "verified_incidents": 1,
                                             "causes": {"prompt_wording": 1}, "scopes": {"plate": 1}, "recurring": False}


def test_the_shipped_registry_and_taxonomy_agree():
    assert lessons_registry.problems() == []
    for e in lessons_registry.load()["lessons"]:
        assert e.get("defect_kind") is None or e["defect_kind"] in defects.kinds()
