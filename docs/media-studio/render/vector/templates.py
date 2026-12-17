"""Template builders T3, T4, T5, T6, T7, T9. Each reads its spec through Ctx (strings by key, cue times and
parameters from JSON) and schedules animations; no on-screen text or number is written here.
Geometry constants below are layout only (Manim units, frame 14.22 x 8, safe box |x|<=6.3, |y|<=3.5)."""
from __future__ import annotations
import math
import numpy as np
from manim import (Arc, Circle, Dot, Line, Polygon, Rectangle, RoundedRectangle, VGroup, Brace, Text, BOLD, NORMAL,
                   UP, DOWN, LEFT, RIGHT, smooth, linear)
from manim.utils.rate_functions import ease_in_out_sine

import tokens as K
import kit as kit
from kit import Reveal, drive

TAU = 2 * math.pi


def cues(ctx, action):
    return [c for c in ctx.spec["cues"] if c["action"] == action]


def one(ctx, action):
    cs = cues(ctx, action)
    assert len(cs) == 1, (action, len(cs))
    return cs[0]

# ------------------------------------------------------------------ T3 Vector (shot 09)

def _glyph(kind):
    ink, fill = K.INK2, "#243044"
    if kind == "car":
        body = RoundedRectangle(corner_radius=0.14, width=1.7, height=0.5, fill_color=fill, fill_opacity=1,
                                stroke_color=ink, stroke_width=4).shift(UP * 0.38)
        cab = Polygon([-0.5, 0.63, 0], [-0.3, 1.0, 0], [0.4, 1.0, 0], [0.62, 0.63, 0], fill_color=fill,
                      fill_opacity=1, stroke_color=ink, stroke_width=4)
        w1 = Circle(0.2, fill_color=BG_FILL, fill_opacity=1, stroke_color=ink, stroke_width=4).move_to([-0.55, 0.16, 0])
        w2 = w1.copy().move_to([0.55, 0.16, 0])
        g = VGroup(cab, body, w1, w2)
        g.move_to([0, g.height / 2, 0], aligned_edge=DOWN)
        return g
    if kind == "boulder":
        pts = [[-0.62, 0, 0], [-0.72, 0.36, 0], [-0.4, 0.78, 0], [0.1, 0.9, 0], [0.55, 0.64, 0], [0.74, 0.2, 0],
               [0.62, 0, 0]]
        g = Polygon(*pts, fill_color=fill, fill_opacity=1, stroke_color=ink, stroke_width=4)
        g.round_corners(0.16)
        return VGroup(g)
    if kind == "person":
        head = Circle(0.19, fill_color=fill, fill_opacity=1, stroke_color=ink, stroke_width=4).move_to([0, 1.18, 0])
        torso = RoundedRectangle(corner_radius=0.2, width=0.62, height=0.9, fill_color=fill, fill_opacity=1,
                                 stroke_color=ink, stroke_width=4).move_to([0, 0.62, 0])
        legs = VGroup(Line([-0.14, 0.17, 0], [-0.14, 0, 0], stroke_width=5, color=ink),
                      Line([0.14, 0.17, 0], [0.14, 0, 0], stroke_width=5, color=ink))
        return VGroup(torso, head, legs)
    raise KeyError(kind)


BG_FILL = K.BG


