"""runpod_jobs: the Runpod job adapter, offline. The transport is always injected (a scripted fake); no test opens a
socket. Every figure here (prices, balances) is made up. Nothing is dispatched to a GPU."""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from eav import cli
from eav import provider_spend as ps
from eav import runpod_jobs as rj

SOFTWARE = Path(__file__).resolve().parents[1]
POLICY = SOFTWARE.parent / "references" / "provider-spend-policy.json"
T0 = datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc)
FIGURE = 7.77123            # a made-up balance; it must never be found in any artefact
TOKEN = "Bearer abcdefghijklmnop1234"


def make_spec(now, **over):
    spec = {"schema": rj.SPEC_SCHEMA, "job_id": "job-one", "title": "test job", "gpu_type_id": "TEST GPU 24GB",
            "policy_model": "L4", "gpu_count": 1, "image": "example/image:1", "command": "python run.py",
            "env": {"MODE": "test"}, "container_disk_gb": 20, "volume_gb": 0, "max_minutes": 30, "cap_usd": "2",
            "price": {"usd_per_hour": "0.44", "storage_usd_per_gb_month": "0.10",
                      "read_at": (now - timedelta(hours=1)).isoformat(), "source": "made-up test price"}}
    spec.update(over)
    return spec


class Clock:
    def __init__(self, t=T0):
        self.t = t

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += timedelta(seconds=s)


class Fake(rj.Transport):
    def __init__(self, balance=FIGURE):
        self.calls, self.pods, self.balance = [], [], balance
        self.create_mode, self.terminate_works, self.on_create = "ok", True, None
        self.create_error = "timed out"

    def names(self):
        return [n for n, _ in self.calls]

    def post(self, query, variables=None):
        name = next(k for k, v in rj._QUERIES.items() if v == query)
        self.calls.append((name, variables))
        if name == "balance":
            return {"data": {"myself": {"clientBalance": self.balance}}}
        if name == "pods":
            return {"data": {"myself": {"pods": [dict(p) for p in self.pods]}}}
        if name == "create":
            if self.on_create:
                self.on_create(variables)
            pod = {"id": f"pod-{len(self.names())}", "name": variables["input"]["name"], "desiredStatus": "RUNNING"}
            if self.create_mode == "ok":
                self.pods.append(pod)
                return {"data": {"podFindAndDeployOnDemand": pod}}
            if self.create_mode == "timeout":
                raise rj.TransportError(self.create_error)
            if self.create_mode == "timeout_created":
                self.pods.append(pod)
                raise rj.TransportError(self.create_error)
            if self.create_mode == "http500":
                raise rj.TransportError("HTTP 500", 500)
            if self.create_mode == "crash":
                raise KeyboardInterrupt("process died mid-call")
            return {"errors": [{"message": "no capacity"}]}
        if name == "terminate":
            if self.terminate_works:
                self.pods = [p for p in self.pods if p["id"] != variables["input"]["podId"]]
            return {"data": {"podTerminate": None}}
        raise AssertionError(name)


