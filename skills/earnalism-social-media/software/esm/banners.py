"""Profile banners for every platform, drawn from the approved brand (DESIGN.md) and the exact social icon.

The icon file is pasted unchanged (only scaled), so the official mark's pixels are not redrawn.
Text uses the self-hosted brand fonts converted from static/maison/fonts (Cormorant Garamond, DM Sans,
Noto Serif Bengali). Each layout keeps all text and the icon inside the platform's safe area.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from eav.social import _draw, _width  # Bengali subset lacks Latin punctuation; set it in the fallback

PAPER = (244, 241, 232)       # the icon's own background, so the mark sits on one continuous sheet
INK = (42, 11, 20)            # --ink
GOLD_TEXT = (122, 90, 30)     # --gold-text
BINDING = (90, 20, 38)        # --binding
GOLD_ON_BINDING = (233, 210, 154)
FOIL = (181, 141, 63)

WORDMARK = "theearnalism"
BN_LINE = "গল্পে শেখা, শেখায় গল্প"
EN_LINE = "Classic Bengali & English stories  ·  Read free  ·  Listen  ·  Learn"
URL = "theearnalism.com"

# name: (canvas, safe box (x0, y0, x1, y1)) — the area every platform shows on every device.
SIZES = {
    "youtube-banner": ((2560, 1440), (507, 509, 2053, 932)),
    "x-header": ((1500, 500), (420, 40, 1460, 400)),       # avatar covers the lower left
    "facebook-cover": ((1640, 624), (222, 60, 1418, 564)),  # mobile crops the sides
    "linkedin-cover": ((1128, 191), (300, 16, 1112, 175)),  # logo covers the lower left
}


def _font(path: Path, size: int, weight: int = None):
    font = ImageFont.truetype(str(path), size)
    if weight is not None:
        try:
            font.set_variation_by_axes([weight])
        except (OSError, ValueError):
            pass
    return font


def render(name: str, icon_path: Path, fonts: dict, out: Path) -> Path:
    (w, h), (x0, y0, x1, y1) = SIZES[name]
    img = Image.new("RGB", (w, h), PAPER)
    draw = ImageDraw.Draw(img)
    box_w, box_h = x1 - x0, y1 - y0

    # Burgundy binding band along the bottom edge with a gold foil hairline above it.
    band = max(6, h // 18, int((y1 - y0) * 0.075) + 10)
    draw.rectangle([0, h - band, w, h], fill=BINDING)
    draw.rectangle([0, h - band - max(2, h // 240), w, h - band], fill=FOIL)

    icon_size = int(box_h * 0.92)
    icon = Image.open(icon_path).convert("RGB").resize((icon_size, icon_size), Image.LANCZOS)
    gap = int(box_h * 0.12)

    word = _font(fonts["display"], int(box_h * 0.30), 600)
    bn = _font(fonts["bengali"], int(box_h * 0.15))
    en = _font(fonts["ui"], int(box_h * 0.085))
    url = _font(fonts["ui"], int(box_h * 0.075))

    text_w = max(draw.textlength(WORDMARK, font=word), _width(draw, BN_LINE, bn, en),
                 draw.textlength(EN_LINE, font=en))
    total = icon_size + gap + text_w
    if total > box_w:  # shrink everything proportionally to stay inside the safe area
        scale = box_w / total
        icon_size = int(icon_size * scale)
        icon = icon.resize((icon_size, icon_size), Image.LANCZOS)
        gap = int(gap * scale)
        word = _font(fonts["display"], int(box_h * 0.30 * scale), 600)
        bn = _font(fonts["bengali"], int(box_h * 0.15 * scale))
        en = _font(fonts["ui"], int(box_h * 0.085 * scale))
        url = _font(fonts["ui"], int(box_h * 0.075 * scale))
        text_w = max(draw.textlength(WORDMARK, font=word), _width(draw, BN_LINE, bn, en),
                     draw.textlength(EN_LINE, font=en))
        total = icon_size + gap + text_w

    left = int(x0 + (box_w - total) // 2)
    top = y0 + (box_h - icon_size) // 2
    img.paste(icon, (left, top))

    tx = int(left + icon_size + gap)
    lines = [(WORDMARK, word, INK), (BN_LINE, bn, GOLD_TEXT), (EN_LINE, en, INK)]
    heights = [draw.textbbox((0, 0), t, font=f)[3] for t, f, _ in lines]
    spacing = int(box_h * 0.06)
    block = sum(heights) + spacing * (len(lines) - 1)
    ty = y0 + (box_h - block) // 2
    for (text, font, colour), lh in zip(lines, heights):
        if font is bn:
            _draw(draw, tx, ty, text, font, _font(fonts["ui"], font.size), colour)
        else:
            draw.text((tx, ty), text, font=font, fill=colour)
        ty += lh + spacing

    url_w = draw.textlength(URL, font=url)
    draw.text(((w - url_w) / 2, h - band + (band - url.size) / 2 - 2), URL, font=url, fill=GOLD_ON_BINDING) \
        if band >= url.size + 4 else None

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
    return out
