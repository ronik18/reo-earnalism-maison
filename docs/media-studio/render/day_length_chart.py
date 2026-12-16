"""Shot B: length of the solar day as Earth's rotation slows. Manim Community, Text only (no LaTeX).
Relation (prograde rotation, circular one-year orbit):  1/T_solar = 1/T_sidereal - 1/T_year
with T_sidereal = 23.934 h / f, where f = rotation rate relative to today.
T_solar -> infinity as T_sidereal -> T_year (f -> 0.00273): the day does not just "grow to a year", it diverges.
Render: manim -qh --fps 24 -r 1920,1080 day_length_chart.py DayLength   (8.0 s total)"""
import math
from manim import *

config.frame_rate = 24
config.pixel_width, config.pixel_height = 1920, 1080
config.background_color = "#0f1218"
FONT = "DejaVu Sans"
T_SID0_H = 23.9345            # sidereal day, hours
T_YEAR_H = 365.2564 * 24.0    # sidereal year, hours
F_LOCK = T_SID0_H / T_YEAR_H  # rotation rate (relative) at which the solar day diverges

def solar_day_h(f):
    return 1.0 / (f / T_SID0_H - 1.0 / T_YEAR_H)

def txt(s, size=26, color="#d8dee9", **kw):
    return Text(s, font=FONT, font_size=size, color=color, **kw)

class DayLength(Scene):
    def construct(self):
        # axes in log10 space: x = log10(rotation rate / today), y = log10(solar day in hours)
        x0, x1 = 0.0, math.log10(F_LOCK * 1.02)       # 1.0 -> just above lock
        y0, y1 = math.log10(10), math.log10(1.0e6)    # 10 h -> 1,000,000 h
        W, H = 9.8, 4.7
        origin = np.array([-4.2, -2.55, 0])
        def P(f, d_h):
            return origin + np.array([(math.log10(f) - x0) / (x1 - x0) * W,
                                      (math.log10(d_h) - y0) / (y1 - y0) * H, 0])
        title = txt("Length of a day if Earth's rotation slowed", 40, "#f2f4f8", weight=BOLD).to_edge(UP, buff=0.35)
        axis_col = "#8892a6"
        xax = Line(origin, origin + RIGHT * W, color=axis_col, stroke_width=3)
        yax = Line(origin, origin + UP * H, color=axis_col, stroke_width=3)
        ticks = VGroup()
        for f, lab in [(1, "today"), (0.1, "1/10"), (0.01, "1/100")]:
            p = P(f, 10)
            ticks.add(Line(p, p + DOWN * 0.12, color=axis_col),
                      txt(lab, 22, axis_col).next_to(p + DOWN * 0.12, DOWN, buff=0.08))
        lockp = P(F_LOCK, 10)
        ticks.add(Line(lockp, lockp + DOWN * 0.12, color="#e0a96d"),
                  txt("1 / 366", 22, "#e0a96d").next_to(lockp + DOWN * 0.12, DOWN, buff=0.08))
        for d_h, lab in [(24, "24 h"), (240, "10 days"), (2400, "100 days"), (24000, "1000 days")]:
            p = P(1, d_h)
            ticks.add(Line(p, p + LEFT * 0.12, color=axis_col),
                       txt(lab, 22, axis_col).next_to(p + LEFT * 0.12, LEFT, buff=0.1))
        xlabel = txt("Rotation rate relative to today (log scale)", 26).move_to(origin + RIGHT * W / 2 + DOWN * 1.05)
        ylabel = txt("Length of solar day (log scale)", 26).rotate(PI / 2).move_to(origin + LEFT * 2.35 + UP * H / 2)
        # one-year reference
        yr = DashedLine(P(1, T_YEAR_H), P(F_LOCK * 1.02, T_YEAR_H), color="#e0a96d", stroke_width=2)
        yr_lab = txt("1 year (365 days)", 22, "#e0a96d").next_to(P(1, T_YEAR_H) + RIGHT * 0.3, UP, buff=0.1, aligned_edge=LEFT)
        note = txt("At 1/366 of today's spin the planet is locked to the Sun: the day never ends", 24, "#e0a96d")
        note.next_to(title, DOWN, buff=0.25)

        # curve: f from 1 down to just above F_LOCK, sampled densely in log f
        fs = [10 ** (x0 + (x1 - x0) * i / 400) for i in range(401)]
        pts = [P(f, solar_day_h(f)) for f in fs]
        curve = VMobject(color="#5cc8ff", stroke_width=5).set_points_as_corners(pts)
        marker = Dot(pts[0], radius=0.13, color="#ffd166")
        readout = txt("", 30, "#ffd166")

        def readout_for(f):
            d = solar_day_h(f)
            s = f"{d:.0f} hours" if d < 100 else f"{d/24:.0f} days"
            r = "today's rate" if f > 0.995 else f"1/{1/f:.0f} of today's rate"
            return f"rotation {r}  ->  day {s}"

        tracker = ValueTracker(0.0)   # 0..1 progress along the curve
        def cur_idx():
            return min(400, int(tracker.get_value() * 400))
        marker.add_updater(lambda m: m.move_to(pts[cur_idx()]))
        def upd_read(m):
            new = txt(readout_for(fs[cur_idx()]), 26, "#ffd166").move_to(origin + RIGHT * 5.0 + UP * 3.75)
            m.become(new)
        readout.add_updater(upd_read)
        traced = always_redraw(lambda: VMobject(color="#5cc8ff", stroke_width=5).set_points_as_corners(pts[:cur_idx() + 2]))

        # timeline: 1.0 s intro, 5.5 s sweep, 1.5 s hold  = 8.0 s
        self.add(title)
        self.play(Create(xax), Create(yax), FadeIn(ticks), FadeIn(xlabel), FadeIn(ylabel), run_time=1.0)
        self.add(yr, yr_lab, note, traced, marker, readout)
        self.play(tracker.animate.set_value(1.0), run_time=5.5, rate_func=lambda t: t ** 0.55)
        self.wait(1.5)
