"""series: the knowledge-series adapter. The reviewer's fact-check and the owner's sign-off are fixture files the
reviewer/owner supply; the adapter only verifies them. Nothing here writes outside tmp_path; no network."""
import json
import re
import shutil
from pathlib import Path

import pytest

from eav import cli, series, sourcerights
from tests._makeharness import no_network  # noqa: F401  (fixture)

FIX = Path(__file__).resolve().parent / "fixtures" / "make" / "series-tides"
POLICY = Path(__file__).resolve().parent / "fixtures" / "sources" / "policy.json"


@pytest.fixture
def work(tmp_path):
    d = tmp_path / "tides"
    shutil.copytree(FIX, d)
    return d


def _build(work, **kw):
    kw.setdefault("slug", "tides")
    kw.setdefault("language", "en")
    kw.setdefault("rights_path", work / "signoff.json")
    kw.setdefault("policy_path", POLICY)
    return series.build_series(work / "outline.md", **kw)


def _edit(p, old, new):
    t = p.read_text(encoding="utf-8")
    assert old in t
    p.write_text(t.replace(old, new, 1), encoding="utf-8")


def _paras(doc):
    return [p for u in doc["units"] for p in u["paragraphs"]]


def test_series_builds_one_unit_per_episode(work):
    r = _build(work)
    doc = r["doc"]
    assert [u["title"] for u in doc["units"]] == ["1. The moon's pull", "2. Why there are two tides a day"]
    assert all(u["paragraphs"][0]["kind"] == "heading" for u in doc["units"])
    assert doc["adapter"]["id"] == "series" and doc["edition_id"] == "x-series-tides"
    anchors = {p["anchor_id"] for p in _paras(doc)}
    assert doc["citations"] and set(doc["citations"]) <= anchors


def test_citations_stripped_from_spoken_text(work):
    doc = _build(work)["doc"]
    assert not any(re.search(r"\[\d+\]", p["text"]) for p in _paras(doc))
    refs = {s["n"]: s["ref"] for s in series.parse_outline(work / "outline.md")["sources"]}
    for cites in doc["citations"].values():
        assert cites and all(c["ref"] == refs[c["n"]] for c in cites)
    paras = {p["anchor_id"]: p["text"] for p in _paras(doc)}
    two = [a for a, c in doc["citations"].items() if [x["n"] for x in c] == [1, 3]]
    assert len(two) == 1 and paras[two[0]].endswith("barely stirs.")


def test_uncited_claim_refused(work):
    _edit(work / "episodes" / "01.md", " [1]\n\nWater", "\n\nWater")
    with pytest.raises(ValueError) as e:
        _build(work)
    assert "episodes/01.md" in str(e.value) and "line 4" in str(e.value) and "The moon pulls" in str(e.value)


def test_story_block_needs_no_citation(work):
    doc = _build(work)["doc"]
    story = next(p for p in _paras(doc) if p["text"].startswith("Stand on a beach"))
    assert story["anchor_id"] not in doc["citations"] and story["kind"] == "paragraph"
    _edit(work / "episodes" / "01.md", "<!-- story -->\n", "")
    with pytest.raises(ValueError, match="episodes/01.md"):
        _build(work)


def test_unknown_citation_refused(work):
    _edit(work / "episodes" / "02.md", "[3]\n", "[9]\n")
    with pytest.raises(ValueError, match=r"\b9\b"):
        _build(work)


def test_factcheck_missing_waits_reviewer(work):
    (work / "factcheck.json").unlink()
    g = _build(work)["gate"]
    assert g["status"] == "waiting" and g["on"] == "reviewer" and any("factcheck" in x for x in g["reasons"])


def test_factcheck_on_old_scripts_waits_reviewer(work):
    _edit(work / "episodes" / "02.md", "twelve hours", "eleven hours")
    r = _build(work)
    assert r["gate"]["on"] == "reviewer" and any("scripts_sha256" in x for x in r["gate"]["reasons"])
    assert "clearance" not in r["doc"]


