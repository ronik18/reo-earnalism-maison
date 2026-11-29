"""Multi-unit Wikisource books: one unit per printed heading, per-unit level-4 eligibility, the held record and the
কথামালা (1877) profile (spec 4.1-4.4, Task 2). Inline page fixtures are modelled on 1877 scan pages 8, 17-19, 25,
29 and 57; the last test reads the committed fixture operations/fixtures/wikisource/kathamala-1877-api-pages.json.
"""
import datetime
import hashlib
import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings

from .book_source import read_source_bytes, validate_manifest
from .intake.wikisource import (
    BOOK_SPEC_SCHEMA, HELD_SCHEMA, IntakeError, build_book_packet, load_book_spec, pages_to_paragraphs,
    pages_to_units, source_bytes, validate_book_spec)
from .management.commands.intake_wikisource import api_pages, parse_select
from .models import ReviewItem

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / 'operations/fixtures/wikisource/kathamala-1877-api-pages.json'
DIGITS = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')
SOURCE_REF = ('https://bn.wikisource.org/w/index.php?title=নির্ঘণ্ট:কথামালা_-_ঈশ্বরচন্দ্র_বিদ্যাসাগর_(১৮৭৭).pdf'
              '&oldid=1900460')
# The committed Volume 1 packet (library/intake/kathamala-1/source.json, Task 8): --select 1-68 --hold-ineligible.
KATHAMALA_1_SHA256 = '95c253d99d62a7e0207566dec6f38e922c939c65d76e9914ea4c632ae517746b'
ORNAMENT = '{{C|→♦← }}'
ENDING = '\n{{dhr}}\n{{rule|3em}}\n{{dhr|3em}}\n<section end="A" />\n'


def heading(title, form='C'):
    return f"{{{{{form}|{{{{x-larger|'''{title}'''}}}}}}}}"


def page(number, wikitext, quality=4):
    label = str(number).translate(DIGITS)
    return {'page': label, 'revision': 1000 + number, 'timestamp': '2026-11-01T00:00:00Z', 'quality': quality,
            'wikitext': '<noinclude><pagequality level="%d" user="X" />{{rh|%s|কথামালা।|}}</noinclude>%s'
                        '<noinclude></noinclude>' % (quality, label, wikitext)}


def spec(titles, first, last, overrides=None):
    data = {'schema': BOOK_SPEC_SCHEMA, 'book': 'kathamala-1877', 'site': 'bn.wikisource.org',
            'index': 'নির্ঘণ্ট:কথামালা - ঈশ্বরচন্দ্র বিদ্যাসাগর (১৮৭৭).pdf',
            'page_title_prefix': 'পাতা:কথামালা - ঈশ্বরচন্দ্র বিদ্যাসাগর (১৮৭৭).pdf/',
            'story_pages': [first, last], 'profile': 'kathamala-1877',
            'units': [{'number': n, 'title': t} for n, t in enumerate(titles, 1)]}
    if overrides:
        data['title_overrides'] = overrides
    return data


# Scan 8 (ornament, then the first heading), modelled on fable 1 বাঘ ও বক.
P8 = (ORNAMENT + '\n\n{{center|{{x-larger|\'\'\'বাঘ ও বক\'\'\'}}}}\n\n'
      'একদা এক বাঘের গলার হাড় ফুটিয়াছিল।\n\n{{gap}}অবশেষে, এক বক সম্মত হইল।\n'
      '{{dhr}}\n{{rule|3em}}\n')
# Scan 17-18: সিংহ ও ইঁদুর, its body continued over a page, then the moral in {{smaller|…}}.
P17 = (heading('সিংহ ও ইঁদুর') + '\n{{dhr}}\nএক সিংহ পর্ব্বতের গুহায় নিদ্রা যাইতেছিল।\n\n'
       '{{gap}}এই ঘটনার কিছু দিন পরে, সিংহ এক শিকারীর জালে পড়িল।\n{{nop}}')
