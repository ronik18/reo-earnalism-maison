"""The defect taxonomy /2 (15 Dec 2026): it only adds to /1, matches names with their separators folded, tells a symptom
from a verified root cause, and never lets one incident block anything."""
import hashlib
import json

import pytest

from eav import defects, learnrules, lessons_registry

V1_KINDS = ("hands", "fingers", "limbs", "legs", "gesture", "extra_figure", "floating_part", "identity", "costume",
            "hair_edge", "face_in_object", "lettering", "blood_violence", "edge_tear", "ghosting", "pronunciation",
            "pacing", "audio", "ref_paste", "black_bands", "lexical_object")
NEW_KINDS = ("off_canon", "prop_object", "composition", "style", "mask_leak", "heal_patch")
# sha256 of the 21 kinds' entries (json, sorted keys) as committed under eav.defect-kinds/1: /2 changes none of them
V1_DIGEST = "7c9f9c2653982ecf463c8b116e46c91d308bc2365d076f5b789b625fe8667b7f"
AT = "2026-12-15T10:00:00+00:00"
REG = {"schema": "eav.lessons-registry/1", "lessons": []}


def row(kind="hands", key="s1-1", source="review", at=AT, **kw):
    shot = {"subject": "Kailas holding a brass lamp", "framing": "medium", "bible_refs": ["kailas"]}
    return {"kind": kind, "key": key, "source": source, "at": at, "features": defects.features(shot), **kw}


def evidence(root, name="review/cause-notes.md"):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("the prompt asked for a full figure but named no feet\n", encoding="utf-8")
    return name


# ---- /2 only adds -------------------------------------------------------------------------------------------------

def test_v2_keeps_every_v1_kind_byte_for_byte_and_adds_after_them():
    doc = defects.load()
    assert doc["schema"] == "eav.defect-kinds/2" == defects.SCHEMA and defects.SCHEMAS[0] == "eav.defect-kinds/1"
    assert tuple(doc["kinds"]) == V1_KINDS + NEW_KINDS            # a new kind goes at the end: whole-word order is kept
    old = {k: doc["kinds"][k] for k in V1_KINDS}
    assert hashlib.sha256(json.dumps(old, sort_keys=True, ensure_ascii=False).encode()).hexdigest() == V1_DIGEST
    assert [c["schema"] for c in doc["changes"]] == ["eav.defect-kinds/1", "eav.defect-kinds/2"]
    for k in NEW_KINDS:
        assert doc["kinds"][k]["about"] and isinstance(doc["kinds"][k]["aliases"], list)


def test_a_v1_file_and_rows_written_under_it_still_read(tmp_path, monkeypatch):
    v2 = defects.load()
    v1 = {"schema": "eav.defect-kinds/1", "about": "the older file", "kinds": {k: v2["kinds"][k] for k in V1_KINDS}}
    p = tmp_path / "defect-kinds.json"
    p.write_text(json.dumps(v1), encoding="utf-8")
    old_row = {"at": "2026-12-15T02:52:46Z", "detail": "Fringe of white hair on one side only.",   # a real row's shape
               "features": {"action_words": [], "cast_count": 1, "framing": "unknown", "hands_visible": False},
               "job": "sheets-x-l1of5", "key": "anchor-kailas-everyday", "kind": "identity", "severity": "low",
               "sha256": "0c" * 32, "source": "review"}
    root = tmp_path / "title"
    monkeypatch.setattr(defects, "PATH", p)
    assert defects.kinds() == V1_KINDS and defects.causes() == {}
    assert defects.normalize("extra-figure") == "extra_figure" and defects.normalize("off-canon") is None
    assert defects.append(root, old_row) is True
    with pytest.raises(ValueError, match="names none"):          # a /1 taxonomy has no causes to verify against
        defects.verify_cause(root, old_row, "prompt_wording", "root", evidence(root), AT)
    monkeypatch.undo()                                            # the same ledger under /2: read, checked, counted
    assert defects.read(root) == [old_row] and defects.live(defects.read(root)) == [old_row]
    assert defects._check(old_row)["kind"] == "identity"
    assert defects.append(root, old_row) is False                 # still the same line
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"schema": "eav.defect-kinds/3", "kinds": {}}), encoding="utf-8")
    with pytest.raises(ValueError, match="not an eav.defect-kinds/2"):
        defects.load(bad)


