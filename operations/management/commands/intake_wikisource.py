"""Build a book intake packet from a saved MediaWiki API response (no network).

  manage.py intake_wikisource <slug> --api-json pages.json --title ... --source-ref ...
      --source-edition ... --house golpo --description ... --first-published 1895 --author-died 1941
      --creator "..." [--keep-hyphen-after <page label>]... [--write]
  manage.py intake_wikisource <slug> --book <name> --select 1-16,40-44 [--hold-ineligible] --api-json ... (same
      metadata options) [--write]

With --book the pages are split into one unit per printed heading under the book spec
operations/intake/specs/<name>.json and its profile (spec 4.2); --select names the contents numbers to include.
A selected unit with a page below level 4 fails (UNIT_HELD) unless --hold-ineligible lists it in
library/intake/<slug>/held_units.json instead. --book cannot be combined with --keep-hyphen-after.

The language comes from the --source-ref host (bn.wikisource.org: bn, en.wikisource.org: en); any other host fails
with SITE_UNSUPPORTED.

Without --write it only reports. With --write it writes library/intake/<slug>/{source,manifest}.json
(plus held_units.json when a selected unit is held) and docs/evidence/publication-clearance-<slug>-draft.json
(status DRAFT_PENDING_OWNER_APPROVAL), then queues the
clearance draft on the Monday review page (operations.review; the output must be inside the repository).
"""
import json
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from core.api import DomainError
from operations import review
from operations.intake.wikisource import (
    IntakeError, build_book_packet, build_packet, load_book_spec, site_language, source_bytes)

ROOT = Path(__file__).resolve().parents[3]


def api_pages(data):
    pages = []
    try:
        for page in data['query']['pages']:
            revision = page['revisions'][0]
            pages.append({'page': page['title'].rsplit('/', 1)[-1], 'revision': revision['revid'],
                          'timestamp': revision.get('timestamp'),
                          'quality': (page.get('proofread') or {}).get('quality', 0),
                          'wikitext': revision['slots']['main']['content']})
    except (KeyError, IndexError, TypeError, AttributeError):
        raise IntakeError('API_RESPONSE_INVALID') from None
    return pages


def parse_select(text):
    """'1-16,40-44' -> {1..16, 40..44}."""
    numbers = set()
    for part in (text or '').split(','):
        match = re.fullmatch(r'\s*(\d+)\s*(?:-\s*(\d+)\s*)?', part)
        if not match:
            raise IntakeError('SELECT_INVALID', repr(text))
        first, last = int(match.group(1)), int(match.group(2) or match.group(1))
        if not 1 <= first <= last:
            raise IntakeError('SELECT_INVALID', repr(part))
        numbers.update(range(first, last + 1))
    return numbers


def check_page_titles(data, prefix):
    for page in data['query']['pages']:
        if not page['title'].startswith(prefix):
            raise IntakeError('PAGE_TITLE_MISMATCH', page['title'])


class Command(BaseCommand):
    help = 'Build a Wikisource book intake packet and clearance draft from a saved API response.'

    def add_arguments(self, parser):
        parser.add_argument('slug')
        parser.add_argument('--api-json', required=True)
        parser.add_argument('--title', required=True)
        parser.add_argument('--source-ref', required=True)
        parser.add_argument('--source-edition', required=True)
        parser.add_argument('--house', required=True)
        parser.add_argument('--description', required=True)
        parser.add_argument('--first-published', type=int, required=True)
        parser.add_argument('--author-died', type=int, required=True)
        parser.add_argument('--creator', action='append', required=True)
        parser.add_argument('--keep-hyphen-after', action='append', default=[], metavar='PAGE')
        parser.add_argument('--book', help='Book spec name (operations/intake/specs/<name>.json): one unit per heading.')
        parser.add_argument('--select', help='With --book: contents numbers to include, e.g. 1-16,40-44.')
        parser.add_argument('--hold-ineligible', action='store_true',
                            help='With --book: record selected units with a page below level 4 as held.')
        parser.add_argument('--write', action='store_true')
        parser.add_argument('--replace', action='store_true', help='Overwrite an existing packet or clearance draft.')
        parser.add_argument('--root', default=str(ROOT), help='Repository root to write under (tests).')

    def handle(self, *args, **o):
        slug = o['slug']
        book = o['book']
        if book is None and (o['select'] is not None or o['hold_ineligible']):
            raise CommandError('BOOK_REQUIRED: --select and --hold-ineligible need --book')
        if book is not None and o['keep_hyphen_after']:
            raise CommandError('BOOK_OPTION_CONFLICT: --keep-hyphen-after is for the single-unit path')
        if book is not None and o['select'] is None:
            raise CommandError('SELECT_REQUIRED: --book needs --select')
        try:
            language, _site = site_language(o['source_ref'])
            data = json.loads(Path(o['api_json']).read_text(encoding='utf-8'))
            if book is None:
                packet = build_packet(
                    slug, o['title'], api_pages(data), source_ref=o['source_ref'],
                    source_edition=o['source_edition'], house=o['house'], description=o['description'],
                    first_published=o['first_published'], author_died=o['author_died'],
                    creators=o['creator'], keep_hyphen_after=frozenset(o['keep_hyphen_after']), language=language)
            else:
                spec = load_book_spec(book)
                pages = api_pages(data)
                check_page_titles(data, spec['page_title_prefix'])
                packet = build_book_packet(
                    slug, spec, pages, select=parse_select(o['select']), hold_ineligible=o['hold_ineligible'],
                    title=o['title'], source_ref=o['source_ref'], source_edition=o['source_edition'],
                    house=o['house'], description=o['description'], first_published=o['first_published'],
                    author_died=o['author_died'], creators=o['creator'])
        except (IntakeError, ValueError, OSError) as error:
            raise CommandError(str(error)) from error
        manifest = packet['manifest']
        units = packet['source']['units']
        held = packet.get('held')
        shape = (f"{len(units[0]['paragraphs'])} paragraphs" if book is None else
                 f"{len(units)} units, {sum(len(u['paragraphs']) for u in units)} paragraphs, "
                 f"{len(held['units']) if held else 0} held")
        self.stdout.write(
            f"{slug} (language {language}): {shape}, "
            f"sha256 {manifest['source']['sha256']}, {manifest['source']['bytes']} bytes, "
            f"term screen {packet['clearance']['books'][slug]['term_screen_verdict']}")
        if not o['write']:
            self.stdout.write('Dry run; pass --write to write the packet and the clearance draft.')
            return
        root = Path(o['root'])
        packet_dir = root / 'library' / 'intake' / slug
        evidence = root / 'docs' / 'evidence' / f'publication-clearance-{slug}-draft.json'
        try:
            review.review_ref(evidence)  # refuse before writing anything the review page could not show
        except DomainError as error:
            raise CommandError(f'{error.code}: {error.message}') from error
        if not o['replace'] and (packet_dir.exists() or evidence.exists()):
            raise CommandError(f'PACKET_EXISTS: {packet_dir} or {evidence} already exists; pass --replace to overwrite')
        packet_dir.mkdir(parents=True, exist_ok=True)
        evidence.parent.mkdir(parents=True, exist_ok=True)
        (packet_dir / 'source.json').write_bytes(source_bytes(packet['source']))
        written = [(packet_dir / 'manifest.json', manifest), (evidence, packet['clearance'])]
        if held:
            written.append((packet_dir / 'held_units.json', held))
        for path, value in written:
            path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        item, = review.queue_files([('clearance', evidence, {'edition_slug': slug, 'title': o['title']})])
        self.stdout.write(f'Wrote {packet_dir} and {evidence}; queued for review ({item.pk})')
