"""Task R gates (reference-v1 integration, 14 Dec 2026): the Thakurda batch lessons built into checks.

Each test names its lesson (references/reference-pipeline.md, lessons 1-20) or the hook it wires."""
import io
import json
import tempfile
import unittest
import zipfile
from argparse import Namespace
from pathlib import Path

import numpy as np
from PIL import Image

from eav import (cli, colab_jobs, defects, importcheck, lexlint, motionplan, pilot, shotplan, sourcecanon, speclint,
                 spendneed,
                 stillreview)
from eav.record import Record
from tests.test_cli import SOURCE, run


def _png(path, arr):
    Image.fromarray(np.asarray(arr, dtype=np.uint8)).save(path)
    return path


def _pattern(seed, h=96, w=160):
    rng = np.random.default_rng(seed)
    small = rng.integers(0, 255, (h // 8, w // 8, 3))
    return np.kron(small, np.ones((8, 8, 1)))


class ImportCheckTests(unittest.TestCase):
    """Lessons 1 and 9: every edit candidate is checked for a reference paste and for edge bands at import."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def test_a_candidate_that_is_its_reference_fails_and_an_edit_of_its_source_passes(self):
        src, ref = Image.fromarray(_pattern(1).astype(np.uint8)), Image.fromarray(_pattern(2).astype(np.uint8))
        pasted = Image.fromarray(np.clip(_pattern(2) + 6, 0, 255).astype(np.uint8))
        edited = Image.fromarray(np.clip(_pattern(1) + 6, 0, 255).astype(np.uint8))
        self.assertEqual(importcheck.ref_paste(pasted, src, [("anchor.png", ref)])["verdict"], "fail")
        self.assertEqual(importcheck.ref_paste(edited, src, [("anchor.png", ref)])["verdict"], "pass")
        self.assertEqual(importcheck.ref_paste(pasted, src, [])["verdict"], "pass")   # no refs: nothing to paste

    def test_a_dark_strip_with_a_step_is_a_band_and_a_dark_wall_is_not(self):
        img = np.full((120, 160, 3), 170, np.uint8)
        img[-8:] = 20
        self.assertIn("bottom", importcheck.bands(Image.fromarray(img)))
        wall = np.full((120, 160, 3), 170, np.uint8)
        wall[:, :70] = np.linspace(20, 60, 70)[None, :, None]   # a dark painted wall fading in: no flat band, no step
        self.assertEqual(importcheck.bands(Image.fromarray(wall)), {})

    def test_check_files_writes_the_report_and_one_defect_row_per_finding(self):
        root = self.d / "root"
        root.mkdir()
        z = self.d / "inputs.zip"
        with zipfile.ZipFile(z, "w") as zf:
            for name, arr in (("src.png", _pattern(1)), ("anchor.png", _pattern(2))):
                p = _png(self.d / name, arr)
                zf.write(p, name)
            zf.writestr("job.json", json.dumps({"items": [
                {"key": "f01s001-2--c1", "source": "src.png", "refs": [{"member": "anchor.png"}]}]}))
        cand = np.clip(_pattern(2) + 4, 0, 255)
        cand[-8:] = 15
        cand[-9] = 200
        f = _png(self.d / "f01s001-2--c1.png", cand)
        doc = importcheck.check_files(root, "edit-x", z, {"f01s001-2--c1": f})
        row = doc["candidates"][0]
        self.assertEqual((row["ref_paste"]["verdict"], row["black_bands"]["verdict"]), ("fail", "fail"))
        self.assertEqual(importcheck.load(root, "edit-x")["schema"], importcheck.SCHEMA)
        importcheck.check_files(root, "edit-x", z, {"f01s001-2--c1": f})   # again: no duplicate rows
        kinds = sorted(r["kind"] for r in defects.read(root))
        self.assertEqual(kinds, ["black_bands", "ref_paste"])
        self.assertTrue(defects.enforced("ref_paste", "reference-v1") and defects.enforced("black_bands", "reference-v1"))


class SpecLintTests(unittest.TestCase):
    """Lessons 1, 7 and 8: the edit spec is linted against the world bible before anything is reserved."""
    BIBLE = {"characters": {"kailas": {"name": "Kailas Babu", "appearance": "the top of his head smooth bare skin, white moustache",
                                       "costume_states": [{"id": "visit", "words": ["white pagri"],
                                                           "scenes": ["f01s020"]}]},
                            "kusum": {"name": "Kusum", "appearance": "faded blue sari"}},
             "review_list": "Never draw: round spectacles on Kailas, a gold watch"}

    def lint(self, item, pipeline="legacy", cast=("kailas",)):
        return [c for c, _ in speclint.edit_items([item], self.BIBLE, pipeline, lambda key: list(cast))]

    def test_s1_refs_on_an_existing_still_need_a_purpose(self):
        item = {"key": "f01s016-1", "instruction": "Kailas: white moustache; change nothing else",
                "refs": [{"job": "stills-x", "file": "a.png"}]}
        self.assertEqual(self.lint(item), ["S1"])
        self.assertEqual(self.lint({**item, "refs_purpose": "the moustache of the man in image 2"}), [])
        self.assertEqual(self.lint(item, pipeline="reference-v1"), [])

    def test_s7_the_scene_costume_state_words_are_named(self):
        item = {"key": "f01s020-3", "instruction": "Kailas greets the guests; change nothing else"}
        self.assertEqual(self.lint(item), ["S7"])
        self.assertEqual(self.lint({**item, "instruction": "Kailas in his white pagri greets the guests"}), [])
        self.assertEqual(self.lint({**item, "refs": [{"ref": "anchor-kailas-visit"}]}, pipeline="reference-v1"), [])
        self.assertEqual(self.lint({"key": "f01s019-3", "instruction": "Kailas sits"}), [])   # another scene's state

    def test_s8_keeping_a_review_list_item_is_refused_and_removing_it_is_not(self):
        keep = {"key": "f01s027-5", "instruction": "Keep his round spectacles and the desk"}
        self.assertEqual(self.lint(keep), ["S8"])
        self.assertEqual(self.lint({**keep, "instruction": "Remove his round spectacles"}), [])
        self.assertEqual(self.lint(keep, cast=("kusum",)), [])   # "on Kailas": not this shot's cast
        self.assertEqual(self.lint({"key": "f01s027-6", "instruction": "Add a gold watch"}, cast=()), ["S8"])


class LexicalHazardTests(unittest.TestCase):
    """Lesson 15: "a bald crown with a fringe of short white hair" drew a gold king's crown (3 of 7 candidates)."""
    CROWN = "Kailas: a bald crown with a fringe of short white hair"

    def test_a_listed_word_is_refused_in_every_builder_kind_unless_the_item_says_why(self):
        for kind, field in (("stills", "prompt"), ("sheets", "prompt"), ("edit", "instruction")):
            item = {"key": "f01s016-5", field: self.CROWN, "negative": "beard, crown, king's crown, tiara"}
            got = lexlint.spec_problems(kind, {"items": [item]})
            self.assertEqual(len(got), 1, (kind, got))
            self.assertIn("the top of his head, smooth bare skin", got[0])
            ok = {**item, "lexical_ok": "the king's coronation"}
            self.assertEqual(lexlint.spec_problems(kind, {"items": [ok]}), [])
        self.assertEqual(lexlint.spec_problems("music", {"items": [{"key": "a", "prompt": self.CROWN}]}), [])

    def test_a_head_change_carries_the_crown_negative(self):
        item = {"key": "f01s016-5", "instruction": "Kailas: the top of his head smooth bare skin, a bald head",
                "negative": "beard"}
        got = lexlint.spec_problems("edit", {"items": [item]})
        self.assertEqual(len(got), 1)
        self.assertIn("crown, king's crown, tiara", got[0])
        fixed = {**item, "negative": lexlint.with_head_negative(item["instruction"], item["negative"])}
        self.assertEqual(fixed["negative"], "beard, crown, king's crown, tiara")
        self.assertEqual(lexlint.spec_problems("edit", {"items": [fixed]}), [])
        self.assertEqual(lexlint.spec_problems("edit", {"items": [{"key": "x", "instruction": "Remove the beard"}]}), [])

    def test_the_bible_check_and_the_builder_refuse_it(self):
        bible = {"characters": {"kailas": {"appearance": "bald crown, white moustache"}}}
        self.assertEqual([c for c, _ in speclint.edit_items([], bible)], ["S9"])
        bible["characters"]["kailas"]["lexical_ok"] = "a crowned king in a play"
        self.assertEqual(speclint.edit_items([], bible), [])
        doc = json.loads(lexlint.PATH.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], lexlint.SCHEMA)
        self.assertTrue(all(w["evidence"].strip() for w in doc["words"]))   # every word is evidenced
        self.assertTrue(defects.enforced("lexical_object", "reference-v1"))
        rec_dir = tempfile.TemporaryDirectory()
        self.addCleanup(rec_dir.cleanup)
        rec = Record.create(Path(rec_dir.name) / "rec", "giant", {"x": 1})
        with self.assertRaisesRegex(ValueError, "lexical-hazards.json.*Nothing was reserved"):
            colab_jobs.build_job("stills", rec, {"items": [{"key": "f01s001-1", "prompt": self.CROWN, "seed": 1}]},
                                 None, {"stills": {"s_per_step": 1.0, "units_per_hour": 10.0, "decode_s": 30,
                                                   "export_s": 20}}, rec.root / "jobs", month="2026-12")


class RouteLegTests(unittest.TestCase):
    """Lesson 3: an edit job whose worst case passes the RunPod/Modal route's limit is refused before it reserves."""

    def test_the_leg_count_is_named(self):
        rates = {"edit": {"s_per_step": 10.0, "units_per_hour": 3.2, "steps": 40, "decode_s": 1500, "export_s": 120}}
        compute = {"kind": "edit", "items": 18, "steps": 40, "takes": 1, "decode_s": 1500, "export_s": 120}
        legs = colab_jobs.route_legs("edit", {}, 80, compute, rates)
        self.assertIsNotNone(legs, "18 candidates at 400 s each pass the route's limit")
        self.assertGreater(legs["legs"], 1)
        self.assertLessEqual(legs["per_leg"] * legs["legs"], legs["items"] + legs["per_leg"])
        self.assertEqual((legs["watchdog_s"], legs["legs"], legs["per_leg"]), (11043, 2, 17))   # the 14 Dec refusal
        self.assertIsNone(colab_jobs.route_legs("edit", {}, 80, {**compute, "items": 17}, rates))


class ShotPlanTests(unittest.TestCase):
    """Lesson 10 (unheard splits) and lesson 5 (stale embedded timing)."""

    TIMING = [{"start": 0.0, "end": 1.2, "text": "The giant came home"}, {"start": 1.26, "end": 2.5, "text": "and saw them."}]

    def test_a_cut_after_a_short_breath_is_unheard_until_marked(self):
        scene = {"scene_id": "f01s001", "text": "The giant came home and saw them.",
                 "breath_min": {"seconds": 0.05, "why": "fast scene"},
                 "shots": [{"beats": [0, 1]}, {"beats": [1, 2]}]}
        splits = shotplan.unheard_splits(scene, self.TIMING)
        self.assertEqual([(s["shot"], s["before"], s["after"]) for s in splits], [(2, "came home", "and saw")])
        self.assertEqual(shotplan.unheard_splits({**scene, "breath_min": None}, self.TIMING), [])

    def test_stale_embedded_timing_is_named(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.timing.json"
            f.write_text(json.dumps({"timing": self.TIMING}))
            self.assertIsNone(cli._stale_timing(self.TIMING, f))
            moved = [dict(self.TIMING[0]), {**self.TIMING[1], "start": 1.3}]
            self.assertIn("clause 2 start", cli._stale_timing(moved, f))
            self.assertIn("clause 1 reads", cli._stale_timing([{**self.TIMING[0], "text": "The giant"},
                                                               self.TIMING[1]], f))
            self.assertIsNone(cli._stale_timing(None, f))

    SPLIT = [{"start": 0.0, "end": 0.5, "text": "The giant"}, {"start": 0.62, "end": 1.2, "text": "came home"},
             {"start": 1.26, "end": 2.5, "text": "and saw them."}]
    GRANT = {"seconds": 0.1, "reason": "cut on a measured pause"}

    def test_rows_split_by_a_breath_grant_are_not_stale(self):
        """The grant recipe (scripts/grant_breath.py) splits a timing-file row on a measured pause: accepted only
        with the grant, and only when words, outer times, order and the gap all hold."""
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.timing.json"
            f.write_text(json.dumps({"timing": self.TIMING}))
            self.assertIsNone(cli._stale_timing(self.SPLIT, f, self.GRANT))
            # no grant, or a malformed one: the count still stops it
            for grant in (None, {}, {"seconds": "soon"}, "0.1"):
                with self.subTest(grant=grant):
                    self.assertIn("3 clauses embedded, 2 in the file", cli._stale_timing(self.SPLIT, f, grant))
            # a grant never excuses an unsplit difference
            moved = [dict(self.TIMING[0]), {**self.TIMING[1], "start": 1.3}]
            self.assertIn("clause 2 start", cli._stale_timing(moved, f, self.GRANT))
            self.assertIn("1 clauses embedded, 2 in the file", cli._stale_timing(self.TIMING[:1], f, self.GRANT))

    def test_a_split_that_is_not_the_grants_split_still_stops(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "x.timing.json"
            f.write_text(json.dumps({"timing": self.TIMING}))
            a, b, c = self.SPLIT
            cases = {
                "do not join": [a, {**b, "text": "went home"}, c],                 # a word changed
                "clause 1 start": [{**a, "start": 0.05}, b, c],                    # outer start moved
                "clause 1 end": [a, {**b, "end": 1.1}, c],                         # outer end moved
                "shorter than the breath_min grant of 0.1 s": [a, {**b, "start": 0.55}, c],   # gap under the grant
                "end before they start": [{**a, "end": -0.2}, b, c],
                "left over": [a, b, c, {"start": 2.6, "end": 3.0, "text": "again"}],
                "clause 2 of the file": [a, b, {**c, "text": "and saw"}],          # words missing at the end
            }
            for want, rows in cases.items():
                with self.subTest(want=want):
                    self.assertIn(want, cli._stale_timing(rows, f, self.GRANT) or "")
            # overlapping split rows (the second starts before the first ends) are a gap under the grant
            self.assertIn("shorter than", cli._stale_timing([a, {**b, "start": 0.4}, c], f, self.GRANT))

    def test_every_split_input_of_the_title_matches_its_timing_file(self):
        """The Thakurda inputs granted before the check existed must pass it unchanged (24 scenes on 16 Dec 2026)."""
        shots = Path(cli.__file__).resolve().parents[4] / "production/audiovisual/thakurda/film/film-01/shots"
        if not shots.is_dir():
            self.skipTest("the title's files are not in this checkout")
        seen = 0
        for p in sorted(shots.glob("*.input.json")):
            d = json.loads(p.read_text())
            tf = shots / (p.name.split(".")[0] + ".timing.json")
            if d.get("timing") and d.get("breath_min") and tf.is_file():
                seen += 1
                with self.subTest(scene=p.name):
                    self.assertIsNone(cli._stale_timing(d["timing"], tf, d["breath_min"]))
        self.assertGreater(seen, 0)


class PilotTests(unittest.TestCase):
    """Lesson 2: a batch past 20 candidates names a pilot that passed its canon review."""

    def test_pilot_rules(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            self.assertIsNone(pilot.check(root, {}, 20, {}))
            with self.assertRaisesRegex(ValueError, "more than 20"):
                pilot.check(root, {}, 21, {})
            items = [{"key": f"f01s001-{n}--c1"} for n in range(1, 6)]
            review = {"schema": pilot.REVIEW_SCHEMA, "items": [
                {"key": f"f01s001-{n}", "job": "edit-p", "candidates": [{"c": "c1", "verdict": "pass" if n < 5 else "fail"}]}
                for n in range(1, 6)]}
            (root / "r.json").write_text(json.dumps(review))
            spec = {"pilot": {"job": "edit-p", "review": "r.json"}}
            self.assertEqual(pilot.check(root, spec, 60, {"edit-p": items})["passed"], 4)   # 4 of 5 = 0.8
            review["items"][3]["candidates"][0]["verdict"] = "fail"
            (root / "r.json").write_text(json.dumps(review))
            with self.assertRaisesRegex(ValueError, "under 80%"):
                pilot.check(root, spec, 60, {"edit-p": items})
            with self.assertRaisesRegex(ValueError, "at most|1 to 6"):
                pilot.check(root, spec, 60, {"edit-p": [{"key": f"f01s001-{n}--c1"} for n in range(1, 9)]})


class SpendNeedTests(unittest.TestCase):
    """Spec 3.7 and lesson 14: the RunPod need is the open reservations, and the expected cost the measured rate."""

    def test_need_and_expected(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            self.assertEqual(spendneed.runpod_need(d), (None, []))   # nothing planned: unknown, never 0
            (d / "a.json").write_text(json.dumps({"job_id": "a", "status": "running", "backend": "runpod",
                                                  "worst_case_usd": 2.5}))
            self.assertEqual(spendneed.runpod_need(d, ("b", 1.25))[0], round(3.75 * spendneed.NEED_HEADROOM, 6))
            # a recorded expected cost is the need, not the worst-case reservation (14 Dec: 7 legs reserved US$78 and drew
            # US$9.7; a worst-case need would have refused a batch the balance covered)
            (d / "e.json").write_text(json.dumps({"job_id": "e", "status": "requested", "backend": "runpod",
                                                  "worst_case_usd": 11.97, "expected_usd": 1.8}))
            self.assertEqual(spendneed.runpod_need(d)[0], round((2.5 + 1.8) * spendneed.NEED_HEADROOM, 6))
            (d / "e.json").unlink()
            (d / "c.json").write_text(json.dumps({"job_id": "c", "status": "requested", "backend": "runpod"}))
            with self.assertRaisesRegex(ValueError, "worst_case_usd"):
                spendneed.runpod_need(d)
        rates = json.loads((Path(cli.__file__).resolve().parents[4] / "production" / "audiovisual" / "rates.json")
                           .read_text(encoding="utf-8"))
        usd, basis = spendneed.expected_usd("edit", 22, rates)
        self.assertEqual(usd, 2.64)
        self.assertIn("MEASURED", basis)
        self.assertIsNone(spendneed.expected_usd("sheets", 9, rates))


class RenderKindTests(unittest.TestCase):
    def test_render_bound_kinds(self):
        self.assertEqual(stillreview.RENDER_KINDS, ("motion", "edge_tear", "ghosting"))


class MotionAliasTests(unittest.TestCase):
    def test_veo_lite_bought_with_elevenlabs_credits_is_veo_lite(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "record.json").write_text(json.dumps({"pipeline": "reference-v1"}))
            req = {"model": "veo-3.1-lite-el", "role": "acting_face", "start_still": "x" * 64, "shot": 1,
                   "scene": "f01s001", "shots": 10}
            motionplan.check_request(root, req)   # no ValueError: the tool and role are allowed
            with self.assertRaisesRegex(ValueError, "not one of"):   # a tool the policy does not list
                motionplan.check_request(root, {**req, "model": "runway-gen-4.5"})
            # minimax-h3 joined the motion tools (owner, 14 Dec 2026; 8948bf9) for object inserts and wide shots only
            with self.assertRaisesRegex(ValueError, "minimax-h3 takes the roles insert_object, environment_wide"):
                motionplan.check_request(root, {**req, "model": "minimax-h3"})


class CliTests(unittest.TestCase):
    """init's pipeline key, Next: after a build, the heard command and owner-sitting."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        self.src = self.d / "src.json"
        self.src.write_text(json.dumps(SOURCE))

    def test_init_writes_reference_v1_unless_legacy_is_asked(self):
        self.assertEqual(run("init", self.src, "--root", self.d / "a")[0], 0)
        self.assertEqual(Record.load(self.d / "a").data.get("pipeline"), "reference-v1")
        self.assertEqual(run("init", "--pipeline", "legacy", self.src, "--root", self.d / "b")[0], 0)
        self.assertNotIn("pipeline", Record.load(self.d / "b").data)

    def test_next_names_the_job_just_built(self):
        self.assertEqual(cli._built_now(Namespace(command="status"), set()), None)
        root = self.d / "c"
        self.assertEqual(run("init", "--pipeline", "legacy", self.src, "--root", root)[0], 0)
        self.assertEqual(run("plan", "--root", root)[0], 0)
        rates = self.d / "rates.json"
        rates.write_text(json.dumps({"narration": {"s_per_step": 2.0, "units_per_hour": 5.0, "steps": 1,
                                                   "decode_s": 10, "export_s": 10}}))
        code, out = run("job", "narration", "--root", root, "--rates", rates)
        self.assertEqual(code, 0, out)
        job = next((root / "jobs").iterdir()).name
        self.assertIn(job, out.split("Next:")[-1])

    def test_owner_sitting_and_heard_need_their_words(self):
        root = self.d / "e"
        self.assertEqual(run("init", self.src, "--root", root)[0], 0)
        code, out = run("owner-sitting", "--root", root, "--quote", "  ", "--by", "owner")
        self.assertEqual(code, 2, out)
        code, out = run("owner-sitting", "--root", root, "--quote", "Sheets, voice and list approved.", "--by", "owner")
        self.assertEqual(code, 0, out)
        from eav import schedule
        self.assertTrue(schedule.sitting_done(root))
        self.assertEqual(run("owner-sitting", "--root", root, "--quote", "again", "--by", "owner")[0], 2)
        self.assertEqual(run("plan", "--root", root)[0], 0)
        code, out = run("heard", "--root", root, "--film", 1, "--scene", "f01s001", "--shot", 2, "--by", "owner")
        self.assertEqual(code, 2, out)   # no approved plan with that split


class CheckLineSheetTests(unittest.TestCase):
    """The check line judges sheets and plates with the sheet detectors, not a shot lookup."""

    def test_sheets_resolve_to_their_character(self):
        from eav import checkline
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "specs").mkdir()
            (root / "specs" / "world-bible.json").write_text(json.dumps({"characters": {
                "old_giant": {"appearance": "white beard, grey cloak"}}}))
            resolve = checkline.plan_resolver(root, repo=root)
            shot = resolve("anchor-oldgiant-winter--c2")
            self.assertEqual((shot["sheet"], shot["bible_refs"]), ("anchor", ["old_giant"]))
            self.assertEqual(resolve("plate-garden-day--c1")["bible_refs"], [])
            img = _png(root / "anchor-oldgiant-winter--c2.png", np.full((64, 64, 3), 128))
            det = checkline.run(img, shot)
            self.assertEqual(set(det), set(checkline.SHEET_DETECTORS))
            self.assertEqual(det["identity"]["verdict"], "review")   # the reviewer compares it with the bible
            ok, why = checkline.clean(det, None, checkline.SHEET_DETECTORS)
            self.assertFalse(ok)
            self.assertNotIn("unreviewed:edges", why)


class SourceCanonTests(unittest.TestCase):
    """Batch lesson 19: legs r2-01/02 passed 0.4; most failures were canon faults the source still already had (Kailas
    with full hair, a cap, black eyebrows) that the instruction never named while it fixed a passer-by or the hands."""
    SHA = "a" * 64
    REVIEW = {"schema": "eav.still-review/1", "records": {SHA: {"key": "f01s016-5", "kind": "still", "verdict": "defect",
              "defects": [{"severity": "high", "kind": "identity", "detail": "Kailas has a full head of black hair",
                           "source": "review"},
                          {"severity": "medium", "kind": "motion", "detail": "edge tear on the glide", "source": "review",
                           "camera_sha256": "b" * 64}]}}}

    def item(self, **kw):
        return {"key": "f01s016-5", "source": {"job": "s1", "file": "f01s016-5--c1.png"},
                "instruction": "Remove the passer-by on the left.", **kw}

    def test_a_source_fault_the_item_does_not_name_is_refused_on_every_pipeline(self):
        sha_of = lambda it: self.SHA
        for pipeline in (None, "reference-v1"):
            found = sourcecanon.problems([self.item()], sha_of, self.REVIEW, pipeline)
            self.assertEqual([c for c, _ in found], ["S10"], pipeline)   # the camera-bound render defect is skipped
            self.assertIn("full head of black hair", found[0][1])
        named = self.item(instruction="Remove the passer-by on the left. Kailas's head is smooth bare skin on top.",
                          source_faults=["identity: Kailas has a full head of black hair"])
        self.assertEqual(sourcecanon.problems([named], sha_of, self.REVIEW, "reference-v1"), [])
        later = self.item(source_faults_later=["Kailas has a full head of black hair"])   # a sequenced second job
        self.assertEqual(sourcecanon.problems([later], sha_of, self.REVIEW, None), [])

    def test_reference_v1_needs_a_canon_review_of_the_source_and_a_plate_needs_none(self):
        unreviewed = lambda it: "c" * 64
        self.assertEqual(sourcecanon.problems([self.item()], unreviewed, self.REVIEW, None), [])
        found = sourcecanon.problems([self.item()], unreviewed, self.REVIEW, "reference-v1")
        self.assertTrue(found and "no canon review" in found[0][1])
        self.assertEqual(sourcecanon.problems([self.item()], lambda it: None, self.REVIEW, "reference-v1"), [])


if __name__ == "__main__":
    unittest.main()
