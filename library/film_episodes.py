"""A film's episode cue list: numbered 3-5 minute episodes (and optional acts) on the film timeline.

Contract: contracts/film-episodes.schema.json (earnalism.audiovisual-film-episodes.v1) and its cases file, which every
validator, this one included, must match rule for rule. The list is stored by the film importer in the film asset's
`validation_evidence.media_assets[<asset id>]` (keys `acts`, `episodes`, `episodes_sha256`, `sha256`, `duration_ms`);
no model or migration. The story boot passes it to the player unchanged.

  read_film_episodes(raw, unit_id=, mp4_sha256=, duration_ms=)   bounded parse, exact shape, every cross-field rule
  episodes_for(video_asset)                                      the stored list when it still fits the asset, else None
"""
import json
import re

SCHEMA = "earnalism.audiovisual-film-episodes.v1"
MAX_BYTES = 1_048_576
DOC_KEYS = {"schema", "unit_id", "mp4_sha256", "duration_ms", "acts", "episodes"}
ACT_KEYS = {"n", "title", "start_ms"}
EPISODE_KEYS = {"n", "act", "title", "start_ms", "end_ms", "recap"}
RECAP_KEYS = {"start_ms", "end_ms"}
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
HEX64 = re.compile(r"[0-9a-f]{64}")
TITLE = re.compile(r"\S(?:[^\n\r]*\S)?")
EPISODE_MS = (150_000, 360_000)
RECAP_MS = (10_000, 15_000)


class FilmEpisodesError(ValueError):
    """The cue list breaks the contract; `.rule` is the contract code (or E-SHAPE for a structural fault)."""

    def __init__(self, rule, message):
        super().__init__(f"{rule}: {message}")
        self.rule = rule


def _int(value, low):
    return type(value) is int and value >= low


def _shape(message):
    raise FilmEpisodesError("E-SHAPE", message)


def _title(value, where):
    if not isinstance(value, str):
        _shape(f"{where}.title must be a string.")
    return value


def _check_title(value, where):
    if not 1 <= len(value) <= 60 or not TITLE.fullmatch(value):
        raise FilmEpisodesError("E-TITLE", f"{where}.title must be 1-60 code points, trimmed, on one line.")


def read_film_episodes(raw, *, unit_id, mp4_sha256, duration_ms):
    """Parse and check one unit's cue list against the film it is bound to. Returns {"acts", "episodes"}."""
    if not isinstance(raw, (bytes, bytearray)) or not 1 <= len(raw) <= MAX_BYTES:
        _shape(f"film episodes must be 1..{MAX_BYTES} bytes of JSON.")
    try:
        doc = json.loads(raw)
    except (ValueError, UnicodeDecodeError, RecursionError):
        _shape("film episodes are not JSON.")
    if not isinstance(doc, dict) or set(doc) != DOC_KEYS or doc["schema"] != SCHEMA:
        _shape(f'film episodes must be {{"schema": "{SCHEMA}", {", ".join(sorted(DOC_KEYS - {"schema"}))}}}.')
    if not isinstance(doc["unit_id"], str) or not UUID.fullmatch(doc["unit_id"]):
        _shape("unit_id must be a lowercase UUID.")
    if not isinstance(doc["mp4_sha256"], str) or not HEX64.fullmatch(doc["mp4_sha256"]):
        _shape("mp4_sha256 must be 64 lowercase hex characters.")
    if not _int(doc["duration_ms"], 1):
        _shape("duration_ms must be an integer of at least 1.")
    if doc["unit_id"] != str(unit_id):
        _shape("unit_id differs from the film's unit.")
    if doc["mp4_sha256"] != mp4_sha256:
        _shape("mp4_sha256 differs from the film.")
    if doc["duration_ms"] != duration_ms:
        _shape("duration_ms differs from the film's measured duration.")
    acts, episodes = doc["acts"], doc["episodes"]
    if not isinstance(acts, list) or not isinstance(episodes, list) or not episodes:
        _shape("acts must be a list and episodes a non-empty list.")
    for i, act in enumerate(acts):
        if not isinstance(act, dict) or set(act) != ACT_KEYS or not _int(act["n"], 1) or not _int(act["start_ms"], 0):
            _shape(f"acts[{i}] must be {{n, title, start_ms}} with integer numbers.")
        _title(act["title"], f"acts[{i}]")
    for i, ep in enumerate(episodes):
        if (not isinstance(ep, dict) or set(ep) != EPISODE_KEYS or not _int(ep["n"], 1) or not _int(ep["start_ms"], 0)
                or not _int(ep["end_ms"], 1) or not (ep["act"] is None or _int(ep["act"], 1))):
            _shape(f"episodes[{i}] must be {{n, act, title, start_ms, end_ms, recap}} with integer numbers.")
        _title(ep["title"], f"episodes[{i}]")
        recap = ep["recap"]
        if recap is not None and (not isinstance(recap, dict) or set(recap) != RECAP_KEYS
                                  or not _int(recap["start_ms"], 0) or not _int(recap["end_ms"], 1)):
            _shape(f"episodes[{i}].recap must be null or {{start_ms, end_ms}}.")
    for where, rows in (("acts", acts), ("episodes", episodes)):
        for i, row in enumerate(rows):
            _check_title(row["title"], f"{where}[{i}]")
    _numbering(acts, episodes)
    _contiguous(episodes, doc["duration_ms"])
    _length(episodes)
    _acts(acts, episodes)
    _recaps(episodes)
    return {"acts": acts, "episodes": episodes}


