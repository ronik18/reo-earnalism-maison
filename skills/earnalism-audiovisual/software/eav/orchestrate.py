"""eav orchestrate: the title coordinator (D6). It derives every scene's state from the record, the ledger and the files
each time it runs (cli.scene_state), runs only the allowlisted eav commands as subprocesses, and stops wherever a
scene waits on someone: the owner (still picks, a scene's review, a cap, a fix id, a KEEP decision after new
narration, the Colab batch, the push of Modal requests, rights clearance), the reviewer (the shot plan) or the
operator (creative input, imports, fixes).

Automatic fix jobs (owner answer 3, 30 Nov 2026, "Yes, within reserve"; episodic films plan Task 3): the one exception
to "only the owner names an -rN id". Once the owner has decided a film's figure (film-estimate --record, which carries
its 25 % reserve), orchestrate builds <slug>-stills-fNN-r1/-r2 and <slug>-film-clips-fNN-r1 for the shots whose shot score
says `regenerate`, only while the whole job's forecast fits what is left of that reserve (budget.reserve_used), and stops
with an owner `cap` step ("reserve used") when it does not. `job --within-reserve` tests the same rule again under the
ledger lock. Legacy and per-scene ids, stills -r3, film_clips -r2 and every REFUSED_FLAGS route stay the owner's.

Modal (controller ruling, 29 Nov 2026): a job that may go to Modal is filed with `modal-request`, which writes the
request file and the worst-case pending row under the ledger lock. The orchestrator never commits, pushes or runs the
modal-jobs workflow: the daily summary lists the request files to commit and push on the integration line. A job that
cannot go to Modal (not configured, a kind Modal does not run, a cap, an unreadable bills file) goes into one dated
Codex prompt for the owner's Colab batch, shared by every title. A job once queued for Colab never moves to Modal.

Resumable: the record events orchestrate/run_started, step_started, step_finished and run_finished are a journal of
what ran. A step (its scene and argv) whose step_started has no step_finished (a crash) is rerun at most once in
total, and only when the next run's scan still yields that exact step (caps, cap holds, the parallel limit and the
owner's gates apply as to any step); a step interrupted twice becomes an `error` for the owner. A Colab job is put
in exactly one batch prompt: each run that queues jobs writes a new file named by its batch id, holding that batch's
jobs only, journalled `colab_queued` {batch, prompt} first and `colab_prompt_written` {batch, prompt} once the file
exists; a file once written is never rewritten, and a missing one is written again under its recorded name with its
recorded batch's jobs only, but only while its batch has no `colab_prompt_written` (a used prompt the owner deleted
or moved stays gone). Only jobs whose `job` build orchestrate journalled are routed; a job built by hand is the
operator's (held), never filed for Modal nor put in a prompt.
One orchestrator per title root (<root>/.orchestrate.lock, flock). Titles share the pinned ledger through its lock,
which holds within one checkout only: Colab bookings through orchestrate happen in one checkout at a time (pull the
ledger before `--run`, commit and push it right after; the run prints LEDGER_REMINDER whenever it reserved Colab CU).
"""
import contextlib
import fcntl
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

from . import adherence, budget, cli, episodes, filmestimate, modal_requests, modal_run, shotscore
from .record import Record

ALLOWED = ("scene-voice", "scene-timing", "plan-shots", "job", "modal-request", "cue", "film", "qc", "shot-score",
           "episodes", "film-score")
# Flags no orchestrated command may carry: owner and reviewer decisions, overrides, owner-gated cue and Modal steps,
# and the fix-id routes (a fix id needs the owner).
REFUSED_FLAGS = ("--approve", "--by", "--reviewer", "--void-keeps", "--feedback", "--abandon", "--reason",
                 "--discard-finished", "--replace-chunk", "--redo-units", "--resume", "--dry",
                 "--allow-wan-over")   # the owner's override of the R12 Wan limit, never the coordinator's
REFUSED_PREFIXES = ("--accept", "--override")
LEDGER_REMINDER = ("This run reserved Colab CU on the ledger: Colab bookings through orchestrate happen in one checkout "
                   "at a time; commit and push production/audiovisual/allowance-ledger.json now (and git pull its "
                   "branch before the next orchestrate --run)")
LOCK_NAME = ".orchestrate.lock"
CONFIG_NAME = "orchestrate.json"
PARALLEL_MIN, PARALLEL_MAX, PARALLEL_DEFAULT = 1, 4, 2
SUMMARY_MAX_LINES = 30
MAX_ROUNDS = 1000   # a bound only: each argv runs at most once per run, so the loop ends on its own
SOFTWARE_DIR = Path(__file__).resolve().parent.parent
NOT_CONFIGURED = ("Modal not configured (orchestrate.json \"modal\": true and a title root under "
                  "production/audiovisual/ of the checkout)")
OWNER, OPERATOR, REVIEWER, COMPUTE = "owner", "operator", "reviewer", "compute"
ROOT = "root"   # the integration line's session: it writes the adherence review records (design 7.2.4)
BUILD = {"stills_build": "stills", "clips_build": "film_clips", "music_build": "music"}
RUN = {"stills_run": "stills", "clips_run": "film_clips", "music_run": "music"}
WAITS = {"voice": OPERATOR, "hosted_import": OPERATOR, "sketch_import": OPERATOR, "timing": "", "paper_edit": OPERATOR, "plan_review": REVIEWER, "stills_pick": REVIEWER,
         "cue": "", "scene_film": "", "qc": "", "qc_fix": OPERATOR, "owner_review": REVIEWER,
         "owner_changes": OPERATOR, "accepted": "", "estimate_hold": OPERATOR, "adherence_review": ROOT,
         "scene_ready": "", "title_film": "", "title_qc": "", "title_qc_fix": OPERATOR, "title_film_score": "",
         "title_film_score_low": OWNER, "title_episodes_score": "", "episodes_approve": REVIEWER}


FIX_ROUNDS = budget.FIX_ROUNDS   # automatic fix rounds a film's kind may have (owner answer 3, 30 Nov 2026): stills 2, film_clips 1


class Busy(Exception):
    """Another orchestrate holds this title root."""


@dataclass
class Step:
    scene: str | None
    state: str
    waiting_on: str
    text: str
    argv: list | None
    job_id: str | None
    route: str | None = None        # "modal" or "colab" for a built job waiting on compute
    why: str = ""                   # the route's reason
    paths: list = field(default_factory=list)   # what the owner looks at (contact sheets, the scene film)
    sent_in: str | None = None      # a Colab job: the one batch prompt that carries it (repo-relative)


# ------------------------------------------------------------------------------------------------ the runner
def subprocess_runner(argv) -> tuple:
    """Run `python3 -m eav.cli <argv>` from the software directory: (exit code, the last 40 lines of its output)."""
    p = subprocess.run([sys.executable, "-m", "eav.cli", *argv], cwd=SOFTWARE_DIR, capture_output=True, text=True)
    return p.returncode, "\n".join((p.stdout + p.stderr).splitlines()[-40:])


def check_argv(argv) -> None:
    """ValueError unless argv is an allowlisted eav command without a refused flag."""
    argv = [str(a) for a in argv]
    if not argv or argv[0] not in ALLOWED:
        raise ValueError(f"orchestrate never runs {argv[:1]}: it runs only {', '.join(ALLOWED)}")
    bad = [a for a in argv[1:] if a.split("=")[0] in REFUSED_FLAGS or a.startswith(REFUSED_PREFIXES) or (
        len(a.split("=")[0]) > 3 and a.startswith("--")    # argparse takes a unique prefix of a flag as the flag
        and any(f.startswith(a.split("=")[0]) for f in REFUSED_FLAGS + REFUSED_PREFIXES))]
    if bad:
        raise ValueError(f"orchestrate never passes {', '.join(bad)} (an owner, reviewer or fix-id decision)")


def _call(argv, runner=None) -> tuple:
    """The only way a command is run: checked against the allowlist before any process starts."""
    check_argv(argv)
    out = (runner or subprocess_runner)([str(a) for a in argv])
    return (out, "") if isinstance(out, int) else (int(out[0]), str(out[1] or ""))


# ------------------------------------------------------------------------------------------------ config
def load_config(root, path=None) -> dict:
    """<root>/orchestrate.json (or `path`): {rates, title, author, logo, end_card, burn, parallel, modal}. Paths are
    resolved against the config file's folder. A missing file is an empty config (every compute and film step then
    waits on the operator). ValueError for an unreadable file or a parallel outside 1-4."""
    p = Path(path) if path else Path(root) / CONFIG_NAME
    if not p.is_file():
        if path:
            raise ValueError(f"{p} does not exist")
        return {"_sha256": hashlib.sha256(b"").hexdigest(), "_path": None}
    raw = p.read_bytes()
    try:
        cfg = json.loads(raw.decode("utf-8"))
    except ValueError as e:
        raise ValueError(f"{p} is not JSON: {e}") from None
    if not isinstance(cfg, dict):
        raise ValueError(f"{p} must be a JSON object")
    for key in ("rates", "logo", "end_card"):
        if cfg.get(key):
            cfg[key] = str((p.parent / cfg[key]).resolve())
    if "parallel" in cfg:
        check_parallel(cfg["parallel"])
    if cli.STILLS_CANDIDATES_KEY in cfg:   # Task 8b: 1 to 3 candidates per shot; anything else is refused
        cli.stills_candidates(root, cfg)
    cfg["_sha256"], cfg["_path"] = hashlib.sha256(raw).hexdigest(), str(p)
    return cfg


def check_parallel(n) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or not PARALLEL_MIN <= n <= PARALLEL_MAX:
        raise ValueError(f"parallel must be {PARALLEL_MIN}-{PARALLEL_MAX}, got {n!r}")
    return n


def _rates(config):
    try:
        return json.loads(Path(config["rates"]).read_text(encoding="utf-8")) if config.get("rates") else None
    except (OSError, ValueError):
        return None


def _ledger(rec):
    class _Args:
        ledger = None
    return cli._ledger(rec, _Args())


def utcnow():
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------------------------------------ routing
def forecast_usd(job, rates) -> float:
    """The worst case modal-request reserves for this built job (modal_run.plan of its notebook, inputs and build
    manifest): the same figure the caps are checked against. ValueError when it cannot run on Modal."""
    build = cli._json(job["manifest"]) if job["kind"] in modal_run.BUILD_GPU_KINDS else None
    return modal_run.plan(job["notebook"], job["inputs_zip"], build=build, rates=rates)["worst_usd"]


