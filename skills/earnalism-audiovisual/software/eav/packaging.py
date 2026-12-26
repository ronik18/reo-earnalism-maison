"""packaging: three title options and three thumbnail variants per film, each with a one-line reason (growth engine design,
"Packaging protocol"). The skill picks under the owner's delegation (23 December 2026); the owner may change any pick.

`build` makes the `eav.packaging/1` document from the film's title, language, hook line and chosen still(s), or from an
authored `eav.packaging-input/1` file (3 titles, 3 thumbnails, each with its reason). Without an authored file the options
are made deterministically from the title and hook only (nothing is invented: no word that is not in them is written).
`write` puts it at `make/packaging/<film>/options.json` and writes nothing else, anywhere.

Deterministic checks, each pass / fail / not_run:
- title: its visible length (grapheme clusters, so a Bengali conjunct counts once) inside the language's band;
- thumbnail: one subject (declared by the planner; not_run when nobody declared it, never guessed), at most 4 words,
  legible at 168 px (the text is rendered in the thumbnail band with thumbnail.py's fonts, scaled to 168 px wide and
  measured), Bengali shaping (raqm present, no tofu, every conjunct actually fused), and no logo (protected logo rule:
  `thumbnail.logo_asset_path()` stays None and no variant carries a logo).

The pick is `make/packaging/<film>/pick.json` (`eav.packaging-pick/1`), written only by `eav packaging-pick` and bound to
the options' sha256. `picked_by` says who picked: "skill" (`--delegated`, with its reason, never an owner's name or words) or
"owner" (name and words; a file without `picked_by` is the owner's). A delegated pick refuses a failing option and never
replaces an owner's pick. A pick is not acceptance of the finished thumbnail. `make` never calls it. Nothing here posts,
uploads or calls a provider.
"""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

from . import film, promo, thumbnail

SCHEMA = "eav.packaging/1"
INPUT_SCHEMA = "eav.packaging-input/1"
PICK_SCHEMA = "eav.packaging-pick/1"
DELEGATION = "owner delegation 2026-12-23 (BL)"   # docs/media-studio/OWNER_AMENDMENTS_20261223.md
DIR = Path("make") / "packaging"
OPTIONS = 3
TITLE_BAND = {"en": (10, 70), "bn": (6, 60)}   # visible characters (house rule, proposal): YouTube cuts long titles
DEFAULT_BAND = (8, 70)
MAX_WORDS = 4
SMALL_W = 168                 # YouTube's smallest thumbnail width (px)
LEGIBLE_EM_PX = 10.0          # the fitted font size, scaled to 168 px wide, is at least this
LEGIBLE_INK_PX = 6            # and the strongly inked text rows at 168 px are at least this tall
_FILM = re.compile(r"^film-\d{2}$")
_VIRAMA = "\u09cd"
_JOINERS = "\u200c\u200d"
_CONJUNCT = re.compile("[\u0995-\u09b9\u09dc-\u09df](?:\u09cd[\u0995-\u09b9\u09dc-\u09df])+")


def film_id(film_) -> str:
    """film-NN from 1, '01' or 'film-01'; ValueError otherwise (the id is also a path part, so it is strict)."""
    s = str(film_)
    s = s if s.startswith("film-") else f"film-{int(s):02d}" if s.isdigit() else s
    if not _FILM.fullmatch(s):
        raise ValueError(f"film must be N or film-NN, not {film_!r}")
    return s


def _norm(text) -> str:
    return " ".join(str(text or "").split())


def graphemes(text) -> int:
    """Visible length: a combining or spacing mark, a joiner, and a consonant after a virama join the cluster before."""
    n, prev = 0, ""
    for ch in _norm(text):
        if unicodedata.category(ch) in ("Mn", "Mc", "Me", "Cf") or ch in _JOINERS or prev == _VIRAMA:
            prev = ch
            continue
        n += 1
        prev = ch
    return n


def _row(check, status, detail) -> dict:
    return {"check": check, "status": status, "detail": detail}


