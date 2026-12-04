"""Browser acceptance: a member plays a private Maison film with synced captions and survives grant expiry.

Play story (docs/superpowers/specs/2026-11-30-play-story-design.md): the film plays on /<locale>/play/<edition>/ in
Film mode. The fixture has no audio, so Film is the only ready mode (spec 4.2 rule 1) and Audio only is disabled; the
old /watch/ link is kept as the one legacy-URL case (302 to /play/ with mode=film).

Real path, local storage backend: the film and its WebVTT are stored with ``library.storage`` as ready
assets of a published synthetic revision; the built client (``npm run build``) requests a real film grant,
plays the ``local_signed`` URL (byte ranges, 206) and loads captions from the authorized captions route.

Fixture provenance (``library/fixtures/film/``, original, synthetic, local-only, never published):
``synthetic-film.mp4`` is 8 s of 320x180 H.264 Constrained Baseline + mono AAC, faststart, made with
``ffmpeg -f lavfi -i testsrc=size=320x180:rate=15:duration=8 -f lavfi -i sine=frequency=440:sample_rate=22050:duration=8
-c:v libx264 -profile:v baseline -level 3.0 -pix_fmt yuv420p -b:v 160k -maxrate 180k -bufsize 180k -g 15
-c:a aac -b:a 32k -ac 1 -map_metadata -1 -fflags +bitexact -flags:v +bitexact -flags:a +bitexact
-movflags +faststart synthetic-film.mp4``; ``synthetic-film.vtt`` holds two original cues covering 0-8 s.

Grant expiry is forced by patching ``library.services.GRANT_SECONDS`` (which also bounds the signed token's
max_age) for the live server. A browser holds a whole 155 KiB film in memory after one request, so a test
network gate caps each forwarded byte range and withholds the film's second half until the grant has
expired: the seek past the watermark then genuinely reaches the server with an expired token (403) and the
client must renew the grant to resume. Every byte still comes from the real signed route.

Run: ``MAISON_TEST_DB_NAME=maison_test_t9 python3 manage.py test integration_tests.test_film_playback``.
Evidence: ``docs/evidence/film-delivery-20261124/browser.json`` (paths only; queries and tokens redacted), written only
with ``MAISON_WRITE_EVIDENCE=1``. With ``MAISON_REQUIRE_BROWSER=1`` (CI) a missing playwright or client bundle fails.
"""
import hashlib
import json
import os
import re
import subprocess
import time
import uuid
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import SkipTest
from unittest.mock import patch
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from billing.models import Entitlement
from billing.testing import paid_order
from integration_tests.live_server import DrainingLiveServerTestCase
from library import storage
from library.models import Asset, Edition, Paragraph, Revision, Rights, TimingMap, Unit, Work
from operations import test_add_film as add_film_tests  # a module import: its test classes do not run here
from reader.models import Progress

FIXTURE = Path(settings.BASE_DIR) / 'library/fixtures/film'
EVIDENCE = Path(settings.BASE_DIR) / 'docs/evidence/film-delivery-20261124/browser.json'
PASSWORD = 'Synthetic-Film-Passphrase-47'
EXPIRY_SECONDS = 4
CHUNK = 16384
FEATURES = {**settings.FEATURES, 'video': True, 'offline_text_audio': True}
STATE = """() => { const v = document.querySelector('video'); const s = document.querySelector('[role=status]');
    return v ? {time: v.currentTime, paused: v.paused, ready: v.readyState, error: v.error && v.error.code,
                status: s && s.textContent} : {status: s && s.textContent, video: false}; }"""


def browser_prerequisites(manifest=None):
    """Skip locally when playwright or the built bundle is absent; with MAISON_REQUIRE_BROWSER=1 (CI) fail instead."""
    required = os.getenv('MAISON_REQUIRE_BROWSER') == '1'
    manifest = manifest or Path(settings.BASE_DIR) / 'static/maison/dist/manifest.json'

    def missing(reason):
        if required:
            raise AssertionError(f'MAISON_REQUIRE_BROWSER=1: {reason}')
        raise SkipTest(reason)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        missing('Python playwright is required for browser acceptance (pip install playwright==1.63.0)')
    if not manifest.exists():
        missing('Build the client first: npm run build')
    return sync_playwright


def write_evidence_enabled():
    """Evidence is rewritten only on request (MAISON_WRITE_EVIDENCE=1), never as a side effect of a test run."""
    return os.getenv('MAISON_WRITE_EVIDENCE', '0') == '1'


def redact(url):
    return urlsplit(url).path + ('?<redacted>' if urlsplit(url).query else '')


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=False, FREE_ACCESS_ENABLED=False, FEATURES=FEATURES,
                   FEATURE_FLAGS=FEATURES, VIDEO_PROVIDER='r2', MEDIA_STORAGE_BACKEND='local')
