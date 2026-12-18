"""Template builders T3, T4, T5, T6, T7, T9. Each reads its spec through Ctx (strings by key, cue times and
parameters from JSON) and schedules animations; no on-screen text or number is written here.
Geometry constants below are layout only (Manim units, frame 14.22 x 8, safe box |x|<=6.3, |y|<=3.5). The layout
grid (title line, main block, tag zone) is in tokens.py; every template fills the safe box (see kit.fill_report).
A template with params.variant is dispatched to the variant builder of the same template."""
from __future__ import annotations
import math
import re
import numpy as np
from manim import (Arc, Circle, DashedVMobject, Dot, Line, Polygon, Rectangle, RoundedRectangle, VGroup, Brace, Text, Sector,
                   VMobject, BOLD, NORMAL, UP, DOWN, LEFT, RIGHT, smooth, linear)
from manim.utils.rate_functions import ease_in_out_sine, ease_out_sine

import tokens as K
import kit as kit
from kit import Reveal, Travel, drive

TAU = 2 * math.pi
INK, INK2, SKY, AMBER, SUN, LINEC, PANEL = K.INK, K.INK2, K.SKY, K.AMBER, K.SUN, K.LINE, K.PANEL
SX, SY = K.SAFE_X, K.SAFE_Y


def cues(ctx, action):
    return [c for c in ctx.spec["cues"] if c["action"] == action]


def one(ctx, action):
    cs = cues(ctx, action)
    assert len(cs) == 1, (action, len(cs))
    return cs[0]


def keys(cue):
    t = cue.get("text")
    return [t] if isinstance(t, str) else list(t or [])


class _Box:
    """Final bounding box of something that moves (for the safe-box and fill checks)."""
    def __init__(self, c, w, h):
        self.c, self.w, self.h = np.array(c, dtype=float), w, h
    def get_left(self): return self.c - np.array([self.w / 2, 0, 0])
    def get_right(self): return self.c + np.array([self.w / 2, 0, 0])
    def get_top(self): return self.c + np.array([0, self.h / 2, 0])
    def get_bottom(self): return self.c - np.array([0, self.h / 2, 0])


class _Shifted:
    """Bounding box of a mobject after a final shift."""
    def __init__(self, m, dx=0.0, dy=0.0):
        self.m, self.dx, self.dy = m, dx, dy
    def get_left(self): return self.m.get_left() + RIGHT * self.dx
    def get_right(self): return self.m.get_right() + RIGHT * self.dx
    def get_top(self): return self.m.get_top() + UP * self.dy
    def get_bottom(self): return self.m.get_bottom() + UP * self.dy


def final(ctx, box, t, name, kind="gfx", until=None):
    ctx.reg.append(kit.Reg(box, float(t), until, kind, name, True))


def slab(x0, x1, y, h, fill=LINEC, stroke=None, corner=0.0):
    w = x1 - x0
    if corner:
        r = RoundedRectangle(corner_radius=min(corner, h / 2 - 0.01), width=w, height=h, fill_color=fill, fill_opacity=1,
                             stroke_color=stroke or fill, stroke_width=K.STROKE["outline"] if stroke else 0)
    else:
        r = Rectangle(width=w, height=h, fill_color=fill, fill_opacity=1, stroke_color=stroke or fill,
                      stroke_width=K.STROKE["outline"] if stroke else 0)
    return r.move_to([(x0 + x1) / 2, y, 0])


def mk_bar(ctx, t, x0, y, length, h, color, dur=1.0, name="bar"):
    bar = kit.bar_h(x0, y, 1e-3, h, color)
    ctx.mobs.append(bar)
    ctx.add(t, drive(bar, kit.grow_h(bar, x0, y, length, h, color), dur, smooth))
    ctx.reg.append(kit.Reg(kit.bar_h(x0, y, length, h, color), t, None, "gfx", name, True))
    return bar


def sci_text(ctx, key, fs, color, weight=BOLD):
    """'2.14 x 10^29 J' typeset with a real superscript; the raw plan string is what is registered."""
    raw = ctx.s[key]
    m = re.match(r"^(.*?)\^(\d+)(.*)$", raw)
    a = Text(m.group(1), font=K.FONT, font_size=fs, color=color, weight=weight)
    e = Text(m.group(2), font=K.FONT, font_size=int(fs * 0.6), color=color, weight=weight)
    b = Text(m.group(3), font=K.FONT, font_size=fs, color=color, weight=weight)
    e.next_to(a, RIGHT, buff=0.03).align_to(a, UP).shift(UP * 0.0)
    b.next_to(e, RIGHT, buff=0.06, aligned_edge=DOWN)
    b.align_to(a, DOWN)
    g = VGroup(a, e, b)
    ctx.rendered.append(raw)
    ctx.text_sizes.append((key, fs))
    g._key = key
    return g

# ------------------------------------------------------------------ T3 Vector

def _glyph(kind):
    """Neutral pictogram standing on y = 0, centred on x = 0 (no faces)."""
    ink, fill = INK2, "#243044"
    sw = 5
    if kind == "car":
        body = RoundedRectangle(corner_radius=0.22, width=2.6, height=0.8, fill_color=fill, fill_opacity=1,
                                stroke_color=ink, stroke_width=sw).move_to([0, 0.62, 0])
        cab = Polygon([-0.75, 0.95, 0], [-0.42, 1.55, 0], [0.55, 1.55, 0], [0.98, 0.95, 0], fill_color=fill,
                      fill_opacity=1, stroke_color=ink, stroke_width=sw)
        win = Polygon([-0.52, 1.0, 0], [-0.3, 1.4, 0], [0.42, 1.4, 0], [0.74, 1.0, 0], fill_color=ink, fill_opacity=0.35,
                      stroke_width=0)
        w1 = Circle(0.34, fill_color=K.BG, fill_opacity=1, stroke_color=ink, stroke_width=sw).move_to([-0.8, 0.34, 0])
        w2 = w1.copy().move_to([0.8, 0.34, 0])
        return VGroup(cab, win, body, w1, w2)
    if kind == "boulder":
        pts = [[-0.95, 0, 0], [-1.05, 0.5, 0], [-0.6, 1.1, 0], [0.15, 1.3, 0], [0.8, 0.95, 0], [1.05, 0.3, 0], [0.9, 0, 0]]
        g = Polygon(*pts, fill_color=fill, fill_opacity=1, stroke_color=ink, stroke_width=sw)
        g.round_corners(0.22)
        crack = VMobject(stroke_color=ink, stroke_width=3).set_stroke(opacity=0.6)
        crack.set_points_as_corners([[-0.2, 0.9, 0], [0.0, 0.55, 0], [-0.15, 0.25, 0]])
        return VGroup(g, crack)
    if kind == "person":
        head = Circle(0.26, fill_color=fill, fill_opacity=1, stroke_color=ink, stroke_width=sw).move_to([0, 1.76, 0])
        torso = RoundedRectangle(corner_radius=0.24, width=0.74, height=0.95, fill_color=fill, fill_opacity=1,
                                 stroke_color=ink, stroke_width=sw).move_to([0, 1.08, 0])
        legs = VGroup(*[RoundedRectangle(corner_radius=0.09, width=0.26, height=0.66, fill_color=fill, fill_opacity=1,
                                         stroke_color=ink, stroke_width=sw).move_to([dx, 0.33, 0]) for dx in (-0.17, 0.17)])
        arms = VGroup(*[Line([sx * 0.4, 1.42, 0], [sx * 0.62, 0.78, 0], color=ink, stroke_width=sw + 2) for sx in (-1, 1)])
        return VGroup(arms, legs, torso, head)
    raise KeyError(kind)


def build_T3(ctx):
    v = ctx.spec.get("params", {}).get("variant")
    if v:
        return {"newton": t3_newton, "spin": t3_spin, "cell": t3_cell, "belts": t3_belts, "tides": t3_tides}[v](ctx)
    P = ctx.spec.get("params", {})
    slide = float(P.get("glyph_slide", 1.3))
    alen = float(P.get("arrow_len", 1.3))
    ground_y, gh = -0.85, 0.34
    gs = float(P.get("glyph_scale", 1.25))
    top = ground_y + gh / 2
    gb = one(ctx, "ground_bar")
    bar = slab(-SX, SX, ground_y, gh)
    ctx.show(bar, gb["t"], run=0.6, rise=0.0, name="ground bar")
    ea = kit.arrow([1.2, -1.85, 0], [5.9, -1.85, 0], SKY)
    ctx.show(ea, gb["t"], run=0.6, rise=0.12, name="east arrow")
    east_lbl = ctx.text(keys(gb)[0], "heading", SKY).move_to([3.55, -2.6, 0])
    ctx.show_text(east_lbl, gb["t"] + 0.1, name="east")
    xs = {"car": -4.55, "boulder": -0.45, "person": 3.2}
    groups = []
    for cu in cues(ctx, "glyph_in"):
        kind = cu["args"]["glyph"]
        g = _glyph(kind).scale(gs, about_point=[0, 0, 0])
        g.move_to([xs[kind], top + g.height / 2, 0])
        ctx.show(g, cu["t"], run=0.6, rise=0.25, name=kind)
        front = g.get_right()[0] + 0.12
        arr = kit.arrow([front, top + 0.8 * gs, 0], [front + alen, top + 0.8 * gs, 0], SKY)
        ctx.mobs.append(arr)
        arr.set_stroke(opacity=0)
        arr.set_fill(SKY, opacity=0)
        groups.append((g, arr, front))
    sl = one(ctx, "slide_all")
    dur = float(sl.get("dur", 2.8))
    for g, arr, front in groups:
        ctx.add(sl["t"], drive(arr, kit.grow_arrow(front, top + 0.8 * gs, alen), 0.5, smooth))
        ctx.add(sl["t"] + 0.5, Travel(g, RIGHT * slide, dur - 0.5, smooth))
        ctx.add(sl["t"] + 0.5, Travel(arr, RIGHT * slide, dur - 0.5, smooth))
        final(ctx, _Shifted(g, slide), sl["t"], "glyph")
        final(ctx, _Shifted(arr, slide), sl["t"], "glyph arrow")
    lab = one(ctx, "label")
    kit.title_line(ctx, keys(lab)[0], lab["t"], role="title")

