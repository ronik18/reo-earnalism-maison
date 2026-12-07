import copy
import io
import json
import shutil
import tokenize
from pathlib import Path

import pytest

from eav import makestate, sources, stylepacks, series, treatment

FIX = Path(__file__).parent / "fixtures"
STUB = FIX / "stylepacks" / "stub-text.md"
SRC = {"kind": "maison_export", "path": "source.json", "sha256": "a" * 64, "language": "en", "adapter": None,
       "rights": {"public_domain_evidence": True}}
LANGS = [{"lang": "en", "role": "source", "ai_translation": False, "label": None}]
TIDES = FIX / "make" / "series-tides" / "outline.md"


def _doc(text_md, language="en"):
    blocks = sources.parse_markdown(text_md)
    units = [{"title": "u", "paragraphs": [{"kind": b["kind"], "text": b["text"]} for b in blocks]}]
    return sources.emit(units, kind="text", slug="stub", language=language, input_sha="0" * 64, clearance=None,
                        adapter={"id": "text"})


@pytest.fixture
def packs(tmp_path):
    d = tmp_path / "style-packs"
    shutil.copytree(stylepacks.DIR, d)
    return d


def _walk_keys(node):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk_keys(v)


def test_full_confidence_is_still_a_proposal(tmp_path):
    doc = treatment.propose(tmp_path, _doc(STUB.read_text("utf-8")), "text")
    assert doc["proposed"]["pack"] == "fable"
    assert doc["schema"] == treatment.SCHEMA and doc["status"] == "proposal" and doc["decision"] is None
    assert not {"by", "quote", "approved"} & set(_walk_keys(doc))


def test_proposal_slot_is_proposed_never_confirmed(tmp_path):
    src = _doc(STUB.read_text("utf-8"))
    treatment.propose(tmp_path, src, "text")     # no make state yet: the file is written, no slot is touched
    assert treatment.proposal_path(tmp_path).is_file() and makestate.load(tmp_path) is None
    makestate.write(tmp_path, makestate.new("stub", "e-1", "dry_run", SRC, LANGS))
    treatment.propose(tmp_path, src, "text")
    slot = makestate.load(tmp_path)["inputs"]["treatment"]
    assert slot["status"] == "proposed" and slot["schema"] == treatment.SCHEMA


def test_low_margin_proposes_null():
    doc = _doc("A short walk in the afternoon.\n\nThe path was quiet and the air was cool.")
    out = treatment.classify(doc, "text", stylepacks.load_all())
    assert out["proposed"]["pack"] is None and out["proposed"]["genre"] is None
    assert any("MIN_MARGIN" in r and "the owner chooses" in r for r in out["reasons"])


def test_exact_tie_is_not_broken_by_id_order(packs):
    for p in packs.glob("*.json"):
        if p.stem not in ("fable", "history"):
            p.unlink()
    for name in ("fable", "history"):
        f = packs / f"{name}.json"
        d = json.loads(f.read_text("utf-8"))
        d["classifier"]["features"] = {"cue_hits": 1.0}
        d["classifier"]["cues"] = {"en": ["alpha"]}
        f.write_text(json.dumps(d), "utf-8")
    out = treatment.classify(_doc("alpha alpha alpha."), "text", stylepacks.load_all(packs))
    assert out["proposed"]["scores"]["fable"] == out["proposed"]["scores"]["history"] == 1.0
    assert out["proposed"]["pack"] is None


def test_weak_evidence_proposes_null(packs):
    out = treatment.classify(_doc("One fox."), "text", stylepacks.load_all(packs))
    top = max(v for v in out["proposed"]["scores"].values() if v is not None)
    assert top < treatment.MIN_SCORE and out["proposed"]["pack"] is None
    assert any("MIN_SCORE" in r for r in out["reasons"])


def test_series_citations_feed_science_or_history():
    built = series.build_series(TIDES, slug="tides", language="en", rights_path=None)
    out = treatment.classify(built["doc"], "series", stylepacks.load_all())
    assert out["alternatives"][:2] and set(out["alternatives"][:2]) <= {"science-explainer", "history"} \
        and out["alternatives"][0] == "science-explainer"
    assert out["features"]["citations"] > 0


def test_source_kind_filter(packs):
    d = json.loads((packs / "fable.json").read_text("utf-8"))
    d["classifier"]["source_kinds"] = ["series"]
    (packs / "fable.json").write_text(json.dumps(d), "utf-8")
    out = treatment.classify(_doc(STUB.read_text("utf-8")), "text", stylepacks.load_all(packs))
    assert out["proposed"]["scores"]["fable"] is None and "fable" not in out["alternatives"]
    assert any(r.startswith("fable: scores None") and "'text'" in r for r in out["reasons"])
    assert out["proposed"]["pack"] != "fable"


