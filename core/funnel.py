"""First-party funnel counting: daily aggregate counters, no personal data (docs/superpowers/specs/2026-11-29-first-party-funnel-analytics-design.md)."""
import logging
import re
import uuid
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.db import connection, transaction

from .api import DomainError

logger = logging.getLogger(__name__)

CLIENT_EVENTS = frozenset({
    'title_viewed', 'preview_started', 'chapter_started', 'preview_finished', 'chapter_finished',
    'format_switched', 'play_mode_changed',
})
PASS_EVENTS = frozenset({'pass_prompt_shown', 'pass_prompt_answered'})
EVENTS = CLIENT_EVENTS | PASS_EVENTS | {'auth_completed'}
MAX_EVENTS = 20
# event -> allowed formats ('' means none). Every client event requires a title.
_FORMATS = {
    'title_viewed': {''},
    'preview_started': {'read', 'listen'},
    'chapter_started': {'read'},
    'preview_finished': {'read'},
    'chapter_finished': {'read'},
    'format_switched': {'listen', 'watch'},
    'play_mode_changed': {'listen', 'watch'},
}


@dataclass(frozen=True)
class FunnelEvent:
    event: str
    title: uuid.UUID | None
    format: str


def _bad(message):
    return DomainError('validation_error', message, 422)


def _title(value):
    if not isinstance(value, str):
        raise _bad('title must be a UUID string')
    try:
        parsed = uuid.UUID(value)
    except ValueError:
        raise _bad('title must be a UUID string') from None
    if parsed.version != 4 or str(parsed) != value:
        raise _bad('title must be a UUID version 4')
    return parsed


def validate_batch(data: object) -> list[FunnelEvent]:
    if not isinstance(data, dict) or set(data) != {'events'}:
        raise _bad('body must be {"events": [...]}')
    rows = data['events']
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_EVENTS:
        raise _bad(f'events must hold 1 to {MAX_EVENTS} items')
    events = []
    for row in rows:
        if not isinstance(row, dict) or not set(row) <= {'event', 'title', 'format'}:
            raise _bad('an event may only carry event, title and format')
        name = row.get('event')
        if name in PASS_EVENTS:
            if set(row) != {'event', 'format'} or row['format'] != 'listen':
                raise _bad(f'{name} takes only format listen')
            events.append(FunnelEvent(name, None, 'listen'))
            continue
        if name not in CLIENT_EVENTS:
            raise _bad('unknown event')
        if 'title' not in row:
            raise _bad(f'{name} needs a title')
        fmt = row.get('format', '')
        if fmt not in _FORMATS[name]:
            raise _bad(f'{name} does not accept that format')
        events.append(FunnelEvent(name, _title(row['title']), fmt))
    return events


def record(events: Iterable[FunnelEvent], *, region: str, day: date) -> int:
    """Add the events to today's counters in one upsert per distinct key; returns rows touched."""
    totals = Counter((e.event, e.title, e.format) for e in events)
    if not totals:
        return 0
    # A fixed key order keeps two concurrent multi-row upserts from locking rows in opposite orders (deadlock).
    rows = [(day, event, title, fmt, region, n) for (event, title, fmt), n in sorted(totals.items(), key=lambda kv: (kv[0][0], str(kv[0][1]), kv[0][2]))]
    sql = ('INSERT INTO maison_funnel_daily_count (day, event, title, format, region, count) VALUES '
           + ', '.join(['(%s, %s, %s, %s, %s, %s)'] * len(rows))
           + ' ON CONFLICT ON CONSTRAINT maison_funnel_daily_uq DO UPDATE SET count = maison_funnel_daily_count.count + EXCLUDED.count')
    with connection.cursor() as cursor:
        cursor.execute(sql, [value for row in rows for value in row])
    return len(rows)


def same_origin(request) -> bool:
    """A browser beacon from this site. Needs Origin to match the (validated) request host or the canonical public
    URL, or, with no Origin, Sec-Fetch-Site same-origin. Whenever the browser sends Sec-Fetch-Site it must say
    same-origin: browsers set it themselves and page scripts cannot, so a sibling or foreign page is refused even if
    its Origin value were to match. A non-browser client can send any headers; the per-client rate limit is what
    bounds counting from those, not this check."""
    fetch_site = request.headers.get('Sec-Fetch-Site')
    if fetch_site is not None and fetch_site != 'same-origin':
        return False
    origin = request.headers.get('Origin')
    if origin:
        return origin == f'{request.scheme}://{request.get_host()}' or origin == getattr(settings, 'PUBLIC_BASE_URL', None)
    return fetch_site == 'same-origin'


def region_for(request) -> str:
    """Counting region: the trusted territory when it is a served one, otherwise ZZ."""
    territory = getattr(request, 'territory', 'ZZ')
    return territory if territory in settings.MAISON_SERVICE_TERRITORIES else 'ZZ'


def may_count(request, region: str) -> bool:
    """False when the browser signals GPC or DNT, or the region's counting is paused."""
    if request.headers.get('Sec-GPC') == '1' or request.headers.get('DNT') == '1':
        return False
    return region not in settings.MAISON_FUNNEL_PAUSED_TERRITORIES


def published_titles(events):
    """Keep only events whose edition is live; counters never hold a draft or unknown title."""
    from library.models import Edition
    ids = {e.title for e in events if e.title is not None}
    live = set(Edition.objects.filter(pk__in=ids, live_revision__isnull=False).values_list('pk', flat=True))
    return [e for e in events if e.title is None or e.title in live]


_PATH = re.compile(r'^/(?:en|bn)/(titles|read|listen|play)/([0-9a-fA-F-]{36})(?:/|$)')


def attribution_from_path(path):
    """(title uuid | None, format) from a safe return path. /play/ is listen unless ?mode=film."""
    match = _PATH.match(path or '')
    if not match:
        return None, ''
    try:
        title = uuid.UUID(match[2])
    except ValueError:
        return None, ''
    kind = match[1]
    if kind == 'titles':
        return title, ''
    if kind == 'play':
        query = parse_qs(urlsplit(path).query)
        return title, 'watch' if query.get('mode') == ['film'] else 'listen'
    return title, kind


def count_auth_completed(request, user=None) -> None:
    """Count one sign-in, attributed to the page the member came from. Never raises."""
    try:
        region = region_for(request)
        if not may_count(request, region):
            return
        from .api import DomainError as _Err
        from accounts.services import safe_return_path
        try:
            path = safe_return_path(request.POST.get('return_to'))
        except _Err:
            path = ''
        title, fmt = attribution_from_path(path)
        event = FunnelEvent('auth_completed', title, fmt)
        if title is not None and not published_titles([event]):
            event = FunnelEvent('auth_completed', None, '')
        with transaction.atomic():  # a savepoint: a failed upsert must not poison the sign-in transaction
            record([event], region=region, day=date.today())
    except Exception:  # a counter must never block sign-in
        logger.warning('funnel auth_completed not counted', exc_info=True)
