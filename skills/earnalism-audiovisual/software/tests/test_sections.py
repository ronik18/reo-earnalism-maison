"""sections: the six section profiles that seed a PROVE contract (eav/sections.py, references/section-profiles.json).

Every test reads the real profiles file or a copy of it in a temporary folder; no network, image, GPU or paid call."""
import copy
import json
import re
import tempfile
import unittest
from pathlib import Path

from eav import prove, sections

IDS = ["earth-flagship", "science-of-everything", "what-if", "forgotten-worlds", "stories-that-stay", "mythology"]
ALL_REFERENCES = ["R01", "R02", "R03", "R04", "R05", "R06", "S01", "S02", "W01", "W02", "H01", "H02", "H03", "L01",
                  "L02", "M01", "M02", "M03", "M04"]


def document() -> dict:
    return json.loads(sections.PATH.read_text(encoding="utf-8"))


class Malformed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, doc) -> Path:
        path = self.dir / "profiles.json"
        path.write_text(doc if isinstance(doc, str) else json.dumps(doc), encoding="utf-8")
        return path

    def refused(self, doc, match):
        path = self.write(doc)
        with self.assertRaises(sections.ProfilesError) as caught:
            sections.load(path)
        self.assertIn(match, str(caught.exception))
        for call in (sections.profile, sections.references_for, sections.contract_seed):
            with self.assertRaises(sections.ProfilesError):
                call("mythology", path)

    def test_a_file_that_is_missing_or_not_json_or_not_an_object_fails_closed(self):
        with self.assertRaises(sections.ProfilesError):
            sections.load(self.dir / "absent.json")
        self.refused("{not json", "is not valid JSON")
        self.refused([], "not a JSON object")

    def test_an_unknown_key_in_the_rubric_or_the_file_or_a_profile(self):
        doc = document()
        doc["rubric"]["pass_mark"] = 70
        self.refused(doc, "rubric: unknown key 'pass_mark'")
        doc = document()
        doc["extra"] = 1
        self.refused(doc, "unknown top-level key 'extra'")
        doc = document()
        doc["profiles"][0]["share"] = 5
        self.refused(doc, "unknown key 'share'")

    def test_weights_that_do_not_sum_to_100(self):
        doc = document()
        doc["rubric"]["dimensions"][0]["weight"] = 30
        self.refused(doc, "weights sum to 105, not 100")

    def test_a_rubric_that_is_not_the_agreed_one(self):
        doc = document()
        doc["rubric"]["dimensions"][0]["weight"], doc["rubric"]["dimensions"][1]["weight"] = 20, 25
        self.refused(doc, "the dimensions must be exactly source_accuracy 25")
        doc = document()
        doc["rubric"]["no_regression_vs_baseline"] = False
        self.refused(doc, "no_regression_vs_baseline must be true")
        doc = document()
        doc["rubric"]["dimension_floor_pct"] = 120
        self.refused(doc, "dimension_floor_pct must be a number from 0 to 100")
        doc = document()
        del doc["rubric"]["calibration_note"]
        self.refused(doc, "calibration_note is missing")

    def test_a_duplicate_id(self):
        doc = document()
        doc["profiles"][1]["id"] = "earth-flagship"
        self.refused(doc, "profile id earth-flagship is used twice")
        doc = document()
        doc["profiles"][0]["hard_gates"].append(dict(doc["profiles"][0]["hard_gates"][0]))
        self.refused(doc, "hard gate id EF-H1 is used twice")
        doc = document()
        doc["profiles"][1]["references"][0]["id"] = "R01"
        self.refused(doc, "reference id R01 is in profile earth-flagship and in science-of-everything")

    def test_a_profile_with_no_hard_gate(self):
        doc = document()
        doc["profiles"][2]["hard_gates"] = []
        self.refused(doc, "hard_gates must be a non-empty list")
        doc = document()
        del doc["profiles"][2]["hard_gates"]
        self.refused(doc, "hard_gates must be a non-empty list")

    def test_a_reference_without_a_source_url_or_with_an_image_as_its_source(self):
        doc = document()
        del doc["profiles"][3]["references"][0]["source_url"]
        self.refused(doc, "reference H01 has no https source_url")
        doc = document()
        doc["profiles"][3]["references"][0]["source_url"] = "https://images.example.org/seal.jpg"
        self.refused(doc, "is an image file, not a source page")

    def test_missing_or_extra_sections_and_a_set_allocation(self):
        doc = document()
        doc["profiles"].pop()
        self.refused(doc, "the profiles must be exactly")
        doc = document()
        doc["profiles"][-1]["allocation"] = 10
        self.refused(doc, "allocation must be null")
        doc = document()
        doc["profiles"][1]["prior_share_pct"] = 40
        del doc["profiles"][1]["prior_share_note"]
        self.refused(doc, "needs a prior_share_note")

    def test_common_gates_must_be_c1_to_c7_in_order(self):
        doc = document()
        doc["common"]["hard_gates"].pop()
        self.refused(doc, "the hard gates must be C1, C2, C3, C4, C5, C6, C7")

    def test_an_inheritance_loop_is_refused(self):
        doc = document()
        doc["profiles"][0]["inherits_references"] = ["what-if"]
        path = self.write(doc)
        with self.assertRaises(sections.ProfilesError) as caught:
            sections.references_for("what-if", path)
        self.assertIn("in a loop", str(caught.exception))


