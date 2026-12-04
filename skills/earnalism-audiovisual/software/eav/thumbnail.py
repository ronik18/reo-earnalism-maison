"""thumbnail: the best-scored owner-picked still of the film with the export's title.

A 1280x720 PNG: the still, cover-cropped, with a title band in the Maison fonts (Bengali conjuncts are shaped with raqm,
as in `film.cards`) and, for a derived language, the label line. The only drawn strings are the export's title and the
label line, recorded with the font and still sha256s in `thumbnail.json`; a `tEXt` chunk carries the AI disclosure.

No logo is drawn in this stream. `LOGO_HOOK` and `logo_asset_path()` are the one named place a logo would be wired in:
if the owner ever wants one it must be the protected official logo asset, placed UNMODIFIED (never redrawn, recoloured,
scaled by a generated copy or regenerated). Until then `logo_asset_path()` returns None and `render` never calls it:
no logo pixel is drawn or generated.
"""
import hashlib
import json
from pathlib import Path

from . import film, promo

LOGO_HOOK = None   # the owner's later decision: the official logo asset's path, used unmodified; None draws nothing


def logo_asset_path():
    """The official logo asset to place on the thumbnail, unmodified, or None (today: always None, no logo is drawn)."""
    return LOGO_HOOK


def _norm(text) -> str:
    return " ".join(str(text or "").split())


def title_of(root, lang, derived=False) -> str:
    """The title the thumbnail draws, exactly as the export gives it: `title` of the source's export (else its first
    unit's), or for a derived language `translations[lang].title` (read in the source's own source.json, or in the
    child root's source.json, which carries that title). A missing title is a ValueError naming the field; nothing is
    ever filled in."""
    try:
        src = json.loads((Path(root) / "source.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"source.json cannot be read ({e}): the thumbnail draws only the export's title") from None
    if derived:
        tr = (src.get("translations") or {}).get(lang)
        title = _norm(tr.get("title")) if isinstance(tr, dict) else ""
        if not title and src.get("ai_translation") is True:
            title = _norm(src.get("title"))
        field = f"translations[{lang}].title"
    else:
        units = src.get("units") or []
        first = units[0] if units and isinstance(units[0], dict) else {}
        title = _norm(src.get("title") or first.get("title"))
        field = "title"
    if not title:
        raise ValueError(f"the export has no {field}: the thumbnail is held until it does (it is never invented)")
    return title


def _cli():
    from . import cli
    return cli


def pick(rec, root, target, shot_scores) -> dict:
    """{job_id, key, sha256, path, score}: the highest-scoring shot whose still the owner picked (ties go to the earlier
    shot of the film). `shot_scores` is shotscore.read_scores ({"<scene>-<n>": {total}}). ValueError when no scored shot has
    a picked still; an unpicked candidate is never chosen, whatever it scores."""
    cli = _cli()
    n = int(str(target).rpartition("-")[2])
    scenes = [sc["scene_id"] for sc in cli._plan(rec)["plan"]["films"][n - 1]["scenes"]]
    best = None
    for rank, sid in enumerate(scenes):
        for key, c in sorted(cli._scene_picks(rec, target, sid).items(), key=lambda kv: int(kv[0].rpartition("-")[2])):
            row = shot_scores.get(key)
            total = row.get("total") if isinstance(row, dict) else None
            if not isinstance(total, (int, float)):
                continue
            order = (rank, int(key.rpartition("-")[2]))
            if best is None or total > best[0] or (total == best[0] and order < best[1]):
                best = (float(total), order, key, c)
    if best is None:
        raise ValueError(f"{target} has no owner-picked still with a shot score: the thumbnail waits for the owner's pick "
                         "and the shot scores, it never takes an unpicked candidate")
    score, _, key, c = best
    path = Path(c["path"])
    if not path.is_file():
        raise ValueError(f"the picked still {path} is missing")
    return {"job_id": c["job_id"], "key": key, "sha256": c["sha256"], "path": path, "score": score}


def _cover(img, size):
    from PIL import Image
    w, h = img.size
    k = max(size[0] / w, size[1] / h)
    nw, nh = max(size[0], round(w * k)), max(size[1], round(h * k))
    img = img.resize((nw, nh), Image.LANCZOS)
    x, y = (nw - size[0]) // 2, (nh - size[1]) // 2
    return img.crop((x, y, x + size[0], y + size[1]))


def render(still, title, out, *, label=None, language, role=None, fonts_dir=None, spec=None) -> dict:
    """Draw the thumbnail to `out` (a PNG) and `thumbnail.json` beside it; returns {sha256, size, title, label, strings,
    still_sha256, fonts}. A derived language passes `role="translation"` and its label (refused without it)."""
    from PIL import Image, ImageDraw, ImageFont
    from PIL.PngImagePlugin import PngInfo
    spec = spec or promo.spec()
    promo.require_label(role or promo.role_of(label), label)
    title = _norm(title)
    if not title:
        raise ValueError("a thumbnail needs the export's title (title, or translations[lang].title)")
    if not film._shaping_available():
        raise ValueError("Pillow was built without libraqm, which Bengali needs to shape conjuncts; install libraqm "
                         "before making a thumbnail")
    fonts_dir = Path(fonts_dir) if fonts_dir else film._default_fonts_dir()
    files = {}
    for fr, name in film.FONT_FILES.items():
        p = fonts_dir / name
        if not p.is_file():
            raise ValueError(f"font {p} is missing")
        files[fr] = p
    W, H = spec["thumbnail"]["size"]
    band_h = round(H * spec["thumbnail"]["band_frac"])
    src = Path(still)
    if not src.is_file():
        raise ValueError(f"the still {src} is missing")
    base = _cover(Image.open(src).convert("RGB"), (W, H))
    img = base.copy().convert("RGBA")
    shade = Image.new("RGBA", (W, band_h), film.CARD_BG + (216,))
    img.alpha_composite(shade, (0, H - band_h))
    d = ImageDraw.Draw(img)

    def fonts(size):
        return {"latin": ImageFont.truetype(str(files["latin_display"]), size, layout_engine=ImageFont.Layout.RAQM),
                "bn": ImageFont.truetype(str(files["bengali_display"]), size, layout_engine=ImageFont.Layout.RAQM)}

    f, size = film._fit(title, fonts, round(band_h * 0.5), W * 0.9)
    top = H - band_h
    film._draw_line(d, title, top + band_h * (0.52 if label is not None else 0.62), f, film.CARD_INK + (255,), W)
    strings = [title]
    if label is not None:
        line = film.label_line(label, language)
        small = ImageFont.truetype(str(files["latin_text"]), max(12, round(band_h * 0.16)), layout_engine=ImageFont.Layout.RAQM)
        film._draw_line(d, line, top + band_h * 0.86, {"latin": small, "bn": small}, film.CARD_GOLD + (255,), W)
        strings.append(line)
    info = PngInfo()
    info.add_text("Comment", film.DISCLOSURE_META)
    info.add_text("Description", film.DISCLOSURE_META)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, format="PNG", pnginfo=info, compress_level=6)
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    still_sha = hashlib.sha256(src.read_bytes()).hexdigest()
    doc = {"title": title, "label": strings[1] if label is not None else None, "strings": strings, "size": [W, H],
           "still_sha256": still_sha, "metadata_disclosure": film.DISCLOSURE_META, "logo": None,
           "fonts": {r: {"file": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for r, p in files.items()}}
    (out.parent / "thumbnail.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"sha256": sha, "size": [W, H], "title": title, "label": doc["label"], "strings": strings,
            "still_sha256": still_sha, "fonts": doc["fonts"]}
