#!/usr/bin/env python3
"""V11 shot 8 (review finding V10-M3): the speed chart's upright axis gets its title and unit and the 1,184 point its latitude.
Maker's state. pkgc.py and shots/shot-08.json are not edited; this binds pkgc to shots-v11/shot-08.json.

  rev_v11_08.py --spec | --check | --still DIR --frame F | --out DIR      (run with python -B)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pkgc as E  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

SPEC = HERE / "shots-v11" / "shot-08.json"
BASE = HERE / "shots" / "shot-08.json"


def make_spec():
    s = json.loads(BASE.read_text(encoding="utf-8"))
    els = {e["id"]: e for e in s["elements"]}
    # '45 degrees' stands on the latitude axis's own baseline, so it adds no text row (rows, not strings, are counted: at most 5)
    s["elements"].append({"type": "text", "text_cue": True, "role": "inset", "lead_k": 1.2, "id": "t45l", "cue": els["t45"]["cue"],
                          "lines": ["45\u00b0"], "xy": [1520, 653], "align": "centre", "with": "mida"})
    s["notes"] = s["notes"] + ["V11 (V10-M3, row R-B3): '45\u00b0' labels the 1,184 point on the latitude axis; 'ground speed, km/h' is drawn with the "
                               "chart, turned along the upright axis (rev_v11_08.py)."]
    # the lockup of the watermark ends at y 278 (owner BG): the chart starts lower, over the same base
    els["chart"]["plot"]["top"] = 350
    els["t0"]["xy"] = [1296, 325]
    els["t45"]["xy"] = [1546, 386]
    s["notes"] = s["notes"] + ["V11 (owner BG): the chart's top at 350, its labels below the watermark."]
    SPEC.parent.mkdir(exist_ok=True)
    SPEC.write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8")


E.B.spec_path = E.spec_path = lambda n: SPEC

TITLE, TITLE_X = "ground speed, km/h", 1228       # the title's centre line, left of the upright axis (x0 = 1270)
_chart, _box = E.DRAWERS["chart"], E.chart_box


def draw_chart(cv, spec, e, t):
    _chart(cv, spec, e, t)
    a = E.alpha_of(spec, e, t)
    if a <= 0.003:
        return
    f = E.P.font("inset", E.S2)
    x0, y0, x1, y1 = f.getbbox(TITLE)
    tl = Image.new("RGBA", (x1 - x0 + 8, y1 - y0 + 8), (0, 0, 0, 0))
    ImageDraw.Draw(tl).text((4 - x0, 4 - y0), TITLE, font=f, fill=E.col(E.K.INK, a))
    tl = tl.rotate(90, expand=True)
    mid = (e["plot"]["base"] + e["plot"]["top"] - 18) / 2.0 + 46.0       # its top is below the watermark's lockup; it stands left of the latitude labels
    cv.alpha_composite(tl, dest=(int(round(TITLE_X * E.S2 - tl.width / 2)), int(round(mid * E.S2 - tl.height / 2))))


def chart_box(e):
    b = _box(e)
    return (TITLE_X - 26, b[1], b[2], b[3])


E.DRAWERS["chart"], E.chart_box = draw_chart, chart_box

if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--spec"]:
        make_spec()
        raise SystemExit(0)
    raise SystemExit(E.main(["8"] + a))
