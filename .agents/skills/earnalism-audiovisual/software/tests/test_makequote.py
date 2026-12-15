"""eav make whole-run quote: the GPU part is cli._film_estimate itself, credits come from the ElevenLabs ledger and
tools, caps from rates.json / title-caps.json. Read-only; no network, no spend. Rates and ledgers are tmp copies."""
import hashlib
import io
import json
import tokenize
from datetime import datetime, timezone
from pathlib import Path

import pytest

from unittest import mock

from eav import autocast, cli, eleven, filmestimate, make, makeinputs, makequote, makestate, orchestrate, scorearc
from eav.record import Record

from tests._makeharness import FIXTURES, Harness
from tests.test_cli import run
from tests.test_make_golden import CASES, KINDS
from tests.test_orchestrate import Title, _stills_ready

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)
REAL_RATES = Path(__file__).resolve().parents[4] / "production" / "audiovisual" / "rates.json"
FRAMES = {"title": "The Garden", "author": "An Author", "closing": "Thus ends the tale."}


def rates_copy(**over):
    """The production rates as a temp copy with the redo keys REMOVED: the no-`eleven_redo_share` case the P3/P4 quote
    contract is written for. A test that wants the owner's share passes it explicitly (eleven_redo_share=...)."""
    r = json.loads(REAL_RATES.read_text(encoding="utf-8"))
    r.pop("modal_title_cap_usd_overrides", None)   # the real override slugs have no folder in a tmp checkout
    r.pop(makequote.REDO_SHARE_KEY, None)          # production now carries the share; these tests state their own
    r.update(over)
    return r


@pytest.fixture
def t(tmp_path):
    return Title(tmp_path, rates=rates_copy())


@pytest.fixture
def eled(tmp_path):
    return tmp_path / "elevenlabs-ledger.json"


def ledger_rows(path, *rows):
    path.write_text(json.dumps({"schema": eleven.LEDGER_SCHEMA, "rows": list(rows), "batches": []}), encoding="utf-8")


def row(status, chars=0, usage_after=None, credits=None, at=None):
    return {"take_id": f"t{status}{chars}", "status": status, "chars": chars, "credits": credits,
            "script_sha256": "s" * 64, "job_draft": "d", "usage_after": usage_after,
            "settled_at": at if usage_after is not None else None}


def q(t, eled, langs=("en",), config=None, **kw):
    cfg = {**FRAMES, **(config or {})}
    return makequote.quote(t.root, list(langs), t.rates, eleven_ledger=eled, config=cfg, now=NOW, **kw)


