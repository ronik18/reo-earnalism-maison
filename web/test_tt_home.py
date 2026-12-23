"""The home page of the Thread and Tongues design, and the pair of editions it opens with."""
import re
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from library.models import Edition
from library.services import catalog_cards, translation_marks

from .i18n import STRINGS
from .pairs import translation_pair
from .social import social_links
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences
from .tt_testing import TTPageCase, add_titles, sign_in
from .views import CAROUSEL_TITLES

EN = "20000000-0000-4000-8000-000000000001"
BN = "20000000-0000-4000-8000-000000000002"
STATIC = Path(settings.BASE_DIR) / "static/maison"
SECTIONS = ["tt-hero", "tt-spread", "tt-features", "tt-shelf", "tt-learn", "tt-install", "tt-follow", "tt-open"]
FEATURES = ["read", "listen", "languages", "learn", "watch", "vault", "devices", "free"]
SAMPLE_LINKS = {"youtube": "https://www.youtube.com/@theearnalism", "x": "https://x.com/theearnalism"}


def essay_link(key):
    """The essay section's link to one book. Without that book on the shelf it is only the library link, which stays."""
    def item(context):
        on_shelf = CAROUSEL_TITLES[key] in {card["title"].strip().casefold() for card in context["cards"]}
        return context["carousel"][key] if on_shelf else None
    return item


def ninth_cover_link(context):
    return reverse("web:title", args=["en", context["cards"][8]["edition_id"]]) if len(context["cards"]) > 8 else None


def listening_room_link(context):
    return None if settings.FEATURES["audio"] else "/en/explore/?format=audio"


# What the present home offers in <main> and the approved design does not, each with its reason.
ESSAY = "The approved design record replaces the essay excerpt with the two-language spread."
DROPPED_HOME = {
    "h-essay": ESSAY,
    essay_link("giant"): ESSAY + " Its Start Chapter 1 link goes with it; the book stays in the shelf and the library.",
    essay_link("bicharak"): ESSAY + " Its link to the Bengali book goes with it; the book stays in the shelf and the library.",
    "h-steps": "The approved design record replaces the four steps with the features.",
    ninth_cover_link: "The approved shelf shows eight covers; the ninth book is behind See all.",
    listening_room_link: "With audio off the Listen card says Coming soon and links to nothing.",
}


def translate():
    """The English fixture edition becomes the labelled translation of the Bengali one."""
    Edition.objects.filter(pk=EN).update(translated_from_id=BN, translation_method="ai", translation_credit="")


def section(html, name):
    start = html.index(f'id="{name}"')
    return html[start:html.index("</section>", start)]


class TranslationPairTests(TTPageCase):
    def cards(self):
        return translation_marks(catalog_cards(territory="IN"), territory="IN")

    def test_an_empty_shelf_has_no_pair(self):
        self.assertIsNone(translation_pair([], "IN"))

    def test_two_unrelated_editions_are_not_a_pair(self):
        self.assertIsNone(translation_pair(self.cards(), "IN"))

    def test_the_original_comes_first_and_the_translation_is_labelled(self):
        translate()
        original, translation = translation_pair(self.cards(), "IN")
        self.assertEqual((original["edition_id"], translation["edition_id"]), (BN, EN))
        self.assertEqual(translation["translation_mark"], {"kind": "translation", "method": "ai", "credit": ""})
        self.assertIn("cover", translation)

    def test_a_translation_that_is_not_live_makes_no_pair(self):
        translate()
        cards = self.cards()
        Edition.objects.filter(pk=EN).update(live_revision=None)
        self.assertIsNone(translation_pair(cards, "IN"))

    def test_a_translation_not_cleared_in_the_readers_territory_makes_no_pair(self):
        translate()
        self.assertIsNone(translation_pair(self.cards(), "GB"))


