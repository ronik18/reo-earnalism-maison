"""Edit and retouch notebooks: per-item resume after a disconnect and the model load time, run with fakes.

The real cells of a built notebook run here in fresh globals, as a new Colab runtime would run them, against stand-ins
for torch, diffusers, transformers, huggingface_hub and google.colab. No GPU and no model: these tests prove the journal
and the manifest, never a picture."""
import contextlib
import importlib.metadata
import io
import json
import shutil
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
from PIL import Image

from eav import colab_jobs
from eav.budget import Ledger
from eav.record import Record
from tests import test_edit as te
from tests import test_retouch as tr
from tests._notebook_cells import pipeline

GIB = 2 ** 30


class Latents:
    """What a fake pipeline returns: it only carries the seed and the size through the cell's own decode."""

    device, dtype = "cuda", "float32"

    def __init__(self, seed, size):
        self.seed, self.size = seed, size

    def to(self, *a, **k):
        return self

    def __truediv__(self, other):
        return self

    def __add__(self, other):
        return self

    def __getitem__(self, key):
        return self


def job_json(job):
    with zipfile.ZipFile(job["inputs_zip"]) as z:
        return json.loads(z.read("job.json"))


def picture(latents):
    return Image.new("RGB", latents.size, (latents.seed % 256, 40, 90))


