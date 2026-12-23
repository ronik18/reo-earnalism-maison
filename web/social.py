"""Earnalism's own social accounts. An address is shown only when it is exactly the account the owner confirmed and
contracts/social-links.json records that confirmation."""
import json
import re
from datetime import date, datetime, timedelta, timezone

from django.conf import settings

from .i18n import text

CONTRACT = settings.BASE_DIR / "contracts/social-links.json"
# The owner's six accounts, as confirmed on 2026-12-23. An account that moves is changed here and in the contract.
NETWORKS = (
    ("youtube", "YouTube", "https://www.youtube.com/@theearnalism"),
    ("instagram", "Instagram", "https://www.instagram.com/theearnalism/"),
    ("facebook", "Facebook", "https://www.facebook.com/theearnalism/"),
    ("x", "X", "https://x.com/theearnalism"),
    ("linkedin", "LinkedIn", "https://www.linkedin.com/company/theearnalism/"),
    ("threads", "Threads", "https://www.threads.com/@theearnalism"),
)


# The whole note is fixed, so that no wording around it can take the confirmation back.
CONFIRMATION = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}) Confirmed by the owner for the website: "
                          r"the six addresses in \S+ at commit [0-9a-f]{40}\.")


def is_confirmation(value) -> bool:
    """A real date, not after today anywhere on earth, then the owner's confirmation and the record it was made on."""
    found = CONFIRMATION.fullmatch(value) if isinstance(value, str) else None
    if not found:
        return False
    try:
        day = date.fromisoformat(found[1])
    except ValueError:
        return False
    return day <= datetime.now(timezone(timedelta(hours=14))).date()


def _contract_links():
    try:
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        return contract["links"] if is_confirmation(contract["confirmed"]) else {}
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return {}


def social_links(raw=None) -> list[dict]:
    """The confirmed accounts in a fixed order. `raw` maps a network's key to its address; without it the contract is read."""
    links = _contract_links() if raw is None else raw
    if not isinstance(links, dict):
        return []
    return [{"key": key, "name": name, "url": url,
             "action": text("social_subscribe" if key == "youtube" else "social_follow")}
            for key, name, url in NETWORKS if links.get(key) == url]
