"""Helper for the tt page tests: render one URL under both designs, then check that nothing was lost and that the
new page obeys the content security policy. Not a test module itself."""
import io
import re
import tempfile
from collections import Counter
from html.parser import HTMLParser

from django.conf import settings
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings

from accounts.services import bind_device

# What the tt shell replaces on every page, so no page test has to name it again:
# tt/tt.js does the work of bf/bf.js, and the site navigation's id is tt-nav where the bf shell has bf-nav.
SHELL_DROPPED = ("bf.js", "bf-nav")
ESBUILD_HASH = re.compile(r"-[A-Z0-9]{8}(?=\.js$)")


class _Inventory(HTMLParser):
    """What a page offers: ids, data-* names on body and in main, forms, script files and links in main."""

    def __init__(self, html):
        super().__init__()
        self.ids, self.data, self.scripts, self.links, self.forms = set(), set(), set(), set(), []
        self.inline_styles = []
        self._in_main, self._form = False, None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "style" or "style" in attrs:
            self.inline_styles.append(self.get_starttag_text())
        if tag == "main":
            self._in_main = True
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "body" or self._in_main:
            self.data.update(name for name in attrs if name.startswith("data-"))
        if self._in_main and "href" in attrs:
            self.links.add(attrs["href"])
        if tag == "script" and attrs.get("src"):
            self.scripts.add(ESBUILD_HASH.sub("", attrs["src"].split("?")[0].rsplit("/", 1)[-1]))
        if tag == "form":
            self._form = ((attrs.get("method") or "get").lower(), attrs.get("action") or "", set())
            self.forms.append(self._form)
        elif self._form and tag in ("input", "select", "textarea", "button") and attrs.get("name"):
            self._form[2].add(attrs["name"])

    def handle_endtag(self, tag):
        if tag == "main":
            self._in_main = False
        elif tag == "form":
            self._form = None

    def items(self):
        # Counted, not a set: losing one of two identical forms is still a loss.
        forms = Counter((method, action, tuple(sorted(names))) for method, action, names in self.forms)
        return {"ids": self.ids, "data attributes": self.data, "forms": forms,
                "scripts": self.scripts, "links in main": self.links}


def sign_in(client, user):
    """A signed-in session bound to a device. force_login alone is not enough: DeviceSessionMiddleware signs an
    unbound session out on its first request, so the page would be checked as a guest's."""
    client.force_login(user)
    request = RequestFactory().get("/")
    request.session = client.session
    bind_device(request, user)
    request.session.save()
    client.cookies[getattr(settings, "DEVICE_COOKIE_NAME", "__Host-earnalism_device")] = request._maison_device_cookie


class TTPageCase(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, MAISON_LOCAL_FIXTURES=True, LOCAL=True)
        override.enable()
        self.addCleanup(override.disable)
        call_command("seed_local_pilot", stdout=io.StringIO())

    def both(self, url, user=None) -> tuple[str, str]:
        """The bf HTML and the tt HTML of one URL, for a guest or the given user."""
        responses = []
        for design in ("bf", "tt"):
            client = self.client_class()
            if user:
                sign_in(client, user)
            with override_settings(MAISON_DESIGN=design):
                responses.append(client.get(url))
        bf, tt = responses
        self.bf_context = bf.context
        self.tt_templates = [template.name for template in tt.templates]
        self.assertEqual(bf.status_code, tt.status_code, url)
        # Two empty redirects would pass every parity check while comparing nothing.
        self.assertNotIn(bf.status_code, range(300, 400), url)
        return bf.content.decode(), tt.content.decode()

    def assert_parity(self, url, user=None, dropped=(), template=None):
        """Everything the bf page offers is on the tt page, except items named in `dropped`: an id, a data-* name,
        a (method, action, field names) form, a script file name without its hash, or an href. An entry whose value depends
        on the data (one card's link) is a callable: it gets the context of the bf page and returns the one exact item,
        or None when that page has no such item. What the shell itself
        replaces (SHELL_DROPPED) is always left out. Name the page's
        `template` so that a tt page which was never picked up cannot pass by being compared with itself."""
        bf, tt = (_Inventory(html).items() for html in self.both(url, user))
        dropped = [entry(self.bf_context) if callable(entry) else entry for entry in dropped]
        if template:
            self.assertIn(template, self.tt_templates, f"The tt render of {url} did not use {template}")
        lost = {kind: sorted((item for item in found - tt[kind] if item not in (*SHELL_DROPPED, *dropped)), key=repr)
                for kind, found in bf.items()}
        report = "; ".join(f"{kind}: {', '.join(map(repr, items))}" for kind, items in lost.items() if items)
        if report:
            self.fail(f"The tt page at {url} lost {report}")

    def assert_policy_clean(self, html):
        """style-src 'self': no style attribute and no style element."""
        self.assertEqual(_Inventory(html).inline_styles, [])


