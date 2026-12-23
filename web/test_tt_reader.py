"""The reading page of the Thread and Tongues design (templates/web/tt/reader.html)."""
import json
import re
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from accounts.models import Preferences
from library import services
from library.models import Edition

from .test_play_story import PlayFixture
from .test_tt_library import main
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences
from .tt_testing import TTPageCase, sign_in

EN = "20000000-0000-4000-8000-000000000001"
BN = "20000000-0000-4000-8000-000000000002"
EN_URL = f"/en/read/{EN}/40000000-0000-4000-8000-000000000001/"
BN_URL = f"/en/read/{BN}/40000000-0000-4000-8000-000000000002/"
TEMPLATE = "web/tt/reader.html"
CSS = Path(settings.BASE_DIR) / "static/maison/tt/reader.css"
THREAD = re.compile(r'<span class="tt-vthread tt-rd-thread" aria-hidden="true"><img class="tt-knot"[^>]*></span>')
PARALLEL = re.compile(r'id="parallel-[^"]*"|class="parallel-[^"]*"|data-parallel[-\w]*|data-companion[-\w]*')


def reading_text(html):
    return html[html.index('<div class="reading-text"'):html.index('<div id="reader-controls"')]


def toolbar(html):
    return html[html.index('<div class="reader-tools"'):html.index("<main")]


@override_settings(MAISON_DESIGN="tt", FREE_ACCESS_ENABLED=True)
class ReaderCase(TTPageCase):
    def setUp(self):
        super().setUp()
        self.member = get_user_model().objects.create_user("reader@example.test", "Reader-Passphrase-2026", is_verified=True)

    def translate(self):
        Edition.objects.filter(pk=EN).update(translated_from_id=BN, translation_method="ai", translation_credit="")

    def check(self, url, user=None):
        """Parity, policy, and the reader's own markup: the toolbar, the text and the bootstrap are the present page's."""
        self.assert_parity(url, user=user, template=TEMPLATE)
        bf, tt = self.both(url, user)
        self.assert_policy_clean(tt)
        self.assertEqual(toolbar(tt), toolbar(bf))
        self.assertEqual(THREAD.subn("", main(tt)), (main(bf), 1))
        data = [json.loads(re.search(r'<script id="reader-bootstrap"[^>]*>(.*?)</script>', html, re.S)[1]) for html in (bf, tt)]
        for bootstrap in data:
            bootstrap.pop("device_id")  # each render signs in on a device of its own
        self.assertEqual(*data)
        return tt


class ReaderPageTests(ReaderCase):
    def test_a_guest_and_a_member_keep_everything_the_reader_needs(self):
        for url in (EN_URL, BN_URL):
            for user in (None, self.member):
                with self.subTest(url=url, member=bool(user)):
                    self.check(url, user)

    def test_a_translation_keeps_its_label(self):
        self.translate()
        for user in (None, self.member):
            self.assertIn('<p class="fine">AI translation</p>', self.check(EN_URL, user))

    def test_the_saved_reader_theme_reaches_the_page(self):
        for theme in ("light", "sepia", "dark", "true_black"):
            Preferences.objects.update_or_create(user=self.member, defaults={"reader_theme": theme})
            html = self.check(EN_URL, self.member)
            self.assertIn(f'data-reader-theme-saved="{theme}"', html)
            self.assertNotIn("room/reader-theme.js", html)
        self.assertIn("room/reader-theme.js", self.both(EN_URL)[1])

    def test_the_present_stylesheet_stays_and_the_new_one_follows_it(self):
        html = self.both(EN_URL)[1]
        self.assertLess(html.index("maison/bf/reader.css"), html.index("maison/tt/reader.css"))

    def test_the_thread_and_knot_are_decoration(self):
        self.translate()
        for url, user in ((EN_URL, None), (BN_URL, self.member)):
            html = self.both(url, user)[1]
            self.assertEqual(len(THREAD.findall(html)), 1)
            self.assertIn('alt="" aria-hidden="true"', THREAD.search(html)[0])
            self.assertNotRegex(THREAD.search(html)[0], r"tabindex|<a |<button|data-|id=")


