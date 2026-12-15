"""Sketch shots (owner decision 7 Dec 2026, "3D real face sketch"): `motion: "sketch"` in the paper edit, `eav import-sketch`
of a pencil-portrait clip drawn locally from a CC0/public-domain photograph, and how film, qc and the scores read it.
Synthetic ffmpeg clips only: no network, no provider call."""
import hashlib
import json
import os
import re
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from eav import cli, facegate, film, hosted, identitygate, langedit, motiongate, shotplan, shotscore, sketch
from eav.record import Record
from tests import test_cli
from tests.test_hosted import lavfi, sha

run = test_cli.run
NOW = datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc)
LABEL = "JAWAHARLAL NEHRU|pencil illustration"
PERSON = "nehru"


class SketchTests(unittest.TestCase):
    setUp0 = test_cli.CliTests.setUp
    init_and_plan = test_cli.CliTests.init_and_plan

    def setUp(self):
        self.setUp0()
        self.init_and_plan()
        self.sid = json.loads((self.root / "plan.json").read_text())["plan"]["films"][0]["scenes"][0]["scene_id"]
        self.clip = self.d / "clips" / "s1.mp4"
        self.clip.parent.mkdir()
        lavfi(self.clip, size="1280x720", seconds=7.0)
        self.approve()
        self.spec = self.d / "sketch.json"
        self.fdir = self.root / "film" / "film-01"

    # ------------------------------------------------------------------ fixtures
    def inputs(self, first_motion="sketch", **first):
        plan = json.loads((self.root / "plan.json").read_text())
        sc = plan["plan"]["films"][0]["scenes"][0]
        clauses = [c.strip() for c in re.split(r"(?<=[.])\s+|\n\n", sc["text"]) if c.strip()]
        k = len(clauses)
        spans = [(i * 5.5 / (k - 1) + (0.3 if i else 0.0), (i + 1) * 5.5 / (k - 1)) for i in range(k - 1)] + [(6.2, 11.5)]
        timing = [{"start": round(a, 3), "end": round(b, 3), "text": t} for (a, b), t in zip(spans, clauses)]
        shot = lambda b, tr, **kw: {"beats": b, "subject": "a man in a cap", "framing": "close-up", "layer": "present",
                                    "transition_in": tr, "bible_refs": [], "sound": {"sfx": [], "music": None}, **kw}
        cam = {"move": "push", "zoom": 0.08, "pan_x": 0, "ease": "both"}
        if first_motion == "sketch":
            one = shot([0, k - 2], "cut", motion="sketch", sketch={"person": PERSON, "label": LABEL}, **first)
        else:
            one = shot([0, k - 2], "cut", motion="glide", camera=cam, **first)
        inp = {"spine": "s", "fidelity": "f", "motifs": ["m"], "timing": timing, "peak": {"shot": 2, "at": 9.0},
               "shots": [one, shot([k - 1, k - 1], "dissolve", motion="glide", camera=cam, plants=[1])]}
        return sc, inp, timing

    def approve(self, first_motion="sketch"):
        sc, inp, timing = self.inputs(first_motion)
        fdir = self.root / "film" / "film-01"
        paths = shotplan.paths(fdir, sc["scene_id"])
        paths["dir"].mkdir(parents=True, exist_ok=True)
        paths["input"].write_text(json.dumps(inp), encoding="utf-8")
        sp = shotplan.plan({**inp, "scene_id": sc["scene_id"], "text": sc["text"]}, timing, {"characters": {}})
        shotplan.write(fdir, shotplan.approve(sp, "claude", "reviewer", input_sha256=shotplan.input_sha256(paths["input"])))
        self.sp = sp

    def photo(self, **over):
        return {"title": "Nehru in the Netherlands, 1957", "author": "Harry Pot / Anefo",
                "source_url": "https://commons.wikimedia.org/wiki/File:Nehru_in_the_Netherlands,_1957.jpg",
                "licence": "CC0", "retrieved_at": "2026-12-07T05:00:00Z", "sha256": "7" * 64, **over}

    def entry(self, **over):
        e = {"shot": 1, "person": PERSON, "photo": self.photo(), "label": LABEL, "seed": 7, "file": "clips/s1.mp4",
             "sha256": sha(self.clip)}
        return {**e, **over}

    def write_spec(self, *entries):
        self.spec.write_text(json.dumps({"schema": sketch.SPEC_SCHEMA, "scene": self.sid,
                                         "clips": list(entries) or [self.entry()]}), encoding="utf-8")

    def go(self):
        with mock.patch.object(hosted, "_now", lambda: NOW):
            return run("import-sketch", "--root", self.root, "--spec", self.spec)

    def untouched(self):
        self.assertFalse([j for j in cli._jobs(Record.load(self.root)) if j["adopted"] and j["kind"] == "film_clips"])
        self.assertFalse((self.root / "decisions.jsonl").exists())
        self.assertFalse(sketch.rights_path(self.fdir).exists())

    def refused(self, why, *entries):
        self.write_spec(*entries)
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertIn(why, out)
        self.untouched()

    def stored(self):
        rec = Record.load(self.root)
        job = next(j for j in cli._jobs(rec) if j["adopted"] and j["kind"] == "film_clips")
        return rec, job, self.root / "film_clips" / job["job_id"] / "clips" / f"{self.sid}-1s.mp4"

    def assets(self, rec):
        shot = next(s for s in shotplan.require_approved(self.fdir, self.sid)["shots"] if s["n"] == 1)
        return shot, cli._shot_assets(rec, "film-01", self.sid, shot, cli._film_clip_items(rec, "film-01"), {},
                                      self.d / "stills")

    # ------------------------------------------------------------------ the plan
    def test_the_plan_carries_the_sketch_and_the_approval_names_its_shots(self):
        sp = shotplan.require_approved(self.fdir, self.sid)
        s1 = sp["shots"][0]
        self.assertEqual((s1["motion"], s1["sketch"], s1["wan_res"]), ("sketch", {"person": PERSON, "label": LABEL}, None))
        self.assertNotIn("hosted_res", s1)
        self.assertNotIn("sketch", sp["shots"][1])                               # every other shot keeps its shape
        self.assertEqual(sp["approved"]["sketch_shots"], [1])
        self.assertNotIn("hosted_shots", sp["approved"])
        self.assertEqual((sp["compute"]["stills"], sp["compute"]["wan_shots"], sp["compute"]["sketch_shots"],
                          sp["compute"]["cu"]), (1, 0, 1, 0))                       # no still, no Wan, 0 CU
        self.assertNotIn("R12", [c for c, _ in shotplan.check(sp, wan_limit=0)])  # R12 never counts it
        self.assertEqual(cli._still_shots(sp), [sp["shots"][1]])                  # no picked still is asked for
        self.assertIn("sketch of nehru (JAWAHARLAL NEHRU / pencil illustration)", shotplan.av_markdown(sp))

    def test_the_planner_input_must_name_the_person_and_the_illustration_label(self):
        sc, inp, timing = self.inputs()
        scene = lambda i: {**i, "scene_id": sc["scene_id"], "text": sc["text"]}  # noqa: E731
        for bad, why in ((None, "needs sketch"), ({}, "needs \"person\""), ({"person": "", "label": LABEL}, "needs \"person\""),
                         ({"person": PERSON, "label": "JAWAHARLAL NEHRU"}, "pencil illustration"),
                         ({"person": PERSON, "label": "JAWAHARLAL NEHRU|photograph"}, "pencil illustration"),
                         ({"person": PERSON, "label": LABEL, "photo": "x"}, "unknown keys")):
            i = json.loads(json.dumps(inp))
            i["shots"][0]["sketch"] = bad
            with self.assertRaises(ValueError) as e:
                shotplan.plan(scene(i), timing, {"characters": {}})
            self.assertIn(why, str(e.exception))
        i = json.loads(json.dumps(inp))
        i["shots"][0]["camera"] = {"move": "push", "zoom": 0.08, "pan_x": 0, "ease": "both"}
        with self.assertRaises(ValueError) as e:
            shotplan.plan(scene(i), timing, {"characters": {}})
        self.assertIn("camera must be absent", str(e.exception))
        i = json.loads(json.dumps(inp))
        i["shots"][1]["sketch"] = {"person": PERSON, "label": LABEL}             # on a glide
        with self.assertRaises(ValueError) as e:
            shotplan.plan(scene(i), timing, {"characters": {}})
        self.assertIn("not a sketch shot", str(e.exception))

    def test_a_plan_whose_sketch_shots_were_hand_edited_is_refused(self):
        self.approve(first_motion="glide")
        f = shotplan.paths(self.fdir, self.sid)["plan"]
        g = json.loads(f.read_text())
        g["shots"][0]["motion"], g["shots"][0]["sketch"] = "sketch", {"person": PERSON, "label": LABEL}
        f.write_text(json.dumps(g))
        with self.assertRaises(shotplan.NotApproved) as e:
            shotplan.require_approved(self.fdir, self.sid)
        self.assertIn("sketch shots [1]", str(e.exception))
        self.write_spec()
        code, out = self.go()
        self.assertEqual(code, 2, out)
        self.assertTrue("sketch" in out and "approval" in out, out)
        self.untouched()

    def test_the_scene_waits_on_the_operator_for_the_sketch_import(self):
        self.assertIn("sketch_import", cli.PRE_MIX_STATES)
        from eav import orchestrate
        self.assertEqual(orchestrate.WAITS["sketch_import"], orchestrate.OPERATOR)

    # ------------------------------------------------------------------ the end-to-end import
    def test_import_end_to_end_with_receipt_rights_decision_and_render(self):
        self.write_spec()
        with mock.patch.object(motiongate, "gate_clip", side_effect=AssertionError("no motion gate on a sketch")), \
                mock.patch.object(facegate, "gate", side_effect=AssertionError("no face gate on a sketch")):
            code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertIn("gates skipped: illustration", out)
        rec, job, copy = self.stored()
        doc = json.loads(job["adoption"].read_text())
        key = f"{self.sid}-1s"
        r = doc["binding"]["sketch"]["1"]
        self.assertEqual((r["person"], r["label"], r["seed"], r["key"], r["gates"]),
                         (PERSON, LABEL, 7, key, "skipped: illustration"))
        self.assertEqual(r["source"], {"size": "1280x720", "frames": 168, "fps": 24.0, "seconds": 7.0})
        self.assertEqual(r["photo"]["licence"], "CC0")
        self.assertEqual(r["geometry"]["crop_px_each_side"], {"x": 48, "y": 27})
        self.assertEqual(doc["binding"]["clips"]["1"]["licence"]["licence"], "CC0")
        self.assertEqual((doc["spent_cu"], doc["motion_gates"]), (0, {}))
        self.assertEqual(sha(copy), sha(self.clip))
        self.assertNotEqual(os.stat(copy).st_ino, os.stat(self.clip).st_ino)   # a copy, never a hard link
        self.assertFalse(copy.with_name(f"{key}.motion.json").exists())
        rights = json.loads(sketch.rights_path(self.fdir).read_text())
        self.assertEqual(rights["schema"], sketch.RIGHTS_SCHEMA)
        self.assertEqual([(p["key"], p["title"], p["author"], p["licence"], p["sha256"], p["source_url"], p["retrieved_at"])
                          for p in rights["photos"]],
                         [(key, "Nehru in the Netherlands, 1957", "Harry Pot / Anefo", "CC0", "7" * 64,
                           self.photo()["source_url"], "2026-12-07T05:00:00Z")])
        dec = [json.loads(x) for x in (self.root / "decisions.jsonl").read_text().splitlines()]
        self.assertEqual((len(dec), dec[0]["kind"], dec[0]["scene"]), (1, "sketch", self.sid))
        self.assertEqual(dec[0]["authority"], sketch.AUTHORITY)
        for fact in (key, LABEL, sha(self.clip), "Harry Pot / Anefo", "CC0", "7" * 64):
            self.assertIn(fact, json.dumps(dec[0], ensure_ascii=False), fact)
        # the film reads it through the ordinary clip path, without the motion gate
        with mock.patch.object(motiongate, "gate_clip", side_effect=AssertionError("no motion gate on a sketch")):
            shot, assets = self.assets(rec)
        self.assertEqual(assets, {"clips": [copy]})
        out = film.render_shot({**shot, "seconds": 5.0}, assets, self.d / "cache")
        p = film.probe_clip(out)
        self.assertEqual((p["width"], p["height"], p["frames"]), (1920, 1080, 120))
        # the cut lists it as media, marked: the face and identity gates do not judge it (and never say "not run")
        media = cli._shot_face_media(rec, "film-01", self.sid, shot, assets, {})
        self.assertEqual([(m["kind"], m["key"], m.get("illustration")) for m in media], [("clip", key, True)])
        with mock.patch.object(facegate, "available", lambda: True), \
                mock.patch.object(facegate, "gate", side_effect=AssertionError("no face gate on a sketch")), \
                mock.patch.object(facegate, "scene_sheet", lambda *a, **k: None):
            faces = cli._scene_faces(rec, "film-01", self.sid, media)
        self.assertEqual((faces["items"], faces["fails"], faces["stale"]), ({}, [], []))
        self.assertFalse([x for x in faces["missing"] if x.startswith("shot 1")])  # (shot 2's glide has no still here)
        with mock.patch.object(identitygate, "gate", side_effect=AssertionError("no identity gate on a sketch")):
            ident = cli._scene_identity(rec, "film-01", self.sid, [{**m, "scene": self.sid} for m in media])
        self.assertEqual((ident["judged"], ident["not_run"]), (False, None))
        # idempotent
        code, out = self.go()
        self.assertEqual(code, 0, out)
        self.assertIn("Already imported", out)

    def test_identity_does_not_run_for_the_sketched_person_even_when_named_in_bible_refs(self):
        self.write_spec()
        self.assertEqual(self.go()[0], 0)
        rec, _, copy = self.stored()
        plan = shotplan.paths(self.fdir, self.sid)["plan"]
        sp = json.loads(plan.read_text())
        sp["shots"][0]["bible_refs"] = ["nehru"]                                  # read straight from the plan file
        plan.write_text(json.dumps(sp))
        media = [{"scene": self.sid, "shot": 1, "kind": "clip", "key": copy.stem, "path": cli._root_path(rec, copy),
                  "sha256": sha(copy), "expect_face": True}]
        with mock.patch.object(identitygate, "gate", side_effect=AssertionError("no identity gate on a sketch")):
            ident = cli._scene_identity(rec, "film-01", self.sid, media)
        self.assertEqual((ident["judged"], ident["not_run"], ident["fails"]), (False, None, []))

    # ------------------------------------------------------------------ refusals (nothing written)
    def test_a_licence_that_needs_a_credit_is_refused(self):
        for lic in ("CC BY 4.0", "CC BY-SA 3.0", "all rights reserved", ""):
            self.refused("photo" if lic == "" else "is not one of", self.entry(photo=self.photo(licence=lic)))
        for lic in ("Public domain", "PDM", "CC0 1.0", "cc0"):                   # allowed, compared casefolded
            self.assertTrue(sketch.licence_ok(lic), lic)

    def test_a_label_without_the_illustration_line_or_other_than_the_plans_is_refused(self):
        self.refused("must be \"NAME|pencil illustration\"", self.entry(label="JAWAHARLAL NEHRU"))
        self.refused("not the approved plan's sketch label", self.entry(label="NEHRU|pencil illustration"))
        self.refused("not the approved plan's sketch person", self.entry(person="gandhi"))

    def test_wrong_size_is_refused(self):
        lavfi(self.clip, size="1344x768", seconds=7.0)
        self.refused("not 1280x720", self.entry(sha256=sha(self.clip)))

    def test_fps_outside_the_range_is_refused_and_measured(self):
        lavfi(self.clip, size="1280x720", fps=20, seconds=8.0)
        self.refused("runs at 20 fps", self.entry(sha256=sha(self.clip)))

    def test_a_clip_shorter_than_its_shot_is_refused_never_looped_or_frozen(self):
        lavfi(self.clip, size="1280x720", seconds=4.0)
        self.refused("never frozen, looped or slowed", self.entry(sha256=sha(self.clip)))
        with self.assertRaises(ValueError):
            film.render_shot({**self.sp["shots"][0], "seconds": 5.0}, {"clips": [self.clip]}, self.d / "cache")

    def test_hash_mismatch_is_refused(self):
        self.refused("not the clip the spec names", self.entry(sha256="a" * 64))

    def test_a_shot_that_is_not_a_sketch_shot_is_refused(self):
        self.refused("not a sketch shot of the approved plan", self.entry(shot=2))
        self.refused("not a sketch shot of the approved plan", self.entry(shot=9))

    def test_spec_file_must_be_a_relative_path_inside_the_specs_folder(self):
        os.symlink(self.clip, self.d / "link.mp4")
        for bad in (str(self.clip), "../x/clips/s1.mp4", "link.mp4"):
            self.refused("inside the spec's own folder", self.entry(file=bad))

    def test_a_photo_record_missing_a_field_or_with_a_bad_hash_is_refused(self):
        p = self.photo()
        del p["author"]
        self.refused("lacks author", self.entry(photo=p))
        self.refused("lowercase hex sha256", self.entry(photo=self.photo(sha256="xyz")))
        self.refused("https://", self.entry(photo=self.photo(source_url="http://example.org/x.jpg")))

    # ------------------------------------------------------------------ after the import
    def test_film_rehashes_the_stored_copy_against_the_adoption(self):
        self.write_spec()
        self.assertEqual(self.go()[0], 0)
        rec, _, copy = self.stored()
        with open(copy, "r+b") as f:
            f.seek(2000)
            f.write(b"\0" * 64)
        with self.assertRaises(cli.Stop) as e:
            self.assets(Record.load(self.root))
        self.assertIn("sketch clip", str(e.exception))
        self.assertIn("differs from the sha256 recorded", str(e.exception))

    def test_adopt_and_derived_languages_do_not_take_a_sketch_clip(self):
        (self.d / "adopt2.json").write_text(json.dumps({"scene": self.sid, "sources": {}, "clips": {
            "1": {"job": "x", "takes": [f"{self.sid}-1a"]}}}))
        code, out = run("adopt", "--root", self.root, "--spec", self.d / "adopt2.json")
        self.assertEqual(code, 2, out)
        self.assertIn("import-sketch", out)
        with self.assertRaises(langedit.MissingMedia) as e:
            langedit.parent_media(Record.load(self.root), 1, self.sid)
        self.assertIn("sketch", str(e.exception))

    def test_decide_py_knows_the_kind(self):
        decide = (Path(sketch.__file__).resolve().parents[1] / "scripts" / "decide.py").read_text(encoding="utf-8")
        kinds = re.search(r"KIND: ([a-z_|\- ]+)\n", decide).group(1).split(" | ")
        self.assertIn(sketch.DECISION_KIND, kinds)

    def test_a_sketch_take_scores_without_identity_face_motion_or_start_still(self):
        sc = shotscore.score_shot({"key": "x-1", "kind": "film_clips", "bible_refs": ["nehru"], "illustration": True,
                                   "period": {"owl": None, "review": "clean"}, "anatomy": {"hands": "pass"},
                                   "technical": {"sharpness": "pass", "crop": "pass"},
                                   "sync": {"cut": "pass", "captions": "pass"}, "adherence": {"state": "match"}})
        self.assertEqual(sc["components"]["identity"]["state"], "not_applicable")
        self.assertEqual(list(sc["components"]["anatomy"]["checks"]), ["hands"])
        self.assertEqual((sc["status"], sc["total"], sc["unmeasured"], sc.get("illustration")), ("pass", 100.0, [], True))


if __name__ == "__main__":
    unittest.main()
