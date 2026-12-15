"""Public-site switch (owner, 12 Dec 2026): contracts/public-site.json says whether the website may be named in public.

Until the website launches ("website_public": false), no public card, caption or description carries its address or a
link to it, and the tag "#theearnalism" is left out; the Earnalism brand, logo, watermark and Subscribe appeal stay.
Flipping the switch to true at launch restores the address everywhere, with no other edits. A missing or malformed
contract stops the tools: it never defaults to public.
"""
import json
import re
from pathlib import Path

def _find_contract() -> Path:
    """The repository's contracts/public-site.json, found from this file upward, so the
    .agents mirror copy reads the same contract. Missing: the first candidate, which load refuses."""
    here = Path(__file__).resolve()
    for d in here.parents:
        c = d / "contracts" / "public-site.json"
        if c.is_file():
            return c
    return here.parents[4] / "contracts" / "public-site.json"


CONTRACT = _find_contract()
ADDRESS = re.compile(r"earnalism\.com", re.I)


def load(path=None) -> dict:
    p = Path(path) if path else CONTRACT
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"the public-site switch {p} cannot be read ({e}); it never defaults to public") from None
    _check(doc)
    return doc


def _check(doc) -> dict:
    if not isinstance(doc, dict) or not isinstance(doc.get("website_public"), bool):
        raise ValueError("contracts/public-site.json needs \"website_public\": true or false")
    for k in ("site", "address", "brand"):
        if not isinstance(doc.get(k), str) or not doc[k]:
            raise ValueError(f"contracts/public-site.json needs \"{k}\"")
    return doc


def _c(contract):
    return load() if contract is None else _check(contract)


def is_public(contract=None) -> bool:
    return _c(contract)["website_public"]


def site(contract=None) -> str:
    return _c(contract)["site"]


def footer(contract=None) -> str:
    """The quote-card footer: the address while public, else the brand."""
    c = _c(contract)
    return c["address"] if c["website_public"] else c["brand"]


def tags(tags: list, contract=None) -> list:
    c = _c(contract)
    if c["website_public"]:
        return list(tags)
    hidden = {t.lower() for t in c.get("hidden_tags", [])}
    return [t for t in tags if t.lower() not in hidden]


def strip_tags(text: str, contract=None) -> str:
    """Remove the hidden hashtags (e.g. #theearnalism) from a finished caption while the website is hidden."""
    c = _c(contract)
    if c["website_public"]:
        return text
    hidden = {t.lower() for t in c.get("hidden_tags", [])}
    lines = []
    for line in text.split("\n"):
        words = line.split(" ")
        kept = [w for w in words if w.lower() not in hidden]
        lines.append(" ".join(kept) if len(kept) != len(words) else line)
    return "\n".join(lines)


def guard(text: str, where: str, contract=None) -> str:
    """Return text, or refuse it while the website is hidden and the text names its address."""
    if not is_public(contract):
        m = ADDRESS.search(text or "")
        if m:
            raise ValueError(f"{where}: names the website ({text[max(0, m.start() - 20):m.end() + 20]!r}) while "
                             "contracts/public-site.json keeps it hidden; remove the address or link")
    return text
