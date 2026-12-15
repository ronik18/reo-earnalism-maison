"""sources: the `text` adapter. Structure is asserted directly (headings, paragraphs, verse, order), not just validity.
Nothing here writes a rights file except tmp_path copies of the fixture evidence; no network."""
import json
import re
import shutil
from pathlib import Path

import pytest

from eav import cli, scenes, sourcerights, sources
from tests._makeharness import no_network  # noqa: F401  (fixture)

FIX = Path(__file__).resolve().parent / "fixtures" / "sources"
GIANT = FIX / "giant.md"
SLUG = "the-selfish-giant"


def _build(path=GIANT, **kw):
    kw.setdefault("slug", SLUG)
    kw.setdefault("language", "en")
    kw.setdefault("rights_path", None)
    kw.setdefault("policy_path", FIX / "policy.json")
    return sources.build_text(path, **kw)


@pytest.fixture
def work(tmp_path):
    d = tmp_path / "sources"
    shutil.copytree(FIX, d)
    return d


def _with_rights(work, path):
    """The owner's evidence for `path`: a tmp copy of the fixture evidence with this input's sha."""
    p = work / "rights-pd.json"
    data = json.loads(p.read_text())
    data["input_sha256"] = sources.input_sha256(path)
    p.write_text(json.dumps(data))
    return p


def _paras(doc):
    return [p for u in doc["units"] for p in u["paragraphs"]]


def _blocks():
    return sources.parse_markdown(GIANT.read_text(encoding="utf-8"))


def test_markdown_structure_round_trips():
    blocks = _blocks()
    kinds = [b["kind"] for b in blocks]
    assert kinds == ["heading", "heading", "paragraph", "paragraph", "paragraph", "paragraph", "paragraph",
                     "heading", "paragraph", "verse", "paragraph", "paragraph"]
    raw = GIANT.read_text(encoding="utf-8")
    assert kinds.count("paragraph") + kinds.count("verse") == 9
    lines = raw.split("\n")
    # the paragraph count equals the blank-line separated block count (headings and the verse included)
    assert len([b for b in re.split(r"\n\s*\n", raw.strip())]) == len(blocks)
    for b in blocks:
        assert lines[b["line"] - 1].strip() != ""
        first = lines[b["line"] - 1].lstrip("#> ").strip()
        assert first.split()[0].strip("*_“”") in b["text"].replace("\n", " ") or b["kind"] == "heading"
    assert [b["line"] for b in blocks][:3] == [1, 3, 5]
    doc = _build()["doc"]
    assert [p["kind"] for p in _paras(doc)] == kinds
    assert len(doc["units"]) == 1 and doc["units"][0]["title"] == "The Selfish Giant"


def test_headings_open_scenes():
    doc = _build()["doc"]
    films = scenes.plan_film(doc, wpm=120)
    heads = [p["anchor_id"] for p in _paras(doc) if p["kind"] == "heading"]
    assert len(heads) == 3
    firsts = {s["anchor_ids"][0] for f in films["films"] for s in f["scenes"]}
    assert set(heads) <= firsts


def test_verse_keeps_line_breaks():
    verse = next(b for b in _blocks() if b["kind"] == "verse")
    assert verse["text"].count("\n") == 2 and ">" not in verse["text"]
    assert verse["text"].split("\n")[1] == "said the Giant, as he sat at the window,"
    doc_verse = next(p for p in _paras(_build()["doc"]) if p["kind"] == "verse")
    assert doc_verse["text"] == verse["text"]


def _norm(s):
    return " ".join(s.split())


def test_text_equals_input_minus_markup():
    raw = GIANT.read_text(encoding="utf-8")
    expect = re.sub(r"^#{1,3} ", "", raw, flags=re.M)
    expect = re.sub(r"^> ?", "", expect, flags=re.M)
    expect = re.sub(r"\*\*(.+?)\*\*|\*(.+?)\*|(?<!\w)_(.+?)_(?!\w)", lambda m: m.group(1) or m.group(2) or m.group(3),
                    expect)
    expect = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", expect)
    got = " ".join(p["text"] for p in _paras(_build()["doc"]))
    assert _norm(got) == _norm(expect)


@pytest.mark.parametrize("text,line", [
    ("Fine.\n\n| a | b |\n|---|---|\n", 3),
    ("Fine.\n\n![alt](x.png)\n", 3),
    ("Fine.\n\nText.\n\n<div>x</div>\n", 5),
    ("Fine.\n\n```\ncode\n```\n", 3),
    ("Fine.\n\nA note[^1] here.\n", 3),
    ("Fine.\n\n- item\n", 3),
    ("Fine.\n\n1. item\n", 3),
    ("Fine.\n\n    indented code\n", 3),
    ("Fine.\n\n[only a link](https://x)\n", 3),
])
def test_unsupported_markup_is_refused_with_line(text, line):
    with pytest.raises(ValueError, match=rf"line {line}\b"):
        sources.parse_markdown(text)


