"""The sheet brief lint: wording in a reference sheet or plate brief that the reviews show is drawn as a defect.

Why (16 Dec 2026): of 366 reviewed sheet candidates 7 were clean, and when the first candidate of a subject had a high
defect, another seed of the same prompt was clean in 0 of 156 cases: the defect is asked for by the brief, so it is
cheaper to change the brief before GPU time is spent than to add seeds after. The learned rules of
learning/rules.json are not read where a sheet prompt is written; these rules are.

references/sheet-brief-rules.json (eav.sheet-brief-rules/1): {schema, version, about, rules, changes}. A rule is exactly
{id, scope: [anchor|plate], fields: [prompt|style], pattern, predicts, level: advice|hard, why, instead,
evidence: {incidents, titles}, detail?}. `pattern` is a regular expression searched in each named field with the case
ignored and a word boundary on both sides; `predicts` is a kind of references/defect-kinds.json; `detail`, when given,
is the same kind of pattern for the words a reviewer uses for that defect (the backtest's narrower count). Level
policy, checked by `validate_rules`: hard only with evidence of 2 incidents or more in 2 titles or more; one title's
experience never blocks.

`lint_spec(spec, rules)` reads a sheets spec in either form: the built form refsheets.sheets_spec writes
({items: [{key: anchor-<name>-<state> | plate-<location>-<tod>, prompt, negative, ...}]}) or its input form
({anchors: [{name, state, prompt}], plates: [{location, tod, prompt}]}). Fields: `prompt` is the item's positive
prompt (the negative prompt is never read: naming a thing there is the cure); `style` is the style line the builder
adds, which no spec file carries: a caller that knows it passes spec["style"], either a text (the confirmed pack's
prefix, which colab_jobs puts on plates only) or {anchor: text, plate: text}; an item's own "style" wins. It returns
[{rule, level, key, scope, field, match, predicts, instead}] and reads and writes nothing.

`advisory` is what a sheets build calls after the job is built: the findings as "brief-lint:" lines and
<job dir>/brief-lint.json (eav.brief-lint/1: {schema, rules_version, findings}). It never changes the job.

`backtest(roots)` scores the rules on every reviewed sheets job of the given title roots and `predictions(roots)`
records what they say about jobs built and not yet run. Both read only: <root>/record.json (artifacts of kind
colab_job and sheets with meta.job_id; events import/accepted and job/superseded|closed|retired),
<root>/review/still-review.json (records by media sha256: defects[{severity, kind, detail}]), <root>/specs/*.json and,
when it is on disk, <root>/jobs/<job>/inputs.zip (job.json: the style line the job was really built with). A job
record does not name its spec file, so the spec is found by the file name's own words (every word of the spec's name
is in the job id; the most specific file wins; a leg is l<N>, l<N>of<M> or leg<N>) and, for an imported job, checked
against the keys it returned; a job whose spec cannot be told that way is listed and left out.

No clock, no network, standard library only.
"""
import hashlib
import json
import os
import re
import zipfile
from pathlib import Path

from . import defectmap, defects

SCHEMA = "eav.sheet-brief-rules/1"
LINT_SCHEMA = "eav.brief-lint/1"
BACKTEST_SCHEMA = "eav.sheet-lint-backtest/1"
PREDICTIONS_SCHEMA = "eav.sheet-lint-predictions/1"
PATH = Path(__file__).resolve().parents[2] / "references" / "sheet-brief-rules.json"
SIDE_FILE = "brief-lint.json"
SCOPES = ("anchor", "plate")
FIELDS = ("prompt", "style")
LEVELS = ("advice", "hard")
HARD_INCIDENTS, HARD_TITLES = 2, 2
RULE_KEYS = ("id", "scope", "fields", "pattern", "predicts", "level", "why", "instead", "evidence")
OPTIONAL_KEYS = ("detail",)
FINDING_KEYS = ("rule", "level", "key", "scope", "field", "match", "predicts", "instead")
PENDING = "recorded before these jobs ran; compare with their still reviews"
READING = ("The rules were written after these reviews were read, so this is a fit check of the rules against the "
           "records they were drawn from, not a validation. The validation is the predictions file of the same date, "
           "recorded before the next jobs ran, and it is pending.")
