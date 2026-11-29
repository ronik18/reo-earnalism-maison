"""Earnalism Voice units: TTS units with pauses, and (opt-in) the storyteller style.

Default style (style=None): one unit per sentence, the preset description byte-for-byte, fixed
400/800/1200 ms pauses. Every job built before 2026-11-24 used it and keeps it.

Storyteller style (owner 2026-11-24, "the voiceover seems mechanical"), each part opt-in:
  group  -- consecutive short sentences of one paragraph and one speaker turn become one unit
            (<= MAX_GROUP_WORDS words, <= MAX_GROUP_SECONDS estimated), so Parler carries one
            intonation contour across them instead of resetting at every full stop. Never across
            paragraphs, headings, reel lines or a turn between narration and quoted speech, and a
            sentence is never split. The unit texts joined by one space are exactly the source.
  pauses -- punctuation- and turn-aware pauses after paragraph units (question/exclamation,
            ellipsis/dash, dialogue turn, paragraph, scene end). Reel lines keep 400 ms.
  direct -- each unit's description is the preset plus "<Speaker> speaks in a <emotion> tone."
            (Indic Parler-TTS emotion words), then one optional clause of <= 12 words. Default
            emotion: Conversation for quoted speech, Narration otherwise; a directions map
            {unit_key: {"emotion", "clause"}} written from the context map overrides it.

Continuous-take style (owner 2026-11-24, ElevenLabs narration; eav.take, `import-take`):
  continuous -- one Eleven v3 take per scene (per reel) sliced at its own silences, so every
            sentence unit already carries its natural pause. The units are the default sentence
            units (never grouped); no pause is added inside a scene or between reel lines, and
            only TAKE_SCENE_PAUSE_MS after a film scene's last unit. Excludes the other modes.

Parler length limit (main, Bengali casting): outside the continuous-take style every sentence longer than
MAX_UNIT_CHARS is split at clause punctuation (split_unit) into parts that pause CLAUSE_PAUSE_MS; the
storyteller grouping only ever groups whole sentences, never the parts of a split one.
"""
from .text import estimate_seconds, sentences, words

SENTENCE_PAUSE_MS = 400
PARAGRAPH_PAUSE_MS = 800
HEADING_PAUSE_MS = 1200
REEL_LINE_PAUSE_MS = 400  # Squint pacing between reel lines (block kind "line")
MAX_CLAUSE_WORDS = 12
CLAUSE_PAUSE_MS = 150  # after a part of a sentence split to fit MAX_UNIT_CHARS
# Indic Parler-TTS stops at a hard ~30 s per generate(); at the measured ~11 characters/second
# 200 characters is about 18 s, well under the cap (applies to every language).
MAX_UNIT_CHARS = 200
CLAUSE_MARKS = ";:,—–।॥"
_CLOSERS = "\"'”’)]»"
_RUN = CLAUSE_MARKS + _CLOSERS  # a clause split falls after the whole punctuation run, e.g. ";—"


def _has_word(s: str) -> bool:
    return any(c.isalnum() for c in s)


def _clause_points(text: str) -> list:
    """(end of left part, start of right part) after each clause-punctuation run, whether or not
    a space follows it (",আর", "গেল;—এখানে"); never between digits (1,000 or 10:30)."""
    points, i = [], 0
    while i < len(text):
        if text[i] not in CLAUSE_MARKS:
            i += 1
            continue
        j = i
        while j < len(text) and text[j] in _RUN:
            j += 1
        k = j
        while k < len(text) and text[k].isspace():
            k += 1
        digits = k == j and i > 0 and j < len(text) and text[i - 1].isdigit() and text[j].isdigit()
        if not digits and _has_word(text[:j]) and _has_word(text[k:]):
            points.append((j, k))
        i = j
    return points


def _space_points(text: str) -> list:
    """(end of left part, start of right part) at each whitespace run between words."""
    points, i = [], 0
    while i < len(text):
        if not text[i].isspace():
            i += 1
            continue
        k = i
        while k < len(text) and text[k].isspace():
            k += 1
        if _has_word(text[:i]) and _has_word(text[k:]):
            points.append((i, k))
        i = k
    return points


