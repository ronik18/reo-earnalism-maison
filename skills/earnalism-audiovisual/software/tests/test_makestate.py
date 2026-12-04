"""eav make-state (eav.make-state/1): shape, validation, atomic write, builder input slots."""
import copy
import json
from pathlib import Path

import pytest

from eav import makestate as ms
from eav.record import sha256_file

FIXTURE = Path(__file__).parent / "fixtures" / "make" / "state.example.json"
SRC = {"kind": "maison_export", "path": "source.json", "sha256": "a" * 64, "language": "en", "adapter": None,
       "rights": {"public_domain_evidence": True}}
LANGS = [{"lang": "en", "role": "source", "ai_translation": False, "label": None}]


def _doc():
    return ms.new("the-selfish-giant", "e-1", "real", SRC, LANGS)


def test_example_fixture_is_valid():
    assert ms.validate(json.loads(FIXTURE.read_text(encoding="utf-8"))) == []


def test_new_has_every_stage_and_gate():
    d = _doc()
    assert ms.validate(d) == []
    assert set(d["stages"]) == set(ms.STAGES)
    assert all(v["status"] == "pending" for v in d["stages"].values())
    assert set(d["gates"]) == set(ms.GATES)
    assert all(g == {"status": "open", "evidence": None, "standing": False} for g in d["gates"].values())
    assert d["inputs"] == {k: None for k in ms.INPUT_SLOTS}


def test_unknown_top_level_key_rejected():
    errs = ms.validate({**_doc(), "approved": True})
    assert any("approved" in e for e in errs)


def test_passed_gate_needs_evidence():
    d = _doc()
    d["gates"]["G2"] = {"status": "passed", "evidence": None, "standing": False}
    assert any("G2" in e and "evidence" in e for e in ms.validate(d))
    d["gates"]["G2"]["evidence"] = {"stage": "quote", "result": "quote_decided", "at": "t"}
    assert ms.validate(d) == []


def test_standing_only_on_g4():
    d = _doc()
    d["gates"]["G3"]["standing"] = True
    assert any("G3" in e and "standing" in e for e in ms.validate(d))
    d = _doc()
    d["gates"]["G4"]["standing"] = True
    assert ms.validate(d) == []


def test_translation_lang_carries_ai_label():
    d = _doc()
    d["langs"].append({"lang": "en", "ai_translation": True, "label": None})
    assert any("AI translation" in e for e in ms.validate(d))
    d["langs"][-1]["label"] = "AI translation"
    assert ms.validate(d) == []


def test_write_is_atomic_and_refuses_invalid(tmp_path):
    d = _doc()
    p = ms.write(tmp_path, d)
    assert p == ms.path(tmp_path) == tmp_path / "make" / "state.json"
    before = p.read_bytes()
    bad = copy.deepcopy(d)
    bad["gates"]["G1"] = {"status": "passed", "evidence": None, "standing": False}
    with pytest.raises(ValueError):
        ms.write(tmp_path, bad)
    assert p.read_bytes() == before
    assert not [f for f in p.parent.iterdir() if f.name.endswith(".tmp")]
    assert ms.load(tmp_path) == d


def test_load_missing_is_none_and_corrupt_raises_value_error(tmp_path):
    assert ms.load(tmp_path) is None
    ms.write(tmp_path, _doc())
    p = ms.path(tmp_path)
    p.write_text(p.read_text()[:40], encoding="utf-8")
    with pytest.raises(ValueError):
        ms.load(tmp_path)


def test_load_invalid_doc_raises_value_error(tmp_path):
    ms.write(tmp_path, _doc())
    p = ms.path(tmp_path)
    d = json.loads(p.read_text())
    d["gates"]["G3"] = {"status": "passed", "evidence": None, "standing": False}
    p.write_text(json.dumps(d))
    with pytest.raises(ValueError):
        ms.load(tmp_path)


def test_set_input_records_sha_and_refuses_reserved_keys(tmp_path):
    ms.write(tmp_path, _doc())
    f = tmp_path / "make" / "style.json"
    f.write_text('{"a": 1}', encoding="utf-8")
    doc = ms.set_input(tmp_path, "style_pack", f, "eav.style-pack-choice/1", "1")
    slot = doc["inputs"]["style_pack"]
    assert slot == {"schema": "eav.style-pack-choice/1", "path": "make/style.json", "sha256": sha256_file(f), "version": "1",
                    "status": "proposed"}
    assert ms.load(tmp_path)["inputs"]["style_pack"] == slot
    for bad in ("gates", "stage", "quote", "nonsense"):
        with pytest.raises(ValueError):
            ms.set_input(tmp_path, bad, f, "x", "1")
    assert ms.load(tmp_path)["gates"] == _doc()["gates"]