class Env:
    def __init__(self, tmp, now=T0):
        self.tmp, self.now = tmp, now
        self.ledger = tmp / "spend" / "provider-ledger.jsonl"
        self.ledger.parent.mkdir()
        self.state_dir = tmp / "jobs"
        self.readiness = self.ledger.parent / "runpod-readiness.json"
        self.readiness.write_text(json.dumps({
            "schema": "eav.provider-readiness/1", "provider": "runpod", "runtime": "test",
            "checks": [{"check": "balance_read", "ok": True, "http_status": 200, "balance": "read",
                        "date": "2026-12-17"}]}), encoding="utf-8")
        self.policy = ps.load_policy(POLICY)
        r = ps.record_month(self.ledger, self.policy, provider="runpod", project="earnalism",
                            month=now.strftime("%Y-%m"), baseline_usd="0", read_at="2026-12-17", source="test", now=now)
        assert r["ok"], r
        self.spec = make_spec(now)
        self.auth = self.write_auth()
        self.clock, self.lines, self.done_after = Clock(now), [], 2

    def write_auth(self, **over):
        doc = {"schema": rj.AUTH_SCHEMA, "job_id": "job-one", "cap_usd": "2", "owner_words": "yes, run job-one",
               "date": "2026-12-17"}
        doc.update(over)
        p = self.tmp / "auth.json"
        p.write_text(json.dumps(doc), encoding="utf-8")
        return p

    def runner(self, fake, auth="default", is_done=None, poll_s=30):
        polls = {"n": 0}

        def done(job):
            polls["n"] += 1
            return polls["n"] >= self.done_after
        return rj.Runner(self.spec, ledger=self.ledger, policy=self.policy, readiness=self.readiness,
                         authorisation=self.auth if auth == "default" else auth, state_dir=self.state_dir,
                         transport=fake, is_done=is_done or done, sleep=self.clock.sleep, now=self.clock.now,
                         poll_s=poll_s, out=self.lines.append)

    def run(self, fake, live=True, **kw):
        return self.runner(fake, **kw).execute(live=live)

    def state(self):
        return json.loads(rj.state_path(self.state_dir, "job-one").read_text(encoding="utf-8"))

    def rows(self):
        return [json.loads(l) for l in self.ledger.read_text(encoding="utf-8").splitlines()] if self.ledger.exists() else []

    def runpod_rows(self):
        return [r for r in self.rows() if r["row"] != "month"]

    def text(self):
        return "\n".join(self.lines)


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(rj, "LIVE_ENABLED", True)        # this test file drives the life cycle against a fake only
    return Env(tmp_path)


# ---------------------------------------------------------------- plan
def test_worst_case_arithmetic_rounds_up_and_includes_storage_and_margin():
    p = rj.plan(make_spec(T0), T0)
    # (30 + 10 margin) min at 0.44/h = 0.29333.. -> 0.30; 20 GB at 0.10/GB-month for 40 min = 0.00185 -> 0.01
    assert p["billed_minutes_worst"] == 40 and p["compute_usd"] == "0.30" and p["storage_usd"] == "0.01"
    assert p["worst_case_usd"] == "0.30"
    p = rj.plan(make_spec(T0, gpu_count=2, max_minutes=60, volume_gb=100, cap_usd="10"), T0)
    assert p["worst_case_usd"] == "1.05"      # 0.44*2*70/60 = 1.02667; storage 120*0.1*70/43200 = 0.01944; sum 1.0461
    assert p["pod_name"] == "eav-job-job-one"


def test_worst_case_is_exact_decimal_ceiling():
    p = rj.plan(make_spec(T0, max_minutes=50, gpu_count=3, container_disk_gb=0,
                          price={**make_spec(T0)["price"], "usd_per_hour": "1.00"}, cap_usd="10"), T0)
    assert p["worst_case_usd"] == "3.00" and p["compute_usd"] == "3.00"


@pytest.mark.parametrize("over,needle", [
    ({"max_minutes": None}, "max_minutes"),
    ({"max_minutes": 181}, "hard ceiling"),
    ({"max_minutes": 0}, "max_minutes"),
    ({"cap_usd": "0.10"}, "above the per-job cap"),
    ({"command": f"curl -H 'Authorization: {TOKEN}' x"}, "secret pattern"),
    ({"env": {"HF_TOKEN": "x"}}, "looks like a key or token"),
    ({"env": {"API_KEY": "x"}}, "looks like a key or token"),
    ({"env": {"MODE": "sk-abcdefghijklmnopqrstuv"}}, "secret pattern"),
    ({"job_id": "Bad Id"}, "job_id"),
    ({"gpu_count": 0}, "gpu_count"),
])
def test_plan_refusals(over, needle):
    with pytest.raises(rj.Refused) as e:
        rj.plan(make_spec(T0, **over), T0)
    assert needle in str(e.value)


