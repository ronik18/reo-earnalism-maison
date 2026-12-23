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
import os
import subprocess
import tempfile
from collections import namedtuple
from pathlib import Path

from . import (benchmark, episodes, film, film_quality, languages, makestate, packaging, periodcheck, qc, quality,
               retention, shotscore, stylepacks)

SCHEMA = "eav.quality-rubric/1"
PATH = Path(__file__).resolve().parents[2] / "references" / "quality-rubric.json"
DIMENSIONS = ("picture", "motion", "sound", "story", "captions", "label")
STATUS = ("pass", "fail", "not_run", "owner_accepted", "advisory")
VERDICTS = ("ready_for_owner", "blocked")
NOT_WAIVABLE_DIMENSIONS = ("label",)
WHO = ("root", "reviewer", "operator", "owner")
WHEN = ("pack", "series", "growth", "critique")
GROWTH_DIRS = ("packaging", "retention", "season")   # a title in the growth engine has one of make/<these>
REF_KEYS = ("min", "max", "range", "target", "tol")   # the item fields that hold a gate by reference
OVERRIDE_KEYS = ("min_add", "blocking")
_ITEM_KEYS = ("id", "dimension", "blocking", "waivable", "reads", "fix", "when") + REF_KEYS
# the closed set of readers (rubric.py implements each; a rubric item names one of these and nothing else)
READS = ("shot_scores", "film_score", "shot_span", "clips_gate", "narration", "loudness", "true_peak", "voice_margin",
         "episodes", "hook_recap", "score_arc", "caption_accuracy", "caption_cps", "film_label", "disclosure",
         "licences", "period", "factcheck", "retention", "packaging", "benchmark", "critique")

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
        "episodes.RECAP_S": (episodes, "RECAP_S"),
        "retention.REHOOK_MAX_S": (retention, "REHOOK_MAX_S"),
        "retention.CHAPTER_S": (retention, "CHAPTER_S")}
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
        if lang is None:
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


# ====================================================================================== the evaluation (Tasks 3 and 4)
Item = namedtuple("Item", "id dimension status blocking measured threshold cites fix")
REPORT_SCHEMA = "eav.rubric-report/1"
REVIEW_DIR = Path("make") / "review"
NAMED = 5               # shots, cues or takes named in one measured text; the rest are counted
_TOL = 5e-3             # seconds: shot spans are recorded to the millisecond


def _cli():
    from . import cli
    return cli


def report_path(root, target) -> Path:
    return Path(root) / REVIEW_DIR / f"rubric-{target}.json"


def sidecar_path(root, target) -> Path:
    return Path(root) / REVIEW_DIR / f"rubric-{target}.sha256"


