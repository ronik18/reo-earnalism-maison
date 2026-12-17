"""Shared style kit for every vector shot (Manim Community, Text only, no LaTeX, DejaVu Sans).

Everything a template needs: the Ctx (text from the spec, cue-timed animation list, layout registry),
the corner case tag, lower third, credit line, arrow / bar / axis helpers, eased reveal animations,
and render-time checks (safe margin, minimum text size, text overlap, rendered strings vs the plan list).
No on-screen text is written here: Ctx.text(key) looks the string up in the spec.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import re
from functools import lru_cache

import numpy as np
from manim import (Animation, AnimationGroup, Arc, Arrow, Brace, Circle, DashedLine, Dot, Line, Mobject, RoundedRectangle,
                   Rectangle, Text, MarkupText, Polygon, VGroup, UpdateFromAlphaFunc, BOLD, NORMAL, UP, DOWN, LEFT, RIGHT, ORIGIN,
                   smooth, linear)
from manim.utils.rate_functions import ease_in_out_sine

import tokens as K
import spec as S

# ---------------------------------------------------------------- animations

class Reveal(Animation):
    """Eased opacity reveal (optionally a small rise or slide). Never touches colour or shape, so it can sit
    beside a position animation on a different mobject without conflict."""

    def __init__(self, mobject, run_time=K.EASE_IN_RUN, rise=0.0, slide=None, frm=0.0, to=1.0, **kw):
        kw.setdefault("rate_func", smooth)
        self.frm, self.to = frm, to
        self.rise = rise
        self.slide = np.array(slide if slide is not None else [0, -rise, 0], dtype=float)
        self._applied = 0.0
        super().__init__(mobject, run_time=run_time, **kw)

    def _capture(self):
        self._fam = [m for m in self.mobject.family_members_with_points() if hasattr(m, "fill_rgbas")]
        self._base = [(m.fill_rgbas[:, 3].copy(), m.stroke_rgbas[:, 3].copy()) for m in self._fam]

    def begin(self):
        # An entrance (frm = 0) hides the object from the first frame. A fade out or a dim (frm > 0) must not touch
        # the object until its own start, so it captures the opacity lazily at its first real step.
        self.lazy = self.frm != 0.0
        self._fam = None
        if not self.lazy:
            self._capture()
        super().begin()

    def interpolate_mobject(self, alpha):
        if self.lazy and self._fam is None:
            if alpha <= 0:
                return
            self._capture()
        a = self.frm + (self.to - self.frm) * self.rate_func(alpha)
        for m, (f, s) in zip(self._fam, self._base):
            m.fill_rgbas[:, 3] = f * a
            m.stroke_rgbas[:, 3] = s * a
        want = 1.0 - self.rate_func(alpha)
        if np.any(self.slide):
            self.mobject.shift(self.slide * (want - self._applied))
            self._applied = want

    def finish(self):
        self.interpolate_mobject(1.0)
        super().finish()


def Vanish(mobject, run_time=0.4, **kw):
    """Eased fade out (the object stays in the scene at zero opacity)."""
    return Reveal(mobject, run_time=run_time, rise=0.0, frm=1.0, to=0.0, **kw)


def Dim(mobject, to=0.28, run_time=0.6, **kw):
    return Reveal(mobject, run_time=run_time, rise=0.0, frm=1.0, to=to, **kw)


class Cued(AnimationGroup):
    """Plays (start_seconds, animation) pairs inside one run of exactly `run_time` seconds."""

    def __init__(self, items, run_time):
        self._items = list(items)
        self._rt = float(run_time)
        super().__init__(*[a for _, a in self._items], run_time=run_time, rate_func=linear)

    def init_run_time(self, run_time):
        self.build_animations_with_timings()
        self.max_end_time = self._rt
        return self._rt

    def build_animations_with_timings(self):
        n = len(self._items)
        dtype = [("anim", "O"), ("start", "f8"), ("end", "f8")]
        self.anims_with_timings = np.zeros(n, dtype=dtype)
        self.anims_begun = np.zeros(n, dtype=bool)
        self.anims_finished = np.zeros(n, dtype=bool)
        for i, (s, a) in enumerate(self._items):
            self.anims_with_timings["anim"][i] = a
            self.anims_with_timings["start"][i] = s
            self.anims_with_timings["end"][i] = s + a.run_time


class Travel(Animation):
    """Moves a mobject by `vec` over the run (incremental, so it composes with other motion of the same object)."""

    def __init__(self, mobject, vec, run_time, rate_func=smooth, **kw):
        self.vec = np.array(vec, dtype=float)
        self._done = 0.0
        super().__init__(mobject, run_time=run_time, rate_func=rate_func, **kw)

    def interpolate_mobject(self, alpha):
        a = self.rate_func(alpha)
        self.mobject.shift(self.vec * (a - self._done))
        self._done = a


def drive(mob, fn, run_time, rate_func=smooth):
    """Absolute-state animation: fn(mob, alpha) sets the whole state from alpha (0..1)."""
    return UpdateFromAlphaFunc(mob, fn, run_time=run_time, rate_func=rate_func)

# ---------------------------------------------------------------- layout registry

class LayoutError(RuntimeError):
    pass


@dataclass
class Reg:
    mob: object
    t0: float
    t1: float | None
    kind: str          # 'text' or 'gfx'
    name: str
    check_safe: bool = True
    static: bool = True
    content: bool = True      # counts toward the fill rule (corner tag, credit and ambient background do not)
    run: float = 0.0          # entrance length in seconds (0 = present from the first frame); used by the dwell check (K3)
    ambient: bool = False     # dropped in a transparent render (dot field, star dots)


_W = {"NORMAL": 400, "MEDIUM": 500, "SEMIBOLD": 600, "BOLD": 700, NORMAL: 400, BOLD: 700}


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _figs(s):
    """Pango markup for a plain line: tabular figures everywhere, a hyphen before a digit set as a true minus."""
    s = re.sub(r"(^|\s)-(?=\d)", lambda m: m.group(1) + K.MINUS, s)
    return f'<span font_features="tnum">{_esc(s)}</span>'


@lru_cache(maxsize=None)
def _w(text, fs, weight, face=K.FONT):
    return MarkupText(_figs(text), font=face, font_size=fs, weight=weight).width


def wrap(text, fs, max_w, weight="MEDIUM", face=K.FONT):
    """Greedy word wrap by measured width. Returns text with newlines (rendered text, same words)."""
    if _w(text, fs, weight, face) <= max_w:
        return text
    lines, cur = [], ""
    for w in text.split(" "):
        trial = (cur + " " + w).strip()
        if cur and _w(trial, fs, weight, face) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    lines.append(cur)
    return "\n".join(lines)


class Ctx:
    def __init__(self, spec):
        self.spec = spec
        self.s = spec["strings"]
        self.items: list = []          # (start, Animation)
        self.mobs: list = []           # every mobject to add to the scene
        self.reg: list[Reg] = []
        self.rendered: list[str] = []  # the strings put on screen (checked against plan_text)
        self.text_sizes: list[tuple[str, int]] = []
        self.dur = float(spec["duration"])
        self._by_mob: dict = {}
        self.tracks: dict = {}         # per-frame values a raster inset follows (finish.py), e.g. the Earth's turn

    # ---- text
    def text(self, key, role="label", color=K.INK, weight=None, width=None, line_spacing=0.9, fs=None, center=False):
        """Text of a spec string in its role's face and weight (look spec 4). Numbers get tabular figures, a leading
        hyphen before a digit is set as a true minus; the raw plan string is what is registered and checked."""
        raw = self.s[key]
        fs = fs or K.ROLE_SIZE[role]
        face, rweight = K.ROLE_FACE.get(role, (K.FONT, "MEDIUM"))
        weight = weight or rweight
        shown = wrap(raw, fs, width, weight, face) if width else raw
        lines = shown.split("\n")
        if role == "eyebrow":
            mk = lambda l: MarkupText(f'<span text_transform="uppercase" letter_spacing="{K.EYEBROW_TRACKING}">{_esc(l)}</span>',
                                      font=face, font_size=fs, color=color, weight=weight)
        else:
            mk = lambda l: MarkupText(_figs(l), font=face, font_size=fs, color=color, weight=weight)
        if len(lines) > 1:
            t = VGroup(*[mk(l) for l in lines])
            t.arrange(DOWN, buff=0.14, aligned_edge=ORIGIN if center else LEFT)
        else:
            t = mk(shown)
        t._fs = fs
        t._key = key
        t.text = shown
        self.rendered.append(raw)
        self.text_sizes.append((key, fs))
        return t

    def figure(self, key, role="hero", color=K.INK, unit_color=None):
        """A figure with its unit (look spec 4): numbers in the role face (tabular figures, true minus), each unit in
        Inter Medium at 0.55 of the figure after a thin space. '23 h 56 min' -> 23 h 56 min with two unit runs."""
        raw = self.s[key]
        fs = K.ROLE_SIZE[role]
        face, weight = K.ROLE_FACE[role]
        ufs = max(int(round(fs * K.UNIT_SCALE)), K.UNIT_MIN_FS)     # a unit never drops below the body floor
        uc = unit_color or color
        parts = re.findall(r"[-+]?\d[\d,.]*|[^\d\s][^\d]*?(?=\s*\d|$)", raw.strip())
        spans = []
        for i, ptxt in enumerate(parts):
            ptxt = ptxt.strip()
            if re.match(r"^[-+]?\d", ptxt):
                lead = " " if spans else ""
                spans.append(f'{lead}<span font_family="{face}" weight="{_W[weight]}" font_features="tnum">'
                             f'{_esc(ptxt.replace("-", K.MINUS))}</span>')
            else:
                spans.append(f'<span font_family="{K.FONT}" weight="500" size="{round(100 * ufs / fs)}%" '
                             f'foreground="{uc}">{K.THIN_SPACE}{_esc(ptxt)}</span>')
        t = MarkupText("".join(spans), font=face, font_size=fs, color=color, weight=weight)
        t._fs = fs
        t._key = key
        t.text = raw
        self.rendered.append(raw)
        self.text_sizes.append((key, fs))
        self.text_sizes.append((key + ":unit", ufs)) if any(not re.match(r"^[-+]?\d", x.strip()) for x in parts) else None
        return t

    # ---- scheduling
    def add(self, start, anim):
        self.items.append((float(start), anim))

    def show(self, mob, t, run=K.EASE_IN_RUN, rise=K.SHIFT, slide=None, until=None, kind="gfx", name="", safe=True,
             content=True, ambient=False):
        """Add mob, hidden until time t, then a calm eased entrance: fade plus a short travel, 0.4 to 0.6 s."""
        self.mobs.append(mob)
        run = min(max(run, K.ENTER_MIN), K.ENTER_MAX)
        run = min(run, self.dur - t)               # a reveal must finish before the shot ends
        if run < 0.25:
            raise LayoutError(f"cue at {t} leaves only {run:.2f} s to appear in a {self.dur} s shot")
        self.add(t, Reveal(mob, run_time=run, rise=rise, slide=slide))
        r = Reg(mob, float(t), until, kind, name or getattr(mob, "_key", type(mob).__name__), safe, content=content, run=run,
                ambient=ambient)
        self.reg.append(r)
        self._by_mob[id(mob)] = r
        return mob

    def hide(self, mob, t, run=0.4):
        """Eased fade out at time t; the object no longer counts as on screen after it."""
        self.add(t, Vanish(mob, run_time=run))
        r = self._by_mob.get(id(mob))
        if r is not None:
            r.t1 = float(t) + run

    def dim(self, mob, t, to=0.28, run=0.6):
        self.add(t, Dim(mob, to=to, run_time=run))

    def show_text(self, mob, t, **kw):
        kw.setdefault("rise", 0.15)
        return self.show(mob, t, kind="text", **kw)

    def static(self, mob, kind="gfx", name="", safe=True, ambient=True):
        """Present from the first frame (no reveal): the shared background (counts for nothing, dropped when transparent)."""
        self.mobs.append(mob)
        self.reg.append(Reg(mob, 0.0, None, kind, name, safe, content=False, ambient=ambient))
        return mob

    def base(self, mob, kind="gfx", name="", safe=True, content=True):
        """K2: part of the base picture, drawn from frame 0 (axes, ground, planet, empty bars, slots). Only facts are revealed on cue."""
        self.mobs.append(mob)
        r = Reg(mob, 0.0, None, kind, name or type(mob).__name__, safe, content=content)
        self.reg.append(r)
        self._by_mob[id(mob)] = r
        return mob

    def moving(self, mob, t0=0.0, kind="gfx", name=""):
        """Registered for safe-box checks at its FINAL position only if check is requested elsewhere."""
        return mob

# ---------------------------------------------------------------- standard pieces

def pill(content, pad_x=0.3, pad_y=0.16, fill=K.PANEL, stroke=K.LINE, radius=0.2, stroke_width=2):
    w = content.width + 2 * pad_x
    h = content.height + 2 * pad_y
    r = RoundedRectangle(corner_radius=min(radius, h / 2 - 0.01), width=w, height=h, fill_color=fill,
                         fill_opacity=1, stroke_color=stroke, stroke_width=stroke_width)
    r.move_to(content.get_center())
    return VGroup(r, content)


def corner_tag(ctx, key, t=0.0):
    """Persistent case tag, top-left inside the safe box (kit constant TAG_ANCHOR)."""
    txt = ctx.text(key, "tag", K.INK)
    g = pill(txt, 0.3, 0.14, K.PANEL, K.LINE, stroke_width=3)
    g.move_to([-K.SAFE_X, K.SAFE_Y, 0] + np.array([g.width / 2, -g.height / 2, 0]))
    g._key = key
    ctx.mobs.append(g)
    ctx.reg.append(Reg(txt, 0.0, None, "text", "corner-tag:" + key, True, content=False))
    return g


def credit_line(ctx, key, t=0.0):
    """Small source / credit line, bottom-left (no quantity ever goes here)."""
    txt = ctx.text(key, "credit", K.INK2)
    txt.move_to([-K.SAFE_X, -K.SAFE_Y, 0] + np.array([txt.width / 2, txt.height / 2, 0]))
    return ctx.show_text(txt, t, rise=0.0, name="credit", content=False)


def lower_third(ctx, key, t, width=11.6):
    """'Not modelled: ...' panel: full-width low band, left rule in amber."""
    txt = ctx.text(key, "label", K.INK, width=width - 0.8)
    box = RoundedRectangle(corner_radius=0.12, width=width, height=txt.height + 0.4, fill_color=K.PANEL,
                           fill_opacity=0.96, stroke_color=K.LINE, stroke_width=2)
    box.move_to([0, -K.SAFE_Y + 0.55 + box.height / 2, 0])
    rule = Rectangle(width=0.08, height=box.height - 0.2, fill_color=K.AMBER, fill_opacity=1, stroke_width=0)
    rule.move_to(box.get_left() + RIGHT * 0.2)
    txt.move_to(box.get_center() + RIGHT * 0.1)
    g = VGroup(box, rule, txt)
    g._key = key
    ctx.rendered_lt = True
    ctx.reg.append(Reg(txt, float(t), None, "text", "lower-third", True))
    ctx.mobs.append(g)
    ctx.add(t, Reveal(g, run_time=0.6, rise=0.2))
    return g


def arrow(a, b, color=K.SKY, width=K.STROKE["arrow"], tip=0.26):
    return Arrow(np.array(a, dtype=float), np.array(b, dtype=float), buff=0, color=color, stroke_width=width,
                 tip_length=tip, max_stroke_width_to_length_ratio=100, max_tip_length_to_length_ratio=0.5)


def guide_line(a, b, color=K.LINE, dashed=False, width=K.STROKE["axis"], opacity=1.0):
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    ln = DashedLine(a, b, color=color, stroke_width=width, dash_length=0.14, dashed_ratio=0.55) if dashed else \
        Line(a, b, color=color, stroke_width=width)
    ln.set_stroke(opacity=opacity)
    return ln


def bar_h(x0, y, length, height, color):
    """Horizontal bar growing from x0 (zero) rightwards."""
    return Rectangle(width=max(length, 1e-3), height=height, fill_color=color, fill_opacity=1, stroke_width=0
                     ).move_to([x0 + max(length, 1e-3) / 2, y, 0])


def grow_h(bar, x0, y, length, height, color):
    def fn(m, a):
        L = max(length * a, 1e-3)
        m.become(Rectangle(width=L, height=height, fill_color=color, fill_opacity=min(1.0, a * 6),
                           stroke_width=0).move_to([x0 + L / 2, y, 0]))
    return fn


def grow_v(x, y0, width, height, color):
    def fn(m, a):
        H = max(height * a, 1e-3)
        m.become(Rectangle(width=width, height=H, fill_color=color, fill_opacity=min(1.0, a * 6),
                           stroke_width=0).move_to([x, y0 + H / 2, 0]))
    return fn


def part(text_mob, sub):
    """Glyph group of a substring. Text keeps one submobject per non-space character."""
    flat = text_mob.text.replace(" ", "").replace("\n", "")
    want = sub.replace(" ", "")
    glyphs = text_mob.submobjects
    if glyphs and all(isinstance(g, (Text, MarkupText)) for g in glyphs):     # a multi-line group: glyphs of every line
        glyphs = [c for g in glyphs for c in g.submobjects]
    if len(glyphs) != len(flat):
        raise LayoutError(f"cannot index glyphs of {text_mob.text!r}: {len(glyphs)} vs {len(flat)}")
    i = flat.find(want)
    if i < 0:
        raise LayoutError(f"{sub!r} not in {text_mob.text!r}")
    return VGroup(*glyphs[i:i + len(want)])


def ambient_background(ctx, duration, seed=3):
    """Shared card background: a very faint dot field drifting slowly and constantly."""
    rng = np.random.default_rng(seed)
    g = VGroup()
    for i in range(-9, 10):
        for j in range(-6, 7):
            g.add(Dot([i * 1.0 + 0.0, j * 1.0, 0], radius=0.025, color=K.LINE).set_opacity(0.22))
    g.shift(LEFT * 0.0)
    ctx.static(g, kind="gfx", name="ambient", safe=False)
    base = g.get_center().copy()
    ctx.add(0.0, drive(g, lambda m, a: m.move_to(base + np.array([0.9 * a, 0.35 * a, 0])), duration, linear))
    return g

# ---------------------------------------------------------------- layout helpers

def title_line(ctx, key, t, role="title", color=K.INK, weight=None, width=12.2, y=K.TITLE_Y, name="title", x=0.0):
    """The shot's title / key line: always centred on the title line (K.TITLE_Y), same place in every shot."""
    txt = ctx.text(key, role, color, weight=weight, width=width)
    txt.move_to([x, y, 0])
    ctx.show_text(txt, t, name=name)
    return txt


