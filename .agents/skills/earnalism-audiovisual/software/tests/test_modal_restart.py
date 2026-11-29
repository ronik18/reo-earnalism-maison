"""Fix round 3, I1: a Modal-side restart never runs a job twice (ported from the deleted HTTPS route's in-container
run claim and its `restarted` state, with retries=0), and the caps never undercount a restarted run."""
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from eav import budget, modal_requests, modal_run
from tests.test_modal_run import FakeModal

CELLS = ["JOB_ID = 'j'\nKIND = 'narration'\nINPUT_ZIP_SHA256 = 'x'\nDEADLINE_SECONDS = 60\n"
         "DRIVE_JOB_DIR = '/content/drive/x/j'\n",
         "import pathlib\nwith open(pathlib.Path(DRIVE_JOB_DIR) / 'ran.txt', 'a') as f:\n    f.write('x')\n"]


def notebook(path: Path) -> Path:
    cells = ["RUN = False", *CELLS]
    path.write_text(json.dumps({"cells": [{"cell_type": "code", "source": c} for c in cells]}), encoding="utf-8")
    return path


class RestartTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.vol = self.d / "vol"

    def run_remote(self, token, commits):
        return modal_run.execute_remote(CELLS, "j", b"zip", volume_mount=str(self.vol),
                                        commit=lambda: commits.append((self.vol / "j" / "ran.txt").exists()),
                                        run_token=token)

    def test_a_restart_of_the_same_run_runs_no_cell(self):
        commits = []
        first = self.run_remote("j#1", commits)
        self.assertEqual(first, {"hard_stopped": False, "restarted": False})
        self.assertEqual((self.vol / "j" / "ran.txt").read_text(), "x")
        self.assertEqual(commits[0], False)   # the marker is committed before the first cell runs
        marker = json.loads((self.vol / modal_run.RUN_MARKER_DIR / "j.json").read_text())
        self.assertEqual(marker["run"], "j#1")
        again = self.run_remote("j#1", commits)   # Modal started the same input again
        self.assertEqual(again["restarted"], True)
        self.assertEqual((self.vol / "j" / "ran.txt").read_text(), "x")   # no cell ran a second time
        later = self.run_remote("j#2", commits)   # a new request resumes in the same folder
        self.assertEqual(later["restarted"], False)
        self.assertEqual((self.vol / "j" / "ran.txt").read_text(), "xx")

    def test_run_modal_reports_a_restart_sets_retries_0_and_never_downloads_the_marker(self):
        nb = notebook(self.d / "n.ipynb")
        z = self.d / "inputs.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("job.json", "{}")
        fm = FakeModal(self.vol)
        mod = fm.module()
        with mock.patch.dict(sys.modules, {"modal": mod}):
            out = modal_run.run_modal(nb, z, self.d / "dl", run_id="j#1")
        self.assertEqual(fm.function_kwargs["retries"], 0)
        self.assertEqual(fm.tokens[-1], "j#1")
        self.assertEqual(out["status"], "ok")
        self.assertEqual(sorted(p.name for p in out["folder"].iterdir()), ["inputs.zip", "ran.txt"])  # no marker
        self.assertTrue((self.vol / modal_run.RUN_MARKER_DIR / "j.json").exists())
        fm.behavior = lambda v, c, j, a: {"hard_stopped": False, "restarted": True}
        with mock.patch.dict(sys.modules, {"modal": fm.module()}):
            out = modal_run.run_modal(nb, z, self.d / "dl2", run_id="j#1")
        self.assertEqual(out["status"], "restarted")
        self.assertIn("restarted", out["error"])
        self.assertIn("never run twice", out["error"])
        with mock.patch.dict(sys.modules, {"modal": fm.module()}):   # no run id: a fresh token per call
            modal_run.run_modal(nb, z, self.d / "dl3")
            modal_run.run_modal(nb, z, self.d / "dl4")
        self.assertEqual(len(set(fm.tokens[-2:])), 2)

    def test_a_restarted_run_is_recorded_unclipped_and_fails_its_request(self):
        led = budget.Ledger(self.d / "ledger.json")
        led.reserve("t", "2026-11", 1, "j")
        run_id = led.record_modal_spend("2026-11", "j", 1.0, 0.0, "pending", "x")
        self.assertEqual(led.finish_modal_spend(run_id, 1.6, 7000.0, "restarted"), 1.6)   # never under the bill
        self.assertAlmostEqual(led.modal_spent("2026-11"), 1.6)
        led2 = budget.Ledger(self.d / "ledger2.json")
        led2.reserve("t", "2026-11", 1, "k")
        r = led2.record_modal_spend("2026-11", "k", 1.0, 0.0, "pending", "x")
        self.assertEqual(led2.finish_modal_spend(r, 1.6, 7000.0, "failed"), 1.0)   # unchanged: clipped
        self.assertIn("restarted", budget.MODAL_STATUSES)
        self.assertEqual(modal_requests.RUN_TO_REQUEST["restarted"], "failed")


class AbandonedRowBlocksTests(unittest.TestCase):
    """I2 at the ledger: no new pending row for a job while an earlier one is unsettled."""

    def test_no_second_pending_row_until_the_first_is_settled(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        led = budget.Ledger(Path(tmp.name) / "ledger.json")
        led.reserve("t", "2026-11", 1, "j")
        first = led.record_modal_spend("2026-11", "j", 1.0, 0.0, "pending", "x")
        with self.assertRaises(ValueError) as cm:
            led.record_modal_spend("2026-11", "j", 1.0, 0.0, "pending", "y")
        self.assertIn(first, str(cm.exception))
        self.assertIn("modal-settle", str(cm.exception))
        led.bill_modal_run("j", 0.0, run_id=first)
        self.assertEqual(led.record_modal_spend("2026-11", "j", 1.0, 0.0, "pending", "y"), "j#2")


if __name__ == "__main__":
    unittest.main()
