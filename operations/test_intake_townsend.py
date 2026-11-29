"""Townsend, Three Hundred Æsop's Fables (Routledge printing): the townsend-routledge profile, printed-heading titles
and Weir figure placement (spec 4.3, 5.1, 5.3; Task 3; preflight rulings F3-F6). Inline page fixtures are modelled
on scan pages 35, 37, 38, 39, 41, 49, 51-52, 59, 63, 75-76, 141, 164, 176, 179 and 194; the last tests read the
committed fixture operations/fixtures/wikisource/townsend-routledge-api-pages.json.
"""
import datetime
import json
import re
from pathlib import Path

from django.test import SimpleTestCase

from .book_source import read_source_bytes
from .intake.profiles import PROFILES, TS_FIGURE, TS_HEADER
from .intake.wikisource import (
    BOOK_SPEC_SCHEMA, NOINCLUDE, IntakeError, build_book_packet, list_of_illustrations, load_book_spec,
    pages_to_units, source_bytes, title_matches, validate_book_spec)
from .management.commands.intake_wikisource import api_pages

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / 'operations/fixtures/wikisource/townsend-routledge-api-pages.json'
SOURCE_REF = ("https://en.wikisource.org/w/index.php?title=Index:Three_hundred_Aesop%27s_fables_(Townshend).djvu"
              "&oldid=11886800")
SOURCE_EDITION = ('George Routledge and Sons, London and New York, undated printing (Wikisource index: 1887)')
IMAGE = {'path': 'figures/p031.png', 'sha256': 'a' * 64, 'bytes': 81234, 'width': 1000, 'height': 760,
         'content_type': 'image/png'}
LIST_SCAN = 35
OFFSET = 6


def page(scan, wikitext, quality=4):
    return {'page': str(scan), 'revision': 20000 + scan, 'timestamp': '2026-11-01T00:00:00Z', 'quality': quality,
            'wikitext': '<noinclude><pagequality level="%d" user="X" />{{rh|%d|\'\'The Fables of Æsop.\'\'|}}'
                        '</noinclude>%s<noinclude></noinclude>' % (quality, scan - OFFSET, wikitext)}


def figure(printed, name='Townshend'):
    return (f"[[File:Page {printed} illustration to Three hundred Aesop's fables ({name}).png"
            "|frameless|center|alt=]]")


def list_page(entries):
    """A List of Illustrations page (as scan 35): the first row carries the column's "The"."""
    rows = ['{{c|{{larger|LIST OF ILLUSTRATIONS.}}}}', '', '{{rule|width=5em}}', '', '{| {{ts|ma}}',
            '| || ||{{sc|Page}}']
    for k, (number, title) in enumerate(sorted(entries.items())):
        rows += ['|-', (f'|width=0|The||{title}||{number}' if k == 0 else f'| ||{title}||{number}')]
    return page(LIST_SCAN, '\n'.join(rows) + '\n|}')


def spec(titles, first, last, overrides=None, **figures):
    data = {'schema': BOOK_SPEC_SCHEMA, 'book': 'townsend-routledge', 'site': 'en.wikisource.org',
            'index': "Index:Three hundred Aesop's fables (Townshend).djvu",
            'page_title_prefix': "Page:Three hundred Aesop's fables (Townshend).djvu/",
            'story_pages': [first, last], 'profile': 'townsend-routledge',
            'units': [{'number': n, 'title': t} for n, t in enumerate(titles, 1)],
            'figures': {'list_pages': [LIST_SCAN], 'page_offset': OFFSET, **figures}}
    if overrides:
        data['title_overrides'] = overrides
    return data


def letters(n):
    """1 -> A, 26 -> Z, 27 -> AA: capitals for filler titles (headings carry no digits)."""
    word = ''
    while n:
        n, r = divmod(n - 1, 26)
        word = chr(65 + r) + word
    return word


def filler(count):
    """`count` short fables on one page, as the work page of a long book would give them."""
    text = ''.join(f"{{{{c|''THE FABLE {letters(n)}.''}}}}\n\n{{{{sc|A}}}} fable {letters(n)}.\n\n{{{{rule|3em}}}}\n\n"
                   for n in range(1, count + 1))
    return text, [f'The Fable {letters(n)}' for n in range(1, count + 1)]


# Scan 37: the book header with the first figure and the first heading inside it (exact form).
P37 = ("{{center|THE\n\n{{larger|FABLES OF ÆSOP.}}\n\n{{rule|5em}}\n{{rule|5em}}\n\n\n"
       "[[File:Page 31 illustration to Three hundred Aesop's fables (Townshend).png|frameless|alt=]]\n\n"
       "''THE LION AND THE MOUSE''.}}\n\n"
       '{{small-caps|A Lion}} was awakened from sleep by a Mouse running over his face. The Lion laughed and let '
       'him go. It happened shortly after this that the Lion was caught by some hunters, who bound')