def choose_route(kind, compute, rates, ledger, env, month) -> tuple:
    """("modal" | "colab", why). Modal only when the kind runs there, Modal is configured (env "modal": true, the
    operator's orchestrate.json, and a title root the workflow accepts), rates.json holds both Modal caps, the
    bills file is readable, and the spend recorded for the month (and the title) plus this job's worst case stays
    within each cap. `compute` is the built job, or {"worst_usd", "title", "edition_id"}. Read only: modal-request
    checks the caps again under the ledger lock, so a race between titles ends as a cap hold, never past a cap."""
    if kind not in modal_run.RUNNABLE_KINDS:
        return "colab", f"{kind} jobs do not run on Modal"
    if not (env or {}).get("modal") is True:
        return "colab", NOT_CONFIGURED
    try:
        caps = budget.modal_caps(rates or {}, compute.get("title"), budget.known_title_slugs(ledger.path.parent))
    except ValueError as e:
        return "colab", str(e)
    try:
        worst = compute["worst_usd"] if "worst_usd" in compute else forecast_usd(compute, rates)
    except (ValueError, OSError, KeyError) as e:
        return "colab", f"no Modal forecast: {e}"
    try:
        spent = ledger.modal_spent(month)
        title = ledger.modal_title_usd(compute.get("title"), compute.get("edition_id"))
    except ValueError as e:
        return "colab", f"Modal spend cannot be checked: {e}"
    if round(spent + worst, 9) > caps["month"]:
        return "colab", (f"Modal month cap US${caps['month']:.2f}: US${spent:.2f} recorded for {month} + "
                         f"US${worst:.2f} for this job")
    if round(title + worst, 9) > caps["title"]:
        return "colab", f"Modal title cap US${caps['title']:.2f}: US${title:.2f} spent + US${worst:.2f} for this job"
    return "modal", f"US${worst:.2f} worst case within the Modal caps (US${spent:.2f} of US${caps['month']:.2f} this month)"


# ------------------------------------------------------------------------------------------------ journal
def _journal(rec) -> list:
    return [e for e in rec.data["events"] if e["stage"] == "orchestrate"]


def _step_key(scene, argv) -> str:
    """A step's identity: its scene and its exact argv."""
    return json.dumps([scene, [str(a) for a in argv or []]])


def _open_steps(rec, exclude_run=None) -> dict:
    """{step key: [step_started details]} of the starts with no step_finished in their run that came after the last
    step_finished of the same step (any run): a step interrupted once has one, interrupted again (its rerun too)
    two or more."""
    ev = [e for e in _journal(rec) if e["detail"].get("run_id") != exclude_run]
    finished = {(e["detail"].get("run_id"), _step_key(e["detail"].get("scene"), e["detail"].get("argv")))
                for e in ev if e["result"] == "step_finished"}
    out = {}
    for e in ev:
        d = e["detail"]
        key = _step_key(d.get("scene"), d.get("argv"))
        if e["result"] == "step_finished":
            out.pop(key, None)      # finished: anything open before it is settled
        elif e["result"] == "step_started" and (d.get("run_id"), key) not in finished:
            out.setdefault(key, []).append({**d, "at": e.get("at")})
    return out


def _held_caps(rec, month) -> set:
    """json(argv) of `job` builds that exited 3 (a cap) this UTC month: held for the owner, never retried."""
    return {json.dumps(e["detail"]["argv"]) for e in _journal(rec)
            if e["result"] == "step_finished" and e["detail"].get("exit") == 3
            and (e["detail"].get("argv") or [None])[0] == "job" and e["detail"].get("month") == month}


def _colab_queued(rec) -> dict:
    """{job_id: the colab_queued detail (day, prompt)}: the one batch prompt each Colab job was put in."""
    out = {}
    for e in _journal(rec):
        if e["result"] == "colab_queued":
            out.setdefault(e["detail"]["job_id"], e["detail"])
    return out


def _prompts_written(rec) -> set:
    """The batch ids whose prompt file orchestrate journalled as written (never written again, even when gone)."""
    return {e["detail"].get("batch") for e in _journal(rec) if e["result"] == "colab_prompt_written"}


def _built_here(rec) -> set:
    """Job ids (and chunk groups) of the `job` builds orchestrate itself ran and journalled: step_finished, exit 0,
    with --job-id <id>. Only these are routed (I-A)."""
    out = set()
    for e in _journal(rec):
        d = e["detail"]
        argv = [str(a) for a in d.get("argv") or []]
        if e["result"] == "step_finished" and d.get("exit") == 0 and argv[:1] == ["job"] and "--job-id" in argv[:-1]:
            out.add(argv[argv.index("--job-id") + 1])
    return out


def _built_by_us(job, mine) -> bool:
    """A job orchestrate itself built: its id, its chunk group, or (film_clips) the id of the job a session of it was
    split from (`job film_clips` names its sessions <id>-<k>)."""
    jid = job["job_id"]
    if jid in mine or (job.get("chunk") or {}).get("group") in mine:
        return True
    base = re.fullmatch(r"(.+)-\d+", jid)
    return job["kind"] == "film_clips" and base is not None and base.group(1) in mine


class _Journal:
    """Record writes from the run's threads, one at a time (the record merges with every other writer on save)."""

    def __init__(self, root, run_id, month):
        self.root, self.run_id, self.month, self.lock = Path(root), run_id, month, threading.Lock()

    def event(self, result, detail):
        with self.lock:
            Record.load(self.root).event("orchestrate", result, {"run_id": self.run_id, **detail})

    def step(self, step_scene, state, argv, runner, rerun_of=None):
        argv = [str(a) for a in argv]
        check_argv(argv)   # never journal a step that would be refused
        self.event("step_started", {"scene": step_scene, "state": state, "argv": argv,
                                    **({"rerun_of": rerun_of} if rerun_of else {})})
        try:
            code, out = _call(argv, runner)
        except Exception as e:   # the runner itself failed: journalled, never left as an open step
            code, out = -1, f"{type(e).__name__}: {e}"
        self.event("step_finished", {"scene": step_scene, "state": state, "argv": argv, "exit": code,
                                     "month": self.month})
        return code, out


# ------------------------------------------------------------------------------------------------ scan
def _job_id(slug, kind, sid) -> str:
    """The first attempt's id, <slug>-<kind>-<scene> (controller ruling: job ids are unique across the shared ledger,
    and every title's scenes start at f01s001); film_clips -> film-clips, as job ids allow no underscore."""
    return f"{slug}-{kind.replace('_', '-')}-{sid}"


def _film_job_id(slug, kind, film) -> str:
    """The film-wide job's id, <slug>-<kind>-fNN (stills -> "<slug>-stills-f01", film_clips ->
    "<slug>-film-clips-f01"): the id filmestimate prices (chunks -c<i>of<n>, sessions -<k>, fixes -rN follow it).
    It never equals a per-scene id (<slug>-<kind>-<scene>: f01s001), so an older film's jobs do not clash."""
    return budget.film_job_id(slug, kind, film)


def _id_used(rec, ledger, job_id) -> bool:
    ids = {j["job_id"] for j in cli._jobs(rec)} | {(j["chunk"] or {}).get("group") for j in cli._jobs(rec)}
    try:
        ids |= {e["job_id"] for e in ledger._load()}
    except (OSError, ValueError):
        pass
    return job_id in ids or any(i and (i.startswith((job_id + "-c", job_id + "-r")) or re.fullmatch(
        re.escape(job_id) + r"-\d+", i)) for i in ids)   # chunks, fixes and film_clips sessions (<id>-<k>)


def _legacy_ids_used(rec, ledger, slug, kind, sid) -> list:
    """Ids of the same kind and scene without the slug (the form before <slug>-<kind>-<scene>): the bare
    <kind>-<scene>, its -rN fixes and chunks, in any state (closed and superseded too), in the record or on the
    ledger. A title that has one needs the owner to name the next fix id."""
    base = f"{kind.replace('_', '-')}-{sid}"
    ids = {j["job_id"] for j in cli._jobs(rec)} | {(j["chunk"] or {}).get("group") for j in cli._jobs(rec)}
    try:
        ids |= {budget.original_id(e["job_id"]) for e in ledger._load() if e.get("title") in (None, slug)}
    except (OSError, ValueError):
        pass
    return sorted(i for i in ids if i and (i == base or i.startswith((base + "-r", base + "-c"))))


def _repo(root) -> Path:
    """The checkout holding the title root (for repo-relative paths), else the folder above the title roots."""
    try:
        return modal_requests.repo_root(root)
    except ValueError:
        return Path(root).resolve().parent


def _rel(root, path) -> str:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return str(path)


def _keeps_of_old_narration(rec, root, t, sid) -> bool:
    """The next mix would carry KEEP spans of another narration take (cue would stop: only the owner voids them)."""
    audio = Path(root) / "film" / t / "audio"
    mj = audio / f"{sid}.mix.json"
    voice = Path(root) / "film" / t / "voice" / f"{sid}.wav"
    if not mj.is_file() or not voice.is_file():
        return False
    prev = cli._json(mj)
    mix_wav = audio / f"{sid}.mix.wav"
    lineage = list(prev.get("lineage") or [])
    if mix_wav.is_file() and (not lineage or lineage[-1] != cli.sha256_file(mix_wav)):
        lineage.append(cli.sha256_file(mix_wav))
    try:
        steer = cli.cue.steer_from([d for _, _, d in cli._cue_feedbacks(audio, sid, lineage)], prev.get("keep") or [],
                                   voided=prev.get("voided_keep") or [])
    except ValueError:
        return False
    sha = cli.sha256_file(voice)
    return any(k.get("voice_sha256") not in (None, sha) for k in steer.keep)


