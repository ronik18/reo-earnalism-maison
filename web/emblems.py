"""One look for each track's badge emblem.

A look is a motif, an accent and a bead pattern (web.badge). The id alone picks one of 165, so two tracks could
draw the same medallion. Here every track is given a look of its own the first time its emblem is drawn, and keeps
it: the choice is stored (web.models.TrackEmblem) under a unique constraint. The look is chosen to resemble the
tracks already there as little as possible: a motif used least so far, in the accent furthest from those the
motif already has. So the first eleven tracks all get different motifs, a motif that returns comes in a clearly
different colour (the first thirty-three tracks), and the first fifty-five have different motif-and-accent pairs.

When no look can be stored (all 165 are taken, or the database refuses) the emblem falls back to the look the id
picks. Its engraved edge still tells it apart from every other track.
"""
import logging
import math

from django.db import DatabaseError, IntegrityError, transaction

from . import badge

logger = logging.getLogger(__name__)


def look_order(track_id):
    """Every look once, starting with the one the id picks and going on in a stride of the id's own."""
    total = badge.looks()
    step = 1 + int.from_bytes(badge._seed(track_id)[12:16], "big") % (total - 1)
    while math.gcd(step, total) != 1:
        step += 1
    start = badge.natural_look(track_id)
    return [(start + i * step) % total for i in range(total)]


def _apart(accent, others):
    """How far an accent is from the nearest of `others` (distance between the two colours; 999 from none)."""
    def rgb(colour):
        return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return min((round(math.dist(rgb(badge.ACCENTS[accent]), rgb(badge.ACCENTS[other]))) for other in others), default=999)


def choose_look(track_id, taken):
    """The free look least like those taken: a motif the fewest tracks have, in an accent the fewest of them
    have and furthest from the accents they do have, then the earliest in the id's own order. None when every
    look is taken."""
    taken = set(taken)
    accents = {}
    for look in taken:
        motif, accent, _ = badge.look_parts(look)
        accents.setdefault(motif, []).append(accent)
    best = None
    for position, look in enumerate(look_order(track_id)):
        if look in taken:
            continue
        motif, accent, _ = badge.look_parts(look)
        used = accents.get(motif, [])
        score = (len(used), used.count(accent), -_apart(accent, used), position)
        if best is None or score < best[0]:
            best = (score, look)
    return best and best[1]


def track_look(track_id):
    """The look stored for a track, giving it one on first use. None when there is none to give or it cannot be
    stored; the caller then draws the look the id picks."""
    from learning.models import Track
    from .models import TrackEmblem
    try:
        for _ in range(8):
            with transaction.atomic():
                stored = TrackEmblem.objects.filter(track_id=track_id).values_list("look", flat=True).first()
                if stored is not None:
                    return stored
                if not Track.objects.filter(pk=track_id).exists():
                    return None
                TrackEmblem.objects.exclude(track_id__in=Track.objects.values("pk")).delete()
                look = choose_look(track_id, TrackEmblem.objects.values_list("look", flat=True))
                if look is None:
                    logger.warning("every badge emblem look is taken: track %s draws the look its id picks", track_id)
                    return None
                try:
                    with transaction.atomic():
                        TrackEmblem.objects.create(track_id=track_id, look=look)
                except IntegrityError:
                    continue  # another request stored this track, or took this look, first: read again
                return look
    except DatabaseError as error:
        logger.warning("badge emblem look unavailable for track %s: %s", track_id, str(error).strip().splitlines()[0:1])
    return None
