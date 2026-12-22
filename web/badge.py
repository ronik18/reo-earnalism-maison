"""Learning badge emblems: one deterministic inline-SVG medallion per track.

The emblem is a pure function of the track id and the track's look. A gold-foil ring and a paper disc (the Maison palette: ivory,
dark burgundy, metallic gold) hold a seal whose motif is one of eleven hand-drawn geometric designs, tinted
with one of five palette accents and ringed with one of three bead patterns: 165 looks. Pages draw a track
in the look stored for it (web.emblems), which no other track has. The gold ring carries an engraved edge of
64 marks that spells out the whole id, so no two tracks share an emblem even without a stored look, and a
track's emblem is stable whatever its title or who earns it. The logo is never used.

The same markup is inlined in pages (inherits the site fonts, no network request) and served standalone as
image/svg+xml. Every piece of text is XML-escaped here, wrapped and truncated to fit the disc by estimated
glyph widths, and clipped to the disc as a last resort.
"""
import hashlib
import math
import unicodedata
import uuid
from xml.sax.saxutils import escape, quoteattr

# Palette (static/maison/bf/bf.css tokens and the Peacock Crest theme), never the logo pixels.
PAPER, PAPER_DEEP = "#FBF6EC", "#F1E6D2"
INK, INK_SOFT = "#2A0B14", "#5E4148"
GOLD_LINE, GOLD_TEXT, GOLD_ON_BINDING = "#B58D3F", "#7A5A1E", "#E9D29A"
FOIL_STOPS = (("0", "#8C6A2A"), (".38", "#E8CF8A"), (".62", "#B58D3F"), (".8", "#F3E2B0"), ("1", "#9A7631"))
ACCENTS = ("#5A1426", "#894353", "#352831", "#7A5A1E", "#3A0C18")
BEADS = ("dots", "dashes", "diamonds")

DISPLAY_FONT = "Cormorant Garamond, Noto Serif Bengali, Georgia, serif"
UI_FONT = "DM Sans, Noto Sans Bengali, system-ui, sans-serif"

SIZE = 480
CX = CY = SIZE // 2
CLIP_R = 186


# ---- deterministic choice ---------------------------------------------------------------------------------

def _seed(track_id):
    return hashlib.sha256(str(uuid.UUID(str(track_id))).encode("ascii")).digest()


def natural_look(track_id):
    """The look the id alone picks: a number below `looks()` that stands for one motif, accent and bead pattern."""
    digest = _seed(track_id)
    motif = int.from_bytes(digest[0:4], "big") % len(MOTIFS)
    accent = int.from_bytes(digest[4:8], "big") % len(ACCENTS)
    beads = int.from_bytes(digest[8:12], "big") % len(BEADS)
    return (motif * len(ACCENTS) + accent) * len(BEADS) + beads


def looks():
    return len(MOTIFS) * len(ACCENTS) * len(BEADS)


def look_parts(look):
    """(motif, accent, beads) positions of a look."""
    pair, beads = divmod(look % looks(), len(BEADS))
    return divmod(pair, len(ACCENTS)) + (beads,)


def emblem_spec(track_id, look=None):
    """The motif, accent, bead pattern and engraved edge for a track. Same id, same emblem, in every process;
    different ids, different emblems (the edge alone tells them apart). `look` is the look stored for the track
    (web.emblems gives every track its own); without one the id picks it."""
    motif, accent, beads = look_parts(natural_look(track_id) if look is None else look)
    return {"motif": MOTIF_NAMES[motif], "accent": ACCENTS[accent], "beads": BEADS[beads], "edge": edge_marks(track_id)}


# The engraved edge carries the whole 128-bit id, two bits a mark, so two tracks never share an emblem. The id is
# first passed through a fixed one-to-one scramble (odd multiplications and half-width folds, each reversible), so
# neighbouring ids do not get neighbouring edges; `edge_track_id` runs it backwards.
EDGE_MARKS = 64
_BITS = (1 << 128) - 1
_MIX = (0x9E3779B97F4A7C15F39CC0605CEDC835, 0xC2B2AE3D27D4EB4F165667B19E3779F9, 0xD6E8FEB86659FD93A0761D6478BD642F)


def edge_marks(track_id):
    """The edge of a track's emblem: 64 digits, each 0 to 3. Different ids always give different edges."""
    x = uuid.UUID(str(track_id)).int
    for factor in _MIX:
        x = (x * factor) & _BITS
        x ^= x >> 64
    return "".join(str((x >> (2 * i)) & 3) for i in range(EDGE_MARKS))


