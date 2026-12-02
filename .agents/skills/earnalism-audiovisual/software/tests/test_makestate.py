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
    doc = ms.set_input(tmp_path, "style_pack", f, "eav.style-pack/1", "1")
    slot = doc["inputs"]["style_pack"]
    assert slot == {"schema": "eav.style-pack/1", "path": "make/style.json", "sha256": sha256_file(f), "version": "1"}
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
    ms.set_input(tmp_path, "cast", a, "eav.cast/1", "1")
    old = ms.set_input(tmp_path, "score_arc", b, "eav.score-arc/1", "1")["inputs"]
    assert ms.carry_inputs(old, tmp_path) == old
    a.write_text("changed")
    out = ms.carry_inputs(old, tmp_path)
    assert out["cast"] is None and out["score_arc"] == old["score_arc"]
    assert out["treatment"] is None and out["style_pack"] is None
    assert ms.carry_inputs(None, tmp_path) == {k: None for k in ms.INPUT_SLOTS}