class Fakes:
    """One fake runtime: the GPU's memory, the model revision, and counters of what was loaded and generated."""

    def __init__(self, vram_gib=80, revision="rev-1", gpu="Fake GPU 80"):
        self.vram_gib, self.revision, self.gpu = vram_gib, revision, gpu
        self.loads, self.calls, self.placed = [], [], []
        # fault injection: on_inpaint(cell globals, seed) runs inside the masked inpaint call, before the cell pastes
        # that item (ResumeCase.session sets `globals` to the namespace the cells run in)
        self.on_inpaint, self.globals = None, None

    def modules(self):
        fakes = self
        torch = MagicMock(name="torch")
        torch.__version__ = "0.0-fake"
        torch.version.cuda = "0.0"
        torch.cuda.get_device_properties.return_value = types.SimpleNamespace(
            name=self.gpu, total_memory=self.vram_gib * GIB)
        torch.cuda.max_memory_allocated.return_value = 30 * GIB
        torch.Generator = lambda device: types.SimpleNamespace(
            manual_seed=lambda seed: types.SimpleNamespace(seed=seed))
        torch.sigmoid = lambda x: x

        class Pipe:
            components = {}
            _execution_device = "cuda"
            vae_scale_factor = 8
            image_processor = types.SimpleNamespace(resize=lambda im, h, w: im,
                                                    postprocess=lambda x, output_type: [picture(x)])
            vae = types.SimpleNamespace(to=lambda *a: None, decode=lambda x, return_dict=False: (x,),
                                        config=types.SimpleNamespace(latents_mean=[0.0], latents_std=[1.0], z_dim=1))

            @classmethod
            def from_pretrained(cls, repo, **kw):
                fakes.loads.append(repo)
                return cls()

            def enable_model_cpu_offload(self):
                fakes.placed.append((type(self).__name__, "offload"))

            def to(self, device):
                fakes.placed.append((type(self).__name__, device))
                return self

            def set_progress_bar_config(self, **kw):
                pass

            def maybe_free_model_hooks(self):
                pass

            def _get_qwen_prompt_embeds(self, text, conds, device):
                return "embeds", "mask"

            def _unpack_latents(self, latents, height, width, factor):
                return latents

            def __call__(self, generator=None, width=None, height=None, **kw):
                fakes.calls.append(generator.seed)
                return types.SimpleNamespace(images=Latents(generator.seed, (width, height)))

        class Inpaint(Pipe):
            def __init__(self, **components):
                pass

            def __call__(self, image=None, generator=None, **kw):
                fakes.calls.append(generator.seed)
                if fakes.on_inpaint is not None:
                    fakes.on_inpaint(fakes.globals, generator.seed)
                return types.SimpleNamespace(images=Latents(generator.seed, image.size))

        class Sdxl:
            @classmethod
            def from_pretrained(cls, repo, **kw):
                fakes.loads.append(repo)
                return cls()

            def to(self, device):
                return self

            def set_progress_bar_config(self, **kw):
                pass

            def __call__(self, image=None, generator=None, **kw):
                fakes.calls.append(generator.seed)
                return types.SimpleNamespace(images=[Image.new("RGB", image.size, (generator.seed % 256, 9, 9))])

        class Logits:
            def __init__(self, a):
                self.a = a

            def dim(self):
                return self.a.ndim

            def unsqueeze(self, axis):
                return Logits(self.a[None])

            def float(self):
                return self

            def cpu(self):
                return [types.SimpleNamespace(numpy=lambda row=row: row) for row in self.a]

        class Processor:
            @classmethod
            def from_pretrained(cls, repo, **kw):
                return cls()

            def __call__(self, text=None, **kw):
                return types.SimpleNamespace(to=lambda device: {"n": len(text)})

        class Segmenter:
            @classmethod
            def from_pretrained(cls, repo, **kw):
                return cls()

            def to(self, device):
                return self

            def __call__(self, n=1):
                a = np.zeros((n, 32, 32), dtype="float32")
                a[:, 8:16, 8:16] = 1.0   # every region finds one small square
                return types.SimpleNamespace(logits=Logits(a))

        diffusers = types.ModuleType("diffusers")
        diffusers.__version__ = "0.37.0"
        diffusers.BitsAndBytesConfig = MagicMock()
        diffusers.QwenImageTransformer2DModel = types.SimpleNamespace(from_pretrained=lambda repo, **kw: object())
        diffusers.QwenImageEditPlusPipeline = Pipe
        diffusers.QwenImageEditInpaintPipeline = Inpaint
        diffusers.StableDiffusionXLInpaintPipeline = Sdxl
        leaf = types.ModuleType("diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus")
        leaf.CONDITION_IMAGE_SIZE = 384 * 384
        transformers = types.ModuleType("transformers")
        transformers.CLIPSegProcessor, transformers.CLIPSegForImageSegmentation = Processor, Segmenter
        hub = types.ModuleType("huggingface_hub")
        hub.HfApi = lambda: types.SimpleNamespace(model_info=lambda repo, **kw: types.SimpleNamespace(sha=fakes.revision))
        colab = types.ModuleType("google.colab")
        colab.drive = types.SimpleNamespace(mount=lambda p: None)
        colab.runtime = types.SimpleNamespace(unassign=lambda: None)
        return {"torch": torch, "diffusers": diffusers, "diffusers.pipelines": types.ModuleType("diffusers.pipelines"),
                "diffusers.pipelines.qwenimage": types.ModuleType("diffusers.pipelines.qwenimage"),
                "diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus": leaf, "transformers": transformers,
                "huggingface_hub": hub, "google": types.ModuleType("google"), "google.colab": colab}


class ResumeCase(unittest.TestCase):
    """A built job, its Drive folder, and session(): one run of the notebook's cells in fresh globals."""
    KIND = None

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.record = Record.create(self.root / "rec", "bicharak", {"x": 1})
        self.ledger = Ledger(self.root / "ledger.json")
        self.out = self.root / "rec" / "jobs"
        self.out.mkdir()
        self.drive = self.root / "drive"
        self.drive.mkdir()

    def load(self, job):
        self.job = job
        shutil.copy(job["inputs_zip"], self.drive / "inputs.zip")
        nb = json.loads(Path(job["notebook"]).read_text())
        self.cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
        self.intro = "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "markdown")

    def session(self, fakes=None, stop_after=None, manifest=True):
        fakes = self.fakes = fakes or Fakes()
        g, started = {}, [0]
        fakes.globals = g
        try:
            with patch.dict(sys.modules, fakes.modules()), patch("subprocess.run"), \
                    patch.object(importlib.metadata, "distribution",
                                 lambda name: types.SimpleNamespace(version="1.0", read_text=lambda f: None)):
                run, config, clock, verify, gen, man = pipeline(self.cells)
                exec(run, g)
                g["RUN"] = True
                exec(config, g)
                g.update(DRIVE_JOB_DIR=str(self.drive), DEADLINE_SECONDS=1000, LICENCES={"repo": "apache-2.0"})
                exec(clock, g)
                exec(verify, g)
                if stop_after is not None:
                    def may_start(last):
                        started[0] += 1
                        if started[0] > stop_after:
                            g["INCOMPLETE"] = True
                            return False
                        return True
                    g["may_start"] = may_start
                exec(gen, g)
                if manifest:
                    exec(man, g)
        finally:   # a test never leaves a timer or heartbeat running
            if "STOP_GUARD" in g:
                g["STOP_GUARD"].cancel()
            if "HEARTBEAT_STOP" in g:
                g["HEARTBEAT_STOP"].set()
        return g

    def manifest(self):
        return json.loads((self.drive / "manifest.json").read_text())

    def rows(self):
        return [json.loads(x) for x in (self.drive / "progress.jsonl").read_text().splitlines()]


