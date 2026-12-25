"""Local, synthetic regression cases. Never contact a provider or mutate a production root."""
import ast
import copy
import hashlib
import importlib.util
import json
import os
import tempfile
from types import SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("rights_probe", HERE / "eav/asset_preflight.py")
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


class RightsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.scope = {"territories": ["GB", "JP"], "platforms": ["channel"], "through": "perpetual"}
        self.input = self.write("art.bin", b"vector drawing")
        self.items = {"art.bin": self.input["sha256"]}
        self.origin = {"schema": "eav.origin.v1", "files": self.items.copy(),
                       "creator": "Art department", "method": "Original drawing", "original": True}
        self.row = {**self.input, "kind": "frame", "basis": "original", "depends_on": [],
                    "evidence": [self.write("origin.json", self.origin)]}
        self.manifest = {"schema": "eav.rights.v1", **copy.deepcopy(self.scope), "assets": [self.row]}
        self.trusted = [self.row["evidence"][0]["sha256"]]
        self.grant = {"schema": "eav.grant.v1", "files": self.items.copy(), "basis": "licensed",
                      **copy.deepcopy(self.scope), "commercial": True, "approved": True, "limits": [],
                      "documents": [self.write("record.txt", b"fixture terms")]}

    def write(self, name, obj):
        raw = obj if isinstance(obj, bytes) else json.dumps(obj, sort_keys=True).encode()
        (self.root / name).write_bytes(raw)
        return {"path": name, "sha256": hashlib.sha256(raw).hexdigest()}

    def license(self, **updates):
        grant = dict(self.grant, **updates)
        proof = self.write("grant.json", grant)
        self.row.update(basis=grant["basis"], evidence=[proof])
        self.trusted = [proof["sha256"]]

    def verify(self, **kw):
        self.write(gate.MANIFEST, self.manifest)
        return gate.require_clearance(self.root, self.items, reviewed=self.trusted, required=self.scope, **kw)

    def pin(self, stages=("render",)):
        ticket = self.verify()
        policy = {"schema": "eav.policy.v1", "required": self.scope, "stages": list(stages),
                  "reviewed": self.trusted, "inputs": self.items,
                  "receipt_sha256": ticket["receipt_sha256"]}
        return self.write(gate.POLICY, policy)["sha256"]

    def test_original_has_no_irrelevant_third_party_requirement(self):
        ticket = self.verify()
        self.assertEqual("CLEAR", ticket["status"])
        self.assertFalse(ticket["publication"])
        self.assertEqual(ticket, self.verify(expected_receipt=ticket["receipt_sha256"]))

    def test_missing_empty_and_undeclared(self):
        for invalid in ({}, {"bad": "0" * 64}, {**self.items, "extra": "0" * 64}):
            self.write(gate.MANIFEST, self.manifest)
            self.assertRaises(gate.ClearanceError, gate.require_clearance, self.root, invalid,
                              required=self.scope, reviewed=self.trusted)
        self.manifest["assets"].append(self.row.copy())
        self.assertRaises(gate.ClearanceError, self.verify)
        self.manifest["assets"] = []
        self.assertRaises(gate.ClearanceError, self.verify)

    def test_no_waiver_or_unknown_category(self):
        self.row["waiver"] = True
        self.assertRaises(gate.ClearanceError, self.verify)
        del self.row["waiver"]
        self.row["kind"] = "unresolved"
        self.assertRaises(gate.ClearanceError, self.verify)

    def test_placeholder_proxies_and_unsafe_paths(self):
        for name in ("../outside", "/absolute", "a/../b", "./art", "b//c", "C:\\file",
                     "track-preview.wav", "TBD.mp4", "temp/a.wav", "logo_stub.png"):
            with self.subTest(name=name):
                self.assertRaises(gate.ClearanceError, gate._path, name)
        for raw in (b"", b"placeholder", b"pending"):
            rec = self.write("label", raw)
            self.assertRaises(gate.ClearanceError, gate._read, self.root, "label", rec["sha256"])
        (self.root / "link").symlink_to("art.bin")
        self.assertRaises(gate.ClearanceError, gate._read, self.root, "link")
        self.assertRaises(gate.ClearanceError, gate._inventory, {"a": "1"*64, "A": "2"*64})

    def test_duplicate_keys_nan_and_unfinished_origin(self):
        for raw in (b'{"approved":false,"approved":true}', b'{"value":NaN}', b'[]', b'{}',
                    b'{"schema":"eav.origin.v1","original":false}'):
            self.row["evidence"] = [self.write("origin.json", raw)]
            self.assertRaises(gate.ClearanceError, self.verify)
        self.origin["creator"] = "unknown"
        self.row["evidence"] = [self.write("origin.json", self.origin)]
        self.assertRaises(gate.ClearanceError, self.verify)

    def test_changed_files_or_evidence_are_held(self):
        self.verify()
        self.write("art.bin", b"changed pixels")
        self.assertRaises(gate.ClearanceError, self.verify)
        self.write("art.bin", b"vector drawing")
        self.write("origin.json", dict(self.origin, method="different process"))
        self.assertRaises(gate.ClearanceError, self.verify)
        (self.root / "origin.json").unlink()
        self.assertRaises(gate.ClearanceError, self.verify)

    def test_origin_requires_identity_and_truthful_fields(self):
        for changes in ({"files": {}}, {"original": 1}, {"files": {"art.bin": "a" * 64}},
                        {"method": ""}, {"files": None}, {"creator": "TBD"}):
            self.row["evidence"] = [self.write("origin.json", dict(self.origin, **changes))]
            self.trusted.append(self.row["evidence"][0]["sha256"])
            self.assertRaises(gate.ClearanceError, self.verify)

    def test_commercial_use_requires_exact_independent_digest(self):
        for basis in ("licensed", "public-domain"):
            self.license(basis=basis, territories=["WORLD"])
            self.verify()
            self.trusted.clear()
            self.assertRaises(gate.ClearanceError, self.verify)

    def test_insufficient_grant_never_accepted_even_when_digest_is_listed(self):
        for changes in ({"territories": ["GB"]}, {"through": "2000-01-01"},
                        {"through": "2999-01-01"}, {"through": None}, {"platforms": ["other"]},
                        {"commercial": 1}, {"approved": "yes"}, {"documents": []}, {"files": []},
                        {"limits": ["unclear"]}, {"limits": [{"obligation": "missing", "proof": {}}]}):
            self.license(**changes)
            self.assertRaises(gate.ClearanceError, self.verify)

    def test_proven_obligations_and_document_integrity(self):
        proof = self.write("credit.txt", b"attribution fixture")
        self.license(limits=[{"obligation": "attribution", "proof": proof}])
        self.verify()
        self.write("credit.txt", b"missing credits")
        self.assertRaises(gate.ClearanceError, self.verify)
        self.license()
        self.write("record.txt", b"changed")
        self.assertRaises(gate.ClearanceError, self.verify)

    def test_selected_scope_cannot_be_narrowed(self):
        self.manifest["territories"] = ["GB"]
        self.assertRaises(gate.ClearanceError, self.verify)
        self.manifest.update(self.scope)
        self.manifest["through"] = "2000-01-01"
        self.assertRaises(gate.ClearanceError, self.verify)

    def add_derived(self):
        child = self.write("scene.bin", b"composite")
        self.items["scene.bin"] = child["sha256"]
        proof = dict(self.origin, files={"scene.bin": child["sha256"]},
                     dependencies={"scene.bin": self.origin["files"]})
        self.manifest["assets"].append({**child, "kind": "video", "basis": "original",
                                       "evidence": [self.write("scene.json", proof)], "depends_on": ["art.bin"]})
        self.trusted.append(self.manifest["assets"][-1]["evidence"][0]["sha256"])

    def test_dependency_removal_cycle_and_change(self):
        self.add_derived()
        self.verify()
        self.row["depends_on"] = ["absent.bin"]
        self.assertRaises(gate.ClearanceError, self.verify)
        self.row["depends_on"] = ["scene.bin"]
        self.origin["dependencies"] = {"art.bin": {"scene.bin": self.items["scene.bin"]}}
        self.row["evidence"] = [self.write("origin.json", self.origin)]
        self.trusted.append(self.row["evidence"][0]["sha256"])
        with self.assertRaisesRegex(gate.ClearanceError, "cyclic"):
            self.verify()
        self.row["depends_on"] = []
        del self.origin["dependencies"]
        self.row.update(self.write("art.bin", b"new drawing"))
        self.items["art.bin"] = self.origin["files"]["art.bin"] = self.row["sha256"]
        self.row["evidence"] = [self.write("origin.json", self.origin)]
        self.trusted.append(self.row["evidence"][0]["sha256"])
        with self.assertRaisesRegex(gate.ClearanceError, "dependency"):
            self.verify()

    def test_replacement_or_removal_requires_clean_rescan(self):
        prior = self.verify()["receipt_sha256"]
        self.license()
        self.trusted.clear()
        self.assertRaises(gate.ClearanceError, self.verify)
        self.row.update(self.write("other.bin", b"new drawing"))
        self.items = {"other.bin": self.row["sha256"]}
        self.row.update(basis="original", evidence=[self.write("new.json", dict(self.origin, files=self.items))])
        self.trusted.append(self.row["evidence"][0]["sha256"])
        self.verify()
        self.assertRaises(gate.ClearanceError, self.verify, expected_receipt=prior)
        self.add_derived()
        self.manifest["assets"].pop()
        self.assertRaises(gate.ClearanceError, self.verify)
        del self.items["scene.bin"]
        self.verify()

    def test_unmanaged_is_not_a_pass_and_production_cannot_skip_the_pin(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(gate.guard(self.root, "render"))
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render", record={"commercial": True})
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "release", record={"private_test": False})
            self.verify()
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render")

    def test_controller_pin_scope_stage_inventory_and_absence(self):
        pin = self.pin()
        with patch.dict(os.environ, {"EAV_RIGHTS_POLICY_SHA256": pin}):
            self.assertEqual(gate.guard(self.root, "render", known=["art.bin"])["status"], "CLEAR")
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "release")
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render", known=["missing.wav"])
            self.write(gate.POLICY, {})
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render")
            (self.root / gate.POLICY).unlink()
            (self.root / gate.MANIFEST).unlink()
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render")

    def test_dispatcher_order_and_portable_copy(self):
        code = (HERE / "eav/cli.py").read_text()
        tree = ast.parse(code)
        functions = {f.name: ast.get_source_segment(code, f) for f in tree.body
                     if isinstance(f, ast.FunctionDef) and f.name in ("main", "_modal_job", "cmd_exchange_stage")}
        self.assertLess(functions["main"].index("_rights_gate(args)"), functions["main"].index("COMMANDS["))
        for key in ("_modal_job", "cmd_exchange_stage"):
            self.assertIn("guard(rec.root", functions[key])
        nodes = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef)}
        for name, action in (("cmd_adopt", "_adopt_write"), ("_cinematic_stills", "link"),
                             ("_film_stills", "link"), ("cmd_film", "_measured_track"),
                             ("_film_shots", "_shot_assets")):
            ops = [(getattr(n.func, "id", getattr(n.func, "attr", None)), n.lineno)
                   for n in ast.walk(nodes[name]) if isinstance(n, ast.Call)]
            self.assertLess(min(line for op, line in ops if op == "guard"),
                            min(line for op, line in ops if op == action))
        sibling = HERE.parents[1] / "earnalism-video/software/asset_preflight.py"
        if sibling.parent.is_dir():
            self.assertEqual(sibling.read_bytes(), (HERE / "eav/asset_preflight.py").read_bytes())

    def alternate(self, name):
        item = self.write(name, name.encode())
        origin = dict(self.origin, files={name: item["sha256"]})
        proof = self.write(name+".json", origin)
        self.trusted.append(proof["sha256"])
        return {**item, "kind": "frame", "basis": "original", "depends_on": [], "evidence": [proof]}

    def recovery(self, *alternates, optional=False, mismatch=False):
        self.write(gate.MANIFEST, self.manifest)
        rule = {"schema": "eav.replacements.v1", **self.input, "kind": "frame",
                "optional": optional, "equivalents": list(alternates)}
        pin = self.write("rights-replacements.json", rule)["sha256"]
        return gate.propose_recovery(self.root, self.items, "art.bin",
                                     plan_sha256="1"*64 if mismatch else pin,
                                     required=self.scope, reviewed=self.trusted)

    def test_verified_equivalent_invalidates_dependencies_without_writing(self):
        self.license()
        self.trusted.clear()
        self.add_derived()
        self.assertRaises(gate.ClearanceError, self.verify)
        good = self.alternate("redraw.bin")
        decision = self.recovery(dict(good, kind="voice"), dict(good, evidence=[]), good)
        self.assertEqual(decision["replacement"], good)
        self.assertEqual(decision["status"], "REBUILD_REQUIRED")
        self.assertEqual(decision["stale"], ["art.bin", "scene.bin"])
        self.assertIn("reviews", decision["invalidate"])
        self.assertFalse(decision["publication"])
        self.assertEqual(json.loads((self.root / gate.MANIFEST).read_text()), self.manifest)
        self.assertRaises(gate.ClearanceError, self.verify)

    def test_no_unauthorized_or_unverified_substitution(self):
        good = self.alternate("new.bin")
        self.assertRaises(gate.ClearanceError, self.recovery, good)
        self.license()
        self.trusted.clear()
        self.assertRaises(gate.ClearanceError, self.recovery, good, mismatch=True)
        for broken in (dict(good, kind="voice"), dict(good, evidence=[]), self.row,
                       dict(good, depends_on=["art.bin"]), dict(good, sha256="f"*64)):
            self.assertEqual(self.recovery(broken)["action"], "hold")

    def test_removal_requires_optional_and_clear_remaining_work(self):
        self.row["evidence"] = []
        self.assertEqual(self.recovery(optional=True)["status"], "HOLD")
        other = self.alternate("second.bin")
        self.items[other["path"]] = other["sha256"]
        self.manifest["assets"].append(other)
        self.assertEqual(self.recovery()["action"], "hold")
        decision = self.recovery(optional=True)
        self.assertEqual(decision["action"], "remove")
        self.assertFalse(decision["publication"])
        self.assertEqual(decision["status"], "REBUILD_REQUIRED")
        self.write("second.bin", b"changed")
        self.assertEqual(self.recovery(optional=True)["action"], "hold")
        self.assertEqual(self.recovery(self.alternate("good.bin"))["action"], "hold")

    def test_new_production_managed_by_default(self):
        for record in ({}, {"commercial": 0}, {"commercial": True, "private_test": True},
                       {"rights_preflight": False, "private_test": True}):
            self.assertTrue(gate.production(record))
        self.assertFalse(gate.production({"commercial": False}))
        self.assertFalse(gate.production({"private_test": True}))
        self.write("rights-required.json", {})
        with patch.dict(os.environ, {}, clear=True):
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render", record={})

    def test_directory_inventory_covers_all_files(self):
        pin = self.pin()
        d = self.root / "takes"
        d.mkdir()
        with patch.dict(os.environ, {"EAV_RIGHTS_POLICY_SHA256": pin}):
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render", known=[d])
            self.write("takes/a.wav", b"unlisted")
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render", known=[d])

    def test_cli_resolves_actual_media_and_standalone_inputs(self):
        # Exercise the real argument binder without importing any provider integrations.
        code = (HERE / "eav/cli.py").read_text()
        names = ("_film_target", "_rights_inputs")
        parts = [n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef) and n.name in names]
        env = {"Path": Path, "_json": lambda p: json.loads(Path(p).read_text())}
        exec(compile(ast.Module(body=parts, type_ignores=[]), "binder", "exec"), env)
        def bound(cmd, alone=False, **kw):
            return set(env["_rights_inputs"](SimpleNamespace(command=cmd, **kw), self.root, alone))
        self.assertEqual(bound("sound-cues", True, words="/inputs/words"), {Path("/inputs/words")})
        self.assertEqual(bound("job", voice="preset"), {"source.json"})
        self.assertEqual(bound("sound-cues", True, library="/audio"), {Path("/audio")})
        self.assertIn(self.root / "takes", bound("import", source=self.root / "takes"))
        self.assertIn(self.root / "audio", bound("import-take", audio=self.root / "audio"))
        self.write("fx.json", {"foley": [{"path": "splash.wav"}]})
        found = bound("cue", stems="stems", fx=self.root / "fx.json", feedback=False,
                      voice=None, film=1, scene="s", pick=False)
        self.assertIn(self.root / "splash.wav", found)
        self.assertIn(self.root / "film/film-01/voice/s.wav", found)
        self.assertIn(self.root / "music/stems", found)
        self.write("clips.json", {"clips": [{"file": "clip.bin"}]})
        self.assertIn(self.root / "clip.bin", bound("import-hosted", spec=self.root / "clips.json"))

    def test_quota_must_bind_to_a_trusted_specific_use(self):
        proof = self.write("reservation.json", {"reservation": "fixture"})
        self.license(limits=[{"obligation": "quota", "proof": proof}])
        self.assertRaises(gate.ClearanceError, self.verify)
        use = proof["sha256"]
        self.license(limits=[{"obligation": "quota", "proof": proof, "use_sha256": use}])
        self.assertRaises(gate.ClearanceError, self.verify)
        self.scope["use_sha256"] = self.manifest["use_sha256"] = use
        self.verify()
        self.scope["use_sha256"] = "f" * 64
        self.assertRaises(gate.ClearanceError, self.verify)

    def test_ledger_reservation_is_bound_to_root_stage_use_and_policy(self):
        import shutil
        proof = self.write("reservation.json", {"reservation": "fixture"})
        use = proof["sha256"]
        self.license(limits=[{"obligation": "quota", "proof": proof, "use_sha256": use}])
        self.scope["use_sha256"] = self.manifest["use_sha256"] = use
        pin = self.pin()
        with patch.dict(os.environ, {"EAV_RIGHTS_POLICY_SHA256": pin}, clear=True):
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render")
            for path, stage, controller, reservation in ((self.root, "transfer", pin, use),
                                                          (self.root, "render", "0"*64, use),
                                                          (self.root, "render", pin, "0"*64)):
                os.environ["EAV_RIGHTS_RESERVATION_SHA256"] = gate.reservation_binding(
                    path, stage, controller, reservation)
                self.assertRaises(gate.ClearanceError, gate.guard, self.root, "render")
            os.environ["EAV_RIGHTS_RESERVATION_SHA256"] = gate.reservation_binding(
                self.root, "render", pin, use)
            self.assertEqual(gate.guard(self.root, "render")["status"], "CLEAR")
            with tempfile.TemporaryDirectory() as other:
                shutil.copytree(self.root, other, dirs_exist_ok=True)
                self.assertRaises(gate.ClearanceError, gate.guard, other, "render")

    def test_recovery_command_never_issues_a_pass(self):
        import subprocess
        import sys
        self.row["evidence"] = []
        good = self.alternate("clean.bin")
        self.recovery(good)
        for file, content in (("required.json", self.scope), ("reviewed.json", self.trusted),
                              ("inputs.json", self.items)):
            self.write(file, content)
        args = [sys.executable, str(HERE / "eav/asset_preflight.py"), ".", "--inputs", "inputs.json",
                "--reviewed", "reviewed.json", "--required", "required.json", "--recover", "art.bin",
                "--plan-sha256", hashlib.sha256((self.root / "rights-replacements.json").read_bytes()).hexdigest()]
        result = subprocess.run(args, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, 3, result.stderr)
        decision = json.loads(result.stdout)
        self.assertFalse(decision["publication"])
        self.assertEqual(decision["replacement"]["path"], "clean.bin")
        self.assertEqual(subprocess.run(args[:-1]+["0"*64], cwd=self.root,
                                        capture_output=True).returncode, 2)

    def test_unreviewed_claim_of_originality_does_not_clear(self):
        self.trusted.clear()
        self.row["kind"] = "voice"
        with self.assertRaisesRegex(gate.ClearanceError, "origin proof"):
            self.verify()

    def test_read_only_modes_do_not_request_approval(self):
        code = (HERE / "eav/cli.py").read_text()
        parts = [n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef) and n.name == "_rights_gate"]
        env = {"_RIGHTS_COMMANDS": {"orchestrate", "job"}}
        exec(compile(ast.Module(body=parts, type_ignores=[]), "checks", "exec"), env)
        for arguments in ({"command": "status"}, {"command": "orchestrate", "run": False},
                          {"command": "job", "kind": "narration", "list_units": True}):
            self.assertIsNone(env["_rights_gate"](SimpleNamespace(**arguments)))

    def test_unlisted_adopted_clip_blocked_even_with_valid_policy(self):
        code = (HERE / "eav/cli.py").read_text()
        fn = next(n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef) and n.name == "cmd_adopt")
        guard = next(n for n in ast.walk(fn) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "guard")
        expression = next(k.value for k in guard.keywords if k.arg == "known")
        policy = self.pin()
        groups = [(None, None, None, [(self.root / "art.bin",), (self.root / "other.bin",)])]
        paths = eval(compile(ast.Expression(expression), "adoption", "eval"), {"groups": groups, "Path": Path})
        self.write("other.bin", b"unregistered")
        with patch.dict(os.environ, {"EAV_RIGHTS_POLICY_SHA256": policy}):
            self.assertRaisesRegex(gate.ClearanceError, "absent", gate.guard, self.root, "render", known=paths)


    def test_bundle_routes_reject_missing_resolved_assets_before_building(self):
        import sys
        import types
        import uuid
        # Exercise the live command bodies. Stub record and QC lookups, never the rights guard.
        code = (HERE / "eav/cli.py").read_text()
        names = {"cmd_bundle_film", "cmd_bundle_audio", "_film_target", "_bundle_audio_inputs", "_dirs"}
        nodes = [n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef) and n.name in names]
        rec = SimpleNamespace(root=self.root, data={"rights_preflight": True})
        files = {"film": [self.write("master.mp4", b"picture")],
                 "subtitles": [self.write("subtitles.srt", b"captions")],
                 "film_episodes": [self.write("episodes.json", {})]}
        files["qc_report"] = [self.write("qc.json", {"result": "pass", "items": {
            "film-01": {"sha256": files["film"][0]["sha256"], "checks": {"quality": "pass"}}}})]
        plan = {"plan": {"films": [{"scenes": [{"scene_id": "s1"}]}]}}
        job = {"kind": "narration", "chunks": [{"job_id": "take"}]}
        env = {"__package__": "probe", "Path": Path, "uuid": uuid,
               "_record": lambda _: rec, "_artifacts": lambda _, k, **kw: files.get(k, []),
               "_json": lambda p: json.loads(p.read_text()), "_qc_passed": lambda _: True,
               "sha256_file": lambda p: hashlib.sha256(p.read_bytes()).hexdigest(),
               "_plan": lambda _: plan, "_latest_job": lambda *a: job,
               "_replacements": lambda *a: {"s1": {"path": "redo.wav"}},
               "_timing_path": lambda d, sid: d / (sid + ".json")}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "bundle", "exec"), env)
        args = SimpleNamespace(root=self.root, unit_id=str(uuid.uuid4()), film="film-01", out=self.root / "out")
        (self.root / "narration/take").mkdir(parents=True)
        (self.root / "film/film-01/voice").mkdir(parents=True)
        sources = [self.write("source.json", {}), *files["film"], *files["subtitles"], *files["film_episodes"],
                   self.write("narration/take/s1.wav", b"voice"), self.write("redo.wav", b"new voice"),
                   self.write("film/film-01/voice/s1.wav", b"scene"), self.write("film/film-01/s1.json", {})]

        def omit(index):
            listed = [row for i, row in enumerate(sources) if i != index]
            self.items = {r["path"]: r["sha256"] for r in listed}
            proof = self.write("origin.json", dict(self.origin, files=self.items))
            self.trusted = [proof["sha256"]]
            self.manifest["assets"] = [dict(self.row, **r, evidence=[proof]) for r in listed]
            os.environ["EAV_RIGHTS_POLICY_SHA256"] = self.pin(["bundle-film", "bundle-audio"])

        with patch.dict(sys.modules, {"probe": types.ModuleType("probe"), "probe.asset_preflight": gate}), \
             patch.dict(os.environ, {}, clear=True):
            for index in (1, 2, 3):
                omit(index)
                self.assertRaisesRegex(gate.ClearanceError, "absent", env["cmd_bundle_film"], args)
            for index in (4, 5, 6, 7):
                omit(index)
                if index >= 6:
                    env["_latest_job"] = lambda *a: None
                for attr in ("normal", "review", "narration_only"):
                    flags = SimpleNamespace(**vars(args), **{attr: True})
                    self.assertRaisesRegex(gate.ClearanceError, "absent", env["cmd_bundle_audio"], flags)
        self.assertFalse(args.out.exists())

    def test_missing_controller_scope_cannot_issue_receipt_even_with_valid_evidence(self):
        import subprocess
        import sys
        self.verify()
        with self.assertRaisesRegex(gate.ClearanceError, "scope"):
            gate.require_clearance(self.root, self.items, reviewed=self.trusted)
        self.write("inputs.json", self.items)
        self.write("reviewed.json", self.trusted)
        result = subprocess.run([sys.executable, "-B", str(HERE / "eav/asset_preflight.py"), ".",
                                 "--inputs", "inputs.json", "--reviewed", "reviewed.json"],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        decision = json.loads(result.stdout)
        self.assertEqual(decision["status"], "HOLD")
        self.assertFalse(decision["publication"])
        self.assertNotIn("receipt_sha256", decision)

    def test_recovery_refuses_cycle_even_if_valid_replacement_exists(self):
        good = self.alternate("redraw.bin")
        self.row["depends_on"] = ["art.bin"]
        with self.assertRaisesRegex(gate.ClearanceError, "cyclic"):
            self.recovery(good)
        self.add_derived()
        self.row["depends_on"] = ["scene.bin"]
        with self.assertRaisesRegex(gate.ClearanceError, "cyclic"):
            self.recovery(good, optional=True)

    def test_stage_override_precedence_and_no_implicit_downgrade(self):
        pin = self.pin(["bundle-film", "release"])
        with patch.dict(os.environ, {"EAV_RIGHTS_POLICY_SHA256_BUNDLE_FILM": pin}, clear=True):
            result = gate.guard(self.root, "bundle-film", known=["art.bin"])
            self.assertEqual(result["inventory_sha256"], list(self.items.values()))
            self.assertNotIn("art.bin", str(result))
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "release")
            os.environ["EAV_RIGHTS_POLICY_SHA256"] = pin
            os.environ["EAV_RIGHTS_POLICY_SHA256_BUNDLE_FILM"] = "f"*64
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "bundle-film")
            self.assertEqual(gate.guard(self.root, "release")["status"], "CLEAR")
            for name in (gate.MANIFEST, gate.POLICY):
                (self.root / name).unlink()
            del os.environ["EAV_RIGHTS_POLICY_SHA256"]
            self.assertRaises(gate.ClearanceError, gate.guard, self.root, "release")


if __name__ == "__main__":
    unittest.main()
