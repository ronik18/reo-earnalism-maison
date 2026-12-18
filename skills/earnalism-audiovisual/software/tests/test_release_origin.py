"""Origin and ownership claims of music and sound rows; the commissioned basis; the scene-less stems job; the score model id.

Rules: references/release-compliance.md, "Origin and ownership". Fixtures come from test_releasegate."""
import json
import tempfile
import unittest
from pathlib import Path

from eav import adopt, cli, colab_jobs, releasegate as rg, sourcerights
from tests.test_releasegate import GENERATION, MODEL_MUSIC, Base, sha

SOFTWARE = Path(__file__).resolve().parents[1]
EARTH_RECORDS = ("rights/assets.json", "rights/disclosure.json", "rights/script-clearance.json",
                 "voice/narration-verification.json")


class OriginTests(Base):
    def row(self, **more):
        r = self.t.assets["assets"][2]
        r.update(more)
        self.t.save()
        return r

    def music(self):
        return self.gate(self.decide(write=False), "music.licence")

    def test_a_complete_model_made_row_passes(self):
        self.assertEqual(self.music()["status"], "PASS")

    def test_model_output_recorded_as_human_or_exclusively_owned_fails(self):
        self.row(origin="human_authored")
        self.assertEqual(self.music()["status"], "FAIL")
        self.row(origin="ai_generated", ownership_claim="exclusive_owned")
        g = self.music()
        self.assertEqual(g["status"], "FAIL")
        self.assertTrue(any("exclusively owned" in o for o in g["open"]))
        self.assertEqual(self.decide(write=False)["verdict"], "FAIL")

    def test_origin_ai_with_ai_generated_false_fails_and_script_or_public_domain_origin_for_a_model_is_refused(self):
        for origin in ("ai_generated", "ai_assisted"):
            self.row(origin=origin, ai_generated=False)
            self.assertEqual(self.music()["status"], "FAIL", origin)
        self.row(origin="script_synthesised", ai_generated=True)
        self.assertEqual(self.music()["status"], "FAIL")
        self.row(origin="public_domain", ai_generated=True)
        self.assertEqual(self.music()["status"], "HOLD")

    def test_missing_or_unknown_fields_hold(self):
        for field in ("origin", "ownership_claim"):
            r = self.row()
            saved = r.pop(field)
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD", field)
            r[field] = saved
        self.row(origin="made-up")
        self.assertEqual(self.music()["status"], "HOLD")
        self.row(origin="ai_generated", ownership_claim="mine")
        self.assertEqual(self.music()["status"], "HOLD")

    def test_each_part_of_the_model_output_evidence_is_needed(self):
        for field, bad in (("commercial_use_clause", ""), ("content_id", None), ("monetisation", {"youtube": "x"}),
                           ("restrictions", " "), ("attribution_reason", None), ("generation_record", None)):
            r = self.row()
            saved = r.get(field)
            r[field] = bad
            self.t.save()
            self.assertEqual(self.music()["status"], "HOLD", field)
            r[field] = saved
        self.row()
        self.assertEqual(self.music()["status"], "PASS")

    def test_the_generation_record_must_carry_its_parts(self):
        for key in GENERATION:
            doc = {k: v for k, v in GENERATION.items() if k != key}
            body = json.dumps(doc)
            self.t.write("rights/gen.json", body)
            self.row(generation_record={"path": "rights/gen.json", "sha256": sha(body.encode())})
            g = self.music()
            self.assertEqual(g["status"], "HOLD", key)
            self.assertTrue(any(key in o for o in g["open"]), key)

    def test_content_id_unchecked_holds_inconclusive_holds_and_a_match_fails(self):
        base = dict(MODEL_MUSIC["content_id"])
        for patch, want in (({"checked": False}, "HOLD"), ({"result": "inconclusive"}, "HOLD"),
                            ({"result": "match"}, "FAIL"), ({"result": "no_match"}, "PASS"), ({"method": ""}, "HOLD")):
            self.row(content_id={**base, **patch})
            self.assertEqual(self.music()["status"], want, patch)

    def test_attribution_may_be_text_instead_of_a_reason(self):
        self.row(attribution="Music by a model", attribution_reason=None)
        self.t.disclosure["description_credits"].append("Music by a model")
        self.t.save()
        self.assertEqual(self.music()["status"], "PASS")

    def test_commercial_use_keeps_its_one_passing_word(self):
        self.row(commercial_use="verified")
        self.assertEqual(self.music()["status"], "HOLD")
        self.row(commercial_use="yes")
        self.assertEqual(self.music()["status"], "PASS")

    def test_exclusive_owned_needs_evidence_on_file_by_hash(self):
        self.t.assets["assets"][0]["ownership_claim"] = "exclusive_owned"   # a non-model row
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "HOLD")
        self.t.assets["assets"][0]["ownership_evidence"] = {"path": "rights/review.md", "sha256": sha(b"review")}
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "PASS")

    def test_script_synthesised_sound_needs_script_claim_and_owner_words(self):
        self.t.write("rights/tick.py", "print(1)")
        self.t.write("rights/owner.md", "owner")
        row = self.t.asset("tick", "sound", origin="script_synthesised", ownership_claim="dedicated_cc0",
                           generating_script={"path": "rights/tick.py", "sha256": sha(b"print(1)")},
                           owner_words={"quote": "I dedicate it", "at": "2026-12-18", "record": "rights/owner.md"})
        self.t.assets["assets"].append(row)
        self.t.assets["none_used"] = {}
        self.t.save()

        def sound():
            return self.gate(self.decide(write=False), "sound.licence")["status"]
        self.assertEqual(sound(), "PASS")
        row["ownership_claim"] = "owner_authorised_use"
        self.t.save()
        self.assertEqual(sound(), "PASS")
        row["ownership_claim"] = "licensed_use"
        self.t.save()
        self.assertEqual(sound(), "HOLD")
        row["ownership_claim"] = "dedicated_cc0"
        for bad in ({"quote": "x"}, {"quote": "x", "at": "d", "record": "rights/none.md"}, None):
            row["owner_words"] = bad
            self.t.save()
            self.assertEqual(sound(), "HOLD", bad)
        row["owner_words"] = {"quote": "I dedicate it", "at": "2026-12-18", "record": "rights/owner.md"}
        row["generating_script"] = {"path": "rights/tick.py", "sha256": "0" * 64}
        self.t.save()
        self.assertEqual(sound(), "HOLD")

    def test_a_cc0_dedication_by_earnalism_needs_the_owners_words_a_third_partys_does_not(self):
        self.t.assets["assets"][0]["ownership_claim"] = "dedicated_cc0"
        self.t.assets["assets"][0]["origin"] = "human_authored"
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "HOLD")
        self.t.assets["assets"][0]["owner_words"] = {"quote": "mine to dedicate", "at": "2026-12-18"}
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "PASS")
        self.t.assets["assets"][0].pop("owner_words")
        self.t.assets["assets"][0]["origin"] = "third_party_licensed"
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "PASS")

    def test_disclosure_must_not_deny_model_made_music_or_sound(self):
        self.t.disclosure["synthetic_music_or_sound"] = False
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "disclosure.attribution")["status"], "FAIL")
        del self.t.disclosure["synthetic_music_or_sound"]
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "disclosure.attribution")["status"], "HOLD")

    def test_other_rows_judge_as_before_and_rules_moved_on(self):
        doc = self.decide()
        self.assertEqual(doc["tool"]["rules"], rg.RULES)
        self.assertEqual(self.gate(doc, "assets.rights")["status"], "PASS")   # a visual row with neither new field
        self.t.assets["assets"][0].update(ai_generated=True)                  # a model's picture needs them too
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "HOLD")

    def test_stable_fixture_rows_preserve_legacy_visual_handling_and_require_ai_origin(self):
        # Deliberately independent of the live Earth's evolving rights records.
        from tests.test_releasegate import Title
        with tempfile.TemporaryDirectory() as tmp:
            t = Title(tmp)
            reader = rg._Reader(t.root, t.repo)
            for row in (t.asset("licensed-data", "data"), t.asset("generated-picture", "visual", ai_generated=True)):
                status, opens = rg._asset_problems(reader, row)
                if row["ai_generated"] is False:
                    self.assertNotIn("origin", " ".join(opens), row["id"])
                else:
                    self.assertIn("origin is not stated", " ".join(opens), row["id"])


