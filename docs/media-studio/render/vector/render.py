#!/usr/bin/env python3
"""Render one vector shot by number.

  render.py 9                       video, no audio, 1920x1080 @ 24 fps -> $VECTOR_OUT/shot-09.mp4
  render.py 9 --still 0 3.1 7.9     single frames (PNG) at those times, no video
  render.py 9 --scale 0.5           quick preview at half size (layout identical)
  render.py 9 --check               validate the spec and the layout only (no frames)

Run with the render venv's python (has manim):
  /tmp/claude-0/s/225564268549/scratchpad/render/venv/bin/python render.py 9
"""
import argparse, os, shutil, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = Path(os.environ.get("VECTOR_OUT", "/tmp/claude-0/s/225564268549/scratchpad/render/vector_out"))

import tokens as K
import spec as S


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int)
    ap.add_argument("--still", type=float, nargs="+", metavar="T")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--transparent", action="store_true",
                    help="transparent background (ProRes 4444 .mov with alpha), dot field and star dots left out, for compositing over a ground")
    ap.add_argument("--report", type=Path, help="write the layout report (fill, text sizes, errors) as JSON; layout errors do not stop the run")
    a = ap.parse_args(argv)
    spec = S.load_valid(a.shot)
    from manim import tempconfig
    from scene import ShotScene
    a.out.mkdir(parents=True, exist_ok=True)
    media = a.out / "_media"
    W, H = round(K.WIDTH_PX * a.scale), round(K.HEIGHT_PX * a.scale)
    cfg = dict(pixel_width=W, pixel_height=H, frame_rate=K.FPS, background_color=K.BG, media_dir=str(media),
               disable_caching=True, verbosity="WARNING", progress_bar="none", output_file=f"shot-{a.shot:02d}",
               write_to_movie=not (a.still or a.check), save_last_frame=False)
    if a.transparent:
        cfg.update(transparent=True, background_opacity=0.0, format="mov")
    t0 = time.time()
    with tempconfig(cfg):
        sc = ShotScene()
        sc.spec = spec
        sc.transparent = a.transparent
        if a.transparent:
            sc.tracks_path = a.out / f"shot-{a.shot:02d}-tracks.json"
        if a.still or a.check:
            sc.still_times = a.still or []
            sc.still_dir = a.out
        if a.report:
            sc.report_path = a.report
        sc.render()
    dt = time.time() - t0
    if a.still or a.check:
        print(f"shot {a.shot:02d}: {'checked' if a.check else 'stills written'} in {dt:.1f} s")
        return 0
    ext = "mov" if a.transparent else "mp4"
    found = list(media.rglob(f"shot-{a.shot:02d}.{ext}"))
    dest = a.out / f"shot-{a.shot:02d}{'-alpha' if a.transparent else ''}.{ext}"
    shutil.move(str(found[0]), dest)
    print(f"shot {a.shot:02d}: {dest} ({W}x{H} @ {K.FPS} fps, {spec['duration']} s planned) rendered in {dt:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
