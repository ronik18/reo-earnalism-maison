"""Seed the local replica for the Play story browser acceptance (plan Task 11).

Run on a fresh, migrated, local-only PostgreSQL database (never production, Neon or R2):

    MAISON_ENV=local DATABASE_URL=postgres://maison@127.0.0.1:55433/<fresh db>?sslmode=disable \
      PLAY_STORY_SEED_OUT=<ids.json> MAISON_VIDEO=true MAISON_AUDIO=true PUBLIC_BASE_URL=http://127.0.0.1:<port> \
      .venv/bin/python manage.py shell -c "exec(open('e2e/local/seed_play_story.py').read())"

There is no replica-database setup command in operations/ or the docs, so this seeds equivalent local fixtures with the
same rows the integration tests use (integration_tests/test_read_listen.py and test_film_playback.py): ready r2-provider
assets in local private storage, prepared-audio evidence, measured TimingMaps, approved test_only rights for the six
active regions (contracts/publication-policy.json) and a live revision. Nothing is published anywhere else.

Titles:
- bicharak (বিচারক, bn, Audio only): the owner-cleared narration bundle and public sample already in the repository
  (production/audiovisual/bicharak/maison/bundle, .../preview) and the intake text (library/intake/bicharak), with the
  bundle timing.json anchors as the paragraph anchors. Audio and reader free, video deny.
- film (English, Both): an original synthetic story written for this run, a synthetic film generated here with
  ffmpeg (testsrc picture, sine tone), a WebVTT captions track, and narration renditions at 48 and 96 kbps; one
  sentence-precision map shared by the film and both renditions (2 s per sentence). No public sample.
- pass (English, Audio only, audio paid): an original synthetic story with a 96 kbps tone, for the Pass panel.
"""
import hashlib
import json
import os
import subprocess
import uuid
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

from library import storage
from library.models import Asset, Edition, Paragraph, Revision, Rights, TimingMap, Unit, Work
from library.sentences import split_sentences
from library.services import asset_path, digest, paragraph_dto, revision_hash, write_reader_package

assert settings.LOCAL and storage.is_r2() is False, 'local storage only'
assert '127.0.0.1' in settings.DATABASES['default']['HOST'] or settings.DATABASES['default']['HOST'] == 'localhost', 'local database only'
ROOT = Path(settings.BASE_DIR)
OUT = Path(os.environ['PLAY_STORY_SEED_OUT'])
PASSWORD = 'Replica-Only-PlayStory-1130'
REGIONS = list(settings.MAISON_PUBLICATION_TERRITORIES)
NOW = timezone.now()
SENTENCE_MS = 2000
TAG = uuid.uuid4().hex[:8]

FILM_TEXT = [
    ('heading', 'The lamp at the ferry'),
    ('paragraph', 'The ferry left at dusk. A lamp swung on its mast. The river was wide and slow.'),
    ('paragraph', 'Mira held the rope. Her brother watched the far bank. Neither of them spoke.'),
    ('paragraph', 'Halfway across the wind turned. The lamp flickered twice. Then it held steady.'),
    ('paragraph', 'On the far bank a dog barked. Someone lit a second lamp. The ferry turned toward it.'),
    ('paragraph', 'They reached the jetty in the dark. Mira tied the rope. The river kept moving behind them.'),
]
PASS_TEXT = [
    ('paragraph', 'The lantern keeper climbed the hill at night. He counted every step. The town slept below.'),
    ('paragraph', 'At the top he trimmed the wick. The flame grew tall. Ships far out could see it.'),
]


def run(*args):
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *args], check=True)


def tone(path, seconds, kbps):
    run('-f', 'lavfi', '-i', f'sine=frequency=330:sample_rate=22050:duration={seconds}', '-ac', '1', '-c:a', 'libmp3lame',
        '-b:a', f'{kbps}k', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', str(path))
    return path


def film(path, seconds):
    run('-f', 'lavfi', '-i', f'testsrc=size=320x180:rate=15:duration={seconds}', '-f', 'lavfi', '-i',
        f'sine=frequency=440:sample_rate=22050:duration={seconds}', '-c:v', 'libx264', '-profile:v', 'baseline', '-level', '3.0',
        '-pix_fmt', 'yuv420p', '-b:v', '160k', '-g', '15', '-c:a', 'aac', '-b:a', '32k', '-ac', '1', '-map_metadata', '-1',
        '-fflags', '+bitexact', '-movflags', '+faststart', str(path))
    return path


def clock(ms):
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}'