def snapshot(*roots):
    out = {}
    for r in roots:
        for p in sorted(Path(r).rglob("*")):
            if p.is_file():
                out[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def test_measured_quote_equals_film_estimate(t, eled):
    for sid in t.sids:
        t.timing(sid)
    cfg = {**FRAMES}
    got = q(t, eled, config=cfg)
    est = cli._film_estimate(t.rec(), 1, json.loads(t.rates.read_text()), cfg=cfg)
    [f] = got["films"]
    assert f["basis"] == "measured" and "cps" not in f
    assert f["estimate_sha256"] == filmestimate.sha256(est)
    assert f["figure_usd"] == est["figure_usd"] and f["figure_cu"] == est["figure_cu"]
    assert f["split"]["colab_cu"] >= 0 and set(f["split"]) >= {"modal_usd", "colab_cu"}


def test_provisional_basis_is_labelled(t, eled):
    got = q(t, eled)
    [f] = got["films"]
    assert f["basis"] == "provisional" and f["cps"] == eleven.narrator_cps("en") == 14.0   # English narrator (Magellan, owner 7 Dec 2026), from the roster
    assert f["cps_source"] == "voices-elevenlabs.json en narrator cps"
    assert any("not priced until timing is measured" in line for line in makequote.text_lines(got))   # no plan: no figure
    assert not (t.fdir / "voice").exists()   # the provisional timing is in memory only


def test_provisional_plan_that_cannot_meet_the_rules_is_named(t, eled):
    got = q(t, eled)   # the fixture's scenes are a few seconds long: no plan meets R3 on provisional timing
    assert got["complete"] is False and any("R1-R3" in m and "f01s001" in m for m in got["missing"])


def test_provisional_cps_follows_the_roster_when_it_has_one(t, eled, tmp_path, monkeypatch):
    roster = json.loads(eleven.ROSTER.read_text(encoding="utf-8"))
    roster["en"]["narrator"]["cps"] = 12.5
    p = tmp_path / "roster.json"
    p.write_text(json.dumps(roster), encoding="utf-8")
    monkeypatch.setattr(eleven, "ROSTER", p)
    [f] = q(t, eled)["films"]
    assert f["cps"] == 12.5 and "voices-elevenlabs.json" in f["cps_source"]


def test_provisional_timing_shape():
    d = makequote.provisional_timing("One two three. Four five six seven! Eight?", 10.0)
    assert [r["text"] for r in d["timing"]] == ["One two three.", "Four five six seven!", "Eight?"]
    assert d["timing"][0]["start"] == 0.0 and d["timing"][0]["end"] == pytest.approx(1.4)
    assert d["timing"][1]["start"] == d["timing"][0]["end"] and d["length_s"] == d["timing"][-1]["end"]
    assert sum(r["end"] - r["start"] for r in d["timing"]) == pytest.approx(len("One two three.Four five six seven!Eight?") / 10)


def test_credits_count_every_scene_and_frame(t, eled):
    plan = json.loads((t.root / "plan.json").read_text())
    lang = plan["language"]
    scenes = [sc for f in plan["plan"]["films"] for sc in f["scenes"]]
    title = json.loads((t.root / "source.json").read_text())["units"][0]["title"]   # the export's own title wins
    frames = {**FRAMES, "title": title}
    want = sum(len(eleven.scene_text(sc, lang)[0]) for sc in scenes) + sum(len(v) for v in frames.values())
    for sid in t.sids:   # measured timing: the fixture's tiny scenes are too short for a provisional plan (R3)
        t.timing(sid)
    got = q(t, eled)
    assert got["eleven"]["credits"] == want and got["eleven"]["basis"] == "untagged_chars"
    assert got["langs"][0]["credits"] == want and got["complete"] is True and got["missing"] == []


def test_missing_closing_is_named_and_incomplete(t, eled):
    got = makequote.quote(t.root, ["en"], t.rates, eleven_ledger=eled, config={"title": "T", "author": "A"}, now=NOW)
    assert got["complete"] is False and any("closing" in m for m in got["missing"])
    assert "closing" in " ".join(makequote.text_lines(got)) and "--accept-incomplete" in " ".join(makequote.text_lines(got))


def test_eleven_available_uses_ledger_and_floor(t, eled):
    ledger_rows(eled, row("generated", 100, usage_after=50000, credits=100, at=eleven._now()),
                row("reserved", 7000), row("issued", 3000), row("released", 999))
    got = q(t, eled)
    e = got["eleven"]
    assert (e["used_this_month"], e["open"], e["floor"]) == (50000, 10000, eleven.FLOOR)
    assert e["available"] == eleven.MONTHLY_CREDITS - 50000 - 10000 - eleven.FLOOR and e["monthly"] == eleven.MONTHLY_CREDITS
    assert e["fits"] is True
    credits = e["credits"]
    ledger_rows(eled, row("generated", 100, usage_after=eleven.MONTHLY_CREDITS - eleven.FLOOR - credits + 1,
                          credits=100, at=eleven._now()))
    assert q(t, eled)["eleven"]["fits"] is False
    ledger_rows(eled, row("generated", 100, usage_after=eleven.MONTHLY_CREDITS - eleven.FLOOR - credits,
                          credits=100, at=eleven._now()))
    assert q(t, eled)["eleven"]["fits"] is True


def test_monthly_credits_override(t, eled):
    base = q(t, eled)["eleven"]
    small = q(t, eled, monthly_credits=1000)["eleven"]
    assert base["fits"] is True and small["monthly"] == 1000
    assert small["available"] == 1000 - eleven.FLOOR and small["fits"] is False


def test_caps_read_from_files(t, tmp_path, eled):
    base = q(t, eled)
    assert base["modal"]["title_cap"] == json.loads(t.rates.read_text())["modal_title_cap_usd"]
    assert base["colab"]["month_cap"] == cli.budget.MONTH_CAP and base["colab"]["title_cap"] == cli.budget.TITLE_CAP
    t.rates.write_text(json.dumps(rates_copy(modal_title_cap_usd=3, modal_month_cap_usd=20)), encoding="utf-8")
    (t.av / "title-caps.json").write_text(json.dumps({t.slug: 33}), encoding="utf-8")
    got = q(t, eled)
    assert got["modal"]["title_cap"] == 3 and got["modal"]["month_cap"] == 20 and got["colab"]["title_cap"] == 33
    # an override is at least the title cap and at most the month cap: stated here, as production's caps are US$100000
    t.rates.write_text(json.dumps(rates_copy(modal_title_cap_usd=10, modal_month_cap_usd=42.5,
                                             modal_title_cap_usd_overrides={t.slug: 12})), encoding="utf-8")
    assert q(t, eled)["modal"]["title_cap"] == 12
    lines = " ".join(makequote.text_lines(got))
    assert "rates.json modal_title_cap_usd" in lines and "title-caps.json" in lines and "eleven.MONTHLY_CREDITS" in lines


def test_invalid_modal_caps_fail_closed(t, eled):
    r = rates_copy()
    del r["modal_month_cap_usd"]
    t.rates.write_text(json.dumps(r), encoding="utf-8")
    with pytest.raises(ValueError, match="modal_month_cap_usd"):
        q(t, eled)


def test_translation_lang_makes_quote_incomplete(t, eled):
    got = q(t, eled, langs=("bn", "en"))   # the source is English: bn has no text, so the AI translation is P4's
    assert [r["lang"] for r in got["langs"]] == ["bn", "en"]
    row_bn = next(r for r in got["langs"] if r["lang"] == "bn")
    assert got["complete"] is False and row_bn["credits"] is None and row_bn["status"] == "pending_p4"
    assert row_bn["ai_translation"] is True and any("bn text" in m for m in got["missing"])
    assert any("AI translation" in line for line in makequote.text_lines(got))
    assert got["eleven"]["credits"] == got["langs"][1]["credits"] and got["langs"][1]["role"] == "source"


BN_TR = {"title": "বাগান", "author": "লেখক", "closing": "শেষ।"}


def _bn_placeholder(text):
    """A Bengali placeholder of an English paragraph: every letter a Bengali letter, every space and mark kept (a full
    stop becomes a danda), so the sentences and blocks fall where the source's do."""
    import re
    return re.sub(r"[A-Za-z]", "ক", text).replace(".", "।")


def with_bn_translation(t, repeat=1, **over):
    """The Title's source.json with a cleared translations.bn whose paragraphs keep the source's units and anchors
    (`repeat`: each prose paragraph's sentences said that many times, so a scene is cut into several takes)."""
    src = json.loads((t.root / "source.json").read_text())

    def text(p):
        one = _bn_placeholder(p["text"])
        return one if p["kind"] == "heading" else " ".join([one] * repeat)
    src["translations"] = {"bn": {**BN_TR, **over, "units": [
        {"unit_id": u["unit_id"], "paragraphs": [{"anchor_id": p["anchor_id"], "kind": p["kind"], "text": text(p)}
                                                 for p in u["paragraphs"]]}
        for u in src["units"]]}}
    (t.root / "source.json").write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
    return src


def first_pass_of_child(t, lang="bn"):
    """The characters the derived language's first-pass order carries, from the real lang-root and the real split-takes
    on the child root (the frames as make passes them from the child's source.json): every take and frame of every
    film, as narrloop orders them."""
    assert run("lang-root", "--root", t.root, "--lang", lang)[0] == 0
    child = t.root / "langs" / lang
    src = json.loads((child / "source.json").read_text(encoding="utf-8"))
    total = 0
    for i, _ in enumerate(cli._plan(Record.load(child))["plan"]["films"], 1):
        plan = eleven.split_takes(child, cli._film_target(i), t.d / f"takes-{lang}-{i}",
                                  **{k: str(src[k]) for k in ("title", "author", "closing")})
        total += sum(e["chars"] for e in list(plan["takes"]) + list(plan["frames"]))
    return total


def test_translation_text_in_the_export_is_counted(t, eled):
    src = with_bn_translation(t)
    for sid in t.sids:
        t.timing(sid)
    got = q(t, eled, langs=("en", "bn"))
    bn = got["langs"][1]
    joined = sum(len(p["text"]) for u in src["translations"]["bn"]["units"] for p in u["paragraphs"])
    assert bn["credits"] > joined + sum(len(v) for v in BN_TR.values())   # the block joins the takes carry count too
    assert "status" not in bn and bn["label"] == "AI translation"
    assert got["eleven"]["credits"] == got["langs"][0]["credits"] + bn["credits"] and got["complete"] is True
    assert any("AI translation" in line for line in makequote.text_lines(got))


def test_quote_credits_equal_first_pass_order_chars_for_derived_language(t, eled):
    """The derived row is exactly what the child's first-pass order will carry: the takes split-takes cuts from the
    child's plan (block joins inside a take counted, the joins between takes not) plus the spoken frames."""
    with_bn_translation(t, repeat=12)
    got = q(t, eled, langs=("en", "bn"))
    bn = next(r for r in got["langs"] if r["lang"] == "bn")
    assert bn["credits"] == first_pass_of_child(t)
    plan = json.loads(next((t.d).glob("takes-bn-1/takes-plan.json")).read_text(encoding="utf-8"))
    assert any(e["join_before"] for e in plan["takes"])   # several takes in a scene: the joins between them are not billed


def test_derived_row_prices_no_picture_and_says_so(t, eled):
    """One visual set: adding the derived language moves no film, Modal or Colab figure; its printed line says the
    pictures are shared with the source language at US$0 and 0 CU, the source's line does not."""
    with_bn_translation(t)
    one, both = q(t, eled, langs=("en",)), q(t, eled, langs=("en", "bn"))
    assert [both[k] for k in ("films", "modal", "colab")] == [one[k] for k in ("films", "modal", "colab")]
    lines = makequote.text_lines(both)
    bn = next(x for x in lines if x.startswith("ElevenLabs bn"))
    assert bn.startswith("ElevenLabs bn (AI translation): ") and bn.endswith(
        "pictures shared with en: it adds US$0.00 and 0.0 CU")
    assert not [x for x in lines if x.startswith("ElevenLabs en") and "shared" in x]
    assert next(x for x in lines if x.startswith("ElevenLabs en:")) == next(
        x for x in makequote.text_lines(one) if x.startswith("ElevenLabs en:"))   # the source's line as before


def test_unaligned_translation_is_not_quoted(t, eled):
    """A translation that cannot be laid onto the source plan prices nothing (it can never be voiced as it stands);
    the quote names it, never a guess."""
    src = with_bn_translation(t)
    src["translations"]["bn"]["units"][0]["paragraphs"][1]["anchor_id"] = "elsewhere"
    (t.root / "source.json").write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
    got = q(t, eled, langs=("en", "bn"))
    bn = next(r for r in got["langs"] if r["lang"] == "bn")
    assert bn["credits"] is None and bn["status"] == "unaligned" and got["complete"] is False
    assert any(m.startswith("the bn text cannot be laid onto the source plan") for m in got["missing"])
    assert got["eleven"]["credits"] == got["langs"][0]["credits"]
    assert "ElevenLabs bn: credits not quoted: AI translation, its text cannot be laid onto the source plan (see " \
           "INCOMPLETE)" in makequote.text_lines(got)


def test_sha_changes_with_any_figure(t, eled):
    got = q(t, eled)
    assert got["sha256"] == makequote.sha256(got) == q(t, eled)["sha256"]
    bumped = json.loads(json.dumps(got))
    bumped["eleven"]["credits"] += 1
    assert makequote.sha256(bumped) != got["sha256"]
    bumped = json.loads(json.dumps(got))
    bumped["films"][0]["figure_usd"] += 0.01
    assert makequote.sha256(bumped) != got["sha256"]
    assert q(t, eled, monthly_credits=1000)["sha256"] != got["sha256"]


def test_write_is_atomic_and_binds_the_sha(t, eled):
    got = q(t, eled)
    p = makequote.write(t.root, got)
    assert p == t.root / "make" / "quote.json" and json.loads(p.read_text())["sha256"] == got["sha256"]
    assert [x.name for x in p.parent.iterdir()] == ["quote.json"]
    got["eleven"]["credits"] += 1
    with pytest.raises(ValueError, match="sha256"):
        makequote.write(t.root, got)


def test_no_literal_caps_in_make_modules():
    base = Path(makequote.__file__).parent
    banned = {42.5, 6.0, 60.0, 100.0, 441650.0, 15000.0}
    # the six P3 modules also use 6 and 60 as music-theory degrees, seconds per minute and a stills token budget, which
    # no cap is: they are scanned for the values only a cap can be (the Modal month, the Colab month, ElevenLabs)
    unambiguous = banned - {6.0, 60.0}
    for name, ban in (("make.py", banned), ("makequote.py", banned), ("makestate.py", banned),
                      ("stylepacks.py", unambiguous), ("treatment.py", unambiguous), ("autocast.py", unambiguous),
                      ("scorearc.py", unambiguous), ("compose.py", unambiguous), ("makeinputs.py", unambiguous),
                      *((n, banned) for n in ("narrbudget.py", "narrorder.py", "narrloop.py", "langtext.py", "langedit.py")
                        if (base / n).is_file())):   # the P4 modules, as each task adds them
        for tok in tokenize.generate_tokens(io.StringIO((base / name).read_text(encoding="utf-8")).readline):
            if tok.type == tokenize.NUMBER:
                try:
                    v = float(tok.string)
                except ValueError:
                    continue   # 0o644
                assert v not in ban, f"{name}:{tok.start[0]} has the literal {tok.string}"


def test_no_literal_caps_in_p5_modules():
    """The six P5 modules (the rubric, the owner's make-review, the promo drafts and their three cuts) spend nothing and
    type no cap: makereview.py and promo.py hold none of the cap values at all; trailer.py, filmreel.py and
    thumbnail.py use 6 and 60 only as rounding digits, seconds per minute and a PNG compression level, and rubric.py
    100 only as the scale of its informational dimension score, so those are scanned for the values only a cap can be."""
    base = Path(makequote.__file__).parent
    banned = {42.5, 6.0, 60.0, 100.0, 441650.0, 15000.0}
    unambiguous = banned - {6.0, 60.0}
    scans = {"makereview.py": banned, "promo.py": banned, "trailer.py": unambiguous, "filmreel.py": unambiguous,
             "thumbnail.py": unambiguous, "rubric.py": unambiguous - {100.0}}
    for name, ban in scans.items():
        numbers = [tok for tok in tokenize.generate_tokens(io.StringIO((base / name).read_text(encoding="utf-8")).readline)
                   if tok.type == tokenize.NUMBER]
        assert numbers, name   # (the scan reads the module's numbers: it bites)
        for tok in numbers:
            try:
                v = float(tok.string)
            except ValueError:
                continue
            assert v not in ban, f"{name}:{tok.start[0]} has the literal {tok.string}"


def test_quote_without_redo_share_key_is_unchanged(t, eled):
    """No `eleven_redo_share` in the rates: no reserve anywhere in the quote (the P4 Task 3 byte-identical contract)."""
    t.config(closing=FRAMES["closing"])
    assert makequote.REDO_SHARE_KEY not in json.loads(t.rates.read_text(encoding="utf-8"))
    base = q(t, eled)
    assert "reserve" not in base["eleven"] and "with_reserve" not in base["eleven"]
    assert all("reserve" not in r for r in base["langs"])
    assert not any("redo reserve" in l for l in makequote.text_lines(base))
    assert base["eleven"]["fits"] == (base["eleven"]["credits"] <= base["eleven"]["available"])


def test_quote_with_redo_share_adds_reserve(t, eled):
    """The owner's 0.15 share in the rates file: reserve = ceil(0.15 x first-pass credits) per priced language."""
    t.config(closing=FRAMES["closing"])
    base = q(t, eled)
    t.rates.write_text(json.dumps(rates_copy(eleven_redo_share=0.15)), encoding="utf-8")
    got = q(t, eled, langs=("en", "bn"))
    en, bn = got["langs"]
    assert en["reserve"] == -(-en["credits"] * 15 // 100) and "reserve" not in bn   # the unpriced translation has no credits
    e = got["eleven"]
    assert e["reserve"] == en["reserve"] and e["with_reserve"] == e["credits"] + e["reserve"]
    assert e["fits"] == (e["with_reserve"] <= e["available"])
    assert any("redo reserve" in l for l in makequote.text_lines(got))
    assert got["sha256"] != base["sha256"]
    # a share that leaves less than first pass + reserve available no longer fits
    tight = q(t, eled, monthly_credits=eleven.FLOOR + e["credits"] + 1)
    assert tight["eleven"]["credits"] <= tight["eleven"]["available"] and tight["eleven"]["fits"] is False


def test_redo_share_added_after_a_decision_reopens_g2(t, eled):
    t.config(closing=FRAMES["closing"])
    before = q(t, eled)
    dec = decide(before)
    assert makequote.drift(dec, before) == []
    t.rates.write_text(json.dumps(rates_copy(eleven_redo_share=0.15)), encoding="utf-8")
    after = q(t, eled)
    assert any("redo reserve" in r for r in makequote.drift(dec, after))


def test_invalid_redo_share_fails_closed(t, eled):
    t.rates.write_text(json.dumps(rates_copy(eleven_redo_share=1.5)), encoding="utf-8")
    with pytest.raises(ValueError, match="rates.json"):
        q(t, eled)


def test_quote_reads_only(t, eled, tmp_path):
    ledger_rows(eled, row("reserved", 10))
    before = snapshot(tmp_path)
    q(t, eled)
    q(t, eled, langs=("en", "bn"))
    assert snapshot(tmp_path) == before
    assert not (t.root / "make").exists()


# ------------------------------------------------------------------------------------------------ the owner's decision
def timed(t):
    for sid in t.sids:
        t.timing(sid)


def mq(t, eled, *extra, langs="en"):
    """eav make-quote as the owner runs it (config from orchestrate.json: rates, title, author, closing)."""
    return run("make-quote", "--root", t.root, "--langs", langs, "--eleven-ledger", eled, *extra)


def events(t, stage, result):
    return [e for e in t.rec().data["events"] if (e["stage"], e["result"]) == (stage, result)]


@pytest.fixture
def owner(t, eled):
    t.config(closing=FRAMES["closing"])
    timed(t)
    return t


def record(t, eled, sha=None, *extra, langs="en", by="Owner"):
    sha = sha or makequote.quote(t.root, [langs], t.rates, eleven_ledger=eled, config=cli._title_config(t.root),
                                 now=None)["sha256"] if "," not in langs else sha
    return mq(t, eled, "--record", "--sha", sha, "--by", by, "--quote", "Go ahead", *extra, langs=langs)


def test_record_needs_by_quote_and_matching_sha(owner, eled):
    t = owner
    code, out = mq(t, eled)   # read-only: prints the quote and the sha
    sha = next(l for l in out.splitlines() if l.startswith("Quote sha256 ")).split()[-1]
    assert code == 0 and not events(t, "make", "quote_decided") and not (t.root / "make").exists()
    for extra in (["--record", "--sha", sha, "--quote", "Go"], ["--record", "--sha", sha, "--by", "O"],
                  ["--record", "--by", "O", "--quote", "Go"], ["--record", "--sha", sha, "--by", " ", "--quote", "Go"]):
        assert mq(t, eled, *extra)[0] == 2
    assert mq(t, eled, "--record", "--sha", "0" * 64, "--by", "O", "--quote", "Go")[0] == 2   # wrong sha
    assert mq(t, eled, "--by", "O")[0] == 2 and mq(t, eled, "--sha", sha)[0] == 2   # --by/--sha go with --record
    assert not events(t, "make", "quote_decided") and not events(t, "film_estimate", "owner_decided")
    code, out = mq(t, eled, "--record", "--sha", sha, "--by", "Owner", "--quote", "Go ahead")
    assert code == 0, out
    [ev] = events(t, "make", "quote_decided")
    d = ev["detail"]
    on_disk = json.loads((t.root / "make" / "quote.json").read_text())
    assert d["sha256"] == on_disk["sha256"] == sha and d["by"] == "Owner" and d["quote"] == "Go ahead"
    assert d["accepted_incomplete"] is False and d["langs"] == ["en"] and d["credits"] == on_disk["eleven"]["credits"]
    assert d["figure_usd"] == on_disk["films"][0]["figure_usd"] and d["figure_cu"] == on_disk["films"][0]["figure_cu"]


def test_incomplete_quote_needs_explicit_owner_acceptance(owner, eled):
    t = owner
    cfg = cli._title_config(t.root)
    q2 = makequote.quote(t.root, ["en", "bn"], t.rates, eleven_ledger=eled, config=cfg, now=None)
    assert q2["complete"] is False
    code, out = mq(t, eled, "--record", "--sha", q2["sha256"], "--by", "O", "--quote", "Go", langs="en,bn")
    assert code == 2 and "STOP: the quote is incomplete, not priced" in out and "P4" in out and "bn text" in out \
        and "--accept-incomplete" in out
    assert not events(t, "make", "quote_decided") and not events(t, "film_estimate", "owner_decided")
    code, out = mq(t, eled, "--record", "--sha", q2["sha256"], "--by", "O", "--quote", "Go", "--accept-incomplete",
                   langs="en,bn")
    assert code == 0, out
    [ev] = events(t, "make", "quote_decided")
    assert ev["detail"]["accepted_incomplete"] is True and ev["detail"]["langs"] == ["en"]   # only the source is bound
    assert any("bn text" in m for m in ev["detail"]["accepted_missing"])
    bn = next(r for r in json.loads((t.root / "make" / "quote.json").read_text())["langs"] if r["lang"] == "bn")
    assert bn["label"] == "AI translation" and bn["credits"] is None
    assert "accepted incomplete" in out


def test_missing_closing_refusal_names_it(t, eled):
    timed(t)
    t.config()   # no closing anywhere
    q1 = makequote.quote(t.root, ["en"], t.rates, eleven_ledger=eled, config=cli._title_config(t.root), now=None)
    code, out = mq(t, eled, "--record", "--sha", q1["sha256"], "--by", "O", "--quote", "Go")
    assert code == 2 and "STOP: the quote is incomplete, not priced: the spoken en closing" in out and not events(t, "make", "quote_decided")


def cheaper(t, factor=0.5):
    r = json.loads(t.rates.read_text())
    for v in r.values():
        if isinstance(v, dict) and "s_per_step" in v:
            v["s_per_step"] *= factor
    t.rates.write_text(json.dumps(r), encoding="utf-8")


def source_path(t):
    return t.d / f"{t.slug}.json"


def derive(t, langs=("en",)):
    return make.derive(t.root, source_path(t), list(langs), cli._title_config(t.root), NOW)


def fresh_quote(t, eled, langs=("en",)):
    q1 = makequote.quote(t.root, list(langs), t.rates, eleven_ledger=eled, config=cli._title_config(t.root), now=None)
    makequote.write(t.root, q1)
    return q1


def test_drift_reopens_g2(t, eled):
    t.config(closing=FRAMES["closing"])
    q0 = makequote.quote(t.root, ["en"], t.rates, eleven_ledger=eled, config=cli._title_config(t.root), now=None)
    assert q0["films"][0]["basis"] == "provisional" and q0["complete"] is False   # the fixture's scenes are tiny
    code, out = mq(t, eled, "--record", "--sha", q0["sha256"], "--by", "O", "--quote", "Go", "--accept-incomplete")
    assert code == 0, out
    assert not events(t, "film_estimate", "owner_decided")   # a provisional figure never decides the film hold
    st = derive(t)
    assert st["gates"]["G2"]["status"] == "passed"
    timed(t)   # narration measured: the real film figure
    q1 = fresh_quote(t, eled)
    assert q1["films"][0]["figure_cu"] > q0["films"][0]["figure_cu"]
    dec = makequote.decided(t.rec())
    reasons = makequote.drift(dec, q1)
    assert reasons and any("figure_cu" in r for r in reasons)
    st = derive(t)
    assert st["gates"]["G2"]["status"] == "waiting" and st["stage"] == "quote" and st["waiting"]["on"] == "owner"
    nxt = make.next_text(st)
    assert reasons[0] in nxt and f"--sha {q1['sha256']}" in nxt and "--record" in nxt


def test_credit_source_and_language_drift_each_reopen(owner, eled):
    t = owner
    assert mq(t, eled, "--record", "--sha", fresh_quote(t, eled)["sha256"], "--by", "O", "--quote", "Go")[0] == 0
    dec = makequote.decided(t.rec())
    base = json.loads((t.root / "make" / "quote.json").read_text())
    assert makequote.drift(dec, base) == []
    more = json.loads(json.dumps(base))
    more["eleven"]["credits"] += 1
    assert any("credits" in r for r in makequote.drift(dec, more))
    other = json.loads(json.dumps(base))
    other["source_sha256"] = "f" * 64
    assert any("source" in r for r in makequote.drift(dec, other))
    langs = json.loads(json.dumps(base))
    langs["langs"].append({"lang": "bn", "role": "translation", "ai_translation": True, "label": "AI translation",
                           "credits": 10})
    assert any("languages" in r for r in makequote.drift(dec, langs))
    usd = json.loads(json.dumps(base))
    usd["films"][0]["figure_usd"] += 0.5
    assert any("figure_usd" in r for r in makequote.drift(dec, usd))
    assert makequote.drift({"sha256": "x"}, base)   # a decision with no figures is never "within"


def test_cheaper_measured_estimate_keeps_g2(owner, eled):
    t = owner
    q0 = fresh_quote(t, eled)
    assert mq(t, eled, "--record", "--sha", q0["sha256"], "--by", "O", "--quote", "Go")[0] == 0
    cheaper(t)
    q1 = fresh_quote(t, eled)
    assert q1["sha256"] != q0["sha256"] and q1["films"][0]["figure_cu"] < q0["films"][0]["figure_cu"] \
        and q1["films"][0]["figure_usd"] < q0["films"][0]["figure_usd"]
    assert makequote.drift(makequote.decided(t.rec()), q1) == []
    st = derive(t)
    assert st["gates"]["G2"]["status"] == "passed" and st["quote"]["decided_sha256"] == q0["sha256"] != q1["sha256"]


def test_make_never_runs_make_quote():
    with pytest.raises(ValueError):
        make.check_argv(["make-quote", "--root", "R", "--record"])
    with pytest.raises(ValueError):
        make.check_argv(["film-estimate", "--root", "R", "--record"])
    for bad in (["init", "--rec"], ["plan", "--by=x"], ["plan", "--quote", "x"], ["plan", "--accept-incomplete"]):
        with pytest.raises(ValueError):
            make.check_argv(bad)
    with pytest.raises(ValueError):
        make.check_argv(["make-confirm", "--root", "R", "--slot", "cast", "--record"])
    with pytest.raises(ValueError):
        make.check_argv(["plan", "--choose", "history"])
    make.check_argv(["plan", "--root", "R"])
    assert "make-quote" not in make.MAKE_ALLOWED and "--record" in make.MAKE_REFUSED


def hold(t):
    """orchestrate's film-estimate hold of film 1 (the film is episodic: held whatever the cap), else None."""
    steps = orchestrate.scan(t.root, orchestrate.load_config(t.root), now=None)
    return next((s for s in steps if s.state == "cap"), None)


@pytest.fixture
def held(t, eled):
    t.config(closing=FRAMES["closing"])
    _stills_ready(t)
    (t.fdir / "episodes.plan.json").write_text("{}", encoding="utf-8")
    return t


def approved_voice(monkeypatch):
    monkeypatch.setattr(cli, "_latest_job", lambda rec, kind, t, **k: {"job_id": f"narration-{t}"})
    monkeypatch.setattr(cli, "_approved_voice", lambda rec, root, t: {"job_id": f"narration-{t}", "ok": True})


def test_film_estimate_hold_still_owner_recorded(held, eled, monkeypatch):
    t = held
    q1 = fresh_quote(t, eled)
    # a quote_decided event that did not come through make-quote --record decides nothing about the film
    t.rec().event("make", "quote_decided", {**{k: q1[k] for k in ("sha256", "source_sha256")}, "credits": q1["eleven"]["credits"],
                  "langs": ["en"], "films": [{k: f[k] for k in ("film", "estimate_sha256", "figure_usd", "figure_cu")}
                                              for f in q1["films"]], "by": "x", "quote": "y"})
    approved_voice(monkeypatch)
    step = hold(t)
    assert step is not None and step.waiting_on == "owner" and not events(t, "film_estimate", "owner_decided")
    st = derive(t)
    assert st["gates"]["G2"]["status"] == "passed" and st["waiting"]["on"] == "owner"
    nxt = make.next_text(st)
    assert "film-estimate --root" in nxt and "--record" in nxt and "within the approved quote" in nxt
    cheaper(t)   # a cheaper figure: the quote still stands, the hold reopens as the owner's
    fresh_quote(t, eled)
    assert hold(t) is not None
    assert "within the approved quote" in make.next_text(derive(t))
    assert "above the approved quote" not in make.next_text(derive(t))


def test_make_quote_record_decides_the_hold_on_the_identical_figure(held, eled, monkeypatch):
    t = held
    assert hold(t) is not None
    q1 = fresh_quote(t, eled)
    code, out = mq(t, eled, "--record", "--sha", q1["sha256"], "--by", "Owner", "--quote", "Fine")
    assert code == 0, out
    [fe] = events(t, "film_estimate", "owner_decided")
    est = cli._film_estimate(t.rec(), 1, json.loads(t.rates.read_text()), cfg=cli._title_config(t.root))
    assert fe["detail"]["estimate_sha256"] == filmestimate.sha256(est) == q1["films"][0]["estimate_sha256"]
    assert (fe["detail"]["by"], fe["detail"]["quote"]) == ("Owner", "Fine") and fe["detail"]["figure_cu"] == est["figure_cu"]
    assert cli.film_estimate_decided(t.rec(), 1, est) and hold(t) is None
    assert "film 1" in out
    # the figure moves (cheaper rates): the decision binds the old sha, the hold reopens by itself
    cheaper(t)
    assert hold(t) is not None


def test_hold_decision_needs_current_sha_and_equal_figure(held, eled):
    t = held
    q1 = fresh_quote(t, eled)
    rates, cfg = json.loads(t.rates.read_text()), cli._title_config(t.root)
    bad_sha = json.loads(json.dumps(q1))
    bad_sha["films"][0]["estimate_sha256"] = "0" * 64
    bad_fig = json.loads(json.dumps(q1))
    bad_fig["films"][0]["figure_usd"] += 0.01
    prov = json.loads(json.dumps(q1))
    prov["films"][0]["basis"] = "provisional"
    for q in (bad_sha, bad_fig, prov):
        assert makequote._film_hold_decisions(t.rec(), q, rates, cfg, "O", "Go") == []
    assert not events(t, "film_estimate", "owner_decided")
    assert makequote._film_hold_decisions(t.rec(), q1, rates, cfg, "O", "Go") == [1]
    assert len(events(t, "film_estimate", "owner_decided")) == 1


def test_film_estimate_record_still_the_one_writer(held, eled):
    t = held
    rates = t.rates
    code, out = run("film-estimate", "--root", t.root, "--film", 1, "--rates", rates, "--record", "--by", "O", "--quote", "Go")
    assert code == 0, out
    [fe] = events(t, "film_estimate", "owner_decided")
    assert set(fe["detail"]) >= {"film", "usd", "cu", "figure_usd", "figure_cu", "reserve", "takes", "candidates",
                                 "wan_res", "estimate_sha256", "by", "quote"}
    code, out = run("film-estimate", "--root", t.root, "--film", 1, "--rates", rates, "--record", "--by", "O")
    assert code == 2 and len(events(t, "film_estimate", "owner_decided")) == 1


# ------------------------------------------------------------------------------------------------ a film with no price
def test_provisional_film_line_never_prints_zero(t, eled, capsys):
    """A provisional film no plan can meet (figure 0 inside) is shown as not priced, never as US$0 or 0 CU: in the
    make-quote text, the make quote lines, the refusal of --record and the G2 text after a decision."""
    t.config(closing=FRAMES["closing"])
    got = q(t, eled)
    [f] = got["films"]
    assert f["basis"] == "provisional" and f["priced"] is False and f["figure_usd"] == 0 and f["figure_cu"] == 0
    for lines in (makequote.text_lines(got), make.quote_lines(got)):
        film = [ln for ln in lines if ln.startswith("Film 1")]
        assert len(film) == 1 and "(Modal/Colab): not priced until timing is measured" in film[0], film
        assert "US$0" not in film[0] and "0 CU" not in film[0] and "0.0 CU" not in film[0] and "figure" not in film[0]
    code, out = mq(t, eled, "--record", "--sha", makequote.quote(
        t.root, ["en"], t.rates, eleven_ledger=eled, config=cli._title_config(t.root), now=None)["sha256"],
        "--by", "O", "--quote", "Go")
    assert code == 2 and "film figure: not priced until timing is measured" in out
    assert not events(t, "make", "quote_decided")
    film_line = next(ln for ln in out.splitlines() if ln.startswith("Film 1"))
    assert "(Modal/Colab): not priced until timing is measured" in film_line and "US$0" not in film_line
    # the owner accepts the incomplete quote; measured timing then prices the film and reopens G2 without a zero
    code, out = mq(t, eled, "--record", "--sha", makequote.quote(
        t.root, ["en"], t.rates, eleven_ledger=eled, config=cli._title_config(t.root), now=None)["sha256"],
        "--by", "O", "--quote", "Go", "--accept-incomplete")
    assert code == 0, out
    [ev] = events(t, "make", "quote_decided")
    assert ev["detail"]["films"][0]["priced"] is False
    timed(t)
    q1 = fresh_quote(t, eled)
    reasons = makequote.drift(makequote.decided(t.rec()), q1)
    assert reasons and all("decided 0" not in r and "US$0" not in r for r in reasons)
    assert any("not priced until timing is measured" in r for r in reasons)
    nxt = make.next_text(derive(t))
    assert "not priced until timing is measured" in nxt and "decided 0" not in nxt


def _totals(lines):
    return [ln for ln in lines if ln.startswith(("Modal", "Colab"))]


def test_totals_print_incomplete_while_a_film_is_unpriced(t, eled):
    t.config(closing=FRAMES["closing"])
    got = q(t, eled)
    assert got["films"][0]["priced"] is False
    for lines in (makequote.text_lines(got), make.quote_lines(got)):
        modal, colab = _totals(lines)
        for ln, name in ((modal, "Modal"), (colab, "Colab")):
            assert ln.startswith(name) and "incomplete (film 1 not priced until timing is measured)" in ln, ln
            assert "cap check pending until film 1 is priced" in ln and "fits" not in ln and "OVER" not in ln, ln
            assert "this run" not in ln and " of " not in ln, ln
    assert isinstance(got["modal"]["usd"], (int, float)) and isinstance(got["colab"]["cu"], (int, float))   # json keeps numbers
    assert any(ln.startswith("ElevenLabs total") for ln in makequote.text_lines(got))   # its own rule, unchanged


def test_totals_print_numbers_when_all_films_priced(t, eled):
    timed(t)
    got = q(t, eled)
    assert got["films"][0]["priced"] is True
    for lines in (makequote.text_lines(got), make.quote_lines(got)):
        modal, colab = _totals(lines)
        assert f"US${got['modal']['usd']:.2f} this run" in modal and "incomplete" not in modal and "pending" not in modal
        assert f"{got['colab']['cu']:.1f} CU this run" in colab or f"Colab CU {got['colab']['cu']:.1f} this run" in colab
        assert "incomplete" not in colab and ("fits" in modal or "OVER" in modal) and ("fits" in colab or "OVER" in colab)


def test_incomplete_totals_never_print_a_zero_or_partial_sum(t, eled):
    timed(t)
    got = json.loads(json.dumps(q(t, eled)))
    priced = got["films"][0]
    unpriced = {**priced, "film": 2, "priced": False, "basis": "provisional", "cps": 14.0, "cps_source": "x",
                "figure_usd": 0, "figure_cu": 0}
    got["films"] = [priced, unpriced]
    got["modal"]["usd"], got["colab"]["cu"] = 12.34, 5.6   # a partial sum of the priced film only
    for lines in (makequote.text_lines(got), make.quote_lines(got)):
        for ln in _totals(lines):
            assert "film 2 not priced until timing is measured" in ln, ln
            for bad in ("12.34", "5.6 CU", "US$0.00 this run", "0.0 CU", "this run", "fits", "OVER"):
                assert bad not in ln, (bad, ln)
    got["films"] = [{**unpriced, "film": 1}]
    got["modal"]["usd"], got["colab"]["cu"] = 0.0, 0.0
    for ln in _totals(makequote.text_lines(got)) + _totals(make.quote_lines(got)):
        assert "US$0.00" not in ln.split("(", 1)[0] and "0.0 CU" not in ln and "incomplete" in ln, ln


def test_provisional_quote_missing_names_film_figure(t, eled):
    got = q(t, eled)
    [f] = got["films"]
    assert f["priced"] is False and got["complete"] is False
    assert any("film figure: not priced until timing is measured" in m and "f01s001" in m and "R1-R3" in m
               for m in got["missing"]), got["missing"]
    assert any("film figure: not priced until timing is measured" in ln for ln in makequote.text_lines(got))
    for sid in t.sids:
        t.timing(sid)
    measured = q(t, eled)
    assert [f["priced"] for f in measured["films"]] == [True] and "film figure" not in " ".join(measured["missing"])


# ------------------------------------------------------------------------------------------------ P3: the confirmed inputs
ROSTER = FIXTURES.parent / "stylepacks" / "roster.json"
OWNER = "Owner"


def inputs_for(root, langs, confirm=("treatment", "cast", "score_arc"), choose=None):
    """The three owner steps on proposals written in-process (as make.run writes them): each step in `confirm` gets
    the owner's record (makeinputs.record_confirmation, as make-confirm --record writes it) and each other step is
    proposed only. Stops at the first step that is not confirmed (a later proposal binds the earlier confirmation)."""
    choose = choose or {}
    with mock.patch.object(eleven, "ROSTER", ROSTER):
        for step in makeinputs.STEPS:
            rec = Record.load(root)
            for slot in make.STEP_SLOTS[step]:
                makeinputs.write_proposal(root, slot, make._proposal_for(root, slot, rec, langs))
            if step not in confirm:
                break
            pick = choose.get(step)
            if step == "treatment" and makeinputs.read_proposal(root, "treatment")[0]["proposed"]["pack"] is None:
                pick = pick or makeinputs.stylepacks.ids()[0]
            makeinputs.record_confirmation(rec, root, step, makeinputs._step_sha(root, step), OWNER, "ok",
                                           choose=pick, roster_path=ROSTER)


def reconfirm(root, step, choose=None):
    rec = Record.load(root)
    with mock.patch.object(eleven, "ROSTER", ROSTER):
        makeinputs.record_confirmation(rec, root, step, makeinputs._step_sha(root, step), OWNER, "again",
                                       choose=choose, roster_path=ROSTER)


def pq(t, eled, langs=("en",), **kw):
    return q(t, eled, langs=langs, config={"closing": FRAMES["closing"]}, **kw)


def music_rates(**over):
    r = rates_copy(**over)
    assert "music" in r   # the real rates.json carries the (ESTIMATE) music rate the build prices with
    return r


@pytest.mark.parametrize("slug", ["thakurda", "the-selfish-giant"])
def test_voice_credits_sum_to_eleven_credits(tmp_path, slug):
    h = Harness(tmp_path, slug, CASES[slug], source_kind=KINDS[slug])
    h.step()
    frozen = json.loads((Path(__file__).resolve().parent / "fixtures" / "p3" / "frozen.json").read_text())
    inputs_for(h.root, h.langs)
    got = makequote.quote(h.root, h.langs, h.rates, eleven_ledger=h.eleven_ledger)
    cast = got["inputs"]["cast"]
    assert cast["confirmed"] is True and cast["voices"]
    assert sum(v["credits"] for v in cast["voices"]) == got["eleven"]["credits"] == frozen["quote"][slug]["credits"]
    rec = Record.load(h.root)
    with mock.patch.object(eleven, "ROSTER", ROSTER):
        want = autocast.credits_by_voice(h.root, makeinputs.resolved_doc(rec, h.root, "cast"), h.langs)
    assert cast["voices"] == want and cast["sha256"]


def test_unconfirmed_inputs_are_labelled(t, eled):
    t.config(closing=FRAMES["closing"])
    inputs_for(t.root, ["en"], confirm=("treatment",))
    got = pq(t, eled)
    assert got["inputs"]["style_pack"]["confirmed"] is True
    assert got["inputs"]["cast"]["confirmed"] is False and got["inputs"]["cast"]["voices"] == []
    assert got["inputs"]["score"] is None   # the arc is proposed only once the cast is confirmed
    lines = makequote.text_lines(got)
    assert any(l.startswith("Style pack:") and "confirmed by the owner" in l for l in lines)
    assert any(l.startswith("Cast:") and "proposal, not confirmed" in l for l in lines)
    assert any(l.startswith("Score:") and "none proposed yet" in l for l in lines)
    t.rates.write_text(json.dumps(music_rates()), encoding="utf-8")
    inputs_for(t.root, ["en"], confirm=("treatment", "cast"))
    arc = makeinputs.read_proposal(t.root, "score_arc")[0]
    arc["route"] = "ace-step"   # a proposal that would cost: still nothing is priced until the owner confirms it
    makeinputs.write_proposal(t.root, "score_arc", arc)
    later = pq(t, eled)
    assert later["inputs"]["score"]["confirmed"] is False and later["inputs"]["score"]["usd"] == 0.0
    assert any(l.startswith("Score: ace-step, proposal, not confirmed") for l in makequote.text_lines(later))
    assert any("score arc not confirmed" in m for m in later["missing"])
    assert any("cast not confirmed: ElevenLabs credits for the cast are not priced" in l for l in lines)
    assert not got["complete"] and any("cast not confirmed" in m for m in got["missing"])
    assert got["modal"]["usd"] == pq(t, eled)["modal"]["usd"]   # an unconfirmed arc prices nothing, whatever its route


def test_confirmed_inputs_are_labelled_and_priced_by_voice(t, eled):
    t.config(closing=FRAMES["closing"])
    inputs_for(t.root, ["en"])
    got = pq(t, eled)
    lines = makequote.text_lines(got)
    cast = next(l for l in lines if l.startswith("Cast:"))
    assert "confirmed by the owner" in cast and "credits" in cast and "proposal, not confirmed" not in cast
    assert any(l.startswith("Score: vcsl") for l in lines)
    assert not any("not confirmed" in m for m in got["missing"])
    assert got["inputs"]["score"]["basis"] == "local VCSL, 0 CU"


def test_vcsl_score_adds_nothing(t, eled):
    t.config(closing=FRAMES["closing"])
    base = pq(t, eled)
    assert "inputs" not in base
    inputs_for(t.root, ["en"])
    got = pq(t, eled)
    score = got["inputs"]["score"]
    assert (score["route"], score["jobs"], score["usd"], score["cu"]) == ("vcsl", 0, 0.0, 0.0)
    for k in ("modal", "colab", "films", "eleven"):
        assert got[k] == base[k], k
    assert got["complete"] == base["complete"]


def test_no_p3_input_quote_is_byte_identical(t, eled):
    """A title with no proposal and no confirmation: no `inputs` key at all, so the quote (and its sha256) is what it
    was before P3."""
    t.config(closing=FRAMES["closing"])
    got = pq(t, eled)
    assert "inputs" not in got
    legacy = {k: v for k, v in got.items() if k != "sha256"}
    assert got["sha256"] == makequote.sha256(legacy)
    assert not any(l.startswith(("Style pack:", "Cast:", "Score:")) for l in makequote.text_lines(got))
    assert makequote.drift({"sha256": "x", "source_sha256": got["source_sha256"], "credits": got["eleven"]["credits"],
                            "langs": ["en"], "films": [{k: f[k] for k in ("film", "basis", "priced", "figure_usd",
                                                                           "figure_cu")} for f in got["films"]]},
                           got) == []


def ace(t, eled, **rates):
    t.rates.write_text(json.dumps(music_rates(**rates)), encoding="utf-8")
    t.config(closing=FRAMES["closing"])
    inputs_for(t.root, ["en"], choose={"score_arc": "ace-step"})


def test_quote_and_build_share_music_jobs(t, eled):
    ace(t, eled)
    spy = mock.Mock(wraps=scorearc.music_jobs)
    with mock.patch.object(scorearc, "music_jobs", spy):
        got = pq(t, eled)
    assert spy.call_count == 1
    arc, plan, rates = spy.call_args.args
    rec = Record.load(t.root)
    assert arc == makeinputs.resolved(rec, t.root, "score_arc") and arc["route"] == "ace-step"
    assert plan == cli._plan(rec) and rates == json.loads(t.rates.read_text())
    jobs = scorearc.music_jobs(arc, plan, rates)
    score = got["inputs"]["score"]
    assert score["jobs"] == len(jobs) > 0
    assert score["usd"] == round(sum(j["usd"] for j in jobs), 4) and score["cu"] == round(sum(j["cu"] for j in jobs), 3)
    assert score["basis"] == "rates.json music (ESTIMATE)"


def test_ace_step_score_within_caps(t, eled):
    t.config(closing=FRAMES["closing"])
    base = pq(t, eled)
    ace(t, eled)
    got = pq(t, eled)
    score = got["inputs"]["score"]
    assert score["usd"] > 0 and score["split"]["modal_jobs"] == score["jobs"] and score["split"]["colab_jobs"] == 0
    assert got["modal"]["usd"] == round(base["modal"]["usd"] + score["split"]["modal_usd"], 4)
    assert got["colab"]["cu"] == base["colab"]["cu"]
    assert got["modal"]["title_cap"] == base["modal"]["title_cap"] == rates_copy()["modal_title_cap_usd"]
    assert got["modal"]["fits"] is True
    # over the title cap: the rest goes to Colab, as for films, and the Colab figure carries it
    cap = round(score["usd"] / 2, 4)
    ace(t, eled, modal_title_cap_usd=cap)
    tight = pq(t, eled)["inputs"]["score"]
    assert tight["split"]["colab_jobs"] > 0 and tight["split"]["colab_cu"] > 0
    whole = pq(t, eled)
    assert whole["modal"]["title_cap"] == cap and whole["modal"]["usd"] <= cap + 1e-9
    assert whole["colab"]["cu"] == round(base["colab"]["cu"] + tight["split"]["colab_cu"], 3)


def test_ace_step_without_a_music_rate_fails_closed(t, eled):
    r = music_rates()
    r.pop("music")
    t.rates.write_text(json.dumps(r), encoding="utf-8")
    t.config(closing=FRAMES["closing"])
    inputs_for(t.root, ["en"], choose={"score_arc": "ace-step"})
    with pytest.raises(ValueError, match="music"):
        pq(t, eled)


def decide(got):
    return {"sha256": got["sha256"], "source_sha256": got["source_sha256"], "credits": got["eleven"]["credits"],
            "langs": [r["lang"] for r in got["langs"] if r["credits"] is not None],
            "films": [{k: f[k] for k in ("film", "basis", "priced", "figure_usd", "figure_cu")} for f in got["films"]],
            **({"inputs": got["inputs"]} if "inputs" in got else {})}


def test_pack_or_cast_change_reopens_g2(t, eled):
    t.config(closing=FRAMES["closing"])
    inputs_for(t.root, ["en"])
    got = pq(t, eled)
    dec = decide(got)
    assert makequote.drift(dec, got) == []
    # a re-confirmed cast with a different voice for the narrator
    doc = makeinputs.read_proposal(t.root, "cast")[0]
    roster = json.loads(ROSTER.read_text())
    assert doc["proposed"]["en"]["narrator"]
    rec = Record.load(t.root)
    with mock.patch.object(eleven, "ROSTER", ROSTER):
        before = makeinputs.resolved_doc(rec, t.root, "cast")
    other = json.loads(json.dumps(doc))
    other["proposed"]["en"]["narrator"]["why"] = "changed"
    makeinputs.write_proposal(t.root, "cast", other)
    reconfirm(t.root, "cast")
    after = pq(t, eled)
    assert after["inputs"]["cast"]["sha256"] != got["inputs"]["cast"]["sha256"]
    assert any("cast.sha256" in r for r in makequote.drift(dec, after))
    # a re-confirmed pack
    choose = next(i for i in makeinputs.stylepacks.ids() if i != got["inputs"]["style_pack"]["id"])
    inputs_for(t.root, ["en"], confirm=("treatment",), choose={"treatment": choose})
    swapped = pq(t, eled)
    assert swapped["inputs"]["style_pack"]["sha256"] != got["inputs"]["style_pack"]["sha256"]
    assert any("style_pack.sha256" in r for r in makequote.drift(dec, swapped))


def test_route_change_reopens_and_a_cheaper_score_does_not(t, eled):
    t.config(closing=FRAMES["closing"])
    inputs_for(t.root, ["en"])
    free = pq(t, eled)
    dec_free = decide(free)
    t.rates.write_text(json.dumps(music_rates()), encoding="utf-8")
    reconfirm(t.root, "score_arc", choose="ace-step")
    paid = pq(t, eled)
    assert paid["inputs"]["score"]["usd"] > 0 and paid["inputs"]["score"]["route"] == "ace-step"
    reasons = makequote.drift(dec_free, paid)
    assert any("score" in r and "route" in r or "score.usd" in r for r in reasons)
    dec_paid = decide(paid)
    assert makequote.drift(dec_paid, paid) == []
    reconfirm(t.root, "score_arc", choose="vcsl")
    cheap = pq(t, eled)
    assert cheap["inputs"]["score"]["route"] == "vcsl" and cheap["inputs"]["score"]["usd"] == 0.0
    assert makequote.drift(dec_paid, cheap) == []   # cheaper only: G2 stays


def test_unconfirmed_entries_never_drift_and_old_decisions_stand(t, eled):
    t.config(closing=FRAMES["closing"])
    base = pq(t, eled)
    legacy = {k: v for k, v in decide(base).items() if k != "inputs"}
    inputs_for(t.root, ["en"], confirm=())
    prop = pq(t, eled)
    assert prop["inputs"]["cast"] is None or prop["inputs"]["cast"]["confirmed"] is False
    assert makequote.drift(legacy, prop) == []


def test_record_stores_inputs_and_still_refuses_an_incomplete_quote(owner, eled):
    t = owner
    inputs_for(t.root, ["en"], confirm=("treatment",))
    got = makequote.quote(t.root, ["en"], t.rates, eleven_ledger=eled, config=cli._title_config(t.root), now=None)
    assert not got["complete"] and any("cast not confirmed" in m for m in got["missing"])
    code, out = record(t, eled, got["sha256"])
    assert code != 0 and "cast not confirmed" in out and not events(t, "make", "quote_decided")
    code, out = record(t, eled, got["sha256"], "--accept-incomplete")
    assert code == 0, out
    assert makequote.decided(t.rec())["inputs"] == got["inputs"]


def test_existing_cast_that_cannot_be_priced_is_named(t, eled):
    """A confirmed existing cast-voices file whose voice the roster does not carry for the language is named as missing
    (the quote is incomplete), never priced as the narrator's."""
    import shutil
    (t.root / "specs").mkdir(exist_ok=True)
    shutil.copy(ROSTER.parent / "cast-voices.frozen.json", t.root / "specs" / "cast-voices.json")
    t.config(closing=FRAMES["closing"])
    inputs_for(t.root, ["en"])
    with mock.patch.object(eleven, "ROSTER", ROSTER):
        got = pq(t, eled)
    cast = got["inputs"]["cast"]
    assert cast["confirmed"] is True and cast["voices"] == []
    assert not got["complete"] and any("confirmed cast cannot be priced" in m for m in got["missing"])


# ------------------------------------------------------------------------------------------------ drift: what reopens G2
def _decided_base(owner, eled):
    """The owner decides a measured, complete quote; returns (decision detail, the quote on disk as a mutable copy)."""
    t = owner
    assert mq(t, eled, "--record", "--sha", fresh_quote(t, eled)["sha256"], "--by", "O", "--quote", "Go")[0] == 0
    dec = makequote.decided(t.rec())
    base = json.loads((t.root / "make" / "quote.json").read_text())
    assert base["complete"] is True and base["films"][0]["priced"] is True and makequote.drift(dec, base) == []
    return dec, base


def test_drift_priced_film_becoming_unpriced(owner, eled):
    dec, base = _decided_base(owner, eled)
    q2 = json.loads(json.dumps(base))
    q2["films"][0].update(priced=False, figure_usd=0.0, figure_cu=0.0)
    reasons = makequote.drift(dec, q2)
    assert any("film 1" in r and "no longer priced" in r for r in reasons), reasons


def test_drift_new_missing_line(owner, eled):
    dec, base = _decided_base(owner, eled)
    q2 = json.loads(json.dumps(base))
    q2["missing"] = ["film figure: not priced (a new missing line)"]
    reasons = makequote.drift(dec, q2)
    assert any("a new missing line" in r for r in reasons), reasons
    # a missing line the owner already accepted is not new
    t = owner
    cheap = json.loads(json.dumps(base))
    dec2 = dict(dec, accepted_incomplete=True, accepted_missing=["kept line"])
    cheap.update(complete=False, missing=["kept line"])
    assert not any("missing" in r for r in makequote.drift(dec2, cheap))


def test_drift_complete_to_incomplete(owner, eled):
    dec, base = _decided_base(owner, eled)
    q2 = json.loads(json.dumps(base))
    q2["complete"] = False
    reasons = makequote.drift(dec, q2)
    assert any("incomplete" in r for r in reasons), reasons


@pytest.mark.parametrize("part", ["eleven", "modal", "colab"])
def test_drift_fits_turning_over(owner, eled, part):
    dec, base = _decided_base(owner, eled)
    assert base[part]["fits"] is True
    q2 = json.loads(json.dumps(base))
    q2[part]["fits"] = False
    reasons = makequote.drift(dec, q2)
    assert any("OVER" in r and part in r for r in reasons), reasons


def test_cheaper_quote_still_keeps_g2(owner, eled):
    t = owner
    dec, base = _decided_base(t, eled)
    cheaper(t)
    q1 = fresh_quote(t, eled)
    assert q1["complete"] and all(f["priced"] for f in q1["films"]) and q1["sha256"] != base["sha256"]
    assert makequote.drift(dec, q1) == []
    st = derive(t)
    assert st["gates"]["G2"]["status"] == "passed"


def test_unbuildable_quote_past_g2_is_a_g2_wait(owner, eled):
    t = owner
    dec, base = _decided_base(t, eled)
    assert derive(t)["gates"]["G2"]["status"] == "passed"
    broken = t.d / "no-such-rates.json"          # the rates the quote prices from can no longer be read
    err = make._refresh_quote(t.root, ["en"], broken, None, NOW, False)   # past G2: not strict, as make.run calls it
    assert err is None
    st = derive(t)
    assert st["gates"]["G2"]["status"] == "waiting" and st["stage"] == "quote" and st["waiting"]["on"] == "owner"
    assert "cannot be rebuilt" in make.next_text(st)
    # the owner (or root) fixes the rates and the quote is rebuilt: the decided quote holds again
    assert make._refresh_quote(t.root, ["en"], t.rates, None, NOW, False) is None
    assert derive(t)["gates"]["G2"]["status"] == "passed"
