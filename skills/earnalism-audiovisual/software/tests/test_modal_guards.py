"""The guards of the retired HTTPS Modal route, ported to the one workflow route (modal_run.py,
modal_requests.py, .github/workflows/modal-jobs.yml; owner decision of 29 Nov 2026):

- one shared monthly cap, modal_month_cap_usd of rates.json (US$42.50), and the per-title cap,
  modal_title_cap_usd (US$6), both read from rates.json and fail closed;
- fail-closed spend: the owner's latest bill (modal-reconcile) + what settled after it + every open
  forecast; an unreadable bills file refuses;
- run-once: a done or running request is never run again, and a lost status never resubmits;
- the re-run guard (settled, imported or collected job ids) and the -r1-means-a-fix rule;
- the ledger lock around every reserve, settle and mark."""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from eav import budget, cli, modal_requests, modal_run
from tests import test_modal_requests as _requests   # module import: its TestCases are not re-collected here
from tests.test_modal_run import fake_runner, run

REPO, WORKFLOW = _requests.REPO, _requests.WORKFLOW
CAPS = {"month": 30.0, "title": 6.0}   # the test fixture's rates.json (tests/test_modal_run.py)


class SharedCapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ledger.json"
        self.ledger = budget.Ledger(self.path)

    def test_the_caps_come_from_rates_json_and_fail_closed(self):
        rates = json.loads((REPO / "production" / "audiovisual" / "rates.json").read_text(encoding="utf-8"))
        known = budget.known_title_slugs(REPO / "production" / "audiovisual")
        # the configured caps, whatever rates.json holds (US$100000 each since the owner's 9 Dec 2026 "Consider no
        # cap on modal.", bfd3dc2); apad carries no override
        self.assertNotIn("apad", rates.get("modal_title_cap_usd_overrides", {}))
        month, title = float(rates["modal_month_cap_usd"]), float(rates["modal_title_cap_usd"])
        self.assertEqual(budget.modal_caps(rates, "apad", known), {"month": month, "title": title})
        self.assertEqual(budget.modal_title_cap(rates, "apad", known), title)
        good = {"modal_month_cap_usd": 42.5, "modal_title_cap_usd": 6}
        for bad in ({}, {"modal_month_cap_usd": 42.5}, {"modal_title_cap_usd": 6},
                    {**good, "modal_month_cap_usd": 0}, {**good, "modal_month_cap_usd": -1},
                    {**good, "modal_month_cap_usd": "42.5"}, {**good, "modal_month_cap_usd": True},
                    {**good, "modal_month_cap_usd": budget.MODAL_APPROVED_CEILING_USD + 0.01}, {**good, "modal_month_cap_usd": math.nan},
                    {**good, "modal_title_cap_usd": 0}, {**good, "modal_title_cap_usd": None},
                    {**good, "modal_title_cap_usd": 50.0}, None):   # a title cap above the month cap
            with self.assertRaises(ValueError, msg=bad):
                budget.modal_caps(bad, "t")
        self.assertFalse(hasattr(budget, "MODAL_MONTH_CAP_USD"))   # no second, hard-coded cap
        self.assertFalse(hasattr(budget, "MODAL_TITLE_CAP_USD"))
        with self.assertRaises(TypeError):   # a cap check never runs on a default
            self.ledger.check_modal("2026-11", "t", 1.0)

    def test_month_spend_is_the_bill_plus_what_settled_after_it_plus_every_open_forecast(self):
        self.ledger.reserve("t", "2026-11", 1, "a")
        self.ledger.reserve("t", "2026-11", 1, "b")
        self.ledger.reserve("u", "2026-11", 1, "c")
        self.ledger.reserve("u", "2026-11", 1, "d")
        before = self.ledger.record_modal_spend("2026-11", "a", 2.0, 0.0, "pending", "x")
        self.ledger.finish_modal_spend(before, 1.5, 10.0, "ok")          # settled before the bill
        legacy = self.ledger.record_modal_spend("2026-11", "c", 0.7, 0.0, "pending", "x")
        self.ledger.finish_modal_spend(legacy, 0.7, 10.0, "failed")
        raw = json.loads(self.path.read_text())
        for rec in raw:
            for row in rec.get("rows", ()):
                if row["run_id"] == legacy:
                    row.pop("settled_at")                              # a row from before settled_at
        self.ledger._write(raw)
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 2.2)   # no bill: every estimate
        self.ledger.record_modal_bill("2026-11", 10.0, "owner")
        open_ = self.ledger.record_modal_spend("2026-11", "b", 3.0, 0.0, "pending", "y")   # open: forecast
        after = self.ledger.record_modal_spend("2026-11", "d", 1.0, 0.0, "pending", "z")
        self.ledger.finish_modal_spend(after, 0.4, 10.0, "failed")       # settled after the bill
        # 10 bill + 3 open + 0.4 settled after + 0.7 with no settled time (counted: conservative)
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 14.1)
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11", exclude_run_id=open_), 11.1)
        self.assertEqual(self.ledger.modal_spent("2026-12"), 0.0)
        self.ledger.bill_modal_run("d", 0.5, run_id=after)               # the actual replaces the estimate
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 14.2)
        with self.assertRaises(budget.BudgetExceeded) as cm:            # 14.2 + 15.9 > 30
            self.ledger.check_modal_month("2026-11", 15.9, cap=CAPS["month"])
        self.assertIn("30.00", str(cm.exception))
        self.ledger.check_modal_month("2026-11", 15.8, cap=CAPS["month"])

    def test_both_routes_share_one_month_figure(self):
        """A job submitted on the HTTPS route (its entry's "modal") and a workflow row add up."""
        self.ledger.reserve("t", "2026-11", 1, "h", route=budget.ROUTE_MODAL)
        self.ledger.mark_modal("h", "2026-11", 20.0, {}, cap=42.5)
        self.ledger.reserve("t", "2026-11", 1, "w")
        self.ledger.record_modal_spend("2026-11", "w", 20.0, 0.0, "pending", "x")
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 40.0)
        with self.assertRaises(budget.BudgetExceeded):   # the workflow check counts the HTTPS mark
            self.ledger.check_modal_month("2026-11", 3.0, cap=42.5)
        self.ledger.reserve("u", "2026-11", 1, "h2", route=budget.ROUTE_MODAL)
        with self.assertRaises(budget.BudgetExceeded):   # the HTTPS mark counts the workflow row
            self.ledger.mark_modal("h2", "2026-11", 3.0, {}, cap=42.5)
        # the title cap counts both too: 20 forecast on h + 20 pending on w for title t
        self.assertAlmostEqual(self.ledger.modal_title_usd("t"), 40.0)

    def test_an_unreadable_bills_file_refuses_every_cap_check(self):
        self.ledger.reserve("t", "2026-11", 1, "a")
        self.ledger.bills_path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.ledger.check_modal("2026-11", "t", 0.1, caps=CAPS)
        with self.assertRaises(ValueError):
            self.ledger.check_modal_month("2026-11", 0.1, cap=30.0)

    def test_archived_records_count_toward_the_caps_and_are_never_fixes(self):
        arch = "narration-film-01-r3~archived-colab-20261126"
        self.ledger.reserve("t", "2026-11", 1, arch)
        self.ledger.settle(arch, 1)
        self.ledger.record_modal_spend("2026-11", arch, 2.5, 1.0, "ok", "x")
        self.ledger.reserve("t", "2026-11", 1, "narration-film-01-r4")
        self.assertAlmostEqual(self.ledger.modal_title_usd("t"), 2.5)
        self.assertAlmostEqual(self.ledger.modal_spent("2026-11"), 2.5)
        with self.assertRaises(budget.BudgetExceeded):
            self.ledger.check_modal("2026-11", "t", 3.6, caps=CAPS)
        summary = budget.cost_summary(self.ledger._load(), "t")["kinds"]["narration"]
        self.assertEqual((summary["archived"], summary["fixes"]), (1, 0))

    def test_rows_record_when_they_settled(self):
        self.ledger.reserve("t", "2026-11", 1, "a")
        run_id = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "x")
        self.assertNotIn("settled_at", self.ledger.modal_rows(job_id="a")[0])
        self.ledger.finish_modal_spend(run_id, 0.5, 3.0, "ok")
        when = self.ledger.modal_rows(job_id="a")[0]["settled_at"]
        self.assertIsNotNone(budget._when(when))
        self.ledger.bill_modal_run("a", 0.4)   # billing keeps the time the run settled
        self.assertEqual(self.ledger.modal_rows(job_id="a")[0]["settled_at"], when)
        pend = self.ledger.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "y")
        self.ledger.bill_modal_run("a", 0.2, run_id=pend)   # an interrupted run settled from the bill
        self.assertIsNotNone(budget._when(self.ledger.modal_rows(job_id="a")[1]["settled_at"]))

    def test_the_ledger_lock_is_taken_around_every_reserve_settle_and_mark(self):
        taken = []
        real = budget.Ledger.locked

        def spy(self):
            taken.append(True)
            return real(self)

        ops = {
            "reserve": lambda l: l.reserve("t", "2026-11", 2, "a"),
            "move_to_modal": lambda l: l.move_to_modal("a", "at", 0),
            "record_modal_spend": lambda l: l.record_modal_spend("2026-11", "a", 1.0, 0.0, "pending", "x"),
            "move_modal_row": lambda l: l.move_modal_row("a#1", "2026-12"),
            "finish_modal_spend": lambda l: l.finish_modal_spend("a#1", 0.5, 1.0, "failed"),
            "bill_modal_run": lambda l: l.bill_modal_run("a", 0.4),
            "record_modal_spend 2": lambda l: l.record_modal_spend("2026-12", "a", 1.0, 0.0, "pending", "y"),
            "release_pending_modal": lambda l: l.release_pending_modal("a#2"),
            "undo_move_to_modal": lambda l: l.undo_move_to_modal("a"),
            "replay_job": lambda l: l.replay_job("a", json.loads(l.path.read_text())),
            "reserve modal": lambda l: l.reserve("t", "2026-11", 1, "h", route=budget.ROUTE_MODAL),
            "mark_modal": lambda l: l.mark_modal("h", "2026-11", 1.0, {}, cap=42.5),
            "unmark_modal": lambda l: l.unmark_modal("h"),
            "record_modal_bill": lambda l: l.record_modal_bill("2026-11", 1.0, "owner"),
            "settle": lambda l: l.settle("a", 0),
        }
        with mock.patch.object(budget.Ledger, "locked", spy):
            for name, op in ops.items():
                taken.clear()
                op(self.ledger)
                self.assertTrue(taken, f"{name} wrote the ledger without its lock")


