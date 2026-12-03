"""A tiny finished film for the promo tests: a real 320x180 24 fps mp4 with gated noise as narration, its sentence timing
on the film timeline, shot spans and scores, an episodes plan, a record stand-in with the owner's approval, and cards."""
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from eav import film, promo
from eav.record import sha256_file

from tests import _media

FPS = 24
SIZE = (320, 180)
SECONDS = 36.0
# (unit key, start, end) on the film timeline (the title card is the first 4 s); 0.6-0.8 s of silence between sentences
UNITS = [("s01-001", 4.5, 8.0), ("s01-002", 8.6, 12.0), ("s02-001", 12.8, 16.5), ("s02-002", 17.1, 20.5),
         ("s03-001", 21.3, 25.0), ("s03-002", 25.6, 28.8), ("s04-001", 29.5, 33.0)]
SHOTS = [("s01", 1, 4.0, 8.3, 90), ("s01", 2, 8.3, 12.4, 82), ("s02", 1, 12.4, 16.8, 70), ("s02", 2, 16.8, 20.9, 95),
         ("s03", 1, 20.9, 25.3, 88), ("s03", 2, 25.3, 29.2, 60), ("s04", 1, 29.2, 33.5, 99)]
TARGET = "film-01"
TEXTS = {"s01-001": "A garden of one small boy.", "s01-002": "He climbed the old wall.", "s02-001": "Spring had not come.",
         "s02-002": "The wind was cold and long.", "s03-001": "Then a child crept in.", "s03-002": "And the blossoms woke.",
         "s04-001": "Now all the world is warm."}


def timing() -> list:
    return [{"unit_key": k, "start": a, "end": b} for k, a, b in UNITS]


def units() -> list:
    return [{"unit_key": k, "text": TEXTS[k]} for k, _, _ in UNITS]


def shot_rows() -> list:
    """The shots on the film timeline joined to their scores, as trailer.plan takes them."""
    return [{"scene": s, "shot": n, "t0": a, "t1": b, "score": sc} for s, n, a, b, sc in SHOTS]


def episodes_plan() -> dict:
    return {"schema": "eav.episodes-plan/1", "film": 1, "head_s": film.TITLE_S, "tail_s": 8.0, "acts": [],
            "episodes": [{"n": 1, "act": None, "scenes": ["s01", "s02"], "seconds": 16.0},
                         {"n": 2, "act": None, "scenes": ["s03", "s04"], "seconds": 16.0}],
            "scenes": {"s01": {"episode": 1, "episode_end": False}, "s02": {"episode": 1, "episode_end": True},
                       "s03": {"episode": 2, "episode_end": False}, "s04": {"episode": 2, "episode_end": True}}}


def small_spec() -> dict:
    """The real spec with ranges the 36 s film can fill."""
    sp = promo.spec()
    sp["trailer"] = {**sp["trailer"], "seconds": [10.0, 22.0], "segment_seconds": [3.0, 8.0],
                     "card_seconds": {"title": 1.0, "end": 1.5}}
    sp["reel"] = {**sp["reel"], "max_seconds": 14.0, "segment_seconds": [3.0, 8.0], "card_seconds": 1.5}
    return sp


def make_film(path: Path, seconds: float = SECONDS):
    """testsrc2 picture and gated pink noise sound (loud inside the sentences, silent between), AAC in an mp4."""
    gate = "+".join(f"between(t,{a},{b})" for _, a, b in UNITS)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={SIZE[0]}x{SIZE[1]}:r={FPS}:d={seconds}",
                    "-f", "lavfi", "-i", f"anoisesrc=d={seconds}:c=pink:r=48000:a=0.3:seed=1", "-af",
                    f"volume='min(1,{gate})':eval=frame,aformat=channel_layouts=stereo", "-threads", "1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact",
                    "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", str(path)], check=True)


def cards(dirpath: Path, label=None, language="en", title="A Test Title", author="An Author") -> dict:
    return film.cards(title, author, Path(dirpath), label=label, language=language)


def build(tmp_path, approve=True, name="title") -> SimpleNamespace:
    """A record stand-in: root, data {artifacts (the film), events (the owner's approval)}."""
    root = Path(tmp_path) / name
    mp4 = root / "film" / TARGET / f"{TARGET}.mp4"
    make_film(mp4)
    sha = sha256_file(mp4)
    arts = [{"kind": "film", "path": mp4.relative_to(root).as_posix(), "sha256": sha, "bytes": mp4.stat().st_size,
             "meta": {"target": TARGET, "stills": {}}}]
    events = [{"at": "2026-12-02T10:00:00+00:00", "stage": "film", "result": "assembled", "detail": {"target": TARGET}}]
    if approve:
        events.append({"at": "2026-12-02T11:00:00+00:00", "stage": "episodes", "result": "owner_approved",
                       "detail": {"target": TARGET, "film": 1, "mp4_sha256": sha, "episodes_sha256": "e" * 64}})
    return SimpleNamespace(root=root, data={"artifacts": arts, "events": events}, mp4=mp4, sha=sha)


def mid_times(seg, fps=FPS) -> tuple:
    """(time in the cut, time in the film) of the frame in the middle of a segment, on the frame the cut was trimmed to."""
    n = max(1, round((seg["t1"] - seg["t0"]) * fps))
    return seg["at"] + (n // 2) / fps, (round(seg["t0"] * fps) + n // 2) / fps


def frame(path, t, size=None) -> np.ndarray:
    """The frame of a video at time t (a frame's own time: it is read a hair before it) as a flat gray array
    (optionally scaled to size)."""
    t = max(0.0, t - 0.004)
    vf = ["-vf", f"scale={size[0]}:{size[1]}:flags=bicubic,format=gray"] if size else ["-vf", "format=gray"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", str(path), "-frames:v", "1", *vf,
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).astype(float)


def psnr(a, b) -> float:
    mse = float(np.mean((a - b) ** 2))
    return 99.0 if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


def pillow_block() -> dict:
    from PIL import __version__, features
    return {"pillow": __version__, "raqm": features.version("raqm"), "freetype": features.version("freetype2"),
            "fribidi": features.version("fribidi"), "harfbuzz": features.version("harfbuzz")}


def toolchain() -> dict:
    """What a draft's bytes depend on: numpy, the ffmpeg build, Python, and the Pillow build that drew its cards."""
    return {**_media.toolchain_fingerprint(), "pillow": pillow_block()}


def skip_unless_recorded(rec: dict):
    """Skip (never silently pass) a byte pin recorded on another toolchain than this run's."""
    recorded = dict(rec["toolchain"])
    pillow = recorded.pop("pillow")
    _media.skip_unless_recorded_toolchain(recorded)
    if pillow_block() != pillow:
        pytest.skip(f"byte pin recorded with Pillow {pillow}; this run is on {pillow_block()}: the raster of another "
                    "Pillow, FreeType or raqm build legitimately differs (determinism and structure are still asserted)")
