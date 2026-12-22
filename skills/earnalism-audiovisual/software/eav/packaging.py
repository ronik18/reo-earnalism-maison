"""packaging: three title options and three thumbnail variants per film, each with a one-line reason (growth engine design,
"Packaging protocol"). The owner picks; this module only proposes and checks.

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

The owner's pick is `make/packaging/<film>/pick.json` (`eav.packaging-pick/1`), written only by `eav packaging-pick` with
the owner's name and bound to the options' sha256. `make` never calls it. Nothing here posts, uploads or calls a provider.
"""
import hashlib
import os
import json
import re
import unicodedata
from pathlib import Path

from . import film, promo, thumbnail

SCHEMA = "eav.packaging/1"
INPUT_SCHEMA = "eav.packaging-input/1"
PICK_SCHEMA = "eav.packaging-pick/1"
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
            "pick": "the owner picks with `eav packaging-pick`; make never picks"}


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
    if not (p.is_file() and p.read_bytes() == data):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return p, hashlib.sha256(data).hexdigest()


def record_pick(root, film_, *, title, thumbnail_n, by, quote, options_sha256) -> Path:
    """The owner's pick, bound to the options file it was made on. ValueError on any mismatch."""
    p = paths(root, film_)
    if not p["options"].is_file():
        raise ValueError(f"no {p['options']}: run `eav packaging` first")
    sha = hashlib.sha256(p["options"].read_bytes()).hexdigest()
    if options_sha256 != sha:
        raise ValueError(f"the options file is {sha}, not {options_sha256}: the owner picks on the current file")
    if not _norm(by) or not _norm(quote):
        raise ValueError("the pick needs the owner's name (--by) and words (--quote)")
    for n in (title, thumbnail_n):
        if n not in range(1, OPTIONS + 1):
            raise ValueError(f"a pick is 1-{OPTIONS}, not {n}")
    doc = {"schema": PICK_SCHEMA, "film": film_id(film_), "options_sha256": sha, "title": title, "thumbnail": thumbnail_n,
           "by": _norm(by), "quote": _norm(quote)}
    p["pick"].write_bytes(dump(doc))
    return p["pick"]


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
                      + (f"owner picked title {pick['title']} and thumbnail {pick['thumbnail']}" if picked else "no owner pick")}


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
    print(f"Next: the owner picks: eav packaging-pick --root {args.root} --film {doc['film']} --title N --thumbnail M "
          f"--by <owner> --quote \"<the owner's words>\" --sha {sha}")
    return 0


def cmd_packaging_pick(args):
    p = record_pick(args.root, args.film, title=args.title, thumbnail_n=args.thumbnail, by=args.by, quote=args.quote,
                    options_sha256=args.sha)
    print(f"Recorded the owner's pick in {p}.")
    print("Next: make the thumbnail from the picked variant; publishing stays root's step after G6")
    return 0


def manual_export(root, film_path, *, decision_path=None, metadata=None, account_id=None, platform="youtube"):
    """Final manual release package for this exact candidate; drafts remain preparatory.

    A parent film's review does not clear a different thumbnail, title or promo cut.
    """
    from . import social
    return social.manual_export(root, film_path, decision_path=decision_path, metadata=metadata,
                                account_id=account_id, platform=platform)


# FV-1 supplements PROVE for every export. Never score on the maker's behalf.
FV1 = "FV-1"
FV1_PROTOCOL = "d1034e9ef60cd6c0ee250cee534b9dbbba364c1f9ca21933382d3e7e37cdf7a9"
FV1_BOARD = "683f60237ed27b8ea5b3d66915f120a606ab8587b6a05df2f47cab5d87c6fd68"
FV1_TH_A = "b484b28f62fa7c9d665aaffde1dc61de5571cfb8308b723e07877569310b49d3"
FV1_TARGET = 95
# A board still does not demonstrate motion or sound. Use moving references separately.
FV1_ATTRIBUTES = {
    "R01": "coastline|ocean colour|cloud scale",
    "R02": "scattering|rim depth",
    "R03": "limb gradient|shadow detail",
    "R04": "overlap|texture|staging",
    "R05": "light placement|composite context",
    "R06": "terminator|constructed composite",
    "S01": "reading order|arrow causality",
    "S02": "change of scale|process connection",
    "W01": "spatial distortion|lensing",
    "W02": "binary emission|simulation clarity",
    "H01": "wear|material|scale",
    "H02": "stone|inscription depth|light",
    "H03": "proportions|reconstruction limits",
    "L01": "posture|light separation",
    "L02": "period space|gesture",
    "M01": "iconography|staging",
    "M02": "regional specificity|variant fidelity",
    "M03": "historical form|object context",
    "M04": "devotional attributes|regional meaning",
}
FV1_MOVING = ("motion", "clarity", "composition", "sound", "continuity")
FV1_DIAGNOSIS = ("opening", "turns", "claims_and_canon", "muted_space_and_action", "every_join",
                 "full_resolution", "phone", "laptop", "large_screen", "enlarged_captions_and_crops",
                 "audio_only", "stems_or_limit", "sync_and_drift", "title_and_thumbnail", "human_feedback")
FV1_READY = "READY FOR INDEPENDENT REVIEW"


def fv1_criteria(section, contract):
    """Union of board and frozen attributes. Never change a contract to match a new profile."""
    from . import sections
    attrs = {name: "moving" for name in FV1_MOVING}
    for ref in sections.references_for(section):
        rid = ref["id"]
        for name in FV1_ATTRIBUTES[rid].split("|"):
            attrs[rid + "/" + name] = "visual"
        for a in ref.get("attributes", []):
            if a.get("mandatory", True):
                attrs[rid + "/" + a["name"]] = "moving" if a.get("needs_motion") else "visual"
    for req in contract.get("requirements", []):
        if req.get("area") != "reference" or not req.get("mandatory"):
            continue
        rid = req["id"].removeprefix("R-ref-")
        for a in req.get("attributes") or [{"name": "frozen comparison"}]:
            if a.get("mandatory", True):
                key = rid + "/" + a["name"]
                attrs[key] = "moving" if a.get("needs_motion") else attrs.get(key, "visual")
    return attrs


def fv1_subject(film_sha, contract_sha, section, target, artifacts, version, *, source_provenance_sha256=None):
    """Stable key. Reuse observations only for this input set, destination and presentation."""
    from . import sections
    return {"revision": FV1, "film_sha256": film_sha, "version": version,
            "contract_sha256": contract_sha, "section": section, "profiles_sha256": sections.sha256(),
            "protocol_sha256": FV1_PROTOCOL, "board_sha256": FV1_BOARD,
            "target": {k: target[k] for k in ("platform", "channel_id", "metadata_sha256")},
            "artifacts": {role: info["sha256"] for role, info in artifacts.items()},
            "source_provenance_sha256": source_provenance_sha256,
            "coverage": "full_export", "limitations": []}


def fv1_destination(target):
    return json.dumps([target[k] for k in ("platform", "channel_id", "metadata_sha256")], separators=(",", ":"))


