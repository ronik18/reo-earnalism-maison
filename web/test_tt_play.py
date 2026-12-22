"""The Listening page and the mini player under the tt design: a new look around the same player."""
import json
import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils.html import strip_tags

from .middleware import IN_APP_TOKEN
from .test_play_story import PlayFixture
from .test_tt_reader import specificity
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences, declarations
from .tt_testing import TTPageCase, sign_in

TEMPLATE = "web/tt/play.html"
STATIC = Path(settings.BASE_DIR) / "static/maison"
MINI = "body.tt #persistent-media:has(.player-mini):not(:has(.play-story.pl-full))"
DOCKED = "body.tt:has(.player-mini):not(:has(.play-story.pl-full))"


def split_list(selectors):
    """The selectors of one rule; commas inside brackets, however deep, do not part them."""
    parts, depth = [""], 0
    for char in selectors:
        depth += (char == "(") - (char == ")")
        if char == "," and not depth:
            parts.append("")
        else:
            parts[-1] += char
    return [part.strip() for part in parts]


class PlayPageCase(PlayFixture, TestCase):
    """PlayFixture publishes one playable edition; the comparison helpers come from TTPageCase, without its seeding."""
    both = TTPageCase.both
    assert_parity = TTPageCase.assert_parity
    assert_policy_clean = TTPageCase.assert_policy_clean

    def setUp(self):
        super().setUp()
        self.member = get_user_model().objects.get(pk=self.user.pk)

    def pages(self, path=None):
        return self.both(path or self.path, self.member)

    def bootstrap(self, html):
        boot = json.loads(re.search(r'<script id="story-bootstrap" type="application/json">(.*?)</script>', html, re.S)[1])
        # Signed or minted afresh on each request, so never equal between two renders.
        return re.sub(r"token=[^\"&]+", "token=", json.dumps(boot, sort_keys=True))

    def tab_bar(self, html):
        """The marked tabs, or None where there is no bar."""
        bar = re.search(r'<nav class="tt-tabs".*?</nav>', html, re.S)
        tabs = re.findall(r'<a class="tt-tab" href="[^"]+"([^>]*)>(.*?)</a>', bar[0], re.S) if bar else None
        return tabs and [strip_tags(body).strip() for state, body in tabs if 'aria-current="page"' in state]


class AudioPlayPageTests(PlayPageCase):
    def test_nothing_is_lost_and_the_page_obeys_the_policy(self):
        for path in (self.path, f"{self.path}{self.unit.pk}/"):
            self.assert_parity(path, self.member, template=TEMPLATE)
            _, tt = self.pages(path)
            self.assert_policy_clean(tt)
            self.assertEqual(len(re.findall(r"<h1\b", tt)), 1)

    def test_the_client_gets_the_same_island_and_the_same_data(self):
        bf, tt = self.pages()
        island = r'<div id="story-island">.*?</div>'
        self.assertEqual(re.search(island, bf, re.S)[0], re.search(island, tt, re.S)[0])
        self.assertEqual(self.bootstrap(bf), self.bootstrap(tt))
        self.assertIn('<div id="persistent-media"></div>', tt)
        # The words the client draws, the AI-narration sentence among them.
        catalogue = r'<script id="ui-catalogue".*?</script>'
        self.assertEqual(re.search(catalogue, bf, re.S)[0], re.search(catalogue, tt, re.S)[0])

    def test_the_new_styles_come_after_the_player_stylesheet_the_client_looks_up(self):
        _, tt = self.pages()
        self.assertRegex(tt, r'<link rel="stylesheet" class="pl-css" href="/static/maison/bf/player\.css')
        # client/navigation-state.ts keeps the sheets of this class on every page the player goes on to.
        self.assertRegex(tt, r'<link rel="stylesheet" class="pl-css" href="/static/maison/tt/play\.css')
        names = re.findall(r'<link rel="stylesheet"[^>]* href="/static/maison/([^"?]+)', tt)
        self.assertEqual(names[-4:], ["tt/tt.css", "tt/player.css", "bf/player.css", "tt/play.css"])

    def test_the_phone_tab_bar_is_there_with_listen_current(self):
        for path in (self.path, f"{self.path}{self.unit.pk}/"):
            self.assertEqual(self.tab_bar(self.pages(path)[1]), ["Listen"])

    def test_a_guest_is_sent_to_sign_in_as_before(self):
        found = []
        for design in ("bf", "tt"):
            with override_settings(MAISON_DESIGN=design):
                found.append(self.client_class().get(self.path))
        self.assertEqual([response.status_code for response in found], [302, 302])
        self.assertEqual(found[0]["Location"], found[1]["Location"])

    def test_the_installed_app_gets_the_same_player(self):
        found = []
        for design in ("bf", "tt"):
            client = self.client_class(headers={"user-agent": f"Mozilla/5.0 {IN_APP_TOKEN}"})
            sign_in(client, self.member)
            with override_settings(MAISON_DESIGN=design):
                response = client.get(self.path)
            self.assertTrue(response.wsgi_request.in_app)
            html = response.content.decode()
            found.append((re.search(r'<div id="story-island">.*?</div>', html, re.S)[0], self.bootstrap(html)))
        self.assertEqual(*found)


