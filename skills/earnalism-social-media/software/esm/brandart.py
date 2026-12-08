"""Channel art for every platform, built from the live book covers and the official Earnalism logo,
plus a square icon.

The logo (static/maison/logo.png) and its emblem are pasted with their own pixels, only scaled or cropped,
never redrawn or recoloured. Covers are the owner's own designs from the intake packets; pass only titles
that are live on theearnalism.com.

Card text (owner request, 8 Dec 2026): line 1 is the tagline (Bengali, then English); line 2 names
everything the platform offers, not only the classics. Every item on line 2 must stay true of the live site.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from eav.social import _draw, _width

PAPER = (251, 246, 236)
INK = (42, 11, 20)
INK_SOFT = (94, 65, 72)
GOLD_TEXT = (122, 90, 30)
BINDING = (90, 20, 38)
BINDING_DEEP = (42, 9, 16)
FOIL = (181, 141, 63)

TAGLINE_BN = "গল্পে শেখা, শেখায় গল্প"
TAGLINE_EN = "Stories that teach. Learning that stays."
OFFER = "Books  ·  Audiobooks  ·  Visual stories  ·  Science & facts  ·  Learning tracks  ·  Classroom"

EMBLEM_BOX = (0, 0, 350, 500)  # the emblem's columns in logo.png, left of the red "L"

# name: (canvas, safe box) — the box every device shows; the card sits inside it.
LAYOUTS = {
    "youtube": ((2560, 1440), (507, 509, 2053, 932)),        # 1546x423 shown on every device
    "facebook": ((1640, 856), (230, 150, 1410, 700)),        # desktop crops height, mobile crops sides
    "x": ((1500, 500), (330, 60, 1440, 440)),                # avatar covers the lower left
    "linkedin": ((1128, 191), (250, 14, 1110, 177)),         # company logo covers the lower left
}
CANVAS = LAYOUTS["youtube"][0]
SAFE = LAYOUTS["youtube"][1]


def _shadowed(cover: Image.Image, angle: float, pad: int) -> Image.Image:
    base = Image.new("RGBA", (cover.width + pad * 2, cover.height + pad * 2), (0, 0, 0, 0))
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    off = max(2, pad // 4)
    ImageDraw.Draw(shadow).rectangle([pad + off, pad + off * 2, pad + cover.width + off, pad + cover.height + off * 2],
                                     fill=(20, 4, 8, 170))
    base = Image.alpha_composite(base, shadow.filter(ImageFilter.GaussianBlur(max(2, pad // 3))))
    base.paste(cover, (pad, pad))
    return base.rotate(angle, resample=Image.BICUBIC, expand=True)


def _background(size, covers):
    w, h = size
    img = Image.new("RGB", size, BINDING_DEEP)
    glow = Image.new("L", size, 0)
    ImageDraw.Draw(glow).ellipse([w * 0.1, h * 0.2, w * 0.9, h * 0.8], fill=255)
    img = Image.composite(Image.new("RGB", size, BINDING), img,
                          glow.filter(ImageFilter.GaussianBlur(max(8, min(w, h) // 5))))
    img = img.convert("RGBA")
    # Cover tiles scale with the canvas: about a third of its height, never tinier than 120px tall.
    ch = max(120, int(h * 0.31))
    cw = ch * 2 // 3
    gap, pad = max(8, ch // 10), max(6, ch // 11)
    thumbs = [Image.open(p).convert("RGB").resize((cw, ch), Image.LANCZOS) for p in covers]
    i = 0
    for row, y in enumerate(range(-ch // 3, h + ch // 4, ch + gap)):
        offset = -cw // 2 if row % 2 else 0
        for x in range(-cw // 3 + offset, w + cw // 5, cw + gap):
            tile = _shadowed(thumbs[i % len(thumbs)], (-3, 2, -1, 3)[(i + row) % 4], pad)
            img.alpha_composite(tile, (x - pad, y - pad))
            i += 3
    return Image.alpha_composite(img, Image.new("RGBA", size, BINDING_DEEP + (150,)))


def _fit(draw, make, text, width, start, fallback=None):
    """Largest font size (from start down) whose text fits the width."""
    size = start
    while size > 6:
        font = make(size)
        fb = fallback(size) if fallback else None
        if (_width(draw, text, font, fb) if fb else draw.textlength(text, font=font)) <= width:
            return font, fb
        size -= 1
    return make(6), (fallback(6) if fallback else None)


def _tagline(draw, x, y, fonts, size, colour_bn=GOLD_TEXT, colour_en=INK, measure=False):
    bn = ImageFont.truetype(str(fonts["bengali"]), size)
    fb = ImageFont.truetype(str(fonts["ui"]), size)
    en = ImageFont.truetype(str(fonts["display"]), int(size * 1.08))
    try:
        en.set_variation_by_axes([600])
    except (OSError, ValueError):
        pass
    sep = "   ·   "
    w_bn = _width(draw, TAGLINE_BN, bn, fb)
    w_sep = draw.textlength(sep, font=fb)
    total = w_bn + w_sep + draw.textlength(TAGLINE_EN, font=en)
    if not measure:
        _draw(draw, x, y, TAGLINE_BN, bn, fb, colour_bn)
        draw.text((x + w_bn, y), sep, font=fb, fill=FOIL)
        draw.text((x + w_bn + w_sep, y - size * 0.06), TAGLINE_EN, font=en, fill=colour_en)
    return total


def _fit_tagline(draw, fonts, width, start):
    size = start
    while size > 6 and _tagline(draw, 0, 0, fonts, size, measure=True) > width:
        size -= 1
    return size


def collage(platform: str, covers: list, logo_path: Path, fonts: dict, out: Path) -> Path:
    size, (x0, y0, x1, y1) = LAYOUTS[platform]
    img = _background(size, covers)

    card = (x0 + 6, y0 + 4, x1 - 6, y1 - 4)
    card_w, card_h = card[2] - card[0], card[3] - card[1]
    shadow = Image.new("RGBA", size, (0, 0, 0, 0))
    lift = max(3, card_h // 20)
    ImageDraw.Draw(shadow).rectangle([card[0] + lift // 2, card[1] + lift, card[2] + lift // 2, card[3] + lift],
                                     fill=(10, 2, 4, 190))
    img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(max(4, card_h // 15))))
    draw = ImageDraw.Draw(img)
    draw.rectangle(card, fill=PAPER + (255,))
    inset = max(4, card_h // 28)
    draw.rectangle([card[0] + inset, card[1] + inset, card[2] - inset, card[3] - inset], outline=FOIL,
                   width=max(1, card_h // 140))

    logo = Image.open(logo_path).convert("RGBA")
    logo = logo.crop(logo.split()[3].getbbox())
    ui = lambda s: ImageFont.truetype(str(fonts["ui"]), s)

    if card_w / card_h > 4.5:
        # Wide strip (LinkedIn): logo on the left; Bengali tagline, English tagline and the offer
        # (split over two lines so it stays readable) on the right.
        lh = int(card_h * 0.66)
        lw = int(logo.width * lh / logo.height)
        logo = logo.resize((lw, lh), Image.LANCZOS)
        lx = card[0] + inset * 3
        img.alpha_composite(logo, (lx, card[1] + (card_h - lh) // 2))
        draw = ImageDraw.Draw(img)
        tx = lx + lw + inset * 4
        draw.line([tx - inset * 2, card[1] + card_h * 0.18, tx - inset * 2, card[3] - card_h * 0.18],
                  fill=FOIL, width=1)
        text_w = card[2] - inset * 4 - tx
        halves = OFFER.split("  ·  ")
        offer_lines = ["  ·  ".join(halves[:3]), "  ·  ".join(halves[3:])]
        bn_make = lambda s: ImageFont.truetype(str(fonts["bengali"]), s)
        bn, fb = _fit(draw, bn_make, TAGLINE_BN, text_w, int(card_h * 0.19), fallback=ui)
        def en_make(s):
            f = ImageFont.truetype(str(fonts["display"]), s)
            try:
                f.set_variation_by_axes([600])
            except (OSError, ValueError):
                pass
            return f
        en, _ = _fit(draw, en_make, TAGLINE_EN, text_w, int(card_h * 0.17))
        offer, _ = _fit(draw, ui, max(offer_lines, key=len), text_w, int(card_h * 0.105))
        lines = [(TAGLINE_BN, bn, fb, GOLD_TEXT), (TAGLINE_EN, en, None, INK)] + \
                [(t, offer, None, INK_SOFT) for t in offer_lines]
        gaps = [bn.size * 1.25, en.size * 1.3, offer.size * 1.3, offer.size]
        ty = card[1] + (card_h - sum(gaps)) / 2
        for (text, font, fallback, colour), step in zip(lines, gaps):
            if fallback:
                _draw(draw, tx, ty, text, font, fallback, colour)
            else:
                draw.text((tx, ty), text, font=font, fill=colour)
            ty += step
    else:
        # Stacked and vertically centred: logo, gold rule, tagline line, offer line.
        text_w = card_w - inset * 8
        lh = int(card_h * 0.50)
        lw = int(logo.width * lh / logo.height)
        if lw > card_w * 0.8:
            lw = int(card_w * 0.8)
            lh = int(logo.height * lw / logo.width)
        logo = logo.resize((lw, lh), Image.LANCZOS)
        t_size = _fit_tagline(draw, fonts, text_w, int(card_h * 0.085))
        offer, _ = _fit(draw, ui, OFFER, text_w, int(card_h * 0.058))
        rule_gap, line_gap = int(card_h * 0.05), int(card_h * 0.04)
        block = lh + rule_gap * 2 + t_size * 1.25 + line_gap + offer.size * 1.2
        ly = int(card[1] + (card_h - block) / 2)
        img.alpha_composite(logo, (card[0] + (card_w - lw) // 2, ly))
        draw = ImageDraw.Draw(img)
        rule_y = ly + lh + rule_gap
        draw.line([card[0] + card_w * 0.32, rule_y, card[2] - card_w * 0.32, rule_y], fill=FOIL,
                  width=max(1, card_h // 200))
        t_w = _tagline(draw, 0, 0, fonts, t_size, measure=True)
        ty = rule_y + rule_gap
        _tagline(draw, card[0] + (card_w - t_w) / 2, ty, fonts, t_size)
        oy = ty + t_size * 1.25 + line_gap
        draw.text((card[0] + (card_w - draw.textlength(OFFER, font=offer)) / 2, oy), OFFER, font=offer,
                  fill=INK_SOFT)

    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, "PNG", optimize=True)
    return out


def youtube_collage(covers: list, logo_path: Path, fonts: dict, out: Path) -> Path:
    return collage("youtube", covers, logo_path, fonts, out)


def square_icon(logo_path: Path, out: Path, size: int = 1080, background=PAPER) -> Path:
    """The logo's emblem, own pixels, centred so a circular crop keeps all of it."""
    logo = Image.open(logo_path).convert("RGBA")
    emblem = logo.crop(EMBLEM_BOX)
    emblem = emblem.crop(emblem.split()[3].getbbox())
    target = int(size * 0.92 / math.sqrt(2) * 1.18)
    scale = target / max(emblem.size)
    emblem = emblem.resize((int(emblem.width * scale), int(emblem.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (background + (255,)) if background else (0, 0, 0, 0))
    canvas.alpha_composite(emblem, ((size - emblem.width) // 2, (size - emblem.height) // 2))
    out.parent.mkdir(parents=True, exist_ok=True)
    (canvas.convert("RGB") if background else canvas).save(out, "PNG", optimize=True)
    return out
