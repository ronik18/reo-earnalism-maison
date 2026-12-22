"""The book page of the Thread and Tongues design (templates/web/tt/title.html)."""
import re
import uuid
from functools import partial
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from library import test_audio_preview as preview_fixtures
from library.models import Edition, Paragraph, Revision, Rights, Unit, Work
from reader.models import Progress

from .test_play_story import DraftFilmPlayTests as DraftFilm, PlayFixture
from .test_tt_library import main, words
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences
from .tt_testing import TTPageCase, _Inventory, add_titles

EN = "20000000-0000-4000-8000-000000000001"
BN = "20000000-0000-4000-8000-000000000002"
CSS = Path(settings.BASE_DIR) / "static/maison/tt/book.css"
MEDIA_ON = {**settings.FEATURES, "audio": True, "video": True}


def url(edition):
    return f"/en/titles/{edition}/"


def tiles(html):
    """{way: (href or None, words)} of the Read, Listen and Watch tiles."""
    found = {}
    for item in re.findall(r"<li>(.*?)</li>", html.split('class="tt-ways"', 1)[1].split("</ul>", 1)[0], re.S):
        link = re.search(r'<a [^>]*href="([^"]*)"', item)
        found[words(item).split()[0]] = (link[1].replace("&amp;", "&") if link else None, words(item))
    return found


def tongue(html):
    """The other tongue section, or None."""
    found = re.search(r'<section class="tt-bk__tongue".*?</section>', html, re.S)
    return found and found[0]


@override_settings(MAISON_DESIGN="tt")
class BookCase(TTPageCase):
    def setUp(self):
        super().setUp()
        self.member = get_user_model().objects.create_user("book@example.test", "Book-Passphrase-2026", is_verified=True)

    def page(self, edition=EN, user=None):
        return main(self.both(url(edition), user)[1])

    def translate(self, **changes):
        Edition.objects.filter(pk=EN).update(**{"translated_from_id": BN, "translation_method": "ai", "translation_credit": "", **changes})


class WaysTests(BookCase):
    def test_title_without_audio_or_film_has_no_listen_or_watch_link(self):
        with override_settings(FEATURES=MEDIA_ON):
            for user in (None, self.member):
                html = self.page(user=user)
                self.assertNotIn("/play/", html)
                self.assertNotRegex(html, r'href="/[^"]*(?:play|listen|watch)')
                ways = tiles(html)
                self.assertEqual(list(ways), ["Read", "Listen", "Watch"])
                for way in ("Listen", "Watch"):
                    self.assertEqual(ways[way], (None, f"{way} Coming soon"))
                self.assertTrue(ways["Read"][0].startswith(f"/en/read/{EN}/"))
                self.assertNotIn("<button disabled", html)

    def test_a_format_that_is_switched_off_is_not_a_link(self):
        from library import services
        real = services.edition_detail
        with override_settings(FEATURES={**settings.FEATURES, "audio": False, "video": False}), mock.patch(
                "library.services.edition_detail", lambda *a, **k: {**real(*a, **k), "formats": ["reader", "audio", "video"]}):
            ways = tiles(self.page())
        self.assertEqual([ways[way][0] for way in ("Listen", "Watch")], [None, None])

    def test_a_guest_without_a_preview_is_told_to_sign_in(self):
        Rights.objects.filter(revision__edition_id=EN, action="preview").delete()
        href, said = tiles(self.page())["Read"]
        self.assertTrue(href.startswith("/en/sign-in/?return_to="))
        self.assertIn("Sign in free", said)

    def test_the_read_tile_gives_the_length_of_this_edition(self):
        edition = add_titles(1)[0]
        self.assertIn("4 min", tiles(self.page(edition.pk))["Read"][1])


@override_settings(MAISON_DESIGN="tt")
class PlayableCase(PlayFixture, TestCase):
    def ways(self):
        response = self.client.get(url(self.edition.pk))
        self.assertIn("web/tt/title.html", [template.name for template in response.templates])
        self.html = main(response.content.decode())
        return tiles(self.html)


class AudioOnlyWaysTests(PlayableCase):
    def test_listen_is_a_link_and_watch_is_not(self):
        ways = self.ways()
        self.assertEqual(ways["Listen"][0], self.path)
        self.assertEqual(ways["Watch"], (None, "Watch Coming soon"))
        self.assertIn('data-funnel-format="listen"', self.html)

    def test_a_guest_signs_in_and_returns_to_the_player(self):
        self.client.logout()
        self.assertEqual(self.ways()["Listen"][0], f"/en/sign-in/?return_to=%2Fen%2Fplay%2F{self.edition.pk}%2F")