def _cue_step(rec, root, config, i, t, sid, text) -> Step:
    music = [j for j in cli._jobs(rec) if j["kind"] == "music" and j["target"] == t and sid in cli._job_scenes(j)
             and j["imported"] and not cli._ended(j)]
    spec = Path(root) / "specs" / f"{sid}.cue.json"
    if not music:
        return Step(sid, "cue", OPERATOR, text, None, None)
    if not spec.is_file():
        return Step(sid, "cue", OPERATOR, f"Write specs/{sid}.cue.json {{\"tonic\": \"D\", \"fx\": "
                    f"\"specs/{sid}.fx.json\"}} (the operator's creative input). {text}", None, None)
    try:
        cue_spec = cli._json(spec)
    except ValueError as e:
        return Step(sid, "cue", OPERATOR, f"specs/{sid}.cue.json is not JSON ({e})", None, None)
    if _keeps_of_old_narration(rec, root, t, sid):
        return Step(sid, "keeps_decision", OWNER,
                    f"Scene {sid}: the narration changed and earlier KEEP spans were recorded on the old take. The owner "
                    "decides: restore the reviewed take, or void those KEEPs (cue --void-keeps, the owner's step)",
                    None, None)
    m = music[-1]["job_id"]
    base = ["cue", "--root", str(root), "--film", str(i), "--scene", sid, "--stems", m]
    stems = Path(root) / "music" / m
    pick = stems / "cue-pick.json"
    excluded = set()
    mj = Path(root) / "film" / t / "audio" / f"{sid}.mix.json"
    if mj.is_file():   # a replace_stem note on the mix: pick again among the stems left
        audio = mj.parent
        lineage = list(cli._json(mj).get("lineage") or [])
        if (audio / f"{sid}.mix.wav").is_file():
            lineage.append(cli.sha256_file(audio / f"{sid}.mix.wav"))
        try:
            excluded = set(cli.cue.steer_from([d for _, _, d in cli._cue_feedbacks(audio, sid, lineage)], [],
                                              stems_job=m).exclude)
        except ValueError:
            excluded = set()
    tonic = str(cue_spec.get("tonic") or "").strip()
    if not pick.is_file() or excluded & set((cli._json(pick) or {}).values()):
        if not tonic:
            return Step(sid, "cue", OPERATOR, f"specs/{sid}.cue.json has no \"tonic\"", None, None)
        return Step(sid, "cue", "", text, base + ["--pick", "--tonic", tonic], m)
    fx = cue_spec.get("fx")
    return Step(sid, "cue", "", text, base + (["--fx", str((Path(root) / fx).resolve())] if fx else []), m)


def _workflow_root(root) -> bool:
    """A title root the modal-jobs workflow accepts: production/audiovisual/<slug> of the checkout."""
    try:
        rel = Path(root).resolve().relative_to(modal_requests.repo_root(root)).as_posix()
    except ValueError:
        return False
    return bool(modal_requests.TITLE_ROOT_RE.fullmatch(rel))


def _drive_folder(manifest) -> str:
    return str((manifest or {}).get("drive_dir") or "").replace("/content/drive/MyDrive/", "")


def _drive_copy(root, job) -> str:
    """What the operator copies to Drive before the Codex run: the notebook, its inputs.zip, and the folder."""
    try:
        m = cli._json(job["manifest"])
    except (OSError, ValueError):
        m = {}
    return (f"copy {_rel(root, job['notebook'])} and {_rel(root, job['inputs_zip'])} to Drive "
            f"{_drive_folder(m)}/ before the Codex run")


def handed_over(sent) -> str:
    """The waiting line of a queued Colab job (I-D): it never invites a second hand-over of the same prompt."""
    return (f"Colab batch {sent} handed over; import its results when the Codex run reports back. Do not hand it "
            "over again.")


def _run_steps(rec, root, config, i, t, sid, state, text, ledger, rates, month) -> list:
    kind = RUN[state]
    env = {**config, "modal": config.get("modal") is True and _workflow_root(root)}
    jobs = cli._pending_scene_jobs(rec, t, sid, kind)
    queued, mine = _colab_queued(rec), _built_here(rec)
    out = []
    for j in jobs:
        jid = j["job_id"]
        if not _built_by_us(j, mine):   # I-A: built by hand
            out.append(Step(sid, "held", OPERATOR, f"held: job {jid} was built outside orchestrate; import, close or "
                            "supersede it yourself (orchestrate never files it for Modal nor puts it in a Colab "
                            "prompt)", None, jid))
            continue
        if cli._build_route(j) == "local":   # composed on this machine: no Colab batch, no Modal request, 0 CU
            out.append(Step(sid, state, OPERATOR, f"{jid} was composed locally from the CC0 VCSL samples (0 CU, 0 US$): "
                            f"the operator imports it ({cli.PROG} import {jid} --root {root} --from "
                            f"{Path(root) / 'jobs' / jid / 'outputs'}); orchestrate never imports", None, jid, "local"))
            continue
        req_path = modal_requests.request_path(root, jid)
        req = modal_requests.read_request(req_path) if req_path.is_file() else None
        if req is not None and req["status"] in modal_requests.OPEN:
            out.append(Step(sid, state, COMPUTE, f"Modal request {_rel(_repo(root), req_path)} is "
                            f"{req['status']} (the modal-jobs workflow runs it from a push to the integration line)",
                            None, jid, "modal", paths=[str(req_path)]))
        elif req is not None:
            how = cli._colab_action(rec, j)
            wait = OWNER if req["status"] == modal_requests.REFUSED else OPERATOR
            out.append(Step(sid, "cap" if wait == OWNER else state, wait,
                            f"Modal request {jid} ended {req['status']}"
                            + (f" ({req['error']})" if req.get("error") else "") + f": {how}", None, jid, "modal"))
        elif cli._exchange_events(rec, jid, "exchange_uploaded") or cli._exchange_events(rec, jid, "exchange_staged") \
                or ledger.is_modal_job(jid):
            out.append(Step(sid, state, OPERATOR, cli._colab_action(rec, j), None, jid))
        elif jid in queued:
            sent = queued[jid].get("prompt") or "the batch prompt"
            out.append(Step(sid, state, OWNER, f"{jid}: {handed_over(sent)} {_drive_copy(root, j)}; the operator "
                            f"imports it with the CU Colab showed ({cli.PROG} import {jid} --root {root} --from "
                            "<folder> --units <CU>)", None, jid, "colab", paths=[sent], sent_in=sent))
        else:
            route, why = choose_route(kind, {**j, "title": rec.data["title_slug"],
                                                         "edition_id": rec.data["source"].get("edition_id")},
                                      rates, ledger, env, month) if rates is not None else \
                ("colab", "orchestrate.json names no readable rates.json")
            if route == "modal":   # a film-level fix job: its dollars must fit the recorded reserve's too
                fits, short = _fix_modal_fits(rec, config, i, rates, ledger, j)
                if not fits:
                    route, why = "colab", short
            if route == "modal":
                out.append(Step(sid, state, "", f"file {jid} for the modal-jobs workflow ({why})",
                                ["modal-request", jid, "--root", str(root), "--colab-units", "0", "--rates",
                                 config["rates"]], jid, "modal", why))
            else:
                out.append(Step(sid, state, OWNER, f"{jid} goes to the owner's Colab batch ({why})", None, jid,
                                "colab", why))
    return out


FILM_WIDE = {"stills_build": "stills", "clips_build": "film_clips"}   # built once per film, not per scene
STAGE_ORDER = cli.PRE_MIX_STATES   # the flow up to the mix; every other state is after it


def _scene_state(rec, root, i, sid):
    """(state, text) of a scene, or ("error", message) when its state cannot be read."""
    try:
        return cli.scene_state(rec, root, i, sid)
    except (cli.Stop, ValueError, OSError) as e:
        return "error", f"{e}"


def _scene_steps(rec, root, config, i, t, sid, ledger, rates, month, held, st=None) -> list:
    state, text = st or _scene_state(rec, root, i, sid)
    if state == "error":
        return [Step(sid, "error", OPERATOR, text, None, None)]
    r = ["--root", str(root)]
    if state == "voice":   # owner decision C: the approved narration (any engine) is a local step, once per film
        argv = cli._scene_voice_argv(rec, root, i, t)
        if argv:
            return [Step(sid, state, "", text, argv, None)]
        pv = cli._approved_voice(rec, root, t)
        if pv is not None:   # the takes changed since the approval: only the owner approves the current ones
            return [Step(sid, state, OWNER, text, None, None)]
    if state == "timing":
        return [Step(sid, state, "", text, ["scene-timing", *r, "--film", str(i), "--scene", sid], None)]
    if state == "plan_review":   # prints R1-R3; the approval is the reviewer's (never --approve)
        return [Step(sid, state, REVIEWER, text, ["plan-shots", *r, "--film", str(i), "--scene", sid], None)]
    if state in FILM_WIDE:   # the film's stills and film_clips jobs are built once, by _film_build_steps
        return []
    if state in BUILD:
        kind = BUILD[state]
        spec = Path(root) / "specs" / f"{sid}.{kind}.json"
        jid = _job_id(rec.data["title_slug"], kind, sid)
        if not spec.is_file():
            return [Step(sid, state, OPERATOR, f"Write specs/{sid}.{kind}.json (the operator's creative input). {text}",
                         None, None)]
        legacy = _legacy_ids_used(rec, ledger, rec.data["title_slug"], kind, sid)
        if legacy:
            return [Step(sid, "held", OWNER, f"{', '.join(legacy)} already built this scene's {kind} (an id from before "
                         "<slug>-<kind>-<scene>): the owner names the fix id; orchestrate builds no fresh first "
                         "attempt", None, jid)]
        if _id_used(rec, ledger, jid):
            return [Step(sid, "held", OWNER, f"{jid} is already used (in this record or on the shared ledger, which "
                         "may be another title's): a fix id needs the owner (the orchestrator names an -rN fix "
                         "only for the film's own stills or film_clips job, inside its recorded reserve)", None, jid)]
        if not config.get("rates"):
            return [Step(sid, state, OPERATOR, "orchestrate.json names no rates.json", None, jid)]
        argv = ["job", kind, *r, "--film", str(i), "--rates", config["rates"], "--spec", str(spec), "--job-id", jid]
        if kind == "music" and (arc := cli._arc_if_confirmed(rec, root)) and cli._arc_scene_open(arc, sid) \
                and arc.get("route") == "vcsl":   # the owner's confirmed local route: composed here, 0 CU
            argv += ["--local"]
        if kind == "stills" and cli.stills_candidates_set(root, config):   # owner, 30 Nov: "1 candidate per shot"
            argv += ["--candidates", str(cli.stills_candidates(root, config))]
        if json.dumps(argv) in held:
            return [Step(sid, "cap", OWNER, f"{jid}: a cap stopped its build this month (job exited 3); the owner "
                         "decides; nothing is lowered, split or retried past a cap", None, jid)]
        return [Step(sid, state, "", text, argv, jid)]
    if state in RUN:
        return _run_steps(rec, root, config, i, t, sid, state, text, ledger, rates, month)
    if state == "stills_pick":
        sheets = [f"stills/{j['job_id']}/" for j, _ in cli.stills_pick_jobs(rec, root, i, sid)]
        return [Step(sid, state, REVIEWER, f"pick the stills of scene {sid} (contact sheets {', '.join(sheets)}). {text}",
                     None, None, paths=sheets)]
    if state == "cue":
        return [_cue_step(rec, root, config, i, t, sid, text)]
    if state == "scene_film":
        need = [k for k in ("logo", "end_card", "title", "author") if not config.get(k)]
        if need:
            return [Step(sid, state, OPERATOR, f"orchestrate.json needs {', '.join(need)} for the scene film. {text}",
                         None, None)]
        argv = ["film", *r, "--film", str(i), "--scene", sid, "--shots", "--logo", config["logo"], "--end-card",
                config["end_card"], "--title", str(config["title"]), "--author", str(config["author"])]
        return [Step(sid, state, "", text, argv + (["--burn"] if config.get("burn") else []), None)]
    if state == "qc":
        return [Step(sid, state, "", text, ["qc", *r], None)]
    paths = []
    if state == "owner_review":
        art = cli._scene_film(rec, t, sid)
        paths = [art["path"]] if art else []
    return [Step(sid, state, WAITS.get(state, OPERATOR), text, None, None, paths=paths)]


