"""eav make: derive reads stages and gates from the record only; one ranked next step. No network, no spend."""
import json
import os
from datetime import datetime, timezone
from unittest import mock

import pytest

from eav import cli, make, makestate, orchestrate
from eav.orchestrate import COMPUTE, OPERATOR, OWNER, REVIEWER, Step
from eav.record import Record

from tests._makeharness import Actors, Harness, StubRunner, confirm_inputs, fixture_roster, no_network  # noqa: F401  (no_network: the fixture)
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
    st = derive(t)   # P3: the owner's three input steps come first, then the quote
    assert st["stage"] == "quote" and st["gates"]["G2"]["status"] == "open" and st["waiting"]["gate"] is None
    assert st["waiting"]["input"] == "treatment" and st["waiting"]["on"] == "nobody"   # make writes the proposal
    confirm_inputs(t.root, ["en"])
    with fixture_roster():
        st = derive(t)
    assert st["stage"] == "quote" and st["gates"]["G2"]["status"] == "waiting"
    assert st["gates"]["G1"]["status"] == "passed" and st["gates"]["G1"]["evidence"]["stage"] == "init"
    nxt = make.next_text(st)
    assert "make-quote --root" in nxt and "--record" in nxt and "\n" not in nxt
    assert st["waiting"]["on"] == "owner" and st["waiting"]["gate"] == "G2" and "input" not in st["waiting"]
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


def test_imported_unapproved_narration_waits_g3_review(t, monkeypatch):
    write_quote(t)
    monkeypatch.setattr(cli, "_latest_job", lambda rec, kind, tg, **k: {"job_id": "narr-1"})
    monkeypatch.setattr(cli, "_approved_voice", lambda rec, root, tg: None)
    st = derive(t)
    assert st["stage"] == "voice_listen" and st["gates"]["G3"]["status"] == "waiting"
    assert st["waiting"]["on"] == "reviewer" and st["waiting"]["gate"] == "G3"
    assert "narr-1" in make.next_text(st) and "no person is asked" in make.next_text(st)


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
    assert st["gates"]["G2"]["status"] == "open" and st["gates"]["G3"]["status"] == "open"   # the treatment wait first
    assert st["stage"] == "quote" and st["waiting"]["input"] == "treatment"
    confirm_inputs(t.root, ["en"])
    with fixture_roster():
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
    assert out["state"]["waiting"]["on"] == "reviewer" and out["state"]["waiting"]["gate"] is None
    assert out["state"]["waiting"]["input"] == "treatment"   # P3: the inputs are confirmed (by review), then the quote (G2)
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
    after = Step(t.sids[0], "stills_pick", OWNER, "pick the stills", None, None)
    ran = []   # the step is the next one until a runner has run it, then the scene waits on the owner
    monkeypatch.setattr(orchestrate, "scan", lambda *a, **k: [Step(**vars(after if ran else step))])
    seen, real = [], orchestrate.run

    def spy(*a, **k):
        seen.append(1)
        return real(*a, **k)
    monkeypatch.setattr(orchestrate, "run", spy)
    monkeypatch.setattr(make, "_refresh_quote", lambda *a, **k: None)   # the planted quote stands for the owner's
    t.rec().event("orchestrate", "step_started", {"run_id": "dead", "scene": t.sids[0], "state": "timing", "argv": argv})
    r = FakeRunner()
    inner = r.__call__

    def runner(a):
        ran.append(a)
        return inner(a)
    out = make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=runner, now=lambda: NOW)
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
        assert out["orchestrate"] is None and out["state"]["waiting"]["input"] == "treatment"
    assert not [e for e in Record.load(root).data["events"] if e["stage"] == "make" and e["result"] == "stage_started"
                and e["detail"]["stage"] not in ("init", "plan") and e["detail"]["argv"][0] != "propose"]