def test_links_keep_text_drop_url(no_network):
    r = _build()
    assert r["dropped_links"] == ["https://x.example/garden"]
    assert any("See the garden for the plan." in p["text"] for p in _paras(r["doc"]))
    assert not any("x.example" in json.dumps(p) for p in _paras(r["doc"]))


def test_plain_text_never_infers_headings(tmp_path):
    f = tmp_path / "plain-story.txt"
    f.write_text("CHAPTER ONE\n\nThe tale starts here\nand goes on.\n\nIt ends.\n", encoding="utf-8")
    doc = _build(f)["doc"]
    assert [p["kind"] for p in _paras(doc)] == ["paragraph"] * 3
    assert _paras(doc)[1]["text"] == "The tale starts here and goes on."
    assert doc["units"][0]["title"] == "plain story"


def test_folder_units_in_natural_order(work):
    folder = work / "giant-folder"
    (folder / ".DS_Store").write_text("x")
    (folder / "10-late.md").write_text("# Late\n\nOne.\n", encoding="utf-8")
    r = _build(folder)
    assert [u["title"] for u in r["doc"]["units"]] == ["Spring", "02 winter", "Late"]
    assert r["ignored"] == [".DS_Store"]
    assert [p["kind"] for p in r["doc"]["units"][0]["paragraphs"]] == ["heading", "paragraph", "paragraph"]
    assert len(r["doc"]["units"][1]["paragraphs"]) == 2
    (folder / "photo.jpg").write_bytes(b"x")
    with pytest.raises(ValueError, match="photo.jpg"):
        _build(folder)


def test_ids_are_deterministic(tmp_path):
    a, b = _build(), _build()
    assert json.dumps(a["doc"], sort_keys=True) == json.dumps(b["doc"], sort_keys=True)
    edited = tmp_path / "giant.md"
    edited.write_text(GIANT.read_text(encoding="utf-8").replace("lovely", "lonely"), encoding="utf-8")
    c = _build(edited)["doc"]
    assert c["revision_id"] != a["doc"]["revision_id"] and c["content_sha256"] != a["doc"]["content_sha256"]
    assert c["edition_id"] == a["doc"]["edition_id"]
    assert a["doc"]["revision_id"] == "r-" + a["input_sha256"][:16]


