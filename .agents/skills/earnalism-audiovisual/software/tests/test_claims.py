"""The claims ledger: every on-screen date, number, quotation and label traces to a verbatim cite in the book."""
import hashlib
import json

import pytest

from eav import claims
from eav.cli import Stop  # noqa: F401  (the gate exits through it)

CHAPTER = ("The court sat in 1998 and ruled. Reportedly 3,000 were killed in the riots. "
           "He wrote, “a b”, and left the hall.")


def _doc(items, chapter=CHAPTER, film=1):
    return {"schema": "eav.claims/1", "film": film,
            "source": {"path": "source/ch.txt", "sha256": hashlib.sha256(chapter.encode()).hexdigest()},
            "people": [], "claims": items}


def _claim(i="c1", shot="s1-1", kind="date", text="1998", cite="The court sat in 1998 and ruled.", hedge=None):
    return {"id": i, "shot": shot, "kind": kind, "text": text, "cite": cite, "hedge": hedge}


def _plan(subject="a map", sid="s1", n=1):
    return {"scene_id": sid, "shots": [{"n": n, "start": 0.0, "end": 4.0, "subject": subject}]}


def _check(items, plans=None, chapter=CHAPTER):
    return claims.check(_doc(items, chapter), chapter, plans if plans is not None else [_plan("a ledger dated 1998")])


def test_cite_must_be_verbatim_in_chapter():
    out = _check([_claim(cite="The court never sat in 1998.")])
    assert "claim c1: cite not found in the chapter" in out


def test_text_must_appear_in_its_cite():
    out = _check([_claim(text="1998", cite="He wrote, “a b”, and left the hall.")])
    assert any(l.startswith("claim c1:") and "1998" in l and "cite" in l for l in out)


def test_missing_hedge_fails():
    item = _claim(kind="number", text="3,000", cite="Reportedly 3,000 were killed in the riots.", hedge=None)
    plans = [_plan("a tally reading reportedly 3,000")]
    out = _check([item], plans)
    assert 'claim c1: drops the book\'s hedge "reportedly"' in out
    assert _check([{**item, "hedge": "reportedly"}], plans) == []


def test_invented_hedge_fails():
    out = _check([_claim(hedge="allegedly")])
    assert any("hedge" in l and "allegedly" in l for l in out)
    out = _check([_claim(hedge="alleged")])   # a known hedge the book's words do not carry
    assert any(l.startswith("claim c1:") and "alleged" in l for l in out)


def test_every_onscreen_literal_needs_a_claim():
    out = claims.check(_doc([]), CHAPTER, [_plan("a ledger page dated 1971")])
    assert "shot s1-1: on-screen 1971 has no claim" in out


def test_curly_quote_and_nbsp_survive_norm():
    assert claims.norm("“a b”") == "“a b”"
    assert claims.norm("a b") == "a b"          # NBSP is not whitespace-folded
    assert claims.norm("a \t\n  b") == "a b"
    straight = _claim(kind="quote", text='"a b"', cite='He wrote, "a b", and left the hall.')
    out = _check([straight], [_plan('a card reading "a b"')])
    assert "claim c1: cite not found in the chapter" in out


def test_clean_ledger_passes():
    items = [_claim(),
             _claim("c2", kind="number", text="3,000", cite="Reportedly 3,000 were killed in the riots.", hedge="reportedly")]
    plans = [{"scene_id": "s1", "shots": [{"n": 1, "subject": "a ledger dated 1998"}, {"n": 2, "subject": "a tally reportedly 3,000"}]}]
    items[1]["shot"] = "s1-2"
    assert claims.check(_doc(items), CHAPTER, plans) == []


def test_rejects_unknown_kind_duplicate_id_unknown_shot_and_stale_source():
    out = _check([_claim(kind="colour"), _claim(), _claim(shot="s9-1")])
    assert any("unknown kind" in l for l in out)
    assert any("duplicate id" in l for l in out)
    assert any("not a shot of the film's plans" in l for l in out)
    doc = _doc([_claim()])
    doc["source"]["sha256"] = "0" * 64
    assert any("sha256" in l for l in claims.check(doc, CHAPTER, [_plan("a ledger dated 1998")]))


