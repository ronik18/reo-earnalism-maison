"""bookseries: a book manuscript to a series scaffold (outline + one verbatim, cited script per chapter). Synthetic
manuscript under tmp_path; nothing here reads production or the network."""
import hashlib
import json

import pytest

from eav import bookseries, cli, series

HEADING = r"^CHAPTER (?P<n>\d+): (?P<title>.+)$"
NBSP = " "
MANUSCRIPT = (
    "A Synthetic Book\n\nBy Nobody\n\nA preface paragraph that is not a chapter.\n\n"
    "CHAPTER 1: First tide\n\n"
    "The harbour opened at dawn and the boats went out.\n\n"
    "By noon the fleet was gone and the quay fell quiet.\n\n"
    "CHAPTER 2: The “middle” road\n\n"
    f"She said, “it was never that simple,” and left{NBSP}early.\n\n"
    "Nobody argued with her after that.\n\n"
    "## A second section\n\n"
    "১২৩ lines were written in the old register that year.\n\n"
    "Then the second line ran on\nacross two source lines.\n\n"
    "CHAPTER 3: Short\n\n"
    "Only one paragraph here.\n"
)


def _chapters():
    return bookseries.split_chapters(MANUSCRIPT, HEADING)


def _scaffold(tmp_path, **kw):
    kw.setdefault("title", "A Synthetic Book")
    kw.setdefault("language", "en")
    kw.setdefault("source_ref", "synthetic-book")
    return bookseries.scaffold(_chapters(), tmp_path / "out", **kw)


def test_split_chapters_numbers_and_titles():
    chs = _chapters()
    assert [(c.n, c.title) for c in chs] == [(1, "First tide"), (2, "The “middle” road"), (3, "Short")]
    assert chs[0].text.startswith("The harbour opened") and chs[0].text.endswith("the quay fell quiet.")
    assert "CHAPTER" not in chs[0].text
    assert NBSP in chs[1].text and "“" in chs[1].text       # nothing folded on the way in


def test_split_refuses_decreasing_numbers():
    with pytest.raises(ValueError, match="strictly increase"):
        bookseries.split_chapters("CHAPTER 2: B\n\nx\n\nCHAPTER 1: A\n\ny\n", HEADING)
    with pytest.raises(ValueError, match="strictly increase"):
        bookseries.split_chapters("CHAPTER 1: A\n\nx\n\nCHAPTER 1: B\n\ny\n", HEADING)


def test_split_refuses_no_heading_and_a_regex_without_groups():
    with pytest.raises(ValueError, match="no chapter heading"):
        bookseries.split_chapters("just prose\n", HEADING)
    with pytest.raises(ValueError, match="named groups"):
        bookseries.split_chapters("CHAPTER 1: A\n", r"^CHAPTER (\d+): (.+)$")


def test_front_matter_is_not_a_chapter():
    fm = bookseries.front_matter(MANUSCRIPT, HEADING)
    assert fm.startswith("A Synthetic Book") and fm.endswith("not a chapter.")
    assert all("preface" not in c.text for c in _chapters())


def test_scaffold_round_trips_through_series(tmp_path):
    res = _scaffold(tmp_path)
    assert res["episodes"] == [1, 2, 3] and res["outline"] == tmp_path / "out" / "outline.md"
    d = series.parse_outline(res["outline"])
    assert [e["n"] for e in d["episodes"]] == [1, 2, 3]
    assert d["sources"] == [{"n": n, "ref": f"synthetic-book#chapter-{n}"} for n in (1, 2, 3)]
    assert d["episodes"][0]["script"] == "episodes/01.md" and d["language"] == "en"
    built = series.build_series(res["outline"], slug="x-test", language="en", rights_path=None)
    assert built["gate"]["on"] == "reviewer"                      # no fact-check yet
    spoken = [p["text"] for u in built["doc"]["units"] for p in u["paragraphs"]]
    assert spoken and not any("[" in t for t in spoken)