def build_T3(ctx):
    P = ctx.spec.get("params", {})
    slide = float(P.get("glyph_slide", 1.8))
    alen = float(P.get("arrow_len", 1.7))
    ground_y = -1.25
    bar = kit.Rectangle(width=12.4, height=0.14, fill_color=K.LINE, fill_opacity=1, stroke_width=0).move_to([0, ground_y, 0])
    # 'east' arrow under the bar, pointing right
    east_arr = kit.arrow([3.0, -2.15, 0], [5.8, -2.15, 0], K.SKY)
    east_lbl = ctx.text(one(ctx, "ground_bar")["text"], "label", K.SKY).next_to(east_arr, DOWN, buff=0.2)
    east_lbl.align_to(east_arr, RIGHT)
    c = one(ctx, "ground_bar")
    ctx.show(bar, c["t"], run=0.7, rise=0.0, name="ground bar")
    ctx.show(east_arr, c["t"], run=0.7, rise=0.0, name="east arrow")
    ctx.show_text(east_lbl, c["t"], run=0.7, rise=0.0)
    xs = {"car": -4.6, "boulder": -1.6, "person": 1.4}
    groups = []
    for cu in cues(ctx, "glyph_in"):
        kind = cu["args"]["glyph"]
        g = _glyph(kind)
        g.move_to([xs[kind], ground_y + 0.07 + g.height / 2, 0])
        top = g.get_top()[1]
        arr = kit.arrow([xs[kind] + 0.2, 0.62, 0], [xs[kind] + 0.2 + alen, 0.62, 0], K.SKY)
        arr.set_stroke(opacity=1)
        grp = VGroup(g, arr)
        ctx.mobs.append(g)
        ctx.mobs.append(arr)
        ctx.add(cu["t"], Reveal(g, run_time=0.6, rise=0.0))
        groups.append((g, arr))
    sl = one(ctx, "slide_all")
    dur = float(sl.get("dur", 2.8))
    base = {}
    for g, arr in groups:
        base[id(g)] = g.get_center().copy()
        base[id(arr)] = arr.get_center().copy()
        ctx.add(sl["t"], Reveal(arr, run_time=0.5, rise=0.0))
        ctx.add(sl["t"], drive(g, (lambda m, a, b=base[id(g)]: m.move_to(b + RIGHT * slide * a)), dur, smooth))
        ctx.add(sl["t"], drive(arr, (lambda m, a, b=base[id(arr)]: m.move_to(b + RIGHT * slide * a)), dur, smooth))
    lab = one(ctx, "label")
    lbl = ctx.text(lab["text"], "heading", K.INK).move_to([0, 1.65, 0])
    ctx.show_text(lbl, lab["t"], run=0.7, rise=0.12)
    # layout check for final positions
    for g, arr in groups:
        ctx.reg.append(kit.Reg(_Shifted(g, slide), sl["t"], None, "gfx", "glyph", True))
        ctx.reg.append(kit.Reg(_Shifted(arr, slide), sl["t"], None, "gfx", "glyph arrow", True))


class _Shifted:
    """Bounding box of a mobject after a final shift (for the safe-box check of moving items)."""
    def __init__(self, m, dx):
        self.m, self.dx = m, dx
    def get_left(self): return self.m.get_left() + RIGHT * self.dx
    def get_right(self): return self.m.get_right() + RIGHT * self.dx
    def get_top(self): return self.m.get_top()
    def get_bottom(self): return self.m.get_bottom()

# ------------------------------------------------------------------ T7 Comparison (shot 11)

