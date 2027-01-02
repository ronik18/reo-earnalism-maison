"""Per-page title, description and sharing tags, plus /sitemap.xml, /robots.txt, /favicon.ico and /site.webmanifest.

Every absolute URL starts from settings.PUBLIC_BASE_URL (https://theearnalism.com in production).
Sharing tags are left off private pages: account pages, token links and draft editions.
"""
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.http import require_safe

SITE_NAME = "Earnalism"
SITE_DESCRIPTION = "Read Bengali and English classics, listen as they are told aloud, and learn through short video series on Earnalism."
OG_LOCALES = {"en": "en_US", "bn": "bn_IN"}
# The interface is English; /bn/ paths redirect to /en/ (web.middleware), so English is the one served locale.
SERVED_LOCALES = ("en",)

# Owner-approved brand assets (task W6): title pages share their cover; every other public page shares this card.
SHARE_CARD = "maison/share/earnalism-share-1200x630.jpg"
SHARE_CARD_ALT = ("The Earnalism logo and the line “Carry a world of stories.” beside an illustration of "
                  "a woman writing by lamplight on a veranda as monsoon rain falls over a river")
FAVICON = "maison/icons/favicon.ico"
MANIFEST = "maison/icons/site.webmanifest"
SVG_SIZE = 480  # the badge emblem is drawn on a 480-unit square

# Pages with no sharing tags: signed-in, staff and token pages. The public badge page is not listed: it carries
# sharing tags (its emblem is the share image) but stays noindex like every page that does not set allow_index.
PRIVATE_ROUTES = {
    "vault", "personal-list", "downloads", "settings", "checkout",
    "badge-issue", "badge-withdraw", "classroom", "password-reset-confirm", "verify-email",
    "welcome", "independent-account", "sign-out", "verify-landing", "reset-landing", "email-link-landing",
}

# Public pages that ask to be indexed besides those whose views set allow_index (home, explore, learn, titles).
# Readers, lessons, players, search, the Pass (its offer depends on the visitor's region) and every
# signed-in or token page stay noindex.
INDEXABLE_ROUTES = {"track", "series", "series-detail", "collection", "privacy", "terms", "contact", "refunds"}
# The brand profiles linked from the site footer (Organization.sameAs).
SAME_AS = (
    "https://www.facebook.com/theearnalism/", "https://www.instagram.com/theearnalism/",
    "https://www.linkedin.com/company/theearnalism/", "https://www.threads.com/@theearnalism",
    "https://www.youtube.com/@theearnalism", "https://x.com/theearnalism",
)
LOGO = "maison/icons/icon-512.png"
# How to reach the business, as /en/contact/ prints it (web.legal.OPERATOR_ADDRESS), with the state that Kolkata is in. The site gives no telephone number.
EMAIL = "sales@reoenterprise.org"
POSTAL_ADDRESS = {"@type": "PostalAddress", "streetAddress": "73, Nandan Nagar, Belghoria", "addressLocality": "Kolkata",
                  "addressRegion": "West Bengal", "postalCode": "700083", "addressCountry": "IN"}

# url name -> (page title, description). Title pages, readers, series and collections are built from data below.
PAGES = {
    "explore": ("Explore the library", "Browse every Bengali and English edition on Earnalism: classic stories to read, hear and learn from."),
    "search": ("Search", "Search Earnalism editions by title, author, topic or format."),
    "learn": ("Learn", "Short Earnalism learning tracks with lessons, notes and quick checks, one idea at a time."),
    "interview": ("Interview practice", "Practise software engineering interview questions on Earnalism, one track at a time."),
    "series": ("Series", "Follow an Earnalism series episode by episode, at your own pace."),
    "pass": ("Reading pass", "What an Earnalism reading pass includes and how free access works."),
    "privacy": ("Privacy notice", "How Earnalism collects, uses and protects your information."),
    "terms": ("Terms of service", "The terms for using Earnalism and the editions in its library."),
    "contact": ("Contact", "How to reach the Earnalism team for help, rights questions or feedback."),
    "sign-in": ("Sign in", "Sign in to Earnalism to keep your place, highlights and notes on every device."),
    "sign-up": ("Create your free account", "Create a free Earnalism account to keep your place, save highlights and read on any device."),
    "email-link": ("Email sign-in link", "Get a one-time sign-in link for your Earnalism account by email."),
    "password-reset": ("Reset your password", "Reset the password for your Earnalism account."),
    "guardian-guidance": ("Children and guardian permissions", "How a parent or guardian can set up and look after a young reader's Earnalism account."),
    "offline-shell": ("Offline", "This Earnalism page needs a connection; your downloaded editions stay available."),
}