def fv1_path(subject):
    key = json.dumps(subject, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return "prove/fv1/" + hashlib.sha256(key).hexdigest() + ".json"


def _fv_text(x):
    return isinstance(x, str) and x.strip().casefold() not in ("", "unknown", "none", "pending", "tbd", "n/a")


def _fv_digest(x):
    return isinstance(x, str) and re.fullmatch("[a-f0-9]{64}", x)


def _fv_person(name):
    from .publication_contract import _CONFUSABLE
    if not _fv_text(name):
        return ""
    folded = unicodedata.normalize("NFKD", name).translate(_CONFUSABLE).casefold()
    return "".join(c for c in folded if c.isalnum())


# Pipeline transports may create intake events. They can never sign independent decisions.
_FV_SYSTEM = frozenset(_fv_person(s) for s in (
    "private relay", "relay", "intake", "external-chat", "pipeline", "system", "worker",
    "automation", "fv1-worker", "fv1-review", "fv1-drive-1", "scheduled worker", "maker",
))


def _fv_signer(name):
    key = _fv_person(name)
    return "" if key in _FV_SYSTEM else key


def fv1_private_output(path, *, archive=False):
    """Reject the source checkout, worktrees, nested repositories and redirected writes."""
    import subprocess
    path = Path(path).absolute()
    real = path.resolve()
    here = Path(__file__).resolve().parents[4]
    _require_fv(not path.is_symlink() and not real.is_relative_to(here)
                and all(p.parts[-2:] != ("production", "audiovisual") for p in real.parents),
                "private FV-1 output in the production tree")
    for root in real.parents:
        if not (root / ".git").exists():
            continue
        # Keep the existing private, ignored handoff journal usable. No player or
        # new journal, tracked path, checkout with a remote or production copy qualifies.
        _require_fv(archive and path.is_file() and not (root / "production").exists()
                    and not (root / "skills").exists() and not (root / ".git").is_file(),
                    "private FV-1 output inside a repository")
        git = ["git", "--no-lazy-fetch", "-C", str(root)]
        rel = str(real.relative_to(root))
        _require_fv(not subprocess.check_output(git + ["remote"]).strip()
                    and subprocess.run(git + ["check-ignore", "--quiet", "--", rel]).returncode == 0
                    and not subprocess.check_output(git + ["ls-files", "--", str(real.parent.relative_to(root))]).strip(),
                    "private register must stay outside any shared repository")


def _fv_id(key):
    # Finding keys are opaque, not people. Preserve significant slashes and punctuation.
    return unicodedata.normalize("NFKC", key).strip().casefold() if _fv_text(key) else ""


def _fv_num(n):
    import math
    return type(n) in (int, float) and math.isfinite(n)


def fv1_assess(record, subject, contract, maker, duration, *, producer, now=None):
    """Validate the observations. A fresh response precedes all primed analysis.
    This checks the declared record, not a person's identity, hearing or judgement.
    """
    from datetime import datetime, timezone
    from statistics import median
    from fractions import Fraction
    from . import sections, refcompare
    hold, revise = [], []
    result = {"status": "HELD", "target": FV1_TARGET, "score": None, "hold": hold, "revise": revise}
    if not isinstance(record, dict) or record.get("subject") != subject or record.get("schema") != "eav.fv1/1":
        hold.append("absent or stale FV-1 export, contract, format, benchmark or metadata")
        return result

    def check(ok, why):
        if not ok:
            hold.append(why)

    def instant(text):
        t = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if t.utcoffset() is None:
            raise ValueError("undated observation")
        return t

    def timed(row):
        a, b = row.get("start_s"), row.get("end_s")
        return _fv_num(a) and _fv_num(b) and 0 <= a < b <= duration

    try:
        if not _fv_num(duration) or duration <= 0:
            raise ValueError("unknown duration")
        check(_fv_digest(subject.get("source_provenance_sha256")) and
              _fv_digest(subject.get("contract_sha256")) and _fv_digest(subject.get("film_sha256")),
              "missing source provenance or subject pin")
        check(subject.get("coverage") == "full_export" and subject.get("limitations") == [],
              "incomplete final subject coverage or undisclosed limitations")
        section = subject["section"]
        profile = sections.profile(section)
        check(fv1_section(contract) == section, "frozen section missing or different")
        check(record.get("private_scope_verified") is True and _fv_text(record.get("audience"))
              and _fv_text(record.get("format")) and _fv_text(record.get("language")), "review scope and presentation")
        authors = {_fv_person(x) for x in record["makers"]}
        check(isinstance(record["makers"], list) and {_fv_person(producer), _fv_person(maker)} <= authors
              and "" not in authors,
              "maker list must include both registrant and rights producer")
        first = record["blind"]
        viewer = _fv_signer(first["viewer_id"])
        check(viewer and viewer not in authors and first.get("fresh_independent") is True
              and first.get("scope") == "full_export"
              and first.get("sha256") == subject["film_sha256"] and first.get("schema") == FV1
              and all(first.get(k) == record[k] for k in ("format", "language", "audience")),
              "fresh independent first viewer on this presentation")
        check(first.get("heard_sound") == "yes" and record.get("unprimed") is True
              and record.get("no_script") is True, "complete unprimed watch with sound")
        start, end, logged = [instant(first[k]) for k in ("started_at", "ended_at", "recorded_at")]
        check(start < end <= logged < instant(record["critique_at"]) <= (now or datetime.now(timezone.utc))
              and (end - start).total_seconds() >= duration - .25, "chronology of blind pass and critique")
        c = first["coverage"]
        fps = Fraction(re.search(r"(?:^| · )([1-9][0-9]*(?:/[1-9][0-9]*)?) fps(?: · |$)", first["format"])[1])
        check(c["ended"] is True and c["full_range"] is True and _fv_num(c["initial_rate"]) and c["initial_rate"] == 1
              and c["initial_muted"] is False and c["initial_hidden"] is False and _fv_num(c["initial_volume"])
              and 0 < c["initial_volume"] <= 1
              and all(type(c[k]) is int and c[k] == 0 for k in ("seeks", "rate_changes", "mute_events",
                                                               "hidden_events", "pauses", "frames_dropped"))
              and c["waiting_events"] == 0 and c["sequence_errors"] == 0 and c["first_frame"] == 0
              and c["last_frame"] == c["frames_expected"] - 1 and c["frame_callbacks"] == c["frames_expected"]
              and c["issues"] == [] and abs(c["duration_s"] - duration) < .05
              and len(c["played_s"]) == 1 and c["played_s"][0][0] == 0
              and abs(c["played_s"][0][1] - duration) < .05
              and type(c["frames_expected"]) is int and c["frames_total"] == c["frames_expected"] > 0
              and c["frames_expected"] == round(duration * fps)
              and c["reason"] == "ended" and _fv_num(c["playing_elapsed_s"])
              and c["playing_elapsed_s"] >= duration - .25,
              "uninterrupted full playback at 1x with sound")
        response = first["response"]
        check(all(_fv_text(response.get(k)) for k in ("retelling", "opening_promise", "payoff", "strongest_beat",
                                                      "limitations")) and all(isinstance(response.get(k), str) and response[k].strip()
                                                      for k in ("first_issue", "consequence", "first_issue_timecode")),
              "unaided response including initial friction or explicit no issue observed")
        diagnosis = record["criticism"]
        for field in FV1_DIAGNOSIS:
            check(_fv_text(diagnosis.get(field)), "missing cinematic observation: " + field)
        check(record["devices_actual"] is True and record["qualified_listening"] is True
              and record["full_av"] is True and record["uninspected"] == [], "missing actual device or AV coverage")
        if (subject["contract_sha256"] == FV1_TH_A or
                record["language"].casefold().split("-")[0] in ("bn", "bengali", "bangla", "বাংলা")):
            check(_fv_signer(record.get("native_listener")) and _fv_person(record["native_listener"]) not in authors,
                  "independent native Bengali listening")
        check(all(record["gates"].get(key) is True for key in
                  (*sections.COMMON_IDS, *(g["id"] for g in profile["hard_gates"]))), "unverified common or section gate")
        check(type(record["defects"]) is list and _fv_text(record["defect_sweep"]), "timestamped defect sweep")
        ids = [_fv_person(item["id"]) for item in record["defects"]]
        check(len(ids) == len(set(ids)) and all(ids), "missing or duplicate defect ID")
        stamp = response["first_issue_timecode"].strip().casefold()
        no_issue = ("none", "no issue")
        if stamp in no_issue:
            check(response["first_issue"].strip().casefold() in no_issue
                  and response["consequence"].strip().casefold() in no_issue,
                  "inconsistent no-issue response")
        else:
            # Preserve the viewer's original words. A critic locates an unknown time after playback.
            match = re.fullmatch(r"([0-9]+):([0-5][0-9])", stamp)
            if not match and stamp != "unknown":
                raise ValueError("invalid first issue time")
            second = int(match[1]) * 60 + int(match[2]) if match else None
            disposition = record.get("first_issue_disposition") or {}
            linked = disposition.get("defect_id")
            if linked is not None:
                interval, = [item for item in record["defects"] if _fv_person(linked) == _fv_person(item["id"])]
            else:
                interval = disposition
                check(_fv_text(interval.get("reason")) and _fv_text(interval.get("evidence")),
                      "explain an observation without a defect using source or viewing evidence")
            check(_fv_text(response["first_issue"]) and _fv_text(response["consequence"]) and timed(interval)
                  and (second is None or interval["start_s"] < second + 1 and interval["end_s"] > second),
                  "first issue missing a matching timecoded disposition")
        for item in record["defects"]:
            check(timed(item) and item["severity"] in ("critical", "high", "medium", "low")
                  and all(_fv_text(item.get(k)) for k in ("id", "consequence", "evidence", "fix", "retest")),
                  "incomplete timecoded defect")
            if item["status"] == "open":
                revise.append(item["id"])
            elif item["status"] == "corrected":
                check(_fv_digest(item.get("before_sha256")) and item["before_sha256"] != subject["film_sha256"]
                      and _fv_text(item.get("result")) and item.get("verified") is True
                      and item.get("after_sha256") == subject["film_sha256"]
                      and _fv_person(item.get("verified_by")) == _fv_person(record["critic"]),
                      "unverified correction")
            else:
                hold.append("unresolved defect disposition")
        panel, dims = set(), dict(sections.RUBRIC_DIMENSIONS)
        rows = record["panel"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("no independent panel")
        for row in rows:
            name = _fv_signer(row["by"])
            check(name and name not in panel | authors and row["independent"] is True and row["full_av"] is True
                  and row["qualified"] is True and row["sha256"] == subject["film_sha256"], "independent full AV panel")
            panel.add(name)
            if set(row["scores"]) != set(dims) or not all(_fv_num(v) and 0 <= v <= 10 for v in row["scores"].values()):
                raise ValueError("absent or invalid independent scores")
        check(_fv_signer(record["critic"]) in panel, "independent critic")
        pair = record["comparison"]
        check(_fv_digest(pair["baseline_sha256"]) and pair["baseline_sha256"] != subject["film_sha256"]
              and _fv_text(pair["approval_evidence"]) and pair["best_approved"] is True
              and pair["unlabeled"] is True and pair["normal_speed_sound"] is True and pair["both_joins"] is True
              and all(_fv_text(pair.get(k)) for k in ("ordinary", "hero", "framing", "duration_scale", "level_device")),
              "matched blind comparison against strongest approved baseline")
        if pair["no_regression"] is not True:
            revise.append("baseline regression or comparison incomplete")
        for key, mode in fv1_criteria(section, contract).items():
            comp = pair["attributes"].get(key)
            if not comp:
                hold.append("missing comparison: " + key)
                continue
            verdict = comp["verdict"]
            if verdict == "BELOW":
                revise.append(key)
            check(comp.get("source") in ("still", "moving_with_sound"), "missing reference medium: " + key)
            check(refcompare.passes(verdict) and timed(comp) and _fv_text(comp["evidence"])
                  and _fv_person(comp["by"]) in panel and _fv_digest(comp["reference_sha256"])
                  and comp["reference_sha256"] != subject["film_sha256"], "insufficient matched evidence: " + key)
            if mode == "moving":
                check(comp["source"] == "moving_with_sound", "still cannot establish motion or sound: " + key)
            if key in FV1_MOVING and verdict != "EXCEEDS":
                revise.append("existing superiority standard: " + key)
            if verdict == "EXCEEDS":
                check(_fv_text(comp["improvement"]) and comp["independently_confirmed"] is True,
                      "independent superiority evidence: " + key)
            check(comp["failure_detected"] is True or (comp["failure_detected"] is None
                  and _fv_text(comp.get("no_control_reason"))), "failed or missing calibration: " + key)
        medians = {k: median(r["scores"][k] for r in rows) for k in dims}
        score = sum(w * medians[k] for k, w in dims.items()) / 10
        rubric = contract["scorecard"]
        if score < max(90, rubric["threshold"]) or min(medians.values()) < max(80, rubric.get("dimension_floor_pct") or 0) / 10:
            revise.append("independent score or dimension below floor")
        if not hold:
            result.update(score=score, medians=medians)
        result["status"] = "REVISE" if revise else "HELD" if hold else FV1_READY
    except (AttributeError, KeyError, ValueError, TypeError, IndexError, ArithmeticError):
        hold.append("missing or malformed mandatory FV-1 evidence")
    return result


def fv1_section(contract):
    # This specific legacy literary freeze predates section profiles. No general fallback.
    if contract.get("section"):
        return contract["section"]
    from . import prove
    if prove.contract_sha256(contract) == FV1_TH_A:
        return "stories-that-stay"
    raise ValueError("no verified section")


# One private, title-wide history. Each destination's final viewer signs the exact
# snapshot. Keep this separate from the blind worksheet until after first viewing.
FV1_REGISTER = "prove/fv1/register.json"
FV1_REGISTER_SCHEMA = "eav.fv1-register/1"
FV1_FLOW = ("OPEN", "IN_PROGRESS", "FIX_IMPLEMENTED", "REGRESSION_PASSED", "RESUBMITTED",
            "INDEPENDENTLY_VERIFIED", "CLOSED")
FV1_STATES = frozenset((*FV1_FLOW, "REOPENED", "BLOCKED", "RETEST", "NO_DEFECT"))


def _require_fv(ok, why):
    if not ok:
        raise ValueError(why)


def fv1_inventory(register):
    """Check the exact set, including earlier editions, before ranking or signing."""
    _require_fv(register.get("schema") == FV1_REGISTER_SCHEMA, "register schema")
    _require_fv(isinstance(register["reviews"], list) and register["reviews"]
                and isinstance(register["findings"], list), "missing inventory")
    reviews, indexed, ids = {}, {}, set()
    for row in register["reviews"]:
        pin = row["review_sha256"]
        _require_fv(_fv_digest(pin) and pin not in reviews and _fv_text(row["film"])
                    and _fv_text(row["revision"]) and isinstance(row["finding_ids"], list), "review index")
        if "finding_count" in row:
            _require_fv(type(row["finding_count"]) is int and row["finding_count"] == len(row["finding_ids"]),
                        "review count differs from its index")
        reviews[pin] = row
        for key in row["finding_ids"]:
            k = _fv_id(key)
            _require_fv(k and k not in indexed, "duplicate finding")
            indexed[k] = pin
    for item in register["findings"]:
        key = _fv_id(item["id"])
        pin = item["review_sha256"]
        _require_fv(key and key not in ids and indexed.get(key) == pin
                    and item["id"] in reviews[pin]["finding_ids"]
                    and all(item[x] == reviews[pin][x] for x in ("revision", "film")),
                    "unreconciled or misattributed finding")
        _require_fv(item["status"] in FV1_STATES and item["priority"] in ("P0", "P1", "P2")
                    and isinstance(item["events"], list) and isinstance(item["evidence"], dict),
                    "missing lifecycle or priority")
        ids.add(key)
    _require_fv(ids == set(indexed), "missing indexed finding")
    return reviews


def fv1_transition(status, state):
    if status not in FV1_STATES or state not in FV1_STATES:
        return False
    if state == "RETEST":
        return status == "CLOSED"
    if state == "NO_DEFECT":
        return status in ("OPEN", "REOPENED", "IN_PROGRESS")
    if state == "BLOCKED":
        return status not in ("BLOCKED", "CLOSED")
    if state == "REOPENED":
        return status not in ("OPEN", "REOPENED")
    if status in ("BLOCKED", "REOPENED"):
        return state == "IN_PROGRESS"
    if status == "RETEST":
        return state == "REGRESSION_PASSED"
    if status == "NO_DEFECT":
        return state == "CLOSED"
    return status != "CLOSED" and FV1_FLOW[FV1_FLOW.index(status) + 1] == state


def fv1_replay(item, makers, *, until=None):
    """Replay, never infer closure from a top-level flag, a receipt or a missing ID."""
    from datetime import datetime, timezone
    history = item["events"]
    _require_fv(isinstance(history, list) and history, "no recorded lifecycle")
    last = when = None
    authors = {_fv_person(i) for i in makers}
    authors.update(_fv_person(e["by"]) for e in history if e["state"] in ("IN_PROGRESS", "FIX_IMPLEMENTED"))
    fixed = sent = None
    failed_methods, outputs, requests, responses = set(), set(), set(), set()
    baseline = last_cause = None
    verified = set()
    for event in history:
        state = event["state"]
        actor = _fv_person(event["by"])
        at = datetime.fromisoformat(event["at"].replace("Z", "+00:00"))
        _require_fv(at.utcoffset() is not None and (when is None or when < at)
                    and at <= (until or datetime.now(timezone.utc)), "lifecycle chronology")
        _require_fv(actor and _fv_digest(event["proof_sha256"]) and _fv_text(event["detail"]),
                    "missing event evidence")
        _require_fv((last is None and state == "OPEN") or fv1_transition(last, state), "skipped lifecycle")
        if state == "OPEN":
            _require_fv(event["proof_sha256"] == item["review_sha256"], "wrong source review")
        if state in ("REOPENED", "BLOCKED") and fixed:
            if fixed["state"] == "FIX_IMPLEMENTED":
                failed_methods.add(fixed["method_sha256"])
            if "retained_sha256" in event:
                _require_fv(event["retained_sha256"] in (fixed["before_sha256"], fixed["media_sha256"]),
                            "unbound retained baseline")
                baseline = event["retained_sha256"]
        if state == "IN_PROGRESS":
            authors.add(actor)
            fixed = sent = None
        if state == "FIX_IMPLEMENTED":
            authors.add(actor)
            _require_fv(_fv_digest(event["before_sha256"]) and _fv_digest(event["media_sha256"])
                        and event["before_sha256"] != event["media_sha256"]
                        and _fv_digest(event["method_sha256"]) and event["method_sha256"] not in failed_methods,
                        "unchanged repair or repeated failed method")
            _require_fv(event["media_sha256"] not in outputs
                        and (not baseline or event["before_sha256"] == baseline),
                        "reused output or wrong comparison baseline")
            cause = event.get("cause", item.get("cause"))
            if failed_methods:
                _require_fv(_fv_text(event.get("cause")) and _fv_person(cause) != _fv_person(last_cause)
                            and _fv_text(event.get("method_difference"))
                            and _fv_person(event["method_difference"]) != _fv_person(event["detail"]),
                            "changed diagnosis and written method difference required")
            last_cause = cause
            outputs.add(event["media_sha256"])
            baseline = event["media_sha256"]
            fixed = event
        if state == "RETEST":
            _require_fv(event["before_sha256"] in verified and _fv_digest(event["media_sha256"])
                        and event["media_sha256"] not in verified | outputs, "new cut required for carry-forward")
            fixed, sent = event, None
            baseline = event["media_sha256"]
            outputs.add(baseline)
        if state in ("NO_DEFECT", "INDEPENDENTLY_VERIFIED", "CLOSED"):
            _require_fv(_fv_signer(event["by"]), "a pipeline actor cannot sign for a reviewer")
        if state == "NO_DEFECT":
            _require_fv(_fv_digest(event["media_sha256"]) and _fv_text(event["request_id"])
                        and event["request_id"] not in requests and _fv_text(event["disposition"])
                        and event["reviewed_source_sha256"] == item["review_sha256"]
                        and actor not in authors and event["independent"] is True and event["verified"] is True
                        and _fv_digest(event["response_sha256"]) and event["response_sha256"] not in responses,
                        "independent evidenced NO_DEFECT disposition required")
            requests.add(event["request_id"])
            responses.add(event["response_sha256"])
            fixed = sent = event
        if state in FV1_FLOW[3:]:
            _require_fv(fixed and event["media_sha256"] == fixed["media_sha256"], "wrong corrected cut")
        if state == "REGRESSION_PASSED":
            _require_fv(event["passed"] is True and event["both_joins"] is True, "missing regression")
        if state == "RESUBMITTED":
            _require_fv(_fv_text(event["request_id"]) and event["delivery_verified"] is True
                        and event["private_verified"] is True, "undelivered or unverified retest")
            _require_fv(event["request_id"] not in requests, "reused request")
            requests.add(event["request_id"])
            sent = event
        if state == "INDEPENDENTLY_VERIFIED":
            _require_fv(_fv_digest(event["response_sha256"]) and event["response_sha256"] not in responses
                        and _fv_text(event["disposition"]), "reused response or missing explicit disposition")
            responses.add(event["response_sha256"])
        if state in ("INDEPENDENTLY_VERIFIED", "CLOSED"):
            _require_fv(sent and actor not in authors and event["independent"] is True
                        and event["request_id"] == sent["request_id"]
                        and event["verified"] is True, "unverified or maker disposition")
            if item.get("disputed"):
                _require_fv(_fv_text(event.get("disposition")), "missing independent dispute disposition")
        if state == "CLOSED":
            verified.add(event["media_sha256"])
        if state == "REOPENED":
            verified.clear()
        last, when = state, at
    _require_fv(last == item["status"], "status differs from history")
    return last


def fv1_classes(item, source_sha, cuts):
    """Per-cut audit view. Neither a class nor a new version constitutes approval."""
    result = {cut: "UNTESTED" for cut in cuts}
    result[source_sha] = "OPEN"
    current = source_sha
    for event in item["events"]:
        state = event["state"]
        current = event.get("media_sha256", current)
        if state in ("RETEST", "FIX_IMPLEMENTED", "REGRESSION_PASSED", "RESUBMITTED"):
            result[current] = "UNTESTED"
        elif state in ("INDEPENDENTLY_VERIFIED", "NO_DEFECT", "CLOSED"):
            result[current] = "FIXED"
        elif state == "REOPENED":
            result[current] = "REGRESSED"
        elif state in ("OPEN", "IN_PROGRESS", "BLOCKED") and result.get(current) != "REGRESSED":
            result[current] = "OPEN"
    return result


def _fv1_parents(register):
    parents = {}
    for edge in register["lineage"]:
        child, parent = edge["media_sha256"], edge["parent_sha256"]
        _require_fv(_fv_digest(child) and _fv_digest(parent) and child not in parents
                    and _fv_digest(edge["proof_sha256"]), "ambiguous cut lineage")
        _require_fv(parent not in parents.values(), "two revisions share a parent")
        parents[child] = parent
    for cut in parents:
        seen = set()
        while cut in parents:
            _require_fv(cut not in seen, "cyclic cut lineage")
            seen.add(cut)
            cut = parents[cut]
    return parents


def _fv1_descends(parents, cut, ancestor):
    while cut != ancestor and cut in parents:
        cut = parents[cut]
    return cut == ancestor


def _fv1_closed_cuts(item, source, parents, returned, contract):
    """Replay all historical terminal dispositions, even for non-selected cuts."""
    closed = {}
    for idx, event in enumerate(item["events"]):
        state = event["state"]
        if state == "REOPENED":
            closed.clear()
        if state in ("RETEST", "FIX_IMPLEMENTED"):
            _require_fv(_fv1_descends(parents, event["before_sha256"], source)
                        and _fv1_descends(parents, event["media_sha256"], event["before_sha256"]),
                        "wrong before cut or missing lineage")
        if state == "CLOSED":
            checked = item["events"][idx - 1]
            cut = event["media_sha256"]
            row = returned.get(event["request_id"])
            _require_fv(row and row["media_sha256"] == cut and _fv1_descends(parents, cut, source)
                        and row["contract_sha256"] == contract and _fv_digest(row["request_sha256"])
                        and row["review_sha256"] == checked["response_sha256"]
                        and row["verdict"] == "READY_FOR_INDEPENDENT_REVIEW", "missing or stale independent response")
            closed[cut] = event["request_id"]
    return closed


def fv1_closure(record, subject, register, pin, *, now=None):
    """One stricter prerequisite of the existing publication verdict. Never publishes."""
    reviews = fv1_inventory(register)
    closure = record["closure"]
    _require_fv(reviews and closure["subject"] == subject and _fv_digest(pin)
                and closure["register_sha256"] == pin and closure["inventory_complete"] is True
                and closure["review_sha256s"] == sorted(reviews), "unattested review inventory")
    authors = {_fv_person(k) for k in record["makers"]}
    authors.update(_fv_person(e["by"]) for item in register["findings"] for e in item["events"]
                   if e["state"] in ("IN_PROGRESS", "FIX_IMPLEMENTED"))
    _require_fv(not authors.intersection({_fv_person(record["blind"]["viewer_id"]),
                                        *(_fv_person(r["by"]) for r in record["panel"])}), "maker on review panel")
    critics = {_fv_person(row["by"]) for row in record["panel"]} - authors
    _require_fv(_fv_signer(closure["by"]) in critics, "independent final disposition required")
    language = record["language"].casefold().replace("_", "-").split("-")[0]
    bengali = subject["contract_sha256"] == FV1_TH_A or language in ("bn", "bangla", "bengali", "বাংলা")
    for kind in ("human_av", "listening", "compliance", *(("native",) if bengali else ())):
        row = closure[kind]
        name = _fv_signer(row["by"])
        _require_fv(name and name not in authors and row["human"] is True and row["qualified"] is True
                    and row["complete"] is True and row["media_sha256"] == subject["film_sha256"]
                    and row["subject"] == subject and row["language"] == record["language"]
                    and row["title_id"] == register["title_id"]
                    and _fv_text(row["observation"]) and _fv_digest(row["proof_sha256"]),
                    "missing independent " + kind)
        if kind == "native":
            _require_fv(name == _fv_person(record["native_listener"]), "wrong native listener")
    _require_fv(register.get("pending") == [] and len({r["film"] for r in reviews.values()}) == 1,
                "pending response or mixed title")
    returned = {}
    for row in reviews.values():
        if row["kind"] == "external":
            rid = row["request_id"]
            _require_fv(_fv_text(rid) and rid not in returned, "duplicate review request")
            returned[rid] = row
    final = returned.get(closure["final_request_id"])
    _require_fv(final and final["media_sha256"] == subject["film_sha256"]
                and final["contract_sha256"] == subject["contract_sha256"]
                and final["verdict"] == "READY_FOR_INDEPENDENT_REVIEW"
                and _fv_digest(final["request_sha256"]), "no eligible final retest")
    _require_fv(closure["index"] == {k: r["finding_ids"] for k, r in reviews.items()},
                "independent finding reconciliation missing")
    parents = _fv1_parents(register)
    cuts = {r["media_sha256"] for r in reviews.values()} | set(parents) | set(parents.values())
    ids = {i["id"] for i in register["findings"]}
    _require_fv(set(closure["classes"]) == ids, "missing revision classes")
    _require_fv(all(d["id"] in ids for d in record["defects"]), "unregistered final finding")
    for item in register["findings"]:
        _require_fv(all(_fv_text(item[k]) for k in ("locator", "shot", "timecode", "impact", "severity",
                                                      "cause", "action", "owner", "next")), "incomplete finding")
        _require_fv(all(item[k].strip().casefold() not in ("unlocated", "untriaged", "unassigned",
                        "no timecode supplied", "not_observed") for k in ("cause", "shot", "timecode", "impact")),
                    "untriaged finding")
        _require_fv(fv1_replay(item, authors, until=now) == "CLOSED", "unresolved " + item["id"])
        source = reviews[item["review_sha256"]]["media_sha256"]
        closed = _fv1_closed_cuts(item, source, parents, returned, subject["contract_sha256"])
        _require_fv(closed.get(subject["film_sha256"]) == closure["final_request_id"], "stale closure")
        _require_fv(closure["classes"][item["id"]] == fv1_classes(item, source, cuts),
                    "incorrect per-revision class")
    return True


def fv1_external(row, source):
    """Match every Drive finding by its source position. Silence never closes an older one."""
    rid = row["request_id"]
    fields = [k for k in ("findings", "timecoded_findings") if k in source]
    _require_fv(source.get("schema") == "fv1-review/1" and source["type"] == "review"
                and source["id"] == rid and source["cut_sha256"] == row["media_sha256"]
                and source["release_authority"] is False and source["reviewer"] == "external-chat"
                and source["verdict"] == row["verdict"]
                and len(fields) == 1 and isinstance(source[fields[0]], list), "wrong review envelope")
    if "contract_sha256" in source or not source.get("report_sha256"):
        _require_fv(_fv_digest(row["contract_sha256"]) and source["contract_sha256"] == row["contract_sha256"]
                    and _fv_digest(row["request_sha256"]) and source["request_sha256"] == row["request_sha256"],
                    "wrong request or contract")
    _require_fv(row["finding_ids"] == [f"{rid}/{i+1}" for i in range(len(source[fields[0]]))],
                "unreconciled Drive findings")


def fv1_transport(row, review, request, ack, receipt):
    """The caller hashes the four real records first. A receipt proves routing only."""
    rid = row["request_id"]
    fv1_external(row, review)
    for kind, doc in (("ack", ack), ("receipt", receipt)):
        _require_fv(doc["type"] == kind and doc["schema"] == "fv1-review/1" and doc["id"] == rid
                    and doc["cut_sha256"] == row["media_sha256"]
                    and doc["review_sha256"] == row["review_sha256"], "wrong " + kind)
    _require_fv(ack["origin"] == "mac" and ack["run_id"] == receipt["run_id"] and receipt["ack_sha256"] == row["ack_sha256"]
                and ack["status"] in ("RECEIVED", "HELD"), "stale ACK or receipt mismatch")
    if request is None:
        _require_fv(review.get("report_sha256") and not review.get("request_sha256"), "missing request")
    else:
        _require_fv(request["schema"] == "fv1-review/1" and request["type"] == "request"
                    and request["id"] == rid and request["task_id"] == ack["task_id"]
                    and request["origin"] == "mac" and request["film"] == row["film"]
                    and all(request[k] == review[k] for k in ("media_id", "cut_sha256", "contract_sha256")),
                    "wrong request binding")


def _fv1_wire(reader, row, kind):
    digest = row[kind + "_sha256"]
    _require_fv(_fv_digest(digest), "missing exchange digest")
    path = "prove/fv1/evidence/" + digest
    obj, why = reader.json(path, "fv1-review/1")
    _require_fv(not why and reader.seen[path] == digest, "missing or changed " + kind)
    return obj


def fv1_successor(previous, current):
    """An append-only review index and lifecycle. Triage can add information, never replace the source."""
    fv1_inventory(previous)
    fresh = fv1_inventory(current)
    for name in ("task_id", "title_id"):
        _require_fv(previous.get(name) == current.get(name), "changed register identity")
    for old in previous["reviews"]:
        row = fresh.get(old["review_sha256"])
        _require_fv(row and all(row.get(k) == v for k, v in old.items()), "review disappeared or changed")
    keyed = {i["id"]: i for i in current["findings"]}
    for old in previous["findings"]:
        item = keyed.get(old["id"])
        _require_fv(item and all(old.get(k) == item.get(k) for k in
                    ("film", "revision", "review_sha256", "locator", "reported_id"))
                    and all(old.get(k) in (None, "", "unlocated", "untriaged") or old[k] == item.get(k)
                            for k in ("impact", "timecode", "shot", "severity"))
                    and item["events"][:len(old["events"])] == old["events"]
                    and all(item["evidence"].get(k) == v for k, v in old["evidence"].items()),
                    "finding disappeared or history rewritten")
    for key, old in previous.get("staged", {}).items():
        batch = current.get("staged", {}).get(key)
        _require_fv(batch and all(batch.get(k) == v for k, v in old.items()),
                    "staged revision disappeared or changed")
    edges = previous.get("lineage", [])
    _require_fv(current.get("lineage", [])[:len(edges)] == edges, "rewritten cut lineage")


def _fv1_chain(reader, register):
    folder = reader.root / "prove/fv1/history"
    _require_fv(folder.is_dir() and folder.resolve() == folder, "missing private history")
    seen = set()
    current = register
    while current.get("previous_register_sha256") is not None:
        pin = current["previous_register_sha256"]
        _require_fv(_fv_digest(pin) and pin not in seen, "bad predecessor or register cycle")
        rel = "prove/fv1/history/" + pin
        old, why = reader.json(rel, FV1_REGISTER_SCHEMA)
        _require_fv(not why and reader.seen[rel] == pin and not (folder / pin).is_symlink(),
                    "missing register predecessor")
        fv1_successor(old, current)
        current = old
        seen.add(pin)
    _require_fv(seen and seen == {p.name for p in folder.iterdir()}, "missing or detached register history")


def _fv1_local(row, source, register):
    # A non-JSON review requires an independently indexed, source-bound transcription.
    keys = [k for k in ("observations", "findings", "timecoded_findings", "defects") if k in source]
    _require_fv(len(keys) == 1 and isinstance(source[keys[0]], list), "unparsed local source")
    key = keys[0]
    count = row["finding_count"]
    _require_fv(type(count) is int and count == len(row["finding_ids"]) == len(source[key]),
                "incomplete local finding count")
    locators = {i["id"]: i["locator"].lstrip("/") for i in register["findings"]}
    _require_fv([locators[k] for k in row["finding_ids"]] == [f"{key}/{n}" for n in range(count)],
                "local findings must match source order")


def _fv1_transcription(raw, source, makers):
    """Require an independent verbatim index. Ambiguous prose needs a structured return."""
    signer = _fv_signer(source["by"])
    _require_fv(signer and signer not in {_fv_person(x) for x in makers}, "maker or system transcription")
    # A reviewer can return numbered lines. No guessing about headers or the number
    # of issues in an unstructured paragraph, and no skipping inconvenient lines.
    lines = [line for line in raw.decode("utf-8").splitlines() if line.strip()]
    _require_fv(lines and all(re.fullmatch(str(i) + r"[.)][ \t]+\S.*", line)
                              for i, line in enumerate(lines, 1))
                and source.get("findings") == lines, "unstructured, omitted or rewritten prose findings")


def _fv1_sources(reader, register, final_id, makers=()):
    folder = reader.root / "prove/fv1/reviews"
    _require_fv(folder.resolve() == folder and folder.is_dir(), "missing private review archive")
    pins = {r["review_sha256"] for r in register["reviews"]}
    _require_fv({p.name for p in folder.iterdir()} == pins, "review archive and index differ")
    for row in register["reviews"]:
        digest = row["review_sha256"]
        path = "prove/fv1/reviews/" + digest
        _require_fv(not (folder / digest).is_symlink() and reader.note(path) and reader.seen[path] == digest,
                    "absent or altered source")
        data = reader.path(path).read_bytes()
        _require_fv(hashlib.sha256(data).hexdigest() == digest, "source changed")
        try:
            source = json.loads(data)
        except (ValueError, UnicodeError):
            source = None  # Markdown, TSV and other non-Drive sources remain pinned.
        if row["kind"] == "external" or isinstance(source, dict) and source.get("schema") == "fv1-review/1":
            _require_fv(row["kind"] == "external", "misclassified Drive review")
            request = _fv1_wire(reader, row, "request") if source.get("request_sha256") else None
            ack = _fv1_wire(reader, row, "ack")
            fv1_transport(row, source, request, ack, _fv1_wire(reader, row, "receipt"))
            _require_fv(ack["task_id"] == register["task_id"], "different exchange")
            if final_id is not None and row["request_id"] == final_id:
                _require_fv(request and ack["status"] == "RECEIVED", "held retest")
        else:
            _require_fv(row["kind"] == "local", "unknown review kind")
            if not isinstance(source, dict):
                _fv1_blob(reader, row["index_sha256"])
                source, why = reader.json("prove/fv1/evidence/" + row["index_sha256"], "eav.fv1-local-index/1")
                _require_fv(not why and _fv_digest(row["index_sha256"])
                            and reader.seen["prove/fv1/evidence/" + row["index_sha256"]] == row["index_sha256"]
                            and source["review_sha256"] == digest and source["independent"] is True
                            and _fv_person(source["by"]), "unbound local transcription")
                writers = [e["by"] for item in register["findings"] for e in item["events"]
                           if e["state"] in ("IN_PROGRESS", "FIX_IMPLEMENTED")]
                _fv1_transcription(data, source, [*makers, *writers, reader.producer])
            _fv1_local(row, source, register)


def _fv1_proof(reader, kind, stamp, finding=None):
    """Evidence is content-addressed. Reusing a receipt for another decision must fail."""
    digest = stamp["proof_sha256"]
    rel = "prove/fv1/evidence/" + digest
    body, why = reader.json(rel, "eav.fv1-proof/1")
    _require_fv(not why and reader.seen[rel] == digest and body["kind"] == kind
                and body.get("finding") == finding
                and body["record"] == {k: v for k, v in stamp.items() if k != "proof_sha256"},
                "absent, changed or mismatched " + kind + " proof")
    _require_fv(isinstance(body["attachments"], list) and body["attachments"], "missing underlying evidence")
    for ref in body["attachments"]:
        path = "prove/fv1/evidence/" + ref
        _require_fv(_fv_digest(ref) and reader.note(path) and reader.seen[path] == ref, "missing attachment")


def _fv1_blob(reader, digest):
    _require_fv(_fv_digest(digest), "invalid evidence hash")
    path = "prove/fv1/evidence/" + digest
    _require_fv(reader.note(path) and reader.seen[path] == digest
                and reader.path(path) == reader.root / path and reader.path(path).stat().st_size,
                "absent or altered comparison or source")


def _fv1_provenance(reader, subject):
    pin = subject["source_provenance_sha256"]
    _fv1_blob(reader, pin)
    manifest, why = reader.json("prove/fv1/evidence/" + pin, "eav.fv1-sources/1")
    _require_fv(not why and manifest["film_sha256"] == subject["film_sha256"]
                and manifest["contract_sha256"] == subject["contract_sha256"]
                and isinstance(manifest["sources"], list) and manifest["sources"], "wrong source manifest")
    for source in manifest["sources"]:
        _require_fv(_fv_text(source["role"]) and _fv_text(source["origin"]), "incomplete source provenance")
        _fv1_blob(reader, source["sha256"])


def _fv1_register_check(reader, record, subject, instant):
    register, why = reader.json(FV1_REGISTER, FV1_REGISTER_SCHEMA)
    if why:
        return why
    try:
        fv1_closure(record, subject, register, reader.seen[FV1_REGISTER], now=instant)
        _require_fv(_fv_text(register["task_id"]) and _fv_text(register["title_id"])
                    and register["title_id"] == reader.title_id, "wrong title or unbound exchange")
        _fv1_chain(reader, register)
        _fv1_sources(reader, register, record["closure"]["final_request_id"], record["makers"])
        _fv1_provenance(reader, subject)
        comp = record["comparison"]
        _fv1_blob(reader, comp["baseline_sha256"])
        for row in comp["attributes"].values():
            _fv1_blob(reader, row["reference_sha256"])
        for edge in register["lineage"]:
            _fv1_proof(reader, "LINEAGE", edge)
        for item in register["findings"]:
            for event in item["events"][1:]:
                if event["state"] == "RESUBMITTED":
                    matched = [r for r in register["reviews"] if r["kind"] == "external"
                               and r["request_id"] == event["request_id"]
                               and r["media_sha256"] == event["media_sha256"]]
                    _require_fv(len(matched) == 1, "missing retest request")
                    if matched[0]["receipt_sha256"] == event["proof_sha256"]:
                        continue  # actual wire receipt has already been checked against the ACK and review
                _fv1_proof(reader, event["state"], event, item["id"])
        for kind in ("human_av", "listening", "compliance", "native"):
            if kind in record["closure"]:
                _fv1_proof(reader, kind, record["closure"][kind])
        return None
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError, RecursionError) as exc:
        return "incomplete FV-1 history: " + str(exc)[:120]


def fv1_action_payload(action, payload):
    """Sign logical image names and the selected bytes. A mount path is not evidence."""
    if action != "build" or payload.get("kind") != "film_clips":
        return payload
    spec = payload["spec"]
    if "art_dir" not in spec and "depth_stills" not in spec:
        return payload
    from . import colab_jobs
    items = colab_jobs._film_items(spec)
    files = colab_jobs._film_files(spec, items)
    portable = {k: v for k, v in spec.items() if k not in ("art_dir", "depth_stills")}
    portable["depth_stills"] = sorted(colab_jobs.film_depth_stills(spec))
    _require_fv("input_sha256" not in payload, "unexpected transport override")
    return dict(payload, spec=portable,
                input_sha256={k: hashlib.sha256(v).hexdigest() for k, v in files.items()})


def _fv_title(root):
    """Resolve a chapter to its enclosing production title even if the chapter lacks a proof."""
    for directory in reversed((root, *root.parents)):
        if directory.parent.parts[-2:] == ("production", "audiovisual"):
            return directory
    # An exported pre-FV-1 title can have registered versions without a local
    # reviewer directory. Moving that title must never reset it to scratch.
    for directory in reversed((root, *root.parents)):
        proof = directory / "prove"
        if proof.is_symlink():
            return directory
        for marker in (proof / "versions.json", proof / "fv1"):
            if marker.exists() or marker.is_symlink():
                return directory
    return None


def _fv_correction_target(payload, finding, limits):
    """Only a single named shot of the reviewed scene, never a scene pack or a second output."""
    spec = payload["spec"]
    kind = payload["kind"]
    _require_fv(kind in ("stills", "film_clips") and isinstance(spec, dict)
                and not any(k in spec for k in ("scenes", "film_wide", "depth_stills", "sfx"))
                and not any(payload.get(k) is not None for k in ("redo", "chunk", "replace"))
                and not payload.get("film_wide") and isinstance(spec.get("items"), list)
                and len(spec["items"]) == 1, "only a single-shot build can be a correction")
    shot = spec["items"][0]
    scene = spec["scene"]
    _require_fv(isinstance(scene, str) and re.fullmatch(r"f[0-9]+s[0-9]+", scene)
                and isinstance(shot, dict) and type(shot.get("shot")) is int and shot["shot"] > 0,
                "missing scene or shot")
    number = shot["shot"]
    key = f"{scene}-{number}"
    _require_fv(shot["key"] == key and shot.get("scene", scene) == scene
                and finding.get("scene", scene) == scene
                and (finding["shot"] == key or (finding.get("scene") == scene and
                     str(finding["shot"]) == str(number))), "different correction target")
    for obj in (shot, spec):
        _require_fv(type(obj.get("candidates", 1)) is int and obj.get("candidates", 1) == 1,
                    "one correction candidate only")
    _require_fv(isinstance(limits, dict) and type(limits.get("candidates")) is int
                and limits == dict(kind=kind, key=key, candidates=1), "unbound correction limits")


def _fv_claim(reader, finding, auth):
    """Burn the attempt before handing control to the builder. Never retry an uncertain build."""
    # A changed seed, action digest, register digest or authority cannot mint another attempt.
    key = json.dumps([reader.title_id, finding["review_sha256"], finding["id"]],
                     ensure_ascii=False, separators=(",", ":")).encode()
    data = json.dumps(dict(finding=finding["id"], review_sha256=finding["review_sha256"],
                           authority=auth["proof_sha256"], action=auth["action_sha256"])).encode()
    _fv_consume(reader, key, data)


def _fv_consume(reader, key, data):
    folder = reader.root / "prove/fv1/consumed"
    folder.mkdir(mode=0o700, exist_ok=True)
    _require_fv(folder.resolve() == folder and folder.is_dir(), "indirect attempt store")
    file = folder / (hashlib.sha256(key).hexdigest() + ".json")
    try:
        fd = os.open(file, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise ValueError("production attempt already consumed") from exc
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    for parent in (folder, folder.parent):
        fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def fv1_action_sha256(action, payload):
    payload = fv1_action_payload(action, payload)
    raw = json.dumps([action, payload], sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                     allow_nan=False, default=os.fspath).encode()
    return hashlib.sha256(raw).hexdigest()


def fv1_expansion_permission(reader, proof_sha256, contract_sha256, action_sha256, *, action, payload=None):
    """Re-read the frozen proof and independent authority. No status string supplied by a job can opt out."""
    _require_fv(_fv_digest(action_sha256), "invalid dispatch digest")
    auth, why = reader.json("prove/fv1/dispatch/" + action_sha256 + ".json", "eav.fv1-dispatch/1")
    _require_fv(not why and auth, "missing independent dispatch authority")
    finding = _fv1_check_dispatch(reader, proof_sha256, contract_sha256, action_sha256,
                                  action=action, payload=payload, auth=auth)
    if finding is not None:
        reader.stable()
        _fv_claim(reader, finding, auth)
        return "BOUNDED_CORRECTION"
    return "EXPANSION"


def _fv1_check_dispatch(reader, proof_sha256, contract_sha256, action_sha256, *, action, payload, auth):
    """Validate the same decision at import and dispatch. Only dispatch takes the exclusive claim."""
    from . import prove
    _require_fv(all(_fv_digest(d) for d in (proof_sha256, contract_sha256, action_sha256)), "dispatch pins")
    contract = prove.governing(reader.root)
    _require_fv(contract_sha256 == prove.contract_sha256(contract), "stale contract")
    entry = prove.versions(reader.root)[-1]
    _require_fv(entry["film_sha256"] == proof_sha256 and entry["contract_sha256"] == contract_sha256,
                "wrong proof or contract")
    _require_fv(auth["action_sha256"] == action_sha256 and auth["action"] == action
                and auth["proof_media_sha256"] == proof_sha256 and auth["contract_sha256"] == contract_sha256
                and auth["title_id"] == reader.title_id and auth["authorized"] is True
                and auth["independent"] is True and _fv_signer(auth["by"])
                and _fv_person(auth["by"]) not in {_fv_person(entry["by"]), _fv_person(reader.producer)},
                "no current independent dispatch authority")
    _fv1_proof(reader, "DISPATCH", auth)
    if auth["scope"] == "BOUNDED_CORRECTION":
        _require_fv(action == "build" and auth["expansion"] is False and type(auth["attempts"]) is int
                    and auth["attempts"] == 1 and isinstance(payload, dict) and "title_child" not in payload
                    and isinstance(auth["finding_ids"], list) and len(auth["finding_ids"]) == 1, "unbounded correction")
        reg, why = reader.json(FV1_REGISTER, FV1_REGISTER_SCHEMA)
        _require_fv(not why and reg["title_id"] == reader.title_id and auth["register_sha256"] == reader.seen[FV1_REGISTER],
                    "correction register")
        reviews = fv1_inventory(reg)
        _fv1_chain(reader, reg)
        actors = {_fv_person(e["by"]) for i in reg["findings"] for e in i["events"]
                  if e["state"] in ("IN_PROGRESS", "FIX_IMPLEMENTED")}
        _require_fv(_fv_person(auth["by"]) not in actors, "maker correction authority")
        parents = _fv1_parents(reg)
        eligible = {i["id"] for i in reg["findings"] if i["status"] in ("OPEN", "REOPENED", "IN_PROGRESS")
                    and _fv1_descends(parents, proof_sha256, reviews[i["review_sha256"]]["media_sha256"])}
        _require_fv(set(auth["finding_ids"]) <= eligible, "unrelated or closed correction")
        finding, = (i for i in reg["findings"] if i["id"] == auth["finding_ids"][0])
        fv1_replay(finding, [entry["by"], reader.producer])
        _fv1_sources(reader, reg, None, [entry["by"], reader.producer, *actors])
        _fv_correction_target(payload, finding, auth["limits"])
        _require_fv(fv1_action_sha256(action, payload) == action_sha256, "changed correction bytes")
        return finding
    _require_fv(auth["scope"] == "EXPANSION" and auth["expansion"] is True, "unknown proof scope")
    subject = auth["subject"]
    _require_fv(subject["film_sha256"] == proof_sha256 and subject["version"] == entry["version"]
                and subject["section"] == fv1_section(contract) and subject["contract_sha256"] == contract_sha256
                and subject == fv1_subject(proof_sha256, contract_sha256, subject["section"], subject["target"],
                    {k: {"sha256": v} for k, v in subject["artifacts"].items()}, entry["version"],
                    source_provenance_sha256=subject["source_provenance_sha256"]), "stale proof subject")
    path = fv1_path(subject)
    review, why = reader.json(path, "eav.fv1/1")
    _require_fv(not why and reader.seen[path] == auth["review_sha256"]
                and _fv_person(auth["by"]) not in {_fv_person(m) for m in review["makers"]}
                and auth["by"] == review["closure"]["by"], "unbound proof review")
    result = fv1_assess(review, subject, contract, entry["by"], entry["duration_s"], producer=reader.producer)
    _require_fv(result["status"] == FV1_READY and not _fv1_register_check(reader, review, subject, None),
                "held proof, missing independent retest or incomplete approval")
    return None


# The integration owner pins independently issued *decisions* in the trusted
# distribution. Never trust a pin from the title, a payload or a CLI flag.
# Entries are (integration reviewer, dispatch proof SHA-256). No live grants.
_FV_INITIAL_PINS = frozenset()


def fv1_initial_request(reader, payload):
    """Identify one private proof build, including absent and superseded inputs."""
    from . import prove
    title, err = reader.json("record.json", "earnalism.audiovisual_record.v1")
    _require_fv(not err and _fv_text(title["title_slug"]), "missing production record")
    spec = payload["spec"]
    job = spec.get("job_id")
    _require_fv(isinstance(job, str) and re.fullmatch("[a-z0-9][a-z0-9-]*", job)
                and payload["kind"] in ("edit", "stills", "sheets", "film_clips", "retouch")
                and "title_child" not in payload and not payload.get("film_wide")
                and not any(payload.get(k) is not None for k in ("chunk", "redo", "replace"))
                and not any(k in spec for k in ("film_wide", "scenes")), "not a named proof build")
    # An existing review must follow the correction / expansion paths.
    for name in (FV1_REGISTER, "prove/fv1/history"):
        path = reader.root / name
        _require_fv(not path.exists() and not path.is_symlink(), "review history already exists")
    paths = ["record.json", "rights/assets.json", "prove/versions.json"]
    paths += [f"prove/contract-v{n}.json" for n in prove.contract_versions(reader.root)]
    state = {}
    for name in paths:
        path = reader.root / name
        _require_fv(path.resolve() == path, "indirect production state")
        if path.exists():
            _require_fv(reader.note(name), "invalid production state")
            state[name] = reader.seen[name]
        else:
            state[name] = None
    if prove._latest_frozen(reader.root) is not None:
        prove.governing(reader.root)  # preserve every historical freeze
    return dict(action="build", action_sha256=fv1_action_sha256("build", payload),
                title_id=title["title_slug"], project=reader.root.name, job_id=job,
                state=state, expansion=False, attempts=1)


def _fv_initial(reader, auth, action, payload, *, consume):
    """Limited admission to build an initial proof. Never an exemption for later versions."""
    from datetime import datetime, timezone
    from . import prove, publication_contract
    now = datetime.now(timezone.utc)
    issued, expires = map(publication_contract._time, (auth["issued_at"], auth["expires_at"]))
    _require_fv(action == "build" and auth["scope"] == "PRIVATE_PROOF"
                and auth["schema"] == "eav.fv1-dispatch/1" and auth["authorized"] is True
                and auth["independent"] is True and auth["expansion"] is False
                and type(auth["attempts"]) is int and issued and expires and issued <= now < expires
                and _fv_signer(auth["by"]) and _fv_person(auth["producer"])
                and (auth["by"], auth["proof_sha256"]) in _FV_INITIAL_PINS, "untrusted private proof admission")
    _fv1_proof(reader, "DISPATCH", auth)
    expected = fv1_initial_request(reader, payload)
    _require_fv(all(auth[k] == v for k, v in expected.items()), "changed private proof request")
    record, err = reader.json("record.json", "earnalism.audiovisual_record.v1")
    created = publication_contract._time(record["created_at"]) if not err else None
    versions = prove.versions(reader.root)
    people = [auth["producer"], *[v["by"] for v in versions]]
    for name in ("approval", "proof_media_sha256", "review_sha256", "subject", "finding_ids"):
        _require_fv(name not in auth, "unexpected approval or proof fields")
    if expected["state"]["rights/assets.json"]:
        rights = json.loads(reader.path("rights/assets.json").read_bytes())
        _require_fv(isinstance(rights, dict), "invalid rights record")
        if "producer" in rights:
            people.append(rights["producer"])
        _require_fv(rights.get("title", expected["title_id"]) == expected["title_id"], "other title")
    _require_fv(created and created <= issued and all(_fv_person(p) for p in people)
                and _fv_person(auth["by"]) not in {_fv_person(p) for p in people}, "maker or invalid record")
    if auth["basis"] == "FIRST_JOB":
        _require_fv(not versions and not auth.get("open_jobs")
                    and not any(e["stage"] == "job" for e in record["events"]),
                    "not an untouched first job")
    else:
        boundary = publication_contract._time(auth.get("in_production_before"))
        _require_fv(auth["basis"] == "PRE_FV1" and boundary and created < boundary <= issued
                    and auth["open_jobs"] == [expected["job_id"]]
                    and all((stamp := publication_contract._time(v["registered_at"])) is not None
                            and stamp < boundary for v in versions),
                    "later proof or unlisted job")
    _require_fv(expected == fv1_initial_request(reader, payload), "proof inputs changed during verification")
    reader.stable()
    if consume:
        _require_fv(datetime.now(timezone.utc) < expires, "proof window expired")
        slot = expected["job_id"] if auth["basis"] == "PRE_FV1" else None
        key = json.dumps(["private-proof", expected["title_id"], slot]).encode()
        _fv_consume(reader, key, json.dumps(expected, sort_keys=True).encode())
    return "PRIVATE_PROOF"


def fv1_dispatch(root, action, payload):
    """Before reservation, upload, execution and full assembly. Offline preproduction has no spend authority."""
    from . import prove, releasegate
    supplied = Path(root).absolute()
    actual = supplied.resolve()
    root = _fv_title(actual)
    scope = _fv_title(supplied)
    _require_fv(scope is None or (root is not None and scope.resolve() == root),
                "FV-1 HOLD before dispatch: redirected title")
    if root is None:
        return  # development outside the production tree with no private proof
    if root != actual:
        payload = dict(payload, title_child=actual.relative_to(root).as_posix())
    key = None
    try:
        key = fv1_action_sha256(action, payload)
        reader = releasegate._Reader(root, None)
        if action == "build":
            rel = "prove/fv1/dispatch/" + key + ".json"
            grant, _ = reader.json(rel, "eav.fv1-dispatch/1")
            if grant and grant.get("scope") == "PRIVATE_PROOF":
                _require_fv(reader.path(rel) == root / rel, "redirected initial authority")
                return _fv_initial(reader, grant, action, payload, consume=True)
        _require_fv(reader.note("rights/assets.json"), "missing title or producer")
        rights = json.loads(reader.path("rights/assets.json").read_bytes())
        reader.title_id, reader.producer = rights["title"], rights["producer"]
        _require_fv(_fv_text(reader.title_id) and _fv_person(reader.producer), "invalid title or producer")
        versions = prove.versions(root)
        _require_fv(versions, "initial proof needs an independently bound production authority")
        entry = versions[-1]
        permission = fv1_expansion_permission(reader, entry["film_sha256"], entry["contract_sha256"],
                                              key, action=action, payload=payload)
        reader.stable()
        return permission
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError,
            RecursionError, prove.Refused, releasegate.Refused) as exc:
        note = f" {action} action_sha256={key}" if key else ""
        raise ValueError("FV-1 HOLD before dispatch: " + str(exc)[:120] + note) from exc


def fv1_contribution(reader, film_sha, publication, now=None):
    """Augment the existing prove.verdict gate. A receipt never changes a FAIL or authorizes publishing."""
    from . import prove, publication_contract
    from datetime import datetime
    holds, evidence, checked = [], [], {}
    targets = publication.get("targets")
    try:
        if not targets:
            raise ValueError("missing destination")
        entry = [v for v in prove.versions(reader.root) if v["film_sha256"] == film_sha][-1]
        contract = prove.governing(reader.root)
        if entry["contract_sha256"] != prove.contract_sha256(contract):
            raise ValueError("stale version")
        section = fv1_section(contract)
        instant = now if isinstance(now, datetime) or now is None else publication_contract._time(now)
        if now is not None and instant is None:
            raise ValueError("invalid UTC time")
        for target in targets:
            if abs(publication["artifacts"]["video"]["duration_s"] - entry["duration_s"]) > .05:
                raise ValueError("wrong master duration")
            rel = "prove/fv1/sources/" + film_sha + ".json"
            _require_fv(reader.note(rel), "missing export source manifest")
            subject = fv1_subject(film_sha, entry["contract_sha256"], section, target,
                                  publication["artifacts"], entry["version"],
                                  source_provenance_sha256=reader.seen[rel])
            rel = fv1_path(subject)
            record, why = reader.json(rel, "eav.fv1/1")
            if why:
                holds.append(why)
                continue
            evidence.append(rel)
            result = fv1_assess(record, subject, contract, entry["by"], entry["duration_s"],
                                producer=reader.producer, now=instant)
            if result["status"] != FV1_READY:
                holds.extend(result["hold"] + result["revise"])
                continue
            why = _fv1_register_check(reader, record, subject, instant)
            if why:
                holds.append(why)
                continue
            if FV1_REGISTER not in evidence:
                evidence.append(FV1_REGISTER)
            checked[fv1_destination(target)] = {
                "path": rel, "sha256": reader.seen[rel], "film_sha256": film_sha, "score": result["score"],
                "register_sha256": reader.seen[FV1_REGISTER]}
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, prove.Refused):
        holds.append("missing or invalid frozen section, export, destination or review")
    publication["fv1"] = checked if not holds else {}
    return {"status": "HOLD" if holds else "PASS", "open": ["FV-1 " + str(h) for h in holds],
            "evidence": evidence}