def test_deterministic_bytes(tmp_path, packs):
    src = _doc(STUB.read_text("utf-8"))
    a = treatment.propose(tmp_path / "a", src, "text", packs)
    b = treatment.propose(tmp_path / "b", copy.deepcopy(src), "text", packs)
    dump = lambda d: json.dumps(d, sort_keys=True)
    assert dump(a) == dump(b)
    assert treatment.proposal_path(tmp_path / "a").read_bytes() == treatment.proposal_path(tmp_path / "b").read_bytes()
    d = json.loads((packs / "fable.json").read_text("utf-8"))
    d["version"] = "2"
    (packs / "fable.json").write_text(json.dumps(d), "utf-8")
    c = treatment.propose(tmp_path / "c", src, "text", packs)
    assert c["bound"]["packs"]["fable"] != a["bound"]["packs"]["fable"]
    assert c["bound"]["packs"]["history"] == a["bound"]["packs"]["history"]
    assert dump(c) != dump(a)


def test_digits_of_any_script_count_years():
    for t in ("In ১৮৮০ it began.", "In 1880 it began."):
        assert treatment.features(_doc(t), "text")["year_mentions"] == 1
    assert treatment.features(_doc("Page 12345 and 99."), "text")["year_mentions"] == 0
    out = treatment.classify(_doc("From 1880 to 1912."), "text", stylepacks.load_all())
    assert out["proposed"]["period"] == "1880-1912"
    assert treatment.classify(_doc("Nothing."), "text", stylepacks.load_all())["proposed"]["period"] == "unstated"


def test_features_count_what_they_say():
    f = treatment.features(_doc('"Is it true?" asked the king. It was.'), "text")
    assert 0 < f["dialogue_share"] < 1 and abs(f["question_share"] - 1 / 3) < 1e-3 and f["citations"] == 0
    assert f["cue_hits"]["fable"] >= 1


def test_audience_is_adult_and_fields_are_counted_only():
    p = treatment.classify(_doc(STUB.read_text("utf-8")), "text", stylepacks.load_all())["proposed"]
    assert p["audience"] == "adult" and p["setting"] == p["tone"] == "unstated"


def test_classifier_reads_cues_from_data():
    src = (Path(treatment.__file__)).read_text("utf-8")
    cues = {w.casefold() for p in stylepacks.load_all().values() for ws in p["classifier"]["cues"].values()
            for w in ws}
    strings = [t.string for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type in
               (tokenize.STRING, tokenize.COMMENT)]
    hay = " ".join(strings).casefold()
    assert not [c for c in cues if c in hay]
    ids = set(stylepacks.ids())
    assert not [s for s in strings if s.strip("'\"") in ids]


HISTORY_TEXT = ("In the year 1526 the dynasty founded an empire that held the kingdom for three centuries.\n\n"
                "The war ended in 1761 and a treaty followed; a century later the empire fell to another war.")
POLITICS_TEXT = ("The prime minister rose in parliament in 1947 and the cabinet met that evening.\n\n"
                 "The viceroy sent a telegram to the prime minister; parliament debated the partition and the "
                 "constituent assembly drafted the republic's charter.")


def test_documentary_pack_does_not_hijack_history():
    packs = stylepacks.load_all()
    doc_id = "political-history-documentary"
    out = treatment.classify(_doc(HISTORY_TEXT), "text", packs)       # a Maison export or text source is unaffected
    assert out["proposed"]["pack"] == "history" and out["proposed"]["scores"][doc_id] is None
    series_out = treatment.classify(_doc(HISTORY_TEXT), "series", packs)   # history text without political cues
    assert series_out["proposed"]["pack"] == "history"
    assert series_out["proposed"]["scores"][doc_id] < series_out["proposed"]["scores"]["history"]


def test_documentary_pack_outranks_history_on_political_series_text():
    packs = stylepacks.load_all()
    out = treatment.classify(_doc(POLITICS_TEXT), "series", packs)
    s = out["proposed"]["scores"]
    assert s["political-history-documentary"] > s["history"]
    assert out["alternatives"][0] == "political-history-documentary"
    assert out["proposed"]["pack"] == "political-history-documentary"
    # the same text as a plain text source never reaches the documentary pack
    assert treatment.classify(_doc(POLITICS_TEXT), "text", packs)["proposed"]["scores"][
        "political-history-documentary"] is None