# ---- shot 06: Newton's first law

def t3_newton(ctx):
    tt = one(ctx, "title")
    kit.title_line(ctx, keys(tt)[0], tt["t"], role="title")
    # row 1: a block on a track
    bk = one(ctx, "block")
    track_y = 0.75
    track = slab(-SX, SX, track_y - 0.05, 0.1)
    ctx.show(track, bk["t"] - 0.0, run=0.5, rise=0.0, name="track")
    bh = 0.9
    block = RoundedRectangle(corner_radius=0.1, width=1.0, height=bh, fill_color=PANEL, fill_opacity=1, stroke_color=SKY,
                             stroke_width=K.STROKE["outline"]).move_to([-5.3, track_y + bh / 2, 0])
    my = track_y + bh / 2
    sarr = kit.arrow([-4.7, my, 0], [-3.35, my, 0], SKY)
    slbl = ctx.text(keys(bk)[0], "note", SKY).move_to([-4.0, my + 0.62, 0])
    mover = VGroup(block, sarr, slbl)
    ctx.show(mover, bk["t"], run=0.5, rise=0.0, until=None, name="block + speed arrow")
    ctx.reg[-1].kind = "gfx"
    ctx.reg.append(kit.Reg(slbl, bk["t"], None, "text", "east (block)", False))
    ctx.add(bk["t"], Travel(mover, RIGHT * 6.1, 2.4, linear))
    fc = one(ctx, "force")
    stop_dx = 0.9
    ctx.add(fc["t"], Travel(block, RIGHT * stop_dx, 0.9, ease_out_sine))
    ctx.hide(sarr, fc["t"], 0.5)
    ctx.hide(slbl, fc["t"], 0.5)
    ctx.reg[-1].t1 = fc["t"] + 0.5
    bx = -5.3 + 6.1 + stop_dx
    farr = kit.arrow([bx + 0.5 + 1.45, my, 0], [bx + 0.5 + 0.2, my, 0], AMBER, tip=0.3)
    ctx.show(farr, fc["t"], run=0.5, rise=0.0, slide=[0.4, 0, 0], name="force arrow")
    final(ctx, _Box([bx, my, 0], 1.0, bh), bk["t"], "block final")
    # row 2: stopped ground, air arrow above, sea arrow below, both carrying on east
    ay, gy, sy_ = 0.1, -0.5, -1.1
    ground = slab(-SX, SX, gy, 0.26)
    air_t, sea_t = one(ctx, "air"), one(ctx, "sea")
    ctx.show(ground, air_t["t"] - 0.4, run=0.5, rise=0.0, name="ground bar")
    for cu, y in ((air_t, ay), (sea_t, sy_)):
        lbl = kit.left_label(ctx, keys(cu)[0], cu["t"], -SX, y, role="label", color=INK, name=keys(cu)[0])
        a = kit.arrow([-4.2, y, 0], [-4.1, y, 0], SKY)
        ctx.mobs.append(a)
        a.set_stroke(opacity=0)
        ctx.add(cu["t"], drive(a, kit.grow_arrow(-4.2, y, 9.6), 1.0, smooth))
        final(ctx, kit.arrow([-4.2, y, 0], [5.4, y, 0], SKY), cu["t"], "arrow " + keys(cu)[0])
    # row 3: a bus brakes, the passenger dot keeps going east
    bs, br = one(ctx, "bus"), one(ctx, "brake")
    road_y = -2.75
    road = slab(-SX, SX, road_y - 0.05, 0.1)
    ctx.show(road, bs["t"], run=0.5, rise=0.0, name="road")
    bw, bhh = 2.5, 0.95
    bx0 = -4.6
    body = RoundedRectangle(corner_radius=0.22, width=bw, height=bhh, fill_color=PANEL, fill_opacity=1, stroke_color=INK2,
                            stroke_width=K.STROKE["outline"]).move_to([bx0, road_y + 0.3 + bhh / 2, 0])
    wins = VGroup(*[Rectangle(width=0.5, height=0.32, fill_color=INK2, fill_opacity=0.35, stroke_width=0).move_to(
        [bx0 - 0.85 + i * 0.85, road_y + 0.3 + bhh / 2 + 0.15, 0]) for i in range(3)])
    wheels = VGroup(*[Circle(0.28, fill_color=K.BG, fill_opacity=1, stroke_color=INK2, stroke_width=K.STROKE["outline"]).move_to(
        [bx0 + dx, road_y + 0.3, 0]) for dx in (-0.75, 0.75)])
    bus = VGroup(body, wins, wheels)
    bus_arrow = kit.arrow([bx0 + 1.45, road_y + 0.3 + bhh / 2, 0], [bx0 + 2.65, road_y + 0.3 + bhh / 2, 0], SKY)
    dot = Dot([bx0 - 0.1, road_y + 0.3 + bhh / 2 - 0.12, 0], radius=0.17, color=SUN)
    ctx.show(VGroup(bus, bus_arrow), bs["t"], run=0.5, rise=0.0, name="bus")
    ctx.show(dot, bs["t"], run=0.5, rise=0.0, name="passenger dot")
    run_dx = 4.4
    ctx.add(bs["t"], Travel(bus, RIGHT * run_dx, br["t"] - bs["t"], linear))
    ctx.add(bs["t"], Travel(bus_arrow, RIGHT * run_dx, br["t"] - bs["t"], linear))
    ctx.add(bs["t"], Travel(dot, RIGHT * run_dx, br["t"] - bs["t"], linear))
    ctx.hide(bus_arrow, br["t"], 0.35)
    ctx.add(br["t"], Travel(bus, RIGHT * 0.45, 0.4, ease_out_sine))
    ctx.add(br["t"], Travel(dot, RIGHT * 1.0, 0.4, ease_out_sine))
    final(ctx, _Box([bx0 + run_dx + 0.45, road_y + 0.3 + bhh / 2 - 0.15, 0], bw, bhh + 0.6), bs["t"], "bus final")
    bl = ctx.text(keys(bs)[0], "note", SKY).move_to([bx0 + 2.05, road_y - 0.0 + 0.0 + 0.05 - 0.0 + 0.0 - 0.0 + 0.0 - 0.0 + 0.0 - 0.0 + 0.0, 0])
    bl.move_to([bx0 + 2.05, -2.45, 0])
    ctx.reg.append(kit.Reg(bl, bs["t"], br["t"] + 0.35, "text", "east (bus)", False))
    ctx.mobs.append(bl)
    ctx.add(bs["t"], Reveal(bl, run_time=0.5, rise=0.0))
    ctx.add(bs["t"], Travel(bl, RIGHT * run_dx, br["t"] - bs["t"], linear))
    ctx.hide(bl, br["t"], 0.35)

# ---- shot 14: the stop is not final