class BothWaysTests(PlayableCase):
    with_film = True

    def test_each_way_opens_the_player_in_its_own_mode(self):
        ways = self.ways()
        self.assertEqual([ways[way][0] for way in ("Listen", "Watch")], [f"{self.path}?mode=audio", f"{self.path}?mode=film"])
        for mode, way in (("audio", "Listen"), ("film", "Watch")):
            self.assertEqual(self.client.get(ways[way][0]).context["bootstrap"]["initial_mode"], mode)

    def test_every_part_is_listed_and_the_disclosure_stays(self):
        self.ways()
        self.assertEqual(self.html.split('class="tt-bk__parts"', 1)[1].split("</ol>", 1)[0].count("<li>"), 2)
        self.assertIn("The illustrations and narration in this edition's audio and film are AI-generated.", self.html.replace("&#x27;", "'"))


@override_settings(MAISON_DESIGN="tt")
class SampleWaysTests(TestCase):
    def setUp(self):
        preview_fixtures.PublicAudioPreviewTests.setUp(self)

    def test_a_guest_listens_to_the_public_sample(self):
        html = main(self.client.get(url(self.revision.edition_id)).content.decode())
        self.assertEqual(tiles(html)["Listen"][0], f"/en/play/{self.revision.edition_id}/preview/")


class DraftTests(BookCase):
    def test_a_reviewer_opens_the_draft_film_and_loses_nothing(self):
        DraftFilm.setUp(self)
        revision = Revision.objects.get(edition=self.edition)
        back = uuid.uuid4()
        revision.validation_evidence = {"cover_pair": {"back": {"asset_id": str(back)}}}
        revision.save()
        self.assert_parity(url(self.edition.pk), user=self.staff, template="web/tt/title.html")
        html = self.page(self.edition.pk, self.staff)
        self.assertEqual(tiles(html)["Watch"][0], f"{self.path}?mode=film")
        self.assertEqual(tiles(html)["Listen"][0], None)
        for said in ("Staff draft review", "draft edition", "Offline delivery is not qualified in this local build yet."):
            self.assertIn(said, html)
        self.assertNotIn("data-share-title", html)
        # The back cover stands beside a front one only, as on the present page.
        self.assertNotIn(str(back), html)
        with mock.patch("library.services._cover", return_value={"url": "/front.png", "alt": "Front", "width": 600, "height": 900}):
            self.assert_parity(url(self.edition.pk), user=self.staff, template="web/tt/title.html")
            self.assertIn(f'draft-covers/{back}"', self.page(self.edition.pk, self.staff))


class OtherTongueTests(BookCase):
    def test_an_original_shows_its_translation_with_the_label(self):
        self.translate()
        block = tongue(self.page(BN))
        self.assertIn(f'href="{url(EN)}"', block)
        self.assertIn("The other tongue", block)
        self.assertIn("English · AI translation", words(block))
        self.assertIn("Open the other published edition", block)

    def test_an_edited_translation_names_its_editor(self):
        self.translate(translation_method="ai_edited", translation_credit="A. Editor")
        self.assertIn("Translated with AI, edited by A. Editor", words(tongue(self.page(BN))))

    def test_a_translation_is_labelled_and_shows_its_original_unlabelled(self):
        self.translate()
        html = self.page(EN)
        block = tongue(html)
        self.assertIn(f'href="{url(BN)}"', block)
        self.assertNotIn("AI translation", block)
        self.assertIn("AI translation", html.split(block)[0])

    def test_no_translation_no_block(self):
        # The fixture's two editions share a work, but neither is a translation: the present link stays, the block does not appear.
        html = self.page(EN)
        self.assertIsNone(tongue(html))
        self.assertNotIn("AI translation", html)
        self.assertIn("Open the other published edition", html)
        self.assertIsNone(tongue(self.page(add_titles(1)[0].pk)))

    def test_a_translation_not_live_or_not_cleared_here_is_not_shown(self):
        self.translate()
        Rights.objects.filter(revision__edition_id=EN).update(territories=["SG"])
        self.assertIsNone(tongue(self.page(BN)))
        self.assertNotIn(url(EN), self.page(BN))
        Rights.objects.filter(revision__edition_id=EN).update(territories=["IN"])
        self.assertIsNotNone(tongue(self.page(BN)))
        Edition.objects.filter(pk=EN).update(live_revision=None)
        self.assertIsNone(tongue(self.page(BN)))

    def test_a_translation_filed_under_another_work_is_found(self):
        original, translation = add_titles(1, "bn") + add_titles(1)
        Edition.objects.filter(pk=translation.pk).update(translated_from=original, translation_method="ai")
        self.assertIn(url(translation.pk), tongue(self.page(original.pk)))
        self.assertIn(url(original.pk), tongue(self.page(translation.pk)))


