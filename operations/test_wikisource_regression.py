"""Every earlier Wikisource packet rebuilds byte for byte from its pinned API response (spec 4.5, C1).

The regression set is every packet built by intake_wikisource (ruling F1): the 13 Bengali stories whose clearance
records list `books[slug].scan_pages`. Excluded, because intake_wikisource never produced their source.json:
- `bicharak` and `the-selfish-giant`: their clearance (`docs/evidence/publication-clearance-20261123.json`) lists
  no scan_pages; neither packet was built by intake_wikisource;
- `kshudhita-pashan-en`: a translation (intake_translation), whose source_ref names the Bengali original.
The duplicate kshudhita-pashan draft clearance lists the same scan pages as the approved record and is not rebuilt
twice.

Each packet converts with no book profile, through today's rules. A packet that no longer rebuilds is recorded in
EXCEPTIONS with its reason (ruling F19); no rule used without a profile may change to make it pass. On
29 November 2026 every packet rebuilt, so EXCEPTIONS is empty.

A packet corrected against its printed scan no longer equals the Wikisource text. Its rebuild is pinned to the sha256
of the packet as it was before the correction, and the packet may differ from that rebuild only in the paragraphs its
clearance record lists under `source_correction`.
"""
import hashlib
import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase, override_settings

from .management.commands.intake_wikisource import api_pages

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / 'operations/fixtures/wikisource'
# The approved ক্ষুধিত পাষাণ source differs from the Wikisource text only by the scan-verified correction of
# 27 Nov (two " না" insertions, operations/test_intake_wikisource.py); its rebuild must equal the 25 Nov text.
KSHUDHITA_PRE_CORRECTION = 'ab59291cb20526088d47abf99af52527c9d7d53f3c9f100912ecbc80d0215ccf'
# The packets as imported, before the scan corrections of 23 December 2026.
APAD_PRE_CORRECTION = '608da954c282463c233ebf1cc13f56439fd38485e306e9416da0f900df5f0991'
ATITHI_PRE_CORRECTION = '296eb7b040454ccee654df8f2c9b0c1a05ff983b05678df8ca6f1c250cef3eba'
DIDI_PRE_CORRECTION = 'a8cd23c7047a6fdd71d3fcb3284d5006e1d0de93edfd0d54cbe8c5683767fb86'
MADHYABARTINI_PRE_CORRECTION = 'e7ac05a994d3ce8c08d321b4270fff92ebfe6029ac4d1bacf0412fd9ebb538bd'
MANBHANJAN_PRE_CORRECTION = 'f7c887ccee0a9cfa9d9eb6f8bcda0c118cfa65bbc4c9521760ad03b46ff22266'
MEGH_O_ROUDRA_PRE_CORRECTION = '555131fb22a5e80900fd60e6c9a292a96c5fbefa90d24757b7b61eaccd0acd44'
NISHITHE_PRE_CORRECTION = '3588ecb5baf6e3b608e34750d86d0e9dfa113cf0a6b0ba53079a0a27d2b023a0'
PRATIHINGSA_PRE_CORRECTION = '57e97c32b37bc9969ae75af14de33df9ed8a5d0b01d634b3eea2ecd165b4338d'
PRAYASHCHITTA_PRE_CORRECTION = 'c715ae582e82d84ad389f325de0ab0d06f94cd2c1852c5027c5241cda62716bc'
SAMAPTI_PRE_CORRECTION = '1f3b9290ec0279ac782c45e62e61dadd6a949e1f7c1879a0c5bf89a2a1cfcf01'
THAKURDA_PRE_CORRECTION = '4ac1dc2115c3964e55e1644c8309fdc20c3ff0ddcc86b5d4a47a41f20d0b6833'
SHASTI_PRE_CORRECTION = '4700bc9c48c3e21dad0403a3328beb9ac6d8bc209663d0469fadfe5c04a92e43'

# A correction block replaced by a later one, kept in the frozen copy of the files as they were: ক্ষুধিত পাষাণ's two
# " না" insertions of 27 Nov (paragraphs 6 and 37).
EARLIER_CORRECTIONS = {'kshudhita-pashan': ['operations/fixtures/kshudhita-correction-20261127/docs/evidence/'
                                           'publication-clearance-kshudhita-pashan-draft.json']}

# slug: (clearance record, page labels whose end hyphen is kept, expected sha256 or None for the manifest's).
# keep_hyphen_after comes from the clearance review notes: only ক্ষুধিত পাষাণ keeps one (মাশুল-কালেক্টরের, after
# ১৭৫); every other record says "every page-end hyphen rejoins a single word (none kept)" or "no page-end hyphens".
PACKETS = {
    'apad': ('publication-clearance-apad-draft.json', (), APAD_PRE_CORRECTION),
    'atithi': ('publication-clearance-atithi-draft.json', (), ATITHI_PRE_CORRECTION),
    'didi': ('publication-clearance-didi-draft.json', (), DIDI_PRE_CORRECTION),
    'kabuliwala': ('publication-clearance-kabuliwala-draft.json', (), None),
    'kshudhita-pashan': ('publication-clearance-kshudhita-pashan.json', ('১৭৫',), KSHUDHITA_PRE_CORRECTION),
    'madhyabartini': ('publication-clearance-madhyabartini-draft.json', (), MADHYABARTINI_PRE_CORRECTION),
    'manbhanjan': ('publication-clearance-manbhanjan-draft.json', (), MANBHANJAN_PRE_CORRECTION),
    'megh-o-roudra': ('publication-clearance-megh-o-roudra-draft.json', (), MEGH_O_ROUDRA_PRE_CORRECTION),
    'nishithe': ('publication-clearance-nishithe-draft.json', (), NISHITHE_PRE_CORRECTION),
    'pratihingsa': ('publication-clearance-pratihingsa-draft.json', (), PRATIHINGSA_PRE_CORRECTION),
    'prayashchitta': ('publication-clearance-prayashchitta-draft.json', (), PRAYASHCHITTA_PRE_CORRECTION),
    'samapti': ('publication-clearance-samapti-draft.json', (), SAMAPTI_PRE_CORRECTION),
    'shasti': ('publication-clearance-shasti-draft.json', (), SHASTI_PRE_CORRECTION),
    'thakurda': ('publication-clearance-thakurda-draft.json', (), THAKURDA_PRE_CORRECTION),
}
# slug: reason. A named, reasoned exception for a packet today's converter cannot rebuild (ruling F19).
EXCEPTIONS = {}
NEW_SETS = {'kathamala-1877', 'townsend-routledge'}  # the Aesop fixtures; pinned by their own tasks


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _paragraphs(packet):
    """{(unit key, ordinal from 1): paragraph}, with each unit's own fields under ordinal 0."""
    out = {}
    for unit in packet['units']:
        out[unit['key'], 0] = {k: v for k, v in unit.items() if k != 'paragraphs'}
        out.update({(unit['key'], n): paragraph for n, paragraph in enumerate(unit['paragraphs'], 1)})
    return out