def fv1_review_form(subject, contract, blind):
    """Post-view worksheet only. Do not synthesize missing reviewer observations."""
    from . import sections
    if (blind.get("schema") != FV1 or blind.get("sha256") != subject["film_sha256"]
            or blind.get("scope") != "full_export" or not blind.get("recorded_at")):
        raise ValueError("need the unaided response for the exact full export first")
    profile = sections.profile(subject["section"])
    attrs = {name: dict(required_medium=kind, start_s=None, end_s=None, by=None, reference_sha256=None,
                        source=None, verdict="INSUFFICIENT EVIDENCE", evidence=None, improvement=None,
                        independently_confirmed=None, failure_detected=None, no_control_reason=None)
             for name, kind in fv1_criteria(subject["section"], contract).items()}
    return dict(schema="eav.fv1/1", subject=subject, blind=blind, audience=blind["audience"],
                language=blind["language"], format=blind["format"], private_scope_verified=None,
                makers=[], unprimed=None, no_script=None, critique_at=None, critic=None,
                criticism=dict.fromkeys(FV1_DIAGNOSIS), devices_actual=None, qualified_listening=None,
                full_av=None, uninspected=None, native_listener=None, defect_sweep=None, defects=[],
                first_issue_disposition=None, closure=None,
                gates=dict.fromkeys([*sections.COMMON_IDS, *(g["id"] for g in profile["hard_gates"])]),
                panel=[dict(by=None, independent=None, qualified=None, full_av=None, sha256=None,
                            scores=dict.fromkeys(dict(sections.RUBRIC_DIMENSIONS)))],
                comparison=dict(attributes=attrs, baseline_sha256=None, approval_evidence=None,
                                best_approved=None, unlabeled=None, normal_speed_sound=None, both_joins=None,
                                ordinary=None, hero=None, framing=None, duration_scale=None, level_device=None,
                                no_regression=None))


