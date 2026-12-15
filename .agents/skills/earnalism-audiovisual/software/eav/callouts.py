"""Callout cartouches (capability C4 of references/sekalnama-study.md): an optional keyword label on a shot.

A shot may carry `callouts`: [{"text", "at", "dur", "pos"}]. `at` and `dur` are seconds from the START OF THE SHOT, and
the label must lie inside the shot. `pos` is one of POSITIONS. Callouts are OFF by default: a shot without the key is
planned, keyed and assembled exactly as before; only a shot that carries `callouts` has them in its shot cache key
(the key hashes the whole shot dict) and in the filter graph of the assembly.

One documented default style (the Maison canvas and gold of the cards, a dark red fill): a rounded label, dark red
fill, gold border, white text, drawn with the same fonts and raqm shaping as the burned-in captions (film._caption_fonts,
film._draw_line), at the caption size, on a single line.

Safe area. The box must lie inside the title-safe rectangle (SAFE_FRAC in from every edge), clear of the caption bands
(a burned caption sits at the bottom, or at the top for a shot whose plan says caption "top"; a cue may run across a
cut, so BOTH bands are always kept free) and of the logo lockup (top-right, inside the top band). The validator
estimates the label's width from its length (EST_EM per character, wider than Bengali and Latin text measure); the
render measures the real width and refuses a label that would leave the safe area. This module imports nothing from
the rest of the package at load time (shotplan imports it)."""

MAX_CHARS = 24              # a keyword or a name tag, not a sentence (single line)
MAX_PER_SHOT = 3
MIN_DUR_S = 1.0             # long enough to be read
POSITIONS = ("upper-left", "upper-right", "lower-left", "lower-right")

# Title-safe area and the zones a callout keeps out of (fractions of the frame; they mirror film.CAP_EDGE_FRAC,
# film._caption_fonts (4.5 % type size, two lines) and film.LOGO_*; tests/test_callouts.py pins them to film).
SAFE_FRAC = 0.05            # the 90 % title-safe rectangle: 5 % in from each edge
CAP_BOTTOM_TOP = 0.80       # a two-line bottom caption (with its band) starts at about 0.81 of the height
CAP_TOP_BOTTOM = 0.31       # a top caption, pushed below the logo when wide, ends at about 0.30 of the height
ANCHOR_X = 0.06             # a label's side edge sits this far in from its side of the frame
ANCHOR_UPPER_Y = 0.33       # an upper label's top edge
ANCHOR_LOWER_Y = 0.77       # a lower label's bottom edge
TYPE_FRAC = 0.045           # the type size, as film._caption_fonts: max(14, round(H * 0.045))
EST_EM = 0.70               # estimated advance per character, in em (Bengali measures ~0.49, Latin ~0.47, "W" 0.97)

# The one default style.
FILL = (110, 22, 32)
BORDER = (215, 186, 130)    # film.CARD_GOLD
INK = (255, 255, 255)

CALLOUT_KEYS = ("text", "at", "dur", "pos")


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float("inf")


def type_px(size) -> int:
    return max(14, round(size[1] * TYPE_FRAC))


def estimate_width(text: str, size=(1920, 1080)) -> float:
    return len(text) * EST_EM * type_px(size)


def box(text_w: float, pos: str, size=(1920, 1080)) -> tuple:
    """(x0, y0, x1, y1) of the cartouche for a line of `text_w` pixels at `pos`."""
    W, H = size
    px = type_px(size)
    pad_x, pad_y = round(px * 0.6), round(px * 0.35)
    w = round(text_w) + 2 * pad_x
    h = round(px * 1.3) + 2 * pad_y
    if pos not in POSITIONS:
        raise ValueError(f"callout pos must be one of {', '.join(POSITIONS)}")
    x0 = round(W * ANCHOR_X) if pos.endswith("left") else W - round(W * ANCHOR_X) - w
    y0 = round(H * ANCHOR_UPPER_Y) if pos.startswith("upper") else round(H * ANCHOR_LOWER_Y) - h
    return (x0, y0, x0 + w, y0 + h)


def safe_rect(size=(1920, 1080)) -> tuple:
    W, H = size
    return (SAFE_FRAC * W, SAFE_FRAC * H, (1 - SAFE_FRAC) * W, (1 - SAFE_FRAC) * H)


def box_problem(b: tuple, size=(1920, 1080)):
    """None when `b` is inside the title-safe area and clear of both caption bands (and so the logo), else why not."""
    W, H = size
    sx0, sy0, sx1, sy1 = safe_rect(size)
    if b[0] < sx0 - 1e-6 or b[1] < sy0 - 1e-6 or b[2] > sx1 + 1e-6 or b[3] > sy1 + 1e-6:
        return "leaves the title-safe area"
    if b[3] > CAP_BOTTOM_TOP * H + 1e-6 or b[1] < CAP_TOP_BOTTOM * H - 1e-6:
        return "overlaps the caption band or the logo"
    return None