def store(revision, unit, kind, path_or_bytes, content_type, suffix, **fields):
    raw = path_or_bytes.read_bytes() if isinstance(path_or_bytes, Path) else path_or_bytes
    key = f'revisions/{revision.id}/{kind}/{uuid.uuid4().hex}.{suffix}'
    sha = hashlib.sha256(raw).hexdigest()
    if len(raw) > 4 * 1024 * 1024:
        storage.put_private_file(key, path_or_bytes, content_type, len(raw), sha)
    else:
        storage.put_private(key, raw, content_type)
    return Asset.objects.create(revision=revision, unit=unit, kind=kind, provider='r2', state='ready', storage_key=key,
                                sha256=sha, bytes=len(raw), content_type=content_type, **fields)


def cover(revision, source):
    raw = source.read_bytes()
    key = f'revisions/{revision.id}/{uuid.uuid4()}{source.suffix}'
    target = asset_path(key)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return Asset.objects.create(revision=revision, kind='cover', state='ready', storage_key=key, sha256=digest(raw),
                                bytes=len(raw), content_type='image/jpeg' if source.suffix == '.jpg' else 'image/png')


def rights(revision, grants):
    for fmt, actions in grants:
        for action in actions:
            Rights.objects.create(revision=revision, format=fmt, action=action, territories=REGIONS, starts_at=NOW - timedelta(days=1),
                                  ends_at=NOW + timedelta(days=60), approved=True, test_only=True,
                                  evidence='local replica fixture for Play story browser acceptance (test_only)')


def go_live(edition, revision, evidence, maps):
    revision.content_sha256 = revision_hash(revision)
    revision.validation_evidence = evidence
    revision.save()
    for asset, segments, precision, chapters in maps:
        TimingMap.objects.create(revision=revision, asset=asset, text_sha256=revision.content_sha256, asset_sha256=asset.sha256,
                                 measured=True, precision=precision, segments=segments, chapters=chapters)
    revision.state = 'live'
    revision.published_at = NOW
    revision.save()
    edition.live_revision = revision
    edition.save()


def edition(slug, title, locale, creators, description, policy):
    work = Work.objects.create(slug=f'{slug}-{TAG}', title=title, creators=creators)
    ed = Edition.objects.create(work=work, slug=work.slug, locale=locale)
    rev = Revision.objects.create(edition=ed, title=title, description=description, access_policy=policy,
                                  download_policy={'reader': False, 'audio': False, 'video': False})
    return ed, rev


def sentence_segments(paragraphs):
    segments, at = [], 0
    for p in paragraphs:
        for index, (start, end) in enumerate(split_sentences(p.text)):
            segments.append({'anchor_id': str(p.anchor_id), 'sentence_index': index, 'start_offset_chars': start,
                             'end_offset_chars': end, 'start_ms': at, 'end_ms': at + SENTENCE_MS})
            at += SENTENCE_MS
    return segments, at