def add_titles(count, locale="en", titles=()):
    """More live editions with a cover, a summary and one short chapter each: the pilot fixtures hold only two.
    `titles` names the first of them; the rest are "Extra story n"."""
    import uuid
    from datetime import timedelta
    from django.utils import timezone
    from library.management.commands.seed_local_pilot import original_cover
    from library.models import Asset, Edition, Paragraph, Revision, Rights, Unit, Work
    from library.services import asset_path, digest, prepare_reader_package
    cover, now, editions = original_cover(), timezone.now(), []
    for number in range(1, count + 1):
        work = Work.objects.create(slug="extra-" + uuid.uuid4().hex, title=f"Extra {number}", house="golpo", creators=["A Writer"])
        edition = Edition.objects.create(work=work, slug=work.slug + "-" + locale, locale=locale)
        revision = Revision.objects.create(edition=edition, title=titles[number - 1] if number <= len(titles) else f"Extra story {number}", description=f"What happens in story {number}.",
                                           access_policy={"reader": "free"})
        unit = Unit.objects.create(revision=revision, ordinal=1, title="One")
        paragraph = Paragraph.objects.create(unit=unit, ordinal=1, text="A short line. " * 200)
        prepare_reader_package(unit, [paragraph]).save()
        asset = uuid.uuid4()
        path = asset_path(f"revisions/{revision.pk}/{asset}.png")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(cover)
        Asset.objects.create(id=asset, revision=revision, kind="cover", state="ready", storage_key=f"revisions/{revision.pk}/{asset}.png",
                             sha256=digest(cover), bytes=len(cover), content_type="image/png")
        Rights.objects.create(revision=revision, format="reader", action="read", territories=["IN"], starts_at=now - timedelta(days=1),
                              ends_at=now + timedelta(days=30), approved=True, test_only=True)
        revision.state, revision.published_at = "live", now
        revision.save()
        edition.live_revision = revision
        edition.save()
        editions.append(edition)
    return editions


ENGLISH = "20000000-0000-4000-8000-000000000001"
BENGALI = "20000000-0000-4000-8000-000000000002"