def left_label(ctx, key, t, x, y, role="label", color=K.INK, width=None, until=None, name=""):
    """Label whose left edge sits at x (adjacent to the thing it labels)."""
    txt = ctx.text(key, role, color, width=width)
    txt.move_to([x + txt.width / 2, y, 0])
    ctx.show_text(txt, t, until=until, name=name or key)
    return txt


def right_label(ctx, key, t, x, y, role="label", color=K.INK, width=None, until=None, name=""):
    txt = ctx.text(key, role, color, width=width)
    txt.move_to([x - txt.width / 2, y, 0])
    ctx.show_text(txt, t, until=until, name=name or key)
    return txt


def ratio_brace(ctx, t, x0, x1, y_top, key, mark_x=None, color=K.AMBER, role="hero", until=None, drop=0.12, name="bracket"):
    """Brace under a bar from x0 to x1 with the ratio text below it. mark_x draws the unit mark (a dotted line
    at the length of the other bar) so the bracket has something to refer to before the other bar exists."""
    br = Brace(Line([x0, y_top, 0], [x1, y_top, 0]), DOWN, color=color, buff=drop).set_stroke(width=0)
    br.set_fill(color, 1)
    txt = ctx.text(key, role, color)
    txt.next_to(br, DOWN, buff=0.12)
    ctx.show(br, t, run=0.6, rise=0.0, until=until, name=name)
    ctx.show_text(txt, t + 0.1, until=until, name=name + " text")
    return br, txt


