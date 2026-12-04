"""narrbudget: the narration credits the owner approved per language, and the room the ledger leaves. Read only."""
import io
import json
import math
import tokenize
from pathlib import Path

import pytest

from eav import cli, eleven, makequote, narrbudget
from tests._makeharness import FIXTURES, Harness, network_blocked
from tests.test_make_golden import CASES, KINDS
from tests.test_makequote import FRAMES, rates_copy, ledger_rows, mq, timed
from tests.test_orchestrate import Title

SHARE = 0.25
SLUGS = sorted(CASES)


@pytest.fixture
def eled(tmp_path):
    return tmp_path / "elevenlabs-ledger.json"


def decide(t, eled):
    t.config(closing=FRAMES["closing"])
    timed(t)
    q = makequote.quote(t.root, ["en"], t.rates, eleven_ledger=eled, config=cli._title_config(t.root), now=None)
    assert mq(t, eled, "--record", "--sha", q["sha256"], "--by", "O", "--quote", "Go", "--accept-incomplete")[0] == 0
    return q


def gen(job, credits, slug, edition, take="t1", status="generated", chars=None):
    return {"take_id": take, "voice": "narrator", "title": slug, "edition_id": edition, "job_draft": job,
            "status": status, "chars": chars if chars is not None else credits, "credits": credits if status == "generated" else None,
            "script_sha256": "s" * 64, "usage_after": None, "settled_at": None}


def test_allowance_from_decided_quote_only(tmp_path, eled):
    t = Title(tmp_path, rates=rates_copy())
    t.config(closing=FRAMES["closing"])
    timed(t)
    assert narrbudget.approved(t.rec(), "en") is None   # nothing decided
    q = decide(t, eled)
    got = narrbudget.approved(t.rec(), "en")
    credits = q["eleven"]["credits"]
    assert got == {"lang": "en", "credits": credits, "reserve": 0, "allowance": credits,
                   "quote_sha256": makequote.decided(t.rec())["sha256"]}
    assert narrbudget.approved(t.rec(), "bn") is None   # the decision binds only en
    # a hand-edited quote.json (more credits, no new decision) never raises the allowance
    p = makequote.path(t.root)
    original = p.read_text(encoding="utf-8")
    for edit in ("row", "both", "row_and_sha", "row_resealed"):
        doc = json.loads(original)
        doc["langs"][0]["credits"] += 500
        if edit in ("both", "row_and_sha"):
            doc["eleven"]["credits"] += 500
        if edit in ("row_and_sha", "row_resealed"):
            doc["sha256"] = makequote.sha256(doc)
        p.write_text(json.dumps(doc), encoding="utf-8")
        again = narrbudget.approved(t.rec(), "en")
        assert again is None or again["allowance"] == credits, edit
        assert again is None, edit   # a drifted or inconsistent quote has no allowance at all


def test_allowance_includes_the_decided_reserve(tmp_path, eled):
    t = Title(tmp_path, rates=rates_copy(eleven_redo_share=SHARE))
    q = decide(t, eled)
    got = narrbudget.approved(t.rec(), "en")
    credits = q["eleven"]["credits"]
    assert got["reserve"] == math.ceil(credits * SHARE) and got["allowance"] == credits + got["reserve"]
    assert makequote.decided(t.rec())["reserve"] == got["reserve"]
    # a larger share than the owner decided reopens G2 (drift) and so withdraws the allowance
    t.rates.write_text(json.dumps(rates_copy(eleven_redo_share=0.5)), encoding="utf-8")
    bigger = makequote.quote(t.root, ["en"], t.rates, eleven_ledger=eled, config=cli._title_config(t.root), now=None)
    makequote.write(t.root, bigger)
    assert any("redo reserve" in r for r in makequote.drift(makequote.decided(t.rec()), bigger))
    assert narrbudget.approved(t.rec(), "en") is None


@pytest.mark.parametrize("allowance,settled,open_,left,want", [
    (1000, 0, 0, 5000, 1000),        # the title is the limit
    (1000, 300, 200, 5000, 500),
    (1000, 0, 0, 400, 400),          # the ledger is the limit
    (1000, 1000, 0, 5000, 0),        # exactly spent
    (1000, 1200, 100, 5000, 0),      # overspent: never negative
    (1000, 0, 0, -50, 0),            # the account is below its floor: never negative
    (0, 0, 0, 5000, 0),
])
def test_room_never_exceeds_allowance_or_ledger(tmp_path, eled, monkeypatch, allowance, settled, open_, left, want):
    t = Title(tmp_path, rates=rates_copy())
    slug, edition = t.slug, t.rec().data["source"]["edition_id"]
    rows = []
    if settled:
        rows.append(gen("job-a", settled, slug, edition, "t1"))
    if open_:
        rows.append(gen("job-a", 0, slug, edition, "t2", status="reserved", chars=open_))
    ledger_rows(eled, *rows)
    (t.root / "make" / "narration" / "takes-film-01").mkdir(parents=True)
    (t.root / "make" / "narration" / "takes-film-01" / "takes-plan.json").write_text(json.dumps({"job_draft": "job-a"}))
    monkeypatch.setattr(narrbudget, "approved", lambda rec, lang: {"allowance": allowance} if allowance else None)
    # the ledger leaves `left` before this title's own open rows: monthly = left + FLOOR + open
    got = narrbudget.room(t.rec(), t.root, "en", eled, monthly=left + eleven.FLOOR + open_)
    assert got["ledger_available"] == left
    assert got["title_room"] == allowance - settled - open_
    assert got["room"] == want == max(0, min(allowance - settled - open_, left))
    assert 0 <= got["room"] <= max(0, got["ledger_available"])


