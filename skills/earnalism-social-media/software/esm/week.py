"""Weekly batch of draft posts: rotation, exact quotes, tagged links, quote cards, plan.md.

Threads note: eav.social.SOURCES has no "threads" (adding one is a Backend-lane change), so Threads
links carry utm_source=instagram and are told apart by utm_content "threads-<kind>-<nn>".
"""
import copy as _copy
import json
import re
import unicodedata
from datetime import date
from pathlib import Path

from eav import site as public_site
from eav.social import campaign_url, quote_card, verify_quote

from . import FONTS, catalogue as packets, copy

SCHEMA = "earnalism.social_week.v1"
WEEK = re.compile(r"^(\d{4})-W(\d{2})$")
PLATFORMS = ("facebook", "instagram", "threads", "whatsapp", "x")
# Threads is not in eav.social.SOURCES; it is attributed to its parent platform and told apart by
# utm_content ("threads-...").
SOURCE = {"facebook": "facebook", "instagram": "instagram", "threads": "instagram", "whatsapp": "whatsapp", "x": "x"}
DAYS = {"facebook": range(7), "x": range(7), "threads": range(7), "instagram": (0, 2, 4, 6), "whatsapp": (1, 3, 5)}
CARD_PLATFORMS = ("facebook", "instagram")
QUOTE_MIN, QUOTE_MAX = 40, 220
X_QUOTE_MAX = 140
CHILD_ANGLE = re.compile(r"child|kid|classroom|school|শিশু|ছেলেমেয়ে|ক্লাস|স্কুল", re.I)
ADULT = ("teen-adult", "unrated")
TERMINATED = re.compile(r".+?[।.!?]+[\"”’)\]]*(?=\s|$)", re.S)


def week_days(week: str) -> list:
    m = WEEK.match(week or "")
    if not m:
        raise ValueError("week must look like 2026-W49")
    try:
        monday = date.fromisocalendar(int(m.group(1)), int(m.group(2)), 1)
    except ValueError as e:
        raise ValueError(f"not an ISO week: {week}") from e
    return [date.fromisocalendar(int(m.group(1)), int(m.group(2)), d).isoformat() for d in range(1, 8)]


def _norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def _sentences(text: str) -> list:
    text = _norm(text)
    out, pos = [], 0
    for m in TERMINATED.finditer(text):
        out.append(m.group(0).strip())
        pos = m.end()
    rest = text[pos:].strip()
    return out + ([rest] if rest else [])


def quote_candidates(units: list, limit: int = 3, adult: bool = False) -> list:
    """Whole sentences or paragraphs, 40-220 chars; prefer 80-180 chars, then earliest; all verified."""
    cands, seen = [], set()
    for ui, unit in enumerate(units):
        for pi, para in enumerate(unit.get("paragraphs", [])):
            if para.get("kind") != "paragraph":
                continue
            whole = _norm(para["text"])
            for si, s in enumerate([whole] + _sentences(para["text"])):
                if s in seen or not QUOTE_MIN <= len(s) <= QUOTE_MAX:
                    continue
                seen.add(s)
                cands.append(((0 if 80 <= len(s) <= 180 else 1, ui, pi, si), s))
    chosen = []
    for _, s in sorted(cands):
        if s.count("“") != s.count("”") or (adult and CHILD_ANGLE.search(s)):
            continue
        if any(s in c or c in s for c in chosen):
            continue
        try:
            chosen.append(verify_quote(s, units))
        except ValueError:
            continue
        if len(chosen) == limit:
            break
    return chosen


def _choose(catalogue_doc, ledger, per_week, titles):
    by_slug = {t["slug"]: t for t in catalogue_doc["titles"]}
    if titles:
        missing = [s for s in titles if s not in by_slug]
        if missing:
            raise ValueError(f"not in the catalogue: {', '.join(missing)}")
        return [by_slug[s] for s in titles]
    featured = (ledger or {}).get("featured", {})
    order = sorted(by_slug.values(), key=lambda t: (featured.get(t["slug"], ""), t["slug"]))
    return order[:per_week]