P18 = ('<section begin="A" />{{gap}}সিংহ, ইতিপূর্ব্বে, যে ইঁদুরকে প্রাণ দান করিয়াছিল, সে আসিল।\n\n'
       '{{gap}}{{smaller|কাহারও উপর দয়া প্রকাশ করিলে, তাহা প্রায় নিষ্ফল হয় না।}}' + ENDING)
# Scan 25: the verse moral of fable 12, {{smaller|…}} inside the poem.
P25_POEM = ('<section begin="A" />{{Block center|<poem>{{smaller|\nঅহঙ্কার করিলেই পড়িতে হয়।\n'
            'নাহঙ্কারাৎ পরো রিপুঃ।}}</poem>}}' + ENDING)


class KathamalaProfileTests(SimpleTestCase):
    def units(self, pages, titles, select=None, hold=False, overrides=None):
        numbers = [int(p['page'].translate(str.maketrans('০১২৩৪৫৬৭৮৯', '0123456789'))) for p in pages]
        book = spec(titles, min(numbers), max(numbers), overrides)
        return pages_to_units(pages, book, select=select or set(range(1, len(titles) + 1)), hold_ineligible=hold)

    def test_kathamala_headings_and_ornament(self):
        units, held = self.units([page(8, P8)], ['বাঘ ও বক'])
        self.assertEqual(held, [])
        unit, = units
        self.assertEqual((unit['key'], unit['title'], unit['kind']), ('fable-001', '১. বাঘ ও বক', 'chapter'))
        self.assertEqual(unit['paragraphs'][0], {'kind': 'heading', 'text': 'বাঘ ও বক'})
        self.assertEqual(unit['paragraphs'][1:], [
            {'kind': 'paragraph', 'text': 'একদা এক বাঘের গলার হাড় ফুটিয়াছিল।'},
            {'kind': 'paragraph', 'text': 'অবশেষে, এক বক সম্মত হইল।'}])
        self.assertNotIn('♦', json.dumps(units, ensure_ascii=False))

    def test_heading_forms_found_in_the_1877_scan(self):
        # {{C|…}}, {{c|…}} and {{center|…}} with x-larger bold (scan 8-29), larger bold (scan 38-40) and larger
        # without bold (scan 78), each optionally after a <section begin=…/> tag.
        forms = [heading('ক', 'C'), heading('খ', 'c'), heading('গ', 'center'),
                 "{{c|{{larger|'''ঘ'''}}}}", '<section begin="B" />{{c|{{larger|ঙ}}}}']
        pages = [page(10 + i, form + '\n{{dhr}}\nগল্প।\n{{nop}}') for i, form in enumerate(forms)]
        units, _ = self.units(pages, ['ক', 'খ', 'গ', 'ঘ', 'ঙ'])
        self.assertEqual([u['paragraphs'][0]['text'] for u in units], ['ক', 'খ', 'গ', 'ঘ', 'ঙ'])
        self.assertTrue(all(u['paragraphs'][1] == {'kind': 'paragraph', 'text': 'গল্প।'} for u in units))

    def test_dhr_section_and_moral(self):
        units, _ = self.units([page(17, P17), page(18, P18)], ['সিংহ ও ইঁদুর'])
        self.assertEqual(units[0]['paragraphs'], [
            {'kind': 'heading', 'text': 'সিংহ ও ইঁদুর'},
            {'kind': 'paragraph', 'text': 'এক সিংহ পর্ব্বতের গুহায় নিদ্রা যাইতেছিল।'},
            {'kind': 'paragraph', 'text': 'এই ঘটনার কিছু দিন পরে, সিংহ এক শিকারীর জালে পড়িল।'},
            {'kind': 'paragraph', 'text': 'সিংহ, ইতিপূর্ব্বে, যে ইঁদুরকে প্রাণ দান করিয়াছিল, সে আসিল।'},
            {'kind': 'paragraph', 'text': 'কাহারও উপর দয়া প্রকাশ করিলে, তাহা প্রায় নিষ্ফল হয় না।'}])
        text = json.dumps(units, ensure_ascii=False)
        for markup in ('{{', '}}', '<section', 'dhr', 'smaller'):
            self.assertNotIn(markup, text)

    def test_centred_moral_is_a_paragraph(self):
        # Scan 9: the moral of fable 1 is {{c|{{smaller|…}}}}.
        body = heading('বাঘ ও বক') + '\n\nবাঘ কহিল।\n\n{{c|{{smaller|অসতের সহিত ব্যবহার করা ভাল নয়।}}}}\n\n{{rule|4em}}\n'
        units, _ = self.units([page(9, body)], ['বাঘ ও বক'])
        self.assertEqual(units[0]['paragraphs'][-1], {'kind': 'paragraph', 'text': 'অসতের সহিত ব্যবহার করা ভাল নয়।'})

    def test_inline_smaller_stays_unknown_markup(self):
        body = heading('বাঘ ও বক') + '\n\nবাঘ {{smaller|কহিল}}।\n{{nop}}'
        with self.assertRaises(IntakeError) as caught:
            self.units([page(9, body)], ['বাঘ ও বক'])
        self.assertEqual(caught.exception.code, 'UNKNOWN_MARKUP')

    def test_verse_moral_with_smaller_inside_poem(self):
        p24 = heading('কচ্ছপ ও ঈগল পক্ষী') + '\n{{dhr}}\nকচ্ছপের সর্ব্ব শরীর চূর্ণ হইয়া গেল।'
        units, _ = self.units([page(24, p24), page(25, P25_POEM)], ['কচ্ছপ ও ঈগল পক্ষী'])
        self.assertEqual(units[0]['paragraphs'][1:], [
            {'kind': 'paragraph', 'text': 'কচ্ছপের সর্ব্ব শরীর চূর্ণ হইয়া গেল।'},
            {'kind': 'verse', 'text': 'অহঙ্কার করিলেই পড়িতে হয়।\nনাহঙ্কারাৎ পরো রিপুঃ।'}])

    def test_fable_spanning_pages_joins_with_existing_rules(self):
        first = 'এক শৃগাল অতি দ্রুত দৌড়িয়া গি-'
        second = 'য়া এক কুটীরে প্রবেশ করিল। পরে সে\n{{nop}}'
        third = 'চলিয়া গেল।\n\n{{gap}}শেষ কথা।'
        units, _ = self.units([page(26, heading('শৃগাল ও কৃষক') + '\n{{dhr}}\n' + first),
                               page(27, '<section begin="A" />' + second), page(28, third)], ['শৃগাল ও কৃষক'])
        plain = pages_to_paragraphs([
            {'page': '২৬', 'quality': 4, 'wikitext': '{{কেন্দ্র|{{x-larger|শৃগাল ও কৃষক}}}}\n\n' + first},
            {'page': '২৭', 'quality': 4, 'wikitext': second}, {'page': '২৮', 'quality': 4, 'wikitext': third}],
            title='শৃগাল ও কৃষক')
        self.assertEqual(units[0]['paragraphs'][1:], plain)
        self.assertEqual(plain, [{'kind': 'paragraph', 'text': 'এক শৃগাল অতি দ্রুত দৌড়িয়া গিয়া এক কুটীরে প্রবেশ করিল। পরে সে'},
                                 {'kind': 'paragraph', 'text': 'চলিয়া গেল।'}, {'kind': 'paragraph', 'text': 'শেষ কথা।'}])

    def _boundary_book(self):
        # Fables 1-38 on their own level-4 pages; page A (level 3) holds the heading of fable 39; page B (level 4)
        # holds the end of 39 and then the heading of 40 (as scan 55-57).
        titles = [f'গল্প {n}' for n in range(1, 39)] + ['ঈগল ও দাঁড়কাক', 'পক্ষী ও শাকুনিক']
        pages = [page(100 + n, heading(f'গল্প {n}') + f'\n{{{{dhr}}}}\nগল্প {n} এর কথা।' + ENDING) for n in range(1, 39)]
        pages.append(page(139, '<section begin="B" />' + heading('ঈগল ও দাঁড়কাক')
                          + '\n{{dhr}}\nএক ঈগল পক্ষী মেষশাবক লইয়া গেল।\n<section end="B" />', quality=3))
        pages.append(page(140, '<section begin="A" />দাঁড়কাক বদ্ধ হইয়া কা কা করিতে লাগিল।' + ENDING
                          + '<section begin="B" />' + heading('পক্ষী ও শাকুনিক')
                          + '\n{{dhr}}\nএক শাকুনিক এক পক্ষী ধরিয়া ছিল।\n<section end="B" />'))
        return pages, titles

    def test_shared_boundary_page_keeps_only_the_eligible_fable(self):
        pages, titles = self._boundary_book()
        book = spec(titles, 101, 140)
        units, held = pages_to_units(pages, book, select={39, 40}, hold_ineligible=True)
        self.assertEqual([u['key'] for u in units], ['fable-040'])
        self.assertEqual(units[0]['title'], '৪০. পক্ষী ও শাকুনিক')
        self.assertEqual(held, [{'number': 39, 'title': 'ঈগল ও দাঁড়কাক', 'scan_pages': ['১৩৯', '১৪০'],
                                 'levels': [3, 4]}])
        packet = build_book_packet('kathamala-test', book, pages, select={39, 40}, hold_ineligible=True,
                                   **self.metadata())
        raw = source_bytes(packet['source']).decode('utf-8')
        for word in ('ঈগল পক্ষী মেষশাবক', 'দাঁড়কাক বদ্ধ', 'কা কা'):
            self.assertNotIn(word, raw)
        self.assertNotIn('দাঁড়কাক বদ্ধ', json.dumps(packet['clearance'], ensure_ascii=False))
        self.assertIn('এক শাকুনিক এক পক্ষী ধরিয়া ছিল।', raw)

    def test_held_selected_unit_fails_without_hold_flag(self):
        pages, titles = self._boundary_book()
        with self.assertRaises(IntakeError) as caught:
            pages_to_units(pages, spec(titles, 101, 140), select={39, 40}, hold_ineligible=False)
        self.assertEqual(caught.exception.code, 'UNIT_HELD')
        self.assertIn('39.', str(caught.exception))

    def test_unselected_held_unit_is_neither_converted_nor_listed(self):
        pages, titles = self._boundary_book()
        units, held = pages_to_units(pages, spec(titles, 101, 140), select={40}, hold_ineligible=False)
        self.assertEqual(([u['key'] for u in units], held), (['fable-040'], []))

    def test_only_held_units_selected_is_refused(self):
        pages, titles = self._boundary_book()
        with self.assertRaises(IntakeError) as caught:
            pages_to_units(pages, spec(titles, 101, 140), select={39}, hold_ineligible=True)
        self.assertEqual(caught.exception.code, 'NO_UNITS_SELECTED')

    def test_unknown_selection_is_refused(self):
        with self.assertRaises(IntakeError) as caught:
            self.units([page(8, P8)], ['বাঘ ও বক'], select={1, 2})
        self.assertEqual(caught.exception.code, 'UNIT_UNKNOWN')

    def test_extra_heading_is_unit_order_mismatch(self):
        extra = page(9, heading('X') + '\n{{dhr}}\nঅন্য কথা।\n{{nop}}')
        with self.assertRaises(IntakeError) as caught:
            self.units([page(8, P8), extra], ['বাঘ ও বক'])
        self.assertEqual(caught.exception.code, 'UNIT_ORDER_MISMATCH')
        self.assertIn('page ৯', str(caught.exception))

    def test_missing_or_swapped_heading_is_unit_order_mismatch(self):
        two = [page(8, P8), page(9, heading('দাঁড়কাক ও ময়ূরপুচ্ছ') + '\n\nকথা।\n{{nop}}')]
        for titles in (['বাঘ ও বক', 'দাঁড়কাক ও ময়ূরপুচ্ছ', 'শিকারী কুকুর'], ['দাঁড়কাক ও ময়ূরপুচ্ছ', 'বাঘ ও বক']):
            with self.subTest(titles=titles), self.assertRaises(IntakeError) as caught:
                self.units(two, titles)
            self.assertEqual(caught.exception.code, 'UNIT_ORDER_MISMATCH')

    def test_text_before_the_first_heading_is_refused(self):
        with self.assertRaises(IntakeError) as caught:
            self.units([page(8, 'পূর্বের কথা।\n\n' + P8)], ['বাঘ ও বক'])
        self.assertEqual(caught.exception.code, 'UNIT_ORDER_MISMATCH')

    def test_title_differing_from_the_contents_needs_an_override(self):
        p27 = heading('কাক ও জলের কলসী') + '\n{{dhr}}\nএক তৃষ্ণার্ত্ত কাক।\n{{nop}}'
        with self.assertRaises(IntakeError) as caught:
            self.units([page(27, p27)], ['কাক ও জলের কুজো'])
        self.assertEqual(caught.exception.code, 'TITLE_TOC_MISMATCH')
        units, _ = self.units([page(27, p27)], ['কাক ও জলের কুজো'], overrides={
            '1': {'title': 'কাক ও জলের কলসী', 'reason': 'Printed heading.'}})
        self.assertEqual((units[0]['title'], units[0]['paragraphs'][0]['text']),
                         ('১. কাক ও জলের কলসী', 'কাক ও জলের কলসী'))

    def test_ffank_is_a_gap(self):
        body = heading('উদর ও অন্য অন্য অবয়ব') + '\n{{dhr}}\nপ্রথম কথা।{{ফাঁক}}দ্বিতীয় কথা।\n\n{{ফাঁক}}তৃতীয় কথা।\n{{nop}}'
        units, _ = self.units([page(30, body)], ['উদর ও অন্য অন্য অবয়ব'])
        self.assertEqual([p['text'] for p in units[0]['paragraphs'][1:]], ['প্রথম কথা।', 'দ্বিতীয় কথা।', 'তৃতীয় কথা।'])

    def test_profile_rules_do_not_touch_the_no_profile_path(self):
        with self.assertRaises(IntakeError) as caught:
            pages_to_paragraphs([page(8, P8)], title='বাঘ ও বক')
        self.assertEqual(caught.exception.code, 'TITLE_LINE_MISSING')
        for construct in ('{{dhr}}', '<section begin="A" />', '{{ফাঁক}}', '{{smaller|কথা।}}'):
            with self.subTest(construct=construct), self.assertRaises(IntakeError) as caught:
                pages_to_paragraphs([{'page': '১', 'quality': 4,
                                      'wikitext': '{{কেন্দ্র|{{x-larger|গল্প}}}}\n\nকথা।\n' + construct + '\nশেষ।'}],
                                    title='গল্প')
            self.assertEqual(caught.exception.code, 'UNKNOWN_MARKUP')

    def test_book_spec_validation(self):
        good = spec(['ক', 'খ'], 1, 2)
        self.assertIs(validate_book_spec(good), good)
        bad = [dict(good, schema='x'), dict(good, extra=1), dict(good, site='fr.wikisource.org'),
               dict(good, story_pages=[2, 1]), dict(good, story_pages=[1]),
               dict(good, units=[{'number': 1, 'title': 'ক'}, {'number': 3, 'title': 'খ'}]),
               dict(good, units=[{'number': 1, 'title': 'ক'}, {'number': 1, 'title': 'খ'}]),
               dict(good, units=[{'number': 1, 'title': ' '}]), dict(good, units=[]),
               dict(good, title_overrides={'3': {'title': 'গ', 'reason': 'r'}}),
               dict(good, title_overrides={'1': {'title': 'গ'}})]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(IntakeError) as caught:
                validate_book_spec(value)
            self.assertEqual(caught.exception.code, 'BOOK_SPEC_INVALID')
        with self.assertRaises(IntakeError) as caught:
            load_book_spec('no-such-book')
        self.assertEqual(caught.exception.code, 'BOOK_UNKNOWN')

    def test_committed_kathamala_spec(self):
        book = load_book_spec('kathamala-1877')
        self.assertEqual((len(book['units']), book['story_pages'], book['profile']), (68, [8, 91], 'kathamala-1877'))
        self.assertEqual(book['units'][0], {'number': 1, 'title': 'বাঘ ও বক'})
        self.assertEqual(sorted(book['title_overrides'], key=int), ['15', '21', '26', '32', '37', '57'])

    def test_parse_select(self):
        self.assertEqual(parse_select('1-16,40-44'), set(range(1, 17)) | set(range(40, 45)))
        self.assertEqual(parse_select('1-68'), set(range(1, 69)))
        for text in ('', '1-', '0-3', '5-2', 'a'):
            with self.subTest(text=text), self.assertRaises(IntakeError):
                parse_select(text)

    @staticmethod
    def metadata():
        return dict(title='কথামালা, প্রথম খণ্ড', source_ref=SOURCE_REF,
                    source_edition='Vidyasagar, কথামালা, 25th edition, Sanskrit Press, Calcutta, 1877',
                    house='golpo', description='প্রথম খণ্ড।', first_published=1856, author_died=1891,
                    creators=['ঈশ্বরচন্দ্র বিদ্যাসাগর'], today=datetime.date(2026, 11, 29))

    def test_book_packet_validates_and_records_held(self):
        pages, titles = self._boundary_book()
        packet = build_book_packet('kathamala-test', spec(titles, 101, 140), pages, select={1, 39, 40},
                                   hold_ineligible=True, **self.metadata())
        self.assertEqual(set(packet), {'source', 'manifest', 'clearance', 'held'})
        raw = source_bytes(packet['source'])
        self.assertEqual(read_source_bytes(raw), packet['source'])
        self.assertEqual(packet['source']['language'], 'bn')
        validate_manifest(packet['manifest'])
        self.assertEqual(packet['manifest']['provenance']['rights_evidence_refs'], [
            'reo-earnalism-maison:docs/evidence/publication-clearance-kathamala-test-draft.json',
            'reo-earnalism-maison:library/intake/kathamala-test/held_units.json'])
        record = packet['clearance']['books']['kathamala-test']
        self.assertEqual(packet['clearance']['status'], 'DRAFT_PENDING_OWNER_APPROVAL')
        self.assertEqual(record['units'], [
            {'key': 'fable-001', 'number': 1, 'title': '১. গল্প 1', 'scan_pages': ['১০১']},
            {'key': 'fable-040', 'number': 40, 'title': '৪০. পক্ষী ও শাকুনিক', 'scan_pages': ['১৪০']}])
        self.assertEqual(record['held_units_ref'], 'reo-earnalism-maison:library/intake/kathamala-test/held_units.json')
        self.assertEqual([p['page'] for p in record['scan_pages']], ['১০১', '১৪০'])
        self.assertTrue(any(note.startswith('Held (not converted): 1 ') for note in record['review_notes']))
        self.assertIn('Bengali Wikisource transcription', record['text_source_licence']['attribution'])
        self.assertEqual(packet['held']['schema'], HELD_SCHEMA)
        self.assertEqual(set(packet['held']), {'schema', 'slug', 'rule', 'source_ref', 'units'})
        self.assertEqual([u['number'] for u in packet['held']['units']], [39])
        # Nothing held: no record and no reference.
        clean = build_book_packet('kathamala-test', spec(titles, 101, 140), pages, select={1, 40},
                                  hold_ineligible=True, **self.metadata())
        self.assertIsNone(clean['held'])
        self.assertNotIn('held_units_ref', clean['clearance']['books']['kathamala-test'])
        self.assertEqual(len(clean['manifest']['provenance']['rights_evidence_refs']), 1)

    def test_real_kathamala_volume_1(self):
        """The committed 1877 fixture under the spec rule (4.2).

        Fable 45 (পীড়িত সিংহ) runs over scan 61-63, all level 4; scan 64 (level 3) opens with fable 46's heading,
        so by rule 4.2(3) scan 64 is not one of fable 45's pages and fable 45 is eligible. The owner-approved
        Volume 1 (29 Nov, spec 3.1) is these 22 fables, 1-16 and 40-45; it is checked second as an explicit
        selection that needs no holding.
        """
        pages = api_pages(json.loads(FIXTURE.read_text(encoding='utf-8')))
        book = load_book_spec('kathamala-1877')
        units, held = pages_to_units(pages, book, select=set(range(1, 69)), hold_ineligible=True)
        eligible = list(range(1, 17)) + list(range(40, 46))
        self.assertEqual([u['key'] for u in units], [f'fable-{n:03d}' for n in eligible])
        self.assertEqual([h['number'] for h in held], list(range(17, 40)) + list(range(46, 69)))
        self.assertEqual(held[0], {'number': 17, 'title': 'উদর ও অন্য অন্য অবয়ব',
                                   'scan_pages': ['২৯', '৩০', '৩১'], 'levels': [3, 4]})
        # Only fable 17 is held with a level-4 page: scan 57 opens with fable 40's heading, so fable 39 is scan 55-56.
        self.assertEqual({h['number']: h['levels'] for h in held if 4 in h['levels']}, {17: [3, 4]})
        self.assertEqual(held[22], {'number': 39, 'title': 'ঈগল ও দাঁড়কাক', 'scan_pages': ['৫৫', '৫৬'], 'levels': [3]})
        whole = build_book_packet('kathamala-1', book, pages, select=set(range(1, 69)), hold_ineligible=True,
                                  **self.metadata())
        self.assertEqual(whole['clearance']['books']['kathamala-1']['units'][-1],
                         {'key': 'fable-045', 'number': 45, 'title': '৪৫. পীড়িত সিংহ', 'scan_pages': ['৬১', '৬২', '৬৩']})
        self.assertEqual(len(whole['held']['units']), 46)
        made = source_bytes(whole['source'])
        self.assertEqual(hashlib.sha256(made).hexdigest(), KATHAMALA_1_SHA256)
        self.assertEqual(made, (ROOT / 'library/intake/kathamala-1/source.json').read_bytes())
        held_file = json.loads((ROOT / 'library/intake/kathamala-1/held_units.json').read_text(encoding='utf-8'))
        self.assertEqual({key: held_file[key] for key in ('schema', 'slug', 'rule', 'units')},
                         {key: whole['held'][key] for key in ('schema', 'slug', 'rule', 'units')})
        volume_1 = list(range(1, 17)) + list(range(40, 46))
        units, held = pages_to_units(pages, book, select=set(volume_1), hold_ineligible=False)
        self.assertEqual(([u['key'] for u in units], held), ([f'fable-{n:03d}' for n in volume_1], []))
        self.assertEqual(units[11]['paragraphs'][-1],
                         {'kind': 'verse', 'text': 'অহঙ্কার করিলেই পড়িতে হয়।\nনাহঙ্কারাৎ পরো রিপুঃ।'})
        self.assertEqual(units[14]['title'], '১৫. কাক ও জলের কলসী')
        packet = build_book_packet('kathamala-1', book, pages, select=set(volume_1), hold_ineligible=False,
                                   **self.metadata())
        self.assertEqual(len(packet['clearance']['books']['kathamala-1']['units']), 22)
        read_source_bytes(source_bytes(packet['source']))


class IntakeBookCommandTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        api = {'query': {'pages': [
            {'title': f'পাতা:কথামালা - ঈশ্বরচন্দ্র বিদ্যাসাগর (১৮৭৭).pdf/{p["page"]}', 'proofread': {'quality': p['quality']},
             'revisions': [{'revid': p['revision'], 'timestamp': p['timestamp'], 'slots': {'main': {'content': p['wikitext']}}}]}
            for p in [page(n, '') for n in range(1, 8)] + [page(8, P8)]
        ]}}
        # Pages 1-7 are front matter outside story_pages [8, 91]; only page 8 and the real spec's range matter.
        self.api = self.root / 'api.json'
        self.api.write_text(json.dumps(api, ensure_ascii=False), encoding='utf-8')

    def run_command(self, *extra, api=None):
        out = StringIO()
        with override_settings(BASE_DIR=self.root):
            self._call(out, api, extra)
        return out.getvalue()

    def _call(self, out, api, extra):
        call_command('intake_wikisource', 'kathamala-1', '--api-json', str(api or FIXTURE),
                     '--title', 'কথামালা, প্রথম খণ্ড', '--source-ref', SOURCE_REF,
                     '--source-edition', '25th edition, Sanskrit Press, Calcutta, 1877', '--house', 'golpo',
                     '--description', 'প্রথম খণ্ড।', '--first-published', '1856', '--author-died', '1891',
                     '--creator', 'ঈশ্বরচন্দ্র বিদ্যাসাগর', *extra, stdout=out)

    def test_book_write_creates_the_held_record_and_queues_the_draft(self):
        out = self.run_command('--book', 'kathamala-1877', '--select', '1-68', '--hold-ineligible',
                               '--write', '--root', str(self.root))
        self.assertIn('22 units', out)
        self.assertIn('46 held', out)
        held = json.loads((self.root / 'library/intake/kathamala-1/held_units.json').read_text(encoding='utf-8'))
        self.assertEqual((held['schema'], held['slug'], len(held['units'])), (HELD_SCHEMA, 'kathamala-1', 46))
        source = read_source_bytes((self.root / 'library/intake/kathamala-1/source.json').read_bytes())
        self.assertEqual(len(source['units']), 22)
        manifest = json.loads((self.root / 'library/intake/kathamala-1/manifest.json').read_text(encoding='utf-8'))
        self.assertIn('reo-earnalism-maison:library/intake/kathamala-1/held_units.json',
                      manifest['provenance']['rights_evidence_refs'])
        self.assertEqual(ReviewItem.objects.get().kind, 'clearance')

    def test_book_dry_run_writes_nothing(self):
        out = self.run_command('--book', 'kathamala-1877', '--select', '1-16,40-44', '--root', str(self.root))
        self.assertIn('21 units', out)
        self.assertIn('0 held', out)
        self.assertFalse((self.root / 'library').exists())

    def test_held_selection_without_the_flag_fails(self):
        with self.assertRaisesMessage(CommandError, 'UNIT_HELD'):
            self.run_command('--book', 'kathamala-1877', '--select', '1-17', '--root', str(self.root))

    def test_book_options_are_checked(self):
        for extra, code in ((('--select', '1-3'), 'BOOK_REQUIRED'), (('--hold-ineligible',), 'BOOK_REQUIRED'),
                            (('--book', 'kathamala-1877'), 'SELECT_REQUIRED'),
                            (('--book', 'kathamala-1877', '--select', '1', '--keep-hyphen-after', '৮'),
                             'BOOK_OPTION_CONFLICT')):
            with self.subTest(extra=extra), self.assertRaisesMessage(CommandError, code):
                self.run_command(*extra)

    def test_pages_of_another_book_are_refused(self):
        data = json.loads(FIXTURE.read_text(encoding='utf-8'))
        data['query']['pages'][10]['title'] = 'Page:Other.djvu/11'
        other = self.root / 'other.json'
        other.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        with self.assertRaisesMessage(CommandError, 'PAGE_TITLE_MISMATCH'):
            self.run_command('--book', 'kathamala-1877', '--select', '1', api=other)

    def test_incomplete_story_pages_are_refused(self):
        with self.assertRaisesMessage(CommandError, 'PAGES_INCOMPLETE'):
            self.run_command('--book', 'kathamala-1877', '--select', '1', api=self.api)