def _recorded(slug):
    """The (unit key, ordinal) pairs that the title's clearance records list as corrected."""
    paths = [ROOT / 'docs/evidence' / f'publication-clearance-{slug}-draft.json']
    paths += [ROOT / path for path in EARLIER_CORRECTIONS.get(slug, [])]
    out = set()
    for path in paths:
        correction = _load(path)['books'][slug]['source_correction']
        out |= {(c['unit_key'], c['paragraph_ordinal']) for c in correction['changes']}
    return out


class EarlierPacketRegressionTests(TestCase):
    def test_the_regression_set_is_every_earlier_fixture(self):
        fixtures = {p.name[:-len('-api-pages.json')] for p in FIXTURES.glob('*-api-pages.json')}
        self.assertEqual(fixtures - NEW_SETS, set(PACKETS))
        self.assertEqual(len(PACKETS), 14)
        self.assertFalse(set(EXCEPTIONS) - set(PACKETS))
        # bicharak and the-selfish-giant: their clearance (publication-clearance-20261123.json) lists no scan pages.
        books = _load(ROOT / 'docs/evidence/publication-clearance-20261123.json')['books']
        for excluded in ('bicharak', 'the-selfish-giant'):
            with self.subTest(excluded=excluded):
                self.assertNotIn(excluded, PACKETS)
                self.assertNotIn('scan_pages', books[excluded])
        translation = _load(ROOT / 'library/intake/kshudhita-pashan-en/manifest.json')
        self.assertEqual(translation['edition']['language'], 'en')
        self.assertNotIn('kshudhita-pashan-en', PACKETS)

    def test_fixture_revisions_are_the_clearance_scan_pages(self):
        for slug, (record, _keep, _sha) in PACKETS.items():
            with self.subTest(slug=slug):
                book = _load(ROOT / 'docs/evidence' / record)['books'][slug]
                pages = api_pages(_load(FIXTURES / f'{slug}-api-pages.json'))
                self.assertEqual([(p['page'], p['revision'], p['quality']) for p in pages],
                                 [(p['page'], p['revision'], p['quality']) for p in book['scan_pages']])

    def test_every_earlier_packet_rebuilds_byte_for_byte(self):
        for slug, (record, keep, pinned) in PACKETS.items():
            with self.subTest(slug=slug):
                if slug in EXCEPTIONS:
                    self.skipTest(f'{slug}: {EXCEPTIONS[slug]}')
                manifest = _load(ROOT / 'library/intake' / slug / 'manifest.json')
                book = _load(ROOT / 'docs/evidence' / record)['books'][slug]
                self.assertEqual(manifest['edition']['language'], 'bn')
                args = ['intake_wikisource', slug, '--api-json', str(FIXTURES / f'{slug}-api-pages.json'),
                        '--title', manifest['work']['title'], '--source-ref', manifest['provenance']['source_ref'],
                        '--source-edition', manifest['provenance']['source_edition'],
                        '--house', manifest['work']['house'], '--description', manifest['edition']['description'],
                        '--first-published', str(book['first_published']), '--author-died', str(book['author_died'])]
                for creator in manifest['work']['creators']:
                    args += ['--creator', creator]
                for label in keep:
                    args += ['--keep-hyphen-after', label]
                with tempfile.TemporaryDirectory() as directory, override_settings(BASE_DIR=Path(directory)):
                    call_command(*args, '--root', directory, '--write', stdout=StringIO())
                    made = (Path(directory) / 'library/intake' / slug / 'source.json').read_bytes()
                self.assertEqual(hashlib.sha256(made).hexdigest(), pinned or manifest['source']['sha256'])
                current = (ROOT / 'library/intake' / slug / 'source.json').read_bytes()
                if pinned is None:
                    self.assertEqual(made, current)
                    continue
                self.assertEqual(hashlib.sha256(current).hexdigest(), manifest['source']['sha256'])
                old, new = json.loads(made), json.loads(current)
                self.assertEqual({k: v for k, v in old.items() if k != 'units'},
                                 {k: v for k, v in new.items() if k != 'units'})
                old, new = _paragraphs(old), _paragraphs(new)
                self.assertEqual(set(old), set(new), 'a correction may not add or remove a paragraph')
                changed = {key for key in old if old[key] != new[key]}
                self.assertTrue(changed)
                self.assertEqual(changed - _recorded(slug), set(), 'changed, but not in any source_correction record')