def build_T7(ctx):
    ch = ctx.spec["chart"]
    bars = {b["id"]: b for b in ch["bars"]}
    ratio = bars["escape"]["value"] / bars["ground"]["value"]
    x0, Lmax, h = -5.7, 11.4, 0.62
    y_long, y_short = 0.7, -1.7
    t_title = one(ctx, "title")
    title = ctx.text(t_title["text"], "title", K.INK).move_to([0, 2.35, 0])
    ctx.show_text(title, t_title["t"], run=0.8, rise=0.15)
    # long bar
    bl = [c for c in cues(ctx, "bar") if c["args"]["bar"] == "escape"][0]
    bs = [c for c in cues(ctx, "bar") if c["args"]["bar"] == "ground"][0]
    long_bar = kit.bar_h(x0, y_long, 1e-3, h, K.SKY)
    ctx.mobs.append(long_bar)
    long_lbl = ctx.text(bl["text"], "label", K.INK).move_to([x0, y_long + 0.62, 0], aligned_edge=LEFT)
    long_lbl.move_to([x0 + long_lbl.width / 2, y_long + 0.62, 0])
    ctx.show_text(long_lbl, bl["t"], run=0.5, rise=0.1)
    ctx.add(bl["t"], drive(long_bar, kit.grow_h(long_bar, x0, y_long, Lmax, h, K.SKY), 1.4, smooth))
    final_long = kit.bar_h(x0, y_long, Lmax, h, K.SKY)
    ctx.reg.append(kit.Reg(final_long, bl["t"], None, "gfx", "long bar", True))
    # zero rule: from the first bar, extended at 'align_zero'
    zr = one(ctx, "align_zero")
    rule_top = y_long + h / 2 + 0.15
    rule_bot_short = y_long - h / 2 - 0.15
    rule_bot_full = y_short - h / 2 - 0.15
    rule = kit.Line([x0, rule_top, 0], [x0, rule_bot_short, 0], color=K.INK2, stroke_width=K.STROKE["axis"])
    ctx.show(rule, bl["t"], run=0.6, rise=0.0, name="zero rule")
    rule2 = kit.Line([x0, rule_bot_short, 0], [x0, rule_bot_full, 0], color=K.INK2, stroke_width=K.STROKE["axis"])
    ctx.show(rule2, zr["t"], run=0.9, rise=0.0, name="zero rule ext")
    # bracket
    bk = one(ctx, "bracket")
    brace = Brace(final_long, DOWN, color=K.AMBER, buff=0.12).set_stroke(width=0)
    ctx.show(brace, bk["t"], run=0.9, rise=0.0, name="brace")
    ratio_lbl = ctx.text(bk["text"], "title", K.AMBER, weight=BOLD)
    ratio_lbl.next_to(brace, DOWN, buff=0.14)
    ctx.show_text(ratio_lbl, bk["t"] + 0.2, run=0.6, rise=0.1)
    # short bar
    short_len = Lmax / ratio
    short_bar = kit.bar_h(x0, y_short, 1e-3, h, K.SKY)
    ctx.mobs.append(short_bar)
    short_lbl = ctx.text(bs["text"], "label", K.INK)
    short_lbl.move_to([x0 + short_len + 0.35 + short_lbl.width / 2, y_short, 0])
    ctx.show_text(short_lbl, bs["t"], run=0.5, rise=0.1)
    ctx.add(bs["t"], drive(short_bar, kit.grow_h(short_bar, x0, y_short, short_len, h, K.SKY), 0.9, smooth))
    ctx.reg.append(kit.Reg(kit.bar_h(x0, y_short, short_len, h, K.SKY), bs["t"], None, "gfx", "short bar", True))

# ------------------------------------------------------------------ T5 Cross-section (shot 17)

