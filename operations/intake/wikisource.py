"""Reusable Wikisource intake: validated page wikitext to a reviewable book packet.

Pure functions, no network. The conversion rules are the ones recorded for the
ক্ষুধিত পাষাণ packet (library/intake/kshudhita-pashan/manifest.json provenance.source_edition).
The output is a draft: the clearance record stays DRAFT_PENDING_OWNER_APPROVAL and nothing here
publishes or approves anything.
"""
import datetime
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from library.term_check import screen
from operations.book_source import MANIFEST_SCHEMA, SOURCE_SCHEMA, read_source_bytes, validate_manifest

BREAK = '\x00'
NOINCLUDE = re.compile(r'<noinclude>.*?</noinclude>', re.S)
MARKUP = re.compile(r'\{\{|\}\}|\[\[|\]\]|\{\||\|\}|</?[A-Za-z!][^>]*>|\'\'|&[A-Za-z#0-9]+;')
CLEARANCE_SCHEMA = 'earnalism.publication-clearance-evidence.v1'
# Wikisource site host: (language of the transcription, its name in the licence attribution).
SITES = {'bn.wikisource.org': ('bn', 'Bengali Wikisource'), 'en.wikisource.org': ('en', 'English Wikisource')}
LICENCE_NOTE = ('Wikisource transcription layer reused under CC BY-SA 4.0 with attribution; '
                'ShareAlike applies to the delivered transcription only.')


class IntakeError(ValueError):
    def __init__(self, code, detail=''):
        super().__init__(f'{code}: {detail}' if detail else code)
        self.code = code


VERSE_MARK, HEADING_MARK, LINE_SEP, NOTE_MARK, SPLIT_MARK = '\x01', '\x02', '\x03', '\x04', '\x05'
CONTROLS = re.compile('[\x00-\x05]')
# An author's footnote: plain text only, no attributes or nested markup.
REF = re.compile(r'<ref>([^<>{}\[\]|]*)</ref>')
POEM = re.compile(r'\{\{Block center\|<poem>(.*?)</poem>\}\}', re.S)
# A poem continued over a page break: it opens at the very end of one page and closes at the very start of the next.
POEM_OPEN_AT_END = re.compile(r'\{\{[Bb]lock center/s\}\}<poem>([^<>{}]*?)</poem>\s*\Z')
POEM_CLOSE_AT_START = re.compile(r'\A\s*<poem>([^<>{}]*?)</poem>\{\{[Bb]lock center/e\}\}')
RULE_LINE = re.compile(r'^[ \t]*\{\{rule\|[^{}\n]*\}\}[ \t]*$', re.M)
RULE_BREAK = '\n\n' + BREAK + '\n\n'  # a rule is a break and also separates blocks it touches by one newline
CENTER_LINE = re.compile(
    r'(?:(?<=\n\n)|\A)[ \t]*\{\{(?:center|c)\|([^{}|<>\n\[\]]+?)\}\}[ \t]*(?=\n[ \t]*\n|\n*\Z)')
BOOK_END_MARKERS = ('{{কেন্দ্র|সম্পূর্ণ।}}', '{{কেন্দ্র|সমাপ্ত।}}')
BOOK_END_MARKER = BOOK_END_MARKERS[0]
BOOK_END = re.compile(r'(?:(?<=\n)|\A)(?:[ \t]*\{\{rule\|[^{}\n]*\}\}\s*)?(?:'
                      + '|'.join(map(re.escape, BOOK_END_MARKERS)) + r')\s*\Z')
# A bare centred line is a section heading only when it names a section; any other centred line is a sung or
# quoted line and becomes verse.
SECTION_NAME = re.compile(r'\S+ পরিচ্ছেদ।?|পরিশিষ্ট।?')
HEADING_TEXT =r'([^{}|<>\n]+?)'
HEADING = re.compile(
    r'(?:(?<=\n\n)|\A)[ \t]*(?:\{\{কেন্দ্র\|\{\{larger\|' + HEADING_TEXT + r'\}\}\}\}'
    r'|\{\{কেন্দ্র\|' + HEADING_TEXT + r'\}\}|\{\{larger\|' + HEADING_TEXT + r'\}\})[ \t]*(?=\n[ \t]*\n|\n*\Z)')
COLLECTION_HEADER = r'\{\{কেন্দ্র\|\{\{x-larger\|গল্প-দশক।\}\}\}\}\s*'


# কথা-চতুষ্টয় (1894) opening page: the collection name, then the story title and its first section heading, each
# followed by a decorative ornament cropped from the scan. The ornaments carry no text and are dropped with the title.
KC_ORNAMENT = (r'\{\{কেন্দ্র\|\[\[File:কথা-চতুষ্টয় - রবীন্দ্রনাথ ঠাকুর \(page \d+ crop \d+\)\.jpg\|\d+px\]\]\}\}')
KC_HEADER = r'\{\{কেন্দ্র\|\{\{xxxx-larger\|কথা-চতুষ্টয়।\}\}\}\}\s*' + KC_ORNAMENT + r'\s*'