# ---- names: exact with separators folded, then whole words, never substrings ----------------------------------------

def test_separators_are_folded_for_the_exact_match_only():
    for text in ("extra-figure", "extra_figure", "extra figure", "Extra Figure", "EXTRA--FIGURE", " extra  figure "):
        assert defects.exact(text) == "extra_figure" == defects.normalize(text), text
    for text, kind in (("off-canon", "off_canon"), ("off_canon", "off_canon"), ("Off Canon", "off_canon"),
                       ("blood-violence", "blood_violence"), ("face_in_object", "face_in_object"),
                       ("face-in-object", "face_in_object"), ("see through", "ghosting"), ("off model", "identity"),
                       ("composition", "composition"), ("style", "style"), ("mask-leak", "mask_leak"),
                       ("heal patch", "heal_patch"), ("prop", "prop_object")):
        assert defects.exact(text) == kind, text
    assert defects.fold("Extra__Figure--x") == "extra figure x" and defects.fold(None) == ""
    # the whole-word pass keeps hyphens: a hyphenated word is not its parts
    assert defects.normalize("a hand-painted sign") is None and defects.exact("hand-painted") is None
    assert defects.normalize("a sixth finger on the left hand") == "hands"        # as before: whole words, taxonomy order
    assert defects.words("costume is off-canon") == "costume" and defects.words("the lamp is off-canon") == "off_canon"


def test_nothing_is_matched_by_substring_and_ambiguous_reviewer_words_are_not_aliases():
    for text in ("handsome", "stylebook", "canonical", "propeller", "decomposition", "objectionable", "croppedness"):
        assert defects.normalize(text) is None, text
    # the reviewers' object, people, face(s), other and geometry are the map's business (scope and detail decide):
    for text in ("object", "people", "face", "faces", "other", "geometry", "period"):
        assert defects.normalize(text) is None, text
    assert defects.make_row("object", "s1-1", "review", {}, AT, strict=False) is None


def test_every_text_a_v1_taxonomy_resolved_resolves_the_same():
    # each v1 kind id and alias, in its hyphen, underscore and space spellings, still names its own kind
    doc = defects.load()["kinds"]
    first = {}
    for k in V1_KINDS:                                            # v1's own rule: the first kind in order wins
        for name in [k] + doc[k]["aliases"]:
            first.setdefault(defects.fold(name), k)
    for folded, k in first.items():
        for text in (folded, folded.replace(" ", "_"), folded.replace(" ", "-")):
            assert defects.normalize(text) == k, text


# ---- gates, told truthfully ---------------------------------------------------------------------------------------

def test_new_gate_kinds_name_a_real_gate_and_reviewer_kinds_name_none():
    import importlib
    doc = defects.load()["kinds"]
    assert (doc["mask_leak"]["gate"], doc["mask_leak"]["gate_name"]) == ("importcheck", "mask-outside")
    assert doc["mask_leak"]["enforced_at"] == ["import", "pick", "reference freeze"]
    assert (doc["heal_patch"]["gate"], doc["heal_patch"]["gate_name"]) == ("patchgate", "heal-eligibility")
    for k in ("mask_leak", "heal_patch"):
        importlib.import_module(f"eav.{doc[k]['gate']}")            # the gate is a module that exists
        assert defects.enforced(k) and defects.enforced(k, "reference-v1") and defects.gate_of(k) == doc[k]["gate"]
    for k in ("off_canon", "prop_object", "composition", "style"):  # seen by the still review only: that is no gate
        assert doc[k]["gate"] is None and not defects.enforced(k) and not defects.enforced(k, "reference-v1")


# ---- one incident never blocks; owed() is what it was -----------------------------------------------------------------

