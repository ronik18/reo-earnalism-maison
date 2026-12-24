"""reference-v1 pictures (spec 3.2, 3.3): picks frozen by sha256 in refs/refs.json, shot stills composed as
Qwen-Image-Edit items (the plate is the source, the anchors are the refs, max 2; a third character in a second pass),
batches of whole scenes. A plate or anchor changed after freezing refuses the build, as edit sources do today."""
import contextlib
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

from eav import cli, colab_jobs, importer, indreview, refpolicy, refsheets, checkline, shotplan
from eav.budget import Ledger
from eav.record import Record

RATES = {k: {"s_per_step": 1.0, "units_per_hour": 10.0, "decode_s": 30, "export_s": 20}
         for k in ("stills", "edit", "sheets")}
RATES["edit"]["units_per_hour_a100"] = 4.5
SHEETS = "sheets-giant-1"
SCENE = "f01s001"
# the legacy edit build of tests/test_edit.py's fixture, hashed on HEAD before reference-v1 touched _edit_items;
# notebook re-hashed 15 Dec 2026 for the masked-edit branch of edit_cell (reference fixes), and again the same day for
# the cell's per-item peak VRAM and its own outside-the-mask count (review of the fixes), and once more that day for
# the intro's "Disconnected?" sentence (an edit job has no per-item resume: the only cell that differs); then for the
# per-item resume itself (the intro sentence back to "finished items are kept", record_item's facts and journal_facts
# in the clock cell, the edit cell's journal and model_load_s: cells 0, 8 and 10 differ); and on 16 Dec 2026 for the
# edit cell's optional placement (job.json "placement": "gpu"; the default offload path is the same calls, only the
# edit cell differs); and the same day for the GPU cell's release of a stopped run's model (saved tracebacks emptied
# before anything loads: only the GPU cell differs); job.json and inputs unchanged
LEGACY_GOLDEN = {"job_json": "165b0f1d4c72e9bd7ec025d152d01543b0191312686a81c7f3f8c8a040edc629",
                 "inputs_zip": "c70ffb4ea8a67555626484a62c1f4e62bb733cd400e47de3cd044c05b84a01a1",
                 # re-recorded 16 Dec (second time): the release in the GPU cell is now best-effort; and a third
                 # time that day: the release also empties the tensors still on the card (the GPU check showed
                 # that emptying saved frames is not enough); only the GPU cell differs. Re-recorded a fourth
                 # time that day: the edit cell passes STEP_HOOK (empty in an ordinary job) to the two pipeline
                 # calls for the in-job release check; with the cell of the commit before, the old hash returns
                 "notebook": "e5dce31d3cb9d85b9371bad15598424464ce2e7494b00b1d808a32a0a7a0b9e6"}


# Lane L2's learned guards, copied verbatim from its eav/learnrules.py GUARDS (14 Dec 2026; this lane does not import
# learnrules): kind -> (positive clause, negative terms). Joined, the 15 positives are 764 characters.
L2_GUARDS = {
    "hands": ("each hand has five fingers and joins its arm at the wrist", "extra fingers, fused fingers, missing hand"),
    "fingers": ("each hand has five separate fingers", "six fingers, fused fingers, extra thumb"),
    "limbs": ("every arm and leg joins its own body, two arms per person", "extra arm, missing limb, detached limb"),
    "legs": ("each standing figure has two legs and two feet on the ground", "extra leg, missing foot, twisted leg"),
    "gesture": ("a calm, natural pose with the hands at rest", "contorted pose, impossible gesture"),
    "extra_figure": ("only the named characters and the stated animals appear",
                     "extra person, extra animal, duplicate figure"),
    "floating_part": ("every object and body part rests on or joins something",
                      "floating hand, floating object, disembodied part"),
    "identity": ("each character matches the anchor's face, age, hair and marks",
                 "different face, changed age, changed features"),
    "costume": ("costume and jewellery exactly as on the character sheet",
                "changed clothing, wrong jewellery, modern clothing"),
    "hair_edge": ("hair has a clean, solid outline against the background",
                  "fuzzy hair halo, hair dissolving into the background"),
    "face_in_object": ("no faces or figures on coins, windows or fabric",
                       "faces on coins, faces in windows, figures in fabric"),
    "lettering": ("every surface is plain and unlettered", "text, letters, writing, signage, watermark"),
    "blood_violence": ("skin, cloth and floors are clean and unmarked", "blood, red stain, wound"),
    "edge_tear": ("every outline is continuous and sharp", "torn edges, smeared outline, warped background"),
    "ghosting": ("one solid exposure, every figure opaque", "double exposure, translucent figure, ghosted outline"),
}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def png(colour=(200, 120, 90), size=(64, 48)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, format="PNG")
    return buf.getvalue()


def imported(rec, kind, job_id, target, files: dict):
    """An imported image job exactly as the record keeps one (target, artifacts, accepted)."""
    rec.event("cli", "job_target", {"job_id": job_id, "target": target, "kind": kind})
    folder = rec.root / kind / job_id
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (folder / name).write_bytes(data)
        rec.add_artifact(kind, folder / name, {"job_id": job_id, "job_kind": kind})
    rec.event("import", "accepted", {"job_id": job_id, "kind": kind})


def approved_plan(root: Path, film: str = "film-01", scene: str = SCENE, shots: int = 3):
    """An approved paper edit of `shots` 4-second static shots (peak in the last, planted by the first)."""
    film_dir = root / "film" / film
    p = shotplan.paths(film_dir, scene)
    p["dir"].mkdir(parents=True, exist_ok=True)
    p["input"].write_text(json.dumps({"scene": scene}), encoding="utf-8")
    secs = 4.0 * shots
    sp = {"scene_id": scene, "spine": "x", "seconds": secs, "motifs": ["garden"], "fidelity": "ok",
          "shots": [{"n": n, "start": 4.0 * (n - 1), "end": 4.0 * n, "motion": "static", "subject": f"shot {n}",
                     "framing": "wide", "sound": {"vo": "", "sfx": [], "music": None},
                     **({"plants": [1]} if n == shots else {})} for n in range(1, shots + 1)],
          "peak": {"shot": shots, "at": round(secs * 0.75, 3)}}
    sp = shotplan.approve(sp, "root", "reviewer", input_sha256=shotplan.input_sha256(p["input"]))
    p["plan"].write_text(json.dumps(sp, indent=2) + "\n", encoding="utf-8")   # the stored plan require_approved reads


def check_report(root: Path, job: str, files: dict, clean=True, reasons=()):
    """Lane L2's check line report (review/check-<job>.json, eav.check-candidates/1) over these candidates."""
    p = root / "review" / f"check-{job}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"schema": "eav.check-candidates/1", "job": job, "candidates": [
        {"key": colab_jobs.CANDIDATE_SUFFIX.sub("", Path(n).stem), "file": n, "sha256": sha(d),
         "clean": clean(n) if callable(clean) else clean, "reasons": list(reasons)} for n, d in files.items()]}))
    return p


BY, QUOTE = "owner", "Freeze giant c2, child c1, boy c3 and both garden plates."


