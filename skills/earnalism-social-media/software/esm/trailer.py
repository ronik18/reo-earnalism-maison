"""Brand trailer renderer: the 42-second introduction film, picture and captions only.

Frames are composed with Pillow and piped to ffmpeg (H.264, yuv420p, 30 fps). The voice is added later:
narration comes from the integration line's Modal route, so this renders a picture-locked cut whose shot
timings match the script in production/social/brand-intro.md. Nothing is invented: shots are the live site
(public pages captured with Playwright), the owner's covers and quote cards, and the official logo card.
"""
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from eav.social import _runs

PAPER = (251, 246, 236)
INK = (42, 11, 20)
GOLD = (233, 210, 154)
FOIL = (181, 141, 63)
BINDING_DEEP = (42, 9, 16)

FPS = 30

# (start s, end s, kind, asset key, caption lines [(text, script)]); script "bn" or "en".
SHOTS = [
    (0.0, 4.0, "wall", "wall", [("গল্পে শেখা, শেখায় গল্প", "bn")]),
    (4.0, 8.0, "banner", "banner", [("Stories that teach. Learning that stays.", "en")]),
    (8.0, 14.0, "card", "quote", [("Classic Bengali and English stories,", "en"),
                                   ("restored from their original editions.", "en")]),
    (14.0, 19.0, "page", "home", [("Free to read, in Bengali or English.", "en")]),
    (19.0, 24.0, "page", "listen", [("Listen to narrated editions.", "en")]),
    (24.0, 29.0, "page", "pair", [("Read Bengali and English side by side.", "en")]),
    (29.0, 34.0, "page", "learn", [("Learn with tracks, quizzes and certificates.", "en")]),
    (34.0, 38.0, "page", "library", [("A growing library, plus science and curious facts.", "en")]),
    (38.0, 42.0, "end", "banner", [("theearnalism.com", "en"), ("Start reading free", "en")]),
]
DURATION = SHOTS[-1][1]
FADE = 0.6


def _ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