def build(catalogue, week, ledger, out_dir, *, per_week=3, site=None, render_cards=True, titles=None,
          quotes=None, replace=False, contract=None) -> dict:
    days = week_days(week)
    existing = Path(out_dir)
    if (existing / "approval.json").exists():
        raise ValueError(f"{existing} holds an approval.json: an approved batch is never rewritten")
    if (existing / "posts.json").exists() and not replace:
        raise ValueError(f"{existing} already has posts.json; pass --replace to rebuild an unapproved batch")
    ledger = _copy.deepcopy(ledger) if ledger else {}
    ledger.setdefault("featured", {})
    chosen = _choose(catalogue, ledger, per_week, titles)
    if not chosen:
        raise ValueError("the catalogue has no titles to feature")
    for t in chosen:
        if t["language"] not in copy.SUPPORTED:
            raise ValueError(f"{t['slug']}: unsupported language {t['language']!r}; the kit writes bn and en only")
    public = public_site.is_public(contract)   # the public-site switch (owner, 12 Dec 2026)
    site = site or catalogue["site"]
    if public:
        campaign_url(site, "0" * 8 + "-0000-0000-0000-" + "0" * 12, "check", "x", "check")  # validates site early
    out = Path(out_dir)
    curated = quotes or {}
    quotes = {}
    for t in chosen:
        units = packets.load_units(t["packet"])
        if curated.get(t["slug"]):
            try:  # curated exact-word quotes replace the auto-picked ones, in the given order
                quotes[t["slug"]] = [verify_quote(q, units) for q in curated[t["slug"]]]
            except ValueError as e:
                raise ValueError(f"curated quote for {t['slug']} is not the book's exact words: {e}") from e
        else:
            quotes[t["slug"]] = quote_candidates(units, adult=t["audience"] in ADULT)

    slots = sorted((d, PLATFORMS.index(p), p) for p in PLATFORMS for d in DAYS[p])
    posts, cards = [], {}
    for n, (d, _, platform) in enumerate(slots, 1):
        t = chosen[d % len(chosen)]
        qs = quotes[t["slug"]]
        qi = (d // len(chosen)) % len(qs) if qs else None
        kind = "quote" if qs and (platform == "instagram" or d % 2 == 0) else "intro"
        tags = copy.hashtags(t, platform, seed=n, contract=contract)
        pid = f"{week}-{n:02d}"

        def make(kind):
            quote = qs[qi] if kind == "quote" else None
            content = f"{'threads-' if platform == 'threads' else ''}{kind}-{n:02d}"
            link = campaign_url(site, t["edition_id"], t["slug"], SOURCE[platform], content) if public else None
            text, reply = copy.render(platform, kind, t, quote, link, tags)
            for field, value in (("copy", text), ("reply", reply)):
                public_site.guard(value or "", f"{pid} {platform} {field}", contract)
            return quote, link, text, reply
        quote, link, text, reply = make(kind)
        if platform == "x" and kind == "quote" and (len(quote) > X_QUOTE_MAX or len(text) > copy.X_LIMIT):
            kind = "intro"
            quote, link, text, reply = make(kind)  # the link's utm_content follows the kind actually used
        card = None
        if kind == "quote" and platform in CARD_PLATFORMS:
            card = f"cards/{t['slug']}-{qi + 1}.png"
            cards[card] = (t, quote)
        posts.append({"id": pid, "day": days[d], "platform": platform, "slug": t["slug"], "kind": kind,
                      "copy": text, "link": link, "reply": reply, "quote": quote, "hashtags": tags,
                      "keywords": copy.keywords(t), "alt_text": copy.alt_text(t, quote) if card else None,
                      "card": card, "audience_note": "adult readers" if t["audience"] in ADULT else None,
                      "status": "draft"})
    out.mkdir(parents=True, exist_ok=True)
    if render_cards:
        for rel, (t, quote) in sorted(cards.items()):
            lang = t["language"]
            quote_card(quote, attribution=copy.attribution(t), footer=public_site.footer(contract), font_path=FONTS[lang],
                       footer_font_path=FONTS["en"], out=out / rel, marks=(lang == "en"))
    doc = {"schema": SCHEMA, "week": week, "titles": [t["slug"] for t in chosen], "posts": posts}
    (out / "posts.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "plan.md").write_text(plan_md(doc, chosen), encoding="utf-8")
    for t in chosen:
        ledger["featured"][t["slug"]] = week
    return ledger


def plan_md(doc: dict, chosen: list) -> str:
    lines = [f"# Social plan {doc['week']}", "", "**Drafts only — nothing is posted until the owner approves.**", "",
             "Featured: " + ", ".join(f"{t['title']} ({t['slug']})" for t in chosen), "",
             "| Day | Platform | Post | Title | Kind |", "|---|---|---|---|---|"]
    for p in doc["posts"]:
        lines.append(f"| {p['day']} | {p['platform']} | {p['id']} | {p['slug']} | {p['kind']} |")
    for p in doc["posts"]:
        lines += ["", f"## {p['id']} — {p['day']} {p['platform']} ({p['slug']})", "", "```", p["copy"], "```"]
        if p["reply"]:
            lines += ["", "Reply with the link:", "", "```", p["reply"], "```"]
        lines += ["", f"Link: {p['link']}"]
        if p["card"]:
            lines.append(f"Card: {p['card']}")
        if p["audience_note"]:
            lines.append(f"Audience: {p['audience_note']}")
        lines.append("Search keywords (unverified): " + ", ".join(k["phrase"] for k in p["keywords"]))
    return "\n".join(lines) + "\n"