def test_scaffold_writes_verbatim_paragraphs_each_cited(tmp_path):
    res = _scaffold(tmp_path)
    s2 = (tmp_path / "out" / "episodes" / "02.md").read_text(encoding="utf-8")
    assert f"She said, “it was never that simple,” and left{NBSP}early. [2]" in s2
    assert "## A second section [2]" in s2
    assert bookseries.verbatim_problems(s2, _chapters()[1].text) == []
    assert res["episodes"] == [1, 2, 3]


def test_story_lines_become_story_blocks(tmp_path):
    story = {2: ["What follows is a promise.", "Here is a re-hook.", "And the pointer onward."]}
    _scaffold(tmp_path, story=story)
    s2 = (tmp_path / "out" / "episodes" / "02.md").read_text(encoding="utf-8")
    blocks = s2.split("\n\n")
    assert blocks[0] == "<!-- story -->\nWhat follows is a promise."            # the introduction is block 0
    assert blocks[1] == f"She said, “it was never that simple,” and left{NBSP}early. [2]"   # then the chapter
    assert blocks[-1].strip() == "<!-- story -->\nAnd the pointer onward."
    assert "<!-- story -->\nHere is a re-hook.\n\n## A second section [2]" in s2   # between sections
    built = series.build_series(tmp_path / "out" / "outline.md", slug="x-test", language="en", rights_path=None)
    assert built["gate"]["on"] == "reviewer"
    assert bookseries.verbatim_problems(s2, _chapters()[1].text) == []


def _episode_of(tmp_path, story, chapter=None):
    ch = chapter or bookseries.Chapter(14, "The Road", "## Chapter Fourteen\n\n## The Road\n\n"
                                                      "The harbour opened at dawn.\n\nBy noon the fleet was gone.\n\nThe quay fell quiet.")
    bookseries.scaffold([ch], tmp_path / "out", title="T", language="en", source_ref="r", story={14: story} if story else None)
    return ch, (tmp_path / "out" / "episodes" / "14.md").read_text(encoding="utf-8")


def test_the_introduction_is_block_zero_then_the_chapter_name_lines_verbatim(tmp_path):
    ch, s = _episode_of(tmp_path, ["This chapter follows the harbour.", "A re-hook.", "Next: the sea."])
    blocks = s.split("\n\n")
    assert blocks[0] == "<!-- story -->\nThis chapter follows the harbour."      # fails if it lands after a paragraph
    assert blocks[1] == "## Chapter Fourteen [14]" and blocks[2] == "## The Road [14]"
    assert blocks[3] == "The harbour opened at dawn. [14]"
    assert blocks[-1].strip() == "<!-- story -->\nNext: the sea."
    assert s.count("This chapter follows the harbour.") == 1                  # not repeated after the first paragraph
    assert bookseries.verbatim_problems(s, ch.text) == []
    assert bookseries.verbatim_problems(s, ch.text, strict=True) == []
    series.parse_script(s, {14: "r#chapter-14"})                              # a leading story block is accepted


def test_an_introduction_only_episode_has_no_pointer(tmp_path):
    ch, s = _episode_of(tmp_path, ["This chapter follows the harbour."])
    blocks = s.split("\n\n")
    assert blocks[0] == "<!-- story -->\nThis chapter follows the harbour."
    assert blocks[1] == "## Chapter Fourteen [14]"
    assert s.count("<!-- story -->") == 1 and not s.rstrip().endswith("harbour.")
    assert bookseries.verbatim_problems(s, ch.text, strict=True) == []


def test_a_chapter_without_heading_blocks_still_starts_with_the_introduction(tmp_path):
    ch = bookseries.Chapter(14, "The Road", "The harbour opened at dawn.\n\nBy noon the fleet was gone.")
    _, s = _episode_of(tmp_path, ["Intro.", "Pointer."], ch)
    assert s.split("\n\n")[0] == "<!-- story -->\nIntro."
    assert s.split("\n\n")[1] == "The harbour opened at dawn. [14]"


def test_no_story_lines_scaffold_without_an_introduction(tmp_path):
    ch, s = _episode_of(tmp_path, None)
    assert "<!-- story -->" not in s and s.startswith("## Chapter Fourteen [14]")
    assert bookseries.verbatim_problems(s, ch.text, strict=True) == []