def check_mark(cx, cy, size=0.9, color=K.INK, width=K.STROKE["arrow"]):
    pts = [[cx - 0.5 * size, cy + 0.0 * size, 0], [cx - 0.12 * size, cy - 0.42 * size, 0], [cx + 0.62 * size, cy + 0.5 * size, 0]]
    from manim import VMobject
    m = VMobject(color=color, stroke_width=width)
    m.set_points_as_corners(pts)
    m.set_stroke(color, width=width)
    return m


def strike(text_mob, sub=None, color=K.AMBER, width=K.STROKE["arrow"]):
    """A line through the middle of the text (or of the glyphs of `sub`)."""
    g = part(text_mob, sub) if sub else text_mob
    y = g.get_center()[1]
    return Line([g.get_left()[0] - 0.08, y, 0], [g.get_right()[0] + 0.08, y, 0], color=color, stroke_width=width)


def grow_arrow(x0, y, length, color=K.SKY, width=K.STROKE["arrow"], tip=0.34):
    """Absolute-state function for an arrow that grows east from (x0, y)."""
    def fn(m, a):
        L = max(length * a, 0.02)
        m.become(arrow([x0, y, 0], [x0 + L, y, 0], color, width, min(tip, 0.5 * L)))
        m.set_stroke(opacity=min(1.0, a * 8))
        m.set_fill(color, opacity=min(1.0, a * 8))
    return fn