class Profiles(unittest.TestCase):
    def test_the_file_validates_and_has_the_six_sections(self):
        doc = sections.load()
        self.assertEqual(sections.validate(doc), [])
        self.assertEqual([p["id"] for p in doc["profiles"]], IDS)
        self.assertEqual(list(sections.SECTION_IDS), IDS)
        self.assertEqual((doc["schema"], doc["version"]), ("eav.section-profiles/1", 1))

    def test_roles_allocation_and_priors(self):
        by = {p["id"]: p for p in sections.load()["profiles"]}
        self.assertEqual(by["earth-flagship"]["role"], "cross-cutting benchmark")
        self.assertTrue(all(p["role"] == "pillar" for i, p in by.items() if i != "earth-flagship"))
        self.assertTrue(all(p.get("allocation") is None for p in by.values()))
        self.assertIn("allocation", by["mythology"])
        self.assertIsNone(by["mythology"]["allocation"])
        self.assertIn("no share", by["mythology"]["allocation_note"])
        self.assertNotIn("prior_share_pct", by["mythology"])
        self.assertNotIn("prior_share_pct", by["earth-flagship"])
        self.assertEqual([by[i]["prior_share_pct"] for i in IDS[1:5]], [40, 25, 20, 15])
        for i in IDS[1:5]:
            self.assertIn("not a decision", by[i]["prior_share_note"])

    def test_the_rubric(self):
        rubric = sections.load()["rubric"]
        self.assertEqual([(d["id"], d["weight"]) for d in rubric["dimensions"]],
                         [("source_accuracy", 25), ("visual_fidelity", 20), ("motion_continuity", 20),
                          ("story_learning", 15), ("voice_music_captions", 10), ("platform_composition", 10)])
        self.assertEqual(sum(d["weight"] for d in rubric["dimensions"]), 100)
        self.assertEqual((rubric["threshold"], rubric["dimension_floor_pct"], rubric["no_regression_vs_baseline"]),
                         (90, 80, True))
        self.assertIn("uncalibrated", rubric["calibration_note"])
        self.assertIn("still attributes only", rubric["calibration_note"])

    def test_the_common_gates(self):
        gates = sections.load()["common"]["hard_gates"]
        self.assertEqual([g["id"] for g in gates], [f"C{n}" for n in range(1, 8)])
        self.assertTrue(all(g["name"] and g["text"] for g in gates))

    def test_every_section_has_its_own_hard_gates_and_notes(self):
        prefixes = dict(zip(IDS, ["EF", "SE", "WI", "FW", "ST", "MY"]))
        for p in sections.load()["profiles"]:
            self.assertTrue(p["hard_gates"], p["id"])
            self.assertTrue(all(re.fullmatch(prefixes[p["id"]] + r"-H[1-9]", g["id"]) for g in p["hard_gates"]), p["id"])
            self.assertTrue(p["creative_language"] and p["evidence_kinds"] and p["suggested_fixture"], p["id"])
            self.assertEqual(set(p["rendering_route"]), {"deterministic", "generative_allowed"})

    def test_every_reference_has_a_source_page_a_credit_and_a_lesson(self):
        seen = []
        for p in sections.load()["profiles"]:
            for r in p["references"]:
                seen.append(r["id"])
                self.assertRegex(r["source_url"], r"^https://(science\.nasa\.gov|www\.metmuseum\.org)/", r["id"])
                self.assertTrue(r["credit"] and r["teaches"], r["id"])
        self.assertEqual(sorted(seen), sorted(ALL_REFERENCES))

    def test_inheritance_of_the_earth_references(self):
        own = {i: [r["id"] for r in sections.profile(i)["references"]] for i in IDS}
        self.assertEqual(own["earth-flagship"], ["R01", "R02", "R03", "R04", "R05", "R06"])
        for i in ("science-of-everything", "what-if"):
            self.assertEqual(sections.profile(i)["inherits_references"], ["earth-flagship"])
            got = sections.references_for(i)
            self.assertEqual([r["id"] for r in got], own[i] + own["earth-flagship"])
            self.assertEqual({r["from"] for r in got}, {i, "earth-flagship"})
        for i in ("earth-flagship", "forgotten-worlds", "stories-that-stay", "mythology"):
            self.assertEqual([r["id"] for r in sections.references_for(i)], own[i])
        self.assertEqual([r["id"] for r in sections.references_for("mythology")], ["M01", "M02", "M03", "M04"])

    def test_an_unknown_section(self):
        for call in (sections.profile, sections.references_for, sections.contract_seed):
            with self.assertRaises(sections.ProfilesError):
                call("cooking")

    def test_no_image_file_is_named_or_embedded_anywhere(self):
        text = sections.PATH.read_text(encoding="utf-8")
        self.assertNotRegex(text, r"(?i)\.(jpe?g|png|gif|webp|tiff?)\b")
        self.assertNotRegex(text, r"(?i)data:image|base64")
        self.assertNotIn("images.metmuseum.org", text)
        self.assertNotIn("assets.science.nasa.gov", text)


