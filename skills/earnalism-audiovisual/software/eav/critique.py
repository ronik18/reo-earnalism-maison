"""eav critique: the iterative critique of a FINISHED film against the owner's stated expectations (owner P0, 4 Dec 2026:
"Build the critique step for iterative evaluation of the outcome and stop not until the critique's all expectations are
met"). Contract: docs/superpowers/specs/2026-12-04-eav-critique-contract.md (this module is W3, the core).

The expectations come from `critique_expect.load()` (references/critique-expectations.json); the machine checks from
`critique_checks.run_all()`. Both are injectable (`expectations=`, `checks_fn=`), so the loop is tested with fakes.

A round (`critique --root R [--film N] [--round N] [--judge]`) writes `make/critique/round-NN/findings.json` (schema
eav.critique/1; no clock: the same files give the same bytes) and journals it in the record (stage `critique`). Every
expectation not met gives one finding per check that is not a pass, with its severity, its evidence and ONE fix: an
automatic fix from the allowlist (`AUTO_ACTIONS`: regenerate the named shots through orchestrate's own automatic fix step
while the film's recorded reserve allows it, re-mix, re-cut, re-run a deterministic stage), or the exact command for the
owner, operator or root, with its estimated cost and `within_reserve`.

Judged checks (`judged:<name>`) follow the adherence trust pattern: with `--judge` eav writes
`round-NN/request.json` (contact sheets, transcript excerpts, the checklist); ONLY root writes
`round-NN/critique-review-NN.json`; critique only reads it, bound to the film's mp4 sha256, the request's sha256 and
each question's sha256. Without it a judged check is `not_run`, never a pass.

`critique-loop` (or `critique --loop`): critique, apply only the allowlisted in-reserve fixes (through orchestrate's
allowlist check, journal and lock, as subprocesses exactly like orchestrate runs them), critique again; it stops with a
named reason (`STOPS`). It never approves, waives, posts, edits a creative input or spends past a cap: it never runs
modal-request, eleven or any owner flag, and a `job` only with `--within-reserve`. A gemini-review result in
round-NN/gemini-review/ is listed as `independent_review` (advisory rows only, never a finding or a verdict change). `met` is a proposal for the owner's G5
watch, never an approval. `make` never runs this command (make.MAKE_ALLOWED is unchanged).
"""
import fcntl
import hashlib
import json
import re
import uuid
from pathlib import Path

from . import lessons_registry, orchestrate, rubric

SCHEMA = "eav.critique/1"
REQUEST_SCHEMA = "eav.critique-request/1"
REVIEW_SCHEMA = "eav.critique-review/1"
REPORT_SCHEMA = "eav.critique-report/1"
REVIEWER = "claude-root-session"     # the reviewer the adherence records name (adherence.REVIEWER)
DIR = Path("make") / "critique"
JUDGED_PREFIX = "judged:"
MAX_ROUNDS = 3
FIX_KINDS = ("auto", "owner", "operator", "root")
HUMAN = ("owner", "operator", "root")
AUTO_ACTIONS = ("regenerate", "remix", "recut", "rerun")
STOPS = ("met", "round_limit", "no_progress", "over_reserve_or_cap", "needs_owner", "needs_root", "needs_operator")
EXIT = {"met": 0, "round_limit": 2, "no_progress": 2, "needs_owner": 2, "needs_root": 2, "needs_operator": 2,
        "over_reserve_or_cap": 3}
ENDING_CUES = 3              # transcript excerpt: the cut's last this-many captions (judge request only)
OPENING_S_REF = "retention.COLD_OPEN_MAX_S"   # the opening excerpt runs to the cold-open limit (by reference)
TRANSITION_WINDOW_S = 5.0    # transcript excerpt around each scene change, each side (judge request only)
# who answers a failed judged check, by expectation dimension (never automatic: a judged fault is a creative call)
JUDGED_FIX = {"voice": ("root", "the integration line redoes the named lines (ElevenLabs only through its narration order; "
                                "Parler: {cli} score <job> --root {root} --redo), then the scenes are re-timed and re-cut"),
              "score": ("operator", "a new cue for the named scenes (music job, then cue --pick): {cli} orchestrate --root {root}"),
              "transitions": ("operator", "re-time or re-mix the named transitions (cue, then film --shots)"),
              "picture": ("owner", "the named shots are regenerated as a fix id the owner names, or retouched: "
                                   "{cli} orchestrate --root {root}"),
              "retention": ("operator", "revise the retention input: {cli} retention --root {root} --film {film} --input <retention input>"),
              "packaging": ("root", "new packaging options and a pick (the skill picks; the owner may change it): {cli} packaging "
                                    "--root {root} --film {film} ..., then {cli} packaging-pick ... --delegated --reason <why>"),
              "continuity": ("operator", "re-plan the season or re-cut the Shorts: {cli} season --root {root} --input <season input>"),
              "captions": ("operator", "fix the caption font or shaping (raqm), then film --shots"),
              "labels": ("root", "rebuild the film so its label is right: {cli} film --root {root} --film {film} --shots ...")}