def split_unit(text: str, limit: int = MAX_UNIT_CHARS) -> list:
    """Split a sentence into [(part, separator after it)] with every part at most `limit` characters.

    Clause punctuation only, while the text has any: the point closest to the middle that leaves
    both pieces within the limit, else the one closest to the middle, recursing on each piece.
    Whitespace (closest to the middle, likewise) only for a piece with no clause mark at all;
    never inside a word. Parts keep their exact characters: "".join(part + separator) is `text`
    byte for byte (the separator is "" after punctuation with no space, and for the last part).
    """
    if len(text) <= limit:
        return [(text, "")] if text else []
    points = _clause_points(text) or _space_points(text)
    if not points:
        raise ValueError(f"a {len(text)}-character run has no space or clause mark to split at; it "
                         f"cannot fit the {limit}-character voice-unit limit: {text[:40]!r}...")
    middle = len(text) / 2
    fits = [p for p in points if p[0] <= limit and len(text) - p[1] <= limit]
    j, k = min(fits or points, key=lambda p: abs(p[0] - middle))
    left, right = split_unit(text[:j], limit), split_unit(text[k:], limit)
    return left[:-1] + [(left[-1][0], text[j:k])] + right


def block_parts(text: str, language: str = "en") -> list:
    """[(unit text, ends its sentence, joiner)] for one block, in order; "".join(text + joiner)
    is the block's whitespace-normalised text (sentences are joined by one space)."""
    out = []
    sents = sentences(text, language)
    for n, s in enumerate(sents):
        parts = split_unit(s)
        for k, (p, sep) in enumerate(parts):
            last = k == len(parts) - 1
            out.append((p, last, (" " if n < len(sents) - 1 else "") if last else sep))
    return out


# Storyteller style
STYLE_KEYS = ("group", "pauses", "direct", "continuous")
EXPRESSIVE = {"group": True, "pauses": True, "direct": True}
CONTINUOUS = {"continuous": True}
TAKE_SCENE_PAUSE_MS = 1200  # between two scene takes of a film (continuous style)
MAX_GROUP_WORDS = 28
MAX_GROUP_SECONDS = 18.0
GROUP_WPM = 100  # conservative speaking rate for the length cap (Bengali words are long)
QUESTION_PAUSE_MS = 550      # after ? or !
DIALOGUE_TURN_PAUSE_MS = 600  # between narration and quoted speech, or two speeches
SUSPENSE_PAUSE_MS = 700      # after an ellipsis or a dash: the held breath
SCENE_PAUSE_MS = 1500        # after the last unit of a scene
# Emotion words Indic Parler-TTS was trained with (model card ai4bharat/indic-parler-tts).
EMOTIONS = ("Command", "Anger", "Narration", "Conversation", "Disgust", "Fear", "Happy",
            "Neutral", "News", "Sad", "Surprise")
DIRECTION_KEYS = ("emotion", "clause")

_OPEN_Q = ("“", '"', "«", "‘")
_CLOSE_Q = ("”", '"', "»", "’")
_DOUBLE_Q = ("“", "”", '"', "«", "»")
_TRAIL = "”’\"')» "


def _style(style) -> dict:
    if not style:
        return {}
    if not isinstance(style, dict):
        raise ValueError("voice style must be an object")
    unknown = sorted(set(style) - set(STYLE_KEYS))
    if unknown:
        raise ValueError(f"unknown voice style key(s): {', '.join(unknown)}")
    if any(not isinstance(v, bool) for v in style.values()):
        raise ValueError("voice style values must be true or false")
    on = {k: v for k, v in style.items() if v}
    if on.get("continuous") and len(on) > 1:
        raise ValueError("the continuous-take style (imported ElevenLabs takes) excludes group, "
                         "pauses and direct")
    return on


def _dialogue(text: str) -> bool:
    return any(q in text for q in _DOUBLE_Q) or text.startswith("‘")


def _turn_break(prev: str, cur: str) -> bool:
    """A change of speaker turn between two adjacent sentences of one paragraph."""
    if _dialogue(prev) != _dialogue(cur):
        return True
    return prev.rstrip().endswith(_CLOSE_Q) or cur.lstrip().startswith(_OPEN_Q)


def _fits(texts: list, language: str) -> bool:
    joined = " ".join(texts)
    return (words(joined) <= MAX_GROUP_WORDS
            and estimate_seconds(joined, language, GROUP_WPM) <= MAX_GROUP_SECONDS)