def absolute(url):
    """An absolute URL on the public origin; URLs already on another origin (static CDN, covers) stay as they are."""
    if not url:
        return ""
    if url.startswith(("https://", "http://")):
        return url
    return (settings.PUBLIC_BASE_URL or "").rstrip("/") + url


def canonical_path(request, edition=None):
    """One address per page: English locale, the edition's UUID (never its slug) and canonical UUID spelling.

    The sitemap lists titles by the same reverse(), so a slug, upper-case or unhyphenated UUID URL
    (the podcast feed links slugs) points at the sitemap URL.
    """
    from django.urls import NoReverseMatch
    match = getattr(request, "resolver_match", None)
    if not getattr(match, "url_name", None) or not isinstance(getattr(match, "kwargs", None), dict):
        return request.path
    kwargs = {key: str(value) for key, value in match.kwargs.items()}
    if "locale" in kwargs:
        kwargs["locale"] = "en"
    if edition and edition.get("edition_id"):
        if "identifier" in kwargs:
            kwargs["identifier"] = edition["edition_id"]
        if "edition_id" in kwargs:
            kwargs["edition_id"] = edition["edition_id"]
    try:
        namespace = getattr(match, "namespace", "")
        return reverse(f"{namespace}:{match.url_name}" if namespace else match.url_name, kwargs=kwargs)
    except NoReverseMatch:
        return request.path


def _shorten(text, limit=300):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 1].rsplit(" ", 1)[0] + "…"


def reader_description(edition, creators=None):
    """'<title> by <author> — <edition description>': the edition's own blurb, never the reading text,
    so the description gives away nothing past the public preview."""
    title = edition["title"]
    names = ", ".join(str(name) for name in (creators or []) if str(name).strip())
    head = f"{title} by {names}" if names else title
    blurb = " ".join(str(edition.get("description") or "").split())
    return f"{head} — {blurb}" if blurb else f"{head}, an edition on Earnalism."


def _public_cover(edition):
    """The published front cover only; staff draft covers never go into sharing tags."""
    cover = edition.get("cover") if isinstance(edition, dict) else None
    if not cover or not edition.get("published_at") or "/api/v1/staff/" in cover.get("url", ""):
        return None
    return cover