def shot(n, cast=(), **over):
    base = {"key": f"{SCENE}-{n}", "subject": "the Giant stands by the wall", "framing": "wide shot",
            "location": "garden", "tod": "spring", "cast": list(cast)}
    base.update(over)
    return base


class RefBase(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.record = Record.create(self.tmp / "rec", "giant", {"x": 1})
        self.record.data["pipeline"] = refpolicy.PIPELINE
        self.record._save()
        self.root = self.record.root
        self.ledger = Ledger(self.tmp / "ledger.json")
        self.out = self.root / "jobs"
        self.files = {
            "anchor-giant-winter--c1.png": png((10, 1, 1)), "anchor-giant-winter--c2.png": png((10, 2, 2)),
            "anchor-child-spring--c1.png": png((20, 1, 1)), "anchor-boy-spring--c3.png": png((30, 1, 1)),
            "plate-garden-spring--c2.png": png((40, 1, 1)), "plate-garden-winter--c1.png": png((50, 1, 1))}
        imported(self.record, "sheets", SHEETS, "refs", self.files)
        check_report(self.root, SHEETS, self.files)
        approved_plan(self.root)

    def pick(self, name, c):
        return {"job": SHEETS, "file": f"{name}--c{c}.png"}

    def freeze_all(self):
        return refsheets.freeze(self.root, by=BY, quote=QUOTE, picks={
            "anchor-giant-winter": self.pick("anchor-giant-winter", 2),
            "anchor-child-spring": self.pick("anchor-child-spring", 1),
            "anchor-boy-spring": self.pick("anchor-boy-spring", 3),
            "plate-garden-spring": self.pick("plate-garden-spring", 2),
            "plate-garden-winter": self.pick("plate-garden-winter", 1)})

    def build_edit(self, spec, job_id="edit-ref-1"):
        return colab_jobs.build_job("edit", Record.load(self.root), {**spec, "job_id": job_id}, self.ledger, RATES,
                                    self.out, month="2026-12")

    def job_json(self, r):
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            return json.loads(z.read("job.json")), {n: z.read(n) for n in z.namelist()}


class FreezeTests(RefBase):
    def test_freeze_records_sha_and_refuses_overwrite(self):
        path = self.freeze_all()
        self.assertEqual(path, self.root / "refs" / "refs.json")
        doc = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "eav.refs/1")
        self.assertEqual(doc["anchors"]["anchor-giant-winter"],
                         {"job": SHEETS, "file": "anchor-giant-winter--c2.png",
                          "sha256": sha(self.files["anchor-giant-winter--c2.png"]), "by": BY, "quote": QUOTE,
                          "check": f"review/check-{SHEETS}.json"})
        self.assertEqual(doc["plates"]["plate-garden-spring"]["sha256"], sha(self.files["plate-garden-spring--c2.png"]))
        self.assertEqual(refsheets.load(self.root), doc)
        # the same pick again is a no-op; another pick of a frozen name needs replace=True
        refsheets.freeze(self.root, {"anchor-giant-winter": self.pick("anchor-giant-winter", 2)}, BY, QUOTE)
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, {"anchor-giant-winter": self.pick("anchor-giant-winter", 1)}, BY, QUOTE)
        self.assertIn("replace", str(caught.exception))
        self.assertEqual(json.loads(path.read_text())["anchors"]["anchor-giant-winter"]["file"],
                         "anchor-giant-winter--c2.png")
        refsheets.freeze(self.root, {"anchor-giant-winter": self.pick("anchor-giant-winter", 1)}, BY, QUOTE,
                         replace=True)
        self.assertEqual(refsheets.load(self.root)["anchors"]["anchor-giant-winter"]["sha256"],
                         sha(self.files["anchor-giant-winter--c1.png"]))
        self.assertIn("plate-garden-winter", refsheets.load(self.root)["plates"])   # other names kept

    def test_freeze_on_an_independent_review_names_the_reviewer_and_no_quote(self):
        """Owner, 24 December 2026: a sheet is frozen with no person, on a review of that exact picture."""
        name, pick = "anchor-giant-winter", self.pick("anchor-giant-winter", 2)
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, {name: pick}, review=True)
        self.assertIn("accepting reference_sheet", str(caught.exception))
        p = self.root / indreview.DIR / "sheet.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({
            "schema": indreview.SCHEMA, "reviewer": "reviewer-agent", "reviewer_kind": "agent", "maker": "root",
            "at": "2026-12-24T00:00:00+00:00", "verdict": "accept",
            "subjects": [{"kind": "reference_sheet", "sha256": sha(self.files["anchor-giant-winter--c2.png"])}],
            "checked": ["the picture at full size"], "findings": [], "listening": "nobody"}), encoding="utf-8")
        with self.assertRaises(ValueError):
            refsheets.freeze(self.root, {name: pick}, BY, QUOTE, review=True)      # never the owner's words
        with self.assertRaises(ValueError):
            refsheets.freeze(self.root, {name: self.pick(name, 1)}, review=True)   # another picture
        refsheets.freeze(self.root, {name: pick}, review=True)
        entry = refsheets.load(self.root)["anchors"][name]
        self.assertEqual((entry["by"], "quote" in entry, entry["independent_review"]["reviewer"]),
                         ("reviewer-agent", False, "reviewer-agent"))

    def test_freeze_refuses_bad_names_and_files(self):
        for name, pick, word in (("f01s001-1", self.pick("plate-garden-spring", 2), "anchor-"),
                                 ("anchor-giant", self.pick("anchor-giant-winter", 2), "anchor-"),
                                 ("anchor-giant-winter", self.pick("plate-garden-spring", 2), "another"),
                                 ("anchor-giant-winter", {"job": SHEETS, "file": "anchor-giant-winter--c3.png"},
                                  "not a recorded image"),
                                 ("anchor-giant-winter", {"job": "sheets-nope", "file": "anchor-giant-winter--c1.png"},
                                  "not a recorded image")):
            with self.assertRaises(ValueError) as caught:
                refsheets.freeze(self.root, {name: pick}, BY, QUOTE)
            self.assertIn(word, str(caught.exception))
        self.assertFalse((self.root / "refs" / "refs.json").exists())
        (self.root / "sheets" / SHEETS / "anchor-giant-winter--c2.png").write_bytes(png((0, 0, 0)))
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, {"anchor-giant-winter": self.pick("anchor-giant-winter", 2)}, BY, QUOTE)
        self.assertIn("changed since import", str(caught.exception))

    def test_bind_bible_names_each_frozen_anchor_and_refuses_an_unknown_character(self):
        # lesson 6 (14 Dec 2026): the bible's anchor_file is the owner's frozen pick, by path and sha256
        bp = self.root / refsheets.BIBLE
        bp.parent.mkdir(parents=True, exist_ok=True)
        bp.write_text(json.dumps({"characters": {"giant": {"appearance": "x"}, "child": {}, "boy": {}}}))
        self.freeze_all()
        bound = refsheets.bind_bible(self.root, self.tmp)
        self.assertEqual(sorted(bound), [("boy", "spring"), ("child", "spring"), ("giant", "winter")])
        giant = json.loads(bp.read_text())["characters"]["giant"]
        want = {"path": f"rec/sheets/{SHEETS}/anchor-giant-winter--c2.png",
                "sha256": sha(self.files["anchor-giant-winter--c2.png"])}
        self.assertEqual(giant["anchor_files"]["winter"], {**want, "ref": "anchor-giant-winter"})
        self.assertEqual(giant["anchor_file"], want)
        bp.write_text(json.dumps({"characters": {"giant": {}}}))
        with self.assertRaises(refsheets.RefStop) as caught:
            refsheets.bind_bible(self.root, self.tmp)
        self.assertIn("boy, child", str(caught.exception))

    def test_a_character_owns_the_anchor_names_it_lists(self):
        # 24 Dec 2026 (Kabuliwala): anchor-mini-default is the character mini_child, which the id rule cannot name
        bp = self.root / refsheets.BIBLE
        bp.parent.mkdir(parents=True, exist_ok=True)
        chars = {"giant_old": {"appearance": "an old giant", "anchor_refs": ["anchor-giant-winter"]},
                 "child": {}, "boy": {}}
        bp.write_text(json.dumps({"characters": chars}))
        self.freeze_all()
        bound = refsheets.bind_bible(self.root, self.tmp)
        self.assertIn(("giant_old", "winter"), bound)
        self.assertEqual(refsheets.character_of("anchor-giant-winter", chars), "giant_old")
        self.assertEqual(checkline._sheet_shot("anchor-giant-winter", "anchor", chars)["canon"], "an old giant")
        chars["child"]["anchor_refs"] = ["anchor-giant-winter"]
        with self.assertRaises(refsheets.RefStop):
            refsheets.character_of("anchor-giant-winter", chars)

    def test_a_character_named_by_the_whole_anchor_name_wins_over_its_first_word(self):
        # 24 Dec 2026: anchor-rahamat-after was bound to rahamat, so the young man would be drawn from the old one
        chars = {"rahamat": {}, "rahamat_after": {}, "narrator": {}}
        self.assertEqual(refsheets.character_of("anchor-rahamat-after", chars), "rahamat_after")
        self.assertEqual(refsheets.character_of("anchor-rahamat-default", chars), "rahamat")
        self.assertEqual(refsheets.character_of("anchor-narrator-later", chars), "narrator")

    def test_freeze_refuses_an_anchor_no_character_owns_before_writing(self):
        bp = self.root / refsheets.BIBLE
        bp.parent.mkdir(parents=True, exist_ok=True)
        bp.write_text(json.dumps({"characters": {"giant": {}}}))
        with self.assertRaises(refsheets.RefStop) as caught:
            self.freeze_all()
        self.assertIn("name no character", str(caught.exception))
        self.assertFalse((self.root / "refs" / "refs.json").exists())

    def test_load_without_refs_is_empty(self):
        self.assertEqual(refsheets.load(self.root), {"schema": "eav.refs/1", "anchors": {}, "plates": {}})


