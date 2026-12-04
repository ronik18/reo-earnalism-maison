"""The quality rubric as data (P5 Task 2): valid, thresholds by reference to the gates, packs may only tighten."""
import ast
import copy
import io
import json
import tokenize
from pathlib import Path

import pytest

from eav import episodes, film, film_quality, qc, quality, rubric, shotscore, stylepacks

FROZEN = Path(__file__).resolve().parent / "fixtures" / "p5" / "frozen.json"

# design 4.8, bullet by bullet -> the rubric items that carry it
DESIGN_4_8 = {
    "shots at 75 or more": ("picture.shot_scores",),
    "narration at 80 or more with ASR word errors listed": ("sound.narration",),
    "loudness and peak gates": ("sound.loudness", "sound.true_peak"),
    "caption accuracy": ("captions.accuracy", "captions.cps"),
    "episode hook and recap present": ("story.hook_recap",),
    "no unlabeled AI content": ("label.ai_translation", "label.disclosure", "label.licences"),
    "period and fact checks": ("label.period", "label.factcheck"),
}


@pytest.fixture
def doc():
    return copy.deepcopy(rubric.load())


def with_packs(doc, packs):
    doc["packs"] = packs
    return doc


def test_rubric_file_valid(doc):
    assert rubric.validate(rubric.load()) == []
    ids = {i["id"] for i in doc["items"]}
    for bullet, wanted in DESIGN_4_8.items():
        assert set(wanted) <= ids, bullet
    assert {i["dimension"] for i in doc["items"]} == set(rubric.DIMENSIONS)
    assert doc["schema"] == rubric.SCHEMA
    assert {i["reads"] for i in doc["items"]} <= set(rubric.READS)


