"""The safety of a local fix (review of 15 Dec 2026; docs/superpowers/specs/2026-12-15-eav-reference-fixes-review.md).

Three rules, each tested where it is enforced:

  eligibility   a heal (harmonic fill) is drawn only on flat, evenly lit, low-texture ground; anything else is refused
                before a pixel is drawn, recorded once, and routed to a masked edit (patchgate, touchup, the check line)
  preservation  a masked edit equals its source outside its mask, exactly, in every channel, as decoded: at the import
                check, at pick, on the check line and at the reference freeze, with one ledger row per leaked candidate
  discovery     a review mask, an overlay or a temporary file is never a candidate
"""
import io
import json
import unittest
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from eav import checkline, cli, colab_jobs, defects, importcheck, patchgate, refsheets, touchup
from eav.budget import Ledger
from eav.record import Record
from tests.test_reference_fixes import BF16, SHEETS, RefsBase, png_of, run, textured
from tests.test_refsheets import BY, QUOTE, RATES, check_report, sha

BOX = [66, 36, 94, 64]


def box_mask(shape, box) -> np.ndarray:
    m = np.zeros(shape[:2], bool)
    m[box[1]:box[3], box[0]:box[2]] = True
    return m


def wall(seed=3, sigma=6.0, size=(240, 160), tone=180) -> np.ndarray:
    """A plain wall with independent grain and no object."""
    rng = np.random.default_rng(seed)
    return np.clip(rng.normal(tone, sigma, (size[1], size[0], 3)), 0, 255).astype(np.uint8)


