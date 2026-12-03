"""Concept B+F home (3 Dec 2026): hero with shelf art, burgundy "Find your next chapter" wall of real editions, the
"Read a page, not a feed." essay whose single chapter action is "Start Chapter 1 free", Read/Listen/Learn rows, four steps and the closing band."""
import io
import re
import tempfile
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from .views import carousel_links

HEADLINES = ["Carry a world of stories into your day.", "Find your next chapter.", "Read a page, not a feed.",
             "Read. Listen. Learn.", "One short step at a time.", "Make room for another chapter."]
GIANT = {"edition_id": "11111111-1111-4111-8111-111111111111", "title": "The Selfish Giant", "locale": "en"}
JUDGE = {"edition_id": "22222222-2222-4222-8222-222222222222", "title": "বিচারক", "locale": "bn"}


class CarouselLinkTests(SimpleTestCase):
    def test_guest_signs_up_and_returns_to_that_books_first_chapter(self):
        links = carousel_links([GIANT, JUDGE], "en", authenticated=False)
        self.assertEqual(links["giant"], f"/en/sign-up/?return_to=/en/read/{GIANT['edition_id']}/")
        self.assertEqual(links["bicharak"], f"/en/sign-up/?return_to=/en/read/{JUDGE['edition_id']}/")

    def test_unpublished_title_falls_back_to_the_library(self):
        self.assertEqual(carousel_links([], "en", authenticated=False),
                         {"giant": "/en/sign-up/?return_to=/en/explore/", "bicharak": "/en/sign-up/?return_to=/en/explore/"})

    def test_member_goes_straight_to_the_chapter(self):
        links = carousel_links([GIANT], "en", authenticated=True)
        self.assertEqual(links, {"giant": f"/en/read/{GIANT['edition_id']}/", "bicharak": "/en/explore/"})


class RoomHomeTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, MAISON_LOCAL_FIXTURES=True, LOCAL=True)
        override.enable(); self.addCleanup(override.disable)
        call_command("seed_local_pilot", stdout=io.StringIO())

    def html(self):
        response = self.client.get("/en/")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def test_home_uses_the_bf_page_stylesheet_and_shell(self):
        page = self.html()
        for needle in ("maison/bf/home.css", "maison/fonts/typography.css", "maison/logo.png",
                       'data-route="home"', '<html lang="en"', 'class="room-home bfh"'):
            self.assertIn(needle, page)
        self.assertRegex(page, r'<a[^>]*aria-current="page"[^>]*>Home</a>')
        self.assertNotIn("pc-halo", page)
        self.assertNotIn("fonts.googleapis", page)
        self.assertTrue((Path(settings.BASE_DIR) / "static/maison/bf/home.css").is_file())

    def test_hero_shelf_art_and_wall_show_the_real_editions_with_covers_sized(self):
        page = self.html()
        main = page.split("<main", 1)[1].split("</main>", 1)[0]
        art = re.search(r'<div class="bfh-shelf-art"[^>]*>(.*?)</div>', main, re.S).group(1)
        self.assertGreaterEqual(art.count("<a "), 1)
        self.assertIn("/en/titles/", art)
        wall = re.search(r'<ul class="bfh-wall-grid"[^>]*>(.*?)</ul>', main, re.S).group(1)
        self.assertEqual(wall.count("<li>"), 2)  # the two seeded editions, first card large via CSS
        self.assertIn("The River Notebook", wall)
        for img in re.findall(r"<img [^>]*>", art + wall):
            self.assertIn('width="320" height="480"', img)
            self.assertIn("alt=", img)
        for img in re.findall(r"<img [^>]*>", wall):
            self.assertIn('loading="lazy"', img)

    def test_empty_catalogue_keeps_the_illustrated_hero_and_arriving_soon_wall(self):
        from unittest.mock import patch
        with patch("library.services.catalog_cards", return_value=[]):
            page = self.html()
        self.assertIn("maison/art/hero.png", page)
        self.assertIn("Arriving soon", page)
        self.assertNotIn("bfh-shelf-art", page)

    def test_page_obeys_the_content_security_policy(self):
        page = self.html()
        self.assertNotRegex(page, r'\sstyle="')
        for tag in re.findall(r"<script\b[^>]*>", page):
            self.assertTrue('src="' in tag or 'type="application/json"' in tag, tag)

    def test_sections_essay_and_single_chapter_action(self):
        page = self.html()
        text = re.sub(r"<[^>]+>", "", page)
        for headline in HEADLINES:
            self.assertIn(headline, text)
        for label in ("Read.", "Listen", "Learn", "Watch a short lesson", "Read the notes", "Check what stuck", "Carry on later"):
            self.assertIn(label, text)
        self.assertEqual(page.count("Start Chapter 1 free"), 1)
        self.assertIn("Every afternoon, as they were coming from school", text)
        self.assertIn("Coming soon", page)
        main = page.split("<main", 1)[1].split("</main>", 1)[0]
        # hero, chapter-one, its Bengali sibling and the closing band all send a guest through sign-up and back.
        self.assertEqual(len(re.findall(r'href="/en/sign-up/\?return_to=/en/', main)), 4)

    def test_every_data_hook_and_destination_survives(self):
        page = self.html()
        main = page.split("<main", 1)[1].split("</main>", 1)[0]
        for url in ("/en/explore/", "/en/series/"):
            self.assertIn(f'href="{url}"', main)
        self.assertRegex(main, r'href="/en/titles/[0-9a-f-]{36}/"')
        self.assertIn('lang="bn"', main)  # Bengali text is marked

    def test_open_territories_are_listed_from_settings(self):
        page = self.html()
        from .legal import active_countries
        for name in active_countries():
            self.assertIn(name, page)

    def test_member_keeps_the_continue_island_and_loses_the_signup_call(self):
        user = get_user_model().objects.create_user("room@example.test", "A-strong-local-password-47", is_verified=True)
        self.client.get("/en/sign-in/")
        data = {"email": user.email, "password": "A-strong-local-password-47", "return_to": "/en/", "password_purpose_consent": "on",
                "password_purpose_version": "password-account-v1"}
        if settings.CSRF_COOKIE_NAME in self.client.cookies:
            data["csrfmiddlewaretoken"] = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        self.client.post("/en/sign-in/", data)
        page = self.html()
        self.assertIn("home-island", page)
        # The i18n catalogue script lists every key; the visible markup must not offer the signup call.
        visible = re.sub(r'<script id="ui-catalogue"[^>]*>.*?</script>', "", page, flags=re.S)
        self.assertNotIn("Start reading free", visible)
        # The band ships hidden; the client reveals it only when there is something to resume.
        self.assertRegex(page, r'<section class="bfh-member room-member"[^>]*\shidden>')

    def test_every_room_asset_is_in_the_static_tree(self):
        page = self.html()
        root = Path(settings.BASE_DIR) / "static"
        for asset in set(re.findall(r"/static/(maison/room/[A-Za-z0-9_.-]+)", page)):
            self.assertTrue((root / asset).is_file(), asset)
        css = (root / "maison/room/room.css").read_text()
        for url in re.findall(r"url\(['\"]?([^)'\"]+)", css):
            self.assertTrue((root / "maison/room" / url).resolve().is_file(), url)
