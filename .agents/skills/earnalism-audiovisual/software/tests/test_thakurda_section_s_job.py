"""Offline compiler/runtime-helper tests: synthetic pictures and review attestations only.

No frozen title picture, model, GPU, network, financial ledger or actual approval is used.
The fixture's named reviewers are test data and confer no production acceptance.
"""
import ast
import copy
import hashlib
import io
import json
import os
import sys
import tempfile
import textwrap
import threading
import fcntl
import shutil
import subprocess
import types
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from eav import colab_jobs as jobs, shotplan, importer
from eav.budget import Ledger
from eav.record import Record

PIN = "6f3ccc0b56e431dc6a0c2b2039706d7d26f22cb9"
RULING = "https://github.com/ronik18/reo-earnalism-maison/pull/142#issuecomment-7852639719"
FIDELITY_APPEND = {
    "neighbour": 'Section S paper edit: shot 4 shows one neighbour naming him as a plan choice that stands for "পাড়ার লোকে"; the source names no individual.',
    "kailas": 'Section S paper edit: shot 4 shows the person named, receiving the neighbourhood\'s address, as a plan choice; this alternative supersedes the 16 December "neighbour close-up on the quoted line".',
}
RATES = {"edit": {"s_per_step": 1.0, "units_per_hour": 3.2,
                  "units_per_hour_a100": 4.5, "decode_s": 30, "export_s": 20,
                  "native_size": {"width": 1328, "height": 1328}, "model_revision": PIN}}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def png(image):
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, sort_keys=True) + "\n")


def runtime_helpers():
    source = jobs._cell_source(jobs._TEMPLATES / "edit_cell.py.txt", section_s=True)
    tree = ast.parse(source)
    names = {"section_s_size", "section_s_items", "section_s_output", "verify_section_s_files", "claim_section_s_attempt", "write_section_s_pin_receipt", "close_section_s_attempt"}
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    scope = {"hashlib": hashlib, "os": os}
    exec(compile(ast.Module(body=functions, type_ignores=[]), "actual-section-s-helpers", "exec"), scope)
    return source, scope


class SectionSCompilerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.rec = Record.create(self.root / "title", "thakurda", {"test_fixture_only": True})
        self.rec.data["pipeline"] = "reference-v1"
        self.rec._save()
        folder = self.rec.root / "sheets" / "sheets-fixture"
        folder.mkdir(parents=True)
        self.parent = Image.new("RGB", (24, 24), (101, 111, 121))
        self.parent.putpixel((4, 5), (4, 5, 6))
        pics = {"anchor-neighbours-default": self.parent,
                "anchor-kailas-everyday": Image.new("RGB", (24, 24), "white"),
                "plate-kailas-room-day": Image.new("RGB", (24, 24), (140, 150, 160))}
        refs = {"schema": "eav.refs/1", "anchors": {}, "plates": {}}
        self.rec.event("cli", "job_target", {"job_id": "sheets-fixture", "target": "refs", "kind": "sheets"})
        for name, image in pics.items():
            path = folder / (name + "--c1.png")
            path.write_bytes(png(image))
            self.rec.add_artifact("sheets", path, {"job_id": "sheets-fixture", "job_kind": "sheets"})
            refs["anchors" if name.startswith("anchor") else "plates"][name] = {
                "job": "sheets-fixture", "file": path.name, "sha256": digest(path.read_bytes())}
        self.rec.event("import", "accepted", {"job_id": "sheets-fixture", "kind": "sheets"})
        write_json(self.rec.root / "refs/refs.json", refs)
        crop = self.parent.crop((2, 3, 12, 15))
        child = self.rec.root / "specs/neighbour-crop.png"
        child.parent.mkdir(parents=True)
        child.write_bytes(png(crop))
        deriv = {"parent_ref": "anchor-neighbours-default", "parent_sha256": digest(png(self.parent)),
                 "box": [2, 3, 12, 15], "rgb_sha256": digest(crop.tobytes()),
                 "path": "specs/neighbour-crop.png", "sha256": digest(child.read_bytes())}
        common = {"key": "f01s008-4", "candidates": 1, "steps": 40, "true_cfg_scale": 4.0,
                  "seed": 1788442679, "negative": "extra people", "native_size": {"width": 1328, "height": 1328}}
        self.spec = {"target": "film-01", "min_vram_gib": 70, "gpu_fallback": "none",
                     "section_s": {"revision": PIN, "model_files_sha256": {"model_index.json": "1" * 64},
                                   "plan_approvals": {}},
                     "items": [{**common, "variant": "neighbour", "instruction": "The neighbour speaks right and up.",
                                "source": {"derivative": deriv}, "refs": []},
                               {**common, "variant": "kailas", "instruction": "Kailas listens seated, left and down.",
                                "source": {"ref": "plate-kailas-room-day"},
                                "refs": [{"ref": "anchor-kailas-everyday"}]}]}
        self.base_input = {"spine": "Synthetic fixture", "fidelity": "Synthetic test only; neighbours in shots 3, 4, 7 and 9 are named by the visible traits of the frozen neighbours sheet.", "motifs": ["fixture"],
                           "peak": {"shot": 9, "at": 40}, "length_s": 50,
                           "timing": [{"start": n * 5, "end": (n + 1) * 5 - .2, "text": f"Word{n}."} for n in range(10)],
                           "shots": [{"beats": [n, n], "subject": "Two fixture people.", "framing": "medium shot",
                                      "motion": "static", "layer": "present", "transition_in": "cut", "bible_refs": [],
                                      **({"plants": [1]} if n == 8 else {})} for n in range(10)]}
        self.base_input["shots"][7]["subject"] = (
            "Kailas babu seated on the white-sheeted chouki, drawing himself up, eyebrows lifted, "
            "breaking into a pleased smile, in plain bright daylight")
        self.text = " ".join(t["text"] for t in self.base_input["timing"])
        self.save_plan("film/film-01", self.base_input)
        for item in self.spec["items"]:
            self.approve_variant(item)

    def save_plan(self, film_dir, inp, binding=None):
        directory = self.rec.root / film_dir
        ip = directory / "shots/f01s008.input.json"
        tp = directory / "shots/f01s008.timing.json"
        pp = directory / "shots/f01s008.json"
        write_json(ip, inp)
        write_json(tp, self.base_input["timing"])
        plan = shotplan.plan({**inp, "scene_id": "f01s008", "text": self.text}, inp["timing"], {"characters": {}})
        plan = shotplan.approve(plan, "fixture-producer", "fixture-independent-reviewer", at="2026-12-18T20:00:00Z",
                                input_sha256=digest(ip.read_bytes()), timing_sha256=digest(tp.read_bytes()))
        if binding:
            plan["approved"]["section_s"] = binding
        write_json(pp, plan)
        return {"film_dir": film_dir, "plan_file_sha256": digest(pp.read_bytes())}

    def approve_variant(self, item):
        inp = copy.deepcopy(self.base_input)
        inp["shots"][3]["subject"] = item["instruction"]
        inp["shots"][3]["framing"] = "close-up"
        timing = self.rec.root / "film/film-01/shots/f01s008.timing.json"
        binding = {"variant": item["variant"], "item_sha256": jobs.section_s_item_sha256(item),
                   "baseline_timing_sha256": digest(timing.read_bytes())}
        self.spec["section_s"]["plan_approvals"][item["variant"]] = self.save_plan(
            "prove/section-s-" + item["variant"], inp, binding)

    def revise_for_ruling(self, item, mutate=None, with_ruling=True):
        inp = copy.deepcopy(self.base_input)
        variant = item["variant"]
        inp["shots"][3]["subject"] = item["instruction"]
        inp["shots"][3]["framing"] = "close-up"
        if variant == "kailas":
            inp["fidelity"] = inp["fidelity"].replace("neighbours in shots 3, 4, 7 and 9", "neighbours in shots 3, 7 and 9", 1)
        inp["fidelity"] += " " + FIDELITY_APPEND[variant]
        inp["shots"][7]["subject"] = inp["shots"][7]["subject"].replace("eyebrows lifted", "eyebrows raised", 1)
        if mutate:
            mutate(inp)
        binding = {"variant": variant, "item_sha256": jobs.section_s_item_sha256(item),
                   "baseline_timing_sha256": digest((self.rec.root / "film/film-01/shots/f01s008.timing.json").read_bytes())}
        if with_ruling:
            binding["principal_ruling"] = RULING
        self.spec["section_s"]["plan_approvals"][variant] = self.save_plan(
            "prove/section-s-" + variant, inp, binding)

    def test_truncated_approved_baseline_cannot_redefine_the_exception(self):
        truncated = copy.deepcopy(self.base_input)
        truncated["shots"] = truncated["shots"][:9]
        truncated["timing"] = truncated["timing"][:9]
        truncated["length_s"] = 45
        truncated["peak"] = {"shot": 8, "at": 36}
        truncated["shots"][7]["plants"] = [1]
        self.text = " ".join(row["text"] for row in truncated["timing"])
        self.save_plan("film/film-01", truncated)
        # This is a genuinely valid approved fixture plan, not merely malformed JSON.
        self.assertEqual(len(shotplan.require_approved(self.rec.root / "film/film-01", "f01s008")["shots"]), 9)
        with self.assertRaisesRegex(ValueError, "ten-shot baseline"):
            self.compile()

    def test_exact_principal_fidelity_and_row8_changes_compile_without_baseline_overwrite(self):
        baseline_path = self.rec.root / "film/film-01/shots/f01s008.json"
        before = baseline_path.read_bytes()
        for item in self.spec["items"]:
            self.revise_for_ruling(item)
        self.assertEqual(len(self.compile()["payload"]["items"]), 2)
        self.assertEqual(baseline_path.read_bytes(), before)
        self.assertIn("eyebrows lifted", json.loads(before)["shots"][7]["subject"])

    def test_ruling_never_allows_fidelity_deletion_other_append_or_other_row8_change(self):
        mutations = [lambda i: i.update(fidelity=FIDELITY_APPEND["neighbour"]),
                     lambda i: i.update(fidelity=i["fidelity"] + " Another unreviewed sentence."),
                     lambda i: i["shots"][7].update(subject=i["shots"][7]["subject"].replace("eyebrows raised", "eyebrows arched")),
                     lambda i: i["shots"][7].update(framing="close-up"),
                     lambda i: i["shots"][0].update(subject="Another person."),
                     lambda i: i.update(fidelity=i["fidelity"].replace("neighbours in shots 3, 4, 7 and 9", "neighbours in shots 3, 7 and 9", 1))]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                self.revise_for_ruling(self.spec["items"][0], mutation)
                with self.assertRaises(ValueError):
                    self.compile()

    def test_ruling_required_and_B_fidelity_normalization_not_generic(self):
        self.revise_for_ruling(self.spec["items"][0], with_ruling=False)
        with self.assertRaisesRegex(ValueError, "fidelity changed outside"):
            self.compile()
        self.approve_variant(self.spec["items"][0])
        self.revise_for_ruling(self.spec["items"][1], lambda i: i.update(
            fidelity=i["fidelity"].replace("neighbours in shots 3, 7 and 9", "neighbours in shots 3, 4, 7 and 9", 1)))
        with self.assertRaisesRegex(ValueError, "fidelity changed outside"):
            self.compile()

    def compile(self, spec=None):
        return jobs._plan("edit", self.rec, spec or self.spec, RATES)

    def test_one_job_has_exactly_two_outputs_and_correct_lineage_and_native_size(self):
        plan = self.compile()
        self.assertEqual(plan["revision"], PIN)
        self.assertEqual(plan["compute"]["items"], 2)
        rows = plan["payload"]["items"]
        self.assertEqual([x["key"] for x in rows], ["f01s008-4--v-neighbour--c1", "f01s008-4--v-kailas--c1"])
        self.assertEqual({x["base"] for x in rows}, {"f01s008-4"})
        self.assertEqual([x["candidate"] for x in rows], [1, 1])
        self.assertEqual(rows[0]["source_derivative"], self.spec["items"][0]["source"]["derivative"])
        self.assertEqual(rows[0]["refs"], [])
        self.assertEqual(rows[1]["refs"][0]["ref"], "anchor-kailas-everyday")
        self.assertTrue(all(x["native_size"] == {"width": 1328, "height": 1328} for x in rows))
        with tempfile.TemporaryDirectory() as tmp, patch.object(jobs, "built_from", return_value=None):
            result = jobs._write_notebook_bundle("edit", plan, "section-s-fixture", "thakurda", Path(tmp) / "job", 1000, 70)
            nb = json.loads(Path(result["notebook"]).read_text())
        code = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
        self.assertIn("MODEL_REVISION = '" + PIN + "'", code)
        self.assertIn("revision=MODEL_REVISION, token=", code)  # pinned licence card, too
        self.assertIn('from_pretrained(MODEL_SOURCE', code)
        self.assertIn('local_files_only=True', code)

    def test_actual_build_reserves_only_the_two_compiled_images_and_stays_inert(self):
        ledger = Ledger(self.root / "fixture-ledger.json")
        with patch.object(jobs, "built_from", return_value=None):
            result = jobs.build_job("edit", self.rec, {**self.spec, "job_id": "edit-section-s-fixture"},
                                    ledger, RATES, self.rec.root / "jobs", month="2026-12")
        import zipfile
        with zipfile.ZipFile(result["inputs_zip"]) as z:
            job = json.loads(z.read("job.json"))
        self.assertEqual(len(job["items"]), 2)
        self.assertEqual(job["section_s"]["revision"], PIN)
        self.assertEqual(json.loads(Path(result["notebook"]).read_text())["cells"][1]["source"], ["RUN = False"])
        self.assertEqual(len(ledger._load()), 1)  # synthetic ledger only; no provider operation

    def test_stale_template_refused_before_any_reservation(self):
        template_dir = self.root / "stale-templates"
        template_dir.mkdir()
        (template_dir / "edit_cell.py.txt").write_text(
            (jobs._TEMPLATES / "edit_cell.py.txt").read_text() + "\n# unreviewed drift\n")
        ledger = Ledger(self.root / "stale-fixture-ledger.json")
        out = self.rec.root / "stale-jobs"
        with patch.object(jobs, "_TEMPLATES", template_dir), self.assertRaisesRegex(ValueError, "template sha256 changed"):
            jobs.build_job("edit", self.rec, {**self.spec, "job_id": "edit-stale-fixture"},
                           ledger, RATES, out, month="2026-12")
        self.assertEqual(ledger._load(), [])
        self.assertFalse(out.exists())

    def test_duplicate_same_shot_without_variants_still_refused(self):
        spec = copy.deepcopy(self.spec)
        spec.pop("section_s")
        spec["items"] = [copy.deepcopy(spec["items"][1])] * 2
        for item in spec["items"]:
            item.pop("variant", None)
            item.pop("native_size", None)
        with self.assertRaisesRegex(ValueError, "appears twice"):
            self.compile(spec)

    def test_no_implicit_four_images_or_extra_pilot_or_wrong_size(self):
        mutations = [lambda s: s["items"][0].update(candidates=2),
                     lambda s: s["items"][1].pop("candidates"),
                     lambda s: s["items"][0].pop("steps"),
                     lambda s: s["items"][1].pop("true_cfg_scale"),
                     lambda s: s.update(release_check={"stop_after_steps": 10}),
                     lambda s: s.update(pilot={"job": "other"}),
                     lambda s: s["items"][0]["native_size"].update(width=1312),
                     lambda s: s["items"][1]["native_size"].update(height=True),
                     lambda s: s["items"][0].update(variant="kailas"),
                     lambda s: s["section_s"].update(revision="main")]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                spec = copy.deepcopy(self.spec)
                mutation(spec)
                with self.assertRaises(ValueError):
                    self.compile(spec)

    def test_missing_or_changed_lineage_never_compiles(self):
        for field, value in [("parent_sha256", "0" * 64), ("rgb_sha256", "0" * 64),
                             ("sha256", "0" * 64), ("box", [-1, 3, 12, 15]),
                             ("path", "../outside.png")]:
            with self.subTest(field=field):
                spec = copy.deepcopy(self.spec)
                spec["items"][0]["source"]["derivative"][field] = value
                self.approve_variant(spec["items"][0])
                # Give the mutated item a reviewed fixture binding so the lineage check itself is reached.
                spec["section_s"]["plan_approvals"] = copy.deepcopy(self.spec["section_s"]["plan_approvals"])
                with self.assertRaises(ValueError):
                    self.compile(spec)
        spec = copy.deepcopy(self.spec)
        spec["items"][0]["source"]["derivative"].pop("rgb_sha256")
        with self.assertRaises(ValueError):
            self.compile(spec)

    def test_swapped_missing_stale_or_prompt_unbound_approvals_refused(self):
        for mode in ["swapped", "missing", "prompt", "reference", "timing", "symlink"]:
            with self.subTest(mode=mode):
                spec = copy.deepcopy(self.spec)
                refs = spec["section_s"]["plan_approvals"]
                if mode == "swapped":
                    refs["neighbour"], refs["kailas"] = refs["kailas"], refs["neighbour"]
                elif mode == "missing":
                    refs.pop("neighbour")
                elif mode == "prompt":
                    spec["items"][0]["instruction"] += " Different prompt."
                elif mode == "reference":
                    spec["items"][0]["source"]["derivative"]["box"] = [1, 2, 3, 4]
                elif mode == "timing":
                    path = self.rec.root / refs["neighbour"]["film_dir"] / "shots/f01s008.timing.json"
                    path.write_text("[]")
                else:
                    alias = self.rec.root / "alias"
                    alias.symlink_to(self.rec.root / refs["neighbour"]["film_dir"], target_is_directory=True)
                    refs["neighbour"]["film_dir"] = "alias"
                with self.assertRaises((ValueError, shotplan.NotApproved)):
                    self.compile(spec)
                if mode == "timing":
                    write_json(path, self.base_input["timing"])

    def test_old_geometry_rate_is_not_silently_reused(self):
        rates = copy.deepcopy(RATES)
        rates["edit"].pop("native_size")
        with self.assertRaisesRegex(ValueError, "forecast rate"):
            jobs._plan("edit", self.rec, self.spec, rates)

    def test_unapproved_candidate_plan_refused_even_with_matching_file_hash(self):
        ref = self.spec["section_s"]["plan_approvals"]["neighbour"]
        path = self.rec.root / ref["film_dir"] / "shots/f01s008.json"
        plan = json.loads(path.read_text())
        plan.pop("approved")
        write_json(path, plan)
        ref["plan_file_sha256"] = digest(path.read_bytes())
        with self.assertRaises(shotplan.NotApproved):
            self.compile()


class SectionSRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.source, self.helpers = runtime_helpers()

    def test_exact_native_size_no_rounding_or_upscale(self):
        size = self.helpers["section_s_size"]({"native_size": {"width": 1328, "height": 1328}})
        self.assertEqual(size, (1328, 1328))
        self.assertEqual(self.helpers["section_s_output"](Image.new("RGB", size), size).size, size)
        for actual in [(1024, 1024), (1312, 1328), (1344, 1344)]:
            with self.subTest(actual=actual), self.assertRaises(RuntimeError):
                self.helpers["section_s_output"](Image.new("RGB", actual), size)
        with self.assertRaises(RuntimeError):
            self.helpers["section_s_size"]({"native_size": {"width": 1344, "height": 1328}})

    def test_every_repository_file_read_back_pin_and_shards_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {"model_index.json": b'{}', "tokenizer/config.json": b'{}',
                     "transformer/weights.safetensors": b'fixture-not-real-weights',
                     "transformer/model.safetensors.index.json": b'{"weight_map":{"x":"weights.safetensors"}}'}
            for name, data in files.items():
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
            expected = {name: digest(data) for name, data in files.items()}
            verify = self.helpers["verify_section_s_files"]
            receipt = verify(root, expected, PIN, PIN, list(files))
            self.assertEqual(set(receipt["files"]), set(files))
            self.assertEqual(receipt["resolved_revision"], PIN)
            with self.assertRaisesRegex(RuntimeError, "revision mismatch"):
                verify(root, expected, PIN, "0" * 40, list(files))
            subset = {"model_index.json": expected["model_index.json"]}
            with self.assertRaisesRegex(RuntimeError, "entire pinned repository"):
                verify(root, subset, PIN, PIN, list(files))
            (root / "tokenizer/config.json").write_bytes(b'changed')
            with self.assertRaisesRegex(RuntimeError, "sha256 mismatch"):
                verify(root, expected, PIN, PIN, list(files))

    def test_actual_pin_block_writes_readback_receipt_before_any_generation_and_refuses_reentry(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            model = folder / "model"
            model.mkdir()
            (model / "model_index.json").write_bytes(b'fixture-only-not-a-real-model')
            out = folder / "out"
            out.mkdir()
            expected = {"model_index.json": digest((model / "model_index.json").read_bytes())}
            rows = [{"key": "f01s008-4--v-" + v + "--c1", "variant": v, "base": "f01s008-4", "candidate": 1,
                     "native_size": {"width": 1328, "height": 1328}, "instruction": "fixture instruction",
                     "instruction_sha256": digest(b"fixture instruction"), "keep_clause": ""}
                    for v in ("neighbour", "kailas")]
            calls = []
            class Api:
                def model_info(self, repo, **kw):
                    calls.append((repo, kw))
                    return types.SimpleNamespace(sha=PIN, siblings=[types.SimpleNamespace(rfilename=n) for n in expected])
            def snapshot(repo, **kw):
                calls.append((repo, kw))
                return str(model)
            scope = {**self.helpers, "JOB": {"items": rows, "section_s": {"revision": PIN, "model_files_sha256": expected}},
                     "MODEL_REVISION": PIN, "MODEL_REPO": jobs.EDIT_REPO, "OUT_DIR": out, "INPUT_ZIP_SHA256": "a" * 64,
                     "HfApi": Api, "snapshot_download": snapshot, "json": json}
            start = self.source.index('contract = JOB["section_s"]')
            end = self.source.index('gpu = torch.cuda.get_device_properties(0)', start)
            block = textwrap.dedent("    " + self.source[start:end])
            exec(compile(block, "actual-pinned-runtime-block", "exec"), scope)
            self.assertEqual(calls[0][1], {"revision": PIN, "files_metadata": True})
            self.assertEqual(calls[1][1]["revision"], PIN)
            # Successful pin verification only prepares bytes; no attempt is burned before later checks.
            self.assertFalse((out / "model-pin-receipt.json").exists())
            self.assertFalse((out / "section-s-attempt.json").exists())
            receipt_bytes = scope["_receipt"].encode()
            receipt = json.loads(receipt_bytes)
            self.assertEqual(receipt["resolved_revision"], PIN)
            self.assertEqual(receipt["files"]["model_index.json"]["sha256"], expected["model_index.json"])
            self.assertEqual(scope["PIN_RECEIPT_SHA256"], digest(receipt_bytes))
            self.helpers["write_section_s_pin_receipt"](out / "model-pin-receipt.json", scope["_receipt"])
            with self.assertRaisesRegex(RuntimeError, "existing/unknown outcome"):
                exec(compile(block, "actual-pinned-runtime-block", "exec"), scope)
            self.assertEqual(len(calls), 2)
            self.assertLess(self.source.index("verify_section_s_files(MODEL_SOURCE"),
                            self.source.index("QwenImageTransformer2DModel.from_pretrained(MODEL_SOURCE"))
            self.assertLess(self.source.index('claim_section_s_attempt(OUT_DIR'), self.source.index('latents = pipe(**call_args)'))

    def test_runtime_refuses_four_images_wrong_variant_or_extra_key(self):
        rows = [{"key": "f01s008-4--v-" + v + "--c1", "variant": v, "base": "f01s008-4", "candidate": 1,
                 "native_size": {"width": 1328, "height": 1328}, "instruction": "fixture instruction",
                     "instruction_sha256": digest(b"fixture instruction"), "keep_clause": ""}
                    for v in ("neighbour", "kailas")]
        validate = self.helpers["section_s_items"]
        self.assertEqual(len(validate(rows)), 2)
        for bad in [rows * 2, [rows[0], rows[0]], [dict(rows[0], key="wrong"), rows[1]],
                    [dict(rows[0], candidate=2), rows[1]], [dict(rows[0], candidate=True), rows[1]]]:
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                validate(bad)

    def test_hf_snapshot_symlinks_only_resolve_into_same_pinned_repository_blobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "models--Qwen--fixture"
            snapshot = repo / "snapshots" / PIN
            blobs = repo / "blobs"
            snapshot.mkdir(parents=True)
            blobs.mkdir()
            blob = blobs / "fixture-blob"
            blob.write_bytes(b'fixture-only')
            path = snapshot / "config.json"
            path.symlink_to(blob)
            expected = {"config.json": digest(blob.read_bytes())}
            verify = self.helpers["verify_section_s_files"]
            self.assertEqual(set(verify(snapshot, expected, PIN, PIN, list(expected))["files"]), set(expected))
            outside = Path(tmp) / "outside-same-bytes"
            outside.write_bytes(blob.read_bytes())
            path.unlink()
            path.symlink_to(outside)
            with self.assertRaisesRegex(RuntimeError, "symlink escapes pinned repository blobs"):
                verify(snapshot, expected, PIN, PIN, list(expected))

    def test_atomic_attempt_claim_only_one_winner_unknown_is_never_resent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "attempt.json"
            def claim(_):
                try:
                    self.helpers["claim_section_s_attempt"](path, "a" * 64, ["a.png", "b.png"])
                    return True
                except FileExistsError:
                    return False
            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sorted(pool.map(claim, range(2))), [False, True])
            before = path.read_bytes()
            self.assertFalse(claim(None))
            self.assertEqual(path.read_bytes(), before)

    def test_real_call_preparation_is_before_marker_and_refusal_records_no_generation(self):
        tree = ast.parse(self.source)
        guarded = next(n for n in tree.body if isinstance(n, ast.Try))
        call_else = next(n.orelse for n in ast.walk(guarded) if isinstance(n, ast.If)
                         and any(isinstance(x, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "call_args" for t in x.targets) for x in n.orelse))
        for missing_ref in (True, False):
            with self.subTest(missing_ref=missing_ref), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                item = {"refs": [{"member": "ref.png"}], "instruction": "reviewed", "negative": "extra",
                        "true_cfg_scale": 4.0, "steps": 40}
                records, calls = [], []
                def pipe(**kwargs):
                    self.assertTrue((out / "section-s-attempt.json").is_file())
                    calls.append(kwargs)
                    return types.SimpleNamespace(images="synthetic latent; no model")
                scope = {**self.helpers, "OUT_DIR": out, "INPUT_ZIP_SHA256": "a" * 64,
                         "EXPECTED": ["a.png", "b.png"], "item": item, "todo": [item],
                         "IMAGES": {} if missing_ref else {"ref.png": "reference"}, "first": "source",
                         "width": 1328, "height": 1328, "gen": "generator", "STEP_HOOK": {}, "pipe": pipe,
                         "_receipt": "fixture pin bytes", "SECTION_S_PREEXISTING": False,
                         "SECTION_S_GENERATION_BEGAN": False, "SECTION_S_MODEL_LOAD_BEGAN": False,
                         "_append": lambda name, row: records.append((name, row))}
                block = ast.Try(body=call_else, handlers=guarded.handlers, orelse=[], finalbody=[])
                code = compile(ast.fix_missing_locations(ast.Module(body=[block], type_ignores=[])), "actual-call-boundary", "exec")
                if missing_ref:
                    with self.assertRaises(KeyError):
                        exec(code, scope)
                    self.assertFalse((out / "section-s-attempt.json").exists())
                    self.assertFalse((out / "model-pin-receipt.json").exists())
                    self.assertEqual(records[0][1]["state"], "NO_GENERATION_STARTED")
                    self.assertFalse(records[0][1]["generation_started"])
                    self.assertEqual(calls, [])
                else:
                    exec(code, scope)
                    self.assertEqual(len(calls), 1)
                    self.assertTrue(scope["SECTION_S_GENERATION_BEGAN"])
                    self.assertEqual(records, [])

    def test_actual_attempt_closes_only_complete_native_outputs_with_both_hash_maps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); path = root / "section-s-attempt.json"; keys = ["a.png", "b.png"]
            self.helpers["claim_section_s_attempt"](path, "a" * 64, keys)
            (root / keys[0]).write_bytes(png(Image.new("RGB", (1328, 1328), "white")))
            with self.assertRaises(FileNotFoundError):
                self.helpers["close_section_s_attempt"](path, "a" * 64, keys)
            self.assertEqual(json.loads(path.read_text())["state"], "STARTED_OUTCOME_REQUIRES_RECONCILIATION")
            (root / keys[1]).write_bytes(png(Image.new("RGB", (1328, 1328), "blue")))
            closed = self.helpers["close_section_s_attempt"](path, "a" * 64, keys)
            self.assertEqual(closed["state"], "COMPLETE")
            for name in keys:
                self.assertEqual(closed["output_sha256"][name], digest((root / name).read_bytes()))
                with Image.open(root / name) as image:
                    self.assertEqual(closed["output_rgb_sha256"][name], digest(image.tobytes()))
            with self.assertRaises(FileExistsError):
                self.helpers["claim_section_s_attempt"](path, "a" * 64, keys)

    def test_default_generation_cell_and_notebook_match_exact_registered_base(self):
        cell = jobs._cell_source(jobs._TEMPLATES / "edit_cell.py.txt")
        self.assertEqual(digest(cell.encode()), "c3769cbc4aa7d960e28be037e128c8c83827ccf21d6e2a2be4c28f003227a375")
        nb = jobs._notebook("edit", "edit-default-proof", "thakurda", "0" * 64, jobs.EDIT_REPO,
                            "resolved-at-run-time", 40, jobs._TEMPLATES / "edit_cell.py.txt", 1000)
        self.assertEqual(digest(nb), "7d53986fe7d31b5bae2b7395dd35a62f12c0f66e04816ca17d0fc11be3f32a77")


