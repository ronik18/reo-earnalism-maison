"""Which design a request is served: "bf" (the present one) or "tt" (the new one, built beside it)."""
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.template import TemplateDoesNotExist
from django.template.loader import get_template

PREVIEW_COOKIE = "maison_design"
PREVIEW_SECONDS = 12 * 60 * 60
DESIGNS = ("bf", "tt")
BF_SHELL = "web/shell_bf.html"
TT_SHELL = "web/tt/shell.html"


def validate_design(value: str) -> str:
    if value not in DESIGNS:
        raise ImproperlyConfigured("MAISON_DESIGN must be bf or tt")
    return value


def _is_staff(request) -> bool:
    return bool(getattr(getattr(request, "user", None), "is_staff", False))


def active_design(request=None) -> str:
    if settings.MAISON_DESIGN == "tt":
        return "tt"
    if request is not None and request.COOKIES.get(PREVIEW_COOKIE) == "tt" and _is_staff(request):
        return "tt"
    return "bf"


def _exists(name: str) -> bool:
    try:
        get_template(name)
    except TemplateDoesNotExist:
        return False
    return True


def resolve_template(name: str, design: str) -> str:
    """The tt template of the same name when the design is tt and it has been built, otherwise the name given."""
    candidate = name.replace("web/", "web/tt/", 1)
    return candidate if design == "tt" and _exists(candidate) else name


def shell_template(design: str) -> str:
    return TT_SHELL if design == "tt" and _exists(TT_SHELL) else BF_SHELL


def apply_preview(request, response) -> None:
    """A staff account sets or clears the preview with ?design=; the query means nothing from anyone else."""
    wanted = request.GET.get("design")
    if wanted not in DESIGNS or not _is_staff(request):
        return
    if wanted == "tt":
        response.set_cookie(PREVIEW_COOKIE, "tt", max_age=PREVIEW_SECONDS, httponly=True, samesite="Lax",
                            secure=not settings.LOCAL)
    else:
        response.delete_cookie(PREVIEW_COOKIE, samesite="Lax")
