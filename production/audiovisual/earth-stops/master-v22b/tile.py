"""V22 second pass (P19): the schematic latitude globe of the limb shots (23, 24, 56) shaded as a lit sphere.  The vector
lane's own drawing (bands, hatched caps, dashed equator, outline) is kept pixel for pixel in layout; only its light is
changed: a soft Sun from the upper left and a darker limb.  Nothing is added to it."""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.append(str(ROOT / "docs/media-studio/render/vector"))
import limbparts as LP       # noqa: E402

_plain = LP.lat_globe
LIGHT = np.array((-0.55, 0.50, 0.67), np.float32) / np.linalg.norm((-0.55, 0.50, 0.67))


def lit(tile: np.ndarray) -> np.ndarray:
    h, w = tile.shape[:2]
    R = (w - 4) / 2.0 if w == h else (min(w, h) - 4) / 2.0
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (x + 0.5 - w / 2.0) / R, -(y + 0.5 - h / 2.0) / R
    r2 = nx * nx + ny * ny
    nz = np.sqrt(np.clip(1.0 - r2, 0, 1))
    ndl = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
    k = (0.34 + 1.22 * ndl ** 0.9) * (0.68 + 0.32 * nz ** 0.5)
    k = np.where(r2 <= 0.965 ** 2, k, 1.0)                     # the outline keeps its own strength
    spec = np.clip(nx * -0.30 + ny * 0.38 + nz * 0.875, 0, 1) ** 22 * 38.0 * (r2 < 0.93)
    out = tile.astype(np.float32).copy()
    out[..., :3] = np.clip(out[..., :3] * k[..., None] + spec[..., None], 0, 255)
    return (out + 0.5).astype(np.uint8)


def lat_globe(diameter: int = 150, reveal: float = 1.0, tilt_deg: float = 0.0) -> np.ndarray:
    return lit(_plain(diameter, reveal, tilt_deg))


def install() -> None:
    LP.lat_globe = lat_globe
