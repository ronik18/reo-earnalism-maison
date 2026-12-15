import tempfile
import unittest
from pathlib import Path

from PIL import Image

from esm.brandart import CANVAS, EMBLEM_BOX, LAYOUTS, OFFER, collage, square_icon, youtube_collage

REPO = Path(__file__).resolve().parents[4]
LOGO = REPO / "static" / "maison" / "logo.png"
FONTS = {"bengali": REPO / "billing" / "fonts" / "MaisonSansBengali.ttf",
         "ui": REPO / "billing" / "fonts" / "MaisonSansLatin.ttf",
         "display": REPO / "billing" / "fonts" / "MaisonSansLatin.ttf"}
COVERS = [REPO / "library" / "intake" / s / "front.jpg" for s in ("bicharak", "samapti", "kshudhita-pashan")]


class BrandArtTest(unittest.TestCase):
    def test_collage_is_youtube_channel_art_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = youtube_collage(COVERS, LOGO, FONTS, Path(tmp) / "b.png")
            with Image.open(out) as img:
                self.assertEqual(img.size, CANVAS)

    def test_every_platform_cover_has_its_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            for platform, (size, box) in LAYOUTS.items():
                x0, y0, x1, y1 = box
                self.assertTrue(0 <= x0 < x1 <= size[0] and 0 <= y0 < y1 <= size[1], platform)
                out = collage(platform, COVERS, LOGO, FONTS, Path(tmp) / f"{platform}.png")
                with Image.open(out) as img:
                    self.assertEqual(img.size, size, platform)

    def test_offer_line_names_more_than_the_classics(self):
        for item in ("Audiobooks", "Science & facts", "Learning tracks", "Classroom"):
            self.assertIn(item, OFFER)

    def test_icon_is_square_and_emblem_untouched_in_colour(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = square_icon(LOGO, Path(tmp) / "i.png", size=512, background=None)
            with Image.open(out) as img:
                self.assertEqual(img.size, (512, 512))
                self.assertEqual(img.mode, "RGBA")
                self.assertEqual(img.getpixel((0, 0))[3], 0)

    def test_emblem_box_excludes_the_wordmark(self):
        with Image.open(LOGO) as logo:
            alpha = logo.convert("RGBA").split()[3]
            right_edge = EMBLEM_BOX[2]
            column = [alpha.getpixel((right_edge, y)) for y in range(logo.height)]
            self.assertEqual(max(column), 0)


if __name__ == "__main__":
    unittest.main()
