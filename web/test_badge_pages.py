"""Learning badges: one emblem per track, a public page and image for each issued badge, and no 'certificate' wording anywhere."""
import math
import re
import unicodedata
import uuid
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction
from django.test import Client, SimpleTestCase, TestCase, override_settings

from learning import services
from learning.models import Certificate, Lesson, Track
from web import badge as badge_module
from web import emblems
from web.models import TrackEmblem
from web.i18n import STRINGS

PASSWORD = "Badge-Passphrase-2026-xq"
SVG = "{http://www.w3.org/2000/svg}"
FORBIDDEN = ("certificate", "শংসাপত্র")
# Fixed track ids for the page tests. Left to their ids, these two draw the same motif, accent and beads
# (peaks / #7A5A1E / dots): the case in which two tracks once shared an emblem.
TRACK_ID = uuid.UUID("00000000-0000-4000-8000-000000000002")
OTHER_TRACK_ID = uuid.UUID("00000000-0000-4000-8000-000000000003")
LOOK = ("motif", "accent", "beads")


def drawn_edge(svg):
    """Read the engraved edge back from a rendered emblem: the one path of 64 radial marks, as its digits."""
    root = ET.fromstring(svg if "xmlns=" in svg else svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1))
    paths = [el.get("d") for el in root.iter(SVG + "path") if el.get("d").count("M") == badge_module.EDGE_MARKS]
    assert len(paths) == 1, paths
    digits = []
    for x1, y1, x2, y2 in re.findall(r"M([\d.]+),([\d.]+)L([\d.]+),([\d.]+)", paths[0]):
        length = ((float(x2) - float(x1)) ** 2 + (float(y2) - float(y1)) ** 2) ** 0.5
        digits.append(min(range(4), key=lambda d: abs(2 * badge_module.EDGE_HALF[d] - length)))
    return "".join(map(str, digits))


def svg_texts(svg):
    root = ET.fromstring(svg)
    return [(el.get("font-size"), "".join(el.itertext())) for el in root.iter(SVG + "text")]


