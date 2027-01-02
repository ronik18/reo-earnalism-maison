"""What the site offers AI agents: /llms.txt, the home page as Markdown, and three read-only tools over the published
library, served at /mcp (Model Context Protocol) and registered in the browser by /webmcp.js (WebMCP).

Everything here is what a signed-out visitor in the same country already sees. Nothing tells of a member, a draft or a
paid text, and nothing is written but the rate counter that catalogue search already uses. How to check it on
the live site: docs/AGENT_READINESS.md.
"""
import json
import re
import uuid
from functools import cache
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import AnonymousUser
from django.http import HttpResponse, JsonResponse
from django.urls import reverse
from django.utils.cache import patch_vary_headers
from django.utils.html import strip_tags
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_safe

from core.api import DomainError, json_endpoint
from . import mcp_protocol, seo
from .i18n import text
from .mcp_protocol import Server, Tool, ToolError
from .social import social_links

MAX_BODY = 16384
SEARCH_LIMIT = 50
RELEASE_TEXT_SECONDS = 3600  # how long a browser may keep the script and the cards
SHELF_LIMIT = 500  # catalog_cards_bounded takes no more
FORMATS = {"reader": "read", "audio": "listen", "video": "watch"}
LANGUAGES = {"bn": "Bengali", "en": "English"}
# RFC 8288 links from the home page to what an agent can read instead of it.
LINK = ", ".join((
    '</llms.txt>; rel="describedby"; type="text/plain"',
    '</en/>; rel="alternate"; type="text/markdown"',
    '</.well-known/mcp/server-card.json>; rel="service-desc"; type="application/json"',
))


# What the site shows a visitor, as data.

def _address(name, *args):
    return seo.absolute(reverse(f"web:{name}", args=["en", *args]))


def _translation(mark):
    """What the label on a translated edition says (templates/web/tt/includes/mark_text.html), or None."""
    if mark.get("kind") != "translation":
        return None
    return text("translated_by").format(name=mark["credit"]) if mark["method"] == "ai_edited" and mark["credit"] else text("ai_translation")


def _book(card):
    return {"id": card["edition_id"], "title": card["title"], "authors": [str(name) for name in card["creators"] or []],
            "language": card["locale"], "translation": _translation(card.get("translation_mark") or {}),
            "formats": [FORMATS[name] for name in card["formats"] if name in FORMATS],
            "access": card["access_label"], "url": _address("title", card["edition_id"])}


def books(territory, *, query="", language=None, format="", limit=SHELF_LIMIT):
    from library.catalog_query import catalog_cards_bounded
    from library.services import translation_marks
    return [_book(card) for card in translation_marks(catalog_cards_bounded(language, territory, query, format=format, limit=limit), territory=territory)]


def learning_series(territory):
    """The learning series of the home page's shelf, all of them: published, free and with lessons. Interview tracks,
    locked tracks and empty ones are left out, as they are there (web.views._learn_cards)."""
    from learning.services import list_tracks
    visitor = AnonymousUser()
    visitor.request_territory = territory
    return [{"id": row["track_id"], "title": row["title"], "description": row["description"], "language": row["locale"],
             "lessons": row["lesson_count"], "access": row["access"], "url": _address("track", row["track_id"])}
            for row in list_tracks(visitor) if row["kind"] == "learning" and row["access"] == "free" and row["lesson_count"]]


# The tools.

def _search_books(territory, query="", language=None, format="", limit=20):
    if "\0" in query:
        raise ToolError("The query holds a character that no text has.")
    limit = int(limit)  # JSON Schema counts 20.0 as an integer
    try:
        found = books(territory, query=query, language=language, format={said: name for name, said in FORMATS.items()}.get(format, ""), limit=limit + 1)
    except DomainError as error:
        raise ToolError(error.message) from None
    return {"books": found[:limit], "more": len(found) > limit}