BIBLE_CHARS = {"giant": {"shot_traits": "a long grey beard and a plain brown coat", "shot_noun": "tall old man"},
               "child": {"shot_traits": "short black hair and a red frock"},
               "boy": {"shot_traits": "a shaved head and a blue shirt"}}


class ComposeTests(RefBase):
    def setUp(self):
        super().setUp()
        self.freeze_all()
        self.write_bible({"characters": BIBLE_CHARS,
                          "places": {"garden": "the Giant's walled garden: grass, a high stone wall, one bare tree"}})

    def write_bible(self, doc):
        (self.root / "specs").mkdir(exist_ok=True)
        (self.root / "specs" / "world-bible.json").write_text(json.dumps(doc), encoding="utf-8")

    def test_compose_one_and_two_cast_use_anchors_as_refs(self):
        got = refsheets.compose(self.root, [shot(1, ["giant-winter"]), shot(2, ["anchor-giant-winter",
                                                                                "child-spring"])])
        self.assertEqual(got["pass2"], [])
        spec = got["pass1"]
        self.assertEqual(spec["target"], "film-01")
        self.assertEqual(spec["min_vram_gib"], colab_jobs.EDIT_BF16_FROM_GIB)
        one, two = spec["items"]
        self.assertEqual((one["key"], one["source"], one["refs"], one["candidates"]),
                         (f"{SCENE}-1", {"ref": "plate-garden-spring"}, [{"ref": "anchor-giant-winter"}], 3))
        self.assertEqual(two["refs"], [{"ref": "anchor-giant-winter"}, {"ref": "anchor-child-spring"}])
        self.assertIn("The Giant stands by the wall", one["instruction"])
        self.assertIn("wide shot", one["instruction"])
        # the composed spec builds: plate first, the anchors as refs, each bound by its frozen sha256
        r = self.build_edit(spec)
        job, files = self.job_json(r)
        self.assertEqual([i["key"] for i in job["items"]],
                         [f"{SCENE}-1--c1", f"{SCENE}-1--c2", f"{SCENE}-1--c3",
                          f"{SCENE}-2--c1", f"{SCENE}-2--c2", f"{SCENE}-2--c3"])
        first = job["items"][0]
        self.assertEqual(first["source_sha256"], sha(self.files["plate-garden-spring--c2.png"]))
        self.assertEqual(files[first["source"]], self.files["plate-garden-spring--c2.png"])
        self.assertEqual(first["source_ref"], "plate-garden-spring")
        self.assertEqual([(x["ref"], x["sha256"]) for x in job["items"][3]["refs"]],
                         [("anchor-giant-winter", sha(self.files["anchor-giant-winter--c2.png"])),
                          ("anchor-child-spring", sha(self.files["anchor-child-spring--c1.png"]))])
        # a composition reframes the plate: the keep text binds the look and the sheets, not the framing
        self.assertTrue(first["instruction"].endswith(colab_jobs.EDIT_COMPOSE_KEEP))
        self.assertNotIn(colab_jobs.EDIT_KEEP, first["instruction"])

    def test_compose_adds_the_crown_negative_to_a_head_change_and_refuses_a_listed_word(self):
        # lesson 15 (14 Dec 2026): "a bald crown" drew a gold king's crown
        got = refsheets.compose(self.root, [shot(1, ["giant-winter"], subject="the Giant bows his bald head")])
        item = got["pass1"]["items"][0]
        self.assertTrue(item["negative"].startswith(refsheets.BASE_NEGATIVE))
        self.assertTrue(item["negative"].endswith("crown, king's crown, tiara"))
        self.assertNotIn("tiara", refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]["items"][0]
                         ["negative"])
        crowned = shot(1, ["giant-winter"], subject="the Giant with a crown of snow")
        with self.assertRaises(refsheets.RefStop) as caught:
            refsheets.compose(self.root, [crowned])
        self.assertIn("lexical_ok", str(caught.exception))
        ok = refsheets.compose(self.root, [{**crowned, "lexical_ok": "snow lying on his head, owner's wording"}])
        self.assertEqual(ok["pass1"]["items"][0]["lexical_ok"], "snow lying on his head, owner's wording")
        self.build_edit(ok["pass1"])   # the builder accepts the reason too

    def test_pass_one_opens_by_naming_the_place_and_the_shot_inside_it(self):
        doc = refsheets.load(self.root)   # a daytime plate: the winter plate's frozen entry under another name
        doc["plates"]["plate-garden-day"] = doc["plates"]["plate-garden-winter"]
        refsheets.path(self.root).write_text(json.dumps(doc), encoding="utf-8")
        day = refsheets.compose(self.root, [shot(1, ["giant-winter"], tod="day")])["pass1"]["items"][0]["instruction"]
        self.assertTrue(day.startswith("Picture 1 is the Giant's walled garden; this shot is inside it, by plain "
                                       "bright daylight. The Giant stands by the wall"), day)
        self.assertNotIn("Compose the shot in this location plate", day)
        spring = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]["items"][0]["instruction"]
        self.assertTrue(spring.startswith("Picture 1 is the Giant's walled garden; this shot is inside it. "), spring)
        self.write_bible({"characters": BIBLE_CHARS})   # no places entry: the plate's own location
        bare = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]["items"][0]["instruction"]
        self.assertTrue(bare.startswith("Picture 1 is the garden; this shot is inside it. "), bare)

    def test_two_sheets_name_each_character_by_visible_traits(self):
        text = refsheets.compose(self.root, [shot(1, ["giant-winter", "child-spring"])])["pass1"]["items"][0][
            "instruction"]
        self.assertIn("Pictures 2 and 3 are the reference sheets of giant and child, in that order: Giant, the tall "
                      "old man of picture 2 with a long grey beard and a plain brown coat; Child, the "
                      "person of picture 3 with short black hair and a red frock.", text)
        self.assertLessEqual(len(text), colab_jobs.MAX_INSTRUCTION)

    def test_two_sheets_without_traits_refuse_naming_the_character_and_field(self):
        self.write_bible({"characters": {"giant": BIBLE_CHARS["giant"], "child": {}}})
        with self.assertRaisesRegex(refsheets.RefStop, r"child has no shot_traits .*characters\.child\.shot_traits"):
            refsheets.compose(self.root, [shot(1, ["giant-winter", "child-spring"])])
        (self.root / "specs" / "world-bible.json").unlink()   # no bible at all refuses the same way
        with self.assertRaisesRegex(refsheets.RefStop, "giant has no shot_traits"):
            refsheets.compose(self.root, [shot(1, ["giant-winter", "child-spring"])])

    def test_one_sheet_uses_traits_when_present_and_builds_without(self):
        with_t = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]["items"][0]["instruction"]
        self.assertIn("Picture 2 is giant's reference sheet: Giant, the tall old man of picture 2 with a long grey beard",
                      with_t)
        self.write_bible({"characters": {}})
        without = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]["items"][0]["instruction"]
        self.assertIn("Picture 2 is giant's reference sheet. Keep each face", without)

    def test_blank_shot_traits_are_missing_traits(self):
        for blank in (".", "...", " . ", "  ...  ", ". .", ",", ""):   # no letter or digit: no trait
            with self.subTest(blank=blank):
                self.write_bible({"characters": {"giant": {"shot_traits": blank}, "child": BIBLE_CHARS["child"]}})
                with self.assertRaisesRegex(refsheets.RefStop, "giant has no shot_traits"):
                    refsheets.compose(self.root, [shot(1, ["giant-winter", "child-spring"])])
                with self.assertRaisesRegex(refsheets.RefStop, "giant has no shot_traits"):
                    refsheets._sheets_sentence(["anchor-giant-winter", "anchor-child-spring"],
                                               {"characters": {"giant": {"shot_traits": blank},
                                                               "child": BIBLE_CHARS["child"]}})
                one = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]["items"][0]["instruction"]
                self.assertIn("Picture 2 is giant's reference sheet. Keep each face", one)   # optional with one sheet
        self.write_bible({"characters": {"giant": {"shot_traits": " a long grey beard. "},
                                         "child": BIBLE_CHARS["child"]}})
        text = refsheets.compose(self.root, [shot(1, ["giant-winter", "child-spring"])])
        text = text["pass1"]["items"][0]["instruction"]
        self.assertIn("Giant, the person of picture 2 with a long grey beard; Child", text)

    def test_overlong_shot_traits_refuse(self):
        self.write_bible({"characters": {"giant": {"shot_traits": "x" * 121}}})
        with self.assertRaisesRegex(refsheets.RefStop, "shot_traits is 121 characters"):
            refsheets.compose(self.root, [shot(1, ["giant-winter"])])

    def test_third_character_pass_two_keeps_working_with_traits_on_the_placed_two(self):
        got = refsheets.compose(self.root, [shot(3, ["giant-winter", "child-spring", "boy-spring"])])
        self.assertIn("Leave room for boy, who is added next.", got["pass1"]["items"][0]["instruction"])
        self.assertEqual(len(got["pass2"]), 1)

    def test_compose_three_cast_makes_a_second_pass(self):
        got = refsheets.compose(self.root, [shot(3, ["giant-winter", "child-spring", "boy-spring"])])
        item = got["pass1"]["items"][0]
        self.assertEqual(item["refs"], [{"ref": "anchor-giant-winter"}, {"ref": "anchor-child-spring"}])
        self.assertEqual(len(got["pass2"]), 1)
        p2 = got["pass2"][0]
        self.assertEqual((p2["key"], p2["after"], p2["ref"]), (f"{SCENE}-3", f"{SCENE}-3", "anchor-boy-spring"))
        self.assertIn("Add", p2["instruction"])
        with self.assertRaises(ValueError):
            refsheets.compose(self.root, [shot(3, ["giant-winter", "child-spring", "boy-spring", "giant-winter"])])

    def test_second_pass_builds_from_pass_ones_pick(self):
        """Pass 1 builds, imports and is picked though its key has no earlier stills job; pass 2 then builds from
        that pick with the third anchor."""
        got = refsheets.compose(self.root, [shot(3, ["giant-winter", "child-spring", "boy-spring"])])
        r = self.build_edit(got["pass1"])
        dl = self.tmp / "download"
        dl.mkdir()
        outs = {f"{SCENE}-3--c{c}.png": png((c, 9, 9)) for c in (1, 2, 3)}
        for n, d in outs.items():
            (dl / n).write_bytes(d)
        (dl / "manifest.json").write_text(json.dumps({
            "schema": "earnalism.audiovisual-outputs.v1", "job_id": r["job_id"], "kind": "edit",
            "input_zip_sha256": sha(Path(r["inputs_zip"]).read_bytes()), "model": {"repo": colab_jobs.EDIT_REPO},
            "status": "COMPLETE", "packages": {"diffusers": "0.37.0"}, "outputs": {n: sha(d) for n, d in outs.items()}}))
        rec = Record.load(self.root)
        rec.event("cli", "job_target", {"job_id": r["job_id"], "target": "film-01", "kind": "edit"})
        importer.import_job(rec, r, dl, self.ledger, 0.5)
        choices = self.tmp / "choices.json"
        choices.write_text(json.dumps({f"{SCENE}-3": 2}))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = cli.main(["pick", "--root", str(self.root), "--job", r["job_id"], "--choices", str(choices)])
        picks = [a for a in Record.load(self.root).data["artifacts"] if a["kind"] == "stills_pick"]
        self.assertEqual(len(picks), 1, buf.getvalue())
        self.assertEqual(picks[0]["meta"]["choices"][f"{SCENE}-3"]["candidate"], 2)
        self.assertEqual(code, 0, buf.getvalue())
        spec2 = refsheets.second_pass(self.root, got["pass2"], r["job_id"])
        it = spec2["items"][0]
        self.assertEqual((it["key"], it["source"], it["refs"]),
                         (f"{SCENE}-3", {"job": r["job_id"], "file": f"{SCENE}-3--c2.png"},
                          [{"ref": "anchor-boy-spring"}]))
        r2 = self.build_edit(spec2, job_id="edit-ref-2")
        job2, _ = self.job_json(r2)
        self.assertEqual(job2["items"][0]["source_sha256"], sha(outs[f"{SCENE}-3--c2.png"]))
        self.assertTrue(job2["items"][0]["instruction"].endswith(colab_jobs.EDIT_KEEP))   # pass 2 keeps the picture
        with self.assertRaises(ValueError):    # no pick yet for a key: nothing to build from
            refsheets.second_pass(self.root, [dict(got["pass2"][0], after=f"{SCENE}-2", key=f"{SCENE}-2")],
                                  r["job_id"])

    def test_compose_no_cast_is_a_plate_reframe(self):
        got = refsheets.compose(self.root, [shot(1, [], location="garden", tod="winter",
                                                 subject="snow lies on the empty garden")])
        item = got["pass1"]["items"][0]
        self.assertEqual((item["source"], item["refs"]), ({"ref": "plate-garden-winter"}, []))
        self.assertTrue(item["instruction"].startswith("Reframe"))
        self.assertIn("snow lies on the empty garden", item["instruction"])
        self.build_edit(got["pass1"])

    def test_compose_refuses_a_plate_changed_since_freeze(self):
        spec = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]
        (self.root / "sheets" / SHEETS / "plate-garden-spring--c2.png").write_bytes(png((0, 0, 0)))
        with self.assertRaises(ValueError) as caught:
            refsheets.compose(self.root, [shot(1, ["giant-winter"])])
        self.assertIn("plate-garden-spring", str(caught.exception))
        with self.assertRaises(ValueError) as caught:   # the build refuses the spec composed before the change
            self.build_edit(spec)
        self.assertIn("changed", str(caught.exception))
        self.assertEqual(self.ledger._load(), [])

    def test_build_refuses_a_frozen_sha_that_differs_from_the_record(self):
        spec = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]
        refs = self.root / "refs" / "refs.json"
        doc = json.loads(refs.read_text())
        doc["anchors"]["anchor-giant-winter"]["sha256"] = "0" * 64
        refs.write_text(json.dumps(doc))
        with self.assertRaises(ValueError) as caught:
            self.build_edit(spec)
        self.assertIn("frozen", str(caught.exception))

    def test_compose_refuses_unfrozen_names(self):
        with self.assertRaises(ValueError) as caught:
            refsheets.compose(self.root, [shot(1, ["giant-summer"])])
        self.assertIn("anchor-giant-summer", str(caught.exception))
        with self.assertRaises(ValueError) as caught:
            refsheets.compose(self.root, [shot(1, [], tod="night")])
        self.assertIn("plate-garden-night", str(caught.exception))

    def test_reference_edit_key_must_be_a_planned_shot(self):
        spec = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]
        spec["items"][0]["key"] = f"{SCENE}-9"
        with self.assertRaises(ValueError) as caught:
            self.build_edit(spec)
        self.assertIn("shot plan", str(caught.exception))
        spec["items"][0]["key"] = "f01s002-1"   # a scene with no approved paper edit
        with self.assertRaises(ValueError) as caught:
            self.build_edit(spec)
        self.assertIn("f01s002", str(caught.exception))

    def test_a_legacy_title_cannot_use_a_frozen_ref(self):
        spec = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]
        self.record.data["pipeline"] = None
        rec = Record.load(self.root)
        data = json.loads(rec.path.read_text())
        del data["pipeline"]
        rec.path.write_text(json.dumps(data))
        imported(Record.load(self.root), "stills", "stills-film-01-r1", "film-01", {f"{SCENE}-1.png": png((5, 5, 5))})
        with self.assertRaises(ValueError):
            self.build_edit(spec)


    def test_guards_are_per_kind_and_per_shot(self):
        guards = {"hands": {"positive": "both hands rest at the sides", "negative": "extra fingers, sword"},
                  "lettering": {"positive": "every surface is plain", "negative": "text, blood"}}
        got = refsheets.compose(self.root, [shot(1, ["giant-winter"]), shot(2, [], subject="the empty garden"),
                                            shot(3, ["giant-winter", "child-spring", "boy-spring"])], guards=guards)
        one, plate, three = got["pass1"]["items"]
        self.assertTrue(one["instruction"].endswith("Both hands rest at the sides; every surface is plain."))
        # a plate reframe shows no people: its hands guard is not added, its lettering guard is
        self.assertTrue(plate["instruction"].endswith("Every surface is plain."))
        self.assertNotIn("hands rest at the sides", plate["instruction"])
        self.assertNotIn("sword", plate["negative"])
        for item in (one, three, got["pass2"][0]):
            terms = [t.strip() for t in item["negative"].split(",")]
            for t in ("extra fingers", "sword", "text", "blood"):
                self.assertEqual(terms.count(t), 1)
        m = got["guards"]
        self.assertEqual(m["pass1"][f"{SCENE}-1"]["applied"], ["hands", "lettering"])
        self.assertEqual(m["pass1"][f"{SCENE}-2"]["applied"], ["lettering"])
        self.assertEqual(m["pass2"][f"{SCENE}-3"]["dropped"], [])
        self.assertEqual(refsheets.compose(self.root, [shot(1, ["giant-winter"])], candidates=2)
                         ["pass1"]["items"][0]["candidates"], 2)
        # the learned-rules document itself, and guards_for as a function, are taken the same way
        doc = {"schema": "eav.learned-rules/1", "guards": guards}
        self.assertEqual(refsheets.compose(self.root, [shot(1, ["giant-winter"])], guards=doc)["pass1"]["items"][0]
                         ["instruction"], one["instruction"])
        calls = []

        def guards_for(kinds):
            calls.append(list(kinds))
            g = [guards[k] for k in kinds if k in guards]
            return {"positive": "; ".join(x["positive"] for x in g), "negative": ", ".join(x["negative"] for x in g)}
        self.assertEqual(refsheets.compose(self.root, [shot(1, ["giant-winter"])], guards=guards_for)
                         ["pass1"]["items"][0]["instruction"], one["instruction"])
        self.assertTrue(calls and all(len(c) == 1 for c in calls))
        for bad in ({"positive": "one global blob", "negative": ""}, {"hands": {"positive": 3}}, ["hands"]):
            with self.assertRaises(ValueError):
                refsheets.compose(self.root, [shot(1)], guards=bad)

    def test_the_full_learned_guard_set_never_refuses_a_shot(self):
        """Lane L2's real guards (all 15 kinds: a 764-character positive) on a normal two-cast shot: compose keeps the
        guards by priority within the 900-character limit and records the dropped ones; it never refuses."""
        rules = {"schema": "eav.learned-rules/1",
                 "guards": {k: {"positive": p, "negative": n} for k, (p, n) in L2_GUARDS.items()}}
        self.assertEqual(len("; ".join(p for p, _ in L2_GUARDS.values())), 764)
        rows = [shot(1, ["giant-winter", "child-spring"], subject="the Giant lifts the child onto the bare tree "
                     "while snow falls over the wall and the other children watch from the gap in the garden wall",
                     framing="medium two-shot, low angle, the wall and the gap behind them"),
                shot(2, [], subject="snow lies on the empty garden")]
        got = refsheets.compose(self.root, rows, guards=rules)
        two, plate = got["pass1"]["items"]
        m2, mp = got["guards"]["pass1"][f"{SCENE}-1"], got["guards"]["pass1"][f"{SCENE}-2"]
        self.assertLessEqual(len(two["instruction"]), colab_jobs.MAX_INSTRUCTION)
        self.assertGreater(len(two["instruction"]) + len(" ".join(p for p, _ in L2_GUARDS.values())),
                           colab_jobs.MAX_INSTRUCTION)   # the whole set would not have fitted
        self.assertEqual(m2["applied"][:4], ["identity", "hands", "fingers", "blood_violence"])   # most important
        self.assertEqual(refsheets.GUARD_PRIORITY[:4], ("identity", "hands", "fingers", "blood_violence"))
        self.assertIn("blood_violence", mp["applied"])   # a plate keeps it too
        self.assertTrue(m2["dropped"])
        self.assertEqual(sorted(m2["applied"] + m2["dropped"]), sorted(L2_GUARDS))
        self.assertEqual(m2["kinds"], list(refsheets.GUARD_PRIORITY))
        for kind in m2["applied"]:
            self.assertIn(L2_GUARDS[kind][0][1:], two["instruction"])
        for kind in m2["dropped"]:
            self.assertNotIn(L2_GUARDS[kind][0][1:], two["instruction"])
        self.assertFalse(set(mp["kinds"]) & refsheets.PEOPLE_KINDS)   # a plate shows no people kinds
        self.assertLessEqual(len(plate["negative"]), colab_jobs.MAX_INSTRUCTION)
        r = self.build_edit(got["pass1"])   # the guarded spec builds
        self.assertTrue(r["job_id"])
        # only a shot's own text past the limit is refused, and the message says so
        with self.assertRaises(ValueError) as caught:
            refsheets.compose(self.root, [shot(1, ["giant-winter"], subject="x" * 900)], guards=rules)
        self.assertIn("without any guard", str(caught.exception))

    def test_reference_edit_refuses_an_unfrozen_ref(self):
        """A {job, file} ref on a reference-v1 title must be the item's own source: a sheet candidate the owner did
        not pick (or any other recorded image) is not an anchor."""
        spec = refsheets.compose(self.root, [shot(1, ["giant-winter"])])["pass1"]
        spec["items"][0]["refs"] = [{"job": SHEETS, "file": "anchor-giant-winter--c1.png"}]   # the rejected c1
        with self.assertRaises(ValueError) as caught:
            self.build_edit(spec)
        self.assertIn("frozen", str(caught.exception))
        self.assertEqual(self.ledger._load(), [])
        spec["items"][0]["refs"] = [{"ref": "anchor-giant-winter"},
                                    {"job": SHEETS, "file": "plate-garden-spring--c2.png"}]   # its own source
        job, _ = self.job_json(self.build_edit(spec))
        self.assertEqual(job["items"][0]["refs"][1]["sha256"], sha(self.files["plate-garden-spring--c2.png"]))