# Scan 38: the end of fable 1, then fables 2 and 3, each in its own section.
P38 = ('<section begin="s1" />him by strong ropes to the ground. The Mouse came up, and gnawed the rope.\n\n\n'
       '{{rule|3em}}\n\n<section end="s1" />\n'
       "<section begin=\"s2\" />{{center|''THE WOLF AND THE LAMB.''}}\n\n"
       '{{small-caps|A Wolf}} meeting with a Lamb astray from the fold, ate him up.\n\n'
       'The tyrant will always find a pretext for his tyranny.\n\n\n{{rule|3em}}\n\n<section end="s2" />\n'
       "<section begin=\"s3\" />{{center|''THE ASS AND THE GRASSHOPPER.''}}\n\n"
       '{{small-caps|An Ass}} having heard some Grasshoppers chirping, died of hunger.<includeonly>\n\n'
       '{{rule|3em}}</includeonly>\n\n{{nop}}\n<section end="s3" />')
# Scan 164: fable 251 with italic emphasis in its body (C7).
P164_BODY = ("{{sc|All}} the ''Goods'' were once driven out by the ''Ills'' from that common share which they each "
             "had in the affairs of mankind; for the ''Ills'' by reason of their numbers had prevailed to possess "
             "the earth. The ''Goods'' wafted themselves to heaven. Jupiter decreed that henceforth the ''Ills'' "
             "should visit the earth in company with each other, but that the ''Goods'' should one by one enter the "
             "habitations of men. Hence it arises that ''Ills'' abound, while the ''Goods'' proceed from Jupiter, "
             "with the ''Ills'' in troops.\n\n{{rule|3em}}\n{{nop}}\n<section end=\"s2\" />")