class FilmPlaybackBrowserTests(DrainingLiveServerTestCase):
    host = '127.0.0.1'

    @classmethod
    def setUpClass(cls):
        sync_playwright = browser_prerequisites()
        super().setUpClass()
        # Playwright's sync API keeps an event loop on this thread; Django's documented opt-out for browser tests.
        cls.async_unsafe = os.environ.get('DJANGO_ALLOW_ASYNC_UNSAFE')
        os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = 'true'
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch()
        except Exception:
            cls.browser = cls.playwright.chromium.launch(executable_path='/opt/pw-browsers/chromium')

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        super().tearDownClass()
        if cls.async_unsafe is None:
            os.environ.pop('DJANGO_ALLOW_ASYNC_UNSAFE', None)
        else:
            os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = cls.async_unsafe

    def setUp(self):
        directory = TemporaryDirectory(prefix='maison-film-browser-')
        self.addCleanup(directory.cleanup)
        media = override_settings(MEDIA_ROOT=Path(directory.name) / 'media')
        media.enable()
        self.addCleanup(media.disable)
        self.user = get_user_model().objects.create_user('film-browser@example.test', PASSWORD, is_verified=True)
        key = uuid.uuid4().hex[:12]
        work = Work.objects.create(slug='synthetic-film-browser-' + key, title='Synthetic film acceptance')
        self.edition = Edition.objects.create(work=work, slug=work.slug, locale='en')
        self.revision = Revision.objects.create(edition=self.edition, title=work.title, access_policy={'video': 'paid'})
        film = (FIXTURE / 'synthetic-film.mp4').read_bytes()
        captions = (FIXTURE / 'synthetic-film.vtt').read_bytes()
        self.unit = Unit.objects.create(revision=self.revision, ordinal=1, title='Synthetic film', duration_ms=8000)
        self.film = self.store('video', 'mp4', film, 'video/mp4', duration_ms=8000)
        self.captions = self.store('video_captions', 'vtt', captions, 'text/vtt')
        self.film_bytes = len(film)
        now = timezone.now()
        Rights.objects.create(revision=self.revision, format='video', action='read', territories=['IN'],
                              starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=1),
                              approved=True, test_only=False)
        self.revision.state = 'live'
        self.revision.published_at = now
        self.revision.save()
        self.edition.live_revision = self.revision
        self.edition.save()
        Entitlement.objects.create(grant_key='synthetic-film-browser-' + key, user=self.user, edition=self.edition,
                                   formats=['video'], source='one_time_order', scope='edition', order=paid_order(self.user),
                                   valid_from=now - timedelta(seconds=1), valid_until=now + timedelta(hours=1))

    def store(self, kind, suffix, raw, content_type, **fields):
        key = f'revisions/{self.revision.pk}/film/{uuid.uuid4().hex}.{suffix}'
        storage.put_private(key, raw, content_type)
        return Asset.objects.create(revision=self.revision, unit=self.unit, kind=kind, provider='r2', state='ready',
                                    storage_key=key, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw),
                                    content_type=content_type, **fields)

    def wait(self, page, predicate, timeout=20, message=''):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            value = page.evaluate(predicate)
            if value:
                return value
            page.wait_for_timeout(100)
        self.fail(f'{message}: {page.evaluate(STATE)}')

    def test_film_plays_with_captions_and_survives_grant_expiry(self):
        context = self.browser.new_context(base_url=self.live_server_url)
        self.addCleanup(context.close)
        page = context.new_page()
        log, errors, gate = [], [], {'open': False, 'held': []}
        page.on('console', lambda message: errors.append(message.text) if message.type == 'error' else None)
        page.on('pageerror', lambda error: errors.append(str(error)))

        def record(response):
            path = urlsplit(response.url).path
            if path.startswith(('/api/v1/content/local-assets/', '/api/v1/content/video-captions/', '/api/v1/media/grants', '/api/v1/me/progress/')):
                log.append({'method': response.request.method, 'path': redact(response.url), 'status': response.status,
                            'range': response.request.headers.get('range'),
                            'content_range': response.headers.get('content-range'),
                            'cache_control': response.headers.get('cache-control'),
                            'from_service_worker': response.from_service_worker, 'at': round(time.monotonic(), 3)})
        page.on('response', record)

        def forward(route):
            """Cap each film range at CHUNK and hold ranges past the watermark until the gate opens."""
            match = re.fullmatch(r'bytes=(\d+)-(\d*)', route.request.headers.get('range', 'bytes=0-'))
            start = int(match[1])
            if start >= self.film_bytes // 2 and not gate['open']:
                gate['held'].append(route)
                return
            end = min(int(match[2]) if match[2] else self.film_bytes - 1, start + CHUNK - 1)
            try:
                route.fulfill(response=route.fetch(headers={**route.request.headers, 'range': f'bytes={start}-{end}'}))
            except Exception:  # The element abandoned this range (seek or source swap).
                pass
        page.route(re.compile(r'.*/api/v1/content/local-assets/.*'), forward)

        # Sign in as the verified, entitled member through the real API.
        page.goto('/en/')
        login = page.evaluate("""async ([email, password]) => {
            const s = await (await fetch('/api/v1/session', {cache: 'no-store'})).json();
            const r = await fetch('/api/v1/auth/login', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': s.csrf_token},
              body: JSON.stringify({email, password, password_purpose_consent: true, password_purpose_version: 'password-account-v1'})});
            return r.status; }""", [self.user.email, PASSWORD])
        self.assertEqual(login, 200)
        # The legacy /watch/ link: a 302 to /play/ with mode=film added (spec section 5).
        legacy = page.goto(f'/en/watch/{self.edition.pk}/')
        self.assertEqual(legacy.request.redirected_from.response().status, 302)
        self.assertEqual(urlsplit(page.url).path, f'/en/play/{self.edition.pk}/')
        self.assertEqual(urlsplit(page.url).query, 'mode=film')
        # The offline worker is enabled; open Play story again until it controls the page so film requests pass through it.
        page.evaluate("() => navigator.serviceWorker.ready.then(() => true)")
        page.goto(f'/en/play/{self.edition.pk}/')
        self.assertTrue(page.evaluate("() => !!navigator.serviceWorker.controller"), 'service worker must control the page')
        boot = page.evaluate("() => JSON.parse(document.getElementById('story-bootstrap').textContent)")
        self.assertEqual((boot['initial_mode'], boot['explicit_mode']), ('film', False), boot)
        self.assertEqual({k: (v['ready'], v['entitled']) for k, v in boot['modes'].items()}, {'film': (True, True), 'audio': (False, False)}, boot['modes'])
        self.assertIsNone(boot['audio'], boot)
        page.wait_for_selector('.play-mode button')
        switch = page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('.play-mode button')].map(b =>
            [b.textContent.trim(), [b.getAttribute('aria-pressed'), b.getAttribute('aria-disabled')]]))""")
        self.assertEqual(switch, {'Film': ['true', None], 'Audio only': ['false', 'true']}, 'film only: Film pressed, Audio only disabled')
        self.assertEqual(page.locator('#play-mode-audio-reason').inner_text(), 'No narration for this story yet')
        self.assertFalse(page.evaluate("() => !!document.querySelector('#persistent-media #story-island')"), 'Film is an ordinary page, not the mini player')

        with patch('library.services.GRANT_SECONDS', EXPIRY_SECONDS):
            page.get_by_role('button', name='Watch').click()
            page.wait_for_selector('video.stream-frame')
            self.assertEqual(page.locator('.video-room .ai-disclosure').inner_text(), "The illustrations and narration in this edition's film are AI-generated.")
            page.evaluate("() => { const v = document.querySelector('video'); v.muted = true; return v.play(); }")
            first = self.wait(page, "() => { const v = document.querySelector('video'); return v.currentTime > 0.5 && v.currentTime; }",
                              message='film must play')
            later = self.wait(page, f"() => {{ const v = document.querySelector('video'); return v.currentTime > {first} + 0.3 && v.currentTime; }}",
                              message='currentTime must advance')
            cue = self.wait(page, """() => { const t = document.querySelector('video').textTracks[0];
                return t && t.mode === 'showing' && t.activeCues && t.activeCues.length > 0 && t.activeCues[0].text; }""",
                            message='captions must show an active cue')
            grants_before = sum(1 for e in log if e['path'] == '/api/v1/media/grants' and e['status'] == 200)
            # Let the grant (and its signed token) expire, then seek past the withheld watermark.
            page.wait_for_timeout((EXPIRY_SECONDS + 1.5) * 1000)
            gate['open'] = True
            for route in gate['held']:  # Still-wanted ranges now reach the server with the expired token.
                forward(route)
            target = 6.0
            page.evaluate(f"() => {{ document.querySelector('video').currentTime = {target}; }}")
            resumed = self.wait(page, f"""() => {{ const v = document.querySelector('video');
                return !v.paused && v.currentTime >= {target} && v.currentTime < {target} + 1.5 && v.readyState >= 3 && v.currentTime; }}""",
                                timeout=25, message='playback must resume at the sought time after renewal')
            advanced = self.wait(page, f"() => {{ const v = document.querySelector('video'); return v.currentTime > {resumed} + 0.2 && v.currentTime; }}",
                                 message='playback must advance after renewal')
            # Pausing saves the resumed position: the client's restoration completed and its handlers are live.
            paused_at = page.evaluate("() => { const v = document.querySelector('video'); v.pause(); return v.currentTime; }")
            deadline = time.monotonic() + 10
            saved = None
            while time.monotonic() < deadline and not (saved and abs(saved.get('position_ms', 0) / 1000 - paused_at) <= 0.5):
                page.wait_for_timeout(200)
                saved = Progress.objects.filter(user=self.user, edition=self.edition, format='video').values_list('location', flat=True).first()
            self.assertIsNotNone(saved, f'pausing must save video progress: {page.evaluate(STATE)} {log}')
            self.assertEqual(saved['unit_id'], str(self.unit.pk))
            self.assertAlmostEqual(saved['position_ms'] / 1000, paused_at, delta=0.5)

        expired = [e for e in log if e['path'].startswith('/api/v1/content/local-assets/') and e['status'] == 403]
        grants = [e for e in log if e['path'] == '/api/v1/media/grants' and e['status'] == 200]
        films = [e for e in log if e['path'].startswith('/api/v1/content/local-assets/')]
        captions = [e for e in log if e['path'].startswith('/api/v1/content/video-captions/')]
        self.assertTrue(expired, f'the seek must reach the server with the expired grant: {log}')
        self.assertGreater(len(grants), grants_before, f'the client must renew the expired grant: {log}')
        self.assertTrue(any(e['status'] == 206 for e in films), log)
        self.assertTrue(captions and all(e['status'] == 200 for e in captions), log)
        self.assertTrue(all(e['from_service_worker'] is False for e in log), log)
        self.assertTrue(all('no-store' in (e['cache_control'] or '') for e in films + captions if e['status'] in (200, 206)), log)
        cached = page.evaluate("""async () => { const out = [];
            for (const name of await caches.keys()) for (const r of await (await caches.open(name)).keys()) out.push(new URL(r.url).pathname);
            return out; }""")
        leaked = [p for p in cached if re.search(r'local-assets|video-captions|media/grants', p)]
        self.assertEqual(leaked, [], 'the service worker cache must never hold film, captions or grant responses')

        result = {
            'schema': 'maison-film-browser-acceptance-v1', 'date': '2026-11-24', 'status': 'pass',
            'scope': 'Synthetic local fixture film; covers no staged title, so it carries no staged content sha256.',
            'test': 'integration_tests.test_film_playback.FilmPlaybackBrowserTests.test_film_plays_with_captions_and_survives_grant_expiry',
            'browser': self.browser.browser_type.name + ' ' + self.browser.version,
            'storage_backend': 'local', 'transport': 'local_signed', 'provider': 'r2',
            'fixture': {'film': 'library/fixtures/film/synthetic-film.mp4', 'film_bytes': self.film_bytes,
                        'film_sha256': self.film.sha256, 'captions': 'library/fixtures/film/synthetic-film.vtt',
                        'captions_sha256': self.captions.sha256, 'synthetic': True},
            'forced_grant_seconds': EXPIRY_SECONDS, 'range_cap_bytes': CHUNK,
            'observations': {'first_time_s': round(first, 3), 'advanced_time_s': round(later, 3), 'active_cue': cue,
                             'seek_target_s': target, 'resumed_time_s': round(resumed, 3), 'after_resume_s': round(advanced, 3),
                             'paused_at_s': round(paused_at, 3), 'saved_position_ms': saved['position_ms'],
                             'grants_issued': len(grants), 'expired_film_requests_403': len(expired),
                             'service_worker_controlled': True, 'service_worker_cache_entries_checked': len(cached)},
            'checks': {'video_playback': True, 'captions_active_cue': True, 'grant_expiry_renewed_and_resumed': True,
                       'film_range_206': True, 'no_store_responses': True, 'not_from_service_worker': True,
                       'not_in_service_worker_cache': True, 'progress_saved_on_pause': True},
            'network': [{k: v for k, v in e.items() if k != 'at'} for e in log],
            'console_errors': [re.sub(r'token=[^\s&"]+', 'token=<redacted>', e) for e in errors],
            'scope_note': 'Local fixture success does not certify R2/CDN, real devices, rights or production release.',
        }
        text = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
        self.assertNotIn('token=', text)
        if write_evidence_enabled():
            EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
            EVIDENCE.write_text(text)


AXE = Path(settings.BASE_DIR) / 'node_modules/axe-core/axe.min.js'
AXE_RUN = """async (selector) => { const r = await axe.run(selector, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']}});
    return r.violations.filter(v => ['serious', 'critical'].includes(v.impact)).map(v => v.id + ': ' + v.help + ' ' + v.nodes.map(n => n.target.join(' ') + ' [' + n.failureSummary + ']').join(', ')); }"""


def axe_blocking(page, selector='.video-room'):
    """Serious or critical WCAG 2.2 AA violations inside `selector` (axe-core from node_modules, injected locally)."""
    if not AXE.exists():
        raise AssertionError('axe-core is required for the accessibility acceptance: npm ci')
    if not page.evaluate("() => typeof axe !== 'undefined'"):
        page.evaluate(AXE.read_text())  # evaluated by the test driver, not as a page script, so the page's CSP stays as served
    return page.evaluate(AXE_RUN, selector)


EPISODIC_FILM = Path(settings.BASE_DIR) / 'integration_tests/fixtures/episodic-film.mp4'
EPISODE_STATE = """() => { const v = document.querySelector('video'); const s = document.querySelector('.video-room [role=status]');
    const q = sel => { const e = document.querySelector(sel); return e ? e.textContent : null; };
    return {time: v && v.currentTime, paused: v && v.paused, status: s && s.textContent, countdown: q('.episode-countdown'),
            marker: q('.episode-marker'), offer: q('.episode-offer'), active: document.activeElement && document.activeElement.outerHTML.slice(0, 80)}; }"""


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=False, FREE_ACCESS_ENABLED=False, FEATURES=FEATURES,
                   FEATURE_FLAGS=FEATURES, VIDEO_PROVIDER='r2', MEDIA_STORAGE_BACKEND='local')
class EpisodeBrowserTests(DrainingLiveServerTestCase):
    """Episodic films Task 16 (design §7.3): the rail, the next-episode countdown, keyboard Cancel stopping at exactly the
    marker, and low data stopping at every marker with an offer to play on.

    Fixture (``integration_tests/fixtures/episodic-film.mp4``, original, synthetic, local-only, never published): 300 s
    of 128x72 H.264 Constrained Baseline at 1 fps, no audio, faststart, made with ``ffmpeg -f lavfi -i
    testsrc=size=128x72:rate=1:duration=300 -c:v libx264 -profile:v baseline -level 3.0 -pix_fmt yuv420p -crf 51 -g 1
    -an -map_metadata -1 -fflags +bitexact -flags:v +bitexact -movflags +faststart episodic-film.mp4``. Its cue list is
    two contract-valid 150 s episodes (contracts/film-episodes.schema.json), stored in the video asset's evidence as
    add-film stores it.
    """
    host = '127.0.0.1'
    EPISODES = [{'n': 1, 'act': None, 'title': 'as they were coming from school', 'start_ms': 0, 'end_ms': 150000, 'recap': None},
                {'n': 2, 'act': None, 'title': 'it was still winter', 'start_ms': 150000, 'end_ms': 300000,
                 'recap': {'start_ms': 130000, 'end_ms': 142000}}]

    @classmethod
    def setUpClass(cls):
        sync_playwright = browser_prerequisites()
        super().setUpClass()
        cls.async_unsafe = os.environ.get('DJANGO_ALLOW_ASYNC_UNSAFE')
        os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = 'true'
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch()
        except Exception:
            cls.browser = cls.playwright.chromium.launch(executable_path='/opt/pw-browsers/chromium')

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        super().tearDownClass()
        if cls.async_unsafe is None:
            os.environ.pop('DJANGO_ALLOW_ASYNC_UNSAFE', None)
        else:
            os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = cls.async_unsafe

    store = FilmPlaybackBrowserTests.store
    wait = FilmPlaybackBrowserTests.wait

    def setUp(self):
        directory = TemporaryDirectory(prefix='maison-episode-browser-')
        self.addCleanup(directory.cleanup)
        media = override_settings(MEDIA_ROOT=Path(directory.name) / 'media')
        media.enable()
        self.addCleanup(media.disable)
        self.user = get_user_model().objects.create_user('episode-browser@example.test', PASSWORD, is_verified=True)
        key = uuid.uuid4().hex[:12]
        work = Work.objects.create(slug='synthetic-episode-browser-' + key, title='Synthetic episode acceptance')
        self.edition = Edition.objects.create(work=work, slug=work.slug, locale='en')
        self.revision = Revision.objects.create(edition=self.edition, title=work.title, access_policy={'video': 'paid'})
        self.unit = Unit.objects.create(revision=self.revision, ordinal=1, title='Synthetic episodic film', duration_ms=300000)
        self.film = self.store('video', 'mp4', EPISODIC_FILM.read_bytes(), 'video/mp4', duration_ms=300000)
        self.revision.validation_evidence = {'media_assets': {str(self.film.pk): {
            'sha256': self.film.sha256, 'unit_id': str(self.unit.pk), 'duration_ms': 300000, 'acts': [],
            'episodes': self.EPISODES, 'episodes_sha256': hashlib.sha256(json.dumps(self.EPISODES).encode()).hexdigest()}}}
        now = timezone.now()
        Rights.objects.create(revision=self.revision, format='video', action='read', territories=['IN'],
                              starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=1), approved=True, test_only=False)
        self.revision.state = 'live'
        self.revision.published_at = now
        self.revision.save()
        self.edition.live_revision = self.revision
        self.edition.save()
        Entitlement.objects.create(grant_key='synthetic-episode-browser-' + key, user=self.user, edition=self.edition,
                                   formats=['video'], source='one_time_order', scope='edition', order=paid_order(self.user),
                                   valid_from=now - timedelta(seconds=1), valid_until=now + timedelta(hours=1))

    def open_film(self):
        context = self.browser.new_context(base_url=self.live_server_url)
        self.addCleanup(context.close)
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('/en/')
        login = page.evaluate("""async ([email, password]) => {
            const s = await (await fetch('/api/v1/session', {cache: 'no-store'})).json();
            const r = await fetch('/api/v1/auth/login', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': s.csrf_token},
              body: JSON.stringify({email, password, password_purpose_consent: true, password_purpose_version: 'password-account-v1'})});
            return r.status; }""", [self.user.email, PASSWORD])
        self.assertEqual(login, 200)
        page.goto(f'/en/play/{self.edition.pk}/')
        page.get_by_role('button', name='Watch').click()
        page.wait_for_selector('.film-stage video.stream-frame')
        self.wait(page, "() => document.querySelector('video').readyState >= 1", message='film metadata must load')
        return page, errors

    def play_from(self, page, seconds):
        page.evaluate(f"() => {{ const v = document.querySelector('video'); v.muted = true; v.currentTime = {seconds}; return v.play(); }}")

    def saved_position(self, expected_ms, timeout=10):
        deadline = time.monotonic() + timeout
        saved = None
        while time.monotonic() < deadline:
            saved = Progress.objects.filter(user=self.user, edition=self.edition, format='video').values_list('location', flat=True).first()
            if saved and saved.get('position_ms') == expected_ms:
                return saved
            time.sleep(0.2)
        self.fail(f'progress must be saved at {expected_ms}: {saved}')

    def test_rail_countdown_seek_and_keyboard_cancel_stop_at_the_marker(self):
        page, errors = self.open_film()
        rail = page.locator('.episode-rail button')
        self.assertEqual(rail.all_inner_texts(), ['Episode 1 · as they were coming from school · 2:30', 'Episode 2 · it was still winter · 2:30'])
        self.assertEqual(rail.nth(0).get_attribute('aria-current'), 'true')
        self.assertIsNone(page.query_selector('.unit-list'), 'the rail replaces the part list')
        self.assertFalse(page.evaluate("() => document.querySelector('video').hasAttribute('controls')"),
                         'the film draws its own transport, so the element carries no native controls')
        self.assertEqual(page.locator('.pl-filmbar').count(), 1)
        self.assertEqual(page.locator('.video-room .ai-disclosure').count(), 1)
        self.assertFalse(re.search(r'\bAI\b', page.locator('.episode-rail').inner_text()))

        # Continuous playback into the last 5 s shows the countdown and announces it once in the live region.
        self.play_from(page, 140)
        self.wait(page, "() => !!document.querySelector('.episode-countdown')", timeout=15, message='countdown must show before the marker')
        self.assertRegex(page.locator('.episode-countdown').inner_text(), r'Next episode in [1-5] s')
        self.assertIn('Next episode in', page.locator('.video-room [role=status]').inner_text())
        self.assertFalse(re.search(r'\bAI\b', page.locator('.episode-countdown').inner_text()))
        # A seek while it shows clears it; a scrub into the window never brings it back for that marker, and playback
        # carries straight on through the marker with the episode name shown.
        page.evaluate("() => { document.querySelector('video').currentTime = 146.5; }")
        self.wait(page, "() => !document.querySelector('.episode-countdown')", message='a seek must clear the countdown')
        self.wait(page, """() => { const v = document.querySelector('video'); return v.currentTime > 148.5; }""", message='playback must continue')
        self.assertIsNone(page.query_selector('.episode-countdown'), 'a scrub into the window shows no countdown')
        self.wait(page, """() => { const v = document.querySelector('video'); return !v.paused && v.currentTime > 150.5; }""",
                  message='without Cancel, playback carries straight on through the marker')
        self.wait(page, "() => { const m = document.querySelector('.episode-marker'); return m && m.textContent; }", message='the marker names the episode')
        self.assertEqual(' '.join(page.locator('.episode-marker').text_content().split()), 'Episode 2 · it was still winter')
        self.assertEqual(rail.nth(1).get_attribute('aria-current'), 'true')
        self.assertIn('Watched', page.locator('.episode-rail li').nth(0).inner_text())

        # Back before the marker: the countdown returns; Tab reaches Cancel and Enter stops at exactly the marker.
        page.evaluate("() => { document.querySelector('video').currentTime = 141; }")
        self.wait(page, "() => !!document.querySelector('.episode-countdown')", timeout=15, message='countdown must show again')
        page.locator('video').focus()
        for _ in range(40):
            if page.evaluate("() => document.activeElement === document.querySelector('.episode-countdown button')"):
                break
            page.keyboard.press('Tab')
        self.assertTrue(page.evaluate("() => document.activeElement === document.querySelector('.episode-countdown button')"),
                        f'Cancel must be reachable with Tab: {page.evaluate(EPISODE_STATE)}')
        page.keyboard.press('Enter')
        self.assertEqual(page.locator('.episode-countdown button').get_attribute('aria-pressed'), 'true')
        self.wait(page, "() => { const v = document.querySelector('video'); return v.paused && Math.abs(v.currentTime - 150) < 0.01; }",
                  timeout=15, message='Cancel must pause at exactly the next episode start')
        self.assertEqual(self.saved_position(150000)['unit_id'], str(self.unit.pk))
        page.wait_for_timeout(600)
        self.assertTrue(page.evaluate("() => document.querySelector('video').paused"), 'stopped at the marker, no new play')
        self.assertEqual(errors, [])

    def test_low_data_stops_at_the_marker_and_offers_the_next_episode(self):
        from accounts.models import Preferences
        Preferences.objects.update_or_create(user=self.user, defaults={'low_data_mode': True})
        page, errors = self.open_film()
        self.assertIs(page.evaluate("() => JSON.parse(document.getElementById('story-bootstrap').textContent).low_data"), True)
        self.play_from(page, 144)
        self.wait(page, "() => { const v = document.querySelector('video'); return v.paused && Math.abs(v.currentTime - 150) < 0.01; }",
                  timeout=15, message='low data must stop at the marker')
        self.assertIsNone(page.query_selector('.episode-countdown'), 'no countdown under low data')
        self.assertEqual(' '.join(page.locator('.episode-offer').text_content().split()), 'Episode 2 · it was still winter · Play')
        self.assertEqual(self.saved_position(150000)['position_ms'], 150000)
        page.wait_for_timeout(800)
        self.assertTrue(page.evaluate("() => document.querySelector('video').paused"), 'never autoplays under low data')
        page.locator('.episode-offer button').focus()
        page.keyboard.press('Enter')
        self.wait(page, "() => { const v = document.querySelector('video'); return !v.paused && v.currentTime > 150.3; }",
                  message='Play continues into the next episode')
        self.assertIsNone(page.query_selector('.episode-offer'))
        self.assertEqual(errors, [])


    def test_recap_after_a_gap_is_skippable_and_never_writes_progress(self):
        saved = Progress.objects.create(user=self.user, edition=self.edition, revision=self.revision, format='video',
                                        location={'unit_id': str(self.unit.pk), 'position_ms': 200000}, last_operation_id=uuid.uuid4())
        Progress.objects.filter(pk=saved.pk).update(updated_at=timezone.now() - timedelta(hours=13))
        page, errors = self.open_film()
        self.wait(page, "() => { const r = document.querySelector('.episode-recap'); return r && r.textContent; }", message='the recap must offer itself')
        self.assertIn('Previously', page.locator('.episode-recap').inner_text())
        self.wait(page, "() => Math.abs(document.querySelector('video').currentTime - 130) < 0.5", message='the recap starts at its span')
        self.play_from(page, 131)
        self.wait(page, "() => document.querySelector('video').currentTime > 132", message='the recap plays')
        page.evaluate("() => document.querySelector('video').pause()")
        page.wait_for_timeout(800)
        row = Progress.objects.get(pk=saved.pk)
        self.assertEqual((row.location['position_ms'], row.version), (200000, 1), 'progress is never written from inside the recap')
        page.get_by_role('button', name='Skip recap').focus()
        page.keyboard.press('Enter')
        self.wait(page, "() => Math.abs(document.querySelector('video').currentTime - 200) < 0.5 && !document.querySelector('.episode-recap')",
                  message='Skip recap returns to the saved place')
        self.assertEqual(page.locator('.episode-rail button').nth(1).get_attribute('aria-current'), 'true')
        self.assertEqual(errors, [])

    # --- Task 13 (root): Save-Data, the 12 h recap rule, axe on the overlays, Tab, reduced motion ---------------
    def test_save_data_start_fetches_no_film_bytes_and_stops_at_marker(self):
        context = self.browser.new_context(base_url=self.live_server_url)
        self.addCleanup(context.close)
        context.add_init_script("Object.defineProperty(navigator, 'connection', {configurable: true, value: {saveData: true, addEventListener() {}, removeEventListener() {}}});")
        page = context.new_page()
        films, errors = [], []
        page.on('request', lambda r: films.append(urlsplit(r.url).path) if '/api/v1/content/local-assets/' in r.url else None)
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('/en/')
        login = page.evaluate("""async ([email, password]) => {
            const s = await (await fetch('/api/v1/session', {cache: 'no-store'})).json();
            const r = await fetch('/api/v1/auth/login', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': s.csrf_token},
              body: JSON.stringify({email, password, password_purpose_consent: true, password_purpose_version: 'password-account-v1'})});
            return r.status; }""", [self.user.email, PASSWORD])
        self.assertEqual(login, 200)
        page.goto(f'/en/play/{self.edition.pk}/')
        page.wait_for_selector('.play-mode button')
        page.wait_for_timeout(2500)
        self.assertEqual(films, [], 'a Save-Data start fetches no film bytes before the viewer chooses to watch')
        self.assertIsNone(page.query_selector('video'), 'no film element before Watch under Save-Data')
        page.get_by_role('button', name='Watch').click()
        page.wait_for_selector('.film-stage video.stream-frame')
        self.wait(page, "() => document.querySelector('video').readyState >= 1", message='film metadata must load')
        self.play_from(page, 144)
        self.wait(page, "() => { const v = document.querySelector('video'); return v.paused && Math.abs(v.currentTime - 150) < 0.01; }",
                  timeout=15, message='Save-Data must stop at the marker')
        self.assertIsNone(page.query_selector('.episode-countdown'), 'no countdown under Save-Data')
        self.assertEqual(' '.join(page.locator('.episode-offer').text_content().split()), 'Episode 2 · it was still winter · Play')
        self.assertEqual(self.saved_position(150000)['position_ms'], 150000)
        page.wait_for_timeout(800)
        self.assertTrue(page.evaluate("() => document.querySelector('video').paused"), 'never autoplays under Save-Data')
        self.assertEqual(errors, [])

    def test_recap_only_after_gap_and_progress_untouched_inside_it(self):
        """11 h after the saved place there is no recap (the rule needs more than 12 h); the 13 h case, with Progress
        untouched inside the recap, is EpisodeBrowserTests.test_recap_after_a_gap_is_skippable_and_never_writes_progress."""
        saved = Progress.objects.create(user=self.user, edition=self.edition, revision=self.revision, format='video',
                                        location={'unit_id': str(self.unit.pk), 'position_ms': 200000}, last_operation_id=uuid.uuid4())
        Progress.objects.filter(pk=saved.pk).update(updated_at=timezone.now() - timedelta(hours=11))
        page, errors = self.open_film()
        self.wait(page, "() => Math.abs(document.querySelector('video').currentTime - 200) < 0.5", message='opens at the saved place')
        page.wait_for_timeout(1000)
        self.assertIsNone(page.query_selector('.episode-recap'), 'no recap within 12 h')
        self.assertEqual(page.locator('.episode-rail button').nth(1).get_attribute('aria-current'), 'true')
        self.assertEqual(Progress.objects.get(pk=saved.pk).location['position_ms'], 200000)
        self.assertEqual(errors, [])

    def test_overlays_are_axe_clean_reachable_by_tab_and_still_under_reduced_motion(self):
        saved = Progress.objects.create(user=self.user, edition=self.edition, revision=self.revision, format='video',
                                        location={'unit_id': str(self.unit.pk), 'position_ms': 200000}, last_operation_id=uuid.uuid4())
        Progress.objects.filter(pk=saved.pk).update(updated_at=timezone.now() - timedelta(hours=13))
        page, errors = self.open_film()
        # The recap: axe clean, Skip recap reachable by Tab.
        self.wait(page, "() => !!document.querySelector('.episode-recap button')", message='the recap must show')
        page.wait_for_timeout(600)  # past the 0.25 s fade-in
        self.assertEqual(axe_blocking(page), [])
        self.assert_tab_reaches(page, '.episode-recap button')
        page.keyboard.press('Enter')
        self.wait(page, "() => !document.querySelector('.episode-recap')", message='Skip recap closes it')
        # The countdown: axe clean, Cancel reachable by Tab, the ring spins only without reduced motion.
        self.play_from(page, 141)
        self.wait(page, "() => !!document.querySelector('.episode-countdown')", timeout=15, message='countdown must show')
        page.evaluate("() => document.querySelector('video').pause()")
        page.wait_for_timeout(600)  # past the 0.25 s fade-in, so axe measures the settled colours
        self.assertEqual(axe_blocking(page), [])
        self.assert_tab_reaches(page, '.episode-countdown button')
        self.assertNotEqual(page.evaluate("() => getComputedStyle(document.querySelector('.episode-countdown-ring')).animationName"), 'none')
        self.assertEqual(errors, [])

        reduced = self.browser.new_context(base_url=self.live_server_url, reduced_motion='reduce')
        self.addCleanup(reduced.close)
        page = reduced.new_page()
        page.goto('/en/')
        page.evaluate("""async ([email, password]) => {
            const s = await (await fetch('/api/v1/session', {cache: 'no-store'})).json();
            await fetch('/api/v1/auth/login', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': s.csrf_token},
              body: JSON.stringify({email, password, password_purpose_consent: true, password_purpose_version: 'password-account-v1'})}); }""",
                      [self.user.email, PASSWORD])
        page.goto(f'/en/play/{self.edition.pk}/')
        page.get_by_role('button', name='Watch').click()
        page.wait_for_selector('.film-stage video.stream-frame')
        self.wait(page, "() => document.querySelector('video').readyState >= 1", message='film metadata must load')
        self.play_from(page, 141)  # progress is fresh now (saved above), so no recap: straight to the countdown
        self.wait(page, "() => !!document.querySelector('.episode-countdown')", timeout=15, message='countdown must show')
        page.evaluate("() => document.querySelector('video').pause()")
        still = page.evaluate("""() => ({ring: getComputedStyle(document.querySelector('.episode-countdown-ring')).display,
            overlays: [...document.querySelectorAll('.episode-overlays > *')].map(e => getComputedStyle(e).animationName)})""")
        self.assertEqual(still['ring'], 'none', still)
        self.assertTrue(still['overlays'] and all(name == 'none' for name in still['overlays']), still)

    def assert_tab_reaches(self, page, selector):
        page.locator('video').focus()
        for _ in range(40):
            if page.evaluate(f"() => document.activeElement === document.querySelector({json.dumps(selector)})"):
                return
            page.keyboard.press('Tab')
        self.fail(f'{selector} must be reachable with Tab: {page.evaluate(EPISODE_STATE)}')


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=False, FREE_ACCESS_ENABLED=False, FEATURES={**FEATURES, 'audio': True},
                   FEATURE_FLAGS={**FEATURES, 'audio': True}, VIDEO_PROVIDER='r2', MEDIA_STORAGE_BACKEND='local')
class AddFilmBrowserTests(DrainingLiveServerTestCase):
    """Episodic films Task 13 (design §7.8): the add-film step on PostgreSQL, end to end. bicharak goes live with
    reader and owner-cleared audio (paragraph and sentence maps with chapters) through the real commands; add-film puts
    a 2-episode film with captions and a film timing map onto a clone; the live revision's rows, maps, evidence and
    bytes stay byte-identical; publish needs a browser report covering audio and video; then a member plays both media,
    hands over Film -> Audio only -> Film at the mapped places, and rollback-film takes the film off again (nothing
    deleted) and add-film puts the same film back. Fixtures are synthetic local test media, never release media; the
    browser report written here is a test artefact, not release evidence."""
    host = '127.0.0.1'
    wait = FilmPlaybackBrowserTests.wait
    FILM_SECONDS = 320
    # The command fixtures' helpers (bicharak seed, audio/film bundles, evidence and report files, the commands),
    # borrowed without running their tests. `browser` is their report writer, so Playwright's browser is `chromium`.
    add = add_film_tests
    A, X = add_film_tests.base.AudiovisualCommandTests, add_film_tests.AddFilmFixture
    APPROVAL, complete_record, DURATION = A.APPROVAL, staticmethod(A.complete_record), X.DURATION
    publish_stage, publish_bicharak, export, evidence, attach, stage, browser, publish = (
        A.publish_stage, A.publish_bicharak, A.export, A.evidence, A.attach, A.stage, A.browser, A.publish)
    audiobook_bundle, film, publish_film, film_evidence, clip, stage_preview = (
        X.audiobook_bundle, X.film, X.publish_film, X.film_evidence, X.clip, X.stage_preview)
    live_audio, episodes_doc, episodic_bundle, add_film_evidence, add_film, rollback_film = (
        X.live_audio, X.episodes_doc, X.episodic_bundle, X.add_film_evidence, X.add_film, X.rollback_film)
    del A, X

    @classmethod
    def setUpClass(cls):
        sync_playwright = browser_prerequisites()
        super().setUpClass()
        cls.async_unsafe = os.environ.get('DJANGO_ALLOW_ASYNC_UNSAFE')
        os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = 'true'
        cls.playwright = sync_playwright().start()
        try:
            cls.chromium = cls.playwright.chromium.launch()
        except Exception:
            cls.chromium = cls.playwright.chromium.launch(executable_path='/opt/pw-browsers/chromium')

    @classmethod
    def tearDownClass(cls):
        cls.chromium.close()
        cls.playwright.stop()
        super().tearDownClass()
        if cls.async_unsafe is None:
            os.environ.pop('DJANGO_ALLOW_ASYNC_UNSAFE', None)
        else:
            os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = cls.async_unsafe

    def setUp(self):
        add_film_tests.base.AudiovisualFixture.setUp(self)  # temp MEDIA_ROOT, LOCAL, the verified staff publisher
        # Publishing queues the catalog purge against the migration-seeded generation row, which the previous browser
        # test's flush removed.
        from operations.models import PublicCacheGeneration
        PublicCacheGeneration.objects.get_or_create(pk=1)
        mp4 = self.tmp / 'episodic-film-aac.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc=size=128x72:rate=1:duration={self.FILM_SECONDS}',
                        '-f', 'lavfi', '-i', f'sine=frequency=440:sample_rate=22050:duration={self.FILM_SECONDS}', '-c:v', 'libx264',
                        '-profile:v', 'baseline', '-pix_fmt', 'yuv420p', '-crf', '51', '-g', '1', '-c:a', 'aac', '-b:a', '16k', '-ac', '1',
                        '-shortest', '-movflags', '+faststart', str(mp4)], check=True)
        from operations.management.commands.attach_audiovisual_film import measure_film
        self.FILM, self.FILM_MS, self.FILM_SHA = mp4, measure_film(mp4)['duration_ms'], hashlib.sha256(mp4.read_bytes()).hexdigest()
        self.member = get_user_model().objects.create_user('add-film-member@example.test', PASSWORD, is_verified=True)

    def film_bundle_with_timing(self, source, folder_name='episodic-bundle'):
        """The episodic bundle plus captions across the film and a film timing map (paragraph and sentence) that spreads
        the unit's paragraphs over 4-304 s of the film timeline."""
        unit = source['units'][0]
        folder = self.episodic_bundle(unit['unit_id'], folder_name=folder_name)
        cues = ''.join(f'\n{m:02d}:{s:02d}.000 --> {(t + 10) // 60:02d}:{(t + 10) % 60:02d}.000\nSynthetic caption {t // 10}\n'
                       for t in range(0, self.FILM_SECONDS, 10) for m, s in [divmod(t, 60)])
        vtt = ('WEBVTT\n' + cues).encode()
        (folder / 'film.vtt').write_bytes(vtt)
        step = 300000 // len(unit['paragraphs'])
        self.film_segments = [{'anchor_id': p['anchor_id'], 'start_offset_chars': 0, 'end_offset_chars': len(p['text']),
                               'start_ms': 4000 + i * step, 'end_ms': 4000 + (i + 1) * step - 1} for i, p in enumerate(unit['paragraphs'])]
        timing = {'schema': 'earnalism.audiovisual-film-timing.v1', 'unit_id': unit['unit_id'], 'mp4_sha256': self.FILM_SHA,
                  'text_sha256': source['content_sha256'], 'measurement_evidence_ref': 'synthetic test fixture, not a measured film',
                  'maps': [{'precision': 'paragraph', 'segments': self.film_segments}, {'precision': 'sentence', 'segments': self.film_segments}]}
        raw = json.dumps(timing).encode()
        (folder / 'film.timing.json').write_bytes(raw)
        manifest = json.loads((folder / 'film.json').read_text())
        manifest['units'][0].update({'vtt_sha256': hashlib.sha256(vtt).hexdigest(), 'timing': 'film.timing.json',
                                     'timing_sha256': hashlib.sha256(raw).hexdigest()})
        (folder / 'film.json').write_text(json.dumps(manifest))
        return folder

    def report(self, sha, checks, tag):
        return self.browser(sha, checks=checks, tag=tag)

    def live_audio_then_add_film(self):
        live, source, audio_sha = self.live_audio()
        folder = self.film_bundle_with_timing(source)
        before = self.add.snapshot(live)
        maps_before = self.add.translated_maps(live)
        staged = self.add_film(folder, self.add_film_evidence(source))
        self.assertEqual(self.add.snapshot(live), before, 'add-film never writes the live revision')
        draft = Revision.objects.get(pk=staged['revision_id'])
        self.assertEqual(self.add.translated_maps(draft), maps_before, 'the draft carries the live audio maps unchanged')
        self.assertEqual(staged['browser_checks_required'], ['audio_playback', 'video_playback'])
        result = self.publish_film(self.report(staged['content_sha256'], {'audio_playback': True, 'video_playback': True}, 'addfilm'))
        self.assertEqual(result['status'], 'published')
        edition = Edition.objects.get(slug='bicharak')
        now = timezone.now()
        Entitlement.objects.get_or_create(grant_key='add-film-browser-' + str(edition.pk), defaults=dict(
            user=self.member, edition=edition, formats=['audio', 'video'], source='one_time_order', scope='edition',
            order=paid_order(self.member), valid_from=now - timedelta(seconds=1), valid_until=now + timedelta(hours=2)))
        return edition, live, maps_before, audio_sha, folder

    def open_play(self, edition):
        context = self.chromium.new_context(base_url=self.live_server_url)
        self.addCleanup(context.close)
        page = context.new_page()
        errors, switches = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('response', lambda r: switches.append(r) if r.url.endswith('/content/switch-position') else None)
        page.goto('/en/')
        login = page.evaluate("""async ([email, password]) => {
            const s = await (await fetch('/api/v1/session', {cache: 'no-store'})).json();
            const r = await fetch('/api/v1/auth/login', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': s.csrf_token},
              body: JSON.stringify({email, password, password_purpose_consent: true, password_purpose_version: 'password-account-v1'})});
            return r.status; }""", [self.member.email, PASSWORD])
        self.assertEqual(login, 200)
        page.goto(f'/en/play/{edition.pk}/?mode=film')
        page.wait_for_selector('.play-mode button')
        return page, errors, switches

    def audio_sentence_start(self, revision, anchor_ordinal):
        """Where Audio only opens for a paragraph: the start of its first sentence in the live sentence map."""
        unit = revision.units.get(ordinal=1)
        anchor = str(unit.paragraphs.get(ordinal=anchor_ordinal).anchor_id)
        mapping = TimingMap.objects.get(revision=revision, asset__kind='audio_chapter', precision='sentence')
        return next(s['start_ms'] for s in mapping.segments if s['anchor_id'] == anchor and s['start_offset_chars'] == 0)

    def test_add_film_then_publish_plays_both_media(self):
        edition, retired, maps_before, audio_sha, _ = self.live_audio_then_add_film()
        live = edition.live_revision
        self.assertEqual(self.add.translated_maps(live), maps_before, 'Audio only follows the same sentences after add-film')
        page, errors, switches = self.open_play(edition)
        boot = page.evaluate("() => JSON.parse(document.getElementById('story-bootstrap').textContent)")
        self.assertEqual({k: (v['ready'], v['entitled']) for k, v in boot['modes'].items()}, {'film': (True, True), 'audio': (True, True)})
        # The film: captions, the episode rail and the countdown.
        page.get_by_role('button', name='Watch').click()
        page.wait_for_selector('.film-stage video.stream-frame')
        self.wait(page, "() => document.querySelector('video').readyState >= 1", message='film metadata must load')
        self.assertEqual(page.locator('.episode-rail button').all_inner_texts(),
                         ['Episode 1 · as they were coming from school · 2:30',
                          f'Episode 2 · it was still winter · {(self.FILM_MS - 150000) // 60000}:{(self.FILM_MS - 150000) // 1000 % 60:02d}'])
        page.evaluate("() => { const v = document.querySelector('video'); v.muted = true; v.currentTime = 141; return v.play(); }")
        self.wait(page, "() => !!document.querySelector('.episode-countdown')", timeout=15, message='countdown must show before the marker')
        self.wait(page, """() => { const t = document.querySelector('video').textTracks[0];
            return t && t.mode === 'showing' && t.activeCues && t.activeCues.length > 0 && t.activeCues[0].text; }""",
                  message='captions must show an active cue')
        # Film -> Audio only at the mapped place: the film map gives the paragraph, the audio sentence map the time.
        k = len(self.film_segments) // 2
        film_at = (self.film_segments[k]['start_ms'] + self.film_segments[k]['end_ms']) // 2
        page.evaluate(f"() => {{ const v = document.querySelector('video'); v.pause(); v.currentTime = {film_at / 1000}; }}")
        self.wait(page, f"() => Math.abs(document.querySelector('video').currentTime - {film_at / 1000}) < 0.5", message='film seek')
        page.locator('.play-mode button', has_text='Audio only').click()
        self.wait(page, "() => !!document.querySelector('.player-panel audio')", message='Audio only must open')
        to_audio = switches[-1].json()
        expected = self.audio_sentence_start(live, Paragraph.objects.get(anchor_id=self.film_segments[k]['anchor_id']).ordinal)
        self.assertEqual((to_audio['outcome'], to_audio['to_location']['format'], to_audio['to_location']['position_ms']),
                         ('mapped', 'audio', expected), to_audio)
        self.wait(page, f"() => Math.abs(document.querySelector('.player-panel audio').currentTime - {expected / 1000}) < 1",
                  message='Audio only must open at the mapped sentence')
        page.evaluate("() => { const a = document.querySelector('.player-panel audio'); a.muted = true; return a.play(); }")
        self.wait(page, f"() => document.querySelector('.player-panel audio').currentTime > {expected / 1000} + 0.3",
                  message='Audio only must play')
        # Audio only -> Film at the mapped place.
        page.evaluate("() => document.querySelector('.player-panel audio').pause()")
        page.locator('.play-mode button', has_text='Film').click()
        self.wait(page, "() => !!document.querySelector('.film-stage video')", message='Film must open')
        to_film = switches[-1].json()
        self.assertEqual((to_film['outcome'], to_film['to_location']['format']), ('mapped', 'video'), to_film)
        self.assertIn(to_film['to_location']['position_ms'], {seg['start_ms'] for seg in self.film_segments})
        self.wait(page, f"() => {{ const v = document.querySelector('video'); return v && v.readyState >= 1 && Math.abs(v.currentTime - {to_film['to_location']['position_ms'] / 1000}) < 1; }}",
                  message='the film must open at the mapped place')
        self.assertEqual(errors, [])
        # Nothing of the retired reader-and-audio revision was deleted.
        self.assertTrue(Asset.objects.filter(revision=retired, kind='audio_chapter').exists())

    def test_end_card_read_only_while_free_access_on(self):
        edition, _, _, _, _ = self.live_audio_then_add_film()
        with override_settings(FREE_ACCESS_ENABLED=True):
            page, errors, _ = self.open_play(edition)
            self.assertIs(page.evaluate("() => JSON.parse(document.getElementById('story-bootstrap').textContent).checkout_on"), False)
            page.get_by_role('button', name='Watch').click()
            page.wait_for_selector('.film-stage video.stream-frame')
            self.wait(page, "() => document.querySelector('video').readyState >= 1", message='film metadata must load')
            page.evaluate(f"() => {{ const v = document.querySelector('video'); v.muted = true; v.currentTime = {self.FILM_MS / 1000 - 2}; return v.play(); }}")
            self.wait(page, "() => !!document.querySelector('.episode-endcard')", timeout=20, message='the end card shows when the film ends')
            actions = page.locator('.episode-endcard a, .episode-endcard button').all_inner_texts()
            self.assertEqual(actions, ['Read the story'], 'free access on: the end card offers Read only')
            page.wait_for_timeout(600)  # past the 0.25 s fade-in
            self.assertEqual(axe_blocking(page), [])
            page.locator('video').focus()
            for _ in range(40):
                if page.evaluate("() => document.activeElement === document.querySelector('.episode-endcard a')"):
                    break
                page.keyboard.press('Tab')
            self.assertTrue(page.evaluate("() => document.activeElement === document.querySelector('.episode-endcard a')"),
                            'Read the story must be reachable with Tab')
            self.assertEqual(errors, [])

    def test_rollback_film_round_trip(self):
        edition, _, maps_before, audio_sha, _ = self.live_audio_then_add_film()
        film_live = edition.live_revision
        film_sha = Asset.objects.get(revision=film_live, kind='video').sha256
        before = self.add.snapshot(film_live)
        staged = self.rollback_film(self.evidence(self.export(), audio_sha, tag='rollback', narration=self.add.NARRATION))
        self.assertEqual(self.add.snapshot(film_live), before, 'rollback-film never writes the live revision')
        self.assertEqual(staged['browser_checks_required'], ['audio_playback'])
        self.publish_film(self.report(staged['content_sha256'], {'audio_playback': True}, 'rollback'))
        edition.refresh_from_db()
        rolled = edition.live_revision
        self.assertEqual(self.add.translated_maps(rolled), maps_before)
        self.assertTrue(Asset.objects.filter(revision=film_live, kind='video').exists(), 'the film revision is retired, never deleted')
        page, errors, _ = self.open_play(edition)
        boot = page.evaluate("() => JSON.parse(document.getElementById('story-bootstrap').textContent)")
        self.assertEqual({k: v['ready'] for k, v in boot['modes'].items()}, {'film': False, 'audio': True})
        self.wait(page, "() => !!document.querySelector('.player-panel audio')", message='Audio only opens without the film')
        page.evaluate("() => { const a = document.querySelector('.player-panel audio'); a.muted = true; return a.play(); }")
        self.wait(page, "() => document.querySelector('.player-panel audio').currentTime > 0.5", message='Audio only must play')
        # The same film back on: add-film with the same film bytes, re-bound to the rolled-back revision's unit ids.
        folder = self.film_bundle_with_timing(self.export(), folder_name='again')
        again = self.add_film(folder, self.add_film_evidence(self.export(), tag='again'))
        self.publish_film(self.report(again['content_sha256'], {'audio_playback': True, 'video_playback': True}, 'again'))
        edition.refresh_from_db()
        self.assertEqual(Asset.objects.get(revision=edition.live_revision, kind='video').sha256, film_sha)
        page.goto(f'/en/play/{edition.pk}/?mode=film')
        page.get_by_role('button', name='Watch').click()
        page.wait_for_selector('.film-stage video.stream-frame')
        self.assertEqual(page.locator('.episode-rail button').count(), 2)
        self.assertEqual(errors, [])