class EditionTests(BookCase):
    def test_facts_come_from_the_edition(self):
        Work.objects.filter(editions=EN).update(creators=["রবীন্দ্রনাথ ঠাকুর"])
        facts = self.page(BN).split('class="tt-bk__facts"', 1)[1].split("</dl>", 1)[0]
        minutes = words(self.page(BN).split('class="tt-bk__facts"', 1)[1]).split(" min · 1 part")[0].split()[-1]
        chars = sum(len(text) for text in Paragraph.objects.filter(unit__revision__edition_id=BN).values_list("text", flat=True))
        self.assertEqual(int(minutes), -(-chars // 900))
        self.assertIn('<dd lang="bn">রবীন্দ্রনাথ ঠাকুর</dd>', facts)
        self.assertIn('<span lang="bn">বাংলা</span>', facts)
        self.assertIn("Changing the interface language keeps this edition and your reading place.", facts)
        self.assertNotIn("Text source", facts)

    def test_the_text_source_keeps_its_credit_licence_and_changes(self):
        source = {"credit": "A Wiki", "licence": "CC BY-SA 4.0", "licence_url": "https://example.test/by-sa", "contributors_url": "https://example.test/people"}
        with mock.patch("web.views._text_source", return_value=source):
            self.assert_parity(url(EN), template="web/tt/title.html")
            facts = self.page().split('class="tt-bk__facts"', 1)[1].split("</dl>", 1)[0]
        for said in ("Text source", "A Wiki", 'href="https://example.test/by-sa" rel="license noopener"', "CC BY-SA 4.0",
                     'href="https://example.test/people" rel="noopener"', "Contributors", "Adapted for reading and listening."):
            self.assertIn(said, facts)

    def test_no_place_is_claimed_because_the_page_is_given_none(self):
        unit = Unit.objects.get(revision__edition_id=EN)
        Progress.objects.create(user=self.member, edition_id=EN, revision=unit.revision, format="reader", last_operation_id=uuid.uuid4(),
                                location={"format": "reader", "unit_id": str(unit.pk), "anchor_id": "", "offset_chars": 0})
        for user in (None, self.member):
            self.assertNotIn("knot is", self.page(user=user).lower())
            self.assertNotIn("tt-progress", self.page(user=user))

    def test_the_shelf_shows_other_books_or_no_heading(self):
        self.assertIn(f'<a class="tt-cover" href="{url(BN)}"', self.page())
        self.assertNotIn(f'<a class="tt-cover" href="{url(EN)}"', self.page())
        Edition.objects.filter(pk=BN).update(live_revision=None)
        self.assertNotIn("More on the shelf", self.page())

    def test_the_present_design_pays_no_new_query(self):
        def companion_queries(design):
            with override_settings(MAISON_DESIGN=design), CaptureQueriesContext(connection) as queries:
                self.client.get(url(EN))
            return sum('"translated_from_id" IN' in query["sql"] for query in queries)
        self.assertEqual(companion_queries("bf"), 0)
        self.assertGreater(companion_queries("tt"), 0)


class BookParityTests(BookCase):
    def check(self, *urls):
        for user in (None, self.member):
            for address in urls:
                with self.subTest(url=address, member=bool(user)):
                    self.assert_parity(address, user=user, template="web/tt/title.html")
                    bf, tt = self.both(address, user)
                    self.assert_policy_clean(tt)
                    self.assertEqual(tt.count("<h1"), 1)
                    ids = re.findall(r'\sid="([^"]+)"', tt)
                    self.assertEqual(len(ids), len(set(ids)))
                    self.assertEqual(set(words(main(bf)).split()) - set(words(main(tt)).split()), set())

    def test_nothing_is_lost(self):
        extra = add_titles(1)[0]
        self.check(url(EN), url(BN), url(extra.pk))
        self.translate()
        self.check(url(EN), url(BN))

    def test_nothing_is_lost_with_downloads(self):
        with override_settings(FEATURES={**settings.FEATURES, "offline_text_audio": True}):
            self.check(url(EN))
            html = self.both(url(EN), self.member)[1]
        self.assertIn('id="downloads-island"', html)
        self.assertIn('id="downloads-bootstrap"', html)

    def test_nothing_is_lost_with_audio_and_film(self):
        from library import services
        real = services.edition_detail
        with override_settings(FEATURES=MEDIA_ON), mock.patch(
                "library.services.edition_detail", lambda *a, **k: {**real(*a, **k), "formats": ["reader", "audio", "video"]}):
            self.check(url(EN))
            self.assertIn("data-funnel-event", _Inventory(self.both(url(EN))[1]).data)

    def test_nothing_is_lost_in_the_app(self):
        self.client_class = partial(self.client_class, HTTP_USER_AGENT="Mozilla/5.0 (Linux; Android 14) EarnalismApp/1.0")
        self.check(url(EN))
        self.assertNotIn("/en/pass/", self.both(url(EN))[1])


class BookStyleTests(SimpleTestCase):
    def setUp(self):
        self.css = CSS.read_text()

    def test_size_motion_and_colours_keep_the_rules_of_the_design(self):
        self.assertLessEqual(CSS.stat().st_size, 24 * 1024)
        self.assertEqual(motion_offences(self.css), [])
        self.assertEqual(colour_offences(self.css), [])

    def test_every_rule_is_scoped(self):
        css = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        for prelude in re.findall(r"([^{}@]+)\{(?=[^{}]*\})", css):
            for selector in re.split(r",(?![^(]*\))", prelude):
                self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")
