"""Social kit: campaign-tagged links, YouTube film description with chapters, reel posts, quote cards.

Everything here is derived from the production record and the book's own text; nothing is
invented. Links follow docs/CAMPAIGN_LINKS.md so Maison attributes signups to the post.
Writing a kit publishes nothing: posting still needs the owner's destination instruction.
"""
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from PIL import Image, ImageDraw, ImageFont, features

SOURCES = ("youtube", "instagram", "facebook", "x", "whatsapp", "newsletter", "google_play",
           "podcast", "school", "partner")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
CARD = 1080
MIN_CHAPTERS, MIN_CHAPTER_S = 3, 10.0  # YouTube's own chapter rules
YOUTUBE_DESCRIPTION_LIMIT = 5000
# Distribution strategy (references/distribution-strategy.md, 12 Dec 2026). A specific disclosure that names what AI made and
# what the house did lowers the engagement cost of an AI label (Carney, Riveros & Tully, "Made With AI", MSI working paper);
# every word must stay true of every film the kit is written for.
HOW_MADE = ("How it was made: the narration reads the text of this edition; the pictures and the voice are made with "
            "AI tools; Earnalism plans every scene and checks the finished film before release.")
UPLOAD_CHECKLIST = """DRAFT — no publication clearance. Final export requires the canonical `release-gate --verify --export-package` for this exact candidate and destination.

# YouTube upload checklist: {target}

Standing rules (references/distribution-strategy.md). Tick each one in YouTube Studio; nothing here is posted for you.

- [ ] Altered or synthetic content: **Yes**, on every upload (house rule, even where YouTube exempts stylised animation;
      the AI narrator's voice is synthetic). Never switched off or contested to hide it.
- [ ] Audience: {audience}
      Keep the per-video rationale with the reviewed package; website account ages do not determine this selection.
- [ ] Description pasted unchanged from `{description}` (it carries the AI credits and the "How it was made" line).
- [ ] Title from the packaging pick (`make/packaging/{target}/pick.json`; its `picked_by` says who picked: the skill
      under the owner's delegation, or the owner): Bengali title || author || romanised title, one subject, no clickbait
      the film does not pay off.
- [ ] Thumbnail from the same pick (no logo on the thumbnail).
- [ ] Chapters present when the description has them; captions file uploaded (`film/{target}/{target}.vtt`).
- [ ] Added to its playlist (series, else author) and the end screen points to the next film in that playlist.
- [ ] Second audio track only when the same edition's narration in that language is cleared (multi-language audio).
- [ ] Shorts: the season plan's two per film, each a different scene with its own hook, vertical `reel` route, posted
      on the planned days; never the same clip twice, never a cropped letterbox of the film.
- [ ] Publish only on the owner's instruction for this destination, at the season slot.
"""
QUOTE_MAX_CHARS = 220


def campaign_url(site: str, edition_id: str, campaign: str, source: str, content: str) -> str:
    parts = urlsplit(site)
    if parts.scheme != "https" or not parts.hostname or parts.path not in ("", "/") or parts.query:
        raise ValueError("site must be a bare https origin such as https://theearnalism.com")
    if source not in SOURCES:
        raise ValueError(f"source must be one of {', '.join(SOURCES)}")
    for name, value in (("campaign", campaign), ("content", content)):
        if not SLUG.fullmatch(value):
            raise ValueError(f"{name} must be lowercase letters, digits and hyphens")
    if not re.fullmatch(r"[0-9a-f-]{36}", edition_id or ""):
        raise ValueError("edition_id must be the Maison edition UUID")
    query = urlencode({"utm_source": source, "utm_campaign": campaign, "utm_content": content})
    return f"https://{parts.netloc}/en/titles/{edition_id}/?{query}"