def test_one_incident_owes_nothing_and_makes_no_hard_rule(tmp_path):
    for c in ("c1", "c2", "c3"):                                   # three candidates of one sheet: one incident
        defects.append(tmp_path, row("off_canon", "anchor-father-default", sha256=c * 32, scope="anchor",
                                     detail=f"a waistcoat instead of a plain vest ({c})"))
    assert defects.owed(tmp_path, REG) == [] == defects.owed(tmp_path, REG, pipeline="reference-v1")
    rules = learnrules.derive(learnrules.rows_of(tmp_path))
    assert rules["lint"] == [] and not [x for x in rules["lint"] if x["level"] == "hard"]
    b = rules["basis"]["off_canon"]
    assert b == {"incidents": 1, "basis": "symptom", "verified_incidents": 0, "causes": {}, "scopes": {"anchor": 1},
                 "recurring": False}
    prop = rules["registry"][0]                                    # proposed open: a proposal is never a gate
    assert (prop["status"], prop["gate"], prop["incidents"], prop["basis"]) == ("open", None, 1, "symptom")
    assert "off_canon (seen 1x)" in rules["review_lines"][0]
    defects.append(tmp_path, row("off_canon", "plate-lane-day", scope="plate"))     # a second incident
    assert defects.owed(tmp_path, REG) == ["off_canon"] == defects.owed(tmp_path, REG, pipeline="reference-v1")
    two = learnrules.derive(learnrules.rows_of(tmp_path))["basis"]["off_canon"]
    assert two["recurring"] is True and two["scopes"] == {"anchor": 1, "plate": 1} and two["basis"] == "symptom"
    assert defects.OWED_AT == 2 == learnrules.HARD_AT


def test_owed_is_unchanged_for_the_v1_kinds(tmp_path):
    # the expectations of tests/test_defects.py, on a ledger that also holds /2 kinds
    for k in V1_KINDS + NEW_KINDS:
        for key in ("a", "b"):
            defects.append(tmp_path, row(k, key))
    legacy = defects.owed(tmp_path, REG)
    ref = defects.owed(tmp_path, REG, pipeline="reference-v1")
    no_gate = ["face_in_object", "fingers", "floating_part", "gesture", "ghosting", "hair_edge", "legs", "limbs"]
    new_owed = ["composition", "off_canon", "prop_object", "style"]
    assert legacy == sorted(no_gate + new_owed)
    assert ref == sorted(no_gate + new_owed + ["blood_violence", "costume", "edge_tear", "extra_figure", "hands",
                                               "identity", "lettering", "pronunciation"])
    for k in ("mask_leak", "heal_patch", "ref_paste", "black_bands", "lexical_object", "pacing", "audio"):
        assert k not in ref and k not in legacy                    # an enforced gate: never owed, however often seen
    paid = {"lessons": [{"id": "LR-900", "defect_kind": "off_canon", "status": "gated",
                         "gate": {"kind": "lint", "ref": "R4"}}]}
    assert "off_canon" not in defects.owed(tmp_path, paid) and "prop_object" in defects.owed(tmp_path, paid)
    opened = {"lessons": [{"id": "LR-901", "defect_kind": "off_canon", "status": "open", "gate": None}]}
    assert "off_canon" in defects.owed(tmp_path, opened)           # a lesson written down is not a gate


# ---- a row is a symptom; a root cause is verified, by someone, with evidence ------------------------------------------