def t3_spin(ctx):
    """Shot 14 (look spec v1) on G-horizon: a section through the outer Earth, read top to bottom as air (sky), sea,
    ground and, below a depth gap, the core. Band edges come from finish-params.json (G-horizon), so the rows sit in
    their bands. Air, sea and core arrows point east from their cues; on 'hand' each hands the same share back and the
    ground arrow grows by the sum of the three (the total drawn is unchanged), 'ground: stopped' fades as it starts."""
    import json as _json
    from pathlib import Path as _P
    bands = _json.loads((_P(__file__).resolve().parent / "finish-params.json").read_text())["grounds"]["G-horizon"]["bands"]
    yu = lambda row: (K.HEIGHT_PX / 2 - row) / K.PX_PER_UNIT
    sea_top, ground_top, gap_top = yu(bands["sea_top"]), yu(bands["ground_top"]), yu(bands["gap_top"])
    gr = one(ctx, "ground")
    nf, sv = one(ctx, "not_final"), one(ctx, "spin_label")
    rows = {"arrow_air": (sea_top + 0.45), "arrow_sea": (sea_top + ground_top) / 2,
            "arrow_core": gap_top - 0.5}
    y_ground = (ground_top + gap_top) / 2
    xs, xe, share = -4.3, 4.9, 1.1
    gl = kit.left_label(ctx, "ground", gr["t"], -SX + 0.1, y_ground, role="note", color=INK2, name="ground: stopped")
    for k in keys(gr):
        if k != "ground":
            sc = ctx.text(k, "credit", INK2).move_to([0, 1.25, 0])
            ctx.show_text(sc, gr["t"], rise=0.0, name="schematic")
    hero = ctx.text(keys(nf)[0], "hero", AMBER).move_to([0, 2.42, 0])
    ctx.show_text(hero, nf["t"], name="not final")
    kit.title_line(ctx, keys(sv)[0], sv["t"], role="heading", y=1.72, name="spin cannot vanish")
    st, lb = one(ctx, "ground_arrow_start"), one(ctx, "ground_arrow_label")
    t_hand, d_hand = st["t"] + 0.4, 1.6
    arrows = []
    for act, y in rows.items():
        cu = one(ctx, act)
        kit.left_label(ctx, keys(cu)[0], cu["t"], -SX + 0.1, y, role="label", name=keys(cu)[0])
        a = kit.arrow([xs, y, 0], [xs + 0.1, y, 0], SKY)
        ctx.mobs.append(a)
        a.set_stroke(opacity=0)
        ctx.add(cu["t"], drive(a, kit.grow_arrow(xs, y, xe - xs), 1.0, smooth))
        def give(m, al, y=y):
            if al <= 0:
                return
            L = (xe - xs) - share * al
            m.become(kit.arrow([xs, y, 0], [xs + L, y, 0], SKY, K.STROKE["arrow"], 0.34))
        ctx.add(t_hand, drive(a, give, d_hand, smooth))
        final(ctx, kit.arrow([xs, y, 0], [xe, y, 0], SKY), cu["t"], "arrow " + keys(cu)[0])
        arrows.append(a)
    ctx.hide(gl, st["t"], run=0.4)
    ga = kit.arrow([xs, y_ground, 0], [xs + 0.1, y_ground, 0], SKY)
    ctx.mobs.append(ga)
    ga.set_stroke(opacity=0)
    ctx.add(t_hand, drive(ga, kit.grow_arrow(xs, y_ground, 3 * share), d_hand, smooth))
    ctx.reg.append(kit.Reg(kit.arrow([xs, y_ground, 0], [xs + 3 * share, y_ground, 0], SKY), t_hand, None, "gfx",
                           "ground arrow", True))
    kit.left_label(ctx, keys(lb)[0], lb["t"], xs + 3 * share + 0.45, y_ground, role="label", color=INK, name="spin is conserved")

# ---- shot 33: the one textbook cell

def t3_cell(ctx):
    tt = one(ctx, "title")
    kit.title_line(ctx, keys(tt)[0], tt["t"], role="title")
    C = np.array([-6.0, -3.0, 0.0])
    R = 4.6
    def P(r, deg):
        a = math.radians(deg)
        return C + np.array([r * math.cos(a), r * math.sin(a), 0])
    tb = one(ctx, "textbook_label")
    sector = Sector(radius=R, start_angle=0, angle=math.pi / 2, fill_color="#16314A", fill_opacity=1,
                    stroke_color=K.EARTH_EDGE, stroke_width=K.STROKE["line"]).move_to(C, aligned_edge=DOWN + LEFT)
    sector.shift(C - np.array([sector.get_left()[0], sector.get_bottom()[1], 0]))
    ctx.show(sector, tb["t"], run=0.6, rise=0.0, name="planet quarter")
    # the textbook label; when rotation is switched off its words 'no rotation' turn amber (the one takeaway colour of the shot)
    ro = one(ctx, "rotation_off")
    label = ctx.text(keys(tb)[0], "note", INK, width=5.8)
    label.move_to([0.45 + label.width / 2, 1.6 - label.height / 2, 0])
    ctx.show_text(label, tb["t"] + 0.2, name="textbook label")
    hi = ctx.text(keys(tb)[0], "note", INK, width=5.8)
    hi.move_to(label.get_center())
    sub = kit.part(hi, "no rotation")
    for m in hi.family_members_with_points():
        m.set_opacity(0)
    sub.set_color(AMBER).set_opacity(1)
    ctx.rendered.pop()
    ctx.text_sizes.pop()
    ctx.mobs.append(hi)
    ctx.add(ro["t"], Reveal(hi, run_time=0.6, rise=0.0))
    ctx.reg.append(kit.Reg(hi, ro["t"], None, "gfx", "no rotation highlight", True))
    # the single cell: up at the equator, poleward aloft, down at the pole, back along the surface
    lp = one(ctx, "loop")
    r_hi, r_lo = R + 0.85, R + 0.3
    parts = VGroup()
    up_arc = Arc(radius=r_hi, start_angle=math.radians(15), angle=math.radians(60), color=SKY, stroke_width=K.STROKE["arrow"]).shift(C)
    up_arc.add_tip(tip_length=0.34)
    back = Arc(radius=r_lo, start_angle=math.radians(75), angle=-math.radians(60), color=SKY, stroke_width=K.STROKE["arrow"]).shift(C)
    back.add_tip(tip_length=0.34)
    rise = kit.arrow(P(r_lo, 4.5), P(r_hi, 4.5), SKY, tip=0.3)
    sink = kit.arrow(P(r_hi, 85.5), P(r_lo, 85.5), SKY, tip=0.3)
    parts.add(up_arc, back, rise, sink)
    ctx.show(parts, lp["t"], run=0.6, rise=0.0, name="cell loop")
    en = one(ctx, "end_label")
    sp = ctx.text(keys(en)[0], "label", INK2, width=5.8)
    sp.move_to([0.45 + sp.width / 2, -0.9 - sp.height / 2, 0])
    ctx.show_text(sp, en["t"], name="back and forth")
    pe, ee = one(ctx, "pole_end"), one(ctx, "equator_end")
    cap = Arc(radius=R, start_angle=math.radians(72), angle=math.radians(18), color=INK, stroke_width=22).shift(C)
    ctx.show(cap, pe["t"], run=0.5, rise=0.0, name="pole end")
    ring_e = Circle(radius=0.3, color=AMBER, stroke_width=K.STROKE["line"]).move_to(P((r_hi + r_lo) / 2, 4.5))
    ring_p = Circle(radius=0.3, color=INK, stroke_width=K.STROKE["line"]).move_to(P((r_hi + r_lo) / 2, 85.5))
    ctx.show(ring_p, pe["t"], run=0.5, rise=0.0, name="ring-mark: pole ring")
    ctx.show(ring_e, ee["t"], run=0.5, rise=0.0, name="ring-mark: equator ring")

# ---- shot 35: today's wind belts, one plain disc (plan v4 amendment 2)

def _band_polygon(cx, cy, r, y0, y1, fill, n=24):
    """The part of a disc of radius r between the heights y0 < y1 (relative to its centre), as a closed polygon."""
    def x_at(y):
        return math.sqrt(max(r * r - y * y, 0.0))
    ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    right = [[cx + x_at(y), cy + y, 0] for y in ys]
    left = [[cx - x_at(y), cy + y, 0] for y in reversed(ys)]
    return Polygon(*(right + left), fill_color=fill, fill_opacity=1, stroke_width=0)


def t3_belts(ctx):
    """A plain disc with evenly spaced, unlabelled latitude bands tagged 'schematic', a turn arrow round its axis, then the
    bands dim (they stay) and the line appears. No wind arrows, cells, band names, numbers or second pattern."""
    kit.ambient_background(ctx, ctx.dur, seed=5)
    hd, dc, tn, dm, ln = (one(ctx, a) for a in ("heading", "disc", "turn", "dim", "line"))
    kit.title_line(ctx, keys(hd)[0], hd["t"], role="title")
    n_bands = int(ctx.spec["params"].get("n_bands", 9))
    cx, cy, R = -1.5, -0.55, 1.45
    shades = (K.EARTH, "#3A83BD")
    bands = VGroup(*[_band_polygon(cx, cy, R, -R + 2 * R * i / n_bands, -R + 2 * R * (i + 1) / n_bands, shades[i % 2])
                     for i in range(n_bands)])
    rim = Circle(radius=R, fill_opacity=0, stroke_color=K.EARTH_EDGE, stroke_width=K.STROKE["line"]).move_to([cx, cy, 0])
    axis = kit.Line([cx, cy - R - 0.4, 0], [cx, cy + R + 0.95, 0], color=LINEC, stroke_width=K.STROKE["axis"])
    disc = VGroup(bands, rim, axis)
    ctx.show(disc, dc["t"], run=0.6, rise=0.0, name="planet disc with bands")
    tg = ctx.text(keys(dc)[0], "credit", INK2)
    tg.move_to([cx + R + 0.35 + tg.width / 2, cy - R * 0.55, 0])
    ctx.show_text(tg, dc["t"] + 0.2, name="schematic")
    # the turn arrow: an open ring round the axis above the pole, seen at a slant, with its head on the near side
    ex, ey, ea, eb = cx, cy + R + 0.5, 1.25, 0.3
    th = np.radians(np.linspace(-35, 270, 60))
    pts = [[ex + ea * math.cos(a), ey + eb * math.sin(a), 0] for a in th]
    ring = VMobject(stroke_color=SKY, stroke_width=K.STROKE["arrow"], fill_opacity=0)
    ring.set_points_smoothly(np.array(pts))
    d = np.array(pts[-1]) - np.array(pts[-4])
    d = d / np.linalg.norm(d)
    nrm = np.array([-d[1], d[0], 0.0])
    tip = np.array(pts[-1]) + d * 0.1
    head = Polygon(tip + d * 0.3, tip - d * 0.05 + nrm * 0.17, tip - d * 0.05 - nrm * 0.17, fill_color=SKY, fill_opacity=1,
                   stroke_color=SKY, stroke_width=1)
    turn = VGroup(ring, head)
    ctx.show(turn, tn["t"], run=0.6, rise=0.0, name="turn arrow round the axis")
    lab = ctx.text(keys(tn)[0], "label", INK)
    lab.move_to([ex + ea + 0.55 + lab.width / 2, ey, 0])
    ctx.show_text(lab, tn["t"] + 0.2, name="the planet's turning")
    # the bands dim but stay; the arrow and the rim stay as they are
    ctx.dim(bands, dm["t"], to=0.35, run=0.6)
    kit.title_line(ctx, keys(ln)[0], ln["t"], role="label", y=-2.85, width=12.4, name="the line")


