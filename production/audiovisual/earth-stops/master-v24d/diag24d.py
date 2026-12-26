#!/usr/bin/env python3
"""V24 (maker, lane D), diagram shots 60 62 63 on the chain of master-v23b/diag.py and master-v22b/diag2.py (neither
edited); what changes is here.

  60  W8-12: the source line stood at cap 40 px already; it is set at cap 44 px.  W8-16: the 2020 mark keeps its true
      scale (0.84 px on the zero row); a short arrow with the year `2020` points at it, with the bars.
  62  W8-10: one-word keys `tides`, `spin`, `brake`, each in its arrow's colour and coming with it.  The spin and brake
      arrows stand further from the globe, so the spin arrow no longer runs into a tide arrow of the same colour.
  63  Each row's figure is full strength from its first visible frame (no dim-to-bright while its caption stands);
      `a little under 2` stands on the 1.78 row, over the end of that bar, not between the rows.

    diag24d.py SHOT --stills DIR FRAME... | --out DIR | --check          (python -B)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "master-v23b"))
import diag as V23          # noqa: E402  (imports master-v22b/diag2 and patches it)

D = V23.D
SOURCE_CAP, SOURCE_Y = 44, (852.0, 926.0)
SPIN_R, BRAKE_R = 78.0, 108.0            # offsets from the globe's radius (were 52 and 82)
MARK_Y, LEAD_63 = 412.0, (444.0, 426.0)
NEW_KEYS = ("y2020", "key_tides", "key_spin", "key_brake", "marker")

_change = D.change


def change(m, spec, P, RO, R2, set_):
    _change(m, spec, P, RO, R2, set_)
    base = RO.SCENES.get(m)
    if m == 60:
        P.CAP["credit"] = SOURCE_CAP
        P.font.cache_clear()
        spec["strings"]["y2020"] = "2020"

        def scene(s, t):
            pr, st = base(s, t)
            low = iter(SOURCE_Y)
            pr = [dict(p, xy=(p["xy"][0], next(low))) if p["k"] == "text" and p["key"] == "source" else p for p in pr]
            mark = next((p for p in pr if p.get("name") == "later-bar-2020"), None)
            if mark:
                x, y0 = mark["pts"][0]
                bars = [p for p in pr if p.get("name") == "later-bar"]
                a = bars[0]["alpha"] * min(1.0, max(0.0, (abs(bars[0]["pts"][1][1] - bars[0]["pts"][0][1]) - 2.0) / 8.0))
                if a > 0.02:
                    pr += [P.L([(x + 58.0, y0 - 52.0), (x + 4.0, y0 - 7.0)], P.K.INK, 4.0, a, head=18.0, caps=False,
                               name="point-2020"),
                           P.T(s, "y2020", "note", (x + 76.0, y0 - 52.0), P.K.INK, a)]
            return pr, st

    elif m == 62:
        for key, word in (("key_tides", "tides"), ("key_spin", "spin"), ("key_brake", "brake")):
            spec["strings"][key] = word
        E, R = RO.E62, RO.R62

        def out_to(p, r_old, r_new):
            k = (R + r_new) / (R + r_old)
            return dict(p, pts=[(E[0] + (x - E[0]) * k, E[1] + (y - E[1]) * k) for x, y in p["pts"]])

        def scene(s, t):
            pr, st = base(s, t)
            out, alpha, colour = [], {}, {}
            for p in pr:
                n = p.get("name")
                if n == "spin-arrow":
                    p = out_to(p, 52.0, SPIN_R)
                elif n == "brake-arrow":
                    p = out_to(p, 82.0, BRAKE_R)
                if n in ("tide-arrow", "spin-arrow", "brake-arrow"):
                    alpha[n], colour[n] = p["alpha"], p["colour"]
                out.append(p)
            for n, key, xy, align in (("tide-arrow", "key_tides", (566.0, 430.0), "right"),
                                      ("spin-arrow", "key_spin", (1124.0, 918.0), "left"),
                                      ("brake-arrow", "key_brake", (778.0, 956.0), "right")):
                if alpha.get(n, 0.0) > 0.02:
                    out.append(P.T(s, key, "note", xy, colour[n], min(1.0, alpha[n] / 0.95), align=align))
            return out, st

    elif m == 63:
        def scene(s, t):
            pr, st = base(s, t)
            seen = {p["key"] for p in pr if p["k"] == "text" and p.get("runs") and p["alpha"] > 0.02}
            out = []
            for p in pr:
                if p["k"] == "text" and p["key"] in seen:            # the figure and its caption whole together
                    p = dict(p, alpha=1.0, colour=P.K.INK)
                elif p["k"] == "text" and p["key"] == "marker":
                    p = dict(p, xy=(p["xy"][0], MARK_Y))
                if p.get("name") in ("leader-marker", "leader-halo-marker"):
                    x = p["pts"][0][0]
                    p = dict(p, pts=[(x, LEAD_63[0]), (x, LEAD_63[1])])
                out.append(p)
            return out, st
    else:
        return
    RO.SCENES[m] = scene


D.change = change


def check(n):
    """The V23 check, then, for the lines this file adds or moves: inside title-safe, clear of the emblem area, not over
    another text box or a mark, on every frame."""
    V23.check(n)
    with D.job(n) as (V, P, spec, params):
        found = {}
        for i in range(int(spec["frames"])):
            cam = P.camera(spec, params, i / P.FPS)
            rows = []
            for p in P.scene(spec, i / P.FPS)[0]:
                if p.get("alpha", 1.0) < 0.02:
                    continue
                if p["k"] == "text" and p["key"] == "case_tag":
                    b = P.tag_box(spec)
                else:
                    b = P.prim_box(p) if p.get("hud") else P.to_screen(P.prim_box(p), cam)
                rows.append((p, b))
            for p, b in rows:
                if p["k"] != "text" or p["key"] not in NEW_KEYS:
                    continue
                if b[0] < 95.5 or b[1] < 53.5 or b[2] > 1824.5 or b[3] > 1026.5:
                    found.setdefault(("outside title-safe", p["key"]), i)
                if b[2] > 1700 and b[1] < 210:
                    found.setdefault(("emblem area", p["key"]), i)
                for q, c in rows:
                    if q is p or (q["k"] == "text" and q["key"] == p["key"]):
                        continue
                    if q["k"] == "line":
                        hit = V23.near(b, q, (lambda xy: xy) if q.get("hud") else
                                       (lambda xy: P.to_screen((*xy, *xy), cam)[:2]))
                    else:
                        hit = b[0] < c[2] + 8 and c[0] < b[2] + 8 and b[1] < c[3] + 8 and c[1] < b[3] + 8
                    if hit:
                        found.setdefault(("box within 8 px", f"{p['key']} / {q.get('key', q.get('name'))}"), i)
        print(n, "new lines", sorted((k, v) for k, v in found.items()) or "ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[1] == "--check":
        check(int(a[0]))
        sys.exit(0)
    sys.exit(D.main(a))