HOW = ("One subject is one key of one job. Per rule, over the subjects of the rule's scope: `fired` is the subjects "
       "whose brief the rule matched; a true positive is a fired subject where the review recorded a HIGH defect of the "
       "predicted kind on any candidate (the reviewer's kind word through eav/defectmap.py); `missed` lists the subjects "
       "with such a defect where the rule did not fire; `base_rate_not_fired` is their share of the subjects it did not "
       "fire on, to set beside the precision. `named` is the narrower count each rule's evidence block is filled from: "
       "the review, at any severity, names the rule's own defect (a defect whose detail matches the rule's `detail`; "
       "without one, a defect of the predicted kind), and `titles` is the number of titles with such a true positive.")
_KEY = re.compile(r"(anchor|plate)-[a-z0-9]+(?:-[a-z0-9]+)+")     # colab_jobs.SHEETS_KEY (kept equal by a test)
_CANDIDATE = re.compile(r"(?P<base>.+)--c(?P<c>\d+)\.png")
_LEG = re.compile(r"l(?:eg)?(\d+)(?:of\d+)?")


def _pattern(text):
    """A rule's pattern as it is searched: case ignored, a word boundary on both sides."""
    return re.compile(r"(?<!\w)(?:" + text + r")(?!\w)", re.IGNORECASE)


def _whole(n) -> bool:
    return isinstance(n, int) and not isinstance(n, bool) and n >= 0