def test_malformed_documents_are_problem_lines_not_crashes():
    assert claims.check({}, CHAPTER, [])
    assert claims.check({"schema": "eav.claims/1", "claims": ["x", {"id": "c"}]}, CHAPTER, [])


def test_onscreen_literals():
    s = 'a card "Hello there" dated 1971, 3,000 dead, 1.5 m, year 12, room 7'
    assert claims.onscreen_literals(s) == ["Hello there", "1971", "3,000", "1.5"]
    assert claims.onscreen_literals("no figures") == []
    assert "x y" in claims.onscreen_literals("sign “x y”")


def test_hedges_are_the_fixed_list():
    assert claims.HEDGES == ("reported", "reportedly", "claimed", "alleged", "according to", "estimated",
                             "said to", "about", "nearly", "roughly")


# ----------------------------------------------------------------------------- fix round 1: bypasses
def _one(chapter, items, subject, n=1):
    return claims.check(_doc(items, chapter), chapter, [_plan(subject, n=n)])


def _num(text="3,000", cite="3,000 were killed in 1998.", hedge=None, **kw):
    return _claim(kind="number", text=text, cite=cite, hedge=hedge, **kw)


def test_c1_a_trimmed_cite_still_carries_the_chapter_sentences_hedge():
    ch = "Reportedly 3,000 were killed in 1998."
    out = _one(ch, [_num(hedge=None)], "a tally 3,000")
    assert 'claim c1: drops the book\'s hedge "reportedly"' in out
    assert _one(ch, [_num(hedge="reportedly")], "a tally reportedly 3,000") == []


def test_i1_a_hedge_in_a_neighbouring_sentence_of_the_cite_counts():
    ch = "Reportedly, the toll rose. 3,000 were killed."
    item = _num(cite="Reportedly, the toll rose. 3,000 were killed.")
    assert 'claim c1: drops the book\'s hedge "reportedly"' in _one(ch, [item], "a tally 3,000")
    assert _one(ch, [{**item, "hedge": "reportedly"}], "a tally reportedly 3,000") == []


def test_i2_every_hedge_of_the_sentence_must_be_declared():
    ch = "Reportedly about 3,000 died."
    item = _num(cite="Reportedly about 3,000 died.")
    out = _one(ch, [{**item, "hedge": "about"}], "a tally reportedly about 3,000")
    assert 'claim c1: drops the book\'s hedge "reportedly"' in out
    assert _one(ch, [{**item, "hedge": "reportedly, about"}], "a tally reportedly about 3,000") == []
    assert _one(ch, [{**item, "hedge": "reportedly, about"}], "a tally about 3,000") == [
        'shot s1-1: on-screen 3,000 drops the hedge "reportedly"']


def test_c2_text_must_be_a_whole_token_of_its_cite():
    ch = "Of the 11,000 who came in 1998 some stayed."
    out = _one(ch, [_num(text="1,000", cite="Of the 11,000 who came")], "a tally 1,000")
    assert any(l.startswith("claim c1:") and "does not appear" in l for l in out)
    out = _one(ch, [_claim(kind="number", text="998", cite="who came in 1998 some")], "a tally 998")
    assert any(l.startswith("claim c1:") and "does not appear" in l for l in out)
    ch2 = "They counted 1,000,000 men."
    out = _one(ch2, [_num(text="1,000", cite="They counted 1,000,000 men.")], "a tally 1,000")
    assert any(l.startswith("claim c1:") and "does not appear" in l for l in out)
    assert _one(ch2, [_num(text="1,000,000", cite="They counted 1,000,000 men.")], "a tally 1,000,000") == []