def test_carry_inputs_drops_changed_files(tmp_path):
    ms.write(tmp_path, _doc())
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text("1")
    b.write_text("2")
    ms.set_input(tmp_path, "cast", a, "eav.cast-proposal/1", "1")
    old = ms.set_input(tmp_path, "score_arc", b, "eav.score-arc/1", "1")["inputs"]
    assert ms.carry_inputs(old, tmp_path) == old
    a.write_text("changed")
    out = ms.carry_inputs(old, tmp_path)
    assert out["cast"] is None and out["score_arc"] == old["score_arc"]
    assert out["treatment"] is None and out["style_pack"] is None
    assert ms.carry_inputs(None, tmp_path) == {k: None for k in ms.INPUT_SLOTS}


# ---- P2: source kinds text/series, adapter and rights shape ----

ADAPTER = {"id": "text", "version": "1", "input_path": "giant.md", "input_sha256": "b" * 64,
           "evidence_path": "rights.json"}


def _src(kind="text", adapter="default", basis="public_domain", pd=True):
    if adapter == "default":
        adapter = None if kind == "maison_export" else {**ADAPTER, "id": kind}
    return {"kind": kind, "path": "make/src.json", "sha256": "a" * 64, "language": "en", "adapter": adapter,
            "rights": {"basis": basis, "public_domain_evidence": pd}}


def _with(src):
    d = _doc()
    d["source"] = src
    return d


def test_example_fixture_is_still_valid():
    assert ms.validate(json.loads(FIXTURE.read_text(encoding="utf-8"))) == []
    assert ms.SOURCE_KINDS == ("maison_export", "text", "series")
    assert ms.ADAPTER_KEYS == ("id", "version", "input_path", "input_sha256", "evidence_path")
    assert ms.RIGHTS_BASES == ("public_domain", "owner_licence", "owned_original")


def test_valid_text_and_series_sources():
    assert ms.validate(_with(_src("text"))) == []
    assert ms.validate(_with(_src("series", basis="owned_original", pd=False))) == []
    assert ms.validate(_with(_src("maison_export", basis=None, pd=True))) == []


def test_text_kind_needs_adapter_block():
    errs = ms.validate(_with(_src("text", adapter=None)))
    assert any("source.adapter" in e for e in errs)


def test_adapter_block_has_exactly_the_keys():
    a = dict(ADAPTER)
    del a["version"]
    assert any("source.adapter" in e for e in ms.validate(_with(_src("text", adapter=a))))
    assert any("source.adapter" in e for e in ms.validate(_with(_src("text", adapter={**ADAPTER, "x": 1}))))


def test_adapter_sha_must_be_64_hex():
    for bad in ("abc", "Z" * 64, 5):
        errs = ms.validate(_with(_src("text", adapter={**ADAPTER, "input_sha256": bad})))
        assert any("input_sha256" in e for e in errs), bad


def test_maison_export_refuses_adapter_block():
    errs = ms.validate(_with(_src("maison_export", adapter=dict(ADAPTER), basis=None)))
    assert any("source.adapter" in e for e in errs)


def test_adapter_id_matches_kind():
    errs = ms.validate(_with(_src("series", adapter={**ADAPTER, "id": "text"}, basis="owned_original", pd=False)))
    assert any("source.adapter.id" in e for e in errs)


def test_pd_flag_needs_pd_basis():
    errs = ms.validate(_with(_src("text", basis="owner_licence", pd=True)))
    assert any("public_domain_evidence" in e for e in errs)
    assert any("public_domain_evidence" in e for e in ms.validate(_with(_src("text", basis=None, pd=True))))


def test_series_basis_is_owned_original():
    errs = ms.validate(_with(_src("series", basis="public_domain", pd=False)))
    assert any("series" in e and "owned_original" in e for e in errs)
    assert ms.validate(_with(_src("series", basis=None, pd=False))) == []


def test_unknown_basis_rejected():
    errs = ms.validate(_with(_src("text", basis="fair_use", pd=False)))
    assert any("RIGHTS_BASES" in e for e in errs)


def test_rights_shape_is_checked():
    s = _src("text")
    s["rights"] = {"basis": "public_domain", "public_domain_evidence": "yes"}
    assert any("public_domain_evidence" in e for e in ms.validate(_with(s)))
    s["rights"] = {"basis": "public_domain", "public_domain_evidence": True, "extra": 1}
    assert any("source.rights" in e for e in ms.validate(_with(s)))
    s["rights"] = "x"
    assert any("source.rights" in e for e in ms.validate(_with(s)))


# ---- P3: waiting.input, fixed slot schemas, informational status ----