def fill_report(ctx):
    """Union bounding box of everything that counts as content at the end of the shot."""
    T = ctx.dur
    boxes = []
    for r in ctx.reg:
        if not r.content or r.t0 > T + 1e-6:
            continue
        if r.t1 is not None and r.t1 <= T + 1e-6:
            continue
        boxes.append(_bbox(r.mob))
    l = min(b[0] for b in boxes); rt = max(b[1] for b in boxes)
    bt = min(b[2] for b in boxes); tp = max(b[3] for b in boxes)
    return {"left": round(float(l), 3), "right": round(float(rt), 3), "bottom": round(float(bt), 3),
            "top": round(float(tp), 3),
            "width_frac": round(float((rt - l) / (2 * K.SAFE_X)), 4),
            "height_frac": round(float((tp - bt) / (2 * K.SAFE_Y)), 4),
            "centre_x_frac": round(float(((l + rt) / 2) / K.FRAME_W), 4)}


def text_report(ctx):
    """Cap height of every text put on screen, as a share of the frame height."""
    return [{"key": k, "font_size": fs, "cap_frac": round(fs * K.CAP_PX_PER_FS / K.HEIGHT_PX, 4)}
            for k, fs in ctx.text_sizes]

# ---------------------------------------------------------------- checks

def _bbox(m):
    return (m.get_left()[0], m.get_right()[0], m.get_bottom()[1], m.get_top()[1])