class SectionSImportTests(unittest.TestCase):
    """Actual build/import/settle path with synthetic files; no dimension mocks or real approval claims."""
    def setUp(self):
        self.fixture = SectionSCompilerTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root, self.rec = self.fixture.root, self.fixture.rec
        self.ledger = Ledger(self.root / "import-fixture-ledger.json")
        self.rec.data["ledger"] = os.path.relpath(self.ledger.path, self.rec.root)
        self.rec._save()
        self.job_id = "edit-section-s-import-fixture"
        with patch.object(jobs, "built_from", return_value=None):
            self.job = jobs.build_job("edit", self.rec, {**self.fixture.spec, "job_id": self.job_id},
                                      self.ledger, RATES, self.rec.root / "jobs", month="2026-12")
        self.rec.event("cli", "job_target", {"job_id": self.job_id, "target": "film-01", "kind": "edit"})
        with zipfile.ZipFile(self.job["inputs_zip"]) as z:
            self.members = {name: z.read(name) for name in z.namelist()}
        self.data = json.loads(self.members["job.json"])
        self.zip_sha = digest(Path(self.job["inputs_zip"]).read_bytes())
        self.png = png(Image.new("RGB", (1328, 1328), (200, 180, 160)))
        self.sequence = 0

    def rewrite_job(self, mutate):
        mutate(self.data)
        self.members["job.json"] = (json.dumps(self.data, sort_keys=True) + "\n").encode()
        Path(self.job["inputs_zip"]).write_bytes(jobs._zip_bytes(self.members))
        self.zip_sha = digest(Path(self.job["inputs_zip"]).read_bytes())
        build_path = Path(self.job["manifest"])
        build = json.loads(build_path.read_text())
        build["inputs_sha256"] = self.zip_sha
        write_json(build_path, build)

    def outputs(self, receipt_mutate=None, model_mutate=None, attempt_mutate=None, file_mutate=None):
        self.sequence += 1
        folder = self.root / ("returned-" + str(self.sequence))
        folder.mkdir()
        keys = [row["key"] for row in self.data["items"]]
        for key in keys:
            (folder / (key + ".png")).write_bytes(self.png)
        receipt = {"repo": jobs.EDIT_REPO, "resolved_revision": PIN, "input_zip_sha256": self.zip_sha,
                   "files": {name: {"sha256": want, "bytes": 1}
                             for name, want in self.data.get("section_s", self.fixture.spec["section_s"])["model_files_sha256"].items()}}
        with Image.open(io.BytesIO(self.png)) as decoded:
            rgb_hash = digest(decoded.tobytes())
        attempt = {"input_zip_sha256": self.zip_sha, "outputs": [key + ".png" for key in keys], "state": "COMPLETE",
                   "output_sha256": {key + ".png": digest(self.png) for key in keys},
                   "output_rgb_sha256": {key + ".png": rgb_hash for key in keys}}
        if receipt_mutate:
            receipt_mutate(receipt)
        if attempt_mutate:
            attempt_mutate(attempt)
        write_json(folder / "model-pin-receipt.json", receipt)
        write_json(folder / "section-s-attempt.json", attempt)
        # Same MODEL_INFO shape as the pinned runtime cell; every execution value here is synthetic.
        model = {"repo": jobs.EDIT_REPO, "revision": PIN, "pipeline": jobs.EDIT_PIPELINE,
                 "pin_receipt_sha256": digest((folder / "model-pin-receipt.json").read_bytes()),
                 "native_size": {"width": 1328, "height": 1328},
                 "diffusers": "0.37.0", "diffusers_pin": "diffusers==0.37.0",
                 "licences": {jobs.EDIT_REPO: "apache-2.0"}, "gpu": "synthetic-fixture-no-GPU",
                 "vram_gib": 80.0, "transformer_precision": "bf16", "transformer_kept_bf16": [],
                 "text_encoder_precision": "bf16", "vae_decode": "float32",
                 "offload": "enable_model_cpu_offload", "output_size": "native1328; no resizing",
                 "torch": "synthetic-not-loaded", "cuda": "synthetic-not-loaded",
                 "seconds_per_image": {key: 1.0 for key in keys},
                 "peak_vram_gib": {key: 1.0 for key in keys}, "model_load_s": 1.0}
        if model_mutate:
            model_mutate(model)
        if file_mutate:
            file_mutate(folder)
        write_json(folder / "manifest.json", {"schema": importer.OUTPUTS_SCHEMA, "job_id": self.job_id,
                   "kind": "edit", "title": "thakurda", "status": "COMPLETE", "input_zip_sha256": self.zip_sha,
                   "outputs": {f.name: digest(f.read_bytes()) for f in folder.iterdir()},
                   "model": model, "packages": {"diffusers": "0.37.0"}})
        return folder

    def import_actual(self, folder):
        return importer.import_job(self.rec, self.job, folder, self.ledger, actual_units=0.1)

    def held(self, folder):
        with self.assertRaises(importer.ImportHeld):
            self.import_actual(folder)
        self.assertFalse((self.rec.root / "edit" / self.job_id).exists())
        self.assertNotEqual(self.ledger._load()[0]["state"], "settled")

    def test_native1328_imports_end_to_end_and_receipts_are_never_candidates(self):
        expected = importer._edit_sizes(self.job["inputs_zip"])
        self.assertEqual({size for size, _ in expected.values()}, {(1328, 1328)})
        artifacts = self.import_actual(self.outputs())
        self.assertEqual(sorted(a["kind"] for a in artifacts),
                         ["edit", "edit", "generation_attempt_receipt", "model_pin_receipt"])
        _, images = jobs._imported_images(self.rec)
        image_names = [name for (job_id, name) in images if job_id == self.job_id]
        self.assertEqual(len(image_names), 2)
        self.assertTrue(all(name.endswith(".png") for name in image_names))
        self.assertEqual(self.ledger._load()[0]["state"], "settled")
        for name in image_names:
            with Image.open(self.rec.root / "edit" / self.job_id / name) as image:
                self.assertEqual(image.size, (1328, 1328))

    def test_missing_malformed_or_unbound_native_declaration_never_falls_back(self):
        for mode in ("missing", "malformed", "unbound", "foreign-job"):
            with self.subTest(mode=mode):
                original = copy.deepcopy(self.data)
                def mutate(data):
                    if mode == "missing":
                        data["items"][0].pop("native_size")
                    elif mode == "malformed":
                        data["items"][0]["native_size"]["width"] = 1312
                    elif mode == "unbound":
                        data.pop("section_s")
                    else:
                        data["job_id"] = "another-job"
                self.rewrite_job(mutate)
                self.held(self.outputs())
                self.data = original
                self.rewrite_job(lambda data: None)

    def test_missing_receipt_and_third_image_are_held_even_with_valid_manifest_hashes(self):
        for mutate in (lambda p: (p / "model-pin-receipt.json").unlink(),
                       lambda p: (p / "section-s-attempt.json").unlink(),
                       lambda p: (p / "f01s008-4--v-neighbour--c2.png").write_bytes(self.png)):
            with self.subTest(mutate=mutate):
                self.held(self.outputs(file_mutate=mutate))

    def test_swapped_receipts_and_any_declared_file_hash_loss_are_held(self):
        mutations = [lambda r: r.update(input_zip_sha256="0" * 64),
                     lambda r: r.update(repo="another/model"),
                     lambda r: r.update(resolved_revision="0" * 40),
                     lambda r: r.update(files={}),
                     lambda r: r["files"]["model_index.json"].update(sha256="0" * 64),
                     lambda r: r["files"]["model_index.json"].update(bytes=True)]
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                self.held(self.outputs(receipt_mutate=mutate))

    def test_model_receipt_pointer_revision_and_lifted_manifest_size_are_held(self):
        for mutate in (lambda m: m.update(pin_receipt_sha256="0" * 64),
                       lambda m: m.update(revision="0" * 40),
                       lambda m: m.update(native_size={"width": 1024, "height": 1024}),
                       lambda m: m.update(pipeline="another-pipeline"),
                       lambda m: m.update(transformer_precision="nf4"),
                       lambda m: m.update(transformer_precision="int8"),
                       lambda m: m.update(text_encoder_precision="int8")):
            with self.subTest(mutate=mutate):
                self.held(self.outputs(model_mutate=mutate))

    def test_actual_png_size_mismatch_is_held_without_resizing(self):
        def mutate(folder):
            key = self.data["items"][0]["key"]
            (folder / (key + ".png")).write_bytes(png(Image.new("RGB", (1024, 1024))))
        self.held(self.outputs(file_mutate=mutate))

    def test_unknown_attempt_and_stale_raw_or_decoded_maps_are_held(self):
        for mutate in (lambda a: a.update(state="STARTED_OUTCOME_REQUIRES_RECONCILIATION"),
                       lambda a: a.update(output_sha256={}),
                       lambda a: a["output_sha256"].update({self.data["items"][0]["key"] + ".png": "0" * 64}),
                       lambda a: a["output_rgb_sha256"].update({self.data["items"][1]["key"] + ".png": "0" * 64})):
            with self.subTest(mutate=mutate):
                self.held(self.outputs(attempt_mutate=mutate))

    def test_build_pin_mismatch_and_attempt_from_another_zip_are_held(self):
        path = Path(self.job["manifest"])
        build = json.loads(path.read_text())
        changed = copy.deepcopy(build)
        changed["model"]["revision"] = "0" * 40
        write_json(path, changed)
        self.held(self.outputs())
        write_json(path, build)
        self.held(self.outputs(attempt_mutate=lambda a: a.update(input_zip_sha256="0" * 64)))
        self.held(self.outputs(attempt_mutate=lambda a: a.update(outputs=["another.png"])))

    def test_R2_missing_lineage_and_mutable_zip_manifest_pair_do_not_rebind_recorded_notebook(self):
        notebook = Path(self.job["notebook"]).read_bytes()
        self.rewrite_job(lambda data: data["items"][0].pop("source_derivative"))
        self.assertEqual(notebook, Path(self.job["notebook"]).read_bytes())
        self.held(self.outputs())
        self.assertEqual(Record.load(self.rec.root).data["section_s_run"]["runs"][0]["state"], "spent")

    def test_R2_missing_or_forged_notebook_and_frozen_conditioning_changes_are_held(self):
        nb = Path(self.job["notebook"]); raw = nb.read_bytes()
        for value in (None, raw + b"\n"):
            with self.subTest(value=value is None):
                if value is None: nb.unlink()
                else: nb.write_bytes(value)
                self.held(self.outputs())
                nb.write_bytes(raw)
        for ref in ("anchor-neighbours-default", "plate-kailas-room-day", "anchor-kailas-everyday"):
            with self.subTest(ref=ref):
                path = next((self.rec.root / a["path"] for a in self.rec.data["artifacts"]
                             if Path(a["path"]).name == ref + "--c1.png"))
                original = path.read_bytes(); path.write_bytes(png(Image.new("RGB", (24, 24), "red")))
                self.held(self.outputs())
                path.write_bytes(original)

    def test_R2_receipt_exact_key_sets_refuse_extra_pin_file_and_attempt_fields(self):
        for kind in ("pin", "file", "attempt"):
            with self.subTest(kind=kind):
                kwargs = {"receipt_mutate": lambda r: r.update(extra=True)} if kind == "pin" else (
                    {"receipt_mutate": lambda r: next(iter(r["files"].values())).update(extra=True)} if kind == "file" else
                    {"attempt_mutate": lambda a: a.update(extra=True)})
                self.held(self.outputs(**kwargs))

    def test_R2_nonRGB_or_truncated_header_only_native_PNG_is_held(self):
        original = self.png
        for mode in ("L", "RGBA"):
            with self.subTest(mode=mode):
                self.png = png(Image.new(mode, (1328, 1328)))
                self.held(self.outputs())
        self.png = original
        def truncate(folder):
            name = self.data["items"][0]["key"] + ".png"
            path = folder / name; path.write_bytes(path.read_bytes()[:100])
            receipt = json.loads((folder / "section-s-attempt.json").read_text())
            receipt["output_sha256"][name] = digest(path.read_bytes())
            write_json(folder / "section-s-attempt.json", receipt)
        self.held(self.outputs(file_mutate=truncate))

    def test_R2_every_partial_failed_or_early_return_is_spent_before_hold_without_settlement(self):
        for mode in ("partial-complete", "incomplete", "missing-folder", "missing-build", "bad-units"):
            with self.subTest(mode=mode):
                other = SectionSImportTests(); other.setUp(); self.addCleanup(other.doCleanups)
                folder = other.outputs()
                if mode == "partial-complete":
                    (folder / (other.data["items"][1]["key"] + ".png")).unlink()
                elif mode == "incomplete":
                    manifest = json.loads((folder / "manifest.json").read_text())
                    manifest["status"] = "INCOMPLETE"; write_json(folder / "manifest.json", manifest)
                elif mode == "missing-folder": shutil.rmtree(folder)
                elif mode == "missing-build": Path(other.job["manifest"]).unlink()
                with self.assertRaises(importer.ImportHeld):
                    importer.import_job(other.rec, other.job, folder, other.ledger,
                                        actual_units=-1 if mode == "bad-units" else .1)
                disk = Record.load(other.rec.root)
                self.assertEqual(disk.data["section_s_run"]["runs"][0]["state"], "spent")
                self.assertFalse((other.rec.root / "edit" / other.job_id).exists())
                self.assertNotEqual(other.ledger._load()[0]["state"], "settled")
                with self.assertRaises(ValueError):
                    jobs.build_job("edit", disk, {**other.fixture.spec, "job_id": "section-s-after-failed-return"},
                                   other.ledger, RATES, disk.root / "jobs", month="2026-12")


