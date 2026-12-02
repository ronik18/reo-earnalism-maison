"""eav make: derive reads stages and gates from the record only; one ranked next step. No network, no spend."""
import json
import os
from datetime import datetime, timezone
from unittest import mock

import pytest

from eav import cli, make, makestate, orchestrate
from eav.orchestrate import COMPUTE, OPERATOR, OWNER, REVIEWER, Step
from eav.record import Record

from tests.test_cli import SOURCE, run
from tests.test_orchestrate import Title

NOW = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)
QSHA = "q" * 64


def src_file(tmp_path, **kw):
    p = tmp_path / "src.json"
    p.write_text(json.dumps({**SOURCE, "edition_id": "e-src", **kw}), encoding="utf-8")
    return p


def derive(t, langs=("en",), config=None):
    return make.derive(t.root, t.d / f"{t.slug}.json", list(langs), config or {}, NOW)


def write_quote(t, sha=QSHA, decide=True):
    (t.root / "make").mkdir(exist_ok=True)
    (t.root / "make" / "quote.json").write_text(json.dumps({"sha256": sha, "complete": True, "films": []}))
    if decide:
        t.rec().event("make", "quote_decided", {"sha256": sha, "by": "owner", "quote": "go"})


def approved_voice(monkeypatch):
    monkeypatch.setattr(cli, "_latest_job", lambda rec, kind, t, **k: {"job_id": f"narration-{t}"})
    monkeypatch.setattr(cli, "_approved_voice", lambda rec, root, t: {"job_id": f"narration-{t}", "ok": True})


@pytest.fixture
def t(tmp_path):
    return Title(tmp_path)


def test_uncleared_source_waits_on_owner_g1(tmp_path):
    p = src_file(tmp_path, public_domain_evidence=False)
    st = make.derive(tmp_path / "root", p, ["en"], {}, NOW)
    assert st["stage"] == "source"
    assert st["waiting"]["on"] == "owner" and st["waiting"]["gate"] == "G1"
    assert "earnalism-book-production" in make.next_text(st)
    assert st["gates"]["G1"]["status"] == "waiting"
    assert makestate.validate(st) == []


def test_fresh_root_next_is_init(tmp_path):
    p = src_file(tmp_path)
    st = make.derive(tmp_path / "root", p, ["en"], {}, NOW)
    assert st["stage"] == "init" and st["waiting"]["on"] == "nobody"
    assert makestate.validate(st) == []


def test_planned_root_without_decided_quote_waits_g2(t):
    st = derive(t)
    assert st["stage"] == "quote" and st["gates"]["G2"]["status"] == "waiting"
    assert st["gates"]["G1"]["status"] == "passed" and st["gates"]["G1"]["evidence"]["stage"] == "init"
    nxt = make.next_text(st)
    assert "make-quote --root" in nxt and "--record" in nxt and "\n" not in nxt
    assert st["waiting"]["on"] == "owner" and st["waiting"]["gate"] == "G2"
    assert makestate.validate(st) == []


def test_decided_quote_for_another_sha_does_not_pass_g2(t):
    write_quote(t, decide=False)
    t.rec().event("make", "quote_decided", {"sha256": "z" * 64})
    assert derive(t)["gates"]["G2"]["status"] == "waiting"


def test_decided_quote_moves_to_narration_waiting_on_root(t):
    write_quote(t)
    st = derive(t)
    assert st["gates"]["G2"]["status"] == "passed"
    ev = st["gates"]["G2"]["evidence"]
    assert (ev["stage"], ev["result"]) == ("make", "quote_decided") and ev["at"]
    assert st["stage"] == "narration" and st["waiting"]["on"] == "root"
    nxt = make.next_text(st)
    assert "integration line" in nxt and "elevenlabs-ledger" in nxt
    assert "eleven reserve" not in nxt and "eleven issue" not in nxt
    assert st["quote"]["decided_sha256"] == QSHA


def test_imported_unapproved_narration_waits_g3_owner(t, monkeypatch):
    write_quote(t)
    monkeypatch.setattr(cli, "_latest_job", lambda rec, kind, tg, **k: {"job_id": "narr-1"})
    monkeypatch.setattr(cli, "_approved_voice", lambda rec, root, tg: None)
    st = derive(t)
    assert st["stage"] == "voice_listen" and st["gates"]["G3"]["status"] == "waiting"
    assert st["waiting"]["on"] == "owner" and st["waiting"]["gate"] == "G3"
    assert "narr-1" in make.next_text(st)


def test_film_stage_takes_orchestrate_next(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)
    step = Step("s1", "plan_review", REVIEWER, "plan-shots review of s1", None, None)
    with mock.patch.object(orchestrate, "scan", return_value=[step]):
        st = derive(t)
    assert st["gates"]["G3"]["status"] == "passed"
    assert st["stage"] == "film" and st["waiting"]["on"] == "reviewer"
    assert st["gates"]["G4"]["status"] == "waiting"
    assert "plan-shots review of s1" in make.next_text(st)


def test_runnable_step_waits_on_nobody_and_next_is_the_make_command(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)
    step = Step("s1", "timing", "", "timing", ["scene-timing", "--root", "R"], None)
    with mock.patch.object(orchestrate, "scan", return_value=[step]):
        st = derive(t)
    assert st["waiting"]["on"] == "nobody" and " make " in make.next_text(st)