from django.db import transaction
out = {'password': PASSWORD, 'regions': REGIONS}
with transaction.atomic(), TemporaryDirectory(prefix='maison-play-story-') as tmp:
    tmp = Path(tmp)

    # ---- বিচারক: Audio only, real cleared narration and public sample, reader free -------------------------------
    source = json.loads((ROOT / 'library/intake/bicharak/source.json').read_text())
    manifest = json.loads((ROOT / 'library/intake/bicharak/manifest.json').read_text())
    bundle = ROOT / 'production/audiovisual/bicharak/maison/bundle'
    timing = json.loads((bundle / 'timing.json').read_text())['units'][0]
    preview_meta = json.loads((ROOT / 'production/audiovisual/bicharak/maison/preview/preview.json').read_text())
    ed, rev = edition('bicharak-replica', manifest['edition']['title'], 'bn', manifest['work']['creators'], manifest['edition']['description'],
                      {'reader': 'free', 'audio': 'free', 'video': 'deny'})
    chapter = source['units'][0]
    unit = Unit.objects.create(revision=rev, ordinal=1, title=chapter['title'], duration_ms=1252560)
    assert len(chapter['paragraphs']) == len(timing['segments'])
    paragraphs = []
    for i, (row, segment) in enumerate(zip(chapter['paragraphs'], timing['segments']), 1):
        assert segment['start_offset_chars'] == 0 and segment['end_offset_chars'] == len(row['text'])
        paragraphs.append(Paragraph.objects.create(unit=unit, ordinal=i, kind=row['kind'], text=row['text'], anchor_id=uuid.UUID(segment['anchor_id'])))
    write_reader_package(unit)
    audio = store(rev, unit, 'audio_chapter', bundle / timing['mp3'], 'audio/mpeg', 'mp3', duration_ms=1252560)
    clip = store(rev, unit, 'preview_audio', ROOT / 'production/audiovisual/bicharak/maison/preview/preview.mp3', 'audio/mpeg', 'mp3',
                 duration_ms=preview_meta['duration_ms'])
    assert audio.sha256 == 'af296d06c86fe2b5f49c2d80447b797af528e860fa1ecc4712d2a60129de77a0' and clip.sha256 == preview_meta['sha256']
    cover(rev, ROOT / 'library/intake/bicharak/front.jpg')
    rev.preview = [paragraph_dto(p) for i, p in enumerate(paragraphs[:3]) if sum(len(q.text) for q in paragraphs[:i + 1]) <= 1200]
    rights(rev, [('reader', ('read', 'preview')), ('audio', ('read', 'preview'))])
    go_live(ed, rev, {'media_assets': {str(audio.id): {'sha256': audio.sha256, 'unit_id': str(unit.id), 'duration_ms': 1252560, 'quality_kbps': 96,
                                                       'prepared': True, 'measurement_evidence': 'bundle timing.json provenance: ffprobe 1252560 ms (owner-cleared narration-film-01-r4)'}},
                      'audio_preview': {'asset_id': str(clip.id), 'unit_id': str(unit.id), 'sha256': clip.sha256, 'duration_ms': clip.duration_ms,
                                        'quality_kbps': 96, 'prepared': True, 'measurement_evidence': preview_meta['measurement_evidence']}},
            [(audio, [{k: s[k] for k in ('anchor_id', 'start_offset_chars', 'end_offset_chars', 'start_ms', 'end_ms')} for s in timing['segments']], 'paragraph', [])])
    seek = next(s for s in timing['segments'] if s['start_ms'] <= 451000 < s['end_ms'])
    out['bicharak'] = {'edition_id': str(ed.id), 'revision_id': str(rev.id), 'unit_id': str(unit.id), 'title': rev.title,
                       'audio_asset_id': str(audio.id), 'preview_asset_id': str(clip.id), 'content_sha256': rev.content_sha256,
                       'seek_ms': 451000, 'seek_anchor_id': seek['anchor_id'], 'seek_paragraph_ordinal': next(p.ordinal for p in paragraphs if str(p.anchor_id) == seek['anchor_id'])}

    # ---- Synthetic film fixture: Both (film with captions + audio at 48 and 96 kbps) -----------------------------
    ed, rev = edition('play-story-film-fixture', 'The Lamp at the Ferry', 'en', ['Maison acceptance fixture'],
                      'An original synthetic story written for the local Play story browser acceptance.',
                      {'reader': 'free', 'audio': 'free', 'video': 'free'})
    unit = Unit.objects.create(revision=rev, ordinal=1, title='The ferry crossing')
    paragraphs = [Paragraph.objects.create(unit=unit, ordinal=i, kind=k, text=t) for i, (k, t) in enumerate(FILM_TEXT, 1)]
    segments, duration = sentence_segments(paragraphs)
    unit.duration_ms = duration
    unit.save()
    write_reader_package(unit)
    seconds = duration // 1000
    renditions = {kbps: store(rev, unit, 'audio_chapter', tone(tmp / f'film-{kbps}.mp3', seconds, kbps), 'audio/mpeg', 'mp3', duration_ms=duration)
                  for kbps in (96, 48)}
    movie = store(rev, unit, 'video', film(tmp / 'film.mp4', seconds), 'video/mp4', 'mp4', duration_ms=duration)
    cues = ['WEBVTT', '']
    by_anchor = {str(p.anchor_id): p.text for p in paragraphs}
    for s in segments:
        cues += [f'{clock(s["start_ms"])} --> {clock(s["end_ms"])}', by_anchor[s['anchor_id']][s['start_offset_chars']:s['end_offset_chars']].strip(), '']
    captions = store(rev, unit, 'video_captions', '\n'.join(cues).encode(), 'text/vtt', 'vtt')
    cover(rev, ROOT / 'static/maison/logo.png')
    rev.preview = [paragraph_dto(p) for p in paragraphs[:2]]
    rights(rev, [('reader', ('read', 'preview')), ('audio', ('read',)), ('video', ('read',))])
    go_live(ed, rev, {'media_assets': {str(a.id): {'sha256': a.sha256, 'unit_id': str(unit.id), 'duration_ms': duration, 'quality_kbps': kbps, 'prepared': True,
                                                   'measurement_evidence': 'synthetic sine tone for local browser acceptance only'}
                                       for kbps, a in renditions.items()}},
            [(renditions[96], segments, 'sentence', []), (renditions[48], segments, 'sentence', []), (movie, segments, 'sentence', [])])
    out['film'] = {'edition_id': str(ed.id), 'revision_id': str(rev.id), 'unit_id': str(unit.id), 'title': rev.title, 'duration_ms': duration,
                   'video_asset_id': str(movie.id), 'captions_asset_id': str(captions.id),
                   'audio_asset_ids': {str(k): str(a.id) for k, a in renditions.items()}, 'sentence_ms': SENTENCE_MS}

    # ---- Pass fixture: Audio only, audio paid ---------------------------------------------------------------------
    ed, rev = edition('play-story-pass-fixture', 'The Lantern Keeper', 'en', ['Maison acceptance fixture'],
                      'An original synthetic story whose narration is part of the Pass (local fixture).',
                      {'reader': 'free', 'audio': 'paid', 'video': 'deny'})
    unit = Unit.objects.create(revision=rev, ordinal=1, title='The hill')
    paragraphs = [Paragraph.objects.create(unit=unit, ordinal=i, kind=k, text=t) for i, (k, t) in enumerate(PASS_TEXT, 1)]
    segments, duration = sentence_segments(paragraphs)
    unit.duration_ms = duration
    unit.save()
    write_reader_package(unit)
    narration = store(rev, unit, 'audio_chapter', tone(tmp / 'pass.mp3', duration // 1000, 96), 'audio/mpeg', 'mp3', duration_ms=duration)
    cover(rev, ROOT / 'static/maison/logo.png')
    rights(rev, [('reader', ('read',)), ('audio', ('read',))])
    go_live(ed, rev, {'media_assets': {str(narration.id): {'sha256': narration.sha256, 'unit_id': str(unit.id), 'duration_ms': duration, 'quality_kbps': 96,
                                                           'prepared': True, 'measurement_evidence': 'synthetic sine tone for local browser acceptance only'}}},
            [(narration, segments, 'sentence', [])])
    out['pass'] = {'edition_id': str(ed.id), 'revision_id': str(rev.id), 'unit_id': str(unit.id), 'title': rev.title}

# ---- Members: verified adults per viewport: the main member, a sign-in journey member and a keyboard/axe member
# (separate members keep each one's reads under the member_read rate policy, 180 a minute) ------------------------
User = get_user_model()
out['members'] = {}
for name in ('desktop', 'phone', 'desktop-journey', 'phone-journey', 'desktop-a11y', 'phone-a11y'):
    user = User.objects.create_user(f'play-{name}-{TAG}@replica.test', PASSWORD, is_verified=True)
    out['members'][name] = user.email
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))
print('PLAY_STORY_SEED ' + json.dumps({k: v for k, v in out.items() if k != 'password'}, ensure_ascii=False))