def test_c3_spaced_numbers_are_one_literal_and_need_their_own_claim():
    assert claims.onscreen_literals("a tally 5 000 dead") == ["5 000"]
    assert claims.onscreen_literals("a tally 5\u00a0000 and 12\u202f345\u2009678") == ["5\u00a0000", "12\u202f345\u2009678"]
    assert claims.onscreen_literals("in 1971 300 people") == ["1971", "300"]
    ch = "Reportedly 3,000 were killed. Then 5 000 fled."
    item = _num(cite="Reportedly 3,000 were killed.", hedge="reportedly")
    out = _one(ch, [item], "a tally reportedly 5 000 dead")
    assert "shot s1-1: on-screen 5 000 has no claim" in out
    out = _one(ch, [item], "a tally reportedly 5\u00a0000 dead")
    assert "shot s1-1: on-screen 5\u00a0000 has no claim" in out
    fled = _num(text="5 000", cite="Then 5 000 fled.")
    assert _one(ch, [fled], "a tally 5 000 fled") == []


def test_i3_the_screen_keeps_the_hedge():
    ch = "Reportedly 3,000 were killed in 1998."
    item = _num(hedge="reportedly")
    out = _one(ch, [item], "a card 3,000 KILLED")
    assert 'shot s1-1: on-screen 3,000 drops the hedge "reportedly"' in out
    assert _one(ch, [item], "a card REPORTEDLY 3,000 killed") == []


def test_round2_an_abbreviation_or_initial_does_not_end_the_hedged_sentence():
    for ch, cite in (("Reportedly Mr. Rao counted 3,000 dead.", "Rao counted 3,000 dead."),
                     ("Reportedly, Dr. Rao counted 3,000 dead.", "Rao counted 3,000 dead."),
                     ("Reportedly J. L. Nehru counted 3,000 dead.", "Nehru counted 3,000 dead."),
                     ("Reportedly Prof. S. Rao counted 3,000 dead, i.e. all.", "Rao counted 3,000 dead, i.e. all."),
                     ("Reportedly Col. Rao counted 3,000 dead.", "Rao counted 3,000 dead.")):
        out = _one(ch, [_num(cite=cite, hedge=None)], "a tally 3,000")
        assert 'claim c1: drops the book\'s hedge "reportedly"' in out, ch
        assert _one(ch, [_num(cite=cite, hedge="reportedly")], "a tally reportedly 3,000") == [], ch


def test_round3_dotted_initials_long_abbreviations_and_ellipses_do_not_end_the_hedged_sentence():
    cite = "Rao counted 3,000 dead."
    for lead in ("Reportedly M.P.", "Reportedly Dr. B.R.", "Reportedly K.R.", "Reportedly the U.S.", "Reportedly in the U.K.",
                 "Reportedly Ph.D.", "Reportedly at 5 a.m.", "Reportedly Mohd.", "Reportedly Cmdr.", "Reportedly Univ.",
                 "Reportedly Corp.", "Reportedly Messrs.", "Reportedly Smt.", "Reportedly Shri",
                 "Reportedly...", "Reportedly..", "Reportedly it was quiet...", "Reportedly it was quiet.."):
        ch = f"{lead} {cite}"
        out = _one(ch, [_num(cite=cite, hedge=None)], "a tally 3,000")
        assert 'claim c1: drops the book\'s hedge "reportedly"' in out, ch
        assert _one(ch, [_num(cite=cite, hedge="reportedly")], "a tally reportedly 3,000") == [], ch