# ---- shot 62: tides brake the spin (pole-on)

def t3_tides(ctx):
    ea = one(ctx, "earth")
    C = np.array([-1.35, -0.6, 0.0])
    R = 1.9
    def P(r, deg):
        a = math.radians(deg)
        return C + np.array([r * math.cos(a), r * math.sin(a), 0])
    disc = Circle(radius=R, fill_color=K.EARTH, fill_opacity=1, stroke_color=K.EARTH_EDGE, stroke_width=K.STROKE["line"]).move_to(C)
    pole = Dot(C, radius=0.09, color=INK)
    meridian = VGroup(Line(C, P(R, 0), color=INK, stroke_width=K.STROKE["line"]), Dot(P(R * 0.8, 0), radius=0.16, color=INK))
    spin = Arc(radius=R + 0.95, start_angle=math.radians(125), angle=math.radians(75), color=SKY, stroke_width=K.STROKE["arrow"]).shift(C)
    spin.add_tip(tip_length=0.34)
    ctx.show(VGroup(disc, pole, meridian, spin), ea["t"], run=0.6, rise=0.0, name="turning earth")
    ctx.add(ea["t"], drive(meridian, lambda m, a: m.become(VGroup(
        Line(C, P(R, 360 * a * 0.55), color=INK, stroke_width=K.STROKE["line"]),
        Dot(P(R * 0.8, 360 * a * 0.55), radius=0.16, color=INK))), ctx.dur, linear))
    ta = one(ctx, "tide_arrows")
    arrows = VGroup()
    for ang, d in ((38, -1), (-38, 1), (142, 1), (-142, -1)):      # flow runs toward the Moon axis (0 and 180 deg)
        arc = Arc(radius=R + 0.32, start_angle=math.radians(ang), angle=math.radians(d * 26), color=SKY,
                  stroke_width=K.STROKE["arrow"]).shift(C)
        arc.add_tip(tip_length=0.3)
        arrows.add(arc)
    ctx.show(arrows, ta["t"], run=0.6, rise=0.0, name="tide-flow arrows")
    br = one(ctx, "brake")
    brake = Arc(radius=R + 0.75, start_angle=math.radians(290), angle=-math.radians(75), color=AMBER, stroke_width=K.STROKE["arrow"]).shift(C)
    brake.add_tip(tip_length=0.34)
    ctx.show(brake, br["t"], run=0.6, rise=0.0, name="brake arrow")
    mo = one(ctx, "moon")
    mc = np.array([4.1, -0.6, 0.0])
    moon = Circle(radius=0.62, fill_color="#8E97A3", fill_opacity=1, stroke_color="#C9D0D8", stroke_width=K.STROKE["outline"]).move_to(mc)
    link = kit.guide_line(C + RIGHT * (R + 0.9), mc + LEFT * 0.8, INK2, dashed=True, width=K.STROKE["thin"] + 1)
    ctx.show(VGroup(moon, link), mo["t"], run=0.6, rise=0.0, name="moon marker")
    bl = ctx.text(keys(mo)[0], "label", INK, width=3.4).move_to(mc + DOWN * 1.35)
    ctx.show_text(bl, mo["t"] + 0.2, name="biggest influence")
    lb = one(ctx, "label")
    kit.title_line(ctx, keys(lb)[0], lb["t"], role="title", color=AMBER, weight=BOLD)   # the shared title place (x 0, y 2.4)


# ------------------------------------------------------------------ T7 Comparison

def build_T7(ctx):
    v = ctx.spec.get("params", {}).get("variant")
    if v:
        return {"speeds": t7_speeds, "zoom": t7_zoom, "sum": t7_sum, "moon": t7_moon, "daybars": t7_daybars,
                "timescale": t7_timescale, "line": t7_line}[v](ctx)
    return t7_ratio(ctx)

# ---- shot 11: escape speed against the equator's speed

def t7_ratio(ctx):
    """Shot 11 (look spec v1): two lit bars on one zero rule, drawn in the true ratio. The base picture (zero rule, both
    empty slots) is there from frame 0. The long bar grows; on 'twenty-four' it is divided into 24 equal blocks, each the
    length of the short bar, while the hero figure counts the blocks; the short bar grows; on 'equator' a copy of the
    short bar lifts onto the first block (the short bar repeats along the long one)."""
    ch = ctx.spec["chart"]
    bars = {b["id"]: b for b in ch["bars"]}
    ratio = bars["escape"]["value"] / bars["ground"]["value"]
    n_rep = int(round(ratio))
    x0, Lmax, h = -5.9, 11.8, 0.8
    y_long, y_short = 0.75, -1.85
    short_len = Lmax / ratio
    t_title = one(ctx, "title")
    kit.title_line(ctx, keys(t_title)[0], t_title["t"], role="title", y=2.3)
    stop = dict(stroke_color=K.STOPPED, stroke_width=K.STROKE["thin"], fill_opacity=0)
    zero = kit.Line([x0, y_long + h / 2 + 0.3, 0], [x0, y_short - h / 2 - 0.25, 0], color=INK2, stroke_width=K.STROKE["axis"])
    ctx.base(zero, name="zero rule")
    ctx.base(Rectangle(width=Lmax, height=h, **stop).move_to([x0 + Lmax / 2, y_long, 0]), name="escape slot")
    ctx.base(Rectangle(width=short_len, height=h, **stop).move_to([x0 + short_len / 2, y_short, 0]), name="ground slot")
    bl = [c for c in cues(ctx, "bar") if c["args"]["bar"] == "escape"][0]
    bs = [c for c in cues(ctx, "bar") if c["args"]["bar"] == "ground"][0]
    kit.left_label(ctx, keys(bl)[0], bl["t"], x0 + 0.25, y_long + h / 2 + 0.42, name="escape speed")
    long_bar = kit.lit_bar(x0, y_long, 1e-3, h, K.DATA)
    ctx.mobs.append(long_bar)
    ctx.add(bl["t"], drive(long_bar, kit.grow_lit_bar(x0, y_long, Lmax, h, K.DATA), 1.2, smooth))
    ctx.reg.append(kit.Reg(kit.lit_bar(x0, y_long, Lmax, h, K.DATA), bl["t"], None, "gfx", "escape bar", True))
    # 'twenty-four': the long bar divides into n_rep equal blocks, one after another, while the figure counts them
    bk = one(ctx, "bracket")
    sweep = 1.1
    seps = VGroup(*[Rectangle(width=0.035, height=h, stroke_width=0, fill_color=K.BG, fill_opacity=1).move_to(
        [x0 + k * short_len, y_long, 0]) for k in range(1, n_rep)])
    seps.set_opacity(0)
    ctx.mobs.append(seps)
    def show_seps(m, a):
        k = int(a * (n_rep - 1) + 1e-9)
        for i, sp in enumerate(m):
            sp.set_fill(opacity=0.85 if i < k else 0)
    ctx.add(bk["t"], drive(seps, show_seps, sweep, linear))
    hero = ctx.figure(keys(bk)[0], "hero", AMBER)          # the plan string, the figure the count ends on
    anchor = np.array([x0 + Lmax, y_long - h / 2 - 0.62 - hero.height / 2, 0])
    hero.move_to(anchor + LEFT * hero.width / 2)
    unit = re.sub(r"^\s*\d+", "", ctx.s[keys(bk)[0]])
    counts = VGroup()
    for k in range(1, n_rep):                              # the count of blocks laid so far: k of n_rep, true at its frame
        m = kit.MarkupText(f'<span font_family="{K.FONT_DISPLAY}" weight="700" font_features="tnum">{k}</span>'
                           f'<span font_family="{K.FONT}" weight="500" size="{int(K.UNIT_SCALE * 100)}%">'
                           f'{K.THIN_SPACE}{kit._esc(unit.strip())}</span>', font=K.FONT_DISPLAY,
                           font_size=K.ROLE_SIZE["hero"], color=AMBER)
        m.move_to(anchor + LEFT * m.width / 2)
        counts.add(m)
    counts.set_opacity(0)
    ctx.mobs.append(counts)
    def run_count(m, a):
        k = int(a * (n_rep - 1) + 1e-9)
        for i, c in enumerate(m):
            c.set_opacity(1.0 if (i == k - 1 and a < 1) else 0.0)
    ctx.add(bk["t"], drive(counts, run_count, sweep, linear))
    ctx.mobs.append(hero)
    hero.set_opacity(0)
    ctx.add(bk["t"] + sweep, drive(hero, lambda m, a: m.set_opacity(1.0 if a > 0 else 0.0), 0.04, linear))
    ctx.reg.append(kit.Reg(hero, bk["t"], None, "text", "24 x", True, run=sweep))
    # the short bar, then a copy of it lifting onto the first block
    kit.left_label(ctx, keys(bs)[0], bs["t"], x0 + 0.25, y_short + h / 2 + 0.42, name="ground speed")
    sb = kit.lit_bar(x0, y_short, 1e-3, h, K.DATA)
    ctx.mobs.append(sb)
    ctx.add(bs["t"], drive(sb, kit.grow_lit_bar(x0, y_short, short_len, h, K.DATA), 0.6, smooth))
    ctx.reg.append(kit.Reg(kit.lit_bar(x0, y_short, short_len, h, K.DATA), bs["t"], None, "gfx", "ground bar", True))
    zr = one(ctx, "align_zero")
    ghost = Rectangle(width=short_len, height=h, stroke_color=INK, stroke_width=K.STROKE["outline"], fill_opacity=0
                      ).move_to([x0 + short_len / 2, y_short, 0])
    ghost.set_stroke(opacity=0)
    ctx.mobs.append(ghost)
    def lift(m, a):
        m.move_to([x0 + short_len / 2, y_short + (y_long - y_short) * a, 0])
        m.set_stroke(opacity=min(1.0, a * 4))
    ctx.add(zr["t"], drive(ghost, lift, 0.7, smooth))
    ctx.add(zr["t"], drive(zero, lambda m, a: m.set_stroke(color=INK if a > 0 else INK2, opacity=1.0), 0.3, linear))