class SectionSOneRunTests(unittest.TestCase):
    def setUp(self):
        self.fixture = SectionSCompilerTests(); self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)
        self.rec, self.root = self.fixture.rec, self.fixture.root
        self.ledger = Ledger(self.root / "one-run-fixture-ledger.json")
        self.rec.data["ledger"] = os.path.relpath(self.ledger.path, self.rec.root)
        self.rec._save()

    def build(self, job_id, route=None, record=None, out=None, **extra):
        return jobs.build_job("edit", record or self.rec, {**self.fixture.spec, "job_id": job_id, **extra},
                              self.ledger, RATES, out or self.rec.root / "jobs", month="2026-12", route=route)

    def outcome(self, first, mutate=None, dispatcher="fixture-dispatcher", event=True):
        sha = digest(Path(first["inputs_zip"]).read_bytes())
        if event:
            self.rec.event("job", "section_s_dispatch", {"job_id": first["job_id"], "dispatcher": dispatcher,
                           "authority_sha256": jobs._SECTION_S_AUTHORITY, "input_zip_sha256": sha,
                           "route": "colab", "allocation_only": True})
        from datetime import datetime, timezone, timedelta
        start = datetime(2026, 12, 18, 20, tzinfo=timezone.utc)
        flags = {"gpu_allocated": False, "model_loaded": False, "generation_started": False, "attempt_marker_possible": False}
        client_sha = digest((Path(jobs.__file__).resolve().parent.parent / "scripts/colab_cli_job.py").read_bytes())
        identity = {"job_id": first["job_id"], "authority_sha256": jobs._SECTION_S_AUTHORITY,
                    "input_zip_sha256": sha, "dispatcher": dispatcher, "route": "colab", "allocation_only": True,
                    "start_id": "synthetic-one-start", "client_sha256": client_sha}
        def reading(at):   # the stored listing reading whose hash is the event's evidence (SR5-01)
            return {"schema": jobs.SECTION_S_LISTING_SCHEMA, "observed_at": at, "readable": True, "assignment_count": 0}
        pre_reading = reading((start - timedelta(seconds=1)).isoformat())
        attempts = [{"attempt": i + 1, "started_at": (start + timedelta(seconds=242*i)).isoformat(),
                     "request_ended_at": (start + timedelta(seconds=242*i+2)).isoformat(),
                     "at": (start + timedelta(seconds=242*i+32)).isoformat(), **flags} for i in range(6)]
        attempt_readings = [reading(a["at"]) for a in attempts]
        for a, r in zip(attempts, attempt_readings):
            a["evidence_sha256"] = jobs.section_s_reading_hash(r)
        closing_at = (start + timedelta(seconds=242*5+92)).isoformat()
        close_reading = reading(closing_at)
        closing = {"at": closing_at, "evidence_sha256": jobs.section_s_reading_hash(close_reading)}
        body = {"schema": "eav.section-s-allocation-outcome/1", "authority_sha256": jobs._SECTION_S_AUTHORITY,
                "job_id": first["job_id"], "input_zip_sha256": sha, "dispatcher": dispatcher,
                "outcome": "NO_GPU_NO_MODEL", **flags, "start_id": identity["start_id"], "client_sha256": client_sha,
                "sdk_version": "9.8.7-fixture", "sdk_sha256": digest(b"synthetic sdk file"),
                "precondition_observation": {"at": pre_reading["observed_at"],
                                             "evidence_sha256": jobs.section_s_reading_hash(pre_reading)},
                "attempts": attempts, "closing_observation": closing}
        if event:
            self.rec.event("job", "section_s_colab_start", {**identity, "started_at": start.isoformat(),
                           "sdk_version": body["sdk_version"], "sdk_sha256": body["sdk_sha256"],
                           "precondition_at": body["precondition_observation"]["at"],
                           "precondition_evidence_sha256": body["precondition_observation"]["evidence_sha256"]})
            for attempt in attempts:
                self.rec.event("job", "section_s_allocation_attempt", {**identity, **attempt,
                    "outcome": "NO_GPU_CONFIRMED", "evidence_status": "CONFIRMED",
                    "confirmation": "POST_REQUEST_ASSIGNMENT_LIST_EMPTY", "units_accruing_from": attempt["started_at"]})
            self.rec.event("job", "section_s_allocation_close", {**identity, **closing,
                    "assignments_empty": True, "confirmation": "POST_REQUEST_ASSIGNMENT_LIST_EMPTY"})
        if mutate: mutate(body)
        path = self.rec.root / "prove/void-outcome.json"; write_json(path, body)
        write_json(path.with_name(jobs.SECTION_S_READINGS_NAME), {
            "schema": jobs.SECTION_S_READINGS_SCHEMA, "job_id": first["job_id"], "start_id": identity["start_id"],
            "precondition": pre_reading, "attempts": attempt_readings, "closing": close_reading})
        return {"path": path.relative_to(self.rec.root).as_posix(), "sha256": digest(path.read_bytes())}

    def test_full_runtime_cells_close_outputs_and_preflight_refusal_never_marks_attempt(self):
        from tests.test_edit_resume import Fakes
        from tests._notebook_cells import pipeline
        import importlib.metadata
        import contextlib
        model = self.root / "fake-model-snapshot"; model.mkdir()
        (model / "model_index.json").write_bytes(b"synthetic model metadata; no actual weights")
        self.fixture.spec["section_s"]["model_files_sha256"] = {
            "model_index.json": digest((model / "model_index.json").read_bytes())}
        built = self.build("section-s-runtime-fixture")
        nb = json.loads(Path(built["notebook"]).read_text())
        cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
        for bad_precision in (False, True):
            with self.subTest(bad_precision=bad_precision):
                out = self.root / ("runtime-bad" if bad_precision else "runtime-good"); out.mkdir()
                shutil.copy2(built["inputs_zip"], out / "inputs.zip")
                fakes = Fakes(vram_gib=24 if bad_precision else 80, revision=PIN)
                modules = fakes.modules()
                modules["huggingface_hub"].HfApi = lambda: types.SimpleNamespace(
                    model_info=lambda *a, **k: types.SimpleNamespace(sha=PIN, siblings=[types.SimpleNamespace(rfilename="model_index.json")]))
                modules["huggingface_hub"].snapshot_download = lambda *a, **k: str(model)
                g = {}
                try:
                    with patch.dict(sys.modules, modules), contextlib.redirect_stdout(io.StringIO()), \
                         patch.object(importlib.metadata, "distribution", lambda name: types.SimpleNamespace(version="0.37.0", read_text=lambda _: None)):
                        run, config, clock, verify, generate, manifest = pipeline(cells)
                        exec(run, g); g["RUN"] = True; exec(config, g)
                        g.update(DRIVE_JOB_DIR=str(out), DEADLINE_SECONDS=1000, LICENCES={jobs.EDIT_REPO: "apache-2.0"})
                        exec(clock, g); exec(verify, g)
                        if bad_precision:
                            with self.assertRaisesRegex(RuntimeError, "only runs bf16"):
                                exec(generate, g)
                        else:
                            exec(generate, g); exec(manifest, g)
                finally:
                    if "STOP_GUARD" in g: g["STOP_GUARD"].cancel()
                    if "HEARTBEAT_STOP" in g: g["HEARTBEAT_STOP"].set()
                if bad_precision:
                    self.assertEqual(fakes.calls, [])
                    self.assertEqual(fakes.loads, [])
                    self.assertFalse((out / "section-s-attempt.json").exists())
                    self.assertFalse((out / "model-pin-receipt.json").exists())
                    rows = [json.loads(line) for line in (out / "progress.jsonl").read_text().splitlines()]
                    refused = [r for r in rows if r.get("event") == "section_s_no_generation"]
                    self.assertEqual(refused[-1]["state"], "NO_GENERATION_STARTED")
                    self.assertFalse(refused[-1]["generation_started"])
                else:
                    self.assertEqual(len(fakes.calls), 2)
                    attempt = json.loads((out / "section-s-attempt.json").read_text())
                    self.assertEqual(attempt["state"], "COMPLETE")
                    for name in attempt["outputs"]:
                        self.assertEqual(attempt["output_sha256"][name], digest((out / name).read_bytes()))
                        with Image.open(out / name) as image:
                            self.assertEqual(image.size, (1328, 1328))
                            self.assertEqual(attempt["output_rgb_sha256"][name], digest(image.tobytes()))
                    self.assertEqual(json.loads((out / "manifest.json").read_text())["status"], "COMPLETE")

    def test_other_job_id_after_build_settle_alternate_out_and_stale_record_is_refused(self):
        stale = Record.load(self.rec.root)
        first = self.build("section-s-first", out=self.rec.root / "alternate-output")
        self.ledger.settle(first["job_id"], 0)
        for record in (self.rec, stale):
            with self.subTest(record=record), self.assertRaisesRegex(ValueError, "already has a built"):
                self.build("section-s-r1", record=record)
        self.assertEqual(len(self.ledger._load()), 1)

    def test_missing_built_zip_never_forgets_the_durable_record(self):
        first = self.build("section-s-first")
        shutil.rmtree(Path(first["inputs_zip"]).parent)
        with self.assertRaisesRegex(ValueError, "prior edit inputs missing"):
            self.build("section-s-r1")
        self.assertEqual(len(self.ledger._load()), 1)

    def test_duplicate_after_actual_import_is_refused(self):
        other = SectionSImportTests(); other.setUp(); self.addCleanup(other.doCleanups)
        other.import_actual(other.outputs())
        ref = SectionSOneRunTests.outcome(types.SimpleNamespace(rec=other.rec), other.job)
        with self.assertRaisesRegex(ValueError, "already recorded|prior import|started/spent"):
            jobs.record_section_s_void(other.rec, other.job_id, "fixture-dispatcher", ref, ledger=other.ledger)
        with self.assertRaisesRegex(ValueError, "already has a built"):
            jobs.build_job("edit", other.rec, {**other.fixture.spec, "job_id": "section-s-another"}, other.ledger,
                           RATES, other.rec.root / "jobs", month="2026-12")

    def test_concurrent_actual_builds_with_separate_stale_records_have_one_winner(self):
        a, b = Record.load(self.rec.root), Record.load(self.rec.root)
        entered, release, second_at_lock = threading.Event(), threading.Event(), threading.Event()
        original_build, original_flock = jobs._build_job, fcntl.flock
        lock_path = self.rec.root.resolve() / ".section-s-build.lock"
        def delayed(*args, **kwargs):
            if args[2]["job_id"] == "section-s-thread-a":
                entered.set(); self.assertTrue(release.wait(5))
            return original_build(*args, **kwargs)
        def observe(fd, mode):
            if (mode == fcntl.LOCK_EX and threading.current_thread().name.startswith("second-builder")
                    and lock_path.exists() and os.fstat(fd.fileno() if hasattr(fd, "fileno") else fd).st_ino == lock_path.stat().st_ino):
                second_at_lock.set()
            return original_flock(fd, mode)
        with patch.object(jobs, "_build_job", side_effect=delayed), patch.object(fcntl, "flock", side_effect=observe):
            with ThreadPoolExecutor(max_workers=1, thread_name_prefix="first-builder") as one, ThreadPoolExecutor(max_workers=1, thread_name_prefix="second-builder") as two:
                first = one.submit(self.build, "section-s-thread-a", record=a)
                self.assertTrue(entered.wait(5))
                second = two.submit(self.build, "section-s-thread-b", record=b)
                self.assertTrue(second_at_lock.wait(5))
                release.set(); first.result(timeout=5)
                with self.assertRaises(ValueError): second.result(timeout=5)
        self.assertEqual(len(self.ledger._load()), 1)

    def test_only_exact_dispatcher_six_no_gpu_no_model_void_permits_one_runpod_replacement(self):
        first = self.build("section-s-first")
        ref = self.outcome(first)
        jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", ref, ledger=self.ledger)
        self.build("section-s-fallback", route="runpod")
        with self.assertRaises(ValueError): self.build("section-s-third", route="runpod")
        self.assertEqual(len(self.ledger._load()), 2)

    def test_no_void_modal_gpu_placement_and_malformed_items_are_clearly_refused(self):
        for route in ("runpod", "modal"):
            with self.subTest(route=route), self.assertRaises(ValueError): self.build("section-s-first", route=route)
        for fields in ({"placement": "gpu"}, {"items": None}, {"items": [None, {}]}, {"items": "two"}):
            with self.subTest(fields=fields), self.assertRaises(ValueError): self.build("section-s-first", **fields)
        self.assertEqual(self.ledger._load(), [])

    def test_void_unknown_flags_wrong_actor_missing_attempts_or_marker_are_refused(self):
        first = self.build("section-s-first")
        ref = self.outcome(first)
        with self.assertRaises(ValueError): jobs.record_section_s_void(self.rec, first["job_id"], "other-dispatcher", ref, ledger=self.ledger)
        for mutate in (lambda d: d.update(model_loaded=None), lambda d: d.update(gpu_allocated=0),
                       lambda d: d.update(attempt_marker_possible=True), lambda d: d["attempts"].pop(),
                       lambda d: d["attempts"][1].update(at=d["attempts"][0]["at"]),
                       lambda d: d["attempts"][0].update(model_loaded=True)):
            with self.subTest(mutate=mutate):
                ref = self.outcome(first, mutate=mutate, event=False)
                with self.assertRaises(ValueError): jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", ref, ledger=self.ledger)
        ref = self.outcome(first, event=False)
        (Path(first["inputs_zip"]).parent / "section-s-attempt.json").write_text("unknown")
        with self.assertRaises(ValueError): jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", ref, ledger=self.ledger)

    def test_packet_final_instructions_are_exact_reviewed_text_and_hash_without_false_keep(self):
        result = self.build("section-s-first")
        with zipfile.ZipFile(result["inputs_zip"]) as z: data = json.loads(z.read("job.json"))
        build = json.loads(Path(result["manifest"]).read_text())
        for raw, compiled in zip(self.fixture.spec["items"], data["items"]):
            self.assertEqual(compiled["instruction"], raw["instruction"])
            self.assertEqual(compiled["keep_clause"], "")
            self.assertEqual(compiled["instruction_sha256"], digest(raw["instruction"].encode()))
            self.assertEqual(build["section_s"]["instructions"][compiled["variant"]]["instruction"], compiled["instruction"])