# ------------------------------------------------------------------------------------------------ Task 7: the dry-run harness
import ast  # noqa: E402
import socket  # noqa: E402
import subprocess  # noqa: E402
import urllib.request  # noqa: E402

REPO_AV = Path(__file__).resolve().parents[4] / "production" / "audiovisual"


@pytest.fixture
def h(tmp_path):
    return Harness(tmp_path)


def _tree(root):
    root = Path(root)
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()} \
        if root.is_dir() else {}


def test_real_mode_refuses_stub_runner(h):
    before = _tree(h.d)
    with pytest.raises(ValueError, match="stub runner"):
        make.run(h.root, h.source, ["en"], rates_path=h.rates, runner=StubRunner(h), mode="real")
    assert _tree(h.d) == before   # nothing written, no lock file


def test_real_mode_refuses_dry_root(h):
    assert (h.root / make.DRY_SENTINEL).is_file()
    before = _tree(h.d)
    with pytest.raises(ValueError, match="dry-run root"):
        make.run(h.root, h.source, ["en"], rates_path=h.rates, runner=lambda argv: (0, ""), mode="real")
    assert _tree(h.d) == before


test_real_mode_refuses_dry_run_root = test_real_mode_refuses_dry_root


def test_real_mode_refuses_stub_events(tmp_path):
    t = Title(tmp_path)
    t.rec().event("import", "accepted", {"job_id": "x", "stub": True})
    with pytest.raises(ValueError, match=r"import/accepted.*stub"):
        make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=lambda argv: (0, ""), mode="real")


def test_real_mode_still_runs_on_a_root_with_no_stub(tmp_path):
    src, root, rates = fresh(tmp_path)
    assert go(root, src, rates)["exit"] == 0


def test_dry_run_refuses_real_runner(h):
    before = _tree(h.d)
    with pytest.raises(ValueError, match="real provider or subprocess runner"):
        make.run(h.root, h.source, ["en"], rates_path=h.rates, runner=orchestrate.subprocess_runner, mode="dry_run")
    with pytest.raises(ValueError, match="real provider or subprocess runner"):
        make.run(h.root, h.source, ["en"], rates_path=h.rates, runner=lambda argv: (0, ""), mode="dry_run")
    assert _tree(h.d) == before


def test_dry_run_refuses_root_without_the_marker(tmp_path):
    t = Title(tmp_path)
    with pytest.raises(ValueError, match="no make/DRY_RUN marker"):
        make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=StubRunner(), mode="dry_run")


def test_dry_run_refuses_root_with_real_record(tmp_path):
    t = Title(tmp_path)   # a record made by a real init, then a marker dropped on it
    (t.root / "make").mkdir(exist_ok=True)
    (t.root / make.DRY_SENTINEL).write_text(json.dumps({"created_at": datetime.now(timezone.utc).isoformat()}))
    before = _tree(t.root)
    with pytest.raises(ValueError, match="predates the dry-run marker"):
        make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=StubRunner(), mode="dry_run")
    assert _tree(t.root) == before
    (t.root / make.DRY_SENTINEL).write_text("{}")   # a marker with no creation time cannot vouch for a record either
    with pytest.raises(ValueError, match="predates the dry-run marker"):
        make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=StubRunner(), mode="dry_run")


def test_dry_mode_refuses_production_paths(h):
    h.step()   # a dry root with a record
    real = REPO_AV / "allowance-ledger.json"
    watched = {p: p.read_bytes() for p in (real, REPO_AV / "elevenlabs-ledger.json")}
    rec = json.loads((h.root / "record.json").read_text())
    rec["ledger"] = os.path.relpath(real, h.root)   # the record now pins this repository's real ledger
    (h.root / "record.json").write_text(json.dumps(rec))
    with pytest.raises(ValueError, match="inside .*production/audiovisual"):
        h.step()
    assert {p: p.read_bytes() for p in watched} == watched   # no byte of the real files changed


