"""The `sheets` GPU job kind (reference-v1, spec 3.2): Qwen-Image text-to-image character anchor sheets and empty
location plates, 3 candidates each, <key>--c<N>.png. Imported sheets images are edit refs (and plate sources)."""
import hashlib
import io
import json
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path

from PIL import Image

from eav import colab_jobs, importer, modal_run, runpod_run
from eav.budget import Ledger
from eav.record import Record

RATES = {k: {"s_per_step": 1.0, "units_per_hour": 10.0, "decode_s": 30, "export_s": 20}
         for k in ("stills", "edit", "sheets")}
RATES["sheets"]["steps"] = 50
RATES["film_clips"] = {"units_per_hour_a100": 9.0}
PLATE_CLAUSE = "No people, no animals, no lettering."


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def png(colour=(200, 120, 90), size=(64, 48)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, format="PNG")
    return buf.getvalue()


def anchor(**over):
    base = {"key": "anchor-giant-winter", "prompt": "Character sheet of the Giant in a grey winter cloak: front, "
            "three-quarter and profile views, hands visible with five fingers each, plain pale ground.",
            "negative": "extra fingers, fused hands, text", "seed": 1100, "candidates": 3, "width": 1328,
            "height": 1328}
    base.update(over)
    return base


def plate(**over):
    base = {"key": "plate-garden-spring", "prompt": "The Giant's walled garden in spring, peach trees in blossom, "
            "soft grass, a low stone wall.", "negative": "people, animals, text", "seed": 2100, "candidates": 3,
            "width": 1328, "height": 1328}
    base.update(over)
    return base


class SheetsBuildTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.record = Record.create(self.tmp / "rec", "giant", {"x": 1})
        self.ledger = Ledger(self.tmp / "ledger.json")
        self.out = self.record.root / "jobs"

    def build(self, *items, **spec):
        return colab_jobs.build_job("sheets", self.record,
                                    {"target": "refs", "min_vram_gib": 70, "job_id": "sheets-giant-1",
                                     "items": list(items) or [anchor(), plate()], **spec},
                                    self.ledger, RATES, self.out, month="2026-12")

    def refused(self, *items, words=(), **spec):
        with self.assertRaises(ValueError) as caught:
            self.build(*items, **spec)
        for w in words:
            self.assertIn(w, str(caught.exception))
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))
        self.assertEqual(self.ledger._load(), [])
        return str(caught.exception)

    def test_sheets_spec_builds_a_job_with_three_candidates_per_item(self):
        r = self.build()
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            job = json.loads(z.read("job.json"))
        self.assertEqual((job["kind"], job["model"], job["target"]), ("sheets", "Qwen/Qwen-Image", "refs"))
        self.assertEqual(job["pipeline"], "QwenImagePipeline")
        self.assertEqual((job["steps"], job["true_cfg_scale"]), (50, 4.0))
        self.assertEqual([(i["key"], i["seed"], i["candidate"], i["base"]) for i in job["items"]],
                         [("anchor-giant-winter--c1", 1100, 1, "anchor-giant-winter"),
                          ("anchor-giant-winter--c2", 1101, 2, "anchor-giant-winter"),
                          ("anchor-giant-winter--c3", 1102, 3, "anchor-giant-winter"),
                          ("plate-garden-spring--c1", 2100, 1, "plate-garden-spring"),
                          ("plate-garden-spring--c2", 2101, 2, "plate-garden-spring"),
                          ("plate-garden-spring--c3", 2102, 3, "plate-garden-spring")])
        by = {i["key"]: i for i in job["items"]}
        self.assertTrue(by["plate-garden-spring--c1"]["prompt"].endswith(PLATE_CLAUSE))
        self.assertNotIn(PLATE_CLAUSE, by["anchor-giant-winter--c1"]["prompt"])
        self.assertIn(colab_jobs.HOUSE_STYLE, by["anchor-giant-winter--c1"]["prompt"])
        self.assertEqual((by["anchor-giant-winter--c1"]["width"], by["anchor-giant-winter--c1"]["height"]),
                         (1328, 1328))
        self.assertEqual(by["anchor-giant-winter--c1"]["negative"], "extra fingers, fused hands, text")
        build = json.loads(Path(r["manifest"]).read_text())
        self.assertEqual(build["model"]["repo"], "Qwen/Qwen-Image")
        self.assertEqual(build["licences"], {"recorded": {"Qwen/Qwen-Image": "apache-2.0"},
                                             "allowlist": ["apache-2.0"]})
        self.assertEqual(build["gpu"]["preferred"], "a100")
        self.assertIsNone(build["gpu"]["fallback"])
        nb = json.loads(Path(r["notebook"]).read_text())
        code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
        self.assertTrue(any("KIND = 'sheets'" in c for c in code))
        self.assertTrue(any("QwenImagePipeline.from_pretrained" in c for c in code))
        self.assertTrue(any("LICENCE_ALLOWLIST = ('apache-2.0',)" in c for c in code))
        self.assertEqual(colab_jobs.job_items("sheets", {"items": [anchor(), plate()]}), 6)
        self.assertEqual(colab_jobs.pinned_steps("sheets"), 50)
        self.assertEqual(self.ledger._load()[-1]["state"], "reserved")

    def test_style_pack_prefix_goes_on_plates_not_character_sheets(self):
        # 15 Dec 2026: a documentary pack's prefix ("archival maps ... ledgers, flags") turned every Bharat
        # character sheet into a lettered collage; a sheet is a figure on a plain ground, a plate is a scene.
        pack = {"id": "doc", "version": "1", "sha256": "0" * 64, "prefix": "Archival maps, ledgers, flags."}
        with mock.patch.object(colab_jobs, "_confirmed_pack", return_value=pack):
            r = self.build()
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            by = {i["key"]: i for i in json.loads(z.read("job.json"))["items"]}
        self.assertNotIn("Archival maps", by["anchor-giant-winter--c1"]["prompt"])
        self.assertIn(colab_jobs.HOUSE_STYLE, by["anchor-giant-winter--c1"]["prompt"])
        self.assertTrue(by["plate-garden-spring--c1"]["prompt"].startswith("Archival maps, ledgers, flags. "))

    def _override_build(self, override, prefix="Period scenes, candle-warm amber light, umber palette."):
        """A sheets build on a title whose confirmed pack has `prefix`, with `override` (a dict, or None for no
        file) at <root>/style-override.json."""
        from eav import makeinputs
        doc = {"pack": "classic", "sha256": "a" * 64,
               "definition": {"version": "1", "visual": {"prompt_prefix": prefix}}}
        if override is not None:
            (self.record.root / "style-override.json").write_text(json.dumps(override))
        with mock.patch.object(makeinputs, "require", return_value=doc):
            return self.build()

    def override(self, **over):
        base = {"schema": "eav.style-override/1", "pack": "classic", "pack_sha256": "a" * 64,
                "replace": {"candle-warm amber light": "soft natural period light"},
                "approved_by": "owner", "approved_on": "2026-12-15"}
        base.update(over)
        return base

    def test_title_light_override_replaces_the_pack_phrase_on_plates(self):
        # 15 Dec 2026: classic-literature's "candle-warm amber light" put lit candles in every Kabuliwala plate,
        # daylight lane included; the owner chose a per-title override over changing the shared pack.
        r = self._override_build(self.override())
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            job = json.loads(z.read("job.json"))
        by = {i["key"]: i for i in job["items"]}
        plate_prompt = by["plate-garden-spring--c1"]["prompt"]
        self.assertTrue(plate_prompt.startswith("Period scenes, soft natural period light, umber palette. "))
        self.assertNotIn("candle", plate_prompt)
        self.assertNotIn("Period scenes", by["anchor-giant-winter--c1"]["prompt"])
        raw = (self.record.root / "style-override.json").read_bytes()
        self.assertEqual(job["style_pack"], {"id": "classic", "version": "1", "sha256": "a" * 64,
                                             "override_sha256": sha(raw)})

    def test_no_override_file_leaves_the_pack_prefix_and_payload_as_before(self):
        r = self._override_build(None)
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            job = json.loads(z.read("job.json"))
        self.assertNotIn("style_pack", job)
        by = {i["key"]: i for i in job["items"]}
        self.assertIn("candle-warm amber light", by["plate-garden-spring--c1"]["prompt"])

    def test_style_override_is_refused_when_stale_unapproved_or_unmatched(self):
        for bad, words in ((self.override(pack_sha256="b" * 64), ("b" * 64, "again")),
                           (self.override(pack="other"), ("'other'",)),
                           (self.override(approved_by="root"), ("owner",)),
                           (self.override(approved_on=""), ("approved_on",)),
                           (self.override(replace={"gaslight": "daylight"}), ("'gaslight'", "0 times")),
                           (self.override(replace={}), ("replace",)),
                           (self.override(replace={"candle-warm amber light": " "}), ("non-empty",)),
                           (self.override(schema="x"), ("eav.style-override/1",))):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError) as caught:
                    self._override_build(bad)
                for w in words:
                    self.assertIn(w, str(caught.exception))
                self.assertEqual(self.ledger._load(), [])

    def test_sheets_key_must_be_anchor_or_plate(self):
        self.refused(anchor(key="f01s001-1"), words=("f01s001-1", "anchor-", "plate-"))
        self.refused(anchor(key="anchor-giant"), words=("anchor-giant",))        # a name needs its state
        self.refused(anchor(key="anchor-giant-winter--c1"), words=("--c1",))
        self.refused(anchor(), anchor(), words=("twice",))

    def test_sheets_candidates_sizes_and_gpu(self):
        self.refused(anchor(candidates=2), words=("candidates",))
        self.refused(anchor(width=1024, height=1024), words=("1024x1024",))
        self.refused(anchor(prompt="A photorealistic giant."), words=("photoreal",))
        self.refused(anchor(seed=-1), words=("seed",))
        self.refused(min_vram_gib=24, words=("70",))
        self.refused(gpu_fallback="l4", words=("gpu_fallback",))
        self.refused(target="film-01", words=("refs",))

    def test_sheets_refuses_another_model(self):
        self.refused(model="black-forest-labs/FLUX.1-schnell", words=("Qwen/Qwen-Image",))
        self.refused(repo="Qwen/Qwen-Image-Edit-2511", words=("Qwen/Qwen-Image",))

    def test_runpod_routes_sheets_to_80gb(self):
        r = self.build()
        build = json.loads(Path(r["manifest"]).read_text())
        self.assertEqual(runpod_run.gpu_classes("sheets", build)[0], "A100-80GB")
        self.assertEqual(runpod_run.KIND_CLASSES["sheets"], ("A100-80GB", "H100-80GB"))
        self.assertEqual(runpod_run.DISK_GB["sheets"], 150)
        self.assertIn("sheets", modal_run.BUILD_GPU_KINDS)
        self.assertIn("sheets", modal_run.RUNNABLE_KINDS)
        self.assertEqual(modal_run.gpu_choice(build)["preferred"], "A100-80GB")

    def test_sheets_plans_offline_on_modal_and_runpod(self):
        """With the pinned rates.json, a built sheets job plans (offline, nothing contacted) on an 80 GB GPU."""
        rates = json.loads((Path(__file__).resolve().parents[4] / "production" / "audiovisual" / "rates.json")
                           .read_text(encoding="utf-8"))
        r = colab_jobs.build_job("sheets", self.record, {"target": "refs", "min_vram_gib": 70, "items": [anchor()]},
                                 self.ledger, rates, self.out, month="2026-12")
        build = json.loads(Path(r["manifest"]).read_text())
        self.assertEqual(modal_run.plan(r["notebook"], r["inputs_zip"], build, rates)["gpus"], ["A100-80GB"])
        rp = runpod_run.plan(r["notebook"], r["inputs_zip"], build, rates)
        self.assertEqual((rp["gpus"][0], rp["disk_gb"]), ("A100-80GB", 150))

    def test_rates_json_has_a_measured_sheets_row(self):
        """22 Dec 2026: the per-picture time is the slowest measured picture (83.4 s at 50 steps on an A100 80 GB), so
        the row is no longer shown as a forecast; the load and export allowances are still the edit row's."""
        rates = json.loads((Path(__file__).resolve().parents[4] / "production" / "audiovisual" / "rates.json")
                           .read_text(encoding="utf-8"))
        row = rates["sheets"]
        self.assertTrue(row["source"].startswith("MEASURED"))
        self.assertIsNone(colab_jobs.rate_basis(rates, "sheets"))
        self.assertEqual(row["s_per_step"], 1.668)
        for k in ("units_per_hour", "decode_s", "export_s"):
            self.assertEqual(row[k], rates["edit"][k])
        self.assertEqual(row["steps"], colab_jobs.SHEETS_STEPS)
        colab_jobs.derive_compute("sheets", {"items": [anchor()], "min_vram_gib": 70}, rates, 3)


    def test_forecast_basis_is_carried_and_shown(self):
        """A sheets rate that is unmeasured: job.json, the build manifest, the build result and the notebook print all
        say forecast, so the figure is never shown as measured. The production row was a forecast until 22 Dec 2026;
        the row of 14 Dec stands in for it here."""
        rates = json.loads((Path(__file__).resolve().parents[4] / "production" / "audiovisual" / "rates.json")
                           .read_text(encoding="utf-8"))
        rates["sheets"] = {**rates["edit"], "steps": colab_jobs.SHEETS_STEPS,
                           "source": "FORECAST 2026-12-14: the edit row's per-step rate, decode and export copied",
                           "basis": "unmeasured; edit rate as forecast (14 Dec 2026)"}
        basis = colab_jobs.rate_basis(rates, "sheets")
        self.assertEqual(basis["basis"], "forecast")
        self.assertIn("unmeasured", basis["note"])
        self.assertTrue(basis["source"].startswith("FORECAST"))
        for kind in ("narration", "stills", "edit", "film_clips", "reel_clips"):   # measured rows carry nothing
            self.assertIsNone(colab_jobs.rate_basis(rates, kind), kind)
        r = colab_jobs.build_job("sheets", self.record, {"target": "refs", "min_vram_gib": 70, "items": [anchor()]},
                                 self.ledger, rates, self.out, month="2026-12")
        self.assertEqual(r["rate_basis"], basis)
        self.assertEqual(json.loads(Path(r["manifest"]).read_text())["rate_basis"], basis)
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            self.assertEqual(json.loads(z.read("job.json"))["rate_basis"], basis)
        nb = Path(r["notebook"]).read_text(encoding="utf-8")
        self.assertIn("forecast basis: FORECAST, not measured", nb)
        built = [e for e in self.record.data["events"] if e["stage"] == "job" and e["result"] == "built"]
        self.assertEqual(built[-1]["detail"]["rate_basis"], basis)
        # a measured row (the test RATES) carries no basis
        self.assertNotIn("rate_basis", self.build(job_id="sheets-giant-2"))

    def test_sheets_sizes_are_multiples_of_16(self):
        for w, h in colab_jobs.SHEETS_SIZES:
            self.assertEqual((w % 16, h % 16), (0, 0), (w, h))
        self.assertIn((1472, 1136), colab_jobs.SHEETS_SIZES)
        self.assertIn((1136, 1472), colab_jobs.SHEETS_SIZES)
        self.refused(anchor(width=1472, height=1140), words=("1472x1140",))


