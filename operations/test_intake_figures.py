import io
import json
from pathlib import Path

from django.test import SimpleTestCase
from PIL import Image, ImageCms

from operations.intake import figures

BASE = figures.FIGURES_DIR


def sample(size=(800, 600), mode='RGB', icc=False):
    image = Image.new(mode, size, (250, 248, 240) if mode == 'RGB' else 250)
    for x in range(200, 500):
        for y in range(150, 400):
            if (x // 7 + y // 5) % 3 == 0:
                image.putpixel((x, y), (20, 20, 20) if mode == 'RGB' else 20)
    image.info['comment'] = 'secret'
    out = io.BytesIO()
    kwargs = {'icc_profile': ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()} if icc else {}
    image.save(out, 'PNG', **kwargs)
    return out.getvalue()


class CleanFigureTests(SimpleTestCase):
    def test_clean_is_deterministic(self):
        raw = sample()
        self.assertEqual(figures.clean_figure(raw), figures.clean_figure(raw))

    def test_clean_output_bounds(self):
        data, info = figures.clean_figure(sample((3000, 2000)))
        image = Image.open(io.BytesIO(data))
        self.assertLessEqual(max(image.size), 1200)
        self.assertEqual(image.mode, 'L')
        self.assertEqual(image.info, {})
        self.assertEqual((info['width'], info['height']), image.size)
        self.assertEqual(info['bytes'], len(data))
        self.assertEqual(info['sha256'], figures.sha256(data))
        self.assertIn('LANCZOS', info['derivation'])

    def test_icc_profile_and_info_stripped(self):
        raw = sample(icc=True)
        self.assertIn('icc_profile', Image.open(io.BytesIO(raw)).info)
        data, _ = figures.clean_figure(raw)
        image = Image.open(io.BytesIO(data))
        self.assertNotIn('icc_profile', image.info)
        self.assertEqual(image.info, {})

    def test_trims_blank_margin_and_never_enlarges(self):
        data, _ = figures.clean_figure(sample())
        size = Image.open(io.BytesIO(data)).size
        self.assertLess(size[0], 800)
        self.assertLess(size[1], 600)

    def test_oversized_input_refused(self):
        big = Image.new('L', (7000, 6000), 255)
        out = io.BytesIO()
        big.save(out, 'PNG')
        with self.assertRaises(figures.FigureError) as caught:
            figures.clean_figure(out.getvalue())
        self.assertEqual(caught.exception.code, 'FIGURE_TOO_LARGE')

    def test_unreadable_input_refused(self):
        with self.assertRaises(figures.FigureError) as caught:
            figures.clean_figure(b'not an image')
        self.assertEqual(caught.exception.code, 'FIGURE_UNREADABLE')


class CommittedFiguresTests(SimpleTestCase):
    def test_prepare_maps_50_pages(self):
        found = figures.prepare_figures(BASE / 'originals.json')
        self.assertEqual(len(found), 50)
        self.assertIn(53, found)
        self.assertNotIn(52, found)
        self.assertEqual(found[53]['provenance']['file_page'], 52)
        for page, image in found.items():
            self.assertEqual(image['path'], f'figures/p{page:03d}.png')
            self.assertLessEqual(max(image['width'], image['height']), 1200)
            self.assertRegex(image['provenance']['licence']['template'], r'PD')
            self.assertEqual(set(image['provenance']) & {'width', 'height', 'bytes', 'sha256'}, set())
            self.assertIn('original_sha256', image['provenance'])

    def test_names_cover_the_seven_townsend_files(self):
        originals = json.loads((BASE / 'originals.json').read_text(encoding='utf-8'))['figures']
        self.assertEqual(sum('(Townsend).png' in entry['file'] for entry in originals.values()), 7)
        self.assertEqual(sum('(Townshend).png' in entry['file'] for entry in originals.values()), 43)

    def test_cleaned_files_are_reproducible(self):
        files, document = figures.clean_all(BASE)
        committed = json.loads((BASE / 'cleaned.json').read_text(encoding='utf-8'))
        self.assertEqual(document, committed)
        for name, data in files.items():
            self.assertEqual((BASE / 'cleaned' / name).read_bytes(), data)