class FreezeAttestationTests(RefBase):
    def test_freeze_requires_by_and_quote_and_records_them(self):
        pick = {"anchor-giant-winter": self.pick("anchor-giant-winter", 2)}
        for by, quote in ((None, QUOTE), ("", QUOTE), (BY, None), (BY, "  "), (BY, "x" * 2001)):
            with self.assertRaises(ValueError):
                refsheets.freeze(self.root, pick, by, quote)
        self.assertFalse(refsheets.path(self.root).exists())
        refsheets.freeze(self.root, pick, BY, QUOTE)
        entry = refsheets.load(self.root)["anchors"]["anchor-giant-winter"]
        self.assertEqual((entry["by"], entry["quote"]), (BY, QUOTE))
        ev = [e for e in Record.load(self.root).data["events"] if e["stage"] == "refs" and e["result"] == "frozen"]
        self.assertEqual((ev[-1]["detail"]["by"], ev[-1]["detail"]["quote"]), (BY, QUOTE))

    def test_freeze_refuses_a_candidate_without_a_clean_check(self):
        pick = {"anchor-giant-winter": self.pick("anchor-giant-winter", 1)}
        check_report(self.root, SHEETS, self.files, clean=lambda n: n != "anchor-giant-winter--c1.png",
                     reasons=["fail:hands"])
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, pick, BY, QUOTE)
        self.assertIn("not clean", str(caught.exception))
        self.assertIn("fail:hands", str(caught.exception))
        # a report of another picture of the same name (sha256 differs) is no check of this one
        check_report(self.root, SHEETS, {"anchor-giant-winter--c1.png": png((1, 1, 1))})
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, pick, BY, QUOTE)
        self.assertIn("another picture", str(caught.exception))
        check_report(self.root, SHEETS, {"anchor-giant-winter--c2.png": self.files["anchor-giant-winter--c2.png"]})
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, pick, BY, QUOTE)
        self.assertIn("not in the check line report", str(caught.exception))
        (self.root / "review" / f"check-{SHEETS}.json").unlink()
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, pick, BY, QUOTE)
        self.assertIn("no check line report", str(caught.exception))
        self.assertFalse(refsheets.path(self.root).exists())