def test_verified_cause_is_explicit_validated_and_never_counted_as_an_incident(tmp_path):
    a, b = row("composition", "anchor-deputy-default", detail="feet cut off"), row("composition", "anchor-kusum-default")
    for r in (a, b):
        defects.append(tmp_path, r)
    assert defects.verified_causes(defects.read(tmp_path)) == {}   # nothing infers a cause from a symptom row
    ev = evidence(tmp_path)
    before = (tmp_path / defects.REL_LEDGER).read_bytes()
    for kw, msg in (({"cause": "because"}, "not one of"), ({"verified_by": " "}, "verified_by is empty"),
                    ({"evidence": ""}, "evidence is empty"), ({"evidence": "review/no-such-file.md"}, "names no file"),
                    ({"source": "gate"}, "never by a gate"), ({"cause": ""}, "cause is empty")):
        args = {"cause": "prompt_wording", "verified_by": "root", "evidence": ev, "source": "review", **kw}
        with pytest.raises(ValueError, match=msg):
            defects.verify_cause(tmp_path, a, args["cause"], args["verified_by"], args["evidence"], AT,
                                 source=args["source"])
    with pytest.raises(ValueError, match="not a live symptom row"):
        defects.verify_cause(tmp_path, row("composition", "never-recorded"), "prompt_wording", "root", ev, AT)
    assert (tmp_path / defects.REL_LEDGER).read_bytes() == before  # a refused cause writes nothing
    assert defects.verify_cause(tmp_path, a, "prompt_wording", "root + review sub-agent", ev + "#line-1", AT,
                                note="the sheet brief said full figure but did not name the feet") is True
    assert defects.verify_cause(tmp_path, a, "prompt_wording", "root + review sub-agent", ev + "#line-1", AT,
                                note="the sheet brief said full figure but did not name the feet") is False
    after = (tmp_path / defects.REL_LEDGER).read_bytes()
    assert after.startswith(before)                                # appended, never rewritten
    rows = defects.read(tmp_path)
    assert len(rows) == 3 and defects.live(rows) == [a, b]         # the note is not a symptom row
    got = defects.verified_causes(rows)
    assert list(got) == [defects.row_hash(a)]
    assert got[defects.row_hash(a)] == [{"cause": "prompt_wording", "verified_by": "root + review sub-agent",
                                         "evidence": ev + "#line-1", "at": AT, "source": "review",
                                         "note": "the sheet brief said full figure but did not name the feet"}]
    assert defects.owed(tmp_path, REG) == ["composition"]          # two incidents before and after: a note adds none
    rules = learnrules.derive(learnrules.rows_of(tmp_path))
    assert rules["basis"]["composition"] == {"incidents": 2, "basis": "verified_cause", "verified_incidents": 1,
                                             "causes": {"prompt_wording": 1}, "scopes": {}, "recurring": True}
    assert rules["registry"][0]["basis"] == "verified_cause" and rules["registry"][0]["incidents"] == 2
    with pytest.raises(ValueError, match="not a live symptom row"):    # a note is not itself a symptom to verify
        defects.verify_cause(tmp_path, rows[2], "prompt_wording", "root", ev, AT)


def test_a_cause_cannot_ride_in_on_a_row_and_a_forged_note_verifies_nothing(tmp_path):
    a = row("style", "plate-x-day")
    defects.append(tmp_path, a)
    vc = {"cause": "model_limit", "verified_by": "root", "evidence": "x.md"}
    for bad in (row("style", "plate-y-day", verified_cause=vc),                        # no `verifies`
                row("style", "plate-x-day", verifies=defects.row_hash(a)),             # no cause
                row("style", "plate-x-day", verifies="abc", verified_cause=vc),        # not a hash
                row("style", "plate-x-day", source="gate", verifies=defects.row_hash(a), verified_cause=vc),
                row("style", "plate-x-day", verifies=defects.row_hash(a), verified_cause={**vc, "cause": "vibes"}),
                row("style", "plate-x-day", verifies=defects.row_hash(a), verified_cause={**vc, "extra": 1}),
                row("style", "plate-x-day", verifies=defects.row_hash(a), verified_cause=vc, supersedes="0" * 64)):
        with pytest.raises(ValueError):
            defects.append(tmp_path, bad)
    assert defects.read(tmp_path) == [a]
    # written by hand past `append`: read back, a gate's note, a note for another key and a malformed one verify nothing
    forged = [row("style", "plate-x-day", source="gate", verifies=defects.row_hash(a), verified_cause=vc),
              row("style", "plate-other-day", verifies=defects.row_hash(a), verified_cause=vc),
              row("style", "plate-x-day", verifies=defects.row_hash(a), verified_cause={"cause": "model_limit"})]
    with open(tmp_path / defects.REL_LEDGER, "a", encoding="utf-8") as f:
        for r in forged:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    rows = defects.read(tmp_path)
    assert defects.verified_causes(rows) == {} and defects.live(rows) == [a]
    assert learnrules.derive(rows)["basis"]["style"]["basis"] == "symptom"