def test_dry_mode_refuses_a_root_inside_production(tmp_path):
    inside = REPO_AV / "dry-run-never-created"
    with pytest.raises(ValueError, match="inside .*production/audiovisual"):
        make.check_mode(inside, tmp_path / "rates.json", StubRunner(), "dry_run")
    assert not inside.exists()


def test_unknown_mode_is_refused(h):
    with pytest.raises(ValueError, match="mode must be"):
        make.check_mode(h.root, h.rates, StubRunner(), "stub")


def test_eav_never_imports_tests():
    eav = Path(make.__file__).parent
    for p in sorted(eav.glob("*.py")):
        src = p.read_text(encoding="utf-8")
        for bad in ("import tests", "from tests", "_makeharness", "StubRunner"):
            assert bad not in src, f"{p.name} mentions {bad}"
        for node in ast.walk(ast.parse(src)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not any(n == "tests" or n.startswith("tests.") for n in names), f"{p.name} imports {names}"


def test_cli_has_no_dry_run_flag(tmp_path, capsys):
    with pytest.raises(SystemExit):
        cli.main(["make", "x.json", "--root", str(tmp_path), "--mode", "dry"])
    assert "--mode" not in " ".join(make.__doc__.split()) and not hasattr(make, "MODES")


def test_network_guard_trips():
    with pytest.raises(AssertionError, match="network in a no-spend test"):
        socket.create_connection(("example.com", 443))
    with pytest.raises(AssertionError, match="network in a no-spend test"):
        urllib.request.urlopen("https://example.com")
    with pytest.raises(AssertionError, match="network in a no-spend test"):
        socket.socket().connect(("127.0.0.1", 9))
    for argv in (["modal", "run"], ["gh", "api", "x"], ["curl", "https://example.com"], ["git", "push"]):
        with pytest.raises(AssertionError, match="network in a no-spend test"):
            subprocess.run(argv)
    assert subprocess.run(["git", "--version"], capture_output=True).returncode == 0   # other programs still run


def test_stub_provider_never_reaches_network(h):
    with mock.patch.object(socket.socket, "connect", side_effect=AssertionError("socket")) as conn, \
            mock.patch.object(socket, "create_connection", side_effect=AssertionError("socket")) as cc, \
            mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("urlopen")) as uo:
        h.drive(until_gate="G3")
        job_id = h.providers.eleven(h)
        assert job_id is None   # the narration is already imported; the provider acts once
        h.providers.compute(h)
        h.runner(["qc", "--root", str(h.root)])   # a stub effect: its event, no process
        h.providers.compute(h)
        assert conn.call_count == cc.call_count == uo.call_count == 0
    assert any(e["detail"].get("stub") is True for e in Record.load(h.root).data["events"])


def test_harness_spends_nothing(h):
    watched = [REPO_AV / "allowance-ledger.json", REPO_AV / "elevenlabs-ledger.json"]
    before = {p: p.read_bytes() for p in watched}
    modal_before = _tree(REPO_AV / "modal-requests")
    rows = h.drive(until_gate="G3")
    assert rows[-1]["gate"] == "G3" and rows[-1]["waiting_on"] == "reviewer"
    assert {p: p.read_bytes() for p in watched} == before
    assert _tree(REPO_AV / "modal-requests") == modal_before
    led = json.loads(h.eleven_ledger.read_text())
    assert not [r for r in led["rows"] if r.get("status") == "generated" and (r.get("credits") or 0) > 0]
    assert not (h.root / "modal-requests").exists() or not list((h.root / "modal-requests").glob("*"))


def test_scripted_actors_act_only_when_the_test_scripts_them(h):
    row = h.drive(until_gate="G2")[-1]   # the scripted owner confirms the three P3 inputs on the way
    assert row["gate"] == "G2" and row["waiting_on"] == "owner"
    again = h.step()   # make alone never decides for the owner: still waiting, nothing decided
    assert again["gate"] == "G2"
    rec = Record.load(h.root)
    assert not [e for e in rec.data["events"] if (e["stage"], e["result"]) == make.QUOTE_EVENT]
    h.actors.owner("G2")
    assert h.step()["stage"] == "narration"


