"""Section S adoption must use this Record's actual importer result; no provider calls."""
import copy
import json
import shutil
import unittest
import zipfile
from pathlib import Path

from eav import adopt, colab_jobs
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

    def test_non_section_s_folder_and_record_behavior_is_unchanged(self):
        folder = self.folder()
        with zipfile.ZipFile(folder / "inputs.zip") as z:
            members = {name: z.read(name) for name in z.namelist()}
        ordinary = json.loads(members["job.json"]); ordinary.pop("section_s")
        members["job.json"] = (json.dumps(ordinary) + "\n").encode()
        (folder / "inputs.zip").write_bytes(colab_jobs._zip_bytes(members))
        manifest = json.loads((folder / "manifest.json").read_text())
        manifest["input_zip_sha256"] = fixture.digest((folder / "inputs.zip").read_bytes())
        fixture.write_json(folder / "manifest.json", manifest)
        source = adopt.folder_source(folder, self.f.job_id, "ordinary-folder")
        name = self.f.data["items"][0]["key"] + ".png"
        self.assertEqual(source.file(name)[1], fixture.digest(self.f.png))
        other = Record.create(self.f.root / "ordinary-other", "ordinary", {})
        dest = other.root / "edit" / self.f.job_id; dest.mkdir(parents=True)
        shutil.copy2(folder / name, dest / name)
        artifact = other.add_artifact("edit", dest / name, {"job_id": self.f.job_id, "job_kind": "edit",
                                      "model": manifest["model"]})
        row = {**self.row(), "inputs_zip": folder / "inputs.zip"}
        source = adopt.record_source(other.root, row, [artifact], ordinary, "../ordinary-other")
        self.assertEqual(source.file(name)[1], fixture.digest(self.f.png))


if __name__ == "__main__":
    unittest.main()