class LanguageSwitchTests(ReaderCase):
    def test_title_without_translation_has_no_language_switch(self):
        for user in (None, self.member):
            html = self.check(BN_URL, user)
            self.assertNotIn("Side by side", main(html) + toolbar(html))
            self.assertEqual(PARALLEL.findall(main(html) + toolbar(html)), [])

    def test_side_by_side_is_offered_from_both_editions_of_a_pair(self):
        self.translate()
        for url in (EN_URL, BN_URL):
            html = self.check(url, self.member)
            self.assertIn('<button id="parallel-toggle" type="button" aria-pressed="false" aria-controls="reading-text" hidden>Side by side</button>', html)

    def test_side_by_side_is_left_out_where_the_present_page_leaves_it_out(self):
        self.translate()
        self.assertNotIn("parallel-toggle", self.check(BN_URL))
        with mock.patch.object(services, "parallel_companion", return_value=None):
            self.assertNotIn("parallel-toggle", self.check(BN_URL, self.member))
        with override_settings(FREE_ACCESS_ENABLED=False):
            self.assertNotIn("parallel-toggle", self.check(BN_URL, self.member))

    def test_parallel_hooks_are_unchanged_and_the_original_comes_first(self):
        self.translate()
        for url in (EN_URL, BN_URL):
            bf, tt = self.both(url, self.member)
            hooks = PARALLEL.findall(tt)
            self.assertEqual(hooks, PARALLEL.findall(bf))
            for hook in ("data-parallel", "data-parallel-row", "data-parallel-head", 'class="parallel-row"', 'class="parallel-cell"'):
                self.assertIn(hook, hooks)
            rows = reading_text(tt).split('<div class="parallel-row" data-parallel-row>')[1:]
            self.assertTrue(rows)
            for row in rows:
                self.assertEqual(re.findall(r'class="parallel-cell" lang="(\w+)"', row), ["bn", "en"])


@override_settings(MAISON_DESIGN="tt")
class PlayableReaderTests(PlayFixture, TestCase):
    def test_a_title_with_audio_keeps_its_play_story_link(self):
        user = get_user_model().objects.get(pk=self.user.pk)
        pages = []
        for design in ("bf", "tt"):
            client = self.client_class()
            sign_in(client, user)
            with override_settings(MAISON_DESIGN=design):
                response = client.get(f"/en/read/{self.edition.pk}/{self.unit.pk}/")
            pages.append(toolbar(response.content.decode()))
        self.assertIn(TEMPLATE, [template.name for template in response.templates])
        self.assertIn('data-format-switch="play"', pages[1])
        self.assertEqual(*pages)


def arguments(selector):
    """The selector with each :is()/:has()/:not() cut out, and the lists that were inside them."""
    outside, inside, depth = "", [], 0
    for char in re.sub(r":(?:is|has|not)\(", "(", selector):
        depth -= char == ")"
        if depth:
            inside[-1] += char
        elif char == "(":
            inside.append("")
        elif char != ")":
            outside += char
        depth += char == "("
    return outside, inside


def split_list(selectors):
    return [part.strip() for part in re.split(r",(?![^(]*\))", selectors)]


def specificity(selector):
    """(ids, classes, elements); a list inside :is(), :has() or :not() counts as its strongest member."""
    outside, inside = arguments(selector)
    outside, pseudo_elements = re.subn(r"::[-\w]+", "", outside)
    total = [len(re.findall(r"#[-\w]+", outside)), len(re.findall(r"\.[-\w]+|\[[^]]*\]|:[-\w]+", outside)),
             len(re.findall(r"(?:^|[\s>+~])[a-z][-\w]*", outside)) + pseudo_elements]
    for group in inside:
        total = [a + b for a, b in zip(total, max(specificity(part) for part in split_list(group)))]
    return tuple(total)