class StaleCheckReportTests(RefBase):
    def test_a_defect_recorded_after_the_check_report_stops_a_clean_freeze(self):
        # final review, 16 Dec 2026: the stored report still says clean; the review record, read now, does not
        from eav import stillreview
        pick = {"anchor-giant-winter": self.pick("anchor-giant-winter", 2)}
        review = stillreview.load(self.root)
        stillreview.put(review, sha(self.files["anchor-giant-winter--c2.png"]), "anchor-giant-winter--c2", "still",
                        "defect", [{"severity": "high", "kind": "hands", "detail": "six fingers", "source": "review"}],
                        "reviewer two")
        stillreview.save(self.root, review)
        with self.assertRaises(refsheets.RefStop) as caught:
            refsheets.freeze(self.root, pick, BY, QUOTE)
        self.assertIn("after the check line report was written", str(caught.exception))
        self.assertFalse(refsheets.path(self.root).exists())
        review["records"][sha(self.files["anchor-giant-winter--c2.png"])]["defects"] = [
            {"severity": "low", "kind": "hair_edge", "detail": "soft outline", "source": "review"}]
        stillreview.save(self.root, review)                  # a low defect is clean on the check line too
        refsheets.freeze(self.root, pick, BY, QUOTE)
        self.assertIn("anchor-giant-winter", refsheets.load(self.root)["anchors"])