def validate_rules(doc, kinds) -> list:
    """Every fault of a rule file as one sentence ([] when it is sound). `kinds` is the taxonomy's kinds."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or not isinstance(doc.get("rules"), list):
        return [f"not an {SCHEMA} file with a list of rules"]
    out = []
    version = doc.get("version")
    if not _whole(version) or version < 1:
        out.append("version is a whole number from 1, raised with every change of the rules")
    changes = doc.get("changes")
    if not isinstance(changes, list) or not any(isinstance(c, dict) and c.get("version") == version for c in changes):
        out.append(f"changes has no line for version {version!r} (each change of the rules says what changed and when)")
    seen = set()
    for r in doc["rules"]:
        rid = r.get("id") if isinstance(r, dict) else None
        if not isinstance(rid, str) or not rid.strip() or rid in seen:
            out.append(f"rule id {rid!r} is missing or repeated")
            continue
        seen.add(rid)
        said = len(out)
        unknown = sorted(set(r) - set(RULE_KEYS) - set(OPTIONAL_KEYS))
        if unknown:
            out.append(f"rule {rid}: unknown field(s) {unknown}")
        for name, allowed in (("scope", SCOPES), ("fields", FIELDS)):
            v = r.get(name)
            if not isinstance(v, list) or not v or any(x not in allowed for x in v):
                out.append(f"rule {rid}: {name} is a list of {', '.join(allowed)}")
        for name in ("pattern",) + tuple(k for k in OPTIONAL_KEYS if k in r):
            try:
                if not isinstance(r.get(name), str) or not r[name].strip():
                    raise TypeError
                _pattern(r[name])
            except (re.error, TypeError):
                out.append(f"rule {rid}: {name} is not a regular expression")
        if r.get("predicts") not in kinds:
            out.append(f"rule {rid}: predicts {r.get('predicts')!r} is not a kind of references/defect-kinds.json")
        if r.get("level") not in LEVELS:
            out.append(f"rule {rid}: level is one of {', '.join(LEVELS)}")
        for name, what in (("why", "the evidence the rule rests on, with its counts and dates"),
                           ("instead", "what to write instead")):
            if not isinstance(r.get(name), str) or not r[name].strip():
                out.append(f"rule {rid}: {name} is empty ({what})")
        ev = r.get("evidence")
        if not isinstance(ev, dict) or set(ev) != {"incidents", "titles"} or not all(_whole(v) for v in ev.values()) \
                or ev["titles"] > ev["incidents"]:
            out.append(f"rule {rid}: evidence is {{incidents, titles}}: whole numbers, never more titles than incidents")
        elif r.get("level") == "hard" and (ev["incidents"] < HARD_INCIDENTS or ev["titles"] < HARD_TITLES):
            out.append(f"rule {rid}: level hard needs {HARD_INCIDENTS} incidents or more in {HARD_TITLES} titles or "
                       f"more, and its evidence is {ev['incidents']} in {ev['titles']}: it must be advice (one title's "
                       "experience never blocks)")
        if len(out) > said + 1:      # one sentence per rule: the first fault names it
            del out[said + 1:]
    return out


def load_rules(path=None) -> dict:
    """The rule file, checked; ValueError names the first fault."""
    p = Path(path or PATH)
    doc = json.loads(p.read_text(encoding="utf-8"))
    problems = validate_rules(doc, defects.kinds())
    if problems:
        raise ValueError(f"{p}: {problems[0]}")
    return doc


def version_of(doc) -> str:
    return f"{doc['schema']}#{doc['version']}"


def scope_of(key):
    """anchor or plate for a sheet or plate key, else None."""
    m = _KEY.fullmatch(key) if isinstance(key, str) else None
    return m.group(1) if m else None


def subjects(spec) -> list:
    """[{key, scope, prompt, style}] of a sheets spec in either form (see the module doc); ValueError when it is not
    one. `style` is the item's own line, else the spec's for that scope, else None."""
    if not isinstance(spec, dict):
        raise ValueError("a sheets spec is an object with items, or with anchors and/or plates")
    rows = []
    if "items" in spec:
        if not isinstance(spec["items"], list):
            raise ValueError("a sheets spec's items is a list")
        rows = [(e.get("key") if isinstance(e, dict) else None, e) for e in spec["items"]]
    elif spec.get("anchors") or spec.get("plates"):
        for kind, a, b in (("anchor", "name", "state"), ("plate", "location", "tod")):   # refsheets.sheets_spec's keys
            for e in spec.get(kind + "s") or []:
                rows.append((f"{kind}-{e.get(a)}-{e.get(b)}" if isinstance(e, dict) else None, e))
    else:
        raise ValueError("a sheets spec is an object with items, or with anchors and/or plates")
    whole = spec.get("style")
    out = []
    for key, e in rows:
        scope = scope_of(key)
        if scope is None or not isinstance(e.get("prompt"), str):
            raise ValueError(f"sheets item {key!r} needs an anchor-<name>-<state> or plate-<location>-<tod> key and a prompt")
        style = e.get("style")
        if style is None:   # the confirmed pack's prefix goes on plates only (colab_jobs._sheets_items)
            style = whole.get(scope) if isinstance(whole, dict) else whole if scope == "plate" else None
        out.append({"key": key, "scope": scope, "prompt": e["prompt"], "style": style if isinstance(style, str) else None})
    return out


def lint_spec(spec, rules) -> list:
    """The findings of the rules (a loaded rule file, or its list of rules) over a sheets spec: one per rule, subject
    and field, in the spec's order then the rules'. `match` is each matched wording once, lower case, in order."""
    rules = rules["rules"] if isinstance(rules, dict) else rules
    compiled = [(r, _pattern(r["pattern"])) for r in rules]
    out = []
    for s in subjects(spec):
        for r, pat in compiled:
            if s["scope"] not in r["scope"]:
                continue
            for field in r["fields"]:
                words = list(dict.fromkeys(m.group(0).lower() for m in pat.finditer(s[field] or "")))
                if words:
                    out.append({"rule": r["id"], "level": r["level"], "key": s["key"], "scope": s["scope"],
                                "field": field, "match": ", ".join(words), "predicts": r["predicts"],
                                "instead": r["instead"]})
    return out


def lines(findings) -> list:
    """One line per finding: the level, the subject, the rule, the matched words, what to write instead."""
    return [f"{'HARD  ' if f['level'] == 'hard' else 'advice'} {f['key']} {f['rule']}: \"{f['match']}\" in the "
            f"{f['field']} predicts {f['predicts']}. Instead: {f['instead']}" for f in findings]


def style_of(root):
    """(the style line a sheets build of this title root puts on plates, None) from the owner's confirmed style pack
    and the title's override; (None, None) when the root has no record or no pack; (None, why) when it cannot be read."""
    if not (Path(root) / "record.json").is_file():
        return None, None
    try:
        from . import colab_jobs
        from .record import Record
        pack = colab_jobs._confirmed_pack(Record.load(root))
    except (OSError, ValueError, KeyError, TypeError) as e:
        return None, str(e)
    return (pack["prefix"] if pack else None), None