def sunlit(seed=3) -> np.ndarray:
    """The house-day plate in small: a soft sunlight edge runs across the wall, through the object to remove."""
    img = wall(seed, 2.0).astype(np.float64)
    yy, xx = np.mgrid[0:160, 0:240]
    img += 45.0 * np.clip((xx + 0.6 * yy - 110) / 6.0, 0, 1)[:, :, None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    img[40:60, 70:90] = (30, 20, 10)
    return img


def doorway(seed=3) -> np.ndarray:
    """The glory-night plate in small: the object stands half over a dark doorway and a lit column."""
    img = wall(seed, 2.0, tone=150)
    img[:, 82:140] = np.clip(wall(seed + 1, 2.0, tone=35)[:, 82:140], 0, 255)
    img[40:60, 70:90] = (200, 180, 90)
    return img


def glow(seed=3) -> np.ndarray:
    """The ruin-day plate in small: a lamp with a glow far wider than the box that selects it."""
    img = wall(seed, 2.0, tone=90).astype(np.float64)
    yy, xx = np.mgrid[0:160, 0:240]
    img += 120.0 * np.exp(-((xx - 80) ** 2 + (yy - 50) ** 2) / (2 * 22.0 ** 2))[:, :, None]
    return np.clip(img, 0, 255).astype(np.uint8)


def planks(seed=3) -> np.ndarray:
    """A wooden wall: vertical streaks a few pixels wide that the fill's single-pixel grain cannot draw."""
    rng = np.random.default_rng(seed)
    streaks = np.repeat(rng.normal(0, 7, (1, 80)), 3, axis=1)[:, :240]
    img = np.clip(120 + streaks[:, :, None] + rng.normal(0, 1.5, (160, 240, 3)), 0, 255).astype(np.uint8)
    img[40:60, 70:90] = (30, 20, 10)
    return img


class EligibilityTests(unittest.TestCase):
    def test_an_object_on_a_plain_grainy_wall_is_eligible_whatever_the_grain(self):
        for sigma in (0.0, 1.0, 3.0, 6.0, 10.0):
            for seed in (1, 2, 3):
                with self.subTest(sigma=sigma, seed=seed):
                    img = wall(seed, sigma)
                    img[40:60, 70:90] = (30, 20, 10)
                    got = patchgate.heal_eligibility(img, box_mask(img.shape, BOX))
                    self.assertEqual(got["verdict"], "eligible", got)
                    self.assertLessEqual(got["measures"]["texture_p75"], 0.3)   # plain grain is not texture

    def test_an_even_lighting_ramp_is_eligible(self):
        img = wall(4, 2.0).astype(np.float64) + np.linspace(-30, 30, 240)[None, :, None]
        img = np.clip(img, 0, 255).astype(np.uint8)
        self.assertEqual(patchgate.heal_eligibility(img, box_mask(img.shape, BOX))["verdict"], "eligible")

    def test_the_three_rejected_plate_heals_in_small_are_refused_with_their_reason(self):
        for name, img, words in (("sunlight edge", sunlit(), ("not flat", "crosses its boundary")),
                                 ("doorway and column", doorway(), ("not flat", "crosses its boundary")),
                                 ("glow", glow(), ("not flat",)),
                                 ("planks", planks(), ("textured",))):
            with self.subTest(name=name):
                got = patchgate.heal_eligibility(img, box_mask(img.shape, BOX))
                self.assertEqual(got["verdict"], "ineligible", got)
                self.assertTrue(any(w in r for w in words for r in got["reasons"]), got["reasons"])
                self.assertIn("masked edit", patchgate.refusal(1, got))

    def test_an_empty_or_unjudgeable_selection_is_ineligible(self):
        img = wall()
        self.assertEqual(patchgate.heal_eligibility(img, np.zeros(img.shape[:2], bool))["verdict"], "ineligible")
        tiny = np.zeros((6, 6, 3), np.uint8)
        got = patchgate.heal_eligibility(tiny, np.ones((6, 6), bool))
        self.assertEqual(got["verdict"], "ineligible")
        self.assertIn("too few", got["reasons"][0])

    def test_the_calibration_record_agrees_with_the_constants_and_admits_no_rejected_sample(self):
        doc = patchgate.calibration()
        t = doc["thresholds"]
        self.assertEqual((t["plane_max"], t["jump_max"], t["texture_max"]),
                         (patchgate.PLANE_MAX, patchgate.JUMP_MAX, patchgate.TEXTURE_MAX))
        seen = {}
        for s in doc["samples"]:
            ok = (s["plane_p95"] <= patchgate.PLANE_MAX and s["jump_p99"] <= patchgate.JUMP_MAX
                  and s["texture_p75"] <= patchgate.TEXTURE_MAX)
            self.assertEqual(ok, s["eligible"], s["sample"])
            seen.setdefault((s["set"], s["label"]), []).append(ok)
        self.assertEqual({k: len(v) for k, v in seen.items()},
                         {("retouch", "kept"): 74, ("retouch", "undone"): 15, ("heal", "rejected"): 5,
                          ("control", "clean"): 10, ("control", "wiped"): 3})
        for bad in (("retouch", "undone"), ("heal", "rejected"), ("control", "wiped")):
            self.assertFalse(any(seen[bad]), bad)   # nothing a person rejected is eligible
        self.assertTrue(all(seen[("control", "clean")]))
        self.assertEqual(doc["counts"]["retouch:kept"]["eligible"], sum(seen[("retouch", "kept")]))


class HealRefusalTests(unittest.TestCase):
    def test_apply_refuses_before_drawing_and_reports_the_heals_it_drew(self):
        reports = []
        out, _ = touchup.apply(textured(), [{"op": "heal", "box": BOX}], heal_reports=reports)
        self.assertEqual([r["op"] for r in reports], [1])
        self.assertEqual(reports[0]["thresholds"]["plane_max"], patchgate.PLANE_MAX)
        for img in (sunlit(), doorway(), glow(), planks()):
            before = img.copy()
            with self.assertRaises(touchup.HealRefused) as caught:
                touchup.apply(img, [{"op": "heal", "box": BOX}])
            self.assertEqual(caught.exception.op_no, 1)
            self.assertIn("refused before any pixel is drawn", str(caught.exception))
            self.assertEqual(img.tobytes(), before.tobytes())   # the caller's picture is untouched
        self.assertTrue(issubclass(touchup.HealRefused, ValueError))   # every caller that stops on ValueError stops

    def test_a_refused_second_op_leaves_nothing_behind(self):
        img = sunlit()
        img[6:26, 10:30] = (30, 20, 10)   # a second object, on the plain part of the wall: eligible
        with self.assertRaises(touchup.HealRefused) as caught:
            touchup.apply(img, [{"op": "heal", "box": [6, 2, 34, 30]}, {"op": "heal", "box": BOX}])
        self.assertEqual(caught.exception.op_no, 2)

    def test_other_ops_are_not_gated(self):
        out, _ = touchup.apply(sunlit(), [{"op": "inpaint", "box": BOX, "radius": 3}])
        self.assertEqual(out.shape, (160, 240, 3))


class FootprintTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(5)
        self.src = rng.integers(0, 255, (60, 80, 3), dtype=np.uint8)
        self.allowed = box_mask(self.src.shape, [30, 20, 40, 30])

    def test_any_change_inside_passes_and_any_single_pixel_outside_fails(self):
        rng = np.random.default_rng(6)
        for trial in range(25):
            cand = self.src.copy()
            cand[20:30, 30:40] = rng.integers(0, 255, (10, 10, 3), dtype=np.uint8)
            self.assertEqual(patchgate.outside(self.src, cand, self.allowed)["verdict"], "pass")
            y, x, c = int(rng.integers(0, 60)), int(rng.integers(0, 80)), int(rng.integers(0, 3))
            if self.allowed[y, x]:
                continue
            cand[y, x, c] ^= 1   # the smallest change there is
            got = patchgate.outside(self.src, cand, self.allowed)
            self.assertEqual((got["verdict"], got["pixels"], got["max_diff"]), ("fail", 1, 1), (trial, y, x))
            self.assertEqual(got["bbox"], [x, y, x + 1, y + 1])
            self.assertEqual(sum(got["by_side"].values()), 1)

    def test_where_the_leak_is(self):
        cand = self.src.copy()
        cand[25, 0] ^= 255     # left of the mask
        cand[0, 35] ^= 255     # above it
        cand[59, 35] ^= 255    # below it
        cand[25, 79] ^= 255    # right of it
        got = patchgate.outside(self.src, cand, self.allowed)
        self.assertEqual(got["by_side"], {"left": 1, "right": 1, "above": 1, "below": 1, "within_bbox": 0})
        self.assertEqual((got["pixels"], got["bbox"]), (4, [0, 0, 80, 60]))

    def test_mode_size_depth_and_alpha_are_never_converted_away(self):
        rgb = Image.fromarray(self.src)
        rgba = rgb.convert("RGBA")
        self.assertEqual(patchgate.outside(rgb, rgba, self.allowed)["verdict"], "fail")
        self.assertIn("keeps the source's mode", patchgate.outside(rgb, rgba, self.allowed)["detail"])
        self.assertEqual(patchgate.outside(rgb, rgb.resize((40, 30)), self.allowed)["verdict"], "fail")
        self.assertEqual(patchgate.outside(rgb, rgb, np.ones((30, 40), bool))["verdict"], "fail")   # a mask of another size
        faded = np.asarray(rgba).copy()
        faded[0, 0, 3] = 254   # the colour is the source's; only the alpha moved, outside the mask
        got = patchgate.outside(rgba, Image.fromarray(faded, "RGBA"), self.allowed)
        self.assertEqual((got["verdict"], got["pixels"], got["max_diff"]), ("fail", 1, 1))
        deep = self.src.astype(np.uint16)
        self.assertEqual(patchgate.outside(self.src, deep, self.allowed)["verdict"], "fail")
        self.assertEqual(patchgate.outside(rgba, rgba, self.allowed)["verdict"], "pass")

    def test_footprint_counts_what_changed(self):
        cand = self.src.copy()
        cand[20:30, 30:40] ^= 255
        fp = patchgate.footprint(self.src, cand)
        self.assertEqual((fp["pixels"], fp["bbox"], fp["share"]), (100, [30, 20, 40, 30], round(100 / 4800, 6)))
        self.assertEqual(patchgate.measures(self.src, cand, self.allowed)["px"], 100)   # advisory numbers only


class TouchupGateTests(RefsBase):
    """`touchup --refs` and the check line over a touch-up job."""

    def bad_plate(self):
        files = {"plate-house-day--c1.png": png_of(sunlit())}
        self.job("sheets-giant-2", "sheets", "refs", files)
        return {"key": "plate-house-day", "source": {"job": "sheets-giant-2", "file": "plate-house-day--c1.png"},
                "ops": [{"op": "heal", "box": BOX, "note": "the picture frame"}]}

    def ledger(self, kind):
        return [r for r in defects.read(self.root) if r["kind"] == kind]

    def test_an_ineligible_heal_is_refused_recorded_once_and_writes_nothing(self):
        code, out = self.touch([self.bad_plate()], job_id="touchup-refs-9")
        self.assertEqual(code, 2, out)
        self.assertIn("refused before any pixel is drawn", out)
        self.assertIn("masked edit", out)
        self.assertFalse((self.root / "touchup" / "touchup-refs-9").exists())
        self.assertFalse((self.root / "jobs" / "touchup-refs-9").exists())
        rows = self.ledger("heal_patch")
        self.assertEqual(len(rows), 1)
        d = rows[0]["detail"]
        self.assertEqual((rows[0]["source"], rows[0]["detector"], rows[0]["key"]), ("gate", "heal_eligibility", "plate-house-day"))
        self.assertEqual((d["box"], d["stage"], d["op"]), (BOX, "touchup", 1))
        self.assertEqual(d["source_sha256"], sha(png_of(sunlit())))
        self.assertTrue(d["reasons"] and d["measures"]["plane_p95"] > patchgate.PLANE_MAX)
        self.assertIn("unchanged", d["disposition"])
        again = {"key": "plate-house-day", "source": {"job": "sheets-giant-2", "file": "plate-house-day--c1.png"},
                 "ops": [{"op": "heal", "box": BOX}]}
        code, _ = self.touch([again], job_id="touchup-refs-10")
        self.assertEqual(code, 2)
        self.assertEqual(len(self.ledger("heal_patch")), 1)   # the same source and box: the same incident

    def test_an_eligible_heal_records_what_was_measured_and_passes_the_check_line(self):
        code, out = self.touch([self.heal()])
        self.assertEqual(code, 0, out)
        man = json.loads((self.root / "jobs" / "touchup-refs-1" / "touchup-manifest.json").read_text())
        heals = man["items"][0]["heal_eligibility"]
        self.assertEqual((len(heals), heals[0]["op"]), (1, 1))
        self.assertLessEqual(heals[0]["measures"]["plane_p95"], patchgate.PLANE_MAX)
        doc = checkline.check_job(self.root, "touchup-refs-1")
        self.assertEqual([c["file"] for c in doc["candidates"]], ["plate-garden-spring--c1.png"])   # never the mask
        det = doc["candidates"][0]["detections"]
        self.assertEqual((det["heal_ground"]["verdict"], det["fix_outside"]["verdict"]), ("pass", "pass"))
        self.assertEqual(self.ledger("heal_patch") + self.ledger("mask_leak"), [])

    def test_a_heal_made_before_the_gate_fails_the_check_line_and_cannot_be_frozen(self):
        real = touchup._heal_eligible
        touchup._heal_eligible = lambda img, hard, op_no: {"measures": None, "thresholds": None}   # 15 Dec's heals
        try:
            code, out = self.touch([self.bad_plate()], job_id="touchup-old-1")
        finally:
            touchup._heal_eligible = real
        self.assertEqual(code, 0, out)
        doc = checkline.check_job(self.root, "touchup-old-1")
        self.assertEqual(len(doc["candidates"]), 1)
        row = doc["candidates"][0]
        self.assertEqual(row["detections"]["heal_ground"]["verdict"], "fail")
        self.assertEqual(row["detections"]["heal_ground"]["box"], BOX)
        self.assertEqual(row["detections"]["fix_outside"]["verdict"], "pass")
        self.assertFalse(row["clean"])
        self.assertIn("fail:heal_ground", row["reasons"])
        self.assertEqual(len(self.ledger("heal_patch")), 1)
        checkline.check_job(self.root, "touchup-old-1")
        self.assertEqual(len(self.ledger("heal_patch")), 1)   # once per candidate and detector
        (self.root / "review").mkdir(exist_ok=True)
        (self.root / "review" / "check-touchup-old-1.json").write_text(json.dumps(doc))
        with self.assertRaises(refsheets.RefStop) as caught:
            refsheets.freeze(self.root, {"plate-house-day": {"job": "touchup-old-1",
                                                             "file": "plate-house-day--c1.png"}}, BY, QUOTE)
        self.assertIn("not clean", str(caught.exception))

    def test_a_touchup_candidate_changed_outside_its_mask_or_without_its_source_is_never_clean(self):
        self.assertEqual(self.touch([self.heal()])[0], 0)
        judge = checkline._touchup_fix(self.root, "touchup-refs-1")
        cand = self.root / "touchup" / "touchup-refs-1" / "plate-garden-spring--c1.png"
        self.assertEqual(judge(cand.stem, cand, sha(cand.read_bytes()))["fix_outside"]["verdict"], "pass")
        arr = np.asarray(Image.open(cand)).copy()
        arr[0, 0] ^= 1
        cand.write_bytes(png_of(arr))
        got = judge(cand.stem, cand, sha(cand.read_bytes()))   # no longer the recorded candidate
        self.assertEqual({v["verdict"] for v in got.values()}, {"unreviewed"})
        man_path = self.root / "jobs" / "touchup-refs-1" / "touchup-manifest.json"
        man = json.loads(man_path.read_text())
        man["items"][0]["candidate_sha256"] = sha(cand.read_bytes())   # even a manifest that vouches for it
        man_path.write_text(json.dumps(man))
        got = checkline._touchup_fix(self.root, "touchup-refs-1")(cand.stem, cand, sha(cand.read_bytes()))
        self.assertEqual((got["fix_outside"]["verdict"], got["fix_outside"]["pixels"]), ("fail", 1))
        (self.root / "sheets" / SHEETS / "plate-garden-spring--c2.png").unlink()
        got = checkline._touchup_fix(self.root, "touchup-refs-1")(cand.stem, cand, sha(cand.read_bytes()))
        self.assertEqual({v["verdict"] for v in got.values()}, {"unreviewed"})
        missing = checkline._touchup_fix(self.root, "touchup-none")(cand.stem, cand, "0" * 64)
        self.assertEqual({v["verdict"] for v in missing.values()}, {"unreviewed"})


class DiscoveryTests(RefsBase):
    def test_review_only_and_temporary_files_are_never_candidates(self):
        self.assertEqual(self.touch([self.heal()])[0], 0)
        rec = Record.load(self.root)
        folder = self.root / "touchup" / "touchup-refs-1"
        good = png_of(textured())
        for name in ("plate-garden-spring--overlay.png", "plate-garden-spring--diff.png", ".plate-garden-spring--c2.png",
                     "plate-garden-spring--c3.tmp.png", "plate-garden-spring--compare.png", "~plate-garden-spring--c4.png"):
            (folder / name).write_bytes(good)
        (folder / "plate-garden-spring--c5.png").mkdir()
        self.assertEqual(sorted(cli._stills_files(rec, "touchup-refs-1", "touchup")), ["plate-garden-spring--c1"])
        self.assertEqual(sorted(cli._candidate_files(cli._stills_files(rec, "touchup-refs-1", "touchup"))),
                         ["plate-garden-spring"])
        media = cli._job_review_media(rec, "touchup-refs-1")   # still-review --job on a touch-up (it has no zip)
        self.assertEqual([m["key"] for m in media], ["plate-garden-spring--c1"])
        self.assertIn(f"touch-up of sheets/{SHEETS}/plate-garden-spring--c2.png", media[0]["subject"])
        # a mask the record files as one is left out even under another name
        odd = folder / "plate-garden-spring--c7.png"
        odd.write_bytes(good)
        rec.add_artifact("touchup_mask", odd, {"job_id": "touchup-refs-1", "job_kind": "touchup"})
        self.assertNotIn("plate-garden-spring--c7", cli._stills_files(Record.load(self.root), "touchup-refs-1", "touchup"))
        # stills without a candidate suffix are still listed (a job of single stills)
        self.job("stills-house-1", "stills", "film-01", {"f01s001-1.png": good})
        self.assertEqual(sorted(cli._stills_files(Record.load(self.root), "stills-house-1")), ["f01s001-1"])


class MaskedEditBase(RefsBase):
    MASK = {"boxes": [[60, 30, 100, 70]], "grow": 4, "feather": 3}

    def setUp(self):
        super().setUp()
        self.ledger_file = Ledger(self.tmp / "ledger.json")
        self.helpers = colab_jobs.edit_cell_helpers()
        self.src = Image.open(io.BytesIO(self.files["anchor-giant-winter--c1.png"]))

    def item(self, **over):
        base = {"key": "anchor-giant-winter", "source": {"job": SHEETS, "file": "anchor-giant-winter--c1.png"},
                "instruction": "Remove his moustache", "negative": "moustache", "seed": 3, "candidates": 2,
                "mask": dict(self.MASK)}
        base.update(over)
        return base

    def built(self, job_id="edit-refs-1", target="refs", **over):
        r = colab_jobs.build_job("edit", Record.load(self.root), {"target": target, "job_id": job_id,
                                                                  **BF16(target), "items": [self.item(**over)]},
                                 self.ledger_file, RATES, self.root / "jobs", month="2026-12")
        return Path(r["inputs_zip"])

    def good(self, seed=21) -> np.ndarray:
        gen = Image.fromarray(np.random.default_rng(seed).integers(0, 255, (160, 240, 3), dtype=np.uint8))
        return np.asarray(self.helpers["masked_paste"](gen, self.src, self.MASK["boxes"], 4, 3))

    def leaked(self) -> np.ndarray:
        arr = self.good().copy()
        arr[5, 5, 1] ^= 1          # one channel of one pixel, far outside the mask
        arr[150, 230] ^= 255
        return arr

    def worst(self) -> int:
        return int(np.abs(self.leaked().astype(int) - self.good().astype(int)).max())

    def imported(self, job_id, files, target="refs", **model):
        rec = Record.load(self.root)
        rec.event("cli", "job_target", {"job_id": job_id, "target": target, "kind": "edit"})
        folder = self.root / "edit" / job_id
        folder.mkdir(parents=True)
        for name, data in files.items():
            (folder / name).write_bytes(data)
            rec.add_artifact("edit", folder / name, {"job_id": job_id, "job_kind": "edit",
                                                     "model": {"repo": "Qwen/Qwen-Image-Edit-2511", "steps": 40,
                                                               **model}})
        rec.event("import", "accepted", {"job_id": job_id, "kind": "edit"})
        return {n: folder / n for n in files}

    def leaks(self):
        return [r for r in defects.read(self.root) if r["kind"] == "mask_leak"]


class MaskOutsideTests(MaskedEditBase):
    def test_exact_on_the_decoded_files_with_the_mask_identity(self):
        good = Image.fromarray(self.good())
        got = importcheck.mask_outside(good, self.src, self.MASK)
        self.assertEqual((got["verdict"], got["pixels"], got["max_diff"], got["tolerance"]), ("pass", 0, 0, 0))
        ident = got["mask"]
        self.assertEqual((ident["boxes"], ident["grow"], ident["feather"], ident["size"]),
                         (self.MASK["boxes"], 4, 3, [240, 160]))
        self.assertEqual(ident["allowed_px"], (40 + 2 * 7) * (40 + 2 * 7))   # boxes grown by grow + feather
        self.assertEqual(ident["helpers_sha256"], colab_jobs.edit_cell_helper_sha256())
        again = importcheck.mask_outside(good, self.src, dict(self.MASK))["mask"]["sha256"]
        self.assertEqual(ident["sha256"], again)
        other = importcheck.mask_outside(good, self.src, {**self.MASK, "grow": 5})["mask"]["sha256"]
        self.assertNotEqual(ident["sha256"], other)
        bad = importcheck.mask_outside(Image.fromarray(self.leaked()), self.src, self.MASK)
        self.assertEqual((bad["verdict"], bad["pixels"], bad["max_diff"]), ("fail", 2, self.worst()))
        self.assertEqual(bad["by_side"]["left"], 1)
        self.assertEqual(bad["by_side"]["right"], 1)

    def test_a_conversion_is_a_change_outside_the_mask(self):
        good = Image.fromarray(self.good())
        self.assertEqual(importcheck.mask_outside(good.convert("RGBA"), self.src, self.MASK)["verdict"], "fail")
        self.assertEqual(importcheck.mask_outside(good.resize((120, 80)), self.src, self.MASK)["verdict"], "fail")
        buf = io.BytesIO()
        good.save(buf, format="JPEG", quality=100)
        jpeg = importcheck.mask_outside(Image.open(io.BytesIO(buf.getvalue())), self.src, self.MASK)
        self.assertEqual(jpeg["verdict"], "fail")
        self.assertIn("lossless", jpeg["detail"])
        broken = importcheck.mask_outside(good, self.src, {"boxes": "nope", "grow": 4, "feather": 3})
        self.assertEqual(broken["verdict"], "unreviewed")   # a check that could not run never passes
        self.assertEqual(importcheck.MASK_TOLERANCE, 0)

    def test_the_notebook_counts_the_same_leak_before_it_writes(self):
        count = self.helpers["outside_changed"]
        self.assertEqual(count(Image.fromarray(self.good()), self.src, self.MASK["boxes"], 4, 3), 0)
        self.assertEqual(count(Image.fromarray(self.leaked()), self.src, self.MASK["boxes"], 4, 3), 2)
        self.assertGreater(count(Image.fromarray(self.good()).convert("RGBA"), self.src, self.MASK["boxes"], 4, 3), 0)
        cell = (Path(colab_jobs.__file__).parent / "templates" / "edit_cell.py.txt").read_text()
        body = cell[cell.index("# --- end helpers"):]
        self.assertLess(body.index("leaked = outside_changed(final, src"), body.index("final.save(OUT_DIR"))
        self.assertIn('print("NOT WRITTEN:"', body)
        self.assertIn("torch.cuda.reset_peak_memory_stats()", body)
        self.assertIn('"peak_vram_gib": PEAK_VRAM', body)

    def test_a_masked_edit_needs_an_rgb_png_source(self):
        rgba = io.BytesIO()
        Image.fromarray(textured(seed=5)).convert("RGBA").save(rgba, format="PNG")
        self.job("sheets-giant-3", "sheets", "refs", {"anchor-giant-winter--c4.png": rgba.getvalue()})
        with self.assertRaises(ValueError) as caught:
            colab_jobs._edit_items(Record.load(self.root), {"target": "refs", **BF16("refs"), "items": [
                self.item(source={"job": "sheets-giant-3", "file": "anchor-giant-winter--c4.png"})]})
        self.assertIn("8-bit RGB PNG", str(caught.exception))


class MaskPreviewTests(MaskedEditBase):
    def test_the_preview_shows_exactly_the_region_the_import_check_allows(self):
        self.built()
        code, out = run("mask-preview", "edit-refs-1", "--root", self.root)
        self.assertEqual(code, 0, out)
        shown = self.root / "review" / "mask-preview-edit-refs-1" / "anchor-giant-winter--mask-preview.png"
        self.assertIn("1 masked source(s)", out)   # two candidates of one source and mask: one picture
        got, src = np.asarray(Image.open(shown)).astype(int), np.asarray(self.src.convert("RGB")).astype(int)
        allowed = np.asarray(self.helpers["mask_alpha"](self.src.size, self.MASK["boxes"], 4, 3)) > 0
        magenta = (got == (255, 0, 255)).all(axis=2)
        inside = allowed & ~magenta
        self.assertTrue(inside.any() and (got[inside] == src[inside]).all())    # the repaint region as it is
        outside = ~allowed & ~magenta
        self.assertTrue((got[outside] <= src[outside]).all() and (got[outside] < src[outside]).any())   # dimmed
        self.assertTrue(magenta[allowed].any())
        self.assertFalse(any("mask-preview" in str(a["path"]) for a in Record.load(self.root).data["artifacts"]))

    def test_it_stops_without_a_built_job_or_a_mask(self):
        code, out = run("mask-preview", "edit-refs-9", "--root", self.root)
        self.assertEqual(code, 2)
        self.assertIn("inputs.zip", out)
        self.built(job_id="edit-refs-2", mask=None)
        code, out = run("mask-preview", "edit-refs-2", "--root", self.root)
        self.assertEqual(code, 2)
        self.assertIn("no masked item", out)


class ImportCheckLeakTests(MaskedEditBase):
    def check(self, job_id, files):
        return importcheck.check_files(self.root, job_id, self.root / "jobs" / job_id / "inputs.zip",
                                       {Path(n).stem: p for n, p in files.items()}, None, {"repo": "Qwen/Qwen-Image-Edit-2511"})

    def test_a_leak_is_one_structured_ledger_row_however_often_it_is_seen(self):
        self.built()
        files = self.imported("edit-refs-1", {"anchor-giant-winter--c1.png": png_of(self.good()),
                                              "anchor-giant-winter--c2.png": png_of(self.leaked())})
        doc = self.check("edit-refs-1", files)
        self.assertEqual(doc["check_version"], importcheck.CHECK_VERSION)
        rows = {c["key"]: c for c in doc["candidates"]}
        self.assertEqual(rows["anchor-giant-winter--c1"]["mask_outside"]["verdict"], "pass")
        self.assertEqual(rows["anchor-giant-winter--c2"]["mask_outside"]["verdict"], "fail")
        self.assertTrue(all(c["masked"] for c in doc["candidates"]))
        src_sha = sha(self.files["anchor-giant-winter--c1.png"])
        self.assertEqual(rows["anchor-giant-winter--c2"]["source_sha256"], src_sha)
        leaks = self.leaks()
        self.assertEqual(len(leaks), 1)
        row, d = leaks[0], leaks[0]["detail"]
        cand_sha = sha(png_of(self.leaked()))
        self.assertEqual((row["source"], row["detector"], row["key"], row["job"], row["sha256"]),
                         ("gate", "mask_outside", "anchor-giant-winter", "edit-refs-1", cand_sha))
        self.assertEqual((d["candidate"], d["candidate_sha256"], d["source_sha256"]),
                         ("anchor-giant-winter--c2", cand_sha, src_sha))
        self.assertEqual((d["pixels"], d["max_diff"], d["stage"], d["severity"], d["verdict"]),
                         (2, self.worst(), "import", "blocking", "fail"))
        self.assertEqual(d["mask"]["sha256"], rows["anchor-giant-winter--c2"]["mask_outside"]["mask"]["sha256"])
        self.assertEqual(d["mask"]["boxes"], self.MASK["boxes"])
        self.assertEqual(d["by_side"], {"left": 1, "right": 1, "above": 0, "below": 0, "within_bbox": 0})
        self.assertEqual(d["model"], {"repo": "Qwen/Qwen-Image-Edit-2511"})
        self.assertEqual(d["check_version"], importcheck.CHECK_VERSION)
        self.assertTrue(d["reason"] and d["recovery"] and "rejected" in d["disposition"])
        self.check("edit-refs-1", files)
        self.check("edit-refs-1", files)
        self.assertEqual(len(self.leaks()), 1)
        self.assertTrue(defects.enforced("mask_leak", "reference-v1"))

    def test_a_masked_item_always_has_a_verdict(self):
        zip_path = self.built()
        self.assertEqual(sorted(importcheck.masked_stems(zip_path)), ["anchor-giant-winter--c1", "anchor-giant-winter--c2"])
        files = self.imported("edit-refs-1", {"anchor-giant-winter--c1.png": png_of(self.good()),
                                              "anchor-giant-winter--c9.png": png_of(self.good())})
        doc = self.check("edit-refs-1", files)
        stray = next(c for c in doc["candidates"] if c["key"] == "anchor-giant-winter--c9")
        self.assertEqual((stray["masked"], stray["mask_outside"]["verdict"]), (True, "unreviewed"))
        self.assertEqual(len(self.leaks()), 1)   # an unchecked masked candidate is recorded as refused too
        self.built("edit-refs-2", mask=None)
        self.assertEqual(importcheck.masked_stems(self.root / "jobs" / "edit-refs-2" / "inputs.zip"), {})
        plain = self.imported("edit-refs-2", {"anchor-giant-winter--c1.png": png_of(textured(seed=31))})
        doc = self.check("edit-refs-2", plain)
        self.assertNotIn("mask_outside", doc["candidates"][0])   # a whole-image edit has no mask to hold


class PickTests(MaskedEditBase):
    def pick(self, job_id, n):
        choices = self.tmp / "choices.json"
        choices.write_text(json.dumps({"anchor-giant-winter": n}))
        return run("pick", "--root", self.root, "--job", job_id, "--choices", choices,
                   "--override", "anchor-giant-winter=looked", "--override-fail", "anchor-giant-winter=looked",
                   "--override-ref-paste", "anchor-giant-winter=looked")

    def test_pick_refuses_a_leak_with_no_override_and_records_it_once(self):
        self.built()
        self.imported("edit-refs-1", {"anchor-giant-winter--c1.png": png_of(self.good()),
                                      "anchor-giant-winter--c2.png": png_of(self.leaked())})
        code, out = self.pick("edit-refs-1", 2)   # every override there is, and still refused
        self.assertEqual(code, 2, out)
        self.assertIn("2 pixel(s) outside its mask", out)
        self.assertIn("no override", out)
        self.assertEqual(len(self.leaks()), 1)
        self.assertEqual(self.pick("edit-refs-1", 2)[0], 2)
        self.assertEqual(len(self.leaks()), 1)
        self.assertFalse(list((self.root / "picks").glob("*")) if (self.root / "picks").exists() else [])

    def test_pick_does_not_trust_a_report_from_before_the_exact_check(self):
        self.built()
        files = self.imported("edit-refs-1", {"anchor-giant-winter--c2.png": png_of(self.leaked())})
        old = {"schema": importcheck.SCHEMA, "job": "edit-refs-1", "ref_min": importcheck.REF_MIN, "candidates": [
            {"key": "anchor-giant-winter--c2", "file": "anchor-giant-winter--c2.png",
             "sha256": sha(files["anchor-giant-winter--c2.png"].read_bytes()),
             "ref_paste": {"verdict": "pass"}, "black_bands": {"verdict": "pass", "sides": {}}}]}
        p = importcheck.report_path(self.root, "edit-refs-1")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(old))
        code, out = self.pick("edit-refs-1", 2)
        self.assertEqual(code, 2, out)
        self.assertIn("outside its mask", out)
        self.assertEqual(json.loads(p.read_text())["check_version"], importcheck.CHECK_VERSION)   # run again, exactly
        self.assertEqual(len(self.leaks()), 1)

    def test_pick_writes_the_row_itself_when_no_stage_before_it_did(self):
        self.built()
        files = self.imported("edit-refs-1", {"anchor-giant-winter--c2.png": png_of(self.leaked())})
        digest = sha(files["anchor-giant-winter--c2.png"].read_bytes())
        doc = {"schema": importcheck.SCHEMA, "check_version": importcheck.CHECK_VERSION, "job": "edit-refs-1",
               "ref_min": importcheck.REF_MIN, "candidates": [
                   {"key": "anchor-giant-winter--c2", "file": "anchor-giant-winter--c2.png", "sha256": digest,
                    "ref_paste": {"verdict": "pass"}, "black_bands": {"verdict": "pass", "sides": {}}}]}   # no mask row
        p = importcheck.report_path(self.root, "edit-refs-1")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(doc))
        code, out = self.pick("edit-refs-1", 2)
        self.assertEqual(code, 2, out)
        self.assertIn("no passing mask_outside row", out)
        leaks = self.leaks()
        self.assertEqual((len(leaks), leaks[0]["detail"]["stage"], leaks[0]["detail"]["verdict"]), (1, "pick", "unreviewed"))


