import re
from django import template
from web.i18n import text

register = template.Library()


@register.simple_tag(takes_context=True)
def ui(context, key, **values):
    value = text(key, context.get("ui_locale", "en"))
    return value.format(**values) if values else value


@register.simple_tag(takes_context=True)
def badge_emblem(context, badge, compact=False):
    """The inline-SVG emblem of a badge dict (public badge fields), or of a track when given a track dict."""
    from django.utils.safestring import mark_safe
    from web.badge import render_for_data
    return mark_safe(render_for_data(badge, ui_locale=context.get("ui_locale", "en"), compact=bool(compact)))


@register.simple_tag(takes_context=True)
def track_emblem(context, track):
    """A small text-free emblem for a track page, the same medallion the member's badge carries."""
    from django.utils.safestring import mark_safe
    from web.badge import render_for_data
    data = {"track_id": track["track_id"], "track_title": track["title"], "display_name": "", "track_locale": track.get("locale")}
    return mark_safe(render_for_data(data, ui_locale=context.get("ui_locale", "en"), compact=True))


@register.filter
def item(value, key):
    return value.get(key, "") if isinstance(value, dict) else ""


@register.simple_tag
def asset_version(name):
    """Content version prevents a browser from retaining an older UI client."""
    import hashlib
    from pathlib import Path
    from django.conf import settings
    return hashlib.sha256((Path(settings.BASE_DIR)/'static'/name).read_bytes()).hexdigest()[:12]


@register.simple_tag(takes_context=True)
def active_design(context):
    """The design for a page rendered outside web.views.page, such as the one for closed regions: "bf" or "tt"."""
    from web.design import active_design as design_of
    return design_of(context.get("request"))


@register.simple_tag
def island_script(name):
    """Only named build outputs become executable scripts; book bootstrap stays inert JSON."""
    import json
    from pathlib import Path
    from django.conf import settings
    from django.templatetags.static import static
    from django.utils.html import format_html
    manifest = json.loads((Path(settings.BASE_DIR) / "static/maison/dist/manifest.json").read_text())
    path = manifest.get(name)
    if not isinstance(path,str) or not path.startswith("maison/dist/") or ".." in path:
        raise ValueError("Unknown Maison interactive island")
    return format_html('<script type="module" src="{}"></script>', static(path))


BENGALI = re.compile("[\u0980-\u09ff]")
LATIN = re.compile("[A-Za-z]")


def script_language(value):
    """bn when the text is mainly Bengali script, en when mainly Latin, otherwise None.

    Author names come from Work.creators, which a translated edition shares with its source,
    so the edition's locale does not tell the language of the name.
    """
    text = ", ".join(map(str, value)) if isinstance(value, (list, tuple)) else str(value or "")
    bengali, latin = len(BENGALI.findall(text)), len(LATIN.findall(text))
    if bengali > latin:
        return "bn"
    if latin > bengali:
        return "en"
    return None


@register.simple_tag
def lang_attr(value):
    """A ` lang="…"` attribute from the script of the text itself, or nothing when unclear."""
    from django.utils.html import format_html
    language = script_language(value)
    return format_html(' lang="{}"', language) if language else ""


@register.filter
def mark_bengali(value):
    """A free text that may mix languages, with each Bengali run in a <span lang="bn">."""
    from django.utils.html import format_html, format_html_join
    pieces = re.split(r"([\u0980-\u09ff]+(?:[\s\u200c\u200d]+[\u0980-\u09ff]+)*)", str(value or ""))
    return format_html_join("", "{}", ((format_html('<span lang="bn">{}</span>', piece) if place % 2 else piece,) for place, piece in enumerate(pieces)))


@register.filter
def script_lang(value):
    """The language of the text's own script, for an attribute that only carries it: "bn", "en" or "" when unclear."""
    return script_language(value) or ""


@register.filter
def cover_src(url, width):
    """A reviewed width of a public cover rendition URL; other URLs are unchanged."""
    from library.cover_renditions import rendition_url
    return rendition_url(url, int(width))


@register.filter
def cover_srcset(url, widths="160,320,480,800"):
    """`srcset` candidates for a public cover rendition URL, or "" for any other URL."""
    from library.cover_renditions import is_rendition_url, rendition_url
    if not is_rendition_url(url):
        return ""
    return ", ".join(f"{rendition_url(url, int(w))} {int(w)}w" for w in str(widths).split(","))
