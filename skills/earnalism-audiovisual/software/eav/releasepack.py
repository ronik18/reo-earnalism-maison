"""`release-pack init|check --film <id>`: the pack every film ships with (references/release-pack.md).

make/release-pack/<id>/pack.json lists the film, two Shorts, their two Reels, three thumbnail options, the vertical
covers and one metadata block per asset and platform. `init` writes the empty skeleton and never overwrites one.
`check` reads it and lists every failure. A pass is completeness only: not a review, an acceptance, a rights
clearance or a permission to publish. Nothing is posted, and nothing is written outside make/release-pack."""
import datetime
import json
import re
import subprocess
from pathlib import Path

from . import promo, site
from .record import sha256_file

SCHEMA = "eav.release-pack/1"
NOT_RESEARCHED = "not researched"
HASHTAGS = {"youtube": (3, 5), "instagram": (3, 5), "x": (1, 2)}
REQUIRED = {"film": "youtube", "short-1": "youtube", "short-2": "youtube", "reel-1": "instagram",
            "reel-2": "instagram"}   # other platform blocks (x drafts) are optional and checked when present
PASS = ("release-pack: PASS. Completeness only: not a review, an acceptance, a rights clearance or a permission to "
        "publish; nothing was posted.")


def pack_path(root, film) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", film):
        raise ValueError(f"--film {film!r}: use letters, digits, dot, dash or underscore")
    return Path(root) / "make" / "release-pack" / film / "pack.json"


def skeleton(film) -> dict:
    def ref():
        return {"path": "", "sha256": ""}

    def block():
        return {"title": "", "description": "", "hashtags": [], "made_for_kids": False,
                "synthetic_disclosure": True, "demand": None}

    return {"schema": SCHEMA, "film": film, "film_file": ref(),
            "shorts": [{"id": f"short-{n}", "scene": "", "file": ref(), "cover": ref()} for n in (1, 2)],
            "reels": [{"id": f"reel-{n}", "short": f"short-{n}", "cover": ref()} for n in (1, 2)],
            "thumbnails": [{"id": f"thumb-{n}", "file": ref(), "words": ""} for n in (1, 2, 3)],
            "metadata": {asset: {platform: block()} for asset, platform in REQUIRED.items()}}


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _dicts(value) -> list:
    return [_dict(v) for v in value] if isinstance(value, list) else []


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _file(root, ref, where, out):
    """The listed file's path when it is there and its sha256 is right, else None with the failure recorded."""
    ref = _dict(ref)
    name = _text(ref.get("path"))
    if not name:
        out.append(f"{where}: no file listed")
        return None
    path = Path(root) / name
    if not path.is_file():
        out.append(f"{where}: file missing: {name}")
        return None
    if sha256_file(path) != ref.get("sha256"):
        out.append(f"{where}: sha256 is wrong for {name}")
        return None
    return path


def _vertical(path, where, out):
    try:
        info = promo.probe(path)
    except (subprocess.CalledProcessError, ValueError, KeyError) as e:
        out.append(f"{where}: ffprobe cannot read a video in it ({type(e).__name__})")
        return
    w, h = info["width"], info["height"]
    if abs(w * 16 - h * 9) > h * 0.08:   # within 0.5% of 9:16
        out.append(f"{where}: not 9:16 ({w}x{h})")


def _demand(demand) -> bool:
    if demand == NOT_RESEARCHED:
        return True
    d = _dict(demand)
    terms = d.get("terms")
    try:
        datetime.date.fromisoformat(_text(d.get("date")))
    except ValueError:
        return False
    return bool(isinstance(terms, list) and terms and all(_text(t) for t in terms) and _text(d.get("source")))


def _block(block, platform, where, out):
    for key in ("title", "description"):
        if not _text(block.get(key)):
            out.append(f"{where}: no {key}")
    tags = block.get("hashtags")
    if not isinstance(tags, list) or not tags:
        out.append(f"{where}: no hashtags")
    elif not all(isinstance(t, str) and re.fullmatch(r"#[^\s#]+", t) for t in tags) \
            or len({t.lower() for t in tags}) != len(tags):
        out.append(f"{where}: hashtags must be distinct single #words")
    else:
        low, high = HASHTAGS[platform]
        if not low <= len(tags) <= high:
            out.append(f"{where}: {len(tags)} hashtags; {platform} takes {low} to {high}")
        if site.tags(tags) != tags:
            out.append(f"{where}: a hashtag is hidden while contracts/public-site.json hides the site")
    if block.get("made_for_kids") is not False:
        out.append(f"{where}: made_for_kids must be false")
    if block.get("synthetic_disclosure") is not True:
        out.append(f"{where}: synthetic_disclosure must be true")
    if not _demand(block.get("demand")):
        out.append(f"{where}: no demand record (terms, source and date YYYY-MM-DD, or \"{NOT_RESEARCHED}\")")


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (dict, list)):
        for v in value.values() if isinstance(value, dict) else value:
            yield from _strings(v)


