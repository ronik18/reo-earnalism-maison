"""Isolated video entrypoint probes. No renders, provider calls or actual assets."""
import hashlib
import json
import zipfile
import os
import sys
import tempfile
from types import SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(HERE), *sys.path]):
    import asset_preflight
    import studio


class VideoChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_preuse_before_any_processing_or_delivery(self):
        studio.write(self.root / "rights-required.json", {})
        with patch.dict(os.environ, {}, clear=True), patch.dict(sys.modules, {"asset_preflight": asset_preflight}):
            for fn, args in ((studio.make_job, ("model",)), (studio.assemble, ()),
                             (studio.preview, ()), (studio.mix_score, ()),
                             (studio.render, (False,)), (studio.render, (True,)), (studio.release_check, ())):
                with self.subTest(function=fn.__name__, args=args):
                    self.assertRaises(asset_preflight.ClearanceError, fn, self.root, *args)
            self.assertEqual(["rights-required.json"], [p.name for p in self.root.iterdir()])

    def test_new_episode_without_marker_defaults_to_production(self):
        ep = self.root / "input.json"
        studio.write(ep, {"id": "fixture"})
        with patch.object(studio, "BASE", self.root), patch.object(studio, "verify_original"), \
             patch.object(studio, "normalize_episode", side_effect=lambda x: x), \
             patch.object(studio, "validate", side_effect=lambda x: x), \
             patch.dict(sys.modules, {"asset_preflight": asset_preflight}):
            with self.assertRaisesRegex(KeyError, "scenes"):
                studio.prepare(ep)
            folder, = (self.root / "outputs").iterdir()
            self.assertTrue((folder / "rights-required.json").is_file())

    def test_generation_guard_and_packaging(self):
        code = (HERE / "colab_runner.py").read_text()
        self.assertLess(code.index("_preuse(folder,'generation')"), code.index("runtime.setup_qwen("))
        self.assertIn("files['asset_preflight.py']", (HERE / "build_notebook.py").read_text())

    def test_policy_rotation_does_not_change_delivery(self):
        controls = ["rights-policy.json", "rights-preflight.json", "rights-required.json",
                    "rights-replacements.json"]
        for name in controls + ["payload.json"]:
            studio.write(self.root / name, {})
        initial = studio._delivery_payload(self.root)
        self.assertEqual(list(initial), ["payload.json"])
        studio.write(self.root / "delivery-manifest.json", initial)
        for name in controls:
            (self.root / name).write_text('{"changed":true}')
        self.assertEqual(initial, studio._delivery_payload(self.root))
        (self.root / "payload.json").write_text('{"changed":true}')
        self.assertNotEqual(initial, studio._delivery_payload(self.root))

    def test_transfer_excludes_control_and_evidence_files(self):
        ep = {"scenes": [{"id": "s"}], "private_test": True}
        studio.write(self.root / "episode.json", ep)
        studio.write(self.root / "evidence/grant.json", {})
        with patch.dict(os.environ, {}, clear=True), patch.dict(sys.modules, {"asset_preflight": asset_preflight}):
            self.assertEqual(studio.narration_transfer(self.root), [self.root / "episode.json"])
        self.assertNotIn("rights-policy.json", studio._transfer_names(ep))
        archive = self.root / "archive.zip"
        files = {"rights-policy.json": b"{}", "episode.json": json.dumps(ep).encode()}
        with zipfile.ZipFile(archive, "w") as z:
            for name, data in files.items():
                z.writestr(name, data)
            z.writestr("transfer-manifest.json", json.dumps({f: hashlib.sha256(b).hexdigest()
                                                             for f, b in files.items()}))
        with self.assertRaisesRegex(ValueError, "Unexpected narration"):
            studio.import_narration(archive, self.root / "intake")
        self.assertFalse((self.root / "intake").exists())

    def test_frozen_reference_and_public_copy_must_match_local_bytes(self):
        p = self.root / "current"
        for name in ("config/defaults.json", "current/runtime/defaults.json"):
            studio.write(self.root / name, {})
        for name in ("current/runtime/frozen-reference.mp4", "outputs/old/landscape.mp4",
                     "current/mix.wav", "public/runs/current/mix.wav"):
            path = self.root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"fixture")
        studio.write(p / "frozen-assets.json", {"source_private_edition": "old"})
        studio.write(p / "props.json", {"audio": "runs/current/mix.wav"})
        def resolved():
            return list(studio._runtime_inputs(p, "render-frozen", {}, None))
        with patch.object(studio, "BASE", self.root), patch.dict(sys.modules, {
                "frozen_edition": SimpleNamespace(FROZEN=["mix.wav"])}):
            self.assertIn("runtime/frozen-reference.mp4", resolved())
            for name in ("outputs/old/landscape.mp4", "public/runs/current/mix.wav"):
                (self.root / name).write_bytes(b"unapproved")
                self.assertRaises(ValueError, resolved)
                (self.root / name).write_bytes(b"fixture")

    def test_generation_model_swap_and_unlisted_intro(self):
        p = self.root / "current"
        for name in ("config/defaults.json", "current/runtime/defaults.json"):
            studio.write(self.root / name, {})
        voice = {"model_id": "speech", "model_revision": "first", "speaker": "Ryan"}
        studio.write(p / "runtime/voice.json", voice)
        with patch.object(studio, "BASE", self.root):
            self.assertIn("runtime/voice.json", list(studio._runtime_inputs(p, "generation", {}, voice)))
            studio_voice = p / "runtime/voice.json"
            studio_voice.write_text(json.dumps(dict(voice, speaker="other")))
            self.assertRaisesRegex(ValueError, "cannot synthesize", list,
                                   studio._runtime_inputs(p, "generation", {}, None))
            studio_voice.write_text(json.dumps(voice))
            swapped = dict(voice, model_revision="second")
            self.assertRaises(ValueError, list, studio._runtime_inputs(p, "generation", {}, swapped))
            ep = {"intro": {"asset_root": "brand", "enabled": True}}
            self.assertRaises(ValueError, list, studio._runtime_inputs(p, "assemble", ep, None))


if __name__ == "__main__":
    unittest.main()
