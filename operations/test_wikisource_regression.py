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

# slug: (clearance record, page labels whose end hyphen is kept, expected sha256 or None for the manifest's).
# keep_hyphen_after comes from the clearance review notes: only ক্ষুধিত পাষাণ keeps one (মাশুল-কালেক্টরের, after
# ১৭৫); every other record says "every page-end hyphen rejoins a single word (none kept)" or "no page-end hyphens".
PACKETS = {
    'apad': ('publication-clearance-apad-draft.json', (), None),
    'atithi': ('publication-clearance-atithi-draft.json', (), None),
    'didi': ('publication-clearance-didi-draft.json', (), None),
    'kabuliwala': ('publication-clearance-kabuliwala-draft.json', (), None),
    'kshudhita-pashan': ('publication-clearance-kshudhita-pashan.json', ('১৭৫',), KSHUDHITA_PRE_CORRECTION),
    'madhyabartini': ('publication-clearance-madhyabartini-draft.json', (), None),
    'manbhanjan': ('publication-clearance-manbhanjan-draft.json', (), None),
    'megh-o-roudra': ('publication-clearance-megh-o-roudra-draft.json', (), None),
    'nishithe': ('publication-clearance-nishithe-draft.json', (), None),
    'pratihingsa': ('publication-clearance-pratihingsa-draft.json', (), None),
    'prayashchitta': ('publication-clearance-prayashchitta-draft.json', (), None),
    'samapti': ('publication-clearance-samapti-draft.json', (), None),
    'shasti': ('publication-clearance-shasti-draft.json', (), None),
    'thakurda': ('publication-clearance-thakurda-draft.json', (), None),
}
# slug: reason. A named, reasoned exception for a packet today's converter cannot rebuild (ruling F19).
EXCEPTIONS = {}
NEW_SETS = {'kathamala-1877', 'townsend-routledge'}  # the Aesop fixtures; pinned by their own tasks


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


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
                if pinned is None:
                    self.assertEqual(made, (ROOT / 'library/intake' / slug / 'source.json').read_bytes())