# ---- shot 10: two speeds from zero

def t7_speeds(ctx):
    ch = ctx.spec["chart"]
    v = {b["id"]: b["value"] for b in ch["bars"]}
    x0, L = -5.9, 11.8
    unit = L / ch["axis_max"]
    h = 0.8
    y_eq, y_w, y_ax = 1.35, -1.85, -2.7
    ax = one(ctx, "axis")
    k_zero, k_unit = keys(ax)
    axis = kit.Line([x0, y_ax, 0], [x0 + L, y_ax, 0], color=INK2, stroke_width=K.STROKE["axis"])
    ticks = VGroup(*[kit.Line([x, y_ax, 0], [x, y_ax - 0.18, 0], color=INK2, stroke_width=K.STROKE["axis"]) for x in (x0, x0 + L)])
    ctx.show(VGroup(axis, ticks), ax["t"], run=0.6, rise=0.0, name="axis")
    z = ctx.text(k_zero, "note", INK2).move_to([x0, y_ax - 0.55, 0])
    ctx.show_text(z, ax["t"], name="axis zero")
    kit.right_label(ctx, k_unit, ax["t"], x0 + L, y_ax - 0.55, role="note", color=INK2, name="axis unit")
    rule = kit.Line([x0, y_eq + h / 2 + 0.1, 0], [x0, y_ax, 0], color=INK2, stroke_width=K.STROKE["axis"])
    ctx.show(rule, ax["t"], run=0.6, rise=0.0, name="zero rule")
    bars = {c["args"]["bar"]: c for c in cues(ctx, "bar")}
    ce, cw = bars["equator"], bars["wind"]
    kit.left_label(ctx, keys(ce)[0], ce["t"], x0 + 0.2, y_eq + 0.85, name="equator label")
    mk_bar(ctx, ce["t"], x0, y_eq, v["equator"] * unit, h, SKY, 1.4, "equator bar")
    kit.left_label(ctx, keys(cw)[0], cw["t"], x0 + 0.2, y_w + 0.8, role="note", name="wind label", width=12.2)
    mk_bar(ctx, cw["t"], x0, y_w, v["wind"] * unit, h, SKY, 1.0, "wind bar")
    bk, cd = one(ctx, "bracket"), one(ctx, "card")
    br, bt = kit.ratio_brace(ctx, bk["t"], x0, x0 + v["equator"] * unit, y_eq - h / 2, keys(bk)[0], role="title", until=cd["t"] + 0.4)
    mark = kit.guide_line([x0 + v["wind"] * unit, y_eq - h / 2, 0], [x0 + v["wind"] * unit, y_eq - h / 2 - 0.55, 0], AMBER, dashed=True,
                          width=K.STROKE["line"])
    ctx.show(mark, bk["t"], run=0.5, rise=0.0, until=cd["t"] + 0.4, name="100 m/s mark")
    for m in (br, bt, mark):
        ctx.hide(m, cd["t"], 0.3)
    ct = ctx.text(keys(cd)[0], "title", INK, weight=NORMAL).move_to([0, 0.3, 0])
    card = kit.pill(ct, 0.5, 0.26, PANEL, LINEC, radius=0.3, stroke_width=K.STROKE["outline"])
    ctx.show(card, cd["t"] + 0.3, run=0.6, rise=0.2, name="card")
    ctx.reg.append(kit.Reg(ct, cd["t"] + 0.3, None, "text", "card text", True))
    # the word 'forecast' is emphasised, not struck out: a strike line over a word reads as a mistake. The word turns amber
    # and a rule is drawn under it (an emphasis mark, the reading of the plan's 'forecast' beat that cannot be taken for an error).
    em = one(ctx, "emphasis")
    word = kit.part(ct, "forecast")
    un_y = word.get_bottom()[1] - 0.12
    un_a, un_b = np.array([word.get_left()[0], un_y, 0.0]), np.array([word.get_right()[0], un_y, 0.0])
    un = kit.Line(un_a, un_b, color=AMBER, stroke_width=K.STROKE["arrow"]).set_stroke(opacity=0)
    ctx.mobs.append(un)
    def un_fn(m, al):
        m.put_start_and_end_on(un_a, un_a + (un_b - un_a) * max(al, 0.02))
        m.set_stroke(AMBER, opacity=min(1, al * 10))
    ctx.add(em["t"], drive(un, un_fn, 0.5, smooth))
    ctx.add(em["t"], drive(word, lambda m, al: m.set_color(_mix(INK, AMBER, al)), 0.5, smooth))
    ctx.reg.append(kit.Reg(un, em["t"], None, "gfx", "underline: emphasis rule", True))

def _mix(c0, c1, a):
    """Hex colour between two hex colours (a in 0..1)."""
    f = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * a):02X}" for x, y in zip(f(c0), f(c1)))

# ---- shot 12: the weight rise on a zoomed axis

def t7_zoom(ctx):
    P = ctx.spec["params"]
    rise, zmax = float(P["rise_percent"]), float(P["zoom_axis_percent"])
    x0, L = -5.9, 11.8
    fb, gl, wl, zm, rl = (one(ctx, a) for a in ("full_bar", "ground_label", "weight_label", "zoom", "rise_label"))
    y_bar, h = 1.45, 0.8
    mk_bar(ctx, fb["t"], x0, y_bar, L, h, SKY, 1.2, "weight bar")
    ground = slab(x0, x0 + L, 0.85, 0.14)
    ctx.show(ground, fb["t"] + 0.2, run=0.5, rise=0.0, name="ground line")
    kit.left_label(ctx, keys(gl)[0], gl["t"], x0, 0.5, role="note", color=INK2, name="ground held still")
    kit.left_label(ctx, keys(wl)[0], wl["t"], x0, y_bar + 0.95, name="weight label")
    # zoom: a frame on the end of the bar, two connectors, a panel with its own labelled axis
    fx, fw, fh = 5.55, 0.7, 1.3
    frame = Rectangle(width=fw, height=fh, stroke_color=AMBER, stroke_width=K.STROKE["line"], fill_opacity=0).move_to([fx, y_bar, 0])
    p_top, p_bot = -0.3, -3.05
    panel = RoundedRectangle(corner_radius=0.15, width=11.8, height=p_top - p_bot, fill_color=PANEL, fill_opacity=1,
                             stroke_color=AMBER, stroke_width=K.STROKE["outline"]).move_to([0, (p_top + p_bot) / 2, 0])
    c1 = kit.guide_line([fx - fw / 2, y_bar - fh / 2, 0], [-5.9, p_top, 0], AMBER, dashed=True, width=K.STROKE["axis"], opacity=0.8)
    c2 = kit.guide_line([fx + fw / 2, y_bar - fh / 2, 0], [5.9, p_top, 0], AMBER, dashed=True, width=K.STROKE["axis"], opacity=0.8)
    ctx.show(VGroup(frame, c1, c2), zm["t"], run=0.6, rise=0.0, name="zoom frame")
    ctx.show(panel, zm["t"] + 0.1, run=0.6, rise=0.0, name="zoom panel")
    ax_y, ax0, axL = -2.15, -5.4, 10.8
    axis = kit.Line([ax0, ax_y, 0], [ax0 + axL, ax_y, 0], color=INK2, stroke_width=K.STROKE["axis"])
    tk = VGroup(*[kit.Line([ax0 + axL * f, ax_y, 0], [ax0 + axL * f, ax_y - 0.16, 0], color=INK2, stroke_width=K.STROKE["axis"])
                  for f in (0, 0.25, 0.5, 0.75, 1.0)])
    ctx.show(VGroup(axis, tk), zm["t"] + 0.2, run=0.6, rise=0.0, name="zoom axis")
    zl = ctx.text(keys(zm)[0], "note", INK2).move_to([0, -2.72, 0])
    ctx.show_text(zl, zm["t"] + 0.2, name="zoomed label")
    mk_bar(ctx, zm["t"] + 0.6, ax0, -1.45, axL * rise / zmax, 0.6, AMBER, 1.0, "rise bar")
    kit.left_label(ctx, keys(rl)[0], rl["t"], ax0, -0.75, color=AMBER, name="third of a percent")

# ---- shot 25: the check sum for today's Earth