def test_owner_wait_outranks_runnable_steps():
    comp = Step("a", "stills_run", COMPUTE, "compute", ["job"], "j")
    pick = Step("b", "stills_pick", OWNER, "pick", None, None)
    oper = Step("c", "voice", OPERATOR, "voice", None, None)
    assert make.pick_next([comp, pick, oper]) is pick
    err = Step("d", "error", OPERATOR, "boom", None, None)
    assert make.pick_next([comp, pick, err]) is err
    cap = Step(None, "cap", OWNER, "cap", None, None)
    assert make.pick_next([pick, cap]) is cap
    assert make.pick_next([comp, Step("e", "accepted", "", "ok", None, None)]) is comp
    assert make.pick_next([Step("e", "accepted", "", "ok", None, None)]) is None
    assert make.pick_next([]) is None


def test_ties_keep_plan_order():
    a, b = Step("a", "stills_pick", OWNER, "a", None, None), Step("b", "owner_review", OWNER, "b", None, None)
    assert make.pick_next([a, b]) is a and make.pick_next([b, a]) is b


def test_episodes_approve_is_g5_and_rights_is_g6(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)
    with mock.patch.object(orchestrate, "scan", return_value=[Step(None, "episodes_approve", OWNER, "approve", None, None)]):
        st = derive(t)
    assert st["stage"] == "watch" and st["gates"]["G5"]["status"] == "waiting" and st["waiting"]["on"] == "owner"
    done = Step("s", "accepted", "", "ok", None, None)
    rights = Step(None, "rights_clearance", OWNER, "owner completes", None, None, paths=["x"])
    t.rec().event("episodes", "owner_approved", {"target": "film-01", "film": 1, "by": "owner", "quote": "yes"})
    with mock.patch.object(orchestrate, "scan", return_value=[done, rights]):
        st = derive(t)
    assert st["stage"] == "publish" and st["gates"]["G6"]["status"] == "waiting"
    assert st["gates"]["G5"]["status"] == "passed" and st["gates"]["G5"]["evidence"]["result"] == "owner_approved"
    assert "nothing is staged or published by make" in make.next_text(st)
    bundle = Step(None, "bundle", OPERATOR, "operator bundles", None, None)
    with mock.patch.object(orchestrate, "scan", return_value=[done, bundle]):
        st = derive(t)
    assert st["stage"] == "publish" and st["waiting"]["on"] == "operator"
    assert "nothing is staged or published by make" in make.next_text(st)


def test_scan_failure_is_an_owner_error_not_a_skip(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)
    with mock.patch.object(orchestrate, "scan", side_effect=RuntimeError("boom")):
        st = derive(t)
    assert st["stage"] == "film" and st["stages"]["film"]["status"] == "error" and st["waiting"]["on"] == "owner"


def test_forged_state_never_passes_a_gate(t):
    doc = makestate.new(t.slug, "e-the-garden", "real", {"kind": "maison_export"}, [{"lang": "en", "role": "source",
                                                                                   "ai_translation": False, "label": None}])
    ev = {"stage": "make", "result": "quote_decided", "at": "2026-12-02T00:00:00Z"}
    for g in ("G2", "G3"):
        doc["gates"][g].update(status="passed", evidence=ev)
    makestate.write(t.root, doc)
    st = derive(t)
    assert st["gates"]["G2"]["status"] == "waiting" and st["gates"]["G3"]["status"] == "open"
    assert st["stage"] == "quote"


def test_derive_writes_nothing(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)

    def snap():
        return {str(p): (p.read_bytes(), p.stat().st_mtime_ns) for p in t.d.rglob("*") if p.is_file()}
    before = snap()
    with mock.patch.object(orchestrate, "scan", return_value=[]):
        derive(t)
    derive(t)
    assert snap() == before


def test_derive_writes_nothing_on_a_fresh_root(tmp_path):
    p = src_file(tmp_path)
    before = sorted(os.listdir(tmp_path))
    make.derive(tmp_path / "root", p, ["en"], {}, NOW)
    assert sorted(os.listdir(tmp_path)) == before and not (tmp_path / "root").exists()


def test_ai_translation_label(tmp_path):
    p = src_file(tmp_path, language="bn")
    st = make.derive(tmp_path / "root", p, ["bn", "en"], {}, NOW)
    by = {x["lang"]: x for x in st["langs"]}
    assert by["bn"]["role"] == "source" and by["bn"]["ai_translation"] is False
    assert by["en"]["ai_translation"] is True and by["en"]["label"] == "AI translation"
    assert by["en"]["status"] == "pending_p4"
    assert makestate.validate(st) == []


def test_half_init_is_an_error_not_a_second_init(tmp_path):
    root = tmp_path / "root"
    Record.create(root, "half", {"language": "en"})   # record.json exists, no init event, no source.json
    p = src_file(tmp_path)
    st = make.derive(root, p, ["en"], {}, NOW)
    assert st["stage"] == "init" and st["stages"]["init"]["status"] == "error" and st["waiting"]["on"] == "owner"
    assert st["gates"]["G1"]["status"] != "passed"


def test_next_text_is_one_line_without_prefix(t):
    nxt = make.next_text(derive(t))
    assert "\n" not in nxt and not nxt.startswith("Next:")
    assert make.next_text({"waiting": None})


def test_approval_of_other_takes_does_not_pass_g3(t, monkeypatch):
    write_quote(t)
    monkeypatch.setattr(cli, "_latest_job", lambda rec, kind, tg, **k: {"job_id": "narr-1"})
    monkeypatch.setattr(cli, "_approved_voice", lambda rec, root, tg: {"job_id": "narr-1", "ok": False})
    st = derive(t)
    assert st["stage"] == "voice_listen" and st["gates"]["G3"]["status"] == "waiting"
