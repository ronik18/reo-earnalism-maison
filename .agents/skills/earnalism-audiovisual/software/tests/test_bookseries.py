"""bookseries: a book manuscript to a series scaffold (outline + one verbatim, cited script per chapter). Synthetic
manuscript under tmp_path; nothing here reads production or the network."""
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
    assert blocks[1] == "<!-- story -->\nWhat follows is a promise."            # after the first paragraph
    assert blocks[-1].strip() == "<!-- story -->\nAnd the pointer onward."
    assert "<!-- story -->\nHere is a re-hook.\n\n## A second section [2]" in s2   # between sections
    built = series.build_series(tmp_path / "out" / "outline.md", slug="x-test", language="en", rights_path=None)
    assert built["gate"]["on"] == "reviewer"
    assert bookseries.verbatim_problems(s2, _chapters()[1].text) == []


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
    assert names == ["episodes/01.md", "episodes/02.md", "episodes/03.md", "outline.md"]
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