def _get_book(territory, id):
    from library.models import Edition
    from library.services import catalog_cards_for, translation_marks
    from .views import _with_reading_details
    try:
        edition = Edition.objects.select_related("live_revision").filter(pk=uuid.UUID(id)).first()
    except ValueError:
        edition = None
    card = catalog_cards_for([edition], territory=territory)[edition.pk] if edition else None
    if not card:
        raise ToolError("No published book has this id. Take an id from search_books.")
    card = _with_reading_details(translation_marks([card], territory=territory))[0]
    published = edition.live_revision.published_at
    return {**_book(card), "description": card["summary"], "reading_minutes": card["minutes"],
            "published_on": published.date().isoformat() if published else None}


def _list_learning_series(territory):
    return {"series": learning_series(territory)}


_TEXT, _FLAG, _LINK = {"type": "string"}, {"type": "boolean"}, {"type": "string", "format": "uri"}
_LANGUAGE = {"type": "string", "enum": list(LANGUAGES), "description": "bn is Bengali, en is English."}


def _object(properties, required=None, **more):
    return {"type": "object", "properties": properties, "required": list(properties) if required is None else required,
            "additionalProperties": False, **more}


_BOOK = {"id": {"type": "string", "format": "uuid"}, "title": _TEXT, "authors": {"type": "array", "items": _TEXT}, "language": _LANGUAGE,
         "translation": {"type": ["string", "null"], "description": "How this edition was translated from another one here. null when it was not."},
         "formats": {"type": "array", "items": {"type": "string", "enum": list(FORMATS.values())}},
         "access": {"type": "string", "enum": ["free", "pass_required"],
                    "description": "free: at least one format is free. pass_required: every format needs an Earnalism Pass."},
         "url": _LINK}
TOOLS = (
    Tool("search_books", "Search the library",
         "Search Earnalism's published Bengali and English books by title, author or topic, or list them by title when no query is given. "
         "Returns each book's title, authors, language, formats, access and page address.",
         _object({"query": {"type": "string", "maxLength": 120, "description": "Words from a title, an author or a topic. Leave it out to list books by title."},
                  "language": _LANGUAGE,
                  "format": {"type": "string", "enum": list(FORMATS.values()), "description": "Only books that can be read, listened to or watched."},
                  "limit": {"type": "integer", "minimum": 1, "maximum": SEARCH_LIMIT, "default": 20,
                            "description": "How many books to return at most. The whole shelf is listed in /llms.txt."}}, required=[]),
         _object({"books": {"type": "array", "items": _object(_BOOK)},
                  "more": {**_FLAG, "description": "True when more books match than were returned."}}), _search_books),
    Tool("get_book", "Describe one book",
         "Get one published book's description, estimated reading time, publication date on Earnalism, formats and page address. "
         "It does not return the text of the book.",
         _object({"id": {"type": "string", "pattern": "^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$", "description": "A book's id from search_books."}}),
         _object({**_BOOK, "description": _TEXT, "reading_minutes": {"type": "integer", "minimum": 0},
                  "published_on": {"type": ["string", "null"], "description": "The day this edition was published on Earnalism, not when the work was written."}}), _get_book),
    Tool("list_learning_series", "List the learning series",
         "List Earnalism's free reading guides, which take a reader through a classic one lesson at a time.",
         _object({}), _object({"series": {"type": "array", "items": _object({
             "id": {"type": "string", "format": "uuid"}, "title": _TEXT, "description": _TEXT, "language": _LANGUAGE,
             "lessons": {"type": "integer", "minimum": 1}, "access": {"type": "string", "enum": ["free"]}, "url": _LINK})}}), _list_learning_series),
)
SERVER = Server("com.theearnalism/library", "Earnalism library", "1.0.0",
                "Read-only access to what Earnalism publishes: its Bengali and English books and its free learning series. "
                "Send readers to the url of a book or series to open it. A book usually opens with a free preview; finishing it "
                "needs a free account, or an Earnalism Pass where access says so. A series may ask for a free account. "
                "The tools do not return the text of a book, and nothing here can sign in, buy or change anything.", TOOLS)
CARD_SUMMARY = "Search Earnalism's published Bengali and English books and its free learning series."


# /mcp, its card and /webmcp.js.