def _title_pattern(title):
    t = re.escape(title) + '।?'
    return re.compile(r'(?:' + COLLECTION_HEADER + r'\{\{কেন্দ্র\|\{\{larger\|' + t + r'\}\}\}\}'
                      r'|\{\{কেন্দ্র\|\{\{x-larger\|' + t + r'\}\}\}\}'
                      r'|' + KC_HEADER + r'\{\{কেন্দ্র\|\{\{xx-larger\|' + t + r'\}\}\}\}\s*' + KC_ORNAMENT
                      + r'\s*\{\{কেন্দ্র\|\{\{x-larger\|(?P<h>' + HEADING_TEXT[1:-1] + r')\}\}\}\}\s*' + KC_ORNAMENT
                      + r'|\{\{কেন্দ্র\|\{\{xx-larger\|' + t + r'\}\}\}\}'
                      # Visva-Bharati Galpaguchchha: the bold extra-large centred title
                      + r"|\{\{কেন্দ্র\|\{\{xx-larger\|'''" + t + r"'''\}\}\}\})")


def _title_removed(match):
    """Drop the title block; a section heading inside it stays, as its own heading block."""
    return '{{কেন্দ্র|' + match.group('h') + '}}\n\n' if match.group('h') else ''


def _verse(match):
    lines = [line.strip() for line in match.group(1).split('\n')]
    if not lines or not all(lines):
        raise IntakeError('UNKNOWN_MARKUP', 'poem with an empty line')
    for line in lines:
        found = MARKUP.search(line)
        if found:
            raise IntakeError('UNKNOWN_MARKUP', found.group(0))
    return BREAK + VERSE_MARK + LINE_SEP.join(lines) + VERSE_MARK + BREAK


def _heading(match):
    bare = match.group(2)
    if bare is not None and not SECTION_NAME.fullmatch(bare):
        return BREAK + VERSE_MARK + bare.strip() + VERSE_MARK + BREAK
    return BREAK + HEADING_MARK + next(g for g in match.groups() if g is not None) + HEADING_MARK + BREAK


def _center(match):
    return BREAK + VERSE_MARK + match.group(1).strip() + VERSE_MARK + BREAK


def _page_text(page, title, first, last=False):
    text = NOINCLUDE.sub('', page['wikitext']).replace('\ufeff', '')
    found = CONTROLS.search(text)
    if found:
        raise IntakeError('UNKNOWN_MARKUP', repr(found.group(0)))
    return _rules(text, title, first, last)


def _rules(text, title, first, last):
    """The recorded conversion rules for one page's text (the title is looked for on the first page only)."""
    if first:
        text, found = _title_pattern(title).subn(_title_removed, text, count=1)
        if not found:
            raise IntakeError('TITLE_LINE_MISSING', title)
    if last:
        text = BOOK_END.sub('', text)
    for marker in BOOK_END_MARKERS:
        if marker in text:
            raise IntakeError('UNKNOWN_MARKUP', marker)
    text = REF.sub(lambda m: NOTE_MARK + m.group(1) + NOTE_MARK, text)
    text = POEM.sub(_verse, text)
    text = POEM_OPEN_AT_END.sub(lambda m: _verse(m)[:-2] + SPLIT_MARK, text)
    text = POEM_CLOSE_AT_START.sub(lambda m: SPLIT_MARK + _verse(m)[2:], text)
    text = RULE_LINE.sub(RULE_BREAK, text)
    text = CENTER_LINE.sub(_center, text)
    text = HEADING.sub(_heading, text)
    closed = bool(re.search(r'\{\{nop\}\}\s*\Z', text))
    text = text.replace('{{nop}}', '')
    text = re.sub(r'\{\{gap\}\}|\n[ \t]*\n', BREAK, text).strip()
    return text + BREAK if closed else text


def pages_to_paragraphs(pages, *, title, keep_hyphen_after=frozenset()):
    """Join validated pages into [{"kind", "text"}] paragraphs using the recorded conversion rules."""
    if not pages:
        raise IntakeError('NO_PAGES')
    unknown = set(keep_hyphen_after) - {page.get('page') for page in pages}
    if unknown:
        raise IntakeError('UNKNOWN_PAGE_LABEL', ', '.join(sorted(unknown)))
    return _join(pages, lambda index, page: _page_text(page, title, index == 0, index == len(pages) - 1),
                 keep_hyphen_after)