def edge_track_id(marks):
    """The track id an edge was engraved from (the reverse of `edge_marks`)."""
    if len(marks) != EDGE_MARKS or set(marks) - set("0123"):
        raise ValueError("an edge is 64 digits, each 0 to 3")
    x = sum(int(digit) << (2 * i) for i, digit in enumerate(marks))
    for factor in reversed(_MIX):
        x ^= x >> 64
        x = (x * pow(factor, -1, 1 << 128)) & _BITS
    return uuid.UUID(int=x)


# ---- motifs: drawn around (0, 0), about 34 units of radius, on a dark accent seal -------------------------

F, L = GOLD_ON_BINDING, PAPER  # foreground gold, light ivory


def _lotus(accent):
    petal = "M0,0 C-9,-9 -10,-24 0,-33 C10,-24 9,-9 0,0Z"
    out = [f'<g transform="translate(0,15)">']
    for angle, fill in ((-62, "none"), (62, "none"), (-31, F), (31, F), (0, L)):
        out.append(f'<path d="{petal}" transform="rotate({angle})" fill="{fill}" stroke="{F}" stroke-width="1.6" '
                   f'stroke-linejoin="round" fill-opacity="{".9" if fill != "none" else "0"}"/>')
    out.append('</g>')
    out.append(f'<path d="M-26,21 Q0,33 26,21" fill="none" stroke="{F}" stroke-width="1.8" stroke-linecap="round"/>')
    return "".join(out)


def _book(accent):
    page = "M0,-12 C-9,-19 -22,-20 -32,-16 L-32,17 C-22,13 -9,13 0,20Z"
    return (f'<path d="{page}" fill="{L}" fill-opacity=".92" stroke="{F}" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<path d="{page}" transform="scale(-1,1)" fill="{L}" fill-opacity=".92" stroke="{F}" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<path d="M0,-12 V20" stroke="{F}" stroke-width="1.8"/>'
            f'<path d="M-25,-8 C-19,-10 -12,-9 -6,-5 M-25,-1 C-19,-3 -12,-2 -6,2 M-25,6 C-19,4 -12,5 -6,9 '
            f'M25,-8 C19,-10 12,-9 6,-5 M25,-1 C19,-3 12,-2 6,2 M25,6 C19,4 12,5 6,9" fill="none" stroke="{F}" '
            f'stroke-width="1.1" stroke-linecap="round" opacity=".75"/>'
            f'<path d="M0,-27 L2.6,-21 L9,-21 L3.9,-17.4 L5.9,-11.2 L0,-14.8 L-5.9,-11.2 L-3.9,-17.4 L-9,-21 L-2.6,-21Z" fill="{F}"/>')


def _star8(accent):
    outer, inner = 34, 14
    pts = []
    for i in range(16):
        r = outer if i % 2 == 0 else inner
        a = math.pi * i / 8 - math.pi / 2
        pts.append(f"{r * math.cos(a):.2f},{r * math.sin(a):.2f}")
    return (f'<polygon points="{" ".join(pts)}" fill="{F}" fill-opacity=".92" stroke="{L}" stroke-width="1.2" stroke-linejoin="round"/>'
            f'<circle r="8.5" fill="none" stroke="{accent}" stroke-width="1.6"/><circle r="3.4" fill="{accent}"/>')


def _sunrise(accent):
    rays = []
    for i in range(7):
        a = math.pi + math.pi * (i + 1) / 8
        rays.append(f'M{20 * math.cos(a):.2f},{12 + 20 * math.sin(a):.2f} L{32 * math.cos(a):.2f},{12 + 32 * math.sin(a):.2f}')
    return (f'<path d="M-15,12 A15,15 0 0 1 15,12Z" fill="{F}"/>'
            f'<path d="{" ".join(rays)}" stroke="{F}" stroke-width="2.2" stroke-linecap="round" fill="none"/>'
            f'<path d="M-32,12 H32" stroke="{L}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<path d="M-24,19 H24 M-15,26 H15" stroke="{L}" stroke-width="1.6" stroke-linecap="round" opacity=".8"/>')


def _arches(accent):
    def arch(half, top, bottom, fill, opacity):
        return (f'<path d="M{-half},{bottom} V{top + half} A{half},{half} 0 0 1 {half},{top + half} V{bottom}Z" '
                f'fill="{fill}" fill-opacity="{opacity}" stroke="{F}" stroke-width="1.7" stroke-linejoin="round"/>')
    return (arch(27, -28, 27, "none", 1) + arch(19, -16, 27, L, .16) + arch(11, -4, 27, F, .9)
            + f'<path d="M-34,27 H34" stroke="{F}" stroke-width="1.8" stroke-linecap="round"/>')