def advisory(spec, job_dir, root=None, path=None) -> list:
    """After a sheets job is built: lint its spec (with the title's style line when `root` has one), write
    <job_dir>/brief-lint.json and return the "brief-lint:" lines. Advisory only: the job's files are not touched."""
    doc = load_rules(path)
    view, said = spec, []
    if root is not None and "style" not in spec:
        style, why = style_of(root)
        if why:
            said.append(f"brief-lint: the style line was not read ({why}); only the prompts were checked")
        elif style:
            view = {**spec, "style": style}
    found = lint_spec(view, doc)
    side = Path(job_dir) / SIDE_FILE
    side.write_text(json.dumps({"schema": LINT_SCHEMA, "rules_version": version_of(doc), "findings": found},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not found:
        return said + [f"brief-lint: no finding ({version_of(doc)}) -> {side}"]
    hard = sum(1 for f in found if f["level"] == "hard")
    return said + [f"brief-lint: {line}" for line in lines(found)] + [
        f"brief-lint: {len(found)} finding(s), {hard} hard, on {len({f['key'] for f in found})} subject(s) "
        f"({version_of(doc)}) -> {side}. Advisory: the job is built as specified; a changed brief is a new spec and "
        "a new job."]


# ---- the records: reviewed jobs (backtest) and jobs not yet run (predictions) -------------------------------------------

def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _labels(roots) -> dict:
    """{root: its path under the roots' common folder} (one root: its own name)."""
    paths = [Path(r).resolve() for r in roots]
    base = Path(os.path.commonpath([str(p.parent) for p in paths])) if paths else Path()
    return {r: p.relative_to(base).as_posix() for r, p in zip(roots, paths)}


def sheet_jobs(root) -> list:
    """The sheets jobs of <root>/record.json in build order: [{job, imported, ended, keys: {key: [(candidate, sha256)]}}]."""
    rec = _json(Path(root) / "record.json")
    jobs, done = {}, {"accepted": set(), "ended": set()}
    for e in rec.get("events") or []:
        d = e.get("detail") if isinstance(e.get("detail"), dict) else {}
        if e.get("stage") == "import" and e.get("result") == "accepted":
            done["accepted"].add(d.get("job_id"))
        elif e.get("stage") == "job" and e.get("result") in ("superseded", "closed"):
            done["ended"].add(d.get("job_id"))
        elif e.get("stage") == "job" and e.get("result") == "retired":
            done["ended"].update(d.get("jobs") or [])
    for a in rec.get("artifacts") or []:
        m = a.get("meta") if isinstance(a.get("meta"), dict) else {}
        job = m.get("job_id")
        if a.get("kind") == "colab_job" and m.get("job_kind") == "sheets":
            jobs.setdefault(job, {"job": job, "keys": {}})
        elif a.get("kind") == "sheets" and job:
            c = _CANDIDATE.fullmatch(Path(a.get("path", "")).name)
            if c:
                jobs.setdefault(job, {"job": job, "keys": {}})["keys"].setdefault(c["base"], []).append(
                    (int(c["c"]), a.get("sha256")))
    for j in jobs.values():
        j["imported"] = bool(j["keys"]) or j["job"] in done["accepted"]
        j["ended"] = j["job"] in done["ended"]
    return list(jobs.values())


def _words(name) -> set:
    out = set()
    for w in re.split(r"[-_.]+", name.lower()):
        leg = _LEG.fullmatch(w)
        out.add(f"leg {int(leg.group(1))}" if leg else w)
    return out - {"", "sheets"}


def spec_for(root, job) -> tuple:
    """(path, spec, how) of the spec file a sheets job was built from, or (None, None, why not); see the module doc."""
    have, best = _words(job["job"]), []
    for p in sorted((Path(root) / "specs").glob("*.json")):
        try:
            doc = _json(p)
            keys = [s["key"] for s in subjects(doc)] if isinstance(doc, dict) and "items" in doc else None
        except (OSError, ValueError, AttributeError):
            continue
        if keys and _words(p.stem) <= have:
            best.append((len(_words(p.stem)), p, doc, keys))
    top = [b for b in best if b[0] == max(x[0] for x in best)]
    if len(top) != 1 or not top[0][0]:
        return None, None, "no one spec file is named by the job id's own words"
    _, p, doc, keys = top[0]
    if job["keys"] and set(keys) != set(job["keys"]):
        return None, None, f"{p.name} does not hold the keys the job returned"
    return p, doc, "file name and returned keys" if job["keys"] else "file name"


def built_styles(root, job, spec):
    """{key: the style line before the brief in the built job's own prompt ("" when none)} from
    <root>/jobs/<job>/inputs.zip, or None when the zip is not on disk (it is not kept in git) or it is another spec's."""
    z = Path(root) / "jobs" / job / "inputs.zip"
    if not z.is_file():
        return None
    try:
        with zipfile.ZipFile(z) as f:
            built = {i.get("base"): i.get("prompt", "") for i in json.loads(f.read("job.json")).get("items", [])}
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return None
    out = {}
    for s in subjects(spec):
        at = built.get(s["key"], "").find(s["prompt"].strip())
        if at < 0:
            return None
        out[s["key"]] = built[s["key"]][:at].strip()
    return out


def _rate(n, d):
    return round(n / d, 3) if d else None


def _tally(rows, rid):
    """fired, true_positive, false_positive, missed (count), precision, recall of one rule over subject rows."""
    fired = [s for s in rows if rid in s["fired"]]
    tp = sum(1 for s in fired if rid in s["hit"])
    missed = sum(1 for s in rows if rid not in s["fired"] and rid in s["hit"])
    return {"fired": len(fired), "true_positive": tp, "false_positive": len(fired) - tp, "missed": missed,
            "precision": _rate(tp, len(fired)), "recall": _rate(tp, tp + missed)}


def backtest(roots, doc=None) -> dict:
    """The rules against every reviewed sheets job of the title roots (see the module doc for what is read); the
    counts are defined in HOW, which the returned document carries."""
    doc = doc if doc is not None else load_rules()
    vocabulary = defectmap.load()
    labels = _labels(roots)
    compiled = {r["id"]: _pattern(r["detail"]) if r.get("detail") else None for r in doc["rules"]}
    rows, no_spec, jobs, styled = [], [], 0, 0
    for root in roots:
        review = _json(Path(root) / "review" / "still-review.json").get("records", {})
        for job in sheet_jobs(root):
            seen = {k: [review[sha] for _, sha in sorted(cs) if sha in review] for k, cs in job["keys"].items()}
            if not any(seen.values()):
                continue
            jobs += 1
            path, spec, _ = spec_for(root, job)
            if spec is None:
                no_spec.append(f"{labels[root]}/{job['job']}")
                continue
            styles = built_styles(root, job["job"], spec)
            view = {**spec, "items": [{**i, **({"style": styles[i["key"]]} if styles else {})} for i in spec["items"]]}
            found = lint_spec(view, doc)
            for s in subjects(spec):
                if not seen.get(s["key"]):
                    continue
                defs = [(d.get("severity"), defectmap.classify(d.get("kind"), s["scope"], d.get("detail", ""),
                                                               vocabulary)["kind"], defectmap._text(d.get("detail", "")))
                        for rec in seen[s["key"]] for d in rec.get("defects") or []]
                high = sorted({k for sev, k, _ in defs if sev == "high" and k})
                named = [r["id"] for r in doc["rules"] if s["scope"] in r["scope"] and any(
                    compiled[r["id"]].search(text) if compiled[r["id"]] else k == r["predicts"] for _, k, text in defs)]
                styled += bool(styles)
                rows.append({"title": labels[root], "job": job["job"], "key": s["key"], "scope": s["scope"],
                             "spec": Path(path).relative_to(root).as_posix(), "style_line_known": bool(styles),
                             "candidates": len(seen[s["key"]]),
                             "fired": [r["id"] for r in doc["rules"]
                                       if any(f["key"] == s["key"] and f["rule"] == r["id"] for f in found)],
                             "high_kinds": high, "named": named})
    out = {}
    for r in doc["rules"]:
        rid = r["id"]
        mine = [{**s, "hit": [rid] if r["predicts"] in s["high_kinds"] else []} for s in rows if s["scope"] in r["scope"]]
        t = _tally(mine, rid)
        quiet = [s for s in mine if rid not in s["fired"]]
        narrow = _tally([{**s, "hit": s["named"]} for s in mine], rid)
        out[rid] = {"level": r["level"], "predicts": r["predicts"], **{k: t[k] for k in (
                        "fired", "true_positive", "false_positive")}, "not_fired": len(quiet),
                    "missed": [f"{s['title']}/{s['job']}/{s['key']}" for s in quiet if s["hit"]],
                    "precision": t["precision"], "recall": t["recall"],
                    "base_rate_not_fired": _rate(sum(1 for s in quiet if s["hit"]), len(quiet)),
                    "named": {**{k: narrow[k] for k in ("true_positive", "false_positive", "missed", "precision",
                                                       "recall")},
                              "titles": len({s["title"] for s in mine if rid in s["fired"] and rid in s["named"]})},
                    "by_title": {t_: _tally([s for s in mine if s["title"] == t_], rid)
                                 for t_ in sorted({s["title"] for s in mine})}}
    return {"schema": BACKTEST_SCHEMA, "rules_version": version_of(doc), "reading": READING,
            "how": HOW,
            "titles": [labels[r] for r in roots], "jobs": jobs, "jobs_without_a_spec": no_spec,
            "subjects_reviewed": len(rows), "candidates_reviewed": sum(s["candidates"] for s in rows),
            "style_line": {"subjects_with_the_built_line": styled, "subjects_without": len(rows) - styled,
                           "note": "the style line is read from jobs/<job>/inputs.zip (job.json) where that file is "
                                   "on disk; it is not kept in git, so for the other subjects only the prompt was "
                                   "checked and a rule that reads the style line could not fire on it"},
            "rules": out, "subjects": rows}


def predictions(roots, doc=None, commit=None) -> dict:
    """What the rules say about each sheets job that is built and neither imported nor ended, per job and subject:
    the rules that fire and the defect kind each predicts, and the subjects with no finding. Each job names its spec
    file and that file's sha256; the style line is the title's as `style_of` reads it today. `commit` is the
    repository commit the caller read the files at. Reads only."""
    doc = doc if doc is not None else load_rules()
    labels, jobs = _labels(roots), []
    for root in roots:
        style, why = style_of(root)
        for job in sheet_jobs(root):
            if job["imported"] or job["ended"]:
                continue
            path, spec, how = spec_for(root, job)
            row = {"title": labels[root], "job": job["job"], "status": "built, not imported"}
            if spec is None:
                jobs.append({**row, "spec": None, "spec_not_told": how})
                continue
            found = lint_spec({**spec, "style": style} if style and "style" not in spec else spec, doc)
            subs = [{"key": s["key"], "scope": s["scope"],
                     "predicted": [{k: f[k] for k in ("rule", "level", "predicts", "field", "match")}
                                   for f in found if f["key"] == s["key"]]} for s in subjects(spec)]
            by_rule = {}
            for f in found:
                by_rule[f["rule"]] = by_rule.get(f["rule"], 0) + 1
            quiet = [s["key"] for s in subs if not s["predicted"]]
            jobs.append({**row, "spec": Path(path).relative_to(root).as_posix(), "spec_match": how,
                         "spec_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                         "style_line": style, **({"style_line_not_read": why} if why else {}),
                         "subjects": subs, "no_finding": quiet,
                         "counts": {"subjects": len(subs), "with_a_finding": len(subs) - len(quiet),
                                    "no_finding": len(quiet), "by_rule": by_rule}})
    return {"schema": PREDICTIONS_SCHEMA, "rules_version": version_of(doc), "commit": commit, "note": PENDING,
            "titles": [labels[r] for r in roots], "jobs": jobs}