def _slot(slot, **extra):
    return {"schema": ms.INPUT_SCHEMAS[slot], "path": f"make/inputs/{slot}.json", "sha256": "c" * 64,
            "version": "1", **extra}


def test_input_schemas_are_fixed_per_slot():
    assert ms.INPUT_SCHEMAS == {"treatment": "eav.treatment/1", "style_pack": "eav.style-pack-choice/1",
                                "cast": "eav.cast-proposal/1", "score_arc": "eav.score-arc/1"}
    assert ms.INPUT_STATUS == ("proposed", "confirmed")
    assert ms.CONFIRM_ORDER == ms.INPUT_SLOTS


def test_waiting_input_must_be_a_slot():
    d = _doc()
    d["waiting"] = {"on": "owner", "gate": None, "stage": "plan", "next": "x", "input": "voices"}
    assert any("INPUT_SLOTS" in e and "waiting.input" in e for e in ms.validate(d))


def test_waiting_input_is_never_a_gate():
    d = _doc()
    d["waiting"] = {"on": "owner", "gate": "G2", "stage": "plan", "next": "x", "input": "cast"}
    assert any("waiting.input" in e and "gate" in e for e in ms.validate(d))
    d["waiting"]["gate"] = None
    assert ms.validate(d) == []
    for slot in ms.INPUT_SLOTS:
        d["waiting"]["input"] = slot
        assert ms.validate(d) == []
    d["waiting"]["input"] = None
    d["waiting"]["gate"] = "G2"
    assert ms.validate(d) == []


def test_waiting_input_needs_owner_or_nobody():
    d = _doc()
    d["waiting"] = {"on": "root", "gate": None, "stage": "plan", "next": "x", "input": "cast"}
    assert any("waiting.input" in e and "owner" in e for e in ms.validate(d))
    d["waiting"]["on"] = "nobody"
    assert ms.validate(d) == []


def test_slot_schema_is_fixed(tmp_path):
    ms.write(tmp_path, _doc())
    f = tmp_path / "make" / "c.json"
    f.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        ms.set_input(tmp_path, "cast", f, "eav.treatment/1", "1")
    assert ms.load(tmp_path)["inputs"]["cast"] is None
    d = _doc()
    d["inputs"]["cast"] = _slot("treatment")
    assert any("inputs.cast.schema" in e for e in ms.validate(d))


def test_status_is_informational(tmp_path):
    d = _doc()
    d["inputs"]["cast"] = _slot("cast", status="confirmed")
    assert ms.validate(d) == []
    d["inputs"]["cast"]["status"] = "approved"
    assert any("INPUT_STATUS" in e for e in ms.validate(d))
    ms.write(tmp_path, _doc())
    f = tmp_path / "make" / "c.json"
    f.write_text("{}", encoding="utf-8")
    out = ms.set_input(tmp_path, "cast", f, "eav.cast-proposal/1", "1")["inputs"]["cast"]
    assert out["status"] == "proposed"
    out = ms.set_input(tmp_path, "cast", f, "eav.cast-proposal/1", "1", status="confirmed")["inputs"]["cast"]
    assert out["status"] == "confirmed"
    with pytest.raises(ValueError):
        ms.set_input(tmp_path, "cast", f, "eav.cast-proposal/1", "1", status="approved")


def test_p2_example_still_valid():
    assert ms.validate(json.loads(FIXTURE.read_text(encoding="utf-8"))) == []
    d = _doc()
    d["inputs"]["cast"] = _slot("cast")  # a slot without status (P2 shape) stays valid
    assert ms.validate(d) == []


# ---- P4 task 2: language status, per-language narration, waiting.lang (state shape only) ----
BN_EN = [{"lang": "bn", "role": "source", "ai_translation": False, "label": None},
         {"lang": "en", "role": "translation", "ai_translation": True, "label": ms.AI_LABEL}]


def _two():
    return ms.new("the-selfish-giant", "e-1", "real", SRC, copy.deepcopy(BN_EN))


def test_lang_status_enum():
    d = _two()
    d["langs"][1]["status"] = "translated"
    errs = ms.validate(d)
    assert any("LANG_STATUS" in e for e in errs)
    d["langs"][1]["status"] = "pending_p4"
    assert ms.validate(d) == []
    assert ms.LANG_STATUS == ("pending_p4", "held_no_text", "unaligned", "active", "done")


@pytest.mark.parametrize("patch", [{"label": None}, {"ai_translation": False}, {"label": "Translation"}])
def test_derived_lang_must_carry_label(patch):
    d = _two()
    d["langs"][1].update(patch)
    assert any("AI translation" in e for e in ms.validate(d))


