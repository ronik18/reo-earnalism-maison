"""Edit: instruction-following repair of held film shots with Qwen-Image-Edit-2511 (Apache-2.0).

Open text-to-image models drew some shots wrong in ways a mask cannot fix: a child widow with a
bindi or jewellery or looking too young, a judge with a beard, the Giant at the wrong scale, snow
inside a room, fruit out of season, palms missing their reverent marks. Owner 2026-11-25: fix
them with an instruction-following image editor (the still to edit first, then up to two
reference images), as candidates, then review and pick. The model has a real negative prompt and
"remove ..." instructions are the point, so the positive-only wording rule does not apply."""
import contextlib
import hashlib
import io
import json
import math
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageStat

from eav import cli, colab_jobs, exchange, importcheck, importer
from eav.budget import MARGIN, Ledger
from eav.importer import ImportHeld
from eav.record import Record

RATES = {k: {"s_per_step": 1.0, "units_per_hour": 10.0, "decode_s": 30, "export_s": 20}
         for k in ("narration", "stills", "music", "retouch", "edit")}
RATES["edit"]["units_per_hour_a100"] = 4.5     # an A100 run (min_vram_gib 30) is priced at the A100 rate
BASE_JOB = "stills-film-01-r5"
CAND_JOB = "stills-film-01-r9"
RETOUCH_JOB = "retouch-film-01-r1"
TOUCHUP_JOB = "touchup-film-01-r1"
OTHER_FILM_JOB = "stills-film-02-r1"
SOURCE_FILE = "f01s007-4--c2.png"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def png(colour=(200, 120, 90), size=(64, 48)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, format="PNG")
    return buf.getvalue()


def imported(rec, kind, job_id, target, files: dict):
    """An imported image job exactly as the record keeps one (target, artifacts, accepted)."""
    rec.event("cli", "job_target", {"job_id": job_id, "target": target, "kind": kind})
    folder = rec.root / kind / job_id
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (folder / name).write_bytes(data)
        art = f"{kind}_mask" if name.endswith("--mask.png") else kind
        rec.add_artifact(art, folder / name, {"job_id": job_id, "job_kind": kind})
    rec.event("import", "accepted", {"job_id": job_id, "kind": kind})


def item(**over):
    base = {"key": "f01s007-4", "source": {"job": CAND_JOB, "file": SOURCE_FILE},
            "refs": [{"job": BASE_JOB, "file": "f01s008-1.png"}],
            "instruction": "Remove the red dot from her forehead and the gold studs from her ears; "
                           "she is a fourteen-year-old widow in a plain white cotton sari.",
            "negative": "bindi, jewellery, earrings, coloured sari border, adult face",
            "seed": 123, "candidates": 2, "steps": 40, "true_cfg_scale": 4.0}
    base.update(over)
    return base


class EditBuildTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.record = Record.create(self.root / "rec", "bicharak", {"x": 1})
        self.ledger = Ledger(self.root / "ledger.json")
        self.out = self.root / "rec" / "jobs"
        self.out.mkdir()
        self.source = png()
        self.ref = png((4, 5, 6))
        imported(self.record, "stills", BASE_JOB, "film-01",
                 {"f01s007-4.png": png((1, 2, 3)), "f01s008-1.png": self.ref})
        imported(self.record, "stills", CAND_JOB, "film-01",
                 {SOURCE_FILE: self.source, "f01s007-4--c1.png": png((9, 9, 9))})
        imported(self.record, "retouch", RETOUCH_JOB, "film-01",
                 {"f01s008-1--c1.png": png((7, 7, 7)), "f01s008-1--mask.png": png((255, 255, 255))})
        imported(self.record, "touchup", TOUCHUP_JOB, "film-01",
                 {"f01s007-4--c1.png": png((8, 8, 8)), "f01s007-4--mask.png": png((0, 0, 0))})
        imported(self.record, "stills", OTHER_FILM_JOB, "film-02", {"f02s001-1.png": png((3, 3, 3))})

    def build(self, *items, **spec):
        return colab_jobs.build_job("edit", self.record,
                                    {"target": "film-01", "items": list(items) or [item()], **spec},
                                    self.ledger, RATES, self.out, month="2026-11")

    def refused(self, *items, words=(), **spec):
        with self.assertRaises(ValueError) as caught:
            self.build(*items, **spec)
        for w in words:
            self.assertIn(w, str(caught.exception))
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertEqual(self.ledger._load(), [])
        return str(caught.exception)

    def payload(self, r):
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            return json.loads(z.read("job.json")), {n: z.read(n) for n in z.namelist()}

    def src(self, r):
        nb = json.loads(Path(r["notebook"]).read_text())
        return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]

    # --- spec validation ----------------------------------------------------------------------
    def test_a_valid_spec_builds_one_item_per_candidate_with_source_and_refs_inside(self):
        r = self.build()
        job, files = self.payload(r)
        self.assertEqual(job["kind"], "edit")
        self.assertEqual(job["model"], colab_jobs.EDIT_REPO)
        self.assertEqual([(i["key"], i["seed"]) for i in job["items"]],
                         [("f01s007-4--c1", 123), ("f01s007-4--c2", 124)])
        first = job["items"][0]
        self.assertEqual((first["base"], first["candidate"], first["steps"], first["true_cfg_scale"]),
                         ("f01s007-4", 1, 40, 4.0))
        self.assertEqual(first["source_sha256"], sha(self.source))
        self.assertEqual(files[first["source"]], self.source)
        self.assertEqual(first["source_job"], CAND_JOB)
        self.assertEqual(len(first["refs"]), 1)
        ref = first["refs"][0]
        self.assertEqual((ref["job"], ref["file"], ref["sha256"]), (BASE_JOB, "f01s008-1.png", sha(self.ref)))
        self.assertEqual(files[ref["member"]], self.ref)
        self.assertTrue(first["instruction"].startswith("Remove the red dot"))
        self.assertTrue(first["instruction"].endswith(colab_jobs.EDIT_KEEP))
        self.assertEqual(first["negative"], "bindi, jewellery, earrings, coloured sari border, adult face")
        self.assertEqual(sorted(files), sorted(["job.json", first["source"], ref["member"]]))

    def test_the_notebook_says_an_edit_job_has_no_per_item_resume(self):
        """The edit cell keeps no progress journal, so the introduction must not promise that finished items are kept."""
        r = self.build()
        nb = json.loads(Path(r["notebook"]).read_text())
        intro = "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "markdown")
        self.assertIn("an edit job has no per-item resume", intro)
        self.assertIn("starts again at its first item", intro)
        self.assertNotIn("finished items are kept", intro)
        # when the cell gains a journal, the introduction must change with it
        self.assertNotIn("resume_done(EXPECTED)", "\n".join(self.src(r)))

    def test_sources_may_come_from_retouch_and_touchup_jobs_and_refs_from_any_film(self):
        r = self.build(item(source={"job": TOUCHUP_JOB, "file": "f01s007-4--c1.png"},
                            refs=[{"job": RETOUCH_JOB, "file": "f01s008-1--c1.png"},
                                  {"job": OTHER_FILM_JOB, "file": "f02s001-1.png"}]))
        job, files = self.payload(r)
        self.assertEqual(job["items"][0]["source_job"], TOUCHUP_JOB)
        self.assertEqual([x["job"] for x in job["items"][0]["refs"]], [RETOUCH_JOB, OTHER_FILM_JOB])
        self.build(item(key="f01s008-1", source={"job": RETOUCH_JOB, "file": "f01s008-1--c1.png"}, refs=[]),
                   job_id="edit-b")

    def test_an_imported_edit_output_may_be_the_source_of_another_edit(self):
        fixed = png((11, 22, 33))
        imported(self.record, "edit", "edit-identity", "film-01", {"f01s007-4--c2.png": fixed})
        r = self.build(item(source={"job": "edit-identity", "file": "f01s007-4--c2.png"}, refs=[]))
        job, files = self.payload(r)
        self.assertEqual(job["items"][0]["source_job"], "edit-identity")
        self.assertEqual(files[job["items"][0]["source"]], fixed)
        imported(self.record, "edit", "edit-other-film", "film-02", {"f01s007-4--c1.png": fixed})
        with self.assertRaises(ValueError) as caught:
            self.build(item(source={"job": "edit-other-film", "file": "f01s007-4--c1.png"}), job_id="edit-c")
        self.assertIn("edit-other-film", str(caught.exception))

    def test_no_refs_is_allowed_and_more_than_two_is_refused(self):
        three = [{"job": BASE_JOB, "file": "f01s008-1.png"}] * 3
        self.refused(item(refs=three), words=("refs",))
        self.refused(item(refs={"job": BASE_JOB}), words=("refs",))
        self.build(item(refs=[]))
        self.build(item(refs=None), job_id="edit-b")

    def test_a_source_or_ref_whose_bytes_differ_from_the_record_is_refused(self):
        (self.record.root / "stills" / BASE_JOB / "f01s008-1.png").write_bytes(png((0, 0, 0)))
        self.refused(words=("sha256", "f01s008-1.png"))
        (self.record.root / "stills" / BASE_JOB / "f01s008-1.png").write_bytes(self.ref)
        (self.record.root / "stills" / CAND_JOB / SOURCE_FILE).write_bytes(png((0, 0, 0)))
        self.refused(words=("sha256", SOURCE_FILE))

    def test_a_source_that_is_not_a_recorded_image_of_this_film_is_refused(self):
        self.refused(item(source={"job": "stills-nope", "file": SOURCE_FILE}), words=("stills-nope",))
        self.refused(item(source={"job": CAND_JOB, "file": "f01s007-4--c7.png"}),
                     words=("f01s007-4--c7.png",))
        self.refused(item(source={"job": TOUCHUP_JOB, "file": "f01s007-4--mask.png"}),
                     words=("f01s007-4--mask.png",))
        self.refused(item(source={"job": CAND_JOB, "file": "../x/" + SOURCE_FILE}), words=("x",))
        # a recorded image, but of another film
        self.refused(item(key="f01s007-4", source={"job": OTHER_FILM_JOB, "file": "f02s001-1.png"}),
                     words=(OTHER_FILM_JOB,))
        # built but never imported, and imported then closed
        self.record.event("cli", "job_target", {"job_id": "stills-x", "target": "film-01", "kind": "stills"})
        self.refused(item(source={"job": "stills-x", "file": SOURCE_FILE}), words=("stills-x",))
        self.record.event("job", "closed", {"job_id": CAND_JOB})
        self.refused(words=(CAND_JOB,))

    def test_a_ref_that_is_not_a_recorded_image_is_refused(self):
        for ref, word in (({"job": BASE_JOB, "file": "nope.png"}, "nope.png"),
                          ({"job": "stills-nope", "file": "f01s008-1.png"}, "stills-nope"),
                          ({"job": RETOUCH_JOB, "file": "f01s008-1--mask.png"}, "--mask"),
                          ({"file": "f01s008-1.png"}, "ref"), ("f01s008-1.png", "ref")):
            with self.subTest(ref=ref):
                self.refused(item(refs=[ref]), words=(word,))

    def test_a_key_outside_the_film_or_not_the_sources_key_is_refused(self):
        self.refused(item(key="f09s001-1"), words=("f09s001-1",))
        self.refused(item(key="f01s008-1"), words=("f01s008-1",))  # source is f01s007-4's file
        self.refused(item(key="f01s007-4--c1"), words=("--cN",))
        self.refused(item(), item(), words=("twice",))
        self.refused(item(), target="film-03", words=("film-03",))

    def test_limits_on_candidates_steps_cfg_and_instruction(self):
        for bad, words in ((item(candidates=0), "candidates"), (item(candidates=5), "candidates"),
                           (item(candidates=True), "candidates"),
                           (item(steps=7), "steps"), (item(steps=51), "steps"), (item(steps=40.0), "steps"),
                           (item(steps=True), "steps"),
                           (item(true_cfg_scale=0.5), "true_cfg_scale"),
                           (item(true_cfg_scale="4"), "true_cfg_scale"),
                           (item(instruction=""), "instruction"), (item(instruction=None), "instruction"),
                           (item(instruction="x" * 901), "900"),
                           (item(negative="x" * 901), "900"), (item(negative=3), "negative"),
                           (item(seed="1"), "seed"),
                           (item(instruction="make it a photorealistic photograph"), "house style")):
            with self.subTest(bad={k: v for k, v in bad.items() if k not in ("refs", "source")}):
                self.refused(bad, words=(words,))
        self.build(item(candidates=1, steps=8, instruction="x" * 900, negative="y" * 900))
        self.build(item(candidates=4, steps=50), job_id="edit-b")

    def test_defaults_for_steps_cfg_negative_and_candidates(self):
        it = item()
        for k in ("steps", "true_cfg_scale", "negative", "candidates", "refs"):
            it.pop(k)
        job, _ = self.payload(self.build(it))
        self.assertEqual(len(job["items"]), 1)
        first = job["items"][0]
        self.assertEqual((first["steps"], first["true_cfg_scale"], first["negative"], first["refs"]),
                         (colab_jobs.EDIT_DEFAULT_STEPS, 4.0, " ", []))

    def test_the_positive_only_wording_rule_does_not_apply_to_edits(self):
        """Exempt by design: the model has a real negative prompt and edits say what to remove."""
        r = self.build(item(instruction="Remove the beard: no beard, not a moustache, without stubble; "
                                        "he isn't old.",
                            negative="no snow indoors, nothing out of season"))
        first = self.payload(r)[0]["items"][0]
        self.assertTrue(first["instruction"].startswith("Remove the beard: no beard"))
        self.assertEqual(first["negative"], "no snow indoors, nothing out of season")
        # the style words stay allowed in the negative prompt (that is what it is for)
        self.build(item(negative="photorealistic, photograph, 3D render"), job_id="edit-b")

    def test_only_the_pinned_edit_model_is_allowed(self):
        self.refused(model="Qwen/Qwen-Image-Edit-2509", words=("edit",))
        self.refused(model="black-forest-labs/FLUX.1-dev", words=("forbidden",))
        self.build(model=colab_jobs.EDIT_REPO)

    # --- job build ----------------------------------------------------------------------------
    def test_the_forecast_is_reserved_and_follows_candidates_and_steps(self):
        one = self.build(item(candidates=1, steps=40))
        self.assertAlmostEqual(self.ledger.spent("bicharak", "2026-11"), one["forecast_units"])
        rate = RATES["edit"]
        per_step = rate["s_per_step"] * MARGIN / 3600 * rate["units_per_hour"]
        two = self.build(item(candidates=2, steps=40), job_id="edit-b")
        self.assertAlmostEqual(two["forecast_units"] - one["forecast_units"], 40 * per_step)
        # mixed steps: steps x images never falls below the job's real step total
        mixed = self.build(item(candidates=1, steps=8),
                           item(key="f01s008-1", source={"job": BASE_JOB, "file": "f01s008-1.png"},
                                refs=[], candidates=2, steps=50), job_id="edit-c")
        compute = colab_jobs.derive_compute("edit", {"items": [item(candidates=1, steps=8),
                                                               item(candidates=2, steps=50)]}, RATES, 3)
        self.assertEqual((compute["items"], compute["steps"]), (3, math.ceil((8 + 100) / 3)))
        self.assertGreaterEqual(compute["steps"] * compute["items"], 108)
        self.assertAlmostEqual(mixed["forecast_units"] - one["forecast_units"],
                               (compute["steps"] * 3 - 40) * per_step)
        ev = self.record.data["events"][-1]
        self.assertEqual((ev["stage"], ev["result"], ev["detail"]["kind"]), ("job", "built", "edit"))
        build = json.loads(Path(two["manifest"]).read_text())
        self.assertEqual(build["model"]["repo"], colab_jobs.EDIT_REPO)
        self.assertEqual(build["licences"], {"recorded": {colab_jobs.EDIT_REPO: "apache-2.0"},
                                             "allowlist": ["apache-2.0"]})
        self.assertEqual(build["diffusers"], colab_jobs.EDIT_DIFFUSERS)

    def test_rates_are_measured_at_the_reference_steps_and_never_defaulted(self):
        rates = {k: v for k, v in RATES.items() if k != "edit"}
        with self.assertRaises(ValueError):
            colab_jobs.build_job("edit", self.record, {"target": "film-01", "items": [item()]},
                                 self.ledger, rates, self.out, month="2026-11")
        rates = {**RATES, "edit": {**RATES["edit"], "steps": 30}}
        with self.assertRaises(ValueError) as caught:
            colab_jobs.build_job("edit", self.record, {"target": "film-01", "items": [item()]},
                                 self.ledger, rates, self.out, month="2026-11")
        self.assertIn(str(colab_jobs.EDIT_RATE_STEPS), str(caught.exception))
        rates = {**RATES, "edit": {**RATES["edit"], "steps": colab_jobs.EDIT_RATE_STEPS}}
        colab_jobs.build_job("edit", self.record, {"target": "film-01", "items": [item()]},
                             self.ledger, rates, self.out, month="2026-11")
        self.assertEqual(self.ledger._load()[-1]["state"], "reserved")

    def test_the_notebook_has_the_guards_gpu_check_licence_allowlist_and_pipeline_preflight(self):
        cells = self.src(self.build())
        src = "\n".join(cells)
        self.assertEqual(cells[0], "RUN = False")
        for c in cells[1:]:
            self.assertIn("RUN is not True", c)
        gpu = next(i for i, c in enumerate(cells) if "nvidia-smi" in c)
        access = next(i for i, c in enumerate(cells) if "auth_check(MODEL_REPO" in c)
        licence = next(i for i, c in enumerate(cells) if "LICENCE_ALLOWLIST" in c and "card" in c)
        preflight = next(i for i, c in enumerate(cells) if "EDIT_PIPELINE" in c and "pip" in c)
        clock = next(i for i, c in enumerate(cells) if "STOP_GUARD" in c)
        generate = next(i for i, c in enumerate(cells) if "enable_model_cpu_offload()" in c)
        self.assertLess(gpu, access)
        self.assertLess(access, licence)
        self.assertLess(licence, preflight)
        self.assertLess(preflight, clock)
        self.assertLess(clock, generate)
        self.assertIn("LICENCE_ALLOWLIST = ('apache-2.0',)", src)
        self.assertIn("LICENCE_REPOS = (MODEL_REPO,)", src)
        self.assertIn(f"MODEL_REPO = {colab_jobs.EDIT_REPO!r}", src)
        self.assertIn(f"DIFFUSERS_PIN = {colab_jobs.EDIT_DIFFUSERS!r}", src)
        self.assertIn("EDIT_PIPELINE = 'QwenImageEditPlusPipeline'", src)
        self.assertIn("QwenImageEditPlusPipeline", cells[generate])
        self.assertIn('bnb_4bit_quant_type="nf4"', cells[generate])
        self.assertIn("BF16_FROM_GIB = 70", src)
        self.assertIn("INT8_FROM_GIB = 30", src)
        self.assertNotIn("NF4_BELOW_GIB", src)
        self.assertIn("negative_prompt=", cells[generate])
        self.assertIn("true_cfg_scale=", cells[generate])
        self.assertIn('logging.getLogger("bitsandbytes', cells[generate])
        self.assertIn("per image", cells[generate])
        self.assertIn('EXPECTED = [i["key"] + ".png" for i in JOB["items"]]', src)
        self.assertIn("if not may_start(last):", src)
        self.assertIn("exchange.json", src)
        self.assertIn("source_sha256", src)
        self.assertNotIn("MASK_REPO", src)

    def run_licence(self, licences):
        cells = self.src(self.build())
        config = next(c for c in cells if "DRIVE_JOB_DIR =" in c)
        cell = next(c for c in cells if "LICENCE_ALLOWLIST" in c and "card" in c)
        seen = []

        class Api:
            def auth_check(self, repo, token=None):
                pass

            def model_info(self, repo, token=None):
                seen.append(repo)
                return types.SimpleNamespace(card_data={"license": licences[repo]}, tags=[])
        hub = types.ModuleType("huggingface_hub")
        hub.HfApi = Api
        g = {"RUN": True}
        exec(config, g)
        out = io.StringIO()
        with patch.dict(sys.modules, {"huggingface_hub": hub}), contextlib.redirect_stdout(out):
            exec(cell, g)
        return seen, out.getvalue(), g

    def test_the_licence_preflight_allows_only_apache_2_0(self):
        seen, printed, g = self.run_licence({colab_jobs.EDIT_REPO: "apache-2.0"})
        self.assertEqual(seen, [colab_jobs.EDIT_REPO])
        self.assertIn("apache-2.0", printed)
        self.assertEqual(g["LICENCES"], {colab_jobs.EDIT_REPO: "apache-2.0"})
        for bad in ("openrail++", "mit", "other", None):
            with self.subTest(licence=bad), self.assertRaises(RuntimeError):
                self.run_licence({colab_jobs.EDIT_REPO: bad})

    def run_preflight(self, diffusers_module):
        cells = self.src(self.build())
        config = next(c for c in cells if "DRIVE_JOB_DIR =" in c)
        cell = next(c for c in cells if "EDIT_PIPELINE" in c and "pip" in c)
        g = {"RUN": True}
        exec(config, g)
        calls = []
        out = io.StringIO()
        with patch.dict(sys.modules, {"diffusers": diffusers_module}), \
                patch("subprocess.run", lambda *a, **k: calls.append(a[0])), \
                contextlib.redirect_stdout(out):
            exec(cell, g)
        return calls, out.getvalue()

    def fake_diffusers(self, pipeline=True, zero_cond_t=True, inpaint=True):
        mod = types.ModuleType("diffusers")
        mod.__version__ = "0.37.0"

        class Transformer:
            if zero_cond_t:
                def __init__(self, num_layers=60, zero_cond_t=False):
                    pass
            else:
                def __init__(self, num_layers=60):
                    pass
        mod.QwenImageTransformer2DModel = Transformer
        if pipeline:
            mod.QwenImageEditPlusPipeline = type("QwenImageEditPlusPipeline", (), {})
        if inpaint:
            mod.QwenImageEditInpaintPipeline = type("QwenImageEditInpaintPipeline", (), {})
        return mod

    def test_the_pipeline_preflight_installs_the_pin_and_refuses_a_diffusers_without_the_class(self):
        calls, printed = self.run_preflight(self.fake_diffusers())
        self.assertIn(colab_jobs.EDIT_DIFFUSERS, calls[0])
        self.assertIn("0.37.0", printed)
        with self.assertRaises(RuntimeError) as caught:
            self.run_preflight(self.fake_diffusers(pipeline=False))
        self.assertIn("QwenImageEditPlusPipeline", str(caught.exception))
        with self.assertRaises(RuntimeError) as caught:
            self.run_preflight(self.fake_diffusers(zero_cond_t=False))
        self.assertIn("zero_cond_t", str(caught.exception))
        with self.assertRaises(RuntimeError) as caught:   # the canvas outpaint's pipeline, before any download
            self.run_preflight(self.fake_diffusers(inpaint=False))
        self.assertIn("QwenImageEditInpaintPipeline", str(caught.exception))

    def helpers(self):
        template = (colab_jobs._TEMPLATES / "edit_cell.py.txt").read_text()
        ns = {}
        exec(template[template.index("# --- helpers"):template.index("# --- end helpers")], ns)
        return ns

    def test_precision_by_vram_bf16_from_70_int8_from_30_else_nf4(self):
        # the first L4 run (NF4 everywhere) came out grainy and washed: 4-bit is the last resort
        ns = self.helpers()
        for gib, want in ((22.5, "nf4"), (29.9, "nf4"), (30.0, "int8"), (39.4, "int8"),
                          (69.9, "int8"), (70.0, "bf16"), (79.3, "bf16")):
            self.assertEqual(ns["precision_for"](gib, 70, 30), want, gib)
        self.assertEqual((colab_jobs.EDIT_BF16_FROM_GIB, colab_jobs.EDIT_INT8_FROM_GIB), (70, 30))

    def test_quantized_loads_keep_the_sensitive_modules_bf16_and_print_them(self):
        # input/output projections, timestep/text embedding and the final norm of
        # QwenImageTransformer2DModel at diffusers 0.37.0 stay bf16 in the int8 and nf4 loads
        self.assertEqual(colab_jobs.EDIT_SKIP_MODULES,
                         ("img_in", "txt_in", "time_text_embed", "norm_out", "proj_out"))
        cells = self.src(self.build())
        src = "\n".join(cells)
        generate = next(c for c in cells if "enable_model_cpu_offload()" in c)
        self.assertIn(f"SKIP_MODULES = {list(colab_jobs.EDIT_SKIP_MODULES)!r}", src)
        self.assertIn("load_in_8bit=True", generate)
        self.assertIn("load_in_4bit=True", generate)
        self.assertEqual(generate.count("llm_int8_skip_modules=SKIPPED"), 2)
        self.assertIn('if PRECISION == "int8":', generate)
        self.assertIn('elif PRECISION == "nf4":', generate)
        self.assertIn('print("kept in bf16 (not quantized):"', generate)
        self.assertIn('"transformer_kept_bf16": SKIPPED', generate)
        self.assertIn("enable_model_cpu_offload()", generate)
        ns = self.helpers()
        self.assertEqual(ns["kept_bf16"]("bf16", ["img_in"]), [])
        self.assertEqual(ns["kept_bf16"]("int8", ("img_in", "proj_out")), ["img_in", "proj_out"])
        self.assertEqual(ns["kept_bf16"]("nf4", ("img_in",)), ["img_in"])

    def test_the_vae_decodes_in_float32(self):
        generate = next(c for c in self.src(self.build()) if "enable_model_cpu_offload()" in c)
        self.assertIn("pipe.vae.to(torch.float32)", generate)
        self.assertIn('output_type="latent"', generate)
        self.assertIn("pipe.vae.to(torch.bfloat16)", generate)  # the inputs' encode stays bf16
        self.assertLess(generate.index("pipe.vae.to(torch.float32)"),
                        generate.index("pipe.vae.decode("))
        self.assertIn('"vae_decode": "float32"', generate)

    # --- min_vram_gib ------------------------------------------------------------------------
    def config(self, r):
        return next(c for c in self.src(r) if "DRIVE_JOB_DIR =" in c)

    def test_min_vram_gib_defaults_to_0_and_is_written_to_the_notebook_and_manifest(self):
        r = self.build()
        self.assertIn("MIN_VRAM_GIB = 0\n", self.config(r))
        self.assertEqual(json.loads(Path(r["manifest"]).read_text())["min_vram_gib"], 0)
        r = self.build(job_id="edit-a100", min_vram_gib=30)
        self.assertIn("MIN_VRAM_GIB = 30\n", self.config(r))
        self.assertEqual(json.loads(Path(r["manifest"]).read_text())["min_vram_gib"], 30)
        nb = json.loads(Path(r["notebook"]).read_text())
        self.assertEqual(nb["metadata"]["colab"]["gpuType"], "A100")
        self.build(job_id="edit-80", min_vram_gib=80)

    def test_min_vram_gib_must_be_an_integer_from_0_to_80(self):
        for bad in (-1, 81, 40.5, True, "40", None):
            with self.subTest(value=bad):
                self.refused(min_vram_gib=bad, words=("min_vram_gib", "0 to 80"))

    def gpu_cell(self, min_gib, mib):
        cells = self.src(self.build(job_id=f"edit-v{min_gib}-{mib}", min_vram_gib=min_gib))
        cell = next(c for c in cells if "nvidia-smi" in c)
        calls = []

        def run(args, **kw):
            calls.append(list(args))
            out = "GPU 0: NVIDIA A100" if "-L" in args else f"{mib}\n"
            return types.SimpleNamespace(returncode=0, stdout=out)
        out = io.StringIO()
        with patch("shutil.which", return_value="/usr/bin/nvidia-smi"), \
                patch("subprocess.run", run), contextlib.redirect_stdout(out):
            exec(cell, {"RUN": True, "MIN_VRAM_GIB": min_gib})
        return calls, out.getvalue()

    def test_the_gpu_cell_refuses_a_gpu_below_min_vram_gib_before_any_download(self):
        with self.assertRaises(RuntimeError) as caught:
            self.gpu_cell(30, 23034)  # an L4
        msg = str(caught.exception)
        self.assertIn("needs an A100 or larger: Runtime -> Change runtime type -> A100", msg)
        self.assertIn("22.5 GiB", msg)
        self.assertIn("30 GiB", msg)
        calls, printed = self.gpu_cell(30, 40960)  # an A100 40 GB
        self.assertIn("40.0 GiB", printed)
        calls, printed = self.gpu_cell(0, 23034)  # no minimum: memory is not queried
        self.assertFalse(any("--query-gpu=memory.total" in " ".join(c) for c in calls))
        cells = self.src(self.build(job_id="edit-order", min_vram_gib=30))
        gpu = next(i for i, c in enumerate(cells) if "nvidia-smi" in c)
        access = next(i for i, c in enumerate(cells) if "auth_check(MODEL_REPO" in c)
        self.assertLess(gpu, access)

    def test_the_deadline_follows_the_edit_rate_in_rates_json_as_is(self):
        rates = {**RATES, "edit": {**RATES["edit"], "s_per_step": 10.0}}
        r = colab_jobs.build_job("edit", self.record, {"target": "film-01", "items": [item()]},
                                 self.ledger, rates, self.out, month="2026-11")
        want = (40 * 10.0 * 2 + 30 + 20) * MARGIN
        self.assertIn(f"DEADLINE_SECONDS = {int(want)}\n", self.config(r))
        generate = next(c for c in self.src(r) if "enable_model_cpu_offload()" in c)
        self.assertIn("s per image", generate)

    def test_the_model_runs_near_one_megapixel_and_the_output_returns_at_the_source_size(self):
        ns = self.helpers()
        for size in ((1344, 768), (1024, 1024), (768, 1344), (61, 45)):
            w, h = ns["edit_size"](*size)
            self.assertEqual((w % 32, h % 32), (0, 0), size)
            self.assertAlmostEqual(w * h / (1024 * 1024), 1.0, delta=0.08)
            self.assertAlmostEqual(w / h, size[0] / size[1], delta=0.05)
            out = ns["fit_back"](Image.new("RGB", (w, h), (1, 2, 3)), size)
            self.assertEqual(out.size, size)
            self.assertEqual(out.mode, "RGB")
        same = Image.new("RGB", (64, 48), (5, 6, 7))
        self.assertEqual(ns["fit_back"](same, (64, 48)).tobytes(), same.tobytes())
        self.assertEqual(ns["fit_back"](Image.new("RGBA", (64, 48)), (64, 48)).mode, "RGB")

    def test_the_licence_and_pin_constants(self):
        self.assertEqual(colab_jobs.EDIT_REPO, "Qwen/Qwen-Image-Edit-2511")
        self.assertEqual(colab_jobs.EDIT_LICENCES, {colab_jobs.EDIT_REPO: "apache-2.0"})
        self.assertEqual(colab_jobs.EDIT_LICENCE_ALLOWLIST, ("apache-2.0",))
        self.assertEqual(colab_jobs.EDIT_DIFFUSERS, "diffusers==0.37.0")
        self.assertIn("edit", colab_jobs.KINDS)
        self.assertIn("edit", exchange.KINDS)
        self.assertEqual(colab_jobs.pinned_steps("edit"), colab_jobs.EDIT_RATE_STEPS)