@csrf_exempt  # it gets no cookie (CookielessBeaconMiddleware) and changes nothing, so there is no request to forge
@require_POST
@json_endpoint(methods=("POST",), auth=False)
def mcp(request):
    from core.rate_limits import limit_public_search
    from .views import trusted_territory
    origin = request.headers.get("Origin")
    if origin is not None and origin != settings.PUBLIC_BASE_URL.rstrip("/"):
        raise DomainError("origin_forbidden", "Browsers may call this address only from the site itself.", 403)
    if request.content_type != "application/json":
        raise DomainError("unsupported_media_type", "Send JSON.", 415)
    if len(request.body) > MAX_BODY:
        raise DomainError("payload_too_large", "The request exceeds 16 KiB.", 413)
    status, reply = mcp_protocol.answer(SERVER, request.body, request.headers, trusted_territory(request), lambda: limit_public_search(request))
    if reply is None:
        return HttpResponse(status=status)
    return JsonResponse(reply, status=status, json_dumps_params={"ensure_ascii": False})


def _card():
    """The server card of SEP-2127, the form in force (https://modelcontextprotocol.io/seps/2127-mcp-server-cards)."""
    return {"$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
            "name": SERVER.name, "title": SERVER.title, "version": SERVER.version, "description": CARD_SUMMARY,
            "websiteUrl": _address("home"),
            "remotes": [{"type": "streamable-http", "url": seo.absolute(reverse("web:mcp")), "supportedProtocolVersions": list(mcp_protocol.SUPPORTED)}]}


def _open_json(data, content_type):
    response = JsonResponse(data, content_type=content_type, json_dumps_params={"ensure_ascii": False, "indent": 2})
    # Public metadata, which a client in any browser may read: the headers the server card extension asks for.
    for name, value in (("Origin", "*"), ("Methods", "GET"), ("Headers", "Content-Type, If-None-Match")):
        response[f"Access-Control-Allow-{name}"] = value
    response["Access-Control-Expose-Headers"] = "ETag"
    return _kept(response)


def _kept(response):
    response._maison_release_text_seconds = RELEASE_TEXT_SECONDS  # read by operations.middleware.cache_headers
    return response


@require_safe
def server_card(request):
    return _open_json(_card(), "application/mcp-server-card+json")


@require_safe
def well_known_server_card(request):
    """The same card where SEP-1649 first put it, with the fields that proposal had and its final form dropped."""
    return _open_json({**_card(), "protocolVersion": mcp_protocol.MODERN, "serverInfo": SERVER.info, "capabilities": {"tools": {}},
                       "transport": {"type": "streamable-http", "endpoint": seo.absolute(reverse("web:mcp"))},
                       "authentication": {"required": False}}, "application/json")


@cache
def _webmcp_source():
    tools = [{key: value for key, value in tool.described().items() if key != "annotations"} for tool in TOOLS]
    source = (Path(__file__).parent / "webmcp.js").read_text(encoding="utf-8")
    return source.replace("__VERSION__", json.dumps(mcp_protocol.MODERN)).replace("__TOOLS__", json.dumps(tools))


@require_safe
def webmcp_script(request):
    return _kept(HttpResponse(_webmcp_source(), content_type="text/javascript; charset=utf-8"))


# Markdown.

def _md(value):
    """One line of plain text, so that a title can neither start a list nor open a link."""
    return re.sub(r"([\\`*_\[\]<>#|])", r"\\\1", " ".join(str(value or "").split()))


def _entry(name, url, *notes):
    said = " ".join(note if note[-1] in ".!?।…”" else note + "." for note in (_md(note) for note in notes) if note)
    return f"- [{_md(name)}]({url})" + (f": {said}" if said else "")


def _book_entry(book, *more):
    by = "by " + ", ".join(book["authors"]) if book["authors"] else ""
    return _entry(book["title"], book["url"], by, LANGUAGES.get(book["language"], book["language"]), book["translation"], *more)


def _series_entry(series):
    count = text("tt_lesson") if series["lessons"] == 1 else text("tt_lessons").format(n=series["lessons"])
    return _entry(series["title"], series["url"], LANGUAGES.get(series["language"], series["language"]), count, text("free"))


def _about():
    """Who runs the site and how to reach them, as /en/contact/ says it."""
    from .legal import OPERATOR_ADDRESS, active_countries
    countries = active_countries()
    return ["- Operator: Reo Enterprise, a registered Indian proprietorship",
            f"- Email: [{seo.EMAIL}](mailto:{seo.EMAIL})", f"- Post: {OPERATOR_ADDRESS}",
            *([f"- Open in: {', '.join(countries)}"] if countries else [])]


