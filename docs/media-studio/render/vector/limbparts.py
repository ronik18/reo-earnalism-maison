"""Placeable overlay parts for the limb shots 23, 24 and 56 (fix pass 2, 18 December 2026).

Every function returns an RGBA uint8 array (straight alpha) drawn in output pixels at the kit's type roles and colours, plus
(where a part has an anchor) a small layout dict, so the compositor can place it with its own time logic. Position and size are
arguments (or the compositor's choice of where to paste the tile): the plates PL-7 (looking west, Sun just above the horizon) and
PL-8 (looking east, Sun just set) are being re-authored. Wording is the plan's (plan v4 rows 23, 24, 56); no figure, name or
string is added: the latitude inset carries the two plan labels, the dials and the year clock carry none. Shots 23 and 56 look
west, so only a 'west' horizon label exists (no 'east' label is built); shot 24 has 'sets in the east'. No star element.

  lat_inset(width, reveal, band_label, polar_label, wrap)   latitude bands on an equal-area (sine of latitude) vertical scale
  year_clock(size, progress, alpha)                         one lap
  sun_arrow(length, angle_deg, grow, alpha, width)          the Sun's direction, a proper arrowhead (tile, info)
  horizon_label(highlight, alpha)                           'west' with a tick to the horizon (tile, info)
  limb_label(text, alpha)                                   'sets in the east' with a leader dot (tile, info)
  spin_dial(size, value, alpha)                             the spin dial (value 0 for shot 56)
"""
from __future__ import annotations
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import tokens as K

LAT_LIMIT_DEG = 66.56                                        # the plan's figure: the band within this of the equator
POLAR_S = math.sin(math.radians(LAT_LIMIT_DEG))              # 0.9175: where the shaded band ends on the sine scale
STR_BAND = "western half of the horizon"
STR_POLAR = "at some longitudes, depends on how Earth stopped"
STR_SETS = "sets in the east"
STR_WEST = "west"
S4 = 4                                                       # drawing supersample


def _rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _font(role, scale=1.0):
    import pictures as P
    return P.font(role, scale=scale)


def _arr(im):
    return np.asarray(im, np.uint8).copy()


def _text(im, xy, txt, role, colour, alpha, anchor="ls", k=1.0, shadow=True):
    f = _font(role, scale=S4 * k)
    x, y = xy[0] * S4, xy[1] * S4
    if shadow and alpha > 0.003:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x, y), txt, font=f, fill=(0, 0, 0, int(190 * alpha)), anchor=anchor)
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * S4 * k)))
    ImageDraw.Draw(im).text((x, y), txt, font=f, fill=_rgb(colour) + (int(255 * alpha),), anchor=anchor)


def _text_w(txt, role, k=1.0):
    return float(_font(role, scale=k).getlength(txt))


def _down(im, w, h):
    return _arr(im.resize((w, h), Image.LANCZOS))


def _mix(c0, c1, t):
    a, b = _rgb(c0), _rgb(c1)
    return "#%02X%02X%02X" % tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


# ------------------------------------------------------------------------------------------- latitude-band inset
def lat_layout(width: int = 280, wrap: bool = True) -> dict:
    """Pixel layout of the latitude inset: the box is `width` px wide; the polar label sits to its right."""
    k = width / 280.0
    box_w = width
    box_h = int(round(1.30 * width))
    widest = max(_text_w("western half", "credit"), _text_w("of the horizon", "credit"))
    ts = min(1.0, 0.86 * box_w / widest) if wrap else min(1.0, 0.9 * box_w / _text_w(STR_BAND, "credit"))   # text scale (kit size x ts)
    strip = (1 - POLAR_S) / 2 * box_h                          # a polar strip's height
    ts = min(ts, 0.72)
    lab_w = max(_text_w("at some longitudes,", "credit", ts), _text_w("depends on how Earth stopped", "credit", ts)) if wrap \
        else _text_w(STR_POLAR, "credit", ts)
    gap = 46 * k
    tile_w = int(math.ceil(2 + box_w + gap + lab_w + 6))
    return {"w": tile_w, "h": box_h + 4, "box": (2, 2, 2 + box_w, 2 + box_h), "k": k, "ts": ts, "strip": strip,
            "band": (2 + strip, 2 + box_h - strip), "label_x": 2 + box_w + gap, "wrap": wrap, "lab_w": lab_w,
            "band_mid": 2 + box_h / 2}