class EditImportTests(unittest.TestCase):
    build = EditBuildTests.build

    def setUp(self):
        EditBuildTests.setUp(self)
        self.job = self.build()
        self.dl = self.root / "download"
        self.dl.mkdir()

    def download(self, names):
        files = {n: png((len(n), 1, 2)) for n in names}
        for n, d in files.items():
            (self.dl / n).write_bytes(d)
        (self.dl / "manifest.json").write_text(json.dumps({
            "schema": "earnalism.audiovisual-outputs.v1", "job_id": self.job["job_id"],
            "kind": "edit", "input_zip_sha256": sha(Path(self.job["inputs_zip"]).read_bytes()),
            "model": {"repo": colab_jobs.EDIT_REPO}, "status": "COMPLETE",
            "packages": {"diffusers": "0.37.0"}, "outputs": {n: sha(d) for n, d in files.items()}}))

    def test_candidates_import_into_the_edit_folder(self):
        names = ["f01s007-4--c1.png", "f01s007-4--c2.png"]
        self.download(names)
        arts = importer.import_job(self.record, self.job, self.dl, self.ledger, 0.6)
        self.assertEqual(sorted((a["kind"], Path(a["path"]).name) for a in arts),
                         [("edit", n) for n in names])
        self.assertTrue(all(a["path"].startswith(f"edit/{self.job['job_id']}/") for a in arts))
        self.assertEqual(self.ledger._load()[-1]["state"], "settled")

    def test_a_missing_candidate_holds(self):
        self.download(["f01s007-4--c1.png"])
        with self.assertRaises(ImportHeld) as caught:
            importer.import_job(self.record, self.job, self.dl, self.ledger, 0.6)
        self.assertIn("f01s007-4--c2", str(caught.exception))
        self.assertFalse((self.record.root / "edit").exists())