def check_title(text, lang) -> list:
    lo, hi = TITLE_BAND.get(lang, DEFAULT_BAND)
    n = graphemes(text)
    return [_row("title_length", "pass" if lo <= n <= hi else "fail", f"{n} visible characters, band {lo}-{hi} ({lang})")]


def _fonts_dir(fonts_dir):
    return Path(fonts_dir) if fonts_dir else film._default_fonts_dir()


def _font(fonts_dir, role, size, basic=False):
    from PIL import ImageFont
    layout = ImageFont.Layout.BASIC if basic else ImageFont.Layout.RAQM
    return ImageFont.truetype(str(_fonts_dir(fonts_dir) / film.FONT_FILES[role]), size, layout_engine=layout)


def legibility(text, fonts_dir=None) -> dict:
    """Render `text` as thumbnail.render fits it (the band of promo.spec, its display fonts), scale to 168 px wide and
    measure: {em_px, ink_px, ok}. Empty text is legible by definition (picture only)."""
    from PIL import Image, ImageDraw
    text = _norm(text)
    if not text:
        return {"em_px": None, "ink_px": None, "ok": True}
    W, H = promo.spec()["thumbnail"]["size"]
    band_h = round(H * promo.spec()["thumbnail"]["band_frac"])

    def fonts(size):
        return {"latin": _font(fonts_dir, "latin_display", size), "bn": _font(fonts_dir, "bengali_display", size)}

    f, size = film._fit(text, fonts, round(band_h * 0.5), W * 0.9)
    img = Image.new("L", (W, band_h), 0)
    film._draw_line(ImageDraw.Draw(img), text, band_h * 0.62, f, 255, W)
    small = img.resize((SMALL_W, max(1, round(band_h * SMALL_W / W))), Image.LANCZOS)
    box = small.point(lambda v: 255 if v >= 128 else 0).getbbox()
    ink = (box[3] - box[1]) if box else 0
    em = round(size * SMALL_W / W, 2)
    return {"em_px": em, "ink_px": ink, "ok": em >= LEGIBLE_EM_PX and ink >= LEGIBLE_INK_PX}


