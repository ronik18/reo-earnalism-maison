"""reference-v1 model policy (spec 3.1): a title opts in with "pipeline": "reference-v1" in record.json; such a
title refuses a job by what it would load (FLUX.1-schnell stills, Wan clips in film_clips or reel_clips, SDXL
inpainting in the GPU retouch job) with a Stop that names the policy; a depth-only film_clips job and the local CPU
retouch tool stay allowed. A record without the key is the legacy pipeline and builds exactly as before."""
import json
import tempfile
import unittest
from pathlib import Path

from eav import colab_jobs, refpolicy
from eav.budget import Ledger
from eav.record import Record

RATES = {k: {"s_per_step": 1.0, "units_per_hour": 10.0, "decode_s": 30, "export_s": 20}
         for k in ("narration", "stills", "music", "retouch", "edit", "sheets")}
RATES["sheets"]["steps"] = colab_jobs.SHEETS_STEPS
RATES["film_clips"] = {"units_per_hour_a100": 9.0}


def title(tmp: Path, pipeline=None) -> Record:
    rec = Record.create(tmp / "rec", "giant", {"x": 1})
    if pipeline is not None:
        rec.data["pipeline"] = pipeline
        rec._save()
    return rec


class PolicyTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)

    def test_legacy_title_has_no_pipeline(self):
        rec = title(self.tmp)
        self.assertIsNone(refpolicy.pipeline_of(rec.root))
        self.assertIsNone(refpolicy.check_job(rec.root, "stills", {}))
        self.assertIsNone(refpolicy.check_job(rec.root, "film_clips", {}))
        self.assertIsNone(refpolicy.check_job(None, "stills", {}))   # no title root: nothing to read, legacy

    def test_reference_title_refuses_flux_stills_and_wan_clips(self):
        rec = title(self.tmp, refpolicy.PIPELINE)
        self.assertEqual(refpolicy.pipeline_of(rec.root), "reference-v1")
        for kind in ("stills", "film_clips"):
            with self.assertRaises(refpolicy.PolicyStop) as caught:
                refpolicy.check_job(rec.root, kind, {})
            self.assertIsInstance(caught.exception, ValueError)
            msg = str(caught.exception)
            self.assertIn("reference-v1", msg)
            self.assertIn("references/model-policy.json", msg)
            self.assertIn(kind, msg)

    def test_reference_title_refuses_wan_reel_clips(self):
        rec = title(self.tmp, refpolicy.PIPELINE)
        with self.assertRaises(refpolicy.PolicyStop) as caught:
            refpolicy.check_job(rec.root, "reel_clips", {"reel": 1, "items": [{"key": "r1-1"}]})
        self.assertIn("Wan 2.2", str(caught.exception))
        self.assertIn("references/model-policy.json", str(caught.exception))
        self.assertIsNone(refpolicy.check_job(title(self.tmp / "legacy").root, "reel_clips", {"items": [{"key": "r"}]}))

    def test_reference_title_refuses_the_gpu_sdxl_retouch_job(self):
        rec = title(self.tmp, refpolicy.PIPELINE)
        with self.assertRaises(refpolicy.PolicyStop) as caught:
            refpolicy.check_job(rec.root, "retouch", {"items": [{"key": "f01s001-1"}]})
        self.assertIn("SDXL inpainting", str(caught.exception))
        self.assertIn("eav retouch", str(caught.exception))   # the hint names the allowed local tool
        ledger = Ledger(self.tmp / "ledger.json")
        with self.assertRaises(refpolicy.PolicyStop):
            colab_jobs.build_job("retouch", rec, {"items": [{"key": "f01s001-1"}]}, ledger, RATES,
                                 rec.root / "jobs", month="2026-12")
        self.assertEqual(ledger._load(), [])

    def test_local_cpu_retouch_tool_is_not_refused(self):
        """The local retouch (eav retouch: eav/retouch.py, CPU, $0) is not a GPU job: it loads no model the policy
        names and never passes through the builders, so it works on a reference-v1 title."""
        from PIL import Image
        from eav import retouch
        title(self.tmp, refpolicy.PIPELINE)
        img = Image.new("RGB", (64, 64), (200, 180, 160))
        img.putpixel((32, 32), (10, 10, 10))
        out, method = retouch.retouch(img, [retouch.parse_region("28,28,8,8")], retouch.seed_from_sha("0" * 64))
        self.assertEqual(out.size, (64, 64))
        self.assertEqual(refpolicy.loads("local_retouch", {}), ())
        src = Path(retouch.__file__).read_text(encoding="utf-8")
        self.assertNotIn("build_job", src)

    def test_depth_only_film_clips_is_allowed_but_clips_are_refused(self):
        rec = title(self.tmp, refpolicy.PIPELINE)
        depth = {"depth_stills": {"f01s001-2.png": {"path": "x.png"}}}
        self.assertTrue(refpolicy.depth_only(depth))
        self.assertEqual(refpolicy.loads("film_clips", depth), (refpolicy.DEPTH,))
        self.assertIsNone(refpolicy.check_job(rec.root, "film_clips", depth))
        self.assertIsNone(refpolicy.check_job(rec.root, "film_clips", {**depth, "items": []}))
        for spec in ({**depth, "items": [{"key": "f01s001-1"}]}, {"items": [{"key": "f01s001-1"}]}, {},
                     {"items": []}, {**depth, "items": "x"}):
            with self.assertRaises(refpolicy.PolicyStop, msg=spec) as caught:
                refpolicy.check_job(rec.root, "film_clips", spec)
            self.assertIn("Wan 2.2", str(caught.exception))
            self.assertIn("depth-only", str(caught.exception))

    def test_reference_title_refuses_through_the_builder(self):
        """colab_jobs._plan calls check_job first: the stills spec is refused before any other check or reservation."""
        rec = title(self.tmp, refpolicy.PIPELINE)
        ledger = Ledger(self.tmp / "ledger.json")
        out = rec.root / "jobs"
        spec = {"items": [{"key": "f01s001-1", "prompt": "A giant's garden.", "seed": 1}]}
        with self.assertRaises(refpolicy.PolicyStop) as caught:
            colab_jobs.build_job("stills", rec, spec, ledger, RATES, out, month="2026-12")
        self.assertIn("references/model-policy.json", str(caught.exception))
        self.assertEqual(ledger._load(), [])
        self.assertFalse(out.exists())

    def test_legacy_title_builds_stills_unchanged(self):
        rec = title(self.tmp)
        ledger = Ledger(self.tmp / "ledger.json")
        spec = {"job_id": "stills-x-1", "items": [{"key": "f01s001-1", "prompt": "A giant's garden.", "seed": 1}]}
        r = colab_jobs.build_job("stills", rec, spec, ledger, RATES, rec.root / "jobs", month="2026-12")
        self.assertEqual(r["job_id"], "stills-x-1")

    def test_reference_title_allows_edit_and_sheets(self):
        rec = title(self.tmp, refpolicy.PIPELINE)
        self.assertIsNone(refpolicy.check_job(rec.root, "edit", {}))
        self.assertIsNone(refpolicy.check_job(rec.root, "sheets", {}))
        self.assertIsNone(refpolicy.check_job(rec.root, "edit", {"model": "Qwen/Qwen-Image-Edit-2511"}))
        self.assertIsNone(refpolicy.check_job(rec.root, "sheets", {"model": "Qwen/Qwen-Image"}))
        with self.assertRaises(refpolicy.PolicyStop):
            refpolicy.check_job(rec.root, "sheets", {"model": "black-forest-labs/FLUX.1-schnell"})
        with self.assertRaises(refpolicy.PolicyStop):
            refpolicy.check_job(rec.root, "edit", {"repo": "Qwen/Qwen-Image"})

    def test_unknown_pipeline_value_is_refused(self):
        rec = title(self.tmp, "reference-v9")
        with self.assertRaises(refpolicy.PolicyStop) as caught:
            refpolicy.check_job(rec.root, "edit", {})
        self.assertIn("reference-v9", str(caught.exception))

    def test_policy_file_roles_match_spec(self):
        policy = refpolicy.load_policy()
        self.assertEqual(policy["schema"], "eav.model-policy/1")
        self.assertEqual(policy["pipeline"], "reference-v1")
        self.assertEqual(policy["roles"], {"sheets": ["Qwen/Qwen-Image"], "edit": ["Qwen/Qwen-Image-Edit-2511"],
                                           "motion": ["kling-4", "veo-3.1-lite", "seedance-2.5", "minimax-h3"],  # minimax-h3: owner, 14 Dec 2026
                                           "glide": ["camera"]})
        self.assertEqual(set(policy["refused_loads"]), {"FLUX.1-schnell", "Wan 2.2", "SDXL inpainting"})
        self.assertEqual(refpolicy.allowed("sheets"), ("Qwen/Qwen-Image",))
        self.assertEqual(refpolicy.allowed("edit"), ("Qwen/Qwen-Image-Edit-2511",))
        self.assertEqual(refpolicy.allowed("motion"), ("kling-4", "veo-3.1-lite", "seedance-2.5", "minimax-h3"))
        with self.assertRaises(ValueError):
            refpolicy.allowed("stills")
        # the builder's own pins are the policy's models
        self.assertEqual(colab_jobs.EDIT_REPO, refpolicy.allowed("edit")[0])
        self.assertEqual(colab_jobs.SHEETS_REPO, refpolicy.allowed("sheets")[0])

    def test_policy_file_is_valid_json_with_schema(self):
        text = refpolicy.POLICY_PATH.read_text(encoding="utf-8")
        self.assertEqual(json.loads(text)["schema"], "eav.model-policy/1")
        self.assertEqual(refpolicy.POLICY_PATH.relative_to(refpolicy.POLICY_PATH.parents[1]).as_posix(),
                         "references/model-policy.json")


if __name__ == "__main__":
    unittest.main()