def _numbering(acts, episodes):
    if any(a["n"] != i + 1 for i, a in enumerate(acts)) or any(e["n"] != i + 1 for i, e in enumerate(episodes)):
        raise FilmEpisodesError("E-NUMBERING", "episode and act numbers must run 1..N in order.")
    for e in episodes:
        if (e["act"] is not None) != bool(acts) or (acts and not 1 <= e["act"] <= len(acts)):
            raise FilmEpisodesError("E-NUMBERING", f"episode {e['n']} names an act that does not exist.")


def _contiguous(episodes, duration_ms):
    if (episodes[0]["start_ms"] != 0 or episodes[-1]["end_ms"] != duration_ms
            or any(a["end_ms"] != b["start_ms"] for a, b in zip(episodes, episodes[1:]))):
        raise FilmEpisodesError("E-CONTIGUOUS", "episodes must cover 0..duration_ms with no gap or overlap.")


def _length(episodes):
    for e in episodes:
        if not EPISODE_MS[0] <= e["end_ms"] - e["start_ms"] <= EPISODE_MS[1]:
            raise FilmEpisodesError("E-LENGTH", f"episode {e['n']} must last 150-360 seconds.")


def _acts(acts, episodes):
    if not acts:
        return
    starts = [a["start_ms"] for a in acts]
    if starts[0] != 0 or any(a >= b for a, b in zip(starts, starts[1:])):
        raise FilmEpisodesError("E-ACTS", "acts must start at 0 and strictly increase.")
    for s in starts:
        host = next((e for e in episodes if e["start_ms"] <= s < e["end_ms"]), None)
        if host is None:
            raise FilmEpisodesError("E-ACTS", "an act starts outside the film.")
    for e in episodes:
        inside = [s for s in starts if e["start_ms"] < s < e["end_ms"]]
        if len(inside) > 1:
            raise FilmEpisodesError("E-ACTS", f"episode {e['n']} crosses more than one act heading.")


def _recaps(episodes):
    for e in episodes:
        recap = e["recap"]
        if recap is None:
            continue
        if e["n"] == 1 or not RECAP_MS[0] <= recap["end_ms"] - recap["start_ms"] <= RECAP_MS[1] or not any(
                p["end_ms"] <= e["start_ms"] and p["start_ms"] <= recap["start_ms"] and recap["end_ms"] <= p["end_ms"]
                for p in episodes[:e["n"] - 1]):
            raise FilmEpisodesError("E-RECAP", f"episode {e['n']} recap must be 10-15 s inside an earlier episode.")


def episodes_for(video_asset):
    """The cue list stored on this film asset, only while it still fits the asset; otherwise None. Never raises."""
    try:
        if video_asset.kind != "video" or not video_asset.unit_id or not video_asset.duration_ms:
            return None
        evidence = video_asset.revision.validation_evidence
        entry = evidence.get("media_assets", {}).get(str(video_asset.id)) if isinstance(evidence, dict) else None
        if (not isinstance(entry, dict) or entry.get("sha256") != video_asset.sha256
                or entry.get("duration_ms") != video_asset.duration_ms):
            return None
        acts, episodes = entry.get("acts"), entry.get("episodes")
        if not isinstance(acts, list) or not isinstance(episodes, list):
            return None
        doc = {"schema": SCHEMA, "unit_id": str(video_asset.unit_id), "mp4_sha256": video_asset.sha256,
               "duration_ms": video_asset.duration_ms, "acts": acts, "episodes": episodes}
        return read_film_episodes(json.dumps(doc).encode("utf-8"), unit_id=str(video_asset.unit_id),
                                  mp4_sha256=video_asset.sha256, duration_ms=video_asset.duration_ms)
    except Exception:
        return None
