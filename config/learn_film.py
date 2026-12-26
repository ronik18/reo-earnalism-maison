"""The film on the Learn page (contracts/learn-film.json), importable before Django settings."""
import re

from django.core.exceptions import ImproperlyConfigured

WORDS = ('title', 'language', 'summary', 'disclosure', 'poster', 'poster_alt')


def validate_learn_film(row):
    """The film to show, or None while no video is set. Only a bare video id is taken: it goes into a frame's address."""
    video = row.get('youtube_video_id')
    if video is None or video == '':
        return None
    if not isinstance(video, str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}', video):
        raise ImproperlyConfigured('contracts/learn-film.json: youtube_video_id is the 11-character video id, not an address')
    missing = [key for key in WORDS if not isinstance(row.get(key), str) or not row[key].strip()]
    minutes = row.get('duration_minutes')
    if not isinstance(minutes, int) or minutes < 1:
        missing.append('duration_minutes')
    if missing:
        raise ImproperlyConfigured('contracts/learn-film.json needs ' + ', '.join(missing))
    return dict(row)
