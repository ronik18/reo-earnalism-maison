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
import tempfile
from collections import namedtuple
from pathlib import Path

from . import episodes, film, film_quality, languages, makestate, qc, quality, shotscore, stylepacks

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
def _r_shot_scores(c, d):
    thr = min_of(d, pack=c.pack, lang=c.lang)
    scores = shotscore.read_scores(c.root, c.film)
    if not scores:
        return c.item(d, "not_run", f"no shot score files of {c.target} under quality/shots", f"every shot >= {thr:g}",
                      fix={"who": "root", "text": "score the shots: {cli} shot-score --root {root} --film {film}"})
    c.evidence["shot_scores"] = episodes.shot_report_sha256(c.root, c.film)
    rows = {k: (s.get("total") if _num(s.get("total")) else None) for k, s in scores.items()}
    low = [(k, t) for k, t in sorted(rows.items(), key=lambda kv: (kv[1] is None, kv[1] or 0, kv[0]))
           if t is None or t < thr or scores[k].get("status") == "blocked"]
    if low:
        return c.item(d, "fail", f"{len(low)} of {len(rows)} shot(s) below {thr:g} or blocked: "
                      + _some(f"{k} {'unscored' if t is None else format(t, 'g')}" for k, t in low), f"every shot >= {thr:g}")
    k, t = min(rows.items(), key=lambda kv: (kv[1], kv[0]))
    return c.item(d, "pass", f"{len(rows)} shot(s), the lowest {k} at {t:g}", f"every shot >= {thr:g}")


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
    scores = shotscore.read_scores(c.root, c.film)
    takes = {k: s for k, s in scores.items() if s.get("kind") == "film_clips"}
    wan = [s for s in c.meta.get("shot_spans") or [] if s.get("motion") == "wan"]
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
    if unrun or not vc.get("takes"):
        return c.item(d, "not_run", seen, want, cites,
                      fix={"who": "operator", "text": "run the word check of the narration takes: {cli} orchestrate --root {root}"})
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


def _applies(c, d) -> bool:
    when = d.get("when")
    if when == "pack":
        return c.pack is not None
    if when == "series":
        return ((c.rec.data.get("source") or {}).get("adapter") or {}).get("id") == "series"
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


_DIMENSIONS = {"picture": _picture, "motion": _motion, "sound": _sound,
               "story": lambda c, defs: [], "captions": lambda c, defs: [], "label": lambda c, defs: []}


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
