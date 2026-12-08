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

from eav.social import _draw, _width  # noqa: F401  (kept for callers of the old helpers)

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


from eav.social import _runs  # noqa: E402  (per-character fallback for Latin punctuation in Bengali)

OFFER_ITEMS = [item.strip() for item in OFFER.split("·")]


class _Type:
    """Matched typography for one size step.

    * The Bengali tagline (Noto Serif Bengali 500) and the English tagline (Cormorant Garamond 600) share
      one baseline, and the English size is chosen so its cap height equals the Bengali matra height: the
      two scripts read as the same size.
    * The offer line (DM Sans 400) has a cap height of OFFER_RATIO of that height.
    * Separators are drawn gold dots with the same gap on both sides, measured from the ink, not from
      glyph advances, so every gap looks equal.
    """
    OFFER_RATIO = 0.6
    GAP = 0.85        # gap each side of a tagline dot, in matra heights
    OFFER_GAP = 0.95  # gap each side of an offer dot, in offer cap heights

    def __init__(self, fonts, bn_size):
        self.bn = ImageFont.truetype(str(fonts["bengali"]), bn_size)
        self.bn_fb = ImageFont.truetype(str(fonts["ui"]), bn_size)
        self.cap = -self.bn.getbbox("ক", anchor="ls")[1]
        probe = self._display(fonts, 100)
        en_cap_per_px = -probe.getbbox("H", anchor="ls")[1] / 100
        self.en = self._display(fonts, max(6, round(self.cap / en_cap_per_px)))
        ui_probe = ImageFont.truetype(str(fonts["ui"]), 100)
        ui_cap_per_px = -ui_probe.getbbox("H", anchor="ls")[1] / 100
        self.offer = ImageFont.truetype(str(fonts["ui"]), max(6, round(self.cap * self.OFFER_RATIO / ui_cap_per_px)))
        self.offer_cap = -self.offer.getbbox("H", anchor="ls")[1]

    @staticmethod
    def _display(fonts, size):
        font = ImageFont.truetype(str(fonts["display"]), size)
        try:
            font.set_variation_by_axes([600])
        except (OSError, ValueError):
            pass
        return font

    # -- ink measurement (relative to the pen position on the baseline) --
    def _bn_ink(self, draw, text):
        x, left, right, top, bottom = 0.0, None, None, 0, 0
        for run, face in _runs(text, self.bn, self.bn_fb):
            l, t, r, b = face.getbbox(run, anchor="ls")
            left = x + l if left is None else min(left, x + l)
            right = x + r if right is None else max(right, x + r)
            top, bottom = min(top, t), max(bottom, b)
            x += draw.textlength(run, font=face)
        return left, top, right, bottom

    @staticmethod
    def _ink(font, text):
        return font.getbbox(text, anchor="ls")

    def _draw_bn(self, draw, x, baseline, text, fill):
        for run, face in _runs(text, self.bn, self.bn_fb):
            draw.text((x, baseline), run, font=face, fill=fill, anchor="ls")
            x += draw.textlength(run, font=face)

    def _dot(self, draw, cx, cy, cap):
        r = max(1.0, cap * 0.085)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=FOIL)
        return r

    # -- the tagline line: Bengali · English --
    def tagline_box(self, draw):
        bl, bt, br, bb = self._bn_ink(draw, TAGLINE_BN)
        el, et, er, eb = self._ink(self.en, TAGLINE_EN)
        gap, r = self.cap * self.GAP, max(1.0, self.cap * 0.085)
        en_pen = br + gap + 2 * r + gap - el
        return bl, min(bt, et), en_pen + er, max(bb, eb), en_pen

    def draw_tagline(self, draw, ink_left, baseline):
        bl, _, br, _ = self._bn_ink(draw, TAGLINE_BN)
        en_pen = self.tagline_box(draw)[4]
        x = ink_left - bl
        self._draw_bn(draw, x, baseline, TAGLINE_BN, GOLD_TEXT)
        gap = self.cap * self.GAP
        r = max(1.0, self.cap * 0.085)
        self._dot(draw, x + br + gap + r, baseline - self.cap / 2, self.cap)
        draw.text((x + en_pen, baseline), TAGLINE_EN, font=self.en, fill=INK, anchor="ls")

    # -- the offer line: item · item · … --
    def offer_box(self, items):
        gap, r = self.offer_cap * self.OFFER_GAP, max(1.0, self.offer_cap * 0.085)
        pens, x = [], 0.0
        for i, item in enumerate(items):
            l, t, rr, b = self._ink(self.offer, item)
            if i:
                x += gap + 2 * r + gap - l
            pens.append(x)
            last_right = x + rr
            x = last_right
        first_left = self._ink(self.offer, items[0])[0]
        tops = [self._ink(self.offer, it)[1] for it in items]
        bottoms = [self._ink(self.offer, it)[3] for it in items]
        return first_left, min(tops), last_right, max(bottoms), pens

    def draw_offer(self, draw, ink_left, baseline, items):
        fl, _, _, _, pens = self.offer_box(items)
        x0 = ink_left - fl
        gap, r = self.offer_cap * self.OFFER_GAP, max(1.0, self.offer_cap * 0.085)
        for i, (item, pen) in enumerate(zip(items, pens)):
            draw.text((x0 + pen, baseline), item, font=self.offer, fill=INK_SOFT, anchor="ls")
            if i + 1 < len(items):
                right = x0 + pen + self._ink(self.offer, item)[2]
                self._dot(draw, right + gap + r, baseline - self.offer_cap / 2, self.offer_cap)