class SectionSRegisterTests(unittest.TestCase):
    """The tracked Record register survives restarts, incomplete builds and all returned outcomes."""
    def setUp(self):
        self.case = SectionSOneRunTests(); self.case.setUp(); self.addCleanup(self.case.doCleanups)
        self.rec, self.root, self.ledger = self.case.rec, self.case.root, self.case.ledger

    def register(self):
        return Record.load(self.rec.root).data["section_s_run"]

    def test_built_register_exact_authority_contract_and_three_packet_hashes(self):
        result = self.case.build("section-s-register")
        reg = self.register()
        self.assertEqual(reg["authority_sha256"], jobs._SECTION_S_AUTHORITY)
        self.assertEqual(len(reg["runs"]), 1)
        run = reg["runs"][0]
        self.assertEqual((run["job_id"], run["route"], run["state"]), (result["job_id"], "colab", "built"))
        self.assertRegex(run["contract_sha256"], r"^[0-9a-f]{64}$")
        for name in ("inputs_zip", "notebook", "manifest"):
            self.assertEqual(run["packet"][name]["sha256"], digest(Path(result[name]).read_bytes()))
            self.assertEqual(self.rec.root / run["packet"][name]["path"], Path(result[name]))
        actions = [e["detail"]["action"] for e in self.rec.data["events"] if e["result"] == "section_s_run"]
        self.assertEqual(actions, ["build_intent", "built"])

    def test_validation_failure_has_no_intent_and_ordinary_return_is_no_write_no_lock(self):
        with self.assertRaises(ValueError): self.case.build("section-s-bad", placement="gpu")
        self.assertNotIn("section_s_run", Record.load(self.rec.root).data)
        # A fresh title without any lock proves the ordinary early exit does not create it.
        rec = Record.create(self.root / "ordinary", "ordinary", {})
        before = rec.path.read_bytes()
        with patch.object(jobs, "_section_s_lock", side_effect=AssertionError("ordinary must not lock")):
            self.assertIs(jobs.mark_section_s_return(rec, "ordinary-job"), False)
        self.assertEqual(before, rec.path.read_bytes())
        self.assertFalse((rec.root / ".section-s-build.lock").exists())

    def test_start_is_permanent_and_changed_packet_never_starts(self):
        first = self.case.build("section-s-register")
        notebook = Path(first["notebook"]); raw = notebook.read_bytes()
        notebook.write_bytes(raw + b"\n")
        with self.assertRaises(ValueError): jobs.mark_section_s_attempt_started(self.rec, first["job_id"], "dispatcher")
        self.assertEqual(self.register()["runs"][0]["state"], "built")
        notebook.write_bytes(raw)
        jobs.mark_section_s_attempt_started(self.rec, first["job_id"], "dispatcher")
        self.assertEqual(self.register()["runs"][0]["state"], "attempt_started")
        with self.assertRaises(ValueError): jobs.mark_section_s_attempt_started(self.rec, first["job_id"], "dispatcher")
        with self.assertRaises(ValueError): jobs.record_section_s_void(self.rec, first["job_id"], "dispatcher", {}, ledger=self.ledger)
        with self.assertRaises(ValueError): self.case.build("section-s-new")

    def test_actual_budget_refusal_creates_no_intent_bundle_or_reservation_then_valid_build_is_allowed(self):
        caps = self.root / "synthetic-title-caps.json"
        write_json(caps, {"thakurda": 1e-9})
        self.ledger.caps = caps
        with self.assertRaises(jobs.BudgetExceeded):
            self.case.build("section-s-budget-refused")
        self.assertNotIn("section_s_run", Record.load(self.rec.root).data)
        self.assertFalse((self.rec.root / ".section-s-authority.json").exists())
        self.assertFalse((self.rec.root / "jobs").exists())
        self.assertEqual(self.ledger._load(), [])
        self.assertFalse(any(e["result"] == "section_s_run" for e in Record.load(self.rec.root).data["events"]))
        write_json(caps, {"thakurda": 100})
        result = self.case.build("section-s-budget-available")
        self.assertEqual(self.register()["runs"][0]["job_id"], result["job_id"])
        self.assertEqual(self.register()["runs"][0]["state"], "built")
        self.assertEqual(len(self.ledger._load()), 1)

    def test_return_reads_fresh_register_is_idempotent_and_never_checks_mutable_packet_first(self):
        stale = Record.load(self.rec.root)
        first = self.case.build("section-s-register")
        Path(first["inputs_zip"]).write_bytes(b"bad compressed input")
        self.assertIs(jobs.mark_section_s_return(stale, first["job_id"]), True)
        self.assertEqual(self.register()["runs"][0]["state"], "spent")
        count = len(Record.load(self.rec.root).data["events"])
        self.assertIs(jobs.mark_section_s_return(stale, first["job_id"]), True)
        self.assertEqual(count, len(Record.load(self.rec.root).data["events"]))
        with self.assertRaises(ValueError): self.case.build("section-s-new")
        with self.assertRaises(ValueError): jobs.record_section_s_void(self.rec, first["job_id"], "dispatcher", {}, ledger=self.ledger)

    def test_void_fallback_register_binds_identical_contract_and_return_spends_it(self):
        first = self.case.build("section-s-first")
        ref = self.case.outcome(first)
        jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", ref, ledger=self.ledger)
        self.assertEqual(self.register()["runs"][0]["state"], "void")
        changed = copy.deepcopy(self.case.fixture.spec)
        changed["items"][0]["seed"] += 1
        self.case.fixture.approve_variant(changed["items"][0])
        changed["section_s"]["plan_approvals"] = copy.deepcopy(self.case.fixture.spec["section_s"]["plan_approvals"])
        ledger_before = self.ledger.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "exact contract"):
            jobs.build_job("edit", self.rec, {**changed, "job_id": "section-s-drift"}, self.ledger, RATES,
                           self.rec.root / "jobs", month="2026-12", route="runpod")
        self.assertEqual(self.ledger.path.read_bytes(), ledger_before)
        self.assertEqual(len(self.register()["runs"]), 1)
        self.assertEqual(self.register()["runs"][0]["state"], "void")
        # Restore the unchanged approved plan before the valid fallback.
        for item in self.case.fixture.spec["items"]: self.case.fixture.approve_variant(item)
        second = self.case.build("section-s-second", route="runpod")
        reg = self.register()
        self.assertEqual([r["state"] for r in reg["runs"]], ["void", "built"])
        self.assertEqual(reg["runs"][0]["contract_sha256"], reg["runs"][1]["contract_sha256"])
        jobs.mark_section_s_return(self.rec, second["job_id"])
        self.assertEqual(self.register()["runs"][-1]["state"], "spent")
        with self.assertRaises(ValueError): self.case.build("section-s-third", route="runpod")

    def test_register_removal_or_malformed_state_cannot_reset_the_exception(self):
        first = self.case.build("section-s-register")
        original = json.loads(self.rec.path.read_text())
        for mutate in (lambda d: d.pop("section_s_run"),
                       lambda d: d["section_s_run"]["runs"][0].update(state="unused"),
                       lambda d: d["section_s_run"].update(authority_sha256="0" * 64)):
            with self.subTest(mutate=mutate):
                changed = copy.deepcopy(original); mutate(changed); write_json(self.rec.path, changed)
                with self.assertRaises(ValueError): self.case.build("section-s-reset")
                with self.assertRaises(ValueError): jobs.mark_section_s_return(self.rec, first["job_id"])
        write_json(self.rec.path, original)

    def test_actual_process_exit_before_artifact_does_not_allow_second_bundle(self):
        spec_path = self.root / "crash-spec.json"
        write_json(spec_path, {**self.case.fixture.spec, "job_id": "section-s-crash"})
        source = '''import json,os,sys
from pathlib import Path
from eav import colab_jobs as jobs
from eav.record import Record
from eav.budget import Ledger
from tests.test_thakurda_section_s_job import RATES
rec=Record.load(sys.argv[1])
rec.add_artifact=lambda *args,**kwargs:os._exit(77)
jobs.build_job("edit",rec,json.loads(Path(sys.argv[2]).read_text()),Ledger(sys.argv[3]),RATES,
               rec.root/"jobs",month="2026-12")
'''
        child = subprocess.run([sys.executable, "-B", "-c", source, str(self.rec.root), str(spec_path), str(self.ledger.path)],
                               cwd=Path(jobs.__file__).resolve().parent.parent, capture_output=True, text=True, timeout=15)
        self.assertEqual(child.returncode, 77, child.stderr)
        self.assertTrue((self.rec.root / "jobs/section-s-crash/inputs.zip").is_file())
        self.assertEqual(self.register()["runs"][0]["state"], "built")
        self.assertIsNone(self.register()["runs"][0]["packet"])
        self.assertFalse(any(a["kind"] == "colab_job" for a in Record.load(self.rec.root).data["artifacts"]))
        with self.assertRaises(ValueError): self.case.build("section-s-after-crash")
        with self.assertRaises(ValueError): jobs.mark_section_s_attempt_started(self.rec, "section-s-crash", "dispatcher")
        self.assertEqual(len(self.ledger._load()), 1)