def _hexagram(accent):
    hexagon = " ".join(f"{33 * math.cos(math.pi / 3 * i - math.pi / 2):.2f},{33 * math.sin(math.pi / 3 * i - math.pi / 2):.2f}" for i in range(6))
    up = " ".join(f"{28 * math.cos(2 * math.pi / 3 * i - math.pi / 2):.2f},{28 * math.sin(2 * math.pi / 3 * i - math.pi / 2):.2f}" for i in range(3))
    down = " ".join(f"{28 * math.cos(2 * math.pi / 3 * i + math.pi / 2):.2f},{28 * math.sin(2 * math.pi / 3 * i + math.pi / 2):.2f}" for i in range(3))
    return (f'<polygon points="{hexagon}" fill="none" stroke="{F}" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<polygon points="{up}" fill="{F}" fill-opacity=".9" stroke="{L}" stroke-width="1.1" stroke-linejoin="round"/>'
            f'<polygon points="{down}" fill="none" stroke="{L}" stroke-width="1.8" stroke-linejoin="round"/>'
            f'<circle r="4" fill="{accent}"/>')


def _waves(accent):
    def wave(y):
        return f'M-32,{y} Q-24,{y - 9} -16,{y} T0,{y} T16,{y} T32,{y}'
    return (f'<circle cx="0" cy="-19" r="9" fill="{F}"/>'
            f'<path d="{wave(-1)}" fill="none" stroke="{L}" stroke-width="2.4" stroke-linecap="round"/>'
            f'<path d="{wave(11)}" fill="none" stroke="{F}" stroke-width="2.4" stroke-linecap="round"/>'
            f'<path d="{wave(23)}" fill="none" stroke="{L}" stroke-width="2.4" stroke-linecap="round" opacity=".8"/>')


def _peaks(accent):
    return (f'<circle cx="17" cy="-20" r="8" fill="{F}" fill-opacity=".9"/>'
            f'<polygon points="-34,26 -12,-14 8,26" fill="{L}" fill-opacity=".92" stroke="{F}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<polygon points="-4,26 14,-3 34,26" fill="{F}" stroke="{L}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<polygon points="-12,-14 -17.6,-5 -12,-8 -6.4,-5" fill="{accent}" opacity=".75"/>')


def _squares(accent):
    out = []
    for i, (side, rot) in enumerate(((46, 0), (46, 22.5), (46, 45), (46, 67.5))):
        out.append(f'<rect x="{-side / 2}" y="{-side / 2}" width="{side}" height="{side}" transform="rotate({rot})" fill="none" '
                   f'stroke="{F if i % 2 == 0 else L}" stroke-width="1.6" stroke-linejoin="round"/>')
    out.append(f'<circle r="7" fill="{F}"/><circle r="2.6" fill="{accent}"/>')
    return "".join(out)


def _steps(accent):
    bars = [(-31, 14), (-17, 4), (-3, -6), (11, -16)]
    out = [f'<rect x="{x}" y="{y}" width="12" height="{27 - y}" rx="1.2" fill="{F if i == 3 else L}" '
           f'fill-opacity="{1 if i == 3 else .9}" stroke="{F}" stroke-width="1.2"/>' for i, (x, y) in enumerate(bars)]
    out.append(f'<path d="M17,-24 L20.2,-18 L26,-17 L21.6,-12.6 L22.8,-6.4 L17,-9.6 L11.2,-6.4 L12.4,-12.6 L8,-17 L13.8,-18Z" '
               f'transform="translate(0,-6)" fill="{F}" stroke="{L}" stroke-width="1"/>')
    return "".join(out)


def _compass(accent):
    ticks = "".join(f'<path d="M0,-33 V-29" transform="rotate({a})" stroke="{F}" stroke-width="1.6" stroke-linecap="round"/>' for a in range(0, 360, 30))
    return (f'<circle r="29" fill="none" stroke="{F}" stroke-width="1.6"/>{ticks}'
            f'<polygon points="0,-24 6,0 0,24 -6,0" fill="{F}" stroke="{L}" stroke-width="1" stroke-linejoin="round"/>'
            f'<polygon points="-24,0 0,6 24,0 0,-6" fill="none" stroke="{L}" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<circle r="3.2" fill="{accent}"/>')