def lat_inset(width: int = 280, reveal: float = 1.0, band_label: float = 1.0, polar_label: float = 1.0, wrap: bool = True) -> np.ndarray:
    """The latitude-band inset (shots 23, 24, 56): a box whose vertical scale is the sine of the latitude (equal-area), no
    coastlines. The band within 66.56 degrees of the equator is shaded (a gradient, lighter toward the equator) and labelled
    'western half of the horizon' inside the band; the two polar caps are thin hatched strips at the ends of the scale, labelled
    once 'at some longitudes, depends on how Earth stopped' (a bracket joins the two strips). reveal, band_label and polar_label
    fade the box and the labels."""
    L = lat_layout(width, wrap)
    k = L["k"]
    ts = L["ts"]
    w, h = L["w"], L["h"]
    im = Image.new("RGBA", (w * S4, h * S4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    x0, y0, x1, y1 = [v * S4 for v in L["box"]]
    ra = max(0.0, min(1.0, reveal))
    if ra > 0.003:
        a = lambda v: int(round(v * ra))                      # noqa: E731
        d.rounded_rectangle([x0, y0, x1, y1], radius=10 * S4 * k, fill=_rgb(K.PANEL) + (a(205),))
        ty, by = L["band"][0] * S4, L["band"][1] * S4
        gh, gw = int(by - ty), int(x1 - x0)
        u = np.abs((np.arange(gh) + 0.5) / gh - 0.5) * 2
        al = (0.50 - 0.18 * u * u) * 255 * ra
        grad = np.zeros((gh, gw, 4), np.uint8)
        grad[..., :3] = _rgb(K.DATA)
        grad[..., 3] = al[:, None].astype(np.uint8)
        im.alpha_composite(Image.fromarray(grad, "RGBA"), dest=(int(x0), int(ty)))
        for (sy0, sy1) in ((y0, ty), (by, y1)):               # hatched polar strips, 45 degree lines clipped to each strip
            sw, sh_ = int(x1 - x0), int(sy1 - sy0)
            strip = Image.new("RGBA", (sw, sh_), (0, 0, 0, 0))
            sd = ImageDraw.Draw(strip, "RGBA")
            step = 7 * S4 * k
            for i in range(-1, int((sw + sh_) / step) + 2):
                sd.line([i * step, sh_, i * step + sh_, 0], fill=_rgb(K.INK2) + (a(235),), width=max(2, int(2.2 * S4 * k)))
            im.alpha_composite(strip, dest=(int(x0), int(sy0)))
        d.rounded_rectangle([x0, y0, x1, y1], radius=10 * S4 * k, outline=_rgb(K.LINE) + (a(255),), width=max(3, int(3 * S4 * k)))
        for yy in (ty, by):
            d.line([x0, yy, x1, yy], fill=_rgb(K.INK) + (a(235),), width=max(2, int(2.4 * S4 * k)))
        ym = (y0 + y1) / 2
        for xx in np.arange(x0 + 6 * S4 * k, x1 - 6 * S4 * k, 16 * S4 * k):
            d.line([xx, ym, xx + 8 * S4 * k, ym], fill=_rgb(K.INK2) + (a(150),), width=max(2, int(2 * S4 * k)))
    if band_label > 0.003:
        lines = ("western half", "of the horizon") if wrap else (STR_BAND,)
        lead = 44 * ts
        cy = L["band_mid"] - (len(lines) - 1) * 0.5 * lead + 10 * ts
        for i, ln in enumerate(lines):
            _text(im, ((L["box"][0] + L["box"][2]) / 2, cy + i * lead), ln, "credit", K.INK, band_label * ra, anchor="ms", k=ts)
    if polar_label > 0.003:
        lx = L["label_x"]
        bx = L["box"][2] + 18 * k
        n_y, s_y = L["box"][1] + L["strip"] / 2, L["box"][3] - L["strip"] / 2
        col = _rgb(K.INK) + (int(255 * polar_label * ra),)
        lw = max(3, int(2.6 * S4 * k))
        xin = L["box"][2] - 4 * k
        d.line([xin * S4, n_y * S4, bx * S4, n_y * S4], fill=col, width=lw)
        d.line([xin * S4, s_y * S4, bx * S4, s_y * S4], fill=col, width=lw)
        d.line([bx * S4, n_y * S4, bx * S4, s_y * S4], fill=col, width=lw)
        d.line([bx * S4, n_y * S4, (lx - 8 * k) * S4, n_y * S4], fill=col, width=lw)
        lines = ("at some longitudes,", "depends on how Earth stopped") if wrap else (STR_POLAR,)
        lead = 44 * ts
        y_first = max(n_y + 10 * ts, 36 * ts)
        for i, ln in enumerate(lines):
            _text(im, (lx, y_first + i * lead), ln, "credit", K.INK, polar_label * ra, anchor="ls", k=ts)
    return _down(im, w, h)


# ------------------------------------------------------------------------------------------------ year clock
def year_clock(size: int = 150, progress: float = 0.0, alpha: float = 1.0) -> np.ndarray:
    """A year clock: twelve ticks, one hand and a bright arc sweeping clockwise from the top; one full lap as progress goes 0
    to 1 (the lap ends where it began). No figure and no label (the plan gives none)."""
    p = max(0.0, min(1.0, progress))
    n = size
    im = Image.new("RGBA", (n * S4, n * S4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    c = n * S4 / 2
    r = n * S4 * 0.46
    A = int(255 * alpha)
    d.ellipse([c - r, c - r, c + r, c + r], fill=_rgb(K.PANEL) + (int(210 * alpha),), outline=_rgb(K.LINE) + (A,), width=max(3, int(0.022 * n * S4)))
    for m in range(12):
        a = math.radians(90 - 30 * m)
        r0, r1 = r * (0.96 if m else 1.0), r * (0.84 if m else 0.80)
        d.line([c + r0 * math.cos(a), c - r0 * math.sin(a), c + r1 * math.cos(a), c - r1 * math.sin(a)],
               fill=_rgb(K.INK2) + (int(215 * alpha),), width=max(2, int(0.016 * n * S4)))
    ra = r * 0.66
    lw = max(3, int(0.05 * n * S4))
    if p > 0.003:
        d.arc([c - ra, c - ra, c + ra, c + ra], start=-90, end=-90 + 360 * p, fill=_rgb(K.SKY) + (A,), width=lw)
        for ang in (-90, -90 + 360 * p):
            a = math.radians(ang)
            ex, ey = c + ra * math.cos(a), c + ra * math.sin(a)
            d.ellipse([ex - lw / 2, ey - lw / 2, ex + lw / 2, ey + lw / 2], fill=_rgb(K.SKY) + (A,))
    a = math.radians(-90 + 360 * p)
    d.line([c, c, c + r * 0.80 * math.cos(a), c + r * 0.80 * math.sin(a)], fill=_rgb(K.INK) + (A,), width=max(3, int(0.04 * n * S4)))
    hub = 0.06 * n * S4
    d.ellipse([c - hub, c - hub, c + hub, c + hub], fill=_rgb(K.INK) + (A,))
    return _down(im, n, n)


# ------------------------------------------------------------------------------------------------- sun arrow
def sun_arrow(length: int = 300, angle_deg: float = 62.0, grow: float = 1.0, alpha: float = 1.0, width: int = 14) -> tuple:
    """The Sun's direction as one arrow with a proper filled head (SUN colour: look spec 5 keeps it for the Sun). angle_deg is
    the screen direction, counter-clockwise from east (90 straight up, right is east). grow 0 to 1 draws the shaft out from the
    tail (the arrow rises from the horizon at the Sun's position) and shows the head once the shaft has reached it. Returns
    (rgba, info) with the tail and tip positions inside the tile."""
    head_l, head_w = 2.7 * width, 2.5 * width
    pad = int(head_w) + int(width * 4) + 6
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), -math.sin(a)
    tw, th = int(abs(length * ux) + 2 * pad), int(abs(length * uy) + 2 * pad)
    tail = (pad + (0 if ux >= 0 else -length * ux), pad + (0 if uy >= 0 else -length * uy))
    tip = (tail[0] + length * ux, tail[1] + length * uy)
    im = Image.new("RGBA", (tw * S4, th * S4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    g = max(0.0, min(1.0, grow))
    A = int(255 * alpha)
    cur = max(0.0, min(1.0, g / 0.82)) * (length - head_l * 0.85)
    col = _rgb(K.SUN)
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow, "RGBA")
    if cur > 0.5:
        gd.line([tail[0] * S4, tail[1] * S4, (tail[0] + cur * ux) * S4, (tail[1] + cur * uy) * S4], fill=col + (int(110 * alpha),), width=int(width * 2.6 * S4))
    if g > 0.82:
        gd.ellipse([(tip[0] - head_w) * S4, (tip[1] - head_w) * S4, (tip[0] + head_w) * S4, (tip[1] + head_w) * S4], fill=col + (int(70 * alpha),))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(width * 0.9 * S4)))
    if cur > 0.5:
        d.line([tail[0] * S4, tail[1] * S4, (tail[0] + cur * ux) * S4, (tail[1] + cur * uy) * S4], fill=col + (A,), width=int(width * S4))
        d.ellipse([(tail[0] - width / 2) * S4, (tail[1] - width / 2) * S4, (tail[0] + width / 2) * S4, (tail[1] + width / 2) * S4], fill=col + (A,))
    if g > 0.82:
        ha = min(1.0, (g - 0.82) / 0.18)
        bx, by = tip[0] - head_l * ux, tip[1] - head_l * uy
        nx, ny = -uy, ux
        pts = [tip, (bx + nx * head_w / 2, by + ny * head_w / 2), (bx - nx * head_w / 2, by - ny * head_w / 2)]
        d.polygon([(x * S4, y * S4) for x, y in pts], fill=col + (int(255 * alpha * ha),))
    return _down(im, tw, th), {"tail": tail, "tip": tip, "head_len": head_l, "head_w": head_w, "w": tw, "h": th}


# ---------------------------------------------------------------------------------------------- labels
def horizon_label(highlight: float = 0.0, alpha: float = 1.0) -> tuple:
    """'west' set above the horizon with a short tick down to it (shots 23 and 56 look west; no 'east' label is built).
    `highlight` (0 to 1) takes the word from the quiet ink to full ink, heavier, with a bar under it (the 'west' cue)."""
    role = "key" if highlight > 0.5 else "label"
    w = int(math.ceil(_text_w(STR_WEST, "key"))) + 40
    h = 120
    im = Image.new("RGBA", (w * S4, h * S4), (0, 0, 0, 0))
    hl = max(0.0, min(1.0, highlight))
    col = _mix(K.INK2, K.INK, hl)
    _text(im, (w / 2, 58), STR_WEST, role, col, alpha, anchor="ms")
    d = ImageDraw.Draw(im, "RGBA")
    A = int(255 * alpha)
    d.line([w / 2 * S4, 74 * S4, w / 2 * S4, 108 * S4], fill=_rgb(col) + (A,), width=4 * S4)
    if hl > 0.003:
        bw = _text_w(STR_WEST, role) / 2
        d.rounded_rectangle([(w / 2 - bw) * S4, 66 * S4, (w / 2 + bw) * S4, 71 * S4], radius=2.5 * S4, fill=_rgb(K.SKY) + (int(A * hl),))
    return _down(im, w, h), {"w": w, "h": h, "tick_foot": (w / 2, 108.0), "text_baseline": 58.0}


def limb_label(text: str = STR_SETS, alpha: float = 1.0) -> tuple:
    """'sets in the east' (shot 24): the label with a short leader and a dot at its foot (where the Sun set)."""
    if text != STR_SETS:
        raise ValueError("the plan's only limb label is 'sets in the east'")
    w = int(math.ceil(_text_w(text, "label"))) + 40
    h = 130
    im = Image.new("RGBA", (w * S4, h * S4), (0, 0, 0, 0))
    _text(im, (w / 2, 52), text, "label", K.INK, alpha, anchor="ms")
    d = ImageDraw.Draw(im, "RGBA")
    A = int(255 * alpha)
    d.line([w / 2 * S4, 70 * S4, w / 2 * S4, 112 * S4], fill=_rgb(K.INK) + (A,), width=4 * S4)
    d.ellipse([(w / 2 - 9) * S4, 112 * S4, (w / 2 + 9) * S4, 129 * S4], fill=_rgb(K.INK) + (A,), outline=(0, 0, 0, int(150 * alpha)), width=2 * S4)
    return _down(im, w, h), {"w": w, "h": h, "dot": (w / 2, 120.5), "text_baseline": 52.0}


# ------------------------------------------------------------------------------------------------ spin dial
def spin_dial(size: int = 130, value: float = 0.0, alpha: float = 1.0) -> np.ndarray:
    """The spin dial standing alone (shot 56 holds it at zero): arc track, ticks, needle; at value 0 the needle rests at the
    left end, the filled arc is empty and the zero tick is heavier. No figures. Same drawing as shot 18's dial."""
    n = size
    im = Image.new("RGBA", (n * S4, n * S4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    c = n * S4 / 2
    r = n * S4 * 0.47
    A = int(255 * alpha)
    lw = max(3, int(0.07 * n * S4))
    d.ellipse([c - r, c - r, c + r, c + r], fill=(14, 20, 30, int(215 * alpha)), outline=_rgb(K.LINE) + (A,), width=max(3, int(0.03 * n * S4)))
    A0, A1 = 215.0, -35.0
    ang = lambda v: A0 + (A1 - A0) * v                         # noqa: E731
    ra = r * 0.74
    d.arc([c - ra, c - ra, c + ra, c + ra], start=-A0, end=-A1, fill=_rgb(K.LINE) + (int(160 * alpha),), width=lw)
    v = max(0.0, min(1.0, value))
    if v > 0.004:
        d.arc([c - ra, c - ra, c + ra, c + ra], start=-A0, end=-ang(v), fill=_rgb(K.SKY) + (A,), width=lw + 2)
    for m in range(11):
        a = math.radians(ang(m / 10))
        zero = m == 0
        r0, r1 = r * (0.99 if (m % 5 == 0) else 0.92), r * (0.70 if zero else 0.84)
        d.line([c + r0 * math.cos(a), c - r0 * math.sin(a), c + r1 * math.cos(a), c - r1 * math.sin(a)],
               fill=_rgb(K.INK if zero else K.INK2) + (A,), width=max(3, int((0.055 if zero else 0.03) * n * S4)))
    a = math.radians(ang(v))
    d.line([c, c, c + r * 0.64 * math.cos(a), c - r * 0.64 * math.sin(a)], fill=_rgb(K.INK) + (A,), width=lw + 2)
    hub = r * 0.10
    d.ellipse([c - hub, c - hub, c + hub, c + hub], fill=_rgb(K.INK) + (A,))
    return _down(im, n, n)


# ------------------------------------------------------------------------------------------------ phone-legible latitude parts
# Added 18 December 2026 (package 5, item B). Two parts built from the same equal-area box as lat_inset (vertical scale = sine of
# the latitude, no coastlines, the band within 66.56 degrees shaded, the two polar caps hatched):
#   lat_glyph(width, reveal)            B1  the box alone: NO text, no leader, no compass mark (shot 24's small inset)
#   lat_inset_phone(width, reveal, ...) B2  the fully labelled inset for shot 26: every label at the kit's 'credit' role at scale 1.0
#                                           (cap height 32 px in the 1920-wide frame = 6.5 px when that frame is viewed at 390 px)
PHONE_MIN_CAP_1920 = 6.0 * 1920.0 / 390.0                   # 29.5 px: the least cap height a label may have in the 1920 frame
CAP_CREDIT = 32.0


def _draw_box(im, L, ra, step=7.0, line=2.2):
    """The latitude box: panel, shaded band, hatched polar strips, outline, band edges, dashed equator (no text)."""
    d = ImageDraw.Draw(im, "RGBA")
    k = L["k"]
    x0, y0, x1, y1 = [v * S4 for v in L["box"]]
    a = lambda v: int(round(v * ra))                          # noqa: E731
    d.rounded_rectangle([x0, y0, x1, y1], radius=10 * S4 * k, fill=_rgb(K.PANEL) + (a(205),))
    ty, by = L["band"][0] * S4, L["band"][1] * S4
    gh, gw = int(by - ty), int(x1 - x0)
    u = np.abs((np.arange(gh) + 0.5) / gh - 0.5) * 2
    grad = np.zeros((gh, gw, 4), np.uint8)
    grad[..., :3] = _rgb(K.DATA)
    grad[..., 3] = ((0.50 - 0.18 * u * u) * 255 * ra)[:, None].astype(np.uint8)
    im.alpha_composite(Image.fromarray(grad, "RGBA"), dest=(int(x0), int(ty)))
    for (sy0, sy1) in ((y0, ty), (by, y1)):
        sw, sh_ = int(x1 - x0), int(sy1 - sy0)
        strip = Image.new("RGBA", (sw, sh_), (0, 0, 0, 0))
        sd = ImageDraw.Draw(strip, "RGBA")
        st = step * S4 * k
        for i in range(-1, int((sw + sh_) / st) + 2):
            sd.line([i * st, sh_, i * st + sh_, 0], fill=_rgb(K.INK2) + (a(235),), width=max(2, int(line * S4 * k)))
        im.alpha_composite(strip, dest=(int(x0), int(sy0)))
    d.rounded_rectangle([x0, y0, x1, y1], radius=10 * S4 * k, outline=_rgb(K.LINE) + (a(255),), width=max(3, int(3 * S4 * k)))
    for yy in (ty, by):
        d.line([x0, yy, x1, yy], fill=_rgb(K.INK) + (a(235),), width=max(2, int(2.4 * S4 * k)))
    ym = (y0 + y1) / 2
    for xx in np.arange(x0 + 6 * S4 * k, x1 - 6 * S4 * k, 16 * S4 * k):
        d.line([xx, ym, xx + 8 * S4 * k, ym], fill=_rgb(K.INK2) + (a(150),), width=max(2, int(2 * S4 * k)))


def lat_glyph(width: int = 170, reveal: float = 1.0) -> np.ndarray:
    """B1. The latitude-band glyph with no text at all. Returns an RGBA uint8 array (straight alpha, transparent ground, panel
    inside the box at alpha 205), size (round(1.30 * width) + 4) high by (width + 4) wide. The box is 2 px in from the tile edge.
    The hatch is coarser than lat_inset's so the two caps still read as strips when the frame is viewed at 390 px."""
    k = width / 280.0
    box_h = int(round(1.30 * width))
    strip = (1 - POLAR_S) / 2 * box_h
    L = {"k": k, "box": (2, 2, 2 + width, 2 + box_h), "band": (2 + strip, 2 + box_h - strip)}
    w, h = width + 4, box_h + 4
    im = Image.new("RGBA", (w * S4, h * S4), (0, 0, 0, 0))
    _draw_box(im, L, max(0.0, min(1.0, reveal)), step=14.0, line=4.0)
    return _down(im, w, h)


def phone_layout(width: int = 330) -> dict:
    """Pixel layout of the B2 tile, and the list of its labels (text, anchor point, cap height) so a test can find them."""
    k = width / 280.0
    box_h = int(round(1.30 * width))
    strip = (1 - POLAR_S) / 2 * box_h
    lead = 48.0
    ym = 2 + box_h / 2
    lx = 2 + width + 40.0
    n_y = 2 + strip / 2
    s_y = 2 + box_h - strip / 2
    labels = []
    for i, ln in enumerate(("rises in the", "western half", "of the horizon")):
        labels.append({"text": ln, "xy": (2 + width / 2, ym - 24.0 - lead * (2 - i)), "anchor": "ms", "what": "band"})
    labels.append({"text": "equator", "xy": (2 + width / 2, ym + 14.0 + CAP_CREDIT), "anchor": "ms", "what": "equator"})
    for i, ln in enumerate(("at some longitudes,", "depends on how", "Earth stopped")):
        labels.append({"text": ln, "xy": (lx, n_y + 10.0 + CAP_CREDIT * 0.5 + lead * i), "anchor": "ls", "what": "polar"})
    labels.append({"text": "schematic", "xy": (2 + width / 2, 2 + box_h + 14.0 + CAP_CREDIT), "anchor": "ms", "what": "schematic"})
    for lb in labels:
        lb["cap_px"] = CAP_CREDIT
    lab_w = max(_text_w(lb["text"], "credit") for lb in labels if lb["what"] == "polar")
    return {"w": int(math.ceil(lx + lab_w + 6)), "h": box_h + 4 + 14 + int(CAP_CREDIT) + 14, "k": k,
            "box": (2, 2, 2 + width, 2 + box_h), "band": (2 + strip, 2 + box_h - strip), "strip": strip, "n_y": n_y, "s_y": s_y,
            "bracket_x": 2 + width + 18.0, "label_x": lx, "labels": labels}


def lat_inset_phone(width: int = 330, reveal: float = 1.0, labels: float = 1.0):
    """B2. The fully labelled latitude inset for shot 26. Returns (rgba, layout): an RGBA uint8 array (straight alpha,
    transparent ground) of layout['w'] x layout['h'] px (about 750 x 495 at the default width 330), and the layout dict
    (box, labels with their anchor points and cap heights). Labels: 'rises in the / western half / of the horizon' in the band
    above the dashed line, 'equator' just under the dashed line, 'schematic' under the box, and the polar label
    'at some longitudes, / depends on how / Earth stopped' to the right of the box with a bracket from the two hatched caps
    (drawn inside the tile; nothing leaves the tile). Every label is the kit's 'credit' role at scale 1.0: cap height 32 px in the
    1920-wide frame, which is 6.5 px when the frame is viewed at 390 px wide. Place it unscaled (a smaller placement lowers the
    cap height proportionally; the least width ratio is 29.5 / 32 = 0.92)."""
    L = phone_layout(width)
    w, h = L["w"], L["h"]
    im = Image.new("RGBA", (w * S4, h * S4), (0, 0, 0, 0))
    ra = max(0.0, min(1.0, reveal))
    _draw_box(im, L, ra)
    if labels > 0.003 and ra > 0.003:
        al = labels * ra
        for lb in L["labels"]:
            _text(im, lb["xy"], lb["text"], "credit", K.INK, al, anchor=lb["anchor"], k=1.0)
        d = ImageDraw.Draw(im, "RGBA")
        col = _rgb(K.INK) + (int(255 * al),)
        lw = max(3, int(2.6 * S4 * L["k"]))
        bx, xin = L["bracket_x"], L["box"][2] - 4 * L["k"]
        n_y, s_y = L["n_y"], L["s_y"]
        d.line([xin * S4, n_y * S4, bx * S4, n_y * S4], fill=col, width=lw)
        d.line([xin * S4, s_y * S4, bx * S4, s_y * S4], fill=col, width=lw)
        d.line([bx * S4, n_y * S4, bx * S4, s_y * S4], fill=col, width=lw)
        d.line([bx * S4, n_y * S4, (L["label_x"] - 8) * S4, n_y * S4], fill=col, width=lw)
    return _down(im, w, h), L


def lat_globe(diameter: int = 150, reveal: float = 1.0, tilt_deg: float = 0.0) -> np.ndarray:
    """B3. The latitude bands on a small globe disc seen from the plane of the equator (orthographic), no text at all. Returns an
    RGBA uint8 array, (diameter + 4) square, straight alpha, transparent ground, the disc centred. Latitude circles are straight
    horizontal chords, y = centre -/+ R sin(lat): the band within 66.56 degrees is shaded as in lat_glyph (the same tone, lighter
    at the equator), the two polar caps (thin slivers at this view, never widened) are hatched, the equator is dashed, the limb is a
    crisp outline in the lane's line colour. Flat shading: no day or night side, no coastline, no specular, no glow. The hatch pitch is
    coarse (20 px at diameter 150) so at least three hatch lines cross each cap after the 1920-to-390 reduction."""
    k = diameter / 150.0
    w = diameter + 4
    R = diameter / 2.0
    ra = max(0.0, min(1.0, reveal))
    a = lambda v: int(round(v * ra))                                       # noqa: E731
    if abs(tilt_deg) > 1e-9:
        return _lat_globe_tilted(diameter, ra, float(tilt_deg))
    N = w * S4
    cx = cy = N / 2.0
    Rs = R * S4
    yt, yb = cy - Rs * POLAR_S, cy + Rs * POLAR_S
    disc = Image.new("L", (N, N), 0)
    ImageDraw.Draw(disc).ellipse([cx - Rs, cy - Rs, cx + Rs, cy + Rs], fill=255)
    lay = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay, "RGBA")
    ld.rectangle([0, 0, N, N], fill=_rgb(K.PANEL) + (a(225),))
    gh = int(yb - yt)
    u = np.abs((np.arange(gh) + 0.5) / gh - 0.5) * 2
    grad = np.zeros((gh, N, 4), np.uint8)
    grad[..., :3] = _rgb(K.DATA)
    grad[..., 3] = ((0.55 - 0.20 * u * u) * 255 * ra)[:, None].astype(np.uint8)
    lay.alpha_composite(Image.fromarray(grad, "RGBA"), dest=(0, int(yt)))
    pitch, lw = 20.0 * S4 * k, max(3, int(8.0 * S4 * k))
    for (sy0, sy1) in ((cy - Rs, yt), (yb, cy + Rs)):
        sw, sh_ = N, int(sy1 - sy0) + 1
        strip = Image.new("RGBA", (sw, sh_), (0, 0, 0, 0))
        sd = ImageDraw.Draw(strip, "RGBA")
        for i in range(-2, int((sw + sh_) / pitch) + 3):
            sd.line([i * pitch, sh_, i * pitch + 0.5 * sh_, 0], fill=_rgb(K.INK) + (a(240),), width=lw)   # steep strokes: they separate along the row
        lay.alpha_composite(strip, dest=(0, int(sy0)))
    for yy in (yt, yb):
        ld.line([0, yy, N, yy], fill=_rgb(K.INK) + (a(235),), width=max(2, int(2.4 * S4 * k)))
    dash, gap = 14.0 * S4 * k, 10.0 * S4 * k
    xx = cx - Rs
    while xx < cx + Rs:
        ld.line([xx, cy, min(xx + dash, cx + Rs), cy], fill=_rgb(K.INK) + (a(235),), width=max(3, int(3.2 * S4 * k)))
        xx += dash + gap
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(lay, (0, 0), disc)
    ImageDraw.Draw(out, "RGBA").ellipse([cx - Rs, cy - Rs, cx + Rs, cy + Rs], outline=_rgb(K.LINE) + (a(255),), width=max(3, int(3.5 * S4 * k)))
    return _down(out, w, w)


def globe_latitude(diameter: int, tilt_deg: float, ss: int = S4):
    """Latitude (radians, north positive) of the visible surface point under every pixel of the (diameter + 4) square tile at `ss`
    times its size, for a globe seen orthographically from tilt_deg north of the equator's plane; NaN outside the disc.
    For a disc pixel (x, y) in units of R, y up, z = sqrt(1 - x^2 - y^2): latitude = asin(y cos t + z sin t)."""
    w = diameter + 4
    N = w * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float64)
    x = (xx - c) / (diameter / 2.0 * ss)
    y = -(yy - c) / (diameter / 2.0 * ss)
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    t = math.radians(tilt_deg)
    lat = np.arcsin(np.clip(y * math.cos(t) + z * math.sin(t), -1, 1))
    lat[r2 > 1] = np.nan
    return lat


def globe_regions(diameter: int = 150, tilt_deg: float = 24.0, ss: int = 1) -> dict:
    """Boolean masks (at `ss` times the tile size) of what lat_globe shades: the north cap, the south cap and the band."""
    lat = globe_latitude(diameter, tilt_deg, ss)
    lim = math.radians(LAT_LIMIT_DEG)
    ok = ~np.isnan(lat)
    with np.errstate(invalid="ignore"):
        return {"north": ok & (lat > lim), "south": ok & (lat < -lim), "band": ok & (np.abs(lat) <= lim)}


def _parallel_pts(lat_deg: float, tilt_deg: float, c: float, Rs: float, n: int = 720):
    """Screen points (x right, y down, in supersampled pixels) of the visible part of a parallel, as a list of runs."""
    f, t = math.radians(lat_deg), math.radians(tilt_deg)
    runs, cur = [], []
    for i in range(n + 1):
        th = 2 * math.pi * i / n
        zv = math.sin(f) * math.sin(t) + math.cos(f) * math.cos(th) * math.cos(t)
        if zv > 0:
            cur.append((c + Rs * math.cos(f) * math.sin(th), c - Rs * (math.sin(f) * math.cos(t) - math.cos(f) * math.cos(th) * math.sin(t))))
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    if len(runs) > 1 and runs[0][0] == runs[-1][-1] or (len(runs) > 1 and math.dist(runs[0][0], runs[-1][-1]) < 2):
        runs[0] = runs.pop() + runs[0]
    return runs


def _lat_globe_tilted(diameter: int, ra: float, tilt: float) -> np.ndarray:
    k = diameter / 150.0
    w = diameter + 4
    R = diameter / 2.0
    N = w * S4
    c = (N - 1) / 2.0
    Rs = R * S4
    a = lambda v: int(round(v * ra))                                       # noqa: E731
    lat = globe_latitude(diameter, tilt, S4)
    lim = math.radians(LAT_LIMIT_DEG)
    inside = ~np.isnan(lat)
    latf = np.where(inside, lat, 0.0)
    u = np.clip(np.abs(latf) / lim, 0, 1)
    lay = np.zeros((N, N, 4), np.float64)
    pan, dat = np.array(_rgb(K.PANEL), float), np.array(_rgb(K.DATA), float)
    al_pan = 225 / 255.0
    al_dat = np.where(np.abs(latf) <= lim, 0.55 - 0.20 * u * u, 0.0)
    # composite the band tone over the panel (straight alpha)
    out_a = al_dat + al_pan * (1 - al_dat)
    for ch in range(3):
        lay[..., ch] = (dat[ch] * al_dat + pan[ch] * al_pan * (1 - al_dat)) / np.maximum(out_a, 1e-9)
    lay[..., 3] = out_a * 255 * ra
    im = Image.fromarray(np.clip(lay, 0, 255).astype(np.uint8), "RGBA")
    # hatch in the caps: steep strokes, the same family as the level view
    pitch, lw = 16.0 * S4 * k, 6.0 * S4 * k
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float64)
    ph = np.mod(xx + 0.5 * (N - yy), pitch)
    stroke = ph < lw
    cap = inside & (np.abs(latf) > lim)
    hat = np.zeros((N, N, 4), np.uint8)
    hat[..., :3] = _rgb(K.INK)
    hat[..., 3] = np.where(cap & stroke, a(240), 0)
    im.alpha_composite(Image.fromarray(hat, "RGBA"))
    d = ImageDraw.Draw(im, "RGBA")
    ink = _rgb(K.INK) + (a(235),)
    for sgn in (1, -1):                                                    # the two 66.56 parallels, thin and solid
        for run in _parallel_pts(sgn * LAT_LIMIT_DEG, tilt, c, Rs):
            if len(run) > 1:
                d.line(run, fill=ink, width=max(2, int(2.4 * S4 * k)), joint="curve")
    for run in _parallel_pts(0.0, tilt, c, Rs):                           # the equator, dashed, front side only
        acc, on = 0.0, True
        dash, gap = 14.0 * S4 * k, 10.0 * S4 * k
        for p0, p1 in zip(run[:-1], run[1:]):
            seg = math.dist(p0, p1)
            if on:
                d.line([p0, p1], fill=ink, width=max(3, int(3.2 * S4 * k)))
            acc += seg
            if acc >= (dash if on else gap):
                acc, on = 0.0, not on
    disc = Image.new("L", (N, N), 0)
    ImageDraw.Draw(disc).ellipse([c - Rs + 0.5, c - Rs + 0.5, c + Rs + 0.5, c + Rs + 0.5], fill=255)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(im, (0, 0), disc)
    ImageDraw.Draw(out, "RGBA").ellipse([c - Rs + 0.5, c - Rs + 0.5, c + Rs + 0.5, c + Rs + 0.5], outline=_rgb(K.LINE) + (a(255),), width=max(3, int(3.5 * S4 * k)))
    return _down(out, w, w)