def build_T5(ctx):
    P = ctx.spec.get("params", {})
    obl = float(P.get("oblateness_schematic", 0.86))   # schematic only, never shown as a number
    cx, cy, a = -3.3, -0.35, 2.1
    b = a * obl
    sec = one(ctx, "section")
    body = Circle(radius=1, fill_color="#16314A", fill_opacity=1, stroke_color=K.EARTH_EDGE,
                  stroke_width=K.STROKE["line"]).stretch_to_fit_width(2 * a).stretch_to_fit_height(2 * b).move_to([cx, cy, 0])
    core = Circle(radius=1, fill_color="#1F4768", fill_opacity=1, stroke_width=0).scale(0.9).stretch_to_fit_width(1.5).stretch_to_fit_height(1.4).move_to([cx, cy, 0])
    axis = kit.guide_line([cx, cy - b - 0.45, 0], [cx, cy + b + 0.75, 0], K.LINE, dashed=True)
    eq = kit.guide_line([cx - a, cy, 0], [cx + a, cy, 0], K.LINE, dashed=True, opacity=0.55)
    grp = VGroup(body, core, axis, eq)
    ctx.show(grp, sec["t"], run=0.9, rise=0.0, name="cross-section")
    cap = ctx.text(sec["text"], "note", K.INK2).move_to([cx, cy - b - 0.75, 0])
    ctx.show_text(cap, sec["t"] + 0.2, run=0.7, rise=0.0)
    cf = one(ctx, "arrow_centrifugal")
    arr = kit.arrow([cx + a + 0.05, cy, 0], [cx + a + 1.15, cy, 0], K.SKY)
    ctx.show(arr, cf["t"], run=0.8, rise=0.0, slide=[-0.35, 0, 0], name="centrifugal arrow")
    sp = one(ctx, "arrow_spin")
    arc = Arc(radius=0.7, start_angle=math.pi * 0.05, angle=math.pi * 1.45, color=K.SKY, stroke_width=K.STROKE["arrow"])
    arc.stretch(0.32, 1)
    arc.add_tip(tip_length=0.24)
    arc.move_to([cx, cy + b + 0.42, 0])
    ctx.show(arc, sp["t"], run=0.9, rise=0.0, name="spin arrow")
    # timeline on the right
    tl = one(ctx, "timeline")
    x_a, x_b, y_l = 0.7, 6.1, -0.45
    line = kit.Line([x_a, y_l, 0], [x_b, y_l, 0], color=K.LINE, stroke_width=K.STROKE["line"])
    tip = kit.arrow([x_b - 0.6, y_l, 0], [x_b, y_l, 0], K.LINE, width=K.STROKE["line"], tip=0.22)
    ctx.show(VGroup(line, tip), tl["t"], run=0.9, rise=0.0, slide=[1.2, 0, 0], name="timeline")
    mk = one(ctx, "marker")
    dot = Dot([x_a, y_l, 0], radius=0.13, color=K.AMBER)
    stem = kit.Line([x_a, y_l, 0], [x_a, y_l + 0.45, 0], color=K.AMBER, stroke_width=K.STROKE["line"])
    mlabel = ctx.text(mk["text"], "label", K.INK)
    mlabel.move_to([x_a + mlabel.width / 2 - 0.1, y_l + 0.9, 0])
    ctx.show(VGroup(dot, stem), mk["t"], run=0.6, rise=0.0, name="marker")
    ctx.show_text(mlabel, mk["t"] + 0.1, run=0.7, rise=0.1)
    tg = one(ctx, "tag")
    ttxt = ctx.text(tg["text"], "note", K.INK2)
    tpill = kit.pill(ttxt, 0.24, 0.12)
    tpill.move_to([x_a + tpill.width / 2 - 0.1, y_l - 0.75, 0])
    ctx.show(tpill, tg["t"], run=0.6, rise=0.1, name="estimate tag")
    ctx.reg.append(kit.Reg(ttxt, tg["t"], None, "text", "estimate tag text", True))
    lb = one(ctx, "label")
    ltxt = ctx.text(lb["text"], "label", K.INK)
    ltxt.move_to([x_a + ltxt.width / 2 - 0.1, y_l - 1.6, 0])
    ctx.show_text(ltxt, lb["t"], run=0.8, rise=0.12)

# ------------------------------------------------------------------ T6 Orbit (shot 21)