class Seed(unittest.TestCase):
    def filled(self, section) -> dict:
        """The skeleton that `prove-init --section` writes, with the minimum a person adds besides the seed."""
        doc = prove.skeleton("sample-title", "A short film of the sample story", section)
        doc["budget"] = {"iterations_max": 2, "colab_cu_max": 0, "modal_usd_max": 0, "hosted_credits_max": 0,
                         "wall_hours_max": 0}
        return doc

    def test_every_seed_makes_a_contract_that_validates(self):
        for i in IDS:
            doc = self.filled(i)
            self.assertEqual(prove.validate_contract(doc), [], i)
            self.assertEqual(doc["section"], i)
            self.assertEqual(doc["section_profiles"], {"version": 1, "sha256": sections.sha256()})

    def test_the_seed_pieces(self):
        for i in IDS:
            seed = sections.contract_seed(i)
            self.assertEqual(seed["scorecard"]["threshold"], 90)
            self.assertEqual(seed["scorecard"]["dimension_floor_pct"], 80)
            self.assertEqual([d["id"] for d in seed["scorecard"]["dimensions"]],
                             [d[0] for d in sections.RUBRIC_DIMENSIONS])
            self.assertEqual([g["id"] for g in seed["gates"]], [f"c{n}" for n in range(1, 8)])
            self.assertEqual({g["id"]: g["owner_only"] for g in seed["gates"]}["c7"], True)
            self.assertEqual(sum(g["owner_only"] for g in seed["gates"]), 1)
            hard = [g["id"] for g in sections.load()["common"]["hard_gates"] + sections.profile(i)["hard_gates"]]
            self.assertEqual([x["id"] for x in seed["rejection_criteria"]], [f"X-{h}" for h in hard])
            refs = sections.references_for(i)
            self.assertEqual([r["id"] for r in seed["reference_requirements"]], [f"R-ref-{r['id']}" for r in refs])
            for req, ref in zip(seed["reference_requirements"], refs):
                self.assertEqual((req["area"], req["kind"], req["mandatory"]), ("reference", "subjective", True))
                self.assertEqual(req["text"], f"meets or exceeds reference {ref['id']} for: {ref['teaches']}")
                self.assertIn("side-by-side at matched view and resolution, independent reviewer", req["procedure"])
                self.assertIn("BELOW / COMPARABLE / EXCEEDS / INSUFFICIENT EVIDENCE", req["procedure"])
                self.assertIn("stills support still attributes only", req["procedure"])
            self.assertTrue(set(req["kind"] for req in seed["reference_requirements"]) <= set(prove.KINDS))

    def test_the_default_gates_stay_and_the_common_gates_are_added(self):
        doc = self.filled("what-if")
        ids = [g["id"] for g in doc["gates"]]
        self.assertEqual(ids, [g[0] for g in prove.DEFAULT_GATES] + [f"c{n}" for n in range(1, 8)])
        self.assertEqual([g["id"] for g in doc["gates"] if g["owner_only"]], ["human", "c7"])

    def test_the_seed_is_deterministic_and_does_not_share_state(self):
        a = sections.contract_seed("mythology")
        b = sections.contract_seed("mythology")
        self.assertEqual(a, b)
        a["scorecard"]["dimensions"][0]["weight"] = 1
        self.assertEqual(sections.contract_seed("mythology")["scorecard"]["dimensions"][0]["weight"], 25)
        self.assertEqual(sections.load()["rubric"]["dimensions"][0]["weight"], 25)

    def test_the_profile_hash_is_the_files_sha256(self):
        import hashlib
        self.assertEqual(sections.sha256(), hashlib.sha256(sections.PATH.read_bytes()).hexdigest())

    def test_a_seeded_contract_in_the_other_direction_cannot_be_hand_broken(self):
        doc = self.filled("mythology")
        doc["section_profiles"]["sha256"] = "x"
        self.assertIn("section_profiles must hold the profiles file's version and sha256",
                      prove.validate_contract(doc))
        doc = self.filled("mythology")
        doc["section"] = "Not A Slug"
        self.assertIn("section must be a lower-case section id", prove.validate_contract(doc))


