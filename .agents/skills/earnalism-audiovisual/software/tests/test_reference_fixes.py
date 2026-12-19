"""Reference fixes (owner 15 Dec 2026; docs/superpowers/specs/2026-12-15-eav-reference-fixes-design.md): a near-miss
sheet or plate candidate of a reference-v1 title is fixed in its marked regions only. Plates: `touchup --refs` with
`heal` ops (retouch's harmonic + ring-texture fill, $0). Anchors: `job edit --refs` items with a "mask" (masked Qwen
inpaint, the source pasted back outside the grown, feathered boxes). A clean fix candidate is frozen like a sheet's."""
import contextlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from eav import cli, colab_jobs, importcheck, refpolicy, refsheets, retouch, touchup
from eav.budget import Ledger
from eav.record import Record
from tests.test_refsheets import BY, QUOTE, RATES, check_report, sha


def BF16(target) -> dict:
    """The spec key a reference fix needs (bf16 only, 15 Dec 2026); nothing for any other target."""
    return {"min_vram_gib": colab_jobs.EDIT_BF16_FROM_GIB} if target == "refs" else {}

SHEETS = "sheets-giant-1"


def textured(size=(240, 160), seed=3) -> np.ndarray:
    """A plain wall with grain and a dark object on it (the object a heal removes)."""
    rng = np.random.default_rng(seed)
    w, h = size
    img = np.clip(rng.normal(180, 6, (h, w, 3)), 0, 255).astype(np.uint8)
    img[40:60, 70:90] = (30, 20, 10)
    return img


def png_of(arr) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return buf.getvalue()


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


class FillMaskTests(unittest.TestCase):
    def test_retouch_output_is_fill_mask_over_the_region_mask(self):
        img = textured()
        region = retouch.parse_region("68,38,24,24:rect")
        want, method = retouch.retouch(Image.fromarray(img), [region], seed=7)
        mask = retouch.region_mask(region, (240, 160), img)
        got, method2 = retouch.fill_mask(img, mask, 7)
        self.assertEqual(np.asarray(want).tobytes(), got.tobytes())
        self.assertEqual(list(method), list(method2)[:11] + ["mode"] + list(method2)[11:])   # key order kept
        self.assertEqual({k: v for k, v in method.items() if k != "mode"}, method2)
        with self.assertRaises(ValueError):
            retouch.fill_mask(img, np.zeros((160, 240), bool), 7)


class HealOpTests(unittest.TestCase):
    BOX = [66, 36, 94, 64]

    def test_heal_removes_the_object_deterministically_and_only_inside_its_box(self):
        img = textured()
        a, mask = touchup.apply(img, [{"op": "heal", "box": self.BOX}])
        b, _ = touchup.apply(img, [{"op": "heal", "box": self.BOX}])
        self.assertEqual(a.tobytes(), b.tobytes())
        x0, y0, x1, y1 = self.BOX
        outside = np.ones(img.shape[:2], bool)
        outside[y0:y1, x0:x1] = False
        self.assertTrue((a[outside] == img[outside]).all())
        self.assertGreater(float(a[45:55, 75:85].mean()), 150)   # the dark object is gone: the wall's tone
        self.assertEqual(int(mask[50, 80]), 255)

    def test_heal_keys_and_limits(self):
        img = textured()
        with self.assertRaises(ValueError) as caught:   # no op-specific keys
            touchup.apply(img, [{"op": "heal", "box": self.BOX, "radius": 5}])
        self.assertIn("unknown field", str(caught.exception))
        big = [0, 0, 130, 10]   # 1300 px of 38400: 3.39% > 3%
        with self.assertRaises(ValueError) as caught:
            touchup.apply(img, [{"op": "heal", "box": big}])
        self.assertIn("3%", str(caught.exception))
        self.assertIn("3.39%", str(caught.exception))
        img[40:60, 70:90] = img[100:120, 70:90]   # the bare wall: these boxes test the size limits, and a heal beside
        # (or across) the object is refused for its ground before the limits are reached (tests/test_fix_safety.py)
        four = [[0, 0, 100, 10], [0, 20, 100, 30], [0, 40, 100, 50]]   # 2.6% each, 7.8% together
        with self.assertRaises(ValueError) as caught:
            touchup.apply(img, [{"op": "heal", "box": b} for b in four])
        self.assertIn("6%", str(caught.exception))
        out, _ = touchup.apply(img, [{"op": "heal", "box": b} for b in four[:2]])   # 5.2%: allowed
        self.assertEqual(out.shape, img.shape)


