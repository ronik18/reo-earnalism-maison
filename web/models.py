"""What the website itself has to remember."""
from django.db import models


class TrackEmblem(models.Model):
    """The look (motif, accent and bead pattern) given to a track's badge emblem. One row a track, and no two rows
    with the same look: the database, not the code that picks, is what keeps two tracks from sharing one.

    `track_id` is the track's id without a foreign key, so removing a track needs nothing from this table; the row
    of a track that no longer exists is cleared the next time a look is given out (web.emblems)."""
    track_id = models.UUIDField(primary_key=True, editable=False)
    look = models.PositiveSmallIntegerField(unique=True)

    class Meta:
        db_table = "maison_track_emblem"