def _groups(parts: list, language: str, group: bool) -> list:
    """[(texts, sentence_end)] from parts [(text, sentence_end)]: with `group`, consecutive whole sentences
    (never the parts of a split one) become one unit while they fit."""
    if not group:
        return [([p], end) for p, end in parts]
    out, whole = [], []
    for i, (p, end) in enumerate(parts):
        whole_here = end and (i == 0 or parts[i - 1][1])
        if (out and whole_here and whole[-1] and not _turn_break(out[-1][0][-1], p)
                and _fits(out[-1][0] + [p], language)):
            out[-1][0].append(p)
        else:
            out.append(([p], end))
            whole.append(whole_here)
    return out


def _ending(text: str) -> str:
    return text.rstrip(_TRAIL)


def _segments(scene: dict, language: str, style: dict) -> list:
    """[(block, text, pause_after_ms)] for every unit of the scene, in order."""
    return [s[:3] for s in _segments_full(scene, language, style)]


def _segments_full(scene: dict, language: str, style: dict) -> list:
    """[(block, text, pause_after_ms, boundary)] for every unit of the scene, in order; boundary is what ends
    the unit: "clause", "sentence", "heading", "line" or "paragraph" (see unit_boundaries)."""
    blocks = scene.get("blocks")
    if not blocks:
        blocks = [{"kind": "paragraph", "text": t} for t in scene["text"].split("\n\n")]
    segs = []
    for block in blocks:
        kind = block.get("kind")
        if style.get("continuous"):   # an imported take: whole sentences, never split
            parts = [(s, True) for s in sentences(block["text"], language)]
        else:
            parts = [(p, end) for p, end, _ in block_parts(block["text"], language)]
        groups = _groups(parts, language, style.get("group") and kind == "paragraph")
        for i, (g, sentence_end) in enumerate(groups):
            text = " ".join(g)
            last = i == len(groups) - 1
            if not sentence_end:
                pause, boundary = CLAUSE_PAUSE_MS, "clause"
            elif not last:
                pause, boundary = SENTENCE_PAUSE_MS, "sentence"
            elif kind == "heading":
                pause, boundary = HEADING_PAUSE_MS, "heading"
            elif kind == "line":
                pause, boundary = REEL_LINE_PAUSE_MS, "line"
            else:
                pause, boundary = PARAGRAPH_PAUSE_MS, "paragraph"
            if style.get("pauses") and kind == "paragraph" and sentence_end:
                end = _ending(text)
                if end.endswith(("?", "!")):
                    pause = max(pause, QUESTION_PAUSE_MS)
                if end.endswith(("...", "…", "—", "–", "-")):
                    pause = max(pause, SUSPENSE_PAUSE_MS)
                if not last and _turn_break(g[-1], groups[i + 1][0][0]):
                    pause = max(pause, DIALOGUE_TURN_PAUSE_MS)
            segs.append((block, text, pause, boundary))
    if style.get("continuous"):  # the take holds its own pauses; only a film scene end is added
        return [(block, text, TAKE_SCENE_PAUSE_MS if i == len(segs) - 1 and block.get("kind") != "line"
                 else 0, b) for i, (block, text, _, b) in enumerate(segs)]
    if style.get("pauses") and segs and segs[-1][0].get("kind") == "paragraph":
        block, text, pause, b = segs[-1]
        segs[-1] = (block, text, max(pause, SCENE_PAUSE_MS), b)
    return segs


def _check_clause(clause, where="clause"):
    if not isinstance(clause, str) or not clause.strip():
        raise ValueError(f"{where} must be non-empty text")
    if words(clause) > MAX_CLAUSE_WORDS:
        raise ValueError(f"{where} longer than {MAX_CLAUSE_WORDS} words")


def _emotion(value) -> str:
    match = next((e for e in EMOTIONS if isinstance(value, str) and value.strip().lower() == e.lower()),
                 None)
    if match is None:
        raise ValueError(f"emotion {value!r} is not one of the model's emotion words: "
                         + ", ".join(EMOTIONS))
    return match