def _json_file(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _file_sha(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _cite(e) -> str:
    return f"{e['stage']}/{e['result']}@{e['at']}"


def _some(names) -> str:
    """'a, b, c and 4 more' of a list of names."""
    names = [str(n) for n in names]
    more = len(names) - NAMED
    return ", ".join(names[:NAMED]) + (f" and {more} more" if more > 0 else "")


def _confirmed_pack(rec, root):
    """(pack definition, {id, version, sha256}) of the owner-confirmed style pack, else (None, None). An unreadable or
    unconfirmed pack is no pack: only the base items then apply."""
    from . import makeinputs
    try:
        doc = makeinputs.resolved_doc(rec, root, "style_pack")
    except (ValueError, OSError, KeyError):
        return None, None
    if not isinstance(doc, dict):
        return None, None
    prop = doc.get("proposed") or {}
    pack = prop.get("definition")
    if not isinstance(pack, dict) or not prop.get("pack"):
        return None, None
    return pack, {"id": prop["pack"], "version": pack.get("version"), "sha256": prop.get("sha256")}


class _Ctx:
    """What the readers share for one film: the record, the film artifact and the evidence they cite."""

    def __init__(self, root, rec, target, lang):
        self.root, self.rec, self.target = Path(root), rec, target
        self.film = int(target.split("-", 1)[1])
        src = rec.data.get("source") or {}
        self.lang = lang or src.get("language") or ""
        self.translation = src.get("ai_translation") is True
        arts = [a for a in rec.data["artifacts"] if a["kind"] == "film" and a["meta"].get("target") == target]
        self.art = arts[-1] if arts else None
        self.meta = (self.art or {}).get("meta") or {}
        self.film_dir = self.root / "film" / target
        self.pack, self.pack_info = _confirmed_pack(rec, self.root)
        self.evidence = {}

    def text(self, s: str) -> str:
        return s.format(cli=_cli().PROG, root=self.root, target=self.target, film=self.film, lang=self.lang)

    def item(self, d, status, measured, threshold="", cites="", fix=None) -> Item:
        base = d["fix"]
        fx = {"who": (fix or {}).get("who", base["who"]), "text": self.text((fix or {}).get("text", base["text"]))}
        return Item(d["id"], d["dimension"], status, bool(d["blocking"]), str(measured), str(threshold), str(cites), fx)


def _need_film(c, d):
    if c.art is None:
        return c.item(d, "not_run", f"no assembled film of {c.target} in the record")
    return None


# ------------------------------------------------------------------------------------------------ picture
def _scores(c):
    """({shot key: score}, the root they are read from): the film's own, else (a derived language's child root) the source
    root's, because a derived film only adopts the source's pictures and makes no shot of its own."""
    own = shotscore.read_scores(c.root, c.film)
    src = None if own or not c.translation else _source_root(c)
    return (shotscore.read_scores(src, c.film), src) if src is not None else (own, c.root)


def _r_shot_scores(c, d):
    thr = min_of(d, pack=c.pack, lang=c.lang)
    scores, home = _scores(c)
    if not scores:
        return c.item(d, "not_run", f"no shot score files of {c.target} under quality/shots", f"every shot >= {thr:g}",
                      fix={"who": "root", "text": "score the shots: {cli} shot-score --root {root} --film {film}"})
    c.evidence["shot_scores"] = episodes.shot_report_sha256(home, c.film)
    own = "" if home == c.root else f" (the source's pictures, {home})"
    rows = {k: (s.get("total") if _num(s.get("total")) else None) for k, s in scores.items()}
    low = [(k, t) for k, t in sorted(rows.items(), key=lambda kv: (kv[1] is None, kv[1] or 0, kv[0]))
           if t is None or t < thr or scores[k].get("status") == "blocked"]
    if low:
        return c.item(d, "fail", f"{len(low)} of {len(rows)} shot(s) below {thr:g} or blocked: "
                      + _some(f"{k} {'unscored' if t is None else format(t, 'g')}" for k, t in low) + own,
                      f"every shot >= {thr:g}")
    k, t = min(rows.items(), key=lambda kv: (kv[1], kv[0]))
    return c.item(d, "pass", f"{len(rows)} shot(s), the lowest {k} at {t:g}" + own, f"every shot >= {thr:g}")


def _r_film_score(c, d):
    thr = min_of(d, pack=c.pack, lang=c.lang)
    gone = _need_film(c, d)
    if gone:
        return gone
    st = _cli()._film_score_state(c.rec, c.art)
    ev = st["event"]
    if not st["fresh"]:
        why = "no film quality score" if not ev else f"the film quality score {ev.get('score')} is of another cut"
        return c.item(d, "not_run", f"{why} of {c.art['path']}", f">= {thr:g}",
                      fix={"who": "root", "text": "{cli} film-score {target} --root {root}"})
    score = st["score"]
    cat = (ev.get("categories") or {}).get("picture")
    seen = f"{score:.1f}" + (f" (picture {cat:g})" if _num(cat) else "")
    cites = f"{ev.get('path')} sha256 {str(ev.get('json_sha256'))[:12]}"
    c.evidence["film_score"] = ev.get("json_sha256")
    if score >= thr:
        return c.item(d, "pass", seen, f">= {thr:g}", cites)
    if st["accepted"]:
        e = next((e for e in c.rec.data["events"] if e["stage"] == "quality" and e["result"] == "film_accepted"
                  and e["detail"].get("target") == c.target and e["detail"].get("film_sha256") == st["sha256"]
                  and e["detail"].get("score") == score), None)
        return c.item(d, "owner_accepted", seen, f">= {thr:g}", _cite(e) if e else cites)
    return c.item(d, "fail", seen, f">= {thr:g}", cites)


# ------------------------------------------------------------------------------------------------ motion
def _r_shot_span(c, d):
    lo, hi = resolve_ref(d["range"], pack=c.pack)
    spans = c.meta.get("shot_spans") or []
    thr = f"each cut {lo:g}-{hi:g} s (the confirmed style pack's pace)"
    if not spans:
        return c.item(d, "not_run", f"the film records no shot spans for {c.target}", thr)
    off = [f"{s.get('scene_id')}-{s.get('n')} {s['end'] - s['start']:.1f} s" for s in spans
           if not lo - _TOL <= s["end"] - s["start"] <= hi + _TOL]
    if not off:
        return c.item(d, "pass", f"{len(spans)} cut(s), all within the pace", thr)
    return c.item(d, "fail" if d["blocking"] else "advisory", f"{len(off)} of {len(spans)} cut(s) outside it: "
                  + _some(off), thr)


def _r_clips_gate(c, d):
    scores, _ = _scores(c)
    # shotplan.GATED_CLIP_MOTIONS: a sketch clip is an illustration with no motion gate (owner decision 7 Dec 2026)
    takes = {k: s for k, s in scores.items() if s.get("kind") == "film_clips" and not s.get("illustration")}
    wan = [s for s in c.meta.get("shot_spans") or [] if s.get("motion") in ("wan", "hosted")]   # both are gated film_clips takes
    if not takes:
        if wan:
            return c.item(d, "not_run", f"{len(wan)} Wan shot(s) in the cut have no shot score, so no motion gate state")
        return c.item(d, "pass", "no film_clips take in this cut: nothing for the motion gate to judge")
    state = {k: (((s.get("components") or {}).get("anatomy") or {}).get("checks") or {}).get("motion", {}).get("state")
             for k, s in takes.items()}
    bad = lambda *names: sorted(k for k, v in state.items() if v in names)   # noqa: E731
    if bad("fail"):
        return c.item(d, "fail", f"the motion gate failed on {_some(bad('fail'))}", "every take passes the motion gate")
    if bad("not_run"):
        return c.item(d, "not_run", f"the motion gate did not run on {_some(bad('not_run'))}",
                      "every take passes the motion gate")
    look = bad("review", None, "unmeasured")
    if look:
        return c.item(d, "advisory", f"{_some(look)} need(s) the owner's look (the motion gate says review)",
                      "every take passes the motion gate")
    return c.item(d, "pass", f"{len(takes)} take(s) pass the motion gate", "every take passes the motion gate")


# ------------------------------------------------------------------------------------------------ sound
def _accept_event(rec, job_id, digest, score):
    """The owner's --accept-score event of exactly this score of these takes, or None."""
    cli = _cli()
    return next((e for e in rec.data["events"] if e["stage"] == "quality" and e["result"] == "accepted"
                 and cli._owner_accept_event(e) and e["detail"].get("job_id") == job_id
                 and e["detail"].get("takes_set_sha256") == digest and e["detail"].get("score") == score), None)


def _r_narration(c, d):
    cli = _cli()
    thr = min_of(d, pack=c.pack, lang=c.lang)
    want = f">= {thr:g}, every take's word check run and clean"
    job = cli._latest_job(c.rec, "narration", c.target)
    if job is None:
        return c.item(d, "not_run", f"no imported narration of {c.target} in the record", want)
    st = cli._quality_state(c.rec, job)
    if st is None:   # a job the quality gate does not hold: its latest recorded score, with no words record
        ev = cli._latest_quality(c.rec, job["job_id"])
        st = {"event": ev, "fresh": ev is not None, "score": ev.get("score") if ev else None, "digest": None,
              "voicecheck": {"takes": 0, "failed": [], "words_not_run": []}}
    ev, score, vc = st["event"], st["score"], st.get("voicecheck") or {}
    if not st["fresh"] or not _num(score):
        why = "no narration score" if not ev else "the narration score is of other takes than the film uses"
        return c.item(d, "not_run", f"{why} (job {job['job_id']})", want,
                      fix={"who": "operator", "text": "{cli} score " + job["job_id"] + " --root {root}"})
    c.evidence["narration"] = (ev or {}).get("takes_set_sha256")
    cites = f"{ev.get('path')} sha256 {str(ev.get('json_sha256'))[:12]}"
    failed = [f"{f['take_id']} ({', '.join(f['failures'])})" for f in vc.get("failed") or []]
    unrun = list(vc.get("words_not_run") or [])
    seen = f"score {score:.1f}; words: "
    seen += (f"{vc.get('takes', 0) - len(unrun)} of {vc.get('takes', 0)} take(s) checked" if vc.get("takes") else
             "no per-take word check is recorded for this job")
    if unrun:
        seen += f"; NOT RUN on {_some(unrun)}"
    if failed:
        seen += f"; voicecheck failed on {_some(failed)}"
    accepted = None
    if score < thr:
        accepted = _accept_event(c.rec, job["job_id"], st.get("digest"), score)
        if accepted is None:
            return c.item(d, "fail", seen, want, cites)
    if failed:   # --accept-score never waives a take's failed voicecheck
        return c.item(d, "fail", seen, want, cites)
    if unrun or not vc.get("takes"):   # listed and never a pass; no ASR rate ships with P4, so it does not block the film
        return c.item(d, "advisory", seen, want, _cite(accepted) if accepted is not None else cites,
                      fix={"who": "operator", "text": "run the word check of the narration takes when an ASR rate is "
                                                      "measured: {cli} orchestrate --root {root}; until then the owner "
                                                      "listens to the lines it would have checked"})
    if accepted is not None:
        return c.item(d, "owner_accepted", seen, want, _cite(accepted))
    return c.item(d, "pass", seen, want, cites)


def _delivery_targets() -> list:
    return sorted(set(resolve_ref("film_quality.DELIVERY_LUFS").values()))


def _r_loudness(c, d):
    tol = resolve_ref(d["tol"])
    targets = _delivery_targets()
    want = " and ".join(f"{t:g}" for t in targets) + f" LUFS +- {tol:g}"
    gone = _need_film(c, d)
    if gone:
        return gone
    lufs = c.meta.get("lufs")
    if not _num(lufs):
        return c.item(d, "not_run", f"{c.art['path']} records no loudness measure", want)
    ok = all(abs(lufs - t) <= tol for t in targets)
    return c.item(d, "pass" if ok else "fail", f"{lufs:.1f} LUFS", want, c.art["path"])


def _r_true_peak(c, d):
    cap = resolve_ref(d["max"])
    gone = _need_film(c, d)
    if gone:
        return gone
    tp = c.meta.get("true_peak")
    if not _num(tp):
        return c.item(d, "not_run", f"{c.art['path']} records no true-peak measure", f"<= {cap:g} dBTP")
    return c.item(d, "pass" if tp <= cap else "fail", f"{tp:.1f} dBTP", f"<= {cap:g} dBTP", c.art["path"])


def _r_voice_margin(c, d):
    lo, hi = resolve_ref(d["range"])
    want = f"voice over music {lo:g}-{hi:g} dB in every scene"
    gone = _need_film(c, d)
    if gone:
        return gone
    report = _json_file(c.root / "qc" / "report.json") or {}
    row = (report.get("items") or {}).get(c.target)
    if not isinstance(row, dict) or row.get("sha256") != c.art["sha256"]:
        return c.item(d, "not_run", f"no qc report of this exact cut of {c.target}", want,
                      fix={"who": "root", "text": "{cli} qc --root {root}"})
    c.evidence["qc"] = _file_sha(c.root / "qc" / "report.json")
    margin = (row.get("gates") or {}).get("margin")
    if not isinstance(margin, dict) or not margin:
        why = (row.get("not_run") or {}).get("margin") or "the qc report records no margin per scene"
        return c.item(d, "not_run", why, want, fix={"who": "root", "text": "{cli} cue --root {root}, then {cli} qc --root {root}"})
    off = sorted(s for s, m in margin.items() if not (_num(m.get("music_db")) and lo <= m["music_db"] <= hi
                                                     and m.get("residual_ok") is True))
    if off:
        return c.item(d, "fail", f"{len(off)} of {len(margin)} scene(s) outside it: "
                      + _some(f"{s} {margin[s].get('music_db')} dB" for s in off), want, "qc/report.json")
    return c.item(d, "pass", f"{len(margin)} scene(s) within it", want, "qc/report.json")


READERS = {"shot_scores": _r_shot_scores, "film_score": _r_film_score, "shot_span": _r_shot_span,
           "clips_gate": _r_clips_gate, "narration": _r_narration, "loudness": _r_loudness, "true_peak": _r_true_peak,
           "voice_margin": _r_voice_margin}


# ------------------------------------------------------------------------------------------------ story
def _score_doc(c):
    """(score document, its scored event, None) when the film's episode score is of this cut, else (None, event, why)."""
    f = episodes.score_path(c.root, c.film)
    ev, doc = episodes.latest_scored(c.rec, c.target), _json_file(f)
    if ev is None or not isinstance(doc, dict):
        return None, ev, f"no episode score of {c.target} (quality/{f.name})"
    if ev.get("json_sha256") != _file_sha(f) or (c.art and ev.get("mp4_sha256") != c.art["sha256"]):
        return None, ev, "the episode score is of another cut, or was edited after it was recorded"
    c.evidence["episodes_score"] = ev["json_sha256"]
    return doc, ev, None


def _r_episodes(c, d):
    thr = min_of(d, pack=c.pack, lang=c.lang)
    want = f"every episode >= {thr:g}"
    doc, ev, why = _score_doc(c)
    if doc is None:
        return c.item(d, "not_run", why, want, fix={"who": "root", "text": "{cli} episodes --root {root} --film {film} --score"})
    rows = [e for e in doc.get("episodes") or [] if isinstance(e, dict)]
    totals = {e.get("n"): e.get("total") for e in rows}
    low = sorted(n for n, t in totals.items() if not (_num(t) and t >= thr))
    cites = f"{ev.get('path')} sha256 {str(ev.get('json_sha256'))[:12]}"
    if not rows:
        return c.item(d, "not_run", "the episode score lists no episode", want, cites)
    if not low:
        return c.item(d, "pass", f"{len(rows)} episode(s), the lowest {min(t for t in totals.values()):g}", want, cites)
    seen = "; ".join(f"episode {n} at {totals[n]:g}" if _num(totals[n]) else f"episode {n} unscored" for n in low)
    accepted = next((e for e in c.rec.data["events"] if e["stage"] == "episodes" and e["result"] == "owner_approved"
                     and e["detail"].get("target") == c.target and _num(doc.get("score"))
                     and e["detail"].get("accepted_episode_score") == doc["score"]
                     and e["detail"].get("episode_score_sha256") == ev.get("json_sha256")), None)
    if accepted is not None:
        return c.item(d, "owner_accepted", seen, want, _cite(accepted))
    return c.item(d, "fail", seen, want, cites)


def _cue_list(c):
    p = c.film_dir / "film.episodes.json"
    doc = _json_file(p)
    if not isinstance(doc, dict) or not isinstance(doc.get("episodes"), list):
        return None
    if c.art and doc.get("mp4_sha256") != c.art["sha256"]:
        return None
    c.evidence["cue_list"] = _file_sha(p)
    return doc


def _r_hook_recap(c, d):
    lo, hi = resolve_ref(d["range"])
    want = f"a hook on every episode; a recap of {lo:g}-{hi:g} s on every episode after the first"
    cue = _cue_list(c)
    if cue is None:
        return c.item(d, "not_run", f"{c.target} has no film.episodes.json of this cut", want)
    off = []
    for k, e in enumerate(cue["episodes"]):
        if not k:
            continue
        r = e.get("recap")
        if not isinstance(r, dict):
            off.append(f"episode {e.get('n')} has no recap")
            continue
        secs = (r["end_ms"] - r["start_ms"]) / 1000.0
        if not lo - _TOL <= secs <= hi + _TOL:
            off.append(f"episode {e.get('n')} recap runs {secs:.1f} s")
    if off:
        return c.item(d, "fail", "; ".join(off), want, "film.episodes.json")
    plan, (scores, _) = episodes.read_plan(c.film_dir), _scores(c)
    if plan is None or not scores:
        return c.item(d, "not_run", "every recap is in place; the hook cannot be read: " + (
            f"{c.target} has no episodes.plan.json" if plan is None else "no shot score of the film"), want, "film.episodes.json",
            fix={"who": "root", "text": "{cli} episodes --root {root} --film {film} --plan, then {cli} shot-score --root {root} --film {film}"})
    no_hook, unscored = [], []
    for e in plan["episodes"]:
        rows = [r for r in scores.values() if r.get("scene") == e["scenes"][0] and _num(r.get("shot"))]
        if not rows:
            unscored.append(e["n"])
        elif min(rows, key=lambda r: r["shot"]).get("hook") is not True:
            no_hook.append(e["n"])
    if no_hook:
        return c.item(d, "fail", "the opening shot of episode " + ", ".join(map(str, no_hook)) + " is not marked a hook",
                      want, "the shot scores' hook marks",
                      fix={"who": "root", "text": "root's adherence review marks the opening shot (a hook) in the shot score: "
                                                  "{cli} shot-score --root {root} --film {film} --request"})
    if unscored:
        return c.item(d, "not_run", "the opening shot of episode " + ", ".join(map(str, unscored)) + " has no shot score",
                      want, "the shot scores' hook marks")
    return c.item(d, "pass", f"{len(cue['episodes'])} episode(s): every recap in place, every opening a hook", want,
                  "film.episodes.json")


def _arc_rows(c):
    """(confirmed arc, its edge cue rows) or (None, []) when the title has no confirmed score arc."""
    from . import makeinputs
    try:
        arc = makeinputs.resolved(c.rec, c.root, "score_arc")
    except (ValueError, OSError, KeyError):
        arc = None
    if not isinstance(arc, dict):
        return None, []
    from . import cli
    films = (cli._plan(c.rec)["plan"]["films"][c.film - 1])["scenes"]
    rows, _ = cli._arc_edges(films, c.film_dir, arc)
    return arc, rows


def _r_score_arc(c, d):
    arc, rows = _arc_rows(c)
    if arc is None:
        return c.item(d, "pass", "no score arc is confirmed for this title: no edge cue is promised")
    if not rows:
        return c.item(d, "not_run", f"the confirmed score arc has no edge cue to place: {c.target} has no episodes plan")
    local = arc.get("route") == "vcsl"
    gone = []
    for e in rows:
        spec = _json_file(c.root / "specs" / f"{e['scene']}.music.json")
        if not isinstance(spec, dict) or (local and e["kind"] not in {x.get("kind") for x in spec.get("edges") or []}):
            gone.append(f"{e['scene']} {e['kind']}")
    if gone:
        return c.item(d, "fail", f"{len(gone)} of {len(rows)} edge cue(s) are not in the scene's music spec: " + _some(gone),
                      "every edge cue of the confirmed arc is built")
    return c.item(d, "pass", f"{len(rows)} edge cue(s) of the confirmed arc are in the music specs", "every edge cue of the confirmed arc is built")


# ------------------------------------------------------------------------------------------------ captions
CPS_WORDS = "characters/s"   # the speed problems of qc.check_captions end "<n> characters/s, at most <cap>"


def _vtt(c):
    p = c.film_dir / f"{c.target}.vtt"
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return None
    c.evidence["captions"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return text


def _sync_cues(c):
    """The film-score's cue-sync check: the check row {loss, value}, or None when it was not measured."""
    st = _cli()._film_score_state(c.rec, c.art) if c.art else {"event": None, "fresh": False}
    if not st["fresh"]:
        return None
    doc = _json_file(c.root / (st["event"].get("path") or ""))
    row = (((doc or {}).get("checks") or {}).get("sync") or {}).get("cues")
    return row if isinstance(row, dict) and _num(row.get("loss")) else None


def _r_caption_accuracy(c, d):
    want = "captions within film.captions' limits and every cue on its measured narration unit"
    text = _vtt(c)
    if text is None:
        return c.item(d, "not_run", f"{c.target}/{c.target}.vtt is not on disk", want)
    problems = [p for p in qc.check_captions(text, c.lang) if CPS_WORDS not in p]
    if problems:
        return c.item(d, "fail", f"{len(problems)} caption problem(s): " + _some(problems), want, f"film/{c.target}/{c.target}.vtt")
    sync = _sync_cues(c)
    if sync is None:
        return c.item(d, "not_run", "the captions are clean; the film-score's cue sync check was not measured for this cut",
                      want, fix={"who": "root", "text": "{cli} film-score {target} --root {root}"})
    off = (sync.get("value") or {}).get("off")
    if sync["loss"] > 0 or (_num(off) and off > 0):
        return c.item(d, "fail", f"{off if _num(off) else 'some'} subtitle cue(s) are off their narration unit "
                      "(film-score: sync, cues)", want, f"quality/{c.target}.json")
    return c.item(d, "pass", "captions clean; every cue on its narration unit", want, f"quality/{c.target}.json")


def _r_caption_cps(c, d):
    cap = resolve_ref(d["max"], lang=c.lang)
    want = f"at most {cap:g} characters/s ({c.lang or 'default'})"
    text = _vtt(c)
    if text is None:
        return c.item(d, "not_run", f"{c.target}/{c.target}.vtt is not on disk", want)
    fast = [p for p in qc.check_captions(text, c.lang) if CPS_WORDS in p]
    if fast:
        return c.item(d, "fail", f"{len(fast)} cue(s) too fast: " + _some(fast), want, f"film/{c.target}/{c.target}.vtt")
    return c.item(d, "pass", "every cue is within the reading speed", want, f"film/{c.target}/{c.target}.vtt")


# ------------------------------------------------------------------------------------------------ label
def _r_film_label(c, d):
    if not c.translation:
        return c.item(d, "pass", "the source language: the film carries no label and none is asked", "no label on the source")
    try:
        line = film.label_line(makestate.AI_LABEL, c.lang)
    except ValueError as e:
        return c.item(d, "fail", str(e), f"the label line of {makestate.AI_LABEL!r}")
    want = f"the title, credits and END cards carry {line!r}"
    gone = _need_film(c, d)
    if gone:
        return gone
    p = c.film_dir / "cards" / "cards.json"
    doc = _json_file(p)
    if not isinstance(doc, dict):
        return c.item(d, "not_run", f"{c.target}/cards/cards.json is not on disk, so the label line cannot be read", want)
    if _file_sha(p) != c.meta.get("cards_sha256"):
        return c.item(d, "fail", "cards.json is not the one this cut was made with (its sha256 differs from the film's)", want)
    if doc.get("label") != line:
        return c.item(d, "fail", f"the cards carry {doc.get('label')!r}, not {line!r}: the film has no label line", want,
                      f"film/{c.target}/cards/cards.json")
    return c.item(d, "pass", f"the cards carry {line!r}", want, f"film/{c.target}/cards/cards.json")


def _container_tags(path):
    """The mp4's container tags {name: value}, or None when ffprobe cannot read it."""
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "json", str(path)],
                             check=True, capture_output=True, text=True).stdout
        return (json.loads(out).get("format") or {}).get("tags") or {}
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None


def _r_disclosure(c, d):
    want = f"the container's comment and description say {film.DISCLOSURE_META!r}"
    gone = _need_film(c, d)
    if gone:
        return gone
    tags = _container_tags(c.root / c.art["path"])
    if tags is None:
        return c.item(d, "not_run", f"{c.art['path']} cannot be probed for its metadata", want)
    tags = {k.lower(): v for k, v in tags.items()}
    miss = [k for k in ("comment", "description") if tags.get(k) != film.DISCLOSURE_META]
    if miss:
        return c.item(d, "fail", f"{c.art['path']} lacks the AI disclosure in its {' and '.join(miss)} tag", want, c.art["path"])
    return c.item(d, "pass", "the AI disclosure is in the container metadata", want, c.art["path"])


def _stems_dirs(c):
    """({scene: stems job}, [scenes whose mix record is missing]) from each scene's cue mix record."""
    jobs, absent = {}, []
    for sid in c.meta.get("scenes") or []:
        mix = _json_file(c.film_dir / "audio" / f"{sid}.mix.json")
        if not isinstance(mix, dict):
            absent.append(sid)
        else:
            jobs[sid] = mix
    return jobs, absent


def _composed(c, job_id) -> bool:
    """A music job composed by the local route (its licence records are the owned-composition ones, re-verified)."""
    from . import compose
    try:
        cli = _cli()
        job = next(j for j in cli._jobs(c.rec) if j["job_id"] == job_id)
        jj = cli._job_json(job)
        return jj.get("route") == "local" or compose.COMPOSER in (jj.get("model"), jj.get("repo"))
    except Exception:   # a job that cannot be read is not known to be composed
        return False


def _r_licences(c, d):
    from . import cue
    want = "every stem, sound and still has a verified licence record"
    gone = _need_film(c, d)
    if gone:
        return gone
    mixes, absent = _stems_dirs(c)
    problems, stems, seen = [], 0, set()
    for sid, mix in sorted(mixes.items()):
        job = mix.get("stems_job")
        if job and job not in seen:
            seen.add(job)
            sdir = c.root / "music" / job
            if not sdir.is_dir():
                problems.append(f"{sid}: the stems folder music/{job} is missing")
            else:
                problems += [f"{job}: {p}" for p in cue.stem_licence_problems(sdir, composed=_composed(c, job))]
                stems += len([p for p in sdir.iterdir() if p.suffix.lower() in cue.STEM_EXTS])
        for kind in ("ambience", "foley"):
            for e in (mix.get("fx") or {}).get(kind) or []:
                lic = e.get("licence")
                if not (isinstance(lic, dict) and lic.get("basis")):
                    problems.append(f"{sid}: {kind} {Path(str(e.get('path'))).name} has no licence record in the cue's mix")
    blockers = ((c.meta.get("stills") or {}).get("release_blockers")) or []
    problems += [f"still {b.get('key')}: {b.get('blocker')}" for b in blockers]
    if problems:
        return c.item(d, "fail", f"{len(problems)} licence problem(s): " + _some(problems), want)
    if not mixes:
        return c.item(d, "not_run", "no cue mix record of the film's scenes: the stems cannot be traced"
                      + (f" ({', '.join(absent)})" if absent else ""), want)
    return c.item(d, "pass", f"{stems} stem(s) in {len(seen)} music job(s), the sounds and the stills carry a licence record "
                  + (f"(no mix record of {', '.join(absent)})" if absent else ""), want)


def _bible(c):
    """(path of the world bible, the root it belongs to): the film's own, else the source root's of a derived child."""
    for root in (c.root, _source_root(c)):
        if root is not None and (root / "specs" / "world-bible.json").is_file():
            return root / "specs" / "world-bible.json", root
    return None, None


def _source_root(c):
    d = (c.rec.data.get("source") or {}).get("derived_from")
    return (c.root / d["root"]).resolve() if isinstance(d, dict) and d.get("root") else None


def _r_period(c, d):
    want = "no period-wrong term in the world bible, or the owner's recorded reason for it"
    path, home = _bible(c)
    if path is None:
        return c.item(d, "not_run", "no world bible (specs/world-bible.json) to check", want,
                      fix={"who": "root", "text": "{cli} lookbook-check --root {root}"})
    try:
        bible = json.loads(path.read_text(encoding="utf-8"))
        lex = periodcheck.load_lexicon()
        period = periodcheck.period_of(bible, lex)
        found = periodcheck.check(periodcheck.bible_texts(bible, lex), lex, period)
        held = periodcheck.overrides(home)
    except (OSError, ValueError) as e:
        return c.item(d, "not_run", f"the period check cannot run: {e}", want)
    if not found:
        return c.item(d, "pass", f"no period-wrong term ({period})", want)
    open_ = [f for f in found if f["term"] not in held]
    if open_:
        return c.item(d, "fail", f"{len(open_)} period-wrong term(s) ({period}): "
                      + _some(f"{f['term']!r} in {f['where']}" for f in open_), want)
    terms = sorted({f["term"] for f in found})
    return c.item(d, "owner_accepted", f"{len(found)} term(s) stand on the owner's recorded reasons: " + _some(terms), want,
                  "picks/gate-overrides.json: " + ", ".join(f"period:{t}" for t in terms))


def _r_factcheck(c, d):
    want = "the reviewer's factcheck.json bound to the current scripts, every claim supported"
    ad = (c.rec.data.get("source") or {}).get("adapter") or {}
    from . import sourcerights
    p = sourcerights.resolve_stored(str(ad.get("input_path") or ""), c.rec.root).parent / "factcheck.json"
    doc = _json_file(p) if ad.get("input_path") else None
    if not isinstance(doc, dict):
        return c.item(d, "fail", f"no factcheck.json beside the series outline ({p})", want)
    sha = ad.get("input_sha256")
    why = []
    if doc.get("schema") != "eav.series-factcheck/1":
        why.append("its schema is not eav.series-factcheck/1")
    if doc.get("scripts_sha256") != sha:
        why.append("it was written for other scripts than the current ones")
    if doc.get("role") != "reviewer" or not str(doc.get("by") or "").strip():
        why.append("it is not signed by a reviewer")
    bad = [f"anchor {r.get('anchor_index')} [{r.get('n')}] is {r.get('verdict')}" for r in doc.get("claims") or []
           if isinstance(r, dict) and r.get("verdict") != "supported"]
    if bad:
        why.append(_some(bad))
    if why:
        return c.item(d, "fail", "; ".join(why), want, str(p))
    return c.item(d, "pass", f"{len(doc.get('claims') or [])} claim(s) supported by {doc['by']}", want, str(p))


READERS.update({"episodes": _r_episodes, "hook_recap": _r_hook_recap, "score_arc": _r_score_arc,
                "caption_accuracy": _r_caption_accuracy, "caption_cps": _r_caption_cps, "film_label": _r_film_label,
                "disclosure": _r_disclosure, "licences": _r_licences, "period": _r_period, "factcheck": _r_factcheck})


# ------------------------------------------------------------------------------------------------ growth (advisory)
def _soft(c, d, status):
    """An advisory item never fails a film: anything but a pass is `advisory`, unless a pack made it blocking."""
    return status if status == "pass" or d["blocking"] else "advisory"


_RETENTION_RULE = {"story.rehook_spacing": "rehook_spacing", "story.chapter_cards": "chapter_cards"}


def _r_retention(c, d):
    doc = retention.read(c.root, c.target)
    rule = _RETENTION_RULE.get(d["id"], d["id"].partition(".")[2])
    want = (f"no stretch over {resolve_ref(d['max']):g} s without a new beat" if "max" in d else
            "a chapter card every {:g}-{:g} s".format(*resolve_ref(d["range"])) if "range" in d else rule)
    if doc is None:
        return c.item(d, _soft(c, d, "not_run"), f"no retention plan make/retention/{c.target}.json", want)
    kw = {"rehook_max_s": resolve_ref(d["max"])} if "max" in d else {"chapter_s": tuple(resolve_ref(d["range"]))} if "range" in d else {}
    row = next((f for f in retention.check(doc, **kw) if f["rule"] == rule), None)
    if row is None:
        return c.item(d, _soft(c, d, "not_run"), f"the retention plan has no rule {rule}", want)
    return c.item(d, _soft(c, d, row["status"]), row["detail"], want, f"make/retention/{c.target}.json")


def _r_packaging(c, d):
    st = packaging.status(c.root, c.target)
    want = "3 titles and 3 thumbnails with their checks, and a recorded pick (the skill's or the owner's)"
    if not st["present"]:
        return c.item(d, _soft(c, d, "not_run"), st["detail"], want)
    ok = st["picked"] and st["fails"] == 0
    return c.item(d, _soft(c, d, "pass" if ok else "fail"), st["detail"], want, f"make/packaging/{c.target}/options.json")


def _r_benchmark(c, d):
    rows = benchmark.report(c.root, c.target)["targets"]
    ran = [r for r in rows if r["status"] != "not_run"]
    bad = [r["id"] for r in ran if r["status"] == "fail"]
    seen = (f"{len(ran)} of {len(rows)} observed target(s) measured, {len(bad)} off: {_some(bad) or 'none'} "
            "(observed in the references, not proven)")
    status = "fail" if bad else "pass" if len(ran) == len(rows) else "not_run"   # a target not measured is never a pass
    return c.item(d, _soft(c, d, status), seen, "the reference benchmark's targets", "references/reference-benchmark.json")


READERS.update({"retention": _r_retention, "packaging": _r_packaging, "benchmark": _r_benchmark})


# ------------------------------------------------------------------------------------------------ critique (advisory)
CRITIQUE_REPORT = Path("make") / "critique" / "report.json"
CRITIQUE_SCHEMA = "eav.critique-report/1"


def _not_run(node) -> list:
    """The ids of every check or judged item inside `node` whose status is not_run."""
    found = []
    if isinstance(node, dict):
        if node.get("status") == "not_run":
            found.append(str(node.get("id") or node.get("check") or "?"))
        for v in node.values():
            found += _not_run(v)
    elif isinstance(node, list):
        for v in node:
            found += _not_run(v)
    return found


def _stop_reason(doc) -> str:
    stops = doc.get("stops")
    if isinstance(stops, dict):
        stops = stops.get("reason")
    elif isinstance(stops, list):
        stops = next((s.get("reason") if isinstance(s, dict) else s for s in stops if s), None)
    return str(stops or "none recorded")


def _r_critique(c, d):
    """The critique loop's last report (eav.critique-report/1) is a pass only when its final verdict is `met` and no
    judged item is still not_run. Anything else is advice; `met` is a proposal for the owner's G5 watch, not an approval."""
    want = "the critique loop's final verdict `met`, with no judged item not_run"
    try:
        doc = json.loads((c.root / CRITIQUE_REPORT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = None
    if not isinstance(doc, dict) or doc.get("schema") != CRITIQUE_SCHEMA:
        return c.item(d, _soft(c, d, "not_run"), f"no readable {CRITIQUE_SCHEMA} at {CRITIQUE_REPORT.as_posix()}", want)
    verdict, why = doc.get("verdict"), _stop_reason(doc)
    rounds = doc.get("rounds") if isinstance(doc.get("rounds"), list) else []
    final = {k: v for k, v in doc.items() if k != "rounds"}
    open_ids = _not_run([final, rounds[-1] if rounds else None])
    if verdict == "met" and not open_ids:
        return c.item(d, _soft(c, d, "pass"), f"verdict met after {len(rounds)} round(s), no judged item not_run", want,
                      CRITIQUE_REPORT.as_posix())
    seen = (f"verdict {verdict!r} (stop: {why}) after {len(rounds)} round(s)"
            + (f"; not_run: {_some(sorted(set(open_ids)))}" if open_ids else ""))
    return c.item(d, _soft(c, d, "fail"), seen, want, CRITIQUE_REPORT.as_posix())


READERS.update({"critique": _r_critique})


def _applies(c, d) -> bool:
    when = d.get("when")
    if when == "pack":
        return c.pack is not None
    if when == "series":
        return ((c.rec.data.get("source") or {}).get("adapter") or {}).get("id") == "series"
    if when == "growth":   # only a title the growth engine planned: every other report stays as it was
        return any((c.root / "make" / name).is_dir() for name in GROWTH_DIRS)
    if when == "critique":   # only a title the critique loop has run on (make/critique exists)
        return (c.root / "make" / "critique").is_dir()
    return True


def _run(c, defs, dimension) -> list:
    return [READERS[d["reads"]](c, d) for d in defs
            if d["dimension"] == dimension and d["reads"] in READERS and _applies(c, d)]


def _picture(c, defs) -> list:
    return _run(c, defs, "picture")


def _motion(c, defs) -> list:
    return _run(c, defs, "motion")


def _sound(c, defs) -> list:
    return _run(c, defs, "sound")


def _story(c, defs) -> list:
    return _run(c, defs, "story")


def _captions(c, defs) -> list:
    return _run(c, defs, "captions")


def _label(c, defs) -> list:
    return _run(c, defs, "label")


def _field(item, name):
    return item[name] if isinstance(item, dict) else getattr(item, name)


def verdict(items) -> tuple:
    """('blocked', [ids]) when any blocking item is `fail` or `not_run`, else ('ready_for_owner', []). `not_run` is
    never a pass; `ready_for_owner` is a proposal for the owner's watch, never an approval."""
    fails = [_field(i, "id") for i in items if _field(i, "blocking") and _field(i, "status") in ("fail", "not_run")]
    return ("blocked" if fails else "ready_for_owner"), fails


def _dimension_rows(items) -> dict:
    rows = {}
    for dim in DIMENSIONS:
        mine = [i for i in items if _field(i, "dimension") == dim]
        judged = [i for i in mine if _field(i, "status") != "advisory"]
        good = [i for i in judged if _field(i, "status") in ("pass", "owner_accepted")]
        rows[dim] = {"score": round(100 * len(good) / len(judged)) if judged else 100,
                     "fails": sum(1 for i in mine if _field(i, "blocking") and _field(i, "status") in ("fail", "not_run"))}
    return rows


def evaluate(root, target, *, lang=None, rec=None, now=None) -> dict:
    """The eav.rubric-report/1 of one finished film, without its own sha. Pure: it reads the record and the reports the
    toolkit already wrote and writes nothing. `now` is accepted and unused: a report carries no clock, so the same
    inputs always give the same bytes. The film is the latest assembled one of `target`; the confirmed style pack (if
    any) tightens the base items."""
    from .record import Record
    rec = rec or Record.load(root)
    doc = load(PATH)
    c = _Ctx(root, rec, target, lang)
    pack = c.pack_info
    defs = effective(doc, pack["id"] if pack else None, pack["version"] if pack else None)
    items = []
    for dim in DIMENSIONS:
        items += _DIMENSIONS[dim](c, defs)
    v, fails = verdict(items)
    return {"schema": REPORT_SCHEMA, "target": target, "lang": c.lang, "role": "translation" if c.translation else "source",
            "label": makestate.AI_LABEL if c.translation else None,
            "rubric": {"version": doc["version"], "sha256": sha256(PATH)}, "pack": pack,
            "film": {"mp4_sha256": (c.art or {}).get("sha256"), "path": (c.art or {}).get("path")},
            "evidence": {k: v_ for k, v_ in sorted(c.evidence.items()) if v_},
            "items": [i._asdict() for i in items], "dimensions": _dimension_rows(items),
            "verdict": v, "blocking_fails": fails}


_DIMENSIONS = {"picture": _picture, "motion": _motion, "sound": _sound, "story": _story, "captions": _captions,
               "label": _label}


def dump(report) -> str:
    return json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write(root, report) -> tuple:
    """(path, sha256): make/review/rubric-<target>.json written atomically with its rubric-<target>.sha256 sidecar.
    The file is rewritten only when its bytes differ, so the same inputs leave one file and one sha."""
    target = report["target"]
    p, side = report_path(root, target), sidecar_path(root, target)
    data = dump(report).encode("utf-8")
    sha = hashlib.sha256(data).hexdigest()
    if not (p.is_file() and p.read_bytes() == data):
        _atomic(p, data)
    if not (side.is_file() and side.read_text(encoding="utf-8").strip() == sha):
        _atomic(side, (sha + "\n").encode("utf-8"))
    return p, sha


def _atomic(p: Path, data: bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=f".{p.stem}-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def read_report(root, target):
    """(report, sha256 of its bytes, the sidecar's sha256 or None), or (None, None, None) when there is no report."""
    p = report_path(root, target)
    if not p.is_file():
        return None, None, None
    raw = p.read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None, None, None
    side = sidecar_path(root, target)
    return doc, hashlib.sha256(raw).hexdigest(), (side.read_text(encoding="utf-8").strip() if side.is_file() else None)
