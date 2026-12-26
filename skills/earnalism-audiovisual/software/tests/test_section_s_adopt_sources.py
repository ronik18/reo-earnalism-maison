"""Section S adoption must use this Record's actual importer result; no provider calls."""
import copy
import io
import struct
import zlib
import json
import shutil
import unittest
import zipfile
from pathlib import Path

from eav import adopt, colab_jobs, importer
from eav.record import Record
from tests import test_thakurda_section_s_job as fixture


class SectionSAdoptSourceTests(unittest.TestCase):
    def setUp(self):
        self.f = fixture.SectionSImportTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)

    def row(self, imported=True):
        return {**self.f.job, "job_id": self.f.job_id, "kind": "edit", "imported": imported,
                "superseded": False, "closed": False}

    def folder(self, **kwargs):
        folder = self.f.outputs(**kwargs)
        shutil.copy2(self.f.job["inputs_zip"], folder / "inputs.zip")
        return folder

    def record_source(self, label="this record", job_json=None, destination_root=True):
        return adopt.record_source(self.f.rec.root, self.row(), self.f.rec.data["artifacts"],
                                   self.f.data if job_json is None else job_json, label,
                                   destination_root=self.f.rec.root if destination_root is True else destination_root)

    def import_valid(self):
        return self.f.import_actual(self.f.outputs())

    def test_raw_folder_wrong_revision_and_nf4_is_refused_without_import(self):
        folder = self.folder(receipt_mutate=lambda p: p.update(resolved_revision="0" * 40),
                             model_mutate=lambda m: m.update(transformer_precision="nf4"))
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            adopt.folder_source(folder, self.f.job_id, "raw-folder")
        self.assertNotEqual(self.f.ledger._load()[0]["state"], "settled")

    def test_raw_folder_even_valid_looking_section_s_is_refused(self):
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            adopt.folder_source(self.folder(), self.f.job_id, "raw-folder")

    def test_null_section_s_is_not_an_ordinary_folder_escape(self):
        folder = self.folder()
        with zipfile.ZipFile(folder / "inputs.zip") as z:
            members = {name: z.read(name) for name in z.namelist()}
        job = json.loads(members["job.json"]); job["section_s"] = None
        members["job.json"] = (json.dumps(job) + "\n").encode()
        (folder / "inputs.zip").write_bytes(colab_jobs._zip_bytes(members))
        manifest = json.loads((folder / "manifest.json").read_text())
        manifest["input_zip_sha256"] = fixture.digest((folder / "inputs.zip").read_bytes())
        fixture.write_json(folder / "manifest.json", manifest)
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            adopt.folder_source(folder, self.f.job_id, "raw-folder")

    def test_actual_same_record_import_remains_explicitly_adoptable(self):
        self.import_valid()
        source = self.record_source()
        for variant in ("neighbour", "kailas"):
            name = "f01s008-4--v-" + variant + "--c1.png"
            path, sha = source.file(name)
            self.assertEqual(fixture.digest(path.read_bytes()), sha)
            self.assertEqual(source.item(name[:-4])["variant"], variant)
        self.assertEqual(source.licence("stills")["model"], colab_jobs.EDIT_REPO)
        self.assertEqual(source.prov["record"], "this record")

    def test_cross_record_import_is_refused_even_when_valid(self):
        self.import_valid()
        with self.assertRaisesRegex(adopt.Refused, "cross-record adoption"):
            self.record_source(label="../another-title", destination_root=self.f.root / "another-title")

    def test_display_label_collision_cannot_authorize_a_different_destination(self):
        self.import_valid()
        # The unchanged CLI can emit this literal relative label for a nested record.
        with self.assertRaisesRegex(adopt.Refused, "cross-record adoption"):
            self.record_source(label="this record", destination_root=self.f.root / "destination")

    def test_missing_destination_is_held_even_with_same_record_display_label(self):
        self.import_valid()
        with self.assertRaisesRegex(adopt.Refused, "explicit matching destination root"):
            self.record_source(destination_root=None)

    def test_resolved_same_root_not_display_label_authorizes_imported_source(self):
        self.import_valid()
        src = self.record_source(label="arbitrary display text", destination_root=self.f.rec.root / ".")
        name = self.f.data["items"][0]["key"] + ".png"
        self.assertEqual(src.file(name)[1], fixture.digest(self.f.png))

    def test_provided_job_dict_cannot_hide_section_s_in_actual_archive(self):
        self.import_valid()
        supplied = copy.deepcopy(self.f.data); supplied.pop("section_s")
        with self.assertRaisesRegex(adopt.Refused, "cross-record adoption"):
            self.record_source(label="../another-title", job_json=supplied,
                               destination_root=self.f.root / "another-title")

    def test_imported_boolean_without_accepted_event_is_insufficient(self):
        # Files/artifacts alone are not an import_job completion.
        returned = self.f.outputs()
        dest = self.f.rec.root / "edit" / self.f.job_id; dest.mkdir(parents=True)
        for name in ("model-pin-receipt.json", "section-s-attempt.json"):
            shutil.copy2(returned / name, dest / name)
            self.f.rec.add_artifact("model_pin_receipt" if name.startswith("model-") else "generation_attempt_receipt",
                                   dest / name, {"job_id": self.f.job_id, "job_kind": "edit",
                                                "input_zip_sha256": self.f.zip_sha})
        with self.assertRaisesRegex(adopt.Refused, "needs accepted import_job"):
            self.record_source()

    def test_same_record_import_requires_both_recorded_receipt_artifacts(self):
        self.import_valid()
        disk = Record.load(self.f.rec.root)
        disk.data["artifacts"] = [a for a in disk.data["artifacts"] if a["kind"] != "model_pin_receipt"]
        fixture.write_json(disk.path, disk.data)
        with self.assertRaisesRegex(adopt.Refused, "both bound receipt artifacts"):
            self.record_source()

    def test_changed_archive_cannot_reuse_old_accepted_import(self):
        self.import_valid()
        with zipfile.ZipFile(self.f.job["inputs_zip"]) as z:
            members = {name: z.read(name) for name in z.namelist()}
        members["unreviewed-extra.txt"] = b"changed input bundle"
        Path(self.f.job["inputs_zip"]).write_bytes(colab_jobs._zip_bytes(members))
        with self.assertRaisesRegex(adopt.Refused, "both bound receipt artifacts"):
            self.record_source()

    def laundered_folder(self, keep=None, renamed=False):
        folder = self.folder()
        with zipfile.ZipFile(folder / "inputs.zip") as archive:
            members = {n: archive.read(n) for n in archive.namelist()}
        job = json.loads(members["job.json"]); job.pop("section_s")
        for item in job["items"]:
            for key in ("variant", "native_size", "source_derivative"):
                if key != keep:
                    item.pop(key, None)
            if keep != "key":
                item["key"] = item["key"].replace("--v-", "--ordinary-")
        members["job.json"] = json.dumps(job).encode()
        (folder / "inputs.zip").write_bytes(colab_jobs._zip_bytes(members))
        man = json.loads((folder / "manifest.json").read_bytes())
        man["input_zip_sha256"] = fixture.digest((folder / "inputs.zip").read_bytes())
        if renamed:
            man["job_id"] = "renamed-ordinary-folder"
        fixture.write_json(folder / "manifest.json", man)
        return folder, man["job_id"]

    def test_stripped_top_key_still_refuses_each_item_marker(self):
        for marker in ("variant", "native_size", "source_derivative", "key"):
            with self.subTest(marker=marker):
                folder, jid = self.laundered_folder(keep=marker)
                with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
                    adopt.folder_source(folder, jid, "raw-folder")

    def test_stripped_all_markers_refuses_actual_destination_registered_job(self):
        folder, jid = self.laundered_folder()
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            adopt.folder_source(folder, jid, "raw-folder", destination_root=self.f.rec.root)

    def test_stripped_register_retains_authority_event_refusal(self):
        folder, jid = self.laundered_folder()
        disk = Record.load(self.f.rec.root); disk.data.pop("section_s_run")
        fixture.write_json(disk.path, disk.data)
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            adopt.folder_source(folder, jid, "raw-folder", destination_root=disk.root)

    def test_clean_record_reset_cannot_hide_independent_authority(self):
        folder, jid = self.laundered_folder()
        disk = Record.load(self.f.rec.root)
        disk.data.pop("section_s_run"); disk.data["events"] = []; disk.data["artifacts"] = []
        fixture.write_json(disk.path, disk.data)
        self.assertTrue((disk.root / ".section-s-authority.json").is_file())
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job|authority requires reconciliation"):
            adopt.folder_source(folder, jid, "raw-folder", destination_root=disk.root)

    def test_existing_register_missing_independent_authority_is_held(self):
        folder, jid = self.laundered_folder()
        (self.f.rec.root / ".section-s-authority.json").unlink()
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job|authority requires reconciliation"):
            adopt.folder_source(folder, jid, "raw-folder", destination_root=self.f.rec.root)

    def test_renamed_folder_matching_registered_return_hash_is_refused(self):
        folder, jid = self.laundered_folder(renamed=True)
        name = self.f.data["items"][0]["key"] + ".png"
        record_file = self.f.rec.root / "registered-return.png"
        shutil.copy2(folder / name, record_file)
        self.f.rec.add_artifact("edit", record_file, {"job_id": self.f.job_id})
        with self.assertRaisesRegex(adopt.Refused, "must pass import_job"):
            adopt.folder_source(folder, jid, "raw-folder", destination_root=self.f.rec.root)

    def test_short_idat_self_consistent_receipts_import_is_held(self):
        # Actual importer, self-consistent receipt hashes; Pillow itself pads the missing scanlines.
        self.f.png = SectionSPNGCompletenessTests.png(0, b"\0" + b"\x80" * (1344 * 3))
        folder = self.f.outputs()
        with self.assertRaisesRegex(importer.ImportHeld, "cannot be decoded"):
            self.f.import_actual(folder)
        self.assertNotEqual(self.f.ledger._load()[0]["state"], "settled")

    def ordinary_imported_source(self):
        item = copy.deepcopy(self.f.fixture.spec["items"][1])
        item.pop("variant"); item.pop("native_size")
        job = colab_jobs.build_job("edit", self.f.rec, {"target":"film-01", "job_id":"ordinary-r4", "items":[item]},
                                  self.f.ledger, fixture.RATES, self.f.rec.root / "jobs", month="2026-12")
        with zipfile.ZipFile(job["inputs_zip"]) as archive:
            body = json.loads(archive.read("job.json")); output = archive.read(body["items"][0]["source"])
        folder = self.f.root / "ordinary-r4-return"; folder.mkdir()
        name = body["items"][0]["key"] + ".png"; (folder/name).write_bytes(output)
        fixture.write_json(folder/"manifest.json", {"schema":importer.OUTPUTS_SCHEMA, "job_id":job["job_id"],
                           "kind":"edit", "title":"thakurda", "status":"COMPLETE",
                           "input_zip_sha256":fixture.digest(Path(job["inputs_zip"]).read_bytes()),
                           "outputs":{name:fixture.digest(output)}, "model":{"repo":colab_jobs.EDIT_REPO}, "packages":{"diffusers":"0.37.0"}})
        importer.import_job(self.f.rec, job, folder, self.f.ledger, .1)
        row = dict(job, kind="edit", imported=True, superseded=False, closed=False)
        return row, body, name, fixture.digest(output)

    def test_ordinary_imported_job_survives_missing_or_divergent_S_authority(self):
        row, body, name, digest = self.ordinary_imported_source()
        authority = self.f.rec.root / ".section-s-authority.json"
        folder = self.f.root / "ordinary-r4-return"
        shutil.copy2(row["inputs_zip"], folder / "inputs.zip")
        for condition in ("missing", "different", "invalid-json"):
            if condition == "missing": authority.unlink()
            else: authority.write_text("{}" if condition == "different" else "notJSON")
            with self.subTest(condition=condition):
                source = adopt.record_source(self.f.rec.root, row, self.f.rec.data["artifacts"], body,
                                             "ordinary", destination_root=self.f.rec.root)
                self.assertEqual(source.file(name)[1], digest)
                folder_source = adopt.folder_source(folder, row["job_id"], "ordinary", destination_root=self.f.rec.root)
                self.assertEqual(folder_source.file(name)[1], digest)

    def test_actual_S_import_stays_held_when_authority_missing_or_divergent(self):
        self.import_valid()
        authority = self.f.rec.root / ".section-s-authority.json"
        for condition in ("missing", "different"):
            if condition == "missing": authority.unlink()
            else: authority.write_text("{}")
            with self.subTest(condition=condition), self.assertRaisesRegex(adopt.Refused, "authority requires reconciliation"):
                self.record_source()

    def test_malformed_raw_record_evidence_holds_unmarked_ordinary_source(self):
        row, body, name, digest = self.ordinary_imported_source()
        original = self.f.rec.path.read_bytes()
        for field, bad in (("events",{}), ("artifacts",["bad"]), ("section_s_run",{})):
            disk = json.loads(original); disk[field] = bad; fixture.write_json(self.f.rec.path, disk)
            with self.subTest(field=field), self.assertRaisesRegex(adopt.Refused, "malformed"):
                adopt.record_source(self.f.rec.root, row, self.f.rec.data["artifacts"], body, "ordinary")

    def test_ambiguous_raw_authority_job_identity_holds_ordinary(self):
        row, body, name, digest = self.ordinary_imported_source()
        original = self.f.rec.path.read_bytes()
        for kind in ("duplicate-runs", "authority-event-missing-id"):
            disk = json.loads(original)
            if kind == "duplicate-runs":
                disk["section_s_run"]["runs"].append(copy.deepcopy(disk["section_s_run"]["runs"][0]))
            else:
                disk["events"].append({"stage":"job", "result":"built", "detail":{"authority_sha256":colab_jobs._SECTION_S_AUTHORITY}})
            fixture.write_json(self.f.rec.path, disk)
            with self.subTest(kind=kind), self.assertRaisesRegex(adopt.Refused, "ambiguous"):
                adopt.record_source(self.f.rec.root, row, self.f.rec.data["artifacts"], body, "ordinary")

    def test_non_section_s_folder_and_record_behavior_is_unchanged(self):
        folder = self.folder()
        with zipfile.ZipFile(folder / "inputs.zip") as z:
            members = {name: z.read(name) for name in z.namelist()}
        ordinary = json.loads(members["job.json"]); ordinary.pop("section_s")
        for item in ordinary["items"]:
            for key in ("variant", "native_size", "source_derivative"):
                item.pop(key, None)
            item["key"] = item["key"].replace("--v-", "--ordinary-")
        members["job.json"] = (json.dumps(ordinary) + "\n").encode()
        (folder / "inputs.zip").write_bytes(colab_jobs._zip_bytes(members))
        manifest = json.loads((folder / "manifest.json").read_text())
        manifest["input_zip_sha256"] = fixture.digest((folder / "inputs.zip").read_bytes())
        fixture.write_json(folder / "manifest.json", manifest)
        source = adopt.folder_source(folder, self.f.job_id, "ordinary-folder")
        name = self.f.data["items"][0]["key"] + ".png"
        self.assertEqual(source.file(name)[1], fixture.digest(self.f.png))
        other = Record.create(self.f.root / "ordinary-other", "ordinary", {})
        ordinary_source = adopt.folder_source(folder, self.f.job_id, "ordinary-folder", destination_root=other.root)
        self.assertEqual(ordinary_source.file(name)[1], fixture.digest(self.f.png))
        dest = other.root / "edit" / self.f.job_id; dest.mkdir(parents=True)
        shutil.copy2(folder / name, dest / name)
        artifact = other.add_artifact("edit", dest / name, {"job_id": self.f.job_id, "job_kind": "edit",
                                      "model": manifest["model"]})
        row = {**self.row(), "inputs_zip": folder / "inputs.zip"}
        source = adopt.record_source(other.root, row, [artifact], ordinary, "../ordinary-other")
        self.assertEqual(source.file(name)[1], fixture.digest(self.f.png))