def page_meta(request, ctx, template=""):
    """Title, description, canonical and Open Graph values for base.html."""
    match = getattr(request, "resolver_match", None)
    route = match.url_name if match else None
    if route == "search" and request.path.endswith("/explore/"):
        route = "explore"
    edition = ctx.get("edition") if isinstance(ctx.get("edition"), dict) and ctx["edition"].get("title") else None
    status_page = template == "web/status.html"
    title, description = PAGES.get(route, (None, None))
    og_type, locale, cover = "website", "en", None
    if status_page:
        from .i18n import text
        title, description = text(ctx.get("error_key") or "error", "en").split(".")[0], None
    elif route == "title" and edition:
        title, description, og_type = edition["title"], edition.get("description") or f"{edition['title']}, an edition on Earnalism.", "book"
    elif route in ("reader", "reader-start") and edition:
        unit_title = ((ctx.get("document") or {}).get("unit") or {}).get("title") or ""
        title = f"{unit_title} · {edition['title']}" if unit_title and unit_title != edition["title"] else f"Read {edition['title']}"
        description = reader_description(edition, ctx.get("creators"))
    elif route in ("player", "player-unit", "audio-preview", "play-preview", "video", "play", "play-unit") and edition:
        verb = "Watch" if route == "video" else "Play" if route in ("play", "play-unit") else "Listen to"
        title, description = f"{verb} {edition['title']}", f"{verb} {edition['title']} on Earnalism."
    elif route in ("series-detail", "collection") and isinstance(ctx.get("collection"), dict):
        title = ctx["collection"].get("title") or "Collection"
        description = ctx["collection"].get("description") or f"{title} on Earnalism."
    elif route in ("track", "lesson", "question"):
        item = ctx.get("lesson" if route == "lesson" else "track")
        name = item.get("title") if isinstance(item, dict) else None
        title = (f"Question · {name}" if route == "question" else name) if name else "Learn"
        description = (item.get("description") if isinstance(item, dict) else None) or f"{title} on Earnalism."
    elif route == "badge" and isinstance(ctx.get("badge"), dict):
        from .i18n import text
        badge = ctx["badge"]
        title = f"{text('badge')}: {badge['track_title']}"
        description = f"{badge['display_name']} completed every lesson of {badge['track_title']} on Earnalism."
    elif ctx.get("legal_title"):
        title = ctx["legal_title"]
    if edition and not status_page:
        locale, cover = edition.get("locale") or "en", _public_cover(edition)
    full_title = "Earnalism · Read, listen and learn" if route == "home" and not status_page else (f"{title} · {SITE_NAME}" if title else SITE_NAME)
    private = (status_page or route in PRIVATE_ROUTES or bool(edition and not edition.get("published_at"))
               or not settings.PUBLIC_BASE_URL)
    canonical = absolute(canonical_path(request, edition))
    image = absolute(cover["url"]) if cover else absolute(static(SHARE_CARD))
    image_alt, image_size, card = (cover.get("alt") if cover else SHARE_CARD_ALT), (
        (cover.get("width"), cover.get("height")) if cover else (1200, 630)), "summary_large_image"
    if route == "badge" and not status_page and isinstance(ctx.get("badge"), dict):
        # The share image is the badge's own emblem, a square SVG served beside the page.
        badge = ctx["badge"]
        image = absolute(reverse("web:badge-svg", args=["en", badge["badge_id"]]))
        image_alt, image_size, card = title, (SVG_SIZE, SVG_SIZE), "summary"
    index = (not private and not settings.LOCAL and route in INDEXABLE_ROUTES and not request.GET
             and (route not in ("track", "series-detail", "collection") or bool(title))
             and (route != "series" or bool(ctx.get("collections"))))
    description = _shorten(description or SITE_DESCRIPTION)
    structured = [] if private else structured_data(route, ctx, canonical, title or SITE_NAME, description,
                                                     edition, cover)
    return {
        "title": full_title, "description": description, "share": not private, "index": index,
        "jsonld": _json_ld(structured),
        "canonical": canonical, "type": og_type, "locale": OG_LOCALES.get(locale, "en_US"),
        "image": image, "image_alt": image_alt,
        "image_width": image_size[0], "image_height": image_size[1],
        "card": card,
        "alternates": _alternates(route, ctx, canonical, None if status_page else edition),
    }


def _alternates(route, ctx, canonical, edition):
    """hreflang links. Pages speak the one served locale, except a book with a live translation: there each title
    page names both editions by the language of the story, with the original as x-default."""
    other = ctx.get("other_tongue") if route == "title" and edition else None  # the title page has looked it up
    own = (edition or {}).get("locale")
    if not (other and own and other.get("locale") and other["locale"] != own):
        return [{"hreflang": code, "href": canonical} for code in SERVED_LOCALES] + [{"hreflang": "x-default", "href": canonical}]
    href = absolute(reverse("web:title", args=["en", other["edition_id"]]))
    translated = (other.get("translation_mark") or {}).get("kind") == "translation"
    return [{"hreflang": own, "href": canonical}, {"hreflang": other["locale"], "href": href},
            {"hreflang": "x-default", "href": canonical if translated else href}]


def _organization():
    return {"@type": "Organization", "@id": absolute("/#organization"), "name": SITE_NAME,
            "url": absolute("/en/"), "logo": absolute(static(LOGO)), "sameAs": list(SAME_AS), "email": EMAIL, "address": POSTAL_ADDRESS,
            "parentOrganization": {"@type": "Organization", "name": "Reo Enterprise"},
            "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "email": EMAIL,
                             "url": absolute(reverse("web:contact", args=["en"]))}}


