"""The learning family of the Thread and Tongues design: the list of tracks, interview preparation, one track and one lesson."""
import re
import uuid
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import SimpleTestCase, override_settings
from django.test.utils import CaptureQueriesContext

from learning.classroom import PERMISSION
from learning.models import Lesson, LessonCompletion, Track

from . import views
from .i18n import STRINGS
from .test_tt_library import main, words
from .test_tt_shell import motion_offences
from .test_tt_thread import colour_offences, declarations
from .tt_testing import TTPageCase, _Inventory, sign_in

INTERVIEW_TRACK = "80000000-0000-4000-8000-000000000001"
QUIZ_LESSON = "/en/lessons/81000000-0000-4000-8000-000000000001/"
CSS = Path(settings.BASE_DIR) / "static/maison/tt/learn.css"


@override_settings(MAISON_DESIGN="tt")
class LearnCase(TTPageCase):
    def setUp(self):
        super().setUp()
        self.member = get_user_model().objects.create_user("learn@example.test", "Learn-Passphrase-2026", is_verified=True)

    def page(self, url, user=None):
        return main(self.both(url, user)[1])

    def track(self, lessons=3, **values):
        track = Track.objects.create(**{"title": "The Selfish Giant, slowly", "locale": "en", "description": "One wall, one garden.",
                                        "access": "free", "published": True, **values})
        for number in range(1, lessons + 1):
            Lesson.objects.create(track=track, ordinal=number, title=f"Part {number} of the wall",
                                  body=[{"anchor_id": str(uuid.uuid4()), "kind": "paragraph", "ordinal": 1, "text": f"Reading {number}."}])
        return track

    def finish(self, track, count=1, **values):
        for lesson in track.lessons.all()[:count]:
            LessonCompletion.objects.create(user=self.member, lesson=lesson, **values)

    def card(self, track, user=None):
        cards = re.findall(r'<li class="tt-card.*?</li>', self.page("/en/learn/", user), re.S)
        return next(card for card in cards if f"/en/tracks/{track.pk}/" in card)


class TrackListTests(LearnCase):
    def test_a_card_says_what_the_track_is_and_nothing_more(self):
        card = self.card(self.track(duration_days=9, company_style="Acme"))
        self.assertEqual(words(card), "English · 3 lessons · Free The Selfish Giant, slowly One wall, one garden. Open track")
        self.assertEqual(len(re.findall(r"<a ", card)), 1)
        bengali = self.card(self.track(1, title="ছুটি", locale="bn", description="ছোট গল্প"))
        self.assertIn("Bengali · 1 lesson · Free", words(bengali))
        self.assertRegex(bengali, r'<h3[^>]* lang="bn"[^>]*>ছুটি</h3>')

    def test_a_track_that_is_not_free_never_says_free(self):
        self.assertNotIn("Free", words(self.card(self.track(access="paid"))))

    def test_the_link_is_named_after_its_track(self):
        track = self.track()
        link = re.search(r"<a [^>]*>", self.card(track))[0]
        self.assertIn(f'aria-labelledby="open-{track.pk} track-{track.pk}"', link)
        self.assertIn(f'id="open-{track.pk}"', link)

    def test_the_thread_is_only_for_a_member_with_progress_in_that_track(self):
        begun, untouched = self.track(4), self.track(2, title="Another")
        self.finish(begun)
        self.assertNotIn("tt-progress", self.card(begun))
        self.assertNotIn("tt-progress", self.card(untouched, self.member))
        card = self.card(begun, self.member)
        self.assertIn("tt-progress tt-p-25", card)
        self.assertIn("Lessons finished: 1 of 4", words(card))

    def test_a_lesson_changed_since_it_was_finished_does_not_count(self):
        track = self.track(2)
        self.finish(track)
        Lesson.objects.filter(track=track).update(version=2)
        self.assertNotIn("tt-progress", self.card(track, self.member))
        self.assertNotIn("tt-progress", self.page(f"/en/tracks/{track.pk}/", self.member))

    def test_progress_costs_one_query_for_a_member_and_the_present_design_none(self):
        self.finish(self.track(2, title="Another"))
        self.finish(self.track())

        def queries(design, user):
            client = self.client_class()
            if user:
                sign_in(client, user)
            with override_settings(MAISON_DESIGN=design), CaptureQueriesContext(connection) as captured:
                client.get("/en/learn/")
            return sum("maison_lesson_completion" in query["sql"] for query in captured)
        self.assertEqual([queries("tt", self.member), queries("tt", None), queries("bf", self.member)], [1, 0, 0])

    def test_no_tracks_is_said_in_words(self):
        Track.objects.update(published=False)
        for url in ("/en/learn/", "/en/interview/sde/"):
            html = self.page(url)
            self.assertRegex(html, r'class="[^"]*empty-state[^"]*"><p>Nothing here yet\.</p>')
            self.assertNotIn("badge you can share", html)
            self.assertNotIn("tt-card", html)

    def test_the_interview_band_shows_where_the_present_page_links_to_it(self):
        for url in ("/en/learn/", "/en/interview/sde/"):
            bf, tt = map(main, self.both(url))
            offered = 'href="/en/interview/sde/"' in bf
            self.assertEqual('href="/en/interview/sde/"' in tt, offered, url)
            self.assertEqual("tt-linen" in tt, offered, url)
        # The burgundy band is never itself a link.
        self.assertNotRegex(self.page("/en/learn/"), r'<a [^>]*tt-linen')

    def test_the_interview_page_says_what_is_not_offered(self):
        self.assertIn("Timed or recorded readiness, PM/EM tracks and AI interviews are not enabled.", self.page("/en/interview/sde/"))


