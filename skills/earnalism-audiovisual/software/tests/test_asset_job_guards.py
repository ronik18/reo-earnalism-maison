"""Exercise the real job and freeze boundaries with a local-only synthetic ledger."""
import hashlib
import importlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch


class JobGuardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.rec = SimpleNamespace(root=self.root, data={"title_slug": "fixture", "commercial": True}, event=Mock())
        self.ledger = SimpleNamespace(path=self.root / "ledger", reserve=Mock(side_effect=AssertionError("reserve")))
        # Import the full modules in an isolated namespace. No vendor, model or ledger access.
        package = ModuleType("_job_probe")
        package.__path__ = [str(Path(__file__).resolve().parents[1] / "eav")]
        modules = {package.__name__: package}
        for name in ("budget", "voice", "cast", "periodcheck", "record", "refpolicy", "lexlint", "compose"):
            modules["_job_probe." + name] = Mock()
        modules["_job_probe.budget"].SESSION_S = 3600
        modules["_job_probe.lexlint"].spec_problems.return_value = []
        modules["_job_probe.record"].Record.load.return_value = self.rec
        for context in (patch.dict(sys.modules, modules), patch.dict(os.environ, {}, clear=True)):
            context.start()
            self.addCleanup(context.stop)
        self.gate = importlib.import_module("_job_probe.asset_preflight")
        self.jobs = importlib.import_module("_job_probe.colab_jobs")
        self.refs = importlib.import_module("_job_probe.refsheets")
        self.plan = {"repo": "fixture", "revision": "one", "payload": {"items": [{"prompt": "illustration"}]},
                     "files": {"image.png": b"pixels"}, "compute": {}}
        self.jobs._plan = Mock(return_value=self.plan)
        self.jobs.gpu_plan = Mock(return_value={})
        self.jobs.route_legs = Mock(return_value=None)

    def pin(self, stage="job", **extra):
        inputs = {"source.json": b'{"text":"fixture"}', **extra}
        scope = {"territories": ["GB"], "platforms": ["channel"], "through": "perpetual"}
        def write(path, item):
            data = item if isinstance(item, bytes) else json.dumps(item, sort_keys=True).encode()
            (self.root / path).write_bytes(data)
            return hashlib.sha256(data).hexdigest()
        digests = {name: write(name, raw) for name, raw in inputs.items()}
        proof = write("proof.json", {"schema": "eav.origin.v1", "creator": "Test department",
                                     "files": digests, "method": "Original illustration", "original": True})
        rows = [{"path": name, "sha256": digest, "kind": "other", "basis": "original", "depends_on": [],
                 "evidence": [{"path": "proof.json", "sha256": proof}]} for name, digest in digests.items()]
        write(self.gate.MANIFEST, {"schema": "eav.rights.v1", **scope, "assets": rows})
        check = self.gate.require_clearance(self.root, digests, reviewed=[proof], required=scope)
        os.environ["EAV_RIGHTS_POLICY_SHA256"] = write(self.gate.POLICY, {
            "schema": "eav.policy.v1", "inputs": digests, "required": scope, "reviewed": [proof],
            "receipt_sha256": check["receipt_sha256"], "stages": [stage]})

    def build(self, kind="edit", **spec):
        self.jobs.build_job(kind, self.rec, {"job_id": "illustration", **spec}, self.ledger, {},
                            self.root / "jobs")

    def test_no_pin_before_reserve_or_local_build(self):
        self.jobs._build_local_music = Mock()
        self.assertRaises(ValueError, self.build, "music", route="local")
        self.assertRaises(ValueError, self.build)
        self.jobs._build_local_music.assert_not_called()
        self.ledger.reserve.assert_not_called()

    def test_source_alone_and_unlisted_pixels_are_insufficient(self):
        self.pin()
        self.assertRaisesRegex(ValueError, "Uncleared job media", self.build)
        request = self.jobs.job_rights_request("edit", self.rec, {}, {})
        self.pin(**{"request.json": request})
        self.assertRaisesRegex(ValueError, "Uncleared job media", self.build)
        self.ledger.reserve.assert_not_called()
        self.assertFalse((self.root / "jobs").exists())

    def test_exact_inputs_reach_reservation_only_after_clearance(self):
        request = self.jobs.job_rights_request("edit", self.rec, {}, {})
        self.assertEqual(request, self.jobs.job_rights_request("edit", self.rec, {}, {}))
        self.ledger.reserve.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])
        self.pin(**{"request.json": request, "image.png": b"pixels"})
        with self.assertRaisesRegex(AssertionError, "reserve"):
            self.build()
        self.ledger.reserve.assert_called_once()

    def test_prompt_model_and_picture_drift_block_before_reservation(self):
        request = self.jobs.job_rights_request("edit", self.rec, {}, {})
        self.pin(**{"request.json": request, "image.png": b"pixels"})
        for change in ({"revision": "two"}, {"files": {"image.png": b"different"}},
                       {"payload": {"items": [{"prompt": "changed"}]}}):
            with patch.dict(self.plan, change):
                self.assertRaises(ValueError, self.build)
        self.ledger.reserve.assert_not_called()

    def test_dynamic_sound_refused_including_resolved_payload(self):
        self.pin()
        self.assertRaisesRegex(ValueError, "sound search", self.jobs._guard_job, self.rec, "film_clips",
                               {"sfx": {"wind": "query"}}, self.plan)
        self.assertRaisesRegex(ValueError, "sound search", self.build, "sfx")
        self.assertRaisesRegex(ValueError, "sound search", self.build, "edit", sfx={"sound": "query"})
        self.plan["payload"]["sfx"] = {"wave": "query"}
        self.assertRaisesRegex(ValueError, "sound search", self.build)
        self.ledger.reserve.assert_not_called()

    def test_local_music_requires_the_same_reviewed_samples_before_build(self):
        compose = sys.modules["_job_probe.compose"]
        compose.KIT = self.root / "kit"
        compose.KIT.mkdir()
        compose.check_kit.return_value = []
        compose.COMPOSER = "local"
        manifest, sample = b"fixture manifest", b"fixture sample"
        (compose.KIT / "manifest.json").write_bytes(manifest)
        (compose.KIT / "note.wav").write_bytes(sample)
        request = self.jobs.job_rights_request("music", self.rec, {"route": "local"})
        content = {"request.json": request, "kit.json": manifest}
        self.jobs._build_local_music = Mock()
        self.pin(**content)
        self.assertRaisesRegex(ValueError, "Uncleared job media", self.build, "music", route="local")
        self.jobs._build_local_music.assert_not_called()
        self.pin(**{**content, "note.wav": sample})
        self.build("music", route="local")
        (compose.KIT / "note.wav").write_bytes(b"changed sample")
        self.assertRaisesRegex(ValueError, "Uncleared job media", self.build, "music", route="local")
        self.jobs._build_local_music.assert_called_once()
        self.ledger.reserve.assert_not_called()

    def test_planning_and_unmanaged_fixture_stay_available(self):
        self.jobs.job_rights_request("edit", self.rec, {}, {})
        self.ledger.reserve.assert_not_called()
        self.rec.data = {"title_slug": "fixture", "private_test": True}
        with self.assertRaisesRegex(AssertionError, "reserve"):
            self.build()
        self.ledger.reserve.assert_called_once()

    def test_replacement_and_redo_cannot_reuse_unrelated_requests(self):
        request = self.jobs.job_rights_request("edit", self.rec, {}, {})
        self.pin(**{"request.json": request, "image.png": b"pixels"})
        self.jobs._replacement_plan = Mock(return_value=dict(self.plan, payload={"items": ["new"]}))
        self.jobs._redo_plan = Mock(return_value=dict(self.plan, payload={"units": ["changed"]}))
        old = {"job_id": "prior", "chunk": {"group": "a", "index": 1, "of": 2}}
        args = {"k": 1, "job_json": old, "build": {}, "unit_keys": ["one"]}
        for mode in ("replace", "redo"):
            with self.subTest(route=mode):
                self.assertRaisesRegex(ValueError, "Resolved job", self.jobs.build_job, "narration",
                                       self.rec, {}, self.ledger, {}, self.root / "jobs", **{mode: args})
        self.ledger.reserve.assert_not_called()

    def test_masked_source_needs_clearance_even_if_the_edit_is_cleared(self):
        name = "plate-room-night"
        file = self.root / (name + "--c1.png")
        data = b"edited picture"
        recorded = (file, hashlib.sha256(data).hexdigest())
        self.jobs._imported_images = Mock(return_value=({"a": ("edit", "refs")}, {("a", file.name): recorded}))
        self.refs._clean_check = Mock(return_value=self.root / "check.json")
        self.refs._full_precision = Mock()
        def checked_mask(*args):
            args[-1].add(hashlib.sha256(b"prior").hexdigest())
            return {"verdict": "pass"}
        self.refs._mask_holds = checked_mask
        picks = {name: {"job": "a", "file": file.name}}
        self.pin("refpipe-freeze", **{file.name: data})
        with self.assertRaisesRegex(self.refs.RefStop, "masked source"):
            self.refs.freeze(self.root, picks, "fixture", "test")
        self.rec.event.assert_not_called()
        self.pin("refpipe-freeze", **{file.name: data, "prior.png": b"prior"})
        self.refs.freeze(self.root, picks, "fixture", "test")
        self.rec.event.assert_called_once()

    def test_freeze_holds_on_unknown_asset_before_any_write(self):
        name = "plate-room-night"
        file = self.root / (name + "--c1.png")
        data = b"picture"
        file.write_bytes(data)
        recorded = (file, hashlib.sha256(data).hexdigest())
        self.jobs._imported_images = Mock(return_value=({"a": ("sheets", "refs")}, {("a", file.name): recorded}))
        self.refs._clean_check = Mock(return_value=self.root / "report.json")
        picks = {name: {"job": "a", "file": file.name}}
        self.pin("refpipe-freeze")
        self.assertRaises(ValueError, self.refs.freeze, self.root, picks, "fixture", "test")
        self.assertFalse(self.refs.path(self.root).exists())
        self.rec.event.assert_not_called()
        self.pin("refpipe-freeze", **{file.name: data})
        self.refs.freeze(self.root, picks, "fixture", "test")
        self.rec.event.assert_called_once()
        self.assertEqual(self.refs.load(self.root)["plates"][name]["sha256"], recorded[1])


if __name__ == "__main__":
    unittest.main()