def test_no_reserve_key_means_no_redo_room(tmp_path, eled):
    t = Title(tmp_path, rates=rates_copy())
    q = decide(t, eled)
    credits = q["eleven"]["credits"]
    assert "reserve" not in q["eleven"] and "reserve" not in q["langs"][0]
    slug, edition = t.slug, t.rec().data["source"]["edition_id"]
    ledger_rows(eled, gen("job-a", credits, slug, edition))
    d = t.root / "make" / "narration" / "takes-film-01"
    d.mkdir(parents=True)
    (d / "takes-plan.json").write_text(json.dumps({"job_draft": "job-a"}))
    got = narrbudget.room(t.rec(), t.root, "en", eled)
    assert got["allowance"] == credits and got["settled"] == credits and got["room"] == 0
    # the owner's share is what makes redo room: with it the same first pass leaves the reserve
    t2 = Title(tmp_path / "b", rates=rates_copy(eleven_redo_share=SHARE))
    q2 = decide(t2, tmp_path / "b" / "l.json")
    c2 = q2["eleven"]["credits"]
    ledger_rows(tmp_path / "b" / "l.json", gen("job-a", c2, t2.slug, t2.rec().data["source"]["edition_id"]))
    d2 = t2.root / "make" / "narration" / "takes-film-01"
    d2.mkdir(parents=True)
    (d2 / "takes-plan.json").write_text(json.dumps({"job_draft": "job-a"}))
    assert narrbudget.room(t2.rec(), t2.root, "en", tmp_path / "b" / "l.json")["room"] == math.ceil(c2 * SHARE)


def test_reserve_from_rates_not_typed():
    assert makequote.redo_reserve(1414, {makequote.REDO_SHARE_KEY: SHARE}) == math.ceil(1414 * SHARE)
    assert makequote.redo_reserve(1414, {makequote.REDO_SHARE_KEY: 0}) == 0
    assert makequote.redo_reserve(1414, {makequote.REDO_SHARE_KEY: 1}) == 1414
    assert makequote.redo_reserve(1414, {}) is None
    for bad in (-0.1, 1.5, "0.25", True, None):
        with pytest.raises(ValueError, match="rates.json"):
            makequote.redo_reserve(100, {makequote.REDO_SHARE_KEY: bad})
    for mod in (narrbudget, makequote):
        src = Path(mod.__file__).read_text(encoding="utf-8")
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.NUMBER:
                try:
                    v = float(tok.string)
                except ValueError:
                    continue
                assert not 0.01 <= v < 1, f"{Path(mod.__file__).name}:{tok.start[0]} has the share-like literal {tok.string}"


@pytest.mark.parametrize("slug", SLUGS)
def test_quote_byte_identical_without_reserve_key(tmp_path, slug):
    """The Task 1 pin, run again here: with no eleven_redo_share the quote has no reserve key anywhere."""
    from tests.test_p4_characterization import EXPORTS, frozen, quote_block
    got = quote_block(tmp_path, slug)
    want = frozen()["quote"][slug]
    assert {k: v for k, v in got.items() if k != "sha256"} == {k: v for k, v in want.items() if k != "sha256"}
    if slug in EXPORTS:
        assert got["sha256"] == want["sha256"]
    assert not any("reserve" in r for r in got["langs"])


def test_other_titles_rows_do_not_count(tmp_path, eled):
    ledger_rows(eled,
                gen("job-en", 100, "slug-a", "e1", "t1"),
                gen("job-en", 0, "slug-a", "e1", "t2", status="reserved", chars=40),
                gen("job-en", 0, "slug-a", "e1", "t3", status="issued", chars=7),
                gen("job-bn", 900, "slug-a", "e1", "t4"),                 # another language's takes plan
                gen("job-en", 800, "slug-b", "e1", "t1"),                 # another title
                gen("job-en", 700, "slug-a", "e2", "t1"),                 # another edition
                gen("job-en", 0, "slug-a", "e1", "t5", status="released", chars=3))
    assert narrbudget.spent(eled, "slug-a", "e1", ["job-en"]) == {"settled": 100, "open": 47}
    assert narrbudget.spent(eled, "slug-a", "e1", ["job-bn"]) == {"settled": 900, "open": 0}
    assert narrbudget.spent(eled, "slug-a", "e1", []) == {"settled": 0, "open": 0}
    assert narrbudget.spent(tmp_path / "none.json", "slug-a", "e1", ["job-en"]) == {"settled": 0, "open": 0}


def test_room_reads_only(tmp_path, eled):
    t = Title(tmp_path, rates=rates_copy())
    decide(t, eled)
    ledger_rows(eled, gen("job-a", 5, t.slug, "x"))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    narrbudget.approved(t.rec(), "en")
    narrbudget.room(t.rec(), t.root, "en", eled)
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before
