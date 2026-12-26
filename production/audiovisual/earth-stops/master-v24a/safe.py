"""Lane A: every text box must lie inside title-safe and clear of the emblem area; the render stops if one does not."""
from functools import lru_cache

from PIL import Image, ImageDraw

SAFE = (96, 54, 1824, 1026)
EMBLEM = (1760, 48, 1872, 160)


class TextOutOfSafe(RuntimeError):
    pass


@lru_cache(maxsize=4096)
def _ink(font, s, anchor, features, fx, fy):
    b = font.getbbox(s, anchor=anchor, features=list(features) if features else None)
    m = Image.new("L", (int(b[2] - b[0]) + 16, int(b[3] - b[1]) + 16), 0)
    ImageDraw.Draw(m).text((8 - b[0] + fx, 8 - b[1] + fy), s, font=font, fill=255, anchor=anchor,
                           features=list(features) if features else None)
    i = m.point(lambda v: 255 if v > 32 else 0).getbbox()
    return None if i is None else (b[0] - 8 + i[0], b[1] - 8 + i[1], b[0] - 8 + i[2], b[1] - 8 + i[3])


def ink(xy, s, font, anchor="ls", features=None):
    """Where the letters of s actually fall when drawn at xy, in the drawing's own pixels (the font's box adds side bearings)."""
    x, y = int(xy[0] // 1), int(xy[1] // 1)
    b = _ink(font, s, anchor, tuple(features) if features else None, round(xy[0] - x, 2), round(xy[1] - y, 2))
    return None if b is None else (x + b[0], y + b[1], x + b[2], y + b[3])


def check(box, what):
    """box: (left, top, right, bottom) of the ink in 1920 x 1080 frame pixels, right and bottom exclusive."""
    x0, y0, x1, y1 = box
    at = f"{what!r} at x {x0:.1f} to {x1:.1f}, y {y0:.1f} to {y1:.1f}"
    if x0 < SAFE[0] or y0 < SAFE[1] or x1 > SAFE[2] or y1 > SAFE[3]:
        raise TextOutOfSafe(f"text leaves title-safe: {at}")
    if x0 < EMBLEM[2] and x1 > EMBLEM[0] and y0 < EMBLEM[3] and y1 > EMBLEM[1]:
        raise TextOutOfSafe(f"text enters the emblem area: {at}")


def guard_vector(P):
    """Check every run of lettering the vector engine (pictures.Layer) paints, from the very call that paints it."""
    under = P.Layer._paint
    if getattr(under, "_guarded", False):
        return

    cam_now = [None]                                  # the push-in of the frame being made: it moves the marks, not the HUD
    under_frame = P.render_frame

    def render_frame(spec, params, i, n, vig, prev_state=None):
        cam_now[0] = P.camera(spec, params, i / P.FPS)
        try:
            return under_frame(spec, params, i, n, vig, prev_state)
        finally:
            cam_now[0] = None
    P.render_frame = render_frame

    class Checked:
        def __init__(self, d, ox, oy, moved):
            self.d, self.ox, self.oy, self.moved = d, ox, oy, moved

        def text(self, xy, s, **kw):
            b = ink(xy, s, kw["font"], kw.get("anchor"), kw.get("features"))
            if b:
                box = (b[0] / 2 + self.ox, b[1] / 2 + self.oy, b[2] / 2 + self.ox, b[3] / 2 + self.oy)
                check(P.to_screen(box, cam_now[0]) if self.moved and cam_now[0] else box, s)
            return self.d.text(xy, s, **kw)

        def __getattr__(self, name):
            return getattr(self.d, name)

    def _paint(self, p, d, dg, ox, oy):
        return under(self, p, Checked(d, ox, oy, not p.get("hud")) if p["k"] == "text" else d, dg, ox, oy)

    _paint._guarded = True
    P.Layer._paint = _paint