if __name__ == "__main__":
    unittest.main()


class AttributeComparison(unittest.TestCase):
    """Owner, 18 Dec 2026: a reference requirement may name attributes and a framing; the default stays matched view."""
    REF = {"id": "R02", "teaches": "cloud texture"}

    def test_the_seed_stays_matched_view_and_has_no_new_key(self):
        for sid in IDS:
            for r in sections.contract_seed(sid)["reference_requirements"]:
                self.assertEqual(set(r), {"id", "area", "kind", "mandatory", "text", "threshold", "procedure"})
                self.assertEqual(r["procedure"], sections.REFERENCE_PROCEDURE)

    def test_the_helper_builds_a_row_that_a_contract_accepts(self):
        r = sections.attribute_requirement(self.REF, ["cloud texture", {"name": "drift", "needs_motion": True,
                                                                         "mandatory": False}], "the film's own shot")
        self.assertEqual(r["comparison"], "attributes")
        self.assertEqual(r["threshold"], sections.REFERENCE_THRESHOLD)
        self.assertEqual(r["procedure"], sections.REFERENCE_PROCEDURE_ATTRIBUTES)
        self.assertEqual(r["attributes"][0], {"name": "cloud texture", "mandatory": True, "needs_motion": False})
        self.assertIn("drift", r["text"])
        self.assertEqual(prove._comparison_problems(r), [])

    def test_the_helper_refuses_no_attributes_no_framing_and_no_mandatory_attribute(self):
        with self.assertRaises(sections.ProfilesError):
            sections.attribute_requirement(self.REF, [], "f")
        with self.assertRaises(sections.ProfilesError):
            sections.attribute_requirement(self.REF, ["a"], " ")
        with self.assertRaises(sections.ProfilesError):
            sections.attribute_requirement(self.REF, [{"name": "a", "mandatory": False}], "f")
        with self.assertRaises(sections.ProfilesError):
            sections.attribute_requirement(self.REF, ["a", "a"], "f")

    def test_a_profile_reference_that_lists_attributes_seeds_attribute_mode(self):
        doc = document()
        ref = doc["profiles"][0]["references"][0]
        ref["attributes"], ref["framing"] = [{"name": "cloud texture"}, {"name": "light"}], "the film's own shot"
        path = Path(tempfile.mkdtemp()) / "p.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        rows = {r["id"]: r for r in sections.contract_seed("earth-flagship", path)["reference_requirements"]}
        self.assertEqual(rows[f"R-ref-{ref['id']}"]["comparison"], "attributes")
        self.assertNotIn("comparison", next(r for i, r in rows.items() if i != f"R-ref-{ref['id']}"))
        ref["framing"] = ""
        path.write_text(json.dumps(doc), encoding="utf-8")
        with self.assertRaises(sections.ProfilesError):
            sections.load(path)