def test_content_sha_is_recomputed_over_units():
    import hashlib
    doc = _build()["doc"]
    assert doc["content_sha256"] == hashlib.sha256(
        json.dumps(doc["units"], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def test_edition_id_is_stable_across_text_edits(tmp_path):
    edited = tmp_path / "giant.md"
    edited.write_text(GIANT.read_text(encoding="utf-8") + "\nOne more.\n", encoding="utf-8")
    assert _build()["doc"]["edition_id"] == f"x-text-{SLUG}" == _build(edited)["doc"]["edition_id"]


def test_language_is_required_and_checked(tmp_path):
    with pytest.raises(ValueError, match="language"):
        _build(language=None)
    with pytest.raises(ValueError, match=r"Bengali"):
        _build(language="bn")
    with pytest.raises(ValueError, match="slug"):
        _build(slug="Bad Slug")
    bn = tmp_path / "bn.md"
    bn.write_text("# আমার গল্প\n\nএকদিন একটি ছেলে বনে গিয়েছিল।\n", encoding="utf-8")
    assert _build(bn, language="bn")["doc"]["language"] == "bn"
    with pytest.raises(ValueError, match="Bengali"):
        _build(bn, language="en")


def test_text_is_nfc_without_bom_or_crlf(tmp_path):
    f = tmp_path / "n.md"
    f.write_bytes("﻿# Café\r\n\r\nLine one\r\nline two.\r\n".encode("utf-8"))
    doc = _build(f)["doc"]
    assert [p["text"] for p in _paras(doc)] == ["Café", "Line one line two."]


def test_without_rights_gate_waits_owner():
    r = _build()
    g = r["gate"]
    assert g["status"] == "waiting" and g["on"] == "owner"
    assert any("--rights" in x and "references/sources.md" in x for x in g["reasons"])
    assert r["doc"] is not None and "clearance" not in r["doc"] and r["doc"]["public_domain_evidence"] is False


def test_bad_rights_wait_with_reasons(work):
    p = _with_rights(work, GIANT)
    d = json.loads(p.read_text())
    d["input_sha256"] = "0" * 64
    p.write_text(json.dumps(d))
    r = _build(rights_path=p, policy_path=work / "policy.json")
    assert r["gate"]["status"] == "waiting" and r["gate"]["on"] == "owner"
    assert any("input_sha256" in x for x in r["gate"]["reasons"]) and "clearance" not in r["doc"]


def test_missing_policy_fails_closed(work):
    p = _with_rights(work, GIANT)
    r = _build(rights_path=p, policy_path=work / "no-policy.json")
    assert r["gate"]["status"] == "waiting" and "clearance" not in r["doc"]
    assert any("policy" in x for x in r["gate"]["reasons"])


def test_with_pd_rights_doc_validates_as_export(work, tmp_path, monkeypatch):
    monkeypatch.setattr(sourcerights, "POLICY", work / "policy.json")
    p = _with_rights(work, GIANT)
    r = _build(rights_path=p, policy_path=work / "policy.json")
    assert r["gate"] == {"status": "passed", "on": None, "reasons": []}
    doc = r["doc"]
    assert doc["public_domain_evidence"] is True
    assert doc["clearance"]["basis"] == "public_domain"
    assert doc["clearance"]["input_sha256"] == r["input_sha256"] == sources.input_sha256(GIANT)
    assert sourcerights.verify_clearance(doc["clearance"], policy_path=work / "policy.json") == []
    root = tmp_path / "root"
    out = sources.write_src(root, doc)
    assert cli._validate_export(out) == json.loads(out.read_text(encoding="utf-8"))


def test_export_records_repo_relative_paths_that_read_in_another_checkout(tmp_path, monkeypatch):
    """CI, 15 Dec 2026: an export recorded `/home/user/<repo>/production/...` paths, which no other checkout of the
    repository has, so its clearance failed there (evidence unreadable). Inside a checkout the adapter's input and
    evidence paths and the clearance's evidence path are recorded relative to it; the same export, copied to another
    checkout, still validates; outside any checkout the path stays absolute."""
    a, b = tmp_path / "a", tmp_path / "b"
    for repo in (a, b):
        shutil.copytree(FIX, repo / "production" / "src")
        (repo / ".git").mkdir()
    monkeypatch.setattr(sourcerights, "POLICY", a / "production" / "src" / "policy.json")
    giant = a / "production" / "src" / "giant.md"
    r = _build(giant, rights_path=_with_rights(a / "production" / "src", giant), policy_path=sourcerights.POLICY)
    assert r["gate"]["status"] == "passed", r["gate"]
    doc = r["doc"]
    assert doc["adapter"]["input_path"] == "production/src/giant.md"
    assert doc["adapter"]["evidence_path"] == doc["clearance"]["evidence_path"] == "production/src/rights-pd.json"
    shutil.copy(a / "production" / "src" / "rights-pd.json", b / "production" / "src" / "rights-pd.json")
    monkeypatch.setattr(sourcerights, "POLICY", b / "production" / "src" / "policy.json")
    out = sources.write_src(b / "production" / "title", doc)       # the export as another checkout has it
    assert cli._validate_export(out)["content_sha256"] == doc["content_sha256"]
    assert sourcerights.verify_clearance(doc["clearance"], policy_path=sourcerights.POLICY, base=out) == []
    assert sourcerights.stored_path(tmp_path / "outside.md") == str((tmp_path / "outside.md").resolve())


def test_legacy_absolute_paths_from_another_checkout_still_read(tmp_path, monkeypatch):
    """Exports written before 15 Dec 2026 carry absolute paths of the checkout that made them (/home/user/<repo>/...).
    In another checkout (CI's runner) the same file is found by its path tail there, and the sha256 binding still
    decides: a different file at that tail fails the clearance."""
    a, b = tmp_path / "a", tmp_path / "b"
    for repo in (a, b):
        shutil.copytree(FIX, repo / "production" / "src")
        (repo / ".git").mkdir()
    monkeypatch.setattr(sourcerights, "POLICY", a / "production" / "src" / "policy.json")
    giant = a / "production" / "src" / "giant.md"
    r = _build(giant, rights_path=_with_rights(a / "production" / "src", giant), policy_path=sourcerights.POLICY)
    doc = json.loads(json.dumps(r["doc"]))
    gone = "/nonexistent-checkout/repo/"   # the absolute paths an old export recorded on another machine
    for block, key in ((doc["adapter"], "input_path"), (doc["adapter"], "evidence_path"), (doc["clearance"], "evidence_path")):
        block[key] = gone + block[key]
    shutil.copy(a / "production" / "src" / "rights-pd.json", b / "production" / "src" / "rights-pd.json")
    monkeypatch.setattr(sourcerights, "POLICY", b / "production" / "src" / "policy.json")
    out = sources.write_src(b / "production" / "title", doc)
    assert sourcerights.resolve_stored(doc["clearance"]["evidence_path"], out) == b / "production" / "src" / "rights-pd.json"
    assert sourcerights.verify_clearance(doc["clearance"], policy_path=sourcerights.POLICY, base=out) == []
    assert cli._validate_export(out)["content_sha256"] == doc["content_sha256"]
    (b / "production" / "src" / "rights-pd.json").write_text("{}", encoding="utf-8")   # a different file at that tail
    assert sourcerights.verify_clearance(doc["clearance"], policy_path=sourcerights.POLICY, base=out) != []


def _cleared_export(work, tmp_path, monkeypatch):
    monkeypatch.setattr(sourcerights, "POLICY", work / "policy.json")
    r = _build(rights_path=_with_rights(work, GIANT), policy_path=work / "policy.json")
    assert r["gate"]["status"] == "passed"
    return r["doc"]


def test_init_accepts_unmodified_adapter_export(work, tmp_path, monkeypatch):
    doc = _cleared_export(work, tmp_path, monkeypatch)
    out = sources.write_src(tmp_path / "root", doc)
    assert cli._validate_export(out)["content_sha256"] == doc["content_sha256"]


def test_init_refuses_clearance_copied_onto_other_text(work, tmp_path, monkeypatch):
    """A cleared clearance+adapter block pasted onto an export whose paragraph text differs must not pass init."""
    doc = _cleared_export(work, tmp_path, monkeypatch)
    forged = json.loads(json.dumps(doc))
    para = next(p for u in forged["units"] for p in u["paragraphs"] if p["kind"] == "paragraph")
    para["text"] += " Uncleared sentence."
    # an attacker also keeps the export self-consistent: recompute content_sha256 over the changed units
    import hashlib
    forged["content_sha256"] = hashlib.sha256(json.dumps(forged["units"], sort_keys=True, ensure_ascii=False)
                                              .encode("utf-8")).hexdigest()
    path = tmp_path / "forged.json"
    path.write_text(json.dumps(forged), encoding="utf-8")
    with pytest.raises(cli.Stop, match="text differs from the cleared input"):
        cli._validate_export(path)
    # and through init itself, no record is created
    root = tmp_path / "title"
    from tests.test_cli import run
    code, out = run("init", "--pipeline", "legacy", path, "--root", root, "--slug", SLUG)
    assert code != 0 and "text differs from the cleared input" in out
    assert not (root / "record.json").exists()


def test_init_refuses_changed_content_sha_with_same_units(work, tmp_path, monkeypatch):
    doc = _cleared_export(work, tmp_path, monkeypatch)
    forged = dict(doc, content_sha256="0" * 64)
    path = tmp_path / "forged.json"
    path.write_text(json.dumps(forged), encoding="utf-8")
    with pytest.raises(cli.Stop, match="text differs from the cleared input"):
        cli._validate_export(path)


def test_write_src_atomic_and_idempotent(work, tmp_path):
    doc = _build(rights_path=_with_rights(work, GIANT), policy_path=work / "policy.json")["doc"]
    root = tmp_path / "root"
    p = sources.write_src(root, doc)
    first = p.stat().st_mtime_ns
    assert sources.write_src(root, doc) == p and p.stat().st_mtime_ns == first
    assert not list(p.parent.glob("*.tmp"))
    with pytest.raises(ValueError, match="clearance"):
        sources.write_src(tmp_path / "other", _build()["doc"])
    assert not (tmp_path / "other").exists()


def test_detect_kinds_and_refuses_urls(tmp_path):
    export = tmp_path / "export.json"
    export.write_text(json.dumps({"units": []}))
    assert sources.detect(export) == "maison_export"
    assert sources.detect(GIANT) == "text"
    assert sources.detect(GIANT, series=True) == "series"
    assert sources.detect(FIX / "giant-folder") == "text"
    with pytest.raises(ValueError, match="a URL is never a source"):
        sources.detect("https://example.com/book")
    epub = tmp_path / "b.epub"
    epub.write_bytes(b"x")
    with pytest.raises(ValueError, match=r"\.md.*\.txt"):
        sources.detect(epub)
    other = tmp_path / "o.json"
    other.write_text("{}")
    with pytest.raises(ValueError):
        sources.detect(other)
    with pytest.raises(ValueError):
        sources.detect(FIX / "giant-folder", series=True)


def test_build_writes_nothing(work, tmp_path):
    def snap(*roots):
        return {str(p): p.stat().st_mtime_ns for r in roots for p in r.rglob("*")}
    rights = _with_rights(work, GIANT)
    before = snap(work, tmp_path)
    _build(rights_path=rights, policy_path=work / "policy.json")
    _build(work / "giant-folder", rights_path=rights, policy_path=work / "policy.json")
    assert snap(work, tmp_path) == before


def test_input_sha_file_and_folder(work):
    import hashlib
    assert sources.input_sha256(GIANT) == hashlib.sha256(GIANT.read_bytes()).hexdigest()
    a = sources.input_sha256(work / "giant-folder")
    (work / "giant-folder" / ".hidden").write_text("x")
    assert sources.input_sha256(work / "giant-folder") == a
    (work / "giant-folder" / "02-winter.txt").write_text("Changed.\n")
    assert sources.input_sha256(work / "giant-folder") != a


def test_no_literal_title_or_caps_in_sources():
    src = (Path(sources.__file__)).read_text(encoding="utf-8").lower()
    for word in ("giant", "selfish", "wilde", "thakurda"):
        assert word not in src


# ------------------------------------------------------------------------------------------------ hostile inputs
def test_adapter_refuses_symlink_file(tmp_path):
    real = tmp_path / "real.md"
    real.write_text("A plain paragraph.\n", encoding="utf-8")
    link = tmp_path / "link.md"
    link.symlink_to(real)
    with pytest.raises(ValueError) as e:
        _build(link)
    assert "symlink" in str(e.value) and "link.md" in str(e.value)


def test_adapter_refuses_symlink_folder_entry(tmp_path):
    d = tmp_path / "folder"
    d.mkdir()
    (d / "01.md").write_text("A plain paragraph.\n", encoding="utf-8")
    outside = tmp_path / "outside.md"
    outside.write_text("Elsewhere.\n", encoding="utf-8")
    (d / "02.md").symlink_to(outside)
    with pytest.raises(ValueError) as e:
        _build(d)
    assert "symlink" in str(e.value) and "02.md" in str(e.value)
    with pytest.raises(ValueError, match="symlink"):
        sources.input_sha256(d)


def test_adapter_refuses_oversized_input(tmp_path, monkeypatch):
    monkeypatch.setattr(sources, "MAX_FILE_BYTES", 100)
    big = tmp_path / "big.md"
    big.write_text("word " * 40, encoding="utf-8")
    with pytest.raises(ValueError, match=r"big\.md.*larger than"):
        _build(big)
    monkeypatch.setattr(sources, "MAX_FILE_BYTES", 100)
    monkeypatch.setattr(sources, "MAX_TOTAL_BYTES", 150)
    d = tmp_path / "many"
    d.mkdir()
    for n in "abc":
        (d / f"{n}.md").write_text("word " * 16, encoding="utf-8")        # 80 bytes each: 240 > 150 in total
    with pytest.raises(ValueError, match="total"):
        _build(d)
    assert sources.MAX_FILE_BYTES > 0 and sources.MAX_TOTAL_BYTES >= sources.MAX_FILE_BYTES


def test_write_src_uses_exclusive_temp_file(work, tmp_path, monkeypatch):
    doc = _build(rights_path=_with_rights(work, GIANT), policy_path=work / "policy.json")["doc"]
    root = tmp_path / "root"
    (root / "make").mkdir(parents=True)
    victim = tmp_path / "victim.txt"
    victim.write_text("precious", encoding="utf-8")
    (root / "make" / "src.json.tmp").symlink_to(victim)                     # the predictable name, planted
    opened = []
    real_open = sources.os.open

    def spy(path, flags, *a, **k):
        opened.append((str(path), flags))
        return real_open(path, flags, *a, **k)
    monkeypatch.setattr(sources.os, "open", spy)
    p = sources.write_src(root, doc)
    assert victim.read_text(encoding="utf-8") == "precious"
    assert json.loads(p.read_text(encoding="utf-8")) == json.loads(json.dumps(doc))
    tmps = [(n, f) for n, f in opened if n != str(p)]
    assert tmps and all(f & sources.os.O_EXCL and f & sources.os.O_CREAT for _, f in tmps)
    assert all(not n.endswith("src.json.tmp") for n, _ in tmps)
    assert [q.name for q in p.parent.iterdir() if q.name not in ("src.json", "src.json.tmp")] == []
