#!/usr/bin/env python3
"""V23 (maker b), diagram shots 22 28 32 60 on the chain of master-v22b/diag2.py (not edited); what changes is here.

  22 28 32  V22-15: the stopped-Earth diagrams carry today's clouds, so the film's note `today's clouds, for place only`
            stands on every frame (as on shot 23).
  32        P21: the Moon marker drawn larger (radius 73 to 100 px).  It is a marker for the Moon's day, not a size
            drawing: the bars, words and Earth are unchanged.
  60        V22-09: the source line at cap 40 px (was 35).  V22-14: the 2020 value, 0.8 px on this axis, is drawn as a
            5 px sliver from the zero row (the axis still starts at zero); the upright line that sets the 2020 to 2025
            group apart moves 28 px left so that it does not cross that sliver.

    diag.py SHOT --stills DIR FRAME... | --out DIR | --check          (python -B)
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "master-v22b"))
import diag2 as D           # noqa: E402

NOTE_TEXT = "today's clouds, for place only"
NOTE_CAP, NOTE_COLOUR = 36, "#C8CFDA"
NOTE_AT = {22: ((113.0, 226.0),), 32: ((660.0, 922.0),), 28: ((1824.0, 268.0), (1824.0, 318.0))}   # baselines; 28 is right-aligned, 22 and 32 left
NOTE_LINES = {28: ("today's clouds,", "for place only")}                # two lines: clear of the ring and the moving Moon
MOON32, MOON32_C = 100.0, (372.0, 276.0)
SOURCE_CAP, SOURCE_Y = 40, (842.0, 910.0)
SLIVER, DIVIDER_X = 5.0, 1036.0

_change = D.change


def change(m, spec, P, RO, R2, set_):
    _change(m, spec, P, RO, R2, set_)
    if m == 32:
        set_(RO, R32M=MOON32, C32M=MOON32_C)
    if m in NOTE_AT:
        P.CAP["cloudnote"], P.FACE["cloudnote"] = NOTE_CAP, P.FACE["credit"]
        P.font.cache_clear()
        lines = NOTE_LINES.get(m, (NOTE_TEXT,))
        for k, line in enumerate(lines):
            spec["strings"][f"cloudsnote{k}"] = line
        base = RO.SCENES[m]

        def scene(s, t):
            pr, st = base(s, t)
            return pr + [P.T(s, f"cloudsnote{k}", "cloudnote", NOTE_AT[m][k], NOTE_COLOUR, 1.0, align=("right" if m == 28 else "left"), hud=True)
                         for k in range(len(lines))], st
        RO.SCENES[m] = scene
    if m == 60:
        import rev7 as R7
        P.CAP["credit"] = SOURCE_CAP
        P.font.cache_clear()
        bars = R7.later_bars
        set_(R7, later_bars=lambda s: [dict(b, depth_px=max(b["depth_px"], SLIVER), drawn=True) if b["ms"] < 0 else b
                                       for b in bars(s)])
        base = RO.SCENES[60]

        def scene(s, t):
            pr, st = base(s, t)
            low = iter(SOURCE_Y)
            out = []
            for p in pr:
                if p["k"] == "text" and p["key"] == "source":
                    p = dict(p, xy=(p["xy"][0], next(low)))
                if p.get("name") == "group-frame":
                    p = dict(p, pts=[(DIVIDER_X, y) for _x, y in p["pts"]])
                out.append(p)
            return out, st
        RO.SCENES[60] = scene


D.change = change


def near(box, line, to_screen, gap=8.0):
    """True when any point of the drawn polyline (sampled every 3 px or closer) comes within `gap` px of the box."""
    pts = [to_screen(tuple(q)) for q in line["pts"]]
    pad = gap + float(line.get("width", 0)) / 2
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        k = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / 3) + 1)
        for j in range(k + 1):
            x, y = x0 + (x1 - x0) * j / k, y0 + (y1 - y0) * j / k
            if box[0] - pad < x < box[2] + pad and box[1] - pad < y < box[3] + pad:
                return True
    return False


def check(n):
    """Every frame: each text box inside 5 % title-safe and clear of the emblem area; no text box over another text box or
    over a mark, for the lines this file adds or enlarges."""
    with D.job(n) as (V, P, spec, params):
        found = {}
        for i in range(int(spec["frames"])):
            t = i / P.FPS
            cam = P.camera(spec, params, t)
            rows = []
            for p in P.scene(spec, t)[0]:
                if p.get("alpha", 1.0) < 0.02:
                    continue
                if p["k"] == "text" and p["key"] == "case_tag":
                    b = P.tag_box(spec)
                else:
                    b = P.prim_box(p) if p.get("hud") else P.to_screen(P.prim_box(p), cam)
                rows.append((p, b))
            for p, b in rows:
                if p["k"] != "text":
                    continue
                if b[0] < 95.5 or b[1] < 53.5 or b[2] > 1824.5 or b[3] > 1026.5:
                    found.setdefault(("outside title-safe", p["key"]), i)
                if b[2] > 1700 and b[1] < 210:
                    found.setdefault(("emblem area", p["key"]), i)
                if not (p["key"].startswith("cloudsnote") or p["key"] == "source"):
                    continue
                for q, c in rows:
                    if q is p or (q["k"] == "text" and (q["key"] == p["key"] or q["key"].startswith("cloudsnote"))):
                        continue
                    if q["k"] == "line":
                        hit = near(b, q, (lambda xy: xy) if q.get("hud") else
                                   (lambda xy: P.to_screen((*xy, *xy), cam)[:2]))
                    else:
                        hit = b[0] < c[2] + 8 and c[0] < b[2] + 8 and b[1] < c[3] + 8 and c[1] < b[3] + 8
                    if hit:
                        found.setdefault(("box within 8 px", f"{p['key']} / {q.get('key', q.get('name'))}"), i)
        print(n, int(spec["frames"]), sorted((k, v) for k, v in found.items()) or "ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[1] == "--check":
        check(int(a[0]))
        sys.exit(0)
    sys.exit(D.main(a))