def _ink(font, ch) -> bytes:
    from PIL import Image, ImageDraw
    img = Image.new("L", (int(font.size) * 3, int(font.size) * 2), 0)
    ImageDraw.Draw(img).text((font.size // 2, font.size // 4), ch, font=font, fill=255)
    return img.tobytes()


def shaping(text, fonts_dir=None) -> dict:
    """{raqm, tofu: [chars], conjuncts: [{cluster, fused}], ok}: raqm must be built in, no character may draw as the
    font's missing-glyph box (tofu), and every consonant-virama-consonant cluster must shape narrower than its parts
    laid side by side (the conjunct really formed)."""
    raqm = film._shaping_available()
    text = _norm(text)
    if not raqm:
        return {"raqm": False, "tofu": [], "conjuncts": [], "ok": False}
    bn, latin = _font(fonts_dir, "bengali_display", 64), _font(fonts_dir, "latin_display", 64)
    notdef = {id(f): _ink(f, "\uffff") for f in (bn, latin)}
    tofu = []
    for is_bn, run in film._runs(text):
        f = bn if is_bn else latin
        for ch in dict.fromkeys(run):
            if ch.isspace() or ch in _JOINERS or unicodedata.category(ch) in ("Mn", "Mc"):
                continue
            if _ink(f, ch) == notdef[id(f)]:
                tofu.append(ch)
    basic = _font(fonts_dir, "bengali_display", 64, basic=True)
    conj = [{"cluster": m, "fused": bn.getlength(m) < basic.getlength(m)} for m in dict.fromkeys(_CONJUNCT.findall(text))]
    return {"raqm": True, "tofu": tofu, "conjuncts": conj, "ok": not tofu and all(c["fused"] for c in conj)}


def _is_bengali(text) -> bool:
    return any("\u0980" <= ch <= "\u09ff" for ch in text)


def check_thumbnail(variant, fonts_dir=None) -> list:
    text = _norm(variant.get("text"))
    subjects = variant.get("subjects")
    if not subjects:
        one = _row("one_subject", "not_run", "no subject declared for this still: the planner names it (never guessed)")
    else:
        one = _row("one_subject", "pass" if len(subjects) == 1 else "fail", f"{len(subjects)} subject(s): {', '.join(subjects)}")
    n = len(text.split())
    rows = [one, _row("words", "pass" if n <= MAX_WORDS else "fail", f"{n} word(s), at most {MAX_WORDS}")]
    leg = legibility(text, fonts_dir)
    rows.append(_row("legible_168", "pass" if leg["ok"] else "fail",
                     "picture only" if not text else
                     f"{leg['em_px']:g} px em and {leg['ink_px']} px of ink at {SMALL_W} px (at least "
                     f"{LEGIBLE_EM_PX:g} and {LEGIBLE_INK_PX})"))
    if _is_bengali(text):
        sh = shaping(text, fonts_dir)
        why = ("Pillow has no raqm" if not sh["raqm"] else
               f"tofu {''.join(sh['tofu'])}" if sh["tofu"] else
               f"{sum(c['fused'] for c in sh['conjuncts'])} of {len(sh['conjuncts'])} conjunct(s) fused")
        rows.append(_row("bengali_shaping", "pass" if sh["ok"] else "fail", why))
    logo = thumbnail.logo_asset_path() is None and not variant.get("logo")
    rows.append(_row("no_logo", "pass" if logo else "fail", "no logo drawn" if logo else "a logo is set: the protected logo is never drawn here"))
    return rows


def _sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _first_words(text, k=MAX_WORDS) -> str:
    return " ".join(_norm(text).split()[:k])


def default_options(title, hook, stills, subjects=()) -> dict:
    """The authored-input shape made from the title and hook only: nothing that is not in them is written."""
    title, hook = _norm(title), _norm(hook).rstrip(".।")
    if not title or not hook:
        raise ValueError("packaging needs the film's title and hook line")
    if not stills:
        raise ValueError("packaging needs at least one chosen still")
    subs = list(subjects or [])
    pics = [(str(stills[i % len(stills)]), subs[i % len(stills)] if i % len(stills) < len(subs) else None) for i in range(OPTIONS)]
    texts = [(_first_words(title), "the title cut to four words: recognition for returning viewers"),
             (_first_words(hook), "the hook's first words: curiosity for new viewers"),
             ("", "picture only: tests whether the still alone earns the click")]
    return {"schema": INPUT_SCHEMA,
            "titles": [{"text": f"{title}: {hook}", "reason": "promise and curiosity: the story's name, then its hook"},
                       {"text": f"{hook} | {title}", "reason": "curiosity first: the hook leads, the name confirms"},
                       {"text": title, "reason": "the plain title: the control the other two are judged against"}],
            "thumbnails": [{"text": t, "still": p, "subjects": [s] if s else [], "reason": r}
                           for (t, r), (p, s) in zip(texts, pics)]}


def _validate_input(doc) -> None:
    if not isinstance(doc, dict) or doc.get("schema") != INPUT_SCHEMA:
        raise ValueError(f"the packaging input must be {INPUT_SCHEMA}")
    for key in ("titles", "thumbnails"):
        rows = doc.get(key)
        if not isinstance(rows, list) or len(rows) != OPTIONS:
            raise ValueError(f"{key} must hold exactly {OPTIONS} options")
        for i, r in enumerate(rows, 1):
            if not isinstance(r, dict) or not _norm(r.get("reason")) or "\n" in str(r.get("reason")):
                raise ValueError(f"{key}[{i}] needs a one-line reason")
            if key == "titles" and not _norm(r.get("text")):
                raise ValueError(f"titles[{i}] has no text")
            if key == "thumbnails" and (not r.get("still") or not isinstance(r.get("subjects", []), list)):
                raise ValueError(f"thumbnails[{i}] needs a still (and subjects as a list)")


def build(film_, language, title, hook, stills=(), *, subjects=(), authored=None, fonts_dir=None) -> dict:
    """The eav.packaging/1 document (no clock: the same inputs give the same bytes)."""
    src = authored if authored is not None else default_options(title, hook, list(stills), subjects)
    _validate_input(src)
    titles = [{"n": i, "text": _norm(r["text"]), "reason": _norm(r["reason"]), "checks": check_title(r["text"], language)}
              for i, r in enumerate(src["titles"], 1)]
    thumbs = []
    for i, r in enumerate(src["thumbnails"], 1):
        p = Path(r["still"])
        if not p.is_file():
            raise ValueError(f"the still {p} is missing")
        v = {"n": i, "text": _norm(r.get("text")), "still": {"path": str(p), "sha256": _sha(p)},
             "subjects": [_norm(s) for s in r.get("subjects") or [] if _norm(s)], "reason": _norm(r["reason"]), "logo": None}
        v["checks"] = check_thumbnail(v, fonts_dir)
        thumbs.append(v)
    rows = [c for o in titles + thumbs for c in o["checks"]]
    return {"schema": SCHEMA, "film": film_id(film_), "language": language,
            "source": {"title": _norm(title), "hook": _norm(hook)}, "titles": titles, "thumbnails": thumbs,
            "summary": {s: sum(1 for c in rows if c["status"] == s) for s in ("pass", "fail", "not_run")},
            "pick": "picked with `eav packaging-pick`: by the skill (owner delegation) or the owner; make never picks"}


def dump(doc) -> bytes:
    return (json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def paths(root, film_) -> dict:
    d = Path(root) / DIR / film_id(film_)
    return {"dir": d, "options": d / "options.json", "pick": d / "pick.json"}


def write(root, doc) -> tuple:
    """(path, sha256) of make/packaging/<film>/options.json; rewritten only when its bytes differ. A new options file
    leaves an older pick bound to the old sha256, so that pick no longer counts."""
    p = paths(root, doc["film"])["options"]
    data = dump(doc)
    try:   # a change of the "pick" note alone is no new options: keep the bytes, so a pick stays bound
        old = p.read_bytes()
        if {**json.loads(old), "pick": doc["pick"]} == doc:
            data = old
    except (OSError, ValueError, TypeError):
        pass
    if not (p.is_file() and p.read_bytes() == data):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return p, hashlib.sha256(data).hexdigest()


def _picked_by(pick) -> str:
    """"skill" only when the record says so: an older or unreadable pick is the owner's."""
    return "skill" if isinstance(pick, dict) and pick.get("picked_by") == "skill" else "owner"


def record_pick(root, film_, *, title, thumbnail_n, options_sha256, by=None, quote=None, delegated=False,
                reason=None) -> Path:
    """The owner's pick (by, quote) or the skill's delegated one (reason), bound to the options file it was made on.
    ValueError on any mismatch."""
    p = paths(root, film_)
    if not p["options"].is_file():
        raise ValueError(f"no {p['options']}: run `eav packaging` first")
    sha = hashlib.sha256(p["options"].read_bytes()).hexdigest()
    if options_sha256 != sha:
        raise ValueError(f"the options file is {sha}, not {options_sha256}: pick on the current file")
    if delegated:
        if by is not None or quote is not None:
            raise ValueError("--delegated takes --reason only: a skill's pick never carries an owner's name (--by) or words (--quote)")
        if not _norm(reason):
            raise ValueError("a delegated pick needs why (--reason)")
    elif reason is not None:
        raise ValueError("--reason goes with --delegated; an owner's pick carries --by and --quote")
    elif not _norm(by) or not _norm(quote):
        raise ValueError("the pick needs the owner's name (--by) and words (--quote), or --delegated --reason")
    for n in (title, thumbnail_n):
        if n not in range(1, OPTIONS + 1):
            raise ValueError(f"a pick is 1-{OPTIONS}, not {n}")
    doc = {"schema": PICK_SCHEMA, "film": film_id(film_), "options_sha256": sha, "title": title, "thumbnail": thumbnail_n}
    if delegated:
        options = json.loads(p["options"].read_bytes())
        for kind, n in (("titles", title), ("thumbnails", thumbnail_n)):
            bad = [c["check"] for c in options[kind][n - 1]["checks"] if c["status"] == "fail"]
            if bad:
                raise ValueError(f"{kind[:-1]} {n} fails {', '.join(bad)}: a delegated pick takes no failing option")
        if p["pick"].exists():
            try:
                old = json.loads(p["pick"].read_text(encoding="utf-8"))
            except ValueError:
                old = None
            if _picked_by(old) == "owner":
                raise ValueError(f"{p['pick']} holds the owner's pick (or cannot be read): a delegated pick never replaces it")
        doc.update(picked_by="skill", authority=DELEGATION, reason=_norm(reason))
    else:
        doc.update(picked_by="owner", by=_norm(by), quote=_norm(quote))
    p["pick"].write_bytes(dump(doc))
    return p["pick"]


def _who(pick) -> str:
    what = f"title {pick['title']} and thumbnail {pick['thumbnail']}"
    if _picked_by(pick) == "skill":
        return f"the skill picked {what} ({pick.get('authority')})"
    return f"owner picked {what}"


def status(root, film_) -> dict:
    """{present, picked, fails, not_run, detail}: what the rubric reads. A pick bound to another options file is no pick."""
    p = paths(root, film_)
    try:
        raw = p["options"].read_bytes()
        doc = json.loads(raw)
    except (OSError, ValueError):
        return {"present": False, "picked": False, "fails": 0, "not_run": 0, "detail": f"no {p['options']}"}
    try:
        pick = json.loads(p["pick"].read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pick = None
    sha = hashlib.sha256(raw).hexdigest()
    picked = isinstance(pick, dict) and pick.get("schema") == PICK_SCHEMA and pick.get("options_sha256") == sha
    s = doc.get("summary") or {}
    return {"present": doc.get("schema") == SCHEMA, "picked": picked, "fails": s.get("fail", 0), "not_run": s.get("not_run", 0),
            "detail": f"{s.get('pass', 0)} check(s) pass, {s.get('fail', 0)} fail, {s.get('not_run', 0)} not run; "
                      + (_who(pick) if picked else "no pick")}


def cmd_packaging(args):
    authored = json.loads(Path(args.options).read_text(encoding="utf-8")) if args.options else None
    doc = build(args.film, args.lang, args.title, args.hook, args.still or (), subjects=args.subject or (),
                authored=authored, fonts_dir=args.fonts_dir)
    path, sha = write(args.root, doc)
    for o in doc["titles"] + doc["thumbnails"]:
        kind = "title" if o in doc["titles"] else "thumbnail"
        bad = [f"{c['check']} {c['status']}" for c in o["checks"] if c["status"] != "pass"]
        print(f"{kind} {o['n']}: {o['text'] or '(picture only)'} - {o['reason']}" + (f" [{'; '.join(bad)}]" if bad else ""))
    print(f"Wrote {path} (sha256 {sha}); nothing is posted or uploaded.")
    print(f"Next: pick (the skill, by the owner's delegation): eav packaging-pick --root {args.root} --film {doc['film']} "
          f"--title N --thumbnail M --delegated --reason \"<why: true to the film, search phrase first>\" --sha {sha} "
          "(an owner's own pick: --by and --quote instead)")
    return 0


def cmd_packaging_pick(args):
    p = record_pick(args.root, args.film, title=args.title, thumbnail_n=args.thumbnail, by=args.by, quote=args.quote,
                    options_sha256=args.sha, delegated=args.delegated, reason=args.reason)
    who = f"the skill's pick ({DELEGATION}); the owner may change it" if args.delegated else "the owner's pick"
    print(f"Recorded {who}, in {p}.")
    print("Next: make the thumbnail from the picked variant; it is still independently reviewed; publishing stays the owner's")
    return 0


def manual_export(root, film_path, *, decision_path=None, metadata=None, account_id=None, platform="youtube"):
    """Final manual release package for this exact candidate; drafts remain preparatory.

    A parent film's review does not clear a different thumbnail, title or promo cut.
    """
    from . import social
    return social.manual_export(root, film_path, decision_path=decision_path, metadata=metadata,
                                account_id=account_id, platform=platform)