def _largest_type(draw, fonts, fits, start):
    size = start
    while size > 6:
        t = _Type(fonts, size)
        if fits(t):
            return t
        size -= 1
    return _Type(fonts, 6)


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
        # Wide strip (LinkedIn): logo on the left; on the right four lines with equal ink gaps:
        # Bengali tagline, English tagline, and the offer split over two lines.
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
        rows = [OFFER_ITEMS[:3], OFFER_ITEMS[3:]]

        def boxes(t):
            bn = t._bn_ink(draw, TAGLINE_BN)
            en = t._ink(t.en, TAGLINE_EN)
            offers = [t.offer_box(r) for r in rows]
            return [(bn[0], bn[1], bn[2], bn[3]), tuple(en)] + [o[:4] for o in offers]

        def fits(t):
            bx = boxes(t)
            gap = t.cap * 0.42
            height = sum(b[3] - b[1] for b in bx) + gap * (len(bx) - 1)
            return max(b[2] - b[0] for b in bx) <= text_w and height <= card_h * 0.8

        t = _largest_type(draw, fonts, fits, int(card_h * 0.2))
        bx = boxes(t)
        gap = t.cap * 0.42
        height = sum(b[3] - b[1] for b in bx) + gap * (len(bx) - 1)
        top = card[1] + (card_h - height) / 2
        for i, b in enumerate(bx):
            baseline = top - b[1]
            if i == 0:
                t._draw_bn(draw, tx - b[0], baseline, TAGLINE_BN, GOLD_TEXT)
            elif i == 1:
                draw.text((tx - b[0], baseline), TAGLINE_EN, font=t.en, fill=INK, anchor="ls")
            else:
                t.draw_offer(draw, tx, baseline, rows[i - 2])
            top += (b[3] - b[1]) + gap
    else:
        # Stacked and vertically centred: logo, gold rule, tagline line, offer line, with the same ink
        # gap between the rule, the tagline line and the offer line.
        text_w = card_w - inset * 10
        lh = int(card_h * 0.50)
        lw = int(logo.width * lh / logo.height)
        if lw > card_w * 0.8:
            lw = int(card_w * 0.8)
            lh = int(logo.height * lw / logo.width)
        logo = logo.resize((lw, lh), Image.LANCZOS)

        def fits(t):
            tb, ob = t.tagline_box(draw), t.offer_box(OFFER_ITEMS)
            return tb[2] - tb[0] <= text_w and ob[2] - ob[0] <= text_w

        t = _largest_type(draw, fonts, fits, int(card_h * 0.075))
        tb, ob = t.tagline_box(draw), t.offer_box(OFFER_ITEMS)
        gap = t.cap * 0.95
        tag_h, off_h = tb[3] - tb[1], ob[3] - ob[1]
        logo_gap = gap * 1.1
        block = lh + logo_gap + gap + tag_h + gap + off_h
        ly = int(card[1] + (card_h - block) / 2)
        img.alpha_composite(logo, (card[0] + (card_w - lw) // 2, ly))
        draw = ImageDraw.Draw(img)
        rule_y = ly + lh + logo_gap
        draw.line([card[0] + card_w * 0.32, rule_y, card[2] - card_w * 0.32, rule_y], fill=FOIL,
                  width=max(1, card_h // 200))
        tag_top = rule_y + gap
        t.draw_tagline(draw, card[0] + (card_w - (tb[2] - tb[0])) / 2, tag_top - tb[1])
        off_top = tag_top + tag_h + gap
        t.draw_offer(draw, card[0] + (card_w - (ob[2] - ob[0])) / 2, off_top - ob[1], OFFER_ITEMS)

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