def test_story_for_an_unknown_chapter_or_too_many_rehooks_is_refused(tmp_path):
    with pytest.raises(ValueError, match="chapter 9"):
        _scaffold(tmp_path, story={9: ["x"]})
    with pytest.raises(ValueError, match="re-hook"):
        _scaffold(tmp_path, story={3: ["a", "b", "c", "d", "e"]})
    assert not (tmp_path / "out").exists()                         # validated before anything is written


def test_only_writes_just_that_chapter(tmp_path):
    res = _scaffold(tmp_path, only={2})
    d = series.parse_outline(res["outline"])
    assert res["episodes"] == [2] and [e["n"] for e in d["episodes"]] == [2]
    assert [s["n"] for s in d["sources"]] == [2]
    assert sorted(p.name for p in (tmp_path / "out" / "episodes").iterdir()) == ["02.md"]
    with pytest.raises(ValueError, match="chapter 7"):
        bookseries.scaffold(_chapters(), tmp_path / "o2", title="T", language="en", source_ref="r", only={7})


def test_scaffold_never_writes_factcheck_or_rights(tmp_path):
    _scaffold(tmp_path, story={1: ["a", "b"]})
    names = sorted(p.relative_to(tmp_path / "out").as_posix() for p in (tmp_path / "out").rglob("*") if p.is_file())
    assert names == ["chapters/01.txt", "chapters/02.txt", "chapters/03.txt", "episodes/01.md", "episodes/02.md",
                     "episodes/03.md", "manifest.json", "outline.md"]
    assert not any("factcheck" in n or "rights" in n or "signoff" in n for n in names)


def test_scaffold_refuses_to_overwrite(tmp_path):
    _scaffold(tmp_path)
    with pytest.raises(ValueError, match="already exists"):
        _scaffold(tmp_path)


def test_scaffold_refuses_a_chapter_with_a_citation_lookalike(tmp_path):
    chs = [bookseries.Chapter(1, "A", "A claim already shaped like a marker [3] in the book.")]
    with pytest.raises(ValueError, match="citation marker"):
        bookseries.scaffold(chs, tmp_path / "o", title="T", language="en", source_ref="r")


def test_verbatim_problems_flags_an_edited_paragraph():
    chapter = "The harbour opened at dawn.\n\nBy noon the fleet was gone."
    ok = "The harbour opened at dawn. [1]\n\nBy noon the fleet was gone. [1]\n"
    assert bookseries.verbatim_problems(ok, chapter) == []
    edited = "The harbour opened at dawn. [1]\n\nBy noon the fleet had gone. [1]\n"
    probs = bookseries.verbatim_problems(edited, chapter)
    assert len(probs) == 1 and "By noon the fleet had gone" in probs[0] and "paragraph 2" in probs[0]
    # whitespace runs and line breaks are not edits (claims.norm)
    assert bookseries.verbatim_problems("The harbour  opened\nat dawn. [1]\n", chapter) == []


def test_verbatim_ignores_story_blocks():
    chapter = "The harbour opened at dawn."
    script = "<!-- story -->\nA promise that is not in the book.\n\nThe harbour opened at dawn. [1]\n\n<!-- story -->\nA pointer.\n"
    assert bookseries.verbatim_problems(script, chapter) == []


def test_verbatim_does_not_fold_quotes_dashes_or_nbsp():
    chapter = f"She said, “no” — and left{NBSP}early."
    assert bookseries.verbatim_problems(f"She said, “no” — and left{NBSP}early. [1]\n", chapter) == []
    for edited in ('She said, "no" — and left early.', "She said, “no” - and left early.",
                   "She said, “no” — and left early."):
        assert len(bookseries.verbatim_problems(edited + " [1]\n", chapter)) == 1, edited