class ReaderStyleTests(SimpleTestCase):
    def setUp(self):
        self.css = CSS.read_text()
        self.plain = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)

    def test_size_palette_and_motion(self):
        self.assertLessEqual(CSS.stat().st_size, 24 * 1024)
        self.assertEqual(colour_offences(self.css), [])
        self.assertEqual(motion_offences(self.css), [])

    def test_every_rule_is_scoped_to_the_new_reading_page(self):
        rules = re.sub(r"@media[^{]*\{", "", self.plain)
        for prelude in re.findall(r"([^{}]+)\{[^{}]*\}", rules):
            while "(" in prelude:  # the commas inside :is() and :has() do not separate selectors
                prelude = re.sub(r"\([^()]*\)", "", prelude)
            for selector in prelude.split(","):
                self.assertRegex(selector.strip(), r"^body\.tt(?:\.room-focused)?\[data-route=reader\]")

    def test_reading_measure_and_type_stay_with_the_readers_settings(self):
        """room.css and app.css own the widths, the text size, its leading and its typeface."""
        self.assertNotIn("--reader-", self.plain)
        self.assertNotIn("--rd-bg:", self.plain)
        self.assertNotIn("--rd-fg:", self.plain)
        for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", self.plain):
            if "tt-knot" not in prelude:
                self.assertNotIn("max-width:", body, prelude)
            if re.search(r"reading-text(?!.*(?:parallel-label|tt-rd-thread))|parallel-(?:cell|row)", prelude):
                self.assertNotRegex(body, r"(?:^|;)\s*(?:font|line-height|color|letter-spacing|text-align)\b", prelude)

    def test_below_900px_a_row_stacks_the_original_then_the_translation(self):
        narrow = re.search(r"@media \(max-width:899\.98px\)\{(.*?)\n\}", self.plain, re.S)[1]
        self.assertRegex(narrow, r"\.parallel-row\)\{grid-template-columns:minmax\(0,1fr\)\}")
        self.assertNotRegex("".join(re.findall(r"[^{}]*parallel-(?:row|cell)[^{}]*\{[^{}]*\}", narrow)), r"(?<![-\w])order:|column-reverse")

    def test_specificity_counts_the_strongest_member_of_a_list(self):
        self.assertEqual(specificity("body.a .b :is(.c,.d,#e):hover"), (1, 3, 1))
        self.assertEqual(specificity("body.a[data-route=reader] .b .c:hover"), (0, 5, 1))

    def test_a_hovered_bar_control_changes_its_fill_and_its_ink_together_in_both_views(self):
        """The present book view's hover rule holds an id, so a weaker rule here would lose its fill and keep its ink."""
        bf = re.sub(r"/\*.*?\*/", "", (CSS.parent.parent / "bf/reader.css").read_text(), flags=re.S)
        present = [selector.strip() for selector in re.findall(r"([^{}]+:hover)\{background:", bf)
                   if "rd-view-book .reader-toolbar" in selector]
        self.assertEqual(len(present), 1)
        controls = set()
        for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", self.plain):
            if ".reader-toolbar" not in prelude or ":hover" not in prelude.replace(":not(:hover)", ""):
                continue
            self.assertIn("background:var(--tt-gold-on-binding)", body)
            self.assertIn(";color:var(--tt-ink)", body)
            for selector in split_list(prelude):
                self.assertNotIn("rd-view", selector)
                self.assertGreaterEqual(specificity(selector), specificity(present[0]), selector)
                controls.update(re.findall(r"\.room-back|\.reader-tool\b(?!bar)|\.format-switch-item|#parallel-toggle", selector))
        self.assertEqual(controls, {".room-back", ".reader-tool", ".format-switch-item", "#parallel-toggle"})

    def test_the_current_control_keeps_its_own_fill_under_a_pointer_that_stays_after_a_tap(self):
        """On a touch screen no hover rule of this sheet applies, and the present one, which does, must not win."""
        bf = re.sub(r"/\*.*?\*/", "", (CSS.parent.parent / "bf/reader.css").read_text(), flags=re.S)
        [hover] = [selector.strip() for selector in re.findall(r"([^{}]+:hover)\{background:", bf) if "rd-view-book .reader-toolbar" in selector]
        found = [(prelude.strip(), body) for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", self.plain)
                 if "[aria-current]" in prelude and "background:" in body]
        self.assertEqual(len(found), 1)
        self.assertIn("background:var(--tt-gold-on-binding);box-shadow:none;color:var(--tt-ink)", found[0][1])
        for selector in split_list(found[0][0]):
            self.assertGreater(specificity(selector), specificity(hover), selector)

    def test_on_a_phone_the_book_views_title_has_as_much_room_on_each_side(self):
        columns = re.search(r"rd-view-book \.reader-toolbar:has\([^{]*\.room-wrap\{grid-template-columns:(\S+) minmax\(0,1fr\) (\S+?)[;}]", self.plain)
        self.assertEqual(columns[1], columns[2])

    def test_the_settings_are_drawn_last_in_the_bar_as_they_are_reached_last(self):
        rules = [(prelude, body) for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", self.plain) if ".reader-toolbar" in prelude]
        orders = {name: {value for prelude, body in rules if name in arguments(prelude)[0] + (arguments(prelude)[1] or [""])[-1]
                         for value in re.findall(r"(?<![-\w])order:(\d+)", body)}
                  for name in ("#reader-chapters-trigger", "#parallel-toggle", "#reader-view-toggle", "#reader-settings-trigger")}
        self.assertEqual(set(map(frozenset, orders.values())), {frozenset({"2"})}, orders)
        for prelude, body in rules:
            if "#reader-settings-trigger" in prelude:
                self.assertNotIn("position:", body)

    def test_stacked_the_translation_label_wears_the_tint_of_its_slips(self):
        tinted = [prelude for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", self.plain) if "var(--tt-gold-line) 16%" in body]
        self.assertEqual(len(tinted), 1)
        for part in ("parallel-cell+.parallel-cell", "p.parallel-label+p.parallel-label"):
            self.assertIn(part, tinted[0])
