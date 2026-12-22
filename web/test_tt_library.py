"""The library family of the Thread and Tongues design: explore and search, a collection, a personal list and the series pages."""
import re
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import SimpleTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from library.models import CatalogCollection, CatalogItem, Edition, Unit
from reader.models import Completion, Progress

from .test_tt_shell import motion_offences
from . import views
from .i18n import STRINGS
from .test_tt_thread import colour_offences, declarations
from .tt_testing import TTPageCase, _Inventory, add_titles

EN = "20000000-0000-4000-8000-000000000001"
BN = "20000000-0000-4000-8000-000000000002"
COLLECTION = "/en/collections/90000000-0000-4000-8000-000000000001/"
LIST = "/en/vault/lists/30000000-0000-4000-8000-000000000001/"
FILTERS = ("access", "author", "content_locale", "duration_max", "duration_min", "format", "house", "level", "q", "recency_days", "topic")
CSS = Path(settings.BASE_DIR) / "static/maison/tt/library.css"


def main(html):
    return html[html.index("<main"):html.index("</main>")]


def words(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


@override_settings(MAISON_DESIGN="tt")
class LibraryCase(TTPageCase):
    def setUp(self):
        super().setUp()
        self.member = get_user_model().objects.create_user("library@example.test", "Library-Passphrase-2026", is_verified=True)

    def page(self, url, user=None):
        return main(self.both(url, user)[1])

    def series(self, count=3):
        editions = add_titles(count)
        series = CatalogCollection.objects.create(slug="evening-stories", title_en="Evening stories", title_bn="সন্ধ্যার গল্প", description_en="Three short ones.",
                                                  kind="series", house="series", published=True)
        for number, edition in enumerate(editions):
            CatalogItem.objects.create(collection=series, edition=edition, sort_order=number)
        return editions

    def place(self, edition):
        unit = Unit.objects.get(revision=edition.live_revision)
        Progress.objects.create(user=self.member, edition=edition, revision=edition.live_revision, format="reader", last_operation_id=uuid.uuid4(),
                                location={"format": "reader", "unit_id": str(unit.pk), "anchor_id": "", "offset_chars": 0})

    def finish(self, edition):
        Completion.objects.create(user=self.member, edition=edition, revision=edition.live_revision, format="reader", is_complete=True, completed_at=timezone.now())


class ExploreTests(LibraryCase):
    def test_the_grid_is_a_list_of_covers_with_real_minutes_and_marks(self):
        Edition.objects.filter(pk=EN).update(translated_from_id=BN, translation_method="ai", translation_credit="")
        add_titles(1)
        html = self.page("/en/explore/")
        items = re.findall(r'<li data-edition-id="([^"]+)">(.*?)</li>', html[html.index('<ul class="tt-grid" id="shelf"'):], re.S)
        self.assertEqual(len(items), 3)
        for edition_id, item in items:
            self.assertEqual(re.findall(r'<a class="tt-cover" href="([^"]+)"', item), [f"/en/titles/{edition_id}/"])
        cards = dict(items)
        self.assertIn("AI translation", cards[EN])
        self.assertIn("Also in English", cards[BN])
        extra = next(item for edition_id, item in items if edition_id not in (EN, BN))
        # 2,800 characters at 900 a minute, rounded up.
        self.assertIn("4 min", words(extra))
        self.assertNotIn("tt-tag", extra)

    def test_minutes_are_reading_minutes_so_an_audio_only_edition_shows_none(self):
        from django.template.loader import render_to_string
        card = {"edition_id": EN, "title": "Heard", "creators": ["A Writer"], "locale": "en", "minutes": 7, "cover": None}
        for formats, minutes, label in ((["audio"], False, "Listen"), (["reader", "audio"], True, "Read · Listen"), (["reader"], True, None)):
            shown = words(render_to_string("web/tt/includes/cover_card.html", {"card": {**card, "formats": formats}, "tags": "1", "ui_locale": "en"}))
            self.assertEqual("7 min" in shown, minutes, formats)
            self.assertEqual("Listen" in shown, label is not None, formats)
            if label:
                self.assertIn(label, shown)

    def test_minutes_cost_one_query_and_the_present_design_none(self):
        def paragraph_queries(design):
            with override_settings(MAISON_DESIGN=design), CaptureQueriesContext(connection) as queries:
                self.client.get("/en/explore/")
            return sum("SUM(LENGTH" in query["sql"].upper() for query in queries)
        self.assertEqual((paragraph_queries("bf"), paragraph_queries("tt")), (0, 1))
        add_titles(4)
        self.assertEqual(paragraph_queries("tt"), 1)

    def test_filters_keep_their_query_names_and_their_choice(self):
        html = self.page("/en/explore/?format=reader&content_locale=bn&q=a&author=b")
        search = next(form for form in _Inventory(html).forms if "q" in form[2])
        self.assertEqual((search[0], search[1], sorted(search[2])), ("get", "", list(FILTERS)))
        for name, value in (("format", "reader"), ("content_locale", "bn")):
            self.assertRegex(html, rf'<input[^>]* type="radio" name="{name}" value="{value}" checked>')
            self.assertEqual(len(re.findall(rf'name="{name}" value="[^"]*" checked', html)), 1)
        # A chosen author is behind More filters, so the panel is open and the choice is in sight.
        self.assertRegex(html, r"<details[^>]* open>")
        self.assertNotRegex(self.page("/en/explore/"), r"<details[^>]* open>")

    def test_the_same_choices_are_offered_as_today(self):
        bf, tt = self.both("/en/explore/")
        for name in ("content_locale", "format"):
            select = re.search(rf'<select[^>]*name="{name}".*?</select>', bf, re.S)[0]
            self.assertEqual(re.findall(rf'type="radio" name="{name}" value="([^"]*)"', tt), re.findall(r'<option value="([^"]*)"', select))

    def test_filter_with_no_titles_shows_the_worded_empty_state(self):
        html = self.page("/en/explore/?format=video")
        self.assertIn("No edition is available for these choices.", html)
        self.assertIn("Clear the filters or choose another content language.", html)
        self.assertIn("0 editions", html)
        for carousel in ('id="shelf"', "tt-grid", "tt-row", "data-off", "tt-cover"):
            self.assertNotIn(carousel, html)

    def test_a_short_search_with_no_result_keeps_its_hint(self):
        bf, tt = self.both("/en/search/?q=zz")
        hint = re.search(r'empty-state.*?</p><p>([^<]+)</p>', bf, re.S)[1]
        self.assertIn(hint, main(tt))

    def test_the_count_says_when_there_is_more(self):
        self.assertIn("2 editions", self.page("/en/explore/"))
        self.assertIn("1 edition<", self.page("/en/explore/?content_locale=bn"))
        self.assertIn("Showing 1 edition<", self.page("/en/explore/?limit=1"))

    def test_saved_filters_are_only_for_a_member(self):
        self.assertNotIn("data-saved-filters", self.page("/en/explore/"))
        self.assertIn("data-saved-filters", self.page("/en/explore/", self.member))

    def test_a_closed_house_is_words_and_an_open_one_a_link(self):
        html = self.page("/en/explore/")
        self.assertRegex(html, r'<span class="tt-lib__soon" aria-disabled="true">Classics')
        self.assertRegex(html, r'<a class="tt-chip" href="\?house=golpo&amp;content_locale=">Golpo Stories</a>')


class SeriesTests(LibraryCase):
    def heading(self, url):
        html = main(self.client.get(url).content.decode())
        return html[html.index("<header"):html.index("</header>")]

    def rows(self, user=None):
        html = self.page("/en/series/evening-stories/", user)
        return re.findall(r'<li class="(tt-ep[^"]*)">(.*?)</li>', html, re.S)

    def test_each_row_shows_its_real_state_and_what_can_be_done(self):
        finished, current, unread = self.series()
        self.finish(finished)
        self.place(current)
        rows = self.rows(self.member)
        self.assertEqual([state for state, _ in rows], ["tt-ep is-finished", "tt-ep is-current", "tt-ep is-unread"])
        for _, row in rows:
            self.assertEqual(row.count("tt-ep__do"), 1)
        # The title and the action; an episode with a saved place offers both ways on, as the present page does.
        self.assertEqual([len(re.findall(r"<a ", row)) for _, row in rows], [2, 3, 2])
        self.assertIn("Finished", rows[0][1])
        self.assertIn("Your knot is here", rows[1][1])
        self.assertIn("tt-knot", rows[1][1])
        self.assertRegex(rows[1][1], rf'<a class="tt-btn[^"]*" href="/en/read/{current.pk}/[^"]+">Continue</a>')
        self.assertIn(f'href="/en/titles/{current.pk}/">Open this edition</a>', rows[1][1])
        self.assertIn(f'href="/en/titles/{unread.pk}/">Open this edition</a>', rows[2][1])
        for word in ("Finished", "knot is here", "Continue"):
            self.assertNotIn(word, words(rows[2][1]))

    def test_a_finished_book_with_a_place_keeps_its_way_back(self):
        edition = self.series(1)[0]
        self.finish(edition)
        self.place(edition)
        [(state, row)] = self.rows(self.member)
        self.assertEqual(state, "tt-ep is-finished")
        self.assertIn("Finished", row)
        self.assertRegex(row, rf'href="/en/read/{edition.pk}/[^"]+">Continue</a>')
        self.assertIn(f'href="/en/titles/{edition.pk}/">Open this edition</a>', row)

    def test_an_episode_with_a_saved_place_keeps_every_action_of_the_present_page(self):
        edition = self.series(1)[0]
        self.place(edition)
        words_of = lambda html: sorted(re.findall(r">(Continue|Open this edition)</a>", main(html)))
        bf, tt = map(words_of, self.both("/en/series/evening-stories/", self.member))
        self.assertEqual(bf, ["Continue", "Open this edition"])
        self.assertEqual(tt, bf)

    def test_the_bengali_accent_would_not_repeat_a_bengali_interface(self):
        """No address gives a Bengali interface today (web.i18n.text answers in English), so it is put in place here."""
        self.series()
        real = views.context
        for url, word in (("/en/series/", "ধারাবাহিক"), ("/en/series/evening-stories/", "ধারাবাহিক"), ("/en/explore/", "গ্রন্থাগার")):
            with self.subTest(url=url):
                self.assertEqual(self.heading(url).count(word), 1)
                with mock.patch("web.templatetags.maison.text", lambda key, locale: STRINGS[key][1]), \
                        mock.patch("web.views.context", lambda *args, **extra: {**real(*args, **extra), "ui_locale": "bn"}):
                    head = self.heading(url)
                self.assertNotIn("tt-lib__bn", head)
                eyebrow = STRINGS["series" if "series" in url else "explore"][1]
                self.assertEqual(words(re.search(r'<p class="tt-eyebrow">(.*?)</p>', head, re.S)[1]), eyebrow)

    def test_a_guest_sees_no_state(self):
        self.series()
        self.assertEqual([state for state, _ in self.rows()], ["tt-ep"] * 3)
        self.assertNotIn("Finished", self.page("/en/series/evening-stories/"))

    def test_the_index_lists_series_or_says_there_are_none(self):
        self.assertIn("There are no released series yet. Explore the library in the meantime.", self.page("/en/series/"))
        self.series()
        self.assertIn('<a href="/en/series/', self.page("/en/series/"))

    def test_a_series_with_no_episode_says_so(self):
        self.series()
        CatalogItem.objects.all().delete()
        html = self.page("/en/series/evening-stories/")
        self.assertIn("No episodes are available on this page.", html)
        self.assertNotIn("tt-vthread", html)


class LibraryParityTests(LibraryCase):
    URLS = {"/en/explore/": "search", "/en/search/?q=story": "search", "/en/explore/?format=video": "search", "/en/explore/?limit=1&level=": "search",
            COLLECTION: "collection", COLLECTION + "?limit=1": "collection", "/en/series/": "series", "/en/series/evening-stories/": "series"}

    def test_nothing_is_lost_and_no_style_is_inline(self):
        finished, current, _ = self.series()
        self.finish(finished)
        self.place(finished)
        self.place(current)
        for user in (None, self.member):
            for url, name in (self.URLS if user is None else {**self.URLS, LIST: "list"}).items():
                with self.subTest(url=url, member=bool(user)):
                    # The link to the next page carries a cursor signed with the second it was made in: both designs get the same second.
                    with mock.patch("django.core.signing.TimestampSigner.timestamp", return_value="1xfxqx"):
                        self.assert_parity(url, user=user, template=f"web/tt/{name}.html")
                    html = self.both(url, user)[1]
                    self.assert_policy_clean(html)
                    self.assertEqual(html.count("<h1"), 1)

    def test_the_empty_series_index_loses_nothing(self):
        self.assert_parity("/en/series/", template="web/tt/series.html")

    def test_every_word_of_the_present_pages_is_still_there(self):
        self.series()
        for url in ("/en/explore/", "/en/explore/?format=video", COLLECTION, "/en/series/", "/en/series/evening-stories/", LIST):
            with self.subTest(url=url):
                bf, tt = (words(main(html)) for html in self.both(url, self.member))
                self.assertEqual(set(bf.split()) - set(tt.split()), set())

    def test_the_personal_list_hides_its_legend_with_the_new_designs_class(self):
        html = self.page(LIST, self.member)
        self.assertIn('<legend class="tt-visually-hidden">', html)
        self.assertIn('<fieldset id="list-controls" disabled>', html)
        self.assertRegex(html, r'<button[^>]* id="list-retry" type="button" hidden>')


class LibraryStyleTests(SimpleTestCase):
    def setUp(self):
        self.css = CSS.read_text()

    def test_size_motion_and_colours_keep_the_rules_of_the_design(self):
        self.assertLessEqual(CSS.stat().st_size, 24 * 1024)
        self.assertEqual(motion_offences(self.css), [])
        self.assertEqual(colour_offences(self.css), [])

    def test_an_episode_title_is_a_44px_target(self):
        link, title = declarations(self.css, "body.tt .tt-ep__t>a"), declarations(self.css, "body.tt .tt-ep__t")
        size, leading = map(float, re.search(r"(\d+)px/([\d.]+)", title["font"]).groups())
        pad = float(re.fullmatch(r"(\d+)px 0", link["padding"])[1])
        self.assertGreaterEqual(size * leading + 2 * pad, 44)
        self.assertEqual((link["display"], link["margin"], link["min-width"]), ("inline-block", f"-{pad:.0f}px 0", "44px"))

    def test_every_rule_is_scoped(self):
        css = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        for prelude in re.findall(r"([^{}@]+)\{(?=[^{}]*\})", css):
            for selector in re.split(r",(?![^(]*\))", prelude):
                self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")