def _home_lists(ctx):
    """The books and the learning series the home page shows, in its order, as lists. Each says only what its card says."""
    from .i18n import text
    books, courses = [], []
    for card in ctx.get("home_shelf") or (ctx.get("cards") or [])[:8]:
        url = absolute(reverse("web:title", args=["en", card["edition_id"]]))
        book = {"@type": "Book", "@id": url + "#book", "name": card["title"], "url": url, "inLanguage": card["locale"]}
        if card.get("creators"):
            book["author"] = [{"@type": "Person", "name": str(name)} for name in card["creators"]]
        if card.get("cover"):
            book["image"] = absolute(card["cover"]["url"])
        books.append(book)
    for card in ctx.get("learn_cards") or []:
        count = text("tt_lesson") if card["lesson_count"] == 1 else text("tt_lessons").format(n=card["lesson_count"])
        courses.append({"@type": "Course", "name": card["title"], "url": absolute(card["url"]), "inLanguage": card["locale"],
                        "description": f"A free Earnalism reading guide, {count}.", "isAccessibleForFree": True,
                        "provider": {"@id": absolute("/#organization")}})
    return [{"@type": "ItemList", "@id": absolute("/en/#" + anchor), "name": name, "numberOfItems": len(items), "itemListElement": [
                {"@type": "ListItem", "position": position, "item": item} for position, item in enumerate(items, 1)]}
            for anchor, name, items in (("tt-shelf", "Books on the shelf", books), ("tt-learn", "Learning series", courses)) if items]


def _breadcrumbs(*crumbs):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": position, "name": name, "item": url}
        for position, (name, url) in enumerate(crumbs, 1)]}


def structured_data(route, ctx, canonical, title, description, edition=None, cover=None):
    """schema.org entities for public pages: the site, its publisher, its shelf and its courses on Home, a Book on each title page,
    a Course on each learning track and breadcrumbs on the pages below a hub. Facts come only from data the
    page already shows."""
    home = ("Earnalism", absolute(reverse("web:home", args=["en"])))
    if route == "home":
        search = absolute(reverse("web:search", args=["en"])) + "?q={search_term_string}"
        return [_organization(), {
            "@type": "WebSite", "@id": absolute("/#website"), "name": SITE_NAME, "url": home[1],
            "description": description, "inLanguage": ["en", "bn"], "publisher": {"@id": absolute("/#organization")},
            "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": search},
                                "query-input": "required name=search_term_string"}}, {
            "@type": "WebPage", "@id": home[1] + "#webpage", "url": home[1], "name": "Earnalism · Read, listen and learn",
            "description": description, "inLanguage": "en", "isPartOf": {"@id": absolute("/#website")},
            "about": {"@id": absolute("/#organization")}}, *_home_lists(ctx)]
    if route == "title" and edition:
        explore = ("Explore the library", absolute(reverse("web:explore", args=["en"])))
        book = {"@type": "Book", "@id": canonical + "#book", "name": edition["title"], "url": canonical,
                "description": description, "inLanguage": edition.get("locale") or "en",
                "publisher": _organization()}
        authors = [str(name).strip() for name in (ctx.get("creators") or []) if str(name).strip()]
        if authors:
            book["author"] = [{"@type": "Person", "name": name} for name in authors]
        if cover:
            book["image"] = absolute(cover["url"])
        if edition.get("published_at"):
            book["datePublished"] = str(edition["published_at"])[:10]
        return [book, _breadcrumbs(home, explore, (edition["title"], canonical))]
    if route == "track" and isinstance(ctx.get("track"), dict):
        track = ctx["track"]
        learn = ("Learn", absolute(reverse("web:learn", args=["en"])))
        course = {"@type": "Course", "name": title, "description": description, "url": canonical,
                  "inLanguage": track.get("locale") or "en", "provider": _organization()}
        if track.get("access") == "free":
            course["isAccessibleForFree"] = True
        return [course, _breadcrumbs(home, learn, (title, canonical))]
    if route in ("series-detail", "collection") and isinstance(ctx.get("collection"), dict):
        hub = (("Series", absolute(reverse("web:series", args=["en"]))) if route == "series-detail"
               else ("Explore the library", absolute(reverse("web:explore", args=["en"]))))
        return [_breadcrumbs(home, hub, (title, canonical))]
    if route in ("explore", "learn", "series"):
        return [_breadcrumbs(home, (title, canonical))]
    return []


def _json_ld(entities):
    """One JSON-LD graph, escaped so that no value can close the script element."""
    if not entities:
        return ""
    data = {"@context": "https://schema.org", "@graph": entities}
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