def test_waiting_lang_must_be_a_run_language():
    d = _two()
    d["waiting"] = {"on": "root", "gate": None, "stage": "narration", "lang": "hi"}
    assert any("waiting.lang" in e for e in ms.validate(d))
    d["waiting"]["lang"] = "en"
    assert ms.validate(d) == []
    d["waiting"].pop("lang")
    assert ms.validate(d) == []


def test_narration_block_is_informational():
    d = _two()
    d["narration"] = {"en": {"round": 1, "order": "make/narration/order-001.json", "job": None, "score": None,
                             "action": "listen"}}
    assert ms.validate(d) == []
    d["narration"]["en"]["action"] = "approve"
    assert any("NARRATION_ACTIONS" in e for e in ms.validate(d))
    d["narration"] = {"hi": {"action": "listen"}}
    assert any("narration.hi" in e for e in ms.validate(d))


def test_set_narration_is_pure_and_informational():
    d = _two()
    before = copy.deepcopy(d)
    out = ms.set_narration(d, "en", round=2, action="await")
    assert d == before
    assert out["narration"]["en"] == {"round": 2, "action": "await"}
    assert ms.validate(out) == []
    assert out["gates"] == d["gates"] and out["stage"] == d["stage"]
    with pytest.raises(ValueError):
        ms.set_narration(d, "en", approved=True)
    with pytest.raises(ValueError):
        ms.set_narration(d, "hi", action="listen")


def test_narration_actions_match_loop():
    narrloop = pytest.importorskip("eav.narrloop")
    assert tuple(narrloop.ACTIONS) == ms.NARRATION_ACTIONS


@pytest.mark.parametrize("bad", ["/tmp/x", "../x", "langs/../x", "x/en", "langs", "langs\\en", ""])
def test_child_root_path_is_relative_under_langs(bad):
    d = _two()
    d["langs"][1]["root"] = bad
    assert any("langs[1].root" in e for e in ms.validate(d))
    d["langs"][1]["root"] = "langs/en"
    assert ms.validate(d) == []


def test_p3_example_still_valid():
    assert ms.validate(json.loads(FIXTURE.read_text(encoding="utf-8"))) == []


# ------------------------------------------------------------------------------------------------ P5: the review block
def test_p4_example_still_valid():
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert ms.validate(doc) == [] and "review" not in doc and "review" not in (doc["waiting"] or {})
    assert "review" not in _doc()


RUBRIC_BLOCK = {"path": "make/review/rubric-film-01.json", "sha256": "a" * 64, "verdict": "blocked"}
PROMO_BLOCK = {"path": "make/promo/en/draft-001/promo.json", "sha256": "b" * 64, "status": "draft"}


def test_review_kind_enum():
    assert ms.REVIEW_KINDS == ("rubric", "promo")
    d = _doc()
    d["waiting"] = {"on": "root", "gate": None, "stage": "watch", "next": "x"}
    for kind in ms.REVIEW_KINDS:
        d["waiting"]["review"] = kind
        assert ms.validate(d) == []
    d["waiting"]["review"] = None
    assert ms.validate(d) == []
    d["waiting"]["review"] = "tasting"
    assert any("waiting.review" in e and "REVIEW_KINDS" in e for e in ms.validate(d))


def test_review_block_is_informational_and_checked():
    d = _doc()
    d["review"] = {"en": {"rubric": dict(RUBRIC_BLOCK), "promo": dict(PROMO_BLOCK)}}
    assert ms.validate(d) == []
    d["review"]["en"]["rubric"]["verdict"] = "ready_for_owner"
    assert ms.validate(d) == []
    for bad in ({"en": {"approval": dict(RUBRIC_BLOCK)}}, {"bn": {"rubric": dict(RUBRIC_BLOCK)}},
                {"en": {"rubric": {**RUBRIC_BLOCK, "verdict": "approved"}}}, {"en": {"rubric": {**RUBRIC_BLOCK, "sha256": "x"}}},
                {"en": {"rubric": {**RUBRIC_BLOCK, "by": "owner"}}}, {"en": {"promo": {**PROMO_BLOCK, "status": "passed"}}},
                {"en": {"rubric": {"path": "", "sha256": "a" * 64, "verdict": "blocked"}}}, {"en": []}, []):
        d = _doc()
        d["review"] = bad
        assert ms.validate(d) != [], bad


def test_review_never_passes_a_gate():
    d = _doc()
    d["review"] = {"en": {"rubric": {**RUBRIC_BLOCK, "verdict": "ready_for_owner"}}}
    assert ms.validate(d) == [] and d["gates"]["G5"] == {"status": "open", "evidence": None, "standing": False}
    d["gates"]["G5"]["status"] = "passed"
    assert any("G5" in e and "evidence" in e for e in ms.validate(d))   # a passed gate still needs its owner evidence