class RealEarthRecordSmokeTests(unittest.TestCase):
    def test_real_earth_records_load_read_only_and_unregistered_master_holds(self):
        # Unlike the stable origin fixture, this smoke loads the actual checkout's records.
        # The deliberate missing acceptance is the synthetic master, not incomplete live rights.
        repo = rg.find_repo_root(SOFTWARE)
        self.assertIsNotNone(repo, "canonical repository policy is required for the real-record smoke")
        actual = repo / "production/audiovisual/earth-stops"
        originals = {rel: (actual / rel).read_bytes() for rel in EARTH_RECORDS}
        assets = json.loads(originals["rights/assets.json"])
        self.assertEqual(assets["schema"], rg.ASSETS_SCHEMA)
        self.assertIsInstance(assets["assets"], list)
        self.assertTrue(assets["assets"], "real Earth asset ledger must be populated")
        reader = rg._Reader(actual, repo)
        for row in assets["assets"]:
            status, opens = rg._asset_problems(reader, row)
            self.assertIn(status, rg.STATUSES, row.get("id"))
            self.assertIsInstance(opens, list)
        with tempfile.TemporaryDirectory() as tmp:
            title = Path(tmp)
            for rel, data in originals.items():
                target = title / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            master = title / "unregistered-smoke-master.mp4"
            master.write_bytes(b"UNREGISTERED SYNTHETIC MASTER; NOT EARTH PRODUCTION MEDIA")
            doc = rg.decide(title, master, write=False)
            self.assertEqual([g["id"] for g in doc["gates"]], list(rg.GATES))
            self.assertEqual(next(g for g in doc["gates"] if g["id"] == "prove.verdict")["status"], "HOLD")
            # A newly recorded real rights violation may correctly FAIL; neither outcome can publish.
            self.assertIn(doc["verdict"], ("HOLD", "FAIL"))
            self.assertEqual(doc["evidence_sha256"]["rights/assets.json"], sha(originals["rights/assets.json"]))
            self.assertFalse((title / "release").exists())
        self.assertEqual(originals, {rel: (actual / rel).read_bytes() for rel in EARTH_RECORDS})


class CommissionedBasisTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        (self.d / "script.md").write_text("a script\n")
        (self.d / "words.md").write_text("owner words\n")
        self.sha = sha(b"a script\n")
        self.doc = {"schema": sourcerights.SCHEMA, "basis": "commissioned_ai_assisted", "by": "owner", "at": "2026-12-18",
                    "quote": "authorised to proceed", "input_sha256": self.sha, "ownership_claim": "none_asserted",
                    "exclusive": False, "third_party_source_text": False,
                    "record": {"path": "words.md", "sha256": sha(b"owner words\n")}}

    def check(self, **more):
        self.doc.update(more)
        (self.d / "rights.json").write_text(json.dumps(self.doc))
        return sourcerights.check_commissioned(self.d / "rights.json", self.sha)

    def test_holds_and_asserts_nothing(self):
        r = self.check()
        self.assertTrue(r["ok"], r["reasons"])
        c = r["commissioned"]
        self.assertEqual((c["ownership_claim"], c["exclusive"], c["regions_cleared"]), ("none_asserted", False, []))
        self.assertEqual(sourcerights.verify_commissioned(c, base=self.d), [])

    def test_every_refusal(self):
        for bad in ({"ownership_claim": "exclusive_owned"}, {"exclusive": True}, {"third_party_source_text": True},
                    {"regions": {"US": {"status": "owned"}}}, {"quote": ""}, {"at": ""}, {"by": ""},
                    {"basis": "owned_original"}, {"input_sha256": "0" * 64}, {"record": None},
                    {"record": {"path": "words.md", "sha256": "0" * 64}}, {"schema": "x"}):
            self.assertFalse(self.check(**bad)["ok"], bad)
            self.doc.update({"basis": "commissioned_ai_assisted", "ownership_claim": "none_asserted", "exclusive": False,
                             "third_party_source_text": False, "regions": {}, "quote": "q", "at": "d", "by": "o",
                             "input_sha256": self.sha, "schema": sourcerights.SCHEMA,
                             "record": {"path": "words.md", "sha256": sha(b"owner words\n")}})

    def test_it_is_not_a_clearance_basis_and_owned_original_is_unchanged(self):
        self.assertNotIn("commissioned_ai_assisted", sourcerights.BASES)
        self.assertEqual(sourcerights.BASES, ("public_domain", "owner_licence", "owned_original"))
        self.assertEqual(sourcerights.REGION_STATUS["owned_original"], "owned")

    def test_a_changed_evidence_file_no_longer_holds(self):
        c = self.check()["commissioned"]
        (self.d / "rights.json").write_text(json.dumps({**self.doc, "by": "someone else"}))
        self.assertTrue(sourcerights.verify_commissioned(c, base=self.d))


class SceneLessStemsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        t = CommissionedBasisTests("check")
        t.setUp()
        self.addCleanup(t.tmp.cleanup)
        self.c = t
        (t.d / "rights.json").write_text(json.dumps(t.doc))
        self.rates = SOFTWARE.parents[2] / "production" / "audiovisual" / "rates.json"
        (self.d / "stems.json").write_text(json.dumps({"items": [
            {"key": "still-drone-1", "prompt": "a low drone", "seed": 1, "duration_s": 30, "role": "drone"}]}))

    def run_cli(self, *argv):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(list(argv))
        return rc, out.getvalue()

    def init(self, root="titles/earth"):
        return self.run_cli("init-original", "--root", str(self.d / root), "--slug", "earth", "--script",
                            str(self.c.d / "script.md"), "--rights", str(self.c.d / "rights.json"))

    def job(self, root="titles/earth", spec="stems.json"):
        return self.run_cli("job", "music", "--root", str(self.d / root), "--film", "1", "--rates", str(self.rates),
                            "--spec", str(self.d / spec))

    def test_builds_a_job_folder_without_a_book_source_or_a_scene_plan(self):
        rc, out = self.init()
        self.assertEqual(rc, 0, out)
        self.assertFalse((self.d / "titles/earth/plan.json").exists())
        rc, out = self.job()
        self.assertEqual(rc, 0, out)
        jobs = list((self.d / "titles/earth/jobs").iterdir())
        self.assertEqual(len(jobs), 1)
        job = json.loads(__import__("zipfile").ZipFile(jobs[0] / "inputs.zip").read("job.json"))
        self.assertEqual(job["model"], colab_jobs.MUSIC_REPO)

    def test_a_spec_with_a_scene_and_every_other_kind_still_need_the_plan(self):
        self.init()
        (self.d / "scene.json").write_text(json.dumps({"scene": "s1", "items": []}))
        rc, out = self.job(spec="scene.json")
        self.assertNotEqual(rc, 0)
        self.assertIn("plan", out)
        rc, out = self.run_cli("plan", "--root", str(self.d / "titles/earth"))
        self.assertNotEqual(rc, 0)

    def test_a_changed_script_or_a_forbidden_model_stops_the_job(self):
        self.init()
        (self.c.d / "script.md").write_text("another script\n")
        rc, out = self.job()
        self.assertNotEqual(rc, 0)
        self.assertIn("authorisation", out)
        (self.c.d / "script.md").write_text("a script\n")
        (self.d / "bad.json").write_text(json.dumps({"model": "facebook/musicgen-large", "items": [
            {"key": "a", "prompt": "p", "seed": 1, "duration_s": 30}]}))
        rc, out = self.job(spec="bad.json")
        self.assertNotEqual(rc, 0)
        self.assertEqual(list((self.d / "titles/earth/jobs").glob("*")), [])

    def test_init_refuses_without_the_authorisation(self):
        (self.c.d / "rights.json").write_text(json.dumps({**self.c.doc, "ownership_claim": "exclusive_owned"}))
        rc, out = self.init()
        self.assertNotEqual(rc, 0)
        self.assertFalse((self.d / "titles/earth/record.json").exists())


class ScoreModelIdTests(unittest.TestCase):
    OLD = "ACE-Step/" + "ACE-Step-v1-3.5B"

    def test_the_builder_and_templates_name_the_moved_id_only(self):
        self.assertEqual(colab_jobs.MUSIC_REPO, "ACE-Music/ACE-Step-v1-3.5B")
        for path in list((SOFTWARE / "eav").glob("*.py")) + list((SOFTWARE / "eav" / "templates").glob("*")):
            if path.name == "adopt.py" or not path.is_file():
                continue
            self.assertNotIn(self.OLD, path.read_text(encoding="utf-8"), path.name)

    def test_only_adoption_reads_the_former_id_so_old_records_still_adopt(self):
        self.assertEqual(adopt.FORMER_MODEL_IDS, {self.OLD: colab_jobs.MUSIC_REPO})
        self.assertEqual(adopt.MODEL_LICENCES[colab_jobs.MUSIC_REPO], "Apache-2.0")

    def test_a_spec_naming_the_old_id_is_refused(self):
        with self.assertRaises(ValueError):
            colab_jobs._check_model("music", {"model": self.OLD}, colab_jobs.MUSIC_REPO)


if __name__ == "__main__":
    unittest.main()