def test_harness_walks_to_g4_with_every_owner_wait_in_order(h):
    rows = h.drive(until_gate="G4")
    owner_waits = [r["gate"] for r in rows if r["waiting_on"] == "owner" and r["gate"]]   # (the input waits have none)
    assert owner_waits and set(owner_waits) == {"G2"}   # only the spend is the owner's; the narration is a reviewer's
    assert [r["waiting_on"] for r in rows if r["gate"] == "G3"] == ["reviewer"]
    assert rows[-1]["gate"] == "G4" and rows[-1]["waiting_on"] == "reviewer"
    assert all(set(r) == {"run", "stage", "gate", "waiting_on", "next"} for r in rows)
    assert makestate.load(h.root)["mode"] == "dry_run"
    events = Record.load(h.root).data["events"]
    assert all(e["detail"].get("stub") is True for e in events if e["stage"] in ("scene_voice", "import"))


# ------------------------------------------------------------------------------------------------ Task 8: idle rows
def idle(scene="f01s001"):
    return Step(scene, "scene_ready", "", f"Scene {scene} is cut and passed qc (film/{scene}.mp4); nobody waits on it.",
                None, None)


def test_is_idle_is_exactly_an_argv_less_step_nobody_waits_on():
    assert make.is_idle(idle())
    assert not make.is_idle(Step("a", "timing", "", "t", ["scene-timing"], None))
    for on in (OWNER, OPERATOR, COMPUTE, REVIEWER, "root"):
        assert not make.is_idle(Step("a", "x", on, "t", None, None))
    assert not make.is_idle(Step("a", "error", "", "boom", None, None))
    assert not make.is_idle(Step(None, "cap", "", "cap", None, None))


def test_idle_step_never_outranks_a_wait():
    own = Step("b", "stills_pick", OWNER, "pick", None, None)
    oper = Step("c", "voice", OPERATOR, "write the spec", None, None)
    run_ = Step("d", "timing", "", "timing", ["scene-timing"], None)
    err = Step("e", "error", OPERATOR, "boom", None, None)
    assert make.pick_next([idle(), oper, own]) is own
    assert make.pick_next([idle(), oper]) is oper
    assert make.pick_next([idle(), run_]) is run_
    assert make.pick_next([idle(), err]) is err
    assert make.pick_next([idle("a"), idle("b")]).scene == "a"   # only idle steps left: the first, in plan order
    assert make.pick_next([idle(), Step("e", "accepted", "", "ok", None, None)]).state == "scene_ready"


def test_owner_wait_beside_idle_steps_is_kept(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)
    steps = [idle("f01s001"), idle("f01s002"), idle("f01s003"),
             Step(None, "episodes_approve", OWNER, "film-01: the owner watches the whole film", None, None)]
    with mock.patch.object(orchestrate, "scan", return_value=steps):
        st = derive(t)
    assert st["gates"]["G5"]["status"] == "waiting"
    assert st["waiting"]["on"] == "owner" and st["waiting"]["gate"] == "G5" and st["stage"] == "watch"


def _mk(t, **kw):
    return make.run(t.root, t.d / f"{t.slug}.json", ["en"], rates_path=t.rates, runner=FakeRunner(), now=lambda: NOW, **kw)


def _counting(results, monkeypatch=None):
    """A fake orchestrate.run answering from `results` (a list of `ran` lists; the last one repeats) and counting calls.
    With `monkeypatch`, scan advances after each hand-over (a new runnable step each time), as a real title does."""
    calls = []
    if monkeypatch is not None:
        monkeypatch.setattr(orchestrate, "scan", lambda *a, **k: [
            Step("s1", "timing", "", f"timing {len(calls)}", ["scene-timing", "--n", str(len(calls))], None)])

    def fake(*a, **k):
        calls.append(1)
        ran = results[min(len(calls), len(results)) - 1]
        return {"ran": ran, "waiting": [], "cap": False, "summary": "s", "colab_prompt": None, "steps": [],
                "colab_reserved": False}
    return calls, mock.patch.object(orchestrate, "run", side_effect=fake)