def _join(pages, page_text, keep_hyphen_after):
    """The page-join and block rules shared by the no-profile path and each unit of a profiled book."""
    stream = ''
    for index, page in enumerate(pages):
        if page.get('quality') != 4:
            raise IntakeError('PAGE_NOT_VALIDATED', str(page.get('page')))
        text = page_text(index, page)
        if stream.endswith(SPLIT_MARK) or text.startswith(SPLIT_MARK):
            if not (stream.endswith(SPLIT_MARK) and text.startswith(SPLIT_MARK)):
                raise IntakeError('UNKNOWN_MARKUP', 'block center/s')
            stream, text = stream[:-1] + LINE_SEP, text[1:]
        elif index and not text.startswith(BREAK) and not stream.endswith(BREAK):
            if stream.endswith('-'):
                if pages[index - 1]['page'] not in keep_hyphen_after:
                    stream = stream[:-1]
            else:
                stream += ' '
        stream += text
    paragraphs = []
    for part in stream.split(BREAK):
        if part.startswith(VERSE_MARK):
            paragraphs.append({'kind': 'verse', 'text': part[1:-1].replace(LINE_SEP, '\n')})
            continue
        kind = 'heading' if part.startswith(HEADING_MARK) else 'paragraph'
        notes = re.findall(NOTE_MARK + '(.*?)' + NOTE_MARK, part, re.S) if kind == 'paragraph' else []
        if kind == 'paragraph':
            part = re.sub(NOTE_MARK + '.*?' + NOTE_MARK, '', part, flags=re.S)
        text = ' '.join(part.strip(HEADING_MARK).split())
        if text:
            paragraphs.append({'kind': kind, 'text': text})
        for note in notes:
            note = ' '.join(note.split())
            if not note or not text:
                raise IntakeError('UNKNOWN_MARKUP', '<ref>')
            paragraphs.append({'kind': 'note', 'text': note})
    if not paragraphs:
        raise IntakeError('NO_TEXT')
    for paragraph in paragraphs:
        if NOTE_MARK in paragraph['text'] or SPLIT_MARK in paragraph['text']:
            raise IntakeError('UNKNOWN_MARKUP', '<ref>')
        found = MARKUP.search(paragraph['text'])
        if found:
            raise IntakeError('UNKNOWN_MARKUP', found.group(0))
    return paragraphs


def site_language(source_ref):
    """Return (language, site label) for a Wikisource source_ref; any other host is refused."""
    try:
        host = (urlsplit(source_ref).hostname or '').lower()
    except (TypeError, ValueError, AttributeError):
        host = ''
    if host not in SITES:
        raise IntakeError('SITE_UNSUPPORTED', host or repr(source_ref))
    return SITES[host]


def source_bytes(source):
    return (json.dumps(source, ensure_ascii=False, indent=1) + '\n').encode('utf-8')


def build_packet(slug, title, pages, *, source_ref, source_edition, house, description,
                 first_published, author_died, creators=None, today=None, keep_hyphen_after=frozenset(), language=None):
    """Return {"source", "manifest", "clearance"}.

    `creators` is needed by the manifest and is required at runtime; `today` is injectable for tests.
    `language` defaults to the Wikisource site of `source_ref` (site_language); the licence names that site.
    """
    if not creators:
        raise IntakeError('CREATORS_REQUIRED')
    site, site_label = site_language(source_ref)
    language = language or site
    today = today or datetime.date.today()
    paragraphs = pages_to_paragraphs(pages, title=title, keep_hyphen_after=frozenset(keep_hyphen_after))
    source = {'schema': SOURCE_SCHEMA, 'language': language, 'units': [{
        'key': 'chapter-001', 'title': title, 'kind': 'chapter',
        'paragraphs': paragraphs}]}
    manifest, clearance = _packet(
        slug, title, source, pages, source_ref=source_ref, source_edition=source_edition, house=house,
        description=description, first_published=first_published, author_died=author_died, creators=creators,
        today=today, site_label=site_label)
    return {'source': source, 'manifest': manifest, 'clearance': clearance}


def _packet(slug, title, source, pages, *, source_ref, source_edition, house, description, first_published,
            author_died, creators, today, site_label, extra_refs=()):
    """Return (manifest, clearance) for a validated source; `pages` are the scan pages the clearance records."""
    language = source['language']
    raw = source_bytes(source)
    read_source_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    screened = screen({'author_died': author_died, 'first_published': first_published}, today.year)
    verdict = screened['verdict']
    manifest = {
        'schema': MANIFEST_SCHEMA,
        'project_id': f'{slug}-wikisource-{today:%Y%m%d}',
        'work': {'slug': slug, 'title': title, 'creators': list(creators), 'house': house},
        'edition': {'slug': slug, 'language': language, 'title': title, 'description': description},
        'source': {'sha256': sha, 'bytes': len(raw), 'content_type': 'application/json', 'format': SOURCE_SCHEMA},
        'provenance': {
            'source_ref': source_ref,
            'source_edition': source_edition,
            'rights_note': (f'{creators[0]} died {author_died}; first published {first_published}. '
                            f'Term screen verdict for {today.year}: {verdict}. {LICENCE_NOTE} Draft: owner '
                            'approval of the clearance record and a cover with owner-held provenance are still required.'),
            'rights_evidence_refs': [f'reo-earnalism-maison:docs/evidence/publication-clearance-{slug}-draft.json',
                                     *extra_refs]}}
    validate_manifest(manifest)
    scan_pages = []
    for page in pages:
        entry = {'page': page['page'], 'revision': page['revision']}
        if page.get('timestamp'):
            entry['timestamp'] = page['timestamp']
        entry['quality'] = page['quality']
        scan_pages.append(entry)
    clearance = {
        'schema': CLEARANCE_SCHEMA,
        'status': 'DRAFT_PENDING_OWNER_APPROVAL',
        'recorded_on': today.isoformat(),
        'owner_instruction': {'date': None, 'text': None,
                              'effect': 'Draft generated by intake_wikisource. No owner decision is recorded; nothing is cleared.'},
        'approval': {'approved': False, 'approved_on': None, 'approved_by': None,
                     'still_required': ['owner approval of this clearance record',
                                        'front/back cover with owner-held provenance']},
        'territories': list(screened['territory_terms']),
        'formats': ['reader'],
        'actions': ['read', 'preview'],
        'downloads': False,
        'audio_video': 'Not covered. Audio and video need their own production record.',
        'books': {slug: {
            'work': title,
            'author': creators[0],
            'author_died': author_died,
            'first_published': first_published,
            'source_edition': source_edition,
            'text_source_ref': source_ref,
            'text_source_licence': {
                'license': 'CC-BY-SA-4.0',
                'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/',
                'attribution': f'{title} by {creators[0]}; {site_label} transcription and its contributors.',
                'contributors_url': re.sub(r'&oldid=\d+', '&action=history', source_ref),
                'scope': 'Applies to the source-derived transcription and formatting only, not covers, Earnalism branding or software.'},
            'scan_pages': scan_pages,
            'source_sha256': sha,
            'source_bytes': len(raw),
            'territory_terms': screened['territory_terms'],
            'term_screen_verdict': verdict,
            'review_notes': ['Generated draft; read the text against the scan before approval.']}}}
    return manifest, clearance