def test_rubric_thresholds_are_references(doc):
    def numbers(node, path=""):
        if isinstance(node, bool):
            return
        if isinstance(node, (int, float)):
            yield path
        elif isinstance(node, dict):
            for k, v in node.items():
                yield from numbers(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from numbers(v, f"{path}[{i}]")
    assert list(numbers(doc["items"])) == []
    for item in doc["items"]:
        for key in rubric.REF_KEYS:
            if key in item:
                refs = item[key] if isinstance(item[key], list) else [item[key]]
                assert all(isinstance(r, str) for r in refs), item["id"]
    # a typed number in a threshold field is a validation error
    doc["items"][0]["min"] = 75
    assert any("by reference" in e for e in rubric.validate(doc))
    # the module carries no copy of a referenced gate
    gates = {75.0, 80.0, -16.0, -1.5, 16.0, 18.0, 10.0, 15.0, 1.0}
    seen = []
    for tok in tokenize.generate_tokens(io.StringIO(Path(rubric.__file__).read_text(encoding="utf-8")).readline):
        if tok.type == tokenize.NUMBER:
            v = float(ast.literal_eval(tok.string))
            if v in gates and (v != 1.0 or "." in tok.string):
                seen.append((tok.start[0], tok.string))
    assert seen == []
    # and the references resolve to the live constants
    assert rubric.resolve_ref("shotscore.THRESHOLD") == shotscore.THRESHOLD
    assert rubric.resolve_ref("quality.QUALITY_MIN") == quality.QUALITY_MIN
    assert rubric.resolve_ref("film_quality.FILM_QUALITY_MIN") == film_quality.FILM_QUALITY_MIN
    assert rubric.resolve_ref("film_quality.DELIVERY_LUFS") == film_quality.DELIVERY_LUFS
    assert rubric.resolve_ref("film_quality.LUFS_TOL") == film_quality.LUFS_TOL
    assert rubric.resolve_ref("film.SHOT_TP_MAX") == film.SHOT_TP_MAX
    assert rubric.resolve_ref("qc.MARGIN_RANGE") == qc.MARGIN_RANGE
    assert rubric.resolve_ref("episodes.GATE") == episodes.GATE
    assert rubric.resolve_ref("episodes.RECAP_S") == episodes.RECAP_S
    assert rubric.resolve_ref("languages.caption_cps", lang="en") > 0
    pack = stylepacks.load("fable")
    assert rubric.resolve_ref("pack.pacing.shot_seconds_hint", pack=pack) == pack["pacing"]["shot_seconds_hint"]


def test_resolve_follows_the_live_constant(monkeypatch):
    monkeypatch.setattr(shotscore, "THRESHOLD", 77)
    assert rubric.resolve_ref("shotscore.THRESHOLD") == 77


@pytest.mark.parametrize("ref, kw", [("shotscore.NOPE", {}), ("somewhere.ELSE", {}), ("pack.pacing.nope", {"pack": {"pacing": {}}}),
                                     ("pack.pacing.shot_seconds_hint", {}), ("languages.caption_cps", {}), ("pack.", {"pack": {}})])
def test_resolve_ref_refuses(ref, kw):
    with pytest.raises(ValueError):
        rubric.resolve_ref(ref, **kw)


def test_unknown_ref_refused(doc):
    doc["items"][0]["min"] = "shotscore.NOPE"
    errs = rubric.validate(doc)
    assert any("shotscore.NOPE" in e for e in errs)
    doc["items"][0]["min"] = "shotscore.THRESHOLD"
    doc["items"][2]["range"] = "pack.pacing.nothing_here"
    assert any("pack.pacing.nothing_here" in e for e in rubric.validate(doc))


def test_pack_override_only_tightens(doc):
    tight = with_packs(copy.deepcopy(doc), {"fable@1": {"picture.shot_scores": {"min_add": 3}}})
    assert rubric.validate(tight) == []
    item = next(i for i in rubric.effective(tight, "fable", "1") if i["id"] == "picture.shot_scores")
    assert rubric.min_of(item) == shotscore.THRESHOLD + 3
    base = next(i for i in rubric.effective(tight, "history", "1") if i["id"] == "picture.shot_scores")
    assert rubric.min_of(base) == shotscore.THRESHOLD
    assert rubric.min_of(next(i for i in rubric.effective(tight, None, None) if i["id"] == "picture.shot_scores")) \
        == shotscore.THRESHOLD
    loose = with_packs(copy.deepcopy(doc), {"fable@1": {"picture.shot_scores": {"min_add": -5}}})
    assert any("tighten" in e and "min_add" in e for e in rubric.validate(loose))
    with pytest.raises(ValueError):
        rubric.effective(loose, "fable", "1")
    off = with_packs(copy.deepcopy(doc), {"fable@1": {"picture.shot_scores": {"blocking": False}}})
    assert any("tighten" in e for e in rubric.validate(off))
    promote = with_packs(copy.deepcopy(doc), {"fable@1": {"motion.shot_span": {"blocking": True}}})
    assert rubric.validate(promote) == []
    adv = next(i for i in rubric.effective(promote, "fable", "1") if i["id"] == "motion.shot_span")
    assert adv["blocking"] is True
    assert next(i for i in rubric.effective(promote, "history", "1") if i["id"] == "motion.shot_span")["blocking"] is False
    extra = with_packs(copy.deepcopy(doc), {"fable@1": {"picture.shot_scores": {"waivable": True}}})
    assert rubric.validate(extra) != []
    nomin = with_packs(copy.deepcopy(doc), {"fable@1": {"motion.clips_gate": {"min_add": 1}}})
    assert any("no min" in e for e in rubric.validate(nomin))
    missing = with_packs(copy.deepcopy(doc), {"fable@1": {"picture.nothing": {"min_add": 1}}})
    assert any("picture.nothing" in e for e in rubric.validate(missing))


def test_pack_keys_exist(doc):
    shipped = {f"{pid}@{stylepacks.load(pid)['version']}" for pid in stylepacks.ids()}
    assert set(doc["packs"]) <= shipped
    bad = with_packs(copy.deepcopy(doc), {"fable@9": {}})
    assert any("fable@9" in e for e in rubric.validate(bad))
    bad = with_packs(copy.deepcopy(doc), {"nothing@1": {}})
    assert any("nothing@1" in e for e in rubric.validate(bad))
    assert set(rubric.pack_keys()) == shipped


def test_label_items_never_waivable(doc):
    labels = [i for i in doc["items"] if i["id"].startswith("label.")]
    assert labels and all(i["waivable"] is False for i in labels)
    assert rubric.NOT_WAIVABLE_DIMENSIONS == ("label",)
    labels[0]["waivable"] = True
    assert any("never waivable" in e for e in rubric.validate(doc))


def test_structure_errors(doc):
    d = copy.deepcopy(doc)
    d["items"][1]["id"] = d["items"][0]["id"]
    assert any("duplicate" in e for e in rubric.validate(d))
    d = copy.deepcopy(doc)
    d["items"][0]["id"] = "sound.shot_scores"
    assert any("id must be" in e for e in rubric.validate(d))
    d = copy.deepcopy(doc)
    d["items"][0]["reads"] = "somewhere"
    assert any("reads" in e for e in rubric.validate(d))
    d = copy.deepcopy(doc)
    d["items"][0]["fix"] = {"who": "nobody", "text": "x"}
    assert any("fix" in e for e in rubric.validate(d))
    d = copy.deepcopy(doc)
    d["items"][0]["cap_usd"] = 3
    assert any("unknown key" in e for e in rubric.validate(d))
    d = copy.deepcopy(doc)
    d["schema"] = "x"
    assert any("schema" in e for e in rubric.validate(d))
    assert rubric.validate([]) != []


def test_pack_files_untouched():
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))["pack_shas"]
    assert set(frozen) == set(stylepacks.ids())
    for pid in stylepacks.ids():
        assert stylepacks.sha256(pid) == frozen[pid], pid


def test_sha256_is_the_file_sha(tmp_path):
    p = tmp_path / "r.json"
    p.write_text(json.dumps(rubric.load()), encoding="utf-8")
    assert rubric.sha256(p) == __import__("hashlib").sha256(p.read_bytes()).hexdigest()
    assert len(rubric.sha256()) == 64