def validate_directions(directions, units: list) -> None:
    """Refuse unknown unit keys, unknown emotions, clauses over 12 words and any other field."""
    if not isinstance(directions, dict):
        raise ValueError("directions must be an object {unit_key: {emotion, clause}}")
    known = {u["unit_key"] for u in units}
    for key, d in directions.items():
        if key not in known:
            raise ValueError(f"direction for unknown unit {key!r} (list this job's units first)")
        if not isinstance(d, dict) or "emotion" not in d:
            raise ValueError(f"direction {key!r} needs an emotion")
        extra = sorted(set(d) - set(DIRECTION_KEYS))
        if extra:
            raise ValueError(f"direction {key!r} has unsupported field(s) {', '.join(extra)}; Parler "
                             "takes an emotion word and one short clause only")
        _emotion(d["emotion"])
        if "clause" in d:
            _check_clause(d["clause"], f"direction {key!r} clause")


def speaker_name(preset: dict) -> str:
    name = preset.get("speaker")
    if name:
        return name
    first = (preset.get("description") or "").split()
    return first[0].rstrip(",.'’s") if first else "The narrator"


def voice_units(scene: dict, preset: dict, clause=None, language: str = "en", style=None,
                directions=None) -> list:
    style = _style(style)
    description = preset["description"]
    if clause:
        _check_clause(clause)
    if directions is not None and not style.get("direct"):
        raise ValueError("directions need the direction mode (--expressive)")
    directions = directions or {}

    units = []
    for block, text, pause in _segments(scene, language, style):
        key = f"{scene['scene_id']}-{len(units) + 1:03d}"
        if style.get("direct"):
            d = directions.get(key) or {}
            emotion = _emotion(d["emotion"]) if d else (
                "Conversation" if _dialogue(text) else "Narration")
            desc = f"{description} {speaker_name(preset)} speaks in a {emotion.lower()} tone."
            extra = d.get("clause") or clause
            if extra:
                _check_clause(extra)
                desc += " " + extra
        else:
            desc = description + " " + clause if clause else description
        units.append({"unit_key": key, "text": text, "description": desc, "pause_after_ms": pause})
    return units


def unit_anchors(scene: dict, language: str = "en", style=None) -> list:
    """The anchor_id of the block each unit comes from (units never cross blocks)."""
    return [block.get("anchor_id") for block, _, _ in _segments(scene, language, _style(style))]


AUDITION_PASSAGES = ("narration", "dialogue", "emotional")
MAX_AUDITION_WORDS = 80


def audition_units(passages: dict, variants: list, language: str, directions=None) -> list:
    """The same passages in every variant: unit_key = <variant>__<passage>-NNN.

    variants: [(name, preset, style)]; a variant with style None renders as production does today
    (the control). Directions are keyed by the passage unit key (e.g. emotional-001) and apply to
    every variant in the direction mode."""
    if not isinstance(passages, dict) or sorted(passages) != sorted(AUDITION_PASSAGES):
        raise ValueError("an audition needs exactly the passages " + ", ".join(AUDITION_PASSAGES))
    for key, text in passages.items():
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"audition passage {key!r} is empty")
        if words(text) > MAX_AUDITION_WORDS:
            raise ValueError(f"audition passage {key!r} is over {MAX_AUDITION_WORDS} words; keep it short")
    names = [n for n, _, _ in variants]
    if len(set(names)) != len(names) or any("__" in n for n in names):
        raise ValueError("audition variant names must be unique and contain no '__'")
    scenes = [{"scene_id": key, "text": passages[key]} for key in AUDITION_PASSAGES]
    if directions:
        validate_directions(directions, [u for sc in scenes for u in
                                         voice_units(sc, {"description": ""}, None, language, EXPRESSIVE)])
    units = []
    for name, preset, style in variants:
        for sc in scenes:
            direct = _style(style).get("direct")
            for u in voice_units(sc, preset, None, language, style,
                                 directions if direct and directions else None):
                units.append(dict(u, unit_key=f"{name}__{u['unit_key']}"))
    return units


def unit_boundaries(scene: dict, language: str = "en", style=None) -> list:
    """What ends each voice unit of the scene, in voice_units order (the same rules that choose
    its pause_after_ms): "clause" (a part of a split sentence), "sentence" (a sentence inside its
    block), "heading", "line" (a reel line) or "paragraph" (the end of any other block). The
    expressive layer (eav.expressive) reads it; voice_units itself is unchanged."""
    return [s[3] for s in _segments_full(scene, language, _style(style))]
