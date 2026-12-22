"""Earnalism's own social accounts. Only an address the owner has confirmed in contracts/social-links.json is shown."""
import json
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


def _contract_links():
    try:
        return json.loads(CONTRACT.read_text(encoding="utf-8"))["links"]
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def _on_own_host(url, hosts) -> bool:
    if not isinstance(url, str) or not url.startswith("https://"):
        return False
    try:
        return urlsplit(url).netloc.lower().removeprefix("www.") in hosts
    except ValueError:
        return False


def social_links(raw=None) -> list[dict]:
    """The confirmed accounts in a fixed order. `raw` maps a network's key to its address; without it the contract is read."""
    links = _contract_links() if raw is None else raw
    if not isinstance(links, dict):
        return []
    return [{"key": key, "name": name, "url": links[key],
             "action": text("social_subscribe" if key == "youtube" else "social_follow")}
            for key, name, hosts in NETWORKS if _on_own_host(links.get(key), hosts)]