class TrackPageTests(LearnCase):
    def rows(self, track, user=None):
        return re.findall(r'<li class="(tt-ln-step[^"]*)">(.*?)</li>', self.page(f"/en/tracks/{track.pk}/", user), re.S)

    def test_each_lesson_shows_its_real_state_and_one_action(self):
        track = self.track()
        self.finish(track)
        rows = self.rows(track, self.member)
        self.assertEqual([state for state, _ in rows], ["tt-ln-step is-finished", "tt-ln-step is-next", "tt-ln-step"])
        for lesson, (_, row) in zip(track.lessons.all(), rows):
            self.assertEqual(re.findall(r'<a [^>]*href="([^"]+)"', row), [f"/en/lessons/{lesson.pk}/"])
            self.assertIn("Open lesson", row)
        self.assertEqual(["Finished" in row for _, row in rows], [True, False, False])
        self.assertEqual(["tt-knot" in row for _, row in rows], [False, True, False])
        html = self.page(f"/en/tracks/{track.pk}/", self.member)
        self.assertIn("tt-progress tt-p-35", html)
        self.assertIn("Lessons finished: 1 of 3", words(html))

    def test_without_progress_no_lesson_is_marked(self):
        track = self.track()
        for user in (None, self.member):
            self.assertEqual([state for state, _ in self.rows(track, user)], ["tt-ln-step"] * 3)
            self.assertNotIn("tt-progress", self.page(f"/en/tracks/{track.pk}/", user))

    def test_a_finished_track_offers_the_badge_with_the_same_form(self):
        track = self.track(2)
        self.finish(track, 2)
        bf, tt = self.both(f"/en/tracks/{track.pk}/", self.member)
        self.assertIn(("post", f"/en/tracks/{track.pk}/badge/", {"csrfmiddlewaretoken", "display_name"}), _Inventory(tt).forms)
        self.assertRegex(tt, r'<input[^>]* id="badge-name"[^>]* maxlength="100"[^>]* required')
        self.assertNotIn("is-next", tt)
        self.assertIn("tt-p-100", tt)

    def test_a_locked_track_keeps_its_notice_and_hides_the_pass_in_the_app(self):
        track = self.track(access="paid")
        url = f"/en/tracks/{track.pk}/"
        html = self.page(url)
        self.assertIn("The outline is open to explore.", html)
        self.assertIn('href="/en/pass/"', html)
        in_app = main(self.client.get(url, HTTP_USER_AGENT="Mozilla/5.0 " + self.app_token()).content.decode())
        self.assertIn("The outline is open to explore.", in_app)
        self.assertNotIn('href="/en/pass/"', in_app)

    @staticmethod
    def app_token():
        from web.middleware import IN_APP_TOKEN
        return IN_APP_TOKEN

    def test_a_track_with_no_lesson_says_so(self):
        self.assertIn("Nothing here yet.", self.page(f"/en/tracks/{self.track(0).pk}/"))


class LessonTests(LearnCase):
    def test_the_quiz_is_the_same_form(self):
        for user in (None, self.member):
            bf, tt = self.both(QUIZ_LESSON, user)
            form = r'<form id="quiz-form".*?</form>'
            strip = lambda html: re.sub(r"\s+", " ", re.search(form, html, re.S)[0])
            self.assertEqual(strip(tt), strip(bf))
            for part in (r'<div id="quiz-result"[^>]*>', r'<script id="quiz-bootstrap".*?</script>'):
                self.assertEqual(re.search(part, tt, re.S)[0], re.search(part, bf, re.S)[0])

    def test_a_lesson_without_a_quiz_keeps_its_completion_mount(self):
        lesson = self.track().lessons.first()
        bf, tt = self.both(f"/en/lessons/{lesson.pk}/", self.member)
        self.assertRegex(tt, r'<section[^>]* id="lesson-completion"[^>]*></section>')
        script = r'<script id="lesson-bootstrap".*?</script>'
        self.assertEqual(re.search(script, tt, re.S)[0], re.search(script, bf, re.S)[0])
        self.assertNotIn("quiz-island", tt)


