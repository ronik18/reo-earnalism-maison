"""Earnalism's own social accounts. An address is shown only when it is exactly the account the owner confirmed for that
network and contracts/social-links.json records the confirmation: that the owner gave it, when, and against which record
at which commit."""
import json
import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

from django.conf import settings

from .i18n import text

CONTRACT = settings.BASE_DIR / "contracts/social-links.json"
# The owner's six accounts as confirmed. An account that moves is changed here and in the contract.
NETWORKS = (
    ("youtube", "YouTube", {"youtube.com"}, "https://www.youtube.com/@theearnalism"),
    ("instagram", "Instagram", {"instagram.com"}, "https://www.instagram.com/theearnalism/"),
    ("facebook", "Facebook", {"facebook.com"}, "https://www.facebook.com/theearnalism/"),
    ("x", "X", {"x.com"}, "https://x.com/theearnalism"),
    ("linkedin", "LinkedIn", {"linkedin.com"}, "https://www.linkedin.com/company/theearnalism/"),
    ("threads", "Threads", {"threads.com", "threads.net"}, "https://www.threads.com/@theearnalism"),
)


def _is_past_date(value) -> bool:
    """A real date, not after today anywhere on earth."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        day = date.fromisoformat(value)
    except ValueError:
        return False
    return day <= datetime.now(timezone(timedelta(hours=14))).date()


CONFIRMATION = {
    "by": lambda value: value == "owner",
    "date": _is_past_date,
    "source": lambda value: bool(value.strip()),
    "commit": lambda value: bool(re.fullmatch(r"[0-9a-f]{40}", value)),
    "words": lambda value: bool(value.strip()),
}


def confirmation_faults(record) -> list[str]:
    """The fields of a contract's `confirmed` record that are missing or malformed, and any it should not have: a note
    added beside the owner's words could take them back, and this code cannot read it."""
    record = record if isinstance(record, dict) else {}
    faults = [field for field, good in CONFIRMATION.items() if not (isinstance(record.get(field), str) and good(record[field]))]
    return faults + [field for field in record if field not in CONFIRMATION]


def _confirmed_links():
    try:
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        return {} if confirmation_faults(contract["confirmed"]) else contract["links"]
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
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
    confirmed; `raw` maps a network's key to its address. Any address but the confirmed one is left out."""
    links = _confirmed_links() if raw is None else raw
    if not isinstance(links, dict):
        return []
    return [{"key": key, "name": name, "url": account,
             "action": text("social_subscribe" if key == "youtube" else "social_follow")}
            for key, name, hosts, account in NETWORKS if links.get(key) == account and _is_account(account, hosts)]
