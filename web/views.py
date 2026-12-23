import hashlib
import re
from functools import wraps
import json
from copy import copy
from urllib.parse import urlencode, urlsplit
from uuid import UUID

from django import forms
from django.conf import settings as django_settings
from django.core.exceptions import ObjectDoesNotExist
from django.http import Http404, HttpResponse, HttpResponsePermanentRedirect, HttpResponseRedirect, QueryDict
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from billing.founding import founding_plans_open, founding_prices
from core.api import DomainError
from .design import active_design, apply_preview, resolve_template, shell_template
from .i18n import catalogue, text
from .social import social_links


def trusted_territory(request):
    value = getattr(request, "territory", "IN" if django_settings.LOCAL else "ZZ")
    return value if isinstance(value, str) and re.fullmatch(r"[A-Z]{2}", value) else "ZZ"


def safe_return(value, locale="en"):
    """Only local product paths, never auth loops or external/token destinations."""
    fallback = "/en/"
    if not isinstance(value, str) or len(value) > 2048 or any(c in value for c in "\r\n\\"):
        return fallback
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or not re.match(r"^/(en|bn)/", parsed.path):
        return fallback
    if any(part in parsed.path for part in ("sign-in", "sign-up", "sign-out", "email-sign-in", "password-reset", "verify-email", "independent-account")):
        return fallback
    return re.sub(r"^/bn/", "/en/", value, count=1)


def content_languages(request):
    from library.services import published_content_languages
    return published_content_languages(trusted_territory(request))


def funnel_enabled(request):
    """Visit counting is paused per region (MAISON_FUNNEL_PAUSED_TERRITORIES); a region outside the service list is never paused."""
    return trusted_territory(request) not in django_settings.MAISON_FUNNEL_PAUSED_TERRITORIES


def funnel_event(event, edition_id, fmt=""):
    """One counted page event: an event name, the edition UUID and (where the event takes one) a format. No other field exists."""
    row = {"event": event, "title": str(edition_id)}
    if fmt:
        row["format"] = fmt
    return row


def play_funnel_format(request, audio_ready, film_ready, sample=False):
    """The funnel format of a Play story press: the mode the player opens in, listen = Audio only and watch = Film.
    A member's own remembered mode and data saver decide it as in play(); a signed-out visitor's mode is not yet known, so it
    is listen, except that a film-only title can only open in Film (spec amendment, 30 Nov 2026)."""
    if request.user.is_authenticated:
        from accounts.models import Preferences
        prefs = Preferences.objects.filter(user=request.user).first()
        mode = _initial_mode(audio_ready=audio_ready, film_ready=film_ready, requested=None,
                             low_data=bool(prefs and prefs.low_data_mode) or _save_data(request), remembered=prefs.play_mode if prefs else "")
        return "watch" if mode == "film" else "listen"
    return "watch" if film_ready and not audio_ready and not sample else "listen"


def context(request, locale, **extra):
    if locale not in ("en", "bn"):
        raise Http404
    locale = "en"
    funnel_events = extra.pop("funnel_events", None)
    funnel_on = funnel_enabled(request)
    design = active_design(request)
    prefs = None
    if request.user.is_authenticated:
        try:
            prefs = request.user.preferences
        except ObjectDoesNotExist:
            pass
    return {
        "design": design, "shell_template": shell_template(design), "social_links": social_links() if design == "tt" else [],
        "auth_bootstrap":{"mode":extra.get("auth_mode","sign-in"),"return_path":safe_return(request.POST.get("return_to",request.GET.get("return_to")),locale),"email":extra.get("values",{}).get("email","")},
        "india_first_launch": bool(getattr(django_settings, "INDIA_FIRST_LAUNCH_ENABLED", False)),
        "adult_only_signup": __import__("accounts.enrollment", fromlist=["account_mode"]).account_mode(getattr(request, "territory", None)) == "adult_only",
        "email_link_enabled": django_settings.FEATURES.get("email_link", False),
        "google_oauth_enabled": django_settings.FEATURES.get("google_oauth", False) and not getattr(request,"in_app",False),
        "app_theme": prefs.theme if prefs and prefs.theme in ("light", "dark", "true_black") else "light",
        "reduced_motion": bool(prefs and prefs.reduced_motion),
        "ui_locale": "en", "ui": catalogue("en"),
        "content_languages": [{"code":"en","label":"English"},{"code":"bn","label":"Bengali"}],
        "return_to": safe_return(request.POST.get("return_to", request.GET.get("return_to", request.get_full_path())), locale),
        "next_page_url":None,
        # A visitor who arrived on a tagged campaign link returns to that page after signing up,
        # which also carries the first-party attribution tags (docs/CAMPAIGN_LINKS.md).
        "signup_return_to": safe_return(request.get_full_path(), locale) if request.method == "GET" and (request.GET.get("utm_source") or getattr(request.resolver_match, "url_name", "") in {"title", "reader", "pass"}) else reverse("web:explore", args=["en"]),
        "safe_request_id":str(getattr(request,"request_id","")), "retry_url":safe_return(request.get_full_path(),locale) if request.method=="GET" else "",
        "funnel_on": funnel_on, "funnel_page": {"events": funnel_events} if funnel_on and funnel_events else None,
        "free_access":getattr(django_settings,"FREE_ACCESS_ENABLED",False),
        "free_access_available":getattr(django_settings,"FREE_ACCESS_ENABLED",False) and trusted_territory(request) in django_settings.MAISON_PUBLICATION_TERRITORIES,
        "active_nav": "home", "focused": False, "offline_enabled":django_settings.FEATURES.get("offline_text_audio",False), "local_build":django_settings.LOCAL, "allow_index":False, **extra,
    }


