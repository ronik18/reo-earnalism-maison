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


# ============================================================================================== make.run (Task 5)
import threading

from tests.test_orchestrate import FakeRunner, GATE_WORDS, RATES


class InProc(FakeRunner):
    """Records every argv and runs init/plan through the real in-process cli.main."""

    def __call__(self, argv):
        with self.lock:
            self.calls.append(list(argv))
        return run(*argv)


def fresh(tmp_path, slug="the-garden"):
    (tmp_path / ".git").mkdir(exist_ok=True)
    av = tmp_path / "production" / "audiovisual"
    av.mkdir(parents=True, exist_ok=True)
    (av / "rates.json").write_text(json.dumps(RATES), encoding="utf-8")
    src = tmp_path / f"{slug}.json"
    src.write_text(json.dumps({**SOURCE, "edition_id": f"e-{slug}"}), encoding="utf-8")
    return src, av / slug, av / "rates.json"


def go(root, src, rates, runner=None, **kw):
    return make.run(root, src, ["en"], rates_path=rates, runner=runner or InProc(), now=lambda: NOW, **kw)


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


from pathlib import Path  # noqa: E402


def test_fresh_run_inits_plans_and_stops_at_g2(tmp_path):
    src, root, rates = fresh(tmp_path)
    r = InProc()
    out = go(root, src, rates, r)
    assert [a[0] for a in out["ran"]] == ["init", "plan"] and out["ran"] == r.calls
    assert out["ran"][0][:2] == ["init", str(src)] and out["ran"][1] == ["plan", "--root", str(root)]
    assert out["exit"] == 0 and out["state"]["stage"] == "quote"
    assert out["state"]["waiting"]["on"] == "owner" and out["state"]["waiting"]["gate"] == "G2"
    assert (root / "make" / "quote.json").is_file() and makestate.load(root)["stage"] == "quote"
    assert out["state"]["stages"]["init"]["attempts"] == 1 and out["state"]["stages"]["init"]["status"] == "done"
    kinds = [e["result"] for e in Record.load(root).data["events"] if e["stage"] == "make"]
    assert kinds[0] == "run_started" and "stage_finished" in kinds and kinds[-1] == "run_finished"


def test_second_run_is_idempotent(tmp_path):
    src, root, rates = fresh(tmp_path)
    go(root, src, rates)
    first = makestate.load(root)
    r = InProc()
    out = go(root, src, rates, r)
    assert out["ran"] == [] and r.calls == []
    second = makestate.load(root)
    for d in (first, second):
        d.pop("run_id"), d.pop("updated_at")
    assert first == second and out["exit"] == 0


def _open_start(root, stage, argv, run_id):
    make.Journal(root).emit("stage_started", {"stage": stage, "argv": argv, "run_id": run_id})


def test_init_interrupted_once_is_rerun_once(tmp_path):
    src, root, rates = fresh(tmp_path)
    _open_start(root, "init", ["init", str(src), "--root", str(root)], "crash1")
    r = InProc()
    out = go(root, src, rates, r)
    assert [a[0] for a in r.calls] == ["init", "plan"] and out["exit"] == 0
    starts = [e for e in Record.load(root).data["events"] if e["result"] == "stage_started"
              and e["detail"]["stage"] == "init"]
    assert len(starts) == 2 and starts[1]["detail"]["rerun_of"] == "crash1"   # the replayed crash, then the rerun


def test_init_interrupted_twice_is_owner_error(tmp_path):
    src, root, rates = fresh(tmp_path)
    for rid in ("c1", "c2"):
        _open_start(root, "init", ["init", str(src), "--root", str(root)], rid)
    r = InProc()
    out = go(root, src, rates, r)
    assert r.calls == [] and out["exit"] == 2
    assert out["state"]["stage"] == "init" and out["state"]["stages"]["init"]["status"] == "error"
    assert out["state"]["waiting"]["on"] == "owner" and not (root / "record.json").exists()


def test_half_init_is_an_error_not_a_second_init(tmp_path):
    src, root, rates = fresh(tmp_path)
    root.mkdir(parents=True)
    Record.create(root, "the-garden", {"edition_id": "e-the-garden"})
    r = InProc()
    out = go(root, src, rates, r)
    assert r.calls == [] and out["exit"] == 2
    assert out["state"]["stages"]["init"]["status"] == "error" and str(root) in out["state"]["waiting"]["next"]