def _hit(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def problems(shot: dict, size=(1920, 1080)) -> list:
    """Why the callouts of `shot` (a shot dict with start/end) are refused; [] when there are none or all are fine."""
    cs = shot.get("callouts")
    n = shot.get("n", "?")
    if cs is None:
        return []
    if not isinstance(cs, list) or not cs:
        return [f"shot {n} callouts must be a non-empty list of {{text, at, dur, pos}} (or absent)"]
    if len(cs) > MAX_PER_SHOT:
        return [f"shot {n} has {len(cs)} callouts; at most {MAX_PER_SHOT}"]
    span = shot["end"] - shot["start"] if _num(shot.get("start")) and _num(shot.get("end")) else None
    out, boxes = [], []
    for k, c in enumerate(cs, 1):
        where = f"shot {n} callout {k}"
        if not isinstance(c, dict) or set(c) != set(CALLOUT_KEYS):
            out.append(f"{where} needs exactly {', '.join(CALLOUT_KEYS)}")
            continue
        text = c["text"]
        if not isinstance(text, str) or not text.strip() or text != text.strip() or "\n" in text:
            out.append(f"{where} text must be one non-empty line without edge spaces")
            continue
        if len(text) > MAX_CHARS:
            out.append(f"{where} text is {len(text)} characters; at most {MAX_CHARS}")
            continue
        if c["pos"] not in POSITIONS:
            out.append(f"{where} pos must be one of {', '.join(POSITIONS)}")
            continue
        if not _num(c["at"]) or not _num(c["dur"]) or c["at"] < 0 or c["dur"] < MIN_DUR_S - 1e-9:
            out.append(f"{where} needs at >= 0 and dur >= {MIN_DUR_S:g} s (seconds, from the start of the shot)")
            continue
        if span is not None and c["at"] + c["dur"] > span + 1e-6:
            out.append(f"{where} runs {c['at']:g}-{c['at'] + c['dur']:g} s but the shot is {span:g} s long")
            continue
        b = box(estimate_width(text, size), c["pos"], size)
        why = box_problem(b, size)
        if why:
            out.append(f"{where} ({text!r} at {c['pos']}) {why}: shorten the text or use the other side")
            continue
        for j, (o, ob) in enumerate(boxes, 1):
            if c["at"] < o["at"] + o["dur"] and o["at"] < c["at"] + c["dur"] and _hit(b, ob):
                out.append(f"{where} overlaps callout {j} on screen at the same time")
        boxes.append((c, b))
    return out


def clean(raw, n) -> list:
    """The callouts of planner-input shot `n` as the plan stores them (numbers as given, text kept); ValueError when
    the shape is wrong. Time and safe-area checks run once the shot's span is known (`problems`)."""
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"shot {n} callouts must be a non-empty list of {{text, at, dur, pos}} (or absent)")
    out = []
    for k, c in enumerate(raw, 1):
        if not isinstance(c, dict) or set(c) != set(CALLOUT_KEYS):
            raise ValueError(f"shot {n} callout {k} needs exactly {', '.join(CALLOUT_KEYS)}")
        out.append({key: c[key] for key in CALLOUT_KEYS})
    return out


def film_timeline(shots_with_offset: list) -> list:
    """[(start, end, text, pos)] on the film timeline: `shots_with_offset` is [(shot, seconds from the start of the
    film picture to the shot's start)]; a shot's callout `at` counts from its own start."""
    out = []
    for shot, t0 in shots_with_offset:
        for c in shot.get("callouts") or []:
            out.append((round(t0 + c["at"], 3), round(t0 + c["at"] + c["dur"], 3), c["text"], c["pos"]))
    return sorted(out)


# ---------------------------------------------------------------- rendering
def image(active: list, size: tuple, fonts: dict):
    """One transparent RGBA picture with every cartouche of `active` [(text, pos)] drawn: dark red fill, gold
    border, white text. Raises ValueError when a label measured with the real font leaves the safe area."""
    from PIL import Image, ImageDraw
    from . import film
    W, H = size
    px = type_px(size)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for text, pos in active:
        w = film._line_width(text, fonts)
        b = box(w, pos, size)
        why = box_problem(b, size)
        if why:
            raise ValueError(f"callout {text!r} at {pos} measures {b[2] - b[0]} px wide and {why}; shorten it")
        d.rounded_rectangle(b, radius=round((b[3] - b[1]) * 0.35), fill=FILL + (255,), outline=BORDER + (255,),
                            width=max(2, round(px * 0.06)))
        film._draw_line(d, text, b[1] + round(px * 0.35) + round(px * 1.0), fonts, INK + (255,), b[0] + b[2])
    return img


def track(callouts: list, size: tuple, fonts_dir, work) -> "Path":
    """The callouts [(start, end, text, pos)] on the film timeline as a transparent picture sequence (a concat list),
    drawn like the burned captions: one picture per interval between callout edges, the labels showing in it."""
    from pathlib import Path
    from PIL import Image
    from . import film
    if not film._shaping_available():
        raise ValueError("burned-in callouts need Pillow with libraqm")
    W, H = size
    fonts, _ = film._caption_fonts(Path(fonts_dir), H)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    blank = work / "blank.png"
    Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
    edges = sorted({0.0, *(t for a, b, _, _ in callouts for t in (a, b))})
    rows = []
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        live = [(t, p) for s, e, t, p in callouts if s <= a + 1e-9 and e >= b - 1e-9]
        if live:
            png = work / f"co{k:04d}.png"
            image(live, size, fonts).save(png)
            rows.append((png, b - a))
        else:
            rows.append((blank, b - a))
    rows.append((blank, 1.0))     # the list's last picture is held past its end: never a label
    lst = work / "callouts.txt"
    lst.write_text("".join(f"file '{p}'\nduration {dur:.6f}\n" for p, dur in rows) + f"file '{rows[-1][0]}'\n",
                   encoding="utf-8")
    return lst