def test_plan_refuses_a_stale_or_future_or_float_price():
    old = make_spec(T0)
    old["price"]["read_at"] = (T0 - timedelta(hours=25)).isoformat()
    with pytest.raises(rj.Refused, match="read more than 24 h ago"):
        rj.plan(old, T0)
    fut = make_spec(T0)
    fut["price"]["read_at"] = (T0 + timedelta(hours=2)).isoformat()
    with pytest.raises(rj.Refused, match="future"):
        rj.plan(fut, T0)
    flt = make_spec(T0)
    flt["price"]["usd_per_hour"] = 0.44
    with pytest.raises(rj.Refused, match="decimal string"):
        rj.plan(flt, T0)
    with pytest.raises(rj.Refused, match="price"):
        rj.plan(make_spec(T0, price=None), T0)


def test_a_json_float_in_a_spec_file_is_refused(tmp_path):
    p = tmp_path / "s.json"
    p.write_text('{"cap_usd": 2.5}')
    with pytest.raises(rj.Refused, match="cannot be read"):
        rj.load_spec(p)


# ---------------------------------------------------------------- refusals in run
def test_dry_run_sends_and_writes_nothing(env):
    f = Fake()
    assert env.run(f, live=False) == 0
    assert f.calls == [] and not env.state_dir.exists() and env.runpod_rows() == []
    assert "dry run" in env.text()


def test_live_is_blocked_while_the_switch_is_false(env, monkeypatch):
    monkeypatch.setattr(rj, "LIVE_ENABLED", False)
    f = Fake()
    assert env.run(f) == 1 and f.calls == [] and "live dispatch is blocked in this build" in env.text()


def test_the_switch_is_false_in_this_build():
    assert rj.LIVE_ENABLED is False


def test_readiness_missing_refuses_before_any_call(env):
    env.readiness.unlink()
    f = Fake()
    assert env.run(f) == 1 and f.calls == [] and "readiness" in env.text() and env.runpod_rows() == []


@pytest.mark.parametrize("make,needle", [
    (lambda e: None, "no job authorisation record"),
    (lambda e: e.write_auth(job_id="job-two"), "another job id"),
    (lambda e: e.write_auth(cap_usd="0.20"), "smaller than the job's worst case"),
    (lambda e: e.write_auth(owner_words=""), "quoted words"),
])
def test_authorisation_refusals(env, make, needle):
    f = Fake()
    auth = make(env)
    assert env.run(f, auth=auth) == 1 and f.calls == [] and needle in env.text()


def test_balance_too_low_refuses_and_records_no_figure(env):
    f = Fake(balance=0.31337)
    assert env.run(f) == 1 and "does not cover" in env.text()
    assert "create" not in f.names() and env.runpod_rows() == []
    assert env.state()["covers_worst_case"] is False and "balance_read_at" in env.state()
    _no_figure(env, ["0.31337"])


def test_idle_check_refuses_when_the_account_has_a_foreign_pod(env):
    f = Fake()
    f.pods = [{"id": "other-pod", "name": "someone-else", "desiredStatus": "RUNNING"}]
    assert env.run(f) == 1 and "already has a pod" in env.text()
    assert "create" not in f.names() and env.runpod_rows() == []


def test_the_ledger_can_refuse_and_then_nothing_is_created(env):
    env.spec = make_spec(T0, cap_usd="200", max_minutes=180, gpu_count=2,
                         price={**make_spec(T0)["price"], "usd_per_hour": "10"})
    env.write_auth(cap_usd="1000")
    f = Fake(balance=1000)
    assert env.run(f) == 1 and "ledger refused" in env.text() and "create" not in f.names()


# ---------------------------------------------------------------- life cycle
def _no_figure(env, figures=(str(FIGURE), "7.77")):
    blobs = [env.text()] + [p.read_text(encoding="utf-8", errors="ignore") for p in env.tmp.rglob("*") if p.is_file()]
    for fig in figures:
        assert not any(fig in b for b in blobs), fig


def test_reservation_exists_when_create_arrives(env):
    seen = {}

    def check(variables):
        rows = env.runpod_rows()
        seen["rows"] = [r["row"] for r in rows]
        seen["state"] = env.state()["status"]
    f = Fake()
    f.on_create = check
    assert env.run(f) == 0
    assert seen == {"rows": ["reserve"], "state": "CREATE_DISPATCHED"}