def test_unsupported_claim_waits_reviewer(work):
    fc = work / "factcheck.json"
    d = json.loads(fc.read_text())
    d["claims"][3]["verdict"] = "unclear"
    fc.write_text(json.dumps(d))
    g = _build(work)["gate"]
    assert g["on"] == "reviewer" and any("anchor 4" in x and "[2]" in x and "unclear" in x for x in g["reasons"])


def test_unreviewed_claim_waits_reviewer(work):
    fc = work / "factcheck.json"
    d = json.loads(fc.read_text())
    del d["claims"][2]
    fc.write_text(json.dumps(d))
    g = _build(work)["gate"]
    assert g["on"] == "reviewer" and any("anchor 3" in x and "not reviewed" in x for x in g["reasons"])


def test_factcheck_role_and_author_required(work):
    fc = work / "factcheck.json"
    d = json.loads(fc.read_text())
    d["role"] = "owner"
    fc.write_text(json.dumps(d))
    assert _build(work)["gate"]["on"] == "reviewer"
    d["role"], d["by"] = "reviewer", ""
    fc.write_text(json.dumps(d))
    assert _build(work)["gate"]["on"] == "reviewer"


def test_signoff_missing_waits_owner(work):
    (work / "signoff.json").unlink()
    g = _build(work)["gate"]
    assert g["status"] == "waiting" and g["on"] == "owner"
    g = _build(work, rights_path=None)["gate"]
    assert g["on"] == "owner" and any("--rights" in x for x in g["reasons"])


def test_signoff_must_be_owned_original(work):
    so = work / "signoff.json"
    d = json.loads(so.read_text())
    d["basis"] = "public_domain"
    for r in d["regions"].values():
        r["status"] = "public_domain"
    so.write_text(json.dumps(d))
    g = _build(work)["gate"]
    assert g["on"] == "owner" and any("owned_original is required" in x for x in g["reasons"])


def test_signoff_bound_to_exact_scripts_sha(work):
    _edit(work / "episodes" / "02.md", "twelve hours", "eleven hours")
    fc = work / "factcheck.json"
    d = json.loads(fc.read_text())
    d["scripts_sha256"] = series.scripts_sha256(work / "outline.md")
    fc.write_text(json.dumps(d))
    g = _build(work)["gate"]
    assert g["on"] == "owner" and any("input_sha256" in x for x in g["reasons"])


def test_nothing_defaults_to_signed_off(work):
    for f in ("factcheck.json", "signoff.json"):
        (work / f).unlink()
    r = _build(work)
    assert r["gate"]["status"] == "waiting" and "clearance" not in r["doc"]
    assert r["doc"]["public_domain_evidence"] is False


def test_series_validates_as_export(work, monkeypatch):
    monkeypatch.setattr(sourcerights, "POLICY", POLICY)
    r = _build(work)
    assert r["gate"] == {"status": "passed", "on": None, "reasons": []}
    doc = r["doc"]
    assert doc["public_domain_evidence"] is False and doc["clearance"]["basis"] == "owned_original"
    assert doc["clearance"]["input_sha256"] == r["input_sha256"] == series.scripts_sha256(work / "outline.md")
    assert sourcerights.verify_clearance(doc["clearance"], policy_path=POLICY) == []
    assert doc["adapter"]["input_sha256"] == r["input_sha256"]
    from eav import sources
    out = sources.write_src(work / "root", doc)
    cli._validate_export(out)


def test_series_clearance_copy_refused(work, monkeypatch):
    import hashlib
    from eav import sources
    monkeypatch.setattr(sourcerights, "POLICY", POLICY)
    doc = _build(work)["doc"]
    path = sources.write_src(work / "root", doc)
    assert cli._validate_export(path)["adapter"]["id"] == "series"      # unmodified: accepted
    forged = json.loads(json.dumps(doc))
    forged["units"][0]["paragraphs"][-1]["text"] += " An uncleared claim."
    forged["content_sha256"] = hashlib.sha256(json.dumps(forged["units"], sort_keys=True, ensure_ascii=False)
                                              .encode("utf-8")).hexdigest()
    bad = work / "forged.json"
    bad.write_text(json.dumps(forged), encoding="utf-8")
    with pytest.raises(cli.Stop, match="text differs from the cleared input"):
        cli._validate_export(bad)


