"""defects: the typed defect taxonomy (references/defect-kinds.json) and the append-only ledger learning/defects.jsonl."""
import json

import pytest

from eav import defects, stillreview

KINDS = ("hands", "fingers", "limbs", "legs", "gesture", "extra_figure", "floating_part", "identity", "costume", "hair_edge",
         "face_in_object", "lettering", "blood_violence", "edge_tear", "ghosting", "pronunciation", "pacing", "audio",
         "ref_paste", "black_bands",   # Task R: lessons 1 and 9 of the 14 Dec batch
         "lexical_object")             # Task R: lesson 15 (a bald crown drew a king's crown)
KINDS_V1 = KINDS                       # the 21 kinds of eav.defect-kinds/1: /2 changes none of them and adds after them
KINDS = KINDS_V1 + ("off_canon", "prop_object", "composition", "style",   # /2: the still reviewers' own words
                    "mask_leak", "heal_patch")                            # /2: gate rows of the reference fixes


def row(kind="hands", key="s1-1", source="review", at="2026-12-14T10:00:00+00:00", **kw):
    shot = {"subject": "Kailas holding a brass lamp", "framing": "medium", "bible_refs": ["kailas"]}
    return {"kind": kind, "key": key, "source": source, "at": at, "features": defects.features(shot), **kw}


def test_all_20_kinds_present():
    doc = json.loads(defects.PATH.read_text(encoding="utf-8"))
    assert doc["schema"] == "eav.defect-kinds/2"            # /2 only adds: tests/test_defect_taxonomy_v2.py
    assert tuple(doc["kinds"]) == KINDS and tuple(doc["kinds"])[:21] == KINDS_V1
    assert defects.KINDS == KINDS
    for k, v in doc["kinds"].items():
        assert isinstance(v["aliases"], list)
        assert v["gate"] is None or isinstance(v["gate"], str)


def test_gates_named_exist():
    import importlib
    for k, v in defects.load()["kinds"].items():
        if v["gate"] and v["gate"] != "stills-gate":
            importlib.import_module(f"eav.{v['gate']}")


def test_aliases_and_stillreview_kinds_normalize():
    assert defects.normalize("Hand") == "hands"
    assert defects.normalize("a sixth FINGER on the left hand") in ("fingers", "hands")
    assert defects.normalize("fingers") == "fingers"
    assert defects.normalize("anatomy") == "limbs"
    assert defects.normalize("text") == "lettering"
    assert defects.normalize("extra_figure") == "extra_figure"
    assert defects.normalize("extra figure") == "extra_figure"
    assert defects.normalize("identity") == "identity"
    assert defects.normalize("blood") == "blood_violence"
    assert defects.normalize("nothing here") is None
    assert defects.normalize("") is None
    assert defects.normalize("handsome") is None          # whole words only
    for k in stillreview.HIGH_KINDS:                       # every still-review kind is a known kind or explicitly None
        assert defects.normalize(k) in KINDS + (None,)


def test_features_shape():
    f = defects.features({"subject": "Two Men hold a rope", "framing": "wide", "bible_refs": ["a"]})
    assert set(f) == {"framing", "cast_count", "action_words", "hands_visible"}
    assert f["framing"] == "wide"
    assert f["cast_count"] == 1
    assert "hold" in f["action_words"]
    assert f["hands_visible"] is True
    g = defects.features({"subject": "an empty courtyard at dusk", "framing": "close-up of a door"})
    assert g == {"framing": "close", "cast_count": 0, "action_words": [], "hands_visible": False}


def test_append_is_append_only_and_dedupes(tmp_path):
    assert defects.append(tmp_path, row()) is True
    path = tmp_path / "learning" / "defects.jsonl"
    before = path.read_bytes()
    assert defects.append(tmp_path, row()) is False             # an exact duplicate
    assert path.read_bytes() == before
    assert defects.append(tmp_path, row(key="s1-2")) is True
    after = path.read_bytes()
    assert after.startswith(before)                             # the earlier bytes are unchanged
    assert [r["key"] for r in defects.read(tmp_path)] == ["s1-1", "s1-2"]
    assert defects.append(tmp_path, row(kind="anatomy", key="s1-3")) is True   # an alias is stored as its kind
    assert defects.read(tmp_path)[-1]["kind"] == "limbs"


def test_append_checks_the_row(tmp_path):
    with pytest.raises(ValueError):
        defects.append(tmp_path, row(source="robot"))
    with pytest.raises(ValueError):
        defects.append(tmp_path, {k: v for k, v in row().items() if k != "features"})
    with pytest.raises(ValueError):
        defects.append(tmp_path, row(key=""))
    assert not (tmp_path / "learning" / "defects.jsonl").exists()