# Multi-unit books (spec 4.1-4.4): one unit per printed heading, in contents order, under a named profile.
BOOK_SPEC_SCHEMA = 'earnalism.wikisource-book-spec.v1'
HELD_SCHEMA = 'earnalism.intake-held-units.v1'
SPECS = Path(__file__).resolve().parent / 'specs'
SPEC_KEYS = {'schema', 'book', 'site', 'index', 'page_title_prefix', 'story_pages', 'profile', 'units'}
SPEC_OPTIONAL = {'title_overrides', 'figures', 'transcription_notes'}
BENGALI_DIGITS = str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789')
HELD_RULE = ('A unit is included only when every scan page it occupies is validated (proofread level 4). A held '
             'unit is listed here with its pages and levels; its text is not converted and is not in the packet, '
             'its hash or its clearance.')


def _spec_error(detail):
    raise IntakeError('BOOK_SPEC_INVALID', detail)


def validate_book_spec(spec, name=None):
    if not isinstance(spec, dict):
        _spec_error('not an object')
    missing, extra = SPEC_KEYS - set(spec), set(spec) - SPEC_KEYS - SPEC_OPTIONAL
    if missing or extra:
        _spec_error(f'keys missing {sorted(missing)} extra {sorted(extra)}')
    if spec['schema'] != BOOK_SPEC_SCHEMA:
        _spec_error('schema')
    if name is not None and spec['book'] != name:
        _spec_error(f'book {spec["book"]!r} is not {name!r}')
    if spec['site'] not in SITES:
        _spec_error(f'site {spec["site"]!r}')
    for key in ('index', 'page_title_prefix', 'profile'):
        if not isinstance(spec[key], str) or not spec[key].strip():
            _spec_error(key)
    pages = spec['story_pages']
    if (not isinstance(pages, list) or len(pages) != 2 or not all(type(p) is int for p in pages)
            or not 1 <= pages[0] <= pages[1]):
        _spec_error('story_pages must be [first, last]')
    units = spec['units']
    if not isinstance(units, list) or not units:
        _spec_error('units')
    for expected, unit in enumerate(units, 1):
        if not isinstance(unit, dict) or set(unit) != {'number', 'title'}:
            _spec_error(f'unit {expected} keys')
        if type(unit['number']) is not int or unit['number'] != expected:
            _spec_error(f'unit numbers must run 1..N; found {unit["number"]!r} at {expected}')
        if not isinstance(unit['title'], str) or not unit['title'].strip() or unit['title'] != unit['title'].strip():
            _spec_error(f'unit {expected} title')
    overrides = spec.get('title_overrides', {})
    if not isinstance(overrides, dict):
        _spec_error('title_overrides')
    for number, override in overrides.items():
        if not (isinstance(number, str) and number.isdigit() and 1 <= int(number) <= len(units)
                and str(int(number)) == number):
            _spec_error(f'title_overrides key {number!r}')
        if (not isinstance(override, dict) or set(override) != {'title', 'reason'}
                or not all(isinstance(override[k], str) and override[k].strip() for k in ('title', 'reason'))):
            _spec_error(f'title_overrides {number}')
    # transcription_notes: {"<number>": "<note>"}: a suspected transcription error left unchanged (C5) and proposed to
    # the owner as a scan-verified source_correction; it reaches the review notes of the volume holding the unit.
    candidates = spec.get('transcription_notes', {})
    if not isinstance(candidates, dict):
        _spec_error('transcription_notes')
    for number, note in candidates.items():
        if not (_page_key(number) and int(number) <= len(units)) or not isinstance(note, str) or not note.strip():
            _spec_error(f'transcription_notes {number!r}')
    if 'figures' in spec:
        _validate_figures_spec(spec['figures'])
    return spec


def _page_key(key):
    return isinstance(key, str) and key.isdigit() and str(int(key)) == key and int(key) >= 1


