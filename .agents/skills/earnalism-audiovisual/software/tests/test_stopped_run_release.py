"""A stopped run must not keep its model on the card (Colab, 16 Dec 2026).

The GPU run of 16 Dec 2026 interrupted an edit job after its first picture and ran the job again in the same
session: the second pass peaked at 77.67 GiB where an uninterrupted run takes 39.16, and a whole-pipeline job
after it ran out of memory on a 95 GiB card. `_RELEASE` (in every notebook's GPU cell) runs before anything loads.

Step 1 empties the frames of every saved traceback. The second GPU check of the same day showed that this is not
enough on a real session (38.33 GiB still held, 77.46 GiB at the second pass's peak): the pipeline is a plain name
in the cell's namespace, and a cell's frame keeps its globals whatever is cleared. Step 2 therefore empties every
tensor still on the card, whoever holds it. The tests below use a stand-in torch: no test here runs on a GPU.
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



class FakeTensor:
    """Stands for torch.Tensor: `gib` on the card until its data is replaced."""
    alive: "weakref.WeakSet" = weakref.WeakSet()

    def __init__(self, gib, cuda=True, stubborn=False):
        self.gib, self.is_cuda, self.dtype, self.stubborn = gib, cuda, "bf16", stubborn
        FakeTensor.alive.add(self)

    @property
    def data(self):
        return self

    @data.setter
    def data(self, new):
        if self.stubborn:
            raise RuntimeError("cannot be emptied")
        assert new == ("empty", 0, "bf16"), new
        self.gib, self.is_cuda = 0, False


def _fake_torch():
    import types
    cuda = types.SimpleNamespace(
        is_available=lambda: True, empty_cache=lambda: None,
        memory_allocated=lambda: int(sum(x.gib for x in FakeTensor.alive if x.is_cuda) * 2 ** 30))
    return types.SimpleNamespace(Tensor=FakeTensor, cuda=cuda, empty=lambda n, dtype=None: ("empty", n, dtype))


def _stopped_cell_run(holders: list, tensors: list) -> weakref.ref:
    """As the real runner: cells are exec'd in a namespace where the pipeline is a plain name; one is interrupted."""
    def main():
        g = {"Model": Model, "TENSORS": tensors}
        try:
            exec(compile("pipe = Model()\npipe.weights = TENSORS\ndef call(p):\n    raise KeyboardInterrupt()\ncall(pipe)\n",
                         "<eav cell 0>", "exec"), g)
        finally:
            holders.append(weakref.ref(g["pipe"]))

    try:
        main()
    except KeyboardInterrupt as e:
        holders.append(e)                      # the kernel keeps the exception and its traceback where we cannot reach
    return holders[0]


class StoppedRunOnTheCardTests(unittest.TestCase):
    def setUp(self):
        self.real = sys.modules.get("torch")
        sys.modules["torch"] = _fake_torch()

    def tearDown(self):
        if self.real is None:
            del sys.modules["torch"]
        else:
            sys.modules["torch"] = self.real
        for n in ("last_value", "last_traceback"):
            if hasattr(sys, n):
                setattr(sys, n, None)

    def _run(self):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            _run_release()
        return out.getvalue()

    def test_a_pipeline_named_in_the_cell_namespace_outlives_step_one_and_step_two_empties_its_tensors(self):
        """What the 16 Dec GPU check showed: clearing frames does not free it. Its tensors leave the card anyway."""
        holders: list = []
        on_card = [FakeTensor(19.0), FakeTensor(19.33)]
        on_cpu = FakeTensor(16.0, cuda=False)
        ref = _stopped_cell_run(holders, on_card + [on_cpu])
        said = self._run()
        self.assertIsNotNone(ref(), "the fixture must keep the model alive, as the real session did")
        self.assertEqual([x.gib for x in on_card], [0, 0])
        self.assertEqual(on_cpu.gib, 16.0)                       # only what is on the card is emptied
        self.assertIn("was stopped with 38.33 GiB on the card; emptied 2 of its tensors", said)
        self.assertIn("still holds from an earlier run: 0.00 GiB", said)
        self.assertNotIn("did not let go", said)

    def test_under_one_gib_nothing_is_touched(self):
        small = FakeTensor(0.5)
        said = self._run()
        self.assertEqual(small.gib, 0.5)
        self.assertIn("still holds from an earlier run: 0.50 GiB", said)
        self.assertNotIn("emptied", said)

    def test_a_tensor_that_cannot_be_emptied_is_reported_and_does_not_stop_the_job(self):
        kept = FakeTensor(30.0, stubborn=True)
        freed = FakeTensor(8.0)
        said = self._run()                                        # must not raise
        self.assertEqual((kept.gib, freed.gib), (30.0, 0))
        self.assertIn("emptied 1 of its tensors", said)
        self.assertIn("still holds from an earlier run: 30.00 GiB", said)
        self.assertIn("did not let go of its model", said)

    def test_step_two_does_not_wake_lazy_objects(self):
        class Lazy:
            woken = False

            @property
            def __class__(self):
                Lazy.woken = True
                raise RuntimeError("woken")

        keep, big = Lazy(), FakeTensor(5.0)
        self._run()
        self.assertFalse(Lazy.woken)
        self.assertEqual(big.gib, 0)
        del keep


if __name__ == "__main__":
    unittest.main()