class SectionSR3Tests(unittest.TestCase):
    def setUp(self):
        self.case = SectionSOneRunTests(); self.case.setUp(); self.addCleanup(self.case.doCleanups)
        self.rec, self.ledger = self.case.rec, self.case.ledger

    def void(self, first, ref):
        return jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", ref, ledger=self.ledger)

    def test_ordinary_missing_or_bad_archives_do_not_block_build_start_or_void(self):
        for name in ("ordinary-missing", "ordinary-bad"):
            path = self.rec.root / (name + ".ipynb"); path.write_text("{}")
            if name.endswith("bad"): (self.rec.root / (name + ".zip")).write_bytes(b"invalid")
            self.rec.add_artifact("colab_job", path, {"job_id": name, "job_kind": "edit",
                                 "inputs_zip": name + ".zip", "manifest": name + ".json"})
        first = self.case.build("section-s-real")
        ref = self.case.outcome(first)
        self.void(first, ref)
        second = self.case.build("section-s-fallback", route="runpod")
        jobs.mark_section_s_attempt_started(self.rec, second["job_id"], "fixture-dispatcher")

    def test_real_S_archive_is_required_even_if_artifact_marker_removed(self):
        first = self.case.build("section-s-real")
        Path(first["inputs_zip"]).unlink()
        data = json.loads(self.rec.path.read_text())
        for artifact in data["artifacts"]:
            if artifact["kind"] == "colab_job": artifact["meta"].pop("section_s_authority", None)
        write_json(self.rec.path, data)
        with self.assertRaises(ValueError):
            jobs.mark_section_s_attempt_started(Record.load(self.rec.root), first["job_id"], "actor")

    def test_closed_or_superseded_events_refuse_void_and_fallback(self):
        for event in ("closing", "closed", "superseding", "superseded"):
            with self.subTest(event=event):
                other = SectionSOneRunTests(); other.setUp(); self.addCleanup(other.doCleanups)
                first = other.build("section-s-event"); ref = other.outcome(first)
                other.rec.event("job", event, {"job_id": first["job_id"]})
                with self.assertRaises(ValueError):
                    jobs.record_section_s_void(other.rec, first["job_id"], "fixture-dispatcher", ref, ledger=other.ledger)
                with self.assertRaises(ValueError): other.build("section-s-fallback", route="runpod")

    def test_positive_settlement_or_missing_ledger_cannot_void(self):
        first = self.case.build("section-s-paid"); ref = self.case.outcome(first)
        with self.assertRaises(ValueError): jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", ref)
        self.ledger.settle(first["job_id"], .1)
        before = self.ledger.path.read_bytes()
        with self.assertRaises(ValueError): self.void(first, ref)
        self.assertEqual(before, self.ledger.path.read_bytes())
        with self.assertRaises(ValueError): self.case.build("section-s-fallback", route="runpod")

    def test_close_API_spends_register_and_independent_authority(self):
        first = self.case.build("section-s-closed")
        self.assertTrue(jobs.mark_section_s_closed(self.rec, first["job_id"]))
        disk = Record.load(self.rec.root)
        self.assertEqual(disk.data["section_s_run"]["runs"][0]["state"], "spent")
        self.assertEqual(json.loads((self.rec.root / ".section-s-authority.json").read_text()), disk.data["section_s_run"])
        with self.assertRaises(ValueError): self.case.build("section-s-next")

    def test_clean_Record_edit_out_cannot_reset_independent_authority(self):
        first = self.case.build("section-s-first")
        disk = json.loads(self.rec.path.read_text()); disk.pop("section_s_run")
        disk["artifacts"] = [a for a in disk["artifacts"] if (a.get("meta") or {}).get("job_id") != first["job_id"]]
        disk["events"] = [e for e in disk["events"] if (e.get("detail") or {}).get("job_id") != first["job_id"]]
        write_json(self.rec.path, disk); before = self.ledger.path.read_bytes()
        with self.assertRaises(ValueError): self.case.build("section-s-reset", record=Record.load(self.rec.root))
        self.assertEqual(before, self.ledger.path.read_bytes())
        with self.assertRaises(ValueError): jobs.mark_section_s_return(Record.load(self.rec.root), first["job_id"])

    def test_missing_or_changed_independent_authority_refuses(self):
        first = self.case.build("section-s-first"); marker = self.rec.root / ".section-s-authority.json"
        raw = marker.read_bytes(); marker.unlink()
        with self.assertRaises(ValueError): self.case.build("section-s-missing")
        marker.write_bytes(raw + b" ")  # harmless JSON whitespace preserves exact semantic state
        jobs.mark_section_s_attempt_started(self.rec, first["job_id"], "actor")
        marker.write_text("{}")
        with self.assertRaises(ValueError): jobs.mark_section_s_closed(self.rec, first["job_id"])

    def test_void_outcome_and_attempt_schema_are_closed(self):
        first = self.case.build("section-s-schema")
        for where in ("top", "attempt"):
            def mutate(body):
                (body if where == "top" else body["attempts"][0])["extra"] = True
            ref = self.case.outcome(first, mutate=mutate, event=where == "top")
            with self.assertRaisesRegex(ValueError, "outcome is unknown|allocation attempt"):
                self.void(first, ref)
        ref = self.case.outcome(first, event=False)
        self.void(first, ref)
        self.case.build("section-s-valid-fallback", route="runpod")


    def test_marker_Record_interrupted_transition_holds_instead_of_restarting(self):
        first = self.case.build("section-s-crash-transition")
        with patch.object(self.rec, "event", side_effect=OSError("synthetic crash before Record save")):
            with self.assertRaises(OSError): jobs.mark_section_s_closed(self.rec, first["job_id"])
        self.assertEqual(Record.load(self.rec.root).data["section_s_run"]["runs"][0]["state"], "built")
        self.assertEqual(json.loads((self.rec.root / ".section-s-authority.json").read_text())["runs"][0]["state"], "spent")
        with self.assertRaises(ValueError): self.case.build("section-s-after-interruption")

    def test_unknown_settlement_or_wrong_pinned_ledger_is_not_void(self):
        first = self.case.build("section-s-unknown"); ref = self.case.outcome(first)
        raw = self.ledger.path.read_bytes()
        rows = self.ledger._load(); rows[0]["units"] = None
        self.ledger.path.write_text(json.dumps(rows) + "\n")
        with self.assertRaises(ValueError): self.void(first, ref)
        self.ledger.path.write_bytes(raw)
        self.rec.data["ledger"] = "another-ledger.json"; self.rec._save()
        with self.assertRaises(ValueError): self.void(first, ref)


    def test_actual_process_settlement_cannot_interleave_void_check_and_transition(self):
        first = self.case.build("section-s-race-settle"); ref = self.case.outcome(first)
        original_evidence, original_event = jobs._section_s_void_evidence, self.rec.event
        children = []
        source = """import sys,fcntl
from pathlib import Path
from eav.budget import Ledger
path=Path(sys.argv[1])
with open(str(path.resolve())+'.lock','a') as stream:
    try: fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError: print('BLOCKED',flush=True)
    else: print('NOT_BLOCKED',flush=True);sys.exit(3)
Ledger(path).settle(sys.argv[2],.1)
print('SETTLED',flush=True)
"""
        def evidence(*args, **kwargs):
            result = original_evidence(*args, **kwargs)
            child = subprocess.Popen([sys.executable, "-B", "-c", source, str(self.ledger.path), first["job_id"]],
                                     cwd=Path(jobs.__file__).resolve().parent.parent,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            children.append(child)
            self.assertEqual(child.stdout.readline().strip(), "BLOCKED")
            self.assertIsNone(child.poll())
            return result
        def event(stage, result, detail):
            if result == "section_s_void": self.assertIsNone(children[0].poll())
            return original_event(stage, result, detail)
        with patch.object(jobs, "_section_s_void_evidence", evidence), patch.object(self.rec, "event", event):
            self.void(first, ref)
        self.assertEqual(len(children), 1)
        child = children[0]
        try: stdout, stderr = child.communicate(timeout=10)
        finally:
            if child.poll() is None: child.kill(); child.wait()
        self.assertEqual(child.returncode, 0, stderr)
        self.assertEqual(stdout.strip(), "SETTLED")
        # Cross-process financial mutation can complete only after the void transition releases its lock.
        with self.assertRaises(ValueError): self.case.build("section-s-fallback-after-settle", route="runpod")


class SectionSR4Tests(unittest.TestCase):
    def setUp(self):
        self.case = SectionSOneRunTests(); self.case.setUp(); self.addCleanup(self.case.doCleanups)
        self.rec, self.ledger = self.case.rec, self.case.ledger

    def test_stale_fixed_temporary_file_does_not_block_or_get_removed(self):
        stale = self.rec.root / ".section-s-authority.json.tmp"; stale.write_bytes(b"old interrupted writer")
        first = self.case.build("section-s-unique-temp")
        jobs.mark_section_s_closed(self.rec, first["job_id"])
        self.assertEqual(stale.read_bytes(), b"old interrupted writer")
        self.assertEqual(Record.load(self.rec.root).data["section_s_run"]["runs"][0]["state"], "spent")
        self.assertEqual(list(self.rec.root.glob(".section-s-authority.json.*.tmp")), [])

    def test_closed_marker_refuses_void_original_before_and_after_replacement(self):
        first = self.case.build("section-s-void")
        jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", self.case.outcome(first), ledger=self.ledger)
        before = self.rec.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "refuses a void run"):
            jobs.mark_section_s_closed(self.rec, first["job_id"])
        self.assertEqual(self.rec.path.read_bytes(), before)
        self.case.build("section-s-replacement", route="runpod")
        before = self.rec.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "refuses a void run"):
            jobs.mark_section_s_closed(self.rec, first["job_id"])
        self.assertEqual(self.rec.path.read_bytes(), before)
        self.assertEqual([r["state"] for r in Record.load(self.rec.root).data["section_s_run"]["runs"]], ["void", "built"])

    def test_status_reports_missing_or_divergent_authority_without_reset(self):
        first = self.case.build("section-s-status")
        marker = self.rec.root / ".section-s-authority.json"; original = marker.read_bytes()
        self.assertEqual(jobs.section_s_status(self.rec)["state"], "built")
        self.assertEqual(jobs.section_s_status(self.rec)["commit_paths"], ["record.json", ".section-s-authority.json"])
        for contents in (None, b"{}"):
            if contents is None: marker.unlink()
            else: marker.write_bytes(contents)
            before = self.rec.path.read_bytes(); ledger = self.ledger.path.read_bytes()
            status = jobs.section_s_status(self.rec)
            self.assertEqual(status["state"], "HOLD"); self.assertIn("authority", status["message"])
            self.assertEqual(self.rec.path.read_bytes(), before); self.assertEqual(self.ledger.path.read_bytes(), ledger)
            if contents is None: self.assertFalse(marker.exists())
            else: self.assertEqual(marker.read_bytes(), contents)
            marker.write_bytes(original)
        Path(first["notebook"]).unlink()
        self.assertEqual(jobs.section_s_status(self.rec)["state"], "HOLD")

    def test_status_exposes_interrupted_transition_and_does_not_repair_it(self):
        first = self.case.build("section-s-status-interrupted")
        with patch.object(self.rec, "event", side_effect=OSError("synthetic interrupted transition")):
            with self.assertRaises(OSError): jobs.mark_section_s_closed(self.rec, first["job_id"])
        marker = (self.rec.root / ".section-s-authority.json").read_bytes(); before = self.rec.path.read_bytes()
        status = jobs.section_s_status(self.rec)
        self.assertEqual(status["state"], "HOLD"); self.assertIn("differs", status["message"])
        self.assertEqual(marker, (self.rec.root / ".section-s-authority.json").read_bytes()); self.assertEqual(before, self.rec.path.read_bytes())


    def test_ordinary_closed_marker_is_false_without_lock_save_or_mtime_change(self):
        rec = Record.create(self.case.root / "ordinary-close", "ordinary", {})
        before, mtime = rec.path.read_bytes(), rec.path.stat().st_mtime_ns
        with patch.object(jobs, "_section_s_lock", side_effect=AssertionError("ordinary must not take S lock")), \
             patch.object(rec, "_save", side_effect=AssertionError("ordinary must not save")):
            self.assertIs(jobs.mark_section_s_closed(rec, "ordinary-job"), False)
        self.assertEqual(rec.path.read_bytes(), before)
        self.assertEqual(rec.path.stat().st_mtime_ns, mtime)
        self.assertFalse((rec.root / ".section-s-build.lock").exists())
        self.assertFalse((rec.root / ".section-s-authority.json").exists())

    def test_ordinary_status_commit_paths_exclude_nonexistent_authority(self):
        rec = Record.create(self.case.root / "ordinary-status", "ordinary", {})
        before, mtime = rec.path.read_bytes(), rec.path.stat().st_mtime_ns
        status = jobs.section_s_status(rec)
        self.assertEqual(status["state"], "unused")
        self.assertEqual(status["commit_paths"], ["record.json"])
        self.assertTrue(all((rec.root / path).is_file() for path in status["commit_paths"]))
        self.assertEqual(rec.path.read_bytes(), before)
        self.assertEqual(rec.path.stat().st_mtime_ns, mtime)
        self.assertFalse((rec.root / ".section-s-build.lock").exists())


