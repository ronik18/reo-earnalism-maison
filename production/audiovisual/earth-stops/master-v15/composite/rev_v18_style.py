#!/usr/bin/env python3
"""V18 style build (findings D03 and N05 of full-master-review-b8f9d20deafd-20261224.md).  Maker's state: nothing here accepts a clip.

  6, 9   D03  the ground is a rendered landscape with a road (rev_v18_style_plates.py) under the v17 lit props; shot 6's sea cue
              brings in the same landscape with water behind the road
  30     N05  the Moon: a lit, cratered globe that turns with the ground dot (rev_v18_style_bodies.py)
  35     N05  the wind belts: the same nine belts on a lit, turning sphere (rev_v18_style_bodies.py)

Words, figures, cues, positions, frame counts and the v17 wording changes are unchanged.

    rev_v18_style.py SHOT --check | --stills DIR --frame F.. | --out DIR     (python -B)"""
import contextlib
import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(ROOT / "docs/media-studio/render/vector")]
import numpy as np                 # noqa: E402
from PIL import Image              # noqa: E402
import rev_v17_diagrams as D17     # noqa: E402
import rev_v17_stage as ST         # noqa: E402
import rollout as RO               # noqa: E402
import rev8 as R8                  # noqa: E402
import rev_v10 as V                # noqa: E402
import rev_v18_style_bodies as B   # noqa: E402

PLATES = HERE.parents[1] / "media/diagram-master-v18-style/plates"
SHOTS = (6, 9, 30, 35)
FINDINGS = {6: ["D03"], 9: ["D03"], 30: ["D07", "N05"], 35: ["D03", "N05"]}


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def plate_record() -> dict:
    rec = json.loads((PLATES / "plates.record.json").read_text(encoding="utf-8"))
    for name, p in rec["plates"].items():
        if sha(PLATES / p["file"]) != p["sha256"]:
            raise RuntimeError(f"plate {name} does not match its record")
    return rec


@lru_cache(maxsize=4)
def _plate(name: str, y_floor: int) -> np.ndarray:
    """The 1920 x 1100 plate cut so that its floor row 720 lies on y_floor, darkened gently toward the frame's foot."""
    a = np.asarray(Image.open(PLATES / f"stage-{name}.png").convert("RGB"), np.float32) / 255.0
    off = 720 - y_floor
    a = a[off:off + 1080].copy()
    yy = np.arange(1080, dtype=np.float32)
    k = np.clip((yy - (y_floor + 60)) / (1080 - y_floor - 60), 0, 1)
    a *= (1.0 - 0.62 * k * k * (3 - 2 * k))[:, None, None]
    return a


def stage_base(pic, y_floor, wash=0.0, wash_top=540.0):
    yf = int(round(y_floor))
    base = _plate("land", yf)
    if wash > 0.001:
        base = base * (1 - wash) + _plate("sea", yf) * wash
    horizon = yf - 170
    keep = np.clip((horizon - 90 - np.arange(1080, dtype=np.float32)) / 260.0, 0, 1)[:, None, None]
    stars = np.clip(pic - 0.10, 0, 1) * keep                       # the drifting star field of the accepted ground, high sky only
    pic[:] = 1.0 - (1.0 - base) * (1.0 - stars)


def install() -> None:
    ST.install()
    plate_record()
    RO.stage_base = stage_base
    R8.picture_35 = B.belts_picture
    RO.PICTURES[30] = B.moon_picture


def main(argv) -> int:
    n = int(argv[0])
    if n not in SHOTS:
        sys.exit(f"rev_v18_style: no change for shot {n}")
    install()
    if n == 9:
        RO.EAST09 = D17.EAST09
    base_recipe = V.recipe

    @contextlib.contextmanager
    def recipe(m):
        with base_recipe(m) as spec:
            D17.change(m, spec)
            yield spec
    V.recipe = recipe
    rc = V.main(argv)
    if "--out" in argv and not rc:
        out = Path(argv[argv.index("--out") + 1]).resolve()
        p = out / f"shot-{n:02d}.manifest.json"
        m = json.loads(p.read_text(encoding="utf-8"))
        m["findings"] = sorted(set(m["findings"]) | set(FINDINGS[n]))
        m["v18_style_driver"] = {
            "path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha(__file__), "bodies_sha256": sha(B.__file__),
            "plates": {k: v["sha256"] for k, v in plate_record()["plates"].items()} if n in (6, 9) else {},
            "sprites": ST.sprite_record()["sprites"] if n in (6, 9) else {}}
        p.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