class EmblemTests(SimpleTestCase):
    def render(self, **overrides):
        values = dict(track_id=uuid.UUID(int=0xA11CE), track_title="Reading Aloud", display_name="Asha Rahman", lessons=4,
                      lessons_label="4 lessons", issued_label="8 Dec 2026", standalone=True)
        values.update(overrides)
        return badge_module.render_badge_svg(**values)

    def test_each_track_gets_its_own_stable_emblem(self):
        first, second = uuid.UUID(int=13), uuid.UUID(int=7676)
        self.assertNotEqual(badge_module.emblem_spec(first), badge_module.emblem_spec(second))
        a1, a2 = self.render(track_id=first), self.render(track_id=first)
        self.assertEqual(a1, a2)
        self.assertEqual(badge_module.emblem_spec(first), badge_module.emblem_spec(str(first).upper()))
        # The emblem comes from the id alone, so retitling a track or a different member never changes it.
        self.assertEqual(badge_module.emblem_spec(first), badge_module.emblem_spec(first))
        strip = lambda svg: re.sub(r"<text.*?</text>|<title>.*?</title>|<desc>.*?</desc>|aria-label=\"[^\"]*\"", "", svg)
        self.assertEqual(strip(self.render(track_id=first, track_title="Another title", display_name="Someone else")), strip(a1))
        self.assertNotEqual(strip(self.render(track_id=second)), strip(a1))

    def test_no_two_tracks_share_an_emblem(self):
        # The edge is the id itself, scrambled one-to-one: reading it back gives the id, so two ids cannot share one.
        ids = [uuid.UUID(int=0), uuid.UUID(int=1), uuid.UUID(int=2), uuid.UUID(int=2 ** 64), uuid.UUID(int=2 ** 128 - 1),
               TRACK_ID, OTHER_TRACK_ID] + [uuid.UUID(int=i * 104729 + 1) for i in range(1, 400)]
        edges = [badge_module.edge_marks(i) for i in ids]
        for track_id, edge in zip(ids, edges):
            self.assertRegex(edge, r"^[0-3]{64}$")
            self.assertEqual(badge_module.edge_track_id(edge), track_id)
            self.assertEqual(badge_module.emblem_spec(track_id)["edge"], edge)
        self.assertEqual(len(set(edges)), len(ids))
        # Neighbouring ids do not get neighbouring edges: about three marks in four differ.
        differing = sum(a != b for a, b in zip(badge_module.edge_marks(uuid.UUID(int=1)), badge_module.edge_marks(uuid.UUID(int=2))))
        self.assertGreater(differing, 32)
        for bad in ("", "0" * 63, "0" * 65, "4" + "0" * 63):
            with self.assertRaises(ValueError):
                badge_module.edge_track_id(bad)

    def test_the_drawing_itself_tells_every_track_apart(self):
        # Two tracks with the same motif, accent and beads: the picture still differs, at full size and small,
        # and the edge read back from each picture is that track's id.
        first, second = badge_module.emblem_spec(TRACK_ID), badge_module.emblem_spec(OTHER_TRACK_ID)
        self.assertEqual([first[k] for k in LOOK], [second[k] for k in LOOK])
        self.assertNotEqual(first, second)
        for compact in (False, True):
            a, b = (self.render(track_id=i, compact=compact, uid="same") for i in (TRACK_ID, OTHER_TRACK_ID))
            self.assertNotEqual(a, b)  # same title, name and gradient ids: the edge is the only difference
            self.assertEqual(badge_module.edge_track_id(drawn_edge(a)), TRACK_ID)
            self.assertEqual(badge_module.edge_track_id(drawn_edge(b)), OTHER_TRACK_ID)
        for i in range(40):
            track_id = uuid.UUID(int=i * 104729 + 1)
            self.assertEqual(drawn_edge(self.render(track_id=track_id)), badge_module.edge_marks(track_id))

    def test_looks_are_given_out_to_resemble_each_other_as_little_as_possible(self):
        total = badge_module.looks()
        self.assertEqual(total, 165)
        self.assertEqual(sorted(badge_module.look_parts(look) for look in range(total)),
                         [(m, a, b) for m in range(11) for a in range(5) for b in range(3)])
        ids = [uuid.UUID(int=i * 104729 + 1) for i in range(total + 1)]
        for track_id in ids[:20]:
            self.assertEqual(sorted(emblems.look_order(track_id)), list(range(total)))
            self.assertEqual(emblems.look_order(track_id)[0], badge_module.natural_look(track_id))
            # With nothing taken a track keeps the look its id picks, and it is the look that gets drawn.
            self.assertEqual(emblems.choose_look(track_id, ()), badge_module.natural_look(track_id))
            spec = badge_module.emblem_spec(track_id)
            self.assertEqual(spec, badge_module.emblem_spec(track_id, badge_module.natural_look(track_id)))
        given = []
        for track_id in ids[:total]:
            look = emblems.choose_look(track_id, given)
            self.assertNotIn(look, given)
            self.assertEqual(look, emblems.choose_look(track_id, given))
            given.append(look)
            motifs = [badge_module.look_parts(g)[0] for g in given]
            pairs = [badge_module.look_parts(g)[:2] for g in given]
            # Motifs, and motif-and-accent pairs, are used evenly: none twice before every one has been used once.
            self.assertLessEqual(max(map(motifs.count, motifs)) - min(motifs.count(m) for m in range(11)), 1)
            self.assertLessEqual(max(map(pairs.count, pairs)), -(-len(given) // 55))
        self.assertEqual(len({badge_module.look_parts(g)[0] for g in given[:11]}), 11)
        # A motif that returns comes in a clearly different colour, never in a second dark burgundy (first 33 tracks).
        rgb = lambda accent: [int(badge_module.ACCENTS[accent][i:i + 2], 16) for i in (1, 3, 5)]
        for motif in range(11):
            used = [rgb(badge_module.look_parts(g)[1]) for g in given[:33] if badge_module.look_parts(g)[0] == motif]
            self.assertEqual(len(used), 3)
            self.assertGreaterEqual(min(math.dist(a, b) for i, a in enumerate(used) for b in used[i + 1:]), 55)
        self.assertEqual(len({badge_module.look_parts(g)[:2] for g in given[:55]}), 55)
        self.assertEqual(sorted(given), list(range(total)))
        self.assertIsNone(emblems.choose_look(ids[total], given))
        # A stored look is what gets drawn, whatever the id would have picked; the edge stays the id's.
        other = (badge_module.natural_look(TRACK_ID) + 15) % total
        drawn, natural = badge_module.emblem_spec(TRACK_ID, other), badge_module.emblem_spec(TRACK_ID)
        self.assertNotEqual(drawn["motif"], natural["motif"])
        self.assertEqual(drawn["edge"], natural["edge"])
        self.assertIn(dict(badge_module.MOTIF_FUNCS)[drawn["motif"]](drawn["accent"]), self.render(track_id=TRACK_ID, look=other))
        self.assertNotIn(dict(badge_module.MOTIF_FUNCS)[natural["motif"]](natural["accent"]), self.render(track_id=TRACK_ID, look=other))

    def test_ids_spread_over_every_motif_accent_and_bead_pattern(self):
        specs = [badge_module.emblem_spec(uuid.UUID(int=i * 104729 + 1)) for i in range(400)]
        self.assertEqual({s["motif"] for s in specs}, set(badge_module.MOTIF_NAMES))
        self.assertEqual({s["accent"] for s in specs}, set(badge_module.ACCENTS))
        self.assertEqual({s["beads"] for s in specs}, set(badge_module.BEADS))
        self.assertGreaterEqual(len(badge_module.MOTIF_NAMES), 8)
        self.assertGreater(len({tuple(s[k] for k in LOOK) for s in specs}), 100)
        self.assertEqual(len({s["edge"] for s in specs}), 400)

    def test_every_motif_renders_well_formed_svg_with_accessible_name(self):
        seen = set()
        for i in range(400):
            track_id = uuid.UUID(int=i * 104729 + 1)
            motif = badge_module.emblem_spec(track_id)["motif"]
            if motif in seen:
                continue
            seen.add(motif)
            for compact in (False, True):
                root = ET.fromstring(self.render(track_id=track_id, compact=compact))
                self.assertEqual(root.get("role"), "img")
                self.assertEqual(root.get("aria-label"), "Badge: Reading Aloud")
        self.assertEqual(seen, set(badge_module.MOTIF_NAMES))

    def test_no_external_requests_or_scripts(self):
        svg = self.render()
        self.assertNotRegex(svg, r"(?i)<script|<image|<foreignObject|<style|@import|https?://(?!www\.w3\.org/2000/svg)|href=")
        self.assertNotIn("logo", svg.lower())

    def test_text_is_escaped_and_xml_safe(self):
        hostile = '<script>alert(1)</script> "quoted" & \'single\' \x00\x08 ‮</text><g onload="x">'
        svg = self.render(display_name=hostile, track_title=hostile)
        self.assertNotIn("<script", svg)
        root = ET.fromstring(svg)
        self.assertEqual([el for el in root.iter() if any(k.startswith("on") for k in el.attrib)], [])  # well-formed: control characters were dropped, markup escaped
        self.assertEqual(root.get("aria-label").startswith("Badge: <script>alert(1)</script>"), True)
        self.assertIn("&lt;script&gt;", svg)
        self.assertEqual(len(list(root.iter(SVG + "script"))), 0)

    def test_long_latin_and_bengali_text_wraps_or_truncates_inside_the_disc(self):
        cases = [
            ("An Extraordinarily Long Track Title About Understanding Everything Concerning Community Storytelling Traditions", "x " * 50),
            ("W" * 80, "M" * 100),
            ("বাংলা সাহিত্যের বিশাল ও বৈচিত্র্যময় ভুবনে প্রবেশের একটি দীর্ঘ ও বিস্তারিত পরিচিতিমূলক পাঠক্রম যা সবার জন্য",
             "শ্রীমতী সুচিত্রা বন্দ্যোপাধ্যায় চট্টোপাধ্যায় মুখোপাধ্যায় ভট্টাচার্য গঙ্গোপাধ্যায় সেনগুপ্ত দাশগুপ্ত রায়চৌধুরী"),
            ("ক" * 90, "ক্ষ" * 33),
        ]
        for title, name in cases:
            svg = self.render(track_title=title, display_name=name, track_locale="bn")
            self.assertGreaterEqual(len(svg_texts(svg)), 4)
            for size, line in svg_texts(svg):
                if not size or not line or line.isupper():
                    continue
                # no line is wider (by the same estimate the layout uses) than the widest chord it may occupy
                self.assertLessEqual(badge_module.text_width(line, float(size)), 322, (size, line))
                # a break never strands a combining mark at the start of a line
                self.assertNotIn(unicodedata.category(line[0]), ("Mn", "Mc"), line)
        lines, complete = badge_module._wrap("ক" * 90, 30, 320, 2)
        self.assertFalse(complete)
        self.assertTrue(lines[-1].endswith("…"))
        short, complete = badge_module._wrap("Reading Aloud", 30, 320, 2)
        self.assertEqual((short, complete), (["Reading Aloud"], True))

    def test_small_size_emblem_has_no_text(self):
        root = ET.fromstring(self.render(compact=True))
        self.assertEqual(list(root.iter(SVG + "text")), [])


@override_settings(FREE_ACCESS_ENABLED=True, PUBLIC_BASE_URL="https://maison.example.test")
class BadgePageTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("badge-owner@example.test", PASSWORD, is_verified=True, display_name="Asha")
        self.user.request_territory = "IN"
        self.track = Track.objects.create(id=TRACK_ID, title="Reading বিচারক", locale="bn", description="Fixture", access="free", published=True)
        self.other_track = Track.objects.create(id=OTHER_TRACK_ID, title="Second track", locale="en", description="Fixture", access="free", published=True)
        for track in (self.track, self.other_track):
            for n in (1, 2):
                services.complete_lesson(self.user, Lesson.objects.create(track=track, title=f"Lesson {n}", ordinal=n).pk)

    def sign_in(self, user):
        self.client.logout()
        self.client.get("/en/sign-in/")
        return self.client.post("/en/sign-in/", {"email": user.email, "password": PASSWORD, "return_to": "/en/learn/",
                                                 "password_purpose_consent": "on", "password_purpose_version": "password-account-v1"})

    def issue(self, name="Asha Rahman", track=None):
        self.sign_in(self.user)
        track = track or self.track
        return self.client.post(f"/en/tracks/{track.pk}/badge/", {"display_name": name})

    def test_issuing_redirects_to_the_badge_page_which_is_public(self):
        response = self.issue()
        earned = Certificate.objects.get(track=self.track)
        self.assertRedirects(response, f"/en/badges/{earned.pk}/", fetch_redirect_response=False)
        public = Client().get(f"/en/badges/{earned.pk}/")  # a visitor with no account
        self.assertEqual(public.status_code, 200)
        html = public.content.decode()
        for expected in ("Asha Rahman", "Reading বিচারক", "Badge", "Lessons completed: 2", "completed every lesson of"):
            self.assertIn(expected, html)
        self.assertIn(f'datetime="{earned.issued_at:%Y-%m-%d}', html)
        self.assertIn('role="img"', html)
        self.assertIn('aria-label="Badge: Reading বিচারক"', html)
        self.assertNotIn("badge-owner@example.test", html)
        self.assertNotIn(f'/badges/{earned.pk}/withdraw/', html)  # only the owner sees the withdraw form
        self.assertIn('content="noindex,nofollow"', html)
        self.assertEqual(Client().get(f"/en/badges/{uuid.uuid4()}/").status_code, 404)

    def test_share_tags_point_at_the_badge_image(self):
        self.issue()
        earned = Certificate.objects.get()
        html = Client().get(f"/en/badges/{earned.pk}/").content.decode()
        image = f"https://maison.example.test/en/badges/{earned.pk}/badge.svg"
        self.assertIn(f'<meta property="og:image" content="{image}">', html)
        self.assertIn(f'<meta name="twitter:image" content="{image}">', html)
        self.assertIn('<meta property="og:title" content="Badge: Reading বিচারক · Earnalism">', html)
        self.assertIn('content="noindex,nofollow"', html)

    def test_standalone_svg_is_public_cacheable_and_escaped(self):
        self.issue(name='<script>alert("x")</script> & O\'Brien')
        earned = Certificate.objects.get()
        response = Client().get(f"/en/badges/{earned.pk}/badge.svg")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("image/svg+xml"))
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        # The view asks for five public minutes; the site-wide policy (operations.middleware.cache_headers) decides
        # what is actually sent, so the request is also made to the view directly.
        from django.test import RequestFactory
        from web import views
        direct = views.badge_svg(RequestFactory().get(f"/en/badges/{earned.pk}/badge.svg"), "en", earned.pk)
        self.assertEqual(direct["Cache-Control"], "public, max-age=300")
        self.assertEqual(direct["X-Robots-Tag"], "noindex")
        body = response.content.decode()
        self.assertNotIn("<script", body)
        root = ET.fromstring(body)
        self.assertTrue(root.find(SVG + "desc").text.startswith('<script>alert("x")</script> & O\'Brien'))
        self.assertIn("&lt;script&gt;", body)
        self.assertEqual(root.get("aria-label"), "Badge: Reading বিচারক")
        self.assertIn("Noto Serif Bengali", body)
        self.assertNotIn("badge-owner@example.test", body)
        self.assertEqual(Client().get(f"/en/badges/{uuid.uuid4()}/badge.svg").status_code, 404)
        self.assertEqual(Client().get(f"/fr/badges/{earned.pk}/badge.svg").status_code, 404)

    def test_old_certificate_addresses_redirect_permanently(self):
        self.issue()
        earned = Certificate.objects.get()
        old = Client().get(f"/en/certificates/{earned.pk}/")
        self.assertEqual((old.status_code, old["Location"]), (301, f"/en/badges/{earned.pk}/"))
        issue = Client().post(f"/en/tracks/{self.track.pk}/certificate/")
        self.assertEqual((issue.status_code, issue["Location"]), (308, f"/en/tracks/{self.track.pk}/badge/"))
        withdraw = Client().post(f"/en/certificates/{earned.pk}/withdraw/")
        self.assertEqual((withdraw.status_code, withdraw["Location"]), (308, f"/en/badges/{earned.pk}/withdraw/"))
        self.assertEqual(Client().get(f"/xx/certificates/{earned.pk}/").status_code, 404)

    def test_withdraw_works_for_the_owner_and_not_for_others(self):
        self.issue()
        earned = Certificate.objects.get()
        mine = self.client.get(f"/en/badges/{earned.pk}/")
        self.assertContains(mine, f'action="/en/badges/{earned.pk}/withdraw/"')
        stranger = get_user_model().objects.create_user("badge-stranger@example.test", PASSWORD, is_verified=True)
        self.sign_in(stranger)
        self.assertEqual(self.client.post(f"/en/badges/{earned.pk}/withdraw/").status_code, 404)
        self.assertTrue(Certificate.objects.filter(pk=earned.pk).exists())
        self.assertEqual(Client().post(f"/en/badges/{earned.pk}/withdraw/").status_code, 302)  # signed out: sent to sign in
        self.assertTrue(Certificate.objects.filter(pk=earned.pk).exists())
        self.sign_in(self.user)
        response = self.client.post(f"/en/badges/{earned.pk}/withdraw/")
        self.assertRedirects(response, "/en/learn/", fetch_redirect_response=False)
        self.assertFalse(Certificate.objects.exists())
        self.assertEqual(Client().get(f"/en/badges/{earned.pk}/badge.svg").status_code, 404)

    def test_track_page_offers_then_shows_the_badge_with_a_small_emblem(self):
        self.sign_in(self.user)
        page = self.client.get(f"/en/tracks/{self.track.pk}/").content.decode()
        self.assertIn("Get your badge", page)
        self.assertIn(f'action="/en/tracks/{self.track.pk}/badge/"', page)
        self.assertIn("Name to show on the badge", page)
        self.assertIn('aria-label="Badge: Reading বিচারক"', page)
        self.issue()
        earned = Certificate.objects.get()
        page = self.client.get(f"/en/tracks/{self.track.pk}/").content.decode()
        self.assertIn("View your badge", page)
        self.assertIn(f'href="/en/badges/{earned.pk}/"', page)
        self.assertNotIn(f'action="/en/tracks/{self.track.pk}/badge/"', page)

    def drawn_motif(self, svg, spec):
        return dict(badge_module.MOTIF_FUNCS)[spec["motif"]](spec["accent"]) in svg and f'<circle r="46" fill="{spec["accent"]}"/>' in svg

    def test_two_tracks_have_different_emblems_on_their_badge_pages(self):
        self.issue()
        self.issue(track=self.other_track)
        specs = {c.track_id: badge_module.emblem_spec(c.track_id) for c in Certificate.objects.all()}
        self.assertEqual(set(specs), {TRACK_ID, OTHER_TRACK_ID})
        first, second = specs[TRACK_ID], specs[OTHER_TRACK_ID]
        self.assertEqual([first[k] for k in LOOK], [second[k] for k in LOOK])  # left to their ids: the same look
        self.assertNotEqual(first, second)
        self.assertFalse(TrackEmblem.objects.exists())  # a look is given when the emblem is first drawn
        by_track = {c.track_id: Client().get(f"/en/badges/{c.pk}/badge.svg").content.decode() for c in Certificate.objects.all()}
        stored = dict(TrackEmblem.objects.values_list("track_id", "look"))
        self.assertEqual(set(stored), {TRACK_ID, OTHER_TRACK_ID})
        drawn = {track_id: badge_module.emblem_spec(track_id, look) for track_id, look in stored.items()}
        self.assertNotEqual(drawn[TRACK_ID]["motif"], drawn[OTHER_TRACK_ID]["motif"])  # not just another edge: another motif
        for track_id, svg in by_track.items():
            self.assertTrue(self.drawn_motif(svg, drawn[track_id]))
            self.assertFalse(self.drawn_motif(svg, drawn[OTHER_TRACK_ID if track_id == TRACK_ID else TRACK_ID]))
        # The track page draws the same look, small, and drawing again changes nothing.
        page = self.client.get(f"/en/tracks/{OTHER_TRACK_ID}/").content.decode()
        self.assertTrue(self.drawn_motif(page, drawn[OTHER_TRACK_ID]))
        self.assertEqual(dict(TrackEmblem.objects.values_list("track_id", "look")), stored)
        svgs = [Client().get(f"/en/badges/{c.pk}/badge.svg").content.decode() for c in Certificate.objects.order_by("track__title")]
        strip = lambda svg: re.sub(r"<text.*?</text>|<title>.*?</title>|<desc>.*?</desc>|aria-label=\"[^\"]*\"|-[0-9a-f]{8}", "", svg)
        self.assertNotEqual(strip(svgs[0]), strip(svgs[1]))
        self.assertEqual({badge_module.edge_track_id(drawn_edge(svg)) for svg in svgs}, {TRACK_ID, OTHER_TRACK_ID})
        first_id = Certificate.objects.get(track=self.track).pk
        self.assertEqual(Client().get(f"/en/badges/{first_id}/badge.svg").content, Client().get(f"/en/badges/{first_id}/badge.svg").content)

    def test_the_database_keeps_two_tracks_from_one_look(self):
        self.assertEqual(emblems.track_look(TRACK_ID), badge_module.natural_look(TRACK_ID))
        with self.assertRaises(IntegrityError), transaction.atomic():
            TrackEmblem.objects.create(track_id=OTHER_TRACK_ID, look=badge_module.natural_look(TRACK_ID))
        with self.assertRaises(IntegrityError), transaction.atomic():
            TrackEmblem.objects.create(track_id=TRACK_ID, look=7)
        # A request that loses the race for a look reads again and takes another.
        real, calls = emblems.choose_look, []

        def taken_first(track_id, taken):
            calls.append(set(taken))
            return badge_module.natural_look(TRACK_ID) if len(calls) == 1 else real(track_id, taken)
        emblems.choose_look = taken_first
        try:
            second = emblems.track_look(OTHER_TRACK_ID)
        finally:
            emblems.choose_look = real
        self.assertEqual(len(calls), 2)
        self.assertNotEqual(second, badge_module.natural_look(TRACK_ID))
        self.assertEqual(emblems.track_look(OTHER_TRACK_ID), second)
        self.assertEqual(TrackEmblem.objects.count(), 2)

    def test_a_track_that_is_gone_gives_its_look_back_and_an_unknown_track_gets_none(self):
        gone = uuid.UUID("00000000-0000-4000-8000-000000000099")
        TrackEmblem.objects.create(track_id=gone, look=badge_module.natural_look(TRACK_ID))
        self.assertIsNone(emblems.track_look(uuid.UUID("00000000-0000-4000-8000-000000000098")))
        self.assertTrue(TrackEmblem.objects.filter(track_id=gone).exists())
        self.assertEqual(emblems.track_look(TRACK_ID), badge_module.natural_look(TRACK_ID))
        self.assertEqual(list(TrackEmblem.objects.values_list("track_id", flat=True)), [TRACK_ID])

    def test_the_emblem_is_still_drawn_when_no_look_can_be_stored(self):
        self.issue()
        earned = Certificate.objects.get()
        natural = badge_module.emblem_spec(TRACK_ID)
        # Every look taken by other tracks: this one draws the look its id picks, and stores nothing.
        others = Track.objects.bulk_create(Track(title=f"Filler {n}", locale="en", description="Fixture", access="free", published=True)
                                           for n in range(badge_module.looks() - 1))
        TrackEmblem.objects.bulk_create(TrackEmblem(track_id=t.pk, look=n) for n, t in enumerate([self.other_track] + others))
        with self.assertLogs("web.emblems", level="WARNING"):
            svg = Client().get(f"/en/badges/{earned.pk}/badge.svg")
        self.assertEqual(svg.status_code, 200)
        self.assertTrue(self.drawn_motif(svg.content.decode(), natural))
        self.assertFalse(TrackEmblem.objects.filter(track_id=TRACK_ID).exists())
        self.assertEqual(badge_module.edge_track_id(drawn_edge(svg.content.decode())), TRACK_ID)
        # The database refusing: the same, the failure is logged, and the request's transaction is still usable.
        TrackEmblem.objects.all().delete()
        real = emblems.choose_look

        def refuse(track_id, taken):
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM maison_no_such_table")
        emblems.choose_look = refuse
        try:
            with self.assertLogs("web.emblems", level="WARNING"):
                page = Client().get(f"/en/badges/{earned.pk}/")
        finally:
            emblems.choose_look = real
        self.assertEqual(page.status_code, 200)
        self.assertTrue(self.drawn_motif(page.content.decode(), natural))
        self.assertFalse(TrackEmblem.objects.exists())
        self.assertTrue(Track.objects.filter(pk=TRACK_ID).exists())


class NoCertificateWordingTests(TestCase):
    """The owner replaced the certificate with a badge: the word must not reach any member, in any language."""

    def test_interface_strings_in_both_languages(self):
        for key, values in STRINGS.items():
            for value in values:
                self.assertFalse(any(word in str(value).lower() for word in FORBIDDEN), (key, value))

    def test_template_sources(self):
        for path in sorted((Path(settings.BASE_DIR) / "templates").rglob("*.html")):
            source = path.read_text(encoding="utf-8").lower()
            self.assertFalse(any(word in source for word in FORBIDDEN), path.name)

    def test_stylesheet_and_static_sources(self):
        for path in sorted((Path(settings.BASE_DIR) / "static/maison/bf").glob("*.css")):
            self.assertNotIn("certificate", path.read_text(encoding="utf-8").lower(), path.name)

    def test_rendered_badge_and_track_pages_and_error_pages(self):
        user = get_user_model().objects.create_user("badge-guard@example.test", PASSWORD, is_verified=True, display_name="Guard")
        user.request_territory = "IN"
        with override_settings(FREE_ACCESS_ENABLED=True, PUBLIC_BASE_URL="https://maison.example.test"):
            track = Track.objects.create(title="Guard track", locale="en", description="Fixture", access="free", published=True)
            services.complete_lesson(user, Lesson.objects.create(track=track, title="One", ordinal=1).pk)
            client = Client()
            client.get("/en/sign-in/")
            client.post("/en/sign-in/", {"email": user.email, "password": PASSWORD, "return_to": "/en/learn/",
                                         "password_purpose_consent": "on", "password_purpose_version": "password-account-v1"})
            pages = [client.get(f"/en/tracks/{track.pk}/")]  # offers the badge
            earned = client.post(f"/en/tracks/{track.pk}/badge/", {"display_name": "Guard Name"})
            badge_url = earned["Location"]
            pages += [client.get(f"/en/tracks/{track.pk}/"), client.get(badge_url), Client().get(badge_url),
                      client.get(badge_url + "badge.svg"), client.get(f"/en/badges/{uuid.uuid4()}/"),
                      client.get(f"/en/badges/{uuid.uuid4()}/badge.svg")]
            legacy = client.get(badge_url.replace("/badges/", "/certificates/"))
            self.assertEqual(legacy.status_code, 301)
            for response in pages:
                self.assertIn(response.status_code, (200, 404))
                self.assertFalse(any(word in response.content.decode().lower() for word in FORBIDDEN))
                if response.status_code == 200 and "html" in response["Content-Type"]:
                    collector = Visible()
                    collector.feed(response.content.decode())
                    for fragment in collector.fragments:
                        self.assertFalse(any(word in fragment.lower() for word in FORBIDDEN), fragment)
                    self.assertTrue(collector.fragments)
            self.assertIn("Get your badge", pages[0].content.decode())


class Visible(HTMLParser):
    """Visible text, every attribute value and script text of a page; comments are skipped."""

    def __init__(self):
        super().__init__()
        self.fragments = []

    def handle_data(self, data):
        if data.strip():
            self.fragments.append(data)

    def handle_starttag(self, tag, attrs):
        self.fragments.extend(value for _, value in attrs if value)
