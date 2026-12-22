"""The woollen thread: the rule, the progress line and the knot of the Thread and Tongues design."""
from django import template
from django.templatetags.static import static
from django.utils.html import format_html

from web.templatetags.maison import asset_version

register = template.Library()

KNOTS = ("none", "left", "centre", "right")


def _art(name):
    path = f"maison/tt/thread/{name}.svg"
    return f"{static(path)}?v={asset_version(path)}"


@register.simple_tag
def thread_rule(knot="none"):
    """A decorative thread across the page, tied left, centre or right, or not at all."""
    if knot not in KNOTS:
        raise ValueError(f"Unknown thread knot position: {knot}")
    return format_html('<span class="tt-rule tt-rule--{}" aria-hidden="true"><img src="{}" alt="" width="2400" height="58" decoding="async"></span>',
                       knot, _art("rule" if knot == "none" else "rule-knot"))


@register.simple_tag
def thread_progress(done, total, label):
    """How far along the thread the reader is, to the nearest 5%. The CSP allows no inline width, so a class carries it."""
    try:
        fraction = min(max(float(done) / float(total), 0), 1)
    except (TypeError, ValueError, ZeroDivisionError):
        fraction = 0
    return format_html('<span class="tt-progress tt-p-{}" role="img" aria-label="{}"><span class="tt-progress__rest"></span>'
                       '<span class="tt-progress__done"></span><span class="tt-progress__knot"></span></span>',
                       int(fraction * 20 + .5) * 5, label)


@register.simple_tag
def thread_knot():
    return format_html('<img class="tt-knot" src="{}" alt="" aria-hidden="true" width="64" height="64">', _art("knot"))