def test_language_and_slug_checked(work):
    with pytest.raises(ValueError, match="language"):
        _build(work, language="fr")
    with pytest.raises(ValueError, match="language"):
        _build(work, language="bn")
    with pytest.raises(ValueError, match="slug"):
        _build(work, slug="Bad Slug")


def test_series_writes_nothing(work, tmp_path):
    def snap():
        return {str(p): p.read_bytes() for p in sorted(tmp_path.rglob("*")) if p.is_file()}
    before = snap()
    _build(work)
    assert snap() == before


def test_no_title_literals_in_series():
    src = Path(series.__file__).read_text(encoding="utf-8").lower()
    for word in ("giant", "selfish", "wilde", "thakurda", "tides"):
        assert word not in src


def test_scripts_sha_changes_when_bytes_move_between_scripts(work):
    before = series.scripts_sha256(work / "outline.md")
    a, b = work / "episodes" / "01.md", work / "episodes" / "02.md"
    ta, tb = a.read_bytes(), b.read_bytes()
    cut = len(ta) - 5
    a.write_bytes(ta[:cut])
    b.write_bytes(ta[cut:] + tb)           # the concatenation of the two scripts is byte-identical
    assert a.read_bytes() + b.read_bytes() == ta + tb
    assert series.scripts_sha256(work / "outline.md") != before


def test_scripts_sha_is_path_independent_of_the_folder(work, tmp_path):
    other = tmp_path / "elsewhere"
    shutil.copytree(work, other)
    assert series.scripts_sha256(work / "outline.md") == series.scripts_sha256(other / "outline.md")


def test_verse_block_without_citation_refused(work):
    p = work / "episodes" / "01.md"
    p.write_text(p.read_text(encoding="utf-8") + "\n> The sea comes in\n> and the sea goes out\n", encoding="utf-8")
    with pytest.raises(ValueError) as e:
        _build(work)
    assert "episodes/01.md" in str(e.value) and "line 13" in str(e.value) and "verse" in str(e.value)


def test_verse_block_with_citation_or_story_is_accepted(work):
    p = work / "episodes" / "01.md"
    p.write_text(p.read_text(encoding="utf-8") + "\n> The sea comes in [2]\n> and the sea goes out\n", encoding="utf-8")
    assert _build(work)["doc"]["units"]
    p.write_text(p.read_text(encoding="utf-8") + "\n<!-- story -->\n> a refrain\n", encoding="utf-8")
    assert _build(work)["doc"]["units"]


def test_heading_with_claim_without_citation_refused(work):
    p = work / "episodes" / "02.md"
    p.write_text("## The moon causes two tides a day\n\n" + p.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(ValueError) as e:
        _build(work)
    assert "episodes/02.md" in str(e.value) and "line 1" in str(e.value) and "heading" in str(e.value)
    p.write_text(p.read_text(encoding="utf-8").replace("## The moon causes two tides a day", "## The moon causes two tides a day [2]", 1), encoding="utf-8")
    assert _build(work)["doc"]["units"]


def test_series_refuses_a_symlinked_script(work, tmp_path):
    real = tmp_path / "real-02.md"
    real.write_bytes((work / "episodes" / "02.md").read_bytes())
    (work / "episodes" / "02.md").unlink()
    (work / "episodes" / "02.md").symlink_to(real)
    with pytest.raises(ValueError) as e:
        _build(work)
    assert "symlink" in str(e.value) and "02.md" in str(e.value)


def test_series_refuses_oversized_scripts(work, monkeypatch):
    monkeypatch.setattr(series.sources, "MAX_FILE_BYTES", 200)
    with pytest.raises(ValueError, match="larger than"):
        _build(work)