class FilmPlayPageTests(PlayPageCase):
    with_film = True

    def test_nothing_is_lost_and_the_film_is_not_marked_as_listening(self):
        self.assert_parity(self.path, self.member, template=TEMPLATE)
        bf, tt = self.pages()
        self.assert_policy_clean(tt)
        self.assertEqual(self.bootstrap(bf), self.bootstrap(tt))
        self.assertIsNotNone(json.loads(self.bootstrap(tt))["film"])
        self.assertEqual(self.tab_bar(tt), ["Library"])


@override_settings(FREE_ACCESS_ENABLED=False)
class PassPanelTests(PlayPageCase):
    policy = {"reader": "free", "audio": "paid"}

    def test_the_pass_panel_keeps_its_words_and_links(self):
        get_user_model().objects.filter(pk=self.user.pk).update(is_staff=False, is_superuser=False)
        self.member.refresh_from_db()
        self.assert_parity(self.path, self.member, template=TEMPLATE)
        bf, tt = self.pages()
        panel = r'<section class="pass-panel">.*?</section>'
        self.assertEqual(re.search(panel, bf, re.S)[0], re.search(panel, tt, re.S)[0])
        self.assert_policy_clean(tt)


class PlayStyleTests(SimpleTestCase):
    def setUp(self):
        self.play = (STATIC / "tt/play.css").read_text()
        self.player = (STATIC / "tt/player.css").read_text()

    def rules(self, css):
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        for prelude, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            if not prelude.strip().startswith("@"):
                yield split_list(prelude.strip()), body

    def phone(self, css):
        return "".join(re.findall(r"@media \(max-width:899\.98px\)\{((?:[^{}]*\{[^{}]*\})*)", re.sub(r"/\*.*?\*/", "", css, flags=re.S)))

    def test_budget_palette_and_motion(self):
        self.assertLessEqual(len(self.play.encode()), 24576)
        for css in (self.play, self.player):
            self.assertEqual(colour_offences(css), [])
            self.assertEqual(motion_offences(css), [])

    def test_mini_player_clears_the_tab_bar_and_safe_area(self):
        """The rules are in tt/player.css: the shell loads it on every page, and the mini player follows the listener there."""
        clear = "calc(var(--tt-tab-h) + env(safe-area-inset-bottom))"
        phone = self.phone(self.player)
        self.assertEqual(declarations(phone, MINI)["bottom"], clear)
        # Above 900px its place is the present one.
        self.assertNotIn("bottom", declarations(self.player, MINI))
        # It is the last block of the page and sticks to the foot of the window, so the page grows by its real height,
        # whatever it shows; below it the page keeps only the room of the tab bar.
        self.assertEqual(declarations(self.player, MINI)["position"], "sticky")
        self.assertEqual(declarations(phone, DOCKED)["padding-bottom"], clear)
        shell = (Path(settings.BASE_DIR) / "templates/web/tt/shell.html").read_text()
        self.assertLess(max(shell.index("</main>"), shell.index("</footer>"), shell.index('class="tt-tabs"')),
                        shell.index('<div id="persistent-media">'))
        # bf/player.css loads later and places the bar with an id and two classes at most.
        bf = (STATIC / "bf/player.css").read_text()
        placed = [part for parts, body in self.rules(bf) if re.search(r"(?:^|;)\s*(?:inset|bottom)\s*:", body)
                  for part in parts if part.startswith("#persistent-media:has(.pl-audio)")]
        self.assertTrue(placed)
        self.assertGreater(specificity(MINI), max(map(specificity, placed)))

    def test_every_control_of_the_mini_player_is_a_44px_target(self):
        def size(value):
            return int(value.removesuffix("px"))
        # The deck's sizes come from bf/player.css, at every width it names.
        sizes = {".pl-rnd": [], ".pl-play": []}
        for parts, body in self.rules((STATIC / "bf/player.css").read_text()):
            for part in parts:
                button = re.search(r"\.player-mini \.pl-deck (\.pl-(?:rnd|play))$", part)
                if button:
                    sizes[button[1]] += [size(value) for value in re.findall(r"(?:^|;)(?:width|height):(\d+px)", body)]
        for button, found in sizes.items():
            self.assertGreaterEqual(len(found), 4, button)
            self.assertGreaterEqual(min(found), 44, button)
        # The tools' and the conflict buttons' come from tt/player.css, the slider's from its own test.
        for selector in ("body.tt #persistent-media .pl-tools button", "body.tt #persistent-media .player-mini .pl-conflict button"):
            self.assertGreaterEqual(size(declarations(self.player, selector)["min-height"]), 44, selector)

    def test_the_mini_player_is_a_burgundy_ground(self):
        """Its ground tokens are those of .tt-linen: the focus ring and the conflict buttons read them."""
        linen, dock = declarations((STATIC / "tt/tt.css").read_text(), ".tt-linen"), declarations(self.player, MINI)
        for name in ("--tt-accent", "--tt-accent-hover", "--tt-on-accent", "--tt-label", "--tt-tag-line"):
            self.assertEqual(dock[name], linen[name], name)
        self.assertEqual(dock["--tt-accent"], "var(--tt-gold-on-binding)")
        button = declarations(self.player, "body.tt #persistent-media .player-mini .pl-conflict button")
        self.assertEqual((button["color"], button["border"]), ("var(--tt-accent)", "1.5px solid var(--tt-accent)"))

    def test_play_styles_leave_the_mini_player_alone(self):
        """The docked story has no .pl-full, so it looks the same whether or not this stylesheet is loaded."""
        own = re.compile(r"#story-island(?:$|>\.pl-full\b|>h1\b|>\.eyebrow$|>\.pass-panel\b|:not\(:has\(>\.pl\)\))")
        for parts, _ in self.rules(self.play):
            for part in parts:
                if "#story-island" in part:
                    self.assertRegex(part, own)

    def test_play_styles_stay_on_the_player_and_its_own_page(self):
        """After a walk to another page this stylesheet is still loaded."""
        own = re.compile(r"body\.tt(?::not\(\.reduced-motion\))? #story-island\b|body\.tt main\.pl-page\b|body\.tt\S*\.pl-body\b"
                         r"|body\.tt:is\(\[data-route=play\],\[data-route=play-unit\]\) |body\.tt \.tt-pl__after\b")
        self.assertEqual([part for parts, _ in self.rules(self.play) for part in parts if not own.match(part)], [])

    def test_a_chosen_pill_keeps_its_fill_under_the_pointer(self):
        """A tint there would leave dark ink on burgundy."""
        tinted = [part for parts, body in self.rules(self.play) for part in parts if "color-mix" in body]
        self.assertTrue(tinted)
        for part in tinted:
            self.assertIn(":hover:not([aria-pressed=true],[aria-disabled=true],:disabled)", part)
            self.assertIn(".pl-select:not([data-on]) select", part)

    def test_the_thread_is_the_clients_own_slider(self):
        """Nothing is laid over it, and it keeps a 44px target."""
        client = (Path(settings.BASE_DIR) / "client/player-ui.tsx").read_text()
        self.assertIn('className="pl-wave"', client)
        self.assertIn('role="slider"', client)
        self.assertRegex(self.player, r"\n" + re.escape("body.tt :is(#persistent-media,main) .pl-wave{") + r"[^}]*height:44px")

    def test_bengali_titles_have_room_for_their_signs(self):
        for selector in ("body.tt #story-island>h1:lang(bn)", "body.tt #story-island>.pl-full .pl-titles h1:lang(bn)",
                         "body.tt #story-island>.pl-full .pl-watch-info h1:lang(bn)"):
            self.assertGreaterEqual(float(declarations(self.play, selector)["line-height"]), 1.3)