def test_happy_path_settles_and_leaves_nothing_open(env, capsys):
    f = Fake()
    assert env.run(f) == 0
    st = env.state()
    assert st["status"] == "SETTLED" and st["stop_reason"] == "done" and st["pod_id"]
    assert st["settle"]["billed_usd"] is None and st["settle"]["reconciled"] is False
    assert f.names().count("create") == 1 and f.pods == []
    assert [r["row"] for r in env.runpod_rows()] == ["reserve", "settle"]
    s = ps.status(env.ledger, env.policy)["providers"]["runpod"]
    assert s["open"] == [] and s["unreconciled"] == ["job-one#1"]
    settle = env.runpod_rows()[-1]
    assert settle["outcome"] == "ok" and settle["billed_usd"] is None and settle["reconciled"] is False
    assert Decimal(settle["counted_usd"]) <= Decimal(env.runpod_rows()[0]["worst_case_usd"])
    assert f.names().index("balance") < f.names().index("create")
    _no_figure(env)
    assert FIGURE not in [v for _, vs in f.calls for v in (vs or {}).values()]
    assert str(FIGURE) not in capsys.readouterr().out


def test_a_finished_job_is_not_run_again(env):
    f = Fake()
    assert env.run(f) == 0
    f2 = Fake()
    assert env.run(f2) == 0 and f2.calls == [] and "already SETTLED" in env.text()


def test_deadline_terminates_and_settles(env):
    f = Fake()
    assert env.run(f, is_done=lambda job: False, poll_s=600) == 1
    st = env.state()
    assert st["stop_reason"] == "deadline" and st["status"] == "SETTLED" and f.pods == []
    assert f.names().count("create") == 1 and f.names().count("terminate") == 1
    counted = Decimal(env.runpod_rows()[-1]["counted_usd"])
    assert Decimal("0.22") <= counted <= Decimal(env.runpod_rows()[0]["worst_case_usd"])


def test_an_is_done_error_still_terminates_and_scrubs(env):
    def boom(job):
        raise RuntimeError(f"broke {TOKEN}")
    f = Fake()
    assert env.run(f, is_done=boom) == 1
    assert env.state()["stop_reason"] == "is_done_error" and f.pods == []
    assert "abcdefghijklmnop1234" not in json.dumps(env.state())


# ---------------------------------------------------------------- the ambiguous create
@pytest.mark.parametrize("mode", ["timeout", "http500"])
def test_create_timeout_keeps_the_reservation_and_never_recreates(env, mode):
    f = Fake()
    f.create_mode = mode
    assert env.run(f) == 2
    assert env.state()["status"] == "CREATE_AMBIGUOUS" and f.names().count("create") == 1
    assert [r["row"] for r in env.runpod_rows()] == ["reserve"]
    assert ps.status(env.ledger, env.policy)["providers"]["runpod"]["open"] == ["job-one#1"]
    f2 = Fake()                                          # the pod never existed: nothing to adopt, still no create
    assert env.run(f2) == 2
    assert "create" not in f2.names() and "0 pods are named" in env.text()
    assert [r["row"] for r in env.runpod_rows()] == ["reserve"]


def test_a_timeout_that_did_create_is_adopted_once_and_finishes(env):
    f = Fake()
    f.create_mode = "timeout_created"
    assert env.run(f) == 2
    f2 = Fake()
    f2.pods = f.pods
    assert env.run(f2) == 0
    assert "create" not in f2.names() and env.state()["adopted"] is True and env.state()["status"] == "SETTLED"
    assert f2.pods == []


def test_restart_after_a_crash_mid_create_adopts_exactly_one_pod(env):
    f = Fake()
    f.create_mode = "crash"
    with pytest.raises(KeyboardInterrupt):
        env.run(f)
    assert env.state()["status"] == "CREATE_DISPATCHED" and env.state()["pod_id"] is None
    f2 = Fake()
    f2.pods = [{"id": "pod-77", "name": "eav-job-job-one", "desiredStatus": "RUNNING"}]
    assert env.run(f2) == 0
    assert f2.names().count("create") == 0 and env.state()["pod_id"] == "pod-77"
    assert f2.names().count("balance") == 0                 # the resumed run does not re-reserve or re-check


