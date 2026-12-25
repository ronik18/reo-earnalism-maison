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

    def _pin(self, folder, names, stages, use=None):
        scope = {"territories": ["WORLD"], "platforms": ["channel"], "through": "perpetual"}
        if use:
            scope["use_sha256"] = use
        items = {name: studio.sha(folder / name) for name in names}
        studio.write(folder / "origin.json", {"schema": "eav.origin.v1", "files": items, "original": True,
                                             "method": "Generated test fixture", "creator": "Unit test"})
        proof = {"path": "origin.json", "sha256": studio.sha(folder / "origin.json")}
        rows = [{"path": k, "sha256": v, "depends_on": [], "kind": "other", "basis": "original",
                 "evidence": [proof]} for k, v in items.items()]
        studio.write(folder / asset_preflight.MANIFEST, dict(scope, schema="eav.rights.v1", assets=rows))
        reviewed = [proof["sha256"]]
        receipt = asset_preflight.require_clearance(folder, items, required=scope, reviewed=reviewed)
        studio.write(folder / asset_preflight.POLICY, {"schema": "eav.policy.v1", "required": scope,
                     "inputs": items, "stages": stages, "reviewed": reviewed,
                     "receipt_sha256": receipt["receipt_sha256"]})
        return studio.sha(folder / asset_preflight.POLICY)

    def test_nested_render_and_assemble_require_their_own_reservations(self):
        p = self.root / "current"
        files = ["episode.json", "runtime/defaults.json", "raw/a.wav", "alignment/a.json"]
        for f in files:
            studio.write(p / f, {"commercial": True})
        studio.write(self.root / "config/defaults.json", {"commercial": True})
        use = "a"*64
        pin = self._pin(p, files, ["render", "assemble", "preview"], use)
        env = {"EAV_RIGHTS_POLICY_SHA256": pin, "EAV_RIGHTS_RESERVATION_SHA256":
               asset_preflight.reservation_binding(p, "render", pin, use)}

        class Checked(Exception):
            pass

        def after_gate(*args):
            raise Checked()

        modules = {"asset_preflight": asset_preflight,
                   "expectations": SimpleNamespace(audit=lambda _: None),
                   "audience_plan": SimpleNamespace(initialize=lambda _: None, referenced_assets=lambda _: None),
                   "future_music_policy": SimpleNamespace(require_supported_assembly_music=after_gate)}
        with patch.dict(os.environ, env, clear=True), patch.object(studio, "BASE", self.root), \
             patch.dict(sys.modules, modules):
            with self.assertRaisesRegex(asset_preflight.ClearanceError, "reservation"):
                studio.render(p)
            os.environ["EAV_RIGHTS_RESERVATION_SHA256_ASSEMBLE"] = asset_preflight.reservation_binding(
                p, "assemble", pin, use)
            with self.assertRaises(Checked):
                studio.render(p)
            os.environ["EAV_RIGHTS_RESERVATION_SHA256_PREVIEW"] = asset_preflight.reservation_binding(
                p, "preview", pin, use)
            self.assertEqual(studio._preuse(p, "preview")["status"], "CLEAR")
            self.assertRaises(asset_preflight.ClearanceError, asset_preflight._path, "speech-preview.wav")

    def test_only_integrity_bound_private_derivatives_are_separate_from_the_final_inventory(self):
        p = self.root / "current"
        files = ["episode.json", "landscape.mp4", "portrait-captioned.mp4"]
        previews = [name + "-preview." + ext for name in ("landscape", "portrait") for ext in ("mp4", "webm")]
        for f in files + previews:
            studio.write(p / f, {"commercial": True, "fixture": f})
        payload = studio._delivery_payload(p)
        studio.write(p / "delivery-manifest.json", payload)
        pin = self._pin(p, files + ["delivery-manifest.json"], ["release"])
        with patch.dict(os.environ, {"EAV_RIGHTS_POLICY_SHA256": pin}, clear=True), \
             patch.dict(sys.modules, {"asset_preflight": asset_preflight}):
            result = studio._preuse(p, "release")
            self.assertFalse(result["publication"])
            self.assertTrue(all(payload[f] not in result["inventory_sha256"] for f in previews))
            old = (p / previews[0]).read_bytes()
            (p / previews[0]).write_bytes(b"changed proxy")
            self.assertRaisesRegex(ValueError, "private rendition", studio._preuse, p, "release")
            (p / previews[0]).write_bytes(old)
            (p / "landscape.mp4").write_bytes(old)
            self.assertRaises(asset_preflight.ClearanceError, studio._preuse, p, "release")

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