def _curves(m, n=28):
    """Stroke-only curves (Line, Arc, Arrow family members with no fill) of a mobject, as arrays of sample points."""
    from manim import Line as _L, Arc as _A
    out = []
    for f in m.get_family():
        if isinstance(f, (_L, _A)) and f.get_fill_opacity() == 0 and f.get_stroke_width() > 0 and len(f.points) >= 4:
            if isinstance(f, _L) and not isinstance(f, _A):
                pts = np.array([f.get_start(), f.get_end()])
                pts = np.array([pts[0] + (pts[1] - pts[0]) * a for a in np.linspace(0, 1, 9)])
            else:
                pts = np.array([f.point_from_proportion(a) for a in np.linspace(0, 1, n)])
            out.append((type(f).__name__, pts[:, :2]))
    return out


def _live(a, b):
    a1 = a.t1 if a.t1 is not None else 1e9
    b1 = b.t1 if b.t1 is not None else 1e9
    return not (a.t0 >= b1 or b.t0 >= a1)


def _curve_clearance(ctx):
    """K4: text against strokes, strokes against the case tag, arc against arc, all with a 12 px margin. Positions are the
    built (initial) ones; a mobject that moves is checked where it starts, and its stand-in box is not examined."""
    m = K.CLEAR_PX / K.PX_PER_UNIT
    errs = []
    gfx = [(r, _curves(r.mob)) for r in ctx.reg if r.kind == "gfx" and hasattr(r.mob, "get_family") and r.name not in ("credit",)]
    gfx = [(r, c) for r, c in gfx if c]
    texts = [r for r in ctx.reg if r.kind == "text" and hasattr(r.mob, "get_left")]
    for tr in texts:
        l, rt, b, t = _bbox(tr.mob)
        tag = tr.name.startswith("corner-tag")
        if tag:
            l, rt, b, t = l - 0.3, rt + 0.3, b - 0.14, t + 0.14
        for gr, cs in gfx:
            if not (tag or _live(tr, gr)) or (not tag and gr.mob is tr.mob):
                continue
            if hasattr(gr.mob, "get_family") and tr.mob in gr.mob.get_family():
                continue
            if gr.name.startswith("underline:"):      # an emphasis rule under its own word
                continue
            for nm, pts in cs:
                if np.any((pts[:, 0] > l - m) & (pts[:, 0] < rt + m) & (pts[:, 1] > b - m) & (pts[:, 1] < t + m)):
                    errs.append(f"clearance: {'tag' if tag else 'text'} {tr.name} / {nm} of {gr.name}")
                    break
    for i, (ra, ca) in enumerate(gfx):
        for rb, cb in gfx[i + 1:]:
            if not _live(ra, rb) or ra.mob is rb.mob or ra.name.startswith("ring-mark:") or rb.name.startswith("ring-mark:"):
                continue
            for na, pa in ca:
                if na == "Line" or na == "DashedLine":
                    continue
                for nb, pb in cb:
                    if nb in ("Line", "DashedLine"):
                        continue
                    d = np.min(np.linalg.norm(pa[:, None, :] - pb[None, :, :], axis=2))
                    if d < m:
                        errs.append(f"clearance: arc {ra.name} / arc {rb.name} ({d * K.PX_PER_UNIT:.0f} px)")
                        break
                else:
                    continue
                break
    return errs

