"""eav make whole-run quote: the GPU part is cli._film_estimate itself, credits come from the ElevenLabs ledger and
tools, caps from rates.json / title-caps.json. Read-only; no network, no spend. Rates and ledgers are tmp copies."""
import hashlib
import io
import json
import tokenize
from datetime import datetime, timezone
from pathlib import Path

import pytest

from eav import cli, eleven, filmestimate, makequote, makestate

from tests.test_orchestrate import Title

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)
REAL_RATES = Path(__file__).resolve().parents[4] / "production" / "audiovisual" / "rates.json"
FRAMES = {"title": "The Garden", "author": "An Author", "closing": "Thus ends the tale."}


def rates_copy(**over):
    r = json.loads(REAL_RATES.read_text(encoding="utf-8"))
    r.pop("modal_title_cap_usd_overrides", None)   # the real override slugs have no folder in a tmp checkout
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
    assert f["basis"] == "provisional" and f["cps_source"] == "eleven.CPS" and f["cps"] == eleven.CPS
    assert any("provisional" in line for line in makequote.text_lines(got))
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
    t.rates.write_text(json.dumps(rates_copy(modal_title_cap_usd_overrides={t.slug: 7})), encoding="utf-8")
    assert q(t, eled)["modal"]["title_cap"] == 7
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


def test_translation_text_in_the_export_is_counted(t, eled):
    src = json.loads((t.root / "source.json").read_text())
    src["translations"] = {"bn": {"title": "T", "author": "A", "closing": "C",
                                   "units": [{"paragraphs": [{"text": "abc def"}, {"text": "gh"}]}]}}
    (t.root / "source.json").write_text(json.dumps(src), encoding="utf-8")
    for sid in t.sids:
        t.timing(sid)
    got = q(t, eled, langs=("en", "bn"))
    bn = got["langs"][1]
    assert bn["credits"] == len("abc def") + len("gh") + 3 and "status" not in bn and bn["label"] == "AI translation"
    assert got["eleven"]["credits"] == got["langs"][0]["credits"] + bn["credits"] and got["complete"] is True
    assert any("AI translation" in line for line in makequote.text_lines(got))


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
    for name in ("make.py", "makequote.py", "makestate.py"):
        for tok in tokenize.generate_tokens(io.StringIO((base / name).read_text(encoding="utf-8")).readline):
            if tok.type == tokenize.NUMBER:
                try:
                    v = float(tok.string)
                except ValueError:
                    continue   # 0o644
                assert v not in banned, f"{name}:{tok.start[0]} has the literal {tok.string}"


def test_quote_reads_only(t, eled, tmp_path):
    ledger_rows(eled, row("reserved", 10))
    before = snapshot(tmp_path)
    q(t, eled)
    q(t, eled, langs=("en", "bn"))
    assert snapshot(tmp_path) == before
    assert not (t.root / "make").exists()