def fv1_next_fix(record, previous, remaining_rounds):
    """Select only the next change for the existing critique loop. No dispatch, spend or grant of authority."""
    if type(remaining_rounds) is not int or remaining_rounds <= 0:
        return {"action": "HOLD", "reason": "round_limit"}
    previous = tuple(previous)  # A streamed history must be checked for every candidate.
    order = ("critical", "high", "medium", "low")
    blocked = []
    for issue in sorted((i for i in record["defects"] if i["status"] == "open"),
                        key=lambda i: (order.index(i["severity"]), i["start_s"])):
        def conflicts(row):
            same_id = _fv_person(issue["id"]) == _fv_person(row["id"])
            same_fix = " ".join(_fv_person(issue["fix"]).split()) == " ".join(_fv_person(row["fix"]).split())
            a, b = row.get("start_s"), row.get("end_s")
            known = _fv_num(a) and _fv_num(b) and 0 <= a < b
            overlaps = not known or (a < issue["end_s"] and b > issue["start_s"])
            if row["outcome"] in ("active", "awaiting_review"):
                return same_id or overlaps
            if not same_fix or not (same_id or overlaps):
                return False
            return (row["outcome"] in ("blocked", "regression", "failed")
                    or row["before_sha256"] == record["subject"]["film_sha256"])

        if any(conflicts(row) for row in previous):
            blocked.append(issue["id"])
            continue
        return {"action": "REVISE", "id": issue["id"], "start_s": issue["start_s"], "end_s": issue["end_s"],
                "fix": issue["fix"], "retest": issue["retest"], "before_sha256": record["subject"]["film_sha256"],
                "blocked": blocked}
    return {"action": "HOLD" if blocked else "RECHECK", "blocked": blocked}