CANVAS = {"width": 720, "height": 1280, "mode": "outpaint"}
# what a canvas item carries into job.json: feather 64 inside the band, the repaint mask 48 px into it, a 48 px
# blurred start in the bands, strength 1.0 and the letterbox trim thresholds (the 2026-12-12 seam fix)
CANVAS_ITEM = {**CANVAS, "feather_px": 64, "overlap_px": 48, "blur_px": 48, "strength": 1.0,
               "trim": {"mean_below": 10, "std_below": 6, "max_share": 0.15, "light_above": 245, "light_margin": 16}}
OUTPAINT = ("Extend the scene upward and downward in the same flat cel style and the same light; "
            "no new people, no text or lettering.")


class EditCanvasBuildTests(unittest.TestCase):
    """Portrait outpaint (owner 2026-12-12): an item's optional canvas makes a 9:16 picture of a landscape still."""
    setUp = EditBuildTests.setUp
    build, refused, payload, src = (EditBuildTests.build, EditBuildTests.refused, EditBuildTests.payload,
                                    EditBuildTests.src)

    def canvas_item(self, canvas=CANVAS, **over):
        return item(**{"canvas": canvas, "refs": [], "instruction": OUTPAINT,
                       "negative": "text, letters, extra people", **over})

    def test_a_canvas_item_carries_its_canvas_and_the_outpaint_keep_text(self):
        r = self.build(self.canvas_item(), item(key="f01s008-1", source={"job": BASE_JOB, "file": "f01s008-1.png"},
                                                refs=[]))
        job, _ = self.payload(r)
        by_key = {i["key"]: i for i in job["items"]}
        for c in (1, 2):
            it = by_key[f"f01s007-4--c{c}"]
            self.assertEqual(it["canvas"], CANVAS_ITEM)
            self.assertTrue(it["instruction"].startswith(OUTPAINT))
            self.assertTrue(it["instruction"].endswith(colab_jobs.EDIT_OUTPAINT_KEEP))
            self.assertNotIn(colab_jobs.EDIT_KEEP, it["instruction"])
        plain = by_key["f01s008-1--c1"]   # an item without canvas is exactly as before
        self.assertNotIn("canvas", plain)
        self.assertTrue(plain["instruction"].endswith(colab_jobs.EDIT_KEEP))
        self.assertEqual(sorted(plain), sorted(["key", "base", "candidate", "seed", "source", "source_job",
                                                "source_file", "source_sha256", "refs", "instruction",
                                                "negative", "steps", "true_cfg_scale"]))

    def test_other_canvas_shapes_sizes_and_modes_are_refused(self):
        for bad, words in ((dict(CANVAS, width=768, height=1344), ("9:16",)),      # 4:7 is 1.6% off 9:16
                           (dict(CANVAS, width=1280, height=720), ("9:16",)),      # landscape
                           (dict(CANVAS, width=722, height=1284), ("multiple of 16",)),
                           (dict(CANVAS, width=864, height=1536), ("pixels",)),    # above one megapixel
                           (dict(CANVAS, width=288, height=512), ("pixels",)),
                           (dict(CANVAS, width=True), ("multiple of 16",)),
                           (dict(CANVAS, mode="inpaint"), ("mode",)),
                           (dict(CANVAS, scale=2), ("canvas must be",)),
                           ({"width": 720, "height": 1280}, ("canvas must be",)),
                           ([720, 1280], ("canvas must be",))):
            with self.subTest(bad=bad):
                self.refused(self.canvas_item(canvas=bad), words=words)
        self.assertEqual(self.build(self.canvas_item(canvas=dict(CANVAS, width=768, height=1360)))["job_id"][:5],
                         "edit-")   # 0.4% off 9:16 is inside the 1% tolerance

    def test_a_canvas_item_still_refuses_more_than_two_refs(self):
        ref = {"job": BASE_JOB, "file": "f01s008-1.png"}
        self.refused(self.canvas_item(refs=[ref] * 3), words=("refs",))
        job, _ = self.payload(self.build(self.canvas_item(refs=[ref] * 2)))
        self.assertEqual(len(job["items"][0]["refs"]), 2)

    def test_the_notebook_trims_pads_and_outpaints_canvas_items_with_the_inpaint_pipeline(self):
        cells = self.src(self.build(self.canvas_item()))
        for c in cells:
            compile(c, "<cell>", "exec")
        gen = next(c for c in cells if "decode_f32" in c and "paste_back(" in c)
        self.assertIn(f"INPAINT_PIPELINE = {colab_jobs.EDIT_INPAINT_PIPELINE!r}", self.config_cell(cells))
        self.assertEqual(colab_jobs.EDIT_INPAINT_PIPELINE, "QwenImageEditInpaintPipeline")
        # one load: the inpaint pipeline is built from the Edit Plus pipeline's own components
        self.assertEqual(gen.count(".from_pretrained("), 2)   # the transformer, then the Edit Plus pipeline
        self.assertIn("inpaint = QwenImageEditInpaintPipeline(**pipe.components)", gen)
        self.assertIn("inpaint.enable_model_cpu_offload()", gen)
        prep = gen[gen.index("    if canvas:   # portrait"):gen.index("    else:\n        first = src")]
        for line in ('trim = letterbox_trim(src, **canvas["trim"])', "src = trim_image(src, trim)",
                     'first = pad_to_canvas(src, size, canvas["blur_px"])',
                     'mask = repaint_mask(size, box, canvas["overlap_px"])',
                     "width, height = edit_size(*size)"):
            self.assertIn(line, prep)
        self.assertLess(prep.index("trim_image"), prep.index("pad_to_canvas"))   # pad and paste use the trimmed source
        call = gen[gen.index("def outpaint("):gen.index("import diffusers")]
        for arg in ("image=first", "mask_image=mask", "strength=strength", "prompt_embeds=pe",
                    "negative_prompt_embeds=ne", "true_cfg_scale=item[\"true_cfg_scale\"]",
                    "num_inference_steps=item[\"steps\"]", "generator=gen", 'output_type="latent"'):
            self.assertIn(arg, call)
        self.assertIn("return inpaint(", call)
        self.assertIn("latents = outpaint(first, mask,", gen)
        self.assertIn("latents = pipe(image=[first]", gen)   # items without canvas: the Edit Plus call as before
        branch = gen[gen.index("    if canvas:\n        final ="):gen.index("    else:\n        final = fit_back")]
        self.assertIn('paste_back(fit_back(out, size), src, size, canvas["feather_px"])', branch)
        self.assertIn('"seam_score": round(seam_score(final, box, canvas["feather_px"]), 2)', branch)
        self.assertIn('MODEL_INFO["canvas_items"] = CANVAS_ITEMS', gen)

    def test_a_job_without_canvas_never_builds_the_inpaint_pipeline(self):
        job, _ = self.payload(self.build())
        self.assertFalse(any("canvas" in i for i in job["items"]))
        gen = next(c for c in self.src(self.build()) if "decode_f32" in c)
        guard = gen[gen.index("inpaint = None"):gen.index("inpaint = QwenImageEditInpaintPipeline")]
        self.assertIn('if any(i.get("canvas") or i.get("mask") for i in JOB["items"]):', guard)

    def config_cell(self, cells):
        return next(c for c in cells if "DRIVE_JOB_DIR =" in c)

    def test_the_inpaint_working_size_is_the_pipelines_own(self):
        # QwenImageEditInpaintPipeline (diffusers 0.37.0) ignores width/height and works at
        # calculate_dimensions(1024 * 1024, aspect), floored to multiples of 16; decode_f32 must unpack that size
        def calculate_dimensions(target_area, ratio):   # copied from pipeline_qwenimage_edit_inpaint.py
            width = math.sqrt(target_area * ratio)
            height = width / ratio
            return round(width / 32) * 32, round(height / 32) * 32
        ns = self.helpers()
        for size in ((720, 1280), (768, 1360), (576, 1024), (752, 1328)):
            w, h = calculate_dimensions(1024 * 1024, size[0] / size[1])
            self.assertEqual(ns["edit_size"](*size), (w // 16 * 16, h // 16 * 16), size)
        self.assertEqual(ns["edit_size"](720, 1280), (768, 1376))
        # and the Edit Plus prompt format's picture size (CONDITION_IMAGE_SIZE = 384 * 384)
        self.assertEqual(ns["edit_size"](720, 1280, area=384 * 384), calculate_dimensions(384 * 384, 720 / 1280))

    def helpers(self):
        return EditBuildTests.helpers(self)

    def test_padding_continues_the_band_edges_blurred_without_a_darkened_edge(self):
        ns = self.helpers()
        self.assertEqual(ns["canvas_box"]((1344, 768), (720, 1280)), (0, 434, 720, 845))
        src = Image.new("RGB", (1344, 768), (200, 160, 120))
        for x in range(0, 1344, 96):   # some structure for the blur to spread
            Image.Image.paste(src, (20, 40, 220), (x, 0, x + 48, 768))
        Image.Image.paste(src, (40, 30, 20), (0, 700, 1344, 768))   # a dark floor: the bottom band continues it
        padded = ns["pad_to_canvas"](src, (720, 1280), 48)
        self.assertEqual(padded.size, (720, 1280))
        band = src.resize((720, 411), Image.LANCZOS)
        self.assertEqual(padded.crop((0, 434, 720, 845)).tobytes(), band.tobytes())
        lum = np.asarray(padded.convert("L"), dtype=float)
        rows = lum.mean(axis=1)
        for edge_out, edge_in in ((433, 434), (845, 844)):   # the band edge meets its own colour: no line to copy
            self.assertLess(abs(rows[edge_out] - rows[edge_in]), 4)
        self.assertGreater(rows[:434].mean(), 0.9 * rows[434:845].mean())   # not darkened
        self.assertLess(rows[845:].mean(), 0.6 * rows[434:600].mean())      # the dark floor goes on, not the sky
        top = ImageStat.Stat(padded.crop((0, 0, 720, 434)).convert("L"))
        self.assertLess(top.extrema[0][1] - top.extrema[0][0], 120)   # heavily blurred: no hard stripes

    def test_letterbox_rows_and_columns_are_trimmed_from_each_edge_up_to_15_percent(self):
        ns = self.helpers()
        scene = Image.effect_noise((200, 120), 40).convert("RGB")
        boxed = Image.new("RGB", (200, 120), (3, 3, 3))
        boxed.paste(scene.crop((6, 9, 196, 113)), (6, 9))          # 9 rows top, 7 bottom, 6 left, 4 right
        trim = ns["letterbox_trim"](boxed, **colab_jobs.EDIT_CANVAS_TRIM)
        self.assertEqual(trim, {"top": 9, "bottom": 7, "left": 6, "right": 4})
        self.assertEqual(ns["trim_image"](boxed, trim).size, (190, 104))
        self.assertEqual(ns["letterbox_trim"](scene, **colab_jobs.EDIT_CANVAS_TRIM),
                         {"top": 0, "bottom": 0, "left": 0, "right": 0})
        night = Image.new("RGB", (200, 120), (4, 4, 4))   # a dark picture is cut at 15% per side, never to nothing
        self.assertEqual(ns["letterbox_trim"](night, **colab_jobs.EDIT_CANVAS_TRIM),
                         {"top": 18, "bottom": 18, "left": 30, "right": 30})
        textured = boxed.copy()   # a dark row with detail (std 6 or more) is picture, not letterbox
        for x in range(0, 200, 2):
            textured.putpixel((x, 0), (30, 30, 30))
        self.assertEqual(ns["letterbox_trim"](textured, **colab_jobs.EDIT_CANVAS_TRIM)["top"], 0)

    def test_a_baked_white_frame_is_trimmed_with_its_margin_and_black_bars_keep_no_margin(self):
        ns = self.helpers()
        scene = Image.effect_noise((200, 120), 40).convert("RGB")
        framed = Image.new("RGB", (200, 120), (254, 254, 254))
        framed.paste(scene.crop((5, 4, 195, 116)), (5, 4))   # 4 rows top and bottom, 5 columns each side
        cfg = {**colab_jobs.EDIT_CANVAS_TRIM, "light_margin": 3}
        self.assertEqual(ns["letterbox_trim"](framed, **cfg), {"top": 7, "bottom": 7, "left": 8, "right": 8})
        self.assertEqual(ns["letterbox_trim"](scene, **cfg), {"top": 0, "bottom": 0, "left": 0, "right": 0})
        boxed = Image.new("RGB", (200, 120), (3, 3, 3))
        boxed.paste(scene.crop((0, 9, 200, 120)), (0, 9))
        self.assertEqual(ns["letterbox_trim"](boxed, **cfg)["top"], 9)   # black bars: no margin added
        no_light = {k: v for k, v in cfg.items() if k not in ("light_above", "light_margin")}
        self.assertEqual(ns["letterbox_trim"](framed, **no_light)["top"], 0)   # older specs: white is picture

    def test_the_repaint_mask_is_white_in_the_bands_and_48_px_into_the_band(self):
        # diffusers 0.37.0 QwenImageEditInpaintPipeline: "White pixels in the mask are repainted while black
        # pixels are preserved" (binarized at 0.5)
        ns = self.helpers()
        mask = ns["repaint_mask"]((720, 1280), (0, 434, 720, 845), colab_jobs.EDIT_CANVAS_OVERLAP_PX)
        self.assertEqual((mask.mode, mask.size), ("L", (720, 1280)))
        col = [mask.getpixel((300, y)) for y in range(1280)]
        self.assertEqual(set(col[:434 + 48]), {255})
        self.assertEqual(set(col[434 + 48:845 - 48]), {0})
        self.assertEqual(set(col[845 - 48:]), {255})
        self.assertEqual(mask.getpixel((0, 600)), 0)
        self.assertEqual(mask.getpixel((719, 600)), 0)
        full = ns["repaint_mask"]((720, 1280), (0, 0, 720, 1280), 48)   # a band touching the edges keeps them
        self.assertEqual(full.getextrema(), (0, 0))

    def test_paste_back_feathers_64_px_inside_the_band(self):
        ns = self.helpers()
        self.assertEqual(colab_jobs.EDIT_CANVAS_FEATHER_PX, 64)
        mask = ns["band_mask"]((720, 1280), (0, 434, 720, 845), 64)
        ramp = [mask.getpixel((5, 434 + i)) for i in range(66)]
        self.assertEqual(ramp, sorted(ramp))
        self.assertTrue(0 < ramp[0] < 8 and 190 < ramp[50] < 255 and ramp[63] < 255 and ramp[64] == 255)
        down = [mask.getpixel((5, 844 - i)) for i in range(66)]
        self.assertTrue(down[0] < 8 and down[64] == 255)
        self.assertEqual(mask.getpixel((5, 433)), 0)

    def test_seam_score_flags_a_line_or_step_and_passes_a_smooth_gradient(self):
        ns = self.helpers()
        box = (0, 434, 720, 845)
        grad = Image.fromarray(np.tile(np.linspace(30, 220, 1280)[:, None], (1, 720)).astype(np.uint8))
        self.assertLess(ns["seam_score"](grad, box, 64), colab_jobs.EDIT_SEAM_FLAG / 2)
        self.assertLess(ns["seam_score"](grad, box, 0), colab_jobs.EDIT_SEAM_FLAG / 2)
        noisy = np.random.default_rng(7).normal(128, 4, (1280, 720))   # flat cel colour with grain
        lined = noisy.copy()
        lined[454:456] = 25                       # a pasted letterbox row inside the blend
        stepped = noisy.copy()
        stepped[:434] += 60                       # a brightness step at the band edge
        for img in (lined, stepped):
            pic = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
            self.assertGreater(ns["seam_score"](pic, box, 64), colab_jobs.EDIT_SEAM_FLAG)
        self.assertLess(ns["seam_score"](Image.fromarray(np.clip(noisy, 0, 255).astype(np.uint8)), box, 64),
                        colab_jobs.EDIT_SEAM_FLAG)
        self.assertEqual(ns["seam_score"](grad, (0, 0, 720, 1280), 64), 0.0)   # no band edge, no seam
        # one object's own horizontal edge in a few x-blocks is not a seam
        roof = noisy.copy()
        roof[:440, :96] += 90
        self.assertLess(ns["seam_score"](Image.fromarray(np.clip(roof, 0, 255).astype(np.uint8)), box, 64),
                        colab_jobs.EDIT_SEAM_FLAG)

    def test_paste_back_keeps_the_source_pixels_in_the_centre_and_the_model_in_the_bands(self):
        ns = self.helpers()
        src = Image.new("RGB", (1344, 768), (10, 200, 30))
        gen = Image.effect_noise((720, 1280), 64).convert("RGB")
        out = ns["paste_back"](gen, src, (720, 1280), 24)
        self.assertEqual(out.size, (720, 1280))
        band = src.resize((720, 411), Image.LANCZOS)
        inner = (0, 434 + 24, 720, 845 - 24)
        self.assertEqual(out.crop(inner).tobytes(), band.crop((0, 24, 720, 411 - 24)).tobytes())
        self.assertEqual(out.crop((0, 0, 720, 434)).tobytes(), gen.crop((0, 0, 720, 434)).tobytes())
        self.assertEqual(out.crop((0, 845, 720, 1280)).tobytes(), gen.crop((0, 845, 720, 1280)).tobytes())
        mask = ns["band_mask"]((720, 1280), (0, 434, 720, 845), 24)
        ramp = [mask.getpixel((5, 434 + i)) for i in range(26)]
        self.assertEqual(ramp, sorted(ramp))   # rises over the feather, then stays at 255
        self.assertTrue(0 < ramp[0] < 20 and ramp[23] > 240 and ramp[24] == 255)
        with self.assertRaises(RuntimeError):   # never resized to fit: a wrong-size output is an error
            ns["paste_back"](gen.resize((736, 1280)), src, (720, 1280), 24)

    def test_a_live_local_retouch_of_a_picked_image_may_be_the_source(self):
        folder = self.record.root / "stills" / "retouch"
        folder.mkdir(parents=True)
        fixed = png((60, 61, 62))
        (folder / "f01s007-4--c2-1.png").write_bytes(fixed)
        self.record.add_artifact("still_retouch", folder / "f01s007-4--c2-1.png",
                                 {"key": "f01s007-4--c2", "target": "film-01", "source_job_id": CAND_JOB, "n": 1})
        source = {"job": CAND_JOB, "file": "f01s007-4--c2-1.png"}
        self.refused(self.canvas_item(key="f01s008-1", source=source), words=("another still",))
        job, files = self.payload(self.build(self.canvas_item(source=source)))
        self.assertEqual(job["items"][0]["source_sha256"], sha(fixed))
        self.assertEqual(files[job["items"][0]["source"]], fixed)
        self.record.event("retouch", "undone", {"path": "stills/retouch/f01s007-4--c2-1.png"})
        with self.assertRaises(ValueError) as caught:   # a retired retouch is no longer a source
            self.build(self.canvas_item(source=source))
        self.assertIn("not a recorded image", str(caught.exception))


class EditCanvasImportTests(unittest.TestCase):
    build = EditBuildTests.build
    download = EditImportTests.download

    def setUp(self):
        EditBuildTests.setUp(self)
        self.dl = self.root / "download"
        self.dl.mkdir()

    def write(self, sizes: dict):
        """Outputs of the given sizes and a COMPLETE manifest for them."""
        files = {}
        for n, size in sizes.items():
            files[n] = png((len(n), 3, 4), size=size)
            (self.dl / n).write_bytes(files[n])
        (self.dl / "manifest.json").write_text(json.dumps({
            "schema": "earnalism.audiovisual-outputs.v1", "job_id": self.job["job_id"],
            "kind": "edit", "input_zip_sha256": sha(Path(self.job["inputs_zip"]).read_bytes()),
            "model": {"repo": colab_jobs.EDIT_REPO}, "status": "COMPLETE",
            "packages": {"diffusers": "0.37.0"}, "outputs": {n: sha(d) for n, d in files.items()}}))

    def test_canvas_outputs_import_at_the_canvas_size_and_record_it(self):
        self.job = self.build(item(canvas=CANVAS, refs=[]))
        names = ["f01s007-4--c1.png", "f01s007-4--c2.png"]
        self.write({n: (720, 1280) for n in names})
        arts = importer.import_job(self.record, self.job, self.dl, self.ledger, 0.6)
        self.assertEqual([a["meta"]["canvas"] for a in arts], [CANVAS_ITEM, CANVAS_ITEM])
        self.assertEqual({a["kind"] for a in arts}, {"edit"})
        none = {"top": 0, "bottom": 0, "left": 0, "right": 0}
        self.assertEqual([a["meta"]["trim"] for a in arts], [none, none])
        self.assertTrue(all(a["meta"]["seam_score"] == 0.0 and a["meta"]["seam_flag"] is False for a in arts))
        ev = [e for e in Record.load(self.record.root).data["events"]
              if e["stage"] == "import" and e["detail"].get("job_id") == self.job["job_id"]][-1]
        self.assertEqual(ev["detail"]["canvas"], {n: CANVAS_ITEM for n in names})
        self.assertEqual(ev["detail"]["seam_scores"], {n: 0.0 for n in names})
        self.assertEqual(ev["detail"]["seam_flagged"], [])

    def test_canvas_outputs_record_the_sources_letterbox_trim_and_flag_a_seam(self):
        source = self.letterboxed_source()
        self.job = self.build(item(canvas=CANVAS, refs=[], source=source))
        ns = colab_jobs.edit_cell_helpers()
        trimmed = (64, 48 - 5 - 3)
        box = ns["canvas_box"](trimmed, (720, 1280))
        clean = Image.new("RGB", (720, 1280), (120, 100, 80))
        lined = clean.copy()
        Image.Image.paste(lined, (0, 0, 0), (0, box[1] + 10, 720, box[1] + 13))   # a black line inside the blend
        self.write_images({"f01s007-4--c1.png": clean, "f01s007-4--c2.png": lined})
        arts = {Path(a["path"]).name: a["meta"] for a in
                importer.import_job(self.record, self.job, self.dl, self.ledger, 0.6)}
        want = {"top": 5, "bottom": 3, "left": 0, "right": 0}
        self.assertEqual([m["trim"] for m in arts.values()], [want, want])
        self.assertFalse(arts["f01s007-4--c1.png"]["seam_flag"])
        self.assertTrue(arts["f01s007-4--c2.png"]["seam_flag"])
        self.assertGreater(arts["f01s007-4--c2.png"]["seam_score"], colab_jobs.EDIT_SEAM_FLAG)
        ev = [e for e in Record.load(self.record.root).data["events"]
              if e["stage"] == "import" and e["detail"].get("job_id") == self.job["job_id"]][-1]
        self.assertEqual(ev["detail"]["seam_flagged"], ["f01s007-4--c2.png"])

    def letterboxed_source(self):
        """A recorded still of f01s007-4 with 5 black rows baked in at the top and 3 at the bottom."""
        im = Image.effect_noise((64, 48), 50).convert("RGB")
        Image.Image.paste(im, (0, 0, 0), (0, 0, 64, 5))
        Image.Image.paste(im, (0, 0, 0), (0, 45, 64, 48))
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        imported(self.record, "stills", "stills-film-01-lb", "film-01", {"f01s007-4--c3.png": buf.getvalue()})
        return {"job": "stills-film-01-lb", "file": "f01s007-4--c3.png"}

    def write_images(self, images: dict):
        files = {}
        for n, im in images.items():
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            files[n] = buf.getvalue()
            (self.dl / n).write_bytes(files[n])
        (self.dl / "manifest.json").write_text(json.dumps({
            "schema": "earnalism.audiovisual-outputs.v1", "job_id": self.job["job_id"],
            "kind": "edit", "input_zip_sha256": sha(Path(self.job["inputs_zip"]).read_bytes()),
            "model": {"repo": colab_jobs.EDIT_REPO}, "status": "COMPLETE",
            "packages": {"diffusers": "0.37.0"}, "outputs": {n: sha(d) for n, d in files.items()}}))

    def test_a_canvas_item_at_the_source_size_is_held(self):
        self.job = self.build(item(canvas=CANVAS, refs=[]))
        self.write({"f01s007-4--c1.png": (720, 1280), "f01s007-4--c2.png": (64, 48)})
        with self.assertRaises(ImportHeld) as caught:
            importer.import_job(self.record, self.job, self.dl, self.ledger, 0.6)
        self.assertIn("64x48, not 720x1280", str(caught.exception))
        self.assertFalse((self.record.root / "edit").exists())
        self.assertEqual(self.ledger._load()[-1]["state"], "reserved")

    def test_without_canvas_only_the_source_size_imports(self):
        self.job = self.build()
        self.write({"f01s007-4--c1.png": (720, 1280), "f01s007-4--c2.png": (64, 48)})
        with self.assertRaises(ImportHeld) as caught:
            importer.import_job(self.record, self.job, self.dl, self.ledger, 0.6)
        self.assertIn("720x1280, not 64x48 (its source still's size)", str(caught.exception))
        self.write({"f01s007-4--c1.png": (64, 48), "f01s007-4--c2.png": (64, 48)})
        arts = importer.import_job(self.record, self.job, self.dl, self.ledger, 0.6)
        self.assertTrue(all("canvas" not in a["meta"] for a in arts))


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


from tests.test_cli import CliTests  # noqa: E402  (reuses its title root, plan and fake jobs)


def _only_edit(cls):
    """Reuse CliTests' fixtures; its own tests run in test_cli, not again here."""
    for name in [n for n in dir(CliTests) if n.startswith("test_")]:
        setattr(cls, name, None)
    return cls


@_only_edit
class EditCli(CliTests):
    def edit_ready(self):
        """hold_ready (four shots per scene, recorded as artifacts) and an imported edit job."""
        sid, base = self.hold_ready()
        rec = Record.load(self.root)
        for p in sorted((self.root / "stills" / base).iterdir()):
            rec.add_artifact("stills", p, {"job_id": base, "job_kind": "stills"})
        key = f"{sid}-2"

        def outputs(rec, job_id, job_dir, out):
            src = f"sources/{base}--{key}.png"
            with zipfile.ZipFile(job_dir / "inputs.zip", "w") as z:   # the import check reads the job's items
                z.write(self.root / "stills" / base / f"{key}.png", src)
                z.writestr("job.json", json.dumps({"items": [{"key": f"{key}--c{c}", "source": src, "refs": []}
                                                             for c in (1, 2)]}))
            for c in (1, 2):
                Image.new("RGB", (64, 36), (0, 50 * c, 200)).save(out / f"{key}--c{c}.png")
        return sid, base, key, self.fake_job("edit", "film-01", outputs)

    def test_job_edit_builds_from_an_imported_still_and_reserves_its_forecast(self):
        sid, base, key, _ = self.edit_ready()
        spec = self.d / "edit.json"
        spec.write_text(json.dumps({"items": [{
            "key": key, "source": {"job": base, "file": f"{key}.png"},
            "refs": [{"job": base, "file": f"{sid}-1.png"}],
            "refs_purpose": "the lighting of the room in image 2",   # lesson 1: a ref on an existing still says why
            "instruction": "Remove the beard; Judge Mohit is clean-shaven.", "negative": "beard",
            "seed": 5, "candidates": 2, "steps": 40, "true_cfg_scale": 4.0}], "min_vram_gib": 30}))
        rates = self.d / "rates-edit.json"
        rates.write_text(json.dumps({"edit": {"s_per_step": 3.75, "units_per_hour": 1.94,
                                              "units_per_hour_a100": 4.5, "steps": colab_jobs.EDIT_RATE_STEPS,
                                              "decode_s": 1500, "export_s": 120}}))
        code, out = run("job", "edit", "--root", self.root, "--rates", rates, "--spec", spec,
                        "--film", 1, "--job-id", "edit-film-01")
        self.assertEqual(code, 0, out)
        self.assertIn("Built edit job edit-film-01 for film-01", out)
        self.assertIn("exchange-stage edit-film-01", out)
        entry = json.loads(self.ledger.read_text())[-1]
        self.assertEqual((entry["job_id"], entry["state"]), ("edit-film-01", "reserved"))
        self.assertTrue((self.root / "jobs" / "edit-film-01" / "edit.ipynb").is_file())
        build = json.loads((self.root / "jobs" / "edit-film-01" / "build-manifest.json").read_text())
        self.assertEqual(build["min_vram_gib"], 30)
        code, out = run("job", "edit", "--root", self.root, "--rates", rates, "--spec", spec,
                        "--reel", 1, "--job-id", "edit-film-01-b")
        self.assertNotEqual(code, 0, out)
        self.assertIn("--film", out)

    def test_pick_and_film_patch_the_picked_edit_over_the_base(self):
        sid, base, key, job = self.edit_ready()
        files, meta = self.merged()
        self.assertEqual(meta, {"base": base, "patches": [], "unpicked": [job]})
        self.assertNotEqual(self.pick(job, {key: 3})[0], 0)
        code, out = self.pick(job, {key: 2})
        self.assertEqual(code, 0, out)
        pick = [a for a in Record.load(self.root).data["artifacts"] if a["kind"] == "stills_pick"][-1]
        self.assertEqual(pick["meta"]["choices"][key]["file"], f"edit/{job}/{key}--c2.png")
        files, meta = self.merged()
        self.assertEqual(meta, {"base": base, "patches": [job]})
        self.assertEqual(files[key], (self.root / "edit" / job / f"{key}--c2.png").read_bytes())
        self.assertFalse([k for k in files if "--" in k])

    def test_an_edit_pick_prints_its_adopt_command_and_writes_the_spec(self):
        # lesson 4 (14 Dec 2026): an edit pick reaches film --shots only through a scene-bound adoption
        sid, base, key, job = self.edit_ready()
        code, out = self.pick(job, {key: 2})
        self.assertEqual(code, 0, out)
        self.assertIn(f"Adopt into {sid}:", out)
        self.assertIn(f"--scene {sid}", out)
        spec = json.loads((self.root / "picks" / f"{job}.adopt-{sid}.json").read_text())
        self.assertEqual(spec, {"scene": sid, "stills": {key: {"job": job, "file": f"{key}--c2.png"}}})
        self.assertTrue(importcheck.report_path(self.root, job).is_file())   # lessons 1 and 9 ran before the pick

    def test_a_picked_edit_overrides_a_hold_for_its_key(self):
        sid, base, key, job = self.edit_ready()
        self.assertEqual(self.hold("--keys", f"{key},{sid}-3")[0], 0)
        files, meta = self.merged()  # unpicked: both held keys are substituted
        self.assertEqual(files[key], self.shot(base, sid, 1))
        self.assertEqual(meta["held"], [key, f"{sid}-3"])
        self.assertEqual(self.pick(job, {key: 1})[0], 0)
        files, meta = self.merged()
        edited = (self.root / "edit" / job / f"{key}--c1.png").read_bytes()
        self.assertEqual(files[key], edited)  # the picked edit, not a substitute
        self.assertEqual(meta["held"], [f"{sid}-3"])
        self.assertEqual(meta["released_by_edit"], [key])
        self.assertNotIn(key, meta["substitutes"])
        self.assertEqual(files[f"{sid}-3"], edited)  # the previous approved shot is now the edit

    def test_an_edit_pick_releasing_every_held_key_leaves_no_hold(self):
        sid, base, key, job = self.edit_ready()
        self.assertEqual(self.hold("--keys", key)[0], 0)
        self.assertEqual(self.pick(job, {key: 2})[0], 0)
        files, meta = self.merged()
        self.assertNotIn("held", meta)
        self.assertNotIn("substitutes", meta)
        self.assertEqual(meta["released_by_edit"], [key])
        self.assertEqual(files[key], (self.root / "edit" / job / f"{key}--c2.png").read_bytes())

    def test_a_picked_retouch_does_not_release_a_hold(self):
        sid, base, key, _ = self.edit_ready()

        def outputs(rec, job_id, job_dir, out):
            Image.new("RGB", (64, 36), (9, 9, 9)).save(out / f"{key}--c1.png")
            Image.new("L", (64, 36), 255).save(out / f"{key}--mask.png")
        job = self.fake_job("retouch", "film-01", outputs)
        self.assertEqual(self.hold("--keys", key)[0], 0)
        self.assertEqual(self.pick(job, {key: 1})[0], 0)
        files, meta = self.merged()
        self.assertEqual(meta["held"], [key])
        self.assertNotIn("released_by_edit", meta)
        self.assertEqual(files[key], self.shot(base, sid, 1))


del CliTests  # its tests run in test_cli


if __name__ == "__main__":
    unittest.main()