class FreezeTests(MaskedEditBase):
    def freeze(self, job_id, name="anchor-giant-winter--c1.png"):
        return refsheets.freeze(self.root, {"anchor-giant-winter": {"job": job_id, "file": name}}, BY, QUOTE)

    def test_a_masked_fix_that_held_is_frozen_with_its_mask_check(self):
        self.built()
        files = {"anchor-giant-winter--c1.png": png_of(self.good())}
        self.imported("edit-refs-1", files)
        check_report(self.root, "edit-refs-1", files)
        self.freeze("edit-refs-1")
        entry = refsheets.load(self.root)["anchors"]["anchor-giant-winter"]
        self.assertEqual(entry["mask_check"]["verdict"], "pass")
        self.assertEqual((entry["mask_check"]["how"], entry["mask_check"]["check_version"]),
                         ("inputs.zip", importcheck.CHECK_VERSION))
        self.assertEqual(len(entry["mask_check"]["mask_sha256"]), 64)
        self.assertEqual(self.leaks(), [])

    def test_a_reference_fix_is_built_for_bf16_only(self):
        for spec_gib in (None, 0, 24, colab_jobs.EDIT_BF16_FROM_GIB - 1):
            with self.subTest(min_vram_gib=spec_gib), self.assertRaises(ValueError) as caught:
                colab_jobs._edit_items(Record.load(self.root), {
                    "target": "refs", **({} if spec_gib is None else {"min_vram_gib": spec_gib}),
                    "items": [self.item()]})
            self.assertIn("bf16 only", str(caught.exception))
        items, _ = colab_jobs._edit_items(Record.load(self.root), {"target": "refs", **BF16("refs"),
                                                                    "items": [self.item()]})
        self.assertTrue(items)

    def test_a_quantized_run_is_never_frozen_though_its_mask_held(self):
        self.built()
        files = {"anchor-giant-winter--c1.png": png_of(self.good())}
        for precision in ("nf4", "int8"):
            with self.subTest(precision=precision):
                job = "edit-refs-" + precision
                self.built(job_id=job)
                self.imported(job, files, transformer_precision=precision, gpu="NVIDIA L4")
                check_report(self.root, job, files)   # clean, and the mask held: still not a reference
                with self.assertRaises(refsheets.RefStop) as caught:
                    self.freeze(job)
                self.assertIn(f"at {precision} on NVIDIA L4, not bf16", str(caught.exception))
                self.assertFalse(refsheets.path(self.root).exists())
        self.imported("edit-refs-1", files, transformer_precision="bf16", gpu="NVIDIA A100-SXM4-80GB")
        check_report(self.root, "edit-refs-1", files)
        self.freeze("edit-refs-1")
        self.assertEqual(refsheets.load(self.root)["anchors"]["anchor-giant-winter"]["job"], "edit-refs-1")

    def test_a_leak_is_never_frozen_even_with_a_clean_check_report(self):
        self.built()
        files = {"anchor-giant-winter--c1.png": png_of(self.leaked())}
        self.imported("edit-refs-1", files)
        check_report(self.root, "edit-refs-1", files)   # a report that calls it clean
        with self.assertRaises(refsheets.RefStop) as caught:
            self.freeze("edit-refs-1")
        self.assertIn("2 pixel(s) outside its mask", str(caught.exception))
        self.assertFalse(refsheets.path(self.root).exists())
        leaks = self.leaks()
        self.assertEqual((len(leaks), leaks[0]["detail"]["stage"]), (1, "freeze"))
        with self.assertRaises(refsheets.RefStop):
            self.freeze("edit-refs-1")
        self.assertEqual(len(self.leaks()), 1)

    def test_without_the_zip_only_a_current_import_check_row_of_the_same_file_counts(self):
        zip_path = self.built()
        files = {"anchor-giant-winter--c1.png": png_of(self.good()), "anchor-giant-winter--c2.png": png_of(self.leaked())}
        paths = self.imported("edit-refs-1", files)
        check_report(self.root, "edit-refs-1", files)
        doc = importcheck.check_files(self.root, "edit-refs-1", zip_path, {Path(n).stem: p for n, p in paths.items()})
        zip_path.unlink()   # as in a later checkout: the zip lives in the exchange
        self.freeze("edit-refs-1")
        entry = refsheets.load(self.root)["anchors"]["anchor-giant-winter"]
        self.assertEqual(entry["mask_check"]["how"], "review/import-check-edit-refs-1.json")
        with self.assertRaises(refsheets.RefStop) as caught:
            refsheets.freeze(self.root, {"anchor-giant-winter": {"job": "edit-refs-1", "file": "anchor-giant-winter--c2.png"}},
                             BY, QUOTE, replace=True)
        self.assertIn("outside its mask", str(caught.exception))
        old = {k: v for k, v in doc.items() if k != "check_version"}
        importcheck.report_path(self.root, "edit-refs-1").write_text(json.dumps(old))
        with self.assertRaises(refsheets.RefStop) as caught:
            refsheets.freeze(self.root, {"anchor-giant-winter": {"job": "edit-refs-1", "file": "anchor-giant-winter--c1.png"}},
                             BY, QUOTE, replace=True)
        self.assertIn("inputs.zip cannot be read", str(caught.exception))

    def test_a_whole_image_edit_has_no_mask_to_hold(self):
        self.built("edit-refs-2", mask=None)
        files = {"anchor-giant-winter--c1.png": png_of(textured(seed=31))}
        self.imported("edit-refs-2", files)
        check_report(self.root, "edit-refs-2", files)
        self.freeze("edit-refs-2")
        self.assertNotIn("mask_check", refsheets.load(self.root)["anchors"]["anchor-giant-winter"])

    def test_the_check_line_reads_the_import_check_for_an_edit(self):
        zip_path = self.built()
        paths = self.imported("edit-refs-1", {"anchor-giant-winter--c1.png": png_of(self.good()),
                                              "anchor-giant-winter--c2.png": png_of(self.leaked())})
        masked = importcheck.masked_stems(zip_path)
        judge = checkline._edit_fix(self.root, "edit-refs-1", masked)   # before the import check ran
        p = paths["anchor-giant-winter--c1.png"]
        self.assertEqual(judge(p.stem, p, sha(p.read_bytes()))["fix_outside"]["verdict"], "unreviewed")
        importcheck.check_files(self.root, "edit-refs-1", zip_path, {Path(n).stem: q for n, q in paths.items()})
        doc = checkline.check_job(self.root, "edit-refs-1")
        got = {c["file"]: c["detections"]["fix_outside"]["verdict"] for c in doc["candidates"]}
        self.assertEqual(got, {"anchor-giant-winter--c1.png": "pass", "anchor-giant-winter--c2.png": "fail"})
        bad = next(c for c in doc["candidates"] if c["file"].endswith("c2.png"))
        self.assertIn("fail:fix_outside", bad["reasons"])
        self.assertEqual(bad["detections"]["fix_outside"]["pixels"], 2)
        self.assertEqual(checkline._edit_fix(self.root, "edit-refs-1", {})("x", p, "0" * 64)["fix_outside"]["verdict"], "pass")

    def test_the_check_line_runs_the_import_check_a_collect_did_not_leave(self):
        """An edit job that came in with no import-check report (as exchange-collect once left it) is checked by the
        check line itself: a faithful masked candidate passes, a leak fails, neither is left unreviewed."""
        self.built()
        self.imported("edit-refs-1", {"anchor-giant-winter--c1.png": png_of(self.good()),
                                      "anchor-giant-winter--c2.png": png_of(self.leaked())})
        self.assertIsNone(importcheck.load(self.root, "edit-refs-1"))
        doc = checkline.check_job(self.root, "edit-refs-1")
        got = {c["file"]: c["detections"]["fix_outside"]["verdict"] for c in doc["candidates"]}
        self.assertEqual(got, {"anchor-giant-winter--c1.png": "pass", "anchor-giant-winter--c2.png": "fail"})
        self.assertEqual(importcheck.load(self.root, "edit-refs-1")["check_version"], importcheck.CHECK_VERSION)
        self.assertEqual(len(self.leaks()), 1)

    def test_exchange_collect_runs_the_import_check_as_import_does(self):
        import inspect
        from eav import cli
        body = inspect.getsource(cli.cmd_exchange_collect)
        self.assertIn("_print_import_check(rec, job)", body)
        self.assertIn("_print_import_check(rec, job)", inspect.getsource(cli.cmd_import))


if __name__ == "__main__":
    unittest.main()