def _before(state, stage) -> bool:
    """The scene state is still ahead of `stage` in the flow (or unreadable): the film's job there cannot be built."""
    return state == "error" or (state in STAGE_ORDER and STAGE_ORDER.index(state) < STAGE_ORDER.index(stage))


def _film_build_steps(rec, root, config, i, states, ledger, rates, held) -> list:
    """The film's stills job and film_clips job, each ONE step with scene=None once every scene is ready for it (in
    that BUILD state, or already past it: a scene with no still or no clip to make). The scenes already there wait
    ("waiting for the film's other scenes"). The id is <slug>-<kind>-fNN, the one film-estimate prices; a used id
    (any attempt, chunk, session or fix) is the owner's, as the per-scene ids always were."""
    out, slug, r = [], rec.data["title_slug"], ["--root", str(root)]
    for state, kind in FILM_WIDE.items():
        mine = [sid for sid, (st, _) in states.items() if st == state]
        if not mine:
            continue
        jid = _film_job_id(slug, kind, i)
        early = [sid for sid, (st, _) in states.items() if _before(st, state)]
        if early:
            out += [Step(sid, state, "", f"waiting for the film's other scenes ({', '.join(early)}): the film's {kind} "
                         f"job {jid} is built once, when every scene is ready", None, None) for sid in mine]
            continue
        missing = [sid for sid in mine if not (Path(root) / "specs" / f"{sid}.{kind}.json").is_file()]
        if missing:
            out.append(Step(None, state, OPERATOR, f"Write specs/<scene>.{kind}.json for scene(s) {', '.join(missing)} "
                            f"(the operator's creative input); the film's one {kind} job {jid} is built from every "
                            f"scene's spec. {states[missing[0]][1]}", None, None))
            continue
        legacy = {sid: _legacy_ids_used(rec, ledger, slug, kind, sid) for sid in mine}
        if any(legacy.values()):
            out += [Step(sid, "held", OWNER, f"{', '.join(ids)} already built this scene's {kind} (an id from before "
                         "<slug>-<kind>-<scene>): the owner names the fix id; orchestrate builds no fresh first "
                         "attempt", None, jid) for sid, ids in legacy.items() if ids]
            continue
        if _id_used(rec, ledger, jid):
            out.append(Step(None, "held", OWNER, f"{jid} is already used (in this record or on the shared ledger, which "
                            "may be another title's): a fix id needs the owner (the orchestrator names an -rN fix "
                            "only for the film's own stills or film_clips job, inside its recorded reserve)", None, jid))
            continue
        if not config.get("rates"):
            out.append(Step(None, state, OPERATOR, "orchestrate.json names no rates.json", None, jid))
            continue
        argv = ["job", kind, *r, "--film", str(i), "--rates", config["rates"], "--film-wide", "--job-id", jid]
        if kind == "stills" and cli.stills_candidates_set(root, config):   # owner, 30 Nov: "1 candidate per shot"
            argv += ["--candidates", str(cli.stills_candidates(root, config))]
        if json.dumps(argv) in held:
            out.append(Step(None, "cap", OWNER, f"{jid}: a cap stopped its build this month (job exited 3); the owner "
                            "decides; nothing is lowered, split or retried past a cap", None, jid))
            continue
        out.append(Step(None, state, "", f"{jid}: one {kind} job for the whole film, composed from specs/<scene>.{kind}"
                        f".json of scene(s) {', '.join(mine)}", argv, jid))
    return out


def _collapse_film_wide(rec, steps) -> list:
    """A built film-wide job waits on compute once, not once per scene it binds: the scenes' identical steps for it
    become one step with scene=None."""
    wide = {j["job_id"] for j in cli._jobs(rec) if j["scenes"]}
    seen, out = set(), []
    for s in steps:
        if s.scene is not None and s.job_id in wide:
            key = (s.state, s.job_id, s.waiting_on, json.dumps(s.argv))
            if key in seen:
                continue
            seen.add(key)
            s = replace(s, scene=None)
        out.append(s)
    return out


def _film_estimate_hold(rec, root, config, i, steps, ledger, rates) -> list:
    """Spec C and plan D2: a film whose figure (cli._film_estimate: first pass + the 25 % reserve) passes the title's
    remaining Modal cap builds no stills, film_clips or music job until the owner records a decision on that figure
    (film-estimate --record --by, which orchestrate never passes); an episodic film (film/film-NN/episodes.plan.json)
    builds none until then WHATEVER the cap. Its BUILD steps become one owner `cap` step with the exact figure. The gate fails
    closed (fix round 3): while a scene has no timing the estimate is incomplete, and any error estimating or reading
    the decision holds the same jobs in one operator `estimate_hold` step that names the cause and the next command
    (an operator wait: never under the owner, never a cap, so no exit 3; final review I1)."""
    builds = [s for s in steps if s.state in BUILD and s.argv]
    if not builds:
        return steps
    t = cli._film_target(i)
    stay = [s for s in steps if s not in builds]

    def hold(who, why):
        return stay + [Step(None, "estimate_hold", who, f"{t}: no stills, film_clips or music job is built yet: {why}",
                            None, None)]
    try:
        if not rates:
            raise ValueError("orchestrate.json names no readable rates.json")
        if ledger is None:
            raise ValueError("the title's ledger cannot be read")
        est = cli._film_estimate(rec, i, rates, cfg=config)   # the build's own config (--config included)
        if est is None:
            film_dir = Path(root) / "film" / t
            untimed = [sc["scene_id"] for sc in cli._plan(rec)["plan"]["films"][i - 1]["scenes"]
                       if not cli._timing_path(film_dir, sc["scene_id"]).is_file()]
            first = cli.scene_state(rec, root, i, untimed[0])[1] if untimed else ""
            return hold(OPERATOR, f"the film estimate is incomplete: scene(s) {', '.join(untimed)} have no timing "
                                  f"yet; every scene is timed first, then the film is priced. Next: {first}; then "
                                  f"{cli.PROG} film-estimate --root {root} --film {i} --rates <rates.json>")
        cap, spent, left = cli._modal_left(rec, rates, ledger)
        own = cli._film_modal_usd(rec, ledger, t)   # net of the film's own spend (fix round 3, I2)
        to_spend = est["figure_usd"] - own   # the figure (first pass + reserve) is what the owner decides
        episodic = (Path(root) / "film" / t / "episodes.plan.json").is_file()
        if cli.film_estimate_decided(rec, i, est):
            return steps
        if not episodic and to_spend <= left + 1e-9:   # an older film that fits the Modal room needs no decision
            return steps
        text = cli._film_estimate_text(rec, est, rates, ledger)
        title_room = budget.title_cap(ledger.path, rec.data["title_slug"], ledger.caps) - cli._title_spent(ledger, rec)
        why = (f"passes the title's remaining Modal cap (US${max(left, 0.0):.2f} of US${cap:.2f})"
               if to_spend > left + 1e-9 else
               f"fits the title's remaining Modal cap (US${max(left, 0.0):.2f} of US${cap:.2f}), but an episodic film "
               "builds nothing before the owner's decision, whatever the cap")
    except Exception as e:   # fail closed: nothing is built on an estimate that could not be made or read
        return hold(OPERATOR, f"the film estimate could not be made or its owner decision read ({type(e).__name__}: "
                              f"{e}); fix the cause, then {cli.PROG} film-estimate --root {root} --film {i} --rates "
                              "<rates.json>")
    return stay + [Step(None, "cap", OWNER,
                        f"{t}: the film figure US${est['figure_usd']:.2f} / {est['figure_cu']:.1f} CU (first pass "
                        f"US${est['usd']:.2f} + {est['reserve']['share'] * 100:.0f} % reserve; "
                        f"US${to_spend:.2f} still to spend after US${own:.2f} of its own jobs; the title has "
                        f"{max(title_room, 0.0):.1f} CU of room) {why}; no stills, film_clips or music job is built "
                        f"until the owner decides: "
                        f"{cli.PROG} film-estimate --root {root} --film {i} --rates <rates.json> --record --by <owner> "
                        f"--quote \"<the owner's words>\". {text}", None, None)]


# ------------------------------------------------------------------------------------------------ automatic fix jobs
# Owner answer 3 (30 Nov 2026, "Yes, within reserve"; plan D3 and Task 3): the owner's one film-estimate decision per
# title also authorises AUTOMATIC remakes inside the 25 % reserve that decision recorded. This is the one exception to
# "only the owner names an -rN id": orchestrate may name <slug>-stills-fNN-r1 and -r2 and <slug>-film-clips-fNN-r1, for
# the shots the shot score gives the verdict `regenerate`, while their whole forecast fits what is left of the reserve.
# Everything else (a legacy or per-scene id, stills -r3, film_clips -r2, a refused flag) still waits on the owner.
# Fail closed throughout: any doubt (no decision, no reserve, no scores, a score of an older round, an open fix job, a
# forecast that cannot be made) builds nothing. The `job` command tests the same rule again under the ledger lock
# (--within-reserve), so a stale scan, a restart or a second orchestrator cannot spend past it.
FIX_STATE = {"stills": "stills_fix", "film_clips": "clips_fix"}
SHORT_LIST = 25   # shots named in a hold's text


def _read_scores(root, film):
    """{shot key: score} of the film as eav.shotscore.read_scores returns them (Task 5), or None when scoring is not
    there or fails: no score, no fix."""
    try:
        from . import shotscore
        got = shotscore.read_scores(root, film)
    except Exception:
        return None
    return got if isinstance(got, dict) else None