def stamp(seconds: float) -> str:
    s = int(seconds)
    h, m, s = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def chapters(units: list, scenes: list, timing: list) -> list:
    """(start_seconds, unit title) per source chapter, or [] when YouTube would reject them.

    Titles are the book's own unit titles; a film with fewer than three chapters, or one shorter
    than ten seconds, gets no chapter list rather than invented ones.
    """
    scene_of = {a: sc["scene_id"] for sc in scenes for a in sc.get("anchor_ids", [])}
    marks = []
    for unit in units:
        anchors = [p["anchor_id"] for p in unit.get("paragraphs", []) if p["anchor_id"] in scene_of]
        title = (unit.get("title") or "").strip()
        if not anchors or not title:
            return []
        scene_id = scene_of[anchors[0]]
        start = next((t["start"] for t in timing if t["unit_key"].startswith(scene_id + "-")), None)
        if start is None:
            return []
        marks.append((0.0 if not marks else float(start), title))
    ends = [m[0] for m in marks[1:]] + [float(timing[-1]["end"])] if timing else []
    if len(marks) < MIN_CHAPTERS or any(e - s < MIN_CHAPTER_S for (s, _), e in zip(marks, ends)):
        return []
    return marks


def film_description(title: str, author: str, url: str, marks: list, credits: list, tags: list) -> str:
    lines = [f"{title} — {author}"] + (["", f"Read it free on Earnalism: {url}"] if url else [])
    if marks:
        lines += ["", "Chapters"] + [f"{stamp(s)} {t}" for s, t in marks]
    lines += ["", *credits, "", " ".join(tags)]
    text = "\n".join(lines).strip() + "\n"
    if len(text) > YOUTUBE_DESCRIPTION_LIMIT:
        raise ValueError("description exceeds YouTube's 5,000 character limit")
    return text


def upload_checklist(target: str, description: str, *, audience=None) -> str:
    """The per-film upload checklist the kit writes beside the description (distribution strategy, 12 Dec 2026)."""
    assessed = "HOLD — record this video’s audience classification, made-for-kids selection and factual rationale."
    if (isinstance(audience, dict) and audience.get("classification") in
            ("adult", "teen", "general", "child_directed", "mixed_child_directed")
            and isinstance(audience.get("reason"), str) and audience["reason"].strip()
            and type(audience.get("selected")) is bool
            and audience["selected"] == (audience["classification"] in ("child_directed", "mixed_child_directed"))):
        selection = "Yes, made for kids" if audience["selected"] else "No, not made for kids"
        assessed = f"{selection}; {audience['classification']}: {audience['reason']}"
        if audience["selected"]:
            assessed = "HOLD — owner audience-policy disposition required. " + assessed
    return UPLOAD_CHECKLIST.format(target=target, description=description, audience=assessed)


def reel_post(caption: str, url: str, clickable: bool) -> str:
    """Reel caption plus the tagged link (Instagram captions do not make links clickable); with no url (the
    public-site switch hides the website) the caption alone."""
    if not url:
        return caption.rstrip() + "\n"
    line = f"Read it free: {url}" if clickable else "Read it free on Earnalism (link in bio)"
    return caption.rstrip() + "\n\n" + line + "\n"


def _norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def verify_quote(quote: str, units: list) -> str:
    """The quote must be the book's exact words (whitespace-insensitive) and card-sized."""
    q = _norm(quote)
    if not q or len(q) > QUOTE_MAX_CHARS:
        raise ValueError(f"a quote card holds 1 to {QUOTE_MAX_CHARS} characters")
    for unit in units:
        for p in unit.get("paragraphs", []):
            if q in _norm(p["text"]):
                return q
    raise ValueError("quote is not the book's exact words; copy it from the source text")