def check_layout(ctx, raise_=True):
    errs, warns = [], []
    for r in ctx.reg:
        if r.check_safe:
            l, rt, b, t = _bbox(r.mob)
            if l < -K.SAFE_X - 1e-3 or rt > K.SAFE_X + 1e-3 or b < -K.SAFE_Y - 1e-3 or t > K.SAFE_Y + 1e-3:
                errs.append(f"outside safe box: {r.name} x[{l:.2f},{rt:.2f}] y[{b:.2f},{t:.2f}]")
    texts = [r for r in ctx.reg if r.kind == "text"]
    for i, a in enumerate(texts):
        for b in texts[i + 1:]:
            a1 = a.t1 if a.t1 is not None else 1e9
            b1 = b.t1 if b.t1 is not None else 1e9
            if a.t0 >= b1 or b.t0 >= a1:
                continue
            al, ar, ab, at = _bbox(a.mob)
            bl, br, bb, bt = _bbox(b.mob)
            if min(ar, br) - max(al, bl) > 0.02 and min(at, bt) - max(ab, bb) > 0.02:
                errs.append(f"text overlap: {a.name} / {b.name}")
    # K3: every text the plan requires is fully visible (after its entrance) for at least MIN_DWELL_S
    for r in (texts if ctx.dur >= 2.5 else []):      # a shot under 2.5 s cannot hold 1.5 s after an entrance: its text starts at 0
        if r.name.startswith("corner-tag") or r.name in ("credit", "settled tag") or r.t0 <= 0 and r.run == 0:
            continue
        end = r.t1 if r.t1 is not None else ctx.dur
        seen = end - (r.t0 + r.run)
        if seen < K.MIN_DWELL_S - 1e-6:
            errs.append(f"dwell: {r.name} fully visible only {max(seen, 0):.2f} s (needs {K.MIN_DWELL_S}); reveal it earlier")
    errs.extend(_curve_clearance(ctx))
    for key, fs in ctx.text_sizes:
        cap = fs * K.CAP_PX_PER_FS / K.HEIGHT_PX
        floor = K.CAP_CREDIT_MIN if key == ctx.spec.get("credit") else K.CAP_BODY_MIN
        if cap < floor:
            errs.append(f"text {key} cap height {cap:.3f} of frame below floor {floor}")
    fr = fill_report(ctx)
    ctx.fill = fr
    two = ctx.spec.get("params", {}).get("layout") == "two_column"
    if fr["width_frac"] < K.FILL_MIN_W:
        errs.append(f"fill: content spans {fr['width_frac']:.2f} of the safe width, below {K.FILL_MIN_W}")
    if fr["height_frac"] < K.FILL_MIN_H:
        errs.append(f"fill: content spans {fr['height_frac']:.2f} of the safe height, below {K.FILL_MIN_H}")
    if not two and abs(fr["centre_x_frac"]) > K.CENTRE_TOL:
        errs.append(f"fill: content centre is {fr['centre_x_frac']:+.3f} of the frame width off centre, limit {K.CENTRE_TOL}")
    try:
        S.assert_rendered(ctx.spec, ctx.rendered)
    except S.SpecError as e:
        errs.append(str(e))
    ctx.errors = errs
    if errs and raise_:
        raise LayoutError("; ".join(errs))
    return errs