def test_a_cause_is_reversible_and_goes_with_its_symptom(tmp_path):
    a, b = row("prop_object", "anchor-a-default"), row("prop_object", "anchor-b-default")
    for r in (a, b):
        defects.append(tmp_path, r)
    ev = evidence(tmp_path)
    defects.verify_cause(tmp_path, a, "reference_missing", "root", ev, AT)
    defects.verify_cause(tmp_path, b, "canon_gap", "owner", ev, AT, source="owner")
    rows = defects.read(tmp_path)
    assert set(defects.verified_causes(rows)) == {defects.row_hash(a), defects.row_hash(b)}
    note_a = next(r for r in rows if r.get("verifies") == defects.row_hash(a))
    assert defects.retire(tmp_path, note_a, "the anchor did show the staff: the cause was wrong", AT, source="review")
    rows = defects.read(tmp_path)
    assert set(defects.verified_causes(rows)) == {defects.row_hash(b)} and defects.live(rows) == [a, b]
    assert defects.retire(tmp_path, b, "the reviewer misread the plate", AT, source="review")     # the symptom itself
    rows = defects.read(tmp_path)
    assert defects.verified_causes(rows) == {} and defects.live(rows) == [a]   # its note no longer verifies anything
    assert defects.owed(tmp_path, REG) == []
    note_b = next(r for r in rows if r.get("verifies") == defects.row_hash(b))
    with pytest.raises(ValueError, match="resolution"):           # the owner's own note: only the owner withdraws it
        defects.retire(tmp_path, note_b, "x", AT, source="owner")
    with pytest.raises(ValueError, match="cannot retire"):
        defects.retire(tmp_path, note_b, "x", AT, source="review")


def test_cause_vocabulary_is_in_the_taxonomy_and_extensible(tmp_path, monkeypatch):
    causes = defects.causes()
    assert {"prompt_wording", "canon_gap", "reference_missing", "reference_fault", "model_limit", "routing",
            "edit_scope", "pipeline_fault"} <= set(causes) and all(isinstance(v, str) and v for v in causes.values())
    assert defects.cause_problem({"cause": "new_cause", "verified_by": "x", "evidence": "y"}) is None   # shape only
    assert "not one of" in defects.cause_problem({"cause": "new_cause", "verified_by": "x", "evidence": "y"}, causes)
    doc = json.loads(defects.PATH.read_text(encoding="utf-8"))
    doc["causes"]["new_cause"] = "a cause a later taxonomy adds"
    p = tmp_path / "defect-kinds.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(defects, "PATH", p)
    root = tmp_path / "t"
    a = row("off_canon", "anchor-x-default")
    defects.append(root, a)
    assert defects.verify_cause(root, a, "new_cause", "root", evidence(root), AT) is True
    monkeypatch.undo()                                             # read back under a taxonomy without that id
    assert list(defects.verified_causes(defects.read(root))) == [defects.row_hash(a)]


# ---- the lessons registry keeps its promotion rule, and checks the new links -------------------------------------------

def test_registry_checks_defect_kind_basis_and_cause():
    doc = lessons_registry.load()
    assert lessons_registry.problems(doc) == []
    base = {"id": "LR-x", "date": "2026-12-15", "title": "t", "what": "w", "evidence": "e", "covers": [], "gate": None,
            "status": "open"}

    def problems(**kw):
        return [m for m in lessons_registry.problems({**doc, "lessons": doc["lessons"] + [{**base, **kw}]})
                if m.startswith("LR-x")]

    assert problems(defect_kind="off_canon") == [] and problems(defect_kind=None) == []
    assert problems(defect_kind="off_canon", basis="symptom") == []
    assert any("not a kind" in m for m in problems(defect_kind="off-canonn"))
    assert any("basis is" in m for m in problems(defect_kind="style", basis="hunch"))
    assert any("needs its cause" in m for m in problems(defect_kind="style", basis="verified_cause"))
    assert any("needs its cause" in m for m in problems(basis="verified_cause", cause={"cause": "model_limit"}))
    ok = {"cause": "model_limit", "verified_by": "root", "evidence": "production/x/review/notes.md"}
    assert problems(defect_kind="style", basis="verified_cause", cause=ok) == []
    assert any("not one of" in m for m in problems(basis="verified_cause", cause={**ok, "cause": "vibes"}))
    assert any("basis is symptom" in m for m in problems(defect_kind="style", cause=ok))
    # an open lesson still pays nothing and a gated one still needs a gate that resolves (unchanged rules)
    assert any("names no gate" in m for m in problems(defect_kind="style", gate={"kind": "lint", "ref": "L14"}))
    assert any("lint code" in m for m in problems(defect_kind="style", status="gated", gate={"kind": "lint", "ref": "L999"}))
