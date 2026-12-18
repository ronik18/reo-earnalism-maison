import ast
import io
import json
import re
import shutil
import tokenize
from pathlib import Path

import pytest

from eav import colab_jobs, expressive, stylepacks
from tests import test_title_literals as tl

EAV = Path(stylepacks.__file__).parent


@pytest.fixture
def packs(tmp_path):
    d = tmp_path / "style-packs"
    shutil.copytree(stylepacks.DIR, d)
    return d


def _edit(d, pack, fn):
    p = d / f"{pack}.json"
    doc = json.loads(p.read_text("utf-8"))
    fn(doc)
    p.write_text(json.dumps(doc, ensure_ascii=False), "utf-8")
    return doc


def _errs(d, pack="fable"):
    return stylepacks.validate(json.loads((d / f"{pack}.json").read_text("utf-8")), pack)


def test_shipped_packs_load():
    assert stylepacks.ids() == ("classic-literature", "fable", "history", "interview-prep",
                                "political-history-documentary", "science-explainer")
    for i in stylepacks.ids():
        assert stylepacks.validate(stylepacks.load(i), i) == []
    assert set(stylepacks.load_all()) == set(stylepacks.ids())
    assert len(stylepacks.sha256("fable")) == 64


@pytest.mark.parametrize("word", ["photoreal", "without shadows"])
def test_prefix_stays_in_house_look(packs, word):
    _edit(packs, "fable", lambda d: d["visual"].__setitem__("prompt_prefix", d["visual"]["prompt_prefix"] + " " + word))
    errs = _errs(packs)
    assert any(word.split()[0] in e for e in errs), errs
    with pytest.raises(ValueError, match="fable.json"):
        stylepacks.load("fable", packs)


def test_anchor_text_is_checked_too(packs):
    _edit(packs, "fable", lambda d: d["visual"]["anchors"].__setitem__("light", "photograph light"))
    assert any("photograph" in e for e in _errs(packs))


def test_prefix_token_budget(packs):
    _edit(packs, "fable", lambda d: d["visual"].__setitem__("prompt_prefix", "Meadow " * 80))
    assert any("T5_ESTIMATE_LIMIT" in e for e in _errs(packs))
    assert colab_jobs.T5_ESTIMATE_LIMIT - stylepacks.CONTENT_MIN_TOKENS > 0


@pytest.mark.parametrize("key", stylepacks.PRICED_KEYS)
@pytest.mark.parametrize("depth", [1, 3])
def test_pack_cannot_carry_priced_keys(packs, key, depth):
    def plant(d):
        if depth == 1:
            d[key] = 1
        else:
            d["score"]["palette"]["calm"][key] = 1
    _edit(packs, "fable", plant)
    assert any(f"'{key}'" in e for e in _errs(packs)), _errs(packs)


def test_palette_covers_every_mood(packs):
    _edit(packs, "fable", lambda d: d["score"]["palette"].pop("fear"))
    assert any("fear" in e for e in _errs(packs))
    src = (EAV / "stylepacks.py").read_text("utf-8")
    moods = {expressive.CALM, *expressive.NARRATION_MOODS}
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.STRING:
            assert not (set(ast.literal_eval(tok.string).replace(",", " ").split()) & moods), tok
        if tok.type == tokenize.COMMENT:
            assert not (set(tok.string.lower().split()) & moods), tok


def test_narrator_archetypes_every_language(packs):
    _edit(packs, "fable", lambda d: d["voices"]["narrator"].pop("bn"))
    errs = _errs(packs)
    assert any("bn" in e and "references/languages.json" in e for e in errs), errs


@pytest.mark.parametrize("mut,needle", [
    (lambda d: d.__setitem__("id", "other"), "id"),
    (lambda d: d.__setitem__("version", ""), "version"),
    (lambda d: d["pacing"].__setitem__("shot_seconds_hint", [0, 3]), "shot_seconds_hint"),
    (lambda d: d["pacing"].__setitem__("shot_seconds_hint", [3, 99]), "shot_seconds_hint"),
    (lambda d: d["pacing"].__setitem__("transitions", ["wipe"]), "transitions"),
    (lambda d: d["pacing"]["pauses"].__setitem__("sentence", -1), "pauses"),
    (lambda d: d["score"]["palette"]["sad"].__setitem__("tempo_bpm", 200), "tempo_bpm"),
    (lambda d: d["score"]["palette"]["sad"].__setitem__("mode", "blues"), "mode"),
    (lambda d: d["score"]["palette"]["sad"].__setitem__("tonic", "H"), "tonic"),
    (lambda d: d["score"]["palette"]["sad"].__setitem__("instrumentation", ""), "instrumentation"),
    (lambda d: d["score"].__setitem__("route", "suno"), "route"),
    (lambda d: d["score"]["edges"].__setitem__("recap_bed_s", 60.0), "recap_bed_s"),
    (lambda d: d["classifier"].__setitem__("source_kinds", ["video"]), "source_kinds"),
    (lambda d: d["voices"].__delitem__("roles"), "roles"),
    (lambda d: d.__setitem__("schema", "x"), "schema"),
])
def test_validator_refuses_each_invalid_field(packs, mut, needle):
    _edit(packs, "fable", mut)
    assert any(needle in e for e in _errs(packs)), _errs(packs)