def _score_rows(scores) -> list:
    """The usable scores: {key, kind (stills|film_clips), job_id (the job whose media was scored), total, status,
    verdict}. A score missing any of them is ignored (it can never start a fix)."""
    rows = []
    for key, sc in (scores or {}).items():
        try:
            total = float(sc["total"])
            ok = (isinstance(sc["kind"], str) and sc["kind"] in FIX_ROUNDS and isinstance(sc["job_id"], str)
                  and isinstance(sc["verdict"], str) and isinstance(sc["status"], str) and math.isfinite(total))
        except (KeyError, TypeError, ValueError):
            continue
        if ok:
            rows.append({"key": str(sc.get("key") or key), "kind": sc["kind"], "job_id": sc["job_id"], "total": total,
                         "status": sc["status"], "verdict": sc["verdict"]})
    return rows


def _round_of(base, job_id):
    """0 for the first pass (the job, its chunks -cIofN or sessions -K), N for fix round N (-rN and its chunks or
    sessions) of the film job `base`; None for any other id."""
    m = re.fullmatch(re.escape(base) + r"(?:-r(\d+))?(?:-c\d+of\d+|-\d+)?", str(job_id))
    return None if m is None else int(m.group(1) or 0)


def _family_state(rec, base, kind) -> str:
    """"none" (no such job), "open" (a part of it is built and not imported, or unfinished), "imported" (every live part
    is imported) or "ended" (every part superseded, closed or retired) for the job `base` as the record sees it: the
    job itself, its chunk group, or (film_clips) its sessions <base>-<k>."""
    fam = [l for l in cli._logical(rec) if l["job_id"] == base or (
        kind == "film_clips" and re.fullmatch(re.escape(base) + r"-\d+", l["job_id"]))]
    if not fam:
        return "none"
    live = [l for l in fam if not cli._ended(l)]
    if not live:
        return "ended"
    return "imported" if all(l["imported"] and not l["unfinished"] for l in live) else "open"


def _rounds_seen(rec, ledger, base) -> tuple:
    """(rounds the record knows, rounds only the ledger knows) of the film job `base`: N of every id <base>-rN[...]."""
    pat = re.compile(re.escape(base) + r"-r(\d+)(?:-|$)")

    def rounds(ids):
        return {int(m.group(1)) for i in ids for m in [pat.match(str(i))] if m}
    in_record = rounds([j["job_id"] for j in cli._jobs(rec)] + [(j["chunk"] or {}).get("group") for j in cli._jobs(rec)])
    try:
        on_ledger = rounds([budget.original_id(e["job_id"]) for e in ledger._load()])
    except (OSError, ValueError):
        on_ledger = set()
    return in_record, on_ledger - in_record


def _fix_forecast(rec, root, config, i, argv) -> float:
    """The CU `job` reserves for this fix argv (cli._job_plan and cli._job_forecast: the one function `job` itself uses,
    so the figure tested against the reserve is the figure reserved; every chunk and session summed). Nothing is built.
    Stop, ValueError or OSError when the spec cannot be priced."""
    try:
        ns = cli._parser().parse_args([str(a) for a in argv])
    except SystemExit:
        raise ValueError(f"the fix step's arguments are not a valid `job` call: {argv}") from None
    with contextlib.redirect_stdout(io.StringIO()):
        plan = cli._job_plan(rec, ns, ns.kind, cli._film_target(i))
        fc = cli._job_forecast(ns.kind, plan["spec"], plan["items"], cli._json(ns.rates))
    return float(fc["units"])


def _used(rec, ledger, slug, i) -> dict:
    return budget.reserve_used(ledger, slug, budget.film_job_ids(slug, i),
                               {j["job_id"]: j["forecast_units"] for j in cli._jobs(rec)})


def _shot_list(rows, everything=False) -> str:
    """"key (score)" of the shots below the pass mark (or of every row given), lowest score first."""
    low = sorted((r for r in rows if everything or r["total"] < cli_threshold()), key=lambda r: (r["total"], r["key"]))
    shown = ", ".join(f"{r['key']} ({r['total']:g})" for r in low[:SHORT_LIST])
    return (shown + (f" and {len(low) - SHORT_LIST} more" if len(low) > SHORT_LIST else "")) or "none"


def cli_threshold() -> float:
    """The shot score's pass mark (design 7.2.1, 75); shotscore.THRESHOLD once Task 5 lands."""
    try:
        from . import shotscore
        return float(shotscore.THRESHOLD)
    except Exception:
        return 75.0


def _fix_context(rec, root, config, i, ledger, rates):
    """(est, reserve, rows) when the film's current estimate is decided with a usable recorded reserve and scores exist,
    else None (nothing is built)."""
    if not rates or ledger is None:
        return None
    try:
        est = cli._film_estimate(rec, i, rates, cfg=config)
    except (cli.Stop, ValueError, OSError, KeyError):
        return None   # a film that cannot be priced is held (and said so) by _film_estimate_hold, never fixed
    if est is None:
        return None
    decision = cli._film_estimate_decision(rec, i, est)
    reserve = cli.recorded_reserve(decision, est)
    if reserve is None:
        return None
    rows = _score_rows(_read_scores(root, i))
    return (est, reserve, rows) if rows else None


def _fix_kind(rec, root, config, i, ledger, rates, held, kind, ctx, states) -> tuple | None:
    """([steps], pick_waits) of the film's `kind` fix loop, or None when it does not apply. pick_waits: a stills fix round
    is due, built or running, so the owner's pick waits."""
    est, reserve, rows = ctx
    slug, t = rec.data["title_slug"], cli._film_target(i)
    base = budget.film_job_id(slug, kind, i)
    state = FIX_STATE[kind]
    if _family_state(rec, base, kind) != "imported":
        return None   # no first pass, or one still running: nothing to fix yet (a legacy or per-scene film has no base)
    if kind == "stills" and (_family_state(rec, budget.film_job_id(slug, "film_clips", i), "film_clips") != "none"
                             or not any(st in ("stills_pick", "stills_run") for st, _ in states.values())):
        return None   # the stills are picked or the film's clips are under way: the fix rounds are over
    known, ledger_only = _rounds_seen(rec, ledger, base)
    if ledger_only:
        return [Step(None, state, OPERATOR, f"{t}: the ledger holds fix job(s) {', '.join(f'{base}-r{n}' for n in sorted(ledger_only))}"
                     " that this record does not know; no automatic fix is built until that is cleared", None, None)], \
            kind == "stills"
    if any(_family_state(rec, f"{base}-r{n}", kind) == "open" for n in known):
        return [], kind == "stills"   # a fix round is built and not imported: the next waits for it (its run step is the scenes')
    done = max([n for n in known if _family_state(rec, f"{base}-r{n}", kind) == "imported"], default=0)
    n = max(known, default=0) + 1
    regen = sorted((r for r in rows if r["kind"] == kind and r["verdict"] == "regenerate" and r["status"] == "fail"),
                   key=lambda r: (r["total"], r["key"]))
    if not regen:
        return None
    stale = [r for r in regen if _round_of(base, r["job_id"]) != done]
    if stale:   # the scores describe an older round's media: round N+1 is planned only from the latest round's
        return [Step(None, state, OPERATOR, f"{t}: waiting for shot-score of {base if done == 0 else f'{base}-r{done}'}: "
                     f"{len(stale)} shot(s) ({', '.join(r['key'] for r in stale[:5])}) still carry the score of an older "
                     "round; no fix is built from them", None, None)], kind == "stills"
    jid = f"{base}-r{n}"
    if n > FIX_ROUNDS[kind]:
        return [Step(None, "held", OWNER, f"{jid} would be {kind} fix round {n}, past the {FIX_ROUNDS[kind]} automatic "
                     f"round(s): it is the owner's. Shots still to regenerate, lowest score first: "
                     f"{_shot_list(regen, everything=True)}; "
                     f"all shots below {cli_threshold():g}: {_shot_list(rows)}", None, jid)], False
    spec = Path(root) / "specs" / f"f{i:02d}.{kind}-r{n}.json"
    if not spec.is_file():
        argv = ["shot-score", "--root", str(root), "--film", str(i), "--fix-spec", "--kind", kind, "--round", str(n)]
        return [Step(None, state, "", f"{jid}: write {spec.name}, the {len(regen)} shot(s) to regenerate "
                     f"({_shot_list(regen)}) with a changed seed", argv, None)], kind == "stills"
    if _id_used(rec, ledger, jid):
        return [Step(None, "held", OWNER, f"{jid} is already used on the ledger or in the record: a fix id needs the "
                     "owner", None, jid)], False
    argv = ["job", kind, "--root", str(root), "--film", str(i), "--rates", config["rates"], "--spec", str(spec),
            "--job-id", jid, "--within-reserve", filmestimate.sha256(est)]
    if kind == "stills" and cli.stills_candidates_set(root, config):
        argv += ["--candidates", str(cli.stills_candidates(root, config))]
    try:
        forecast = _fix_forecast(rec, root, config, i, argv)
    except (cli.Stop, ValueError, OSError, KeyError) as e:
        return [Step(None, state, OPERATOR, f"{jid}: the fix spec {spec.name} cannot be priced, so no fix is built: "
                     f"{e}", None, jid)], kind == "stills"
    used = _used(rec, ledger, slug, i)
    room = reserve["cu"] - used["cu"]
    if not math.isfinite(forecast) or forecast > room + 1e-9:
        return [Step(None, "cap", OWNER, f"{t}: reserve used: {jid} would forecast {forecast:.2f} CU (all of it; a fix is "
                     f"never split to fit) and the film's recorded reserve is {reserve['cu']:.2f} CU with "
                     f"{used['cu']:.2f} CU used by its fix jobs ({max(room, 0.0):.2f} left). Nothing is built; "
                     f"remaining shots below {cli_threshold():g}, lowest first: {_shot_list(rows)}", None, jid,
                     why="the recorded reserve is used")], False
    if json.dumps(argv) in held:
        return [Step(None, "cap", OWNER, f"{jid}: a cap stopped its build this month (job exited 3); the owner decides; "
                     "nothing is lowered, split or retried past a cap", None, jid)], False
    return [Step(None, state, "", f"{jid}: the fix of {len(regen)} shot(s), lowest score first ({_shot_list(regen)}); "
                 f"forecast {forecast:.2f} CU of the reserve's {max(room, 0.0):.2f} CU left", argv, jid)], kind == "stills"