def test_unknown_kind_refused(tmp_path):
    with pytest.raises(ValueError, match="kind"):
        defects.append(tmp_path, row(kind="sparkles"))
    assert defects.read(tmp_path) == []


def test_read_refuses_a_damaged_line(tmp_path):
    defects.append(tmp_path, row())
    with open(tmp_path / "learning" / "defects.jsonl", "a", encoding="utf-8") as f:
        f.write("{not json\n")
    with pytest.raises(ValueError):
        defects.read(tmp_path)


def test_owed_needs_two_incidents_and_no_enforced_gate(tmp_path):
    reg = {"schema": "eav.lessons-registry/1", "lessons": []}
    defects.append(tmp_path, row(kind="face_in_object", key="a"))
    assert defects.owed(tmp_path, reg) == []                     # one hit owes nothing
    defects.append(tmp_path, row(kind="face_in_object", key="a", source="gate", detector="x"))
    assert defects.owed(tmp_path, reg) == []                     # the same still again is the same incident
    defects.append(tmp_path, row(kind="face_in_object", key="b"))
    assert defects.owed(tmp_path, reg) == ["face_in_object"]     # two incidents, no gate, no registry entry
    defects.append(tmp_path, row(kind="identity", key="c"))
    defects.append(tmp_path, row(kind="identity", key="d"))
    assert "identity" not in defects.owed(tmp_path, reg)          # identitygate runs on a legacy title
    assert "identity" in defects.owed(tmp_path, reg, pipeline="reference-v1")   # Task R: not on reference-v1
    reg["lessons"].append({"id": "LR-900", "defect_kind": "face_in_object", "status": "gated",
                           "gate": {"kind": "lint", "ref": "R4"}})
    assert defects.owed(tmp_path, reg) == []                     # a gated registry entry for the kind pays it


def test_open_registry_entry_keeps_the_hold(tmp_path):
    # review I5: an open entry with no gate is a lesson written down, not a gate
    for k in ("a", "b"):
        defects.append(tmp_path, row(kind="face_in_object", key=k))
    for e in ({"id": "LR-901", "defect_kind": "face_in_object", "status": "open", "gate": None},
              {"id": "LR-902", "defect_kind": "face_in_object", "status": "gated", "gate": None}):
        assert defects.owed(tmp_path, {"lessons": [e]}) == ["face_in_object"]


def test_a_gate_that_does_not_run_on_reference_v1_keeps_the_hold(tmp_path):
    # review I5: hands' stills gate, extra_figure, lettering, blood_violence and pronunciation name gates that do not
    # catch the kind on a reference-v1 title (unenforced)
    doc = defects.load()["kinds"]
    for k in ("hands", "extra_figure", "lettering", "blood_violence", "pronunciation"):
        assert "reference-v1" in doc[k]["unenforced"] and doc[k]["unenforced_why"]
        assert defects.enforced(k) is True and defects.enforced(k, "reference-v1") is False
    assert defects.enforced("identity", "reference-v1") is False and defects.enforced("face_in_object") is False
    for k in ("identity", "costume", "edge_tear"):   # Task R: marked unenforced on reference-v1, as the reviewer recommended
        assert defects.enforced(k) is True and defects.enforced(k, "reference-v1") is False and doc[k]["unenforced_why"]
    assert defects.enforced("ref_paste", "reference-v1") is True and defects.enforced("black_bands") is True
    for k in ("a", "b"):
        defects.append(tmp_path, row(kind="hands", key=k))
    assert defects.owed(tmp_path, {"lessons": []}, pipeline="reference-v1") == ["hands"]
    assert defects.owed(tmp_path, {"lessons": []}) == []        # the legacy pipeline runs the stills gate


def test_retire_takes_a_row_out_without_rewriting(tmp_path):
    first = row(kind="face_in_object", key="a")
    defects.append(tmp_path, first)
    defects.append(tmp_path, row(kind="face_in_object", key="b"))
    assert defects.owed(tmp_path, {"lessons": []}) == ["face_in_object"]
    before = (tmp_path / defects.REL_LEDGER).read_bytes()
    with pytest.raises(ValueError):
        defects.retire(tmp_path, first, "", "2026-12-14T11:00:00+00:00", source="review")
    assert defects.retire(tmp_path, first, "the reviewer misread it", "2026-12-14T11:00:00+00:00", source="review")
    after = (tmp_path / defects.REL_LEDGER).read_bytes()
    assert after.startswith(before)                              # appended, never rewritten
    rows = defects.read(tmp_path)
    assert len(rows) == 3 and [r["key"] for r in defects.live(rows)] == ["b"]
    assert defects.owed(tmp_path, {"lessons": []}) == []
    tagged = [{**r, "_origin": "/x"} for r in rows]               # an in-memory tag never changes a row's hash
    assert [r["key"] for r in defects.live(tagged)] == ["b"]


