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
    transparent: bool = False      # compositor layer: no ground, no ambient dots or stars
    report_path: Path = None       # when set, write the layout report here and do not raise on layout errors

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
        if self.transparent:
            drop = {id(r.mob) for r in ctx.reg if r.ambient}
            ctx.mobs = [m for m in ctx.mobs if id(m) not in drop]
            ctx.items = [(t, a) for t, a in ctx.items if id(a.mobject) not in drop and not (hasattr(a, "mobject") and any(
                id(x) in drop for x in [a.mobject]))]
            ctx.reg = [r for r in ctx.reg if not r.ambient]
        errs = kit.check_layout(ctx, raise_=self.report_path is None)
        if self.report_path is not None:
            import json
            Path(self.report_path).write_text(json.dumps({
                "shot": spec["shot"], "template": spec["template"], "layout": spec.get("params", {}).get("layout", "centred"),
                "fill": ctx.fill, "texts": kit.text_report(ctx), "errors": errs}, indent=1))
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