def test_round3_genuine_boundaries_and_paragraph_breaks_still_split():
    cite = "Then 3,000 died."
    for ch in ("Reportedly it was quiet. Then 3,000 died.", "Reportedly he met Mr. Banerjee at home. Then 3,000 died.",
               "Reportedly it was quiet in Goa.\n\nThen 3,000 died.", "Reportedly it was quiet in Goa.\r\n \r\nThen 3,000 died."):
        assert _one(ch, [_num(cite=cite, hedge=None)], "a tally 3,000") == [], repr(ch)
    # without the blank line the short capitalised word does not end the sentence (over-merging), so the hedge is demanded
    out = _one("Reportedly it was quiet in Goa. Then 3,000 died.", [_num(cite=cite, hedge=None)], "a tally 3,000")
    assert 'claim c1: drops the book\'s hedge "reportedly"' in out
    # a cite that itself spans the paragraph break still reads both paragraphs' hedges
    ch = "Reportedly it was quiet.\n\nThen 3,000 died."
    out = _one(ch, [_num(cite="Reportedly it was quiet. Then 3,000 died.", hedge=None)], "a tally 3,000")
    assert 'claim c1: drops the book\'s hedge "reportedly"' in out


def test_round2_a_genuine_sentence_boundary_still_splits_hedges():
    ch = "It was quiet. Reportedly 3,000 died."
    cite = "3,000 died."
    assert _one(ch, [_num(cite=cite, hedge="reportedly")], "a tally reportedly 3,000") == []
    assert 'claim c1: drops the book\'s hedge "reportedly"' in _one(ch, [_num(cite=cite)], "a tally 3,000")
    cite = "Then 3,000 died."
    ch = "Reportedly it was quiet. Then 3,000 died."      # the hedge is the previous sentence's: not this cite's
    assert _one(ch, [_num(cite=cite, hedge=None)], "a tally 3,000") == []
    ch = "Reportedly he met Mr. Banerjee at home. Then 3,000 died."   # an abbreviation in the earlier sentence changes nothing
    assert _one(ch, [_num(cite=cite, hedge=None)], "a tally 3,000") == []


def test_people_must_be_a_list_and_film_an_int():
    doc = _doc([])
    assert any("people" in l for l in claims.check({**doc, "people": "Ana"}, CHAPTER, []))
    assert any("film" in l for l in claims.check({**doc, "film": "1"}, CHAPTER, []))
    assert any("film" in l for l in claims.check({**doc, "film": True}, CHAPTER, []))


# ----------------------------------------------------------------------------- CLI
def _cli_title(tmp_path):
    from tests.test_shotplan import _title
    root, run = _title(tmp_path)
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
               "--reviewer", "rev")[0] == 0
    (root / "source").mkdir()
    (root / "source" / "ch.txt").write_text(CHAPTER, encoding="utf-8")
    return root, run


def _write(root, doc):
    (root / "film" / "film-01" / "claims.json").write_text(json.dumps(doc), encoding="utf-8")


def test_claims_cli_exits_5_on_a_bad_ledger_and_0_on_a_good_one(tmp_path):
    root, run = _cli_title(tmp_path)
    plan = json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    sid = f"f01s014-{plan['shots'][0]['n']}"
    good = _doc([])
    assert not any(claims.onscreen_literals(s.get("subject") or "") for s in plan["shots"]), "fixture grew a literal"
    _write(root, good)
    code, out = run("claims", "--root", root, "--film", 1)
    assert code == 0, out
    bad = _doc([_claim(shot=sid, cite="not in the chapter")])
    _write(root, bad)
    code, out = run("claims", "--root", root, "--film", 1)
    assert code == 5 and "claim c1: cite not found in the chapter" in out


def test_claims_cli_missing_shot_plan_is_a_problem_line(tmp_path):
    root, run = _cli_title(tmp_path)
    (root / "film" / "film-01" / "shots" / "f01s014.json").unlink()
    _write(root, _doc([]))
    code, out = run("claims", "--root", root, "--film", 1)
    assert code == 5 and "scene f01s014" in out and "Traceback" not in out
    (root / "film" / "film-01" / "shots" / "f01s014.json").write_text("{not json", encoding="utf-8")
    code, out = run("claims", "--root", root, "--film", 1)
    assert code == 5 and "scene f01s014" in out