def check(root, film) -> list:
    """Every failure of the film's pack; an empty list is a complete pack."""
    path = pack_path(root, film)
    if not path.is_file():
        return [f"no pack: {path} (run release-pack init)"]
    pack = _dict(json.loads(path.read_text(encoding="utf-8")))
    out = []
    if pack.get("schema") != SCHEMA or pack.get("film") != film:
        out.append(f"pack.json: schema must be {SCHEMA} and film {film!r}")
    _file(root, pack.get("film_file"), "film", out)

    shorts = _dicts(pack.get("shorts"))
    if len(shorts) != 2 or sorted(_text(s.get("id")) for s in shorts) != ["short-1", "short-2"]:
        out.append("shorts: exactly two are needed, short-1 and short-2")
    scenes = []
    for s in shorts:
        where = _text(s.get("id")) or "short"
        video = _file(root, s.get("file"), where, out)
        if video:
            _vertical(video, where, out)
        _file(root, s.get("cover"), f"{where} cover", out)
        scene = _text(s.get("scene")).lower()
        if not scene:
            out.append(f"{where}: no scene named")
        elif scene in scenes:
            out.append(f"shorts: both from the same scene ({scene})")
        scenes.append(scene)

    reels = _dicts(pack.get("reels"))
    if len(reels) != 2 or sorted(_text(r.get("id")) for r in reels) != ["reel-1", "reel-2"] \
            or sorted(_text(r.get("short")) for r in reels) != ["short-1", "short-2"]:
        out.append("reels: reel-1 and reel-2 are needed, one for each of the two Shorts' cuts")
    for r in reels:
        _file(root, r.get("cover"), f"{_text(r.get('id')) or 'reel'} cover", out)

    thumbs = _dicts(pack.get("thumbnails"))
    images = []
    for n, t in enumerate(thumbs, 1):
        where = f"thumbnail {n}"
        if _file(root, t.get("file"), where, out):
            images.append(t["file"]["sha256"])
        words = t.get("words")
        if not isinstance(words, str):
            out.append(f"{where}: \"words\" must give the text on it (\"\" for none)")
        elif len(words.split()) > 4:
            out.append(f"{where}: {len(words.split())} words; at most 4")
    if len(thumbs) < 3 or len(set(images)) < len(images):
        out.append("thumbnails: at least three different options are needed")

    metadata = _dict(pack.get("metadata"))
    for asset in sorted(set(REQUIRED) | set(metadata)):
        if asset not in REQUIRED:
            out.append(f"metadata {asset}: unknown asset")
            continue
        blocks = _dict(metadata.get(asset))
        if REQUIRED[asset] not in blocks:
            out.append(f"metadata {asset}/{REQUIRED[asset]}: missing (title, description, hashtags)")
        for platform, block in blocks.items():
            if platform not in HASHTAGS:
                out.append(f"metadata {asset}/{platform}: unknown platform")
            else:
                _block(_dict(block), platform, f"metadata {asset}/{platform}", out)

    for text in _strings(pack):
        try:
            site.guard(text, "pack.json")
        except ValueError as e:
            if "names the website" not in str(e):
                raise   # an unreadable site switch stops the check; it never defaults to public
            out.append(str(e))
    return out


def cmd(args) -> int:
    path = pack_path(args.root, args.film)
    again = f"python3 -m eav.cli release-pack check --root {args.root} --film {args.film}"
    if args.action == "init":
        if path.exists():
            raise ValueError(f"{path} exists; init never overwrites a pack")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(skeleton(args.film), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {path}.")
        print(f"Next: fill it (paths are relative to --root), then {again}")
        return 0
    problems = check(args.root, args.film)
    if not problems:
        print(PASS)
        print("Next: the reviews and the owner's release decision; this check gives neither")
        return 0
    print(f"release-pack: FAIL, {len(problems)} failure(s)")
    for p in problems:
        print(f"  - {p}")
    print(f"Next: fix {path}, then {again}")
    return 1