def _has_glyph(font, ch: str) -> bool:
    """True when font draws ch with its own glyph rather than the missing-glyph box."""
    if ch.isspace():
        return True

    def ink(c):
        side = int(font.size * 2)
        im = Image.new("L", (side, side))
        ImageDraw.Draw(im).text((side // 4, side // 4), c, font=font, fill=255)
        return im.tobytes()
    return ink(ch) != ink("\U000F0000")  # a private-use code point no font here maps


def _runs(text: str, font, fallback):
    """Split text into (run, font) pieces: characters the primary font lacks (a Bengali subset has
    no "!" or "?") are set in the fallback font instead of drawing as empty boxes."""
    runs = []
    for ch in text:
        face = font if fallback is None or _has_glyph(font, ch) else fallback
        if runs and runs[-1][1] is face:
            runs[-1][0] += ch
        else:
            runs.append([ch, face])
    return [(r, f) for r, f in runs]


def _width(draw, text, font, fallback=None) -> float:
    return sum(draw.textlength(r, font=f) for r, f in _runs(text, font, fallback))


def _draw(draw, x, y, text, font, fallback, fill):
    for run, face in _runs(text, font, fallback):
        draw.text((x, y), run, font=face, fill=fill)
        x += draw.textlength(run, font=face)


def _wrap(draw, text, font, width, fallback=None):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if _width(draw, trial, font, fallback) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + ([line] if line else [])


def quote_card(quote: str, attribution: str, footer: str, font_path: Path, footer_font_path: Path,
               out: Path, background: Path = None, marks: bool = True) -> dict:
    """1080x1080 PNG: the quote centred over a darkened still (or a plain field), with credits.

    font_path sets the quote and attribution (the Bengali subset for Bengali titles);
    footer_font_path sets the Latin web address. marks=False omits curly quotation marks,
    which the Bengali-only font subset does not contain.
    """
    if not features.check("raqm"):
        raise RuntimeError("Pillow lacks libraqm; Bengali text would be mis-shaped")
    if background:
        img = Image.open(background).convert("RGB")
        side = min(img.size)
        img = img.crop(((img.width - side) // 2, (img.height - side) // 2,
                        (img.width + side) // 2, (img.height + side) // 2)).resize((CARD, CARD))
        img = Image.blend(img, Image.new("RGB", img.size, (12, 10, 8)), 0.62)
    else:
        img = Image.new("RGB", (CARD, CARD), (28, 22, 18))
    draw = ImageDraw.Draw(img)
    margin, size = 110, 64
    while size >= 34:
        font = ImageFont.truetype(str(font_path), size, layout_engine=ImageFont.Layout.RAQM)
        fallback = ImageFont.truetype(str(footer_font_path), size, layout_engine=ImageFont.Layout.RAQM)
        lines = _wrap(draw, f"“{quote}”" if marks else quote, font, CARD - 2 * margin, fallback)
        height = len(lines) * int(size * 1.45)
        if height <= CARD - 2 * margin - 160:
            break
        size -= 4
    else:
        raise ValueError("quote is too long to set legibly on one card")
    y = (CARD - height) // 2 - 40
    for line in lines:
        w = _width(draw, line, font, fallback)
        _draw(draw, (CARD - w) / 2, y, line, font, fallback, (246, 239, 226))
        y += int(size * 1.45)
    small = ImageFont.truetype(str(font_path), 34, layout_engine=ImageFont.Layout.RAQM)
    latin = ImageFont.truetype(str(footer_font_path), 30, layout_engine=ImageFont.Layout.RAQM)
    for text, face, ty, fill in ((attribution, small, y + 30, (214, 178, 108)),
                                 (footer, latin, CARD - 90, (200, 192, 180))):
        fb = latin if face is small else None
        w = _width(draw, text, face, fb)
        _draw(draw, (CARD - w) / 2, ty, text, face, fb, fill)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")
    return {"size": [CARD, CARD], "font_size": size, "lines": len(lines)}


def manual_export(root, film_path, *, decision_path=None, metadata=None, account_id=None, platform="youtube"):
    """Return the exact reviewed package for manual release; no upload or release consent.

    Draft generation stays separate. Every candidate, including a derived promo,
    needs its own current final-master/package review and actual destination payload.
    """
    from . import releasegate
    if (not decision_path or not isinstance(metadata, dict) or not metadata
            or not isinstance(account_id, str) or not account_id.strip()):
        raise releasegate.Refused("manual export requires a current release decision, actual metadata and destination account")
    try:
        root = Path(root).resolve()
        decision = Path(decision_path).resolve()
        candidate = Path(film_path).resolve()
        candidate.relative_to(root)
        if decision.parent.parent != root:
            raise ValueError("decision belongs to another title")
    except (TypeError, ValueError, OSError) as exc:
        raise releasegate.Refused("manual export candidate and decision must belong to this title root") from exc
    got = releasegate.verify_publication(decision, candidate, metadata, channel_id=account_id, platform=platform)
    if not got.get("ok"):
        raise releasegate.Refused("manual export refused: " + "; ".join(got.get("reasons") or ["current publication review is required"]))
    if platform == "youtube" and metadata.get("selfDeclaredMadeForKids") is True:
        raise releasegate.Refused("manual export HOLD: child-directed selection requires an owner audience-policy disposition")
    return {"schema": "eav.manual-export/1", "status": "READY_FOR_OWNER_RELEASE", "platform": platform,
            "account_id": account_id, "film_sha256": got["film_sha256"], "publication": got["publication"]}