def test_two_pods_with_the_job_name_keep_the_reservation_and_stop(env):
    f = Fake()
    f.create_mode = "crash"
    with pytest.raises(KeyboardInterrupt):
        env.run(f)
    f2 = Fake()
    f2.pods = [{"id": f"pod-{i}", "name": "eav-job-job-one"} for i in (1, 2)]
    assert env.run(f2) == 2 and "2 pods are named" in env.text() and "create" not in f2.names()
    assert [r["row"] for r in env.runpod_rows()] == ["reserve"]


def test_a_rejected_create_with_no_pod_releases_the_reservation(env):
    f = Fake()
    f.create_mode = "reject"
    assert env.run(f) == 1
    assert env.state()["status"] == "RELEASED" and [r["row"] for r in env.runpod_rows()] == ["reserve", "release"]


RACE_RUNNER = '''
import sys, os, time, json
sys.path.insert(0, sys.argv[1])
from datetime import datetime, timezone
from pathlib import Path
from eav import runpod_jobs as rj, provider_spend as ps
rj.LIVE_ENABLED = True
root, go = Path(sys.argv[2]), Path(sys.argv[3])
log = root / "calls.log"
class T(rj.Transport):
    pods = []
    def post(self, query, variables=None):
        name = next(k for k, v in rj._QUERIES.items() if v == query)
        if name == "balance":
            return {"data": {"myself": {"clientBalance": 50}}}
        if name == "pods":
            return {"data": {"myself": {"pods": list(self.pods)}}}
        if name == "create":
            with open(log, "a") as f: f.write("create\\n")
            time.sleep(1.5)
            self.pods.append({"id": "pod-race", "name": variables["input"]["name"], "desiredStatus": "RUNNING"})
            return {"data": {"podFindAndDeployOnDemand": {"id": "pod-race"}}}
        self.pods = []
        return {"data": {}}
while not go.exists():
    time.sleep(0.002)
spec = json.loads((root / "spec.json").read_text())
r = rj.Runner(spec, ledger=root / "spend" / "provider-ledger.jsonl", policy=ps.load_policy(sys.argv[4]),
              readiness=root / "spend" / "runpod-readiness.json", authorisation=root / "auth.json",
              state_dir=root / "jobs", transport=T(), is_done=lambda j: True, sleep=lambda s: None)
sys.exit(r.execute(live=True))
'''


def test_two_processes_racing_make_exactly_one_create_call(tmp_path):
    now = datetime.now(timezone.utc)
    e = Env(tmp_path, now=now)
    (tmp_path / "spec.json").write_text(json.dumps(make_spec(now)))
    go = tmp_path / "go"
    argv = [sys.executable, "-c", RACE_RUNNER, str(SOFTWARE), str(tmp_path), str(go), str(POLICY)]
    procs = [subprocess.Popen(argv, cwd=SOFTWARE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              env={**os.environ, "PYTHONPATH": str(SOFTWARE)}) for _ in range(2)]
    time.sleep(0.6)
    go.write_text("go")
    outs = [p.communicate(timeout=120)[0] for p in procs]
    assert sorted(p.returncode for p in procs) == [0, 1], outs
    assert (tmp_path / "calls.log").read_text().count("create") == 1
    assert any("another run holds this job's lock" in o for o in outs), outs
    assert [r["row"] for r in e.runpod_rows()] == ["reserve", "settle"]


# ---------------------------------------------------------------- termination and settling
def test_terminate_unconfirmed_keeps_the_reservation_and_exits_nonzero(env):
    f = Fake()
    f.terminate_works = False
    assert env.run(f) == 2
    st = env.state()
    assert st["status"] == "TERMINATE_UNCONFIRMED" and f.names().count("terminate") == rj.TERMINATE_RETRIES
    assert st["pod_id"] in env.text() and "Runpod console NOW" in env.text()
    assert [r["row"] for r in env.runpod_rows()] == ["reserve"]
    f2 = Fake()                                            # a later run terminates and settles
    f2.pods = f.pods
    assert env.run(f2) in (0, 1) and env.state()["status"] == "SETTLED"
    assert f2.names().count("create") == 0