def test_load_error_names_file_and_every_error(packs):
    def bad(d):
        d["version"] = ""
        d["score"]["route"] = "x"
    _edit(packs, "fable", bad)
    with pytest.raises(ValueError) as e:
        stylepacks.load("fable", packs)
    assert "fable.json" in str(e.value) and "version" in str(e.value) and "route" in str(e.value)


def test_no_pack_names_a_title(packs):
    forb = tl.forbidden()
    for i in stylepacks.ids():
        text = (stylepacks.DIR / f"{i}.json").read_text("utf-8")
        assert tl.scan_text(text, forb) == {}, i
    giant = next(lit for lit, src in forb.items() if lit.isascii() and "unit title" in src and " " in lit)
    _edit(packs, "fable", lambda d: d.__setitem__("label", giant))
    hits = tl.scan_text((packs / "fable.json").read_text("utf-8"), forb)
    assert sum(hits.values()) == 1, hits


# the budget bills ledger key "history" and the narration approval file's "history" list are not pack uses (frozen by
# file and line text)
KNOWN_NON_PACK = {("budget.py", 'bills.get("history", [])'), ("budget.py", 'bills.setdefault("history", [])'),
                  ("spoken.py", 'doc.items() if k != "history"}'), ("spoken.py", 'doc.get("history") or []')}
# Exact declarative editorial taxonomy lines, not style-pack selections or branches.
EDITORIAL_CATEGORY_LINES = {
    ('publication_contract.py', 'CATEGORIES = {"science", "hypothetical", "history", "literature", "philosophy", "mythology"}'),
    ('publication_contract.py', '"history": "history_with_labelled_reconstruction", "literature": "fictional_adaptation",'),
}


def test_no_code_branches_on_a_pack_id():
    ids = set(stylepacks.ids())
    for p in sorted(EAV.glob("*.py")):
        lines = p.read_text("utf-8").splitlines()
        for node in ast.walk(ast.parse("\n".join(lines))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in ids:
                line = lines[node.lineno - 1]
                if (p.name, line.strip()) in EDITORIAL_CATEGORY_LINES:
                    continue
                if any(p.name == f and frag in line for f, frag in KNOWN_NON_PACK):
                    continue
                pytest.fail(f"{p.name}:{node.lineno} holds the pack id {node.value!r}: {line.strip()}")


def test_two_packs_differ():
    a, b = stylepacks.load("fable"), stylepacks.load("science-explainer")
    assert a["visual"]["prompt_prefix"] != b["visual"]["prompt_prefix"]
    assert a["voices"]["narrator"]["en"] != b["voices"]["narrator"]["en"]
    assert a["score"]["palette"]["calm"] != b["score"]["palette"]["calm"]


def test_pace_advice_is_soft():
    pack = stylepacks.load("fable")
    sp = {"shots": [{"start": 0, "end": 4.0}, {"start": 4.0, "end": 5.0}, {"start": 5.0, "end": 12.0}]}
    notes = stylepacks.pace_advice(sp, pack)
    assert len(notes) == 2 and all(n.startswith("P?") for n in notes)
    assert stylepacks.pace_advice({}, pack) == []


DOC = "political-history-documentary"
FACE_WORDS = re.compile(r"\b(face|faces|portrait|portraits|smiling|expression|expressions|eyes|likeness)\b", re.I)


def test_documentary_pack_is_valid():
    assert stylepacks.validate(stylepacks.load(DOC), DOC) == []


def test_documentary_pack_asks_for_no_faces():
    vis = stylepacks.load(DOC)["visual"]
    for s in stylepacks._strs(vis):
        assert not FACE_WORDS.search(s) and "face" not in s.lower() and "likeness" not in s.lower(), s
    framing = vis["anchors"]["framing"]
    assert "maps" in framing and "documents" in framing


def test_documentary_pack_shape_follows_history_layout():
    doc, hist = stylepacks.load(DOC), stylepacks.load("history")
    assert list(doc) == list(hist)
    assert doc["classifier"]["source_kinds"] == ["series"]
    assert doc["pacing"]["shot_seconds_hint"] == [5.0, 6.0] and doc["pacing"]["transitions"] == ["cut", "dissolve"]
    assert doc["score"]["route"] == hist["score"]["route"]
    for mood, e in doc["score"]["palette"].items():
        assert e["tempo_bpm"] < hist["score"]["palette"][mood]["tempo_bpm"], mood
    assert "extends" not in doc