def page(request, locale, template, status=200, **extra):
    next_cursor=extra.get('next_cursor') or extra.get('collection',{}).get('next_cursor')
    if next_cursor:
        query=request.GET.copy();query['cursor']=next_cursor
        extra['next_page_url']=request.path+'?'+query.urlencode()
    values = context(request, locale, **extra)
    from .seo import page_meta
    values["meta"] = page_meta(request, values, template)
    values["allow_index"] = values["allow_index"] or values["meta"]["index"]
    response = render(request, resolve_template(template, values["design"]), values, status=status)
    apply_preview(request, response)
    # Local first implementation. Shared caching is qualified separately by Lane D.
    response["Cache-Control"] = "private, no-store, max-age=0"
    response["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response["Content-Language"] = "en"
    return response


def error_page(request, locale, code="error", status=400):
    aliases = {"not_found": "not_found", "access_denied": "not_authorized", "entitlement_required": "not_authorized", "region_unavailable": "not_authorized", "invalid_token": "token_expired", "token_used": "token_expired", "action_token_invalid": "token_expired", "unverified_email": "email_unverified", "certificate_unavailable": "badge_unavailable"}
    return page(request, locale, "web/status.html", status=status, error_key=aliases.get(code, code if code in catalogue(locale) else "error"))


def domain_view(fn):
    @wraps(fn)
    def wrapped(request, locale="en", **kwargs):
        from core.api import DomainError
        try:
            if locale not in ("en", "bn"):
                raise Http404
            return fn(request, locale="en", **kwargs)
        except DomainError as exc:
            if (getattr(exc, "status", 400) == 401 and request.method in ("GET", "HEAD")
                    and not request.user.is_authenticated):
                # A page that needs an account sends a signed-out reader to sign in and back.
                return HttpResponseRedirect(reverse("web:sign-in", args=["en"]) + "?" + urlencode(
                    {"return_to": safe_return(request.get_full_path(), "en")}))
            return error_page(request, locale, getattr(exc, "code", "error"), getattr(exc, "status", 400))
        except (ObjectDoesNotExist, ValueError):
            return error_page(request, locale, "not_found", 404)
    return wrapped


def token_response(fn):
    """Keep token paths out of referrers without nulling native form Origins."""
    @wraps(fn)
    def wrapped(*args, **kwargs):
        response = fn(*args, **kwargs)
        response["Referrer-Policy"] = "strict-origin"
        return response
    return wrapped


def member_required(fn):
    @wraps(fn)
    def wrapped(request, locale="en", **kwargs):
        if not request.user.is_authenticated:
            return HttpResponseRedirect(reverse("web:sign-in", args=[locale]) + "?" + urlencode({"return_to": safe_return(request.get_full_path(), locale)}))
        return fn(request, locale=locale, **kwargs)
    return wrapped


@require_GET
def root(request):
    return HttpResponseRedirect("/en/")


CAROUSEL_TITLES = {"giant": "the selfish giant", "bicharak": "বিচারক"}


def carousel_links(cards, locale, authenticated):
    """Each carousel card opens its own book's first chapter; guests sign up on the way and return there."""
    by_title = {str(card.get("title", "")).strip().casefold(): card for card in cards}
    links = {}
    for key, title in CAROUSEL_TITLES.items():
        card = by_title.get(title)
        target = reverse("web:reader-start", args=[locale, card["edition_id"]]) if card else reverse("web:explore", args=[locale])
        links[key] = target if authenticated else reverse("web:sign-up", args=[locale]) + "?return_to=" + target
    return links


LEARN_CARD_LIMIT = 6


def _learn_cards(request, locale):
    """Up to six published free learning-kind tracks with lessons for the home shelf, each with its edition cover when the edition has a live catalog card."""
    from learning.models import Track
    from learning.services import list_tracks
    from library.services import catalog_cards_for
    territory = trusted_territory(request)
    request.user.request_territory = territory
    # Owner rulings: the shelf shows free learning series that have lessons; interview-practice, paid and empty tracks stay off it. Filter before the cap.
    items = [item for item in list_tracks(request.user)
             if item.get("kind") == "learning" and item.get("access") == "free" and item.get("lesson_count", 0) > 0][:LEARN_CARD_LIMIT]
    if not items:
        return []
    editions = {str(track.pk): track.edition for track in Track.objects.filter(pk__in=[item["track_id"] for item in items]).select_related("edition")}
    covers = catalog_cards_for([edition for edition in editions.values() if edition], territory=territory)
    cards = []
    for item in items:
        edition = editions.get(item["track_id"])
        card = covers.get(edition.pk) if edition else None
        cards.append({"track_id": item["track_id"], "title": item["title"], "locale": item["locale"], "lesson_count": item["lesson_count"],
                      "free": item["access"] == "free", "cover": (card or {}).get("cover") or None,
                      "url": reverse("web:track", args=[locale, item["track_id"]])})
    return cards


HOME_FEATURES = (("read", "book"), ("listen", "head"), ("languages", "globe"), ("learn", "learn"), ("watch", "play"),
                 ("vault", "vault"), ("devices", "devices"), ("free", "check"))
HOME_SHELF_SIZE = 8
HOME_HERO_FONTS = {"hind-siliguri-bengali-600-normal.woff2", "bodoni-moda-latin-600-italic.woff2"}
HOME_DEVICES = ("phone", "tablet", "notebook", "laptop", "desktop")


def _home_features(free_access_available):
    """The eight feature cards of the home page. A tag says what the reader needs today, never what is planned; a feature
    that is switched off is `soon`: it says Coming soon and the page gives it no link."""
    from django.utils.html import format_html
    soon = {key for key, flag in (("listen", "audio"), ("watch", "video")) if not django_settings.FEATURES.get(flag)}
    tags = {"read": text("free", "en"), "listen": text("tt_tag_free_now" if free_access_available else "pass", "en"),
            "languages": format_html('<span lang="bn">{}</span> {}', "বাংলা", text("tt_tag_and_english", "en")),
            "learn": text("tt_tag_free_guides", "en"),
            "watch": text("free", "en"),
            "vault": text("tt_tag_free_account", "en"), "devices": text("tt_tag_free_account", "en"), "free": text("tt_tag_no_card", "en")}
    return [{"key": key, "icon": icon, "name": text(f"tt_feature_{key}_name", "en"), "soon": key in soon,
             "tag": text("coming_soon", "en") if key in soon else tags[key]} for key, icon in HOME_FEATURES]


def _with_reading_details(cards):
    """Copies of the cards with their summary, reading minutes and number of parts, in one query for all of them."""
    from django.db.models import Count, Sum
    from django.db.models.functions import Length
    from library.models import Edition
    rows = {str(row["pk"]): row for row in Edition.objects.filter(pk__in=[card["edition_id"] for card in cards]).annotate(
        chars=Sum(Length("live_revision__units__paragraphs__text")), parts=Count("live_revision__units", distinct=True))
        .values("pk", "live_revision__description", "chars", "parts")} if cards else {}
    empty = {"live_revision__description": "", "chars": 0, "parts": 0}
    return [{**card, "summary": row["live_revision__description"] or "", "minutes": read_minutes(row["chars"] or 0), "parts": row["parts"]}
            for card in cards for row in [rows.get(str(card["edition_id"]), empty)]]


def _home_devices(cards):
    """Five device pictures. Each shows a different real cover, or two when there are enough; with fewer than five covers, none."""
    covered = [card for card in cards if card.get("cover")]
    count = len(HOME_DEVICES)
    if len(covered) < count:
        return [{"key": key, "covers": []} for key in HOME_DEVICES]
    return [{"key": key, "covers": covered[index::count][:2] if len(covered) >= 2 * count else [covered[index]]}
            for index, key in enumerate(HOME_DEVICES)]


def _new_home_context(request, cards, featured, sample):
    """What only the Thread and Tongues home page shows. The present design never pays for it."""
    from .pairs import translation_pair
    territory = trusted_territory(request)
    pair = translation_pair(cards, territory)
    # One query for the shelf and the spread together. The spread is the pair, or the featured edition alone.
    spread = list(pair) if pair else [featured] if featured else []
    detailed = _with_reading_details(cards[:HOME_SHELF_SIZE] + spread)
    home_shelf, spread = detailed[:len(detailed) - len(spread)], detailed[len(detailed) - len(spread):]
    for side in spread:
        # A guest is sent to the reader only where a free preview opens; otherwise to the edition's own page.
        readable = "reader" in side["formats"] and (request.user.is_authenticated or bool(
            (sample if side["edition_id"] == featured["edition_id"] else public_preview_data(request, side)).get("units")))
        side["read_url"] = reverse("web:reader-start", args=["en", side["edition_id"]]) if readable else None
    free_listening = getattr(django_settings, "FREE_ACCESS_ENABLED", False) and territory in django_settings.MAISON_PUBLICATION_TERRITORIES
    return {"pair": tuple(spread) if pair else None, "spread": spread, "home_shelf": home_shelf,
            "home_features": _home_features(free_listening), "home_devices": _home_devices(cards)}


@require_GET
@domain_view
def home(request, locale):
    from library.services import catalog_cards, translation_marks
    from .legal import active_countries
    cards = catalog_cards(locale=request.GET.get("content_locale") or None, territory=trusted_territory(request))
    cards = translation_marks(cards, territory=trusted_territory(request))
    featured = cards[0] if cards else None
    sample = public_preview_data(request, featured) if featured else {}
    countries = active_countries()
    new_design = _new_home_context(request, cards, featured, sample) if active_design(request) == "tt" else {}
    return page(request, "en", "web/home.html", **new_design, cards=cards, featured=featured, reader_sample_available=bool(sample.get("units")),
                audio_sample=sample.get("audio") if django_settings.FEATURES.get("audio") else None, allow_index=not django_settings.LOCAL,
                shelf=cards[:4], carousel=carousel_links(cards, "en", request.user.is_authenticated), learn_cards=_learn_cards(request, "en"),
                open_countries=", ".join(countries[:-1]) + (" and " + countries[-1] if len(countries) > 1 else "".join(countries)))


@require_GET
@domain_view
def welcome(request, locale):
    return page(request, locale, "web/welcome.html", onboarding_bootstrap={"return_to":safe_return(request.GET.get("return_to"),locale),"authenticated":request.user.is_authenticated})


@require_GET
@domain_view
def guardian_guidance(request, locale):
    # Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere."
    # The guardian page is retired in every territory, whatever the settings say.
    raise Http404


@require_GET
@domain_view
def search(request, locale):
    selected = {key: request.GET.get(key, "") for key in ("q", "format", "house", "author", "duration_min", "duration_max", "level", "topic", "access", "recency_days")}
    content_locale = request.GET.get("content_locale", "")
    from library.views import catalog, collections as collection_index
    from library.services import translation_marks
    api_path = "/api/v1/catalog" if request.path.endswith("/explore/") else "/api/v1/search"
    data = catalog_payload(request, content_locale, catalog, api_path=api_path)
    # Catalog and collection cursors have separate scopes. A result-page cursor
    # must never be sent to the independently rendered collection sidebar.
    shelf_request = copy(request)
    shelf_request.GET = request.GET.copy()
    shelf_request.GET.pop("cursor", None)
    shelf_request.GET.pop("limit", None)
    shelves = catalog_payload(shelf_request, content_locale, collection_index)["items"]
    cards = translation_marks(data["items"], territory=trusted_territory(request))
    if active_design(request) == "tt":
        cards = _with_reading_details(cards)
    from library.models import Edition
    open_houses = set(Edition.objects.filter(live_revision__state="live").values_list("work__house", flat=True).distinct())
    if shelves:
        open_houses.add("collections")
    return page(request, locale, "web/search.html", open_houses=open_houses, collections=shelves, cards=cards, next_cursor=data["next_cursor"], selected=selected, content_locale=content_locale, content_languages=content_languages(request), active_nav="explore",
                # The unfiltered Explore hub links to every title, so search engines may index it; filtered and search results stay out.
                allow_index=not django_settings.LOCAL and request.path.endswith("/explore/") and not request.GET)


def edition_creators(edition_id):
    # Same source as the catalog cards' creators (Work.creators); edition_detail keeps its closed API shape.
    from library.models import Edition
    return Edition.objects.filter(pk=edition_id).values_list("work__creators", flat=True).first() or []


def _new_title_context(request, locale, edition, more_titles, paired, audio_ready, film_ready, sample):
    """What only the Thread and Tongues book page shows. The present design never pays for it."""
    from library.services import translation_marks
    from .pairs import other_tongue
    territory = trusted_territory(request)
    tongue = other_tongue(edition["edition_id"], territory)
    detailed = _with_reading_details(translation_marks(more_titles, territory=territory) + ([tongue] if tongue else []))

    def mode_url(mode):
        """The Play story address for one mode. It names the mode only when the player would have to choose."""
        play = reverse("web:play", args=[locale, edition["edition_id"]]) + (f"?mode={mode}" if audio_ready and film_ready else "")
        if request.user.is_authenticated:
            return play
        if mode == "audio" and sample.get("audio"):
            return reverse("web:play-preview", args=[locale, edition["edition_id"]])
        return reverse("web:sign-in", args=[locale]) + "?" + urlencode({"return_to": play})
    return {"other_tongue": detailed.pop() if tongue else None, "more_titles": detailed,
            "other_editions": [card for card in paired if not tongue or card["edition_id"] != tongue["edition_id"]],
            "listen_url": mode_url("audio") if audio_ready else None, "watch_url": mode_url("film") if film_ready else None}


@require_GET
@domain_view
def title(request, locale, identifier):
    from library.services import edition_detail, edition_translation, edition_units, get_edition_by_slug, catalog_cards
    try:
        edition_id = UUID(identifier)
    except ValueError:
        edition_id = get_edition_by_slug(identifier, locale=request.GET.get("content_locale") or None).pk
    edition = edition_detail(edition_id, territory=trusted_territory(request), user=request.user)
    units = edition_units(edition_id, territory=trusted_territory(request), user=request.user)
    from library.services import authorize_revision
    from core.api import DomainError
    reader_access=False
    if request.user.is_authenticated and "reader" in edition["formats"]:
        try:
            authorize_revision(request.user,edition["edition_revision_id"],territory=trusted_territory(request))
            reader_access=True
        except DomainError:
            pass
    other_locale = "bn" if edition["locale"] == "en" else "en"
    paired = [card for card in catalog_cards(locale=other_locale, territory=trusted_territory(request)) if card["work_id"] == edition["work_id"]]
    # "More on the shelf": the same published, territory-filtered catalogue as Home, minus this edition (max 6).
    more_titles = [card for card in catalog_cards(locale=None, territory=trusted_territory(request)) if card["edition_id"] != str(edition["edition_id"])][:6]
    back_cover=None
    if not edition['published_at']:
        from library.models import Revision
        revision=Revision.objects.get(pk=edition['edition_revision_id'])
        pair=revision.validation_evidence.get('cover_pair',{})
        if pair.get('back'):back_cover='/api/v1/staff/draft-covers/'+pair['back']['asset_id']
    download_bootstrap = {"edition_revision_id":edition["edition_revision_id"],"unit_ids":[u["unit_id"] for u in units],"units":[{"unit_id":u["unit_id"],"title":u["title"]} for u in units],"formats":edition["downloadable_formats"],"title":edition["title"],"locale":edition["locale"]} if django_settings.FEATURES.get("offline_text_audio") and edition["published_at"] and request.user.is_authenticated else None
    sample = public_preview_data(request, edition) if django_settings.FEATURES.get("audio") else {}
    audio_ready, film_ready = story_modes_ready(edition)
    reader_ready = bool(units) and "reader" in edition["formats"]  # text exists; access is a separate question
    reader_url = reverse("web:reader", args=[locale, edition["edition_id"], units[0]["unit_id"]]) if reader_ready else None
    read_needs_sign_in = reader_ready and not (reader_access or edition["preview_available"]) and not request.user.is_authenticated
    if read_needs_sign_in:
        reader_url = reverse("web:sign-in", args=[locale]) + "?" + urlencode({"return_to": reader_url})
    # Spec 3.2 "Staff reviewing a draft": a reviewer's draft film opens only with an explicit ?mode=film. It never counts
    # as film ready (story_modes_ready), so the Play story link names the mode instead of showing "Coming soon".
    draft_film = (not film_ready and not edition.get("published_at") and media_formats_ready(edition)[1]
                  and _reviewing_draft(request.user, edition))
    play_ready = audio_ready or film_ready or draft_film
    play_url = (staff_draft_film_url(locale, edition["edition_id"]) if draft_film
                else play_story_url(request, locale, edition["edition_id"], sample) if play_ready else None)
    play_format = play_funnel_format(request, audio_ready, film_ready, bool(sample and sample.get("audio"))) if play_ready else ""
    title_formats = [{"kind": "read", "available": reader_ready, "url": reader_url, "needs_sign_in": read_needs_sign_in}]
    if play_ready or MEDIA_FORMATS & set(edition["formats"]):
        # Offered but not ready (switched off): "Play story · Coming soon"; no media offered: no item.
        media_label = "format_film_and_audio" if audio_ready and film_ready else "format_audio" if audio_ready else "film"
        title_formats.append({"kind": "play", "available": play_ready, "url": play_url, "media_label": media_label})
    if play_ready:
        units = [{**unit, "play_url": staff_draft_film_url(locale, edition["edition_id"], unit["unit_id"]) if draft_film
                  else play_story_url(request, locale, edition["edition_id"], sample, unit["unit_id"])} for unit in units]
    length = {"minutes": read_minutes(total_read_chars(edition["edition_revision_id"])), "parts": len(units)}
    from learning.classroom import is_teacher
    creators = edition_creators(edition["edition_id"])
    # A one-part story whose only unit is named after the book needs no Contents list.
    single_unit_is_book = len(units) == 1 and " ".join(str(units[0].get("title") or "").split()).casefold() == " ".join(str(edition["title"]).split()).casefold()
    values = {"more_titles": more_titles}
    if active_design(request) == "tt":
        values = _new_title_context(request, locale, edition, more_titles, paired, audio_ready, film_ready, sample)
        if draft_film:
            values["watch_url"] = play_url
        # Only what the present page also calls "Coming soon": this title has the format, but nothing of it can be played.
        values["soon_formats"] = set() if play_ready else MEDIA_FORMATS & set(edition["formats"])
    return page(request, locale, "web/title.html", **values, formats=title_formats, length=length, teacher=is_teacher(request.user), edition=edition, text_source=_text_source(edition["edition_revision_id"]),  creators=creators, translation=edition_translation(edition["edition_id"]), units=units, show_contents=not single_unit_is_book, reader_access=reader_access, reader_action_available=reader_access or edition["preview_available"], paired_editions=paired, back_cover=back_cover, active_nav="explore", download_bootstrap=download_bootstrap, audio_available=audio_ready, video_available=film_ready or draft_film, play_url=play_url, play_funnel_format=play_format, funnel_events=[funnel_event("title_viewed", edition["edition_id"])] if edition["published_at"] else None, allow_index=not django_settings.LOCAL and bool(edition["published_at"]))


READ_CHARS_PER_MINUTE = 900  # The one Python estimate: title length, preview ending. The reader toolbar's own copy is client/state.ts minutesRemaining.


def media_formats_ready(edition):
    """(listen, watch): the format is switched on and offered; edition["formats"] is already limited to formats backed by a ready asset (library.services.available_formats). One rule for the title page, the player link and the preview ending."""
    formats = edition.get("formats", [])
    return bool(django_settings.FEATURES.get("audio")) and "audio" in formats, bool(django_settings.FEATURES.get("video")) and "video" in formats


def story_modes_ready(edition):
    """(audio_ready, film_ready) for Play story. Film is ready only for the film that attach_audiovisual_film
    published on the live revision: media_formats_ready and a published_at (a staff draft film never counts).
    The one rule for title(), preview_ending(), the reader switch and play() (spec 4.1)."""
    audio_ready, film_ready = media_formats_ready(edition)
    return audio_ready, film_ready and bool(edition.get("published_at"))


MEDIA_FORMATS = {"audio", "video"}


def _text_source(revision_id):
    """The text-source credit the clearance record keeps on the revision (validation_evidence.text_source), or None.
    CC BY-SA asks for the creator's credit, a link to the licence and an indication of changes (2 Dec 2026). Only
    https links are shown; a revision without a credit shows nothing."""
    from library.models import Revision
    try:
        evidence = Revision.objects.filter(pk=revision_id).values_list("validation_evidence", flat=True).first() or {}
    except (ValueError, TypeError):
        return None
    source = evidence.get("text_source") if isinstance(evidence, dict) else None
    if not isinstance(source, dict):
        return None
    credit, licence, url = source.get("attribution"), source.get("license"), source.get("license_url")
    if not all(isinstance(v, str) and v.strip() for v in (credit, licence, url)) or not url.startswith("https://"):
        return None
    contributors = source.get("contributors_url")
    return {"credit": credit.strip(), "licence": {"CC-BY-SA-4.0": "CC BY-SA 4.0"}.get(licence, licence), "licence_url": url,
            "contributors_url": contributors if isinstance(contributors, str) and contributors.startswith("https://") else ""}


def play_story_url(request, locale, edition_id, sample, unit_id=None):
    """Where ▶ Play story goes (owner Q4): members open /play/; a signed-out visitor hears the approved public sample
    where one exists, otherwise signs in and returns to /play/. A part is kept on the member and sign-in paths."""
    play = reverse("web:play", args=[locale, edition_id]) + ("?" + urlencode({"unit_id": unit_id}) if unit_id else "")
    if request.user.is_authenticated:
        return play
    if sample and sample.get("audio"):
        return reverse("web:play-preview", args=[locale, edition_id])
    return reverse("web:sign-in", args=[locale]) + "?" + urlencode({"return_to": play})


def staff_draft_film_url(locale, edition_id, unit_id=None):
    """A draft reviewer's Play story link: /play/ with an explicit mode=film (spec 3.2), the only way a draft film opens."""
    query = ({"unit_id": unit_id} if unit_id else {}) | {"mode": "film"}
    return reverse("web:play", args=[locale, edition_id]) + "?" + urlencode(query)


def total_read_chars(revision_id):
    from django.db.models import Sum
    from django.db.models.functions import Length
    from library.models import Paragraph
    return Paragraph.objects.filter(unit__revision_id=revision_id).aggregate(n=Sum(Length("text")))["n"] or 0


def read_minutes(chars):
    """Whole minutes to read this many characters, rounded up; 0 when there is nothing."""
    return -(-chars // READ_CHARS_PER_MINUTE) if chars > 0 else 0


def remaining_read_minutes(revision_id, shown_chars):
    """Whole minutes left after the preview, from the stored text; None when there is nothing to estimate."""
    return read_minutes(total_read_chars(revision_id) - shown_chars) or None


def crlf_indexes(paragraphs):
    """Per anchor, the stored code-point index of each CR that starts a CRLF. Sentence offsets count both characters
    (library/sentences.py, Python len on the untouched text) while the HTML parser folds CRLF into one LF, so the
    reader maps offsets past them (client/sentences.ts domOffset). Only paragraphs that hold a CRLF are listed."""
    found = {}
    for p in paragraphs:
        text = p.get("text") or ""
        if "\r\n" in text:
            found[str(p["anchor_id"])] = [i for i in range(len(text) - 1) if text[i] == "\r" and text[i + 1] == "\n"]
    return found


def preview_ending(request, locale, edition_id, edition, document, destination):
    """Fields for the signed-out preview ending: title, minutes left, and the other formats that really exist."""
    audio_ready, film_ready = story_modes_ready(edition)
    play = audio_ready or film_ready
    fields = {"edition_title": edition.get("title", ""), "formats": {"play": play},
              "remaining_minutes": remaining_read_minutes(edition["edition_revision_id"], sum(len(p["text"]) for p in document.get("paragraphs", [])))}
    if play:
        # The visitor is signed out here: the public sample where one exists, otherwise sign-in back to /play/ (owner Q4).
        sample = public_preview_data(request, edition) if django_settings.FEATURES.get("audio") else {}
        fields["play_sign_in_url"] = play_story_url(request, locale, edition_id, sample)
        fields["play_funnel_format"] = play_funnel_format(request, audio_ready, film_ready, bool(sample and sample.get("audio")))
    return fields


@require_GET
@domain_view
def reader(request, locale, edition_id, unit_id=None):
    from library.services import get_reader_document, get_preview_document, edition_units, edition_translation, parallel_companion
    if unit_id is None:
        units = edition_units(edition_id, territory=trusted_territory(request), user=request.user)
        if not units:
            raise Http404
        return HttpResponseRedirect(reverse("web:reader", args=[locale, edition_id, units[0]["unit_id"]]))
    from core.api import DomainError
    try:
        document = (get_reader_document(request.user, edition_id, unit_id, territory=trusted_territory(request)) if request.user.is_authenticated else get_preview_document(edition_id, unit_id, territory=trusted_territory(request)))
    except DomainError as exc:
        if exc.code not in {"entitlement_required","access_denied"}:
            raise
        document = get_preview_document(edition_id, unit_id, territory=trusted_territory(request))
    edition = document["edition"]
    try:
        offset = max(0, min(32000, int(request.GET.get("offset", "0"))))
    except (TypeError, ValueError):
        offset = 0
    bootstrap = {"edition_id": str(edition_id), "edition_revision_id": str(edition["edition_revision_id"]), "unit_id": str(unit_id), "content_locale": edition["locale"], "authenticated": request.user.is_authenticated, "anchor": request.GET.get("anchor", ""), "offset_chars": offset,"member_id":str(request.user.public_id) if request.user.is_authenticated else None,"device_id":str(request.device.id) if getattr(request,"device",None) else None}
    bootstrap["crlf"] = crlf_indexes(document.get("paragraphs", []))
    units=edition_units(edition_id,territory=trusted_territory(request),user=request.user)
    index=next((i for i,u in enumerate(units) if u["unit_id"]==str(unit_id)),0)
    bootstrap["previous_unit_url"]=reverse("web:reader",args=[locale,edition_id,units[index-1]["unit_id"]]) if index>0 else None
    bootstrap["next_unit_url"]=reverse("web:reader",args=[locale,edition_id,units[index+1]["unit_id"]]) if index+1<len(units) else None
    bootstrap["player_url"]=reverse("web:play",args=[locale,edition_id]) if request.user.is_authenticated and django_settings.FEATURES.get("audio") and "audio" in edition["formats"] else None
    format_switch = []
    if request.user.is_authenticated and not document.get("preview"):
        audio_ready, film_ready = story_modes_ready(edition)
        if audio_ready or film_ready:
            # One Play story item. Its URL carries no mode (owner Q1): the client applies Save-Data to initial_mode first.
            prefs = _play_preferences(request.user)
            initial = _initial_mode(audio_ready=audio_ready, film_ready=film_ready, requested=None,
                                    low_data=bool(prefs.low_data_mode) or _save_data(request), remembered=prefs.play_mode)
            format_switch.append({"kind": "play", "url": reverse("web:play", args=[locale, edition_id]) + "?" + urlencode({"unit_id": unit_id}),
                                  "audio_ready": audio_ready, "film_ready": film_ready, "initial_mode": initial})
    destination = request.get_full_path()
    if document.get("preview") and document.get("boundary"):
        boundary = document["boundary"]
        # The boundary may sit in a later unit when the preview spans units; return to that unit.
        destination = reverse("web:reader", args=[locale, edition_id, document.get("boundary_unit_id") or unit_id]) + "?" + urlencode({"anchor":boundary["end_anchor_id"],"offset":boundary["end_offset_chars"]})
    bootstrap.update(free_access=getattr(django_settings,"FREE_ACCESS_ENABLED",False),preview=bool(document.get("preview")),title_url=reverse("web:title",args=[locale,edition_id]),sign_in_url=reverse("web:sign-in",args=[locale])+"?"+urlencode({"return_to":destination}),pass_url=reverse("web:pass",args=[locale])+"?"+urlencode({"return_to":destination}))
    if document.get("preview"):
        # The preview may run on into the next unit (it counts the whole story); otherwise it ends here.
        bootstrap["preview_continues"]=bool(document.get("preview_continues"))
        if not bootstrap["preview_continues"]:
            bootstrap["next_unit_url"]=None
        bootstrap["player_url"]=None
        bootstrap.update(preview_ending(request, locale, edition_id, edition, document, destination))
    saved_theme = None
    if request.user.is_authenticated:
        try:
            saved_theme = request.user.preferences.reader_theme
            if saved_theme == "system":
                saved_theme = None
        except ObjectDoesNotExist:
            pass
    preview_copy = None
    if document.get("preview"):
        from .i18n import text as ui_text
        before, _, after = ui_text("preview_signin_finish").partition("{title}")
        preview_copy = {"before": before, "after": after, "minutes": bootstrap.get("remaining_minutes")}
    pair = None if document.get("preview") or not request.user.is_authenticated else parallel_rows(document, parallel_companion(request.user, edition_id, unit_id, territory=trusted_territory(request)))
    chapter_numeral = chapter_numeral_for(index + 1, locale=edition["locale"]) if len(units) > 1 else ""
    return page(request, locale, "web/reader.html", chapter_numeral=chapter_numeral, document=document, preview_copy=preview_copy, preview_bootstrap=bootstrap, format_switch=format_switch, edition=edition, creators=edition_creators(edition["edition_id"]), translation=edition_translation(edition["edition_id"]), pair=pair, bootstrap=bootstrap, focused=True, site_header=True, stage_nav="reader", active_nav="explore", return_to=destination, reader_theme=saved_theme, funnel_events=[funnel_event("preview_started" if document.get("preview") else "chapter_started", edition_id, "read")] if edition.get("published_at") else None, has_chapters=any(p.get("kind") == "heading" for p in document.get("paragraphs", [])))


def chapter_numeral_for(number, locale="en"):
    """Roman numeral for English editions, Bengali digits for Bengali ones; empty outside 1..3999."""
    if not 0 < number < 4000:
        return ""
    if locale == "bn":
        return "".join("০১২৩৪৫৬৭৮৯"[int(d)] for d in str(number))
    out = ""
    for value, glyph in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while number >= value:
            out += glyph
            number -= value
    return out


def parallel_rows(document, companion):
    """Step 3.2 side-by-side rows, original language first; None unless the shown text aligns exactly with the companion."""
    if not companion or [p["kind"] for p in document["paragraphs"]] != [p["kind"] for p in companion["paragraphs"]]:
        return None
    current = document["edition"]["locale"]
    other = companion["edition"]["locale"]
    rows = []
    for mine, theirs in zip(document["paragraphs"], companion["paragraphs"]):
        cells = [{"paragraph": mine, "locale": current, "companion": False}, {"paragraph": theirs, "locale": other, "companion": True}]
        rows.append(cells if companion["current_is_original"] else cells[::-1])
    columns = [{"locale": current, "original": True}, {"locale": other, "original": False}]
    if not companion["current_is_original"]:
        columns = [{"locale": other, "original": True}, {"locale": current, "original": False}]
    return {"rows": rows, "columns": columns, "translation": companion["translation"]}


class EmailForm(forms.Form):
    email = forms.EmailField(max_length=254)


class LoginForm(EmailForm):
    password = forms.CharField(strip=False)
    password_purpose_consent = forms.BooleanField(required=True)
    password_purpose_version = forms.ChoiceField(choices=[("password-account-v1", "password-account-v1")])


@require_http_methods(["GET", "HEAD", "POST"])
@domain_view
def sign_in(request, locale):
    from accounts.services import login_member
    from core.api import DomainError
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            try:
                from accounts.password_consent import validate_password_purpose_consent
                credentials = dict(form.cleaned_data)
                consent = validate_password_purpose_consent(credentials)
                credentials.pop("password_purpose_consent")
                credentials.pop("password_purpose_version")
                login_member(request, **credentials, password_consent=consent)
            except DomainError as exc:
                key = {"verification_required": "email_unverified", "email_verification_required": "email_unverified", "rate_limited": "sign_in_rate_limited"}.get(exc.code, "invalid_credentials")
                return page(request, locale, "web/auth.html", status=exc.status, auth_mode="sign-in", error_key=key, values={"email": form.cleaned_data["email"]})
            return HttpResponseRedirect(safe_return(request.POST.get("return_to"), locale))
        return page(request, locale, "web/auth.html", status=400, auth_mode="sign-in", error_key="invalid_input", values=request.POST)
    google_errors = {
        'identity_link_required': 'google_link_required',
        'identity_already_linked': 'google_already_linked',
        'reauthentication_required': 'google_reauth_required',
        'authentication_required': 'google_signin_required',
        'email_verification_required': 'email_unverified',
        'identity_mismatch': 'google_identity_mismatch',
        'account_unavailable': 'google_account_unavailable',
        'feature_disabled': 'google_unavailable',
        'provider_not_configured': 'google_unavailable',
        'google_provider_unavailable': 'google_unavailable',
        'google_authentication_failed': 'google_retry',
        'invalid_oauth_state': 'google_retry',
        'account_registration_required': 'account_registration_required',
        'account_permission_required': 'account_permission_required',
        'adult_declaration_required': 'adult_declaration_required',
    }
    return page(request, locale, "web/auth.html", auth_mode="sign-in", error_key=google_errors.get(request.GET.get('google_error')))


@require_http_methods(["GET", "HEAD", "POST"])
@domain_view
def sign_up(request, locale):
    from accounts.services import register_member
    from core.api import DomainError
    if request.method == "POST" and request.POST.get("account_capacity") != "adult":
        # Every territory (owner instruction, 29 Nov 2026): refuse before reading
        # or echoing any account details unless the 18+ declaration was made.
        return page(request, locale, "web/auth.html", status=422, auth_mode="sign-up", error_key="adult_declaration_required")
    if request.method == "POST":
        form = LoginForm(request.POST)
        if not form.is_valid():
            return page(request, locale, "web/auth.html", status=400, auth_mode="sign-up", error_key="invalid_input", values=request.POST)
        try:
            from accounts.password_consent import validate_password_purpose_consent
            credentials = dict(form.cleaned_data)
            consent = validate_password_purpose_consent(credentials)
            credentials.pop("password_purpose_consent")
            credentials.pop("password_purpose_version")
            register_member(**credentials, password_consent=consent, display_name=request.POST.get("display_name", ""), locale=locale, return_path=safe_return(request.POST.get("return_to"), locale),
                account_capacity=request.POST.get("account_capacity"),
                account_notice_version=request.POST.get("account_notice_version"),
                account_terms_consent=request.POST.get("account_terms_consent") == "on",
                territory=getattr(request, "territory", None))
        except DomainError as exc:
            return page(request, locale, "web/auth.html", status=exc.status, auth_mode="sign-up", error_key=exc.code if exc.code in ("account_permission_required", "adult_declaration_required") else "invalid_input", values={"email":form.cleaned_data["email"], "display_name":request.POST.get("display_name", "")})
        return page(request, locale, "web/auth.html", auth_mode="sign-up", notice_key="registration_sent")
    return page(request, locale, "web/auth.html", auth_mode="sign-up")


@require_http_methods(["GET", "POST"])
@domain_view
def independent_account(request, locale):
    # "I'm 18 now" is an adult's own declaration and applies in every territory.
    if request.method == "POST":
        from accounts.enrollment import become_independent_with_password
        from accounts.password_consent import validate_password_purpose_consent
        from core.api import DomainError
        form = LoginForm(request.POST)
        if form.is_valid():
            try:
                consent = validate_password_purpose_consent(dict(form.cleaned_data))
                become_independent_with_password(request, email=form.cleaned_data["email"], password=form.cleaned_data["password"], password_consent=consent,
                    account_capacity=request.POST.get("account_capacity"), account_notice_version=request.POST.get("account_notice_version"), account_terms_consent=request.POST.get("account_terms_consent") == "on")
                return page(request, locale, "web/auth.html", auth_mode="independent", notice_key="independent_account_updated")
            except DomainError as exc:
                return page(request, locale, "web/auth.html", status=exc.status, auth_mode="independent", error_key="independent_account_unavailable")
        return page(request, locale, "web/auth.html", status=400, auth_mode="independent", error_key="invalid_input")
    return page(request, locale, "web/auth.html", auth_mode="independent")


@require_http_methods(["GET", "HEAD", "POST"])
@domain_view
def password_reset(request, locale):
    from accounts.services import request_password_reset
    if request.method == "POST":
        form = EmailForm(request.POST)
        if not form.is_valid():
            return page(request, locale, "web/auth.html", status=400, auth_mode="reset", error_key="invalid_input", values=request.POST)
        request_password_reset(form.cleaned_data["email"], return_path=safe_return(request.POST.get("return_to"), locale))
        return page(request, locale, "web/auth.html", auth_mode="reset", notice_key="recovery_sent")
    return page(request, locale, "web/auth.html", auth_mode="reset")


@require_http_methods(["GET", "POST"])
@domain_view
def email_link(request, locale):
    from accounts.services import request_magic_signin
    from core.api import DomainError
    if not django_settings.FEATURES.get("email_link"):
        raise DomainError("feature_disabled", "Email sign-in is unavailable.", 409)
    if request.method == "POST":
        form = EmailForm(request.POST)
        if not form.is_valid():
            return page(request, locale, "web/auth.html", status=400, auth_mode="email-link", error_key="invalid_input", values=request.POST)
        request_magic_signin(form.cleaned_data["email"], locale=locale, return_path=safe_return(request.POST.get("return_to"), locale))
        return page(request, locale, "web/auth.html", auth_mode="email-link", notice_key="email_link_sent")
    return page(request, locale, "web/auth.html", auth_mode="email-link")


@require_http_methods(["GET", "HEAD", "POST"])
@token_response
@domain_view
def password_reset_confirm(request, locale, token):
    from accounts.services import confirm_password_reset
    from core.api import DomainError
    if request.method == "POST":
        try:
            from accounts.password_consent import validate_password_purpose_consent
            consent = validate_password_purpose_consent({"password_purpose_consent": request.POST.get("password_purpose_consent") == "on", "password_purpose_version": request.POST.get("password_purpose_version")})
            confirm_password_reset(token, request.POST.get("password", ""), password_consent=consent, request=request)
        except DomainError as exc:
            return page(request, locale, "web/auth.html", status=exc.status, auth_mode="reset-confirm", error_key="token_expired" if exc.code == "action_token_invalid" else "invalid_input")
        return page(request, locale, "web/auth.html", auth_mode="sign-in", notice_key="password_changed")
    return page(request, locale, "web/auth.html", auth_mode="reset-confirm")


@require_http_methods(["GET", "HEAD", "POST"])
@token_response
@domain_view
def verify_email(request, locale, token):
    from accounts.services import confirm_email_verification
    if request.method == "POST":
        confirm_email_verification(token, request=request)
        return page(request, locale, "web/auth.html", auth_mode="sign-in", notice_key="verified")
    return page(request, locale, "web/auth.html", auth_mode="verify")


def verify_landing(request):
    locale = request.GET.get("locale") or safe_return(request.GET.get("return_to")).split("/")[1]
    return verify_email(request, locale=locale, token=request.GET.get("token", ""))


def reset_landing(request):
    locale = request.GET.get("locale") or safe_return(request.GET.get("return_to")).split("/")[1]
    return password_reset_confirm(request, locale=locale, token=request.GET.get("token", ""))


@require_http_methods(["GET", "POST"])
def email_link_landing(request):
    locale = request.GET.get("locale") or safe_return(request.GET.get("return_to")).split("/")[1]
    return email_link_confirm(request, locale=locale, token=request.GET.get("token", ""))


@token_response
@domain_view
def email_link_confirm(request, locale, token):
    from core.api import DomainError
    if not django_settings.FEATURES.get("email_link"):
        raise DomainError("feature_disabled", "Email sign-in is unavailable.", 409)
    if request.method == "POST":
        from accounts.services import confirm_magic_signin
        try:
            destination = confirm_magic_signin(request, token)
        except DomainError as exc:
            return page(request, locale, "web/auth.html", status=exc.status, auth_mode="email-link-confirm", error_key="token_expired" if exc.code == "action_token_invalid" else "error")
        return HttpResponseRedirect(safe_return(destination, locale))
    return page(request, locale, "web/auth.html", auth_mode="email-link-confirm")


@require_POST
@member_required
@domain_view
def sign_out(request, locale):
    from accounts.services import logout_member
    logout_member(request)
    return HttpResponseRedirect(reverse("web:home", args=[locale]))


@require_GET
@member_required
@domain_view
def vault(request, locale):
    return page(request, locale, "web/vault.html", active_nav="vault", vault_tab=request.GET.get("tab", "saved"))


@require_GET
@member_required
@domain_view
def personal_list(request, locale, list_id):
    from library.services import catalog_cards
    choices = catalog_cards(locale="en", territory=trusted_territory(request)) + catalog_cards(locale="bn", territory=trusted_territory(request))
    return page(request, locale, "web/list.html", active_nav="vault", list_id=str(list_id), available_editions=choices[:500])


@require_GET
@member_required
@domain_view
def downloads(request, locale):
    return page(request, locale, "web/downloads.html", active_nav="vault", download_bootstrap={"enabled":django_settings.FEATURES.get("offline_text_audio",False)})


@require_GET
@member_required
@domain_view
def settings(request, locale):
    from datetime import timedelta
    from django.utils import timezone
    from django.utils.dateparse import parse_datetime
    from allauth.socialaccount.models import SocialAccount
    google_enabled = django_settings.FEATURES.get('google_oauth', False)
    try:
        stamp = parse_datetime(request.session.get('reauthenticated_at', ''))
    except (TypeError, ValueError):
        stamp = None
    fresh_until = (stamp + timedelta(minutes=5)).timestamp() * 1000 if stamp and timezone.is_aware(stamp) and timedelta(0) <= timezone.now() - stamp <= timedelta(minutes=5) else 0
    return page(request, locale, "web/settings.html", active_nav="vault", support_configured=bool(django_settings.SUPPORT_EMAIL), account_bootstrap={
        "staff": request.user.is_staff, "google_enabled": google_enabled,
        "google_linked": google_enabled and SocialAccount.objects.filter(user=request.user, provider='google').exists(),
        "fresh_until": fresh_until,
    })


PASS_ANCHORS = [
    {"name": "Storytel", "price": "INR 149/month", "source_url": "https://www.storytel.com/in"},
    {"name": "Kuku FM", "price": "INR 899/year", "source_url": "https://inc42.com/buzz/after-2-5-mn-paid-subscribers-kuku-fm-25-mn-fuel-expansion/"},
    {"name": "SpeakX", "price": "about INR 300/month", "source_url": "https://www.magzter.com/de/stories/newspaper/Mint-Ahmedabad/STARTUPS-HELP-SMALLTOWN-INDIA-BREAK-BIGCITY-ENGLISH-BARRIER"},
]


def _rupees(minor):
    """Minor units as shown in the Pass wording (INR, USD, GBP): 9900 -> 99, 12950 -> 129.50, 399 -> 3.99."""
    return f"{minor // 100}" if minor % 100 == 0 else f"{minor // 100}.{minor % 100:02d}"


def _market_plans(market):
    """{unit: BillingPlan or None} of the latest offer versions a market sells (India: the founding plans)."""
    from billing.founding import latest_founding_plans
    from billing.market_pass import latest_market_plans
    return latest_founding_plans() if market == "IN" else latest_market_plans(market)


def _plans_open_for_qualifier(user, plans):
    """Free access on: the market's latest plans are switched on test-only offers this member may buy (the one purchase
    gate, billing.gates.is_sandbox_qualifier: the owner's staff account in test/sandbox mode only)."""
    from billing.gates import is_sandbox_qualifier
    from django.utils import timezone
    now = timezone.now()
    return all(p is not None and p.merchant_approved_at is not None and p.offer.approved and p.offer.active
               and (p.offer.expires_at is None or p.offer.expires_at > now) and is_sandbox_qualifier(user, p.offer)
               for p in plans.values())


def _market_price_minor(user, market, plans):
    """{unit: price_minor} the member would pay. India: `founding.offer_for`, so a returning founding member sees the
    price-locked version they keep (spec 3.3); US/GB: the latest offers (`market_prices`)."""
    from billing.founding import offer_for
    from billing.market_pass import market_prices
    if market != "IN":
        return market_prices(market)
    if getattr(user, "is_authenticated", False):
        try:
            offers = {unit: offer_for(user, unit) for unit in plans}
        except DomainError:
            return None
        return {unit: o.price_minor for unit, o in offers.items()} if all(o.currency == "INR" for o in offers.values()) else None
    return founding_prices()


def _listed_qualifier(user):
    """Free access on: the owner's staff account listed in MAISON_SANDBOX_QUALIFIERS (owner answer O3). It may declare
    a residence and, once a test-only offer is switched on for a run, see that market's Pass; everyone else keeps the
    free page. Buying still passes the one purchase gate per offer."""
    if not getattr(django_settings, "FREE_ACCESS_ENABLED", False) or not getattr(user, "is_authenticated", False):
        return False
    if not (user.is_active and user.is_staff and getattr(user, "is_verified", False)):
        return False
    email = (getattr(user, "email", "") or "").strip().casefold()
    return bool(email) and email in getattr(django_settings, "MAISON_SANDBOX_QUALIFIERS", frozenset())


def pass_market(request):
    """The Pass page's market context (spec section 8; Task 9 interfaces).

    market_state: 'free' (free access on: today's free page), 'declare' (no residence yet and the edge country is a
    paid market), 'edge_mismatch' (residence differs from the trusted edge country: no price), 'no_paid_plan' (no paid
    plan in that country), 'open' (prices shown: the plans can be bought now) or 'closed'. While free access is on,
    only a listed sandbox qualifier sees anything but 'free'. A signed-out visitor is shown the paid market of the
    edge country, as before; buying still needs a declared residence (checkout re-checks it).
    """
    from billing.markets import MARKETS
    from billing.market_pass import market_plans_open
    user = request.user
    edge = trusted_territory(request)
    free = getattr(django_settings, "FREE_ACCESS_ENABLED", False)
    qualifier = _listed_qualifier(user)
    paid = [code for code in MARKETS if code in django_settings.MAISON_PAID_MARKETS
            and code in django_settings.MAISON_SERVICE_TERRITORIES and code in MARKETS]
    result = {"market": None, "market_state": "free", "market_prices": None, "qualifier": qualifier, "residence": None,
              "residence_options": [{"code": code, "key": f"residence_option_{code}"} for code in paid], "subscription_running": False}
    if free and not qualifier:
        return result
    market, state = None, "no_paid_plan"
    if getattr(user, "is_authenticated", False):
        from accounts.models import BillingResidence
        residence = result["residence"] = BillingResidence.objects.filter(user_id=user.pk).first()
        if residence is None:
            state = "declare" if edge in paid else "no_paid_plan"
        elif residence.country != edge:
            state = "edge_mismatch"
        elif residence.country in paid:
            market = residence.country
    elif edge in paid:
        market = edge
    if market is not None:
        plans = _market_plans(market)
        if free:
            state = "open" if _plans_open_for_qualifier(user, plans) else "free"
        else:
            state = "open" if (founding_plans_open() if market == "IN" else market_plans_open(market)) else "closed"
        if state == "open":
            minor = _market_price_minor(user, market, plans)
            if minor and set(minor) == {"month", "year"}:
                result["market_prices"] = {unit: _rupees(value) for unit, value in minor.items()}
            else:
                state = "closed"
        if market != "IN" and getattr(user, "is_authenticated", False):
            # One Pass subscription at a time (checkout refuses a second): say so instead of offering one.
            from billing.paddle_lifecycle import RUNNING
            from billing.subscription_models import Subscription
            result["subscription_running"] = Subscription.objects.filter(user_id=user.pk, provider="paddle", status__in=RUNNING).exists()
    result.update(market=market, market_state=state)
    return result


def _offer_card_terms():
    """{currency: lines} each purchasable Pass card carries, server-rendered from the offer's market (Task 9 fix): the
    market's tax line, the price lock (owner answer O2) and, for Paddle, the seller line. The island shows a Paddle card
    as buyable only when its currency has these lines."""
    from billing.markets import MARKETS
    tax = {"IN": "pass_in_once", "US": "pass_us_tax", "GB": "pass_gb_tax"}
    terms = {}
    for code, (provider, currency) in MARKETS.items():
        if provider == "xendit":
            # Maison is the seller: the line states exactly the owner-configured tax (never a default); no configuration,
            # no line, and the card is then not buyable (the client fails closed).
            from billing.xendit import tax_config
            try:
                configured = tax_config(code)
            except DomainError:
                continue
            name = "GST" if code == "SG" else "VAT"
            terms[currency] = {"tax": text("pass_xendit_tax").format(name=name, rate=f"{configured['rate_bps'] / 100:g}%"), "lock": text("price_lock")}
            continue
        lines = {"tax": text(tax[code]), "lock": text("price_lock")}
        if provider == "paddle":
            lines["seller"] = text("paddle_seller")
        terms[currency] = lines
    return terms


def _purchasable_offer_exists(request):
    """True when the offers list (`/commerce/offers`: the same `eligible` check) would show this member any offer."""
    if not getattr(request.user, "is_authenticated", False):
        return False
    from billing.checkout import eligible
    from billing.models import Offer
    for row in Offer.objects.filter(active=True, approved=True).select_related("edition__live_revision")[:100]:
        try:
            eligible(request.user, row, trusted_territory(request))
        except DomainError:
            continue
        return True
    return False


def in_app_membership(request,locale):
    """Store apps never sell: say where membership lives, with no price, offer or purchase link."""
    return page(request,locale,"web/in_app_membership.html",active_nav="")


@require_GET
@domain_view
def pass_page(request, locale):
    if getattr(request,"in_app",False):return in_app_membership(request,locale)
    destination = safe_return(request.GET.get("return_to"),locale) if request.GET.get("return_to") else reverse("web:explore",args=[locale])
    context = pass_market(request)
    residence = context.pop("residence")
    if request.user.is_authenticated:
        from core.models import PassInterest
        context["pass_interest"] = PassInterest.objects.filter(user=request.user).first()
    from accounts.residence import current_notice_version
    bootstrap = {"return_path": safe_return(request.GET.get("return_to"), locale), "market": context["market"],
                 "market_state": context["market_state"], "free_access": context["market_state"] == "free",
                 "subscription_running": context["subscription_running"],
                 "residence_version": residence.version if residence else 0, "notice_version": current_notice_version()}
    # Closed market: offers are listed only when one can actually be bought (each card then carries its market's
    # lines); otherwise the page says the Pass is not on sale here.
    context["pass_closed"] = context["market_state"] == "closed" and not _purchasable_offer_exists(request)
    bootstrap.update(offer_terms=_offer_card_terms(), list_offers=context["market_state"] == "open"
                     or (context["market_state"] == "closed" and not context["pass_closed"]))
    india = context["market"] == "IN" and context["market_state"] == "open"
    return page(request, locale, "web/pass.html", active_nav="pass", free_return_path=destination, **context,
                founding_open=india, founding_prices=context["market_prices"] if india else None, anchors=PASS_ANCHORS,
                commerce_bootstrap=bootstrap)


def _lessons_done(request, tracks):
    """How many lessons the member has finished in each of these tracks, counted as the track page counts them. Only the new design shows it."""
    if active_design(request) != "tt" or not request.user.is_authenticated or not tracks:
        return {}
    from learning.models import LessonCompletion
    from learning.services import completion_is_current
    done = {}
    for record in LessonCompletion.objects.filter(user=request.user, lesson__track_id__in=[track["track_id"] for track in tracks]).select_related("lesson__quiz"):
        if completion_is_current(record, record.lesson):
            track_id = str(record.lesson.track_id)
            done[track_id] = done.get(track_id, 0) + 1
    return done


@require_GET
@domain_view
def learn(request, locale):
    request.user.request_territory = trusted_territory(request)
    from learning.services import tracks_page
    result=tracks_page(request,request.user,request.GET.get("content_locale") or None)
    return page(request, locale, "web/learn.html", tracks=result["items"], lessons_done=_lessons_done(request, result["items"]), next_cursor=result["next_cursor"], active_nav="learn", allow_index=not django_settings.LOCAL and not request.GET)


@require_GET
@domain_view
def track(request, locale, track_id):
    request.user.request_territory = trusted_territory(request)
    from learning.services import track_detail, interview_questions_page
    data = track_detail(request.user, track_id)
    result = interview_questions_page(request,request.user,track_id) if data.get("kind") == "sde_interview" and data.get("access") != "locked" else {"items":[],"next_cursor":None}
    from learning.classroom import is_teacher
    earned = data.get("certificate") or {}
    badge_state = {"badge_id": earned.get("certificate_id"), "eligible": bool(earned.get("eligible"))}
    done = sum(item["completed"] for item in data["lessons"])
    next_lesson_id = next((item["lesson_id"] for item in data["lessons"] if not item["completed"]), None) if done else None
    return page(request, locale, "web/track.html", track=data, lessons_done=done, next_lesson_id=next_lesson_id, badge=badge_state, questions=result["items"], next_cursor=result["next_cursor"], active_nav="learn", teacher=is_teacher(request.user))


def _require_reviewer(user):
    if not (user.is_authenticated and user.is_active and user.is_staff and user.is_verified and user.has_perm("operations.decide_review")):
        raise Http404


def _read_review_json(ref):
    """Parsed JSON of a queued review file (bounded), or None when missing, unreadable or too large."""
    from operations import review
    path = review._resolve(ref) if isinstance(ref, str) else None
    try:
        if path is None or not path.is_file() or path.stat().st_size > 2_000_000:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _review_detail(item, locale):
    """What the owner needs to see to decide one item; read at view time from the bound file or bundle."""
    from operations import review
    summary = item.summary or {}
    if item.kind == "post":
        manifest = _read_review_json(summary.get("bundle_manifest"))
        social = next((d for d in (manifest or {}).get("social") or [] if isinstance(d, dict)
                       and f"{d.get('platform')}:{d.get('account_id')}" == summary.get("destination_key")), {})
        video = next((a for a in (manifest or {}).get("assets") or [] if isinstance(a, dict)
                      and a.get("id") == social.get("video_asset_id")), {})
        return {"bundle": summary.get("bundle_manifest"), "asset_root": summary.get("asset_root"),
                "video": video.get("path"), "caption_title": social.get("title"),
                "caption": (social.get("description") or "")[:280], "unreadable": manifest is None}
    detail = {"changed": review._file_sha256(item.ref) != item.sha256}
    if item.kind == "clearance":
        record = _read_review_json(item.ref)
        detail.update(unreadable=record is None, status=(record or {}).get("status"),
                      territories=(record or {}).get("territories") or [], formats=(record or {}).get("formats") or [])
    elif item.kind == "cover":
        detail.update({side: reverse("web:staff-review-cover", args=[locale, item.pk, side]) for side in ("front", "back")})
    elif item.kind == "edition":
        record = _read_review_json(item.ref) or {}
        detail.update(method=record.get("method"), model=record.get("model"), translated_from=record.get("translated_from"),
                      language=(record.get("edition") or {}).get("language"))
    return detail


@require_GET
@domain_view
def staff_review_cover(request, locale, item_id, side):
    """Staff-only view of a queued cover pair, served only while it is exactly the bytes cover_provenance.json names."""
    _require_reviewer(request.user)
    from django.http import HttpResponse
    from operations import review
    from operations.models import ReviewItem
    item = ReviewItem.objects.filter(pk=item_id, kind="cover").first()
    if item is None or side not in ("front", "back") or review._file_sha256(item.ref) != item.sha256:
        raise Http404
    provenance = _read_review_json(item.ref) or {}
    expected = (((provenance.get("sides") or {}).get(side) or {}).get("delivery") or {}).get("sha256")
    path = review._resolve(item.ref).parent / f"{side}.jpg"
    try:
        raw = path.read_bytes() if path.is_file() and path.stat().st_size <= 10_000_000 else None
    except OSError:
        raw = None
    if raw is None or not expected or hashlib.sha256(raw).hexdigest() != expected:
        raise Http404
    response = HttpResponse(raw, content_type="image/jpeg")
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@require_http_methods(["GET", "POST"])
@domain_view
def staff_review(request, locale):
    """Monday review page. Signed-out visitors go to sign-in and come back; a signed-in account without the review
    permission gets a 403 that says so. POST decides the ticked items, then redirects (PRG)."""
    user = request.user
    if not user.is_authenticated:
        return HttpResponseRedirect(reverse("web:sign-in", args=[locale]) + "?" + urlencode(
            {"return_to": safe_return(reverse("web:staff-review", args=[locale]), locale)}))
    if not (user.is_active and user.is_staff and user.is_verified and user.has_perm("operations.decide_review")):
        return page(request, locale, "web/staff_review.html", status=403, review_denied=True, groups=[])
    from core.api import DomainError
    from operations import review
    from operations.models import ReviewItem
    error, changed_refs, status = None, [], 200
    if request.method == "POST":
        ids = []
        for raw in request.POST.getlist("item"):
            try:
                ids.append(UUID(raw))
            except ValueError:
                pass
        try:
            count = review.decide(user, ids, request.POST.get("decision", "")) if ids else 0
            return HttpResponseRedirect(reverse("web:staff-review", args=[locale]) + "?" + urlencode({"decided": count}))
        except DomainError as exc:
            error = {"REVIEW_ITEM_CHANGED": "review_changed"}.get(exc.code, "error")
            changed_refs = (exc.details or {}).get("refs", [])
            status = exc.status
    notice = None
    if request.method == "GET" and "decided" in request.GET:
        decided = request.GET["decided"]
        notice = {"count": int(decided)} if decided.isdigit() and int(decided) > 0 else {"count": 0}
    selected = request.GET.get("select", "")
    groups = [{"kind": kind, "selected": selected == kind,
               "items": [{"item": item, "detail": _review_detail(item, locale)}
                         for item in ReviewItem.objects.filter(status="pending", kind=kind).order_by("created_at")]}
              for kind, _ in ReviewItem.KINDS]
    return page(request, locale, "web/staff_review.html", status=status, groups=[g for g in groups if g["items"]],
                review_error=error, changed_refs=changed_refs, review_notice=notice)


@require_GET
@member_required
@domain_view
def classroom(request, locale, edition_id, unit_id):
    from learning.classroom import open_classroom
    from library.services import edition_units
    document = open_classroom(request.user, edition_id, unit_id, trusted_territory(request))
    units = edition_units(edition_id, territory=trusted_territory(request), user=request.user)
    index = next((i for i, u in enumerate(units) if u["unit_id"] == str(unit_id)), 0)
    step = lambda i: reverse("web:classroom", args=[locale, edition_id, units[i]["unit_id"]]) if 0 <= i < len(units) else None
    return page(request, locale, "web/classroom.html", document=document, edition=document["edition"],
                previous_unit_url=step(index - 1), next_unit_url=step(index + 1), focused=True, active_nav="explore")


@require_GET
@member_required
@domain_view
def worksheet(request, locale, track_id):
    from django.http import HttpResponse
    from learning.classroom import require_teacher
    from learning.worksheet import render
    require_teacher(request.user)
    answers = request.GET.get("answers") == "1"
    response = HttpResponse(render(track_id, answers=answers), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="earnalism-{"answer-key" if answers else "worksheet"}-{track_id}.pdf"'
    response["Cache-Control"] = "private, no-store"
    return response


def _badge_view_data(data):
    """The public badge fields under badge names. The service keeps its own names; pages and the SVG see these."""
    return {"badge_id": data["certificate_id"], "display_name": data["display_name"], "track_id": data["track_id"],
            "track_title": data["track_title"], "track_locale": data["track_locale"],
            "lessons_completed": data["lessons_completed"], "issued_at": data["issued_at"]}


@require_POST
@member_required
@domain_view
def badge_issue(request, locale, track_id):
    request.user.request_territory = trusted_territory(request)
    from learning.services import issue_certificate
    earned = issue_certificate(request.user, track_id, request.POST.get("display_name", ""))
    return HttpResponseRedirect(reverse("web:badge", args=[locale, earned.id]))


@require_GET
@domain_view
def badge(request, locale, badge_id):
    from learning.services import certificate_public
    data = certificate_public(badge_id)
    owner = data.pop("owner_id")
    own = request.user.is_authenticated and owner == request.user.pk
    return page(request, locale, "web/badge.html", badge=_badge_view_data(data), own_badge=own,
                share_url=django_settings.PUBLIC_BASE_URL.rstrip("/") + request.path, active_nav="learn")


@require_GET
def badge_svg(request, locale, badge_id):
    """The badge as a standalone image: the public page's data and nothing else, cacheable for a few minutes."""
    from learning.services import certificate_public
    if locale not in ("en", "bn"):
        raise Http404
    try:
        data = certificate_public(badge_id)
    except DomainError:
        raise Http404
    from .badge import render_for_data
    response = HttpResponse(render_for_data(_badge_view_data(data), standalone=True), content_type="image/svg+xml; charset=utf-8")
    response["Cache-Control"] = "public, max-age=300"
    response["X-Content-Type-Options"] = "nosniff"
    response["X-Robots-Tag"] = "noindex"
    response["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    response["Content-Language"] = "en"
    return response


@require_POST
@member_required
@domain_view
def badge_withdraw(request, locale, badge_id):
    from learning.services import withdraw_certificate
    withdraw_certificate(request.user, badge_id)
    return HttpResponseRedirect(reverse("web:learn", args=[locale]))


def legacy_badge_redirect(request, locale, target, **kwargs):
    """Old certificate addresses: 301 for a page view, 308 for a form post so it is not turned into a GET."""
    if locale not in ("en", "bn"):
        raise Http404
    url = reverse(f"web:{target}", args=[locale, *kwargs.values()])
    if request.method in ("GET", "HEAD"):
        return HttpResponsePermanentRedirect(url)
    response = HttpResponse(status=308)
    response["Location"] = url
    return response


@require_GET
@domain_view
def lesson(request, locale, lesson_id):
    request.user.request_territory = trusted_territory(request)
    from learning.services import lesson_detail, quiz_public
    data = lesson_detail(request.user, lesson_id)
    quiz = quiz_public(request.user, data["quiz_id"]) if data.get("quiz_id") else None
    return page(request, locale, "web/lesson.html", lesson=data, quiz=quiz, active_nav="learn")


@require_GET
@domain_view
def interview(request, locale):
    request.user.request_territory = trusted_territory(request)
    from learning.services import tracks_page
    result = tracks_page(request,request.user,request.GET.get("content_locale") or None,kind="sde_interview")
    return page(request, locale, "web/learn.html", tracks=result["items"], lessons_done=_lessons_done(request, result["items"]), next_cursor=result["next_cursor"], interview=True, active_nav="learn")


def catalog_payload(request, locale, endpoint, api_path=None, **kwargs):
    """Reuse the existing public catalog boundary without a loopback HTTP request."""
    from core.api import DomainError
    catalog_request=copy(request)
    catalog_request.GET=request.GET.copy()
    if locale:catalog_request.GET["locale"]=locale
    else:catalog_request.GET.pop("locale",None)
    catalog_request.GET["territory"]=trusted_territory(request)
    if api_path:
        catalog_request.path = catalog_request.path_info = api_path
    response=endpoint(catalog_request,**kwargs)
    data=json.loads(response.content)
    if response.status_code>=400:
        raise DomainError(data.get("code","not_found"),"Catalog destination unavailable.",response.status_code)
    return data


def public_preview_data(request, edition, *, required=False):
    """Reuse the public boundary; never infer a sample from a full audio asset."""
    from core.api import DomainError
    from library.services import edition_detail
    from library.views import preview
    try:
        if "edition_revision_id" not in edition:
            edition = edition_detail(edition["edition_id"], territory=trusted_territory(request), user=request.user)
        if not edition.get("published_at"):
            raise DomainError("preview_unavailable", "This preview is unavailable.", 404)
        sample_request = copy(request)
        sample_request.GET = QueryDict("", mutable=True)
        revision = edition["edition_revision_id"]
        return catalog_payload(sample_request, edition["locale"], preview, api_path=f"/api/v1/content/previews/{revision}", revision_id=revision)
    except DomainError:
        if required:
            raise
        return {}


@require_GET
@domain_view
def collection(request, locale, collection_id):
    from library.views import collection as endpoint
    data=catalog_payload(request,request.GET.get("content_locale"),endpoint,collection_id=collection_id)
    from library.services import translation_marks
    cards=translation_marks(data["items"],territory=trusted_territory(request))
    if active_design(request)=="tt":
        cards=_with_reading_details(cards)
    return page(request,locale,"web/collection.html",collection=data,cards=cards,content_locale=request.GET.get("content_locale", ""),active_nav="explore")


@require_GET
@domain_view
def series(request, locale, slug=None):
    from library.views import collections as index, collection as detail
    if slug:
        from library.collections import collection_detail,series_member_state,get_collection,canonical_series_slug
        from urllib.parse import urlencode
        collection=get_collection(slug,series_only=True)
        if slug!=collection.slug:
            destination=reverse("web:series-detail",args=[locale,collection.slug])
            if request.GET:destination+="?"+request.GET.urlencode()
            return HttpResponseRedirect(destination)
        data=collection_detail(request,slug,request.GET.get("content_locale") or None,trusted_territory(request),series_only=True)
        if data.get("kind")!="series":
            raise Http404
        state=series_member_state(request.user,collection,request.GET.get("content_locale") or None,trusted_territory(request),cards=data["items"])
        states={}
        for item in (state or {}).get('items',[]):
            item['resume_url']=None
            for progress in item['progress']:
                loc=progress.get('location') or {}
                if not loc.get('unit_id'):continue
                if progress['format']=='reader':
                    item['resume_url']=reverse('web:reader',args=[locale,item['edition_id'],loc['unit_id']])+'?'+urlencode({'anchor':loc.get('anchor_id',''),'offset':loc.get('offset_chars',0)})
                elif progress['format']=='audio' and django_settings.FEATURES.get('audio'):
                    item['resume_url']=reverse('web:play',args=[locale,item['edition_id']])+'?'+urlencode({'unit_id':loc['unit_id'],'position_ms':loc.get('position_ms',0),'mode':'audio'})
                if item['resume_url']:break
            states[item['edition_id']]=item
        return page(request,locale,"web/series.html",collection=data,cards=data["items"],series_progress=states,content_locale=request.GET.get("content_locale", ""),active_nav="series")
    from library.collections import list_collections
    data=list_collections(request,request.GET.get("content_locale") or None,trusted_territory(request),kind="series")
    return page(request,locale,"web/series.html",collections=[item for item in data["items"] if item.get("kind")=="series"],next_cursor=data["next_cursor"],active_nav="series")


PLAY_MODES = ("film", "audio")
UNENTITLED = {"entitlement_required", "access_denied", "email_verification_required"}


def _uuid_or_none(value):
    try:
        return UUID(str(value)) if value else None
    except ValueError:
        return None


def _reviewing_draft(user, edition):
    """True only for a draft reviewer (can_review_draft) on a revision that is not live: the staff film check."""
    from library.models import Revision
    from library.services import _live, can_review_draft
    revision = Revision.objects.filter(pk=edition["edition_revision_id"]).first()
    return bool(revision and not _live(revision) and can_review_draft(user, revision))


def _play_preferences(user):
    """The member's Preferences row, created on first use. Two tabs opening at once can both miss the row;
    the loser of the insert race re-reads the winner's row instead of failing the page."""
    from django.db import IntegrityError, transaction
    from accounts.models import Preferences
    row = Preferences.objects.filter(user=user).first()
    if row is not None:
        return row
    try:
        with transaction.atomic():
            return Preferences.objects.create(user=user)
    except IntegrityError:
        return Preferences.objects.get(user=user)


def _film_bootstrap(request, locale, edition, unit_id=None):
    """Today's film page bootstrap (formerly video()), or None when the title has no published film.
    The one exception is a staff reviewer opening a draft film with an explicit ?mode=film, as /watch/ allowed.
    A refused grant reports entitled False with its reason instead of raising. A path unit_id wins over ?unit_id."""
    edition_id = edition["edition_id"]
    film_ready = story_modes_ready(edition)[1]
    staff_draft = (not film_ready and request.GET.get("mode") == "film" and media_formats_ready(edition)[1]
                   and _reviewing_draft(request.user, edition))
    if not (film_ready or staff_draft):
        return None
    boot={"edition_id":str(edition_id),"edition_revision_id":edition["edition_revision_id"],"title":edition["title"],"locale":edition["locale"],"enabled":False,"title_url":reverse("web:title",args=[locale,edition_id]),"authenticated":request.user.is_authenticated,"entitled":True,"reason":None,"draft_review":staff_draft}
    from core.api import DomainError
    from library.models import Asset
    from library.services import authorize_revision
    from library.stream import customer_host
    from django.db.models import F
    from core.pagination import paginate_queryset
    from reader.models import Progress
    try:
        revision = authorize_revision(request.user, edition["edition_revision_id"], "video", territory=trusted_territory(request))
        from library.services import video_provider
        provider = video_provider()
        rows = Asset.objects.filter(revision=revision, kind="video", provider=provider, state="ready", unit__isnull=False, duration_ms__gt=0).select_related("unit").annotate(video_ordinal=F("unit__ordinal"))
        if provider == "stream":
            rows = rows.filter(duration_ms=F("unit__duration_ms"))
        selected = None
        # A malformed ?asset or ?unit_id is treated as absent, never as a 404 for the whole page.
        wanted_asset = _uuid_or_none(request.GET.get("asset"))
        wanted_unit = unit_id or _uuid_or_none(request.GET.get("unit_id"))
        if wanted_asset:
            selected = rows.filter(pk=wanted_asset).first()
        elif wanted_unit:
            selected = rows.filter(unit_id=wanted_unit).order_by("id").first()
        else:
            saved = Progress.objects.filter(user=request.user, edition_id=edition_id, revision=revision, format="video").values_list("location", flat=True).first()
            if isinstance(saved, dict) and saved.get("unit_id"):
                selected = rows.filter(unit_id=saved["unit_id"]).order_by("id").first()
        chapter_page = paginate_queryset(request, rows, "video-chapters:"+str(revision.id), ordering="video_ordinal", maximum=100)
        assets = chapter_page["items"]
        if selected is not None and all(asset.id != selected.id for asset in assets):
            assets = [selected, *assets]
        captioned = set(Asset.objects.filter(revision=revision, kind="video_captions", state="ready", unit_id__in=[asset.unit_id for asset in assets]).values_list("unit_id", flat=True))
        # The episode cue list (contracts/film-episodes.schema.json) passes through unchanged, or both keys are null:
        # a film without one, or whose stored list no longer fits the asset, plays exactly as before (episodic films §7.4).
        from library.film_episodes import episodes_for
        cues = {asset.id: episodes_for(asset) or {} for asset in assets}
        chapters = [{"asset_id":str(asset.id), "unit_id":str(asset.unit_id), "duration_ms":asset.duration_ms, "title":asset.unit.title, "provider":asset.provider,
                     "sha256":asset.sha256 if asset.provider == "r2" else None,
                     "captions_url":f"/api/v1/content/video-captions/{asset.id}" if asset.provider == "r2" and asset.unit_id in captioned else None,
                     "episodes":cues[asset.id].get("episodes"), "acts":cues[asset.id].get("acts")} for asset in assets]
        boot["next_cursor"] = chapter_page["next_cursor"]
        if chapters:
            boot.update(enabled=True, chapters=chapters, asset_id=chapters[0]["asset_id"], unit_id=chapters[0]["unit_id"], duration_ms=chapters[0]["duration_ms"])
            if provider == "stream":
                boot["stream_customer_host"] = customer_host()
            if selected:
                boot["start_asset_id"] = str(selected.id)
                # The reader's switch opens the film at the mapped place: an integer within the film.
                raw_start = request.GET.get("position_ms", "")
                if raw_start.isascii() and raw_start.isdigit() and len(raw_start) <= 12:
                    boot["start_ms"] = min(int(raw_start), selected.duration_ms)
    except DomainError as exc:
        if exc.code not in UNENTITLED:
            raise
        boot.update(entitled=False, reason=exc.code)
    if "reader" in edition["formats"]:
        boot["reader_url"]=reverse("web:reader-start",args=[locale,edition_id])
        boot["reader_unit_url"]=reverse("web:reader",args=[locale,edition_id,UUID(int=0)]).replace(str(UUID(int=0)),"{unit_id}")
    if story_modes_ready(edition)[0]:
        boot["player_url"]=reverse("web:play",args=[locale,edition_id])+"?"+urlencode({"mode":"audio"})
    return boot


@require_GET
@member_required
@domain_view
def checkout(request,locale,order_id):
    if getattr(request,"in_app",False):return in_app_membership(request,locale)
    from billing.models import Order
    order=Order.objects.filter(pk=order_id,user=request.user).first()
    if not order:
        raise Http404
    from billing.gates import is_sandbox_qualifier
    # Free access on: only the sandbox qualifier's own test-only order keeps its payment step (the one purchase gate).
    free=getattr(django_settings,"FREE_ACCESS_ENABLED",False) and not is_sandbox_qualifier(request.user,order.offer)
    return page(request,locale,"web/checkout.html",active_nav="pass",free_access=free,commerce_bootstrap={"order_id":str(order_id),"return_path":safe_return(order.return_path,locale),"free_access":free})


@require_GET
@domain_view
def system_state(request,locale,state):
    states={"404":("not_found",404),"maintenance":("maintenance",503),"error":("error",503)}
    if state not in states:
        raise Http404
    key,status=states[state]
    return error_page(request,locale,key,status)


@require_GET
@domain_view
def question(request, locale, track_id, question_id):
    request.user.request_territory = trusted_territory(request)
    from learning.services import interview_question, track_detail
    question = interview_question(request.user, track_id, question_id)
    return page(request, locale, "web/question.html", question=question, track=track_detail(request.user, track_id), active_nav="learn")


@require_GET
@domain_view
def unavailable(request, locale):
    return page(request, locale, "web/status.html", status=410, error_key="not_available")


@require_GET
@domain_view
def audio_preview(request, locale, edition_id):
    from core.api import DomainError
    from library.services import edition_detail
    if not django_settings.FEATURES.get("audio"):
        raise DomainError("preview_unavailable", "This preview is unavailable.", 404)
    edition = edition_detail(edition_id, territory=trusted_territory(request), user=request.user)
    sample = public_preview_data(request, edition, required=True)
    clip = sample.get("audio")
    if not clip or not clip.get("unit_id"):
        raise DomainError("preview_unavailable", "This preview is unavailable.", 404)
    full_player_url = reverse("web:play", args=[locale, edition_id]) + "?" + urlencode({"unit_id": clip["unit_id"], "mode": "audio"})
    bootstrap = {"edition_id": str(edition_id), "edition_revision_id": edition["edition_revision_id"],
                 "title": edition["title"], "locale": edition["locale"], "preview": clip,
                 "chapters": [{key: clip[key] for key in ("asset_id", "unit_id", "duration_ms", "sha256", "quality_kbps")} | {"title": text("listen_sample", locale)}],
                 "reader_url": reverse("web:reader-start", args=[locale, edition_id]), "reader_available": False,
                 "authenticated": request.user.is_authenticated, "free_access":getattr(django_settings,"FREE_ACCESS_ENABLED",False), "full_player_url": full_player_url,
                 "title_url": reverse("web:title", args=[locale, edition_id]),
                 "sign_in_url": reverse("web:sign-in", args=[locale]) + "?" + urlencode({"return_to": full_player_url}),
                 "pass_url": reverse("web:pass", args=[locale]) + "?" + urlencode({"return_to": full_player_url})}
    return page(request, locale, "web/player.html", edition=edition, bootstrap=bootstrap, active_nav="explore", focused=True, site_header=True, site_footer=True, stage_nav="audio", funnel_events=[funnel_event("preview_started", edition_id, "listen")] if edition.get("published_at") else None)


def _audio_bootstrap(request, locale, edition, unit_id=None):
    """Today's audio player bootstrap (formerly player()), or None when the title has no ready audio.
    A refused grant reports entitled False with its reason instead of raising."""
    from core.api import DomainError
    from library.services import media_chapters,catalog_card
    if not story_modes_ready(edition)[0]:
        return None
    edition_id=edition["edition_id"]
    try:
        chapters=media_chapters(request.user,edition["edition_revision_id"],territory=trusted_territory(request))
    except DomainError as exc:
        if exc.code not in UNENTITLED:
            raise
        return {"entitled":False,"reason":exc.code}
    if not chapters:
        return None
    bootstrap={"edition_id":str(edition_id),"edition_revision_id":edition["edition_revision_id"],"title":edition["title"],"locale":edition["locale"],"chapters":chapters,"reader_url":reverse("web:reader-start",args=[locale,edition_id]),"entitled":True,"reason":None}
    if edition.get("cover"):bootstrap.update(cover_url=edition["cover"]["url"],cover_width=edition["cover"]["width"],cover_height=edition["cover"]["height"])
    creators=catalog_card(edition_id,territory=trusted_territory(request),user=request.user).get("creators") or []
    if creators:bootstrap["author"]=", ".join(creators)
    wanted_unit=str(unit_id or request.GET.get("unit_id"))
    selected=next((chapter for chapter in chapters if chapter["asset_id"]==request.GET.get("asset") or chapter["unit_id"]==wanted_unit),None)
    if selected:
        try:start=max(0,min(selected["duration_ms"],int(request.GET.get("position_ms","0"))))
        except (TypeError,ValueError):start=0
        bootstrap.update(start_asset_id=selected["asset_id"],start_ms=start)
    bootstrap.update(reader_available="reader" in edition["formats"],authenticated=True,title_url=reverse("web:title",args=[locale,edition_id]),sign_in_url=reverse("web:sign-in",args=[locale])+"?"+urlencode({"return_to":request.get_full_path()}),pass_url=reverse("web:pass",args=[locale]))
    return bootstrap


def _initial_mode(*, audio_ready, film_ready, requested, low_data, remembered):
    """'film' | 'audio' (spec 4.2). Rule 1 (only one mode ready) first; then low data wins over every mode a
    server or link supplies; then an explicit ?mode, the remembered choice, and the default Film."""
    if audio_ready != film_ready:
        return "film" if film_ready else "audio"
    if low_data:
        return "audio"
    if requested in PLAY_MODES:
        return requested
    if remembered in PLAY_MODES:
        return remembered
    return "film"


def _save_data(request):
    return request.headers.get("Save-Data", "").strip().lower() == "on"


@require_GET
@member_required
@domain_view
def play(request, locale, edition_id, unit_id=None):
    """One Play story player (Film | Audio only) over today's audio and film bootstraps."""
    from library.services import edition_detail
    edition=edition_detail(edition_id,territory=trusted_territory(request),user=request.user)
    prefs=_play_preferences(request.user)
    audio=_audio_bootstrap(request,locale,edition,unit_id)
    film=_film_bootstrap(request,locale,edition,unit_id)
    if audio is None and film is None:
        return error_page(request,locale,"not_available",404)
    modes={name:{"ready":boot is not None,"entitled":bool(boot and boot["entitled"]),"reason":boot["reason"] if boot else None}
           for name,boot in (("film",film),("audio",audio))}
    ready=[mode for mode in modes.values() if mode["ready"]]
    any_entitled=any(mode["entitled"] for mode in ready)
    # Film is free (owner Q2): the Pass panel names audio, so it shows only when the audio mode is the one refused.
    audio_needs_pass=modes["audio"]["ready"] and modes["audio"]["reason"]=="entitlement_required"
    if not any_entitled and (not audio_needs_pass or any(mode["reason"]!="entitlement_required" for mode in ready)):
        return error_page(request,locale,next((mode["reason"] for mode in ready if mode["reason"]!="entitlement_required"),"entitlement_required"),403)
    requested=request.GET.get("mode")
    staff_draft=bool(film and film.get("draft_review"))
    low_data=bool(prefs.low_data_mode) or _save_data(request)
    playable={name:mode["ready"] and (mode["entitled"] or not any_entitled) for name,mode in modes.items()}
    initial=_initial_mode(audio_ready=playable["audio"],film_ready=playable["film"],requested=requested,
                          low_data=low_data and not staff_draft,remembered=prefs.play_mode)
    play_url=reverse("web:play",args=[locale,edition_id])
    pass_url=reverse("web:pass",args=[locale])+"?"+urlencode({"return_to":play_url})
    reader_url=reverse("web:reader-start",args=[locale,edition_id]) if "reader" in edition["formats"] else None
    bootstrap={"edition_id":str(edition_id),"edition_revision_id":edition["edition_revision_id"],"title":edition["title"],"locale":edition["locale"],
               "initial_mode":initial,"explicit_mode":requested in PLAY_MODES,"remembered_mode":prefs.play_mode,"low_data":low_data,
               "modes":modes,"audio":audio if audio and audio["entitled"] else None,"film":film if film and film["entitled"] else None,
               "reader_url":reader_url,"title_url":reverse("web:title",args=[locale,edition_id]),"pass_url":pass_url,"preferences_version":prefs.version}
    next_cursor=film.pop("next_cursor",None) if film else None
    # Checkout is on (the film end card's "Hear the full narration"): free access off and the Pass page can sell to this
    # member, by the same market rule the Pass page uses (episodic films §7.3; no new rule).
    bootstrap["checkout_on"]=not getattr(django_settings,"FREE_ACCESS_ENABLED",False) and pass_market(request)["market_state"]=="open"
    pass_panel={"message":text("play_part_of_pass",locale),"pass_url":pass_url,"reader_url":reader_url} if not any_entitled else None
    return page(request,locale,"web/play.html",edition=edition,text_source=_text_source(edition["edition_revision_id"]),bootstrap=bootstrap,next_cursor=next_cursor,pass_panel=pass_panel,pass_url=pass_url,
                play_part_of_pass=text("play_part_of_pass",locale),active_nav="explore",focused=True,site_header=True,site_footer=True,stage_nav="video" if initial=="film" else "audio")


def _redirect_to_play(request, locale, edition_id, unit_id=None, mode=None, preview=False, permanent=False):
    """Old /listen/ and /watch/ links: the whole query string is kept and mode is added only when it is missing.
    No access check here; /play/ does its own, so a redirect reveals nothing about a title."""
    from django.http import HttpResponsePermanentRedirect
    if locale not in ("en", "bn"):
        raise Http404
    if preview:
        target = reverse("web:play-preview", args=[locale, edition_id])
    elif unit_id is not None:
        target = reverse("web:play-unit", args=[locale, edition_id, unit_id])
    else:
        target = reverse("web:play", args=[locale, edition_id])
    query = request.META.get("QUERY_STRING", "")
    if mode and "mode" not in request.GET:
        query = query + ("&" if query else "") + urlencode({"mode": mode})
    if query:
        target += "?" + query
    return (HttpResponsePermanentRedirect if permanent else HttpResponseRedirect)(target)


@require_GET
def listen_redirect(request, locale, edition_id):
    return _redirect_to_play(request, locale, edition_id, mode="audio", permanent=False)


@require_GET
def listen_unit_redirect(request, locale, edition_id, unit_id):
    return _redirect_to_play(request, locale, edition_id, unit_id=unit_id, mode="audio", permanent=False)


@require_GET
def watch_redirect(request, locale, edition_id):
    return _redirect_to_play(request, locale, edition_id, mode="film", permanent=False)


@require_GET
def listen_preview_redirect(request, locale, edition_id):
    return _redirect_to_play(request, locale, edition_id, preview=True, permanent=False)


@require_GET
@domain_view
def offline_shell(request,locale):
    from copy import copy
    from django.contrib.auth.models import AnonymousUser
    public_request=copy(request)
    public_request.user=AnonymousUser()
    response=page(public_request,locale,"web/offline.html",download_bootstrap={"offline":True,"enabled":django_settings.FEATURES.get("offline_text_audio",False)})
    response["Cache-Control"]="public,max-age=0,must-revalidate"
    return response


@require_GET
def service_worker(request):
    import hashlib,json
    from pathlib import Path
    from django.http import HttpResponse
    root=Path(django_settings.BASE_DIR)/"static/maison"
    manifest=json.loads((root/"dist/manifest.json").read_text())
    from django.templatetags.static import static
    names=["maison/app.css","maison/app.js","maison/logo.png","maison/fonts/typography.css"]
    names += manifest["__assets"]
    theme=root/"peacock"
    if theme.is_dir():
        names += ["maison/peacock/"+path.relative_to(theme).as_posix() for path in theme.rglob("*.svg")]
        names += ["maison/peacock/tokens.css","maison/peacock/maison-theme.css"]
    # The two faces of the home hero stay with the home page: no other page, and no offline copy, downloads them.
    names += ["maison/fonts/"+path.name for path in (root/"fonts").glob("*.woff2") if path.name not in HOME_HERO_FONTS]
    names += ["maison/art/"+path.name for path in (root/"art").iterdir() if path.suffix in {".webp",".jpg"}]
    versioned={"maison/app.css","maison/app.js","maison/peacock/maison-theme.css"}
    digest=hashlib.sha256(str(getattr(django_settings,"STATIC_RELEASE_ID","")).encode())
    # What the offline page loads in the new design. By the setting alone: browsers share one worker script, so a staff
    # preview cookie must not decide what it keeps.
    if django_settings.MAISON_DESIGN=="tt":
        shell={"maison/room/room.css","maison/bf/bf.css","maison/tt/tt.css","maison/tt/player.css","maison/tt/forms.css","maison/tt/tt.js"}
        names += [*shell,"maison/room/handmade-paper.webp"]
        names += ["maison/tt/thread/"+path.name for path in (root/"tt/thread").glob("*.svg")]
        versioned |= shell
        digest.update(b"tt")
    assets=[]
    for name in sorted(set(names)):
        if not name.startswith("maison/") or ".." in name.split("/"):
            raise ValueError("Unknown public offline asset")
        raw=(Path(django_settings.BASE_DIR)/"static"/name).read_bytes()
        content_hash=hashlib.sha256(raw).hexdigest()
        digest.update(name.encode());digest.update(content_hash.encode())
        url=static(name)
        if name in versioned:url+="?v="+content_hash[:12]
        assets.append(url)
    assets += ["/en/offline/"]
    source=(root/"offline-worker.js").read_text()
    digest.update(json.dumps(assets).encode());digest.update(source.encode())
    version=digest.hexdigest()[:16]
    source=source.replace("__VERSION__",version).replace("__ASSETS__",json.dumps(assets)).replace("__ASSET_BASE__",json.dumps(static("")))
    response=HttpResponse(source,content_type="text/javascript")
    response["Cache-Control"]="no-cache";response["Service-Worker-Allowed"]="/"
    return response


def error_locale(request):
    return "bn" if request.path.startswith("/bn/") else "en"


def not_found(request, exception=None):
    return error_page(request,error_locale(request),"not_found",404)


def permission_denied(request, exception=None):
    return error_page(request,error_locale(request),"not_authorized",403)


def server_error(request):
    # Error rendering must survive a failed database or lazy session lookup.
    from django.contrib.auth.models import AnonymousUser
    safe_request=copy(request)
    safe_request.user=AnonymousUser()
    safe_request.session={}
    safe_request._messages=[]
    return error_page(safe_request,error_locale(request),"error",500)