def add_sound(edition_id, audio, seconds, title=None):
    """A new live revision of a pilot title, renamed if asked, with a sample and two chapters that play `audio`; its film stays "not yet"."""
    import hashlib
    import uuid
    from datetime import timedelta
    from django.utils import timezone
    from library import services, storage
    from library.models import Asset, Edition, Rights, TimingMap, Unit
    revision, now, milliseconds = services.clone_revision(Edition.objects.get(pk=edition_id).live_revision_id), timezone.now(), int(seconds * 1000)
    revision.title = title or revision.title
    revision.access_policy = {"reader": "free", "audio": "free"}
    revision.download_policy = {"reader": True, "audio": True}
    revision.rights.update(approved=True)
    revision.save()
    for action in ("read", "preview", "download"):
        Rights.objects.create(revision=revision, format="audio", action=action, territories=["IN"], starts_at=now - timedelta(days=1),
                              ends_at=now + timedelta(days=30), approved=True, test_only=True)
    first = revision.units.first()
    evidence = {"media_assets": {}, "offline_piece_manifests": {}}

    def stored(unit, kind, mark, **fields):
        body = audio + mark  # two files of a revision may not have the same content
        asset = Asset.objects.create(revision=revision, unit=unit, kind=kind, state="ready", storage_key=f"revisions/{revision.pk}/{uuid.uuid4()}.mp3",
                                     sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), content_type="audio/mpeg", **fields)
        storage.put_private(asset.storage_key, body, "audio/mpeg")
        return asset, {"sha256": asset.sha256, "unit_id": str(unit.pk), "duration_ms": milliseconds, "quality_kbps": 96, "prepared": True,
                       "measurement_evidence": "synthetic, local tests only"}
    for unit in (first, Unit.objects.create(revision=revision, ordinal=2, title="Morning")):
        unit.duration_ms = milliseconds
        unit.save()
        asset, measured = stored(unit, "audio_chapter", bytes([unit.ordinal]))
        evidence["media_assets"][str(asset.pk)] = measured
        evidence["offline_piece_manifests"][str(asset.pk)] = storage.prepare_audio_pieces(asset)
        if unit == first:
            paragraphs = list(unit.paragraphs.all())
            step = milliseconds // len(paragraphs)
            TimingMap.objects.create(revision=revision, asset=asset, text_sha256=revision.content_sha256, asset_sha256=asset.sha256, measured=True,
                                     segments=[{"anchor_id": str(p.anchor_id), "start_offset_chars": 0, "end_offset_chars": len(p.text),
                                                "start_ms": i * step, "end_ms": (i + 1) * step} for i, p in enumerate(paragraphs)])
    sample, measured = stored(first, "preview_audio", b"s", provider="r2", duration_ms=milliseconds)
    revision.validation_evidence = {**evidence, "audio_preview": {**measured, "asset_id": str(sample.pk)}}
    revision.state, revision.published_at = "live", timezone.now()
    revision.save()
    revision.edition.live_revision = revision
    revision.edition.save()
    return first


