"""Weir engravings for the Townsend/Routledge Aesop: deterministic cleaning and the page-to-image map (Task 7).

Originals are committed under operations/fixtures/wikisource/townsend-figures/originals with originals.json (Commons
title, file-page revision, licence template text, sha256, bytes, dimensions). `clean_figure` is a pure function of the
original bytes and the parameters below; `prepare_figures` joins the cleaned files to their provenance, keyed by
PRINTED page (the crop named "Page 52" sits on scan 59 = printed page 53, so it is keyed 53).
"""
import hashlib
import io
import json
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

Image.MAX_IMAGE_PIXELS = 40_000_000

MAX_SIDE = 1200
DARK = 245
MARGIN = 0.02
AUTOCONTRAST_CUTOFF = 0.5
DERIVATION = (
    'Pillow: ImageOps.grayscale; ImageOps.autocontrast(cutoff=0.5); ImageFilter.MedianFilter(3); trim to the '
    'bounding box of pixels darker than 245 plus a 2% margin; long side scaled down to at most 1200 px with '
    'LANCZOS (never enlarged); PNG optimize=True, no metadata')
FIGURES_DIR = Path(__file__).resolve().parent.parent / 'fixtures/wikisource/townsend-figures'


class FigureError(Exception):
    def __init__(self, code, detail=''):
        super().__init__(f'{code}: {detail}' if detail else code)
        self.code = code
        self.detail = detail


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def clean_figure(raw):
    """Return (png bytes, {width, height, sha256, bytes, derivation}); the same input always gives the same bytes."""
    try:
        image = Image.open(io.BytesIO(raw))
        if image.width * image.height > Image.MAX_IMAGE_PIXELS:
            raise FigureError('FIGURE_TOO_LARGE', f'{image.width}x{image.height}')
        image.load()
    except FigureError:
        raise
    except Image.DecompressionBombError as exc:
        raise FigureError('FIGURE_TOO_LARGE', str(exc)) from exc
    except Exception as exc:
        raise FigureError('FIGURE_UNREADABLE', str(exc)) from exc
    if image.mode in ('RGBA', 'LA', 'P'):
        rgba = image.convert('RGBA')
        flat = Image.new('RGBA', rgba.size, (255, 255, 255, 255))
        flat.alpha_composite(rgba)
        image = flat.convert('RGB')
    gray = ImageOps.grayscale(image)
    gray = ImageOps.autocontrast(gray, cutoff=AUTOCONTRAST_CUTOFF)
    gray = gray.filter(ImageFilter.MedianFilter(3))
    box = gray.point(lambda v: 255 if v < DARK else 0).getbbox()
    if box is not None:
        mx, my = round(gray.width * MARGIN), round(gray.height * MARGIN)
        box = (max(box[0] - mx, 0), max(box[1] - my, 0), min(box[2] + mx, gray.width), min(box[3] + my, gray.height))
        gray = gray.crop(box)
    longest = max(gray.size)
    if longest > MAX_SIDE:
        scale = MAX_SIDE / longest
        gray = gray.resize((max(round(gray.width * scale), 1), max(round(gray.height * scale), 1)), Image.LANCZOS)
    gray.info = {}  # no ICC profile, text or other metadata survives
    out = io.BytesIO()
    gray.save(out, 'PNG', optimize=True, icc_profile=None)
    data = out.getvalue()
    return data, {'width': gray.width, 'height': gray.height, 'sha256': sha256(data), 'bytes': len(data),
                  'derivation': DERIVATION}


def prepare_figures(originals_json):
    """{printed page: image dict} for Task 3 (path, sha256, bytes, width, height, content_type) plus provenance.

    `originals_json` is the path of originals.json; cleaned.json sits beside the originals/ and cleaned/ folders.
    Every entry is checked against the committed files.
    """
    originals_path = Path(originals_json)
    base = originals_path.parent
    originals = json.loads(originals_path.read_text(encoding='utf-8'))['figures']
    cleaned = json.loads((base / 'cleaned.json').read_text(encoding='utf-8'))['figures']
    if set(originals) != set(cleaned):
        raise FigureError('FIGURES_MISMATCH', 'originals.json and cleaned.json name different pages')
    result = {}
    for key in sorted(originals, key=int):
        page = int(key)
        original, derived = originals[key], cleaned[key]
        for folder, entry in (('originals', original), ('cleaned', derived)):
            data = (base / folder / f'p{page:03d}.png').read_bytes()
            if sha256(data) != entry['sha256']:
                raise FigureError('FIGURE_HASH_MISMATCH', f'{folder}/p{page:03d}.png')
        result[page] = {
            'path': f'figures/p{page:03d}.png', 'sha256': derived['sha256'], 'bytes': derived['bytes'],
            'width': derived['width'], 'height': derived['height'], 'content_type': 'image/png',
            'derivation': derived['derivation'],
            'provenance': {
                **{k: original[k] for k in ('file', 'file_page', 'source_url', 'commons_url', 'revision', 'licence',
                                            'sha1_matches_original', 'sha1')},
                'original_sha256': original['sha256'], 'original_bytes': original['bytes'],
                'original_width': original['width'], 'original_height': original['height']},
        }
    return result


def clean_all(base=FIGURES_DIR):
    """Clean every original under `base`; returns (files {name: bytes}, cleaned.json document)."""
    base = Path(base)
    originals = json.loads((base / 'originals.json').read_text(encoding='utf-8'))
    files, entries = {}, {}
    for key in sorted(originals['figures'], key=int):
        raw = (base / 'originals' / f'p{int(key):03d}.png').read_bytes()
        if sha256(raw) != originals['figures'][key]['sha256']:
            raise FigureError('FIGURE_HASH_MISMATCH', f'originals/p{int(key):03d}.png')
        data, info = clean_figure(raw)
        files[f'p{int(key):03d}.png'] = data
        entries[key] = info
    return files, {'schema': 'maison.townsend-figures.cleaned.v1', 'derivation': DERIVATION, 'figures': entries}