def _fix_scan(rec, root, config, i, ledger, rates, held=frozenset(), states=None) -> tuple:
    """([Step], stills_round_open) for film i: at most ONE fix step per film at a time (the next scan sees the open
    reservation it made), stills before film_clips."""
    try:
        ctx = _fix_context(rec, root, config, i, ledger, rates)
        if ctx is None:
            return [], False
        if states is None:
            states = {sc["scene_id"]: _scene_state(rec, root, i, sc["scene_id"])
                      for sc in cli._plan(rec)["plan"]["films"][i - 1]["scenes"]}
        for kind in ("stills", "film_clips"):
            got = _fix_kind(rec, root, config, i, ledger, rates, held, kind, ctx, states)
            if got is not None and (got[0] or got[1]):
                return got
    except Exception as e:   # fail closed, said once: nothing is built on a state that could not be read
        return [Step(None, "estimate_hold", OPERATOR, f"{cli._film_target(i)}: no automatic fix is built: the fix loop "
                     f"could not be evaluated ({type(e).__name__}: {e})", None, None)], False
    return [], False


def _fix_steps(rec, root, config, i, ledger, rates, held=frozenset(), states=None) -> list:
    """The film's automatic fix step (see the block comment above): one `shot-score --fix-spec` step while the round's
    spec is missing, then one `job <kind> --film i --spec specs/fNN.<kind>-rN.json --job-id <slug>-<kind>-fNN-rN
    --within-reserve <sha>` step; or one owner `cap` step "reserve used" listing the shots still below 75."""
    return _fix_scan(rec, root, config, i, ledger, rates, held, states)[0]


# ------------------------------------------------------------------------------------------------ one approval per title
# Episodic films (plan D4, design 7.7): a scene whose cut passed qc is `scene_ready` and waits on nobody. When every scene is,
# the title runs in order: the whole film (`film --shots`), `qc`, `film-score`, `episodes --score`, and then the owner's one
# approval (`episodes --approve --by --quote`, which orchestrate can never pass: it is a wait with no argv).
def _title_steps(rec, root, config, i, t, states) -> list:
    if not (Path(root) / "film" / t / "episodes.plan.json").is_file():
        return []
    if not states or any(st != "scene_ready" for st, _ in states.values()):
        return []
    r = ["--root", str(root)]
    whole = cli._shots_film_art(rec, t)
    events = rec.data["events"]
    made = max((k for k, e in enumerate(events) if e["stage"] == "film" and e["result"] == "assembled"
                and e["detail"].get("target") == t and e["detail"].get("mode") == "shots"), default=-1)
    recut = any(e["stage"] == "film" and e["result"] == "scene_assembled" and e["detail"].get("target") == t
                for e in events[made + 1:])   # a scene was filmed again after the whole film
    if whole is None or made < 0 or recut:
        need = [k for k in ("logo", "end_card", "title", "author") if not config.get(k)]
        text = (f"{t}: every scene is cut and passed qc; assemble the whole film (the episodes' cue list is written with "
                "it)")
        if need:
            return [Step(None, "title_film", OPERATOR, f"orchestrate.json needs {', '.join(need)} for the whole film. "
                         f"{text}", None, None)]
        argv = ["film", *r, "--film", str(i), "--shots", "--logo", config["logo"], "--end-card", config["end_card"],
                "--title", str(config["title"]), "--author", str(config["author"])]
        return [Step(None, "title_film", "", text, argv + (["--burn"] if config.get("burn") else []), None)]
    qcs = [(k, e) for k, e in enumerate(events) if e["stage"] == "qc" and k > made]
    if not qcs:
        return [Step(None, "title_qc", "", f"{t}: qc of the whole film", ["qc", *r], None)]
    failing = [f for f in qcs[-1][1]["detail"].get("failed") or [] if f.startswith(f"{t}:")]
    if failing:
        return [Step(None, "title_qc_fix", OPERATOR, f"{t}: the whole film fails qc ({', '.join(failing)}; qc/report.json): "
                     f"fix only those items, assemble the whole film again ({cli.PROG} film {' '.join(r)} --film {i} "
                     f"--shots ...), then {cli.PROG} qc {' '.join(r)}", None, None)]
    fs = cli._film_score_state(rec, whole)
    if not fs["fresh"]:
        return [Step(None, "title_film_score", "", f"{t}: the film quality score of the whole film",
                     ["film-score", t, *r], None)]
    if not (fs["passed"] or fs["accepted"]):
        return [Step(None, "title_film_score_low", OWNER, cli._film_score_next(rec, t, " ".join(r))
                     or f"{t}: film quality {fs['score']} is below the gate", None, None)]
    ev = episodes.latest_scored(rec, t)
    try:
        cue = cli._artifacts(rec, "film_episodes", target=t)
        cur = {"mp4_sha256": whole["sha256"], "episodes_sha256": cue[-1]["sha256"] if cue else None,
               "shot_score_report_sha256": episodes.shot_report_sha256(root, i),
               "review_sha256": episodes._sha(episodes.review_path(root, i)),
               "plan_sha256": episodes.plan_sha256(Path(root) / "film" / t), **episodes.adopted_binding(root, i)}
    except OSError:
        cur = {}
    score_file = episodes.score_path(root, i)
    fresh = bool(ev) and bool(cur) and all(ev.get(k) == v for k, v in cur.items()) and score_file.is_file() \
        and cli.sha256_file(score_file) == ev.get("json_sha256")
    if not fresh:
        return [Step(None, "title_episodes_score", "", f"{t}: the episode score E1-E4 of the whole film",
                     ["episodes", *r, "--film", str(i), "--score"], None)]
    cues = cli._artifacts(rec, "film_episodes", target=t)
    paths = [whole["path"], cues[-1]["path"], f"quality/episodes-{i:02d}.json", f"quality/{t}.json", "quality/shots/"]
    low = "" if ev["passed"] else (f" It is BELOW the {episodes.GATE} gate: the owner accepts exactly {ev['score']:g} with "
                                   f"--accept-episode-score {ev['score']:g}, or the film is fixed first.")
    return [Step(None, "episodes_approve", REVIEWER,
                 f"{t}: an independent reviewer checks the whole film ({whole['path']}), its episode names and markers "
                 f"({cues[-1]['path']}), the shot and episode score reports (episode score {ev['score']:g}/100) and the "
                 f"spend; the title is then approved once: {cli.PROG} episodes {' '.join(r)} --film {i} --approve "
                 f"--independent-review." + low, None, None, paths=paths)]


# ------------------------------------------------------------------------------------------------ the shot score
# Design 7.2.1 and 7.2.4: after a film's stills, fix or film_clips job is imported (and gated by its own notebook), orchestrate
# writes the contact sheets and the review request (a free local step), then WAITS on root (`adherence_review`) until
# every batch has a matching review record; only then does it score each scene (`shot-score`, free CPU). Fix rounds
# (`_fix_scan`) read those scores, so they come after. Nothing here passes --by or --approve, and nothing is spent.
SCORE_STATE = {"request": "adherence_request", "wait": "adherence_review", "score": "shot_score"}


def _family_media(root, kind, jobs) -> bool:
    for j in jobs:
        base = Path(root) / kind / j["job_id"]
        if kind == "stills" and any(p.suffix.lower() in cli.film.STILL_EXTS for p in base.glob("*")):
            return True
        if kind == "film_clips" and any((base / "clips").glob("*.mp4")):
            return True
    return False


def _score_steps(rec, root, config, i, t, states) -> tuple:
    """([Step], stills_open): the film's scoring steps, kind by kind (stills first), one outstanding stage at a time
    per kind: write the review request; wait on root for its batches; score the scenes the round's jobs bind. Only a
    film built as the film-wide job (<slug>-<kind>-fNN) with its media on disk is scored; a legacy or per-scene film
    is not. `stills_open`: the stills are not scored yet, so the owner's pick waits."""
    slug, out, stills_open = rec.data["title_slug"], [], False
    r = ["--root", str(root)]
    order = shotscore.film_scenes(root, i)
    for kind in ("stills", "film_clips"):
        base = budget.film_job_id(slug, kind, i)
        if _family_state(rec, base, kind) != "imported":
            continue
        if kind == "stills" and not any(st in ("stills_pick", "stills_run") for st, _ in states.values()):
            continue   # the stills are picked: their score came first, the pick is the owner's now
        rnd = shotscore.latest_round(rec, i, kind)
        jobs = [j for j in cli._jobs(rec) if j["kind"] == kind and j["target"] == t and j["imported"]
                and not cli._ended(j) and shotscore.round_of(base, j["job_id"]) == rnd]
        if rnd is None or not _family_media(root, kind, jobs):
            continue
        family = shotscore.family_id(base, rnd)
        if not adherence.requested(root, family):
            out.append(Step(None, SCORE_STATE["request"], "", f"{t}: write the review request and contact sheets of "
                            f"{family} for root", ["shot-score", *r, "--film", str(i), "--request", "--kind", kind], family))
        elif adherence.pending(root, family):
            waiting = adherence.pending(root, family)
            files = [str(Path(root) / p) for p in adherence.request_files(root, family)]
            out.append(Step(None, SCORE_STATE["wait"], ROOT, f"{t}: root reviews {len(waiting)} batch(es) of {family} "
                            f"({', '.join(f'{k}' for k in waiting)}; up to {adherence.SHOTS_PER_BATCH} shots each) and "
                            f"writes quality/shots/review-{family}-<k>.json; nothing of {family} is scored or fixed "
                            "until then", None, family, paths=files))
        else:
            bound = {sid for j in jobs for sid in cli._job_scenes(j)}
            for sid in [s for s in order if s in bound]:
                if shotscore.scored_jobs(root, i, sid).get(kind) != family:
                    out.append(Step(sid, SCORE_STATE["score"], "", f"scene {sid}: score the shots of {family}",
                                    ["shot-score", *r, "--film", str(i), "--scene", sid], family))
        if kind == "stills" and out:
            stills_open = True
    return out, stills_open


def _fix_modal_fits(rec, config, i, rates, ledger, job) -> tuple:
    """(True, "") unless `job` is a fix job of film i's reserve whose worst-case Modal US$ does not fit the reserve's
    dollars less what the film's fix jobs already used on Modal (fail closed: no decision, no reserve or no forecast
    means Colab)."""
    slug = rec.data["title_slug"]
    lineage = budget.fix_lineage(job["job_id"])
    if lineage is None or lineage[0] not in budget.film_job_ids(slug, i):
        return True, ""
    try:
        est = cli._film_estimate(rec, i, rates, cfg=config)
        reserve = cli.recorded_reserve(cli._film_estimate_decision(rec, i, est), est) if est else None
        if reserve is None:
            return False, "the film's recorded reserve cannot be read: a fix job goes to Colab"
        worst = forecast_usd(job, rates)
        used = _used(rec, ledger, slug, i)
    except Exception as e:
        return False, f"the fix job's Modal share cannot be tested against the reserve ({type(e).__name__}: {e}): Colab"
    if used["modal_usd"] + worst > reserve["usd"] + 1e-9:
        return False, (f"the recorded reserve of US${reserve['usd']:.2f} has US${used['modal_usd']:.2f} used on Modal; "
                       f"this fix's US${worst:.2f} worst case does not fit")
    return True, ""