@require_safe
def favicon(request):
    # The release-specific static URL changes with each static release, so this is a temporary redirect.
    return HttpResponseRedirect(static(FAVICON))


@require_safe
def webmanifest(request):
    """The install manifest, from the site's own origin: the security policy takes no other, and the start page must
    share the manifest's origin. Its icons stay with the other static files, wherever those are served from."""
    manifest = json.loads((Path(settings.BASE_DIR) / "static" / MANIFEST).read_text(encoding="utf-8"))
    for icon in manifest["icons"]:
        icon["src"] = static("maison/icons/" + icon["src"])
    return HttpResponse(json.dumps(manifest), content_type="application/manifest+json")


def _sitemap_territory(request):
    from .views import trusted_territory
    territory = trusted_territory(request)
    allowed = settings.MAISON_PUBLICATION_TERRITORIES
    # A title is published only once it is cleared in every active region, so any active region lists the same titles.
    return territory if territory in allowed else allowed[0]


def sitemap_entries(request):
    from library.catalog_query import catalog_queryset
    titles = []
    for edition in catalog_queryset(None, _sitemap_territory(request)).order_by("id")[:49000]:
        revision = edition.live_revision
        if not revision.published_at:
            continue
        titles.append((absolute(reverse("web:title", args=["en", edition.id])), revision.updated_at or revision.published_at))
    latest = max((stamp for _, stamp in titles), default=None)
    hubs = [(absolute(reverse(name, args=["en"])), latest) for name in ("web:home", "web:explore")]
    hubs.append((absolute(reverse("web:learn", args=["en"])), None))
    return hubs + titles + _learning_and_series_entries(titles) + [
        (absolute(reverse(name, args=["en"])), None) for name in ("web:contact", "web:privacy", "web:terms", "web:refunds")]


def _learning_and_series_entries(titles):
    """Published tracks (for a live title, or none) and published series and collections."""
    from learning.models import Track
    from library.models import CatalogCollection
    live = {loc.rstrip("/").rsplit("/", 1)[-1] for loc, _ in titles}
    entries = []
    for track in Track.objects.filter(published=True).exclude(access="deny").order_by("id")[:5000]:
        if track.edition_id and str(track.edition_id) not in live:
            continue
        entries.append((absolute(reverse("web:track", args=["en", track.id])), None))
    collections = list(CatalogCollection.objects.filter(published=True).order_by("id")[:5000])
    if any(row.kind == "series" for row in collections):
        entries.append((absolute(reverse("web:series", args=["en"])), None))
    for row in collections:
        if row.kind == "series" and row.slug:
            entries.append((absolute(reverse("web:series-detail", args=["en", row.slug])), None))
        elif row.kind != "series":
            entries.append((absolute(reverse("web:collection", args=["en", row.id])), None))
    return entries


@require_safe
def sitemap(request):
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    urlset = ET.Element("urlset", {"xmlns": ns})
    for loc, lastmod in sitemap_entries(request):
        url = ET.SubElement(urlset, "url")
        ET.SubElement(url, "loc").text = loc
        if lastmod:
            ET.SubElement(url, "lastmod").text = lastmod.date().isoformat()
    body = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(urlset, encoding="utf-8")
    response = HttpResponse(body, content_type="application/xml; charset=utf-8")
    response["Cache-Control"] = "public,max-age=0,must-revalidate"  # same as the podcast feed
    return response


@require_safe
def robots(request):
    lines = [
        "User-agent: *",
        # The owner's choice, 2 January 2027: show this content in search, do not train AI models on it (contentsignals.org).
        "Content-Signal: search=yes, ai-train=no",
        "Allow: /",
        # Share previews fetch covers from the content API, so only that part of /api/ stays open.
        "Allow: /api/v1/content/covers/",
        "Disallow: /api/",
        "Disallow: /admin/",
        "Disallow: /en/staff/",
        # Staff pages answer on any locale segment; the reader and lessons say noindex on the page itself.
        "Disallow: /*/staff/",
        "",
        "Sitemap: " + absolute(reverse("web:sitemap")),
        "",
    ]
    response = HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")
    response["Cache-Control"] = "public,max-age=0,must-revalidate"
    return response
