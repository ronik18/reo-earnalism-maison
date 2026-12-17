"""ShotScene: builds one shot from its spec and plays it as one cue-timed animation of exactly `duration`."""
from __future__ import annotations
from pathlib import Path

from manim import Scene

import tokens as K
import kit
import spec as S
from templates import BUILDERS


class ShotScene(Scene):
    spec: dict = None
    still_times: list = None       # seconds; when set, frames are written instead of a video
    still_dir: Path = None
    layout_report: list = None

    def construct(self):
        spec = S.validate(self.spec)
        ctx = kit.Ctx(spec)
        BUILDERS[spec["template"]](ctx)
        settles = any(c["action"] == "settle" for c in spec["cues"])
        if not settles:
            tag_key = next(k for k, v in spec["strings"].items() if v == spec["case_tag"])
            tag = kit.corner_tag(ctx, tag_key)
            ctx.mobs.append(tag)       # on top of everything else
        if spec.get("credit"):
            kit.credit_line(ctx, spec["credit"])
        kit.check_layout(ctx)
        self.ctx = ctx
        for m in ctx.mobs:
            self.add(m)
        anim = kit.Cued(ctx.items, spec["duration"])
        if self.still_times is None:
            self.play(anim)
        else:
            anim.begin()
            T = float(spec["duration"])
            for t in sorted(self.still_times):
                a = min(max(t / T, 0.0), 1.0)
                anim.interpolate(a)
                self.renderer.update_frame(self)
                img = self.renderer.camera.get_image()
                img.save(Path(self.still_dir) / f"shot-{spec['shot']:02d}-t{t:06.2f}.png")
            anim.finish()
