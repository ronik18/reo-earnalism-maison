import tempfile
import unittest
from pathlib import Path

from PIL import Image

from esm.banners import SIZES, render

REPO = Path(__file__).resolve().parents[4]
ICON = REPO / "skills" / "earnalism-video" / "assets" / "social-profile-icon.jpg"
FONTS = {"display": REPO / "billing" / "fonts" / "MaisonSansLatin.ttf",
         "bengali": REPO / "billing" / "fonts" / "MaisonSansBengali.ttf",
         "ui": REPO / "billing" / "fonts" / "MaisonSansLatin.ttf"}


class BannerTest(unittest.TestCase):
    def test_every_banner_has_its_platform_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, (size, _) in SIZES.items():
                out = render(name, ICON, FONTS, Path(tmp) / f"{name}.png")
                with Image.open(out) as img:
                    self.assertEqual(img.size, size, name)

    def test_safe_boxes_sit_inside_their_canvas(self):
        for name, ((w, h), (x0, y0, x1, y1)) in SIZES.items():
            self.assertTrue(0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h, name)


if __name__ == "__main__":
    unittest.main()