# ---------------------------------------------------------------- look spec v1: objects with depth, glows, HUD

def _shade(hexc, k):
    """Lighter (k > 0) or darker (k < 0) version of a hex colour, k a share (0.08 = 8 per cent)."""
    c = hexc.lstrip("#")
    rgb = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    rgb = [min(255, max(0, round(v + (255 - v) * k if k > 0 else v * (1 + k)))) for v in rgb]
    return "#%02X%02X%02X" % tuple(rgb)


def lit_bar(x0, y, length, h, color, depth=0.14, shade=0.08):
    """A bar built as a lit object (look spec 6.3): the front face shaded top to bottom by `shade`, a lighter top face
    and a darker end face receding up and to the right by `depth`. Its length is the front face's length."""
    L = max(length, 1e-3)
    front = Rectangle(width=L, height=h, stroke_width=0).move_to([x0 + L / 2, y, 0])
    front.set_fill(color=[_shade(color, -shade), _shade(color, shade)], opacity=1)
    front.set_sheen_direction(UP)
    dx, dy = depth * 0.75, depth
    tl, tr = np.array([x0, y + h / 2, 0]), np.array([x0 + L, y + h / 2, 0])
    top = Polygon(tl, tr, tr + [dx, dy, 0], tl + [dx, dy, 0], stroke_width=0, fill_color=_shade(color, 0.22),
                  fill_opacity=1)
    br = np.array([x0 + L, y - h / 2, 0])
    end = Polygon(tr, br, br + [dx, dy, 0], tr + [dx, dy, 0], stroke_width=0, fill_color=_shade(color, -0.28),
                  fill_opacity=1)
    return VGroup(top, end, front)