class EditResumeTests(ResumeCase):
    def setUp(self):
        super().setUp()
        te.imported(self.record, "stills", te.BASE_JOB, "film-01",
                    {"f01s007-4.png": te.png((1, 2, 3)), "f01s008-1.png": te.png((4, 5, 6))})
        te.imported(self.record, "stills", te.CAND_JOB, "film-01",
                    {te.SOURCE_FILE: te.png(), "f01s007-4--c1.png": te.png((9, 9, 9))})
        self.load(self.build())

    def build(self, *items, **spec):
        return colab_jobs.build_job("edit", self.record,
                                    {"target": "film-01", "items": list(items) or [te.item(candidates=3)], **spec},
                                    self.ledger, te.RATES, self.out, month="2026-11")

    KEYS = ["f01s007-4--c1", "f01s007-4--c2", "f01s007-4--c3"]

    def test_the_introduction_promises_the_resume_the_cell_has(self):
        self.assertIn("finished items are kept", self.intro)
        self.assertNotIn("no per-item resume", self.intro)
        self.assertIn("DONE = resume_done(EXPECTED)", "\n".join(self.cells))

    def test_a_second_session_makes_only_what_the_first_did_not_finish(self):
        self.session(stop_after=1)
        first = self.manifest()
        self.assertEqual(first["status"], "INCOMPLETE")
        self.assertEqual(sorted(first["outputs"]), [self.KEYS[0] + ".png"])
        self.assertEqual(self.fakes.calls, [123])
        kept = (self.drive / (self.KEYS[0] + ".png")).read_bytes()
        row = self.rows()[0]
        self.assertEqual((row["key"], row["file"]), (self.KEYS[0], self.KEYS[0] + ".png"))
        self.assertEqual(row["facts"]["made_with"], {"revision": "rev-1", "transformer_precision": "bf16"})

        self.session()
        self.assertEqual(self.fakes.calls, [124, 125], "the finished candidate is not generated again")
        self.assertEqual((self.drive / (self.KEYS[0] + ".png")).read_bytes(), kept)
        m = self.manifest()
        self.assertEqual((m["status"], m["sessions"]), ("COMPLETE", 2))
        self.assertEqual(sorted(m["outputs"]), [k + ".png" for k in self.KEYS])
        # the manifest still names every candidate's seconds and peak memory, and says which came from before
        self.assertEqual(sorted(m["model"]["seconds_per_image"]), self.KEYS)
        self.assertEqual(sorted(m["model"]["peak_vram_gib"]), self.KEYS)
        self.assertEqual(m["model"]["resumed_items"], {self.KEYS[0]: "Fake GPU 80"})
        self.assertNotIn("resumed_items", first["model"])

    def test_a_changed_or_unlogged_picture_is_made_again(self):
        self.session(stop_after=2, manifest=False)
        a, b = (self.drive / (k + ".png") for k in self.KEYS[:2])
        original = a.read_bytes()
        a.write_bytes(b"changed after it was logged")
        lines = (self.drive / "progress.jsonl").read_text().splitlines()
        (self.drive / "progress.jsonl").write_text(lines[0] + "\n")   # the second picture's line is lost
        self.session()
        self.assertEqual(self.fakes.calls, [123, 124, 125])
        self.assertEqual(a.read_bytes(), original)
        self.assertTrue(b.is_file())
        self.assertEqual(self.manifest()["status"], "COMPLETE")
        self.assertNotIn("resumed_items", self.manifest()["model"])

    def test_a_picture_made_at_another_precision_or_revision_is_made_again(self):
        """One manifest names one revision and one transformer precision (refpipe-freeze reads the precision and refuses
        a reference edit that records no bf16 run), so a resumed session keeps only what was made the same way."""
        for name, second in (("precision", Fakes(vram_gib=40, gpu="Fake GPU 40")), ("revision", Fakes(revision="rev-2"))):
            with self.subTest(changed=name):
                for p in self.drive.iterdir():
                    if p.name != "inputs.zip":
                        p.unlink()
                self.session(stop_after=1, manifest=False)
                self.session(second)
                self.assertEqual(second.calls, [123, 124, 125])
                m = self.manifest()
                self.assertEqual(m["status"], "COMPLETE")
                self.assertNotIn("resumed_items", m["model"])
                self.assertEqual({r["facts"]["made_with"]["revision"] for r in self.rows()[1:]}, {second.revision})
                self.assertEqual(m["model"]["transformer_precision"], "int8" if name == "precision" else "bf16")

    def test_with_nothing_left_to_make_no_model_is_loaded(self):
        self.session(manifest=False)
        self.assertEqual(len(self.fakes.calls), 3)
        self.assertTrue(self.fakes.loads)
        self.session()
        self.assertEqual((self.fakes.loads, self.fakes.calls), ([], []))
        m = self.manifest()
        self.assertEqual(m["status"], "COMPLETE")
        self.assertIsNone(m["model"]["model_load_s"])
        self.assertEqual(sorted(m["model"]["resumed_items"]), self.KEYS)

    def test_the_manifest_records_the_model_load_seconds_of_a_session_that_loaded(self):
        self.session()
        load = self.manifest()["model"]["model_load_s"]
        self.assertIsInstance(load, float)
        self.assertGreaterEqual(load, 0.0)
        self.assertIn("model loaded in", "\n".join(self.cells))

    def test_a_masked_item_keeps_its_mask_facts_across_sessions(self):
        mask = {"boxes": [[10, 10, 30, 30]], "grow": 2, "feather": 2}
        self.load(self.build(te.item(candidates=2, mask=mask), job_id="edit-masked"))
        self.session(stop_after=1)
        self.session()
        self.assertEqual(self.fakes.calls, [124])
        m = self.manifest()
        self.assertEqual(m["status"], "COMPLETE")
        self.assertEqual(sorted(m["model"]["mask_items"]), ["f01s007-4--c1", "f01s007-4--c2"])
        for facts in m["model"]["mask_items"].values():
            self.assertEqual((facts["boxes"], facts["outside_px"]), (mask["boxes"], 0))

    def test_a_masked_candidate_that_changed_a_pixel_outside_its_mask_is_never_written(self):
        """The cell's own last check (audit of 16 Dec 2026: only a text-order test covered it). The second candidate's
        paste comes back with one channel of one pixel changed far outside its mask: its file is never written, it
        is not journaled as finished, and the manifest says how many pixels leaked and is not COMPLETE."""
        mask = {"boxes": [[10, 10, 30, 30]], "grow": 2, "feather": 2}
        self.load(self.build(te.item(candidates=2, mask=mask), job_id="edit-leaked"))
        good, bad = "f01s007-4--c1", "f01s007-4--c2"

        def leak_the_second(g, seed):
            real = getattr(g["masked_paste"], "cell_own", g["masked_paste"])   # the cell's own paste, wrapped per item

            def paste(generated, src, boxes, grow, feather):
                out = np.asarray(real(generated, src, boxes, grow, feather)).copy()
                if seed == 124:
                    out[0, 0, 1] ^= 1   # the smallest change there is, more than grow + feather px from the box
                return Image.fromarray(out)
            paste.cell_own = real
            g["masked_paste"] = paste

        fakes = Fakes()
        fakes.on_inpaint = leak_the_second
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            self.session(fakes)
        self.assertEqual(fakes.calls, [123, 124])   # both were generated; only the paste of the second leaked
        self.assertTrue((self.drive / (good + ".png")).is_file())
        self.assertFalse((self.drive / (bad + ".png")).exists(), "a leaked candidate must never reach the disk")
        self.assertEqual([p.name for p in self.drive.iterdir() if bad in p.name], [])   # under no other name either
        self.assertIn(f"NOT WRITTEN: {bad} changed 1 pixel(s) outside its mask", said.getvalue())
        self.assertNotIn(f"wrote {bad}", said.getvalue())
        m = self.manifest()
        self.assertEqual(m["status"], "INCOMPLETE")   # import refuses the folder: an expected candidate is missing
        self.assertEqual(sorted(m["outputs"]), [good + ".png"])
        items = m["model"]["mask_items"]
        self.assertEqual((items[good]["outside_px"], items[bad]["outside_px"]), (0, 1))   # reported, with its count
        self.assertEqual(items[bad]["boxes"], mask["boxes"])
        self.assertEqual(sorted(m["model"]["seconds_per_image"]), [good])
        self.assertEqual([r["key"] for r in self.rows() if r.get("file")], [good])   # never journaled as finished
        # the source the candidate was compared with is unchanged, and a later session makes the item again
        self.session()
        self.assertEqual(self.fakes.calls, [124])
        m = self.manifest()
        self.assertEqual(m["status"], "COMPLETE")
        self.assertEqual(m["model"]["mask_items"][bad]["outside_px"], 0)
        self.assertTrue((self.drive / (bad + ".png")).is_file())

    # --- placement (a benchmark trial: the whole pipeline on the GPU instead of model CPU offload) ---

    def test_by_default_the_pipelines_offload_and_job_json_names_no_placement(self):
        mask = {"boxes": [[10, 10, 30, 30]], "grow": 2, "feather": 2}
        job = self.build(te.item(candidates=1, mask=mask), job_id="edit-default-placement")
        self.assertNotIn("placement", job_json(job))
        self.load(job)
        self.session()
        self.assertEqual(self.fakes.placed, [("Pipe", "offload"), ("Inpaint", "offload")])
        self.assertEqual(self.manifest()["model"]["offload"], "enable_model_cpu_offload")

    def test_placement_gpu_keeps_the_whole_pipeline_on_the_gpu(self):
        mask = {"boxes": [[10, 10, 30, 30]], "grow": 2, "feather": 2}
        job = self.build(te.item(candidates=2, mask=mask), job_id="edit-gpu-placement", placement="gpu",
                         min_vram_gib=70)
        self.assertEqual(job_json(job)["placement"], "gpu")
        self.load(job)
        self.session(stop_after=1)
        self.session()   # a resume of such a job keeps what the first session made
        self.assertEqual(self.fakes.calls, [124])
        self.assertEqual(self.fakes.placed, [("Pipe", "cuda")], "no offload hooks on either pipeline")
        m = self.manifest()
        self.assertEqual((m["status"], m["model"]["offload"]), ("COMPLETE", "none (whole pipeline on the GPU)"))
        for facts in m["model"]["mask_items"].values():
            self.assertEqual(facts["outside_px"], 0)

    def test_placement_gpu_falls_back_to_offload_when_the_transformer_is_quantized(self):
        # MIN_VRAM_GIB stops a real run on such a GPU before this cell; the cell still never puts a quantized load there
        job = self.build(te.item(candidates=1), job_id="edit-gpu-small", placement="gpu", min_vram_gib=70)
        self.load(job)
        self.session(Fakes(vram_gib=40, gpu="Fake GPU 40"))
        self.assertEqual(self.fakes.placed, [("Pipe", "offload")])
        self.assertEqual(self.manifest()["model"]["offload"], "enable_model_cpu_offload")

    def test_placement_is_refused_when_unknown_or_built_for_a_small_gpu(self):
        with self.assertRaisesRegex(ValueError, "placement must be one of offload, gpu"):
            self.build(te.item(), job_id="edit-bad-placement", placement="cuda")
        with self.assertRaisesRegex(ValueError, "min_vram_gib"):
            self.build(te.item(), job_id="edit-gpu-no-floor", placement="gpu")