def _policies():
    return [_entry("Contact", _address("contact"), seo.PAGES["contact"][1]), _entry("Terms of service", _address("terms"), seo.PAGES["terms"][1]),
            _entry("Privacy notice", _address("privacy"), seo.PAGES["privacy"][1]), _entry("Refunds", _address("refunds"), "How to ask for a refund of an Earnalism Pass")]


def _pages():
    return [_entry(name, _address(route), seo.PAGES[route][1]) for name, route in (
        ("Library", "explore"), ("Learn", "learn"), ("Series", "series"), ("Earnalism Pass", "pass"))]


@require_safe
def llms_txt(request):
    """https://llmstxt.org: what the site is, and its key pages."""
    from .views import trusted_territory
    territory = trusted_territory(request)
    shelf, series = books(territory), learning_series(territory)
    lines = [f"# {seo.SITE_NAME}", "", f"> {seo.SITE_DESCRIPTION}", "", text("tt_feature_free_body"), "", *_about(),
             "", "## Main pages", "", _entry("Home", _address("home"), "Also served as Markdown when the request asks for text/markdown"), *_pages()]
    if shelf:
        lines += ["", "## Books", "", *map(_book_entry, shelf)]
    if series:
        lines += ["", "## Learning series", "", "Free to read. A series may ask you to sign in to a free account first.", "", *map(_series_entry, series)]
    lines += ["", "## For agents", "",
              _entry("MCP server card", seo.absolute(reverse("web:mcp-card")), "A public, read-only Model Context Protocol server over the same books and series"),
              _entry("Sitemap", seo.absolute(reverse("web:sitemap"))),
              _entry("robots.txt", seo.absolute(reverse("web:robots")), "Crawling rules, and how this content may be used"),
              "", "## Help and policies", "", *_policies(), ""]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def wants_markdown(request):
    """True when the request names text/markdown and prefers it to HTML. A browser, or `*/*`, gets the page."""
    try:
        return request.get_preferred_type(["text/html", "text/markdown"]) == "text/markdown"
    except ValueError:  # Django cannot read every malformed Accept header
        return False


def home_markdown(features, shelf, total, series):
    """The home page in Markdown, in the page's own words and order. `shelf` holds the cards the page shows, of `total`."""
    lines = [f"# {seo.SITE_NAME}", "", f"> {seo.SITE_DESCRIPTION}", "",
             "এক গল্প, দুই ভাষা। " + " ".join(text(f"tt_hero_tag_{number}") for number in (1, 2, 3)),
             "", f"## {text('tt_features_title')}", "",
             *(f"- **{_md(feature['name'])}** ({_md(strip_tags(str(feature['tag'])))}): {_md(text('tt_feature_' + feature['key'] + '_body'))}" for feature in features)]
    if shelf:
        lines += ["", f"## {text('tt_shelf_title')}", "",
                  *(_book_entry(_book(card), f"{card['minutes']} min" if card["minutes"] else "", card["summary"]) for card in shelf),
                  "", f"[{text('tt_see_all').format(n=total)} {text('tt_editions')}]({_address('explore')})"]
    if series:
        lines += ["", f"## {text('tt_learn_title')}", "", text("tt_learn_intro"), "", *map(_series_entry, series)]
    lines += ["", f"## {text('tt_install_title')}", "", text("tt_install_intro"), "", "## Pages", "", *_pages(), *_policies()]
    if links := social_links():
        lines += ["", "## Follow", "", *(_entry(link["name"], link["url"]) for link in links)]
    lines += ["", "## About", "", *_about(), _entry("llms.txt", seo.absolute(reverse("web:llms")), "A short guide to the whole site"), ""]
    response = HttpResponse("\n".join(lines), content_type="text/markdown; charset=utf-8")
    response["Content-Language"] = "en"
    return response


def advertise(response):
    """The home page answers in two forms, so a cache must keep them apart, and its headers say where the rest is."""
    patch_vary_headers(response, ["Accept"])
    response["Link"] = LINK
    return response
