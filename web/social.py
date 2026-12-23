"""Earnalism's own social accounts. Only an address the owner has confirmed in contracts/social-links.json is shown:
the contract has to say that the owner confirmed, when, and against which record at which commit."""
import json
import re
from datetime import date
from urllib.parse import urlsplit

from django.conf import settings

from .i18n import text

CONTRACT = settings.BASE_DIR / "contracts/social-links.json"
NETWORKS = (
    ("youtube", "YouTube", {"youtube.com"}),
    ("instagram", "Instagram", {"instagram.com"}),
    ("facebook", "Facebook", {"facebook.com"}),
    ("x", "X", {"x.com"}),
    ("linkedin", "LinkedIn", {"linkedin.com"}),
    ("threads", "Threads", {"threads.com", "threads.net"}),
)


def _is_date(value) -> bool:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


CONFIRMATION = {
    "by": lambda value: value == "owner",
    "date": _is_date,
    "source": lambda value: bool(value.strip()),
    "commit": lambda value: bool(re.fullmatch(r"[0-9a-f]{40}", value)),
}


def confirmation_faults(record) -> list[str]:
    """The fields of a contract's `confirmed` record that are missing or malformed."""
    record = record if isinstance(record, dict) else {}
    return [field for field, good in CONFIRMATION.items() if not (isinstance(record.get(field), str) and good(record[field]))]


def _confirmed_links():
    try:
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        return {} if confirmation_faults(contract["confirmed"]) else contract["links"]
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def _is_account(url, hosts) -> bool:
    """A plain https address of an account on the network's own host: nothing before the host or after the path, and
    nothing percent-encoded, because a browser reads an encoded `..` as a step back towards the site's root."""
    if not (isinstance(url, str) and url.startswith("https://") and url.isascii() and url.isprintable()) or set(url) & set(" \\?#%"):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    path = [segment for segment in parts.path.split("/") if segment]
    # The whole authority is compared, so a user name or a port refuses the address.
    return parts.netloc.lower().removeprefix("www.") in hosts and bool(path) and not {".", ".."} & set(path)


def social_links(raw=None) -> list[dict]:
    """The confirmed accounts in a fixed order. Without `raw` they come from the contract, which gives none until it is
    confirmed; `raw` maps a network's key to its address."""
    links = _confirmed_links() if raw is None else raw
    if not isinstance(links, dict):
        return []
    return [{"key": key, "name": name, "url": links[key],
             "action": text("social_subscribe" if key == "youtube" else "social_follow")}
            for key, name, hosts in NETWORKS if _is_account(links.get(key), hosts)]