REGEN_RUBRIC = ("picture.shot_scores", "motion.clips_gate")   # rubric fails the automatic fix route may answer


def _cli():
    from . import cli
    return cli


def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _sha_file(path):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def dump(doc) -> str:
    return json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def target_of(film) -> str:
    return f"film-{int(film):02d}"


# ------------------------------------------------------------------------------------------------ paths
def round_dir(root, n) -> Path:
    return Path(root) / DIR / f"round-{int(n):02d}"


def findings_path(root, n) -> Path:
    return round_dir(root, n) / "findings.json"


def request_path(root, n) -> Path:
    return round_dir(root, n) / "request.json"


def review_path(root, n) -> Path:
    return round_dir(root, n) / f"critique-review-{int(n):02d}.json"


def gemini_review_path(root, n) -> Path:
    """`eav gemini-review run --out` folder's result for round NN (optional, advisory: gemini_review.advisory_checks)."""
    return round_dir(root, n) / "gemini-review" / "result.json"


def report_path(root) -> Path:
    return Path(root) / DIR / "report.json"


def rounds_on_disk(root) -> list:
    d = Path(root) / DIR
    return sorted(int(p.name[6:]) for p in d.glob("round-*") if p.is_dir() and p.name[6:].isdigit()) if d.is_dir() else []