class TownsendProfileTests(SimpleTestCase):
    def units(self, pages, titles, select=None, overrides=None, figures=None, entries=None, **figure_spec):
        numbers = [int(p['page']) for p in pages]
        book = spec(titles, min(numbers), max(numbers), overrides, **figure_spec)
        return pages_to_units([list_page(entries or {}), *pages], book,
                              select=select or set(range(1, len(titles) + 1)), hold_ineligible=False,
                              figures=figures)

    def one(self, heading_line, title, body='{{sc|A}} fable.'):
        units, _ = self.units([page(40, heading_line + '\n\n' + body + '\n{{nop}}')], [title])
        return units[0]

    def test_scan_37_header_dropped_figure_and_first_heading_kept(self):
        units, held = self.units([page(37, P37), page(38, P38)], [
            'The Lion and the Mouse', 'The Wolf and the Lamb', 'The Ass and the Grasshopper'],
            figures={31: IMAGE}, entries={31: 'Lion and the Mouse'})
        self.assertEqual(held, [])
        unit = units[0]
        self.assertEqual((unit['key'], unit['title'], unit['kind']), ('fable-001', '1. The Lion and the Mouse', 'chapter'))
        self.assertEqual(unit['paragraphs'][:2], [
            {'kind': 'heading', 'text': 'The Lion and the Mouse'},
            {'kind': 'figure', 'text': 'Harrison Weir engraving for "The Lion and the Mouse"', 'image': IMAGE}])
        self.assertTrue(unit['paragraphs'][2]['text'].startswith('A Lion was awakened'))
        self.assertIn('who bound him by strong ropes', unit['paragraphs'][2]['text'])
        text = json.dumps(units, ensure_ascii=False)
        for gone in ('FABLES OF ÆSOP', 'File:', '{{', 'rule'):
            self.assertNotIn(gone, text)

    def test_scan_37_header_matches_the_committed_page_exactly(self):
        pages = {p['page']: p for p in api_pages(json.loads(FIXTURE.read_text(encoding='utf-8')))}
        text = NOINCLUDE.sub('', pages['37']['wikitext'])
        match = TS_HEADER.search(text)
        self.assertIsNotNone(match)
        self.assertEqual(match.start(), 0)
        self.assertTrue(match.group('keep').endswith("''THE LION AND THE MOUSE''."))

    def test_three_fables_on_one_page_with_sections(self):
        units, _ = self.units([page(37, P37), page(38, P38)], [
            'The Lion and the Mouse', 'The Wolf and the Lamb', 'The Ass and the Grasshopper'],
            figures={31: IMAGE}, entries={31: 'Lion and the Mouse'})
        self.assertTrue(units[0]['paragraphs'][-1]['text'].endswith('The Mouse came up, and gnawed the rope.'))
        self.assertEqual(units[1]['paragraphs'], [
            {'kind': 'heading', 'text': 'The Wolf and the Lamb'},
            {'kind': 'paragraph', 'text': 'A Wolf meeting with a Lamb astray from the fold, ate him up.'},
            {'kind': 'paragraph', 'text': 'The tyrant will always find a pretext for his tyranny.'}])
        self.assertEqual(units[2]['paragraphs'], [
            {'kind': 'heading', 'text': 'The Ass and the Grasshopper'},
            {'kind': 'paragraph', 'text': 'An Ass having heard some Grasshoppers chirping, died of hunger.'}])
        self.assertEqual([u['key'] for u in units], ['fable-001', 'fable-002', 'fable-003'])
        text = '\n'.join(p['text'] for u in units for p in u['paragraphs'])
        for gone in ('<section', 'section>', 'includeonly', '{{', '}}', 'rule'):
            self.assertNotIn(gone, text)

    def test_small_caps_and_sp_and_inline_smaller(self):
        body = ('{{small-caps|A Lion}} met A {{sc|Fox}} and a {{Sc|Farmer}}. A {{sp|rich}} man saw '
                'A {{smaller|FAMISHED}} Wolf.')
        unit = self.one("{{c|''THE LION AND THE FOX.''}}", 'The Lion and the Fox', body)
        self.assertEqual(unit['paragraphs'][1],
                         {'kind': 'paragraph', 'text': 'A Lion met A Fox and a Farmer. A rich man saw A FAMISHED Wolf.'})

    def test_hws_hwe_join_across_pages(self):
        p75 = "{{c|''JUPITER AND THE MONKEY.''}} \n\n{{sc|Jupiter}} promised a reward. The {{hws|Mon|Monkey}}\n<section end=\"s2\" />"
        p76 = '<section begin="s2" />{{hwe|key|Monkey}} came with the rest.\n{{nop}}'
        units, _ = self.units([page(75, p75), page(76, p76)], ['Jupiter and the Monkey'])
        self.assertEqual(units[0]['paragraphs'][1]['text'], 'Jupiter promised a reward. The Monkey came with the rest.')

    def test_hyphenated_word_start_end_and_punctuation_after_the_end(self):
        # Scan 51-52 use the long template names; scan 159-160 split "opportunity," with the comma after the end.
        p51 = "{{c|''THE FOX AND THE GOAT.''}}\n\nThe Goat readily {{hyphenated word start|as|assenting}}\n<section end=\"s2\" />"
        p52 = ('<section begin="s1" />{{hyphenated word end|senting|assenting}} to this, the Fox had a capital '
               '{{hws|oppor|opportunity,}}')
        p53 = '{{hwe|tunity|opportunity}}, and left.\n{{nop}}'
        units, _ = self.units([page(51, p51), page(52, p52), page(53, p53)], ['The Fox and the Goat'])
        self.assertEqual(units[0]['paragraphs'][1]['text'],
                         'The Goat readily assenting to this, the Fox had a capital opportunity, and left.')

    def test_hws_not_at_a_page_end_stays_unknown_markup(self):
        with self.assertRaises(IntakeError) as caught:
            self.one("{{c|''THE FOX AND THE GOAT.''}}", 'The Fox and the Goat', 'The {{hws|Mon|Monkey}} sat down.')
        self.assertEqual(caught.exception.code, 'UNKNOWN_MARKUP')

    def test_body_italics_dropped_and_counted(self):
        text, titles = filler(250)
        pages = [page(163, text), page(164, "<section begin=\"s2\" />{{c|''THE GOODS AND THE ILLS.''}} \n\n" + P164_BODY)]
        titles.append('The Goods and the Ills')
        book = spec(titles, 163, 164)
        packet = build_book_packet('aesop-test', book, [list_page({}), *pages], select={251}, hold_ineligible=False,
                                   **metadata())
        unit, = packet['source']['units']
        self.assertEqual(unit['title'], '251. The Goods and the Ills')
        self.assertTrue(unit['paragraphs'][1]['text'].startswith('All the Goods were once driven out by the Ills'))
        self.assertNotIn("''", source_bytes(packet['source']).decode('utf-8'))
        notes = packet['clearance']['books']['aesop-test']['review_notes']
        self.assertIn('Body italics (C7): the emphasis is dropped and its words kept; occurrences by fable: 251 (9).',
                      notes)
        self.assertTrue(any(note.startswith('Title case (C6):') for note in notes))
        record = packet['clearance']['books']['aesop-test']
        self.assertIn('English Wikisource transcription', record['text_source_licence']['attribution'])
        self.assertEqual(record['source_edition'], SOURCE_EDITION)
        self.assertEqual(packet['source']['language'], 'en')
        read_source_bytes(source_bytes(packet['source']))
        # A volume without italics says so.
        quiet = build_book_packet('aesop-test', book, [list_page({}), *pages], select={1}, hold_ineligible=False,
                                  **metadata())
        self.assertIn('Body italics (C7): the emphasis is dropped and its words kept; none in this volume.',
                      quiet['clearance']['books']['aesop-test']['review_notes'])

    def test_title_matches(self):
        self.assertTrue(title_matches('THE ÆTHIOP.', 'The Æthiop'))
        self.assertTrue(title_matches("''THE LION IN LOVE.''", 'The Lion in Love'))
        self.assertTrue(title_matches('  THE  MISER. ', 'The Miser'))
        self.assertFalse(title_matches('THE AETHIOP', 'The Æthiop'))
        self.assertFalse(title_matches('THE WEASEL AND THE MICE.', 'The Weasel and the the Mice'))
        self.assertFalse(title_matches("THE SHEPHERD'S BOY AND WOLF", "The Shepherd's Boy and the Wolf"))

    def test_title_toc_mismatch_needs_an_override(self):
        text, titles = filler(207)
        pages = [page(140, text), page(141, "<section begin=\"s2\" />{{c|''THE WEASEL AND THE MICE.''}}\n\n"
                                            '{{sc|A}} Weasel, inactive from age, rolled himself in flour.\n{{nop}}')]
        titles.append('The Weasel and the the Mice')
        with self.assertRaises(IntakeError) as caught:
            self.units(pages, titles, select={208})
        self.assertEqual(caught.exception.code, 'TITLE_TOC_MISMATCH')
        self.assertIn('208: page 141', str(caught.exception))
        override = load_book_spec('townsend-routledge')['title_overrides']['208']
        units, _ = self.units(pages, titles, select={208}, overrides={'208': override})
        self.assertEqual((units[0]['title'], units[0]['paragraphs'][0]['text']),
                         ('208. The Weasel and the Mice', 'The Weasel and the Mice'))

    def test_duplicate_titles_disambiguated_by_number(self):
        # 66 fables, the Kid (67), 130 more, the Kid again (198).
        first, titles = filler(66)
        kid = "{{c|''THE KID AND THE WOLF.''}}\n\n{{sc|A}} Kid spoke.\n\n{{rule|3em}}\n\n"
        middle = ''.join(f"{{{{c|''THE OTHER FABLE {letters(n)}.''}}}}\n\nText.\n\n" for n in range(1, 131))
        titles += ['The Kid and the Wolf', *(f'The Other Fable {letters(n)}' for n in range(1, 131)),
                   'The Kid and the Wolf']
        pages = [page(60, first + kid), page(61, middle), page(62, kid + '{{nop}}')]
        units, _ = self.units(pages, titles, select={67, 198})
        self.assertEqual([(u['key'], u['title']) for u in units],
                         [('fable-067', '67. The Kid and the Wolf'), ('fable-198', '198. The Kid and the Wolf')])

    # Heading forms found in the scan (ruling F3, R1): one test per form.
    def test_heading_center_italic_full_stop_inside(self):
        self.assertEqual(self.one("{{center|''THE WOLF AND THE CRANE.''}}", 'The Wolf and the Crane')['title'],
                         '1. The Wolf and the Crane')

    def test_heading_c_italic_after_a_section_tag_with_trailing_space(self):
        unit = self.one("<section begin=\"s2\" />{{c|''THE KID AND THE WOLF.''}} ", 'The Kid and the Wolf')
        self.assertEqual(unit['paragraphs'][0], {'kind': 'heading', 'text': 'The Kid and the Wolf'})

    def test_heading_capital_c_template(self):
        self.assertEqual(self.one("{{C|''THE BALD KNIGHT.''}}", 'The Bald Knight')['title'], '1. The Bald Knight')

    def test_heading_full_stop_outside_the_italics(self):
        self.assertEqual(self.one("{{center|''THE OXEN AND THE AXLE-TREES''.}}", 'The Oxen and the Axle-trees')
                         ['title'], '1. The Oxen and the Axle-trees')

    def test_heading_without_a_full_stop(self):
        self.assertEqual(self.one("{{c|''THE MOUSE AND THE BULL''}}", 'The Mouse and the Bull')['title'],
                         '1. The Mouse and the Bull')

    def test_heading_with_a_stray_pipe(self):
        self.assertEqual(self.one("{{c|''THE TWO TRAVELLERS AND THE AXE.''|}}", 'The Two Travellers and the Axe')
                         ['title'], '1. The Two Travellers and the Axe')

    def test_heading_without_italics_in_center(self):
        self.assertEqual(self.one('{{center|THE MOLE AND HIS MOTHER.}}', 'The Mole and his Mother')['title'],
                         '1. The Mole and his Mother')

    def test_heading_without_italics_in_c(self):
        self.assertEqual(self.one('{{c|THE PLAYFUL ASS.}} ', 'The Playful Ass')['title'], '1. The Playful Ass')

    def test_heading_not_starting_with_the(self):
        for line, title in (("{{center|''HERCULES AND THE WAGGONER.''}}", 'Hercules and the Waggoner'),
                            ("{{c|''JUPITER, NEPTUNE, MINERVA, AND MOMUS.''}} ", 'Jupiter, Neptune, Minerva, and Momus'),
                            ("{{c|''TRUTH AND THE TRAVELLER.''}}", 'Truth and the Traveller')):
            with self.subTest(title=title):
                self.assertEqual(self.one(line, title)['title'], f'1. {title}')

    def test_heading_with_a_possessive_apostrophe(self):
        self.assertEqual(self.one("{{c|''THE DOG'S HOUSE.''}} ", "The Dog's House")['title'], "1. The Dog's House")

    def test_heading_with_a_plural_apostrophe(self):
        self.assertEqual(self.one("{{center|''THE FROGS' COMPLAINT AGAINST THE SUN.''}}",
                                  "The Frogs' complaint against the Sun")['title'],
                         "1. The Frogs' complaint against the Sun")

    def test_bare_italic_heading_on_any_story_page(self):
        # Ruling F6: the bare form ''T''. is a heading on any story page, not only inside the scan-37 header.
        unit = self.one("''THE LION IN LOVE''.", 'The Lion in Love')
        self.assertEqual(unit['paragraphs'][:2], [{'kind': 'heading', 'text': 'The Lion in Love'},
                                                  {'kind': 'paragraph', 'text': 'A fable.'}])

    def test_italic_body_line_in_lower_case_is_not_a_heading(self):
        unit = self.one("{{c|''THE MISER.''}}", 'The Miser', "{{sc|A}} miser.\n\n''Moral in italics.''")
        self.assertEqual(unit['paragraphs'][-1], {'kind': 'paragraph', 'text': 'Moral in italics.'})

    # Figures (spec 4.3, 5.1, 5.3; rulings F5, F6).
    def test_figure_placed_after_its_heading_and_both_file_names_accepted(self):
        p41 = ('<section begin="s1" />' + figure(35, 'Townsend') + "\n\n\n{{center|''THE COCK AND THE JEWEL.''}}\n\n"
               '{{small-caps|A Cock}} found a precious stone.\n\n\n{{rule|3em}}\n\n<section end="s1" />\n'
               "<section begin=\"s2\" />{{center|''THE SWALLOW AND THE CROW.''}}\n\nFine weather friends.\n{{nop}}")
        image = dict(IMAGE, path='figures/p035.png')
        units, _ = self.units([page(41, p41)], ['The Cock and the Jewel', 'The Swallow and the Crow'],
                              figures={'35': image}, entries={35: 'Cock and the Jewel'})
        self.assertEqual([p['kind'] for p in units[0]['paragraphs']], ['heading', 'figure', 'paragraph'])
        self.assertEqual(units[0]['paragraphs'][1]['image'], image)
        self.assertEqual([p['kind'] for p in units[1]['paragraphs']], ['heading', 'paragraph'])

    def test_figure_before_a_heading_does_not_pull_the_page_into_the_previous_fable(self):
        # Scan 38-39: fable 3 ends scan 38; scan 39 opens with the figure of fable 4, then its heading.
        p39 = figure(33) + "\n\n\n{{center|''THE WOLF AND THE CRANE.''}}\n\n{{small-caps|A Wolf}} hired a Crane.\n{{nop}}"
        units, _ = self.units([page(37, P37), page(38, P38), page(39, p39)], [
            'The Lion and the Mouse', 'The Wolf and the Lamb', 'The Ass and the Grasshopper', 'The Wolf and the Crane'],
            select={3, 4}, figures={31: IMAGE, 33: IMAGE}, entries={31: 'Lion and the Mouse', 33: 'Wolf and the Crane'})
        self.assertEqual([p['kind'] for p in units[0]['paragraphs']], ['heading', 'paragraph'])
        self.assertEqual(units[1]['paragraphs'][1]['text'], 'Harrison Weir engraving for "The Wolf and the Crane"')

    def test_figures_required(self):
        p39 = figure(33) + "\n\n{{center|''THE WOLF AND THE CRANE.''}}\n\nA Wolf.\n{{nop}}"
        with self.assertRaises(IntakeError) as caught:
            self.units([page(39, p39)], ['The Wolf and the Crane'], entries={33: 'Wolf and the Crane'})
        self.assertEqual(caught.exception.code, 'FIGURES_REQUIRED')
        self.assertEqual(caught.exception.missing_figures, [33])
        with self.assertRaises(IntakeError) as caught:
            self.units([page(39, p39)], ['The Wolf and the Crane'], entries={33: 'Wolf and the Crane'},
                       figures={33: IMAGE, 34: IMAGE})
        self.assertEqual(caught.exception.code, 'FIGURES_INVALID')

    def test_figure_without_following_heading_is_unplaced(self):
        p39 = "{{center|''THE WOLF AND THE CRANE.''}}\n\nA Wolf hired a Crane.\n\n" + figure(33) + '\n{{nop}}'
        with self.assertRaises(IntakeError) as caught:
            self.units([page(39, p39)], ['The Wolf and the Crane'], figures={33: IMAGE},
                       entries={33: 'Wolf and the Crane'})
        self.assertEqual(caught.exception.code, 'FIGURE_UNPLACED')
        self.assertIn('scan 39', str(caught.exception))

    def test_figure_list_mismatch(self):
        p39 = figure(33) + "\n\n{{center|''THE WOLF AND THE CRANE.''}}\n\nA Wolf.\n{{nop}}"
        for entries in ({33: 'Cock and the Jewel'}, {35: 'Wolf and the Crane'}, {33: 'Wolf and the Crane', 35: 'X'}):
            with self.subTest(entries=entries), self.assertRaises(IntakeError) as caught:
                self.units([page(39, p39)], ['The Wolf and the Crane'], figures={33: IMAGE}, entries=entries)
            self.assertEqual(caught.exception.code, 'FIGURE_LIST_MISMATCH')
        # A recorded list wording is accepted only for that exact entry, and names the alt text.
        recorded = {'33': {'list_title': 'Wolf and Crane', 'reason': 'The list prints it so.'}}
        units, _ = self.units([page(39, p39)], ['The Wolf and the Crane'], figures={33: IMAGE},
                              entries={33: 'Wolf and Crane'}, list_mismatches=recorded)
        self.assertEqual(units[0]['paragraphs'][1]['text'], 'Harrison Weir engraving for "The Wolf and Crane"')
        with self.assertRaises(IntakeError) as caught:
            self.units([page(39, p39)], ['The Wolf and the Crane'], figures={33: IMAGE},
                       entries={33: 'Wolf and the Crane'}, list_mismatches=recorded)
        self.assertEqual(caught.exception.code, 'BOOK_SPEC_INVALID')

    def test_figure_file_page_must_equal_the_printed_page(self):
        # Scan 59 is printed page 53; its crop is named Page 52.
        p59 = figure(52, 'Townsend') + "\n\n\n{{center|''THE FROGS ASKING FOR A KING.''}}\n\nThe Frogs.\n{{nop}}"
        args = ([page(59, p59)], ['The Frogs asking for a King'])
        with self.assertRaises(IntakeError) as caught:
            self.units(*args, figures={53: IMAGE}, entries={53: 'Frogs asking for a King'})
        self.assertEqual(caught.exception.code, 'FIGURE_PAGE_MISMATCH')
        override = {'53': {'file_page': 52, 'reason': 'Scan 59 is printed page 53.'}}
        units, _ = self.units(*args, figures={53: IMAGE}, entries={53: 'Frogs asking for a King'},
                              file_page_overrides=override)
        self.assertEqual(units[0]['paragraphs'][1]['kind'], 'figure')

    def test_file_page_override_must_record_the_exact_file_page(self):
        p59 = figure(52, 'Townsend') + "\n\n\n{{center|''THE FROGS ASKING FOR A KING.''}}\n\nThe Frogs.\n{{nop}}"
        with self.assertRaises(IntakeError) as caught:
            self.units([page(59, p59)], ['The Frogs asking for a King'], figures={53: IMAGE},
                       entries={53: 'Frogs asking for a King'},
                       file_page_overrides={'53': {'file_page': 51, 'reason': 'Wrong recorded page.'}})
        self.assertEqual(caught.exception.code, 'FIGURE_PAGE_MISMATCH')

    def test_unused_file_page_override_is_refused(self):
        p59 = figure(53) + "\n\n\n{{center|''THE FROGS ASKING FOR A KING.''}}\n\nThe Frogs.\n{{nop}}"
        with self.assertRaises(IntakeError) as caught:
            self.units([page(59, p59)], ['The Frogs asking for a King'], figures={53: IMAGE},
                       entries={53: 'Frogs asking for a King'},
                       file_page_overrides={'53': {'file_page': 52, 'reason': 'Not needed: the name is right.'}})
        self.assertEqual(caught.exception.code, 'BOOK_SPEC_INVALID')
        self.assertIn('file_page_overrides not used', str(caught.exception))

    def test_recorded_list_wording_must_equal_the_entry_exactly(self):
        p39 = figure(33) + "\n\n{{center|''THE WOLF AND THE CRANE.''}}\n\nA Wolf.\n{{nop}}"
        with self.assertRaises(IntakeError) as caught:
            self.units([page(39, p39)], ['The Wolf and the Crane'], figures={33: IMAGE},
                       entries={33: 'Wolf and a Crane'},
                       list_mismatches={'33': {'list_title': 'Wolf and Crane', 'reason': 'Another wording.'}})
        self.assertEqual(caught.exception.code, 'FIGURE_LIST_MISMATCH')
        self.assertIn("'Wolf and a Crane'", str(caught.exception))

    def test_two_figures_before_one_heading_are_unplaced(self):
        p39 = (figure(33) + '\n\n' + figure(33, 'Townsend')
               + "\n\n{{center|''THE WOLF AND THE CRANE.''}}\n\nA Wolf.\n{{nop}}")
        with self.assertRaises(IntakeError) as caught:
            self.units([page(39, p39)], ['The Wolf and the Crane'], figures={33: IMAGE},
                       entries={33: 'Wolf and the Crane'})
        self.assertEqual(caught.exception.code, 'FIGURE_UNPLACED')
        self.assertIn('two figures before one heading', str(caught.exception))

    def test_transcription_candidates_reach_the_volume_review_notes(self):
        text, titles = filler(2)
        book = spec(titles, 40, 40)
        book['transcription_notes'] = {'2': 'Scan 40 reads X; propose Y.'}
        pages = [list_page({}), page(40, text + '{{nop}}')]
        packet = build_book_packet('aesop-test', book, pages, select={1, 2}, hold_ineligible=False, **metadata())
        notes = packet['clearance']['books']['aesop-test']['review_notes']
        self.assertIn('Transcription candidate 2 (C5, text unchanged; proposed source_correction for the owner): '
                      'Scan 40 reads X; propose Y.', notes)
        other = build_book_packet('aesop-test', book, pages, select={1}, hold_ineligible=False, **metadata())
        self.assertFalse(any(n.startswith('Transcription candidate')
                             for n in other['clearance']['books']['aesop-test']['review_notes']))
        for bad in ({'3': 'x'}, {'2': ' '}, {'02': 'x'}, ['2']):
            with self.subTest(bad=bad), self.assertRaises(IntakeError) as caught:
                validate_book_spec(dict(book, transcription_notes=bad))
            self.assertEqual(caught.exception.code, 'BOOK_SPEC_INVALID')

    def test_list_of_illustrations_from_the_committed_scans_35_and_36(self):
        pages = {p['page']: p for p in api_pages(json.loads(FIXTURE.read_text(encoding='utf-8')))}
        entries = list_of_illustrations([pages['35'], pages['36']])
        self.assertEqual(len(entries), 50)
        self.assertEqual((entries[31], entries[74], entries[111], entries[127], entries[176]),
                         ('Lion and the Mouse', 'Mouse, the Frog, and the Hawk', 'Bull and the Goat',
                          'The Hart and the Vine', 'Ass and the Charger'))

    def test_profile_rules_stay_inside_the_profile(self):
        self.assertIsNone(PROFILES['kathamala-1877'].figure)
        bad = [spec(['The X'], 1, 1), spec(['The X'], 1, 1), spec(['The X'], 1, 1), spec(['The X'], 1, 1)]
        bad[0]['figures'] = {'list_pages': [35]}
        bad[1]['figures'] = {'list_pages': [36, 35], 'page_offset': 6}
        bad[2]['figures'] = {'list_pages': [35], 'page_offset': 6, 'file_page_overrides': {'53': {'file_page': 52}}}
        bad[3]['figures'] = {'list_pages': [35], 'page_offset': 6, 'list_mismatches': {'x': {'list_title': 'X',
                                                                                              'reason': 'r'}}}
        for value in bad:
            with self.subTest(figures=value['figures']), self.assertRaises(IntakeError) as caught:
                validate_book_spec(value)
            self.assertEqual(caught.exception.code, 'BOOK_SPEC_INVALID')