MOTIF_FUNCS = (
    ("lotus", _lotus), ("book", _book), ("star", _star8), ("sunrise", _sunrise), ("arches", _arches), ("hexagram", _hexagram),
    ("waves", _waves), ("peaks", _peaks), ("squares", _squares), ("steps", _steps), ("compass", _compass),
)
MOTIF_NAMES = tuple(name for name, _ in MOTIF_FUNCS)
MOTIFS = tuple(fn for _, fn in MOTIF_FUNCS)


# ---- text fitting -------------------------------------------------------------------------------------------

_NARROW = set("iljtfIr.,;:'|!()[]’‘ -–·")
_WIDE = set("mwMW@%")
ZWJ = {"‌", "‍"}
VIRAMA = "্"


def _control_free(value):
    """Drop what XML 1.0 cannot carry (and bidi/format controls that could reorder the page around the badge)."""
    out = []
    for ch in str(value or ""):
        cat = unicodedata.category(ch)
        if ch in ("\t", "\n", "\r"):
            out.append(" ")
        elif cat in ("Cc", "Cs", "Co", "Cn") or ch in ("￾", "￿") or (cat == "Cf" and ch not in ZWJ):
            continue
        else:
            out.append(ch)
    return " ".join("".join(out).split())


def _char_em(ch, after_virama):
    cat = unicodedata.category(ch)
    if ch in ZWJ or cat == "Mn":
        return 0.0
    if cat == "Mc":
        return 0.32
    if "ঀ" <= ch <= "৿":
        return 0.42 if after_virama else (0.5 if "০" <= ch <= "৯" else 0.78)
    if ch == " ":
        return 0.26
    if ch in _NARROW:
        return 0.3
    if ch in _WIDE:
        return 0.88
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 1.0
    if ch.isupper():
        return 0.7
    if ch.isdigit():
        return 0.56
    return 0.53


def text_width(value, size, letter=0.0):
    total, prev = 0.0, ""
    for ch in value:
        total += _char_em(ch, prev == VIRAMA) * size + letter
        prev = ch
    return total


def _clusters(word):
    """Split a word into pieces that never separate a base letter from its marks or a conjunct."""
    out = []
    for ch in word:
        glue = out and (unicodedata.category(ch) in ("Mn", "Mc", "Me") or ch in ZWJ or out[-1][-1] in ZWJ or out[-1][-1] == VIRAMA)
        if glue:
            out[-1] += ch
        else:
            out.append(ch)
    return out


def _wrap(value, size, width, max_lines):
    """Greedy wrap into lines no wider than `width`. Words longer than a line are broken at cluster edges.
    Returns (lines, complete); when not complete, the last line carries an ellipsis."""
    ellipsis = "…"
    words = value.split(" ")
    lines, current = [], ""
    for word in words:
        pieces = [word]
        if text_width(word, size) > width:
            pieces = []
            part = ""
            for cluster in _clusters(word):
                if part and text_width(part + cluster, size) > width:
                    pieces.append(part)
                    part = ""
                part += cluster
            pieces.append(part)
        for i, piece in enumerate(pieces):
            candidate = f"{current} {piece}" if current and i == 0 else piece if not current else None
            if candidate is not None and text_width(candidate, size) <= width:
                current = candidate
                continue
            if current:
                lines.append(current)
            current = piece
    if current:
        lines.append(current)
    if len(lines) <= max_lines:
        return lines, True
    kept = lines[:max_lines]
    last = kept[-1]
    clusters = _clusters(last)
    while clusters and text_width("".join(clusters) + ellipsis, size) > width:
        clusters.pop()
    kept[-1] = ("".join(clusters).rstrip() + ellipsis)
    return kept, False


def _fit(value, sizes, width, max_lines):
    """The largest size in `sizes` at which `value` fits in `max_lines`; else the smallest, truncated with an ellipsis."""
    for size in sizes:
        lines, complete = _wrap(value, size, width, max_lines)
        if complete:
            return size, lines
    size = sizes[-1]
    return size, _wrap(value, size, width, max_lines)[0]


# ---- drawing ------------------------------------------------------------------------------------------------