def build_T6(ctx):
    P = ctx.spec.get("params", {})
    th_s = math.radians(float(P.get("star_angle_deg", 10)))
    delta = math.radians(float(P.get("sun_offset_deg", 26)))   # exaggerated, labelled in the picture
    n_st, seed = int(P.get("n_stars", 26)), int(P.get("seed", 7))
    C = np.array([-2.4, -0.45, 0.0])
    R = 1.6
    def pol(r, ang):
        return C + np.array([r * math.cos(ang), r * math.sin(ang), 0])
    tt = one(ctx, "title")
    title = ctx.text(tt["text"], "title", K.INK)
    title.move_to([-K.SAFE_X + title.width / 2, 2.45, 0])
    ctx.show_text(title, tt["t"], run=0.8, rise=0.15)
    es = one(ctx, "earth_and_stars")
    disc = Circle(radius=R, fill_color=K.EARTH, fill_opacity=1, stroke_color=K.EARTH_EDGE, stroke_width=K.STROKE["line"]).move_to(C)
    pole = Dot(C, radius=0.06, color=K.INK2)
    ctx.show(VGroup(disc, pole), es["t"], run=0.9, rise=0.0, name="earth")
    # invented star dots (no constellation): seeded scatter outside the disc and the label zone
    rng = np.random.default_rng(seed)
    stars = VGroup()
    tries = 0
    while len(stars) < n_st and tries < 4000:
        tries += 1
        p = np.array([rng.uniform(-6.2, 6.2), rng.uniform(-3.4, 3.2), 0.0])
        if np.linalg.norm(p - C) < R + 0.8:
            continue
        if p[0] > 1.0 and -0.9 < p[1] < 3.0:       # label and Sun zone
            continue
        if p[0] < -2.2 and p[1] > 2.0:              # title and tag zone
            continue
        if p[0] > 1.0 and p[1] < -0.95 and p[1] > -3.2:
            continue
        if any(np.linalg.norm(p - s.get_center()) < 0.8 for s in stars):
            continue
        stars.add(Dot(p, radius=float(rng.uniform(0.03, 0.055)), color=K.INK2).set_opacity(0.75))
    ctx.show(stars, es["t"], run=1.2, rise=0.0, name="star dots", safe=True)
    star_end = pol(3.55, th_s)
    star_line = kit.guide_line(pol(R + 0.1, th_s), star_end, K.INK2, dashed=True, width=2.5)
    star_dot = Dot(star_end, radius=0.1, color=K.INK)
    ctx.show(VGroup(star_line, star_dot), es["t"] + 0.2, run=0.9, rise=0.0, name="star line")
    # mark: radial line + dot, driven by angle
    mark = VGroup(Line(C, pol(R, th_s), color=K.INK, stroke_width=K.STROKE["line"]), Dot(pol(R, th_s), radius=0.12, color=K.INK))
    def set_angle(m, ang):
        m[0].put_start_and_end_on(C, pol(R, ang))
        m[1].move_to(pol(R, ang))
    ctx.show(mark, es["t"] + 0.3, run=0.8, rise=0.0, name="mark")
    tn = one(ctx, "turn")
    tdur = float(tn.get("dur", 2.0))
    ctx.add(tn["t"], drive(mark, lambda m, a: set_angle(m, th_s + TAU * a), tdur, ease_in_out_sine))
    # labels
    ls = one(ctx, "label_star")
    l_star = ctx.text(ls["text"], "label", K.INK)
    l_star.move_to(star_end + RIGHT * (0.3 + l_star.width / 2))
    ctx.show_text(l_star, ls["t"], run=0.7, rise=0.1)
    sl = one(ctx, "sun_line")
    sun_end = pol(4.6, th_s + delta)
    sun_line = kit.guide_line(pol(R + 0.1, th_s + delta), sun_end, K.SUN, width=3.5)
    sun = VGroup(Circle(radius=0.26, fill_color=K.SUN, fill_opacity=1, stroke_width=0).move_to(sun_end))
    for k in range(10):
        ang = k * TAU / 10
        sun.add(Line(sun_end + 0.36 * np.array([math.cos(ang), math.sin(ang), 0]),
                     sun_end + 0.52 * np.array([math.cos(ang), math.sin(ang), 0]), color=K.SUN, stroke_width=3.5))
    arc_r = 3.0
    ang_arc = Arc(radius=arc_r, start_angle=th_s, angle=delta, color=K.AMBER, stroke_width=K.STROKE["line"]).shift(C)
    mid = pol(arc_r, th_s + delta / 2)
    ang_txt = ctx.text(sl["text"], "note", K.AMBER)
    ang_txt.move_to([2.0 + ang_txt.width / 2, 1.2, 0])
    leader = kit.guide_line(mid, [1.9, 1.2, 0], K.AMBER, width=2)
    ctx.show(VGroup(sun_line, sun), sl["t"], run=0.9, rise=0.0, name="sun line")
    ctx.show(VGroup(ang_arc, leader), sl["t"] + 0.2, run=0.7, rise=0.0, name="angle arc")
    ctx.show_text(ang_txt, sl["t"] + 0.2, run=0.7, rise=0.1)
    lsn = one(ctx, "label_sun")
    l_sun = ctx.text(lsn["text"], "label", K.SUN)
    l_sun.move_to(sun_end + RIGHT * (0.85 + l_sun.width / 2))
    ctx.show_text(l_sun, lsn["t"], run=0.6, rise=0.1)
    # second, shorter turn: the mark needs a further angle to meet the Sun line
    mdur = max(0.1, lsn["t"] - sl["t"] - 0.1)
    ctx.add(sl["t"] + 0.1, drive(mark, lambda m, a: set_angle(m, th_s + TAU + delta * a), mdur, smooth))
    # final-state boxes for the safe check
    ctx.reg.append(kit.Reg(Circle(radius=R).move_to(C), 0, None, "gfx", "earth", True))