def grow_lit_bar(x0, y, length, h, color, depth=0.14):
    def fn(m, a):
        m.become(lit_bar(x0, y, max(length * a, 1e-3), h, color, depth))
        m.set_opacity(min(1.0, a * 6))
    return fn


def glow_dot(c, r, color, layers=6, spread=3.2, core_opacity=1.0, halo=0.10):
    """A point of light: a solid core and soft concentric halos (the compositor's bloom adds the rest)."""
    g = VGroup()
    for k in range(layers, 0, -1):
        rr = r * (1 + (spread - 1) * k / layers)
        g.add(Circle(radius=rr, stroke_width=0, fill_color=color, fill_opacity=halo * (1 - k / (layers + 1)) ** 1.5).move_to(c))
    g.add(Circle(radius=r, stroke_width=0, fill_color=color, fill_opacity=core_opacity).move_to(c))
    return g


def hud_box_px(mob):
    """Pixel box (x0, y0, x1, y1) of a mobject that stays fixed on screen while the compositor's camera moves."""
    l, r, b, t = _bbox(mob)
    pad = 0.05
    return [round(K.WIDTH_PX / 2 + (l - pad) * K.PX_PER_UNIT), round(K.HEIGHT_PX / 2 - (t + pad) * K.PX_PER_UNIT),
            round(K.WIDTH_PX / 2 + (r + pad) * K.PX_PER_UNIT), round(K.HEIGHT_PX / 2 - (b - pad) * K.PX_PER_UNIT)]