def t7_sum(ctx):
    share = float(ctx.spec["params"]["drift_share"])
    x0, L = -5.9, 11.8
    L2 = L * share
    L1 = L - L2
    bd, bsn, sm, ck = (one(ctx, a) for a in ("bar_drift", "bar_spin", "sum_bar", "check"))
    h = 0.75
    y1, y2, y3 = 1.5, 0.05, -1.65
    kit.right_label(ctx, keys(bd)[0], bd["t"], x0 + L, y1 + 0.78, name="the Sun's drift")
    mk_bar(ctx, bd["t"], x0 + L1, y1, L2, h, SUN, 0.8, "drift bar")
    kit.left_label(ctx, keys(bsn)[0], bsn["t"], x0, y2 + 0.78, name="today's spin")
    mk_bar(ctx, bsn["t"], x0, y2, L1, h, SKY, 1.2, "spin bar")
    mk_bar(ctx, sm["t"], x0, y3, L1, 0.95, SKY, 0.8, "sum bar spin part")
    mk_bar(ctx, sm["t"] + 0.8, x0 + L1, y3, L2, 0.95, SUN, 0.4, "sum bar drift part")
    kit.left_label(ctx, keys(sm)[0], sm["t"] + 0.2, x0, y3 - 0.95, name="24-hour day")
    cm = kit.check_mark(x0 + 3.9, y3 - 1.0, 0.9, INK, K.STROKE["arrow"] + 2)
    pts = cm.points.copy()
    ctx.mobs.append(cm)
    cm.set_stroke(opacity=0)
    ctx.add(ck["t"], drive(cm, lambda m, a: (m.set_points(pts), m.pointwise_become_partial(VMobject().set_points(pts), 0, max(a, 0.01)),
                                             m.set_stroke(INK, opacity=min(1, a * 10))), 0.6, smooth))
    ctx.reg.append(kit.Reg(cm, ck["t"], None, "gfx", "check mark", True))

# ---- shot 30: the Moon's long day and its temperatures

def t7_moon(ctx):
    tt, mo, cp, db, dl, tf, lmin, lmax = (one(ctx, a) for a in ("title", "moon", "caption", "day_bar", "day_label", "temp_frame",
                                                                "label_min", "label_max"))
    kit.title_line(ctx, keys(tt)[0], tt["t"], role="title")
    mc = np.array([-4.2, 0.2, 0.0])
    moon = Circle(radius=1.5, fill_color="#8E97A3", fill_opacity=1, stroke_color="#C9D0D8", stroke_width=K.STROKE["outline"]).move_to(mc)
    ctx.show(moon, mo["t"], run=0.6, rise=0.0, name="Moon disc")
    kit.title_line(ctx, keys(cp)[0], cp["t"], role="label", color=INK2, y=-1.85, width=3.8, name="almost no air")
    ctx.reg[-1].mob.move_to([mc[0], -1.85, 0])
    xl, L = -1.8, 7.7
    mk_bar(ctx, db["t"], xl, 0.7, L, 0.8, SKY, 1.2, "day bar")
    kit.left_label(ctx, keys(dl)[0], dl["t"], xl, 1.5, name="day label")
    frame = slab(xl, xl + L, -1.2, 0.8, fill="#55627A", stroke=INK2)
    ctx.show(frame, tf["t"], run=0.6, rise=0.0, name="temperature bar")
    kit.left_label(ctx, keys(tf)[0], tf["t"] + 0.1, xl, -0.45, role="note", color=INK2, name="at the Moon's equator")
    kit.left_label(ctx, keys(lmin)[0], lmin["t"], xl, -2.1, role="heading", color=INK, name="-178 C")
    kit.right_label(ctx, keys(lmax)[0], lmax["t"], xl + L, -2.1, role="heading", color=INK, name="+117 C")

# ---- shot 32: two day bars

def t7_daybars(ctx):
    ratio = float(ctx.spec["params"]["scale_ratio"])
    bm, be, bk, tx, cp = (one(ctx, a) for a in ("bar_moon", "bar_earth", "bracket", "text", "caption"))
    x0, L = -4.6, 10.5
    h = 0.8
    y_m, y_e = 1.3, -0.6
    for y, col in ((y_m, "#8E97A3"), (y_e, K.EARTH)):
        ic = Circle(radius=0.5, fill_color=col, fill_opacity=1, stroke_color="#C9D0D8" if col != K.EARTH else K.EARTH_EDGE,
                    stroke_width=K.STROKE["outline"]).move_to([-5.55, y, 0])
        ctx.show(ic, 0.0, run=0.6, rise=0.0, name="icon")
    ml = L / ratio
    mk_bar(ctx, bm["t"], x0, y_m, ml, h, SKY, 0.8, "Moon day bar")
    kit.left_label(ctx, keys(bm)[0], bm["t"] + 0.2, x0 + ml + 0.3, y_m, name="Moon day")
    mk_bar(ctx, be["t"], x0, y_e, L, h, SKY, 1.4, "Earth day bar")
    kit.left_label(ctx, keys(be)[0], be["t"] + 0.3, x0, y_e + 0.8, name="a year")
    kit.ratio_brace(ctx, bk["t"], x0, x0 + L, y_e - h / 2, keys(bk)[0])
    kit.title_line(ctx, keys(tx)[0], tx["t"], role="title")
    kit.title_line(ctx, keys(cp)[0], cp["t"], role="heading", color=INK2, y=-3.0, name="a sense of scale only")

# ---- shot 39: the limiting-case timescale

def t7_timescale(ctx):
    tg, sr, wd, fl, mk = (one(ctx, a) for a in ("tag", "source", "words", "fill", "marker"))
    x0, L = -5.9, 11.8
    k_tag, k_zero = keys(tg)[:2]          # fix pass 1: the tag cue may also carry the scale label (pictures path draws it)
    ttxt = ctx.text(k_tag, "note", INK).move_to([0, 2.35, 0])
    pl = kit.pill(ttxt, 0.45, 0.22, PANEL, AMBER, radius=0.3, stroke_width=K.STROKE["outline"])
    ctx.show(pl, tg["t"], run=0.5, rise=0.0, name="limiting case tag")
    ctx.reg.append(kit.Reg(ttxt, tg["t"], None, "text", "limiting case tag text", True))
    y = -0.6
    track = slab(x0, x0 + L, y, 0.9, fill=PANEL, stroke=LINEC)
    ctx.show(track, tg["t"], run=0.5, rise=0.0, name="timescale track")
    tk = VGroup(*[kit.Line([x, y - 0.45, 0], [x, y - 0.75, 0], color=INK2, stroke_width=K.STROKE["axis"]) for x in (x0, x0 + L)])
    ctx.show(tk, tg["t"], run=0.5, rise=0.0, name="end ticks")
    z = ctx.text(k_zero, "heading", INK).move_to([x0, y - 1.15, 0])
    ctx.show_text(z, tg["t"], name="zero")
    kit.left_label(ctx, keys(sr)[0], sr["t"], x0, -2.9, role="note", color=INK2, name="source")
    w = ctx.text(keys(wd)[0], "title", INK).move_to([0, 0.95, 0])
    ctx.show_text(w, wd["t"], name="no motion in the core")
    dur = ctx.dur - fl["t"] - 0.1
    mk_bar(ctx, fl["t"], x0, y, L, 0.9, SKY, dur, "timescale fill")
    kit.right_label(ctx, keys(mk)[0], mk["t"], x0 + L, y - 1.15, role="heading", color=INK, name="30,000 years")

# ---- shot 51: one line, no chart

def t7_line(ctx):
    q, le, en, eq, yr, wo, ra = (one(ctx, a) for a in ("question", "lead", "energy", "equals", "years", "world", "rate"))
    kit.title_line(ctx, keys(q)[0], q["t"], role="title")
    kit.title_line(ctx, keys(le)[0], le["t"], role="heading", color=INK2, y=1.4, name="lead")
    A = sci_text(ctx, keys(en)[0], K.ROLE_SIZE["hero"], SKY)
    A.move_to([0, 0.2, 0])
    ctx.show_text(A, en["t"], name=keys(en)[0])
    E = ctx.text(keys(eq)[0], "title", INK, fs=50)
    Y = ctx.text(keys(yr)[0], "title", AMBER, fs=50, weight=BOLD)
    gap = 0.45
    x = -(E.width + gap + Y.width) / 2
    for m, cu in ((E, eq), (Y, yr)):
        m.move_to([x + m.width / 2, -0.95, 0])
        x += m.width + gap
        ctx.show_text(m, cu["t"], name=keys(cu)[0])
    kit.title_line(ctx, keys(wo)[0], wo["t"], role="heading", color=INK, y=-1.95, name="world")
    kit.title_line(ctx, keys(ra)[0], ra["t"], role="heading", color=INK, y=-2.7, name="rate")

# ------------------------------------------------------------------ T5 Cross-section (shot 17)