def test_cli_series_scaffold(tmp_path, capsys):
    ms = tmp_path / "book.md"
    ms.write_text(MANUSCRIPT, encoding="utf-8")
    story = tmp_path / "story.json"
    story.write_text(json.dumps({"1": ["Opening promise.", "Where it leads."]}), encoding="utf-8")
    out = tmp_path / "scaf"
    argv = ["series-scaffold", "--manuscript", str(ms), "--heading-re", HEADING, "--title", "A Synthetic Book",
            "--language", "en", "--source-ref", "synthetic-book", "--out", str(out), "--only", "1", "--only", "3",
            "--story", str(story)]
    assert cli.main(argv) == 0
    assert "episodes: 1, 3" in capsys.readouterr().out
    assert [e["n"] for e in series.parse_outline(out / "outline.md")["episodes"]] == [1, 3]
    assert "<!-- story -->\nOpening promise." in (out / "episodes" / "01.md").read_text(encoding="utf-8")
    # a refusal is a STOP line with exit 2, never a traceback
    assert cli.main(argv) == 2
    text = capsys.readouterr().out
    assert "STOP:" in text and "Traceback" not in text


# ------------------------------------------------------------------------------------------------ fix round 1
def test_split_heading_regex_is_ascii_so_a_bengali_digit_body_line_is_not_a_chapter():
    rx = r"^(?P<n>\d+)\. (?P<title>.+)$"
    text = "1. First\n\nbody\n\n৩. ১৯৪৭ সালে\n\nmore body\n"
    chs = bookseries.split_chapters(text, rx)
    assert [c.n for c in chs] == [1] and "৩." in chs[0].text
    with pytest.raises(ValueError, match="not an ASCII integer"):
        bookseries.split_chapters("Chapter ৩: T\n\nx\n", r"^Chapter (?P<n>\S+): (?P<title>.+)$")


def test_an_indented_heading_line_is_a_paragraph_as_parse_markdown_reads_it():
    kinds = [b["kind"] for b in bookseries._chapter_blocks("   ## indented\n\n## real\n\n#### four hashes")]
    assert kinds == ["paragraph", "heading", "paragraph"]


def test_file_number_width_comes_from_the_whole_book(tmp_path):
    chs = [bookseries.Chapter(1, "A", "One."), bookseries.Chapter(100, "B", "Two.")]
    bookseries.scaffold(chs, tmp_path / "o", title="T", language="en", source_ref="r", only={1})
    assert [p.name for p in (tmp_path / "o" / "episodes").iterdir()] == ["001.md"]


def _run(capsys, *argv):
    code = cli.main(list(argv))
    return code, capsys.readouterr().out


def _book(tmp_path):
    ms = tmp_path / "book.md"
    ms.write_text(MANUSCRIPT, encoding="utf-8")
    return ["--manuscript", str(ms), "--heading-re", HEADING]


def test_cli_prints_one_table_line_per_chapter_and_expect_stops_before_writing(tmp_path, capsys):
    base = _book(tmp_path) + ["--title", "T", "--language", "en", "--source-ref", "r", "--out", str(tmp_path / "o")]
    code, out = _run(capsys, "series-scaffold", *base, "--expect", "2")
    assert code == 2 and "STOP:" in out and "expected 2 chapters" in out and "found 3" in out
    assert out.count("chapter ") >= 3 and not (tmp_path / "o").exists()
    code, out = _run(capsys, "series-scaffold", *base, "--expect", "3")
    assert code == 0
    lines = [ln for ln in out.splitlines() if ln.startswith("chapter ")]
    assert len(lines) == 3 and "First tide" in lines[0] and "2 paragraphs" in lines[0] and f"{len(_chapters()[0].text)} chars" in lines[0]


def test_cli_truncates_a_long_title_in_the_table(tmp_path, capsys):
    ms = tmp_path / "b.md"
    ms.write_text("CHAPTER 1: " + "w" * 90 + "\n\nBody.\n", encoding="utf-8")
    code, out = _run(capsys, "series-scaffold", "--manuscript", str(ms), "--heading-re", HEADING, "--title", "T",
                     "--language", "en", "--source-ref", "r", "--out", str(tmp_path / "o"))
    line = next(ln for ln in out.splitlines() if ln.startswith("chapter 1"))
    assert code == 0 and "w" * 60 in line and "w" * 61 not in line


CH = "The harbour opened at dawn.\n\nHowever, some say it opened later.\n\nBy noon the fleet was gone."


