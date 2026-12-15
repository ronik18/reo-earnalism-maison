"""spoken: the global spoken-forms lists (references/spoken-forms-<lang>.json), learned from owner-corrected words."""
import json
import shutil
from pathlib import Path

import pytest

from eav import spoken

REFS = Path(spoken.__file__).resolve().parents[2] / "references"


@pytest.fixture
def gdir(tmp_path, monkeypatch):
    """A copy of the global lists in a tmp dir, so promote never touches references/."""
    for lang in ("bn", "en"):
        shutil.copy(REFS / f"spoken-forms-{lang}.json", tmp_path / f"spoken-forms-{lang}.json")
    monkeypatch.setattr(spoken, "GLOBAL_DIR", tmp_path)
    return tmp_path


def make_title(base, slug="tale-one", entries=None, history=(), forms=(), name=None):
    """A title root: record.json (title_slug), maison/narration-only-approval.json and specs/spoken-forms.json."""
    root = base / (name or slug)
    (root / "maison").mkdir(parents=True)
    (root / "specs").mkdir()
    (root / "record.json").write_text(json.dumps({"schema": "eav.record/1", "title_slug": slug}), encoding="utf-8")
    doc = {"schema": "earnalism.narration-only-approval.v2", "edition_slug": slug, "at": "2026-12-14",
           "narration_approval": {"quote": "I approve the takes.", "scope": "film-01: f01s003-t01"}, **(entries or {}),
           "history": list(history)}
    (root / "maison" / "narration-only-approval.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    if forms:
        (root / "specs" / "spoken-forms.json").write_text(json.dumps({"schema": spoken.SCHEMA, "forms": list(forms)},
                                                                     ensure_ascii=False), encoding="utf-8")
    return root


def structured(take, book, said, **kw):
    return {"takes": [{"take_id": take, "spoken_forms": [{"book": book, "spoken": said, **kw}]}]}


@pytest.fixture
def approval(tmp_path):
    """A title whose approval names পদাহত -> পদাহতো for f01s003-t01 in a structured take list (14 Dec)."""
    return make_title(tmp_path, entries=structured("f01s003-t01", "পদাহত", "পদাহতো"))


def title_form(book, spoken_, take="f01s002-t01"):
    return {"scene": take.rsplit("-", 1)[0], "take_id": take, "book": book, "spoken": spoken_, "why": "owner, test"}


def test_global_files_validate():
    for lang in ("bn", "en"):
        doc = json.loads((REFS / f"spoken-forms-{lang}.json").read_text(encoding="utf-8"))
        assert doc["schema"] == spoken.GLOBAL_SCHEMA == "eav.spoken-forms-global/1"
        assert doc["lang"] == lang
        spoken.validate_global(doc)
    assert spoken.load_global("en") == []


def test_bn_seed_is_only_owner_approved_pronunciations():
    forms = {f["book"]: f for f in spoken.load_global("bn")}
    assert forms["তৈল"]["spoken"] == "তৈলো"
    assert forms["গুরুতর"]["spoken"] == "গুরুতরো"
    assert forms["শুনে ছিলুম"]["spoken"] == "শুনেছিলুম"
    assert "ভাল" not in forms                      # 13/14 Dec takes not yet in the owner's narration approval
    assert "এসেচ" not in forms and "কোন" not in forms
    assert "হয় নি?" not in forms                   # an approved reading that adds a word, not a pronunciation
    for f in forms.values():
        assert "owner" in f["source"] and len(f["date"]) == 10


def test_global_fills_missing_title_form(gdir, approval):
    assert spoken.promote("bn", "পদাহত", "পদাহতো", "owner, test", root=approval, take_id="f01s003-t01")
    title = [title_form("তৈল", "তৈলো")]
    merged = spoken.with_global(title, "bn")
    assert merged[0] == title[0] and {"পদাহত", "গুরুতর", "তৈল"} <= {f["book"] for f in merged[1:]}
    g = next(f for f in merged if f["book"] == "পদাহত")
    assert g["spoken"] == "পদাহতো" and g["global"] is True and g["take_id"] == g["scene"] == "*"
    spoken.forms_sha256(merged)                                   # review I7: every form has what forms_sha256 reads
    doc = {"schema": spoken.SCHEMA, "forms": merged}
    assert spoken.for_take(doc, "f01s002-t01") == title           # no KeyError on a global form


def test_title_form_wins_only_for_its_own_word(gdir):
    # review I7: a title form overrides the global form of the same word in its take, and hides nothing else
    title = [title_form("তৈল", "তৈল্", take="f01s003-t01")]
    scripts = {"f01s003-t01": "[calm] তৈল আর গুরুতর কথা", "f01s004-t01": "তৈল ফুরাইল"}
    merged = spoken.with_global(title, "bn", scripts)
    got = {(f["take_id"], f["book"]): f["spoken"] for f in merged}
    assert got[("f01s003-t01", "তৈল")] == "তৈল্"                  # the title form, once
    assert ("f01s003-t01", "গুরুতর") in got                       # another word of that take still gets its global form
    assert got[("f01s004-t01", "তৈল")] == "তৈলো"                  # another take keeps the global form
    assert ("f01s004-t01", "গুরুতর") not in got                   # only words the script holds
    assert len([k for k in got if k == ("f01s003-t01", "তৈল")]) == 1
    g = next(f for f in merged if f.get("global") and f["take_id"] == "f01s004-t01")
    assert g["scene"] == "f01s004" and g["why"].startswith("global bn")
    doc = {"schema": spoken.SCHEMA, "forms": title}
    forms = spoken.for_take_with_global(doc, "f01s003-t01", scripts["f01s003-t01"], "bn")
    assert spoken.apply(scripts["f01s003-t01"], forms) == "[calm] তৈল্ আর গুরুতরো কথা"


def test_scan_finds_bengali_words_with_word_boundaries(gdir):
    script = "[calm] তাহার তৈল ফুরাইল, তৈলের দাম গুরুতর হইল; গুরুতরো নয়।"
    found = spoken.scan(script, "bn")
    assert found == ["তৈল", "গুরুতর"]                    # তৈলের is not তৈল (a Bengali letter follows)
    assert spoken.scan("[তৈল] অন্য কথা", "bn") == []    # inside an audio tag: never
    assert spoken.scan("শুনে ছিলুম আমি", "bn") == ["শুনে ছিলুম"]


def test_promote_refuses_conflict(gdir, approval):
    kw = {"take_id": "f01s003-t01", "root": approval}
    assert spoken.promote("bn", "পদাহত", "পদাহতো", "owner corrected, test", **kw) is True
    before = (gdir / "spoken-forms-bn.json").read_bytes()
    assert spoken.promote("bn", "পদাহত", "পদাহতো", "owner corrected again", **kw) is False   # once
    assert (gdir / "spoken-forms-bn.json").read_bytes() == before
    with pytest.raises(ValueError, match="পদাহত"):
        spoken.promote("bn", "পদাহত", "পদাহত্", "someone else", **kw)
    assert (gdir / "spoken-forms-bn.json").read_bytes() == before
    with pytest.raises(ValueError):
        spoken.promote("bn", "তৈল", "তৈল", "changes nothing", **kw)
    with pytest.raises(ValueError):
        spoken.promote("xx", "a", "b", "no such list", **kw)
    doc = json.loads((gdir / "spoken-forms-bn.json").read_text(encoding="utf-8"))
    assert doc["forms"][-1]["book"] == "পদাহত" and doc["forms"][-1]["source"] == "owner corrected, test"
    assert doc["forms"][-1]["take_id"] == "f01s003-t01" and doc["forms"][-1]["title"] == "tale-one"
    assert doc["forms"][-1]["date"] == "2026-12-14"                # the approval's date, never the caller's


def test_promote_refuses_ambiguous_words_and_words_built_on_them(gdir, tmp_path):
    # root's ruling: কোন/কোনো and কখন/কখনো depend on context and stay per-take, and so do compounds on them
    before = (gdir / "spoken-forms-bn.json").read_bytes()
    for i, (book, said) in enumerate((("কোন", "কোনো"), ("কখন", "কখনো"), ("কোন দিকে", "কোনো দিকে"),
                                      ("কোনদিন", "কোনোদিন"), ("কখনও", "কখনো"))):
        root = make_title(tmp_path, entries=structured("f01s003-t01", book, said), name=f"amb{i}")
        with pytest.raises(ValueError, match="ambiguous|pronunciation"):
            spoken.promote("bn", book, said, "owner corrected, test", root=root, take_id="f01s003-t01")
    assert (gdir / "spoken-forms-bn.json").read_bytes() == before
    doc = json.loads(before)
    assert {"কোন", "কখন"} <= set(doc["ambiguous"])
    for book in ("কখন", "কোনদিন"):
        bad = {**doc, "forms": doc["forms"] + [{"book": book, "spoken": book + "ো", "source": "owner", "date": "2026-12-14"}]}
        with pytest.raises(ValueError, match="ambiguous"):
            spoken.validate_global(bad)                           # a hand edit cannot slip one in either


def test_promote_refuses_a_reading_that_changes_a_word(gdir, approval):
    kw = {"take_id": "f01s003-t01", "root": approval}
    for book, said in (("জমিদারের এককালে", "জমিদারেরা এককালে"), ("হয় নি?", "হয়নি তো?"), ("এসেচ", "এসেছ")):
        assert not spoken.pronunciation_only("bn", book, said)
        with pytest.raises(ValueError, match="pronunciation"):
            spoken.promote("bn", book, said, "owner, test", **kw)
    for book, said in (("তৈল", "তৈলো"), ("গুরুতর", "গুরুতরো"), ("শুনে ছিলুম", "শুনেছিলুম")):
        assert spoken.pronunciation_only("bn", book, said)
    with pytest.raises(ValueError, match="pronunciation"):
        spoken.promote("en", "colour", "color", "owner, test", **kw)   # no check for English yet: nothing promoted


def test_promote_refuses_two_words_unless_the_approval_names_the_pair(gdir, tmp_path):
    # re-review I6: কাল/কালো, বল/বলো and কর/করো pass the spelling test but are different words when heard
    before = (gdir / "spoken-forms-bn.json").read_bytes()
    for i, (book, said) in enumerate((("কাল", "কালো"), ("বল", "বলো"), ("কর", "করো"), ("কাল রাতে", "কালো রাতে"))):
        assert spoken.pronunciation_only("bn", book, said)          # the spelling alone cannot tell
        root = make_title(tmp_path, entries=structured("f01s003-t01", book, said), name=f"two{i}")
        with pytest.raises(ValueError, match="two words"):
            spoken.promote("bn", book, said, "owner, test", root=root, take_id="f01s003-t01")
    assert (gdir / "spoken-forms-bn.json").read_bytes() == before
    root = make_title(tmp_path, entries=structured("f01s003-t01", "কর", "করো", two_words_approved=True), name="named")
    assert spoken.promote("bn", "কর", "করো", "owner named the pair", root=root, take_id="f01s003-t01") is True
    doc = json.loads((gdir / "spoken-forms-bn.json").read_text(encoding="utf-8"))
    assert doc["forms"][-1]["two_words_approved"] is True
    spoken.validate_global(doc)
    doc["forms"][-1].pop("two_words_approved")
    with pytest.raises(ValueError, match="two words"):
        spoken.validate_global(doc)


def test_promote_needs_the_owner_approval_of_this_form_of_this_title(gdir, tmp_path):
    """Re-review I6 (a) to (c): the caller's date, a take that never carried the form, and another title's or another
    file's approval are each refused; nothing is written."""
    before = (gdir / "spoken-forms-bn.json").read_bytes()

    def refused(root, book="পদাহত", said="পদাহতো", take="f01s003-t01"):
        with pytest.raises(ValueError, match="did not approve"):
            spoken.promote("bn", book, said, "owner, test", root=root, take_id=take)

    with pytest.raises(TypeError):                                   # (a) a date is never the caller's
        spoken.promote("bn", "পদাহত", "পদাহতো", "x", date="2026-12-12", root=tmp_path, take_id="f01s003-t01")
    # (a) the take was approved on 12 Dec with another form; its ভালো row has no approval of its own
    hist = [{"at": "2026-12-12", "narration_approval": {"scope": "film-01: f01s005-t03 (শুনেছিলুম)"}}]
    rows = [title_form("শুনে ছিলুম", "শুনেছিলুম", take="f01s005-t03"), title_form("ভাল", "ভালো", take="f01s005-t03")]
    refused(make_title(tmp_path, history=hist, forms=rows, name="a"), "ভাল", "ভালো", "f01s005-t03")
    # (b) an approved take that never had the form
    refused(make_title(tmp_path, forms=[title_form("তৈল", "তৈলো")], name="b"), "জুটিল", "জুটিলো", "f01s002-t01")
    refused(make_title(tmp_path, entries=structured("f01s004-t02", "তৈল", "তৈলো"), name="b2"), take="f01s004-t02")
    # (c) another title's approval, a file elsewhere, a loose mention, no record
    other = make_title(tmp_path, slug="tale-two", entries=structured("f01s003-t01", "পদাহত", "পদাহতো"), name="c")
    doc = json.loads((other / "maison" / "narration-only-approval.json").read_text(encoding="utf-8"))
    doc["edition_slug"] = "tale-one"                                 # an approval for another title than record.json's
    (other / "maison" / "narration-only-approval.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    refused(other)
    elsewhere = make_title(tmp_path, entries=structured("f01s003-t01", "পদাহত", "পদাহতো"), name="d")
    (elsewhere / "maison" / "narration-only-approval.json").rename(elsewhere / "maison" / "old-v1-approval.json")
    refused(elsewhere)
    loose = make_title(tmp_path, entries={"note": "The f01s003-t02 re-slice changes no audio"}, name="e",
                       forms=[{**title_form("পদাহত", "পদাহতো", take="f01s003-t02"), "approved_at": "2026-12-14"}])
    refused(loose, take="f01s003-t02")
    norec = make_title(tmp_path, entries=structured("f01s003-t01", "পদাহত", "পদাহতো"), name="f")
    (norec / "record.json").unlink()
    refused(norec)
    assert (gdir / "spoken-forms-bn.json").read_bytes() == before


def test_promote_from_an_approved_title_spoken_forms_row(gdir, tmp_path):
    # no structured take list: the title's own row carries approved_at, and the approval of that day names the take
    rows = [{**title_form("পদাহত", "পদাহতো", take="f01s004-t03"), "approved_at": "2026-12-13"}]
    hist = [{"at": "2026-12-13", "narration_approval": {"scope": "film-01: f01s004-t02/t03"}}]
    root = make_title(tmp_path, history=hist, forms=rows)
    assert spoken.approved_form(root, "f01s004-t03", "পদাহত", "পদাহতো") == {"date": "2026-12-13",
                                                                          "two_words_approved": False,
                                                                          "how": "spoken-forms"}
    assert spoken.approved_form(root, "f01s004-t03", "পদাহত", "পদাহত্") is None      # another spoken form
    assert spoken.promote("bn", "পদাহত", "পদাহতো", "owner, test", root=root, take_id="f01s004-t03") is True
    assert json.loads((gdir / "spoken-forms-bn.json").read_text(encoding="utf-8"))["forms"][-1]["date"] == "2026-12-13"
    wrong_day = make_title(tmp_path, history=hist, name="w",
                           forms=[{**title_form("পদাহত", "পদাহতো", take="f01s004-t03"), "approved_at": "2026-12-14"}])
    assert spoken.approved_form(wrong_day, "f01s004-t03", "পদাহত", "পদাহতো") is None  # the 14 Dec entry names no t03


def test_existing_spoken_tests_unchanged(gdir):
    """The title list keeps its exact behaviour: validate, apply and the merge with no global form change nothing."""
    doc = {"schema": spoken.SCHEMA, "forms": [title_form("তৈল", "তৈলো")]}
    forms = spoken.validate(doc)
    assert spoken.apply("[calm] তৈল আনো", forms) == "[calm] তৈলো আনো"
    (gdir / "spoken-forms-bn.json").write_text(json.dumps({"schema": spoken.GLOBAL_SCHEMA, "lang": "bn", "forms": []}),
                                               encoding="utf-8")
    assert spoken.with_global(forms, "bn") == forms
    assert spoken.with_global(forms, "bn", {"f01s002-t01": "[calm] তৈল আনো"}) == forms
    with pytest.raises(ValueError):
        spoken.validate({"schema": spoken.SCHEMA, "forms": [{"book": "a", "spoken": "b"}]})