def seed_whole_site(member, reviewer, audio, seconds, titles=(None, None)):
    """Something to show on every page, on top of the pilot fixtures, and the address of each: {route name: (role, address)}.
    `titles` are given to the English and the Bengali story, and to the stories of a series."""
    import hashlib
    import uuid
    from datetime import timedelta
    from pathlib import Path
    from django.contrib.auth.models import Permission
    from django.utils import timezone
    from billing.models import Offer, Order
    from learning import services as learning
    from learning.models import InterviewQuestion, Lesson, Track
    from library.models import CatalogCollection, CatalogItem, Edition, Unit, Work
    from operations.models import ReviewItem
    from reader.models import Completion, PersonalList, PersonalListItem, Progress, SavedItem
    now, (english, bengali) = timezone.now(), titles
    unit, _ = add_sound(ENGLISH, audio, seconds, english), add_sound(BENGALI, audio, seconds, bengali)
    Work.objects.filter(editions=BENGALI).update(creators=["রবীন্দ্রনাথ ঠাকুর"])

    stories = add_titles(2, titles=[title for title in (english,) if title]) + add_titles(1, "bn", titles=[bengali or "ঘাটের কথা"])
    series = CatalogCollection.objects.create(slug="evening-stories", title_en="Evening stories", title_bn="সন্ধ্যার গল্প", description_en="Three short ones.",
                                              kind="series", house="series", published=True)
    for number, edition in enumerate(stories):
        CatalogItem.objects.create(collection=series, edition=edition, sort_order=number)
    personal = PersonalList.objects.create(user=member, name="Rainy evenings")
    for number, edition in enumerate(Edition.objects.filter(pk__in=(ENGLISH, BENGALI))):
        PersonalListItem.objects.create(personal_list=personal, edition=edition, sort_order=number)
        SavedItem.objects.create(user=member, edition=edition)
        place = Unit.objects.filter(revision=edition.live_revision).order_by("ordinal").first()
        Progress.objects.create(user=member, edition=edition, revision=edition.live_revision, format="reader", last_operation_id=uuid.uuid4(),
                                location={"format": "reader", "unit_id": str(place.pk), "anchor_id": "", "offset_chars": 0})
    Completion.objects.create(user=member, edition=stories[0], revision=stories[0].live_revision, format="reader", is_complete=True, completed_at=now)

    member.request_territory = "IN"
    track = Track.objects.create(title="Reading বিচারক aloud", locale="bn", description="A local fixture.", access="free", published=True)
    learning.complete_lesson(member, Lesson.objects.create(track=track, title="One", ordinal=1).pk)
    badge = learning.issue_certificate(member, track.pk, "Asha Rahman")
    question = InterviewQuestion.objects.filter(track__locale="en").first()
    lesson = Lesson.objects.filter(track=question.track).first()
    offer = Offer.objects.create(code="local", name="Local offer", price_minor=100, duration_seconds=86400, formats=["reader"])
    order = Order.objects.create(user=member, offer=offer, total_minor=100, currency="INR", offer_snapshot={}, operation_id=uuid.uuid4(), request_sha256="0" * 64,
                                 expires_at=now + timedelta(days=1), return_path="/en/explore/")
    reviewer.is_staff = True
    reviewer.save()
    reviewer.user_permissions.add(Permission.objects.get(codename="decide_review"))
    call_command("classroom_teacher", "grant", member.email, "--by", reviewer.email, "--reason", "Local fixture", stdout=io.StringIO())
    record = "docs/evidence/audiovisual-clearance-bicharak-20261128.json"
    ReviewItem.objects.create(kind="clearance", ref=record, sha256=hashlib.sha256((Path(settings.BASE_DIR) / record).read_bytes()).hexdigest(),
                              summary={"edition_slug": "bicharak", "title": "বিচারক"})
    guest = {
        "home": "/en/", "explore": "/en/explore/", "search": "/en/search/?q=river", "collection": "/en/collections/90000000-0000-4000-8000-000000000001/",
        "title": f"/en/titles/{ENGLISH}/", "reader-start": f"/en/read/{ENGLISH}/", "reader": f"/en/read/{ENGLISH}/{unit.pk}/",
        "play-preview": f"/en/play/{ENGLISH}/preview/", "series": "/en/series/", "series-detail": "/en/series/evening-stories/", "pass": "/en/pass/",
        "learn": "/en/learn/", "track": f"/en/tracks/{question.track_id}/", "lesson": f"/en/lessons/{lesson.pk}/", "interview": "/en/interview/sde/",
        "question": f"/en/interview/sde/{question.track_id}/questions/{question.pk}/", "badge": f"/en/badges/{badge.id}/",
        "sign-in": "/en/sign-in/", "sign-up": "/en/sign-up/", "password-reset": "/en/password-reset/", "email-link": "/en/email-sign-in/",
        "password-reset-confirm": "/en/password-reset/abc123token/", "verify-email": "/en/verify-email/abc123token/",
        "verify-landing": "/auth/verify/?token=abc123token", "reset-landing": "/auth/reset/?token=abc123token",
        "email-link-landing": "/auth/sign-in/?token=abc123token", "independent-account": "/en/independent-account/", "welcome": "/en/welcome/",
        "privacy": "/en/privacy/", "terms": "/en/terms/", "contact": "/en/contact/", "refunds": "/en/refunds/", "offline-shell": "/en/offline/",
        "clips": "/en/clips/", "practice": "/en/practice/", "gifts": "/en/gifts/", "guardian-guidance": "/en/guardian/", "system-state": "/en/404/"}
    own = {"play": f"/en/play/{ENGLISH}/", "play-unit": f"/en/play/{ENGLISH}/{unit.pk}/", "vault": "/en/vault/", "personal-list": f"/en/vault/lists/{personal.pk}/",
           "downloads": "/en/vault/downloads/", "settings": "/en/settings/", "checkout": f"/en/checkout/{order.pk}/",
           "classroom": f"/en/classroom/{ENGLISH}/{unit.pk}/"}
    return {**{name: ("guest", url) for name, url in guest.items()}, **{name: ("member", url) for name, url in own.items()},
            "staff-review": ("reviewer", "/en/staff/review/")}