class WorkflowGuardTests(unittest.TestCase):
    """The ported guards on the CLI paths the workflow runs (modal-request, modal-run --request)."""
    MONTH = _requests.ModalRequestTests.MONTH
    TITLES = _requests.ModalRequestTests.TITLES
    setUp = _requests.ModalRequestTests.setUp
    modal_patch, ledger_bytes = _requests.ModalRequestTests.modal_patch, _requests.ModalRequestTests.ledger_bytes
    rate, request, req = _requests.ModalRequestTests.rate, _requests.ModalRequestTests.request, _requests.ModalRequestTests.req
    set_status, rows = _requests.ModalRequestTests.set_status, _requests.ModalRequestTests.rows
    run_and_upload = _requests.ModalRequestTests.run_and_upload

    def rates_path(self):
        return self.titles / "rates.json"

    def set_rates(self, **values):
        rates = json.loads(self.rates_path().read_text())
        for k, v in values.items():
            if v is None:
                rates.pop(k, None)
            else:
                rates[k] = v
        self.rates_path().write_text(json.dumps(rates))

    def seed(self, usd, title_job=False):
        """Another job's finished spend this month (another title unless title_job)."""
        job = "seed-same-title" if title_job else "seed-other-title"
        self.ledger.reserve(self.slug if title_job else "other-title", self.MONTH, 0.1, job)
        self.ledger.record_modal_spend(self.MONTH, job, usd, 1.0, "ok", "t")

    # ---------------------------------------------------------------- caps from rates.json
    def test_request_without_valid_caps_in_rates_json_is_refused_and_nothing_is_written(self):
        before = self.ledger_bytes()
        for values in ({"modal_month_cap_usd": None}, {"modal_title_cap_usd": None},
                       {"modal_month_cap_usd": "lots", "modal_title_cap_usd": 6}):
            self.set_rates(modal_month_cap_usd=30.0, modal_title_cap_usd=6.0)
            self.set_rates(**values)
            code, out = self.request()
            self.assertEqual(code, 3, out)
            self.assertIn("Modal was not contacted", out)
            self.assertEqual(self.ledger_bytes(), before)
            self.assertFalse(self.req_path.exists())
        self.rates_path().unlink()
        code, out = self.request()
        self.assertEqual(code, 3, out)
        self.assertIn("rates.json", out)
        self.assertFalse(self.req_path.exists())

    def test_the_month_cap_is_read_from_rates_json_and_shared_by_every_title(self):
        self.set_rates(modal_month_cap_usd=10.0)
        self.seed(9.5)   # another title's spend
        with self.rate(0.6):
            code, out = self.request()
        self.assertEqual(code, 3, out)
        self.assertIn("month cap", out)
        self.assertIn("10.00", out)
        self.set_rates(modal_month_cap_usd=42.5)
        with self.rate(0.6):
            self.assertEqual(self.request()[0], 0)

    def test_the_title_cap_is_read_from_rates_json(self):
        self.set_rates(modal_title_cap_usd=2.0)
        self.seed(1.5, title_job=True)
        with self.rate(0.6):
            code, out = self.request()
        self.assertEqual(code, 3, out)
        self.assertIn("title cap 2.00", out)
        self.set_rates(modal_title_cap_usd=6.0)
        with self.rate(0.6):
            self.assertEqual(self.request()[0], 0)

    def test_an_owner_bill_replaces_the_estimates_it_covers(self):
        self.set_rates(modal_month_cap_usd=10.0)
        self.seed(9.5)
        with self.rate(0.6):
            self.assertEqual(self.request()[0], 3)
        code, out = run("modal-reconcile", "--root", self.root, "--usd", 2.0, "--month", self.MONTH)
        self.assertEqual(code, 0, out)   # the owner's bill covers the 9.5 estimate settled before it
        with self.rate(0.6):
            code, out = self.request()
        self.assertEqual(code, 0, out)
        self.assertAlmostEqual(self.ledger.modal_spent(self.MONTH), 2.6)   # bill + the open forecast

    def test_an_unreadable_bills_file_refuses_the_request_and_the_run(self):
        self.ledger.bills_path.write_text("[broken", encoding="utf-8")
        code, out = self.request()
        self.assertEqual(code, 3, out)
        self.assertIn("bills file", out)
        self.assertFalse(self.req_path.exists())
        self.ledger.bills_path.unlink()
        self.assertEqual(self.request()[0], 0)
        self.set_status("running")
        self.ledger.bills_path.write_text("[broken", encoding="utf-8")
        calls = []
        with mock.patch.object(modal_run, "run_modal", fake_runner(0.1, calls=calls)):
            code, out = run("modal-run", self.job_id, "--root", self.root, "--request",
                            "--download", self.d / "dl")
        self.assertEqual(code, 3, out)
        self.assertEqual(calls, [])                       # Modal was never contacted
        self.assertEqual(self.req()["status"], "refused")
        self.assertEqual(self.rows(), [])                 # its pending row was released

    def test_run_time_caps_come_from_the_checkout_rates_json(self):
        self.assertEqual(self.request()[0], 0)
        self.set_status("running")
        self.set_rates(modal_month_cap_usd=None)
        calls = []
        with mock.patch.object(modal_run, "run_modal", fake_runner(0.1, calls=calls)):
            code, out = run("modal-run", self.job_id, "--root", self.root, "--request",
                            "--download", self.d / "dl")
        self.assertEqual(code, 3, out)
        self.assertEqual(calls, [])
        self.assertEqual(self.req()["status"], "refused")

    # ---------------------------------------------------------------- run-once
    def test_a_done_or_running_request_is_never_run_again(self):
        self.assertEqual(self.run_and_upload()[0], 0)
        self.assertEqual(self.req()["status"], "done")
        code, out = self.request()
        self.assertEqual(code, 2, out)
        self.assertIn("already finished on Modal", out)
        calls = []
        with mock.patch.object(modal_run, "run_modal", fake_runner(0.1, calls=calls)):
            code, out = run("modal-run", self.job_id, "--root", self.root, "--request",
                            "--download", self.d / "dl")
        self.assertNotEqual(code, 0, out)
        self.assertEqual(calls, [])
        self.assertEqual(modal_requests.check(self.req_path, self.d)["status"], "done")  # the workflow skips it

    def test_a_running_request_is_never_requested_again(self):
        self.assertEqual(self.request()[0], 0)
        self.set_status("running")
        code, out = self.request()
        self.assertEqual(code, 2, out)
        self.assertIn("already has a running request", out)
        self.assertEqual(modal_requests.check(self.req_path, self.d)["status"], "running")

    def test_a_lost_status_never_resubmits_blindly(self):
        """Abandoning a running request whose result never came back: refused until the run is
        certainly over (the workflow's job timeout plus a margin after it was marked running), and
        its pending row stays counted at its forecast until the owner settles it from the bill."""
        self.assertEqual(self.request()[0], 0)
        data = self.req()
        data["status"] = "running"
        data["running_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.req_path.write_text(json.dumps(data))
        before = (self.req_path.read_bytes(), self.ledger_bytes())
        code, out = run("modal-request", self.job_id, "--root", self.root, "--abandon", "--reason", "lost")
        self.assertEqual(code, 2, out)
        self.assertIn("may still be running", out)
        self.assertEqual((self.req_path.read_bytes(), self.ledger_bytes()), before)
        self.assertEqual(modal_requests.ABANDON_AFTER_S, (300 + 30) * 60)
        old = datetime.now(timezone.utc) - timedelta(seconds=modal_requests.ABANDON_AFTER_S + 60)
        data["running_at"] = old.isoformat(timespec="seconds")
        self.req_path.write_text(json.dumps(data))
        worst = self.rows()
        code, out = run("modal-request", self.job_id, "--root", self.root, "--abandon", "--reason", "lost")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.req()["status"], "refused")
        self.assertEqual(self.rows(), worst)               # still pending at its worst case
        self.assertIn("modal-settle", out)
        self.assertTrue(self.ledger.is_modal_job(self.job_id))
        before = self.ledger_bytes()
        code, out = self.request()                         # no new request while that row is unsettled
        self.assertEqual(code, 2, out)
        self.assertIn(f"{self.job_id}#1", out)
        self.assertIn("modal-settle", out)
        self.assertEqual(self.ledger_bytes(), before)
        self.assertEqual(self.req()["status"], "refused")  # the abandoned request file is untouched
        code, out = run("modal-settle", self.job_id, "--root", self.root, "--usd", 0, "--run", f"{self.job_id}#1")
        self.assertEqual(code, 0, out)                     # the owner found no run of it on the dashboard
        self.assertEqual(self.request()[0], 0)             # then a new request, a new run id
        self.assertEqual(self.req()["pending_run_id"], f"{self.job_id}#2")
        self.assertAlmostEqual(self.ledger.modal_spent(self.MONTH), worst[0][1])

    def test_the_workflow_runs_one_workflow_and_at_most_three_requests_from_one_branch(self):
        # owner, 7 Dec 2026: up to three requests run at once (it was one); one workflow run at a time
        text = WORKFLOW.read_text(encoding="utf-8")
        import yaml
        wf = yaml.safe_load(text)
        self.assertEqual(wf["concurrency"], {"group": "modal-jobs", "cancel-in-progress": False})
        self.assertEqual(wf["jobs"]["run"]["strategy"]["max-parallel"], 3)
        branch = f"github.ref == 'refs/heads/{modal_requests.BRANCH}'"
        self.assertIn(branch, wf["jobs"]["list"]["if"])     # a run started from another branch does nothing
        self.assertIn('d.get("status") != "requested"', text)  # only requested ones are listed
        mark = next(s for s in wf["jobs"]["run"]["steps"] if s.get("id") == "start")
        self.assertIn("running_at", mark["run"])             # what --abandon waits on
        self.assertIn('"$(field status)" != requested', mark["run"])
        self.assertNotIn("workflow_dispatch", text)

    # ---------------------------------------------------------------- the re-run guard
    def test_a_job_settled_on_the_ledger_is_never_requested(self):
        self.ledger.settle(self.job_id, 0)
        before = self.ledger_bytes()
        code, out = self.request()
        self.assertEqual(code, 2, out)
        self.assertIn("already used", out)
        self.assertEqual(self.ledger_bytes(), before)
        self.assertFalse(self.req_path.exists())

    def test_a_job_collected_in_record_json_is_never_requested(self):
        rec = cli.Record.load(self.root)
        rec.event("job", "exchange_collected", {"job_id": self.job_id})
        code, out = self.request()
        self.assertEqual(code, 2, out)
        self.assertIn("collected", out)
        self.assertFalse(self.req_path.exists())

    def test_a_job_settled_meanwhile_is_refused_at_run_time(self):
        self.assertEqual(self.request()[0], 0)
        self.set_status("running")
        raw = json.loads(self.ledger_bytes())
        for e in raw:
            if e.get("job_id") == self.job_id:
                e["state"] = "settled"
        self.ledger._write(raw)
        calls = []
        with mock.patch.object(modal_run, "run_modal", fake_runner(0.1, calls=calls)):
            code, out = run("modal-run", self.job_id, "--root", self.root, "--request",
                            "--download", self.d / "dl")
        self.assertEqual(code, 2, out)
        self.assertEqual(calls, [])

    def test_the_fix_rule_applies_to_request_ids(self):
        with mock.patch.object(budget, "fix_lineage", lambda j: ("narration-x", 1)), \
                mock.patch.object(budget, "earlier_attempt", lambda j, ids: None):
            code, out = self.request()
        self.assertEqual(code, 2, out)
        self.assertIn(budget.FIRST_ATTEMPT_RULE, out)
        self.assertFalse(self.req_path.exists())


if __name__ == "__main__":
    unittest.main()