class SectionSPNGCompletenessTests(unittest.TestCase):
    @staticmethod
    def png(interlace, pixels):
        def chunk(tag, body):
            return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xffffffff)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1344, 768, 8, 2, 0, 0, interlace))
                + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))

    def test_complete_native_rgb_and_adam7_streams(self):
        from PIL import Image
        for interlace in (0, 1):
            passes = [(0,0,1,1)] if interlace == 0 else [(0,0,8,8),(4,0,8,8),(0,4,4,8),(2,0,4,4),(0,2,2,4),(1,0,2,2),(0,1,1,2)]
            pixels = b"".join((b"\0" + bytes(((1344-x+dx-1)//dx)*3)) * ((768-y+dy-1)//dy) for x,y,dx,dy in passes)
            raw = self.png(interlace, pixels)
            with self.subTest(interlace=interlace):
                self.assertIsNone(importer._section_s_png_complete(raw, (1344, 768)))
                with Image.open(io.BytesIO(raw)) as image:
                    image.load(); self.assertEqual(image.size, (1344, 768)); self.assertEqual(image.mode, "RGB")

    def test_short_extra_bad_filter_and_corrupt_streams_refused(self):
        complete = (b"\0" + bytes(1344*3)) * 768
        for kind, pixels in (("one-row", complete[:1 + 1344 * 3]), ("short", complete[:-1]),
                             ("excess", complete+b"x"), ("invalid-filter", b"\5"+complete[1:])):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                importer._section_s_png_complete(self.png(0, pixels), (1344, 768))
        valid = self.png(0, complete)
        for kind, raw in (("truncated", valid[:-1]), ("CRC", valid[:29]+b"BAD!"+valid[33:]),
                          ("trailing", valid+b"junk")):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                importer._section_s_png_complete(raw, (1344, 768))


if __name__ == "__main__":
    unittest.main()