class RefsBase(unittest.TestCase):
    """A reference-v1 title with an imported sheets job (its candidates on disk and recorded, as `import` files them)."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        rec = Record.create(self.tmp / "rec", "giant", {"x": 1})
        rec.data["pipeline"] = refpolicy.PIPELINE
        rec._save()
        self.root = rec.root
        self.plate = textured()
        self.files = {"plate-garden-spring--c2.png": png_of(self.plate),
                      "anchor-giant-winter--c1.png": png_of(textured(seed=5)),
                      "anchor-child-spring--c1.png": png_of(textured(seed=6))}
        self.job(SHEETS, "sheets", "refs", self.files)

    def job(self, job_id, kind, target, files, model=None):
        """An imported job exactly as `_jobs` and `_imported_images` see one (a colab_job row, target, artifacts). An
        edit job's inputs.zip is a real one, of whole-image items (no mask): the freeze reads it (refsheets._mask_holds).
        `model` is the run manifest's model block as the importer copies it onto every candidate (none by default: a
        reference edit without a recorded bf16 run is never frozen, refsheets._full_precision)."""
        rec = Record.load(self.root)
        job_dir = self.root / "jobs" / job_id
        job_dir.mkdir(parents=True)
        for name in ("inputs.zip", "build-manifest.json", "nb.ipynb"):
            (job_dir / name).write_text("{}")
        if kind == "edit":
            with zipfile.ZipFile(job_dir / "inputs.zip", "w") as z:
                z.writestr("job.json", json.dumps({"items": [{"key": Path(n).stem, "source": f"sources/{n}", "refs": []}
                                                             for n in files]}))
                for n, data in files.items():
                    z.writestr(f"sources/{n}", data)
        rec.add_artifact("colab_job", job_dir / "nb.ipynb", {
            "job_id": job_id, "job_kind": kind, "forecast_units": 0.0, "month": "2026-12",
            "inputs_zip": f"jobs/{job_id}/inputs.zip", "manifest": f"jobs/{job_id}/build-manifest.json"})
        rec.event("cli", "job_target", {"job_id": job_id, "target": target, "kind": kind})
        folder = self.root / kind / job_id
        folder.mkdir(parents=True)
        for name, data in files.items():
            (folder / name).write_bytes(data)
            rec.add_artifact(kind, folder / name, {"job_id": job_id, "job_kind": kind,
                                                   **({"model": dict(model)} if model else {})})
        rec.event("import", "accepted", {"job_id": job_id, "kind": kind})

    def spec(self, items, name="fix.json", **extra):
        p = self.tmp / name
        p.write_text(json.dumps({"items": items, **extra}), encoding="utf-8")
        return p

    def heal(self, key="plate-garden-spring", job=SHEETS, file="plate-garden-spring--c2.png"):
        return {"key": key, "source": {"job": job, "file": file}, "ops": [{"op": "heal", "box": [66, 36, 94, 64]}]}

    def touch(self, items, job_id="touchup-refs-1", **extra):
        return run("touchup", "--root", self.root, "--refs", "--spec", self.spec(items, **extra), "--job-id", job_id)


class TouchupRefsTests(RefsBase):
    def test_touchup_refs_heals_a_plate_and_files_a_refs_job(self):
        code, out = self.touch([self.heal()])
        self.assertEqual(code, 0, out)
        self.assertIn("check-candidates", out)
        self.assertIn("refpipe-freeze", out)
        folder = self.root / "touchup" / "touchup-refs-1"
        self.assertEqual(sorted(p.name for p in folder.iterdir()),
                         ["plate-garden-spring--c1.png", "plate-garden-spring--mask.png"])
        got = np.asarray(Image.open(folder / "plate-garden-spring--c1.png"))
        outside = np.ones(got.shape[:2], bool)
        outside[36:64, 66:94] = False
        self.assertTrue((got[outside] == self.plate[outside]).all())
        rec = Record.load(self.root)
        job = next(j for j in cli._jobs(rec) if j["job_id"] == "touchup-refs-1")
        self.assertEqual((job["kind"], job["target"], job["imported"]), ("touchup", "refs", True))
        ev = [e for e in rec.data["events"] if e["result"] == "job_target"][-1]
        self.assertEqual((ev["detail"]["target"], ev["detail"]["kind"]), ("refs", "touchup"))
        manifest = json.loads((self.root / "jobs" / "touchup-refs-1" / "touchup-manifest.json").read_text())
        self.assertEqual(manifest["target"], "refs")
        self.assertEqual(manifest["items"][0]["source"], f"sheets/{SHEETS}/plate-garden-spring--c2.png")
        self.assertIsNone(manifest["items"][0]["licence"])   # the test sheets carry no model repo
        # a sequenced fix starts from the touchup's own candidate
        code, out = self.touch([self.heal(job="touchup-refs-1", file="plate-garden-spring--c1.png")],
                               job_id="touchup-refs-2")
        self.assertEqual(code, 0, out)

    def test_touchup_refs_refusals(self):
        cases = (([dict(self.heal(), key="f01s001-1")], "neither an anchor"),
                 ([dict(self.heal(), key="anchor-giant-winter")], "another sheet's or plate's file"),
                 ([self.heal(file="plate-garden-spring--c9.png")], "not a recorded candidate"),
                 ([self.heal(job="sheets-nope")], "not an imported sheets, edit or touchup job"),
                 ([dict(self.heal(), crop={"box": [0, 0, 90, 160], "size": [90, 160]})], "crop"))
        for items, words in cases:
            with self.subTest(words=words):
                code, out = self.touch(items, job_id="touchup-refs-x")
                self.assertEqual(code, 2, out)
                self.assertIn(words, out)
        code, out = self.touch([self.heal()], job_id="touchup-refs-x", scene="f01s001")
        self.assertEqual(code, 2, out)
        self.assertIn("binds no scene", out)
        self.job("stills-film-1", "stills", "film-01", {"plate-garden-spring--c1.png": png_of(self.plate)})
        code, out = self.touch([self.heal(job="stills-film-1", file="plate-garden-spring--c1.png")],
                               job_id="touchup-refs-x")
        self.assertEqual(code, 2, out)   # a film job's picture is no reference source
        (self.root / "sheets" / SHEETS / "plate-garden-spring--c2.png").write_bytes(png_of(textured(seed=9)))
        code, out = self.touch([self.heal()], job_id="touchup-refs-x")
        self.assertEqual(code, 2, out)
        self.assertIn("changed since import", out)
        self.assertFalse((self.root / "touchup" / "touchup-refs-x").exists())

    def test_film_and_refs_are_exclusive(self):
        with self.assertRaises(SystemExit):
            run("touchup", "--root", self.root, "--film", 1, "--refs", "--spec", self.spec([self.heal()]),
                "--job-id", "t-1")
        with self.assertRaises(SystemExit):
            run("touchup", "--root", self.root, "--spec", self.spec([self.heal()]), "--job-id", "t-1")


class EditRefsTests(RefsBase):
    def setUp(self):
        super().setUp()
        self.ledger = Ledger(self.tmp / "ledger.json")

    def item(self, key="anchor-giant-winter", file="anchor-giant-winter--c1.png", **over):
        base = {"key": key, "source": {"job": SHEETS, "file": file}, "instruction": "Remove his moustache",
                "negative": "moustache", "seed": 3, "candidates": 2,
                "mask": {"boxes": [[60, 30, 100, 70]], "grow": 4, "feather": 3}}
        base.update(over)
        return base

    def build(self, *items, target="refs", job_id="edit-refs-1"):
        return colab_jobs.build_job("edit", Record.load(self.root), {"target": target, "job_id": job_id,
                                                                    **BF16(target), "items": list(items)},
                                    self.ledger, RATES, self.root / "jobs", month="2026-12")

    def refused(self, *items, words=(), target="refs"):
        with self.assertRaises(ValueError) as caught:
            colab_jobs._edit_items(Record.load(self.root), {"target": target, **BF16(target), "items": list(items)})
        for w in words:
            self.assertIn(w, str(caught.exception))

    def test_an_anchor_with_a_sheets_source_builds_a_masked_refs_edit(self):
        r = self.build(self.item())
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            job = json.loads(z.read("job.json"))
        self.assertEqual(job["target"], "refs")
        self.assertEqual([i["key"] for i in job["items"]], ["anchor-giant-winter--c1", "anchor-giant-winter--c2"])
        self.assertEqual(job["items"][0]["mask"], {"boxes": [[60, 30, 100, 70]], "grow": 4, "feather": 3,
                                                   "strength": colab_jobs.EDIT_MASK_STRENGTH})
        self.assertTrue(job["items"][0]["instruction"].endswith(colab_jobs.EDIT_KEEP))
        cells = [c for c in json.loads(Path(r["notebook"]).read_text())["cells"]]
        gen = next("".join(c["source"]) for c in cells if "decode_f32" in "".join(c["source"]))
        self.assertIn('if any(i.get("canvas") or i.get("mask") for i in JOB["items"]):', gen)
        self.assertIn('masked_paste(fit_back(out, src.size), src, mask_spec["boxes"]', gen)
        self.assertIn('MODEL_INFO["mask_items"] = MASK_ITEMS', gen)
        # a frozen anchor may be a ref of the fix, as for a composed shot
        check_report(self.root, SHEETS, self.files)
        refsheets.freeze(self.root, {"anchor-child-spring": {"job": SHEETS, "file": "anchor-child-spring--c1.png"}},
                         BY, QUOTE)
        r = self.build(self.item(refs=[{"ref": "anchor-child-spring"}]), job_id="edit-refs-2")
        with zipfile.ZipFile(r["inputs_zip"]) as z:
            self.assertEqual(json.loads(z.read("job.json"))["items"][0]["refs"][0]["ref"], "anchor-child-spring")

    def test_refs_keys_sources_and_targets_are_checked(self):
        self.refused(self.item(key="f01s001-1"), words=("neither an anchor",))   # a film key under refs
        self.refused(self.item(file="anchor-child-spring--c1.png"), words=("another still's file",))
        self.refused(self.item(source={"ref": "anchor-giant-winter"}), words=("never edited",))
        self.job("stills-film-1", "stills", "film-01", {"anchor-giant-winter--c1.png": png_of(self.plate)})
        self.refused(self.item(source={"job": "stills-film-1", "file": "anchor-giant-winter--c1.png"}),
                     words=("sheets, edit, touchup",))
        # a refs name under a film target is not a planned shot of the film
        self.refused(self.item(), target="film-01", words=("anchor-giant-winter",))

    def test_mask_is_validated(self):
        def bad(mask, *words, **over):
            with self.subTest(mask=mask):
                self.refused(self.item(mask=mask, **over), words=words)
        bad({"boxes": [[0, 0, 241, 10]]}, "not inside the 240x160")
        bad({"boxes": [[10, 10, 5, 20]]}, "not inside")
        bad({"boxes": []}, "1 to 12")
        bad({"boxes": [[0, 0, 4, 4]] * 13}, "1 to 12")
        bad({"boxes": [[0, 0, 4, 4.0]]}, "integers")
        bad({"boxes": [[0, 0, 120, 81]], "grow": 0}, "25%")   # 25.3%
        bad({"boxes": [[0, 0, 110, 80]], "grow": 8}, "25%")   # 22.9% as drawn, 27.0% grown
        bad({"boxes": [[0, 0, 4, 4]], "grow": 65}, "grow must be 0-64")
        bad({"boxes": [[0, 0, 4, 4]], "feather": 49}, "feather must be 0-48")
        bad({"boxes": [[0, 0, 4, 4]], "radius": 3}, "mask must be")
        bad({"boxes": [[0, 0, 4, 4]]}, "do not go together", canvas={"width": 720, "height": 1280, "mode": "outpaint"})
        items, _ = colab_jobs._edit_items(Record.load(self.root), {"target": "refs", **BF16("refs"), "items": [
            self.item(mask={"boxes": [[0, 0, 120, 80], [100, 0, 120, 80]], "grow": 0})]})   # exactly 25%
        self.assertEqual(items[0]["mask"]["feather"], colab_jobs.EDIT_MASK_FEATHER[2])

    def test_job_refs_goes_with_edit_only(self):
        rates = self.tmp / "rates.json"
        rates.write_text(json.dumps(RATES))
        code, out = run("job", "stills", "--root", self.root, "--rates", rates, "--refs", "--spec", rates)
        self.assertEqual(code, 2, out)
        self.assertIn("--refs builds an edit job", out)
        with self.assertRaises(SystemExit):
            run("job", "edit", "--root", self.root, "--rates", rates, "--refs", "--film", 1)


class MaskedPasteTests(unittest.TestCase):
    def setUp(self):
        self.ns = colab_jobs.edit_cell_helpers()
        rng = np.random.default_rng(1)
        self.src = Image.fromarray(rng.integers(0, 255, (60, 80, 3), dtype=np.uint8))
        self.gen = Image.new("RGB", (80, 60), (255, 0, 0))

    def test_outside_pixels_are_the_source_and_the_ramp_is_linear(self):
        boxes, grow, feather = [[30, 20, 40, 30]], 2, 4
        out = np.asarray(self.ns["masked_paste"](self.gen, self.src, boxes, grow, feather)).astype(int)
        src = np.asarray(self.src).astype(int)
        alpha = self.ns["mask_alpha"]((80, 60), boxes, grow, feather)
        self.assertTrue((out[alpha == 0] == src[alpha == 0]).all())
        self.assertTrue((out[18:32, 28:42] == (255, 0, 0)).all())   # the grown box is the model's
        # the ramp: 1 - d / (feather + 1) for d = 1..feather px outside the grown box (row 25, x = 42..45)
        self.assertEqual([round(float(alpha[25, x]), 3) for x in range(41, 47)], [1.0, 0.8, 0.6, 0.4, 0.2, 0.0])
        mid = out[25, 43]
        self.assertEqual(int(mid[0]), int(np.rint(0.6 * 255 + 0.4 * src[25, 43, 0])))
        self.assertEqual(alpha[25, 47], 0.0)
        self.assertGreater(self.ns["changed_share"](Image.fromarray(out.astype(np.uint8)), self.src), 0)

    def test_repaint_mask_and_size_check(self):
        m = np.asarray(self.ns["box_repaint_mask"]((80, 60), [[30, 20, 40, 30]], 2))
        self.assertEqual((m == 255).sum(), 14 * 14)
        self.assertEqual(m[17, 30], 0)
        with self.assertRaises(RuntimeError):
            self.ns["masked_paste"](self.gen.resize((81, 60)), self.src, [[0, 0, 4, 4]], 0, 0)

    def test_import_check_flags_a_change_outside_the_mask(self):
        mask = {"boxes": [[30, 20, 40, 30]], "grow": 2, "feather": 4}
        good = self.ns["masked_paste"](self.gen, self.src, mask["boxes"], 2, 4)
        held = importcheck.mask_outside(good, self.src, mask)   # the row also names the mask (tests/test_fix_safety.py)
        self.assertEqual({k: held[k] for k in ("verdict", "max_diff", "pixels")},
                         {"verdict": "pass", "max_diff": 0, "pixels": 0})
        bad = np.asarray(good).copy()
        bad[0, 0] = (bad[0, 0].astype(int) + 9) % 256
        got = importcheck.mask_outside(Image.fromarray(bad), self.src, mask)
        self.assertEqual((got["verdict"], got["pixels"]), ("fail", 1))
        self.assertEqual(importcheck.mask_outside(good.resize((40, 30)), self.src, mask)["verdict"], "fail")


class FreezeFixTests(RefsBase):
    def test_freeze_takes_a_clean_refs_touchup_or_edit_candidate(self):
        code, out = TouchupRefsTests.touch(self, [self.heal()])
        self.assertEqual(code, 0, out)
        cand = self.root / "touchup" / "touchup-refs-1" / "plate-garden-spring--c1.png"
        check_report(self.root, "touchup-refs-1", {cand.name: cand.read_bytes()})
        refsheets.freeze(self.root, {"plate-garden-spring": {"job": "touchup-refs-1", "file": cand.name}}, BY, QUOTE)
        self.assertEqual(refsheets.load(self.root)["plates"]["plate-garden-spring"]["sha256"], sha(cand.read_bytes()))
        fixed = {"anchor-giant-winter--c2.png": png_of(textured(seed=11))}
        self.job("edit-refs-1", "edit", "refs", fixed, model={"transformer_precision": "bf16"})
        check_report(self.root, "edit-refs-1", fixed)
        refsheets.freeze(self.root, {"anchor-giant-winter": {"job": "edit-refs-1",
                                                             "file": "anchor-giant-winter--c2.png"}}, BY, QUOTE)
        self.assertEqual(refsheets.load(self.root)["anchors"]["anchor-giant-winter"]["job"], "edit-refs-1")

    def test_freeze_refuses_a_film_edit_and_an_unclean_fix(self):
        film = {"anchor-child-spring--c2.png": png_of(textured(seed=12))}
        self.job("edit-film-1", "edit", "film-01", film)
        check_report(self.root, "edit-film-1", film)
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, {"anchor-child-spring": {"job": "edit-film-1",
                                                                 "file": "anchor-child-spring--c2.png"}}, BY, QUOTE)
        self.assertIn("sheets jobs and from touchup or edit jobs of refs", str(caught.exception))
        fixed = {"anchor-child-spring--c3.png": png_of(textured(seed=13))}
        self.job("edit-refs-2", "edit", "refs", fixed)
        check_report(self.root, "edit-refs-2", fixed, clean=False, reasons=["identity"])
        with self.assertRaises(ValueError) as caught:
            refsheets.freeze(self.root, {"anchor-child-spring": {"job": "edit-refs-2",
                                                                 "file": "anchor-child-spring--c3.png"}}, BY, QUOTE)
        self.assertIn("not clean", str(caught.exception))
        self.assertFalse(refsheets.path(self.root).exists())


if __name__ == "__main__":
    unittest.main()