class BrowserGateTests(SimpleTestCase):
    """CI sets MAISON_REQUIRE_BROWSER=1: a missing playwright or client bundle must fail, never skip."""

    def missing_playwright(self):
        import builtins
        real = builtins.__import__

        def refuse(name, *args, **kwargs):
            if name.startswith('playwright'):
                raise ImportError('synthetic: playwright absent')
            return real(name, *args, **kwargs)
        return patch('builtins.__import__', side_effect=refuse)

    def test_missing_playwright_skips_by_default(self):
        with patch.dict(os.environ, {}, clear=False), self.missing_playwright():
            os.environ.pop('MAISON_REQUIRE_BROWSER', None)
            with self.assertRaises(SkipTest):
                browser_prerequisites()

    def test_missing_playwright_fails_when_browser_required(self):
        with patch.dict(os.environ, {'MAISON_REQUIRE_BROWSER': '1'}), self.missing_playwright():
            with self.assertRaises(AssertionError) as failed:
                browser_prerequisites()
        self.assertNotIsInstance(failed.exception, SkipTest)
        self.assertIn('playwright', str(failed.exception))

    def test_missing_bundle_fails_when_browser_required(self):
        with TemporaryDirectory() as empty, patch.dict(os.environ, {'MAISON_REQUIRE_BROWSER': '1'}):
            with self.assertRaises(AssertionError) as failed:
                browser_prerequisites(Path(empty) / 'manifest.json')
        self.assertIn('npm run build', str(failed.exception))
        with TemporaryDirectory() as empty, patch.dict(os.environ, {'MAISON_REQUIRE_BROWSER': '0'}):
            with self.assertRaises(SkipTest):
                browser_prerequisites(Path(empty) / 'manifest.json')

    def test_evidence_write_defaults_off(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('MAISON_WRITE_EVIDENCE', None)
            self.assertIs(write_evidence_enabled(), False)
        with patch.dict(os.environ, {'MAISON_WRITE_EVIDENCE': '1'}):
            self.assertIs(write_evidence_enabled(), True)
