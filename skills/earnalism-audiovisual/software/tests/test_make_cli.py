"""eav make as the owner and the operator run it: exactly one Next line, exit codes, a read-only --quote."""
import json
import re

import pytest

from eav import cli, make, makestate, orchestrate
from eav.orchestrate import OPERATOR, OWNER
from tests.test_make import NOW, InProc, fresh, snapshot, src_file


def mk(src, root, rates, *extra, langs="en"):
    return ["make", str(src), "--root", str(root), "--langs", langs, "--rates", str(rates), *extra]


def call(capsys, argv):
    rc = cli.main(argv)
    return rc, capsys.readouterr().out


def next_lines(out):
    return [ln for ln in out.splitlines() if ln.startswith("Next:")]


def assert_one_next(out):
    lines = out.rstrip("\n").splitlines()
    assert sum(ln.startswith("Next:") for ln in lines) == 1 and lines[-1].startswith("Next:"), out


@pytest.fixture
def inproc(monkeypatch):
    r = InProc()
    monkeypatch.setattr(orchestrate, "subprocess_runner", r)
    return r


def _fabricated(t_root, src, status, on, code, orch=None):
    st = make.derive(t_root, src, ["en"], {}, NOW)
    make._hold(st, "film", status, on, "a cap stopped a step: the owner decides")
    return lambda *a, **k: {"state": st, "ran": [], "orchestrate": orch, "exit": code}


CASES = ["fresh", "g2_wait", "quote", "busy", "uncleared", "cap", "bad_rates"]


@pytest.mark.parametrize("case", CASES)
def test_exactly_one_next_line_on_every_path(case, tmp_path, capsys, inproc, monkeypatch):
    src, root, rates = fresh(tmp_path)
    want = 0
    argv = mk(src, root, rates)
    if case == "g2_wait":
        call(capsys, argv)
    elif case == "quote":
        call(capsys, argv)
        argv = mk(src, root, rates, "--quote")
    elif case == "busy":
        root.mkdir(parents=True)
        lock = make._lock(root)   # held for the call
        want = 2
    elif case == "uncleared":
        src = src_file(tmp_path, public_domain_evidence=False)
        argv = mk(src, root, rates)
        want = 2
    elif case == "cap":
        monkeypatch.setattr(make, "run", _fabricated(root, src, "waiting", OWNER, 3))
        want = 3
    elif case == "bad_rates":
        bad = tmp_path / "bad.json"
        bad.write_text("{not json")
        argv = mk(src, root, bad)
        want = 2
    rc, out = call(capsys, argv)
    assert rc == want, out
    assert_one_next(out)
    if case == "busy":
        assert not (root / "record.json").exists()


def test_done_state_prints_one_next_done(tmp_path, capsys, monkeypatch):
    src, root, rates = fresh(tmp_path)
    st = make.derive(root, src, ["en"], {}, NOW)
    make._hold(st, "publish", "done", "nobody", "done")
    monkeypatch.setattr(make, "run", lambda *a, **k: {"state": st, "ran": [], "orchestrate": None, "exit": 0})
    rc, out = call(capsys, mk(src, root, rates))
    assert rc == 0 and out.rstrip().splitlines()[-1] == "Next: done"
    assert_one_next(out)


def test_quote_runs_nothing(tmp_path, capsys, inproc):
    src, root, rates = fresh(tmp_path)
    cli.main(["init", "--pipeline", "legacy", str(src), "--root", str(root)])
    cli.main(["plan", "--root", str(root)])
    capsys.readouterr()
    before = snapshot(root)
    n = len(inproc.calls)
    rc, out = call(capsys, mk(src, root, rates, "--quote"))
    assert rc == 0 and inproc.calls == [] and n == 0
    new = set(snapshot(root)) - set(before)
    assert new == {"make/quote.json", "make/state.json"}
    changed = {k for k in before if snapshot(root)[k] != before[k]}
    assert changed == set()
    assert not (root / ".make.lock").exists() and not (root / ".orchestrate.lock").exists()
    assert_one_next(out)


def test_quote_before_plan_writes_nothing(tmp_path, capsys, inproc):
    src, root, rates = fresh(tmp_path)
    rc, out = call(capsys, mk(src, root, rates, "--quote"))
    assert rc == 0 and inproc.calls == [] and not root.exists()
    assert_one_next(out)