def scan(root, config, now=None) -> list:
    """Every scene's Step (and the title's, once every scene is accepted). Pure: reads the record, the ledger, the
    files and the journal; writes nothing and runs nothing."""
    root = Path(root)
    rec = Record.load(root)
    month = (now or utcnow()).strftime("%Y-%m")
    ledger, rates = _ledger(rec), _rates(config)
    held = _held_caps(rec, month)
    films = cli._plan(rec)["plan"]["films"]
    steps = []
    for i, f in enumerate(films, 1):
        t = cli._film_target(i)
        film_steps = []
        states = {sc["scene_id"]: _scene_state(rec, root, i, sc["scene_id"]) for sc in f["scenes"]}
        for sc in f["scenes"]:
            film_steps += _scene_steps(rec, root, config, i, t, sc["scene_id"], ledger, rates, month, held,
                                       st=states[sc["scene_id"]])
        film_steps += _film_build_steps(rec, root, config, i, states, ledger, rates, held)
        film_steps += _title_steps(rec, root, config, i, t, states)
        film_steps = _collapse_film_wide(rec, film_steps)
        scoring, scoring_stills = _score_steps(rec, root, config, i, t, states)
        fix, stills_round_open = _fix_scan(rec, root, config, i, ledger, rates, held, states)
        if scoring:   # the scores are being made: the fix loop's "waiting for shot-score" placeholder says nothing new
            fix = [s for s in fix if not (s.argv is None and s.state in FIX_STATE.values() and "waiting for shot-score" in s.text)]
        film_steps += scoring
        if stills_round_open or scoring_stills:   # every stills fix round (and its score) finishes before the owner's pick
            film_steps = [replace(s, waiting_on="", paths=[], text="waiting for the film's automatic still fix round "
                                  f"before the pick ({s.text[:80]}...)") if s.state == "stills_pick" and s.waiting_on in (OWNER, REVIEWER)
                          else s for s in film_steps]
        steps += _film_estimate_hold(rec, root, config, i, film_steps + fix, ledger, rates)
    if steps and all(s.state == "accepted" for s in steps):
        if cli._artifacts(rec, "evidence_draft"):
            steps.append(Step(None, "rights_clearance", OWNER,
                              f"Owner completes and approves {root / 'maison' / cli.EVIDENCE_DRAFT} (territories, "
                              "terms, text and cover licences); nothing is staged or published by the orchestrator",
                              None, None, paths=[f"maison/{cli.EVIDENCE_DRAFT}"]))
        else:
            steps.append(Step(None, "bundle", OPERATOR,
                              f"Every scene is accepted: the operator bundles the audio ({cli.PROG} bundle-audio --root "
                              f"{root} --out {root / 'maison' / 'bundle'} ...; references/publishing.md)", None, None))
    return steps


# ------------------------------------------------------------------------------------------------ outputs
PROMPT_HEAD = """# Codex prompt: owner Colab batch {batch} (jobs the orchestrator could not send to Modal)

You are operating the owner's signed-in browser for the Earnalism (reo-earnalism-maison) project. Run the jobs below in
order. Each job is independent: if one fails, report it and go on to the next.

Ground rules:
- Spend nothing beyond the compute units these notebooks use.
- Approve, sign or accept nothing on the owner's behalf. Send no email or message.
- Never copy, paste or print any secret, password, code, signed link, or the contents of any file named `exchange.json`.
- Run every Colab notebook once only. If the browser crashes, recover and report; never press Run all a second time.

Report back, per job: its id; the runtime (A100 or L4); the compute-units balance before and after; finished yes or
no; the message of a cell that stopped on purpose, or the last 30 lines of the output of a cell that errored.
"""


def _job_section(j: dict) -> str:
    gpu = (j.get("gpu") or {})
    runtime = ("**A100 GPU** if it is offered, otherwise **L4 GPU**" if gpu.get("preferred") == "a100"
               and gpu.get("fallback") == "l4" else "**A100 GPU**" if gpu.get("preferred") == "a100" else "**L4 GPU**")
    folder = _drive_folder(j)
    stop = (f"the notebook stops itself after {int(j['deadline_seconds'])} s" if j.get("deadline_seconds")
            else "the notebook stops itself at its own hard stop")
    return f"""### {j['job_id']} ({j['kind']})

1. Open https://colab.research.google.com and open `{j['notebook']}` from Drive folder `{folder}/` (the operator
   copies the notebook and its `inputs.zip` there first; if the folder lacks either, stop and report). Do not touch
   `exchange.json` if that folder has one.
2. Go to Runtime → Change runtime type. Pick {runtime}. Save.
3. Note the compute-units balance (Runtime → View resources).
4. In the first cell, change `RUN = False` to `RUN = True`. Change nothing else.
5. Run all once, and allow the Drive mount for the owner's account if asked.
6. Wait for the last cell ({stop}). If a cell stops on
   purpose, copy its message exactly. If a cell errors, copy the last 30 lines of its output.
7. Go to Runtime → Disconnect and delete runtime. Note the balance again.
"""


def batch_path(ledger_dir, batch) -> Path:
    return Path(ledger_dir) / "codex-prompts" / f"owner-colab-batch-{batch}.md"


def new_batch(ledger_dir, slug, when, taken=()) -> str:
    """A batch id no file and no recorded batch holds: <YYYY-MM-DD>-<HHMMSS>-<slug>-<n> (the slug keeps titles,
    which run their own orchestrators at once, apart; n counts up within the second)."""
    n = 1
    while True:
        batch = f"{when.strftime('%Y-%m-%d-%H%M%S')}-{slug}-{n}"
        if batch not in taken and not batch_path(ledger_dir, batch).exists():
            return batch
        n += 1


def write_colab_prompt(path, slug, batch, jobs) -> Path:
    """Write one batch's prompt, `path`, holding only `jobs` (dicts with job_id, kind, notebook (file name),
    drive_dir, gpu {preferred, fallback} and deadline_seconds) under `## <slug>`. Never rewrites: an existing file is
    left as it is (os.link of a finished temporary file, so a crash leaves no half file). Nothing else from a job
    folder is read, so no signed URL or exchange.json content can reach the prompt."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    body = (PROMPT_HEAD.format(batch=batch).rstrip("\n") + f"\n\n## {slug}\n\n"
            + "\n".join(_job_section(j) for j in jobs).rstrip("\n") + "\n")
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".prompt-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        try:
            os.link(tmp, path)
        except FileExistsError:
            pass
    finally:
        os.unlink(tmp)
    return path


def caps_lines(rec, config, month) -> list:
    """The three cap lines of the summary and of status: Colab CU this month, the title's CU, Modal US$ this month."""
    ledger = _ledger(rec)
    out = []
    try:
        out.append(f"Colab CU this month: {ledger.spent(None, month, colab_only=True):.2f} of {budget.MONTH_CAP:g}")
    except (OSError, ValueError) as e:
        out.append(f"Colab CU this month: unreadable ({e})")
    try:
        cap = budget.title_cap(ledger.path, rec.data["title_slug"], ledger.caps)
        out.append(f"title CU: {cli._title_spent(ledger, rec):.2f} of {cap:g}")
    except (OSError, ValueError) as e:
        out.append(f"title CU: unreadable ({e})")
    rates = _rates(config)
    try:
        spent = f"{ledger.modal_spent(month):.2f}"
    except ValueError as e:
        spent = f"unreadable ({e})"
    try:
        cap = f"{budget.modal_month_cap(rates or {}):.2f}"
    except ValueError:
        cap = "(no modal_month_cap_usd in rates.json)"
    out.append(f"Modal US$: {spent} of {cap}")
    return out


def _open_requests(root) -> list:
    """This title's request files that are still requested or running."""
    folder = modal_requests.requests_dir(root)
    me = Path(root).resolve()
    out = []
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            req = modal_requests.read_request(p)
        except (OSError, ValueError):
            continue
        tr = req.get("title_root")
        try:
            mine = tr is not None and (_repo(root) / tr).resolve() == me
        except (ValueError, OSError):
            mine = False
        if mine and req["status"] in modal_requests.OPEN:
            out.append((p, req))
    return out


