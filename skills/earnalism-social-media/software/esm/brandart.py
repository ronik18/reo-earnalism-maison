"""YouTube channel art built from the live book covers and the official Earnalism logo, plus a square icon.

The logo (static/maison/logo.png) and its emblem are pasted with their own pixels, only scaled or cropped,
never redrawn or recoloured. Covers are the owner's own designs from the intake packets; pass only titles
that are live on theearnalism.com.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from eav.social import _draw, _width

PAPER = (251, 246, 236)
INK = (42, 11, 20)
GOLD_TEXT = (122, 90, 30)
BINDING = (90, 20, 38)
BINDING_DEEP = (42, 9, 16)
FOIL = (181, 141, 63)

CANVAS = (2560, 1440)
SAFE = (507, 509, 2053, 932)  # 1546x423, the area every device shows
EMBLEM_BOX = (0, 0, 350, 500)  # the emblem's columns in logo.png, left of the red "L"

BN_LINE = "গল্পে শেখা, শেখায় গল্প"
EN_LINE = "Classic Bengali & English stories  ·  Read free  ·  Listen  ·  Learn"


def _shadowed(cover: Image.Image, angle: float) -> Image.Image:
    pad = 40
    base = Image.new("RGBA", (cover.width + pad * 2, cover.height + pad * 2), (0, 0, 0, 0))
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle([pad + 8, pad + 14, pad + cover.width + 8, pad + cover.height + 14],
                                     fill=(20, 4, 8, 170))
    base = Image.alpha_composite(base, shadow.filter(ImageFilter.GaussianBlur(14)))
    base.paste(cover, (pad, pad))
    return base.rotate(angle, resample=Image.BICUBIC, expand=True)


def youtube_collage(covers: list, logo_path: Path, fonts: dict, out: Path) -> Path:
    w, h = CANVAS
    img = Image.new("RGB", CANVAS, BINDING_DEEP)
    # Deep burgundy vignette: lighter at the centre band, darker at the edges.
    glow = Image.new("L", CANVAS, 0)
    ImageDraw.Draw(glow).ellipse([w * 0.1, h * 0.2, w * 0.9, h * 0.8], fill=255)
    img = Image.composite(Image.new("RGB", CANVAS, BINDING), img, glow.filter(ImageFilter.GaussianBlur(260)))
    img = img.convert("RGBA")

    # A tilted wall of covers in staggered rows across the whole canvas.
    cw, ch = 300, 450
    thumbs = [Image.open(p).convert("RGB").resize((cw, ch), Image.LANCZOS) for p in covers]
    gap, i = 46, 0
    for row, y in enumerate(range(-140, h + 120, ch + gap)):
        offset = -cw // 2 if row % 2 else 0
        for x in range(-120 + offset, w + 60, cw + gap):
            tile = _shadowed(thumbs[i % len(thumbs)], angle=(-3, 2, -1, 3)[(i + row) % 4])
            img.alpha_composite(tile, (x - 40, y - 40))
            i += 3  # step by 3 so neighbours differ between rows
    # Burgundy veil keeps the covers as texture and the card as the focus.
    img = Image.alpha_composite(img, Image.new("RGBA", CANVAS, BINDING_DEEP + (150,)))

    # The ivory card inside the safe area, with a gold foil hairline.
    x0, y0, x1, y1 = SAFE
    card = (x0 + 12, y0 + 6, x1 - 12, y1 - 6)
    shadow = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle([card[0] + 10, card[1] + 22, card[2] + 10, card[3] + 22], fill=(10, 2, 4, 190))
    img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(28)))
    draw = ImageDraw.Draw(img)
    draw.rectangle(card, fill=PAPER + (255,))
    inset = 14
    draw.rectangle([card[0] + inset, card[1] + inset, card[2] - inset, card[3] - inset], outline=FOIL, width=3)

    # Official logo, own pixels, scaled to fit the card's upper area.
    logo = Image.open(logo_path).convert("RGBA")
    logo = logo.crop(logo.split()[3].getbbox())
    card_w, card_h = card[2] - card[0], card[3] - card[1]
    lh = int(card_h * 0.58)
    lw = int(logo.width * lh / logo.height)
    if lw > card_w - 120:
        lw = card_w - 120
        lh = int(logo.height * lw / logo.width)
    logo = logo.resize((lw, lh), Image.LANCZOS)
    ly = card[1] + int(card_h * 0.10)
    img.alpha_composite(logo, (card[0] + (card_w - lw) // 2, ly))

    # Gold rule and the bilingual promise line.
    draw = ImageDraw.Draw(img)
    rule_y = ly + lh + int(card_h * 0.06)
    draw.line([card[0] + card_w * 0.3, rule_y, card[2] - card_w * 0.3, rule_y], fill=FOIL, width=2)
    bn = ImageFont.truetype(str(fonts["bengali"]), int(card_h * 0.085))
    en = ImageFont.truetype(str(fonts["ui"]), int(card_h * 0.062))
    ui_fallback = ImageFont.truetype(str(fonts["ui"]), bn.size)
    sep = "     "
    total = _width(draw, BN_LINE, bn, ui_fallback) + draw.textlength(sep, font=en) + draw.textlength(EN_LINE, font=en)
    tx = card[0] + (card_w - total) / 2
    ty = rule_y + int(card_h * 0.05)
    _draw(draw, tx, ty, BN_LINE, bn, ui_fallback, GOLD_TEXT)
    tx += _width(draw, BN_LINE, bn, ui_fallback) + draw.textlength(sep, font=en)
    draw.text((tx, ty + (bn.size - en.size) * 0.55), EN_LINE, font=en, fill=INK)

    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, "PNG", optimize=True)
    return out


def square_icon(logo_path: Path, out: Path, size: int = 1080, background=PAPER) -> Path:
    """The logo's emblem, own pixels, centred so a circular crop keeps all of it."""
    logo = Image.open(logo_path).convert("RGBA")
    emblem = logo.crop(EMBLEM_BOX)
    emblem = emblem.crop(emblem.split()[3].getbbox())
    # A circle of diameter `size` holds a box whose diagonal is <= size; keep a margin.
    target = int(size * 0.92 / math.sqrt(2) * 1.18)
    scale = target / max(emblem.size)
    emblem = emblem.resize((int(emblem.width * scale), int(emblem.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (background + (255,)) if background else (0, 0, 0, 0))
    canvas.alpha_composite(emblem, ((size - emblem.width) // 2, (size - emblem.height) // 2))
    out.parent.mkdir(parents=True, exist_ok=True)
    (canvas.convert("RGB") if background else canvas).save(out, "PNG", optimize=True)
    return out
