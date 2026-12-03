"""The quality rubric (design 4.8): a written, data-driven check of one finished film, attached to the owner's watch (G5).

`references/quality-rubric.json` (schema eav.quality-rubric/1) lists the items. An item names its threshold by
REFERENCE to the gate that already exists (`"min": "shotscore.THRESHOLD"`), never by a number: a number here would be a
second copy of a gate that could drift from it. `resolve_ref` resolves a reference to the module constant (or, for
`pack.<dotted path>`, into the owner-confirmed style pack, and for `languages.caption_cps`, the language's own figure).

A style pack may only TIGHTEN an item (a raised `min_add`, or `blocking: true` on an advisory item); its overrides
live in the rubric file under `packs.<id>@<version>`, never in the pack files, so a confirmed pack's sha256 and every
confirmation bound to it stay valid.

The rubric is a PROPOSAL. It reads reports the toolkit already writes, it never approves, waives or publishes, and a
report carries no owner key. Whether an item may be waived by the owner is data too (`waivable`); the label dimension
never is."""
import hashlib
import json
from pathlib import Path

from . import episodes, film, film_quality, languages, qc, quality, shotscore, stylepacks

SCHEMA = "eav.quality-rubric/1"
PATH = Path(__file__).resolve().parents[2] / "references" / "quality-rubric.json"
DIMENSIONS = ("picture", "motion", "sound", "story", "captions", "label")
STATUS = ("pass", "fail", "not_run", "owner_accepted", "advisory")
VERDICTS = ("ready_for_owner", "blocked")
NOT_WAIVABLE_DIMENSIONS = ("label",)
WHO = ("root", "reviewer", "operator", "owner")
WHEN = ("pack", "series")
REF_KEYS = ("min", "max", "range", "target", "tol")   # the item fields that hold a gate by reference
OVERRIDE_KEYS = ("min_add", "blocking")
_ITEM_KEYS = ("id", "dimension", "blocking", "waivable", "reads", "fix", "when") + REF_KEYS
# the closed set of readers (rubric.py implements each; a rubric item names one of these and nothing else)
READS = ("shot_scores", "film_score", "shot_span", "clips_gate", "narration", "loudness", "true_peak", "voice_margin",
         "episodes", "hook_recap", "score_arc", "caption_accuracy", "caption_cps", "film_label", "disclosure",
         "licences", "period", "factcheck")

# the closed set of referable gates: reference -> (module, attribute). A reference is resolved when it is read, so a
# gate that moves moves the rubric with it.
REFS = {"shotscore.THRESHOLD": (shotscore, "THRESHOLD"),
        "quality.QUALITY_MIN": (quality, "QUALITY_MIN"),
        "film_quality.FILM_QUALITY_MIN": (film_quality, "FILM_QUALITY_MIN"),
        "film_quality.DELIVERY_LUFS": (film_quality, "DELIVERY_LUFS"),
        "film_quality.LUFS_TOL": (film_quality, "LUFS_TOL"),
        "film.SHOT_TP_MAX": (film, "SHOT_TP_MAX"),
        "qc.MARGIN_RANGE": (qc, "MARGIN_RANGE"),
        "episodes.GATE": (episodes, "GATE"),
        "episodes.RECAP_S": (episodes, "RECAP_S")}
CAPTION_CPS_REF = "languages.caption_cps"
PACK_PREFIX = "pack."


def _dig(node, dotted):
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(dotted)
        node = node[part]
    return node


def resolve_ref(ref: str, *, pack: dict = None, lang: str = None):
    """The value a rubric reference names. ValueError for a reference outside the closed set, `pack.<path>` without a
    confirmed pack or with a path the pack lacks, and `languages.caption_cps` without a language."""
    if not isinstance(ref, str):
        raise ValueError(f"a rubric reference is a string, not {ref!r}")
    if ref in REFS:
        mod, attr = REFS[ref]
        return getattr(mod, attr)
    if ref == CAPTION_CPS_REF:
        if not lang:
            raise ValueError(f"{ref} needs the film's language")
        return languages.caption_cps(lang)
    if ref.startswith(PACK_PREFIX) and len(ref) > len(PACK_PREFIX):
        if pack is None:
            raise ValueError(f"{ref} needs the owner-confirmed style pack, and the title has none")
        try:
            return _dig(pack, ref[len(PACK_PREFIX):])
        except KeyError:
            raise ValueError(f"the confirmed style pack has no {ref[len(PACK_PREFIX):]!r}") from None
    raise ValueError(f"unknown rubric reference {ref!r} (known: {', '.join(sorted(REFS))}, {CAPTION_CPS_REF}, "
                     f"{PACK_PREFIX}<dotted path>)")