class SheetsImportTests(unittest.TestCase):
    setUp = SheetsBuildTests.setUp
    build = SheetsBuildTests.build

    def import_sheets(self):
        r = self.build()
        dl = self.tmp / "download"
        dl.mkdir()
        files = {f"{k}--c{c}.png": png((c * 40, len(k), 9)) for k in ("anchor-giant-winter", "plate-garden-spring")
                 for c in (1, 2, 3)}
        for n, d in files.items():
            (dl / n).write_bytes(d)
        (dl / "manifest.json").write_text(json.dumps({
            "schema": "earnalism.audiovisual-outputs.v1", "job_id": r["job_id"], "kind": "sheets",
            "input_zip_sha256": sha(Path(r["inputs_zip"]).read_bytes()), "model": {"repo": colab_jobs.SHEETS_REPO},
            "status": "COMPLETE", "packages": {"diffusers": "0.37.0"},
            "outputs": {n: sha(d) for n, d in files.items()}}))
        # the CLI's `job` records the target, as for every image job
        self.record.event("cli", "job_target", {"job_id": r["job_id"], "target": "refs", "kind": "sheets"})
        arts = importer.import_job(self.record, r, dl, self.ledger, 0.4)
        return r, files, arts

    def test_sheets_candidates_import_like_stills(self):
        r, files, arts = self.import_sheets()
        self.assertEqual(sorted((a["kind"], Path(a["path"]).name) for a in arts),
                         sorted(("sheets", n) for n in files))
        self.assertTrue(all(a["path"].startswith(f"sheets/{r['job_id']}/") for a in arts))

    def test_sheets_outputs_are_edit_ref_sources(self):
        r, files, _ = self.import_sheets()
        # a legacy film still to edit, with a sheets anchor as its reference
        self.record.event("cli", "job_target", {"job_id": "stills-film-01-r1", "target": "film-01", "kind": "stills"})
        folder = self.record.root / "stills" / "stills-film-01-r1"
        folder.mkdir(parents=True)
        (folder / "f01s001-1.png").write_bytes(png((1, 1, 1)))
        self.record.add_artifact("stills", folder / "f01s001-1.png", {"job_id": "stills-film-01-r1"})
        self.record.event("import", "accepted", {"job_id": "stills-film-01-r1", "kind": "stills"})
        self.assertIn("sheets", colab_jobs.IMAGE_KINDS)
        spec = {"target": "film-01", "job_id": "edit-x-1", "items": [{
            "key": "f01s001-1", "source": {"job": "stills-film-01-r1", "file": "f01s001-1.png"},
            "refs": [{"job": r["job_id"], "file": "anchor-giant-winter--c2.png"}],
            "instruction": "Make the giant in the picture match the giant of the reference sheet.",
            "seed": 5, "candidates": 1}]}
        e = colab_jobs.build_job("edit", self.record, spec, self.ledger, RATES, self.out, month="2026-12")
        with zipfile.ZipFile(e["inputs_zip"]) as z:
            job = json.loads(z.read("job.json"))
            ref = job["items"][0]["refs"][0]
            self.assertEqual((ref["job"], ref["file"]), (r["job_id"], "anchor-giant-winter--c2.png"))
            self.assertEqual(z.read(ref["member"]), files["anchor-giant-winter--c2.png"])


if __name__ == "__main__":
    unittest.main()