def test_quote_prints_credits_cu_usd_and_wall_time(tmp_path, capsys, inproc):
    src, root, rates = fresh(tmp_path)
    call(capsys, mk(src, root, rates))
    rc, out = call(capsys, mk(src, root, rates, "--quote"))
    lines = out.splitlines()
    for head, source in (("ElevenLabs credits", "eleven.MONTHLY_CREDITS"), ("Colab", "budget.MONTH_CAP"),
                         ("Modal", "modal_month_cap_usd"), ("Compute time", "cap source")):
        hit = [ln for ln in lines if ln.startswith(head)]
        assert len(hit) == 1 and source in hit[0], (head, out)


def test_next_is_owner_command_at_g2(tmp_path, capsys, inproc):
    src, root, rates = fresh(tmp_path)
    for extra in ((), ("--quote",)):
        rc, out = call(capsys, mk(src, root, rates, *extra))
        last = out.rstrip().splitlines()[-1]
        assert re.match(r"Next: .*no person is asked.*make-confirm --root .* --slot treatment\+style_pack --record --sha "
                        r"[0-9a-f]{64} --independent-review", last), last   # P3: the inputs, then G2's make-quote
        assert make.MAKE_REFUSED[-2:] == ("--record", "--quote")


def test_ledger_reminder_printed(tmp_path, capsys, monkeypatch):
    src, root, rates = fresh(tmp_path)
    orch = {"ran": [], "steps": [], "cap": False, "colab_reserved": True}
    monkeypatch.setattr(make, "run", _fabricated(root, src, "waiting", OPERATOR, 0, orch))
    rc, out = call(capsys, mk(src, root, rates))
    lines = out.splitlines()
    assert orchestrate.LEDGER_REMINDER in lines
    assert lines.index(orchestrate.LEDGER_REMINDER) < len(lines) - 1 and lines[-1].startswith("Next:")
    assert_one_next(out)


def test_status_lines_never_start_with_next(tmp_path, capsys, monkeypatch):
    src, root, rates = fresh(tmp_path)
    step = orchestrate.Step(scene="s1", state="x", text="Next: do it\nNext: again", waiting_on=OPERATOR, argv=None, job_id=None)
    orch = {"ran": [], "steps": [step], "cap": False, "colab_reserved": False}
    monkeypatch.setattr(make, "run", _fabricated(root, src, "waiting", OPERATOR, 0, orch))
    rc, out = call(capsys, mk(src, root, rates))
    assert_one_next(out)


def test_cli_has_no_dry_run_flag():
    with pytest.raises(SystemExit):
        cli._parser().parse_args(["make", "--root", "r", "--langs", "en", "--rates", "x", "--dry-run"])


def test_mode_is_stored_in_state(tmp_path, capsys, inproc):
    src, root, rates = fresh(tmp_path)
    call(capsys, mk(src, root, rates))
    assert makestate.load(root)["mode"] == "real"


def test_other_commands_keep_generic_next(tmp_path, capsys, inproc):
    src, root, rates = fresh(tmp_path)
    call(capsys, mk(src, root, rates))
    rc, out = call(capsys, ["status", "--root", str(root)])
    assert rc == 0 and len(next_lines(out)) == 1


def test_make_quote_prints_its_own_single_next(tmp_path, capsys, inproc):
    src, root, rates = fresh(tmp_path)
    call(capsys, mk(src, root, rates))
    rc, out = call(capsys, ["make-quote", "--root", str(root), "--rates", str(rates)])
    assert rc == 0
    assert_one_next(out)


def test_quote_while_make_runs_is_busy_and_writes_nothing(tmp_path, capsys, inproc):
    src, root, rates = fresh(tmp_path)
    cli.main(["init", "--pipeline", "legacy", str(src), "--root", str(root)])
    cli.main(["plan", "--root", str(root)])
    capsys.readouterr()
    lock = make._lock(root)   # held for the call
    before = snapshot(root)
    rc, out = call(capsys, mk(src, root, rates, "--quote"))
    assert rc == 2 and snapshot(root) == before
    assert_one_next(out)
    lock.close()
