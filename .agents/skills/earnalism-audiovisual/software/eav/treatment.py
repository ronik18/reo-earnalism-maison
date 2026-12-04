"""The treatment classifier: it PROPOSES a style pack for a source and never decides one.

It reads the cues and weights from each pack file and the thresholds from references/treatment-rules.json. It counts
features of the spoken text, scores every pack the same way, and ranks them. A tie, a gap under MIN_MARGIN or a top
score under MIN_SCORE proposes no pack at all, so the owner chooses. It is deterministic: no clock, no randomness, no
network, no model. The proposal is written with status "proposed"; only the owner's later confirmation advances."""
import hashlib
import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path

from . import makestate, stylepacks, text

SCHEMA = "eav.treatment/1"
VERSION = "1"
RULES_PATH = Path(__file__).resolve().parents[2] / "references" / "treatment-rules.json"
NO_PACK = "no clear pack; the owner chooses"


def _rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


_R = _rules()
MIN_MARGIN = _R["min_margin"]
MIN_SCORE = _R["min_score"]


def _paragraphs(doc) -> list:
    return [p.get("text") or "" for u in (doc.get("units") or []) for p in (u.get("paragraphs") or [])]


def _years(body: str, lo: int, hi: int) -> list:
    """Four-digit runs in any script, read as numbers, kept when they lie between the range bounds."""
    out, run = [], []
    for ch in body + " ":
        d = unicodedata.digit(ch, None)
        if d is not None:
            run.append(d)
            continue
        if len(run) == 4:
            n = int("".join(map(str, run)))
            if lo <= n <= hi:
                out.append(n)
        run = []
    return out


def _quoted_chars(body: str, pairs) -> int:
    n = 0
    for a, b in pairs:
        if a == b:
            n += sum(len(m) for m in re.findall(re.escape(a) + r"([^" + re.escape(a) + r"]+)" + re.escape(b), body))
        else:
            n += sum(len(m) for m in re.findall(re.escape(a) + r"([^" + re.escape(b) + r"]+)" + re.escape(b), body))
    return n


def _count(body: str, cue: str) -> int:
    """Occurrences of `cue` not inside a longer word (a letter, mark or digit next to it breaks the match)."""
    cue = cue.casefold()
    low, n, i = body.casefold(), 0, 0
    while cue:
        i = low.find(cue, i)
        if i < 0:
            break
        before = low[i - 1] if i else " "
        after = low[i + len(cue)] if i + len(cue) < len(low) else " "
        if not (unicodedata.category(before)[0] in "LMN" and unicodedata.category(cue[0])[0] in "LMN") and not (
                unicodedata.category(after)[0] in "LMN" and unicodedata.category(cue[-1])[0] in "LMN"):
            n += 1
        i += len(cue)
    return n


def features(doc, kind, packs=None) -> dict:
    """Counted features of the spoken text. `packs` defaults to every pack on disk."""
    rules = _rules()
    packs = stylepacks.load_all() if packs is None else packs
    lang = doc.get("language")
    body = "\n".join(_paragraphs(doc))
    chars = len("".join(body.split()))
    sents = [s for p in _paragraphs(doc) for s in text.sentences(p, lang or "en")]
    quoted = _quoted_chars(body, rules["quote_pairs"])
    lo, hi = rules["year_range"]
    cites = sum(len(v) for v in (doc.get("citations") or {}).values() if isinstance(v, list))
    ends = tuple(rules["sentence_enders"])
    hits = {i: sum(_count(body, c) for c in (packs[i]["classifier"]["cues"].get(lang) or [])) for i in sorted(packs)}
    return {"dialogue_share": round(min(1.0, quoted / chars), 4) if chars else 0.0,
            "year_mentions": len(_years(body, lo, hi)),
            "question_share": round(sum(1 for s in sents if s.rstrip().rstrip("\"'”’)").endswith(ends))
                                    / len(sents), 4) if sents else 0.0,
            "citations": cites, "cue_hits": hits}


def _score(feats, pack_id, pack, sat) -> float:
    w = pack["classifier"]["features"]
    total = sum(w.values())
    if total <= 0:
        return 0.0
    got = 0.0
    for name, weight in w.items():
        v = feats["cue_hits"][pack_id] if name == "cue_hits" else feats.get(name, 0)
        got += weight * min(1.0, v / sat[name])
    return round(got / total, 4)


def classify(doc, kind, packs) -> dict:
    rules = _rules()
    sat = rules["saturation"]
    feats = features(doc, kind, packs)
    scores, reasons = {}, []
    for i in sorted(packs):
        if kind not in packs[i]["classifier"]["source_kinds"]:
            scores[i] = None
            reasons.append(f"{i}: scores None; its source_kinds {packs[i]['classifier']['source_kinds']} "
                           f"exclude the source kind {kind!r}")
            continue
        scores[i] = _score(feats, i, packs[i], sat)
    ranked = sorted((i for i in scores if scores[i] is not None), key=lambda i: (-scores[i], i))
    top = ranked[0] if ranked else None
    second = scores[ranked[1]] if len(ranked) > 1 else 0.0
    gap = round(scores[top] - second, 4) if top else 0.0
    pack = top
    if top is None:
        reasons.append(f"{NO_PACK} (no pack accepts the source kind {kind!r})")
        pack = None
    else:
        if gap < MIN_MARGIN:
            reasons.append(f"{NO_PACK} (top {top!r} {scores[top]} leads by {gap}, under MIN_MARGIN {MIN_MARGIN})")
            pack = None
        if scores[top] < MIN_SCORE:
            reasons.append(f"{NO_PACK} (top score {scores[top]} is under MIN_SCORE {MIN_SCORE}; the evidence is weak)")
            pack = None
        if pack:
            reasons.append(f"{top!r} scores {scores[top]}, {gap} above the next pack (MIN_MARGIN {MIN_MARGIN}); "
                           "this is a proposal and the owner confirms or chooses")
    years = _years("\n".join(_paragraphs(doc)), *rules["year_range"])
    period = (str(years[0]) if min(years) == max(years) else f"{min(years)}-{max(years)}") if years \
        else rules["unstated"]
    return {"proposed": {"pack": pack, "genre": packs[pack]["label"] if pack else None, "period": period,
                         "setting": rules["unstated"], "tone": rules["unstated"], "audience": rules["audience"],
                         "scores": scores},
            "alternatives": ranked, "reasons": reasons, "features": feats}


def source_sha(src_doc) -> str:
    data = (json.dumps(src_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def proposal_path(root) -> Path:
    return Path(root) / "make" / "inputs" / "treatment.json"


def propose(root, src_doc, kind, packs_dir=stylepacks.DIR) -> dict:
    """The eav.treatment/1 document. Written to <root>/make/inputs/treatment.json when the bytes differ, and entered
    in the treatment slot with status "proposed" when make state exists. Never confirms."""
    packs = stylepacks.load_all(packs_dir)
    body = classify(src_doc, kind, packs)
    doc = {"schema": SCHEMA, "version": VERSION, "status": "proposal", "decision": None,
           "bound": {"source": source_sha(src_doc), "packs": {i: stylepacks.sha256(i, packs_dir) for i in sorted(packs)}},
           "proposed": body["proposed"], "alternatives": body["alternatives"], "reasons": body["reasons"],
           "features": body["features"]}
    if root is not None:
        p = proposal_path(root)
        data = (json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
        if not (p.is_file() and p.read_bytes() == data):
            p.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".treatment-", suffix=".tmp")
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp, p)
        if makestate.load(root) is not None:
            makestate.set_input(root, "treatment", p, SCHEMA, VERSION, status="proposed")
    return doc