def build_T5(ctx):
    P = ctx.spec.get("params", {})
    obl = float(P.get("oblateness_schematic", 0.92))   # schematic only, never shown as a number
    cx, cy, a = -3.45, -0.2, 2.1      # a 2.1 (was 2.25 at ry 0.92): at the true flattening the globe is as tall as before and the spin arrow clears the tag
    b = a * obl
    sec = one(ctx, "section")
    body = Circle(radius=1, fill_color="#16314A", fill_opacity=1, stroke_color=K.EARTH_EDGE,
                  stroke_width=K.STROKE["line"]).stretch_to_fit_width(2 * a).stretch_to_fit_height(2 * b).move_to([cx, cy, 0])
    core = Circle(radius=1, fill_color="#1F4768", fill_opacity=1, stroke_width=0).stretch_to_fit_width(1.7).stretch_to_fit_height(1.6).move_to([cx, cy, 0])
    axis = kit.guide_line([cx, cy - b - 0.18, 0], [cx, cy + b + 0.55, 0], LINEC, dashed=True)
    eq = kit.guide_line([cx - a, cy, 0], [cx + a, cy, 0], LINEC, dashed=True, opacity=0.55)
    ctx.show(VGroup(body, core, axis, eq), sec["t"], run=0.6, rise=0.0, name="cross-section")
    cap = ctx.text(keys(sec)[0], "note", INK2).move_to([cx, cy - b - 0.7, 0])
    ctx.show_text(cap, sec["t"] + 0.2, rise=0.0, name="schematic caption")
    cf = one(ctx, "arrow_centrifugal")
    arr = kit.arrow([cx + a + 0.08, cy, 0], [cx + a + 1.0, cy, 0], SKY)
    ctx.show(arr, cf["t"], run=0.6, rise=0.0, slide=[-0.35, 0, 0], name="centrifugal arrow")
    sp = one(ctx, "arrow_spin")
    arc = Arc(radius=0.85, start_angle=math.pi * 0.05, angle=math.pi * 1.45, color=SKY, stroke_width=K.STROKE["arrow"])
    arc.stretch(0.32, 1)
    arc.add_tip(tip_length=0.28)
    arc.move_to([cx, cy + b + 0.3, 0])
    ctx.show(arc, sp["t"], run=0.6, rise=0.0, name="spin arrow")
    tl = one(ctx, "timeline")
    x_a, x_b, y_l = 0.7, 6.1, -0.2
    line = kit.Line([x_a, y_l, 0], [x_b, y_l, 0], color=LINEC, stroke_width=K.STROKE["line"])
    tip = kit.arrow([x_b - 0.7, y_l, 0], [x_b, y_l, 0], LINEC, width=K.STROKE["line"], tip=0.26)
    ctx.show(VGroup(line, tip), tl["t"], run=0.6, rise=0.0, slide=[1.2, 0, 0], name="timeline")
    mk = one(ctx, "marker")
    dot = Dot([x_a, y_l, 0], radius=0.17, color=AMBER)
    stem = kit.Line([x_a, y_l, 0], [x_a, y_l + 0.6, 0], color=AMBER, stroke_width=K.STROKE["line"])
    ctx.show(VGroup(dot, stem), mk["t"], run=0.5, rise=0.0, name="marker")
    kit.left_label(ctx, keys(mk)[0], mk["t"] + 0.1, x_a - 0.15, y_l + 1.05, role="note", color=INK, name="600 million years ago")
    tg = one(ctx, "tag")
    ttxt = ctx.text(keys(tg)[0], "note", INK2)
    tpill = kit.pill(ttxt, 0.3, 0.14, stroke_width=3)
    tpill.move_to([x_a - 0.15 + tpill.width / 2, y_l - 0.8, 0])
    ctx.show(tpill, tg["t"], run=0.5, rise=0.15, name="estimate tag")
    ctx.reg.append(kit.Reg(ttxt, tg["t"], None, "text", "estimate tag text", True))
    lb = one(ctx, "label")
    kit.left_label(ctx, keys(lb)[0], lb["t"], x_a - 0.15, y_l - 1.75, role="label", color=INK, name="22-hour day")

# ------------------------------------------------------------------ T6 Orbit (shot 21)

def build_T6(ctx):
    """Shot 21 (look spec v1): the Earth is a raster inset seen from above the North Pole (finish.py, insets.earth_pole),
    turning with the mark; this layer carries the mark, the fixed star and its line, the Sun as a glow, the angle and the
    labels. The base picture (Earth, star, Sun) is there from the first frame or the title cue; facts arrive on cue."""
    P = ctx.spec.get("params", {})
    th_s = math.radians(float(P.get("star_angle_deg", 4)))
    delta = math.radians(float(P.get("sun_offset_deg", 22)))   # exaggerated, labelled in the picture
    C = np.array([-2.6, -0.45, 0.0])
    R = 2.2
    def pol(r, ang):
        return C + np.array([r * math.cos(ang), r * math.sin(ang), 0])
    tt = one(ctx, "title")
    kit.title_line(ctx, "title", tt["t"], role="eyebrow", color=INK2, y=2.95, name="title")
    final(ctx, _Box(C, 2 * R, 2 * R), 0.0, "earth inset")         # the planet is drawn by the compositor (insets.py)
    es = one(ctx, "earth_and_stars")
    star_end = pol(4.45, th_s)
    star_line = kit.guide_line(pol(R + 0.18, th_s), star_end + LEFT * 0.22, INK2, dashed=True, width=K.STROKE["thin"])
    star_dot = kit.glow_dot(star_end, 0.075, INK, layers=5, spread=3.0)
    ctx.base(star_dot, name="fixed star")
    ctx.show(star_line, es["t"], run=0.6, rise=0.0, name="star line")
    mark = VGroup(Line(C, pol(R, th_s), color=INK, stroke_width=K.STROKE["axis"]), kit.glow_dot(pol(R, th_s), 0.11, INK, 4, 2.2))
    def set_angle(m, ang):
        m[0].put_start_and_end_on(C, pol(R, ang))
        m[1].move_to(pol(R, ang))
    ctx.show(mark, es["t"] + 0.2, run=0.5, rise=0.0, name="mark")
    tn = one(ctx, "turn")
    tdur = float(tn.get("dur", 2.0))
    ctx.add(tn["t"], drive(mark, lambda m, a: set_angle(m, th_s + TAU * a), tdur, ease_in_out_sine))
    ls = one(ctx, "label_star")
    l_star = ctx.figure(keys(ls)[0], "label", INK, unit_color=INK2)
    l_star.move_to(star_end + RIGHT * (0.42 + l_star.width / 2) + DOWN * 0.02)
    ctx.show_text(l_star, ls["t"], name="23 h 56 min")
    sl = one(ctx, "sun_line")
    sun_c = pol(5.4, th_s + delta)
    sun = kit.glow_dot(sun_c, 0.30, SUN, layers=14, spread=3.6, halo=0.30)
    ctx.show(sun, tt["t"], run=0.6, rise=0.0, name="sun")
    nts = [k for k in keys(tt) if k != "title"]
    if nts:                                                 # amendment 1: next to the Sun, as long as the Sun is shown
        lab = ctx.text(nts[0], "credit", INK2)
        lab.move_to(sun_c + np.array([-0.75 - lab.width / 2, 0.1, 0]))
        ctx.show_text(lab, tt["t"], rise=0.0, name="not to scale")
    sun_line = kit.guide_line(pol(R + 0.18, th_s + delta), sun_c - 1.05 * np.array([math.cos(th_s + delta), math.sin(th_s + delta), 0]),
                              SUN, width=K.STROKE["line"])
    arc_r = 3.25
    ang_arc = Arc(radius=arc_r, start_angle=th_s, angle=delta, color=INK2, stroke_width=K.STROKE["axis"]).shift(C)
    mid = pol(arc_r, th_s + delta / 2)
    ang_txt = ctx.text(keys(sl)[0], "note", INK2)
    ang_txt.move_to([1.75 + ang_txt.width / 2, 0.55, 0])
    leader = kit.guide_line(mid + np.array([0.08, 0.0, 0]), [1.55, 0.55, 0], INK2, width=K.STROKE["thin"])
    ctx.show(sun_line, sl["t"], run=0.6, rise=0.0, name="sun line")
    ctx.show(VGroup(ang_arc, leader), sl["t"] + 0.2, run=0.6, rise=0.0, name="angle arc")
    ctx.show_text(ang_txt, sl["t"] + 0.2, name="angle exaggerated")
    lsn = one(ctx, "label_sun")
    l_sun = ctx.figure(keys(lsn)[0], "hero", AMBER)
    l_sun.move_to(sun_c + np.array([1.05 + l_sun.width / 2, 0.05, 0]))
    ctx.show_text(l_sun, lsn["t"], name="24 h")
    m0 = sl["t"] + 0.1
    mdur = max(0.1, lsn["t"] - sl["t"] - 0.1)
    ctx.add(m0, drive(mark, lambda m, a: set_angle(m, th_s + TAU + delta * a), mdur, smooth))

    def angle(t):                                           # the mark's angle at time t (same eases as above)
        if t <= tn["t"]:
            return th_s
        if t < tn["t"] + tdur:
            return th_s + TAU * ease_in_out_sine((t - tn["t"]) / tdur)
        if t <= m0:
            return th_s + TAU
        return th_s + TAU + delta * smooth(min((t - m0) / mdur, 1.0))
    ctx.tracks["earth_rot_rad"] = angle

# ------------------------------------------------------------------ T4 Chart (shot 60)

