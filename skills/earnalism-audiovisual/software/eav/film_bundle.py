"""Maison film bundle: the faststart H.264/AAC MP4, its WebVTT captions and a hashed manifest.

Pure checks and file writing only; the record/QC gate lives in cli.cmd_bundle_film.
"""
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path

from .record import sha256_file

SCHEMA = "earnalism.audiovisual-film-bundle.v1"
MAX_BYTES = 1_073_741_824  # 1 GiB
_TIME = re.compile(r"(\d{2}:\d{2}:\d{2}),(\d{3})")


def srt_to_vtt(text: str) -> str:
    """WEBVTT header, comma milliseconds become dots; cue order and text are unchanged."""
    if not text.strip():
        raise ValueError("the subtitle file is empty")
    body = _TIME.sub(r"\1.\2", text.replace("\r\n", "\n").lstrip("﻿"))
    return "WEBVTT\n\n" + body.strip("\n") + "\n"


def is_faststart(path) -> bool:
    """True when the top-level moov box precedes mdat. Reads box headers only."""
    with open(path, "rb") as f:
        size = Path(path).stat().st_size
        pos = 0
        while pos + 8 <= size:
            f.seek(pos)
            head = f.read(8)
            length, kind = struct.unpack(">I4s", head)
            if length == 1:
                length = struct.unpack(">Q", f.read(8))[0]
            elif length == 0:
                length = size - pos
            if kind == b"moov":
                return True
            if kind == b"mdat":
                return False
            if length < 8:
                return False
            pos += length
    return False


def probe(path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                          "-of", "json", str(path)], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


SOFT_CAPTION_CODECS = ("mov_text",)   # film --shots muxes its captions as a soft track; the bundle ships film.vtt


def soft_caption_only(info: dict) -> bool:
    """True when the streams beyond the video and audio are soft caption tracks the bundle leaves out."""
    extra = [s for s in info.get("streams", []) if s.get("codec_type") not in ("video", "audio")]
    return bool(extra) and all(s.get("codec_type") == "subtitle" and s.get("codec_name") in SOFT_CAPTION_CODECS
                               for s in extra)


def check_streams(info: dict) -> None:
    kinds = [(s.get("codec_type"), s.get("codec_name")) for s in info.get("streams", [])]
    if sorted(kinds) != [("audio", "aac"), ("video", "h264")]:
        raise ValueError("the film must be a single H.264 video stream plus a single AAC audio "
                         f"stream; found {kinds}")


def _episodes_doc(episodes_path: Path, unit_id: str, mp4_sha: str, duration_ms: int) -> dict:
    """The film's cue list, checked against the contract and against THIS film; ValueError says what is wrong.
    A list written before the unit was known (the nil UUID) is bound to `unit_id`; another unit's is refused."""
    from . import episodes
    try:
        doc = json.loads(Path(episodes_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"film.episodes.json cannot be read: {e}") from None
    codes = episodes.validate(doc)
    if codes:
        raise ValueError(f"film.episodes.json breaks the episodes contract ({', '.join(codes)}); "
                         "rerun eav film --shots and fix what the contract names")
    if doc["mp4_sha256"] != mp4_sha:
        raise ValueError("film.episodes.json was measured on a different film (its mp4_sha256 is not this MP4's "
                         "sha256); rerun eav film --shots")
    if doc["duration_ms"] != duration_ms or doc["episodes"][-1]["end_ms"] != duration_ms:
        raise ValueError(f"the last episode ends at {doc['episodes'][-1]['end_ms']} ms (document duration "
                         f"{doc['duration_ms']} ms) but the film's duration is {duration_ms} ms; rerun eav film --shots")
    if doc["unit_id"] not in (unit_id, episodes.NIL_UNIT):
        raise ValueError(f"film.episodes.json belongs to unit {doc['unit_id']}, not {unit_id}")
    bad = episodes.placeholder_titles(doc)
    if bad:
        raise ValueError("episode " + ", ".join(map(str, bad)) + " still has the placeholder name: write the "
                         "owner-approved phrases (the book's own words, 60 characters at most) in "
                         "film/film-NN/episode-names.json as {\"1\": \"<phrase>\", ...} and rerun eav film --shots")
    return {**doc, "unit_id": unit_id}


AI_TRANSLATION_LABEL = "AI translation"   # the contract's exact string (R10, applied by root)
_LANGUAGE = re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})*")


def _label_keys(label, language) -> dict:
    """The unit's optional both-or-neither {language, ai_translation_label}; ValueError for anything the importer refuses."""
    if label is None and language is None:
        return {}
    if label != AI_TRANSLATION_LABEL:
        raise ValueError(f"the film's label must be exactly {AI_TRANSLATION_LABEL!r}, not {label!r}")
    if not isinstance(language, str) or not _LANGUAGE.fullmatch(language):
        raise ValueError(f"a labelled film names its language as a code such as 'bn', not {language!r}")
    return {"language": language, "ai_translation_label": label}


def build(mp4: Path, srt: Path, unit_id: str, out: Path, episodes: Path = None, label=None, language=None) -> dict:
    """Validate the MP4 and write film.mp4, film.vtt and film.json under `out`. With `episodes` (the cue list
    film.episodes.json of eav film --shots) it is checked and copied as film.episodes.json, and the unit row gains
    "episodes" and "episodes_sha256"; the last episode must end at the film's duration.
    `label` and `language` are a derived language's AI-translation label and its code, both or neither: the unit row
    gains {"language", "ai_translation_label"}. A source-language film passes neither and its bundle is unchanged."""
    keys = _label_keys(label, language)
    size = Path(mp4).stat().st_size
    if size > MAX_BYTES:
        raise ValueError(f"the film is {size} bytes, over the 1 073 741 824 byte limit")
    if not is_faststart(mp4):
        raise ValueError("the film MP4 is not faststart (moov must precede mdat); "
                         "reassemble it with -movflags +faststart")
    info = probe(mp4)
    strip = soft_caption_only(info)
    if not strip:
        check_streams(info)
    vtt = srt_to_vtt(Path(srt).read_text(encoding="utf-8"))
    duration_ms = round(float(info["format"]["duration"]) * 1000)
    cues = None
    if episodes is not None:
        cues = _episodes_doc(episodes, unit_id, sha256_file(mp4), duration_ms)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if strip:   # the soft caption track stays out: a stream copy of the one video and one audio stream
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-map", "0:v:0", "-map", "0:a:0", "-c", "copy",
                        "-movflags", "+faststart", str(out / "film.mp4")], check=True)
        check_streams(probe(out / "film.mp4"))
        size = (out / "film.mp4").stat().st_size
        if cues is not None:   # the cue list was measured on the master; it binds to the file the bundle ships
            cues = {**cues, "mp4_sha256": sha256_file(out / "film.mp4")}
    else:
        shutil.copyfile(mp4, out / "film.mp4")
    (out / "film.vtt").write_text(vtt, encoding="utf-8")
    unit = {"unit_id": unit_id, "mp4": "film.mp4", "vtt": "film.vtt",
            "mp4_sha256": sha256_file(out / "film.mp4"), "vtt_sha256": sha256_file(out / "film.vtt"),
            "duration_ms": duration_ms, "bytes": size}
    unit.update(keys)
    if cues is not None:
        (out / "film.episodes.json").write_text(json.dumps(cues, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        unit["episodes"] = "film.episodes.json"
        unit["episodes_sha256"] = sha256_file(out / "film.episodes.json")
    manifest = {"schema": SCHEMA, "units": [unit]}
    (out / "film.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                   encoding="utf-8")
    return manifest