def test_only_idle_steps_is_a_stall_diagnostic(t, monkeypatch):
    write_quote(t)
    approved_voice(monkeypatch)
    t.config()
    monkeypatch.setattr(make, "_refresh_quote", lambda *a, **k: None)
    steps = [idle("f01s001"), idle("f01s002")]
    monkeypatch.setattr(orchestrate, "scan", lambda *a, **k: steps)
    res = {"ran": [], "waiting": [], "cap": False, "summary": "s", "colab_prompt": None, "steps": steps,
           "colab_reserved": False}
    with mock.patch.object(orchestrate, "run", side_effect=lambda *a, **k: dict(res)):
        out = _mk(t)
    w = out["state"]["waiting"]
    assert w["on"] == "operator" and out["exit"] == 0
    assert "report this" in w["next"] and "f01s001" in w["next"] and "f01s002" in w["next"]
    assert "run make" not in w["next"].lower() and " make " not in w["next"] and "nobody waits on it" not in w["next"]
    assert f"status --root {t.root}" in w["next"]


def test_handover_loops_until_orchestrate_has_nothing_to_run(t, monkeypatch):
    _film_ready(t, monkeypatch)
    calls, patch = _counting([[["job"]], [["film"]], []], monkeypatch)
    with patch:
        out = _mk(t)
    assert len(calls) == 3
    assert out["orchestrate"]["ran"] == [["job"], ["film"]]
    assert "again" not in out["state"]["waiting"]["next"] and out["state"]["waiting"]["on"] == "operator"


def test_handover_stops_when_orchestrate_ran_nothing(t, monkeypatch):
    _film_ready(t, monkeypatch)
    calls, patch = _counting([[]], monkeypatch)
    with patch:
        _mk(t)
    assert len(calls) == 1


def test_handover_counts_against_max_steps(t, monkeypatch):
    _film_ready(t, monkeypatch)
    calls, patch = _counting([[["job"]]], monkeypatch)   # always runs something: only the budget ends it
    with patch:
        out = _mk(t)
    assert len(calls) == make.MAX_STEPS
    w = out["state"]["waiting"]
    assert w["on"] == "operator" and f"stopped after {make.MAX_STEPS} stages" in w["next"]


def test_handover_stops_at_a_real_wait_between_calls(t, monkeypatch):
    """After a hand-over that ran something, a real owner wait ends the loop: the next scan shows it."""
    _film_ready(t, monkeypatch)
    pick = Step("s1", "stills_pick", OWNER, "pick the stills of s1", None, None)
    calls, patch = _counting([[["job"]]], monkeypatch)
    monkeypatch.setattr(orchestrate, "scan", lambda *a, **k: [Step(
        "s1", "timing", "", "t", ["scene-timing", "--n", str(len(calls))], None)] if len(calls) < 2 else [idle("a"), pick])
    with patch:
        out = _mk(t)
    assert out["state"]["waiting"]["on"] == "owner" and "pick the stills" in out["state"]["waiting"]["next"]
    assert len(calls) == 2


def test_no_progress_guard_stops_a_spinning_handover(t, monkeypatch):
    """orchestrate runs the same thing twice and the very same step is still next: stop, report it, never spin."""
    _film_ready(t, monkeypatch)   # the scan never moves
    calls, patch = _counting([[["job"]]])
    with patch:
        out = _mk(t)
    w = out["state"]["waiting"]
    assert len(calls) == 2 and w["on"] == "operator" and "report this" in w["next"] and "did not change" in w["next"]