def build_T4(ctx):
    ch = ctx.spec["chart"]
    amax = float(ch["axis_max"])
    colour = {"amber": K.AMBER, "teal": K.TEAL}[ch.get("colour", "amber")]
    P = ctx.spec.get("params", {})
    ax_x, y0, y_top = -4.7, -1.95, 1.75
    unit = (y_top - y0) / amax
    ac = one(ctx, "axis_and_note")
    ks = ac["text"]
    axis_title = ctx.text(ks[0], "note", INK2)
    axis_title.move_to([-SX + axis_title.width / 2, 2.35, 0])
    xend = -0.4
    yaxis = kit.Line([ax_x, y0, 0], [ax_x, y_top + 0.25, 0], color=LINEC, stroke_width=K.STROKE["axis"])
    xaxis = kit.Line([ax_x, y0, 0], [xend, y0, 0], color=LINEC, stroke_width=K.STROKE["axis"])
    ticks = VGroup()
    for i, k in enumerate(ks[1:5]):
        y = y0 + i * unit
        ticks.add(kit.Line([ax_x - 0.14, y, 0], [ax_x, y, 0], color=LINEC, stroke_width=K.STROKE["axis"]))
        if i > 0:
            ticks.add(kit.Line([ax_x, y, 0], [xend, y, 0], color=LINEC, stroke_width=2).set_stroke(opacity=0.35))
        tl = ctx.text(k, "note", INK2)
        tl.move_to([ax_x - 0.3 - tl.width / 2, y, 0])
        ctx.show_text(tl, ac["t"], rise=0.0, name="tick " + k)
    ctx.show(VGroup(yaxis, xaxis, ticks), ac["t"], run=0.6, rise=0.0, name="axes")
    ctx.show_text(axis_title, ac["t"], name="axis title")
    note = ctx.text(ks[5], "note", INK2, width=12.4)
    note.move_to([0, -2.85, 0])
    ctx.show_text(note, ac["t"] + 0.3, name="zoom note")
    bg = one(ctx, "bar_grow")
    value = float(ch["bars"][0]["value"])
    bx, bw = -2.55, 1.8
    bar = kit.Rectangle(width=bw, height=1e-3, fill_color=colour, fill_opacity=0, stroke_width=0).move_to([bx, y0, 0])
    ctx.mobs.append(bar)
    gdur = float(bg.get("dur", 1.6))
    ctx.add(bg["t"], drive(bar, kit.grow_v(bx, y0, bw, value * unit, colour), gdur, smooth))
    ctx.reg.append(kit.Reg(kit.Rectangle(width=bw, height=value * unit).move_to([bx, y0 + value * unit / 2, 0]), bg["t"], None, "gfx", "bar", True))
    bl_cue = one(ctx, "bar_label")
    blabel = ctx.text(keys(bl_cue)[0], "heading", colour, weight=BOLD)
    blabel.move_to([bx, y0 + value * unit + 0.5, 0])
    ctx.show_text(blabel, bl_cue["t"], name="bar label")
    npz = one(ctx, "note_pulse")
    note_hi = ctx.text(ks[5], "note", INK2, width=12.4)
    note_hi.move_to(note.get_center())
    sub = kit.part(note_hi, npz["args"]["substring"])
    for m in note_hi.family_members_with_points():
        m.set_opacity(0)
    sub.set_color(colour).set_opacity(1)
    ctx.rendered.pop()
    ctx.text_sizes.pop()
    ctx.mobs.append(note_hi)
    ctx.add(npz["t"], Reveal(note_hi, run_time=0.6, rise=0.0))
    ctx.reg.append(kit.Reg(note_hi, npz["t"], None, "gfx", "note highlight", True))
    tl = one(ctx, "timeline")
    xa, xb, yl = 1.2, 5.9, 1.0
    line = kit.Line([xa, yl, 0], [xb, yl, 0], color=LINEC, stroke_width=K.STROKE["line"])
    nasa_dot = Dot([xb, yl, 0], radius=0.17, color=colour)
    nasa = ctx.text(keys(tl)[0], "label", INK)
    nasa.move_to([xb - nasa.width / 2 + 0.1, yl + 0.65, 0])
    ctx.show(VGroup(line, nasa_dot), tl["t"], run=0.6, rise=0.0, slide=[0.9, 0, 0], name="timeline")
    ctx.show_text(nasa, tl["t"] + 0.2, name="2015 marker")
    nt = one(ctx, "note")
    nx = ctx.text(keys(nt)[0], "note", INK)
    nx.move_to([xa + nx.width / 2 - 0.2, -0.85, 0])
    ctx.show_text(nx, nt["t"], name="not exactly")
    mk = one(ctx, "mark")
    d0 = Dot([xa, yl, 0], radius=0.17, color=colour)
    tick = kit.Line([xa, yl, 0], [xa, yl - 0.5, 0], color=colour, stroke_width=K.STROKE["line"])
    mt = ctx.text(keys(mk)[0], "label", INK)
    mt.move_to([xa + mt.width / 2 - 0.2, yl - 0.95, 0])
    ctx.show(VGroup(d0, tick), mk["t"], run=0.4, rise=0.0, name="1820 mark")
    ctx.show_text(mt, mk["t"], run=0.4, rise=0.0, name="since 1820")

# ------------------------------------------------------------------ T9 Title card (shot 20)

def build_T9(ctx):
    P = ctx.spec.get("params", {})
    settle_s = float(P.get("settle_s", 0.9))
    kit.ambient_background(ctx, ctx.dur)
    cd = one(ctx, "card")
    st = one(ctx, "settle")
    title = ctx.text(keys(cd)[0], "title", INK, weight=BOLD, fs=72)
    title.move_to([0, K.TITLE_Y, 0])
    ctx.show_text(title, cd["t"], run=0.6, rise=0.2, safe=False, until=st["t"], name="card title")
    xs = [-4.0, 0.0, 4.0]
    layers = cues(ctx, "layer")
    ty = 0.15
    for x, cu in zip(xs, layers):
        lt = ctx.text(keys(cu)[0], "title", INK, fs=64)
        lt.move_to([x, ty, 0])
        tile = RoundedRectangle(corner_radius=0.26, width=3.6, height=1.9, fill_color=PANEL, fill_opacity=1,
                                stroke_color=LINEC, stroke_width=K.STROKE["outline"]).move_to([x, ty, 0])
        ctx.show(tile, cu["t"], run=0.6, rise=0.2, name="tile " + keys(cu)[0])
        ctx.show_text(lt, cu["t"], run=0.6, rise=0.2)
    frame = RoundedRectangle(corner_radius=0.4, width=12.3, height=3.0, fill_opacity=0, stroke_color=SKY,
                             stroke_width=K.STROKE["outline"]).move_to([0, ty, 0])
    pu = one(ctx, "pulse")
    ctx.mobs.append(frame)
    frame.set_stroke(opacity=0)
    def frame_fn(m, a):
        k = 0.35 + 0.65 * math.sin(math.pi * min(a / 0.6, 1.0)) if a < 0.6 else 0.35
        m.set_stroke(opacity=k * min(1.0, a * 8))
    ctx.add(pu["t"], drive(frame, frame_fn, 1.6, linear))
    ctx.reg.append(kit.Reg(frame, pu["t"], None, "gfx", "layer frame", True))
    fl = one(ctx, "final_label")
    fin = ctx.text(keys(fl)[0], "title", AMBER, fs=64)
    fin.move_to([0, -2.4, 0])
    ctx.show_text(fin, fl["t"], run=0.6, rise=0.2, name="spin: none")
    tag_fs = K.ROLE_SIZE["tag"]
    k = tag_fs / 72.0
    tag_w = title.width * k
    tag_h = title.height * k
    tag_c = np.array([-K.SAFE_X + 0.3 + tag_w / 2, K.SAFE_Y - 0.14 - tag_h / 2, 0.0])
    tag_pill = RoundedRectangle(corner_radius=0.2, width=tag_w + 0.6, height=tag_h + 0.28, fill_color=PANEL,
                                fill_opacity=0, stroke_color=LINEC, stroke_width=3).move_to(tag_c)
    tag_pill.set_stroke(opacity=0)
    ctx.mobs.insert(1, tag_pill)
    c0, w0, h0 = title.get_center().copy(), title.width, title.height

    def pill_fn(m, a):
        # the pill hugs the shrinking text all the way (padding grows from nothing to the corner tag's), so the text
        # never spills over its edge; it fades in over the second half of the move
        if a <= 0:
            return
        e = ease_in_out_sine(a)
        s_ = 1.0 + (k - 1.0) * e
        w, h = w0 * s_ + 0.6 * e, h0 * s_ + 0.28 * e
        c = c0 + (tag_c - c0) * e
        m.become(RoundedRectangle(corner_radius=max(min(0.2, h / 2 - 0.01), 0.02), width=w, height=h, fill_color=PANEL,
                                  fill_opacity=min(1.0, max(0.0, (a - 0.45) / 0.3)), stroke_color=LINEC, stroke_width=3
                                  ).move_to(c))
        m.set_stroke(opacity=min(1.0, max(0.0, (a - 0.45) / 0.3)))
    ctx.add(st["t"], drive(tag_pill, pill_fn, settle_s, linear))
    start_c = title.get_center().copy()
    ctx.add(st["t"], drive(title, lambda m, a: _lerp_text(m, start_c, tag_c, 1.0, k, a), settle_s, ease_in_out_sine))
    ctx.reg.append(kit.Reg(_Box(tag_c, tag_w, tag_h), st["t"], None, "text", "settled tag", True, content=False))


def _lerp_text(m, c0, c1, s0, s1, a):
    if a <= 0:
        return
    if not hasattr(m, "_base"):
        m._base = m.copy()
    s = s0 + (s1 - s0) * a
    m.become(m._base.copy().scale(s).move_to(c0 + (c1 - c0) * a))


BUILDERS = {"T3": build_T3, "T4": build_T4, "T5": build_T5, "T6": build_T6, "T7": build_T7, "T9": build_T9}