class SecondTongueTests(LearnCase):
    """The Bengali accent beside an English heading adds the other language; under a Bengali interface it would repeat the heading."""
    @staticmethod
    def head(html):
        html = main(html)
        return words(html[html.index("<header"):html.index("</header>")])

    def test_a_bengali_address_opens_the_english_interface_with_each_line_once(self):
        response = self.client.get("/bn/learn/", follow=True)
        self.assertEqual(response.redirect_chain[-1][0], "/en/learn/")
        head = self.head(response.content.decode())
        for line in (*STRINGS["learn_title"], "Learn · শিখুন"):
            self.assertEqual(head.count(line), 1, line)

    def test_the_accent_would_not_repeat_a_bengali_interface(self):
        """No address gives a Bengali interface today (the middleware, the view and web.i18n.text all choose English), so it is put in place here."""
        real = views.context
        track = self.track()
        pages = (("/en/learn/", "learn_title"), ("/en/interview/sde/", "sde_title"),
                 (f"/en/tracks/{track.pk}/", None), (f"/en/lessons/{track.lessons.first().pk}/", None))
        for url, heading in pages:
            with self.subTest(url=url), mock.patch("web.templatetags.maison.text", lambda key, locale: STRINGS[key][1]), \
                    mock.patch("web.views.context", lambda *args, **extra: {**real(*args, **extra), "ui_locale": "bn"}):
                head = self.head(self.client.get(url).content.decode())
                if heading:
                    self.assertEqual(head.count(STRINGS[heading][1]), 1)
                    # The Learn heading itself holds the eyebrow's word, so it is taken out before the word is counted.
                    head = head.replace(STRINGS[heading][1], "")
                self.assertEqual(head.count("শিখুন"), 1)


class LearnParityTests(LearnCase):
    def urls(self):
        track, locked = self.track(), self.track(access="paid", title="Locked")
        done = self.track(1, title="Done", sponsor_name="Acme", sponsor_url="https://sponsor.example.test/", sponsor_approved_by=self.member)
        self.finish(track)
        self.finish(done)
        return {"/en/learn/": "learn", "/en/learn/?limit=1": "learn", "/en/interview/sde/": "learn", f"/en/tracks/{INTERVIEW_TRACK}/": "track",
                **{f"/en/tracks/{item.pk}/": "track" for item in (track, locked, done)},
                QUIZ_LESSON: "lesson", f"/en/lessons/{track.lessons.first().pk}/": "lesson"}

    def test_nothing_is_lost_and_no_style_is_inline(self):
        # A teacher is a member who also sees the worksheets.
        app, codename = PERMISSION.split(".")
        teacher = get_user_model().objects.create_user("teach@example.test", "Learn-Passphrase-2026", is_verified=True)
        teacher.user_permissions.add(Permission.objects.get(content_type__app_label=app, codename=codename))
        urls = self.urls()
        for user in (None, self.member, teacher):
            for url, name in urls.items():
                with self.subTest(url=url, user=user and user.email):
                    # The next page's cursor is signed with the second it was made in: both designs get the same second.
                    with mock.patch("django.core.signing.TimestampSigner.timestamp", return_value="1xfxqx"):
                        self.assert_parity(url, user=user, template=f"web/tt/{name}.html")
                    bf, html = self.both(url, user)
                    self.assert_policy_clean(html)
                    self.assertEqual(html.count("<h1"), 1)
                    self.assertEqual(set(words(main(bf)).split()) - set(words(main(html)).split()), set())

    def test_the_badge_link_survives(self):
        from learning.services import issue_certificate
        track = self.track(1)
        self.finish(track)
        issue_certificate(self.member, track.pk, "A Reader")
        self.assert_parity(f"/en/tracks/{track.pk}/", user=self.member, template="web/tt/track.html")


class LearnStyleTests(SimpleTestCase):
    def setUp(self):
        self.css = CSS.read_text()

    def test_size_motion_and_colours_keep_the_rules_of_the_design(self):
        self.assertLessEqual(CSS.stat().st_size, 24 * 1024)
        self.assertEqual(motion_offences(self.css), [])
        self.assertEqual(colour_offences(self.css), [])

    def test_a_checkbox_does_not_look_like_a_single_choice(self):
        self.assertEqual(declarations(self.css, ".tt-ln .answer>input[type=checkbox]")["border-radius"], "2px")
        marks = [re.search(r'url\("[^"]+"\)', rule)[0] for rule in re.findall(r"\.answer>input[^{]*:checked\{.*", self.css)]
        self.assertEqual(len(set(marks)), 2)

    def test_every_rule_is_scoped(self):
        css = re.sub(r"/\*.*?\*/", "", self.css, flags=re.S)
        for prelude in re.findall(r"([^{}@]+)\{(?=[^{}]*\})", css):
            for selector in re.split(r",(?![^(]*\))", prelude):
                self.assertRegex(selector.strip(), r"^(\.tt-|body\.tt(?![-\w]))")