class RetouchResumeTests(ResumeCase):
    def setUp(self):
        super().setUp()
        tr.imported_stills(self.record, "stills-film-01-r5", "film-01",
                           {"f01s007-4.png": tr.png((1, 2, 3)), "f01s008-1.png": tr.png((4, 5, 6))})
        tr.imported_stills(self.record, tr.SOURCE_JOB, "film-01", {tr.SOURCE_FILE: tr.png()})
        self.load(colab_jobs.build_job("retouch", self.record, {"target": "film-01", "items": [tr.item()]},
                                       self.ledger, tr.RATES, self.out, month="2026-11"))

    KEYS = ["f01s007-4--c1", "f01s007-4--c2", "f01s007-4--c3"]

    def test_the_introduction_promises_the_resume_the_cell_has(self):
        self.assertIn("finished items are kept", self.intro)
        self.assertNotIn("no per-item resume", self.intro)

    def test_a_second_session_makes_only_what_the_first_did_not_finish(self):
        self.session(stop_after=1)
        self.assertEqual(self.manifest()["status"], "INCOMPLETE")
        self.assertEqual(self.fakes.calls, [123])
        kept = (self.drive / (self.KEYS[0] + ".png")).read_bytes()
        self.session()
        self.assertEqual(self.fakes.calls, [124, 125])
        self.assertEqual((self.drive / (self.KEYS[0] + ".png")).read_bytes(), kept)
        m = self.manifest()
        self.assertEqual((m["status"], m["sessions"]), ("COMPLETE", 2))
        self.assertEqual(sorted(m["model"]["seconds_per_image"]), self.KEYS)
        self.assertEqual(m["model"]["resumed_items"], {self.KEYS[0]: "Fake GPU 80"})
        self.assertIsInstance(m["model"]["model_load_s"], float)

    def test_a_picture_made_with_another_revision_is_made_again(self):
        self.session(stop_after=1, manifest=False)
        second = Fakes(revision="rev-2")
        self.session(second)
        self.assertEqual(second.calls, [123, 124, 125])
        self.assertNotIn("resumed_items", self.manifest()["model"])

    def test_a_mask_made_again_takes_its_candidates_with_it(self):
        """A candidate is its source outside ITS mask: when the mask file is no longer the logged one, the mask is made
        again and so is every candidate cut with the old one."""
        self.session(stop_after=2, manifest=False)
        (self.drive / "f01s007-4--mask.png").write_bytes(b"not the logged mask")
        self.session()
        self.assertEqual(self.fakes.calls, [123, 124, 125])
        m = self.manifest()
        self.assertEqual(m["status"], "COMPLETE")
        self.assertNotIn("resumed_items", m["model"])
        self.assertIn("f01s007-4--mask.png", m["outputs"])

    def test_a_kept_mask_is_not_computed_again(self):
        self.session(stop_after=1, manifest=False)
        before = (self.drive / "f01s007-4--mask.png").read_bytes()
        with patch.object(Fakes, "modules", self.without_segmenter(Fakes.modules)):
            self.session()
        self.assertEqual((self.drive / "f01s007-4--mask.png").read_bytes(), before)
        self.assertEqual(self.manifest()["status"], "COMPLETE")

    @staticmethod
    def without_segmenter(modules):
        def patched(fakes):
            mods = modules(fakes)

            def refuse(*a, **k):
                raise AssertionError("the mask model was loaded although every mask was kept")
            mods["transformers"].CLIPSegProcessor = types.SimpleNamespace(from_pretrained=refuse)
            mods["transformers"].CLIPSegForImageSegmentation = types.SimpleNamespace(from_pretrained=refuse)
            return mods
        return patched

    def test_with_nothing_left_to_make_the_inpainting_model_is_not_loaded(self):
        self.session(manifest=False)
        self.session()
        self.assertEqual((self.fakes.loads, self.fakes.calls), ([], []))
        m = self.manifest()
        self.assertEqual(m["status"], "COMPLETE")
        self.assertIsNone(m["model"]["model_load_s"])


if __name__ == "__main__":
    unittest.main()
