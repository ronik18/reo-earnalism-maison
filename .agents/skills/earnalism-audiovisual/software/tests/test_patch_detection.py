"""Synthetic paired negative controls. No fixture certifies real production quality."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

from eav import checkline, patchgate


class PatchTests(unittest.TestCase):
    def setUp(self):
        self.src = np.full((96, 128, 3), 120, np.uint8)
        self.mask = np.zeros((96, 128), bool)
        self.mask[24:72, 32:96] = True

    def inspect(self, candidate):
        return patchgate.inspect_patch(self.src, candidate, self.mask)

    def test_unchanged_is_exact_and_images_are_never_mutated(self):
        before = self.src.tobytes()
        d = self.inspect(self.src.copy())
        self.assertEqual(d["verdict"], "pass")
        self.assertEqual(d["measures"]["changed_px"], 0)
        self.assertEqual(before, self.src.tobytes())

    def test_flat_brightness_patch_detects_new_boundary(self):
        c = self.src.copy()
        c[self.mask] = 150
        d = self.inspect(c)
        self.assertIn("new_boundary_seam", d["flags"])
        self.assertEqual(d["verdict"], "review")

    def test_controlled_smooth_edit_has_no_flags_but_never_quality_pass(self):
        c = self.src.copy()
        c[self.mask] += 1
        d = self.inspect(c)
        self.assertEqual(d["flags"], [])
        self.assertEqual(d["verdict"], "review")
        self.assertFalse(checkline.clean({"fix_patch": d}, None, ("fix_patch",))[0])
        self.assertTrue(checkline.clean({"fix_patch": d}, [], ("fix_patch",))[0])

    def test_texture_removal_and_excess_are_flagged_at_same_pixels(self):
        y, x = np.indices(self.mask.shape)
        self.src = np.repeat((120 + 12 * ((x + y) % 2 * 2 - 1))[:, :, None], 3, axis=2).astype(np.uint8)
        c = self.src.copy()
        c[self.mask] = 120
        self.assertIn("detail_loss_or_blur", self.inspect(c)["flags"])
        d = patchgate.inspect_patch(c, self.src, self.mask)
        self.assertIn("texture_excess", d["flags"])

    def test_small_edge_empty_and_wrong_shape_masks_are_not_false_acceptance(self):
        c = self.src.copy()
        c[0, 0] = 121
        m = np.zeros_like(self.mask); m[0, 0] = True
        self.assertEqual(patchgate.inspect_patch(self.src, c, m)["verdict"], "review")
        for mask in (np.zeros_like(m), np.ones((2, 2), bool)):
            self.assertEqual(patchgate.inspect_patch(self.src, c, mask)["verdict"], "unreviewed")
        rgba = Image.fromarray(self.src).convert("RGBA")
        self.assertEqual(patchgate.inspect_patch(Image.fromarray(self.src), rgba, m)["verdict"], "unreviewed")

    def test_missing_inside_report_of_masked_edit_holds(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "image.png"
            Image.fromarray(self.src).save(p)
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            got = checkline._edit_fix(temp, "absent", {"image": {}})("image", p, sha)
            self.assertEqual(got["fix_patch"]["verdict"], "unreviewed")

    def test_touchup_mode_conversion_cannot_erase_alpha_changes(self):
        # Reproduces the former raw.convert(RGB) bypass in the actual touch-up check-line path.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rgba = Image.fromarray(self.src).convert("RGBA")
            rgba.putalpha(17)
            rgba.save(root / "source.png")
            rgba.convert("RGB").save(root / "candidate.png")
            Image.fromarray((self.mask * 255).astype(np.uint8)).save(root / "mask.png")
            sha = lambda name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            item = {"candidate": "candidate.png", "candidate_sha256": sha("candidate.png"),
                    "source": "source.png", "source_sha256": sha("source.png"),
                    "mask": "mask.png", "mask_sha256": sha("mask.png"), "ops": []}
            folder = root / "jobs" / "touchup"; folder.mkdir(parents=True)
            (folder / "touchup-manifest.json").write_text(json.dumps({"items": [item]}))
            d = checkline._touchup_fix(root, "touchup")("candidate", root / "candidate.png", sha("candidate.png"))
            self.assertEqual(d["fix_outside"]["verdict"], "fail")
            self.assertIn("mode", d["fix_outside"]["detail"])
