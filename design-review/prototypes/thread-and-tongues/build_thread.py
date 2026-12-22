"""Builds the thread and knot artwork in static/maison/tt/thread/ from yarn.py.

Run `python design-review/prototypes/thread-and-tongues/build_thread.py` after changing either file.
"""
import importlib.util
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "static/maison/tt/thread"


def _load_yarn():
    spec = importlib.util.spec_from_file_location("yarn", HERE / "yarn.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


yarn = _load_yarn()


def _svg(width, height, content):
    # yarn.py sizes each filter from the bounding box of its path. A straight strand has a box of no
    # height, so nothing would be drawn: size every filter from the canvas instead.
    content = content.replace(
        'x="-5%" y="-60%" width="110%" height="220%"',
        f'filterUnits="userSpaceOnUse" x="-20" y="-20" width="{width + 40}" height="{height + 40}"')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">{content}</svg>\n')


def _curve(y, width, steps):
    """Points along y(x), running 12 px past both edges so no thread end shows."""
    return [(x, y(x)) for x in (-12 + (width + 24) * i / steps for i in range(steps + 1))]


def build_all():
    hero = _curve(lambda x: 104 + 62 * math.cos((x - 1200) / 1200 * math.pi / 2), 2400, 96)
    # On a phone the same line hangs deeper over its 390 px, then runs level to the edges of a wider screen.
    hero_phone = _curve(lambda x: 24 + 30 * math.exp(-((x - 450) / 150) ** 2), 900, 60)
    strand = _curve(lambda x: 8, 1200, 40)
    knot = yarn.knot_points(32, 28, 20, 36)
    return {
        "rule.svg": _svg(2400, 58, yarn.thread("r", 5.5, _curve(
            lambda x: 36 + 5 * math.sin(x / 2400 * math.pi * 6), 2400, 96))),
        "rule-knot.svg": _svg(2400, 58, yarn.wave_knot(2400, 44, 15, 5.5, "k", .3)[0]),
        "hero-line.svg": _svg(2400, 240, yarn.thread("h", 6.5, hero)),
        "hero-line-phone.svg": _svg(900, 90, yarn.thread("p", 5.5, hero_phone)),
        "seam-knot.svg": _svg(2400, 160, yarn.wave_knot(2400, 100, 36, 9.5, "s")[0]),
        "strand.svg": _svg(1200, 16, yarn.thread("t", 4.5, strand, fuzz=1.3)),
        "knot.svg": _svg(64, 64, yarn.thread("n", 8, knot, fuzz=1.0, hair=False)),
    }


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in build_all().items():
        (OUT / name).write_text(text)
        print(f"{name}: {len(text.encode())} bytes")