@override_settings(MAISON_DESIGN="tt")
class HomeTests(TTPageCase):
    def html(self, links=None, **kwargs):
        with mock.patch("web.views.social_links", return_value=social_links(links or {})):
            return self.client.get("/en/", **kwargs).content.decode()

    def member(self):
        user = get_user_model().objects.create_user("home@example.test", "Home-Passphrase-2026", is_verified=True)
        sign_in(self.client, user)
        return user

    def test_the_hero_says_the_line_in_both_tongues_under_one_h1(self):
        html = self.html()
        self.assertEqual(html.count("<h1"), 1)
        heading = html[html.index("<h1"):html.index("</h1>")]
        self.assertIn('id="h-home"', heading)
        self.assertRegex(heading, r'<[^>]+lang="bn"[^>]*>এক গল্প, দুই ভাষা।')
        for words in ("One story,", "two tongues,", "one thread."):
            self.assertIn(words, heading)

    def test_a_member_gets_the_same_single_h1_and_their_reading(self):
        self.member()
        html = self.html()
        self.assertEqual(html.count("<h1"), 1)
        self.assertRegex(html, r'<section class="[^"]*\broom-member\b[^"]*"[^>]* hidden>')
        self.assertIn('id="home-island"', html)

    def test_the_sections_come_in_the_approved_order(self):
        html = self.html(SAMPLE_LINKS)
        self.assertEqual(re.findall(r'<section[^>]* id="(tt-[a-z]+)"', html), SECTIONS)

    def test_the_eight_features_carry_true_labels(self):
        for free, listen in ((True, "Free now"), (False, "Earnalism Pass")):
            with override_settings(FREE_ACCESS_ENABLED=free, FEATURES={**settings.FEATURES, "audio": True, "video": False}):
                response = self.client.get("/en/")
            features = response.context["home_features"]
            self.assertEqual([feature["key"] for feature in features], FEATURES)
            tags = {feature["key"]: str(feature["tag"]) for feature in features}
            self.assertEqual(tags["listen"], listen)
            self.assertEqual(tags["watch"], "Coming soon")
            self.assertEqual((tags["vault"], tags["devices"], tags["free"]), ("Free account", "Free account", "No card"))
            body = section(response.content.decode(), "tt-features")
            self.assertEqual(body.count('class="tt-feature"') + body.count('class="tt-feature tt-feature--soon"'), 8)
        with override_settings(FEATURES={**settings.FEATURES, "video": True}):
            watch = self.client.get("/en/").context["home_features"][4]
        self.assertNotEqual(watch["tag"], "Coming soon")

    def test_listen_is_coming_soon_and_links_nowhere_while_audio_is_off(self):
        for audio in (True, False):
            with self.subTest(audio=audio), override_settings(FREE_ACCESS_ENABLED=True, FEATURES={**settings.FEATURES, "audio": audio}):
                response = self.client.get("/en/")
                card = re.findall(r'<li class="tt-feature[ "].*?</li>', response.content.decode(), re.S)[1]
                self.assertEqual(response.context["home_features"][1]["tag"], "Free now" if audio else "Coming soon")
                self.assertEqual('href="/en/explore/?format=audio"' in card, audio)
                self.assertEqual("<a " in card, audio)
                self.assertEqual("tt-feature--soon" in card, not audio)

    def test_a_kept_place_is_promised_only_as_it_works(self):
        # Progress is kept per edition and format, and only an account carries it to another screen.
        for key in ("tt_knot_line", "tt_install_intro", "tt_open_point_2"):
            english, bengali = STRINGS[key]
            self.assertIn("sign in", english.lower(), key)
            self.assertIn("সাইন ইন", bengali, key)
            self.assertNotIn("voice", english, key)

    def test_the_features_are_never_a_scrolling_row(self):
        html = self.html()
        self.assertRegex(html, r'<ul class="tt-line__row">')
        self.assertNotIn("Features, scrolls sideways", html)

    def test_the_device_pictures_are_decoration_beside_real_names(self):
        install = section(self.html(), "tt-install")
        for item in re.findall(r"<li>(<span class=\"tt-device .*?)</li>", install, re.S):
            self.assertRegex(item, r'^<span class="tt-device [^>]*aria-hidden="true">')
            picture, name = item.rsplit("<b>", 1)
            self.assertNotRegex(picture, r"<a\b|<button|tabindex")
            self.assertEqual(picture.count("<span"), picture.count("</span>"))
            self.assertRegex(name, r"^(Phone|Tablet|Notebook|Laptop|Desktop)</b>")

    def test_the_present_design_does_not_do_the_new_pages_work(self):
        boom = mock.Mock(side_effect=AssertionError("computed for the present design"))
        with override_settings(MAISON_DESIGN="bf"), mock.patch("web.pairs.translation_pair", boom), \
                mock.patch("web.views._with_reading_details", boom), mock.patch("web.views._home_features", boom), \
                mock.patch("web.views._home_devices", boom):
            response = self.client.get("/en/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("home_shelf", response.context)

    def test_the_features_claim_only_what_the_product_does(self):
        html = self.html(SAMPLE_LINKS)
        text = re.sub(r"<[^>]+>", " ", html[html.index("<main"):html.index("</main>")]).lower()
        for claim in ("bookmark", "transcript", "switch language", "notes and lists"):
            self.assertNotIn(claim, text)

    def test_a_pair_opens_side_by_side_with_the_translation_labelled(self):
        translate()
        spread = section(self.html(), "tt-spread")
        self.assertLess(spread.index(BN), spread.index(EN))
        self.assertIn("AI translation", spread)
        self.assertIn('lang="bn">বাংলায় পড়ুন', spread)
        self.assertIn("Read in English", spread)
        self.assertNotIn("More stories are being translated.", spread)

    def test_without_a_pair_the_spread_offers_the_library_and_no_dead_button(self):
        spread = section(self.html(), "tt-spread")
        self.assertIn("More stories are being translated.", spread)
        self.assertIn('href="/en/explore/"', spread)
        self.assertNotIn("<button", spread)
        self.assertNotRegex(spread, r'href="(?:#|)"')

    def test_a_guest_is_not_sent_to_a_reader_that_would_refuse(self):
        translate()
        with mock.patch("web.views.public_preview_data", return_value={}):
            spread = section(self.html(), "tt-spread")
        self.assertNotIn("/read/", spread)
        self.assertIn(f"/titles/{EN}", spread)

    def test_an_empty_shelf_says_arriving_soon(self):
        Edition.objects.update(live_revision=None)
        html = self.html()
        self.assertIn("Arriving soon", section(html, "tt-shelf"))
        self.assertIn("The Selfish Giant", html)
        self.assertNotIn('id="tt-spread"', html)
        self.assertNotIn("data-off=", html)

    def test_the_shelf_shows_eight_covers_with_their_details(self):
        add_titles(9)
        shelf = section(self.html(), "tt-shelf")
        self.assertEqual(shelf.count('class="tt-cover"'), 8)
        self.assertIn("See all 11 editions", re.sub(r"<[^>]+>", "", shelf))
        for name in ("title", "author", "kicker", "summary"):
            self.assertEqual(shelf.count(f" data-{name}="), 8, name)
        self.assertRegex(shelf, r'aria-live="polite"')
        self.assertRegex(shelf, r'data-kicker="[^"]*\d+ min')

    def test_the_shelf_details_do_not_cost_a_query_per_book(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        def paragraph_queries():
            with CaptureQueriesContext(connection) as queries:
                self.html()
            return sum("SUM(LENGTH" in query["sql"].upper() for query in queries)
        before = paragraph_queries()
        add_titles(4)
        self.assertEqual((before, paragraph_queries()), (1, 1))

    def test_the_devices_show_real_covers_only_when_there_are_enough(self):
        self.assertEqual(section(self.html(), "tt-install").count("tt-device__mark"), 5)
        add_titles(3)
        install = section(self.html(), "tt-install")
        self.assertNotIn("tt-device__mark", install)
        self.assertEqual(install.count("tt-device__cover"), 5)

    def test_follow_appears_only_with_links(self):
        self.assertNotIn('id="tt-follow"', self.html())
        follow = section(self.html(SAMPLE_LINKS), "tt-follow")
        self.assertEqual(follow.count('rel="noopener"'), 2)
        self.assertIn("Subscribe", follow)

    def test_the_install_section_has_its_own_hooks_besides_the_shells(self):
        html = self.html()
        install = section(html, "tt-install")
        self.assertEqual((install.count("data-install-app"), install.count("data-install-ios")), (1, 1))
        self.assertEqual((html.count("data-install-app"), html.count("data-install-ios")), (3, 2))

    def test_the_app_is_not_offered_to_a_reader_already_in_it(self):
        from .middleware import IN_APP_TOKEN
        html = self.html(HTTP_USER_AGENT="Mozilla/5.0 " + IN_APP_TOKEN)
        self.assertNotIn('id="tt-install"', html)
        self.assertIn('id="tt-open"', html)

    def test_the_page_is_complete_without_script(self):
        add_titles(4)
        html = self.html()
        main = html[html.index("<main"):html.index("</main>")]
        for button in re.findall(r"<button[^>]*>", main):
            self.assertTrue(" hidden" in button or "data-tt-page" in button, button)
        self.assertRegex(main, r'<div class="tt-index"[^>]* hidden>')
        self.assertEqual(len(re.findall(r'<a class="tt-cover" href="/en/titles/', main)), 6)
        self.assertNotIn("data-off=", main)

    def test_the_shelf_row_offers_a_button_only_where_there_is_a_sample(self):
        # In the row nothing says which book the button is for, so it names the book, and is left out without a sample.
        guest = self.html()
        self.assertNotIn("tt-detail--bare", guest)
        self.assertRegex(guest, r'<p class="tt-detail__first" lang="(en|bn)">')
        self.member()
        self.assertIn("tt-detail--bare", self.html())

    def test_parity_with_the_present_page(self):
        self.assert_parity("/en/", dropped=DROPPED_HOME, template="web/tt/home.html")
        self.assert_parity("/en/", user=self.member(), dropped=DROPPED_HOME, template="web/tt/home.html")

    def test_parity_on_a_shelf_like_productions(self):
        add_titles(9, titles=("The first book", "The Selfish Giant", "বিচারক"))
        member = self.member()
        for user in (None, member):
            for audio in (True, False):
                with self.subTest(member=bool(user), audio=audio), override_settings(FEATURES={**settings.FEATURES, "audio": audio}):
                    self.assert_parity("/en/", user=user, dropped=DROPPED_HOME, template="web/tt/home.html")
                    items = [entry(self.bf_context) for entry in DROPPED_HOME if callable(entry)]
                    self.assertEqual([bool(item) for item in items], [True, True, True, not audio])
                    # Each named link really is one the present page has and the new page has not.
                    with self.assertRaises(AssertionError) as raised:
                        self.assert_parity("/en/", user=user, dropped=("h-essay", "h-steps"))
                    for item in filter(None, items):
                        self.assertIn(repr(item), str(raised.exception))

    def test_no_inline_styles(self):
        self.assert_policy_clean(self.both("/en/")[1])


class HomeAssetTests(SimpleTestCase):
    def setUp(self):
        self.css = (STATIC / "tt/home.css").read_text()
        self.js = (STATIC / "tt/home.js").read_text()

    def test_sizes(self):
        self.assertLessEqual((STATIC / "tt/home.css").stat().st_size, 24 * 1024)
        self.assertLessEqual((STATIC / "tt/home.js").stat().st_size, 4 * 1024)
        self.assertLessEqual((STATIC / "tt/tt.css").stat().st_size, 24 * 1024)
        for name in ("hind-siliguri-bengali-600-normal", "bodoni-moda-latin-600-italic"):
            self.assertLessEqual((STATIC / f"fonts/{name}.woff2").stat().st_size, 70 * 1024)

    def test_every_cover_position_has_a_rule(self):
        for off in range(-3, 4):
            self.assertIn(f'[data-off="{off}"]', self.css)

    def test_the_script_sets_no_inline_style(self):
        self.assertNotIn(".style.", self.js)
        self.assertNotRegex(self.js, r"setAttribute\(\s*['\"]style")

    def test_the_hero_fonts_are_declared_only_here(self):
        for family in ("Hind Siliguri", "Bodoni Moda"):
            self.assertRegex(self.css, r"@font-face\{font-family:'%s'" % family)
            for sheet in STATIC.rglob("*.css"):
                if sheet.name != "home.css" or sheet.parent.name != "tt":
                    self.assertNotIn(family, sheet.read_text(), sheet)

    def test_the_hero_fonts_are_not_in_the_offline_download(self):
        body = self.client.get("/maison-sw.js").content.decode()
        self.assertIn("noto-serif-bengali", body)
        for name in ("hind-siliguri", "bodoni-moda"):
            self.assertNotIn(name, body)

    def test_motion_and_colours_keep_the_rules_of_the_design(self):
        self.assertEqual(motion_offences(self.css), [])
        self.assertEqual(colour_offences(self.css), [])

    def test_every_rule_is_scoped(self):
        css = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        css = re.sub(r"@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}|@font-face\{[^}]*\}", "", css)
        for prelude in re.findall(r"([^{}@]+)\{(?=[^{}]*\})", css):
            for selector in re.split(r",(?![^(]*\))", prelude):
                self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")
