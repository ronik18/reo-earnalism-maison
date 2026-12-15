"""Copy templates. Nothing here states a count, price, review, result or urgency."""
import re

from eav import site

SUPPORTED = ("bn", "en")
BRAND_TAGS = ["#earnalism", "#learnalism", "#theearnalism"]
AUTHOR_EN = {"রবীন্দ্রনাথ ঠাকুর": "Rabindranath Tagore"}
AI_LABEL = "AI translation"
CTA = {"bn": "বিনামূল্যে পড়ুন", "en": "Read free"}
BIO = {"bn": "লিংক বায়োতে", "en": "link in bio"}
X_LIMIT = 270  # weighted limit is 280; the reply carries the link


def display_author(author: str, lang: str) -> str:
    return AUTHOR_EN.get(author, author) if lang == "en" else author


def _possessive_bn(name: str) -> str:
    return name + ("ের" if name and "ক" <= name[-1] <= "হ" else "-এর")


def label(t: dict) -> str:
    """Title as shown in a post; AI translations always carry their label."""
    return f"{t['title']} ({AI_LABEL})" if t.get("ai_translation") else t["title"]


def _author_cluster(t: dict):
    author = t.get("author", "")
    if "রবীন্দ্রনাথ" in author or "Tagore" in author:
        return "author_tagore"
    if "Wilde" in author:
        return "author_wilde"
    return None


def hashtags(t: dict, platform: str = "instagram", seed: int = 0, contract=None) -> list:
    """Per-platform brand tags plus a rotating slice of the hashtag bank (esm/hashtags.py).
    WhatsApp copy carries no tags; its field keeps the Instagram set for reference. While
    contracts/public-site.json hides the website, its hidden tags (#theearnalism) are dropped."""
    from esm import hashtags as bank
    author = _author_cluster(t)
    picked = bank.select(bank.profile_for(t), "instagram" if platform == "whatsapp" else platform, seed, author)
    if author is None:  # a title by another author never carries Tagore or Wilde tags
        picked = [x for x in picked if x not in bank.BANK["author_tagore"] + bank.BANK["author_wilde"]]
    kept = site.tags(picked, contract)
    if "#theearnalism" in picked and "#theearnalism" not in kept and "#earnalism" not in kept:
        # Hidden site: Instagram and X carry #theearnalism as their only brand tag; #earnalism takes its place
        # so the post keeps one brand tag and the platform's total stays the same.
        kept.insert(picked.index("#theearnalism"), "#earnalism")
    return kept


def keywords(t: dict) -> list:
    lang, title = t["language"], t["title"]
    author = display_author(t["author"], lang)
    if lang == "bn":
        phrases = [f"{AUTHOR_EN[t['author']].lower()} golpo" if t["author"] in AUTHOR_EN else f"{t['author']} গল্প",
                   f"{title} golpo", f"{title} {t['author']}", "bengali short story", "bangla golpo online"]
    else:
        phrases = [f"{title} {author}".lower(), f"{title} read online free".lower(), f"{title} full text".lower()]
        phrases.append("bengali short story in english" if t.get("ai_translation") else "classic short story")
    seen, out = set(), []
    for p in phrases:
        if p not in seen:
            seen.add(p)
            out.append({"phrase": p, "verified": False})
    return out[:5]


def frame(t: dict) -> str:
    """Neutral factual one-liner for posts without a quote."""
    lang = t["language"]
    if lang == "bn":
        return f"{_possessive_bn(t['author'])} «{label(t)}» — সম্পূর্ণ গল্প"
    return f"{label(t)} by {display_author(t['author'], lang)}: the full story"


def attribution(t: dict) -> str:
    return f"— {display_author(t['author'], t['language'])}, {label(t)}"


def alt_text(t: dict, quote: str) -> str:
    return (f"Quote card: “{quote}” {attribution(t)}" if t["language"] == "en"
            else f"উদ্ধৃতি-কার্ড: «{quote}» {attribution(t)}")


def render(platform: str, kind: str, t: dict, quote, link: str, tags: list) -> tuple:
    """(copy, reply) for one draft. kind is 'quote' (exact words) or 'intro' (factual frame). With no link (the
    public-site switch hides the website) the post carries no call to read on the site and no reply."""
    lang, cta = t["language"], CTA[t["language"]]
    body = f"“{quote}”\n{attribution(t)}" if kind == "quote" else frame(t)
    tagline = " ".join(tags)
    if not link:
        return (body if platform == "whatsapp" else f"{body}\n\n{tagline}"), None
    if platform in ("x", "threads"):
        return f"{body}\n\n{tagline}", f"{cta}: {link}"
    if platform == "instagram":
        return f"{body}\n\n{cta} — {BIO[lang]}\n\n{tagline}", None
    if platform == "whatsapp":
        return f"{body}\n\n{cta}: {link}", None
    return f"{body}\n\n{cta}: {link}\n\n{tagline}", None  # facebook