# ------------------------------------------------------------------ T4 Chart (shot 60)

def build_T4(ctx):
    ch = ctx.spec["chart"]
    amax = float(ch["axis_max"])
    colour = {"amber": K.AMBER, "teal": K.TEAL}[ch.get("colour", "amber")]
    P = ctx.spec.get("params", {})
    yr0, yr1 = P.get("timeline_years", [1820, 2015])
    ax_x, y0, y_top = -5.3, -1.55, 1.85
    unit = (y_top - y0) / amax
    ac = one(ctx, "axis_and_note")
    keys = ac["text"]
    axis_title = ctx.text(keys[0], "note", K.INK2).move_to([-K.SAFE_X + 0.0, 2.55, 0])
    axis_title.move_to([-K.SAFE_X + axis_title.width / 2, 2.45, 0])
    yaxis = kit.Line([ax_x, y0, 0], [ax_x, y_top + 0.2, 0], color=K.LINE, stroke_width=K.STROKE["axis"])
    xaxis = kit.Line([ax_x, y0, 0], [-1.7, y0, 0], color=K.LINE, stroke_width=K.STROKE["axis"])
    grp = VGroup(yaxis, xaxis)
    ticks = VGroup()
    for i, k in enumerate(keys[1:5]):
        y = y0 + i * unit
        ticks.add(kit.Line([ax_x - 0.1, y, 0], [ax_x, y, 0], color=K.LINE, stroke_width=K.STROKE["axis"]))
        if i > 0:
            ticks.add(kit.Line([ax_x, y, 0], [-1.7, y, 0], color=K.LINE, stroke_width=1.5).set_stroke(opacity=0.35))
        tl = ctx.text(k, "note", K.INK2)
        tl.move_to([ax_x - 0.3 - tl.width / 2, y, 0])
        ctx.show_text(tl, ac["t"], run=0.7, rise=0.0)
    ctx.show(VGroup(grp, ticks), ac["t"], run=0.9, rise=0.0, name="axes")
    ctx.show_text(axis_title, ac["t"], run=0.9, rise=0.1)
    note = ctx.text(keys[5], "note", K.INK2, width=12.2)
    note.move_to([0, -2.6, 0])
    ctx.show_text(note, ac["t"] + 0.3, run=0.9, rise=0.1)
    # bar
    bg = one(ctx, "bar_grow")
    value = float(ch["bars"][0]["value"])
    bx, bw = -3.5, 1.3
    bar = kit.Rectangle(width=bw, height=1e-3, fill_color=colour, fill_opacity=0, stroke_width=0).move_to([bx, y0, 0])
    ctx.mobs.append(bar)
    gdur = float(bg.get("dur", 1.6))
    ctx.add(bg["t"], drive(bar, kit.grow_v(bx, y0, bw, value * unit, colour), gdur, smooth))
    ctx.reg.append(kit.Reg(kit.Rectangle(width=bw, height=value * unit).move_to([bx, y0 + value * unit / 2, 0]), bg["t"], None, "gfx", "bar", True))
    bl_cue = one(ctx, "bar_label")
    blabel = ctx.text(bl_cue["text"], "heading", colour, weight=BOLD)
    blabel.move_to([bx, y0 + value * unit + 0.42, 0])
    ctx.show_text(blabel, bl_cue["t"], run=0.6, rise=0.1)
    # '86,400 s' emphasis inside the note
    npz = one(ctx, "note_pulse")
    note_hi = ctx.text(keys[5], "note", K.INK2, width=12.2)
    note_hi.move_to(note.get_center())
    sub = kit.part(note_hi, npz["args"]["substring"])
    for m in note_hi.family_members_with_points():
        m.set_opacity(0)
    sub.set_color(colour).set_opacity(1)
    ctx.rendered.pop()   # the highlight copy repeats the note, it is not a new string
    ctx.mobs.append(note_hi)
    ctx.add(npz["t"], Reveal(note_hi, run_time=0.7, rise=0.0))
    ctx.reg.append(kit.Reg(note_hi, npz["t"], None, "gfx", "note highlight", True))
    # timeline 1820 .. 2015, proportional
    tl = one(ctx, "timeline")
    xa, xb, yl = 0.8, 5.6, 0.95
    line = kit.Line([xa, yl, 0], [xb, yl, 0], color=K.LINE, stroke_width=K.STROKE["line"])
    nasa_dot = Dot([xb, yl, 0], radius=0.14, color=colour)
    nasa = ctx.text(tl["text"], "label", K.INK)
    nasa.move_to([xb - nasa.width / 2 + 0.2, yl + 0.55, 0])
    ctx.show(VGroup(line, nasa_dot), tl["t"], run=1.0, rise=0.0, slide=[0.9, 0, 0], name="timeline")
    ctx.show_text(nasa, tl["t"] + 0.2, run=0.8, rise=0.1)
    nt = one(ctx, "note")
    nx = ctx.text(nt["text"], "label", K.INK)
    nx.move_to([xa + nx.width / 2 - 0.2, -1.0, 0])
    ctx.show_text(nx, nt["t"], run=0.8, rise=0.12)
    mk = one(ctx, "mark")
    d0 = Dot([xa, yl, 0], radius=0.14, color=colour)
    tick = kit.Line([xa, yl, 0], [xa, yl - 0.4, 0], color=colour, stroke_width=K.STROKE["line"])
    mt = ctx.text(mk["text"], "label", K.INK)
    mt.move_to([xa + mt.width / 2 - 0.2, yl - 0.8, 0])
    ctx.show(VGroup(d0, tick), mk["t"], run=0.4, rise=0.0, name="1820 mark")
    ctx.show_text(mt, mk["t"], run=0.4, rise=0.0)