def ask_sha256(ask) -> str:
    return hashlib.sha256(str(ask).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------------------------------------ the film
class _Film:
    """The film the round critiques: its latest assembled artifact (path, mp4 sha256, meta) and the orchestrate config."""

    def __init__(self, root, film, config=None):
        self.root, self.film, self.target = Path(root), int(film), target_of(film)
        self.config = config or {}
        self.rec, self.art = None, None
        try:
            from .record import Record
            self.rec = Record.load(self.root)
            arts = [a for a in self.rec.data["artifacts"] if a["kind"] == "film" and a["meta"].get("target") == self.target]
            self.art = arts[-1] if arts else None
        except Exception:   # no readable record: nothing is bound to a cut, every judged check is not_run
            self.rec = None
        self.meta = (self.art or {}).get("meta") or {}
        self.film_dir = self.root / "film" / self.target
        self._regen = None

    @property
    def mp4_sha256(self):
        return (self.art or {}).get("sha256")

    def text(self, s) -> str:
        return str(s).format(cli=_cli().PROG, root=self.root, film=self.film, target=self.target)


# ------------------------------------------------------------------------------------------------ judged checks
def _valid_review(doc, film_sha) -> bool:
    return (isinstance(doc, dict) and doc.get("schema") == REVIEW_SCHEMA and doc.get("reviewer") == REVIEWER
            and film_sha is not None and doc.get("film_sha256") == film_sha and isinstance(doc.get("items"), list))


def _entries(doc):
    return [e for e in doc["items"] if isinstance(e, dict) and isinstance(e.get("check"), str)
            and e.get("verdict") in ("pass", "fail")]


def find_reviews(root, film_sha) -> dict:
    """{(check id, ask sha256): (entry, review file)} from root's review records of THIS cut, newest round first. A record
    counts only when root's session wrote it for the film's mp4 sha256 and for the exact request file beside it."""
    out = {}
    for n in sorted(rounds_on_disk(root), reverse=True):
        p = review_path(root, n)
        doc = _json(p)
        if not _valid_review(doc, film_sha) or doc.get("request_sha256") != _sha_file(request_path(root, n)):
            continue
        for e in _entries(doc):
            out.setdefault((e["check"], e.get("ask_sha256")), (e, p))
    return out


def _judged_check(f, exp, cid, reviews, asked):
    if f.art is None:
        return {"id": cid, "status": "not_run", "measured": f"no assembled film of {f.target} to judge", "evidence": []}
    got = reviews.get((cid, ask_sha256(exp.get("ask", ""))))
    if got is None:
        why = (f"root has not answered {asked} for this cut" if asked else
               "no root review of this cut (run the round with --judge to write the request)")
        return {"id": cid, "status": "not_run", "measured": why, "evidence": [asked] if asked else []}
    e, p = got
    rel = p.relative_to(f.root).as_posix()
    return {"id": cid, "status": e["verdict"], "measured": str(e.get("notes") or e["verdict"]), "evidence": [rel]}


_CUE = re.compile(r"(\d+):(\d\d):(\d\d)[.,](\d{3})\s*-->\s*(\d+):(\d\d):(\d\d)[.,](\d{3})")


def cues(vtt_text) -> list:
    """[(start_s, end_s, text)] of a WebVTT document, in order."""
    out, lines = [], (vtt_text or "").splitlines()
    for k, ln in enumerate(lines):
        m = _CUE.search(ln)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        body = []
        for nxt in lines[k + 1:]:
            if not nxt.strip():
                break
            body.append(nxt.strip())
        out.append((round(g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, 3),
                    round(g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000, 3), " ".join(body)))
    return out


def _transcript(f) -> dict:
    try:
        cs = cues((f.film_dir / f"{f.target}.vtt").read_text(encoding="utf-8"))
    except OSError:
        cs = []
    opening_s = rubric.resolve_ref(OPENING_S_REF) if OPENING_S_REF in rubric.REFS else _cold_open_s()
    starts, seen = [], set()
    for s in f.meta.get("shot_spans") or []:
        if s.get("scene_id") not in seen:
            seen.add(s.get("scene_id"))
            starts.append((s.get("scene_id"), s.get("start")))
    trans = [{"into": sid, "at_s": at, "cues": [list(x) for x in cs if x[1] >= at - TRANSITION_WINDOW_S
                                                and x[0] <= at + TRANSITION_WINDOW_S]}
             for sid, at in starts[1:] if isinstance(at, (int, float))]
    return {"opening": [list(x) for x in cs if x[0] <= opening_s], "closing": [list(x) for x in cs[-ENDING_CUES:]],
            "transitions": trans}


def _cold_open_s():
    from . import retention
    return retention.COLD_OPEN_MAX_S


def _contact_sheets(f) -> list:
    pats = ["qc/*.jpg", "qc/identity/*.jpg", "quality/shots/review-sheet-*.jpg", f"make/packaging/{f.target}/*.png",
            f"make/packaging/{f.target}/*.jpg", "make/promo/**/*.jpg", "make/promo/**/*.png"]
    out = set()
    for pat in pats:
        out |= {p.relative_to(f.root).as_posix() for p in f.root.glob(pat) if p.is_file()}
    return sorted(out)


def write_request(f, n, judged) -> Path:
    """round-NN/request.json for root (eav's file; root answers it in critique-review-NN.json beside it). `judged`:
    [(expectation, check id)]."""
    doc = {"schema": REQUEST_SCHEMA, "round": int(n), "target": f.target,
           "film": {"path": (f.art or {}).get("path"), "mp4_sha256": f.mp4_sha256},
           "contact_sheets": _contact_sheets(f), "transcript": _transcript(f),
           "checklist": [{"check": cid, "expectation": e["id"], "dimension": e["dimension"], "ask": e.get("ask", ""),
                          "ask_sha256": ask_sha256(e.get("ask", ""))} for e, cid in judged],
           "answer": {"path": review_path(f.root, n).relative_to(f.root).as_posix(), "writer": "root only",
                      "schema": REVIEW_SCHEMA, "reviewer": REVIEWER,
                      "fields": "film_sha256, request_sha256 (of this file), items [{check, ask_sha256, verdict pass|fail, notes}]"}}
    p = request_path(f.root, n)
    rubric._atomic(p, dump(doc).encode("utf-8"))
    return p


# ------------------------------------------------------------------------------------------------ fixes
def regen_route(f) -> dict:
    """The film's automatic regenerate route as orchestrate's own scan sees it: {argv, within_reserve, est_cu, why}.
    argv is orchestrate's fix step (`shot-score --fix-spec ...` or `job <kind> ... --within-reserve <sha>`), due only
    while the film's recorded reserve holds it (budget.reserve_used, re-tested by `job` under the ledger lock);
    within_reserve False when orchestrate holds it as "reserve used"; argv None otherwise (no decided reserve, the picks
    are made, the automatic rounds are used: a fix id the owner names)."""
    if f._regen is not None:
        return f._regen
    out = {"argv": None, "within_reserve": False, "est_cu": None,
           "why": "no automatic fix round is open for this film (no decided reserve, the picks are made, or the automatic "
                  "rounds are used): a regeneration is a fix id the owner names"}
    try:
        steps = orchestrate.scan(f.root, f.config)
    except Exception as e:   # fail closed: a state that cannot be read builds nothing
        out["why"] = f"orchestrate's scan cannot be read ({type(e).__name__}: {e}); nothing is regenerated"
        steps = []
    tag = f"-f{f.film:02d}-r"
    for s in steps:
        if s.state in orchestrate.FIX_STATE.values() and s.argv and "--film" in s.argv \
                and str(s.argv[s.argv.index("--film") + 1]) == str(f.film):
            cu = 0.0
            if s.argv[0] == "job":
                try:
                    cu = orchestrate._fix_forecast(f.rec, f.root, f.config, f.film, s.argv)
                except Exception:
                    cu = None
            out = {"argv": [str(a) for a in s.argv], "within_reserve": True, "est_cu": cu, "why": s.text}
            break
        if s.state == "cap" and s.job_id and tag in s.job_id:
            out = {"argv": None, "within_reserve": False, "est_cu": None, "why": s.text, "over": True}
            break
    f._regen = out
    return out


def _film_argv(f):
    cfg = f.config
    need = [k for k in ("logo", "end_card", "title", "author") if not cfg.get(k)]
    if need:
        return None, f"orchestrate.json needs {', '.join(need)} to re-cut the film"
    argv = ["film", "--root", str(f.root), "--film", str(f.film), "--shots", "--logo", cfg["logo"], "--end-card",
            cfg["end_card"], "--title", str(cfg["title"]), "--author", str(cfg["author"])]
    return argv + (["--burn"] if cfg.get("burn") else []), ""


def _stage(f, stage):
    r = ["--root", str(f.root)]
    return {"qc": ["qc", *r], "film-score": ["film-score", f.target, *r],
            "episodes-score": ["episodes", *r, "--film", str(f.film), "--score"]}[stage]


def _human(f, who, action, command) -> dict:
    return {"kind": who, "action": action, "command": f.text(command), "argv": [], "est_usd": 0.0, "est_cu": None,
            "within_reserve": False}


def _auto(action, argvs, note="") -> dict:
    return {"kind": "auto", "action": action, "command": "; ".join(" ".join(a) for a in argvs) + (f" ({note})" if note else ""),
            "argv": argvs, "est_usd": 0.0, "est_cu": 0.0, "within_reserve": True}


def _remix(f, scenes=None) -> dict:
    film_argv, why = _film_argv(f)
    scenes = list(scenes or f.meta.get("scenes") or [])
    if film_argv is None or not scenes:
        return _human(f, "operator", "remix", f"{why or 'the cut records no scenes'}: re-mix "
                      + (", ".join(scenes) or "the scenes") + " (cue), then {cli} film --root {root} --film {film} --shots ...")
    cmds = []
    for sid in scenes:
        mix = _json(f.film_dir / "audio" / f"{sid}.mix.json") or {}
        if not mix.get("stems_job"):
            return _human(f, "operator", "remix", f"scene {sid} has no stems job in its mix record: re-mix it by hand: "
                          "{cli} cue --root {root} --film {film} --scene " + sid + " --stems <job>")
        cmds.append(["cue", "--root", str(f.root), "--film", str(f.film), "--scene", sid, "--stems", str(mix["stems_job"])])
    return _auto("remix", cmds + [film_argv, _stage(f, "qc"), _stage(f, "film-score")])


def _recut(f) -> dict:
    film_argv, why = _film_argv(f)
    if film_argv is None:
        return _human(f, "operator", "recut", why + ": then {cli} film --root {root} --film {film} --shots ...")
    return _auto("recut", [film_argv, _stage(f, "qc"), _stage(f, "film-score")])


def _regenerate(f, fallback) -> dict:
    route = regen_route(f)
    if route["argv"] is not None:
        return {"kind": "auto", "action": "regenerate", "command": " ".join(route["argv"]) + f" ({route['why'][:160]})",
                "argv": [route["argv"]], "est_usd": 0.0, "est_cu": route["est_cu"], "within_reserve": True}
    if route.get("over"):
        return {"kind": "auto", "action": "regenerate", "command": route["why"], "argv": [], "est_usd": 0.0,
                "est_cu": None, "within_reserve": False}
    return _human(f, "owner", "regenerate", route["why"] + "; " + fallback)


RUBRIC_REFRESH = "rubric"   # the in-process rerun of the rubric report (rubric.evaluate + rubric.write, as make does)


def plan_fix(f, exp, check) -> dict:
    """The one fix of a finding. A label expectation is never fixed automatically (and never waived)."""
    cid, st = check["id"], check["status"]
    fix = _plan_fix(f, exp, check, cid, st)
    if exp.get("label") and fix["kind"] == "auto":
        fix = _human(f, "root", fix["action"], "a label item is never fixed automatically; root fixes the cause: "
                     + fix["command"])
    return fix


def _plan_fix(f, exp, check, cid, st):
    if cid.startswith(JUDGED_PREFIX):
        if st == "not_run":
            return _human(f, "root", "judge", "root answers the checklist of round-NN/request.json in "
                          "critique-review-NN.json (rerun the round with --judge if there is no request)")
        who, text = JUDGED_FIX.get(exp["dimension"], ("operator", "fix what root names"))
        return _human(f, who, "judged", text)
    if cid == "voice_music_margin":
        return _remix(f) if st == "fail" else _auto("rerun", [_stage(f, "qc")])
    if cid == "transition_gaps":
        return _remix(f) if st == "fail" else _auto("rerun", [_stage(f, "qc")])
    if cid == "caption_cps":
        return (_human(f, "operator", "retime", "split or re-time the over-fast cue, then {cli} film --root {root} "
                       "--film {film} --shots ...") if st == "fail" else _recut(f))
    if cid in ("shot_length_band", "loop_reuse"):
        return _human(f, "operator", "replan", "re-plan the flagged shots (the reviewer approves the plan): "
                      "{cli} plan-shots --root {root} ..., then {cli} orchestrate --root {root}")
    if cid in ("hook_first_30s", "ending_line", "retention_plan"):
        return _human(f, "operator", "retention", "revise or write the retention plan (a creative input): "
                      "{cli} retention --root {root} --film {film} --input <retention input>")
    if cid == "benchmark_targets":
        return _human(f, "operator", "benchmark", "advice only (observed, not proven): {cli} benchmark --root {root} "
                      "--film {film}; fix the off target in the retention input or the shot plan")
    if cid == "rubric_report":
        if st != "fail":
            return {"kind": "auto", "action": "rerun", "command": f"refresh the rubric report of {f.target} (rubric.evaluate "
                    "and rubric.write, in process, as make writes it)", "argv": [[RUBRIC_REFRESH, f.target]],
                    "est_usd": 0.0, "est_cu": 0.0, "within_reserve": True}
        fails = [str(x) for x in (check.get("blocking_fails") or _blocking_fails(check))]
        if any(x.startswith("label.") for x in fails):
            return _human(f, "root", "label", "a label item is never fixed automatically: fix " + ", ".join(
                x for x in fails if x.startswith("label.")) + " (make/review/rubric-{target}.json names the command)")
        if fails and all(x in REGEN_RUBRIC for x in fails):
            return _regenerate(f, "{cli} orchestrate --root {root} names the shots below the pass mark")
        if fails and all(x.startswith("sound.") for x in fails) and "sound.narration" not in fails:
            return _remix(f)
        return _human(f, "root", "rubric", "fix the rubric's blocking items (" + (", ".join(fails) or "see the report")
                      + "): each names its command in make/review/rubric-{target}.json")
    return _human(f, "operator", "look", f"no automatic fix is known for {cid}: look at it ({check.get('measured')})")


def _blocking_fails(check):
    m = str(check.get("measured") or "")
    return [x.strip() for x in m.split(":", 1)[1].split(",")] if m.startswith("blocked:") else []


# ------------------------------------------------------------------------------------------------ a round
def _default_checks(root, film):
    from . import critique_checks
    return critique_checks.run_all(root, film)


def _default_expectations():
    from . import critique_expect
    return critique_expect.load()


def _severity(exp, status) -> str:
    if exp.get("label") or (exp.get("blocking") and status == "fail"):
        return "blocker"
    return "major" if exp.get("blocking") else "minor"


def evaluate(root, film=1, round_n=1, *, judge=False, expectations=None, checks_fn=None, review=None, config=None) -> dict:
    """The eav.critique/1 round report (writes the judge request when `judge`, nothing else). `review`: a root review
    document to use instead of the records on disk (still bound to this cut's sha256)."""
    root = Path(root)
    exps = list(expectations) if expectations is not None else _default_expectations()
    f = _Film(root, film, config)
    checks = {c["id"]: c for c in (checks_fn or _default_checks)(root, film)}
    judged = [(e, cid) for e in exps for cid in e["checks"] if cid.startswith(JUDGED_PREFIX)]
    asked = write_request(f, round_n, judged) if judge and judged and f.art is not None else None
    if review is not None:
        reviews = {} if not _valid_review(review, f.mp4_sha256) else {
            (e["check"], e.get("ask_sha256")): (e, review_path(root, round_n)) for e in _entries(review)}
    else:
        reviews = find_reviews(root, f.mp4_sha256)
    asked_rel = request_path(root, round_n).relative_to(root).as_posix() if request_path(root, round_n).is_file() else None
    by_exp, findings = {}, []
    for e in exps:
        rows = {}
        for cid in e["checks"]:
            if cid.startswith(JUDGED_PREFIX):
                ch = _judged_check(f, e, cid, reviews, asked_rel)
            else:
                ch = dict(checks.get(cid) or {"id": cid, "status": "not_run", "measured": "the check did not run",
                                              "evidence": []})
                if ch.get("status") == "advisory":   # listed for a look: never a pass here
                    ch["status"] = "not_run"
            rows[cid] = ch
        sts = [c["status"] for c in rows.values()]
        status = "pass" if all(s == "pass" for s in sts) else "fail" if "fail" in sts else "not_run"
        by_exp[e["id"]] = {"dimension": e["dimension"], "status": status, "blocking": e["blocking"], "label": e["label"],
                           "checks": {k: v["status"] for k, v in rows.items()}}
        for cid, ch in rows.items():
            if ch["status"] == "pass":
                continue
            findings.append({"id": f"{e['id']}:{cid}", "expectation": e["id"], "check": cid,
                             "severity": _severity(e, ch["status"]), "status": ch["status"],
                             "evidence": [str(x) for x in ch.get("evidence") or []],
                             "measured": str(ch.get("measured")), "threshold": str(ch.get("threshold", "")),
                             "fix": plan_fix(f, e, ch)})
    met = all(v["status"] == "pass" for v in by_exp.values())
    stops = ["met"] if met else sorted({f"needs_{x['fix']['kind']}" for x in findings if x["fix"]["kind"] in HUMAN}
                                       | ({"over_reserve_or_cap"} if any(x["fix"]["kind"] == "auto" and not
                                                                         x["fix"]["within_reserve"] for x in findings) else set()))
    doc = {"schema": SCHEMA, "round": int(round_n), "target": f.target,
           "film": {"path": (f.art or {}).get("path"), "mp4_sha256": f.mp4_sha256},
           "findings": findings, "by_expectation": by_exp, "verdict": "met" if met else "open", "stops": stops,
           "counts": {s: sum(1 for v in by_exp.values() if v["status"] == s) for s in ("pass", "fail", "not_run")},
           "judge_request": asked.relative_to(root).as_posix() if asked else None,
           "note": "a proposal for the owner's G5 watch, never an approval; nothing is waived, posted or spent"}
    gr = gemini_review_path(root, round_n)
    if gr.is_file():   # advisory only: listed beside the round, never a finding, a pass or a change of verdict
        from . import gemini_review
        doc["independent_review"] = gemini_review.advisory_checks(gr, f.mp4_sha256)
    return doc


def _journal(root, result, detail) -> None:
    try:
        from .record import Record
        Record.load(root).event("critique", result, detail)
    except (OSError, ValueError, KeyError):   # a root without a record (a bare fixture) keeps the files only
        pass


def run_round(root, film, round_n=None, *, judge=False, expectations=None, checks_fn=None, review=None,
              config=None) -> dict:
    """One critique round: evaluated, written to make/critique/round-NN/findings.json and journalled. Returns the round
    report (with `path` and `sha256` of the written file)."""
    round_n = round_n or (max(rounds_on_disk(root), default=0) + 1)
    doc = evaluate(root, film, round_n, judge=judge, expectations=expectations, checks_fn=checks_fn, review=review,
                   config=config)
    p = findings_path(root, round_n)
    data = dump(doc).encode("utf-8")
    if not (p.is_file() and p.read_bytes() == data):
        rubric._atomic(p, data)
    sha = hashlib.sha256(data).hexdigest()
    _journal(root, "round", {"round": doc["round"], "target": doc["target"], "verdict": doc["verdict"],
                             "findings_sha256": sha, "counts": doc["counts"], "mp4_sha256": doc["film"]["mp4_sha256"]})
    return {**doc, "path": p.relative_to(Path(root)).as_posix(), "sha256": sha}


# ------------------------------------------------------------------------------------------------ applying fixes
CRITIQUE_ALLOWED = ("cue", "film", "qc", "film-score", "episodes", "shot-score", "job")
_ORDER = {RUBRIC_REFRESH: -1, "cue": 0, "film": 1, "qc": 2, "film-score": 3, "episodes": 4, "shot-score": 5, "job": 6}


def check_argv(argv) -> None:
    """ValueError unless argv is a fix the critique may run: orchestrate's allowlist and refused flags, the critique's
    narrower list, a `job` only inside the recorded reserve, `episodes` only to score, `shot-score` only to write the
    fix spec. Never modal-request, eleven, an owner flag or a posting command."""
    argv = [str(a) for a in argv]
    if argv[:1] == [RUBRIC_REFRESH]:
        return
    orchestrate.check_argv(argv)
    if argv[0] not in CRITIQUE_ALLOWED:
        raise ValueError(f"critique never runs {argv[0]}: it runs only {', '.join(CRITIQUE_ALLOWED)}")
    if argv[0] == "job" and "--within-reserve" not in argv:
        raise ValueError("critique runs a job only with --within-reserve (orchestrate's automatic fix route)")
    if argv[0] == "episodes" and "--score" not in argv:
        raise ValueError("critique runs episodes only with --score")
    if argv[0] == "shot-score" and "--fix-spec" not in argv:
        raise ValueError("critique runs shot-score only to write orchestrate's fix spec (--fix-spec)")


def _refresh_rubric(root, target) -> tuple:
    try:
        rubric.write(root, rubric.evaluate(root, target))
        return 0, ""
    except Exception as e:
        return 1, f"{type(e).__name__}: {e}"


def apply_fixes(root, round_n, findings, runner=orchestrate.subprocess_runner) -> dict:
    """Run the in-reserve automatic fixes of a round, each argv once, in stage order (a re-mix's cues, the cut, qc, the
    scores, the fix job last), through orchestrate's allowlist check and journal and under its lock: the same way
    orchestrate runs a step, so a fix job it built is routed by orchestrate later. Returns {"ran": [{argv, exit,
    findings}], "exit3", "failed", "regenerated", "est_cu"}. Nothing outside the allowlist is run (ValueError first)."""
    root = Path(root)
    todo = [x for x in findings if x["fix"]["kind"] == "auto" and x["fix"]["within_reserve"] and x["fix"]["argv"]]
    cmds, by = [], {}
    for x in todo:
        for argv in x["fix"]["argv"]:
            key = json.dumps(argv)
            if key not in by:
                cmds.append([str(a) for a in argv])
                by[key] = []
            by[key].append(x["id"])
    cmds.sort(key=lambda a: _ORDER[a[0]])
    for argv in cmds:
        check_argv(argv)
    out = {"ran": [], "exit3": False, "failed": None, "regenerated": False,
           "est_cu": round(sum(x["fix"].get("est_cu") or 0.0 for x in todo), 3)}
    if not cmds:
        return out
    lock = orchestrate._lock(root)
    try:
        journal = orchestrate._Journal(root, f"critique-{int(round_n):02d}-{uuid.uuid4().hex[:8]}",
                                       orchestrate.utcnow().strftime("%Y-%m"))
        for argv in cmds:
            if argv[0] == RUBRIC_REFRESH:
                code, text = _refresh_rubric(root, argv[1])
            else:
                code, text = journal.step(None, "critique_fix", argv, runner)
            out["ran"].append({"argv": argv, "exit": code, "findings": by[json.dumps(argv)]})
            _journal(root, "fix", {"round": int(round_n), "argv": argv, "exit": code})
            if code == 3:
                out["exit3"] = True
                break
            if code:
                out["failed"] = f"{' '.join(argv[:2])} exited {code}: {(str(text).strip().splitlines() or [''])[-1]}"
                break
            if argv[0] == "job" or (argv[0] == "shot-score" and "--fix-spec" in argv):
                out["regenerated"] = True
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
    return out


# ------------------------------------------------------------------------------------------------ the loop
def _stop(reason, detail) -> dict:
    assert reason in STOPS
    return {"reason": reason, "detail": detail}


def _needs(findings) -> dict:
    who = [x["fix"]["kind"] for x in findings if x["fix"]["kind"] in HUMAN]
    first = next(w for w in ("owner", "root", "operator") if w in who)
    named = [x for x in findings if x["fix"]["kind"] in HUMAN]
    return _stop(f"needs_{first}", f"{len(named)} finding(s) need an act by {', '.join(sorted(set(who)))}: "
                 + "; ".join(f"{x['id']} ({x['fix']['kind']}): {x['fix']['command']}" for x in named[:6]))


def loop(root, film=1, *, max_rounds=MAX_ROUNDS, judge=False, expectations=None, checks_fn=None, config=None,
         runner=orchestrate.subprocess_runner) -> dict:
    """Critique -> apply the allowlisted in-reserve fixes -> critique again, until a named stop (STOPS). Round numbers
    continue after the last round on disk; `max_rounds` bounds this run. Returns the report, also written to
    make/critique/report.json and journalled."""
    root = Path(root)
    if isinstance(max_rounds, bool) or not isinstance(max_rounds, int) or max_rounds < 1:
        raise ValueError(f"max_rounds must be a whole number of 1 or more, not {max_rounds!r}")
    config = config if config is not None else orchestrate.load_config(root)
    start = max(rounds_on_disk(root), default=0) + 1
    prev, stop, entries, last = None, None, [], None
    for k in range(max_rounds):
        n = start + k
        doc = run_round(root, film, n, judge=judge, expectations=expectations, checks_fn=checks_fn, config=config)
        last = doc
        entry = {"round": n, "findings_path": doc["path"], "findings_sha256": doc["sha256"], "verdict": doc["verdict"],
                 "findings": [x["id"] for x in doc["findings"]], "fixes": [], "cost": {"est_cu": 0.0, "est_usd": 0.0}}
        entries.append(entry)
        ids = frozenset(entry["findings"])
        if doc["verdict"] == "met":
            stop = _stop("met", "every expectation passes (none not_run): a proposal for the owner's G5 watch, never an "
                         "approval")
            break
        if prev is not None and ids == prev:
            stop = _stop("no_progress", f"round {n} found the same {len(ids)} finding id(s) as round {n - 1}")
            break
        prev = ids
        if k == max_rounds - 1:
            stop = _stop("round_limit", f"{max_rounds} round(s) run; {len(ids)} finding(s) remain")
            break
        auto = [x for x in doc["findings"] if x["fix"]["kind"] == "auto"]
        over = [x for x in auto if not x["fix"]["within_reserve"]]
        if over:   # nothing is applied when any automatic fix would pass the reserve or a cap: the owner decides first
            stop = _stop("over_reserve_or_cap", "; ".join(f"{x['id']}: {x['fix']['command']}" for x in over))
            break
        if not any(x["fix"]["argv"] for x in auto):
            stop = _needs(doc["findings"])
            break
        res = apply_fixes(root, n, auto, runner)
        entry["fixes"] = res["ran"]
        entry["cost"] = {"est_cu": res["est_cu"], "est_usd": 0.0}
        rubric._atomic(round_dir(root, n) / "fixes.json",
                       dump({"round": n, "fixes": res["ran"], "cost": entry["cost"]}).encode("utf-8"))
        if res["exit3"]:
            stop = _stop("over_reserve_or_cap", f"a cap stopped {' '.join(res['ran'][-1]['argv'][:2])} (exit 3): the "
                         "owner decides; nothing is lowered, split or retried")
            break
        if res["failed"]:
            stop = _stop("needs_operator", f"a fix command failed: {res['failed']}")
            break
        if res["regenerated"]:
            stop = _stop("needs_operator", "the automatic fix round is built inside the reserve; it waits for compute, "
                         f"root's adherence review and the owner's pick: {_cli().PROG} orchestrate --root {root} --run, "
                         "then critique again")
            break
    report = build_report(entries, stop, last)
    rubric._atomic(report_path(root), dump(report).encode("utf-8"))
    _journal(root, "stopped", {"reason": stop["reason"], "rounds": [e["round"] for e in entries],
                               "target": last["target"]})
    return report


def build_report(entries, stop, last) -> dict:
    remaining = [{"id": x["id"], "severity": x["severity"], "status": x["status"],
                  "fix": {k: x["fix"][k] for k in ("kind", "action", "command", "within_reserve")}}
                 for x in last["findings"]]
    return {"schema": REPORT_SCHEMA, "target": last["target"], "film": last["film"], "rounds": entries, "stop": stop,
            "verdict": last["verdict"],
            "cost": {"est_cu": round(sum(e["cost"]["est_cu"] or 0.0 for e in entries), 3), "est_usd": 0.0},
            "remaining": remaining,
            "lessons_owed": lessons_registry.owed([x["id"] for x in last["findings"] if x["status"] == "fail"]),
            "note": "met is a proposal for the owner's G5 watch, never an approval; the critique never waives, posts, "
                    "spends past a cap or edits a creative input"}


# ------------------------------------------------------------------------------------------------ the commands
def _next(root, film, stop) -> str:
    if stop["reason"] == "met":
        return (f"an independent reviewer checks {target_of(film)} (G5) with make/critique/report.json attached; the critique "
                "approves nothing")
    if stop["reason"] == "over_reserve_or_cap":
        return f"the owner decides the fix past the reserve or cap ({stop['detail'][:200]}); nothing was built"
    return f"{stop['detail'][:300]}; then {_cli().PROG} critique-loop --root {root} --film {film}"


def cmd_critique(args):
    root, film = Path(args.root), int(args.film)
    config = orchestrate.load_config(root, getattr(args, "config", None))
    if getattr(args, "loop", False) or args.command == "critique-loop":
        if getattr(args, "round", None) is not None:
            raise ValueError("--round names one round; the loop numbers its rounds after the last one on disk")
        rep = loop(root, film, max_rounds=args.max_rounds, judge=args.judge, config=config)
        for e in rep["rounds"]:
            print(f"round {e['round']}: {e['verdict']}, {len(e['findings'])} finding(s), {len(e['fixes'])} fix "
                  f"command(s) run, est {e['cost']['est_cu']:g} CU")
        if rep.get("lessons_owed"):
            print(f"Lessons owed (no gated lesson in references/lessons-registry.json covers): {', '.join(rep['lessons_owed'])}")
        print(f"Stopped: {rep['stop']['reason']}: {rep['stop']['detail']}")
        print(f"Wrote {report_path(root)}.")
        print(f"Next: {_next(root, film, rep['stop'])}")
        return EXIT[rep["stop"]["reason"]]
    doc = run_round(root, film, args.round, judge=args.judge, config=config)
    for x in doc["findings"]:
        print(f"{x['severity']:7} {x['status']:7} {x['id']}: {x['measured'][:140]}")
        print(f"        fix ({x['fix']['kind']}/{x['fix']['action']}, within reserve {x['fix']['within_reserve']}): "
              f"{x['fix']['command'][:200]}")
    print(f"Round {doc['round']}: {doc['verdict']} ({doc['counts']['pass']} of {len(doc['by_expectation'])} expectation(s) "
          f"met, {len(doc['findings'])} finding(s)). Wrote {root / doc['path']} (sha256 {doc['sha256']}).")
    if doc["judge_request"]:
        print(f"Judge request for root: {root / doc['judge_request']}")
    for c in doc.get("independent_review") or []:
        print(f"advisory {c['id']}: {str(c['measured'])[:160]} ({c['status']}; never a pass or fail)")
    print("Next: " + (f"an independent reviewer checks {target_of(film)} (G5) with {doc['path']} attached; the critique approves nothing"
                      if doc["verdict"] == "met" else f"{_cli().PROG} critique-loop --root {root} --film {film}"))
    return 0


def add_parsers(add) -> None:
    """The `critique` and `critique-loop` subparsers (cli._parser's `add`)."""
    for name, helptext in (("critique", "one critique round of a finished film against the owner's expectations "
                                        "(make/critique/round-NN/findings.json); --loop runs the bounded loop"),
                           ("critique-loop", "critique, apply only allowlisted in-reserve fixes, critique again, until "
                                             "a named stop (make/critique/report.json)")):
        s = add(name, help=helptext)
        s.add_argument("--film", type=int, default=1)
        s.add_argument("--judge", action="store_true", help="write round-NN/request.json for root's judged checks")
        s.add_argument("--config", help="orchestrate.json (default <root>/orchestrate.json)")
        if name == "critique":
            s.add_argument("--round", type=int, help="the round number (default: the next one)")
            s.add_argument("--loop", action="store_true", help="the same as critique-loop")
        s.add_argument("--max-rounds", type=int, default=MAX_ROUNDS, help=f"rounds per loop run (default {MAX_ROUNDS})")
