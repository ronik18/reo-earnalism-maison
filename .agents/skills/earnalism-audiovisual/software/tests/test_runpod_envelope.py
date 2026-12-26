"""`eav modal-request --backend runpod` counts the pilot envelope (the shared provider ledger, provider runpod) itself:
reserve before the title ledger and the request file, settle at import, bill at modal-settle, release when the request
never reached RunPod, keep the worst case in every ambiguous case (references/runpod-route.md).

Offline: every test uses its own temporary provider ledger (EAV_PROVIDER_LEDGER); none reaches the real
docs/media-studio/spend/provider-ledger.jsonl (tests/conftest.py points the variable at an empty one for every test)."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from eav import cli, importer, modal_requests, modal_run, provider_spend as ps, runpod_run
from tests import test_modal_requests as _tmr
from tests.test_modal_run import run
from tests.test_runpod import RATES

SHA = "a" * 64


def seed_envelope(directory, baseline="0", month="2026-12", receipt=True):
    """A provider ledger in `directory` with a runpod billing baseline and a balance-read receipt (what the owner's
    one-time setup records), and the environment variable that points the CLI at it (returned as a patcher)."""
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    ledger = d / "provider-ledger.jsonl"
    policy = ps.load_policy()
    if baseline is not None:
        assert ps.record_month(ledger, policy, provider="runpod", project="earnalism", month=month,
                               baseline_usd=baseline, read_at="2026-12-16T18:11Z", source="test")["ok"]
    if receipt:
        (d / "runpod-readiness.json").write_text(json.dumps({
            "schema": "eav.provider-readiness/1", "provider": "runpod",
            "checks": [{"check": "balance_read", "ok": True, "http_status": 200, "date": "2026-12-16T18:11:37Z",
                        "balance": "read; covers the reservation"}]}))
    return ledger, mock.patch.dict(os.environ, {"EAV_PROVIDER_LEDGER": str(ledger)})


class EnvelopeTests(unittest.TestCase):
    MONTH = _tmr.ModalRequestTests.MONTH
    TITLES = _tmr.ModalRequestTests.TITLES
    modal_patch = _tmr.ModalRequestTests.modal_patch
    ledger_bytes = _tmr.ModalRequestTests.ledger_bytes
    request = _tmr.ModalRequestTests.request
    req = _tmr.ModalRequestTests.req
    set_status = _tmr.ModalRequestTests.set_status

    def setUp(self):
        _tmr.ModalRequestTests.setUp(self)
        rates = json.loads((self.titles / "rates.json").read_text())
        (self.titles / "rates.json").write_text(json.dumps({**rates, **RATES}))
        self.plog, patch = seed_envelope(self.d / "provider")
        patch.start()
        self.addCleanup(patch.stop)
        self.policy = ps.load_policy()
        self.key = f"{self.job_id}#1"

    # ------------------------------------------------------------ helpers
    def plan(self):
        return runpod_run.plan(self.root / "jobs" / self.job_id / "narration.ipynb",
                               self.root / "jobs" / self.job_id / "inputs.zip", rates=RATES)

    def states(self):
        return ps.read_states(self.plog) if self.plog.exists() else {}

    def provider_bytes(self):
        return self.plog.read_bytes() if self.plog.exists() else b""

    def reserve_rows(self):
        return [k for k in self.states()]

    def finish(self, status="ok", usd=0.314):
        """What the workflow's modal-run does to the pending row (it settles at the recorded estimate)."""
        ledger = cli.budget.Ledger(self.titles / "allowance-ledger.json")
        ledger.finish_modal_spend(self.req()["pending_run_id"], usd, 100.0, status)
        return ledger

    def made(self):
        code, out = self.request("--backend", "runpod")
        self.assertEqual(code, 0, out)
        return out

    def import_it(self):
        folder = self.d / "out"
        folder.mkdir(exist_ok=True)
        with mock.patch.object(importer, "import_job", return_value=["f"]):
            return run("import", self.job_id, "--root", self.root, "--from", folder)

    # ------------------------------------------------------------ reserve
    def test_the_request_reserves_the_worst_case_rounded_up_before_the_request_file(self):
        seen = []
        real = modal_requests.write_request

        def spy(path, data):
            if str(path).endswith(f"{self.job_id}.json"):
                seen.append(dict(self.states()))   # the provider row exists when the request file is written
            return real(path, data)
        with mock.patch.object(modal_requests, "write_request", spy):
            self.made()
        self.assertEqual(list(seen[0]), [self.key])
        st = self.states()[self.key]["reserve"]
        worst = Decimal(str(round(self.plan()["worst_usd"], 6))).quantize(Decimal("0.01"), rounding="ROUND_CEILING")
        self.assertEqual(Decimal(st["worst_case_usd"]), worst)
        self.assertEqual((st["provider"], st["project"], st["request_id"], st["attempt"]),
                         ("runpod", "earnalism", self.job_id, 1))
        self.assertEqual(st["model"], "L40S")   # the dearer of the job's L4 + L40S classes prices the worst case
        self.assertEqual(st["request"], {"units": format(worst, "f")})
        self.assertEqual(self.req()["provider_key"], self.key)
        self.assertEqual(st["source_sha256"], self.req()["inputs"]["sha256"])
        self.assertEqual(st["candidate_sha256"], cli.sha256_file(self.root / "jobs" / self.job_id / "narration.ipynb"))

    def test_a_refusal_writes_nothing_anywhere(self):
        for case in ("no receipt", "no baseline"):
            with tempfile.TemporaryDirectory() as d:
                _, patch = seed_envelope(d, receipt=case != "no receipt", baseline="0" if case != "no baseline" else None)
                before = self.ledger_bytes()
                with patch:
                    code, out = self.request("--backend", "runpod")
                self.assertEqual(code, 3, (case, out))
                self.assertIn("pilot envelope", out)
                self.assertIn("Nothing was reserved or written", out)
                self.assertFalse(self.req_path.exists())
                self.assertEqual(self.ledger_bytes(), before)
                self.assertEqual(self.states_of(Path(d) / "provider-ledger.jsonl"), {})

    def states_of(self, ledger):
        return ps.read_states(ledger) if ledger.exists() else {}

    def test_over_the_hard_limit_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            hard = ps.load_policy()["providers"]["runpod"]["hard_usd"]
            ledger, patch = seed_envelope(d, baseline=hard)   # the whole hard limit already counted
            before = self.ledger_bytes()
            with patch:
                code, out = self.request("--backend", "runpod")
            self.assertEqual(code, 3, out)
            self.assertIn("hard maximum", out)
            self.assertFalse(self.req_path.exists())
            self.assertEqual(self.ledger_bytes(), before)
            self.assertEqual(self.states_of(ledger), {})

    def test_attempts_used_up_is_refused(self):
        for n in (1, 2):   # two attempts of this job, both released: the policy allows two
            r = ps.reserve(self.plog, self.policy, provider="runpod", project="earnalism", request_id=self.job_id,
                           attempt=n, model="L4", model_version="t", candidate_sha256=SHA, source_sha256=SHA,
                           request={"units": "0.10"})
            self.assertNotEqual(r["verdict"], "refused", r)
            self.assertTrue(ps.release(self.plog, r["key"], reason="t")["ok"])
        before = (self.ledger_bytes(), self.provider_bytes())
        code, out = self.request("--backend", "runpod")
        self.assertEqual(code, 3, out)
        self.assertIn("retries exhausted", out)
        self.assertFalse(self.req_path.exists())
        self.assertEqual((self.ledger_bytes(), self.provider_bytes()), before)

    # ------------------------------------------------------------ failure after the reserve
    def test_a_failed_request_file_releases_the_reservation(self):
        with mock.patch.object(modal_requests, "write_request", side_effect=OSError("disk full")):
            code, out = self.request("--backend", "runpod")
        self.assertNotEqual(code, 0, out)
        self.assertIn("released", out)
        self.assertFalse(self.req_path.exists())
        st = self.states()[self.key]
        self.assertTrue(st["released"], st)
        self.assertIn("request file was not written", st["released"]["reason"])
        self.assertEqual(self.reserve_rows(), [self.key])
        self.assertEqual(cli.budget.Ledger(self.titles / "allowance-ledger.json").modal_rows(job_id=self.job_id), [])

    def test_a_title_ledger_failure_releases_the_reservation(self):
        with mock.patch.object(cli, "_reserve_modal", side_effect=cli.Stop("Budget exceeded: x", "y", code=3)):
            code, out = self.request("--backend", "runpod")
        self.assertEqual(code, 3, out)
        self.assertFalse(self.req_path.exists())
        self.assertTrue(self.states()[self.key]["released"])

    # ------------------------------------------------------------ settle, bill
    def test_import_settles_at_the_estimate_rounded_up_to_the_cent(self):
        self.made()
        self.finish("ok", 0.314)
        code, out = self.import_it()
        self.assertEqual(code, 0, out)
        self.assertIn("Pilot envelope", out)
        (settle,) = self.states()[self.key]["settles"]
        self.assertEqual((settle["outcome"], settle["usage"], settle["counted_usd"], settle["reconciled"]),
                         ("ok", {"units": "0.32"}, "0.320000", False))
        self.assertIsNone(settle["billed_usd"])
        self.assertTrue(ps.status(self.plog, self.policy)["providers"]["runpod"]["unreconciled"])

    def test_the_console_bill_is_recorded_as_billed_usd(self):
        self.made()
        self.finish("ok", 0.314)
        self.assertEqual(self.import_it()[0], 0)
        code, out = run("modal-settle", self.job_id, "--root", self.root, "--usd", 0.29,
                        "--run", self.req()["pending_run_id"])
        self.assertEqual(code, 0, out)
        self.assertIn("billed", out)
        last = self.states()[self.key]["settles"][-1]
        self.assertEqual((last["billed_usd"], last["outcome"], last["reconciled"]), ("0.290000", "ok", True))
        self.assertEqual(last["counted_usd"], "0.290000")   # the console bill replaces the estimate (no usage given)

    def test_a_bill_without_an_earlier_settle_is_recorded_too(self):
        self.made()
        self.finish("failed", 0.05)
        code, out = run("modal-settle", self.job_id, "--root", self.root, "--usd", 0.04,
                        "--run", self.req()["pending_run_id"])
        self.assertEqual(code, 0, out)
        last = self.states()[self.key]["settles"][-1]
        self.assertEqual((last["outcome"], last["billed_usd"], last["counted_usd"]), ("failed", "0.040000", "0.040000"))

    # ------------------------------------------------------------ cancel
    def test_a_request_refused_before_any_pod_releases_its_row_at_the_next_command(self):
        self.made()
        modal_requests.refuse(self.req_path, cli.budget.Ledger(self.titles / "allowance-ledger.json"), "R2 probe failed")
        self.assertTrue(self.states()[self.key]["reserve"] and not self.states()[self.key]["released"])
        code, out = run("modal-fetch", self.job_id, "--root", self.root)
        self.assertEqual(code, 2, out)
        self.assertTrue(self.states()[self.key]["released"])
        self.assertIn("released", out)
        code, out = run("modal-fetch", self.job_id, "--root", self.root)   # idempotent: nothing more is written
        before = self.provider_bytes()
        run("modal-fetch", self.job_id, "--root", self.root)
        self.assertEqual(self.provider_bytes(), before)

    def test_a_new_request_after_a_refused_one_releases_it_and_takes_attempt_two(self):
        self.made()
        modal_requests.refuse(self.req_path, cli.budget.Ledger(self.titles / "allowance-ledger.json"), "inputs fetch failed")
        self.made()
        states = self.states()
        self.assertEqual(sorted(states), [self.key, f"{self.job_id}#2"])
        self.assertTrue(states[self.key]["released"])
        self.assertFalse(states[f"{self.job_id}#2"]["released"])
        self.assertEqual(self.req()["provider_key"], f"{self.job_id}#2")

    def test_supersede_of_a_refused_request_releases_its_row(self):
        self.made()
        modal_requests.refuse(self.req_path, cli.budget.Ledger(self.titles / "allowance-ledger.json"), "inputs fetch failed")
        code, out = run("supersede", self.job_id, "--root", self.root, "--reason", "never ran")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.states()[self.key]["released"])

    # ------------------------------------------------------------ ambiguous cases keep the worst case
    def test_a_failed_run_keeps_the_worst_case(self):
        self.made()
        self.finish("failed", 0.2)
        before = self.provider_bytes()
        cli._envelope_settle_import(cli._record(self.root), self.job_id,
                                    cli.budget.Ledger(self.titles / "allowance-ledger.json"))
        self.assertEqual(self.provider_bytes(), before)
        data = self.req()
        data["status"] = "failed"
        self.req_path.write_text(json.dumps(data))
        run("modal-fetch", self.job_id, "--root", self.root)
        st = self.states()[self.key]
        self.assertFalse(st["released"] or st["settles"])
        self.assertEqual(ps._counted(st), Decimal(st["reserve"]["worst_case_usd"]))

    def test_a_refused_request_that_may_have_reached_runpod_is_never_released(self):
        for how in ("contacted", "abandoned"):
            with self.subTest(how):
                self.made()
                data = self.req()
                data["status"] = "refused"
                if how == "contacted":
                    data["modal_contacted_at"] = "2026-12-16T10:00:00+00:00"
                    data["error"] = "x"
                else:
                    data["error"] = "abandoned: the runner was lost; the pending row stays counted"
                self.req_path.write_text(json.dumps(data))
                before = self.provider_bytes()
                run("modal-fetch", self.job_id, "--root", self.root)
                self.assertEqual(self.provider_bytes(), before)
                st = self.states()[data["provider_key"]]
                self.assertFalse(st["released"] or st["settles"])
                self.req_path.unlink()
                ledger = cli.budget.Ledger(self.titles / "allowance-ledger.json")
                ledger.settle_pending_modal(self.job_id, 0.0)   # tidy the title row so the next case can request
                ps.settle(self.plog, self.policy, data["provider_key"], outcome="failed", billed_usd="0")

    # ------------------------------------------------------------ legacy, duplicates, modal
    def test_a_request_without_a_key_skips_the_provider_ledger_with_one_line(self):
        self.made()
        data = self.req()
        del data["provider_key"]   # as a request made before this change (the 16 Dec job)
        self.req_path.write_text(json.dumps(data))
        before = self.provider_bytes()
        self.finish("ok", 0.314)
        code, out = self.import_it()
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("no provider ledger key"), 1)
        code, out = run("modal-settle", self.job_id, "--root", self.root, "--usd", 0.29,
                        "--run", data["pending_run_id"])
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("no provider ledger key"), 1)
        self.assertEqual(self.provider_bytes(), before)

    def test_a_rerun_never_reserves_twice(self):
        self.made()
        before = self.provider_bytes()
        for status in ("requested", "running"):
            self.set_status(status)
            self.assertEqual(self.request("--backend", "runpod")[0], 2)
            self.assertEqual(self.provider_bytes(), before)
        self.set_status("failed")   # finished, its row still open: the ledger refuses a second attempt
        code, out = self.request("--backend", "runpod")
        self.assertNotEqual(code, 0, out)
        self.assertEqual(self.provider_bytes(), before)
        self.assertEqual(len(self.reserve_rows()), 1)

    def test_settling_twice_writes_once(self):
        self.made()
        self.finish("ok", 0.314)
        self.assertEqual(self.import_it()[0], 0)
        before = self.provider_bytes()
        cli._envelope_settle_import(cli._record(self.root), self.job_id,
                                    cli.budget.Ledger(self.titles / "allowance-ledger.json"))
        self.assertEqual(self.provider_bytes(), before)

    def test_the_modal_backend_writes_no_provider_row(self):
        code, out = self.request()
        self.assertEqual(code, 0, out)
        self.assertNotIn("provider_key", self.req())
        self.assertEqual(self.provider_bytes().count(b'"row": "reserve"'), 0)
        self.assertEqual(self.reserve_rows(), [])


    # ------------------------------------------------------------ the override is refused outside tests (P2)
    def outside_tests(self, **extra):
        env = {k: v for k, v in os.environ.items() if k != "PYTEST_CURRENT_TEST"}
        env.update(extra)
        return mock.patch.dict(os.environ, env, clear=True)

    def test_an_override_is_refused_outside_tests_without_the_drill_variable(self):
        before = (self.ledger_bytes(), self.provider_bytes())
        with self.outside_tests():
            code, out = self.request("--backend", "runpod")
        self.assertEqual(code, 3, out)
        self.assertIn("refused outside tests", out)
        self.assertFalse(self.req_path.exists())
        self.assertEqual((self.ledger_bytes(), self.provider_bytes()), before)

    def test_an_override_with_the_drill_variable_names_the_file_in_use(self):
        with self.outside_tests(EAV_PROVIDER_LEDGER_DRILL="1"):
            code, out = self.request("--backend", "runpod")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count(f"DRILL: provider ledger {self.plog}, not the programme's ledger"), 1)
        self.assertIn(self.key, self.states())

    def test_empty_overrides_fall_back_to_the_defaults(self):
        with self.outside_tests(EAV_PROVIDER_LEDGER="", EAV_PROVIDER_POLICY=""):
            self.assertEqual(cli._envelope_paths(), (ps.DEFAULT_LEDGER, ps.DEFAULT_POLICY))

    # ------------------------------------------------------------ the runner refuses an uncounted request (P2)
    def run_request(self, fake=None):
        fake = fake or mock.Mock(side_effect=AssertionError("RunPod must not be contacted"))
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}), mock.patch.object(runpod_run, "run_runpod", fake):
            self.set_status("running")
            return run("modal-run", self.job_id, "--root", self.root, "--request")

    def assert_refused_uncontacted(self, code, out, text):
        self.assertEqual(code, 3, out)
        self.assertIn(text, out)
        req = self.req()
        self.assertEqual(req["status"], "refused")
        self.assertNotIn("modal_contacted_at", req)
        self.assertEqual([r for r in cli.budget.Ledger(self.titles / "allowance-ledger.json")
                          .modal_rows(job_id=self.job_id) if r["status"] == "pending"], [])

    def test_the_runner_refuses_a_request_without_a_key(self):
        self.made()
        data = self.req()
        del data["provider_key"]
        self.req_path.write_text(json.dumps(data))
        before = self.provider_bytes()
        code, out = self.run_request()
        self.assert_refused_uncontacted(code, out, "no provider ledger key")
        self.assertEqual(self.provider_bytes(), before)

    def runner_refuses_key(self, how):
        self.made()
        key = self.req()["provider_key"]
        if how == "released":
            self.assertTrue(ps.release(self.plog, key, reason="t")["ok"])
        elif how == "settled":
            self.assertTrue(ps.settle(self.plog, self.policy, key, outcome="failed", billed_usd="0")["ok"])
        else:
            data = self.req()
            data["provider_key"] = "nothing-here#1"
            self.req_path.write_text(json.dumps(data))
        before = self.provider_bytes()
        code, out = self.run_request()
        self.assert_refused_uncontacted(code, out, "not on the committed provider ledger" if how == "unknown"
                                        else "not an open reservation")
        self.assertEqual(self.provider_bytes(), before)

    def test_the_runner_refuses_a_released_key(self):
        self.runner_refuses_key("released")

    def test_the_runner_refuses_a_settled_key(self):
        self.runner_refuses_key("settled")

    def test_the_runner_refuses_a_key_missing_from_the_committed_ledger(self):
        self.runner_refuses_key("unknown")

    def test_the_runner_refuses_a_worst_case_above_the_reservation(self):
        self.made()
        rates = json.loads((self.titles / "rates.json").read_text())
        rates["runpod_usd_per_hour"]["L40S"]["usd_per_hour"] *= 4   # a ceiling raised between request and run
        (self.titles / "rates.json").write_text(json.dumps(rates))
        before = self.provider_bytes()
        code, out = self.run_request()
        self.assert_refused_uncontacted(code, out, "above the")
        self.assertEqual(self.provider_bytes(), before)

    # -------------------------------------- the reservation must be this job's own (supervisor finding RP-001, P1)
    def test_the_runner_refuses_an_open_reservation_of_another_job(self):
        """An open, sufficient reservation of an unrelated job must not carry this request."""
        self.made()
        own = self.req()["provider_key"]
        self.assertTrue(ps.release(self.plog, own, reason="t")["ok"])
        r = ps.reserve(self.plog, self.policy, provider="runpod", project="earnalism", request_id="unrelated-job",
                       attempt=1, model="L4", model_version="t", candidate_sha256=SHA, source_sha256=SHA,
                       request={"units": "6.45"})
        self.assertNotEqual(r["verdict"], "refused", r)
        data = self.req()
        data["provider_key"] = r["key"]
        self.req_path.write_text(json.dumps(data))
        before = self.provider_bytes()
        code, out = self.run_request()
        self.assert_refused_uncontacted(code, out, "is not this job's reservation")
        self.assertEqual(self.provider_bytes(), before)
        # the refused request must not free the other job's reservation afterwards either
        self.assertFalse(cli._envelope_release_unstarted(self.req()))
        self.assertEqual(cli._envelope_request(cli._record(self.root), self.job_id), (None, None))
        self.assertEqual(self.provider_bytes(), before)
        self.assertFalse(ps.read_states(self.plog, lock=False)[r["key"]]["released"])

    def test_the_runner_refuses_a_reservation_bound_to_other_values(self):
        """Provider, project, request id, the notebook's hash and the built inputs' hash are each bound."""
        for field, value in (("provider", "gemini"), ("project", "another"), ("request_id", "unrelated-job"),
                             ("candidate_sha256", "0" * 64), ("source_sha256", "0" * 64)):
            with self.subTest(field=field):
                if not self.req_path.exists():
                    self.made()
                self.set_status("requested")
                key = self.req()["provider_key"]
                states = ps.read_states(self.plog, lock=False)
                states[key] = {**states[key], "reserve": {**states[key]["reserve"], field: value}}
                before = self.provider_bytes()
                with mock.patch.object(ps, "read_states", return_value=states):
                    code, out = self.run_request()
                self.assert_refused_uncontacted(code, out, "is not this job's reservation")
                self.assertIn(field, out)
                self.assertEqual(self.provider_bytes(), before)

    def test_the_runner_refuses_when_the_notebook_changed_after_the_reservation(self):
        self.made()
        nb = self.root / "jobs" / self.job_id / "narration.ipynb"
        nb.write_text(nb.read_text() + "\n")
        before = self.provider_bytes()
        code, out = self.run_request()
        self.assertEqual(code, 3, out)
        self.assertEqual(self.req()["status"], "refused")
        self.assertNotIn("modal_contacted_at", self.req())
        self.assertEqual(self.provider_bytes(), before)

    def test_the_runner_runs_a_counted_request_and_writes_nothing_to_the_provider_ledger(self):
        self.made()
        before = self.provider_bytes()

        def fake(notebook, inputs_zip, download_dir, on_contact=None, run_id=None, **kw):
            on_contact()
            folder = Path(download_dir) / "job"
            folder.mkdir(parents=True, exist_ok=True)
            return {"seconds": 100.0, "usd": 0.02, "folder": folder, "status": "ok", "error": None,
                    "pod_id": "abc", "gpu": "NVIDIA L4"}
        code, out = self.run_request(fake)
        self.assertEqual(code, 0, out)
        self.assertTrue(self.req()["modal_contacted_at"])
        self.assertEqual(self.provider_bytes(), before)

    # ------------------------------------------------------------ rounding and the bill messages (P3)
    def test_the_cent_is_rounded_up_from_the_true_value(self):
        self.assertEqual(cli._ceil_cent(6.4400004), Decimal("6.45"))
        self.assertEqual(cli._ceil_cent(6.44), Decimal("6.44"))
        self.assertEqual(cli._ceil_cent(0.0000001), Decimal("0.01"))
        rec = cli._record(self.root)
        import argparse
        ledger = cli._ledger(rec, argparse.Namespace(rates=None, ledger=None, job_id=self.job_id))
        job = cli._modal_job(rec, self.job_id, ledger)
        args = argparse.Namespace(rates=None, ledger=None, job_id=self.job_id)
        env = cli._envelope_reserve(args, rec, job, {**self.plan(), "worst_usd": 6.4400004})
        self.assertEqual(env["units"], "6.45")
        self.assertEqual(self.states()[self.key]["reserve"]["worst_case_usd"], "6.450000")

    def say(self, fn, *a):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            fn(*a)
        return buf.getvalue()

    def test_a_bill_for_an_older_run_says_nothing_was_recorded(self):
        self.made()
        before = self.provider_bytes()
        rec = cli._record(self.root)
        out = self.say(cli._envelope_bill, rec, cli.budget.Ledger(self.titles / "allowance-ledger.json"),
                       self.job_id, [f"{self.job_id}#9"], 0.1)
        self.assertIn("nothing was recorded on the provider ledger", out)
        self.assertIn("provider-spend settle --key", out)
        self.assertEqual(self.provider_bytes(), before)

    def test_a_refused_correction_of_a_reconciled_bill_says_the_ledgers_differ(self):
        self.made()
        self.finish("ok", 0.314)
        self.assertEqual(self.import_it()[0], 0)
        run_id = self.req()["pending_run_id"]
        self.assertEqual(run("modal-settle", self.job_id, "--root", self.root, "--usd", 0.29, "--run", run_id)[0], 0)
        before = self.provider_bytes()
        code, out = run("modal-settle", self.job_id, "--root", self.root, "--usd", 0.35, "--run", run_id)
        self.assertEqual(code, 0, out)
        self.assertIn("NOT recorded", out)
        self.assertIn("the two ledgers differ", out)
        self.assertEqual(self.provider_bytes(), before)


if __name__ == "__main__":
    unittest.main()