def _beads(kind):
    out = []
    for i in range(48):
        angle = 360 / 48 * i
        if kind == "dots":
            out.append(f'<circle cx="{CX}" cy="{CY - 207}" r="2.3" transform="rotate({angle:.2f} {CX} {CY})"/>')
        elif kind == "dashes":
            out.append(f'<rect x="{CX - 1.3}" y="{CY - 212}" width="2.6" height="10" rx="1.3" transform="rotate({angle:.2f} {CX} {CY})"/>')
        else:
            out.append(f'<path d="M{CX},{CY - 212} l3.6,5 l-3.6,5 l-3.6,-5Z" transform="rotate({angle:.2f} {CX} {CY})"/>')
    return "".join(out)


EDGE_R = 232.4  # the middle of the free band of the gold ring, between its inner highlight (226) and its rim line (239)
EDGE_HALF = (0.8, 2.0, 3.2, 4.4)  # half the length of a mark, by digit; with its round caps the longest spans 227 to 237.8


def _edge(marks):
    """The engraved edge as one path: a radial mark per digit, clockwise from the top, its length set by the digit."""
    out = []
    for i, digit in enumerate(marks):
        a = 2 * math.pi * i / len(marks)
        sin, cos, half = math.sin(a), math.cos(a), EDGE_HALF[int(digit)]
        out.append(f"M{CX + (EDGE_R - half) * sin:.1f},{CY - (EDGE_R - half) * cos:.1f}"
                   f"L{CX + (EDGE_R + half) * sin:.1f},{CY - (EDGE_R + half) * cos:.1f}")
    return "".join(out)


def _text_lines(lines, x, y, size, line_height, **attrs):
    extra = "".join(f' {k.replace("_", "-")}={quoteattr(str(v))}' for k, v in attrs.items())
    out = []
    for i, line in enumerate(lines):
        out.append(f'<text x="{x}" y="{y + i * line_height:.1f}" font-size="{size}"{extra}>{escape(line)}</text>')
    return "".join(out)