class SectionSR4LedgerTests(unittest.TestCase):
    def setUp(self):
        self.case = SectionSOneRunTests(); self.case.setUp(); self.addCleanup(self.case.doCleanups)
        self.rec, self.ledger = self.case.rec, self.case.ledger

    def erase_local_authority(self, job_id):
        disk = json.loads(self.rec.path.read_text()); disk.pop("section_s_run")
        disk["artifacts"] = [a for a in disk["artifacts"] if (a.get("meta") or {}).get("job_id") != job_id]
        disk["events"] = [e for e in disk["events"] if (e.get("detail") or {}).get("job_id") != job_id]
        write_json(self.rec.path, disk); (self.rec.root / ".section-s-authority.json").unlink()

    def test_tag_is_actual_atomic_reservation_and_survives_zero_settlement_and_both_authority_deletions(self):
        first = self.case.build("section-s-tagged")
        register = Record.load(self.rec.root).data["section_s_run"]
        row = self.ledger.authority_entries("section_s")[0]
        self.assertEqual(row["authority"], {"kind": "section_s", "authority_sha256": jobs._SECTION_S_AUTHORITY,
                                           "contract_sha256": register["runs"][0]["contract_sha256"]})
        self.ledger.settle(first["job_id"], 0)
        self.erase_local_authority(first["job_id"]); before = self.ledger.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "ledger reservation has no matching"):
            self.case.build("section-s-reset", record=Record.load(self.rec.root))
        self.assertEqual(self.ledger.path.read_bytes(), before)
        self.assertFalse((self.rec.root / "jobs/section-s-reset").exists())
        self.assertFalse((self.rec.root / ".section-s-authority.json").exists())
        status = jobs.section_s_status(self.rec)
        self.assertEqual(status["state"], "HOLD"); self.assertIn("ledger reservation", status["message"])
        with self.assertRaises(ValueError): jobs.mark_section_s_attempt_started(Record.load(self.rec.root), first["job_id"], "actor")

    def test_ordinary_untagged_reservations_are_not_guessed_from_job_prefix(self):
        self.ledger.reserve("thakurda", "2026-12", 1, "section-s-looking-but-ordinary")
        first = self.case.build("not-an-edit-prefix")
        self.assertEqual(self.ledger.authority_entries()[0]["job_id"], first["job_id"])
        self.assertNotIn("authority", self.ledger._load()[0])

    def test_known_S_row_missing_or_changed_tag_blocks_build_status_and_allocation(self):
        first = self.case.build("section-s-known")
        outcome = self.case.outcome(first)
        raw = self.ledger.path.read_bytes()
        for mode in ("missing", "drift", "malformed"):
            rows = json.loads(raw)
            if mode == "missing": rows[0].pop("authority")
            elif mode == "drift": rows[0]["authority"]["contract_sha256"] = "0" * 64
            else: rows[0]["authority"] = {"kind": "section_s"}
            write_json(self.ledger.path, rows); before = self.ledger.path.read_bytes()
            with self.assertRaises(ValueError): self.case.build("section-s-new")
            with self.assertRaises(ValueError): jobs.section_s_reservation(self.rec, self.ledger, first["job_id"])
            with self.assertRaises(ValueError): jobs.mark_section_s_attempt_started(self.rec, first["job_id"], "actor")
            with self.assertRaises(ValueError):
                jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", outcome, ledger=self.ledger)
            self.assertEqual(jobs.section_s_status(self.rec)["state"], "HOLD")
            self.assertEqual(self.ledger.path.read_bytes(), before)
        self.ledger.path.write_bytes(raw)

    def test_valid_void_fallback_has_two_matching_tags_and_copied_open_reservation(self):
        first = self.case.build("section-s-first")
        jobs.record_section_s_void(self.rec, first["job_id"], "fixture-dispatcher", self.case.outcome(first), ledger=self.ledger)
        second = self.case.build("section-s-second", route="runpod")
        rows = self.ledger.authority_entries("section_s")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["authority"], rows[1]["authority"])
        row = jobs.section_s_reservation(self.rec, self.ledger, second["job_id"])
        row["authority"]["kind"] = "not-actual"
        self.assertEqual(self.ledger.authority_entries()[1]["authority"]["kind"], "section_s")
        jobs.mark_section_s_attempt_started(self.rec, second["job_id"], "actor")
        self.assertEqual(jobs.section_s_status(self.rec)["state"], "attempt_started")

    def test_dependent_authority_read_runs_inside_existing_ledger_lock(self):
        real = self.ledger.authority_entries; observed = []
        from eav import budget
        def entries(*args, **kwargs):
            key = str(self.ledger.path.resolve()) + ".lock"
            self.assertIn(key, budget._HELD); observed.append(True)
            return real(*args, **kwargs)
        with patch.object(self.ledger, "authority_entries", entries): self.case.build("section-s-locked")
        self.assertGreaterEqual(len(observed), 2)   # initial guard and dependent reserve recheck

    def test_real_crash_after_tagged_reserve_before_intent_is_held_by_ledger(self):
        spec = self.case.root / "orphan-spec.json"; write_json(spec, {**self.case.fixture.spec, "job_id": "section-s-orphan"})
        code = """import sys,json,os
from pathlib import Path
from eav import colab_jobs as j
from eav.record import Record
from eav.budget import Ledger
from tests.test_thakurda_section_s_job import RATES
j.built_from=lambda:None
j._section_s_save_register=lambda *a,**k:os._exit(77)
r=Record.load(sys.argv[1]);j.build_job('edit',r,json.loads(Path(sys.argv[2]).read_text()),Ledger(Path(sys.argv[3])),RATES,r.root/'jobs',month='2026-12')
"""
        child = subprocess.run([sys.executable, "-B", "-c", code, str(self.rec.root), str(spec), str(self.ledger.path)],
                               cwd=Path(jobs.__file__).resolve().parent.parent, capture_output=True, text=True, timeout=15)
        self.assertEqual(child.returncode, 77, child.stderr)
        self.assertEqual(len(self.ledger.authority_entries()), 1)
        self.assertNotIn("section_s_run", Record.load(self.rec.root).data)
        self.assertFalse((self.rec.root / ".section-s-authority.json").exists())
        before = self.ledger.path.read_bytes()
        with self.assertRaises(ValueError): self.case.build("section-s-after-orphan")
        self.assertEqual(self.ledger.path.read_bytes(), before)
        self.assertEqual(jobs.section_s_status(self.rec)["state"], "HOLD")


    def test_known_untagged_S_artifact_without_register_is_not_reported_unused(self):
        first = self.case.build("section-s-known-legacy")
        disk = json.loads(self.rec.path.read_text()); disk.pop("section_s_run")
        disk["events"] = [e for e in disk["events"] if e.get("result") != "section_s_run"]
        write_json(self.rec.path, disk); (self.rec.root / ".section-s-authority.json").unlink()
        rows = self.ledger._load(); rows[0].pop("authority"); write_json(self.ledger.path, rows)
        self.assertEqual(jobs.section_s_status(self.rec)["state"], "HOLD")
        with self.assertRaises(ValueError): self.case.build("section-s-second", record=Record.load(self.rec.root))


    def test_exact_edition_and_physical_root_positive_and_legacy_none_control(self):
        for edition in (None, "fixture-bound-edition"):
            with self.subTest(edition=edition):
                other = SectionSOneRunTests(); other.setUp(); self.addCleanup(other.doCleanups)
                if edition is not None:
                    other.rec.data["source"]["edition_id"] = edition; other.rec._save()
                first = other.build("section-s-edition-positive")
                row = jobs.section_s_reservation(other.rec, other.ledger, first["job_id"])
                self.assertEqual(row.get("edition_id"), edition)
                self.assertEqual(row.get("root"), Path(os.path.relpath(other.rec.root.resolve(), other.ledger.path.parent.resolve())).as_posix() if edition else None)
                self.assertEqual(jobs.section_s_status(other.rec)["state"], "built")
                jobs.mark_section_s_attempt_started(other.rec, first["job_id"], "actor")

    def test_changed_or_missing_bound_edition_root_refuses_reservation_status_and_start(self):
        self.rec.data["source"]["edition_id"] = "fixture-bound-edition"; self.rec._save()
        first = self.case.build("section-s-edition-bound"); raw = self.ledger.path.read_bytes()
        for field, value in (("root", "other-root"), ("edition_id", "other-edition"), ("root", None), ("edition_id", None)):
            rows = json.loads(raw)
            if value is None: rows[0].pop(field)
            else: rows[0][field] = value
            write_json(self.ledger.path, rows); before = self.ledger.path.read_bytes()
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(ValueError, "edition/root"):
                    jobs.section_s_reservation(self.rec, self.ledger, first["job_id"])
                self.assertEqual(jobs.section_s_status(self.rec)["state"], "HOLD")
                with self.assertRaisesRegex(ValueError, "edition/root"):
                    jobs.mark_section_s_attempt_started(self.rec, first["job_id"], "actor")
                self.assertEqual(self.ledger.path.read_bytes(), before)
                self.assertEqual(Record.load(self.rec.root).data["section_s_run"]["runs"][0]["state"], "built")
        self.ledger.path.write_bytes(raw)

    def test_copied_title_cannot_reuse_another_physical_roots_reservation(self):
        self.rec.data["source"]["edition_id"] = "fixture-bound-edition"; self.rec._save()
        first = self.case.build("section-s-physical-root")
        other_root = self.case.root / "copied-title"; shutil.copytree(self.rec.root, other_root)
        other = Record.load(other_root); before = self.ledger.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "edition/root"):
            jobs.section_s_reservation(other, self.ledger, first["job_id"])
        self.assertEqual(jobs.section_s_status(other)["state"], "HOLD")
        with self.assertRaisesRegex(ValueError, "edition/root"):
            jobs.mark_section_s_attempt_started(other, first["job_id"], "actor")
        self.assertEqual(self.ledger.path.read_bytes(), before)
        jobs.section_s_reservation(self.rec, self.ledger, first["job_id"])   # the actual source remains valid