def test_a_missing_cost_input_keeps_the_full_reservation(env, monkeypatch):
    monkeypatch.setattr(rj.Runner, "cost", lambda self, p: None)
    f = Fake()
    assert env.run(f) == 2
    st = env.state()
    assert st["status"] == "SETTLED_UNKNOWN"
    settle, reserve = env.runpod_rows()[-1], env.runpod_rows()[0]
    assert settle["outcome"] == "unknown" and settle["counted_usd"] == reserve["worst_case_usd"]
    assert settle["billed_usd"] is None and settle["reconciled"] is False


def test_cost_is_none_when_a_timestamp_is_missing_and_rounds_up_to_the_minute(env):
    r = env.runner(Fake())
    r.st = {"create_dispatched_at": T0.isoformat()}
    assert r.cost({}) is None
    r.st = {"create_dispatched_at": T0.isoformat(), "terminated_confirmed_at": (T0 + timedelta(seconds=61)).isoformat()}
    assert r.cost({}) == Decimal("0.02")                   # 61 s is 2 billed minutes: 0.0148 rounds up to 0.02


# ---------------------------------------------------------------- secrets and errors
def test_a_secret_in_a_transport_error_is_scrubbed_everywhere(env):
    f = Fake()
    f.create_mode, f.create_error = "timeout", f"connection reset {TOKEN}"
    assert env.run(f) == 2
    assert "abcdefghijklmnop1234" not in env.text()
    assert all("abcdefghijklmnop1234" not in p.read_text(encoding="utf-8", errors="ignore")
               for p in env.tmp.rglob("*") if p.is_file())
    assert "[redacted]" in json.dumps(env.state())


def test_scrub_function():
    assert "abcdefghijklmnop1234" not in rj.scrub(f"x {TOKEN} y")
    assert "sk-abcdefghijklmnopqrst" not in rj.scrub("sk-abcdefghijklmnopqrst")


def test_the_live_transport_sends_only_the_placeholder_bearer():
    import inspect
    src = inspect.getsource(rj.LiveTransport)
    assert "Bearer placeholder" in src and "environ" not in src and "getenv" not in src


# ---------------------------------------------------------------- CLI and status
def _cli(capsys, *argv):
    code = cli.main(["runpod-job", *map(str, argv)])
    return code, capsys.readouterr().out


def test_cli_plan_prints_and_refuses(tmp_path, capsys):
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(make_spec(datetime.now(timezone.utc))))
    code, out = _cli(capsys, "plan", "--spec", spec)
    assert code == 0 and "worst case US$0.30" in out
    spec.write_text(json.dumps(make_spec(datetime.now(timezone.utc), max_minutes=500)))
    code, out = _cli(capsys, "plan", "--spec", spec)
    assert code == 1 and "hard ceiling" in out


def test_cli_run_live_is_blocked_in_this_build(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(rj.Transport, "post", lambda *a, **k: pytest.fail("a transport call was made"))
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(make_spec(datetime.now(timezone.utc))))
    code, out = _cli(capsys, "run", "--spec", spec, "--live", "--ledger", tmp_path / "l.jsonl",
                     "--state-dir", tmp_path / "jobs")
    assert code == 1 and "live dispatch is blocked in this build" in out
    assert not (tmp_path / "jobs").exists()


def test_status_makes_no_transport_call(env, monkeypatch, capsys):
    f = Fake()
    assert env.run(f) == 0
    monkeypatch.setattr(rj.Transport, "post", lambda *a, **k: pytest.fail("a transport call was made"))
    code, out = _cli(capsys, "status", "--job-id", "job-one", "--ledger", env.ledger, "--state-dir", env.state_dir)
    assert code == 0 and "SETTLED" in out and "ledger runpod" in out
    code, out = _cli(capsys, "status", "--job-id", "never-run", "--ledger", env.ledger, "--state-dir", env.state_dir)
    assert code == 0 and "never run" in out