class Trailer:
    def __init__(self, assets: dict, fonts: dict, size=(1920, 1080)):
        self.w, self.h = size
        self.fonts = fonts
        self.src = {k: Image.open(v).convert("RGB") for k, v in assets.items()}
        self.bg = self._blur_wall()
        self.cache = {}

    def _blur_wall(self):
        wall = self.src["wall"]
        scale = max(self.w / wall.width, self.h / wall.height)
        img = wall.resize((int(wall.width * scale), int(wall.height * scale)), Image.LANCZOS)
        img = img.crop(((img.width - self.w) // 2, (img.height - self.h) // 2,
                        (img.width - self.w) // 2 + self.w, (img.height - self.h) // 2 + self.h))
        veil = Image.new("RGB", img.size, BINDING_DEEP)
        return Image.blend(img.filter(ImageFilter.GaussianBlur(6)), veil, 0.55)

    # -- shot pictures --
    def _cover(self, img, zoom, focus=(0.5, 0.5)):
        scale = max(self.w / img.width, self.h / img.height) * zoom
        rw, rh = int(img.width * scale), int(img.height * scale)
        key = (id(img), rw)
        if key not in self.cache:
            self.cache = {k: v for k, v in self.cache.items() if k[0] != id(img)}
            self.cache[key] = img.resize((rw, rh), Image.LANCZOS)
        big = self.cache[key]
        x = int((rw - self.w) * focus[0])
        y = int((rh - self.h) * focus[1])
        return big.crop((x, y, x + self.w, y + self.h))

    def _framed(self, page: Image.Image, t: float):
        """A site page as a paper sheet with a gold hairline, scrolling gently down."""
        frame = self.bg.copy()
        portrait = self.h > self.w
        fw = int(self.w * (0.90 if portrait else 0.62))
        # Portrait shows 72% of the page width from the content margin, so its text stays readable on a phone.
        src_w = int(page.width * (0.72 if portrait else 1.0))
        src_x = int(page.width * 0.10) if portrait else 0  # the site's content column starts ~10% in
        scale = fw / src_w
        view_h = int(self.h * (0.62 if portrait else 0.70))
        src_view = int(view_h / scale)
        max_scroll = max(0, page.height - src_view)
        top = int(min(max_scroll, page.width * 0.14) * _ease(t))
        crop = page.crop((src_x, top, src_x + src_w, top + src_view)).resize((fw, view_h), Image.LANCZOS)
        x, y = (self.w - fw) // 2, int(self.h * (0.10 if portrait else 0.07))
        shadow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rectangle([x + 10, y + 26, x + fw + 10, y + view_h + 26], fill=(8, 2, 4, 200))
        frame = Image.alpha_composite(frame.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(26)))
        frame.paste(crop, (x, y))
        d = ImageDraw.Draw(frame)
        d.rectangle([x - 1, y - 1, x + fw, y + view_h], outline=FOIL, width=2)
        return frame.convert("RGB")

    def _card(self, card: Image.Image, t: float):
        frame = self.bg.copy().convert("RGBA")
        side = int(min(self.h * 0.66, self.w * 0.86) * (1.0 + 0.04 * _ease(t)))
        img = card.resize((side, side), Image.LANCZOS)
        x, y = (self.w - side) // 2, int(self.h * 0.40 - side / 2)
        shadow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rectangle([x + 10, y + 26, x + side + 10, y + side + 26], fill=(8, 2, 4, 200))
        frame = Image.alpha_composite(frame, shadow.filter(ImageFilter.GaussianBlur(26)))
        frame.paste(img, (x, y))
        ImageDraw.Draw(frame).rectangle([x - 1, y - 1, x + side, y + side], outline=FOIL, width=2)
        return frame.convert("RGB")

    def _portrait_card(self, t):
        """Portrait formats: the banner's ivory logo card (inside its safe area), cut out and centred."""
        b = self.src["banner"]
        sx = b.width / 2560
        card = b.crop((int(507 * sx), int(509 * sx), int(2053 * sx), int(932 * sx)))
        cw = int(self.w * 0.94 * (1.0 + 0.02 * _ease(t)))
        ch = int(card.height * cw / card.width)
        frame = self.bg.copy()
        frame.paste(card.resize((cw, ch), Image.LANCZOS), ((self.w - cw) // 2, int(self.h * 0.40 - ch / 2)))
        return frame

    def picture(self, kind, key, t):
        if kind == "wall":
            return Image.blend(self._cover(self.src["wall"], 1.0 + 0.10 * _ease(t)),
                               Image.new("RGB", (self.w, self.h), BINDING_DEEP), 0.35)
        if kind in ("banner", "end") and self.h > self.w:
            return self._portrait_card(t)
        if kind == "banner":
            return self._cover(self.src["banner"], 1.12 - 0.08 * _ease(t))
        if kind == "end":
            return self._cover(self.src["banner"], 1.04 + 0.02 * _ease(t))
        if kind == "card":
            return self._card(self.src[key], t)
        return self._framed(self.src[key], t)

    # -- captions --
    def _font(self, script, size):
        if script == "bn":
            return ImageFont.truetype(str(self.fonts["bengali"]), size), ImageFont.truetype(str(self.fonts["ui"]), size)
        f = ImageFont.truetype(str(self.fonts["display"]), size)
        try:
            f.set_variation_by_axes([600])
        except (OSError, ValueError):
            pass
        return f, None

    def _text_w(self, d, text, font, fb):
        if fb is None:
            return d.textlength(text, font=font)
        return sum(d.textlength(r, font=f) for r, f in _runs(text, font, fb))

    def caption(self, frame, lines, alpha, kind):
        if alpha <= 0:
            return frame
        layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        big = kind in ("wall",)
        base = min(self.w, self.h)
        size = int(base * (0.075 if big else 0.048))
        y = int(self.h * (0.47 if big else 0.82))
        if kind == "end":
            y = int(self.h * 0.80)
        if kind == "banner":
            y = int(self.h * 0.86)
        wrapped = []
        for text, script in lines:
            font, fb = self._font(script, size)
            if self._text_w(d, text, font, fb) > self.w * 0.9 and " " in text:
                words = text.split(" ")
                best = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(text) / 2))
                wrapped += [(" ".join(words[:best]), script), (" ".join(words[best:]), script)]
            else:
                wrapped.append((text, script))
        lines = wrapped
        # soft band behind lower-third captions for legibility
        if not big:
            band = Image.new("RGBA", frame.size, (0, 0, 0, 0))
            bh = int(size * (1.5 * len(lines) + 0.9))
            ImageDraw.Draw(band).rectangle([0, y - int(size * 0.55), self.w, y - int(size * 0.55) + bh],
                                           fill=BINDING_DEEP + (int(170 * alpha),))
            layer = Image.alpha_composite(layer, band.filter(ImageFilter.GaussianBlur(18)))
            d = ImageDraw.Draw(layer)
        for i, (text, script) in enumerate(lines):
            font, fb = self._font(script, size)
            tw = self._text_w(d, text, font, fb)
            x = (self.w - tw) / 2
            yy = y + i * int(size * 1.45)
            colour = GOLD + (int(255 * alpha),)
            if fb is None:
                d.text((x, yy), text, font=font, fill=(PAPER if i == 0 or kind != "end" else GOLD) + (int(255 * alpha),))
            else:
                for run, face in _runs(text, font, fb):
                    d.text((x, yy), run, font=face, fill=colour)
                    x += d.textlength(run, font=face)
        if big:
            rule_w = int(self.w * 0.12)
            d.line([(self.w - rule_w) / 2, y + size * 1.5, (self.w + rule_w) / 2, y + size * 1.5],
                   fill=FOIL + (int(255 * alpha),), width=2)
        return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")

    def frame(self, sec):
        idx = next(i for i, s in enumerate(SHOTS) if s[0] <= sec < s[1] or i == len(SHOTS) - 1)
        start, end, kind, key, lines = SHOTS[idx]
        t = (sec - start) / (end - start)
        img = self.picture(kind, key, t)
        cap_alpha = min(1.0, (sec - start - 0.3) / 0.5, (end - sec) / 0.4)
        img = self.caption(img, lines, cap_alpha, kind)
        # crossfade into the next shot during the last FADE seconds
        if idx + 1 < len(SHOTS) and sec > end - FADE:
            n_start, n_end, n_kind, n_key, _ = SHOTS[idx + 1]
            nxt = self.picture(n_kind, n_key, 0.0)
            img = Image.blend(img, nxt, _ease((sec - (end - FADE)) / FADE))
        if sec < 0.6:  # fade in from black
            img = Image.blend(Image.new("RGB", img.size, (0, 0, 0)), img, _ease(sec / 0.6))
        if sec > DURATION - 0.8:  # fade out
            img = Image.blend(img, Image.new("RGB", img.size, (0, 0, 0)), _ease((sec - (DURATION - 0.8)) / 0.8))
        return img

    def render(self, out: Path, audio: Path = None):
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{self.w}x{self.h}", "-r", str(FPS), "-i", "-"]
        if audio:
            cmd += ["-i", str(audio), "-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(out)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for n in range(int(DURATION * FPS)):
            proc.stdin.write(self.frame(n / FPS).tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg failed")
        return out