def render_badge_svg(*, track_id, track_title, display_name="", lessons=0, issued_label="", lessons_label="",
                     badge_word="Badge", track_locale="en", compact=False, standalone=False, uid=None, look=None):
    """The badge as one `<svg>` string.

    compact: seal and ring only, for small sizes (no text). standalone: adds the XML namespace, a fixed pixel size,
    <title>/<desc>, and the font stack on the root, so the file renders on its own. Inline copies take `uid`
    (any short string unique on the page) so gradient ids do not clash. look: the track's stored look, if it has one.
    """
    spec = emblem_spec(track_id, look)
    accent = spec["accent"]
    title = _control_free(track_title) or badge_word
    name = _control_free(display_name)
    label = f"{badge_word}: {title}"
    ident = uid or hashlib.sha256((str(track_id) + ("c" if compact else "f")).encode()).hexdigest()[:8]
    foil, shade = f"foil-{ident}", f"shade-{ident}"
    clip = f"disc-{ident}"
    motif = dict(MOTIF_FUNCS)[spec["motif"]](accent)
    attrs = ['viewBox="0 0 480 480"', 'role="img"', f"aria-label={quoteattr(label)}", f'font-family="{DISPLAY_FONT}"']
    if standalone:
        attrs = ['xmlns="http://www.w3.org/2000/svg"', 'width="480"', 'height="480"'] + attrs
    else:
        attrs += ['class="bfp-badge-svg"', 'focusable="false"']
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in FOIL_STOPS)
    parts = [
        f'<svg {" ".join(attrs)}>',
        f'<title>{escape(label)}</title>' if standalone else "",
        (f'<desc>{escape(" · ".join(x for x in (name, lessons_label, issued_label) if x))}</desc>' if standalone and name else ""),
        f'<defs><linearGradient id="{foil}" x1="0" y1="0" x2="1" y2="1">{stops}</linearGradient>'
        f'<radialGradient id="{shade}" cx=".5" cy=".42" r=".62"><stop offset=".7" stop-color="{PAPER}"/>'
        f'<stop offset="1" stop-color="{PAPER_DEEP}"/></radialGradient>'
        f'<clipPath id="{clip}"><circle cx="{CX}" cy="{CY}" r="{CLIP_R}"/></clipPath></defs>',
        # gold ring, its hairlines and beads
        f'<circle cx="{CX}" cy="{CY}" r="239" fill="url(#{foil})"/>',
        f'<circle cx="{CX}" cy="{CY}" r="239" fill="none" stroke="#8C6A2A" stroke-width="1.2"/>',
        f'<circle cx="{CX}" cy="{CY}" r="221" fill="{PAPER_DEEP}"/>',
        f'<circle cx="{CX}" cy="{CY}" r="221" fill="none" stroke="#8C6A2A" stroke-width="1.2"/>',
        f'<circle cx="{CX}" cy="{CY}" r="226" fill="none" stroke="{PAPER}" stroke-opacity=".55" stroke-width="1"/>',
        f'<path d="{_edge(spec["edge"])}" fill="none" stroke="#8C6A2A" stroke-opacity=".8" stroke-width="2" stroke-linecap="round"/>',
        f'<g fill="{GOLD_LINE}">{_beads(spec["beads"])}</g>',
        f'<circle cx="{CX}" cy="{CY}" r="196" fill="url(#{shade})" stroke="{GOLD_LINE}" stroke-width="1.6"/>',
        f'<circle cx="{CX}" cy="{CY}" r="190" fill="none" stroke="{GOLD_LINE}" stroke-width=".8" stroke-opacity=".7"/>',
    ]
    seal_y = CY if compact else 126
    scale = 2.5 if compact else 1.2
    parts.append(
        f'<g transform="translate({CX} {seal_y})"><g transform="scale({scale})">'
        f'<circle r="49" fill="url(#{foil})"/><circle r="46" fill="{accent}"/>'
        f'<circle r="43" fill="none" stroke="{GOLD_ON_BINDING}" stroke-width=".8" stroke-opacity=".6" stroke-dasharray="1.2 3.2" stroke-linecap="round"/>'
        f'{motif}</g></g>')
    if not compact:
        body = [f'<g clip-path="url(#{clip})" text-anchor="middle">']
        body.append(f'<text x="{CX}" y="214" font-size="12" font-weight="600" letter-spacing="5" fill="{GOLD_TEXT}" font-family="{UI_FONT}">{escape(badge_word.upper())}</text>')
        t_size, t_lines = _fit(title, (30, 27, 24, 21, 19), 320, 2)
        t_lh = t_size * 1.08
        body.append(_text_lines(t_lines, CX, 252 if len(t_lines) == 2 else 266, t_size, t_lh, fill=INK, font_weight=600,
                                xml_lang=track_locale, lang=track_locale))
        body.append(f'<g stroke="{GOLD_LINE}" stroke-width="1.2" stroke-linecap="round"><path d="M{CX - 62},306 H{CX - 14} M{CX + 14},306 H{CX + 62}"/></g>'
                    f'<path d="M{CX},300.5 l5.5,5.5 l-5.5,5.5 l-5.5,-5.5Z" fill="{GOLD_LINE}"/>')
        if name:
            n_size, n_lines = _fit(name, (28, 25, 22, 19), 290, 1)
            if len(n_lines) == 1 and not _wrap(name, n_size, 290, 1)[1]:
                n_size, n_lines = _fit(name, (21, 19, 17), 280, 2)
            n_lh = n_size * 1.12
            body.append(_text_lines(n_lines, CX, 348 if len(n_lines) == 1 else 340, n_size, n_lh, fill=accent, font_weight=500,
                                    font_style="italic" if _latin(name) else "normal"))
        stats = " · ".join(x for x in (lessons_label, issued_label) if x)
        if stats:
            s_size, s_lines = _fit(_control_free(stats), (14, 13, 12, 11), 232, 1)
            body.append(_text_lines(s_lines, CX, 398, s_size, s_size, fill=INK_SOFT, font_family=UI_FONT, font_weight=500))
        body.append("</g>")
        parts.append("".join(body))
    parts.append("</svg>")
    return "".join(parts)


def _latin(value):
    return all(ord(c) < 0x250 or not c.isalpha() for c in value)



def render_for_data(data, *, ui_locale="en", standalone=False, compact=False, uid=None):
    """The emblem for the public badge fields (badge_id, display_name, track_id, track_title, track_locale,
    lessons_completed, issued_at), with its labels from the interface catalogue."""
    from django.utils import timezone
    from django.utils.dateformat import format as date_format
    from .emblems import track_look
    from .i18n import text
    lessons = int(data.get("lessons_completed") or 0)
    issued = data.get("issued_at")
    return render_badge_svg(
        track_id=data["track_id"], track_title=data["track_title"], display_name=data["display_name"], lessons=lessons,
        lessons_label=text("badge_lessons_one", ui_locale) if lessons == 1 else text("badge_lessons_many", ui_locale).format(n=lessons),
        issued_label=date_format(timezone.localtime(issued), "j M Y") if issued else "",
        badge_word=text("badge", ui_locale), track_locale=data.get("track_locale") or "en",
        standalone=standalone, compact=compact, uid=uid, look=track_look(data["track_id"]))
