"""Match the live sitemap's title pages to cleared intake packets by exact title."""
import json
import re
import unicodedata
import urllib.request
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

SCHEMA = "earnalism.social_catalogue.v1"
TITLE_URL = re.compile(r"^/en/titles/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/?$")
TITLE_TAG = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
SUFFIX = " · Earnalism"
AI_METHOD = re.compile(r"(?<![a-z])ai(?![a-z])")


def nfc(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text or "").split())


def _json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _ai(method, has_block: bool, slug: str) -> bool:
    if isinstance(method, str) and AI_METHOD.search(method.lower()):
        return True
    return slug.endswith("-en") and has_block


def read_packets(intake_dir) -> list:
    """Every intake packet (directory with manifest.json, or single-file English packet)."""
    root, found = Path(intake_dir), []
    for entry in sorted(root.iterdir()):
        if entry.is_dir() and (entry / "manifest.json").is_file():
            m = _json(entry / "manifest.json")
            ed, work = m.get("edition") or {}, m.get("work") or {}
            if not ed.get("title"):
                continue
            tr = _json(entry / "translation.json") if (entry / "translation.json").is_file() else m.get("translation")
            method = tr.get("method") if isinstance(tr, dict) else None
            slug = ed.get("slug") or entry.name
            found.append({"slug": slug, "work_slug": work.get("slug") or slug, "title": ed["title"],
                          "author": (work.get("creators") or [""])[0], "language": ed.get("language") or "",
                          "packet": repo_path(entry), "ai_translation": bool(tr) and _ai(method, True, slug)})
        elif entry.suffix == ".json" and entry.is_file():
            d = _json(entry)
            if not isinstance(d, dict):
                continue
            ed = d.get("edition") if isinstance(d.get("edition"), dict) else d
            if not isinstance(ed.get("title"), str) or "paragraphs" not in d:
                continue
            slug = ed.get("slug") or d.get("slug") or entry.stem
            tr = d.get("translation")
            method = tr.get("method") if isinstance(tr, dict) else None
            found.append({"slug": slug, "work_slug": slug, "title": ed["title"],
                          "author": d.get("author") or ed.get("author") or "",
                          "language": ed.get("language") or d.get("locale") or "",
                          "packet": repo_path(entry), "ai_translation": bool(tr) and _ai(method, True, slug)})
    return found


def repo_path(path) -> str:
    """A packet path as stored in the catalogue: relative to the repository root when inside it."""
    from . import REPO
    p = Path(path).resolve()
    try:
        return p.relative_to(REPO).as_posix()
    except ValueError:
        return str(p)


def load_units(packet) -> list:
    """Units in source.json shape; a single-file packet's paragraph strings become one unit.
    A relative packet path is resolved against the repository root (the directory with manage.py)."""
    from . import REPO
    p = REPO / packet  # an absolute path stays absolute
    if p.is_dir():
        return _json(p / "source.json")["units"]
    d = _json(p)
    paras = [{"kind": "paragraph", "text": t} for t in d["paragraphs"] if isinstance(t, str)]
    return [{"key": "all", "title": d.get("title", ""), "kind": "chapter", "paragraphs": paras}]


def _audiences(path) -> dict:
    if not path:
        return {}  # no audience data given: every title is "unrated"
    if not Path(path).is_file():
        raise FileNotFoundError(f"candidates file not found: {path}")
    return {c["slug"]: c.get("audience") for c in _json(path).get("candidates", []) if c.get("slug")}


def title_urls(site: str, sitemap_xml: str) -> list:
    origin = urlsplit(site)
    ids = []
    try:
        root = ElementTree.fromstring(sitemap_xml)
    except ElementTree.ParseError as e:
        raise ValueError(f"sitemap is not valid XML: {e}") from e
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1] != "loc" or not el.text:
            continue
        u = urlsplit(el.text.strip())
        m = TITLE_URL.match(u.path)
        if (u.scheme, u.netloc) == (origin.scheme, origin.netloc) and m and m.group(1) not in ids:
            ids.append(m.group(1))
    return ids


def page_title(html: str) -> str:
    m = TITLE_TAG.search(html or "")
    if not m:
        return ""
    text = unescape(m.group(1)).strip()
    return nfc(text[: -len(SUFFIX)] if text.endswith(SUFFIX) else text.split(" · ")[0])


def build(site, intake_dir, fetch, candidates_path=None) -> dict:
    site = site.rstrip("/")
    packets = read_packets(intake_dir)
    by_title = {}
    for pk in packets:
        by_title.setdefault(nfc(pk["title"]), []).append(pk)
    audience = _audiences(candidates_path)
    titles, unmatched = [], []
    for edition_id in title_urls(site, fetch(f"{site}/sitemap.xml")):
        try:
            name = page_title(fetch(f"{site}/en/titles/{edition_id}/"))
        except OSError:
            name = ""
        hits = by_title.get(name, []) if name else []
        if len(hits) != 1:  # unknown or ambiguous: report, never guess
            unmatched.append({"edition_id": edition_id, "page_title": name})
            continue
        pk = hits[0]
        titles.append({"edition_id": edition_id, "slug": pk["slug"], "title": pk["title"], "author": pk["author"],
                       "language": pk["language"], "packet": pk["packet"],
                       "audience": audience.get(pk["slug"]) or audience.get(pk["work_slug"]) or "unrated",
                       "ai_translation": pk["ai_translation"]})
    titles.sort(key=lambda t: t["slug"])
    unmatched.sort(key=lambda t: t["edition_id"])
    return {"schema": SCHEMA, "site": site,
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "titles": titles, "unmatched": unmatched}


def make_fetch(site: str):
    """GET only URLs on the site's own origin."""
    origin = urlsplit(site)

    def check(url: str):
        u = urlsplit(url)
        if (u.scheme, u.netloc) != (origin.scheme, origin.netloc):
            raise ValueError(f"refusing to fetch off-origin URL {url}")

    class SameOrigin(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            check(newurl)  # a redirect must stay on the site's origin
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    opener = urllib.request.build_opener(SameOrigin)

    def fetch(url: str) -> str:
        check(url)
        req = urllib.request.Request(url, headers={"User-Agent": "earnalism-social-kit/1"})
        with opener.open(req, timeout=20) as r:
            return r.read().decode("utf-8")
    return fetch