def test_claims_cli_prints_l12_advice_for_people_without_failing(tmp_path):
    root, run = _cli_title(tmp_path)
    p = root / "film" / "film-01" / "shots" / "f01s014.json"
    plan = json.loads(p.read_text(encoding="utf-8"))
    plan["shots"][0]["subject"] = "Zorbalina Quint at a desk"
    p.write_text(json.dumps(plan), encoding="utf-8")
    # the edit voids the approval hash, so an approved-plan refusal is a problem line; the advice still prints
    doc = _doc([])
    doc["people"] = ["Zorbalina Quint"]
    _write(root, doc)
    code, out = run("claims", "--root", root, "--film", 1)
    assert "L12?" in out


def test_claims_cli_hashes_the_chapter_bytes_so_a_crlf_file_passes(tmp_path):
    root, run = _cli_title(tmp_path)
    raw = CHAPTER.replace(". ", ".\r\n").encode("utf-8")
    assert b"\r\n" in raw
    (root / "source" / "ch.txt").write_bytes(raw)
    doc = _doc([])
    doc["source"]["sha256"] = hashlib.sha256(raw).hexdigest()
    _write(root, doc)
    code, out = run("claims", "--root", root, "--film", 1)
    assert code == 0, out


# ----------------------------------------------------------------------------- fix round 4: inverted default
_R4_LEADS = ("Lt.-Gen.", "Maj.-Gen.", "Lt.-Col.", "Brig.-Gen.", "Lieut.-Col.", "Lt-Gen.", "Dr.-Ing.", "Col. (retd.)",
             "Comdr.", "Commr.", "Lieut.", "Sergt.", "Const.", "Mohmd.", "Gen'l.", ". . .", "it was quiet . . .",
             "Mr.", "Dr.", "J. L.", "M.P.", "Dr. B.R.", "the U.S.", "in the U.K.", "Ph.D.", "at 5 a.m.", "Mohd.", "Cmdr.",
             "Univ.", "Corp.", "Messrs.", "Gen.", "Sri.", "Pt.", "Sardar V.", "...", "…", "it was quiet…",
             "Col. Rao (retd.)", "the dist.", "the 4 regt.", "ch. xiv.", "Lt. gen.", "Yahoo!", "WHO?", "the NDRF.", "St.", "Goa.")


def test_round4_only_lowercase_words_digits_or_closing_marks_end_a_sentence():
    cite = "Rao killed 3,000 people in the riots."
    for lead in _R4_LEADS:
        ch = f"Reportedly {lead} {cite}"
        out = _one(ch, [_num(cite=cite, hedge=None)], "a tally 3,000")
        assert 'claim c1: drops the book\'s hedge "reportedly"' in out, ch
        assert _one(ch, [_num(cite=cite, hedge="reportedly")], "a tally reportedly 3,000") == [], ch


def test_round4_genuine_ends_still_split_and_safe_merges_are_documented():
    cite = "Then 3,000 died."
    for ch in ("Reportedly it was quiet. Then 3,000 died.", "Reportedly it was quiet! Then 3,000 died.",
               "Reportedly was it quiet? Then 3,000 died.", "Reportedly it ended in 1947. Then 3,000 died.",
               'Reportedly he said "enough". Then 3,000 died.', "Reportedly it was quiet (for once). Then 3,000 died.",
               'Reportedly it was quiet. “Then 3,000 died.', "Reportedly he met Mr. Banerjee.\n\nThen 3,000 died."):
        assert _one(ch, [_num(cite=cite, hedge=None)], "a tally 3,000") == [], repr(ch)
    # the safe side: a capitalised word, a short or hyphenated word, or a listed lowercase abbreviation never ends one
    for ch in ("Reportedly he met Mr. Banerjee. Then 3,000 died.", "Reportedly he left for Goa. Then 3,000 died.",
               "Reportedly it was so. Then 3,000 died.", "Reportedly it was well-known. Then 3,000 died.",
               "Reportedly there were tents, carts etc. Then 3,000 died."):
        out = _one(ch, [_num(cite=cite, hedge=None)], "a tally 3,000")
        assert 'claim c1: drops the book\'s hedge "reportedly"' in out, ch