def test_orchestrate_crash_is_resumed_by_orchestrate_journal(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)
    t.config()
    argv = ["scene-timing", "--root", str(t.root), "--film", "1", "--scene", t.sids[0]]
    step = Step(t.sids[0], "timing", "", "timing", argv, None)
    monkeypatch.setattr(orchestrate, "scan", lambda *a, **k: [Step(**vars(step))])
    seen, real = [], orchestrate.run

    def spy(*a, **k):
        seen.append(1)
        return real(*a, **k)
    monkeypatch.setattr(orchestrate, "run", spy)
    monkeypatch.setattr(make, "_refresh_quote", lambda *a, **k: None)   # the planted quote stands for the owner's
    t.rec().event("orchestrate", "step_started", {"run_id": "dead", "scene": t.sids[0], "state": "timing", "argv": argv})
    r = FakeRunner()
    out = make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=r, now=lambda: NOW)
    assert seen == [1] and out["orchestrate"] is not None
    assert r.calls.count(argv) == 1   # orchestrate's own rule: the open step is rerun once, with the same argv
    started = [e["detail"] for e in t.rec().data["events"] if e["result"] == "step_started"]
    assert started[-1]["rerun_of"] == "dead"
    assert all(c[0] not in ("init", "plan") for c in r.calls)


def test_second_make_is_busy_and_writes_nothing(tmp_path):
    src, root, rates = fresh(tmp_path)
    go(root, src, rates)
    before = snapshot(root)
    held, release, ready = None, threading.Event(), threading.Event()

    def hold():
        with open(root / make.LOCK_NAME, "a") as f:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
            ready.set()
            release.wait(10)
    th = threading.Thread(target=hold)
    th.start()
    ready.wait(10)
    try:
        with pytest.raises(make.Busy):
            go(root, src, rates)
    finally:
        release.set()
        th.join()
    assert snapshot(root) == before


def test_make_while_orchestrate_runs_is_busy(t):
    import fcntl
    before = snapshot(t.root)
    with open(t.root / orchestrate.LOCK_NAME, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        r = InProc()
        out = make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=r, now=lambda: NOW)
        before = {k: v for k, v in before.items()}
    assert out["exit"] == 2 and out["state"]["waiting"]["on"] == "operator" and r.calls == []
    assert "orchestrate" in make.next_text(out["state"]) and "wait" in make.next_text(out["state"])
    assert makestate.load(t.root) is None   # nothing written by this run


def test_never_runs_a_gate_command(tmp_path):
    src, root, rates = fresh(tmp_path)
    r = InProc()
    go(root, src, rates, r)
    words = set(GATE_WORDS) | {"make-quote", "--record", "split-takes", "eleven", "modal-run", "bundle-film",
                               "episodes", "film-estimate", "--quote"}
    for argv in r.calls:
        assert argv[0] in make.MAKE_ALLOWED and not words & set(argv), argv


@pytest.mark.parametrize("argv", [["init", "--rec"], ["plan", "--by=x"], ["pick"], ["plan", "--accept-score"],
                                  ["make-quote", "--record"], ["init", "--quo", "x"], []])
def test_check_argv_refuses_prefixes(argv):
    with pytest.raises(ValueError):
        make.check_argv(argv)
    make.check_argv(["plan", "--root", "r"])


def test_check_argv_gates_the_runner(tmp_path):
    src, root, rates = fresh(tmp_path)
    r = InProc()
    with mock.patch.object(make, "_argv_for", return_value=("init", ["pick", "--root", str(root)])):
        out = go(root, src, rates, r)
    assert r.calls == [] and out["exit"] == 2


def _film_ready(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)
    t.config()
    monkeypatch.setattr(make, "_refresh_quote", lambda *a, **k: None)
    step = Step("s1", "timing", "", "timing", ["scene-timing", "--root", "R"], None)
    monkeypatch.setattr(orchestrate, "scan", lambda *a, **k: [step])


def _orch(t, **over):
    res = {"ran": [], "waiting": [], "cap": False, "summary": "s", "colab_prompt": None, "steps": [],
           "colab_reserved": False, **over}
    return mock.patch.object(orchestrate, "run", side_effect=lambda *a, **k: dict(res))


def test_cap_exit_from_orchestrate_is_exit_3(t, monkeypatch):
    _film_ready(t, monkeypatch)
    with _orch(t, cap=True):
        out = make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=FakeRunner(), now=lambda: NOW)
    assert out["exit"] == 3 and out["state"]["waiting"]["on"] == "owner"


def test_ledger_reminder_passed_through(t, monkeypatch):
    _film_ready(t, monkeypatch)
    with _orch(t, ran=[["job"]], colab_reserved=True):
        out = make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=FakeRunner(), now=lambda: NOW)
    assert out["orchestrate"]["colab_reserved"] is True and out["exit"] == 0


def test_owner_wait_is_not_advanced_by_make(tmp_path, monkeypatch):
    src, root, rates = fresh(tmp_path)
    monkeypatch.setattr(orchestrate, "run", lambda *a, **k: pytest.fail("make handed an owner wait to orchestrate"))
    for _ in range(2):
        out = go(root, src, rates)
        assert out["orchestrate"] is None and out["state"]["waiting"]["gate"] == "G2"
    assert not [e for e in Record.load(root).data["events"] if e["stage"] == "make" and e["result"] == "stage_started"
                and e["detail"]["stage"] not in ("init", "plan")]