class OwnerSignOffTests(RefBase):
    """Owner, 16 Dec 2026 ("No high defect, you sign off"): a sheet the check line does not call clean is frozen only
    when a reviewer looked at this very picture, recorded no defect above medium, and the owner signs it off by name.
    What the sign-off carries is listed and kept. Nothing else about a freeze changes."""
    NAME, FILE = "anchor-giant-winter", "anchor-giant-winter--c1.png"

    def reviewed(self, defects, verdict="defect", file=None):
        from eav import stillreview
        review = stillreview.load(self.root)
        stillreview.put(review, sha(self.files[file or self.FILE]), "anchor-giant-winter--c1", "still", verdict,
                        defects, "reviewer one")
        stillreview.save(self.root, review)

    def not_clean(self, *reasons):
        check_report(self.root, SHEETS, self.files, clean=lambda n: n != self.FILE, reasons=list(reasons))

    def freeze(self, signoff=(NAME,), **picks):
        return refsheets.freeze(self.root, picks or {self.NAME: self.pick(self.NAME, 1)}, BY, QUOTE, signoff=signoff)

    def medium(self, kind="costume"):
        return {"severity": "medium", "kind": kind, "detail": "the shawl is grey, canon says brown", "source": "review"}

    def test_a_reviewed_sheet_with_medium_defects_is_frozen_on_the_sign_off_and_they_are_kept(self):
        self.reviewed([self.medium(), {"severity": "low", "kind": "hair_edge", "detail": "soft hair outline",
                                       "source": "review"}])
        self.not_clean("review:medium:costume", "fail:extra_figure", "unreviewed:hands")
        with self.assertRaises(refsheets.RefStop) as caught:      # not named for sign-off: the old rule
            self.freeze(signoff=())
        self.assertIn("not clean", str(caught.exception))
        self.assertIn("--signoff", str(caught.exception))
        self.assertFalse(refsheets.path(self.root).exists())
        self.freeze()
        entry = refsheets.load(self.root)["anchors"][self.NAME]
        self.assertEqual([(d["severity"], d["kind"]) for d in entry["signed_off"]["defects"]],
                         [("medium", "costume"), ("low", "hair_edge")])
        self.assertEqual(entry["signed_off"]["machine"], ["fail:extra_figure", "unreviewed:hands"])
        self.assertEqual(entry["signed_off"]["reviewer"], "reviewer one")
        self.assertEqual((entry["by"], entry["quote"]), (BY, QUOTE))
        ev = [e for e in Record.load(self.root).data["events"] if e["stage"] == "refs" and e["result"] == "frozen"]
        self.assertEqual(list(ev[-1]["detail"]["signed_off"]), [self.NAME])

    def test_a_high_critical_or_unknown_severity_is_never_signed_off(self):
        for severity in ("high", "critical", "severe", None):
            with self.subTest(severity=severity):
                from eav import stillreview
                review = stillreview.load(self.root)   # written by hand: put() refuses an unknown severity itself
                review["records"][sha(self.files[self.FILE])] = {
                    "key": "k", "kind": "still", "verdict": "defect", "reviewer": "reviewer one",
                    "defects": [self.medium(), {"severity": severity, "kind": "hands", "detail": "six fingers"}]}
                stillreview.save(self.root, review)
                self.not_clean("review:medium:costume", f"review:{severity}:hands")
                with self.assertRaises(refsheets.RefStop) as caught:
                    self.freeze()
                self.assertIn("medium and low defects only", str(caught.exception))
                self.assertFalse(refsheets.path(self.root).exists())

    def test_a_picture_nobody_reviewed_is_never_signed_off(self):
        self.not_clean("unreviewed:review", "review:extra_figure")
        with self.assertRaises(refsheets.RefStop) as caught:
            self.freeze()
        self.assertIn("was not reviewed", str(caught.exception))
        # a review of another picture of the same name is no review of this one
        self.reviewed([self.medium()], file="anchor-giant-winter--c2.png")
        with self.assertRaises(refsheets.RefStop) as caught:
            self.freeze()
        self.assertIn("was not reviewed", str(caught.exception))
        self.assertFalse(refsheets.path(self.root).exists())

    def test_a_check_report_older_than_the_review_is_run_again_first(self):
        self.reviewed([self.medium()])
        for stale in ("unreviewed:review", "review:extra_figure", "review:high:hands", "something else"):
            with self.subTest(stale=stale):
                self.not_clean("review:medium:costume", stale)
                with self.assertRaises(refsheets.RefStop) as caught:
                    self.freeze()
                self.assertIn("check-candidates", str(caught.exception))
        self.not_clean()                                    # not clean, and nothing says why: fail closed
        self.reviewed([], verdict="clean")
        with self.assertRaises(refsheets.RefStop) as caught:
            self.freeze()
        self.assertIn("says why", str(caught.exception))
        self.assertFalse(refsheets.path(self.root).exists())

    def test_the_mask_and_heal_rows_take_no_sign_off(self):
        self.reviewed([self.medium()])
        for row in ("fail:fix_outside", "unreviewed:fix_outside", "fail:heal_ground"):
            with self.subTest(row=row):
                self.not_clean("review:medium:costume", row)
                with self.assertRaises(refsheets.RefStop) as caught:
                    self.freeze()
                self.assertIn("take no sign-off", str(caught.exception))
        self.assertFalse(refsheets.path(self.root).exists())

    def test_a_sign_off_is_of_a_pick_by_name_and_a_clean_pick_carries_nothing(self):
        with self.assertRaises(refsheets.RefStop) as caught:
            self.freeze(signoff=("anchor-child-spring",))
        self.assertIn("which the picks do not hold", str(caught.exception))
        self.freeze()                                       # c1 is clean in RefBase's report
        self.assertNotIn("signed_off", refsheets.load(self.root)["anchors"][self.NAME])
        # one name signed off, the other pick of the same call still needs a clean candidate
        self.reviewed([self.medium()], file="anchor-child-spring--c1.png")
        check_report(self.root, SHEETS, self.files, clean=lambda n: n == self.FILE, reasons=["review:medium:costume"])
        with self.assertRaises(refsheets.RefStop):
            refsheets.freeze(self.root, {"anchor-child-spring": self.pick("anchor-child-spring", 1),
                                         "plate-garden-spring": self.pick("plate-garden-spring", 2)},
                             BY, QUOTE, signoff=("anchor-child-spring",))
        self.assertNotIn("anchor-child-spring", refsheets.load(self.root)["anchors"])

    def test_the_command_lists_what_the_sign_off_carries(self):
        self.reviewed([self.medium()])
        self.not_clean("review:medium:costume", "fail:lettering")
        picks = self.tmp / "picks.json"
        picks.write_text(json.dumps({self.NAME: self.pick(self.NAME, 1)}))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(["refpipe-freeze", "--root", str(self.root), "--picks", str(picks), "--by", BY,
                             "--quote", QUOTE])
        self.assertEqual(code, 2, out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(["refpipe-freeze", "--root", str(self.root), "--picks", str(picks), "--by", BY,
                             "--quote", QUOTE, "--signoff", self.NAME])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("frozen on the owner's sign-off, reviewed by reviewer one", out.getvalue())
        self.assertIn("medium costume: the shawl is grey", out.getvalue())
        self.assertIn("check line fail:lettering", out.getvalue())


class BatchTests(unittest.TestCase):
    def test_batches_never_split_a_scene(self):
        items = [{"key": f"f01s{s:03d}-{n}"} for s, size in enumerate([12, 30, 25, 8, 40, 70, 3], 1)
                 for n in range(1, size + 1)]
        got = refsheets.batches(items)
        self.assertEqual(sum(len(b) for b in got), len(items))
        self.assertEqual([i for b in got for i in b], items)   # order kept
        scenes = [{i["key"].rsplit("-", 1)[0] for i in b} for b in got]
        for a in range(len(scenes)):
            for b in range(a + 1, len(scenes)):
                self.assertFalse(scenes[a] & scenes[b], "a scene was split across batches")
        for b in got:   # at most 60, unless one scene alone is bigger (never split)
            self.assertTrue(len(b) <= 60 or len({i["key"].rsplit("-", 1)[0] for i in b}) == 1)
        self.assertEqual([len(b) for b in got], [42, 33, 40, 70, 3])
        with self.assertRaises(ValueError):
            refsheets.batches(items, lo=50, hi=40)

    def test_batches_take_edit_items_and_shots_alike(self):
        self.assertEqual(refsheets.batches([]), [])
        self.assertEqual(refsheets.batches([{"key": "f01s001-1", "scene": "a"}, {"key": "f01s002-1", "scene": "a"}]),
                         [[{"key": "f01s001-1", "scene": "a"}, {"key": "f01s002-1", "scene": "a"}]])


class LegacyTests(unittest.TestCase):
    def test_legacy_edit_items_unchanged(self):
        """tests/test_edit.py's legacy fixture builds byte-identically to HEAD before reference-v1."""
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        d = Path(t.name)
        from tests import test_edit as te
        rec = Record.create(d / "rec", "bicharak", {"x": 1})
        out = d / "rec" / "jobs"
        out.mkdir()
        te.imported(rec, "stills", te.BASE_JOB, "film-01", {"f01s007-4.png": te.png((1, 2, 3)),
                                                            "f01s008-1.png": te.png((4, 5, 6))})
        te.imported(rec, "stills", te.CAND_JOB, "film-01", {te.SOURCE_FILE: te.png(),
                                                            "f01s007-4--c1.png": te.png((9, 9, 9))})
        r = colab_jobs.build_job("edit", rec, {"target": "film-01", "job_id": "edit-golden-1", "items": [te.item()]},
                                 Ledger(d / "ledger.json"), te.RATES, out, month="2026-11")
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            jj = z.read("job.json")
        self.assertEqual({"job_json": sha(jj), "inputs_zip": sha(Path(r["inputs_zip"]).read_bytes()),
                          "notebook": sha(Path(r["notebook"]).read_bytes())}, LEGACY_GOLDEN)


class CliTests(unittest.TestCase):
    def test_cli_refpipe_registers_commands(self):
        p = cli._parser()
        args = p.parse_args(["refpipe-compose", "--root", "x"])
        self.assertEqual((args.command, args.root), ("refpipe-compose", "x"))
        for name in ("refpipe-sheets-spec", "refpipe-freeze", "refpipe-compose", "refpipe-batches",
                     "preflight-spend"):
            self.assertIn(name, cli.COMMANDS)
            self.assertEqual(p.parse_args([name, "--root", "x"]).command, name)

    def test_register_refuses_a_taken_name(self):
        from eav import cli_refpipe
        with self.assertRaises(ValueError):
            cli_refpipe.register(lambda name, **kw: None, {"refpipe-freeze": object()})


class CliRunTests(RefBase):
    def run_cli(self, *argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = cli.main([str(a) for a in argv])
        return code, buf.getvalue()

    def test_cli_freeze_compose_and_batches(self):
        picks = self.tmp / "picks.json"
        picks.write_text(json.dumps({"anchor-giant-winter": self.pick("anchor-giant-winter", 2),
                                     "plate-garden-spring": self.pick("plate-garden-spring", 2)}))
        code, out = self.run_cli("refpipe-freeze", "--root", self.root, "--picks", picks)
        self.assertEqual(code, 2, out)   # no --by and --quote: nothing frozen
        self.assertIn("--quote", out)
        self.assertFalse((self.root / "refs" / "refs.json").exists())
        code, out = self.run_cli("refpipe-freeze", "--root", self.root, "--picks", picks, "--by", BY,
                                 "--quote", QUOTE)
        self.assertEqual(code, 0, out)
        self.assertTrue((self.root / "refs" / "refs.json").is_file(), out)
        shots = self.tmp / "shots.json"
        shots.write_text(json.dumps([shot(1, ["giant-winter"]), shot(2)]))
        dest = self.tmp / "composed.json"
        self.run_cli("refpipe-compose", "--root", self.root, "--shots", shots, "--out", dest)
        composed = json.loads(dest.read_text())
        self.assertEqual(composed["schema"], "eav.refpipe-compose/1")
        self.assertEqual([i["key"] for i in composed["pass1"]["items"]], [f"{SCENE}-1", f"{SCENE}-2"])
        bdest = self.tmp / "batches.json"
        self.run_cli("refpipe-batches", "--root", self.root, "--items", dest, "--out", bdest)
        self.assertEqual(json.loads(bdest.read_text())["batches"][0][0]["key"], f"{SCENE}-1")
        code, out = self.run_cli("refpipe-compose", "--root", self.root)
        self.assertEqual(code, 2, out)
        self.assertIn("--shots", out)

    def test_cli_sheets_spec(self):
        entries = self.tmp / "sheets-in.json"
        entries.write_text(json.dumps({"anchors": [{"name": "giant", "state": "winter", "prompt": "The Giant.",
                                                    "seed": 1}],
                                       "plates": [{"location": "garden", "tod": "spring", "prompt": "The garden.",
                                                   "seed": 2}]}))
        dest = self.tmp / "sheets.json"
        self.run_cli("refpipe-sheets-spec", "--root", self.root, "--input", entries, "--out", dest)
        spec = json.loads(dest.read_text())
        self.assertEqual(spec["target"], "refs")
        self.assertEqual(spec["min_vram_gib"], 70)
        self.assertEqual([(i["key"], i["candidates"]) for i in spec["items"]],
                         [("anchor-giant-winter", 3), ("plate-garden-spring", 3)])
        r = colab_jobs.build_job("sheets", Record.load(self.root), {**spec, "job_id": "sheets-cli-1"}, self.ledger,
                                 {**RATES, "film_clips": {"units_per_hour_a100": 9.0},
                                  "sheets": {**RATES["sheets"], "steps": 50}}, self.out, month="2026-12")
        self.assertEqual(r["job_id"], "sheets-cli-1")


if __name__ == "__main__":
    unittest.main()
