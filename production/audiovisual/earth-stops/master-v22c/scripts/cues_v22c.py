"""Shot timing for lane C's second pass: frames and spoken words from the current EDL and timing-v7 (LR-064: no label
before its word).  Maker's code; nothing is accepted here."""
import json
from functools import lru_cache

import look_v22c as L

LEAD = 6


@lru_cache(maxsize=1)
def _edl():
    d = json.loads((L.EARTH / "master-v22/edl/edl-v22-master.json").read_text(encoding="utf-8"))
    return {s["shot"]: s for s in d["shots"]}


def shot_row(n):
    return _edl()[n]


def frames(n):
    return _edl()[n]["frames"]


@lru_cache(maxsize=1)
def _timing():
    return json.loads((L.EARTH / "timing/timing-v7.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def at(n, word, k=1):
    """Frame, local to shot n, at which the k-th `word` of that shot is first spoken."""
    tm = _timing()
    sh = next(x for x in tm["shots"] if x["shot"] == n)
    w, plain = tm["words"], lambda q: q.strip(".,:;?!\"").lower()
    hits = [j for j in range(sh["first_word"] - 1, sh["last_word"]) if plain(w["text"][j]) == plain(word)]
    return round(w["start_s"][hits[k - 1]] * L.FPS) - sh["start_frame"]


def on(n, word, k=1):
    """The frame a label that names `word` may start: 6 frames before the word, never before the shot."""
    return max(0, at(n, word, k) - LEAD)


def onsets(n):
    """`on` for every word of shot n, in order (for a card that carries the narrator's own sentence)."""
    tm = _timing()
    sh = next(x for x in tm["shots"] if x["shot"] == n)
    return [max(0, round(tm["words"]["start_s"][j] * L.FPS) - sh["start_frame"] - LEAD)
            for j in range(sh["first_word"] - 1, sh["last_word"])]


def say(i, n, word, ramp=8, k=1, lead=LEAD):
    """Alpha of a label that names `word`: it starts at most 6 frames before the word is spoken."""
    return L.fr(i, at(n, word, k) - lead, ramp)