def write_summary(root, steps, caps, day, colab_prompt=None, requests=()) -> Path:
    """<root>/orchestrate/summary-<day>.md, at most 30 lines: what waits on the owner (picks with their contact
    sheets, scene reviews with their films, the Colab batch prompt, Modal request files to push, rights clearance,
    held fix ids, cap holds), what waits on the operator, and the caps."""
    root = Path(root)
    rec = Record.load(root)
    out = root / "orchestrate" / f"summary-{day}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    owner = [s for s in steps if s.waiting_on == OWNER and s.state not in ("cap",) and not
             (s.route == "colab" and "cap" in s.why.lower())]
    holds = [s for s in steps if s.state == "cap" or (s.route == "colab" and "cap US$" in s.why)]
    operator = [s for s in steps if s.waiting_on in (OPERATOR, REVIEWER)]
    root_waits = [s for s in steps if s.waiting_on == ROOT]

    def item(s):
        where = f" ({', '.join(s.paths)})" if s.paths else ""
        what = {"stills_pick": "pick the stills", "owner_review": "review the scene film",
                "held": "a fix id needs the owner", "keeps_decision": "decide on KEEPs of the old narration",
                "rights_clearance": "complete and approve the rights evidence"}.get(s.state, s.text)
        return f"- {s.scene or 'title'} {s.state}{' ' + s.job_id if s.job_id else ''}: {what}{where}"

    owner_lines = [item(s) for s in owner if s.route != "colab"]
    colab = [s for s in owner if s.route == "colab"]
    by_prompt = {}
    for s in colab:
        by_prompt.setdefault(s.sent_in, []).append(s.job_id)
    for sent, ids in by_prompt.items():
        owner_lines.append((f"- {handed_over(sent)} Jobs: " if sent else
                            "- Colab batch (the next orchestrate --run puts these in its prompt): ") + ", ".join(ids))
    jobs = {j["job_id"]: j for j in cli._jobs(rec)}
    copy_lines = [f"- {s.scene or 'title'} {s.job_id}: {_drive_copy(root, jobs[s.job_id])} in {s.sent_in}; commit {s.sent_in} "
                  "with record.json"
                  for s in colab if s.sent_in and s.job_id in jobs]
    if requests:
        owner_lines.append("- Modal request files written; commit and push these on the integration line to run "
                           "them: " + ", ".join(_rel(_repo(root), p) for p in requests))
    hold_lines = [f"- cap {s.scene or 'title'} {s.job_id or ''}: {s.why or s.text}"[:300] for s in holds]
    op_lines = [f"- {s.scene or 'title'} {s.state}: {s.text}"[:240] for s in operator]
    head = [f"# {rec.data['title_slug']}: orchestrate summary {day}", ""]
    tail = ["", "## Caps"] + [f"- {c}" for c in caps]
    budget_left = SUMMARY_MAX_LINES - len(head) - len(tail) - 6
    root_lines = [f"- {s.job_id}: review the contact sheets and write quality/shots/review-{s.job_id}-<k>.json: "
                  + ", ".join(_rel(root, p) for p in s.paths) for s in root_waits]
    sections = [("## Waiting on the owner", owner_lines + hold_lines), ("## Waiting on the operator",
                                                                         copy_lines + op_lines)]
    if root_lines:
        sections.append(("## Waiting on root (adherence review)", root_lines))
    body = []
    share = max(budget_left // len(sections), 1)
    for title, lines in sections:
        keep = lines if len(lines) <= share else \
            lines[:share - 1] + [f"- ... and {len(lines) - share + 1} more (eav orchestrate --root {root})"]
        body += [title] + (keep or ["- nothing"]) + [""]
    text = "\n".join(head + body[:-1] + tail) + "\n"
    out.write_text(text, encoding="utf-8")
    return out


def _colab_jobs(rec, steps) -> list:
    found = []
    jobs = {j["job_id"]: j for j in cli._jobs(rec)}
    for s in steps:
        if s.route != "colab" or s.job_id not in jobs:
            continue
        j = jobs[s.job_id]
        try:
            m = cli._json(j["manifest"])
        except (OSError, ValueError):
            m = {}
        found.append({"job_id": s.job_id, "kind": j["kind"], "notebook": Path(j["notebook"]).name,
                      "drive_dir": m.get("drive_dir"), "gpu": m.get("gpu") or {}, "deadline_seconds":
                      m.get("deadline_seconds")})
    return found


def status_lines(steps) -> list:
    return [f"{s.scene or 'title'} {s.state} (waiting on {s.waiting_on or 'nobody'}): "
            + (f"{' '.join(s.argv)}" if s.argv else s.text) for s in steps]


def status(root, config, now=utcnow) -> dict:
    """Status mode: the steps and the summary; nothing runs and the record is not written."""
    t = now()
    steps = scan(root, config, now=t)
    rec = Record.load(root)
    caps = caps_lines(rec, config, t.strftime("%Y-%m"))
    summary = write_summary(root, steps, caps, t.strftime("%Y-%m-%d"), None,
                            [p for p, req in _open_requests(root) if req["status"] == "requested"])
    return {"steps": steps, "caps": caps, "summary": summary}


# ------------------------------------------------------------------------------------------------ run
def _lock(root):
    f = open(Path(root) / LOCK_NAME, "a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise Busy(f"another orchestrate holds {Path(root) / LOCK_NAME}") from None
    return f


def run(root, config, parallel, runner=subprocess_runner, now=utcnow) -> dict:
    """Advance every scene until each waits on someone or is done. Local steps (scene-timing, plan-shots, job, cue,
    film, qc) run one at a time; up to `parallel` modal-request calls at once, and never more than `parallel` of this
    title's Modal requests open. Returns {"ran": [argv...], "waiting": [step dicts], "cap": bool, "summary": path,
    "colab_prompt": path or None}. Raises Busy when another orchestrate holds the root."""
    root = Path(root)
    parallel = check_parallel(parallel)
    lock = _lock(root)
    try:
        t0 = now()
        month, day = t0.strftime("%Y-%m"), t0.strftime("%Y-%m-%d")
        journal = _Journal(root, uuid.uuid4().hex[:12], month)
        journal.event("run_started", {"parallel": parallel, "config_sha256": config.get("_sha256")})
        ran, done, notes, cap, errors, rerun_of = [], set(), {}, False, {}, {}
        reserved = False   # a `job` build that exited 0 reserved Colab CU on the ledger (I-B: push it)
        for _ in range(MAX_ROUNDS):
            steps = scan(root, config, now=t0)
            rec = Record.load(root)
            opened = _open_steps(rec, exclude_run=journal.run_id)
            todo, seen = [], set()
            for s in steps:
                key = json.dumps(s.argv) if s.argv else None
                if not key or key in done or key in seen:
                    continue
                starts = opened.get(_step_key(s.scene, s.argv), [])
                why = None
                if len(starts) >= 2:   # its rerun was interrupted too: never a third time
                    why = (f"{s.argv[0]} was interrupted twice (runs {', '.join(d.get('run_id') for d in starts)}); "
                           "the owner decides; orchestrate does not run it again")
                elif starts and s.argv[0] == "film" and any(
                        e["stage"] == "review" and e["detail"].get("scene") == s.scene
                        and str(e.get("at", "")) > str(starts[-1].get("at") or "") for e in rec.data["events"]):
                    why = ("film was interrupted and the owner has reviewed the scene since; the owner decides; "
                           "orchestrate does not film it again")
                if why:
                    errors[key] = why
                    done.add(key)
                    continue
                if starts:   # interrupted once, and still the scene's step now: rerun once, same argv
                    rerun_of[key] = starts[-1].get("run_id")
                seen.add(key)
                todo.append(s)
            modal = [s for s in todo if s.argv[0] == "modal-request"]
            local = [s for s in todo if s.argv[0] != "modal-request"]
            slots = max(parallel - len(_open_requests(root)), 0)
            batch = modal[:slots]
            for s in modal[slots:]:
                notes[json.dumps(s.argv)] = (None, f"waits: {parallel} Modal job(s) in flight at most (--parallel)")
            if not batch and not local:
                break
            if batch:
                with ThreadPoolExecutor(max_workers=parallel) as pool:
                    results = list(pool.map(lambda s: journal.step(s.scene, s.state, s.argv, runner,
                                                                   rerun_of=rerun_of.get(json.dumps(s.argv))), batch))
                for s, (code, out) in zip(batch, results):
                    done.add(json.dumps(s.argv))
                    ran.append(s.argv)
                    cap |= code == 3
                    if code:
                        notes[json.dumps(s.argv)] = (code, out)
                if not local:
                    continue   # rescan: a filed request changes the in-flight count
            if local:
                s = local[0]
                code, out = journal.step(s.scene, s.state, s.argv, runner, rerun_of=rerun_of.get(json.dumps(s.argv)))
                done.add(json.dumps(s.argv))
                ran.append(s.argv)
                cap |= code == 3
                reserved |= s.argv[0] == "job" and code == 0
                if code:
                    notes[json.dumps(s.argv)] = (code, out)
        steps = scan(root, config, now=t0)
        for s in steps:   # what this run learned: a cap, a failed step, a step that waits for a slot, an error
            if s.argv and json.dumps(s.argv) in errors:
                s.state, s.waiting_on, s.text = "error", OWNER, errors[json.dumps(s.argv)]
                continue
            if not s.argv or json.dumps(s.argv) not in notes:
                continue
            code, out = notes[json.dumps(s.argv)]
            last = (out.strip().splitlines() or [""])[-1] if code else out
            if code == 3:
                s.state, s.waiting_on, s.why = "cap", OWNER, (last or "a cap stopped it (exit 3)")
                s.text = f"a cap stopped {' '.join(s.argv[:2])} (exit 3): {last}; the owner decides"
            elif "narration changed" in (out or ""):
                s.state, s.waiting_on = "keeps_decision", OWNER
                s.text = f"cue stopped: {last}; the owner decides (cue --void-keeps is the owner's step)"
            elif code is None:
                s.waiting_on, s.text = COMPUTE, out
            else:
                s.waiting_on, s.text = OPERATOR, f"{s.argv[0]} exited {code}: {last}"
        cap |= any(s.state == "cap" for s in steps)   # a hold shown this run is a cap too (exit 3)
        rec = Record.load(root)
        ledger_dir, slug = _ledger(rec).path.parent, rec.data["title_slug"]
        queued = _colab_queued(rec)
        colab_steps = [s for s in steps if s.route == "colab" and s.job_id]
        # N2: a recorded batch whose file is missing (a crash after its colab_queued) is written again under its own
        # name, with that batch's jobs only (those still waiting); an existing file is never touched
        batches = {}
        for s in colab_steps:
            d = queued.get(s.job_id)
            if d:
                batches.setdefault((d.get("batch") or Path(d["prompt"]).stem.replace("owner-colab-batch-", ""),
                                    d["prompt"]), []).append(s)
        written = _prompts_written(rec)
        for (batch, rel), mine in batches.items():   # I-D: only a batch never journalled as written is repaired
            if batch in written:
                continue
            path = _repo(root) / rel
            if not path.exists():
                write_colab_prompt(path, slug, batch, _colab_jobs(rec, mine))
            journal.event("colab_prompt_written", {"batch": batch, "prompt": rel})
        new = [s for s in colab_steps if s.job_id not in queued]
        prompt = None
        if new:   # N1: this run's own new batch file; journal first (I3), then the file
            batch = new_batch(ledger_dir, slug, t0, {d.get("batch") for d in queued.values()})
            prompt = batch_path(ledger_dir, batch)
            sent = _rel(_repo(root), prompt)
            for s in new:
                journal.event("colab_queued", {"job_id": s.job_id, "day": day, "batch": batch, "prompt": sent})
                s.sent_in, s.paths = sent, [sent]
                s.text = f"{s.job_id}: {handed_over(sent)} ({s.why})"
            write_colab_prompt(prompt, slug, batch, _colab_jobs(rec, new))
            journal.event("colab_prompt_written", {"batch": batch, "prompt": sent})
        colab = new
        requests = [p for p, req in _open_requests(root) if req["status"] == "requested"]
        summary = write_summary(root, steps, caps_lines(rec, config, month), day, prompt if colab else None, requests)
        journal.event("run_finished", {"ran": len(ran), "cap": cap})
        return {"ran": ran, "waiting": [asdict(s) for s in steps if s.state != "accepted"],
                "cap": cap, "summary": str(summary), "colab_prompt": str(prompt) if colab else None,
                "steps": steps, "colab_reserved": reserved}
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