def test_kinds_are_read_lazily_and_new_aliases(monkeypatch, tmp_path):
    from eav import shotlint
    monkeypatch.setattr(defects, "PATH", tmp_path / "missing.json")
    with pytest.raises((OSError, ValueError)):
        defects.kinds()                                           # read on use, not at import
    sp = {"shots": [{"n": 1, "start": 0, "end": 5, "subject": "four men argue", "bible_refs": []}], "seconds": 5}
    assert shotlint.lint(sp) == [] and "V2" in [c for c, _ in shotlint.lint(sp, pipeline="reference-v1")]
    monkeypatch.undo()                                            # (the subprocess test in test_shotlint_reference
                                                                  # imports the CLI itself with the file missing)
    for text, kind in (("a beard on clean-shaven Kailas", "identity"), ("goatee added", "identity"),
                       ("faces in coins and windows", "face_in_object"), ("headless figure", "limbs"),
                       ("period", None), ("object", None)):
        assert defects.normalize(text) == kind, text
    assert defects.make_row("object", "s1-1", "review", {"subject": "x"}, "2026-12-14T10:00:00+00:00",
                            strict=False) is None
    with pytest.raises(ValueError):
        defects.make_row("object", "s1-1", "review", {"subject": "x"}, "2026-12-14T10:00:00+00:00")


def test_make_row_for_still_review_wiring(tmp_path):
    r = defects.make_row("anatomy", "s1-1", "review", {"subject": "Kailas holds a lamp"}, "2026-12-14T00:00:00+00:00",
                         severity="high", detail="an arm joined to nothing")
    assert r["kind"] == "limbs" and r["features"]["action_words"] == ["hold"] and r["severity"] == "high"
    assert defects.append(tmp_path, r) is True
    with pytest.raises(ValueError):
        defects.make_row("object", "s1-1", "review", {}, "2026-12-14T00:00:00+00:00")


def test_only_the_same_or_a_higher_authority_retires_a_row(tmp_path):
    # re-review N2: a gate retired an owner's ghosting flag and lifted the owed hold
    owner = [row(kind="ghosting", key=k, source="owner") for k in ("a", "b")]
    for r in owner:
        defects.append(tmp_path, r)
    assert defects.owed(tmp_path, {"lessons": []}) == ["ghosting"]
    at = "2026-12-14T12:00:00+00:00"
    for src in ("gate", "review"):
        with pytest.raises(ValueError, match="cannot retire"):
            defects.retire(tmp_path, owner[0], "looked fine to me", at, source=src)
    with pytest.raises(ValueError, match="resolution"):
        defects.retire(tmp_path, owner[0], "looked fine to me", at, source="owner")
    with pytest.raises(ValueError, match="resolution"):
        defects.retire(tmp_path, owner[0], "x", at, source="owner", resolution={"quote": "fine"})
    with pytest.raises(TypeError):
        defects.retire(tmp_path, owner[0], "x", at)                 # who retires it is never defaulted
    assert defects.owed(tmp_path, {"lessons": []}) == ["ghosting"]
    # a lower authority appended by hand retires nothing either: live() checks again on read
    forged = {"kind": "ghosting", "key": "a", "source": "gate", "at": at, "features": owner[0]["features"],
              "supersedes": defects.row_hash(owner[0]), "reason": "looked fine"}
    defects.append(tmp_path, forged)
    assert defects.owed(tmp_path, {"lessons": []}) == ["ghosting"]
    # the owner's recorded resolution retires it
    res = {"quote": "The ghosting on f01s004-2 is fine, it is the mist.", "recorded_in": "docs/OWNER_TASKS.md"}
    assert defects.retire(tmp_path, owner[0], "owner resolved it", at, source="owner", resolution=res)
    assert defects.owed(tmp_path, {"lessons": []}) == []
    # a gate retires its own false event; a review row is retired by review or owner, never by a gate
    g = row(kind="blood_violence", key="c", source="gate", detector="blood_red")
    rv = row(kind="hands", key="d", source="review")
    for r in (g, rv):
        defects.append(tmp_path, r)
    assert defects.retire(tmp_path, g, "red blouse, not blood", at, source="gate")
    with pytest.raises(ValueError, match="cannot retire"):
        defects.retire(tmp_path, rv, "detector says fine", at, source="gate")
    with pytest.raises(ValueError, match="not in this ledger"):
        defects.retire(tmp_path, row(kind="hands", key="zz"), "never recorded", at, source="owner", resolution=res)
    keys = {(r["kind"], r["key"]) for r in defects.live(defects.read(tmp_path))}
    assert keys == {("ghosting", "b"), ("hands", "d")}