def _validate_figures_spec(figures):
    """figures: {list_pages: [scan, ...], page_offset: scan - printed, file_page_overrides?, list_mismatches?}.

    file_page_overrides: {"<printed page>": {"file_page": n, "reason"}} for a figure whose file name gives another
    page; list_mismatches: {"<printed page>": {"list_title", "reason"}} for a List of Illustrations entry that names
    its fable in other words than the heading. Both accept only the exact recorded value.
    """
    if not isinstance(figures, dict) or not {'list_pages', 'page_offset'} <= set(figures) or set(figures) - {
            'list_pages', 'page_offset', 'file_page_overrides', 'list_mismatches'}:
        _spec_error('figures keys')
    pages = figures['list_pages']
    if (not isinstance(pages, list) or not pages or not all(type(p) is int and p >= 1 for p in pages)
            or pages != sorted(set(pages))):
        _spec_error('figures.list_pages')
    if type(figures['page_offset']) is not int or figures['page_offset'] < 0:
        _spec_error('figures.page_offset')
    for name, fields, kinds in (('file_page_overrides', {'file_page', 'reason'}, {'file_page': int}),
                                ('list_mismatches', {'list_title', 'reason'}, {})):
        entries = figures.get(name, {})
        if not isinstance(entries, dict):
            _spec_error(f'figures.{name}')
        for key, entry in entries.items():
            if not _page_key(key) or not isinstance(entry, dict) or set(entry) != fields:
                _spec_error(f'figures.{name} {key!r}')
            for field in fields:
                kind = kinds.get(field, str)
                value = entry[field]
                if kind is int and (type(value) is not int or value < 1):
                    _spec_error(f'figures.{name} {key} {field}')
                if kind is str and (not isinstance(value, str) or not value.strip()):
                    _spec_error(f'figures.{name} {key} {field}')


def load_book_spec(name):
    """Read and validate operations/intake/specs/<name>.json."""
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', name):
        raise IntakeError('BOOK_UNKNOWN', repr(name))
    path = SPECS / f'{name}.json'
    if not path.is_file():
        raise IntakeError('BOOK_UNKNOWN', name)
    try:
        spec = json.loads(path.read_text(encoding='utf-8'))
    except (UnicodeError, json.JSONDecodeError):
        _spec_error(f'{path.name} is not JSON')
    return validate_book_spec(spec, name)


def _scan_number(label):
    digits = str(label).translate(BENGALI_DIGITS)
    if not digits.isdigit():
        raise IntakeError('UNKNOWN_PAGE_LABEL', str(label))
    return int(digits)


def _title_key(title):
    """A title ignoring letter case, italics, spacing and a final full stop (C6); Æ is left as it is."""
    return ' '.join(title.replace("''", '').split()).rstrip('.।').strip().casefold()


def title_matches(printed, expected):
    """True when a printed heading equals a contents title ignoring case, italics, spacing and the final full stop."""
    return _title_key(printed) == _title_key(expected)


def _list_title_matches(entry, title):
    """A List of Illustrations entry omits the leading "The" (it is set once, at the head of the column)."""
    entry, title = _title_key(entry), _title_key(title)
    return entry == title or (title.startswith('the ') and entry == title[4:])


LIST_ROW_SKIP = re.compile(r'\{\||\|[-}]')


def list_of_illustrations(pages):
    """Map printed page to title from the List of Illustrations tables (Townsend scan 35-36, ruling F6).

    Each row is `| <The or blank> || <title> || <page>`; the title cell may carry a style attribute before a single
    `|`. The header row ({{sc|Page}}) is skipped. Anything else in a row fails with ILLUSTRATION_LIST_INVALID. The
    book's figures must name exactly the listed pages (_figure_titles), so a list that parses to nothing fails there.
    """
    entries = {}
    for page in pages:
        text = NOINCLUDE.sub('', page['wikitext'])
        for line in text.split('\n'):
            line = line.strip()
            if not line.startswith('|') or LIST_ROW_SKIP.match(line):
                continue
            cells = line[1:].split('||')
            if len(cells) < 2:
                raise IntakeError('ILLUSTRATION_LIST_INVALID', f'scan {page["page"]}: {line!r}')
            number = cells[-1].strip()
            if number == '{{sc|Page}}':
                continue
            title = cells[-2].rsplit('|', 1)[-1].strip()
            if not number.isdigit() or not title or MARKUP.search(title):
                raise IntakeError('ILLUSTRATION_LIST_INVALID', f'scan {page["page"]}: {line!r}')
            if int(number) in entries:
                raise IntakeError('ILLUSTRATION_LIST_INVALID', f'page {number} listed twice')
            entries[int(number)] = ' '.join(title.split())
    return entries