def _strict(script):
    return bookseries.verbatim_problems(script, CH, strict=True)


def test_strict_passes_a_clean_script_and_the_default_still_ignores_omissions():
    clean = ("The harbour opened at dawn. [1]\n\n<!-- story -->\nA re-hook.\n\n"
             "However, some say it opened later. [1]\n\nBy noon the fleet was gone. [1]\n")
    assert _strict(clean) == []
    dropped = "The harbour opened at dawn. [1]\n\nBy noon the fleet was gone. [1]\n"
    assert bookseries.verbatim_problems(dropped, CH) == []          # default behaviour is unchanged


def test_strict_reports_a_dropped_hedge_paragraph():
    probs = _strict("The harbour opened at dawn. [1]\n\nBy noon the fleet was gone. [1]\n")
    assert probs == ['chapter paragraph 2 is missing from the script: "However, some say it opened later."']


def test_strict_reports_reordered_and_duplicated_paragraphs():
    swapped = ("The harbour opened at dawn. [1]\n\nBy noon the fleet was gone. [1]\n\n"
               "However, some say it opened later. [1]\n")
    probs = _strict(swapped)
    assert len(probs) == 1 and "out of chapter order" in probs[0] and "chapter paragraph 2" in probs[0]
    dup = CH.replace("\n\n", " [1]\n\n") + " [1]\n\nThe harbour opened at dawn. [1]\n"
    probs = _strict(dup)
    assert len(probs) == 1 and "chapter paragraph 1 is used twice" in probs[0]


def test_strict_reports_a_cited_paragraph_rewritten_as_a_story_block_as_missing():
    script = ("The harbour opened at dawn. [1]\n\n<!-- story -->\nHowever, some say it opened later.\n\n"
              "By noon the fleet was gone. [1]\n")
    probs = _strict(script)
    assert probs == ['chapter paragraph 2 is missing from the script: "However, some say it opened later."']


def test_strict_keeps_reporting_edits_and_truncates_the_quoted_start():
    probs = bookseries.verbatim_problems("An edited line. [1]\n", "x" * 60, strict=True)
    assert any("not verbatim" in p for p in probs) and any('"' + "x" * 40 + '"' in p and "x" * 41 not in p for p in probs)


def test_cli_verify_runs_the_strict_check_on_every_episode_and_writes_nothing(tmp_path, capsys):
    base = _book(tmp_path)
    out = tmp_path / "scaf"
    assert _run(capsys, "series-scaffold", *base, "--title", "T", "--language", "en", "--source-ref", "r", "--out", str(out))[0] == 0
    before = sorted(p.name for p in out.rglob("*"))
    code, text = _run(capsys, "series-scaffold", *base, "--verify", str(out / "episodes"))
    assert code == 0 and "verified 3 episode" in text
    ep = out / "episodes" / "02.md"
    ep.write_text(ep.read_text(encoding="utf-8").replace("Nobody argued with her after that. [2]\n\n", ""), encoding="utf-8")
    code, text = _run(capsys, "series-scaffold", *base, "--verify", str(out / "episodes"))
    assert code == 2 and "02.md: chapter paragraph 2 is missing" in text and "Traceback" not in text
    assert sorted(p.name for p in out.rglob("*")) == before
    (out / "episodes" / "09.md").write_text("x [9]\n", encoding="utf-8")
    code, text = _run(capsys, "series-scaffold", *base, "--verify", str(out / "episodes"))
    assert code == 2 and "09.md: no chapter 9" in text


def test_cli_scaffold_still_needs_its_inputs_when_not_verifying(tmp_path, capsys):
    code, text = _run(capsys, "series-scaffold", *_book(tmp_path))
    assert code == 2 and "--out" in text