# ------------------------------------------------------------------ T9 Title card (shot 20)

def build_T9(ctx):
    P = ctx.spec.get("params", {})
    settle_s = float(P.get("settle_s", 0.9))
    kit.ambient_background(ctx, ctx.dur)
    cd = one(ctx, "card")
    title = ctx.text(cd["text"], "title", K.INK, weight=BOLD, fs=56)
    title.move_to([0, 1.45, 0])
    ctx.show_text(title, cd["t"], run=1.0, rise=0.2, safe=False)
    slots = {}
    xs = [-3.2, 0.0, 3.2]
    layers = cues(ctx, "layer")
    tiles = []
    for x, cu in zip(xs, layers):
        lt = ctx.text(cu["text"], "title", K.INK)
        lt.move_to([x, -0.35, 0]).align_to([0, -0.55, 0], DOWN)    # shared baseline (no descenders)
        tile = RoundedRectangle(corner_radius=0.22, width=2.6, height=1.15, fill_color=K.PANEL, fill_opacity=1,
                                stroke_color=K.LINE, stroke_width=2).move_to([x, -0.35, 0])
        ctx.show(tile, cu["t"], run=0.7, rise=0.15, name="tile " + cu["text"])
        ctx.show_text(lt, cu["t"], run=0.7, rise=0.15)
        tiles.append(tile)
    frame = RoundedRectangle(corner_radius=0.35, width=9.6, height=1.9, fill_opacity=0, stroke_color=K.SKY,
                             stroke_width=K.STROKE["outline"]).move_to([0, -0.35, 0])
    pu = one(ctx, "pulse")
    # outline: ghost frame appears at the pulse cue, recedes to a quiet outline
    ctx.mobs.append(frame)
    frame.set_stroke(opacity=0)
    def frame_fn(m, a):
        k = 0.35 + 0.65 * math.sin(math.pi * min(a / 0.6, 1.0)) if a < 0.6 else 0.35
        m.set_stroke(opacity=k * min(1.0, a * 8))
    ctx.add(pu["t"], drive(frame, frame_fn, 1.6, linear))
    ctx.reg.append(kit.Reg(frame, pu["t"], None, "gfx", "layer frame", True))
    fl = one(ctx, "final_label")
    fin = ctx.text(fl["text"], "title", K.AMBER)
    fin.move_to([0, -2.15, 0])
    ctx.show_text(fin, fl["t"], run=0.8, rise=0.15)
    # settle: the title shrinks into the corner tag
    st = one(ctx, "settle")
    tag_txt_fs = K.ROLE_SIZE["tag"]
    k = tag_txt_fs / 56.0
    tag_w = title.width * k
    tag_h = title.height * k
    tag_c = np.array([-K.SAFE_X + 0.28 + tag_w / 2, K.SAFE_Y - 0.14 - tag_h / 2 - 0.0, 0.0])
    # pill behind the settled title
    tag_pill = RoundedRectangle(corner_radius=0.2, width=tag_w + 0.56, height=tag_h + 0.28, fill_color=K.PANEL,
                                fill_opacity=1, stroke_color=K.LINE, stroke_width=2).move_to(tag_c)
    ctx.mobs.insert(1, tag_pill)
    ctx.add(st["t"] + settle_s * 0.5, Reveal(tag_pill, run_time=settle_s * 0.5, rise=0.0))
    start_c = title.get_center().copy()
    ctx.add(st["t"], drive(title, lambda m, a: _lerp_text(m, start_c, tag_c, 1.0, k, a), settle_s, ease_in_out_sine))
    ctx.reg.append(kit.Reg(_Box(tag_c, tag_w, tag_h), st["t"], None, "text", "settled tag", True))
    ctx.reg.append(kit.Reg(_Box(np.array([0, -0.35, 0.0]), 9.6, 1.9), 0, None, "gfx", "layer frame", True))


class _Box:
    def __init__(self, c, w, h):
        self.c, self.w, self.h = c, w, h
    def get_left(self): return self.c - np.array([self.w / 2, 0, 0])
    def get_right(self): return self.c + np.array([self.w / 2, 0, 0])
    def get_top(self): return self.c + np.array([0, self.h / 2, 0])
    def get_bottom(self): return self.c - np.array([0, self.h / 2, 0])


def _lerp_text(m, c0, c1, s0, s1, a):
    """Absolute scale + position for a text mobject whose base scale is 1 (stored on first call)."""
    if a <= 0:
        return                      # begin() calls fn(m, 0) at group start; the title must not be touched yet
    if not hasattr(m, "_base"):
        m._base = m.copy()          # captured at the first real step, when the title is fully shown
    s = s0 + (s1 - s0) * a
    m.become(m._base.copy().scale(s).move_to(c0 + (c1 - c0) * a))


BUILDERS = {"T3": build_T3, "T4": build_T4, "T5": build_T5, "T6": build_T6, "T7": build_T7, "T9": build_T9}