def _number(n, language):
    return str(n).translate(str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')) if language == 'bn' else str(n)


def _story_pages(pages, spec):
    first, last = spec['story_pages']
    by_number = {}
    for page in pages:
        number = _scan_number(page['page'])
        if first <= number <= last:
            if number in by_number:
                raise IntakeError('PAGES_INCOMPLETE', f'scan page {page["page"]} appears twice')
            by_number[number] = page
    missing = [n for n in range(first, last + 1) if n not in by_number]
    if missing:
        raise IntakeError('PAGES_INCOMPLETE', f'missing scan pages {missing}')
    return [by_number[n] for n in range(first, last + 1)]


def _parse_select(select, count):
    selected = set(select)
    unknown = sorted(n for n in selected if type(n) is not int or not 1 <= n <= count)
    if unknown:
        raise IntakeError('UNIT_UNKNOWN', ', '.join(map(str, unknown)))
    return selected


def pages_to_units(pages, spec, *, select, hold_ineligible, figures=None):
    """Split a profiled book into ([unit], [held]) (spec 4.2).

    Each unit is {"key": "fable-NNN", "title": "<n>. <title>", "kind": "chapter", "paragraphs"}; each held entry is
    {"number", "title", "scan_pages", "levels"}. For a profile with figures, `figures` maps a printed page to the
    image dict of the figure printed there (Task 7); a selected unit whose figure has no entry fails the build with
    FIGURES_REQUIRED, naming the missing pages (also on the error as `missing_figures`).
    """
    units, held = _book_units(pages, spec, select=select, hold_ineligible=hold_ineligible, figures=figures)
    return [{key: unit[key] for key in UNIT_KEYS} for unit in units], held


UNIT_KEYS = ('key', 'title', 'kind', 'paragraphs')


def _place_figures(texts, story, spec, profile):
    """Remove each figure line from the page texts and return {(page index, heading ordinal on that page): printed page}.

    A figure belongs to the next heading on the same page (FIGURE_UNPLACED otherwise). Its printed page is the scan
    page less figures.page_offset, and the page in its file name must equal it unless figures.file_page_overrides
    records exactly that file page (FIGURE_PAGE_MISMATCH otherwise).
    """
    figures_spec = spec.get('figures')
    if figures_spec is None:
        _spec_error(f'profile {spec["profile"]} needs figures')
    overrides = figures_spec.get('file_page_overrides', {})
    used, placed = set(), {}
    for index, text in enumerate(texts):
        label = story[index]['page']
        printed = _scan_number(label) - figures_spec['page_offset']
        starts = [match.start() for match in profile.heading.finditer(text)]
        for match in profile.figure.finditer(text):
            following = [k for k, start in enumerate(starts) if start >= match.end()]
            if not following:
                raise IntakeError('FIGURE_UNPLACED', f'scan {label}: no heading follows the figure on this page')
            if (index, following[0]) in placed:
                raise IntakeError('FIGURE_UNPLACED', f'scan {label}: two figures before one heading')
            file_page = int(match.group('page'))
            if file_page != printed:
                override = overrides.get(str(printed))
                if not override or override['file_page'] != file_page:
                    raise IntakeError('FIGURE_PAGE_MISMATCH', f'scan {label} is printed page {printed}; the figure '
                                      f'file names page {file_page}')
                used.add(str(printed))
            placed[(index, following[0])] = printed
        texts[index] = profile.figure.sub(lambda m: m.group('pre'), text)
    if set(overrides) - used:
        _spec_error(f'figures.file_page_overrides not used: {sorted(set(overrides) - used, key=int)}')
    return placed


def _illustration_list(pages, spec):
    by_number = {}
    for page in pages:
        by_number.setdefault(_scan_number(page['page']), page)
    wanted = spec['figures']['list_pages']
    missing = [n for n in wanted if n not in by_number]
    if missing:
        raise IntakeError('PAGES_INCOMPLETE', f'missing List of Illustrations scan pages {missing}')
    for n in wanted:
        if by_number[n].get('quality') != 4:
            raise IntakeError('PAGE_NOT_VALIDATED', str(by_number[n]['page']))
    return list_of_illustrations([by_number[n] for n in wanted])


def _figure_titles(found, placed, titles, entries, spec):
    """{position: (printed page, alt-text title)} after checking every figure against the List of Illustrations.

    The list and the figures must name the same pages, and each entry must name its figure's fable (allowing the
    omitted leading "The"), unless figures.list_mismatches records exactly that entry. The alt-text title is the
    list's printed title: the entry, with the column's "The" when the entry does not start with it (spec 5.1).
    """
    mismatches = spec['figures'].get('list_mismatches', {})
    pages = sorted(placed.values())
    if sorted(entries) != pages:
        raise IntakeError('FIGURE_LIST_MISMATCH', f'figures on pages without a list entry '
                          f'{sorted(set(pages) - set(entries))}; list entries without a figure '
                          f'{sorted(set(entries) - set(pages))}')
    ordinals, result, used = {}, {}, set()
    for position, (index, _match) in enumerate(found):
        k = ordinals[index] = ordinals.get(index, -1) + 1
        if (index, k) not in placed:
            continue
        page = placed[(index, k)]
        entry, title = entries[page], titles[position]
        if not _list_title_matches(entry, title):
            recorded = mismatches.get(str(page))
            if not recorded or recorded['list_title'] != entry:
                raise IntakeError('FIGURE_LIST_MISMATCH', f'{position + 1}. {title!r}: the figure on printed page '
                                  f'{page} is listed as {entry!r}')
            used.add(str(page))
        result[position] = (page, entry if entry.casefold().startswith('the ') else 'The ' + entry)
    if set(mismatches) - used:
        _spec_error(f'figures.list_mismatches not used: {sorted(set(mismatches) - used, key=int)}')
    return result


def _figures_by_page(figures, placed):
    if figures is None:
        return None
    if not isinstance(figures, dict):
        raise IntakeError('FIGURES_INVALID', 'not an object')
    result = {}
    for key, image in figures.items():
        page = key if type(key) is int else (int(key) if _page_key(key) else None)
        if page is None or page in result or not isinstance(image, dict):
            raise IntakeError('FIGURES_INVALID', repr(key))
        result[page] = image
    unknown = sorted(set(result) - set(placed.values()))
    if unknown:
        raise IntakeError('FIGURES_INVALID', f'no figure is printed on page(s) {unknown}')
    return result


def _book_units(pages, spec, *, select, hold_ineligible, figures=None):
    """pages_to_units, with each unit's contents number and scan pages kept for the clearance record.

    Every heading on the story pages is found with the profile's pattern and must equal the next contents title
    (or its override). A unit runs from its heading to the next heading; the next heading's page belongs to it only
    when text precedes that heading. A unit is eligible only when all its pages are at level 4. A selected unit
    that is not eligible fails with UNIT_HELD, or is reported as held with `hold_ineligible`; a held unit's text is
    never converted.
    """
    from .profiles import PROFILES
    validate_book_spec(spec)
    profile = PROFILES.get(spec['profile'])
    if profile is None:
        raise IntakeError('PROFILE_UNKNOWN', spec['profile'])
    if figures is not None and not profile.figures:
        raise IntakeError('FIGURES_UNSUPPORTED', spec['profile'])
    language = SITES[spec['site']][0]
    expected = spec['units']
    overrides = spec.get('title_overrides', {})
    selected = _parse_select(select, len(expected))
    story = _story_pages(pages, spec)
    texts = []
    for page in story:
        text = NOINCLUDE.sub('', page['wikitext']).replace('﻿', '')
        if profile.header is not None:
            text = profile.header.sub(lambda m: m.groupdict().get('keep') or '', text)
        texts.append(text)
    placed = _place_figures(texts, story, spec, profile) if profile.figure is not None else {}
    found = [(index, match) for index, text in enumerate(texts) for match in profile.heading.finditer(text)]
    titles = [overrides.get(str(unit['number']), {}).get('title', unit['title']) for unit in expected]
    for position, (index, match) in enumerate(found):
        label = story[index]['page']
        printed = ' '.join(match.group('t').split())
        if position >= len(titles):
            raise IntakeError('UNIT_ORDER_MISMATCH', f'page {label}: expected no further heading, found {printed!r}')
        if title_matches(printed, titles[position]):
            continue
        keys = [_title_key(t) for t in titles]
        if _title_key(printed) in keys or len(found) != len(titles):
            raise IntakeError('UNIT_ORDER_MISMATCH',
                              f'page {label}: expected {position + 1}. {titles[position]!r}, found {printed!r}')
        raise IntakeError('TITLE_TOC_MISMATCH',
                          f'{position + 1}: page {label} prints {printed!r}, the contents read {titles[position]!r}')
    if len(found) < len(titles):
        raise IntakeError('UNIT_ORDER_MISMATCH', f'page {story[-1]["page"]}: expected {len(found) + 1}. '
                          f'{titles[len(found)]!r}, found no further heading')
    figure_at = (_figure_titles(found, placed, titles, _illustration_list(pages, spec), spec)
                 if profile.figure is not None else {})
    images = _figures_by_page(figures, placed)
    missing_figures = []
    first_index, first_match = found[0]
    lead = ''.join(texts[:first_index]) + texts[first_index][:first_match.start()]
    if profile.rewrite(lead).strip():
        raise IntakeError('UNIT_ORDER_MISMATCH', f'page {story[first_index]["page"]}: text before the first heading')
    units, held = [], []
    for position, (index, match) in enumerate(found):
        number = position + 1
        if position + 1 < len(found):
            end_index, end_match = found[position + 1]
            tail = texts[end_index][:end_match.start()]
            if end_index > index and not re.sub(r'<section [^<>\n]*/>', '', tail).strip():
                end_index, end_cut = end_index - 1, None
            else:
                end_cut = end_match.start()
        else:
            end_index, end_cut = len(story) - 1, None
        span = list(range(index, end_index + 1))
        unit_pages = [story[i] for i in span]
        if number not in selected:
            continue
        if any(page.get('quality') != 4 for page in unit_pages):
            entry = {'number': number, 'title': titles[position], 'scan_pages': [p['page'] for p in unit_pages],
                     'levels': sorted({p.get('quality') for p in unit_pages})}
            if not hold_ineligible:
                raise IntakeError('UNIT_HELD', f'{number}. {titles[position]}: pages {entry["scan_pages"]} '
                                  f'levels {entry["levels"]}')
            held.append(entry)
            continue
        fragments, italics = [], 0
        for i in span:
            start = match.end() if i == index else 0
            stop = end_cut if (i == end_index and end_cut is not None) else len(texts[i])
            if profile.italics is not None:
                italics += len(profile.italics.findall(texts[i][start:stop]))
            fragments.append(dict(story[i], wikitext=profile.rewrite(texts[i][start:stop])))
        last_story = end_index == len(story) - 1

        def page_text(k, page, count=len(fragments), last_story=last_story):
            text = page['wikitext']
            found_control = CONTROLS.search(text)
            if found_control:
                raise IntakeError('UNKNOWN_MARKUP', repr(found_control.group(0)))
            return _rules(text, None, False, last_story and k == count - 1)

        body = _join(fragments, page_text, frozenset())
        figure = []
        if position in figure_at:
            figure_page, figure_title = figure_at[position]
            if images is None or figure_page not in images:
                missing_figures.append(figure_page)
            else:
                figure = [{'kind': 'figure', 'text': f'Harrison Weir engraving for "{figure_title}"',
                           'image': images[figure_page]}]
        units.append({'key': f'fable-{number:03d}', 'title': f'{_number(number, language)}. {titles[position]}',
                      'kind': 'chapter',
                      'paragraphs': [{'kind': 'heading', 'text': titles[position]}, *figure, *body],
                      'number': number, 'scan_pages': unit_pages, 'italics': italics,
                      'figure_page': figure_at[position][0] if position in figure_at else None})
    if missing_figures:
        error = IntakeError('FIGURES_REQUIRED', f'no image for the figure(s) on printed page(s) {missing_figures}')
        error.missing_figures = missing_figures
        raise error
    if not units:
        raise IntakeError('NO_UNITS_SELECTED', f'{len(held)} selected unit(s) held')
    return units, held


def build_book_packet(slug, book, pages, *, select, hold_ineligible, title, source_ref, source_edition, house,
                      description, first_published, author_died, creators, figures=None, today=None):
    """Return {"source", "manifest", "clearance", "held"} for a profiled multi-unit book (spec 4.4).

    `book` is a spec name (operations/intake/specs) or a validated spec dict. `held` is the held-units record
    (schema earnalism.intake-held-units.v1), or None when no selected unit is held.
    """
    if not creators:
        raise IntakeError('CREATORS_REQUIRED')
    spec = load_book_spec(book) if isinstance(book, str) else validate_book_spec(book)
    language, site_label = site_language(source_ref)
    if language != SITES[spec['site']][0]:
        raise IntakeError('SITE_UNSUPPORTED', f'source_ref is not on {spec["site"]}')
    today = today or datetime.date.today()
    units, held = _book_units(pages, spec, select=select, hold_ineligible=hold_ineligible, figures=figures)
    source = {'schema': SOURCE_SCHEMA, 'language': language, 'units': [
        {key: unit[key] for key in UNIT_KEYS} for unit in units]}
    used = {}
    for unit in units:
        for page in unit['scan_pages']:
            used[_scan_number(page['page'])] = page
    held_ref = f'reo-earnalism-maison:library/intake/{slug}/held_units.json'
    manifest, clearance = _packet(
        slug, title, source, [used[n] for n in sorted(used)], source_ref=source_ref, source_edition=source_edition,
        house=house, description=description, first_published=first_published, author_died=author_died,
        creators=creators, today=today, site_label=site_label, extra_refs=(held_ref,) if held else ())
    record = clearance['books'][slug]
    record['units'] = [{'key': unit['key'], 'number': unit['number'], 'title': unit['title'],
                        'scan_pages': [page['page'] for page in unit['scan_pages']]} for unit in units]
    from .profiles import PROFILES
    profile = PROFILES[spec['profile']]
    overrides = spec.get('title_overrides', {})
    notes = ['Generated draft; read the text against the scan before approval.',
             f'Units: {len(units)} of {len(spec["units"])} contents entries (book {spec["book"]}, profile '
             f'{spec["profile"]}); each unit is one printed heading, its title the contents number and the printed '
             'title, and its first block that heading.',
             'Text policy (C5): the level-4 transcription is reproduced exactly; a transcription error changes only '
             'through a scan-verified source_correction approved on the Monday page; an error in the printed book '
             'is kept.',
             'Not included (C8): front matter, the title pages and the contents.', *profile.review_notes]
    if profile.italics is not None:
        counted = [f'{unit["number"]} ({unit["italics"]})' for unit in units if unit['italics']]
        notes.append('Body italics (C7): the emphasis is dropped and its words kept; '
                     + ('occurrences by fable: ' + ', '.join(counted) + '.' if counted else 'none in this volume.'))
    for number in sorted(overrides, key=int):
        if int(number) in {unit['number'] for unit in units} or int(number) in {h['number'] for h in held}:
            notes.append(f'Title override {number} (C6): {overrides[number]["title"]!r}; {overrides[number]["reason"]}')
    candidates = spec.get('transcription_notes', {})
    for number in sorted(candidates, key=int):
        if int(number) in {unit['number'] for unit in units} or int(number) in {h['number'] for h in held}:
            notes.append(f'Transcription candidate {number} (C5, text unchanged; proposed source_correction for the '
                         f'owner): {candidates[number]}')
    if held:
        record['held_units_ref'] = held_ref
        notes.append(f'Held (not converted): {len(held)} selected unit(s) with a page below level 4: '
                     + ', '.join(str(h['number']) for h in held) + '. See held_units.json.')
    record['review_notes'] = notes
    held_doc = None
    if held:
        held_doc = {'schema': HELD_SCHEMA, 'slug': slug, 'rule': HELD_RULE,
                    'source_ref': source_ref, 'units': held}
    return {'source': source, 'manifest': manifest, 'clearance': clearance, 'held': held_doc}
