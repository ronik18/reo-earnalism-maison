"""The film on the Learn page: played from the owner's YouTube upload, loaded only on request (owner, 24 December 2026)."""
import copy
import hashlib
import json
import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, override_settings

from config.learn_film import validate_learn_film

from .test_tt_library import main, words
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences
from .tt_testing import TTPageCase, sign_in

VIDEO = "abcDEF12_-3"
CONTRACT = json.loads((Path(settings.BASE_DIR) / "contracts/learn-film.json").read_text(encoding="utf-8"))
FILM = validate_learn_film({**CONTRACT, "youtube_video_id": VIDEO})
SECTION = re.compile(r'<section class="tt-ln-film".*?</section>', re.S)
PRIVACY_LINK = "/en/privacy/#s-films-from-youtube"


class LearnFilmContractTests(SimpleTestCase):
    def test_without_a_video_id_there_is_no_film(self):
        for missing in (None, ""):
            self.assertIsNone(validate_learn_film({**CONTRACT, "youtube_video_id": missing}))

    def test_an_address_or_anything_but_a_video_id_is_refused_at_start_up(self):
        for value in ("https://youtu.be/abcDEF12_-3", "abcDEF12_-3?t=1", "short", "abcDEF12_-34", 12345678901):
            with self.subTest(value=value), self.assertRaises(ImproperlyConfigured):
                validate_learn_film({**CONTRACT, "youtube_video_id": value})

    def test_a_film_needs_its_words_and_its_poster(self):
        for key in ("title", "summary", "disclosure", "poster", "poster_alt", "language", "duration_minutes"):
            broken = copy.deepcopy(CONTRACT) | {"youtube_video_id": VIDEO}
            del broken[key]
            with self.subTest(key=key), self.assertRaises(ImproperlyConfigured):
                validate_learn_film(broken)

    def test_the_poster_is_the_file_the_contract_records(self):
        poster = Path(settings.BASE_DIR) / "static" / CONTRACT["poster"]
        self.assertEqual(hashlib.sha256(poster.read_bytes()).hexdigest(), CONTRACT["poster_sha256"])

    def test_the_stylesheet_keeps_the_rules_of_the_design(self):
        css = (Path(settings.BASE_DIR) / "static/maison/tt/learn.css").read_text()
        self.assertEqual(motion_offences(css), [])
        self.assertEqual(colour_offences(css), [])


@override_settings(MAISON_DESIGN="tt", LEARN_FILM=FILM)
class LearnFilmPageTests(TTPageCase):
    def html(self, url="/en/learn/", user=None, **headers):
        client = self.client_class()
        if user:
            sign_in(client, user)
        response = client.get(url, follow=True, **headers)
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def film(self, **values):
        return SECTION.search(self.html(**values))[0]

    def test_without_a_video_the_page_is_as_it_was(self):
        with override_settings(LEARN_FILM=None):
            without = self.html()
        for trace in ("tt-ln-film", "youtube", "film.js"):
            self.assertNotIn(trace, main(without) if trace == "youtube" else without)
        # Nothing else on the page changes when the film is there.
        strip = lambda html: re.sub(r"\s+", " ", SECTION.sub("", main(html)))
        self.assertEqual(strip(self.html()), strip(without))

    def test_the_poster_is_the_sites_own_and_nothing_is_asked_of_youtube_before_play(self):
        html = self.html()
        self.assertRegex(html, r'<img[^>]* src="/static/maison/film/[^"]+\.jpg"[^>]* width="1920"[^>]* height="1080"')
        self.assertNotIn("<iframe", html)
        self.assertNotIn("youtube-nocookie.com", html)
        self.assertNotIn("ytimg", html)
        self.assertRegex(html, r'<script src="/static/maison/tt/film\.js\?v=[0-9a-f]{12}" defer></script>')
        self.assert_policy_clean(html)

    def test_play_is_a_named_button_and_youtube_stays_one_plain_link_away(self):
        film = self.film()
        self.assertRegex(film, rf'<div class="tt-ln-screen" data-film-id="{VIDEO}" data-film-title="{re.escape(CONTRACT["title"])}">')
        self.assertRegex(film, r'<button type="button" class="tt-btn tt-btn--gold tt-ln-play" data-film-play[^>]*>.*?Play film</button>')
        self.assertIn(f'href="https://www.youtube.com/watch?v={VIDEO}"', film)
        self.assertIn(f'href="{PRIVACY_LINK}"', film)

    def test_the_title_and_the_ai_note_are_the_release_packs_words(self):
        said = words(self.film())
        for expected in (CONTRACT["title"], CONTRACT["summary"], CONTRACT["disclosure"],
                         "Playing the film loads YouTube", "English · 9 minutes · Free"):
            self.assertIn(expected, said)
        self.assertIn("Synthetic voice and AI-generated music", said)

    def test_it_is_free_to_everyone_and_never_offered_through_the_pass(self):
        member = get_user_model().objects.create_user("film@example.test", "Film-Passphrase-2026", is_verified=True)
        guest = self.film()
        self.assertEqual(self.film(user=member), guest)
        self.assertNotRegex(guest, r"(?i)\bpass\b|/pass/|sign[- ]?in")

    def test_both_interface_addresses_show_it_and_interview_preparation_does_not(self):
        # There is one English interface: the Bengali address redirects to it.
        self.assertIn("tt-ln-film", self.html("/bn/learn/"))
        self.assertNotIn("tt-ln-film", self.html("/en/interview/sde/"))

    def test_the_privacy_notice_says_playing_the_film_loads_youtube(self):
        for launch in (False, True):
            with self.subTest(india_first=launch), override_settings(INDIA_FIRST_LAUNCH_ENABLED=launch):
                notice = words(main(self.html("/en/privacy/")))
                for fact in ("Films from YouTube", "Pressing play loads YouTube’s player", "youtube-nocookie.com",
                             "Google", "IP address", "store information on your device"):
                    self.assertIn(fact, notice)
                with override_settings(LEARN_FILM=None):
                    self.assertNotIn("youtube", main(self.html("/en/privacy/")).lower())
        self.assertIn('id="s-films-from-youtube"', self.html("/en/privacy/"))