# ------------------------------------------------------------------------------------------------ final fix: manifest
def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def test_scaffold_writes_each_chapter_text_and_a_manifest_binding_them(tmp_path):
    ms_sha = _sha(MANUSCRIPT.encode())
    res = _scaffold(tmp_path, manuscript_sha256=ms_sha)
    out = tmp_path / "out"
    assert res["manifest"] == out / "manifest.json"
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["schema"] == "eav.series-manifest/1" and m["title"] == "A Synthetic Book"
    assert m["source_ref"] == "synthetic-book" and m["manuscript_sha256"] == ms_sha
    assert [r["n"] for r in m["chapters"]] == [1, 2, 3]
    for ch, row in zip(_chapters(), m["chapters"]):
        assert row["file"] == f"chapters/{ch.n:02d}.txt"
        raw = (out / row["file"]).read_bytes()
        assert raw == ch.text.encode("utf-8")            # exactly the text the scaffold verified the script against
        assert row["sha256"] == _sha(raw)


def test_manifest_sha_is_what_the_claims_gate_hashes(tmp_path):
    from eav import claims
    _scaffold(tmp_path)
    out = tmp_path / "out"
    row = json.loads((out / "manifest.json").read_text(encoding="utf-8"))["chapters"][1]
    text = (out / row["file"]).read_bytes().decode("utf-8")
    doc = {"schema": "eav.claims/1", "film": 2, "people": [], "claims": [],
           "source": {"path": row["file"], "sha256": row["sha256"]}}
    assert claims.check(doc, text, []) == []


def test_manifest_without_a_manuscript_sha_records_null(tmp_path):
    _scaffold(tmp_path)
    assert json.loads((tmp_path / "out" / "manifest.json").read_text(encoding="utf-8"))["manuscript_sha256"] is None
    with pytest.raises(ValueError, match="manuscript_sha256"):
        _scaffold(tmp_path / "x", manuscript_sha256="not-a-sha")


def test_only_writes_just_that_chapters_text_and_row(tmp_path):
    _scaffold(tmp_path, only={2})
    out = tmp_path / "out"
    assert sorted(p.name for p in (out / "chapters").iterdir()) == ["02.txt"]
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert [(r["n"], r["file"]) for r in m["chapters"]] == [(2, "chapters/02.txt")]


@pytest.mark.parametrize("present", ["manifest.json", "chapters/02.txt"])
def test_an_existing_manifest_or_chapter_text_is_never_overwritten(tmp_path, present):
    out = tmp_path / "out"
    (out / "chapters").mkdir(parents=True)
    (out / present).write_text("theirs", encoding="utf-8")
    with pytest.raises(ValueError, match="already exists"):
        _scaffold(tmp_path)
    assert (out / present).read_text(encoding="utf-8") == "theirs"
    assert not (out / "outline.md").exists() and not (out / "episodes").exists()   # checked before anything is written


def test_cli_scaffold_pins_the_manuscript_bytes_in_the_manifest(tmp_path, capsys):
    ms = tmp_path / "book.md"
    raw = MANUSCRIPT.replace("\n", "\r\n").encode("utf-8")
    ms.write_bytes(raw)
    out = tmp_path / "scaf"
    code, text = _run(capsys, "series-scaffold", "--manuscript", str(ms), "--heading-re", HEADING, "--title", "T",
                      "--language", "en", "--source-ref", "r", "--out", str(out), "--only", "3")
    assert code == 0, text
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["manuscript_sha256"] == _sha(raw) and [r["n"] for r in m["chapters"]] == [3]
    assert (out / "chapters" / "03.txt").read_bytes() == b"Only one paragraph here."
    assert "manifest" in text
    assert f"cp -r {out / 'manifest.json'} {out / 'outline.md'} {out / 'chapters'} {out / 'episodes'} <title root>/" in text   # the exact copy step
    from eav import claims
    doc = {"source": {"sha256": m["chapters"][0]["sha256"]}}
    assert claims.manifest_problems(doc, m, 3) == []                                  # a real scaffold's manifest binds


def test_a_library_scaffold_without_the_manuscript_sha_does_not_bind(tmp_path):
    from eav import claims
    _scaffold(tmp_path)
    m = json.loads((tmp_path / "out" / "manifest.json").read_text(encoding="utf-8"))
    out = claims.manifest_problems({"source": {"sha256": m["chapters"][0]["sha256"]}}, m, 1)
    assert any("manuscript_sha256" in line for line in out), out