def load(path=PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256(path=PATH) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pack_keys() -> dict:
    """{"<id>@<version>": pack} of the shipped style packs."""
    return {f"{pid}@{p['version']}": p for pid, p in stylepacks.load_all().items()}


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _ref_errors(where, key, value, packs) -> list:
    """Errors of one reference-bearing field: strings only, each in the closed set (a pack path in every shipped pack)."""
    refs = value if key == "range" and isinstance(value, list) else [value]
    errs = []
    for ref in refs:
        if not isinstance(ref, str):
            errs.append(f"{where}.{key} must name a gate by reference (a string), not {ref!r}: no number is typed here")
            continue
        if ref.startswith(PACK_PREFIX):
            for key_, pack in packs.items():
                try:
                    _dig(pack, ref[len(PACK_PREFIX):])
                except KeyError:
                    errs.append(f"{where}.{key}: {ref!r} is not in the style pack {key_}")
            if len(ref) == len(PACK_PREFIX):
                errs.append(f"{where}.{key}: {ref!r} names no path")
        elif ref != CAPTION_CPS_REF and ref not in REFS:
            errs.append(f"{where}.{key}: unknown reference {ref!r}")
    return errs


def _item_errors(i, item, seen) -> list:
    where = f"items[{i}]"
    if not isinstance(item, dict):
        return [f"{where} must be an object"]
    errs = []
    iid = item.get("id")
    where = f"item {iid!r}" if isinstance(iid, str) else where
    extra = sorted(set(item) - set(_ITEM_KEYS))
    if extra:
        errs.append(f"{where}: unknown key(s) {', '.join(extra)}")
    dim = item.get("dimension")
    if dim not in DIMENSIONS:
        errs.append(f"{where}: dimension {dim!r} is not one of {list(DIMENSIONS)}")
    if not isinstance(iid, str) or not iid or (dim in DIMENSIONS and not iid.startswith(dim + ".")):
        errs.append(f"{where}: id must be '<dimension>.<name>'")
    elif iid in seen:
        errs.append(f"{where}: duplicate id")
    seen.add(iid)
    for k in ("blocking", "waivable"):
        if not isinstance(item.get(k), bool):
            errs.append(f"{where}: {k} must be true or false")
    if dim in NOT_WAIVABLE_DIMENSIONS and item.get("waivable") is not False:
        errs.append(f"{where}: a {dim} item is never waivable (waivable must be false)")
    if item.get("reads") not in READS:
        errs.append(f"{where}: reads {item.get('reads')!r} is not one of {list(READS)}")
    if "when" in item and item["when"] not in WHEN:
        errs.append(f"{where}: when {item['when']!r} is not one of {list(WHEN)}")
    fix = item.get("fix")
    if not (isinstance(fix, dict) and fix.get("who") in WHO and isinstance(fix.get("text"), str) and fix["text"].strip()
            and set(fix) == {"who", "text"}):
        errs.append(f"{where}: fix must be {{who: one of {list(WHO)}, text: the exact action}}")
    return errs


def _override_errors(doc, items, packs) -> list:
    errs = []
    by_id = {it["id"]: it for it in items if isinstance(it, dict) and isinstance(it.get("id"), str)}
    block = doc.get("packs")
    if not isinstance(block, dict):
        return ["packs must be an object"]
    for key, rows in block.items():
        if key not in packs:
            errs.append(f"packs.{key}: not a shipped style pack (<id>@<version> of {', '.join(sorted(packs))})")
        if not isinstance(rows, dict):
            errs.append(f"packs.{key} must map an item id to its override")
            continue
        for iid, ov in rows.items():
            at = f"packs.{key}.{iid}"
            item = by_id.get(iid)
            if item is None:
                errs.append(f"{at}: no such rubric item")
                continue
            if not isinstance(ov, dict) or not set(ov) <= set(OVERRIDE_KEYS):
                errs.append(f"{at}: an override is {{{', '.join(OVERRIDE_KEYS)}}} and nothing else")
                continue
            if "min_add" in ov:
                if not _is_num(ov["min_add"]) or ov["min_add"] < 0:
                    errs.append(f"{at}.min_add must be a number of zero or more: a pack may only tighten an item")
                if "min" not in item:
                    errs.append(f"{at}.min_add: the item has no min to raise")
            if "blocking" in ov and ov["blocking"] is not True:
                errs.append(f"{at}.blocking must be true: a pack may only tighten an item, never loosen it")
    return errs


def validate(doc) -> list:
    """Every error of a rubric document; empty when it is valid."""
    if not isinstance(doc, dict):
        return ["the rubric must be a JSON object"]
    errs = []
    if doc.get("schema") != SCHEMA:
        errs.append(f"schema must be {SCHEMA!r}")
    if not isinstance(doc.get("version"), str) or not doc["version"].strip():
        errs.append("version must be a non-empty string")
    if doc.get("dimensions") != list(DIMENSIONS):
        errs.append(f"dimensions must be exactly {list(DIMENSIONS)}")
    items = doc.get("items")
    if not isinstance(items, list) or not items:
        return errs + ["items must be a non-empty list"]
    packs = pack_keys()
    seen = set()
    for i, item in enumerate(items):
        errs += _item_errors(i, item, seen)
        if isinstance(item, dict):
            for key in REF_KEYS:
                if key in item:
                    errs += _ref_errors(f"item {item.get('id', i)!r}", key, item[key], packs)
    errs += _override_errors(doc, items, packs)
    return errs


def effective(doc, pack_id, pack_version) -> list:
    """The items (copies) with the pack's overrides applied: `min_add` is added to an item's `min_add` (use `min_of`
    for the resulting threshold) and `blocking: true` turns an advisory item blocking. No pack: the base items.
    ValueError when the rubric document is invalid, so an override that loosens is never silently applied."""
    errs = validate(doc)
    if errs:
        raise ValueError("the quality rubric is not valid: " + "; ".join(errs))
    items = json.loads(json.dumps(doc["items"]))
    if pack_id is None:
        return items
    rows = (doc.get("packs") or {}).get(f"{pack_id}@{pack_version}") or {}
    for item in items:
        ov = rows.get(item["id"])
        if not ov:
            continue
        if "min_add" in ov:
            item["min_add"] = item.get("min_add", 0) + ov["min_add"]
        if ov.get("blocking") is True:
            item["blocking"] = True
    return items


def min_of(item, *, pack: dict = None, lang: str = None):
    """The item's resolved minimum plus its pack's `min_add`."""
    return resolve_ref(item["min"], pack=pack, lang=lang) + item.get("min_add", 0)