def metadata():
    return dict(title="Three Hundred Æsop's Fables, Volume I", source_ref=SOURCE_REF, source_edition=SOURCE_EDITION,
                house='classics', description='Fables 1-105.', first_published=1867, author_died=1906,
                creators=['George Fyler Townsend (translator)', 'Harrison Weir (illustrator)'],
                today=datetime.date(2026, 11, 29))


class TownsendRealVolumeTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pages = api_pages(json.loads(FIXTURE.read_text(encoding='utf-8')))
        cls.book = load_book_spec('townsend-routledge')
        cls.story = [p for p in cls.pages if 37 <= int(p['page']) <= 194]

    def figure_pages(self):
        found = [(int(p['page']), m) for p in self.story for m in TS_FIGURE.finditer(NOINCLUDE.sub('', p['wikitext']))]
        return found

    def test_committed_townsend_spec(self):
        book = self.book
        self.assertEqual((len(book['units']), book['story_pages'], book['profile']), (313, [37, 194], 'townsend-routledge'))
        self.assertEqual(book['units'][0], {'number': 1, 'title': 'The Lion and the Mouse'})
        self.assertEqual(book['units'][207], {'number': 208, 'title': 'The Weasel and the the Mice'})
        self.assertEqual(book['units'][312], {'number': 313, 'title': 'The Brazier and his Dog'})
        self.assertEqual({n: o['title'] for n, o in book['title_overrides'].items()}, {
            '26': 'The Pomegranate, Apple tree, and Bramble', '55': "The Shepherd's Boy and Wolf",
            '171': 'The Crow and Raven', '208': 'The Weasel and the Mice',
            '273': 'The Trees under the protection op the Gods', '279': 'The Ass and his Driver'})
        self.assertTrue(all('scan' in o['reason'] for o in book['title_overrides'].values()))
        self.assertEqual((book['figures']['list_pages'], book['figures']['page_offset']), ([35, 36], 6))
        self.assertEqual(set(book['figures']['file_page_overrides']), {'53'})
        self.assertEqual(set(book['figures']['list_mismatches']), {'93'})
        self.assertEqual(sorted(book['transcription_notes'], key=int), ['79', '238', '273'])
        self.assertIn('OP', book['transcription_notes']['273'])
        self.assertIn('Game- cocks', book['transcription_notes']['238'])
        self.assertIn('the handsomest The Monkey', book['transcription_notes']['79'])

    def test_fifty_figures_under_both_file_names(self):
        found = self.figure_pages()
        self.assertEqual(len(found), 50)
        self.assertEqual(sum('(Townsend).png' in m.group(0) for _, m in found), 7)
        self.assertEqual(sum('(Townshend).png' in m.group(0) for _, m in found), 43)

    def test_real_townsend_volumes(self):
        entries = list_of_illustrations([p for p in self.pages if p['page'] in ('35', '36')])
        figures = {page: dict(IMAGE, path=f'figures/p{page:03d}.png') for page in entries}
        self.assertEqual(len(figures), 50)
        counts, placed, units_by_number = [], 0, {}
        for first, last in ((1, 105), (106, 210), (211, 313)):
            units, held = pages_to_units(self.pages, self.book, select=set(range(first, last + 1)),
                                         hold_ineligible=False, figures=figures)
            self.assertEqual(held, [])
            self.assertEqual([u['key'] for u in units], [f'fable-{n:03d}' for n in range(first, last + 1)])
            counts.append(len(units))
            figures_here = [p for u in units for p in u['paragraphs'] if p['kind'] == 'figure']
            placed += len(figures_here)
            for unit in units:
                units_by_number[int(unit['key'][-3:])] = unit
                kinds = [p['kind'] for p in unit['paragraphs']]
                self.assertEqual(kinds[0], 'heading')
                self.assertNotIn('figure', kinds[2:])
                self.assertIn('paragraph', kinds)
                for paragraph in unit['paragraphs']:
                    self.assertIsNone(re.search(r"\{\{|\}\}|\[\[|<|''", paragraph['text']), paragraph['text'])
        self.assertEqual(counts, [105, 105, 103])
        self.assertEqual(placed, 50)
        u = units_by_number
        self.assertEqual(u[1]['paragraphs'][1]['text'], 'Harrison Weir engraving for "The Lion and the Mouse"')
        self.assertEqual(u[48]['paragraphs'][1]['image']['path'], 'figures/p053.png')
        self.assertEqual(u[128]['paragraphs'][1]['text'], 'Harrison Weir engraving for "The Fox and the Woodcutter"')
        self.assertEqual(u[198]['paragraphs'][1]['text'], 'Harrison Weir engraving for "The Kid and the Wolf"')
        self.assertEqual((u[67]['title'], u[198]['title']), ('67. The Kid and the Wolf', '198. The Kid and the Wolf'))
        self.assertEqual(u[208]['title'], '208. The Weasel and the Mice')
        self.assertEqual(u[55]['title'], "55. The Shepherd's Boy and Wolf")
        self.assertEqual(u[90]['title'], '90. The Æthiop')
        self.assertIn('the handsomest The Monkey came with the rest', u[79]['paragraphs'][1]['text'])
        self.assertIn('by a wily stratagem succeeded. "How handsome', u[97]['paragraphs'][1]['text'])
        self.assertTrue(u[251]['paragraphs'][1]['text'].startswith('All the Goods were once driven out by the Ills'))
        self.assertIn('But thou art immortal, and', u[283]['paragraphs'][1]['text'])
        self.assertEqual(sum(1 for n in u if u[n]['paragraphs'][1]['kind'] == 'figure'), 50)

    def test_volume_without_images_fails_with_the_missing_figures(self):
        with self.assertRaises(IntakeError) as caught:
            pages_to_units(self.pages, self.book, select=set(range(1, 106)), hold_ineligible=False)
        self.assertEqual(caught.exception.code, 'FIGURES_REQUIRED')
        self.assertEqual(caught.exception.missing_figures[:3], [31, 33, 35])
