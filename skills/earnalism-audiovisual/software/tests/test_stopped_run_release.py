"""A stopped run must not keep its model on the card (Colab, 16 Dec 2026).

The GPU run of 16 Dec 2026 interrupted an edit job after its first picture and ran the job again in the same
session: the second pass peaked at 77.67 GiB where an uninterrupted run takes 39.16, and a whole-pipeline job
after it ran out of memory on a 95 GiB card. The kernel had kept the interrupt's traceback, whose frames held the
pipeline. `_RELEASE` (in every notebook's GPU cell) empties those frames before anything loads.
"""
import gc
import sys
import unittest
import weakref

from eav import colab_jobs


class Model:
    """Stands for a pipeline: something large that only frames of a saved traceback still hold."""


def _stopped_run(holders: list) -> weakref.ref:
    """Run a 'pipeline' that is interrupted; keep the traceback the way a kernel does (somewhere we do not own)."""
    def call(self):
        raise KeyboardInterrupt()

    def main():
        g = {"pipe": Model()}   # as the job file's cell namespace, a local of its main routine
        ref = weakref.ref(g["pipe"])
        try:
            call(g["pipe"])
        finally:
            holders.append(ref)

    try:
        main()
    except KeyboardInterrupt as e:
        holders.append(e)                      # e.g. the shell's last execution result
        holders.append(e.__traceback__)        # e.g. the shell's saved traceback
        sys.last_value, sys.last_traceback = e, e.__traceback__
    return holders[0]


def _run_release() -> dict:
    ns: dict = {}
    exec(compile(colab_jobs._RELEASE, "<release>", "exec"), ns)
    return ns


class StoppedRunReleaseTests(unittest.TestCase):
    def tearDown(self):
        for n in ("last_value", "last_traceback"):
            if hasattr(sys, n):
                setattr(sys, n, None)

    def test_the_model_outlives_the_stop_without_the_release(self):
        holders: list = []
        ref = _stopped_run(holders)
        gc.collect()
        self.assertIsNotNone(ref(), "the fixture must reproduce the leak, or the test below proves nothing")

    def test_the_release_frees_a_model_held_only_by_saved_tracebacks(self):
        holders: list = []                     # stays alive: the kernel's holders are not ours to drop
        ref = _stopped_run(holders)
        _run_release()
        self.assertIsNone(ref(), "the stopped run's model is still alive after the release")
        self.assertEqual(len(holders), 3)      # the holders themselves were not touched
        self.assertIsNone(sys.last_traceback)
        self.assertIsNone(sys.last_value)

    def test_the_release_runs_when_nothing_was_stopped_and_leaves_running_frames_alone(self):
        kept = Model()

        def inside():
            try:
                raise ValueError("handled here")
            except ValueError:
                _run_release()                 # the handler's own frame is running: it keeps its locals
                return kept
        self.assertIs(inside(), kept)
        _run_release()                         # and again with no traceback alive at all

    def test_every_gpu_notebook_runs_the_release_before_it_reads_the_card(self):
        self.assertIn(colab_jobs._RELEASE, colab_jobs._GPU)
        self.assertLess(colab_jobs._GPU.index(colab_jobs._RELEASE), colab_jobs._GPU.index("_min_gib ="))
        compile(colab_jobs._GPU, "<gpu cell>", "exec")

    def test_the_release_does_not_import_torch(self):
        had = "torch" in sys.modules
        _run_release()
        self.assertEqual("torch" in sys.modules, had)

    def test_the_release_does_not_wake_lazy_objects(self):
        """CI, 16 Dec: isinstance() read a lazy settings object's __class__, which configured it and raised."""
        class Lazy:
            woken = False

            @property
            def __class__(self):
                Lazy.woken = True
                raise RuntimeError("woken")

        keep = Lazy()
        _run_release()   # must not raise
        self.assertFalse(Lazy.woken)
        del keep

    def test_a_torch_that_cannot_empty_its_cache_does_not_stop_the_job(self):
        """CI, 16 Dec: the Modal test doubles carry a torch with no empty_cache, and the release stopped the run."""
        import types
        real = sys.modules.get("torch")
        sys.modules["torch"] = types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: True))
        try:
            _run_release()   # must not raise
        finally:
            if real is None:
                del sys.modules["torch"]
            else:
                sys.modules["torch"] = real


if __name__ == "__main__":
    unittest.main()