class SectionSOutcomeBindingTests(unittest.TestCase):
    """Hash/time identity controls on synthetic observations, never a provider qualification."""
    def setUp(self):
        self.case = SectionSOneRunTests(); self.case.setUp(); self.addCleanup(self.case.doCleanups)
        self.rec, self.ledger = self.case.rec, self.case.ledger
        self.first = self.case.build("section-s-outcome-binding")
        self.ref = self.case.outcome(self.first)
        self.body = json.loads((self.rec.root / self.ref["path"]).read_text())
        self.original_events = json.loads(json.dumps(self.rec.data["events"]))

    def check(self):
        path = self.rec.root / self.ref["path"]; write_json(path, self.body)
        ref = {"path": self.ref["path"], "sha256": digest(path.read_bytes())}
        return jobs._section_s_void_evidence(self.rec, jobs._section_s_prior_jobs(self.rec)[0],
                                            "fixture-dispatcher", ref, self.ledger)

    def reset(self):
        self.body = json.loads((self.rec.root / self.ref["path"]).read_text())
        self.rec.data["events"] = json.loads(json.dumps(self.original_events))

    def details(self, result):
        return [e["detail"] for e in self.rec.data["events"] if e.get("result") == result]

    def test_complete_bound_observations_are_valid_without_register_transition_or_spend(self):
        ledger = self.ledger.path.read_bytes(); register = json.loads(json.dumps(self.rec.data["section_s_run"]))
        self.assertEqual(self.check()["dispatcher"], "fixture-dispatcher")
        self.assertEqual(self.ledger.path.read_bytes(), ledger)
        self.assertEqual(self.rec.data["section_s_run"], register)

    def test_missing_swapped_start_attempt_or_closing_hash_is_refused(self):
        valid = json.loads(json.dumps(self.body))
        mutations = [lambda b: b.pop("start_id"), lambda b: b.update(start_id="another-start"),
                     lambda b: b["attempts"][0].pop("request_ended_at"),
                     lambda b: b["attempts"][0].update(evidence_sha256="f"*64),
                     lambda b: b["closing_observation"].update(evidence_sha256="e"*64),
                     lambda b: b["closing_observation"].update(extra=True),
                     lambda b: b["attempts"].reverse()]
        for mutate in mutations:
            with self.subTest(mutation=mutations.index(mutate)):
                self.body = json.loads(json.dumps(valid)); mutate(self.body)
                with self.assertRaises(ValueError): self.check()

    def test_29s_after_request_end_even_31s_after_start_is_refused(self):
        from datetime import datetime, timedelta
        row = self.body["attempts"][0]
        row["at"] = (datetime.fromisoformat(row["started_at"]) + timedelta(seconds=31)).isoformat()
        self.details("section_s_allocation_attempt")[0]["at"] = row["at"]
        self.assertEqual((datetime.fromisoformat(row["at"])-datetime.fromisoformat(row["request_ended_at"])).total_seconds(),29)
        with self.assertRaisesRegex(ValueError, "post-end30s"): self.check()

    def test_event_identity_duplicates_and_stale_client_are_refused(self):
        valid = json.loads(json.dumps(self.body))
        for kind in ("section_s_colab_start", "section_s_allocation_close"):
            with self.subTest(duplicate=kind):
                self.body = json.loads(json.dumps(valid)); self.rec.data["events"] = json.loads(json.dumps(self.original_events))
                event = next(e for e in self.rec.data["events"] if e.get("result") == kind)
                self.rec.data["events"].append(json.loads(json.dumps(event)))
                with self.assertRaises(ValueError): self.check()
        self.rec.data["events"] = json.loads(json.dumps(self.original_events)); self.body = valid
        self.body["client_sha256"] = "a"*64
        for e in self.rec.data["events"]:
            if "client_sha256" in (e.get("detail") or {}): e["detail"]["client_sha256"] = "a"*64
        with self.assertRaisesRegex(ValueError, "stale"): self.check()

    def test_backwards_nonUTC_or_short_closing_times_refused_even_when_event_matches(self):
        from datetime import datetime, timedelta
        valid = json.loads(json.dumps(self.body))
        for mode in ("backwards_end", "nonUTC_end", "short_close", "short_gap"):
            with self.subTest(mode=mode):
                self.body = json.loads(json.dumps(valid)); self.rec.data["events"] = json.loads(json.dumps(self.original_events))
                if mode == "short_close":
                    value = (datetime.fromisoformat(self.body["attempts"][-1]["at"])+timedelta(seconds=59)).isoformat()
                    self.body["closing_observation"]["at"] = value; self.details("section_s_allocation_close")[0]["at"] = value
                else:
                    index = 1 if mode == "short_gap" else 0; row = self.body["attempts"][index]
                    key = "started_at" if mode == "short_gap" else "request_ended_at"
                    if mode == "backwards_end": value = (datetime.fromisoformat(row["started_at"])-timedelta(seconds=1)).isoformat()
                    elif mode == "nonUTC_end": value = row[key].replace("+00:00", "+01:00")
                    else: value = (datetime.fromisoformat(self.body["attempts"][0]["at"])+timedelta(seconds=209)).isoformat()
                    row[key] = value; self.details("section_s_allocation_attempt")[index][key] = value
                    if key == "started_at": self.details("section_s_allocation_attempt")[index]["units_accruing_from"] = value
                with self.assertRaises(ValueError): self.check()


if __name__ == "__main__":
    unittest.main()
