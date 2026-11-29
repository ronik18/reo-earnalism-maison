"""earnalism-audiovisual orchestrator: one title root, one production record, one next action.

  python3 -m eav.cli init <source.json> --root <dir> [--slug <maison-edition-slug>]
  python3 -m eav.cli plan --root <dir>
  python3 -m eav.cli rebase-source <corrected export.json> --root <dir> --reason "<why>"
                         (a corrected revision of the SAME edition: same language, units and paragraph
                          count per unit; maps plan anchors by position, refreshes plan text, keeps
                          scene ids and still keys; supersedes never-run film narration built from the
                          old text and marks imported film narration stale; the old export stays as
                          source-<old revision>.json)
  python3 -m eav.cli job <narration|stills|music|reel_clips> --root <dir> --rates <rates.json>
                         [--film N | --reel N] [--spec <spec.json>] [--clause "..."]
                         (narration/stills forecast over 3600 s: built as chunks <id>-c<i>of<n>, each
                          its own job of <= 3600 s; the caps are checked once for the sum)
  python3 -m eav.cli job <narration|stills> --root <dir> --rates <rates.json> --replace-chunk <closed chunk id>
                         (rebuilds only that chunk's items as <chunk id>-r<k>; the group keeps its other chunks)
  python3 -m eav.cli job narration --root <dir> --rates <rates.json> --redo-units <job_id>:<unit_key>[,<unit_key>...]
                         (a suspect_truncated unit voiced again: only those units of an imported film narration
                          job or chunk, same text/voice/generation/model, as <job_id>-u<k>; forecast, caps,
                          ledger and modal-request like any job (--colab-units 0 on Modal). Its import checks each
                          new take against the source job's median: a take that passes supplies the unit to
                          film/bundle-audio/preview in place of the old one (narration/unit_replaced event; the
                          old take stays on disk; `retire <redo job>` reverts it); a take still suspect is
                          recorded (unit_redo_suspect) and the unit keeps its take and its flag)
  python3 -m eav.cli audition --root <dir> --rates <rates.json> [--from <title slug | cast.json>] [--job-id <id>]
                         [--style-audition]
                         (Bengali multi-voice casting: each of the 6 Indic Parler-TTS Bengali speakers reads
                          the same 3 short passages of a real story (one narration sentence, one male and one
                          female line of dialogue, from that title's specs/cast.json) as narration job
                          audition-<hash> under target `audition`; forecast, caps, ledger and modal-request like
                          any job; never any title's narration. After import: audition/<job_id>/<Speaker>/ and
                          per-speaker truncation/rate stats. The owner then records 2 male + 2 female voices in
                          references/voices.json. With --style-audition: the expressive layer of a cast with
                          `tone` instead (calm narration, a sad/fear narration line, two character lines with
                          different emotions, in the chosen voices with their composed descriptions), as job
                          style-audition-<hash>; same forecast, caps, ledger and modal-request flow)
  python3 -m eav.cli import <job_id> --root <dir> --from <folder|archive> [--units <CU>]
                         [--archive-sha256 <sha>]           (reel_clips)
  python3 -m eav.cli retouch <key> --root <dir> (--target film-NN|reel-N | --film N | --reel N)
                         --region x,y,w,h[:ellipse|rect] [--region ...] --reason "<what is removed>"
                         (small defects only: each region <= 3% of the still, all <= 6%; paints them over
                          from the surrounding texture at $0, deterministically, into
                          stills/retouch/<key>-<n>.png; it supplies the key while its source import
                          stays current; a second retouch of the key starts from the first)
  python3 -m eav.cli retouch-undo <key> --root <dir> (--target ... | --film N | --reel N) --reason "<why>"
                         (retires the key's newest current retouch; kept on record)
  python3 -m eav.cli modal-run <job_id> --root <dir> --colab-units <CU, 0 if none> [--download <dir>] [--dry-run]
                         (runs the built notebook headlessly on a Modal GPU (L4, or L40S for stills); --dry-run only checks and prints the plan;
                          leaves the job folder `import` expects; refuses (exit 3) past the 30 USD UTC-month or the
                          6 USD lifetime title Modal cap; keeps --colab-units (the CU Colab already showed for the job)
                          on the Colab caps and releases the rest of its CU reservation (Modal is capped in USD only);
                          appends the actual spend to the ledger; then import/close take --units only for Colab work
                          after the move)
  python3 -m eav.cli modal-request <job_id> --root <dir> --colab-units <CU, 0 if none>
                         (no Modal access here: the same checks, move and pending worst-case row as modal-run,
                          then production/audiovisual/modal-requests/<job_id>.json for the modal-jobs workflow,
                          which runs `r2-probe`, `modal-run --request` (caps re-checked for the run month) and
                          `r2-upload` (`modal-replay` re-applies a result after a push conflict); root commits
                          and pushes the request. A request refused before Modal was contacted releases its
                          row and restores the job's CU reservation)
  python3 -m eav.cli modal-request <job_id> --root <dir> --abandon --reason "<why>"
                         (a `running` request whose run never reached Modal (no modal_contacted_at): refused,
                          its pending row released and the CU reservation restored)
  python3 -m eav.cli modal-fetch <job_id> --root <dir> [--into <dir>]
                         (a finished request: download its job folder from private R2, sha256-verified; never imports)
  python3 -m eav.cli modal-settle <job_id> --root <dir> --usd <billed> [--run <run_id>]
                         (reconcile from the Modal bill: the job's pending row(s), else its one unbilled finished
                          row, or the named run; the row records billed: true and keeps estimated_usd)
  python3 -m eav.cli supersede <job_id> --root <dir> --reason "<why it never ran>" [--group]
                         (a chunk only with --group: every never-run chunk of its group together)
  python3 -m eav.cli close <job_id> --root <dir> [--units <CU Colab shows>] --reason "<what happened>"
  python3 -m eav.cli retire <job_id | chunk group id> --root <dir> --reason "<what replaced it>"
                         [--discard-finished]
                         (kept on record, never used as current by film/bundle-audio/reels/next/status;
                          every job of it imported, closed, superseded or failed on Modal (closed here
                          first); refused while one has a pending Modal row or an open request, or a
                          finished (ok) Modal run: re-request or import it; --discard-finished: the
                          owner gives those paid outputs up)
  python3 -m eav.cli film --root <dir> [--film N] --logo <png> --end-card <png>
                         (--score <wav> --score-route vcsl|ace-step:<job_id> | --cues-job <id>)
                         [--accept-qc <unit_key,...>]  (suspect_truncated units the owner heard)
  python3 -m eav.cli reel <n> --root <dir> --script <script.json> [--hashtags ...]
  python3 -m eav.cli reel <n> --root <dir> --plan-shots           (after reel narration import)
  python3 -m eav.cli reel <n> --root <dir> [--score <wav> --score-route ...] [--accept-qc <unit_key,...>]
  python3 -m eav.cli score <job_id> --root <dir> [--redo --rates <rates.json>]
                         (signal-level narration quality score 0-100 of the current takes (redone ones
                          included), as the mix plays them: quality/<job_id>.json and a quality/scored
                          event; lines grouped redo/listen. --redo below the gate (80) builds one
                          job narration --redo-units per chunk (never a unit in a pending redo, at most
                          3 rounds per unit). film, bundle-audio and preview refuse an expressive title
                          whose current score is missing, stale or below 80 unless --accept-score <the
                          exact score> (owner, recorded))
  python3 -m eav.cli film-score <film_id> --root <dir>
                         (film quality score 0-100 of the assembled film (film runs it too, advisory):
                          quality/film-NN.json and a quality/film_scored event; findings grouped by fix
                          (regenerate_still:<key>, retime, remix, rerender, listen). qc and social refuse
                          a film whose latest score is missing, stale (mp4 sha256) or below 80 unless
                          --accept-film-score <the exact score> (owner, recorded))
  python3 -m eav.cli qc --root <dir> [--accept-film-score <score>]
  python3 -m eav.cli status --root <dir>
  python3 -m eav.cli bundle-audio --root <dir> --out <bundle dir>
                         (--score-dir <dir> --score-route vcsl|ace-step:<job_id> | --dry)
                         [--accept-qc <unit_key,...>]
  python3 -m eav.cli preview --root <dir> --bundle <bundle dir> --out <preview dir>
                         (public preview clip of chapter 1: <= 120 s, <= 2 MiB, 96 kbps MP3)

Every command ends with "Next: ..." -- the one action the owner (or Claude) takes next.
Reels: script -> reel narration (measured) -> --plan-shots (ceil(narration / 5.04 s) Wan clips)
-> keyframe stills -> reel_clips batches of <= 5 shots (one Wan job each) -> reel.
The CLI wraps the eav modules; it spends nothing, runs no GPU work, never marks legal clearance
and never publishes. Exit codes: 0 ok, 2 stop, 3 budget exceeded, 4 import held, 5 QC failure.
The allowance ledger is shared by every title and pinned in record.json at init (--ledger,
else $EAV_LEDGER, else <root>/../allowance-ledger.json); later commands refuse any other path.
The 60 CU title cap is lifetime; the 100 CU cap is per calendar month; both are Colab-only.
Modal: 30 USD per UTC month and 6 USD per title (lifetime), in dollars only.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path, PureWindowsPath

from . import (budget, cast, colab_jobs, expressive, film, film_quality, importer, mix, modal_requests, modal_run,
               narration_join, preview, qc, quality, reel, scenes, social)
from .record import Record, sha256_file
from .text import estimate_seconds, sentences
from .voice import block_parts, voice_units

PROG = "python3 -m eav.cli"
ROSTER = (Path(__file__).resolve().parents[3] / "earnalism-audiobook-go-live" / "references"
          / "final-voice-roster.json")
STORY_PROFILE = {"en": "en_tisha", "bn": "bn_arnav"}
EVIDENCE_SCHEMA = "earnalism.audiovisual-clearance-evidence.v1"
EVIDENCE_DRAFT = "audiovisual-clearance-evidence.draft.json"
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
SHA = re.compile(r"[0-9a-f]{64}")
FILM_LUFS, REEL_LUFS, LUFS_TOL, TP_MAX = -16.0, -14.0, 1.0, -1.0
LOOP_MIN = 0.8
HOOK_ONSET_MAX_S = 0.2
MP3_END_SLACK_MS = 50
RETOUCH_DIR = "retouch"  # <root>/stills/retouch/<key>-<n>.png


class Stop(Exception):
    def __init__(self, message, next_action, code=2):
        super().__init__(message)
        self.next_action, self.code = next_action, code


# ---------------------------------------------------------------- state helpers
_MONTH = None  # test injection only; there is deliberately no --month flag


def _requested_ledger(args):
    path = args.ledger or os.environ.get("EAV_LEDGER")
    return Path(path).resolve() if path else None


def _ledger(rec, args) -> budget.Ledger:
    """The ledger pinned in record.json at init, relative to the record root (R17); any other
    path is refused, so a moved or copied checkout keeps the same caps."""
    pinned = rec.data.get("ledger")
    if not pinned:
        raise Stop("this record has no pinned allowance ledger", "Re-run init for this title root")
    if Path(pinned).is_absolute() or PureWindowsPath(pinned).is_absolute():
        raise Stop(f"record.json pins the ledger by an absolute path ({pinned}); it would be missed "
                   "from another checkout and the caps would read 0",
                   f"Re-run init for this title root so the ledger is pinned relative to it: "
                   f"{PROG} init <source.json> --root <new root> --ledger <the shared ledger>")
    path = (rec.root / pinned).resolve()
    asked = _requested_ledger(args)
    if asked is not None and asked != path:
        raise Stop(f"ledger {asked} differs from the ledger pinned at init ({path}); the "
                   "allowance cannot be split across ledgers",
                   "Drop --ledger / unset EAV_LEDGER and rerun")
    return budget.Ledger(path)


_NOW = None  # test injection only: the current UTC datetime


def _month() -> str:
    return _MONTH or (_NOW or datetime.now(timezone.utc)).strftime("%Y-%m")


def _month_after(seconds) -> str:
    """The UTC month `seconds` from now (the injected month when only _MONTH is set)."""
    if _MONTH and _NOW is None:
        return _MONTH
    return ((_NOW or datetime.now(timezone.utc)) + timedelta(seconds=seconds)).strftime("%Y-%m")


def _score_route(rec, route) -> str:
    """vcsl (cleared VCSL editorial score) or ace-step:<imported music job id>."""
    if route == "vcsl":
        return route
    m = re.fullmatch(r"ace-step:([a-z0-9][a-z0-9-]*)", route or "")
    if m and any(j["job_id"] == m.group(1) and j["kind"] == "music" and j["imported"]
                 for j in _jobs(rec)):
        return route
    raise Stop(f"score route {route!r} is not vcsl or ace-step:<imported music job id>",
               "Pass --score-route vcsl or --score-route ace-step:<job_id>")


def _music_licence(route) -> dict:
    """Route and licence of a score for the clearance record (R24)."""
    if route == "vcsl":
        return {"route": route, "licence": "CC0-1.0", "music_job_id": None,
                "source_and_licence": "VCSL (Versilian Community Sample Library) piano/harp samples, CC0-1.0, "
                                      "via earnalism-audiobook-score editorial_score.py "
                                      "(earnalism-video/software/assets/music/vcsl-piano-harp-v1)"}
    job_id = route.split(":", 1)[1]
    return {"route": route, "licence": "Apache-2.0", "music_job_id": job_id,
            "source_and_licence": f"ACE-Step {colab_jobs.MUSIC_REPO}, Apache-2.0, instrumental cues from "
                                  f"imported music job {job_id} (revision, seeds and hashes in its manifest)"}


def _check_bed(bed: Path, needed_s: float, what: str) -> None:
    have = film._duration(bed)
    if have + 0.05 < needed_s:
        raise Stop(f"score bed {bed} ({have:.2f} s) is shorter than the {what} ({needed_s:.2f} s)",
                   "Extend the bed in `earnalism-audiobook-score` so it covers the narration, then rerun")


def _record(root) -> Record:
    if not (Path(root) / "record.json").is_file():
        raise Stop(f"no production record in {root}",
                   f"{PROG} init <source.json> --root {root} --slug <maison-edition-slug>")
    return Record.load(root)


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8")
    return path


def _plan(rec) -> dict:
    p = rec.root / "plan.json"
    if not p.is_file():
        raise Stop("no scene plan yet", f"{PROG} plan --root {rec.root}")
    return _json(p)


def _jobs(rec) -> list:
    """Every built job with its target, its build order and how it ended (if it has)."""
    events = rec.data["events"]
    targets, order = {}, {}
    for i, e in enumerate(events):
        if e["stage"] == "cli" and e["result"] == "job_target":
            targets[e["detail"]["job_id"]], order[e["detail"]["job_id"]] = e["detail"]["target"], i
    done = {r: {e["detail"]["job_id"] for e in events if e["stage"] == s_ and e["result"] == r}
            for s_, r in (("import", "accepted"), ("job", "superseded"), ("job", "closed"),
                          ("job", "superseding"), ("job", "closing"))}
    retired = {jid for e in events if e["stage"] == "job" and e["result"] == "retired"
               for jid in e["detail"].get("jobs", [])}
    out = []
    for a in rec.data["artifacts"]:
        if a["kind"] != "colab_job":
            continue
        m = a["meta"]
        jid = m["job_id"]
        out.append({"job_id": jid, "kind": m["job_kind"], "target": targets.get(jid),
                    "order": order.get(jid, -1), "chunk": m.get("chunk"),
                    # job narration --redo-units: {source_job_id, unit_keys}; never a current job
                    "redo": m.get("redo"),
                    "notebook": rec.root / a["path"], "inputs_zip": rec.root / m["inputs_zip"],
                    "manifest": rec.root / m["manifest"], "forecast_units": m["forecast_units"],
                    "imported": jid in done["accepted"],
                    "superseded": jid in done["superseded"],
                    "closed": jid in done["closed"],
                    # retired (eav retire): kept on record, never used as current again
                    "retired": jid in retired,
                    # a supersede/close that recorded its intent but has not finished (R23)
                    "unfinished": (jid in done["superseding"] and jid not in done["superseded"])
                    or (jid in done["closing"] and jid not in done["closed"])})
    return out


def _ended(j) -> bool:
    """Superseded (never ran), closed (ran, not imported) or retired (kept on record, replaced):
    it produces nothing more and is never used as current."""
    return j["superseded"] or j["closed"] or j.get("retired", False)


def _logical(rec) -> list:
    """Jobs as consumers see them: a plain job, or one entry per chunk group (job_id = the group
    id). For each chunk index the group uses the imported chunk, else the latest live one (a
    closed or superseded chunk can be rebuilt with job --replace-chunk as <chunk id>-r<k>).
    `chunks` holds those, in index order; `all_chunks` every job of the group; `missing` the
    indices with no imported or live chunk (each names its latest, ended chunk). The group is
    imported when every index 1..of has an imported chunk; while an index is missing it is
    closed/superseded (it cannot complete until that index is replaced)."""
    out, groups = [], {}
    for j in _jobs(rec):
        c = j["chunk"]
        if not c:
            out.append({**j, "chunks": [j]})
            continue
        if c["group"] not in groups:
            groups[c["group"]] = {"job_id": c["group"], "kind": j["kind"], "target": j["target"],
                                  "order": j["order"], "all_chunks": [], "of": c["of"]}
            out.append(groups[c["group"]])
        groups[c["group"]]["all_chunks"].append(j)
    for g in groups.values():
        use, missing = [], {}
        for i in range(1, g["of"] + 1):
            mine = sorted((j for j in g["all_chunks"] if j["chunk"]["index"] == i),
                          key=lambda j: j["order"])
            done = [j for j in mine if j["imported"] and not j["retired"]]
            live = [j for j in mine if not _ended(j)]
            if done or live:
                use.append((done or live)[-1])
            elif mine:
                missing[i] = mine[-1]
        g.update(chunks=use, missing=missing,
                 imported=len(use) == g["of"] and all(j["imported"] for j in use),
                 superseded=any(j["superseded"] for j in missing.values()),
                 closed=any(j["closed"] for j in missing.values()),
                 retired=all(j["retired"] for j in g["all_chunks"]),
                 unfinished=any(j["unfinished"] for j in g["all_chunks"]))
    return out


def _find(rec, job_id):
    """A plain job or chunk group by its id (as film/reel/plan records name it)."""
    return next((j for j in _logical(rec) if j["job_id"] == job_id), None)


def _dirs(rec, job) -> list:
    """Output folders of a job: one, or every chunk's in chunk order."""
    return [rec.root / job["kind"] / c["job_id"] for c in job["chunks"]]


def _one_dir(rec, job):
    """The WAV source of a narration job (or chunk group) as film, reels, qc and bundle-audio
    read it: its folder(s), and with film.Takes the units whose redone take replaced the job's."""
    dirs = _dirs(rec, job)
    one = dirs[0] if len(dirs) == 1 else dirs
    if job["kind"] == "narration":
        replaced = _replacements(rec, job)
        if replaced:
            _check_takes(rec, replaced)
            return film.Takes(one, {k: rec.root / d["path"] for k, d in replaced.items()})
    return one


def _replacements(rec, job) -> dict:
    """unit_key -> the unit_replaced event detail of a narration job (or chunk group): the redone
    take that supplies the unit in place of the job's own (job narration --redo-units, passed the
    truncation check at import). The latest replacement of a unit wins; a retired redo job supplies
    nothing, so `retire <redo job>` reverts the unit to the take used before it. The job's own
    takes stay on disk and on record."""
    if job is None or job.get("kind") != "narration" or job.get("redo"):
        return {}
    members = {c["job_id"] for c in job.get("chunks") or [job]}
    live = {j["job_id"] for j in _jobs(rec) if j["redo"] and j["imported"] and not j["retired"]}
    out = {}
    for e in rec.data["events"]:
        d = e["detail"]
        if e["stage"] == "narration" and e["result"] == "unit_replaced" \
                and d.get("source_job_id") in members and d.get("job_id") in live:
            out[d["unit_key"]] = d
    return out


def _job_units(rec, job):
    """(unit_key -> the job's own unit row, the job's cast summary or None) of a narration job or
    chunk group, from each chunk's job.json; ({}, None) when they cannot be read."""
    rows, summary = {}, None
    for c in job.get("chunks") or [job]:
        try:
            with zipfile.ZipFile(c["inputs_zip"]) as z:
                data = json.loads(z.read("job.json"))
        except (OSError, KeyError, ValueError, zipfile.BadZipFile):
            continue
        for u in data.get("units") or []:
            rows[u["unit_key"]] = u
        summary = summary or data.get("cast")
    return rows, summary


def _segment_report(rec, job_id) -> dict:
    """unit_key -> seconds per segment that the import of job_id recorded (multi-voice units)."""
    for e in rec.data["events"]:
        if e["stage"] == "import" and e["result"] == "accepted" and e["detail"].get("job_id") == job_id:
            return dict(e["detail"].get("segment_seconds") or {})
    return {}


def _voices(rec, job) -> dict:
    """The per-voice view qc.narration_suspects measures a multi-voice job with (eav.qc
    narration_rows); {} for a single-voice job, which is measured exactly as before."""
    if job is None:
        return {}
    rows, _ = _job_units(rec, job)
    if not any(r.get("voice") for r in rows.values()):
        return {}
    seconds = {}
    for c in job.get("chunks") or [job]:
        seconds.update(_segment_report(rec, c["job_id"]))
    for k, d in _replacements(rec, job).items():  # a redone take: its own job's report
        seconds[k] = _segment_report(rec, d["job_id"]).get(k)
    return {k: {"voice": r.get("voice"), "segments": r.get("segments"),
                "segment_seconds": seconds.get(k),
                **({"segment_gaps_ms": r["segment_gaps_ms"]} if r.get("segment_gaps_ms") else {})}
            for k, r in rows.items()}


def _check_takes(rec, replaced: dict) -> None:
    bad = [d["path"] for d in replaced.values() if not (rec.root / d["path"]).is_file()
           or sha256_file(rec.root / d["path"]) != d["sha256"]]
    if bad:
        jobs = sorted({d["job_id"] for d in replaced.values() if d["path"] in bad})
        raise Stop(f"redone narration take(s) {', '.join(bad)} are missing or no longer match their "
                   "recorded sha256", f"Restore them (they were verified at import), or revert the "
                   f"unit(s) to the take used before: {PROG} retire {' / '.join(jobs)} --root "
                   f"{rec.root} --reason \"<why>\"")


def _chunk_ids(job) -> list:
    return [c["job_id"] for c in job["chunks"]]


def _latest_job(rec, kind, target, imported=True, after=-1):
    """The latest live job (or complete chunk group, when imported=True) for kind and target.
    Film narration built before a text-changing rebase-source is stale and never current."""
    if kind == "narration" and str(target).startswith("film-"):
        after = max(after, _rebase_index(rec))
    found = [j for j in _logical(rec) if j["kind"] == kind and j["target"] == target
             and not _ended(j) and j["order"] > after and (j["imported"] or not imported)
             and not j.get("redo")]  # a per-unit redo only supplies units to its source job
    found.sort(key=lambda j: j["order"])  # the newest by build order (never a retired one)
    return found[-1] if found else None


def _rebase_index(rec) -> int:
    """Index of the last rebase-source event that changed narrated text, or -1. Film narration
    built before it was made from the old text."""
    return max((i for i, e in enumerate(rec.data["events"]) if e["stage"] == "rebase_source"
                and e["result"] == "ok" and e["detail"].get("narration_stale")), default=-1)


def _text_stale(rec, job) -> bool:
    """A film narration job (or chunk group) built from text a later rebase-source corrected."""
    return (job["kind"] == "narration" and str(job["target"] or "").startswith("film-")
            and job["order"] < _rebase_index(rec))


def _stale_narration(rec, target=None) -> list:
    """Imported film narration made from the text before the last text-changing rebase."""
    return [j for j in _logical(rec) if j["imported"] and not j["retired"] and _text_stale(rec, j)
            and (target is None or j["target"] == target) and not j.get("redo")]


def _current_films(rec, target) -> list:
    """Assembled films of target whose narration is not stale."""
    stale = {j["job_id"] for j in _stale_narration(rec, target)}
    out = []
    for a in _artifacts(rec, "film", target=target):
        if a["meta"].get("narration_job_id") in stale:
            continue
        # assembled before (or after the retirement of) a unit's redone take: not current
        job = _find(rec, a["meta"].get("narration_job_id"))
        now = {k: d["sha256"] for k, d in _replacements(rec, job).items()}
        if (a["meta"].get("narration_replaced_units") or {}) != now:
            continue
        out.append(a)
    return out


def _item_keys(job, rec=None) -> list:
    """The item keys a stills job (or one chunk) was built with, in build order; for an imported
    job without a readable job.json, the stills its verified output folder holds."""
    try:
        with zipfile.ZipFile(job["inputs_zip"]) as z:
            return [it["key"] for it in json.loads(z.read("job.json"))["items"]]
    except (OSError, KeyError, TypeError, ValueError, zipfile.BadZipFile):
        folder = rec.root / "stills" / job["job_id"] if rec is not None and job["imported"] else None
        if folder is None or not folder.is_dir():
            return []
        return sorted(p.stem for p in folder.iterdir() if p.suffix.lower() in film.STILL_EXTS)


def _still_file(folder: Path, key: str):
    """<key>.<png|jpg|jpeg|webp> in an imported stills folder, or None."""
    found = [folder / f"{key}{ext}" for ext in film.STILL_EXTS if (folder / f"{key}{ext}").is_file()]
    return found[0] if found else None


def _retouches(rec, target, key=None) -> list:
    """Recorded retouches (artifact still_retouch) of a target, oldest first, each with
    `undone` set when retouch-undo retired it."""
    undone = {e["detail"]["path"] for e in rec.data["events"]
              if e["stage"] == "retouch" and e["result"] == "undone"}
    return [{**a, "undone": a["path"] in undone} for a in rec.data["artifacts"]
            if a["kind"] == "still_retouch" and a["meta"].get("target") == target
            and (key is None or a["meta"].get("key") == key)]


def _retouch_view(a) -> dict:
    m = a["meta"]
    return {"path": a["path"], "sha256": a["sha256"], "n": m["n"], "reason": m["reason"],
            "source_path": m["source_path"], "source_sha256": m["source_sha256"],
            "source_job_id": m["source_job_id"], "regions": m["regions"],
            "method": m["method"]["name"]}


def _apply_retouches(rec, target, base: dict) -> dict:
    """A retouch supplies its key in place of its source still while the import it was made
    from (source_job_id) is still the key's current import; the newest live retouch of that
    chain wins (n+1 was made from n). `intact` is False when the retouched file is missing or no
    longer matches its recorded sha256 (_check_retouches stops film and reel on it)."""
    out = dict(base)
    for key, v in base.items():
        chain = [a for a in _retouches(rec, target, key)
                 if not a["undone"] and a["meta"]["source_job_id"] == v["job_id"]]
        if not chain:
            continue
        head = chain[-1]
        path = rec.root / head["path"]
        out[key] = {"job_id": v["job_id"], "path": path, "import_path": v["path"],
                    "retouch": _retouch_view(head),
                    "intact": path.is_file() and sha256_file(path) == head["sha256"]}
    return out


def _tampered(have: dict) -> str:
    """next_action text when a current retouch no longer matches its record, else ''."""
    bad = [v["retouch"]["path"] for v in have.values() if not v.get("intact", True)]
    return (f"Restore {', '.join(bad)} from git (a retouched still no longer matches its recorded "
            f"sha256), or retire it: {PROG} retouch-undo <key> --root <root> --target <target> "
            "--reason \"<why>\"") if bad else ""


def _check_retouches(rec, target, have: dict) -> None:
    bad = [k for k, v in have.items() if not v.get("intact", True)]
    if bad:
        paths = ", ".join(have[k]["retouch"]["path"] for k in bad)
        raise Stop(f"retouched still(s) {paths} (key(s) {', '.join(bad)}) are missing or no longer "
                   "match their recorded sha256; retouches are never edited by hand",
                   f"Restore them from git, or retire each: {PROG} retouch-undo <key> --root {rec.root} "
                   f"--target {target} --reason \"<why>\"")


def _stale_retouches(rec, target) -> list:
    """Live (not undone) retouches no longer used: a newer stills import (or the retirement of
    their source job) changed the key's current import."""
    base = _stills_by_key(rec, target, retouched=False)
    return [a for a in _retouches(rec, target) if not a["undone"]
            and (base.get(a["meta"]["key"]) or {}).get("job_id") != a["meta"]["source_job_id"]]


def _stills_by_key(rec, target, after=-1, retouched=True) -> dict:
    """Per-key replacement rule for stills: key -> {job_id, path}, each key's still taken from the
    most recently IMPORTED, non-retired stills job (a plain job or one chunk) for the target that
    provides it. A newer small job therefore replaces only the keys it holds; every other key keeps
    its earlier still. Superseded, closed and retired jobs never supply a key; a retired group or
    job is never used again. With retouched=True (the default) a current retouch of a key's
    import supplies that key instead (path = the retouched file; `retouch` holds its provenance,
    `import_path` the imported still)."""
    imports = {}
    for i, e in enumerate(rec.data["events"]):
        if e["stage"] == "import" and e["result"] == "accepted":
            imports[e["detail"]["job_id"]] = i
    jobs = [j for j in _jobs(rec) if j["kind"] == "stills" and j["target"] == target
            and j["imported"] and not j["retired"] and j["order"] > after]
    out = {}
    for j in sorted(jobs, key=lambda j: imports.get(j["job_id"], -1)):  # later import wins
        folder = rec.root / "stills" / j["job_id"]
        for key in _item_keys(j, rec):
            path = _still_file(folder, key)
            if path is not None:
                out[key] = {"job_id": j["job_id"], "path": path}
    return _apply_retouches(rec, target, out) if retouched else out


def _stills_expected(rec, target, after=-1) -> list:
    """Keys a consumer must have before it uses the stills of a target: those of every imported or
    live stills job, and of every chunk of a group that has an imported chunk (a closed or
    superseded chunk there leaves its keys to be supplied by a newer job). Dead groups, plain
    superseded/closed jobs and retired jobs add none."""
    jobs = [j for j in _jobs(rec) if j["kind"] == "stills" and j["target"] == target
            and not j["retired"] and j["order"] > after]
    used_groups = {j["chunk"]["group"] for j in jobs if j["chunk"] and j["imported"]}
    keys = []
    for j in jobs:
        if j["imported"] or not _ended(j) or (j["chunk"] and j["chunk"]["group"] in used_groups):
            keys += [k for k in _item_keys(j, rec) if k not in keys]
    return keys


def _stills_view(rec, target, after=-1):
    """(key -> {job_id, path}, missing keys) for a target under the per-key rule."""
    have = _stills_by_key(rec, target, after)
    return have, [k for k in _stills_expected(rec, target, after) if k not in have]


def _stills_sources(have: dict) -> dict:
    """job_id -> its keys, in the order the jobs first supply a key."""
    out = {}
    for key, v in have.items():
        out.setdefault(v["job_id"], []).append(key)
    return out


def _live_stills_keys(rec, target, after=-1) -> set:
    return {k for j in _jobs(rec) if j["kind"] == "stills" and j["target"] == target
            and not _ended(j) and not j["imported"] and j["order"] > after for k in _item_keys(j)}


def _last_event(rec, stage, result, target) -> int:
    """Index of the last stage/result event for target, or -1."""
    return max((i for i, e in enumerate(rec.data["events"]) if e["stage"] == stage
                and e["result"] == result and e["detail"].get("target") == target), default=-1)


def _reel_narration(rec, n, imported=True):
    """The reel's narration job built after its current script (R20)."""
    t = f"reel-{n}"
    return _latest_job(rec, "narration", t, imported, after=_last_event(rec, "reel", "scripted", t))


def _misfits(rec) -> set:
    return {e["detail"]["narration_job_id"] for e in rec.data["events"]
            if e["stage"] == "reel" and e["result"] == "narration_misfit"}


def _plan_event(rec, n):
    """(index, detail) of the current shots_planned event for reel n, or (-1, None)."""
    t = f"reel-{n}"
    planned = _last_event(rec, "reel", "shots_planned", t)
    if planned < 0 or planned < _last_event(rec, "reel", "scripted", t):
        return -1, None
    return planned, rec.data["events"][planned]["detail"]


def _planned_shots(rec, n):
    """shots.json, but only when planned from this script's measured narration (R20)."""
    planned, _ = _plan_event(rec, n)
    if planned < 0:
        return None, -1
    return _json(rec.root / "reels" / f"reel-{n}" / "shots.json"), planned


def _bound_plan(rec, n):
    """R27: the current shot plan, checked to be exactly what --plan-shots wrote and still bound
    to the narration it was planned from (the latest imported reel narration, not ended)."""
    t = f"reel-{n}"
    planned, detail = _plan_event(rec, n)
    if detail is None:
        raise Stop(f"{t} has no shot plan from its measured narration", next_action(rec.root))
    path = rec.root / "reels" / t / "shots.json"
    want = detail.get("shots_sha256")
    if want is None:  # plans before R27: the shot_list artifact recorded with the plan
        arts = [a for a in rec.data["artifacts"] if a["kind"] == "shot_list"
                and a["meta"].get("target") == t and a["meta"].get("narration_job_id")]
        want = arts[-1]["sha256"] if arts else None
    if not path.is_file() or sha256_file(path) != want:
        raise Stop(f"reels/{t}/shots.json is not the plan --plan-shots wrote; it is never edited by hand",
                   "Report this; restore it from git, never re-plan around it")
    narr_id = detail["narration_job_id"]
    job = _find(rec, narr_id)
    latest = _reel_narration(rec, n)
    if job is None or _ended(job) or not job["imported"] or latest is None or latest["job_id"] != narr_id:
        raise Stop(f"{t} shots were planned from narration {narr_id}, but the latest imported reel "
                   f"narration is {latest['job_id'] if latest else 'missing'}; clips and assembly stay "
                   "bound to the planned narration",
                   "Re-voicing a reel: supersede (never ran) or close (ran) every reel_clips batch of "
                   f"the plan, then {PROG} reel {n} --root {rec.root} --script <script>, new reel "
                   "narration, a fresh --plan-shots and new batches (references/reel-recipe.md)")
    return _json(path), planned, narr_id


def _clip_jobs(rec, n, after, imported=False) -> list:
    t = f"reel-{n}"
    return [j for j in _jobs(rec) if j["kind"] == "reel_clips" and j["target"] == t
            and not _ended(j) and j["order"] > after and (j["imported"] or not imported)]


def _covered(rec, n, after) -> dict:
    """shot id -> the active reel_clips job that holds it."""
    out = {}
    for j in _clip_jobs(rec, n, after):
        for sc in _json(j["inputs_zip"].parent / "job.json")["scenes"]:
            out[sc["id"]] = j["job_id"]
    return out


def _check_clip_batch(rec, n, spec):
    """A reel_clips batch names only planned shots not already held by another batch."""
    shots, planned, _ = _bound_plan(rec, n)
    ids = [sh.get("id") for sh in spec.get("shots") or []]
    known = {sh["id"] for sh in shots}
    unknown = [i for i in ids if i not in known]
    if unknown:
        raise Stop(f"shot id(s) {', '.join(map(str, unknown))} are not planned in reels/reel-{n}/shots.json",
                   "Use the ids from shots.json")
    taken = _covered(rec, n, planned)
    clash = [f"{i} ({taken[i]})" for i in ids if i in taken]
    if clash:
        raise Stop(f"shot(s) {', '.join(clash)} are already in another reel_clips batch",
                   "Batch only the uncovered shots: " + next_action(rec.root))
    if len(ids) > colab_jobs.MAX_CLIPS_PER_BATCH:
        raise Stop(f"{len(ids)} shots in one batch: one Wan job holds at most "
                   f"{colab_jobs.MAX_CLIPS_PER_BATCH} (2700 s wall at ~500 s per clip)",
                   f"Split the shots into batches of at most {colab_jobs.MAX_CLIPS_PER_BATCH}")


def _artifacts(rec, kind, **meta):
    return [a for a in rec.data["artifacts"] if a["kind"] == kind
            and all(a["meta"].get(k) == v for k, v in meta.items())]


def _film_target(n: int) -> str:
    return f"film-{n:02d}"


def _reel_scene(script: dict, n: int) -> dict:
    return {"scene_id": f"r{n}", "blocks": [{"anchor_id": None, "kind": "line", "text": line}
                                            for line in reel.spoken(script)]}


def _reel_script(rec, n: int):
    p = rec.root / "reels" / f"reel-{n}" / "script.json"
    return _json(p) if p.is_file() else None


def _story_preset(language: str) -> dict:
    profile = STORY_PROFILE[language]
    preset = _json(ROSTER)["profiles"][profile]["presets"]["story"]
    return {"profile": profile, "preset_key": preset["preset_key"],
            "description": preset["description"], "roster_sha256": sha256_file(ROSTER),
            **{k: preset[k] for k in colab_jobs.GENERATION_KEYS if k in preset}}


def _title_spent(ledger, rec) -> float:
    """Lifetime spend of this title, keyed by the export's edition_id (R26)."""
    return ledger.spent(rec.data["title_slug"], None, rec.data["source"].get("edition_id"))


def _remaining(ledger, rec, month) -> float:
    return min(budget.TITLE_CAP - _title_spent(ledger, rec),  # title cap: lifetime
               budget.MONTH_CAP - ledger.spent(None, month))


def _measured_track(rec, units, job, out: Path):
    """film.narration_track over the imported WAVs of a narration job (or every chunk of its
    group, in order), plus provenance of what was measured."""
    wav_dir = _one_dir(rec, job)
    rows, summary = _job_units(rec, job)
    room = None
    if summary and summary.get("expressive"):
        # an expressive title (cast.json with tone): each unit's pause is the one its job row
        # recorded at build (eav.expressive rule table), and pauses are room tone
        missing = [u["unit_key"] for u in units if "pause_rule" not in rows.get(u["unit_key"], {})]
        if missing:
            raise Stop(f"narration job {job['job_id']} is expressive but has no pause rule for "
                       f"unit(s) {', '.join(missing[:8])}", "Report as a bug")
        segs = _voices(rec, job)  # recorded segment seconds: each voice segment is levelled alone
        units = [dict(u, pause_after_ms=rows[u["unit_key"]]["pause_after_ms"],
                      segment_seconds=(segs.get(u["unit_key"]) or {}).get("segment_seconds"),
                      segment_gaps_ms=(segs.get(u["unit_key"]) or {}).get("segment_gaps_ms"))
                 for u in units]
        room = summary["expressive"]["room_tone"]
    tidied = {}
    timing = film.narration_track(units, wav_dir, out, room=room, tidied=tidied)
    provenance = {"method": "eav.film.narration_track", "measured_with": "ffprobe",
                  "narration_job_id": job["job_id"],
                  "wav_sha256": {u["unit_key"]: sha256_file(film.unit_wav(wav_dir, u["unit_key"]))
                                 for u in units},
                  "track_sha256": sha256_file(out)}
    if "of" in job:  # a chunk group
        provenance["narration_chunk_job_ids"] = _chunk_ids(job)
    keys = {u["unit_key"] for u in units}
    replaced = {k: {"job_id": d["job_id"], "path": d["path"], "sha256": d["sha256"],
                    "replaces_path": d["original_path"], "replaces_sha256": d["original_sha256"]}
                for k, d in _replacements(rec, job).items() if k in keys}
    if replaced:  # job narration --redo-units: these units come from their redone take
        provenance["replaced_units"] = replaced
    if summary:  # multi-voice (specs/cast.json): who voiced each unit, segment by segment
        provenance["cast"] = summary
        provenance["unit_voices"] = {
            u["unit_key"]: [{"voice": s["voice"], "role": s["role"], "speaker": s["speaker"]}
                            for s in rows[u["unit_key"]]["segments"]]
            if rows.get(u["unit_key"], {}).get("segments") else
            [{"voice": rows.get(u["unit_key"], {}).get("voice"), "role": "narrator", "speaker": None}]
            for u in units}
    if room:  # the expressive layer: what each voice was asked for, each pause and the room tone
        for u in units:
            row = rows[u["unit_key"]]
            segs = row.get("segments") or [dict(row, role="narrator")]
            for v, s in zip(provenance["unit_voices"][u["unit_key"]], segs):
                v.update({k: s[k] for k in ("mood", "emotion") if k in s},
                         description=s["description"])
        provenance["expressive"] = {
            "table_sha256": summary["expressive"]["table_sha256"],
            "tone": summary["expressive"]["tone"],
            "room_tone": {**room, "between_units_seed": "eav.expressive.gap_seed(unit_key)",
                          "between_segments_seed": "the unit row's room_tone.seed + gap index"},
            "tidy": {"method": "eav.narration_join.tidy", "floor_db": narration_join.TIDY_FLOOR_DB,
                     "keep_ms": narration_join.TIDY_KEEP_MS,
                     "max_inner_ms": narration_join.TIDY_MAX_INNER_MS,
                     "units": {k: v for k, v in tidied.items() if not k.startswith("_")}},
            "levelling": {"method": "eav.narration_join.level_gain_db",
                          "target_level_db": tidied.get("_target_level_db"),
                          "keep_db": narration_join.LEVEL_KEEP_DB, "max_db": narration_join.LEVEL_MAX_DB,
                          "max_cut_db": narration_join.LEVEL_MAX_CUT_DB,
                          "peak_ceiling_db": narration_join.PEAK_CEILING_DB},
            "unit_pauses": {u["unit_key"]: {"ms": rows[u["unit_key"]]["pause_after_ms"],
                                            **{k: v for k, v in rows[u["unit_key"]]["pause_rule"].items()
                                               if k != "ms"},
                                            **({"segment_gaps_ms": rows[u["unit_key"]]["segment_gaps_ms"]}
                                               if rows[u["unit_key"]].get("segment_gaps_ms") else {})}
                            for u in units}}
        provenance["expressive"]["unit_pauses"][units[-1]["unit_key"]]["applied"] = False  # track end
    return timing, provenance


def _print_suspects(suspects, where: str):
    print(f"{where}: {len(suspects)} narration unit(s) suspect_truncated (listen to each):")
    for s in suspects:
        where = (f" segment {s['segment']} ({s['voice']})" if "segment" in s
                 else f" ({s['voice']})" if s.get("voice") else "")
        print(f"  {s['unit_key']}{where}: {s['chars']} chars, {s['seconds']:.2f} s, "
              f"{s['chars_per_s']:.1f} chars/s ({'; '.join(s['reasons'])})")


def _accept_qc(args, units) -> set:
    """The unit keys the owner accepted after listening (--accept-qc k1,k2); each must be a unit."""
    keys = {k.strip() for k in (getattr(args, "accept_qc", None) or "").split(",") if k.strip()}
    unknown = sorted(keys - {u["unit_key"] for u in units})
    if unknown:
        raise Stop(f"--accept-qc names unit(s) that are not narration units here: {', '.join(unknown)}",
                   "Pass the unit_key values exactly as the suspect_truncated list prints them")
    return keys


def _truncation_gate(rec, groups, accepted: set, cmd: str) -> list:
    """Refuse to build from narration with a suspect_truncated unit the owner has not accepted.
    groups: [(narration job, every unit of that job)]; the median is per job."""
    suspects, holder = [], {}
    for job, units in groups:
        found = qc.narration_suspects(units, _one_dir(rec, job), _voices(rec, job))
        suspects += found
        for s_ in found:  # the job or chunk whose take it is: what --redo-units names
            holder[s_["unit_key"]] = next(
                (c["job_id"] for c in job["chunks"]
                 if (rec.root / "narration" / c["job_id"] / f"{s_['unit_key']}.wav").is_file()),
                job["job_id"])
    if suspects:
        _print_suspects(suspects, cmd)
    stale = sorted(accepted - {s["unit_key"] for s in suspects})
    if stale:  # an acceptance covers what the owner heard now, never a future regeneration
        raise Stop(f"--accept-qc names unit(s) that are not suspect_truncated now: {', '.join(stale)}",
                   "Pass only the unit_key values the current suspect_truncated list prints "
                   "(after listening to each)")
    # a multi-voice unit can have several suspect segments: the unit is accepted or redone once
    open_ = list(dict.fromkeys(s["unit_key"] for s in suspects if s["unit_key"] not in accepted))
    if open_:
        film_only = all(str(job["target"] or "").startswith("film-") for job, _ in groups)
        redo = ("voice just those units again: " + "; ".join(
            f"{PROG} job narration --root {rec.root} --rates <rates.json> --redo-units "
            f"{jid}:{','.join(k for k in open_ if holder[k] == jid)}"
            for jid in dict.fromkeys(holder[k] for k in open_))
            + " (import it; a take that passes replaces the unit)") if film_only else (
            "regenerate that narration (supersede/close the job and build a new one)")
        raise Stop(f"QC failure: suspect_truncated narration unit(s) {', '.join(open_)} (Parler cuts "
                   "output at ~30 s; text may be lost)",
                   "Listen to each. If it is complete, rerun with --accept-qc "
                   f"{','.join(open_)} (the owner's listening decision); otherwise {redo}", code=5)
    return suspects


# ---------------------------------------------------------------- quality score (eav.quality)
def _quality_job(rec, job_id):
    """The film narration job (or chunk group) `score` measures; a chunk id names its group."""
    job = _find(rec, job_id)
    if job is None:
        chunk = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
        if chunk is not None and chunk["chunk"]:
            job = _find(rec, chunk["chunk"]["group"])
    if job is None:
        raise Stop(f"unknown narration job {job_id}", f"{PROG} status --root {rec.root}")
    if job["kind"] != "narration" or job.get("redo") or not str(job["target"] or "").startswith("film-"):
        raise Stop(f"{job_id} is not a film narration job; the quality score measures a title's "
                   "film narration (a redo job's takes are scored with its source job)",
                   f"{PROG} status --root {rec.root}")
    if job["retired"] or not job["imported"]:
        raise Stop(f"{job['job_id']} is {'retired' if job['retired'] else 'not fully imported'}; "
                   "only the current, imported narration is scored" + _incomplete(rec, "narration", job["target"]),
                   next_action(rec.root))
    return job


def _expressive(rec, job) -> bool:
    """A narration job built with the expressive layer (cast.json with `tone`): the gated kind."""
    _, summary = _job_units(rec, job)
    return bool(summary and summary.get("expressive"))


def _takes_sha256(rec, job, keys, actual=False) -> dict:
    """unit_key -> sha256 of the take the mix uses now (redone takes included): as recorded at
    import (cheap: next/status), or of the files on disk (actual: the gates)."""
    wav_dir = _one_dir(rec, job)
    recorded = {a["path"]: a["sha256"] for a in rec.data["artifacts"] if a["kind"] == "narration"}
    out = {}
    for k in keys:
        try:
            p = film.unit_wav(wav_dir, k)
        except ValueError:
            out[k] = None
            continue
        out[k] = sha256_file(p) if actual else recorded.get(_rel(rec, p))
    return out


def _takes_digest(takes: dict) -> str:
    return hashlib.sha256(json.dumps(takes, sort_keys=True).encode()).hexdigest()


def _redo_history(rec, job):
    """(unit_key -> redo rounds made, unit_key -> pending redo job id) of a narration job or group:
    every imported redo of the unit (unit_replaced or unit_redo_suspect) and every pending redo
    job (built, not imported, not ended) naming it."""
    members = set(_chunk_ids(job))
    rounds, pending = {}, {}
    for e in rec.data["events"]:
        d = e["detail"]
        if e["stage"] == "narration" and e["result"] in ("unit_replaced", "unit_redo_suspect") \
                and d.get("source_job_id") in members:
            rounds[d["unit_key"]] = rounds.get(d["unit_key"], 0) + 1
    for j in _jobs(rec):
        if j["redo"] and j["redo"]["source_job_id"] in members and not j["imported"] and not _ended(j):
            for k in j["redo"]["unit_keys"]:
                rounds[k] = rounds.get(k, 0) + 1
                pending[k] = j["job_id"]
    return rounds, pending


def _holders(rec, job, keys) -> dict:
    """unit_key -> the job or chunk whose take it is (what --redo-units names)."""
    return {k: next((c["job_id"] for c in job["chunks"]
                     if (rec.root / "narration" / c["job_id"] / f"{k}.wav").is_file()), job["job_id"])
            for k in keys}


def _redo_specs(rec, job, result) -> list:
    """[(chunk id, [unit keys])]: one --redo-units per chunk holding redo lines."""
    keys = quality.redo_keys(result)
    holder = _holders(rec, job, keys)
    return [(c, [k for k in keys if holder[k] == c]) for c in dict.fromkeys(holder[k] for k in keys)]


def _redo_commands(rec, job, result) -> list:
    return [f"{PROG} job narration --root {rec.root} --rates <rates.json> --redo-units {c}:{','.join(ks)}"
            for c, ks in _redo_specs(rec, job, result)]


def _latest_quality(rec, job_id):
    """The latest quality/scored event detail of a narration job, or None."""
    return next((e["detail"] for e in reversed(rec.data["events"]) if e["stage"] == "quality"
                 and e["result"] == "scored" and e["detail"].get("job_id") == job_id), None)


def _quality_state(rec, job, actual=False):
    """None for a job that is not expressive (never gated); else {event, fresh, score, passed,
    accepted, result (the scored json with the redo history applied now), digest}."""
    if not _expressive(rec, job):
        return None
    rows, _ = _job_units(rec, job)
    digest = _takes_digest(_takes_sha256(rec, job, list(rows), actual))
    d = _latest_quality(rec, job["job_id"])
    st = {"event": d, "digest": digest, "fresh": bool(d) and d.get("takes_set_sha256") == digest,
          "score": d.get("score") if d else None, "result": None, "accepted": False}
    st["passed"] = st["fresh"] and quality.passed(st["score"])
    if st["fresh"]:
        try:
            st["result"] = quality.apply_redo_history(_json(rec.root / d["path"]), *_redo_history(rec, job))
        except (OSError, ValueError, KeyError):
            st["fresh"] = st["passed"] = False
        st["accepted"] = any(e["stage"] == "quality" and e["result"] == "accepted"
                             and e["detail"].get("job_id") == job["job_id"]
                             and e["detail"].get("takes_set_sha256") == digest
                             and e["detail"].get("score") == st["score"] for e in rec.data["events"])
    return st


def _score_job(rec, job) -> dict:
    """Score the current takes of a film narration job (or group), write quality/<job_id>.json and
    record quality/scored. Returns the result (with the redo history applied)."""
    rows, _ = _job_units(rec, job)
    if not rows:
        raise Stop(f"the job.json rows of {job['job_id']} cannot be read", "Report as a bug")
    expressive_ = _expressive(rec, job)
    wav_dir = _one_dir(rec, job)
    result = quality.score_narration(list(rows.values()), wav_dir, _voices(rec, job), expressive_)
    quality.apply_redo_history(result, *_redo_history(rec, job))
    takes = _takes_sha256(rec, job, list(rows), actual=True)
    replaced = _replacements(rec, job)
    result.update(job_id=job["job_id"], chunk_job_ids=_chunk_ids(job), target=job["target"],
                  takes_sha256=takes, takes_set_sha256=_takes_digest(takes),
                  replaced_units={k: d["job_id"] for k, d in replaced.items()})
    path = _write_json(rec.root / "quality" / f"{job['job_id']}.json", result)
    redo = [f for f in result["flagged"] if f["action"] == "redo"]
    rec.event("quality", "scored", {
        "job_id": job["job_id"], "score": result["score"], "categories": result["categories"],
        "quality_min": quality.QUALITY_MIN, "passed": quality.passed(result["score"]),
        "expressive": expressive_, "lines": result["lines"], "path": _rel(rec, path),
        "json_sha256": sha256_file(path), "takes_set_sha256": result["takes_set_sha256"],
        "redo_lines": len(redo), "listen_lines": len(result["flagged"]) - len(redo)})
    return result


def _score_line(result) -> str:
    s = result["score"]
    redo = [f for f in result["flagged"] if f["action"] == "redo"]
    return (f"quality {s:.1f}/100 over {result['lines']} lines ({result['minutes']:.1f} min, "
            + ("expressive mix" if result["expressive"] else "raw takes") + "): "
            + (f"≥{quality.QUALITY_MIN:g} ok" if quality.passed(s) else
               f"below {quality.QUALITY_MIN:g}: {len(redo)} line(s) to redo, "
               f"{len(result['flagged']) - len(redo)} to listen to"))


def _print_score(rec, job, result):
    print(f"{_used(job)} {job['target']}: {_score_line(result)}")
    print("  categories: " + ", ".join(f"{c} {v:g}/{quality.WEIGHTS[c]}" for c, v in result["categories"].items()))
    for action, what in (("redo", "voice again (a new take fixes it)"),
                         ("listen", "listen (the mix handles level/clipping/edges; capped redos)")):
        lines = [f for f in result["flagged"] if f["action"] == action]
        if not lines:
            continue
        print(f"  {action}: {len(lines)} line(s) to {what}:")
        for f in lines:
            extra = (f" [redo {f['pending_redo']} pending]" if f.get("pending_redo") else
                     f" [{f['reason']}]" if f.get("reason") else
                     f" [redone {f['redo_rounds']}x]" if f.get("redo_rounds") else "")
            print(f"    {f['unit_key']}" + (f" ({f['voice']})" if f.get("voice") else "")
                  + f": {f['chars']} chars; " + "; ".join(f"{x['category']}: {x['detail']}" for x in f["flags"])
                  + extra)
    print(f"  written: {rec.root / 'quality' / (job['job_id'] + '.json')}")


def _quality_next(rec, job, r, film_cmd=None):
    """next_action's quality step for a film narration job: None when nothing is due. Without
    film_cmd: a missing/stale score, or a low score with lines to redo; with film_cmd: a low score
    with only lines to listen to that the owner has not accepted (the film step then names
    --accept-score)."""
    try:
        st = _quality_state(rec, job)
    except (Stop, ValueError, OSError):
        return f"{PROG} score {job['job_id']} {r}" if film_cmd is None else None
    if st is None or st["passed"] or st["accepted"]:
        return None
    if film_cmd is None:
        if not st["fresh"]:
            return (f"{PROG} score {job['job_id']} {r} (the narration quality score, gate "
                    f"≥ {quality.QUALITY_MIN:g}, of the current takes; film, bundle-audio and preview "
                    "refuse an expressive title without it)")
        cmds = _redo_commands(rec, job, st["result"])
        if cmds:
            return (f"Quality {st['score']:.1f}/100 is below {quality.QUALITY_MIN:g}: voice the flagged "
                    f"lines again: {'; '.join(cmds)} (or {PROG} score {job['job_id']} {r} --rates "
                    "<rates.json> --redo builds them); run and import them, then score again")
        return None
    n = len(st["result"]["flagged"])
    return (f"Quality {st['score']:.1f}/100 is below {quality.QUALITY_MIN:g} and none of its {n} flagged "
            f"line(s) is left to voice again (quality/{job['job_id']}.json). The owner listens to them; "
            f"to go ahead on that listen: {film_cmd} --accept-score {st['score']:.1f}")


def _quality_gate(rec, job, args, cmd) -> dict:
    """Refuse film/bundle-audio/preview of an expressive title whose narration has no current
    score of at least QUALITY_MIN, unless the owner names the exact current score with
    --accept-score (recorded). Titles without the expressive layer are never gated (None)."""
    given = getattr(args, "accept_score", None)
    st = _quality_state(rec, job, actual=True)
    if st is None:
        return None
    r = f"--root {rec.root}"
    if not st["fresh"]:
        raise Stop(f"{cmd}: narration {_used(job)} has "
                   + ("no quality score" if not st["event"] else
                      f"a quality score ({st['score']:.1f}) of other takes than the current ones")
                   + f" (gate ≥ {quality.QUALITY_MIN:g} for an expressive title)",
                   f"{PROG} score {job['job_id']} {r} --rates <rates.json> --redo")
    if st["passed"]:
        if given is not None:
            raise Stop(f"--accept-score {given}: the current score {st['score']:.1f} already passes "
                       f"{quality.QUALITY_MIN:g}", "Drop --accept-score and rerun")
        return {"score": st["score"], "takes_set_sha256": st["digest"], "accepted": False}
    if given is None or round(float(given), 1) != round(float(st["score"]), 1):
        redo = _redo_commands(rec, job, st["result"])
        raise Stop(f"QC failure: {cmd}: narration quality {st['score']:.1f}/100 is below "
                   f"{quality.QUALITY_MIN:g}" + (f" (--accept-score {given} is not the current score)"
                                                 if given is not None else "")
                   + f"; {len(redo)} chunk(s) with lines to redo (quality/{job['job_id']}.json)",
                   f"{PROG} score {job['job_id']} {r} --rates <rates.json> --redo"
                   + ("" if redo else f" (nothing left to redo: the owner listens to the flagged lines "
                      f"and may pass --accept-score {st['score']:.1f})"), code=5)
    rec.event("quality", "accepted", {"job_id": job["job_id"], "score": st["score"],
                                      "takes_set_sha256": st["digest"], "command": cmd,
                                      "by": "owner (--accept-score)"})
    print(f"{cmd}: quality {st['score']:.1f}/100 below {quality.QUALITY_MIN:g} accepted by the owner "
          "(--accept-score, recorded).")
    return {"score": st["score"], "takes_set_sha256": st["digest"], "accepted": True}


def cmd_score(args):
    rec = _record(args.root)
    job = _quality_job(rec, args.job_id)
    result = _score_job(rec, job)
    _print_score(rec, job, result)
    if not args.redo:
        return
    if quality.passed(result["score"]):
        print(f"--redo: nothing to build, the score passes {quality.QUALITY_MIN:g}.")
        return
    specs = _redo_specs(rec, job, result)
    if not specs:
        print("--redo: no line is left to voice again (each is pending, capped at "
              f"{quality.MAX_REDO_ROUNDS} rounds, or a listen line); the owner listens.")
        return
    if not args.rates:
        raise Stop("--redo builds narration jobs: pass --rates <rates.json> (the measured rates)",
                   f"{PROG} score {job['job_id']} --root {rec.root} --rates <rates.json> --redo")
    for chunk, keys in specs:
        _redo_units(rec, argparse.Namespace(
            kind="narration", replace_chunk=None, spec=None, job_id=None, clause=None, reel=None,
            redo_units=f"{chunk}:{','.join(keys)}", rates=args.rates, ledger=args.ledger))


# ---------------------------------------------------------------- film score (eav.film_quality)
FILM_FIX_TEXT = {"regenerate_still": "regenerate the still (a stills job with that key and a new prompt)",
                 "retime": "retime (narration pauses / subtitle cues; rerun film)",
                 "remix": "remix (rebalance the score bed; rerun film)",
                 "rerender": "rerender (rerun film)",
                 "listen": "the owner looks or listens (advisory)"}


def _film_id(value) -> str:
    """film-NN from a film id: 1, 01 or film-01."""
    m_ = re.fullmatch(r"(?:film-)?0*(\d{1,3})", str(value).strip())
    if not m_ or int(m_.group(1)) < 1:
        raise Stop(f"{value!r} is not a film id (1, 01 or film-01)", f"{PROG} film-score film-01 --root <dir>")
    return _film_target(int(m_.group(1)))


def _latest_film_art(rec, t):
    arts = _artifacts(rec, "film", target=t)
    return arts[-1] if arts else None


def _latest_film_score(rec, t):
    """The latest quality/film_scored event detail of a film target, or None."""
    return next((e["detail"] for e in reversed(rec.data["events"]) if e["stage"] == "quality"
                 and e["result"] == "film_scored" and e["detail"].get("target") == t), None)


def _film_score_state(rec, art, actual=False) -> dict:
    """{event, sha256, fresh, score, passed, accepted} of a film artifact's latest film score: fresh
    when it scored this mp4 (the file's own sha256 with actual, else the recorded one)."""
    t = art["meta"]["target"]
    sha = sha256_file(rec.root / art["path"]) if actual else art["sha256"]
    d = _latest_film_score(rec, t)
    fresh = bool(d) and d.get("film_sha256") == sha
    score = d.get("score") if d else None
    return {"event": d, "sha256": sha, "fresh": fresh, "score": score,
            "passed": fresh and film_quality.passed(score),
            "accepted": fresh and any(e["stage"] == "quality" and e["result"] == "film_accepted"
                                      and e["detail"].get("target") == t
                                      and e["detail"].get("film_sha256") == sha
                                      and e["detail"].get("score") == score for e in rec.data["events"])}


def _score_film_art(rec, art) -> dict:
    """Score an assembled film (its mp4, timing, subtitles, mix and the exact stills it used), write
    quality/<film-NN>.json and record quality/film_scored. Returns the result."""
    t = art["meta"]["target"]
    films = _plan(rec)["plan"]["films"]
    n = int(t.split("-", 1)[1])
    if not 1 <= n <= len(films):
        raise Stop(f"{t} is not in the plan", f"{PROG} status --root {rec.root}")
    mp4 = rec.root / art["path"]
    folder = mp4.parent
    if not mp4.is_file() or not (folder / "timing.json").is_file():
        raise Stop(f"{t}: {art['path']} or its timing.json is missing", f"{PROG} status --root {rec.root}")
    sha = sha256_file(mp4)
    opt = lambda p: p if p.is_file() else None  # noqa: E731 (a missing one is unmeasured, never full points)
    result = film_quality.score_film(
        mp4, folder / "timing.json", films[n - 1]["scenes"],
        film_quality.stills_map(rec.root, art["meta"]["stills_by_key"]),
        mix_wav=opt(folder / "mix.wav"), narration_wav=opt(folder / "narration.wav"),
        srt=opt(folder / f"{t}.srt"), size=tuple(art["meta"].get("size") or (1920, 1080)))
    result.update(target=t, film_path=art["path"], film_sha256=sha)
    path = _write_json(rec.root / "quality" / f"{t}.json", result)
    fixes = {}
    for f in result["findings"]:
        k = f["fix"].split(":", 1)[0]
        fixes[k] = fixes.get(k, 0) + 1
    rec.event("quality", "film_scored", {
        "target": t, "score": result["score"], "categories": result["categories"],
        "film_quality_min": film_quality.FILM_QUALITY_MIN, "passed": film_quality.passed(result["score"]),
        "film_sha256": sha, "path": _rel(rec, path), "json_sha256": sha256_file(path),
        "findings_by_fix": fixes, "unmeasured": len(result["unmeasured"])})
    return result


def _film_fix_summary(result) -> str:
    """'regenerate stills a, b; 2 remix; ...' of a film score's non-advisory findings."""
    keys, counts = [], {}
    for f in result["findings"]:
        kind, _, key = f["fix"].partition(":")
        if kind == "regenerate_still" and key and key not in keys:
            keys.append(key)
        elif kind not in ("regenerate_still", "listen"):
            counts[kind] = counts.get(kind, 0) + 1
    parts = ([f"regenerate still(s) {', '.join(keys)} (a stills job with those keys)"] if keys else [])
    parts += [f"{v} {k} finding(s)" for k, v in counts.items()]
    return "; ".join(parts) or "only advisory (listen) findings"


def _print_film_score(rec, result):
    s, t = result["score"], result["target"]
    print(f"{t} film quality {s:.1f}/100 ("
          + (f"≥{film_quality.FILM_QUALITY_MIN:g} ok" if film_quality.passed(s)
             else f"below {film_quality.FILM_QUALITY_MIN:g}") + f"; {result['elapsed_s']:.0f} s)")
    print("  categories: " + ", ".join(f"{c} {v:g}/{film_quality.WEIGHTS[c]}"
                                       for c, v in result["categories"].items()))
    groups = {}
    for f in result["findings"]:
        groups.setdefault(f["fix"].split(":", 1)[0], []).append(f)
    for kind in ("regenerate_still", "retime", "remix", "rerender", "listen"):
        found = groups.get(kind)
        if not found:
            continue
        print(f"  {kind}: {len(found)} finding(s): {FILM_FIX_TEXT[kind]}:")
        for f in found:
            at = f"{f['at_s']:.1f} s " if f["at_s"] is not None else ""
            key = f" [{f['fix'].split(':', 1)[1]}]" if ":" in f["fix"] else ""
            print(f"    {at}{f['category']}: {f['detail']}{key}")
    print(f"  written: {rec.root / 'quality' / (t + '.json')}")


def _film_score_next(rec, t, r, low_only=False):
    """next_action's film-score step for an assembled film: None when nothing is due. low_only:
    only a current score below the gate that the owner has not accepted (its fixes)."""
    art = _latest_film_art(rec, t)
    if art is None:
        return None
    st = _film_score_state(rec, art)
    if not st["fresh"]:
        if low_only:
            return None
        return (f"{PROG} film-score {t} {r} (the film quality score, gate ≥ "
                f"{film_quality.FILM_QUALITY_MIN:g}, of {art['path']}; qc and social refuse a film without it)")
    if st["passed"] or st["accepted"]:
        return None
    try:
        fixes = _film_fix_summary(_json(rec.root / st["event"]["path"]))
    except (OSError, ValueError, KeyError):
        fixes = "see the findings"
    return (f"Film quality {st['score']:.1f}/100 of {t} is below {film_quality.FILM_QUALITY_MIN:g} "
            f"(quality/{t}.json): {fixes}; then rerun film (it scores the new cut). Only after the "
            f"owner's review of the findings: {PROG} qc {r} --accept-film-score {st['score']:.1f}")


def _film_score_gate(rec, args, cmd) -> dict:
    """Refuse qc/social while the latest film of a target has no film score of its current mp4
    (sha256) of at least FILM_QUALITY_MIN, unless the owner names that exact score with
    --accept-film-score (recorded as quality/film_accepted). Returns target -> {score,
    film_sha256, accepted}."""
    given = [round(float(g), 1) for g in (getattr(args, "accept_film_score", None) or [])]
    r = f"--root {rec.root}"
    latest = {}
    for a in rec.data["artifacts"]:
        if a["kind"] == "film":
            latest[a["meta"]["target"]] = a
    out, accept, used = {}, [], set()
    for t, art in sorted(latest.items()):
        st = _film_score_state(rec, art, actual=True)
        if not st["fresh"]:
            raise Stop(f"{cmd}: {t} has " + ("no film quality score" if not st["event"] else
                                             f"a film quality score ({st['score']:.1f}) of another cut "
                                             f"than {art['path']} now (sha256 differs)")
                       + f" (gate ≥ {film_quality.FILM_QUALITY_MIN:g})", f"{PROG} film-score {t} {r}")
        if st["passed"]:
            out[t] = {"score": st["score"], "film_sha256": st["sha256"], "accepted": False}
            continue
        if round(float(st["score"]), 1) not in given:
            raise Stop(f"QC failure: {cmd}: {t} film quality {st['score']:.1f}/100 is below "
                       f"{film_quality.FILM_QUALITY_MIN:g}"
                       + (f" (--accept-film-score {', '.join(f'{g:g}' for g in given)} is not its current "
                          "score)" if given else "") + f" (quality/{t}.json)",
                       _film_score_next(rec, t, r) or f"{PROG} film-score {t} {r}", code=5)
        used.add(round(float(st["score"]), 1))
        accept.append((t, st))
    unused = [g for g in given if g not in used]
    if unused:
        raise Stop(f"--accept-film-score {', '.join(f'{g:g}' for g in unused)}: no film below the gate "
                   "has that current score", "Drop it (or name the exact current score) and rerun")
    for t, st in accept:
        rec.event("quality", "film_accepted", {"target": t, "score": st["score"],
                                               "film_sha256": st["sha256"], "command": cmd,
                                               "by": "owner (--accept-film-score)"})
        print(f"{cmd}: {t} film quality {st['score']:.1f}/100 below {film_quality.FILM_QUALITY_MIN:g} "
              "accepted by the owner (--accept-film-score, recorded).")
        out[t] = {"score": st["score"], "film_sha256": st["sha256"], "accepted": True}
    return out


def cmd_film_score(args):
    rec = _record(args.root)
    t = _film_id(args.film_id)
    art = _latest_film_art(rec, t)
    if art is None:
        raise Stop(f"{t} is not assembled yet", next_action(rec.root))
    _print_film_score(rec, _score_film_art(rec, art))


def _import_quality(rec, job):
    """After a film narration import (or a redo's): when its whole job is imported and expressive,
    score it (advisory: the import stands) and print the score line."""
    try:
        if job["redo"]:
            src = next((j for j in _jobs(rec) if j["job_id"] == job["redo"]["source_job_id"]), None)
            logical = _source_logical(rec, src) if src else None
        else:
            logical = _source_logical(rec, job)
        if logical is None or not logical["imported"] or logical["retired"] \
                or not str(logical["target"] or "").startswith("film-") or not _expressive(rec, logical):
            return
        result = _score_job(rec, logical)
    except (Stop, OSError, KeyError, ValueError, subprocess.CalledProcessError) as e:
        print(f"Quality score not run ({e}); {PROG} score <job_id> --root {rec.root} runs it.")
        return
    print(f"Score (advisory; the import stands; film, bundle-audio and preview need ≥ "
          f"{quality.QUALITY_MIN:g}): {_used(logical)} {_score_line(result)}"
          f" (quality/{logical['job_id']}.json; {PROG} score {logical['job_id']} --root {rec.root} lists the lines)")


def _status_quality(rec):
    for g in _logical(rec):
        if g["kind"] != "narration" or g.get("redo") or g["retired"] or not g["imported"] \
                or not str(g["target"] or "").startswith("film-"):
            continue
        d = _latest_quality(rec, g["job_id"])
        try:
            st = _quality_state(rec, g)
        except (Stop, ValueError, OSError):
            st = None
        if st is None and d is None:
            continue
        head = f"  quality {g['job_id']} {g['target']}: "
        if st is None:  # not expressive: never gated
            print(head + f"{d['score']:.1f}/100 (not gated: no expressive layer)")
        elif not st["fresh"]:
            print(head + ("not scored yet" if d is None else f"{d['score']:.1f}/100 is STALE (the takes "
                          "changed since)") + f": {PROG} score {g['job_id']} --root {rec.root}")
        elif st["passed"]:
            print(head + f"{st['score']:.1f}/100 (≥{quality.QUALITY_MIN:g} ok)")
        else:
            n = len(quality.redo_keys(st["result"]))
            print(head + f"{st['score']:.1f}/100 below {quality.QUALITY_MIN:g}: {n} line(s) to redo"
                  + (" (accepted by the owner)" if st["accepted"] else ""))


def _used(job) -> str:
    """How a consumer names the job it used: the id, plus its chunks for a group."""
    return job["job_id"] + (f" (chunks {', '.join(_chunk_ids(job))})" if "of" in job else "")


def _incomplete(rec, kind, target) -> str:
    """' (<group>: k of n chunks imported)' for a live chunk group not fully imported, else ''."""
    found = [g for g in _logical(rec) if g["kind"] == kind and g["target"] == target and "of" in g
             and not g["superseded"] and not g["imported"] and not g["retired"]]
    if not found:
        return ""
    g = found[-1]
    return (f" ({g['job_id']}: {sum(c['imported'] for c in g['chunks'])} of {g['of']} chunks "
            "imported; incomplete)")


def _ff(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", *map(str, args)], check=True)


# ---------------------------------------------------------------- next action
def _wan_action(rec, job) -> str:
    """The wan22 batch notebook's own flags and the owner-written authority file (R22)."""
    job_json = job["inputs_zip"].parent / "job.json"
    wall = _json(job_json)["wall_seconds"]
    return (f"Owner runs the Wan 2.2 batch notebook {job['notebook']} in Colab (L4). It has no RUN flag; "
            "set each flag to True in its cell only after the previous step succeeded: RUN_BATCH "
            f"(prepare the bound software); upload {job['inputs_zip']} with Colab Files as "
            "/content/wan22-batch-inputs.zip, then VERIFY_INPUTS; the OWNER (Claude never writes or "
            "edits this file) writes and signs /content/wan22-batch-authority.json for this exact job: "
            '{"schema": "earnalism.wan22-batch-authority.v1", "owner_authorized": true, '
            f'"job_sha256": "{sha256_file(job_json)}", "evidence_ref": "<the owner\'s own approval '
            'record>", "observed_units_per_hour": <the rate Colab shows for this allocation>, '
            '"approved_compute_units": <at most 5 and at least 2 x that rate x '
            f'{wall} / 3600>, "free_runtime_confirmed": false, "allocation_started_at": <unix time this '
            f"allocation started>}}; then BEGIN_ALLOCATION (binds the {wall} s wall, within the Wan "
            "contract's 2700 s, and arms the runtime unassign guard), SETUP_BATCH, GENERATE_BATCH "
            "(RESUME_UNATTEMPTED stays False), EXPORT_AND_DOWNLOAD; then: "
            f"{PROG} import {job['job_id']} --root {rec.root} --from <downloaded export archive.zip> "
            "--archive-sha256 <archive_sha256 from the printed export-receipt.json> --units <CU shown in "
            "Colab>; then LOCAL_IMPORT_VERIFIED and DISCONNECT_RUNTIME. If it ran but cannot be "
            f"imported: {PROG} close {job['job_id']} --root {rec.root} --units <CU shown in Colab> "
            '--reason "<what happened>"')


def _on_modal(rec, job_id) -> bool:
    pinned = rec.data.get("ledger")
    if not pinned or Path(pinned).is_absolute():
        return False
    return budget.Ledger((rec.root / pinned).resolve()).is_modal_job(job_id)


def _colab_action(rec, job) -> str:
    if job["kind"] == "reel_clips":
        return _wan_action(rec, job)
    if _on_modal(rec, job["job_id"]):  # moved to Modal: Modal dollar caps for the Modal portion
        jid = job["job_id"]
        return (f"Job {jid} runs on Modal (the rest of its CU reservation is released). Once its "
                f"request is done: {PROG} modal-fetch {jid} --root {rec.root}, then {PROG} import "
                f"{jid} --root {rec.root} --from <the fetched folder> (add --units <CU> only for "
                f"Colab work after the move). If it failed or stopped short, request it again to "
                f"resume from the Modal volume: {PROG} modal-request {jid} --root {rec.root} "
                f"--colab-units <CU Colab showed for this job in total> (commit and push the "
                f"request; `modal-run` itself only works where Modal is reachable, as in the "
                f"workflow); if a run died with a pending row: {PROG} modal-settle {jid} --root "
                f"{rec.root} --usd <billed>. If it can never be imported: {PROG} close {jid} --root "
                f"{rec.root} --reason \"<what happened>\" (--units only for Colab work after the move)")
    drive = _json(job["manifest"]).get("drive_dir", colab_jobs.DRIVE_ROOT)
    c = job.get("chunk")
    part = (f" (chunk {c['index']} of {c['of']} of group {c['group']}; each chunk is its own job, "
            "run and imported on its own)" if c else "")
    return (f"Run the {job['kind']} notebook{part} in Colab: copy {job['inputs_zip']} to Drive {drive}/, "
            f"open {job['notebook']}, set RUN = True in the first cell, Run all; download that Drive "
            f"folder, then: {PROG} import {job['job_id']} --root {rec.root} --from <downloaded folder> "
            f"--units <CU shown in Colab>. If it ran but cannot be imported (crash, hard stop, lost "
            f"download): {PROG} close {job['job_id']} --root {rec.root} --units <CU shown in Colab> "
            '--reason "<what happened>"')


def next_action(root) -> str:
    root = Path(root)
    if not (root / "record.json").is_file():
        return f"{PROG} init <source.json> --root {root} --slug <maison-edition-slug>"
    rec = Record.load(root)
    if not (root / "plan.json").is_file():
        return f"{PROG} plan --root {root}"
    jobs = _jobs(rec)
    unfinished = [j for j in jobs if j["unfinished"]]
    if unfinished:
        j = unfinished[0]
        return (f"Finish the interrupted supersede/close of {j['job_id']}: rerun the same "
                f"{PROG} supersede|close {j['job_id']} --root {root} command"
                + (" (supersede of a chunk: with --group)" if j["chunk"] else ""))
    for g in _logical(rec):  # a closed chunk is rebuilt on its own; the rest of the group is kept
        # superseded or retired: the group was given up (or replaced) and is never rebuilt
        if "of" in g and g["closed"] and not g["superseded"] and not g["retired"]:
            i, c = next((i, c) for i, c in sorted(g["missing"].items()) if c["closed"])
            if g["kind"] == "stills":  # per-key rule: newer stills jobs may already hold its keys
                have = set(_stills_by_key(rec, g["target"])) | _live_stills_keys(rec, g["target"])
                if all(k in have for m in g["missing"].values() for k in _item_keys(m, rec)):
                    continue
            return (f"Chunk {i} of {g['of']} of group {g['job_id']} ({c['job_id']}) ran but was closed; "
                    f"rebuild only that chunk's items: {PROG} job {g['kind']} --root {root} --rates "
                    f"<rates.json> --replace-chunk {c['job_id']} (the group's other chunks are kept). "
                    + ("Or build a new stills job (job stills --spec) holding those keys with new "
                       "prompts: the film uses, per key, the most recently imported still. "
                       if g["kind"] == "stills" else "")
                    + f"To give the whole group up instead: {PROG} supersede {c['job_id']} --root {root} "
                    "--group --reason \"<why>\"")
    pending = [j for j in jobs if not j["imported"] and not _ended(j)]
    if pending:
        return _colab_action(rec, pending[0])
    r = f"--root {root}"
    plan = _plan(rec)
    for i in range(1, len(plan["plan"]["films"]) + 1):
        t = _film_target(i)
        narr = _latest_job(rec, "narration", t)
        if not narr:
            return (f"{PROG} job narration {r} --film {i} --rates <rates.json with measured "
                    f"s_per_step, units_per_hour, steps, decode_s, export_s>")
        q = _quality_next(rec, narr, r)  # expressive titles: score -> redo -> score (gate >= 80)
        if q:
            return q
        have, missing = _stills_view(rec, t)
        if _tampered(have):
            return _tampered(have)
        if have and missing:
            return (f"{t} has no imported still for key(s) {', '.join(missing)}: write prompts for "
                    f"exactly those keys (references/film-recipe.md) into a stills spec, then: {PROG} "
                    f"job stills {r} --film {i} --rates <rates.json> --spec <that spec> (the film uses, "
                    "per key, the most recently imported still)")
        if not have:
            return (f"Write the world bible and one FLUX prompt per keyframe (keys <scene_id>-<k>, "
                    f"references/film-recipe.md) into stills.json, then: {PROG} job stills {r} "
                    f"--film {i} --rates <rates.json> --spec stills.json")
        film_cmd = (f"{PROG} film {r} --film {i} --logo <approved logo lockup> --end-card <approved END> "
                    f"--score <score bed from earnalism-audiobook-score> --score-route vcsl")
        q = _quality_next(rec, narr, r, film_cmd)
        if q:
            return q
        if not _current_films(rec, t):
            return film_cmd + " (or --cues-job <imported ACE-Step music job_id>)"
        q = _film_score_next(rec, t, r, low_only=True)  # a scored film below 80: its fixes first
        if q:
            return q
    n = 1
    while True:
        script = _reel_script(rec, n)
        if script is None:
            if n == 1:
                return (f"Write reel 1 (hook, lines, loop_close; references/reel-recipe.md) into "
                        f"reel-1.json, then: {PROG} reel 1 {r} --script reel-1.json")
            break
        t = f"reel-{n}"
        folder = root / "reels" / t
        narr = _reel_narration(rec, n)
        if narr is None:
            return (f"Owner approves the reel {n} script ({folder / 'script.json'}); then: {PROG} job "
                    f"narration {r} --reel {n} --rates <rates.json>")
        if narr["job_id"] in _misfits(rec):
            return (f"The measured reel {n} narration does not fit {script['length']} s +- "
                    f"{reel.FIT_TOLERANCE_S:g} s: rewrite the script's words (references/reel-recipe.md), "
                    f"then: {PROG} reel {n} {r} --script <new script.json>, and build new reel narration")
        shots, planned = _planned_shots(rec, n)
        if shots is None:
            return f"{PROG} reel {n} {r} --plan-shots"
        have, missing = _stills_view(rec, t, after=planned)
        if _tampered(have):
            return _tampered(have)
        missing += [sh["id"] for sh in shots if sh["id"] not in have and sh["id"] not in missing]
        if not have:
            return (f"Write one keyframe prompt per shot of {folder / 'shots.json'} into stills.json "
                    f"(key = the shot id, e.g. shot-01; references/reel-recipe.md), then: {PROG} job "
                    f"stills {r} --reel {n} --rates <rates.json> --spec stills.json")
        if missing:
            return (f"{t} has no imported still for shot key(s) {', '.join(missing)}: write prompts "
                    f"for exactly those keys into a stills spec, then: {PROG} job stills {r} --reel {n} "
                    "--rates <rates.json> --spec <that spec> (per key, the most recently imported "
                    "still is used)")
        covered = _covered(rec, n, planned)
        todo = [sh["id"] for sh in shots if sh["id"] not in covered]
        if todo:
            batch = todo[:colab_jobs.MAX_CLIPS_PER_BATCH]
            dirs = list(dict.fromkeys(str(v["path"].parent) for v in have.values()))
            names = [v["path"].name for v in have.values()]
            clash = (any(sum((Path(d) / nm).is_file() for d in dirs) > 1 for nm in names)
                     or any("retouch" in v for v in have.values()))
            # a retouched file is <key>-<n>.png: the map names it by the key's own image name
            art = ({f"{k}{v['import_path'].suffix}" if "retouch" in v else v["path"].name:
                    str(v["path"]) for k, v in have.items()} if clash else
                   dirs if len(dirs) > 1 else dirs[0])
            return (f"Write clips.json per references/reel-recipe.md (Clips spec): art_dir = "
                    + (json.dumps(art, ensure_ascii=False) + (
                        " (image name -> the still the per-key rule uses: a newer stills job or a "
                        "retouch replaced some keys)" if clash else " (the stills' folders; each shot's image "
                        "is taken from the one that holds it)")
                       if not isinstance(art, str) else art) + ", "
                    f"prior_attempt_evidence = the retained Wan "
                    f"l4-balanced-v2 provenance (prior run ids, observed s/step, completed clips), "
                    f"shots = one {{id, image, seed, prompt}} for each of the next shots "
                    f"{', '.join(batch)} ({len(todo)} of {len(shots)} still need clips; at most "
                    f"{colab_jobs.MAX_CLIPS_PER_BATCH} per batch, one Wan job each), then: {PROG} job "
                    f"reel_clips {r} --reel {n} --rates <rates.json> --spec clips.json")
        if not _artifacts(rec, "reel", target=t):
            return f"{PROG} reel {n} {r} --score <reel score bed> --score-route vcsl|ace-step:<job_id>"
        n += 1
    last_media = max((i for i, e in enumerate(rec.data["events"])
                      if e["stage"] in ("film", "reel") and e["result"] == "assembled"), default=-1)
    qcs = [(i, e) for i, e in enumerate(rec.data["events"]) if e["stage"] == "qc"]
    for i in range(1, len(plan["plan"]["films"]) + 1):  # qc and social refuse an unscored film
        q = _film_score_next(rec, _film_target(i), r)
        if q:
            return q
    if not qcs or qcs[-1][0] < last_media:
        return f"{PROG} qc {r}"
    if qcs[-1][1]["result"] != "pass":
        return ("Fix only the failing items in qc/report.json (regenerate failing shots/stills or "
                f"re-mix), re-assemble, then: {PROG} qc {r}")
    if not _artifacts(rec, "evidence_draft"):
        return ("Owner reviews the first package (opening, every join, climax, full ending); that review "
                f"is the listening assessment. Then for Maison audio: {PROG} bundle-audio {r} --out "
                f"{root / 'maison' / 'bundle'} --score-dir <one score bed per chapter> --score-route "
                f"vcsl|ace-step:<music job_id>. Maison video stays held (Stream cost not approved). "
                "Social posting only to destinations the owner names (references/publishing.md).")
    return (f"Owner completes (territories, term_per_territory for every territory, text_source_licence, "
            f"cover_provenance) and approves {root / 'maison' / EVIDENCE_DRAFT}, saves it under docs/evidence/, "
            "then on the server: python manage.py attach_audiovisual_audio stage <slug> --publisher "
            "<public_id> --bundle <bundle dir> --evidence docs/evidence/<file>.json (references/publishing.md)")


# ---------------------------------------------------------------- commands
def _validate_export(src_path: Path) -> dict:
    """The checks init makes on a Maison export (rebase-source makes the same ones)."""
    try:
        src = _json(src_path)
    except (OSError, ValueError) as e:
        raise Stop(f"no cleared source: cannot read {src_path}: {e}",
                   "Export it on the server: python manage.py export_audiovisual_source <slug> --out <path>")
    units = src.get("units") or []
    if src.get("language") not in STORY_PROFILE or not units or not SHA.fullmatch(
            str(src.get("content_sha256", ""))) or not src.get("revision_id") or any(
            not (p.get("text") or "").strip() for u in units for p in u.get("paragraphs") or [{}]):
        raise Stop("no cleared source: the export lacks language en/bn, units, paragraph text, "
                   "revision_id or content_sha256",
                   "Import and clear the edition with `earnalism-book-production`, then re-export it")
    if not isinstance(src.get("edition_id"), str) or not src["edition_id"].strip():
        raise Stop("no cleared source: the export has no edition_id (the allowance is keyed by it)",
                   "Re-export it on the server: python manage.py export_audiovisual_source <slug> --out <path>")
    if src.get("public_domain_evidence") is not True:
        raise Stop("the revision carries no passing public-domain publication clearance; "
                   "non-public-domain titles are out of scope for this skill",
                   "Hold the title. Clear the Reader edition first (`earnalism-book-production`)")
    return src


def cmd_init(args):
    src_path = Path(args.source)
    src = _validate_export(src_path)
    units = src["units"]
    slug = args.slug or src_path.stem
    if not SLUG.fullmatch(slug):
        raise Stop(f"slug {slug!r} is not a Maison edition slug", "Pass --slug <maison-edition-slug>")
    root = Path(args.root)
    if (root / "record.json").exists():
        raise Stop(f"{root} already holds a production record", f"{PROG} status --root {root}")
    ledger = _requested_ledger(args) or (root.parent / "allowance-ledger.json").resolve()
    here = Path(os.path.relpath(root.resolve(), ledger.parent)).as_posix()
    others = sorted(budget.Ledger(ledger).roots(src["edition_id"]) - {here})
    if others:  # R26: a second root would restart the title's lifetime cap
        raise Stop(f"edition {src['edition_id']} already has a title root on this ledger "
                   f"({', '.join(others)}); one production record per edition",
                   f"Continue that root: {PROG} status --root {ledger.parent / others[0]}")
    rec = Record.create(root, slug, {
        "edition_id": src.get("edition_id"), "revision_id": src["revision_id"],
        "content_sha256": src["content_sha256"], "language": src["language"],
        "rights": src.get("rights", {}), "public_domain_evidence": True,
        "state": src.get("state"), "export_sha256": sha256_file(src_path)})
    rec.data["ledger"] = Path(os.path.relpath(ledger, root.resolve())).as_posix()  # R17: relative pin
    rec._save()
    shutil.copyfile(src_path, root / "source.json")
    rec.add_artifact("source", root / "source.json", {"revision_id": src["revision_id"]})
    audio_read = "read" in (src.get("rights") or {}).get("audio", [])
    rec.event("init", "ok", {"slug": slug, "audio_rights_on_maison": audio_read})
    print(f"Initialised {slug}: revision {src['revision_id']}, {len(units)} units, "
          f"language {src['language']}.")
    if not audio_read:
        print("Maison audio is not cleared on this revision yet: production continues; Maison audio "
              "publication waits for the per-title evidence (bundle-audio drafts it, the owner approves it).")


def _rebase_plan(plan, old_src, new_src, amap, umap, lang):
    """plan.json moved to the new revision by position: anchors and unit ids mapped, block, scene
    and voice text refreshed; scene ids, structure, keyframes (still keys) and flags unchanged.
    Returns (new plan, changed scene ids, changed voice unit keys)."""
    old_text = {p["anchor_id"]: p["text"] for u in old_src["units"] for p in u["paragraphs"]}
    new_text = {p["anchor_id"]: p["text"] for u in new_src["units"] for p in u["paragraphs"]}
    by_anchor = {}
    for f in plan["plan"]["films"]:
        for sc in f["scenes"]:
            for b in sc["blocks"]:
                if b["anchor_id"] not in old_text:
                    raise Stop(f"plan.json scene {sc['scene_id']} names anchor {b['anchor_id']}, "
                               "which is not in source.json; the plan does not match the source",
                               "Report this; restore plan.json and source.json from git")
                by_anchor.setdefault(b["anchor_id"], []).append(b)
    block_text = {}  # id(old block) -> its text in the new revision
    for a, blocks in by_anchor.items():
        old_s, new_s = sentences(old_text[a], lang), sentences(new_text[amap[a]], lang)
        counts = [len(sentences(b["text"], lang)) for b in blocks]
        cuts = [sum(counts[:i]) for i in range(len(counts) + 1)]
        if cuts[-1] != len(old_s) or any(" ".join(old_s[cuts[i]:cuts[i + 1]]) != b["text"]
                                         for i, b in enumerate(blocks)):
            raise Stop(f"plan.json text of paragraph {a} does not match source.json",
                       "Report this; restore plan.json and source.json from git")
        if len(blocks) > 1 and len(new_s) != len(old_s):
            raise Stop(f"paragraph {a} is split across scenes and the corrected text has "
                       f"{len(new_s)} sentences instead of {len(old_s)}; its scenes cannot be kept "
                       "by position; nothing was changed",
                       "Hold for the owner: the corrected revision needs a new title root (its "
                       f"stills and music do not carry over): {PROG} init <export> --root <new dir>")
        for i, b in enumerate(blocks):
            block_text[id(b)] = (" ".join(new_s) if len(blocks) == 1
                                 else " ".join(new_s[cuts[i]:cuts[i + 1]]))
    films, changed_scenes, changed_units = [], [], []
    for f in plan["plan"]["films"]:
        out = []
        for sc in f["scenes"]:
            blocks = [{**b, "anchor_id": amap[b["anchor_id"]], "text": block_text[id(b)]}
                      for b in sc["blocks"]]
            text = "\n\n".join(b["text"] for b in blocks)
            new = {**sc, "anchor_ids": [amap[a] for a in sc["anchor_ids"]], "blocks": blocks,
                   "text": text}
            if text != sc["text"]:
                new["seconds"] = estimate_seconds(text, lang, plan.get("wpm", 120))
                changed_scenes.append(sc["scene_id"])
                old_u = {u["unit_key"]: u["text"]
                         for u in voice_units(sc, {"description": ""}, None, lang)}
                new_u = {u["unit_key"]: u["text"]
                         for u in voice_units(new, {"description": ""}, None, lang)}
                changed_units += [k for k in dict.fromkeys([*old_u, *new_u])
                                  if old_u.get(k) != new_u.get(k)]
            out.append(new)
        films.append({**f, "unit_ids": [umap[u] for u in f["unit_ids"]], "scenes": out})
    new_plan = {**plan, "plan": {**plan["plan"], "films": films}}
    covered = []
    for f in films:
        for sc in f["scenes"]:
            covered += [a for a in sc["anchor_ids"] if not covered or covered[-1] != a]
    if covered != [p["anchor_id"] for u in new_src["units"] for p in u["paragraphs"]]:
        raise Stop("the mapped plan does not cover every paragraph in order", "Report this as a bug")
    dumped = json.dumps(new_plan)
    kept = set(amap.values()) | set(umap.values())
    left = [x for x in (*amap, *umap) if x not in kept and json.dumps(x) in dumped]
    if left:
        raise Stop(f"plan.json still names old id(s) {', '.join(left[:3])} after mapping",
                   "Report this as a bug")
    return new_plan, changed_scenes, changed_units


def cmd_rebase_source(args):
    """Move this title root to a corrected revision of the same edition (references/
    production-record.md, "Correcting a published text"). Everything is checked before any write."""
    rec = _record(args.root)
    if not args.reason.strip():
        raise Stop("a reason is required", 'Pass --reason "<why the text was corrected>"')
    new_path = Path(args.source)
    new = _validate_export(new_path)
    s = rec.data["source"]
    cur_path = rec.root / "source.json"
    cur = _json(cur_path)
    if cur.get("revision_id") != s["revision_id"] or sha256_file(cur_path) != s.get("export_sha256"):
        raise Stop("source.json is not the export record.json binds", "Restore it from git")
    restart = (f"Start a new title root for that export ({PROG} init <export> --root <new dir>); "
               "this root's plan, stills and music are bound to its edition and paragraph structure")
    if new["edition_id"] != s["edition_id"]:
        raise Stop(f"the export is edition {new['edition_id']}, this root is edition "
                   f"{s['edition_id']}; rebase-source only takes a corrected revision of the same "
                   "edition", restart)
    if new["language"] != s["language"]:
        raise Stop(f"the export is in {new['language']}, this root in {s['language']}", restart)
    old_units, new_units = cur["units"], new["units"]
    shape = lambda units: [len(u.get("paragraphs") or []) for u in units]
    if shape(old_units) != shape(new_units):
        raise Stop(f"the export has {len(new_units)} unit(s) with {shape(new_units)} paragraph(s); "
                   f"this root has {len(old_units)} with {shape(old_units)}; paragraphs are mapped by "
                   "position only when the unit and paragraph counts are the same", restart)
    kinds = lambda units: [p.get("kind", "paragraph") for u in units for p in u["paragraphs"]]
    if kinds(old_units) != kinds(new_units):
        raise Stop("a paragraph changed kind (heading/paragraph); the scene plan cannot be kept "
                   "by position", restart)
    if new["revision_id"] == s["revision_id"] or new["content_sha256"] == s["content_sha256"]:
        raise Stop(f"this root is already on revision {s['revision_id']} (content "
                   f"{s['content_sha256'][:12]})", f"{PROG} status --root {rec.root}")
    old_rev, new_rev = s["revision_id"], new["revision_id"]
    old_content = s["content_sha256"]
    backup = rec.root / f"source-{old_rev}.json"
    if backup.exists() and sha256_file(backup) != sha256_file(cur_path):
        raise Stop(f"{backup.name} exists and is not the current source.json", "Report this")

    amap, umap, mapping, changed, n = {}, {}, [], [], 0
    for ui, (ou, nu) in enumerate(zip(old_units, new_units), 1):
        umap[ou["unit_id"]] = nu["unit_id"]
        paras = []
        for pi, (op, np_) in enumerate(zip(ou["paragraphs"], nu["paragraphs"]), 1):
            n += 1
            amap[op["anchor_id"]] = np_["anchor_id"]
            paras.append({"position": pi, "ordinal": n, "old_anchor_id": op["anchor_id"],
                          "new_anchor_id": np_["anchor_id"]})
            if " ".join(op["text"].split()) != " ".join(np_["text"].split()):
                changed.append({"unit": ui, "position": pi, "ordinal": n,
                                "old_anchor_id": op["anchor_id"], "new_anchor_id": np_["anchor_id"],
                                "old_text": op["text"], "new_text": np_["text"]})
        mapping.append({"unit": ui, "old_unit_id": ou["unit_id"], "new_unit_id": nu["unit_id"],
                        "paragraphs": paras})

    plan_path = rec.root / "plan.json"
    new_plan, changed_scenes, changed_units = None, [], []
    if plan_path.is_file():
        new_plan, changed_scenes, changed_units = _rebase_plan(
            _json(plan_path), cur, new, amap, umap, new["language"])
    stale_text = bool(changed)  # film narration speaks every paragraph: a text change makes it stale
    live, stale = [], []
    if stale_text:
        ledger = _ledger(rec, args)
        for j in _logical(rec):
            if j["kind"] != "narration" or not str(j["target"] or "").startswith("film-") or j["retired"]:
                continue
            if j["unfinished"]:
                raise Stop(f"narration job {j['job_id']} has an unfinished supersede/close; nothing "
                           "was changed", next_action(rec.root))
            if j["imported"]:
                stale.append(j["job_id"])
                continue
            todo = [c for c in j["all_chunks" if "of" in j else "chunks"]
                    if not c["imported"] and not _ended(c)]
            ran = [c["job_id"] for c in todo if ledger.is_modal_job(c["job_id"])]
            if ran:
                raise Stop(f"narration job(s) {', '.join(ran)} ran on Modal from the old text and are "
                           "not imported; nothing was changed",
                           f"Import or close each first ({PROG} close <job_id> --root {rec.root} "
                           "--reason \"...\"), then rerun rebase-source")
            if todo:
                live.append(j)

    reason = f"source rebased to {new_rev}"
    superseded = []
    for j in live:  # built from the old text, never ran: released at 0 CU (R23 per job)
        ns = argparse.Namespace(root=args.root, ledger=args.ledger, reason=reason,
                                job_id=j["job_id"], group="of" in j)
        if "of" in j:
            _supersede_group(ns)
        else:
            _end_job(ns, "supersede", j["job_id"])
        superseded.append(j["job_id"])

    rec = _record(args.root)  # the supersedes wrote to the record
    if not backup.exists():
        shutil.copyfile(cur_path, backup)
    detail = {"reason": args.reason,
              "old_revision_id": old_rev, "new_revision_id": new_rev,
              "old_content_sha256": old_content, "new_content_sha256": new["content_sha256"],
              "old_export_sha256": rec.data["source"].get("export_sha256"),
              "new_export_sha256": sha256_file(new_path),
              "changed_paragraphs": changed, "anchor_mapping": mapping,
              "plan_changed_scenes": changed_scenes, "plan_changed_voice_units": changed_units,
              "narration_stale": stale_text, "superseded_narration_jobs": superseded,
              "stale_narration_jobs": stale,
              "kept": "stills and music (text-independent: scene ids and still keys unchanged)"}
    diff_path = _write_json(rec.root / "rebases" / f"{old_rev}-to-{new_rev}.json",
                            {"schema": "earnalism.audiovisual-source-rebase.v1", **detail})
    if new_plan is not None:
        _write_json(plan_path, new_plan)
    if new_path.resolve() != cur_path.resolve():
        shutil.copyfile(new_path, cur_path)
    rec.data["source"].update(revision_id=new_rev, content_sha256=new["content_sha256"],
                              state=new.get("state"), rights=new.get("rights", {}),
                              export_sha256=sha256_file(cur_path), public_domain_evidence=True)
    rec._save()
    rec.add_artifact("source_previous", backup, {"revision_id": old_rev})
    rec.add_artifact("source", cur_path, {"revision_id": new_rev, "rebased_from": old_rev})
    rec.add_artifact("source_rebase", diff_path, {"old_revision_id": old_rev,
                                                  "new_revision_id": new_rev})
    if new_plan is not None:
        rec.add_artifact("plan", plan_path, {"films": len(new_plan["plan"]["films"]),
                                             "series": new_plan["plan"]["series"],
                                             "rebased_to": new_rev})
    rec.event("rebase_source", "ok", detail)
    print(f"Rebased {rec.data['title_slug']} from revision {old_rev} (content {old_content[:12]}) "
          f"to {new_rev} (content {new['content_sha256'][:12]}): {len(changed)} paragraph(s) changed"
          + (" (" + ", ".join(f"¶{c['ordinal']}" for c in changed) + ")" if changed else "")
          + f"; {n} anchors and {len(umap)} unit id(s) mapped by position. Previous export kept as "
          f"{backup.name}; diff in {diff_path.relative_to(rec.root)}.")
    if new_plan is not None:
        print("plan.json: anchors mapped, scene ids and still keys unchanged; text changed in scene(s) "
              + (", ".join(changed_scenes) or "none") + "; voice unit(s) "
              + (", ".join(changed_units) or "none") + ".")
    if superseded:
        print(f"Superseded never-run narration from the old text: {', '.join(superseded)}.")
    if stale:
        print(f"Imported narration now stale (film refuses it): {', '.join(stale)}.")
    print("Stills and music kept: they are text-independent."
          + (" Narration is rebuilt from the corrected text." if stale_text else ""))


def cmd_plan(args):
    rec = _record(args.root)
    if _jobs(rec):
        raise Stop("jobs were already built from the current plan; re-planning would desynchronise them",
                   f"{PROG} status --root {rec.root}")
    src = _json(rec.root / "source.json")
    p = scenes.plan_film(src, wpm=args.wpm)
    anchors = [p_["anchor_id"] for u in src["units"] for p_ in u["paragraphs"]]
    covered = []
    for f in p["films"]:
        for sc in f["scenes"]:
            covered += [a for a in sc["anchor_ids"] if not covered or covered[-1] != a]
    if covered != anchors:
        raise Stop("scene plan does not cover every paragraph in order", "Report this as a planner bug")
    voice = _story_preset(src["language"])
    path = _write_json(rec.root / "plan.json", {"plan": p, "voice": voice, "wpm": args.wpm,
                                                "language": src["language"]})
    rec.add_artifact("plan", path, {"films": len(p["films"]), "series": p["series"]})
    flags = [sc["scene_id"] + ":" + sc["flag"] for f in p["films"] for sc in f["scenes"] if sc["flag"]]
    rec.event("plan", "ok", {"films": len(p["films"]), "flags": flags, "voice": voice["preset_key"]})
    total = sum(sc["seconds"] for f in p["films"] for sc in f["scenes"])
    print(f"Planned {len(p['films'])} film(s), "
          f"{sum(len(f['scenes']) for f in p['films'])} scenes, ~{total / 60:.1f} min narration "
          f"(estimate; real timing is measured later). Voice {voice['preset_key']} byte-for-byte."
          + (" Series: one film per unit (over 40 min)." if p["series"] else ""))
    if flags:
        print("Flagged scenes: " + ", ".join(flags))


def _job_spec(rec, args, kind, target):
    plan = _plan(rec)
    lang = plan["language"]
    if kind == "narration":
        if args.reel:
            planned, detail = _plan_event(rec, args.reel)
            if detail is not None:  # R27
                raise Stop(f"reel {args.reel} shots are already planned from narration "
                           f"{detail['narration_job_id']}; new narration would unbind them",
                           "Re-voicing a reel: supersede (never ran) or close (ran) every reel_clips "
                           f"batch of the plan, then {PROG} reel {args.reel} --root {rec.root} --script "
                           "<script>, build the new reel narration, run a fresh --plan-shots and "
                           "re-batch (references/reel-recipe.md)")
            script = _reel_script(rec, args.reel)
            if script is None:
                raise Stop(f"reel {args.reel} has no script", f"{PROG} reel {args.reel} --root {rec.root} --script <file>")
            todo = [_reel_scene(script, args.reel)]
        else:
            films = plan["plan"]["films"]
            if not 1 <= args.film <= len(films):
                raise Stop(f"film {args.film} is not in the plan ({len(films)} films)", f"{PROG} status --root {rec.root}")
            todo = films[args.film - 1]["scenes"]
        preset = {k: v for k, v in plan["voice"].items()
                  if k == "description" or k in colab_jobs.GENERATION_KEYS}
        spec = {"scenes": todo, "preset": preset,
                "language": lang, "clause": args.clause}
        if not args.reel:  # film narration of a cast title is multi-voice; without cast.json: as before
            voices = _cast_spec(rec, plan)
            if voices is not None:
                spec["cast"] = voices
    else:
        if not args.spec:
            raise Stop(f"a {kind} job needs --spec (prompts, seeds{', shots' if kind == 'reel_clips' else ''})",
                       "Write it per references/film-recipe.md or references/reel-recipe.md")
        spec = _json(args.spec)
        if kind == "reel_clips":  # one folder, or a list (the chunk folders of chunked stills)
            art = spec.get("art_dir", ".")
            resolve = lambda d: d if not isinstance(d, str) or Path(d).is_absolute() else str(
                (Path(args.spec).parent / d).resolve())
            spec["art_dir"] = ([resolve(d) for d in art] if isinstance(art, list) else
                               {k: resolve(v) for k, v in art.items()} if isinstance(art, dict)
                               else resolve(art))
            _check_clip_batch(rec, args.reel, spec)
    if args.job_id:
        taken = {j["job_id"] for j in _jobs(rec)} | {j["chunk"]["group"] for j in _jobs(rec)
                                                    if j["chunk"]}
        if args.job_id in taken:  # a job id or a chunk group id names one thing only
            raise Stop(f"--job-id {args.job_id} is already a job or chunk group id in this record",
                       "Pass a new --job-id (or none: a fresh id is made)")
        if args.job_id == RETOUCH_DIR:  # stills/retouch/ holds the recorded retouches
            raise Stop(f"--job-id {RETOUCH_DIR} is reserved (stills/{RETOUCH_DIR}/ holds retouched stills)",
                       "Pass another --job-id (or none: a fresh id is made)")
        spec["job_id"] = args.job_id
    return spec, colab_jobs.job_items(kind, spec)


def _plan_units(plan) -> list:
    """Every voice unit of every film of the plan, as job narration builds them now."""
    return [u for f in plan["plan"]["films"] for sc in f["scenes"]
            for u in voice_units(sc, {"description": ""}, None, plan["language"])]


def _current_cast(rec, plan, path=None):
    """(cast.json data, path) checked against the CURRENT source and voice units; a stale or
    invalid cast is refused with the next action."""
    path = Path(path) if path else cast.cast_path(rec.root)
    data = _json(path)
    s = rec.data["source"]
    errors = cast.validate(data, rec.data["title_slug"], s["revision_id"], s["content_sha256"],
                           _plan_units(plan))
    if errors:
        more = f" (+{len(errors) - 8} more)" if len(errors) > 8 else ""
        raise Stop(f"{path} does not fit the current source of {rec.data['title_slug']} (revision "
                   f"{s['revision_id']}): {'; '.join(errors[:8])}{more}. Nothing was reserved or written.",
                   f"Re-annotate {path} against the current narration units (title, source_revision and "
                   "source_sha256 of the current source; every unit's segments joined must equal its text "
                   "exactly), check it, then rerun. To narrate the title single-voice instead, the owner "
                   "removes the cast file.")
    return data, path


def _cast_spec(rec, plan):
    """spec["cast"] for film narration of a title with specs/cast.json (eav.cast.job_cast), or None
    for a title without one (single voice, exactly as before)."""
    if not cast.cast_path(rec.root).is_file():
        return None
    data, path = _current_cast(rec, plan)
    lang = plan["language"]
    try:
        voices_file = cast.voices_path(lang)
        return cast.job_cast(data, cast.load_voices(language=lang), sha256_file(path),
                             language=lang)
    except cast.VoicesNotChosen:
        raise Stop(f"{rec.data['title_slug']} has a cast ({path}) but {cast.NOT_CHOSEN} "
                   f"({voices_file} holds the placeholder). Nothing was reserved or written.",
                   f"{PROG} audition --root {rec.root} --rates <rates.json>; after its import the owner "
                   f"listens and records 2 male + 2 female voices ([primary, secondary]) in {voices_file}; "
                   "then rerun this job") from None
    except (KeyError, ValueError) as e:
        where = cast.voices_path(lang) if lang in cast.LANGUAGES else "the voices file"
        raise Stop(f"the owner's voice choice in {where} is not usable: {e}",
                   f"Correct {where} (two different speakers per gender, each with its "
                   "description), then rerun") from None


def _replace_chunk(rec, args):
    """Rebuild one closed (ran, not imported) or superseded chunk: exactly its own items, order and
    settings (from its job.json and build manifest), as <chunk id>-r<k>, cap-checked and reserved on
    its own. The group's other chunks are kept, and the group completes once it is imported."""
    old = next((j for j in _jobs(rec) if j["job_id"] == args.replace_chunk), None)
    if old is None or not old["chunk"]:
        raise Stop(f"{args.replace_chunk} is not a chunk of a chunked job", f"{PROG} status --root {rec.root}")
    if old["kind"] != args.kind:
        raise Stop(f"{args.replace_chunk} is a {old['kind']} chunk, not {args.kind}",
                   f"{PROG} job {old['kind']} --root {rec.root} --rates <rates.json> "
                   f"--replace-chunk {args.replace_chunk}")
    if args.spec or args.job_id or args.clause:
        raise Stop("--replace-chunk takes the chunk's own items and settings; --spec, --job-id and "
                   "--clause do not apply", "Drop them and rerun")
    c = old["chunk"]
    group = _find(rec, c["group"])
    if _text_stale(rec, group):
        raise Stop(f"chunk group {c['group']} was built from the text before the last rebase-source; "
                   "it is never rebuilt", next_action(rec.root))
    if old["retired"] or group["retired"]:
        raise Stop(f"chunk group {c['group']} is retired (a newer build replaced it); it is never "
                   "rebuilt", next_action(rec.root))
    if old["unfinished"] or not _ended(old):
        raise Stop(f"{args.replace_chunk} is {'imported' if old['imported'] else 'still live'}; only a "
                   "closed (ran, not imported) or superseded chunk is replaced",
                   next_action(rec.root))
    if c["index"] not in group["missing"]:
        live = next(j for j in group["chunks"] if j["chunk"]["index"] == c["index"])
        raise Stop(f"chunk {c['index']} of group {c['group']} already has {live['job_id']} "
                   f"({'imported' if live['imported'] else 'live'})", next_action(rec.root))
    k = 1 + sum(1 for j in group["all_chunks"]
                if j["chunk"]["index"] == c["index"] and j["job_id"] != colab_jobs.chunk_job_id(
                    c["group"], c["index"], c["of"]))
    job_dir = old["inputs_zip"].parent
    try:
        with zipfile.ZipFile(old["inputs_zip"]) as z:
            job_json = json.loads(z.read("job.json"))
        build = _json(old["manifest"])
        if sha256_file(old["inputs_zip"]) != build.get("inputs_sha256"):
            raise ValueError(f"inputs.zip of {old['job_id']} does not match its build manifest")
        replace = {"job_json": job_json, "build": build, "k": k}
        rates = _json(args.rates)
        compute = colab_jobs._replacement_plan(args.kind, job_json, build, rates)["compute"]
    except (KeyError, ValueError, zipfile.BadZipFile) as e:
        raise Stop(f"chunk {old['job_id']} cannot be replaced: {e}",
                   f"Check {job_dir} and the measured rates.json (references/compute-budget.md)")
    if budget.forecast_seconds(compute, rates) > colab_jobs.MAX_CHUNK_SECONDS:
        raise Stop(f"at the current rates chunk {c['index']} is forecast over "
                   f"{colab_jobs.MAX_CHUNK_SECONDS} s", "Hold for the owner: the measured rates changed")
    ledger, month = _ledger(rec, args), _month()
    units = budget.forecast(compute, rates)
    remaining = _remaining(ledger, rec, month)
    if units > remaining:
        raise Stop(f"Budget exceeded: forecast {units:.2f} CU > remaining {remaining:.2f} CU "
                   f"(caps {budget.TITLE_CAP:g}/title, {budget.MONTH_CAP:g}/month, {month}). "
                   "Nothing was reserved or written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    try:
        result = colab_jobs.build_job(args.kind, rec, {}, ledger, rates, rec.root / "jobs",
                                      month=month, replace=replace)
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: {e}. Nothing was written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    except (ValueError, FileExistsError, KeyError) as e:
        raise Stop(f"job not built: {e}", "Fix the input it names and rerun")
    rec.event("cli", "job_target", {"job_id": result["job_id"], "target": old["target"],
                                    "kind": args.kind, "chunk": {**c, "replaces": old["job_id"]}})
    print(f"Built {args.kind} job {result['job_id']} for {old['target']}: chunk {c['index']} of "
          f"{c['of']} of group {c['group']} again (replaces {old['job_id']}; the same "
          f"{compute['items']} items), forecast {units:.2f} CU reserved ({remaining - units:.2f} CU "
          "left under the title and month caps). Inert until the owner enables it.")


def _source_logical(rec, src):
    """The logical job (plain job or chunk group) a narration job or chunk belongs to."""
    return _find(rec, src["chunk"]["group"] if src["chunk"] else src["job_id"])


def _redo_units(rec, args):
    """job narration --redo-units <job_id>:<unit_key>[,...]: only those units of an imported film
    narration job (or chunk) again, as <job_id>-u<k>, with the source job's own unit rows, voice
    description, generation settings, batch, model and revision; forecast, cap-checked and reserved
    like every job (and run on Colab or with modal-request). Its import checks the new takes for
    truncation against the source job and records each one that passes as the unit's take
    (narration/unit_replaced); the source job stays the current narration and keeps its own takes."""
    if args.kind != "narration":
        raise Stop("--redo-units redoes narration units only", f"{PROG} job narration --root "
                   f"{rec.root} --rates <rates.json> --redo-units <job_id>:<unit_key>[,<unit_key>...]")
    if args.replace_chunk or args.spec or args.job_id or args.clause or args.reel:
        raise Stop("--redo-units takes the source job's own units and settings; --replace-chunk, "
                   "--spec, --job-id, --clause and --reel do not apply", "Drop them and rerun")
    src_id, _, rest = (args.redo_units or "").partition(":")
    keys = [k.strip() for k in rest.split(",") if k.strip()]
    if not src_id.strip() or not keys:
        raise Stop(f"--redo-units {args.redo_units!r} is not <job_id>:<unit_key>[,<unit_key>...]",
                   "Name the imported narration job (a chunk id for a chunked job) and its unit keys, "
                   "e.g. --redo-units narration-ab12cd34-c1of2:f01s019-011")
    src_id = src_id.strip()
    if len(set(keys)) != len(keys):
        raise Stop(f"--redo-units names a unit twice: {', '.join(keys)}", "Name each unit once")
    src = next((j for j in _jobs(rec) if j["job_id"] == src_id), None)
    if src is None:
        group = _find(rec, src_id)
        if group is not None and "of" in group:
            raise Stop(f"{src_id} is a chunk group; a redo names the chunk that holds the units",
                       f"Use one of {', '.join(_chunk_ids(group))} ({PROG} status --root {rec.root})")
        raise Stop(f"unknown narration job {src_id}", f"{PROG} status --root {rec.root}")
    if src["kind"] != "narration":
        raise Stop(f"{src_id} is a {src['kind']} job; --redo-units redoes narration units",
                   f"{PROG} status --root {rec.root}")
    if src["redo"]:
        raise Stop(f"{src_id} is itself a redo of {src['redo']['source_job_id']}; name the source "
                   "job again (each redo of it is numbered -u<k>)",
                   f"--redo-units {src['redo']['source_job_id']}:{','.join(keys)}")
    if not str(src["target"] or "").startswith("film-"):
        raise Stop(f"{src_id} is {src['target']} narration; a reel's shot plan is bound to its "
                   "measured narration, so a reel is re-voiced as a whole (references/reel-recipe.md)",
                   next_action(rec.root))
    if not src["imported"] or src["retired"]:
        raise Stop(f"{src_id} is {'retired' if src['retired'] else 'not imported'}; only units of an "
                   "imported, current narration job are redone", next_action(rec.root))
    logical = _source_logical(rec, src)
    if logical is None or logical["retired"] or _text_stale(rec, logical):
        raise Stop(f"{src_id} belongs to narration that is retired or made from the text before the "
                   "last rebase-source; its units are never redone", next_action(rec.root))
    try:
        with zipfile.ZipFile(src["inputs_zip"]) as z:
            job_json = json.loads(z.read("job.json"))
        build = _json(src["manifest"])
        if sha256_file(src["inputs_zip"]) != build.get("inputs_sha256"):
            raise ValueError(f"inputs.zip of {src_id} does not match its build manifest")
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        raise Stop(f"units of {src_id} cannot be redone: {e}", f"Check {src['inputs_zip'].parent}")
    have = {u.get("unit_key") for u in job_json.get("units") or []}
    unknown = [k for k in keys if k not in have]
    if unknown:
        raise Stop(f"unit(s) {', '.join(unknown)} are not in narration job {src_id} "
                   f"({len(have)} units); nothing was reserved or written",
                   "Pass the unit_key values exactly as the suspect_truncated list prints them, with "
                   "the job (chunk) that holds them")
    redos = [j for j in _jobs(rec) if j["redo"] and j["redo"]["source_job_id"] == src_id]
    busy = [f"{k} ({j['job_id']})" for j in redos if not j["imported"] and not _ended(j)
            for k in keys if k in j["redo"]["unit_keys"]]
    if busy:
        raise Stop(f"unit(s) {', '.join(busy)} already have a live redo job (built, not imported)",
                   "Run and import it, or supersede (never ran) / close (ran) it first: "
                   + next_action(rec.root))
    taken = {j["job_id"] for j in _jobs(rec)} | {j["chunk"]["group"] for j in _jobs(rec) if j["chunk"]}
    k = len(redos) + 1
    while colab_jobs.redo_job_id(src_id, k) in taken:
        k += 1
    rates = _json(args.rates)
    try:
        compute = colab_jobs._redo_plan(job_json, build, keys, rates)["compute"]
    except (KeyError, ValueError) as e:
        raise Stop(f"units of {src_id} cannot be redone: {e}",
                   "Check the measured rates.json (references/compute-budget.md)")
    ledger, month = _ledger(rec, args), _month()
    units = budget.forecast(compute, rates)
    remaining = _remaining(ledger, rec, month)
    if units > remaining:
        raise Stop(f"Budget exceeded: forecast {units:.2f} CU > remaining {remaining:.2f} CU "
                   f"(caps {budget.TITLE_CAP:g}/title, {budget.MONTH_CAP:g}/month, {month}). "
                   "Nothing was reserved or written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    try:
        result = colab_jobs.build_job("narration", rec, {}, ledger, rates, rec.root / "jobs",
                                      month=month, redo={"job_json": job_json, "build": build,
                                                         "unit_keys": keys, "k": k})
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: {e}. Nothing was written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    except (ValueError, FileExistsError, KeyError) as e:
        raise Stop(f"job not built: {e}", "Fix the input it names and rerun")
    order = [u["unit_key"] for u in job_json["units"] if u["unit_key"] in keys]
    rec.event("cli", "job_target", {"job_id": result["job_id"], "target": src["target"],
                                    "kind": "narration",
                                    "redo": {"source_job_id": src_id, "unit_keys": order}})
    print(f"Built narration redo job {result['job_id']} for {src['target']}: unit(s) "
          f"{', '.join(order)} of {src_id} again (the same text, voice description, generation "
          f"settings and model), forecast {units:.2f} CU reserved ({remaining - units:.2f} CU left "
          f"under the title and month caps). {_used(logical)} stays the current narration; on "
          "import each new take that passes the truncation check replaces that unit's take "
          "(the original stays on disk and on record). Inert until the owner enables it.")


AUDITION_TARGET = "audition"


def _audition_cast(rec, given):
    """(cast data, title slug) for the audition passages: --from a title slug (a sibling title
    root), a cast.json path, or this root's own cast; checked against that title's current source."""
    if given and Path(given).suffix == ".json":
        path = Path(given)
        src_root = path.resolve().parent.parent  # <title root>/specs/cast.json
    else:
        src_root = rec.root if not given else rec.root.parent / given
        path = cast.cast_path(src_root)
    if not path.is_file():
        raise Stop(f"no cast file {path}", "Pass --from <title slug> of a title with specs/cast.json")
    src = rec if src_root.resolve() == rec.root.resolve() else _record(src_root)
    data, _ = _current_cast(src, _plan(src), path)
    return data, path, src, _plan_units(_plan(src))


def cmd_audition(args):
    """Each of the six Parler speakers of the root's language (cast.SPEAKERS: Bengali, or English
    from references/voices-en.json) reads the same three short passages of a real story
    (narration, a male line, a female line) as one narration job under target `audition`."""
    rec = _record(args.root)
    plan = _plan(rec)
    lang = plan["language"]
    if lang not in cast.LANGUAGES:
        raise Stop(f"the audition is for a multi-voice cast in {', '.join(cast.LANGUAGES)}, not "
                   f"{lang!r}", "Run it in a Bengali or English title root")
    data, path, src, units = _audition_cast(rec, args.source)
    if _plan(src)["language"] != lang:
        raise Stop(f"--from {src.data['title_slug']} is in {_plan(src)['language']}, this root in "
                   f"{lang}", "Pass --from a title of the same language")
    voices_file = cast.voices_path(lang)
    style = bool(getattr(args, "style_audition", False))
    try:
        voices = cast.load_voices(language=lang)
        if style:  # the expressive layer in the owner's chosen voices, on the story's own lines
            passages, rows = cast.style_audition(data, units, voices, language=lang)
            speakers = {g: [n for n in voices["speakers"][g] if n in {p["voice"] for p in passages}]
                        for g in cast.GENDERS}
        else:
            passages = cast.audition_passages(data, units)
            rows = cast.audition_units(voices, passages)
            speakers = voices["speakers"]
    except cast.VoicesNotChosen:
        raise Stop(f"the style audition plays the chosen voices, but {cast.NOT_CHOSEN}",
                   f"{PROG} audition --root {rec.root} --rates <rates.json> first; the owner records "
                   f"the voices in {voices_file}") from None
    except (KeyError, ValueError) as e:
        raise Stop(f"audition not built: {e}", "Choose another --from title"
                   + (" with an expressive cast (tone, narration_moods, character emotions)"
                      if style else ""))
    preset = {k: v for k, v in plan["voice"].items() if k in colab_jobs.GENERATION_KEYS}
    digest = hashlib.sha256(json.dumps({"units": rows, "generation": preset}, sort_keys=True,
                                       ensure_ascii=False).encode("utf-8")).hexdigest()
    job_id = args.job_id or f"{'style-audition' if style else 'audition'}-{digest[:8]}"
    taken = {j["job_id"] for j in _jobs(rec)} | {j["chunk"]["group"] for j in _jobs(rec) if j["chunk"]}
    if job_id in taken:
        raise Stop(f"audition job {job_id} (these passages and voices) is already built",
                   f"{PROG} status --root {rec.root} (run and import it; or --job-id <new id> for a "
                   "fresh take of the same passages)")
    spec = {"units": rows, "preset": {"description": "", **preset}, "job_id": job_id,
            "audition": {"from": src.data["title_slug"], "cast_sha256": sha256_file(path),
                         "source_revision": src.data["source"]["revision_id"],
                         "passages": passages, "speakers": speakers,
                         **({"style": True, "expressive_sha256": expressive.table_sha256(language=lang)}
                            if style else {})}}
    rates = _json(args.rates)
    try:
        compute = colab_jobs.derive_compute("narration", spec, rates,
                                            colab_jobs.job_items("narration", spec))
    except ValueError as e:
        raise Stop(f"audition not built: {e}", "Use the measured rates.json (references/compute-budget.md)")
    if budget.forecast_seconds(compute, rates) > colab_jobs.MAX_CHUNK_SECONDS:
        raise Stop("the audition is forecast over one session", "Hold for the owner: check the rates")
    ledger, month = _ledger(rec, args), _month()
    units_cu = budget.forecast(compute, rates)
    remaining = _remaining(ledger, rec, month)
    if units_cu > remaining:
        raise Stop(f"Budget exceeded: forecast {units_cu:.2f} CU > remaining {remaining:.2f} CU "
                   f"(caps {budget.TITLE_CAP:g}/title, {budget.MONTH_CAP:g}/month, {month}). "
                   "Nothing was reserved or written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    try:
        result = colab_jobs.build_job("narration", rec, spec, ledger, rates, rec.root / "jobs",
                                      month=month)
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: {e}. Nothing was written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    except (ValueError, FileExistsError, KeyError) as e:
        raise Stop(f"audition not built: {e}", "Fix the input it names and rerun")
    rec.event("cli", "job_target", {"job_id": result["job_id"], "target": AUDITION_TARGET,
                                    "kind": "narration"})
    if style:
        what = (f"{len(rows)} takes of the expressive layer in the chosen voices, from "
                f"{src.data['title_slug']} (tone {data['tone']['pace']}/{data['tone']['expressivity']}"
                f"/'{data['tone']['atmosphere']}'): "
                + "; ".join(f"{p['passage']} {p['voice']} {p['unit_key']} \"{p['text']}\""
                            for p in passages))
    else:
        what = (f"{len(rows)} takes ("
                + ", ".join(voices["speakers"]["male"] + voices["speakers"]["female"])
                + f" x {len(passages)} passages from {src.data['title_slug']}: "
                + "; ".join(f"{p['passage']} {p['unit_key']} \"{p['text']}\"" for p in passages)
                + ")")
    print(f"Built audition job {result['job_id']}: {what}, forecast {units_cu:.2f} CU reserved ({remaining - units_cu:.2f} CU left under the "
          "title and month caps). It narrates no title. Inert until the owner enables it (Colab, or "
          f"{PROG} modal-request {result['job_id']} --root {rec.root} --colab-units 0).")


def _audition_report(rec, job):
    """After an audition import: the listening set per speaker and each speaker's rates."""
    lang = _plan(rec)["language"]
    voices_file, table_file = cast.voices_path(lang), expressive.table_path(lang)
    with zipfile.ZipFile(job["inputs_zip"]) as z:
        data = json.loads(z.read("job.json"))
    folder = rec.root / "narration" / job["job_id"]
    out = rec.root / AUDITION_TARGET / job["job_id"]
    rows = []
    for u in data["units"]:
        wav = folder / f"{u['unit_key']}.wav"
        seconds = qc._duration(wav)
        rows.append({"unit_key": u["unit_key"], "voice": u["voice"], "chars": len(u["text"]),
                     "seconds": seconds})
        passage = u["unit_key"][len(u["voice"]) + 1:]
        dest = out / u["voice"] / f"{passage}.wav"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(wav, dest)
    # the rate check across all six voices (each passage is the same text for every speaker)
    suspects = {s_["unit_key"]: s_ for s_ in qc.truncation_suspects(
        [{k: r[k] for k in ("unit_key", "chars", "seconds")} for r in rows])}
    stats = {}
    for r in rows:
        st = stats.setdefault(r["voice"], {"takes": {}, "suspect": []})
        st["takes"][r["unit_key"][len(r["voice"]) + 1:]] = {
            "seconds": round(r["seconds"], 3),
            "chars_per_s": round(r["chars"] / r["seconds"], 2) if r["seconds"] > 0 else None}
        if r["unit_key"] in suspects:
            st["suspect"].append({"passage": r["unit_key"][len(r["voice"]) + 1:],
                                  "reasons": suspects[r["unit_key"]]["reasons"]})
    for st in stats.values():
        rates_ = [t["chars_per_s"] for t in st["takes"].values() if t["chars_per_s"]]
        st["median_chars_per_s"] = round(sorted(rates_)[len(rates_) // 2], 2) if rates_ else None
    _write_json(out / "listening-set.json", {
        "job_id": job["job_id"], "from": data["audition"]["from"],
        "passages": data["audition"]["passages"], "speakers": data["audition"]["speakers"],
        "stats": stats, "choose": (
            f"listen to the expressive layer ({table_file}); approve it or adjust the phrase, "
            "pause and room-tone table before the full narration run"
            if data["audition"].get("style") else
            f"2 male + 2 female, [primary, secondary], in {voices_file}")})
    rec.event("audition", "imported", {"job_id": job["job_id"], "folder": _rel(rec, out),
                                       "stats": stats})
    print(f"Audition listening set: {out} (one folder per speaker, one WAV per passage).")
    for g, names in data["audition"]["speakers"].items():
        for name in names:
            st = stats[name]
            print(f"  {name} ({g}): " + ", ".join(
                f"{p} {t['seconds']:.2f} s / {t['chars_per_s']} chars/s" for p, t in st["takes"].items())
                + f"; median {st['median_chars_per_s']} chars/s"
                + (f"; SUSPECT_TRUNCATED: " + "; ".join(
                    f"{x['passage']} ({', '.join(x['reasons'])})" for x in st["suspect"])
                   if st["suspect"] else "; no truncation suspect"))
    if data["audition"].get("style"):
        print(f"The owner listens to the expressive layer and approves it (or the table "
              f"{table_file} is adjusted) before the full run; no title's narration changed.")
    else:
        print(f"The owner listens and records 2 male + 2 female voices ([primary, secondary]) in "
              f"{voices_file}; no title's narration changed.")


def cmd_job(args):
    rec = _record(args.root)
    kind = args.kind
    if args.redo_units:
        return _redo_units(rec, args)
    if args.replace_chunk:
        return _replace_chunk(rec, args)
    if kind == "reel_clips" and not args.reel:
        raise Stop("reel_clips jobs belong to one reel", "Pass --reel <n>")
    target = f"reel-{args.reel}" if args.reel else _film_target(args.film)
    rates = _json(args.rates)
    spec, items = _job_spec(rec, args, kind, target)
    try:  # R21: items and steps come from the job itself, rates from the last measured run
        compute = colab_jobs.derive_compute(kind, spec, rates, items)
    except ValueError as e:
        raise Stop(f"job not built: {e}", "Use the values measured on the last Colab run "
                   "(references/compute-budget.md) and never a compute block that differs from the job")
    try:  # [(units, items)]: one chunk if <= 3600 s; chunks end on a unit boundary
        pairs = (colab_jobs.narration_chunks(colab_jobs.narration_units(spec), compute, rates)
                 if kind == "narration" else
                 [(k, k) for k in colab_jobs.chunk_sizes(compute, rates)])
        unchunkable = None
    except ValueError as e:
        pairs, unchunkable = [(items, items)], e
    sizes = [k for _, k in pairs]  # forecast items per chunk
    ledger, month = _ledger(rec, args), _month()
    # the caps see the whole job: the sum of every chunk's forecast, checked once
    units = sum(budget.forecast({**compute, "items": k}, rates) for k in sizes)
    remaining = _remaining(ledger, rec, month)
    if units > remaining:
        hint = "Hold the job and ask the owner; never retry past a cap."
        if kind == "reel_clips":
            fit = budget.fit_reel_job(compute, rates, remaining)
            if fit:
                hint = (f"The allowance covers {fit['items']} of these {items} shots: cut the clips "
                        f"spec's shots list to {fit['items']} entries and rerun (takes are fixed at 1 by "
                        "the Wan contract). The reel needs every planned shot, so the rest wait for "
                        "allowance; or hold for the owner.")
        whole = f" for all {len(sizes)} chunks of the job" if len(sizes) > 1 else ""
        raise Stop(f"Budget exceeded: forecast {units:.2f} CU{whole} > remaining {remaining:.2f} CU "
                   f"(caps {budget.TITLE_CAP:g}/title, {budget.MONTH_CAP:g}/month, {month}). "
                   "Nothing was reserved or written.", hint, code=3)
    if unchunkable is not None:
        raise Stop(f"job not built: {unchunkable}", "Check the measured rates.json (references/"
                   "compute-budget.md); hold for the owner if they are right")
    try:
        if len(sizes) == 1:
            results = [colab_jobs.build_job(kind, rec, spec, ledger, rates, rec.root / "jobs",
                                            month=month)]
            rec.event("cli", "job_target", {"job_id": results[0]["job_id"], "target": target,
                                            "kind": kind})
        else:
            results = _build_chunks(rec, kind, spec, ledger, rates, month,
                                    [n for n, _ in pairs], target)
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: {e}. Nothing was written.",
                   "Hold the job and ask the owner; never retry past a cap.", code=3)
    except (ValueError, FileExistsError, KeyError) as e:
        raise Stop(f"job not built: {e}", "Fix the spec and rerun")
    spent = sum(r["forecast_units"] for r in results)
    if spec.get("cast"):
        c = spec["cast"]
        print(f"Multi-voice ({cast.cast_path(rec.root)}): narrator {c['narrator']['speaker']} "
              f"({c['narrator']['gender']}, {c['narrator']['slot']}); "
              + ", ".join(f"{n} {v['speaker']}" for n, v in sorted(c["characters"].items()))
              + f"; {sum(1 for u in colab_jobs.narration_units(spec) if u.get('segments'))} unit(s) "
              f"in segments ({items} Parler generations).")
        if c.get("expressive"):
            ex = c["expressive"]
            print(f"Expressive layer ({expressive.table_path(_plan(rec)['language'])}): tone "
                  f"{ex['tone']['pace']}/"
                  f"{ex['tone']['expressivity']}/'{ex['tone']['atmosphere']}', "
                  f"{len(ex['narration_moods'])} narration mood(s); composed descriptions, "
                  "punctuation-aware pauses and room tone are recorded per unit in job.json.")
    if len(results) == 1:
        print(f"Built {kind} job {results[0]['job_id']} for {target}: forecast {spent:.2f} CU "
              f"reserved ({remaining - spent:.2f} CU left under the title and month caps). "
              "Inert until the owner enables it in Colab.")
        return
    print(f"Built {kind} job for {target} as {len(results)} chunks of at most "
          f"{colab_jobs.MAX_CHUNK_SECONDS} forecast seconds each (one GPU session each): "
          + ", ".join(f"{r['job_id']} ({r['forecast_units']:.2f} CU)" for r in results)
          + f"; {spent:.2f} CU reserved in all ({remaining - spent:.2f} CU left under the title and "
          "month caps). Each chunk is its own job: run and import each one; film, bundle-audio and "
          "reels use the group only once every chunk is imported. Inert until the owner enables it.")


def _build_chunks(rec, kind, spec, ledger, rates, month, sizes, target) -> list:
    """Build every chunk as its own job (own id, inputs.zip, notebook, manifest, reservation), in
    item order. The caps were checked for the sum first; if a chunk still fails, every chunk built
    so far is removed, its reservation settled at 0 and the record restored (all or nothing)."""
    group = spec.get("job_id") or colab_jobs.new_job_id(kind)
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    built, start = [], 0
    try:
        for i, k in enumerate(sizes, 1):
            chunk = {"index": i, "of": len(sizes), "group": group, "start": start, "stop": start + k}
            result = colab_jobs.build_job(kind, rec, spec, ledger, rates, rec.root / "jobs",
                                          month=month, chunk=chunk)
            built.append(result)
            rec.event("cli", "job_target", {"job_id": result["job_id"], "target": target,
                                            "kind": kind, "chunk": {"index": i, "of": len(sizes),
                                                                    "group": group}})
            start += k
    except BaseException:
        for r in built:
            shutil.rmtree(Path(r["notebook"]).parent, ignore_errors=True)
            try:
                ledger.settle(r["job_id"], 0)  # release; nothing ran
            except Exception:
                pass  # never mask the original error
        rec.data["artifacts"], rec.data["events"] = snapshot
        rec._save()
        raise
    return built


def _modal_units(ledger, job_id, given):
    """Colab CU to settle. A Colab-run job needs --units. A job run on Modal (any Modal spend row,
    or moved to Modal) settles its Modal rows in USD and, against the CU caps, the Colab CU
    recorded at the move (modal-run --colab-units) plus --units for any Colab run after the move
    (optional, default 0)."""
    if not ledger.is_modal_job(job_id):
        if given is None:
            raise Stop(f"--units is required for job {job_id} (it has no Modal runs on the ledger)",
                       "Pass the CU Colab shows the run used")
        return given
    try:
        after = budget._check_units(0 if given is None else given)
    except ValueError as e:
        raise Stop(str(e), "Pass --units as the CU Colab showed after the move to Modal, >= 0")
    return round(ledger.colab_units_before_modal(job_id) + after, 6)


def _no_pending_modal(rec, ledger, job_id, what):
    """import and close settle the job from its Modal rows: never while one still holds a
    pending worst case (a run in flight, or one that died before recording its spend)."""
    pending = ledger.pending_modal_runs(job_id)
    if pending:
        raise Stop(f"job {job_id} has a pending Modal row ({', '.join(r['run_id'] for r in pending)}); "
                   f"it is not {what} while a run may be in flight or unsettled",
                   f"Wait for the request's result, or reconcile it from the Modal bill: {PROG} "
                   f"modal-settle {job_id} --root {rec.root} --usd <billed>; then rerun")


def _settled_as(ledger, job_id, units) -> str:
    if ledger.is_modal_job(job_id):
        return (f"settled from its Modal rows at {ledger.modal_job_usd(job_id)[0]:.4f} USD plus "
                f"{units:g} CU of Colab work")
    return f"settled {units:g} CU"


def cmd_import(args):
    rec = _record(args.root)
    job = next((j for j in _jobs(rec) if j["job_id"] == args.job_id), None)
    if job is None:
        raise Stop(f"unknown job {args.job_id}", f"{PROG} status --root {rec.root}")
    if job["imported"]:
        raise Stop(f"job {args.job_id} is already imported", f"{PROG} status --root {rec.root}")
    if _ended(job) or job["unfinished"]:
        raise Stop(f"job {args.job_id} is superseded, closed or retired (or that is under way); it is never "
                   "imported", f"{PROG} status --root {rec.root}")
    extra = {}
    if job["kind"] == "reel_clips":
        extra = {"archive": Path(args.source), "archive_sha256": args.archive_sha256}
    ledger = _ledger(rec, args)
    _no_pending_modal(rec, ledger, args.job_id, "imported")
    units = _modal_units(ledger, args.job_id, args.units)
    review = _redo_review(rec, job, Path(args.source)) if job["redo"] else None
    try:
        arts = importer.import_job(rec, {k: job[k] for k in ("job_id", "kind", "notebook",
                                                             "inputs_zip", "manifest")},
                                   args.source, ledger, units, **extra)
    except importer.ImportHeld as e:
        raise Stop(f"Import held: {e}. Nothing was imported; the reservation stays open.",
                   "Re-download the complete output folder (or archive) of this exact job and rerun "
                   f"{PROG} import {args.job_id} ...; never rebuild or rerun the job to get past it.",
                   code=4)
    print(f"Imported {len(arts)} verified file(s) from {job['kind']} job {args.job_id}; "
          f"{_settled_as(ledger, args.job_id, units)}.")
    if job["redo"]:
        _record_redo(rec, job, review)
        _import_quality(rec, job)
    elif job["kind"] == "narration" and job["target"] == AUDITION_TARGET:
        _audition_report(rec, job)
    elif job["kind"] == "narration":
        _import_advisory(rec, job)
        _import_quality(rec, job)


def _redo_review(rec, job, folder: Path) -> dict:
    """Before a redo job is imported: the truncation check of each new take in its source job's
    context (the median of every unit of the source job or chunk group, with the takes in use now
    and this job's new ones). unit_key -> {seconds, suspect (the suspect row or None)}. A missing
    new take is left to the import (which holds); a missing source take stops here, so nothing is
    imported without the check."""
    redo = job["redo"]
    src = next((j for j in _jobs(rec) if j["job_id"] == redo["source_job_id"]), None)
    logical = _source_logical(rec, src) if src is not None else None
    if logical is None:
        raise Stop(f"redo job {job['job_id']}: its source job {redo['source_job_id']} is not on record",
                   f"{PROG} status --root {rec.root}")
    members = logical["chunks"] if src["job_id"] in _chunk_ids(logical) else [src]
    new = {k: folder / f"{k}.wav" for k in redo["unit_keys"]}
    if not all(p.is_file() for p in new.values()):
        return None  # the import holds: the outputs miss a job item
    try:
        units = []
        for m in members:
            with zipfile.ZipFile(m["inputs_zip"]) as z:
                units += json.loads(z.read("job.json"))["units"]
        dirs = [rec.root / "narration" / m["job_id"] for m in members]
        takes = {k: rec.root / d["path"] for k, d in _replacements(rec, logical).items()}
        voices = _voices(rec, logical)
        if voices:  # the new takes' own segment report (in the downloaded manifest)
            with zipfile.ZipFile(job["inputs_zip"]) as z:
                rows = json.loads(z.read("job.json"))["units"]
            try:
                report = importer.segment_seconds_of(rows, _json(folder / "manifest.json")) or {}
            except (OSError, ValueError):
                report = {}  # the import itself holds a malformed report
            for k in new:
                if k in voices:
                    voices[k] = {**voices[k], "segment_seconds": report.get(k)}
        suspects = {}
        for s_ in qc.narration_suspects(units, film.Takes(dirs if len(dirs) > 1 else dirs[0],
                                                          {**takes, **new}), voices):
            suspects.setdefault(s_["unit_key"], s_)
        seconds = {k: qc._duration(p) for k, p in new.items()}
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as e:
        raise Stop(f"Import held: the truncation check of redo job {job['job_id']} could not run ({e}); "
                   "it needs the source job's imported takes. Nothing was imported; the reservation "
                   "stays open.", f"Restore the imported narration of {redo['source_job_id']} under "
                   f"{rec.root / 'narration'}, then rerun {PROG} import {job['job_id']} ...", code=4)
    return {k: {"seconds": round(seconds[k], 3), "suspect": suspects.get(k)} for k in new}


def _record_redo(rec, job, review):
    """After a redo job's import: record each new take that passed as its unit's take
    (narration/unit_replaced), and each that is still suspect (narration/unit_redo_suspect; the
    unit keeps the take it had and stays flagged until the owner accepts it or redoes it again)."""
    redo = job["redo"]
    if review is None:
        review = _redo_review(rec, job, rec.root / "narration" / job["job_id"])
    src = next(j for j in _jobs(rec) if j["job_id"] == redo["source_job_id"])
    logical = _source_logical(rec, src)
    before = _replacements(rec, logical)
    for k in redo["unit_keys"]:
        path = rec.root / "narration" / job["job_id"] / f"{k}.wav"
        original = rec.root / "narration" / src["job_id"] / f"{k}.wav"
        prev = rec.root / before[k]["path"] if k in before else original
        detail = {"job_id": job["job_id"], "source_job_id": src["job_id"], "unit_key": k,
                  "path": _rel(rec, path), "sha256": sha256_file(path),
                  "seconds": review[k]["seconds"],
                  "original_path": _rel(rec, original),
                  "original_sha256": sha256_file(original) if original.is_file() else None,
                  "previous_path": _rel(rec, prev)}
        if review[k]["suspect"] is None:
            rec.event("narration", "unit_replaced", detail)
            print(f"Unit {k}: the redone take ({review[k]['seconds']:.2f} s) passed the truncation "
                  f"check and now supplies {k} to {_used(logical)} in film, bundle-audio and "
                  f"preview (in place of {detail['previous_path']}, kept on disk; revert: {PROG} "
                  f"retire {job['job_id']} --root {rec.root} --reason \"<why>\").")
        else:
            rec.event("narration", "unit_redo_suspect", {**detail, "suspect": review[k]["suspect"]})
            _print_suspects([review[k]["suspect"]], f"Unit {k}: the redone take is itself suspect")
            print(f"  {k} keeps {detail['previous_path']} and stays flagged: listen, then "
                  f"--accept-qc {k} or redo it again (--redo-units {src['job_id']}:{k}).")
    if any(review[k]["suspect"] is None for k in redo["unit_keys"]):
        print(f"Films assembled before this are no longer current: re-assemble, qc, then bundle-audio.")


def _import_advisory(rec, job):
    """Advisory only (the import stands): list the job's suspect_truncated narration units."""
    try:
        with zipfile.ZipFile(job["inputs_zip"]) as z:
            units = json.loads(z.read("job.json"))["units"]
        suspects = qc.narration_suspects(units, rec.root / "narration" / job["job_id"],
                                         _voices(rec, job))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as e:
        print(f"Truncation check not run for {job['job_id']} ({e}); eav qc, film and bundle-audio run it.")
        return
    if suspects:
        _print_suspects(suspects, f"Import {job['job_id']} (advisory; film and bundle-audio refuse "
                        "them until --accept-qc names them)")
    else:
        print(f"No suspect_truncated narration unit in {job['job_id']}.")
    try:
        long_ = qc.overlong_suspects(qc.overlong_rows(units, rec.root / "narration" / job["job_id"],
                                                      _voices(rec, job)))
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as e:
        print(f"Overlong check not run for {job['job_id']} ({e}).")
        return
    if long_:  # repeated, babbled or stalled takes: redo them with job narration --redo-units
        print(f"Import {job['job_id']} (advisory): {len(long_)} narration unit(s) suspect_overlong "
              "(listen to each; redo with job narration --redo-units):")
        for r in long_:
            print(f"  {r['unit_key']}" + (f" [{r['voice']}]" if r.get("voice") else "")
                  + f": {'; '.join(r['reasons'])}")


def _modal_job(rec, job_id) -> dict:
    """The checks before Modal is ever contacted (modal-run, modal-request): the job exists, is
    neither imported nor ended, is runnable there and its inputs.zip matches the build manifest."""
    job = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
    if job is None:
        raise Stop(f"unknown job {job_id}", f"{PROG} status --root {rec.root}")
    if job["imported"] or _ended(job) or job["unfinished"]:
        raise Stop(f"job {job_id} is imported, superseded, closed or retired (or that is under way); "
                   "it is never run again", f"{PROG} status --root {rec.root}")
    if job["kind"] not in modal_run.RUNNABLE_KINDS:
        raise Stop(f"{job['kind']} jobs cannot run with modal-run", "Use the Wan worker for reel_clips")
    built = _json(job["manifest"]).get("inputs_sha256")
    if not built or sha256_file(job["inputs_zip"]) != built:
        raise Stop(f"inputs.zip of {job_id} does not match its build manifest",
                   "Never run a bundle that changed since it was built; supersede it and rebuild")
    # A run that already finished (ok) is imported, not paid for again: a re-run costs a cold
    # start and the model load, and its upload would replace the finished one. A request file
    # decides for its own runs (a `failed` request whose Modal run was ok but whose upload failed
    # is re-requested: it resumes from the volume); a local modal-run (its rows: `local`, or no
    # request file at all) is judged by its rows, whatever a later request file says.
    path = modal_requests.request_path(rec.root, job_id)
    req = modal_requests.read_request(path) if path.is_file() else None
    pinned = rec.data.get("ledger")
    rows = budget.Ledger((rec.root / pinned).resolve()).modal_rows(job_id=job_id) \
        if pinned and not Path(pinned).is_absolute() else []
    local_ok = any(r["status"] == "ok" and (req is None or r.get("local")) for r in rows)
    finished = local_ok or (req is not None and req["status"] == "done")
    if finished:
        how = (f"{PROG} import {job_id} --root {rec.root} --from <the downloaded folder>" if local_ok
               else f"{PROG} modal-fetch {job_id} --root {rec.root}, then {PROG} import {job_id} "
               f"--root {rec.root} --from <the fetched folder>")
        raise Stop(f"job {job_id} already finished on Modal (done, not imported yet); it is imported, "
                   "never run again", f"{how}. If it can never be imported: {PROG} close {job_id} "
                   f"--root {rec.root} --reason \"<what happened>\", then rebuild it")
    return dict(job, built_sha256=built)


def _colab_units(args, cmd) -> float:
    if args.colab_units is None:
        raise Stop("--colab-units is required: the CU Colab already showed for this job (0 if it "
                   "never ran in Colab); they stay counted against the Colab caps",
                   f"{PROG} {cmd} {args.job_id} --root {args.root} --colab-units <CU, 0 if none>")
    try:
        return budget._check_units(args.colab_units)
    except ValueError as e:
        raise Stop(str(e), "Pass --colab-units as the CU Colab showed for this job, >= 0")


def _open_request(rec, job_id):
    """The job's request file if it is still requested/running (the workflow owns that run)."""
    path = modal_requests.request_path(rec.root, job_id)
    if not path.is_file():
        return None
    req = modal_requests.read_request(path)
    return req if req["status"] in modal_requests.OPEN else None


def _move_to_modal(rec, ledger, job_id, colab_units, now):
    try:  # the Colab CU already used stay on the CU caps; the rest of the reservation is released
        ledger.move_to_modal(job_id, now, colab_units)
    except KeyError as e:
        raise Stop(f"job {job_id} has no reservation on the ledger ({e}); Modal was not "
                   "contacted", f"{PROG} status --root {rec.root}")
    except ValueError as e:
        raise Stop(f"{e}; Modal was not contacted", f"{PROG} status --root {rec.root}")


def _reserve_modal(args, rec, job, colab_units, local=False):
    """Both Modal dollar caps against the worst case (deadline + timeout margin at the kind's GPU rate x
    MODAL_OVERHEAD_FACTOR, pending rows counted), the move to Modal, then the provisional worst-case pending row. The row
    counts against the caps until the actual spend replaces it; if the process dies (Ctrl-C, kill,
    an error after the paid run) it stays pending until `modal-settle`. Returns
    (ledger, run_id, worst_usd)."""
    ledger, month = _ledger(rec, args), _month()
    plan = modal_run.plan(job["notebook"], job["inputs_zip"])
    worst = modal_run.modal_cost(plan["timeout_seconds"], plan["gpu"])  # deadline + margin, x overhead factor
    try:
        ledger.check_modal(month, rec.data["title_slug"], worst, rec.data["source"].get("edition_id"))
        _check_spill(ledger, job, worst)
    except budget.BudgetExceeded as e:
        raise Stop(f"Budget exceeded: {e}. Modal was not contacted.",
                   "Hold the job and ask the owner; never run past the Modal cap.", code=3)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _move_to_modal(rec, ledger, args.job_id, colab_units, now)
    run_id = ledger.record_modal_spend(month, args.job_id, worst, 0.0, "pending", now, local=local)
    return ledger, run_id, worst


def _requested_run(args, rec, req_path, job):
    """modal-run --request: the request's --colab-units and pending row (the caps were checked and
    the row written by modal-request; it keeps counting until the run replaces it)."""
    if not req_path.is_file():
        raise Stop(f"no request file {req_path}", f"{PROG} modal-request {args.job_id} --root "
                   f"{rec.root} --colab-units <CU, 0 if none>")
    req = modal_requests.read_request(req_path)
    if req["status"] not in modal_requests.OPEN or req["job_id"] != args.job_id:
        raise Stop(f"request {req_path} is {req['status']} (job {req['job_id']}); only a requested "
                   "or running request is run", f"{PROG} status --root {rec.root}")
    colab_units = budget._check_units(req["colab_units"])
    if args.colab_units is not None and args.colab_units != colab_units:
        raise Stop(f"--colab-units {args.colab_units:g} differs from the request's {colab_units:g}",
                   "Drop --colab-units; the request carries it")
    ledger, run_id = _ledger(rec, args), req["pending_run_id"]
    row = next((r for r in ledger.modal_rows(job_id=args.job_id)
                if r["run_id"] == run_id and r["status"] == "pending"), None)
    if row is None:
        raise Stop(f"the request's row {run_id} is not pending on the ledger; Modal was not "
                   "contacted", f"Make a new request: {PROG} modal-request {args.job_id} --root "
                   f"{rec.root} --colab-units {colab_units:g}")
    # The request may run in a later UTC month (or after other spend): both caps are checked again
    # now, for the current month, with this row's worst case moved there.
    month = _month()
    try:
        ledger.check_modal(month, rec.data["title_slug"], row["usd"],
                           rec.data["source"].get("edition_id"), exclude_run_id=run_id)
        _check_spill(ledger, job, row["usd"], exclude_run_id=run_id)
    except budget.BudgetExceeded as e:
        _refuse_request(ledger, req_path, f"Budget exceeded at run time: {e}")
        raise Stop(f"Budget exceeded: {e}. The request is refused, its pending row released and the "
                   f"job's CU reservation restored{_restored(ledger, args.job_id)}; Modal was not "
                   "contacted.", "Hold the job and ask the owner; never run past the Modal cap.",
                   code=3)
    if not any(r["run_id"] == run_id for r in ledger.modal_rows(month=month)):
        ledger.move_modal_row(run_id, month)
    _move_to_modal(rec, ledger, args.job_id, colab_units,
                   datetime.now(timezone.utc).isoformat(timespec="seconds"))
    return ledger, run_id, colab_units


def _refuse_request(ledger, req_path, reason):
    """Before Modal is contacted: release the request's pending row, restore the job's CU
    reservation if it never reached Modal, and mark the request refused."""
    modal_requests.refuse(req_path, ledger, reason)


def _restored(ledger, job_id) -> str:
    """After a reservation may have been restored: the cap-overrun "hold this job" sentence
    (budget.Ledger.cap_overrun), prefixed for a message, or "" (not restored, or under the caps)."""
    if ledger.is_modal_job(job_id):
        return ""
    over = ledger.cap_overrun(job_id)
    return f"; {over}" if over else ""


def _not_started(args, rec, ledger, run_id, req_path, why):
    """modal-run failed after its pending row was written but before Modal was contacted (nothing
    was spent): a request is refused; a local run releases its row and restores the reservation.
    Best effort: the original error is what the operator sees."""
    try:
        if args.request:
            _refuse_request(ledger, req_path, f"modal-run failed before Modal was contacted: {why}")
        else:
            ledger.release_pending_modal(run_id)
            ledger.undo_move_to_modal(args.job_id)
        print(f"Modal was not contacted: the pending row {run_id} was released"
              + (" and the request refused" if args.request else "")
              + _restored(ledger, args.job_id))
    except Exception as e:  # never mask the original error
        print(f"could not release the pending row {run_id} ({e}); settle it at 0: {PROG} "
              f"modal-settle {args.job_id} --root {rec.root} --usd 0 --run {run_id}")


def _check_spill(ledger, job, worst, exclude_run_id=None):
    """A run that may still be going in the next UTC month (start + timeout + startup allowance)
    is checked against that month's cap too: if it ends there its row moves there."""
    plan = modal_run.plan(job["notebook"], job["inputs_zip"])
    later = _month_after(plan["timeout_seconds"] + modal_run.STARTUP_ALLOWANCE_S)
    if later != _month():
        ledger.check_modal_month(later, worst, exclude_run_id)


def cmd_modal_run(args):
    """Run a built narration/stills/music notebook headlessly on Modal; the actual spend is appended
    to the ledger's modal_spend rows (hard caps 30 USD per UTC month and 6 USD per title, lifetime).
    The job's CU reservation is released when it moves to Modal; it settles in USD at import/close.
    --request (the modal-jobs workflow): reuse the request's pending row and --colab-units instead
    of writing a second row, and record the run's result in the request file."""
    rec = _record(args.root)
    job = _modal_job(rec, args.job_id)
    if args.dry_run:  # checks and the exact remote plan only; nothing is executed or contacted
        plan = modal_run.plan(job["notebook"], job["inputs_zip"])
        print(json.dumps({**plan, "dry_run": True, "forecast_usd": round(plan["forecast_usd"], 4),
                          "next": f"{PROG} modal-run {args.job_id} --root {rec.root}"}, sort_keys=True))
        return
    req_path = modal_requests.request_path(rec.root, args.job_id)
    if not args.request and _open_request(rec, args.job_id):  # before any other refusal
        raise Stop(f"job {args.job_id} has an open Modal request ({req_path}); the workflow runs "
                   "it and nothing was run here", f"Once it is done: {PROG} modal-fetch "
                   f"{args.job_id} --root {rec.root}")
    gated = modal_run.gated_model_repo(job["notebook"])
    if gated and not os.environ.get("HF_TOKEN"):
        why = (f"{gated} is a gated Hugging Face model and HF_TOKEN is not set (a read token of the "
               "account that accepted its terms)")
        if args.request and _open_request(rec, args.job_id):
            ledger = _ledger(rec, args)
            _refuse_request(ledger, req_path, why)
            raise Stop(f"{why}. The request is refused, its pending row released and the job's CU "
                       f"reservation restored{_restored(ledger, args.job_id)}; Modal was not "
                       "contacted.",
                       "Add the HF_TOKEN repository secret, then make a new request", code=3)
        raise Stop(f"{why}. Modal was not contacted.", "Export HF_TOKEN, then rerun", code=3)
    if args.request:
        ledger, run_id, colab_units = _requested_run(args, rec, req_path, job)
    else:
        colab_units = _colab_units(args, "modal-run")
        ledger, run_id, _ = _reserve_modal(args, rec, job, colab_units, local=True)
    download = Path(args.download) if args.download else rec.root / "modal-downloads"
    contacted = []

    def contact():  # immediately before Modal is contacted (the workflow reads modal_contacted_at)
        contacted.append(True)
        if args.request:
            req = modal_requests.read_request(req_path)
            req["modal_contacted_at"] = modal_requests.now()
            modal_requests.write_request(req_path, req)
    result = None
    try:
        result = modal_run.run_modal(job["notebook"], job["inputs_zip"], download, on_contact=contact,
                                     expected_sha256=job["built_sha256"])
    except BaseException as e:
        if not contacted:  # failed before Modal was contacted: nothing was spent
            _not_started(args, rec, ledger, run_id, req_path, f"{type(e).__name__}: {e}")
        raise
    finally:
        if result is not None:
            month = _month()  # a run that ended in a later UTC month counts there (checked at start)
            row = next((r for r in ledger.modal_rows(job_id=args.job_id) if r["run_id"] == run_id),
                       None)
            if row is not None and row["status"] == "pending" and not any(
                    r["run_id"] == run_id for r in ledger.modal_rows(month=month)):
                ledger.move_modal_row(run_id, month)
            result["usd"] = ledger.finish_modal_spend(run_id, result["usd"], result["seconds"],
                                                      result["status"])
            if args.request:
                req = modal_requests.read_request(req_path)
                req["run"] = {"run_id": run_id, "seconds": result["seconds"], "usd": result["usd"],
                              "status": result["status"], "error": result["error"]}
                modal_requests.write_request(req_path, req)
    folder, status = result["folder"], result["status"]
    nxt = f"{PROG} import {args.job_id} --root {rec.root} --from {folder}"
    if status != "ok":
        again = (f"the workflow publishes this result; make a new request to resume from the volume: "
                 f"{PROG} modal-request {args.job_id} --root {rec.root} --colab-units {colab_units:g}"
                 if args.request else
                 f"rerun {PROG} modal-run {args.job_id} --root {rec.root} --colab-units "
                 f"{colab_units:g} to resume from the volume (only where Modal is reachable; from a "
                 f"Claude session use {PROG} modal-request instead)")
        nxt = (f"{again[0].upper() + again[1:]}; if it can never finish: {PROG} close "
               f"{args.job_id} --root {rec.root} --reason \"<what happened>\" (settles the Modal spend "
               f"recorded on the ledger plus the {colab_units:g} CU of Colab work)")
    print(json.dumps({"job_id": args.job_id, "seconds": round(result["seconds"], 1),
                      "usd": round(result["usd"], 4), "dry_run": False, "status": status,
                      "hard_stopped": status == "hard_stopped", "error": result["error"],
                      "folder": str(folder), "next": nxt}, sort_keys=True))
    if status == "failed":
        raise Stop(f"remote run failed: {result['error']}", nxt)


def cmd_modal_request(args):
    """Queue a Modal run for the modal-jobs GitHub Actions workflow: every modal-run check, the
    move to Modal and the worst-case pending row exactly as modal-run writes them (so the caps hold
    while the remote run is in flight), then production/audiovisual/modal-requests/<job_id>.json.
    Nothing here contacts Modal or commits: root commits the request with the ledger and pushes.
    --abandon: see _abandon_request."""
    if args.abandon:
        return _abandon_request(args)
    if args.reason is not None:
        raise Stop("--reason goes with --abandon only", f"Drop --reason, or add --abandon")
    rec = _record(args.root)
    if not modal_requests.valid_job_id(args.job_id):
        raise Stop(f"job id {args.job_id!r} does not match {modal_requests.JOB_ID_RE.pattern}; the "
                   "workflow refuses such a request", f"{PROG} status --root {rec.root}")
    job = _modal_job(rec, args.job_id)
    path = modal_requests.request_path(rec.root, args.job_id)
    if path.is_file():
        old = modal_requests.read_request(path)
        if old["status"] in modal_requests.OPEN:
            raise Stop(f"job {args.job_id} already has a {old['status']} request ({path}); nothing "
                       "was written", f"Wait for the workflow, then {PROG} modal-fetch {args.job_id} "
                       f"--root {rec.root}")
    colab_units = _colab_units(args, "modal-request")
    try:
        title_root = rec.root.resolve().relative_to(modal_requests.repo_root(rec.root)).as_posix()
    except ValueError as e:
        raise Stop(str(e), "Run modal-request on a title root inside the repository checkout")
    if not modal_requests.TITLE_ROOT_RE.fullmatch(title_root):
        raise Stop(f"title root {title_root} is not under production/audiovisual/; the workflow "
                   "refuses such a request and nothing was written",
                   "Run modal-request on a title root under production/audiovisual/")
    ledger, run_id, worst = _reserve_modal(args, rec, job, colab_units)
    try:
        modal_requests.write_request(path, {
            "schema": modal_requests.SCHEMA, "job_id": args.job_id, "title_root": title_root,
            "requested_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "status": "requested", "colab_units": colab_units, "pending_run_id": run_id,
            "worst_case_usd": round(worst, 6),
            "gpu": modal_run.plan(job["notebook"], job["inputs_zip"])["gpu"],
            "r2_prefix": modal_requests.r2_prefix(rec.data["title_slug"], args.job_id, run_id)})
    except BaseException:  # no request file: the row it would carry must not stay pending
        try:
            ledger.release_pending_modal(run_id)
            if ledger.undo_move_to_modal(args.job_id):
                over = ledger.cap_overrun(args.job_id)
                if over:
                    print(f"The request file was not written; {over}.")
        except Exception:
            pass  # never mask the original error
        raise
    print(f"Modal request written: {path} (worst case {worst:.4f} USD pending on the ledger as "
          f"{run_id}; {colab_units:g} CU of Colab work kept on the Colab caps). Modal was not "
          "contacted.")
    print(f"Then: commit {path} with the ledger {ledger.path} and push to {modal_requests.BRANCH}; "
          f"the modal-jobs workflow runs it; then {PROG} modal-fetch {args.job_id} --root {rec.root}")


def _abandon_request(args):
    """modal-request --abandon: a `running` request whose run is known not to have reached Modal
    (the runner died before the Modal step, or was cancelled) is refused: its pending row released,
    the job's CU reservation restored. Refused when modal_contacted_at is set (Modal may have
    billed: wait for the result, or reconcile with modal-settle)."""
    rec = _record(args.root)
    if args.colab_units is not None:
        raise Stop("--colab-units does not go with --abandon", "Drop --colab-units")
    if not modal_requests.valid_job_id(args.job_id):
        raise Stop(f"job id {args.job_id!r} does not match {modal_requests.JOB_ID_RE.pattern}",
                   f"{PROG} status --root {rec.root}")
    if not (args.reason or "").strip():
        raise Stop("--abandon needs --reason", f"{PROG} modal-request {args.job_id} --root {rec.root} "
                   "--abandon --reason \"<why it never reached Modal>\"")
    path = modal_requests.request_path(rec.root, args.job_id)
    if not path.is_file():
        raise Stop(f"no request file {path}", f"{PROG} status --root {rec.root}")
    req = modal_requests.read_request(path)
    if req["job_id"] != args.job_id or req["status"] != "running":
        raise Stop(f"request {path} is {req['status']}; only a running request is abandoned",
                   f"{PROG} status --root {rec.root}")
    if req.get("modal_contacted_at"):
        raise Stop(f"request {args.job_id} contacted Modal at {req['modal_contacted_at']}; it may have "
                   "been billed and is never abandoned",
                   f"Wait for the workflow's result, or reconcile from the Modal bill: {PROG} "
                   f"modal-settle {args.job_id} --root {rec.root} --usd <billed>")
    ledger = _ledger(rec, args)
    run_id = req.get("pending_run_id")
    pending = [r["run_id"] for r in ledger.pending_modal_runs(args.job_id)]
    restored_before = ledger.is_modal_job(args.job_id)
    _refuse_request(ledger, path, f"abandoned: {args.reason.strip()}")
    earlier = [r for r in ledger.modal_rows(job_id=args.job_id) if r["run_id"] != run_id]
    released = (f"its pending row {run_id} was released" if run_id in pending
                else f"its row {run_id} was no longer pending and was left as it is")
    restored = (f"the job's CU reservation was restored{_restored(ledger, args.job_id)}"
                if restored_before and not ledger.is_modal_job(args.job_id) else
                "the job stays moved to Modal (it has earlier Modal runs), so its CU reservation "
                "stays released")
    print(f"Request {args.job_id} abandoned (refused): this request's run recorded no Modal contact "
          f"(no modal_contacted_at on the branch); {released}; {restored}.")
    if earlier:
        print("Earlier Modal rows of this job are kept as they are: " + ", ".join(
            f"{r['run_id']} {r['status']}{' billed' if r.get('billed') else ''} {r['usd']:.4f} USD"
            for r in earlier) + ".")
    print("A runner lost after it reached Modal could not push modal_contacted_at: check the Modal "
          f"dashboard (app {modal_run.APP_NAME}) for a run of this request; if one was billed, record "
          f"it (the released row is written again, billed): {PROG} modal-settle {args.job_id} --root "
          f"{rec.root} --usd <billed> --run {run_id}")
    print(f"Then: commit {path} with the ledger {ledger.path} and push")


def _req_prefix(rec, req) -> str:
    """The request's own R2 prefix (older requests: the job prefix they recorded)."""
    return req.get("r2_prefix") or modal_requests.r2_prefix(rec.data["title_slug"], req["job_id"])


def cmd_r2_upload(args):
    """The workflow, after modal-run --request: upload the job folder to the private R2 bucket, read
    every object back, and finish the request (done/failed/hard_stopped, seconds, usd, files with
    sha256). The request is finished even when the upload fails, so the spend is never lost."""
    rec = _record(args.root)
    path = modal_requests.request_path(rec.root, args.job_id)
    req = modal_requests.read_request(path)
    if req["status"] not in modal_requests.OPEN:
        raise Stop(f"request {path} is already {req['status']}",
                   f"{PROG} modal-fetch {args.job_id} --root {rec.root}")
    run = req.get("run") or {}
    prefix = _req_prefix(rec, req)
    status = modal_requests.RUN_TO_REQUEST.get(run.get("status"), "failed")
    error = run.get("error") if run else "modal-run recorded no result"
    files, upload_error = [], None
    try:
        files = modal_requests.upload_folder(Path(args.source), prefix, modal_requests.default_opener(),
                                             os.environ.get(modal_requests.TOKEN_ENV) or None)
    except modal_requests.R2Error as e:
        upload_error = f"upload: {e}"
        status, error = "failed", f"{error}; {upload_error}" if error else upload_error
    req.update(status=status, seconds=run.get("seconds"), usd=run.get("usd"), error=error,
               r2_prefix=prefix, files=files,
               finished_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    modal_requests.write_request(path, req)
    print(f"Request {args.job_id}: {status}; {len(files)} verified file(s) under "
          f"r2://{modal_requests.R2_BUCKET}/{prefix}")
    try:  # the copy modal-fetch reads if the request cannot be pushed back to the branch
        modal_requests.put_result(prefix, req, modal_requests.default_opener(),
                                  os.environ.get(modal_requests.TOKEN_ENV) or None)
    except modal_requests.R2Error as e:
        upload_error = upload_error or f"result copy: {e}"
        print(f"The R2 copy {modal_requests.RESULT_NAME} was not written: {e}")
    if upload_error:
        raise Stop(upload_error, "Commit the request and the ledger anyway (the spend is recorded)")


def cmd_r2_probe(args):
    """The workflow, before the paid run: PUT, list, GET and DELETE a probe object under the job's
    R2 prefix with the runner's token. On failure the request is refused and its pending row
    released, so Modal is never paid for outputs that could not be uploaded."""
    rec = _record(args.root)
    path = modal_requests.request_path(rec.root, args.job_id)
    req = modal_requests.read_request(path)
    if req["status"] not in modal_requests.OPEN:
        raise Stop(f"request {path} is {req['status']}; only an open request is probed",
                   f"{PROG} status --root {rec.root}")
    prefix = _req_prefix(rec, req)
    try:
        key = modal_requests.probe(prefix, modal_requests.default_opener(),
                                   os.environ.get(modal_requests.TOKEN_ENV) or None)
    except modal_requests.R2Error as e:
        _refuse_request(_ledger(rec, args), path, f"R2 probe failed: {e}")
        raise Stop(f"R2 probe failed: {e}. The request is refused, its pending row released and the "
                   "job's CU reservation restored; Modal was not contacted.", "Fix the R2 token or API access, then modal-request again")
    print(f"R2 probe ok: put, listed, read back and deleted r2://{modal_requests.R2_BUCKET}/{key}")


def cmd_modal_replay(args):
    """The workflow, when a push-back rebase conflicts: on the freshly fetched branch, re-apply this
    job's saved request file and its own ledger entry, and make its rows exactly the saved ones (a
    released row is never resurrected); every other job's entry and rows in the newer ledger are
    kept."""
    rec = _record(args.root)
    _ledger(rec, args)  # the pinned ledger, as every command checks it
    try:  # the same stdlib function the publish script runs (python3 -S -m eav.modal_requests replay)
        req = modal_requests.replay(args.job_id, rec.root, args.saved)
    except ValueError as e:
        raise Stop(str(e), "Pass the right --saved")
    print(f"Replayed request {args.job_id} ({req['status']}) and its ledger rows onto the current tree.")


def _fetchable_request(rec, args, path):
    """The branch request; if it is still open (the workflow could not push it back), the finished
    copy of this same request (same pending_run_id) that the workflow uploaded to the request's R2
    prefix as _request-result.json."""
    if not path.is_file():
        raise Stop(f"no request file {path}", f"Pull {modal_requests.BRANCH}; {PROG} status --root {rec.root}")
    req = modal_requests.read_request(path)
    if req["status"] not in modal_requests.OPEN:
        return req, False
    try:
        copy = modal_requests.get_result(_req_prefix(rec, req), modal_requests.default_opener())
    except modal_requests.R2Error as e:
        raise Stop(f"the R2 copy of request {args.job_id} is unreadable: {e}",
                   f"Pull {modal_requests.BRANCH} and rerun")
    if copy is not None and copy.get("job_id") == args.job_id \
            and copy.get("pending_run_id") == req.get("pending_run_id") \
            and copy["status"] not in modal_requests.OPEN:
        return copy, True
    raise Stop(f"request {args.job_id} is {req['status']}; the workflow has not finished it",
               f"Pull {modal_requests.BRANCH} and rerun once the request is done")


def cmd_modal_fetch(args):
    """Download a finished request's job folder from the private R2 bucket and verify every file's
    sha256 against the request. Never imports: the printed command does."""
    rec = _record(args.root)
    path = modal_requests.request_path(rec.root, args.job_id)
    req, from_r2 = _fetchable_request(rec, args, path)
    if from_r2:
        print(f"The branch request is stale; using the R2 copy ({req['status']}). Merge "
              f"{modal_requests.FALLBACK_BRANCH.format(job_id=args.job_id)} (or its -run-<id> "
              "variant named in the workflow log: the request and the ledger rows of this run) "
              "before import.")
    if req["status"] == modal_requests.REFUSED:
        raise Stop(f"request {args.job_id} was refused before Modal was contacted: {req.get('error')}",
                   f"Hold for the owner; then {PROG} modal-request {args.job_id} --root {rec.root} ...")
    if not req.get("files"):
        raise Stop(f"request {args.job_id} is {req['status']} with no uploaded files "
                   f"({req.get('error')})", f"{PROG} close {args.job_id} --root {rec.root} --reason "
                   "\"<what happened>\" (its Modal spend is on the ledger), or request it again")
    if args.into:
        dest = Path(args.into)
    else:
        downloads = rec.root / ".downloads"
        downloads.mkdir(parents=True, exist_ok=True)
        if not (downloads / ".gitignore").is_file():  # the outputs are never committed
            (downloads / ".gitignore").write_text("*\n", encoding="utf-8")
        dest = downloads / args.job_id
    prefix = _req_prefix(rec, req)
    try:
        modal_requests.fetch_folder(prefix, req["files"], dest, modal_requests.default_opener())
    except modal_requests.R2Error as e:
        raise Stop(f"fetch refused: {e}; nothing was written to {dest}",
                   f"Rerun {PROG} modal-fetch {args.job_id} --root {rec.root}; never copy files in by hand")
    print(f"Fetched {len(req['files'])} verified file(s) of {req['status']} request {args.job_id} "
          f"into {dest}. Nothing was imported.")
    print(f"Then: {PROG} import {args.job_id} --root {rec.root} --from {dest} (units come from the "
          "Modal rows)")


def _run_month(rec, job_id, run_id) -> str:
    """The UTC month a released row billed after all counts in (budget.Ledger.bill_modal_run
    prefers the month the ledger recorded when it released the row): the month of the request
    that issued run_id (its requested_at), else the current month (no record of the run)."""
    path = modal_requests.request_path(rec.root, job_id)
    if run_id and path.is_file():
        try:
            req = modal_requests.read_request(path)
        except (OSError, ValueError):
            req = None
        at = (req or {}).get("requested_at")
        if req and req.get("pending_run_id") == run_id and isinstance(at, str) \
                and re.fullmatch(r"\d{4}-\d\d", at[:7]):
            return at[:7]
    return _month()


def cmd_modal_settle(args):
    """Reconcile a job's Modal row(s) with the amount the Modal dashboard billed: its pending
    (interrupted) rows, else its one finished row still holding the estimate, or the row --run
    names (pending or finished). The row records billed: true and keeps estimated_usd; the caps
    read the rows."""
    rec = _record(args.root)
    ledger = _ledger(rec, args)
    try:
        budget._check_units(args.usd)
        changed = ledger.bill_modal_run(args.job_id, args.usd, args.run,
                                        month=_run_month(rec, args.job_id, args.run),
                                        at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    except ValueError as e:
        raise Stop(str(e), "Pass --usd as the amount billed, >= 0, and --run <run_id> to pick a row")
    except KeyError:
        raise Stop(f"job {args.job_id} has no pending or unbilled Modal run on the ledger",
                   f"Name the row to correct: {PROG} modal-settle {args.job_id} --root {rec.root} "
                   "--usd <billed> --run <run_id>")
    months = sorted({m["modal_spend"] for m in ledger._modal_records() for r in m["rows"]
                     if r.get("run_id") in changed})
    print(f"Reconciled Modal run(s) {', '.join(changed)} of job {args.job_id} at {args.usd:.4f} USD "
          f"billed (counts against the Modal dollar caps only, in {', '.join(months)}).")


_ENDINGS = {"supersede": ("superseding", "superseded"), "close": ("closing", "closed")}


def _supersede_group(args):
    """supersede --group: every chunk of the group that is neither imported nor ended is superseded
    together (each with its own R23 intent/settle/result), so a rerun finishes an interrupted one."""
    rec = _record(args.root)
    job = next((j for j in _jobs(rec) if j["job_id"] == args.job_id), None)
    group = _find(rec, args.job_id) if job is None else _find(rec, (job["chunk"] or {}).get("group"))
    if group is None or "of" not in group:
        raise Stop(f"{args.job_id} is not a chunk or chunk group",
                   f"Drop --group: {PROG} supersede {args.job_id} --root {rec.root} --reason \"...\"")
    todo = [c["job_id"] for c in group["all_chunks"] if not c["imported"] and not _ended(c)]
    if not todo:
        raise Stop(f"chunk group {group['job_id']} has no never-run chunk left to supersede",
                   f"{PROG} status --root {rec.root}")
    ledger = _ledger(rec, args)
    ran = [j for j in todo if ledger.is_modal_job(j)]
    if ran:  # checked for every chunk before any write: a group is never half superseded
        raise Stop(f"chunk(s) {', '.join(ran)} of group {group['job_id']} ran on Modal; supersede is "
                   "for never-run jobs and nothing was superseded",
                   f"Close each chunk that ran: {PROG} close <chunk id> --root {rec.root} --reason "
                   "\"...\", then rebuild only it with --replace-chunk")
    for job_id in todo:
        _end_job(args, "supersede", job_id)


def _end_job(args, how, job_id=None):
    """supersede (never ran: settle 0) or close (ran, not imported: settle the ACTUAL units).

    R23: the intent is recorded first as a pending event, then the ledger is settled, then the
    final event is written; rerunning the same command after any failure finishes it.
    A chunk is superseded only with its whole group (supersede --group); close is per chunk."""
    pending_result, final = _ENDINGS[how]
    rec = _record(args.root)
    job_id = job_id or args.job_id
    job = next((j for j in _jobs(rec) if j["job_id"] == job_id), None)
    if job is None:
        raise Stop(f"unknown job {job_id}", f"{PROG} status --root {rec.root}")
    if how == "supersede" and job["chunk"] and not getattr(args, "group", False):
        raise Stop(f"job {job_id} is chunk {job['chunk']['index']} of {job['chunk']['of']} of group "
                   f"{job['chunk']['group']}; one chunk is never superseded alone (the group would "
                   "stay incomplete forever)",
                   f"Supersede every never-run chunk of the group together: {PROG} supersede {job_id} "
                   f"--root {rec.root} --group --reason \"<why they never ran>\"")
    if job["imported"]:
        raise Stop(f"job {job_id} was imported; its outputs and spend stay on record",
                   f"{PROG} status --root {rec.root}")
    if _ended(job):
        raise Stop(f"job {job_id} is already {'superseded' if job['superseded'] else 'closed'}",
                   f"{PROG} status --root {rec.root}")
    events = rec.data["events"]
    pending = [e for e in events if e["stage"] == "job" and e["detail"].get("job_id") == job_id
               and e["result"] in ("superseding", "closing")]
    if pending and pending[-1]["result"] != pending_result:
        raise Stop(f"job {job_id} has an unfinished {pending[-1]['result'][:-3]}e; finish that one",
                   f"Rerun {PROG} {'close' if how == 'supersede' else 'supersede'} {job_id} "
                   f"--root {rec.root}")
    if not args.reason.strip():
        raise Stop("a reason is required", f"Pass --reason \"<{'why it never ran' if how == 'supersede' else 'what happened'}>\"")
    ledger = _ledger(rec, args)
    if how == "close":
        _no_pending_modal(rec, ledger, job_id, "closed")
    if how == "supersede" and ledger.is_modal_job(job_id):
        raise Stop(f"job {job_id} ran on Modal; supersede is for never-run jobs",
                   f"{PROG} close {job_id} --root {rec.root} --reason \"...\" (--units only for "
                   "Colab work after the move to Modal)")
    units = 0 if how == "supersede" else budget._check_units(_modal_units(ledger, job_id, args.units))
    entry = next((e for e in ledger._load() if e["job_id"] == job_id), None)
    if pending:
        recorded = pending[-1]["detail"]["units"]
        if recorded != units:
            raise Stop(f"the interrupted {how} of {job_id} recorded {recorded:g} CU; it is finished "
                       "with the recorded units, never re-decided",
                       f"Rerun with --units {recorded:g}" if how == "close" else "Rerun supersede")
    else:
        if entry is None or entry["state"] != "reserved":
            raise Stop(f"job {job_id} has no open reservation on the ledger "
                       f"({'missing' if entry is None else entry['state']}); nothing to settle",
                       f"{PROG} status --root {rec.root}")
        detail = {"job_id": job_id, "units": units, "reason": args.reason}
        if ledger.is_modal_job(job_id):
            detail["runner"] = "modal"
        rec.event("job", pending_result, detail)
    if entry is None:
        raise Stop(f"job {job_id} is missing from the ledger", f"{PROG} status --root {rec.root}")
    if entry["state"] == "reserved":
        ledger.settle(job_id, units)
    elif entry["units"] != units:
        raise Stop(f"ledger entry {job_id} was settled at {entry['units']:g} CU, not {units:g}",
                   "Report this; never edit the ledger by hand")
    reason = pending[-1]["detail"]["reason"] if pending else args.reason
    if how == "supersede":
        rec.event("job", final, {"job_id": job_id, "reason": reason})
        print(f"Superseded {job['kind']} job {job_id}: reservation of {entry['units']:.2f} CU "
              "released (settled at 0). Do not run its notebook.")
    else:
        detail = {"job_id": job_id, "units": units, "ran": True, "imported": False, "reason": reason}
        if ledger.is_modal_job(job_id):
            detail.update(runner="modal", usd=round(ledger.modal_job_usd(job_id)[0], 6))
            how_much = (f"{_settled_as(ledger, job_id, units)} (CU reservation "
                        f"{entry.get('reserved_units', entry['units']):.2f})")
        else:
            how_much = f"settled at the actual {units:g} CU (reserved {entry['units']:.2f} CU)"
        rec.event("job", final, detail)
        print(f"Closed {job['kind']} job {job_id}: it ran but is not imported; {how_much}. "
              "Its outputs are not on record.")


def _failed_on_modal(rec, ledger, job) -> bool:
    """The job's Modal run ended without a result to import: its request finished failed or
    hard_stopped, or (no request file) its latest Modal row is not ok."""
    path = modal_requests.request_path(rec.root, job["job_id"])
    if path.is_file():
        return modal_requests.read_request(path)["status"] in ("failed", "hard_stopped")
    rows = sorted(ledger.modal_rows(job_id=job["job_id"]), key=lambda r: ledger.run_number(r["run_id"]))
    return bool(rows) and rows[-1]["status"] not in ("ok", "pending")


def _finished_on_modal(ledger, job_id) -> bool:
    """The job's newest Modal row is ok: the run finished and its outputs can still be recovered
    (imported, or re-requested to resume from the volume when only the upload failed)."""
    rows = sorted(ledger.modal_rows(job_id=job_id), key=lambda r: ledger.run_number(r["run_id"]))
    return bool(rows) and rows[-1]["status"] == "ok"


def cmd_retire(args):
    """Retire a plain job or a whole chunk group that a newer build replaced: it stays on record
    (artifacts, events, ledger rows) but film, bundle-audio, reels, next_action and status never use
    it as current again. Allowed when every job of it is imported, closed or superseded, or failed
    on Modal (closed first here, settling its Modal spend); refused while any of them has a pending
    Modal row or an open request, and while the newest Modal row of one not yet ended is ok (a
    finished, paid run: re-request or import it) unless --discard-finished (the owner gives up
    those outputs)."""
    rec = _record(args.root)
    reason = (args.reason or "").strip()
    if not reason:
        raise Stop("a reason is required", f"{PROG} retire {args.job_id} --root {rec.root} --reason "
                   "\"<what replaced it>\"")
    job = next((j for j in _jobs(rec) if j["job_id"] == args.job_id), None)
    if job is not None and job["chunk"]:
        raise Stop(f"{args.job_id} is chunk {job['chunk']['index']} of {job['chunk']['of']} of group "
                   f"{job['chunk']['group']}; a group is retired as a whole",
                   f"{PROG} retire {job['chunk']['group']} --root {rec.root} --reason \"{reason}\"")
    group = None if job is not None else _find(rec, args.job_id)
    if job is None and (group is None or "of" not in group):
        raise Stop(f"unknown job or chunk group {args.job_id}", f"{PROG} status --root {rec.root}")
    members = [job] if job is not None else group["all_chunks"]
    todo = [m for m in members if not m["retired"]]
    if not todo:
        raise Stop(f"{args.job_id} is already retired", f"{PROG} status --root {rec.root}")
    ledger = _ledger(rec, args)
    to_close, discarded = [], []
    for m in todo:  # every check before any write: a group is never half retired
        jid = m["job_id"]
        pending = ledger.pending_modal_runs(jid)
        if pending:
            raise Stop(f"job {jid} has a pending Modal row ({', '.join(r['run_id'] for r in pending)}); "
                       "nothing was retired",
                       f"Wait for its request, or reconcile it: {PROG} modal-settle {jid} --root "
                       f"{rec.root} --usd <billed>; then rerun")
        if _open_request(rec, jid):
            raise Stop(f"job {jid} has an open Modal request; nothing was retired",
                       f"Wait for the workflow, then {PROG} modal-fetch {jid} --root {rec.root}")
        if m["unfinished"]:
            raise Stop(f"job {jid} has an unfinished supersede/close; nothing was retired",
                       f"Rerun that {PROG} supersede|close {jid} --root {rec.root} command first")
        if m["imported"] or m["closed"] or m["superseded"]:
            continue
        if _finished_on_modal(ledger, jid):
            if not getattr(args, "discard_finished", False):
                raise Stop(f"job {jid} finished on Modal (its newest Modal row is ok): its paid outputs "
                           "can still be recovered, and nothing was retired",
                           f"Re-request it to resume from the volume (a cold start, no new "
                           f"generation): {PROG} modal-request {jid} --root {rec.root} --colab-units "
                           f"<CU>, then modal-fetch and import; or import a downloaded copy: {PROG} "
                           f"import {jid} --root {rec.root} --from <folder>. Only the owner gives "
                           f"those outputs up: rerun retire with --discard-finished")
            discarded.append(jid)
            to_close.append(jid)
            continue
        if _failed_on_modal(rec, ledger, m):
            to_close.append(jid)
            continue
        raise Stop(f"job {jid} is still live (built, running or waiting to be imported); only an "
                   "imported, closed, superseded or failed job is retired, and nothing was retired",
                   f"Import it, or supersede (never ran) / close (ran) it first: {PROG} status "
                   f"--root {rec.root}")
    lost = {jid: ledger.modal_job_usd(jid)[0] for jid in discarded}
    for jid in to_close:  # failed (or discarded) on Modal: settle its spend as a close, then retire
        why = ("finished on Modal, outputs discarded by the owner (--discard-finished)"
               if jid in discarded else "failed on Modal")
        _end_job(argparse.Namespace(root=args.root, ledger=args.ledger, units=None, group=False,
                                    reason=f"{why}; retired: {reason}"), "close", jid)
    rec = _record(args.root)
    ids = [m["job_id"] for m in todo]
    detail = {"job_id": args.job_id, "jobs": ids, "reason": reason, "closed_here": to_close}
    if discarded:
        detail["discarded_finished"] = discarded
    rec.event("job", "retired", detail)
    failed = [j for j in to_close if j not in discarded]
    print(f"Retired {args.job_id} ({', '.join(ids)}): kept on record with its outputs, events and "
          "ledger rows, never used as current by film, bundle-audio, reels, next_action or status."
          + (f" Closed first (failed on Modal, spend settled): {', '.join(failed)}." if failed else "")
          + (" Discarded finished Modal run(s) (--discard-finished): "
             + ", ".join(f"{j} ({lost[j]:.4f} USD paid)" for j in discarded)
             + "; those finished outputs are given up, never imported, and the spend stays on the "
             "ledger." if discarded else ""))


def cmd_supersede(args):
    """Release a never-run job: settle its reservation at 0 and record job/superseded (R19).
    A chunk only with --group: every never-run chunk of its group together."""
    if args.group:
        return _supersede_group(args)
    _end_job(args, "supersede")


def cmd_close(args):
    """A job that ran but cannot be imported: settle its actual units, record job/closed (R23)."""
    _end_job(args, "close")


def cmd_film(args):
    rec = _record(args.root)
    plan = _plan(rec)
    t = _film_target(args.film)
    films = plan["plan"]["films"]
    if not 1 <= args.film <= len(films):
        raise Stop(f"film {args.film} is not in the plan", f"{PROG} status --root {rec.root}")
    narr = _latest_job(rec, "narration", t)
    stale = _stale_narration(rec, t)
    if not narr and stale:
        raise Stop(f"{t}: imported narration {', '.join(_used(j) for j in stale)} is stale: it was made "
                   f"from the text before the source was rebased to revision "
                   f"{rec.data['source']['revision_id']}; film never uses it", next_action(rec.root))
    have, missing = _stills_view(rec, t)  # per key: the most recently imported still
    if not narr or not have or missing:
        raise Stop(f"{t} needs imported narration and stills jobs"
                   + _incomplete(rec, "narration", t) + _incomplete(rec, "stills", t)
                   + (f" (no imported still for key(s) {', '.join(missing)})" if have and missing else ""),
                   next_action(rec.root))
    _check_retouches(rec, t, have)
    sources = _stills_sources(have)
    lang = plan["language"]
    scs = films[args.film - 1]["scenes"]
    units = [u for sc in scs for u in voice_units(sc, {"description": ""}, None, lang)]
    accepted = _accept_qc(args, units)
    suspects = _truncation_gate(rec, [(narr, units)], accepted, f"film {t}")
    quality_ = _quality_gate(rec, narr, args, f"film {t}")
    out = rec.root / "film" / t
    out.mkdir(parents=True, exist_ok=True)
    timing, prov = _measured_track(rec, units, narr, out / "narration.wav")
    _write_json(out / "timing.json", {"units": timing, "provenance": prov})
    (out / f"{t}.srt").write_text(film.subtitles(timing, units), encoding="utf-8")
    if args.score:  # the bed never outlasts the narration; the END card follows it
        if not args.score_route:
            raise Stop("--score needs --score-route vcsl or ace-step:<music job id> for the record",
                       "Rerun with --score-route")
        score_info = {"route": _score_route(rec, args.score_route), "sha256": sha256_file(args.score)}
        _check_bed(Path(args.score), timing[-1]["end"], "narration")
        score = out / "score.wav"
        _ff("-i", args.score, "-t", f"{timing[-1]['end']:.3f}", "-ar", 48000, "-ac", 2, score)
    elif args.cues_job:
        cues = sorted(p for p in (rec.root / "music" / args.cues_job).iterdir()
                      if p.suffix.lower() in (".wav", ".flac", ".mp3"))
        if not cues:
            raise Stop(f"music job {args.cues_job} has no imported cues", next_action(rec.root))
        starts = [next(x["start"] for x in timing if x["unit_key"].startswith(sc["scene_id"] + "-"))
                  for sc in scs]
        k = min(len(cues), len(starts))
        bounds = [starts[(i * len(starts)) // k] for i in range(k)]
        bounds[0] = 0.0
        score = mix.arrange_cues(cues[:k], bounds, timing[-1]["end"], out / "score.wav")
        score_info = {"route": _score_route(rec, f"ace-step:{args.cues_job}"),
                      "sha256": sha256_file(score),
                      "cues_sha256": {c.name: sha256_file(c) for c in cues[:k]}}
    else:
        raise Stop("the film needs a score", "Pass --score <bed from earnalism-audiobook-score> "
                   "or --cues-job <imported ACE-Step music job>")
    try:
        m = mix.duck_and_master(out / "narration.wav", score, out / "mix.wav", FILM_LUFS)
    except ValueError as e:
        raise Stop(f"QC failure: {e}", "Re-balance the score bed and rerun film", code=5)
    info = film.assemble(plan["plan"], timing, {k: v["path"] for k, v in have.items()}, out / "mix.wav",
                         Path(args.logo), Path(args.end_card), out / f"{t}.mp4",
                         film=args.film - 1, language=lang)
    for kind, p in (("timing", out / "timing.json"), ("subtitles", out / f"{t}.srt"),
                    ("mix", out / "mix.wav")):
        rec.add_artifact(kind, p, {"target": t})
    art = rec.add_artifact("film", out / f"{t}.mp4", {"target": t, "lufs": m["lufs"],
                                                "true_peak": m["true_peak"], "score": score_info,
                                                "narration_job_id": narr["job_id"],
                                                "stills_job_ids": list(sources),
                                                # a retouched key: {job_id, retouch provenance}
                                                "stills_by_key": {k: ({"job_id": v["job_id"],
                                                                       "retouch": v["retouch"]}
                                                                      if "retouch" in v else v["job_id"])
                                                                  for k, v in have.items()},
                                                "retouched_keys": sorted(k for k, v in have.items()
                                                                         if "retouch" in v),
                                                "suspect_truncated": suspects,
                                                # unit -> sha256 of the redone take used for it
                                                "narration_replaced_units": {
                                                    k: v["sha256"] for k, v in
                                                    prov.get("replaced_units", {}).items()},
                                                "qc_accepted": sorted(accepted),
                                                **({"quality": quality_} if quality_ else {}),
                                                **({"cast": prov["cast"]} if "cast" in prov else {}),
                                                **({"expressive": {k: prov["expressive"][k] for k in
                                                                   ("table_sha256", "tone", "room_tone")}}
                                                   if "expressive" in prov else {}),
                                                **info})
    rec.event("film", "assembled", {"target": t, "duration": info["duration"]})
    print(f"Assembled {out / (t + '.mp4')}: {info['duration']:.1f} s, {m['lufs']:.1f} LUFS, "
          f"TP {m['true_peak']:.1f} dBTP, from narration job {_used(narr)}"
          + "".join(f" (unit {k} from redo {v['job_id']})"
                    for k, v in prov.get("replaced_units", {}).items())
          + " and stills job"
          f"{'s' if len(sources) > 1 else ''} "
          + ", ".join(f"{j} ({len(k)} keys)" for j, k in sources.items())
          + "".join(f"; retouched: {k} ({v['retouch']['path']})" for k, v in have.items()
                    if "retouch" in v)
          + ". Maison video stays held (Stream cost not approved).")
    try:  # advisory here: the film stands; qc and social refuse it below the gate
        _print_film_score(rec, _score_film_art(rec, art))
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as e:
        print(f"Film score not computed ({type(e).__name__}: {e}); run {PROG} film-score {t} --root {rec.root}")


def _line_ends(script, units, timing) -> list:
    """Measured end time of each reel line (a line may hold several sentences/units)."""
    lang = script["language"]
    ends, k = [], 0
    for line in reel.spoken(script):
        k += len(block_parts(line, lang))
        ends.append(timing[k - 1]["end"])
    if k != len(units):
        raise Stop("reel narration units do not match the script lines", "Report this as a bug")
    return ends


def _reel_track(rec, n, script, narr, folder):
    units = voice_units(_reel_scene(script, n), {"description": ""}, None, script["language"])
    timing, prov = _measured_track(rec, units, narr, folder / "narration.wav")
    return units, timing, prov


def _reel_set_script(rec, args, n, t, folder):
    script = _json(args.script)
    try:
        reel.validate_script(script)
    except ValueError as e:
        raise Stop(f"reel script rejected: {e}", "Fix the script per references/reel-recipe.md")
    built = _reel_narration(rec, n, imported=False)
    planned, detail = _plan_event(rec, n)
    if detail is not None:  # R27: re-voicing retires the plan only once none of its batches is active
        live = [j["job_id"] for j in _jobs(rec) if j["kind"] == "reel_clips" and j["target"] == t
                and j["order"] > planned and not _ended(j)]
        if live:
            raise Stop(f"{t} has active reel_clips batch(es) {', '.join(live)} of its shot plan",
                       "Re-voicing: supersede (never ran) or close (ran) each of them first; imported "
                       "clips cannot be retired, so re-voice as a new reel number instead")
    elif built and built["job_id"] not in _misfits(rec):
        raise Stop(f"{t} narration was already built from its script", f"{PROG} status --root {rec.root}")
    _write_json(folder / "script.json", script)
    (folder / "caption.txt").write_text(reel.caption(script, args.hashtags or []) + "\n", encoding="utf-8")
    for kind, name in (("reel_script", "script.json"), ("caption", "caption.txt")):
        rec.add_artifact(kind, folder / name, {"target": t})
    rec.event("reel", "scripted", {"target": t, "shots": "planned from the measured narration"})
    print(f"Reel {n}: script and caption written. Shots are planned after its narration is imported "
          f"and measured ({PROG} reel {n} --plan-shots).")


def _reel_plan_shots(rec, n, t, folder):
    script = _reel_script(rec, n)
    narr = _reel_narration(rec, n)
    if script is None or narr is None:
        raise Stop(f"{t} needs a script and its imported narration before shots are planned",
                   next_action(rec.root))
    if _planned_shots(rec, n)[0] is not None:
        raise Stop(f"{t} shots are already planned; re-planning would desynchronise its stills and clips",
                   f"{PROG} status --root {rec.root}")
    units, timing, prov = _reel_track(rec, n, script, narr, folder)
    seconds = timing[-1]["end"]
    try:
        reel.validate_script(script, narration_seconds=seconds)
    except ValueError as e:
        rec.event("reel", "narration_misfit", {"target": t, "narration_job_id": narr["job_id"],
                                               "narration_seconds": seconds})
        raise Stop(f"QC failure: {e}", next_action(rec.root), code=5)
    clip = colab_jobs.reel_clip_seconds()
    shots = reel.shot_list(script, clip, seconds, _line_ends(script, units, timing))
    _write_json(folder / "shots.json", shots)
    rec.add_artifact("shot_list", folder / "shots.json", {"target": t, "narration_job_id": narr["job_id"]})
    rec.event("reel", "shots_planned", {"target": t, "shots": len(shots), "clip_seconds": clip,
                                        "narration_seconds": seconds, "narration_job_id": narr["job_id"],
                                        "shots_sha256": sha256_file(folder / "shots.json")})
    print(f"Reel {n}: measured narration {seconds:.2f} s -> {len(shots)} shots of {clip:.4f} s "
          f"(last {shots[-1]['seconds']:.2f} s), in batches of at most {colab_jobs.MAX_CLIPS_PER_BATCH}.")


def cmd_reel(args):
    rec = _record(args.root)
    n, t = args.n, f"reel-{args.n}"
    folder = rec.root / "reels" / t
    if args.script:
        return _reel_set_script(rec, args, n, t, folder)
    if args.plan_shots:
        return _reel_plan_shots(rec, n, t, folder)
    script = _reel_script(rec, n)
    if script is None or _plan_event(rec, n)[1] is None:
        raise Stop(f"{t} needs a script, its imported narration and a shot plan", next_action(rec.root))
    shots, planned, narr_id = _bound_plan(rec, n)  # R27: exactly the planned narration
    narr = _find(rec, narr_id)
    reel_units = voice_units(_reel_scene(script, n), {"description": ""}, None, script["language"])
    accepted = _accept_qc(args, reel_units)
    suspects = _truncation_gate(rec, [(narr, reel_units)], accepted, f"reel {t}")
    by_scene, jobs = {}, []
    for j in _clip_jobs(rec, n, planned, imported=True):
        jobs.append(j["job_id"])
        for a in _artifacts(rec, "reel_clip", job_id=j["job_id"]):
            if a["meta"]["scene"] in by_scene:
                raise Stop(f"shot {a['meta']['scene']} has clips in two batches", "Report this as a bug")
            by_scene[a["meta"]["scene"]] = rec.root / a["path"]
    missing = [sh["id"] for sh in shots if sh["id"] not in by_scene]
    if missing:
        raise Stop(f"{t}: no imported clip yet for shot(s) {', '.join(missing)}", next_action(rec.root))
    clips = [by_scene[sh["id"]] for sh in shots]
    _, _, prov = _reel_track(rec, n, script, narr, folder)
    durs = [film._duration(c) for c in clips]
    last = min(durs[-1], shots[-1]["seconds"])
    total = sum(durs[:-1]) + last
    spoken = film._duration(folder / "narration.wav")
    if spoken > total + reel.AUDIO_TOLERANCE_S:
        raise Stop(f"QC failure: narration {spoken:.2f} s is longer than the clips {total:.2f} s; "
                   "narration is never trimmed", "Report this as a bug: shots are planned from it", code=5)
    _ff("-i", folder / "narration.wav", "-af", f"apad=whole_dur={total:.3f}", "-ar", 48000,
        folder / "narration-padded.wav")
    audio, score_info = folder / "narration-padded.wav", None
    if args.score:
        if not args.score_route:
            raise Stop("--score needs --score-route vcsl or ace-step:<music job id> for the record",
                       "Rerun with --score-route")
        score_info = {"route": _score_route(rec, args.score_route), "sha256": sha256_file(args.score)}
        _check_bed(Path(args.score), total, "reel")
        _ff("-i", args.score, "-t", f"{total:.3f}", "-ar", 48000, folder / "score-cut.wav")
        try:
            mix.duck_and_master(audio, folder / "score-cut.wav", folder / "mix.wav", REEL_LUFS)
        except ValueError as e:
            raise Stop(f"QC failure: {e}", "Re-balance the reel score and rerun", code=5)
        audio = folder / "mix.wav"
    try:
        info = reel.assemble(clips, audio, folder / f"{t}.mp4", last_seconds=last)
    except ValueError as e:
        raise Stop(f"QC failure: {e}", "Fix the failing input and rerun", code=5)
    rec.add_artifact("narration_provenance", _write_json(folder / "narration-provenance.json", prov),
                     {"target": t, "narration_job_id": narr["job_id"]})
    rec.add_artifact("reel", folder / f"{t}.mp4", {"target": t, "score": score_info,
                                                   "narration_job_id": narr["job_id"],
                                                   "suspect_truncated": suspects,
                                                   "qc_accepted": sorted(accepted),
                                                   "clip_jobs": jobs, **info})
    rec.event("reel", "assembled", {"target": t, "seconds": info["seconds"]})
    print(f"Assembled {folder / (t + '.mp4')}: {info['seconds']:.1f} s from {len(clips)} clips in "
          f"{len(jobs)} batch(es), {info['lufs']:.1f} LUFS, narration job {_used(narr)}.")


def _assembled_narration(rec, target, artifact):
    """(narration job, its units) an assembled film/reel was built from, or None if unknown."""
    job = _find(rec, artifact["meta"].get("narration_job_id"))
    if job is None:
        return None
    if artifact["kind"] == "reel":
        n = int(target.split("-", 1)[1])
        script = _reel_script(rec, n)
        if script is None:
            return None
        return job, voice_units(_reel_scene(script, n), {"description": ""}, None, script["language"])
    plan = _plan(rec)
    scs = plan["plan"]["films"][int(target.split("-", 1)[1]) - 1]["scenes"]
    return job, [u for sc in scs for u in voice_units(sc, {"description": ""}, None, plan["language"])]


def cmd_qc(args):
    rec = _record(args.root)
    latest = {}
    for a in rec.data["artifacts"]:
        if a["kind"] in ("film", "reel"):
            latest[a["meta"]["target"]] = a
    if not latest:
        raise Stop("nothing assembled yet", next_action(rec.root))
    film_scores = _film_score_gate(rec, args, "qc")  # every film: a current film score >= 80 (or accepted)
    out = rec.root / "qc"
    out.mkdir(exist_ok=True)
    report = {"advisory_only": ["contact sheets need a human/visual check",
                                "ASR comparison not run here"],
              "listening": "unassessed until the owner reviews the package", "items": {}}
    failed = []
    for target, a in sorted(latest.items()):
        video = rec.root / a["path"]
        m = mix.measure(video)
        sheet = qc.contact_sheet(video, out / f"{target}-contact.jpg")
        lufs = REEL_LUFS if a["kind"] == "reel" else FILM_LUFS
        checks = {"loudness": abs(m["lufs"] - lufs) <= LUFS_TOL, "true_peak": m["true_peak"] <= TP_MAX}
        item = {"sha256": sha256_file(video), **m, "contact_sheet": sheet.name}
        if target in film_scores:
            item["film_score"] = film_scores[target]
        if a["kind"] == "reel":
            item["loop_ssim"] = qc.loop_score(video)
            checks["loop_close"] = item["loop_ssim"] >= LOOP_MIN
            # R26: the hook is spoken from 0.0-0.2 s (Parler's leading silence can delay it)
            narration = rec.root / "reels" / target / "narration.wav"
            onset = qc.speech_onset(narration) if narration.is_file() else None
            item["hook_onset_s"] = onset
            checks["hook_onset"] = onset is not None and 0.0 <= onset <= HOOK_ONSET_MAX_S
            checks["size_1080x1920"] = (a["meta"].get("width"), a["meta"].get("height")) == (1080, 1920)
        narration = _assembled_narration(rec, target, a)
        if narration is not None:  # advisory: film/bundle-audio refuse unaccepted ones themselves
            item["suspect_truncated"] = qc.narration_suspects(narration[1],
                                                              _one_dir(rec, narration[0]),
                                                              _voices(rec, narration[0]))
            item["qc_accepted"] = a["meta"].get("qc_accepted", [])
        item["checks"] = {k: "pass" if v else "fail" for k, v in checks.items()}
        failed += [f"{target}:{k}" for k, v in checks.items() if not v]
        report["items"][target] = item
    report["result"] = "fail" if failed else "pass"
    rec.add_artifact("qc_report", _write_json(out / "report.json", report), {"failed": failed})
    rec.event("qc", report["result"], {"failed": failed})
    for target, item in report["items"].items():
        print(f"{target}: " + ", ".join(f"{k} {v}" for k, v in item["checks"].items())
              + f"; contact sheet qc/{item['contact_sheet']} (look at it)")
        if item.get("suspect_truncated"):
            _print_suspects(item["suspect_truncated"], f"{target} (advisory; accepted by the owner: "
                            f"{', '.join(item['qc_accepted']) or 'none'})")
    if failed:
        raise Stop("QC failure: " + ", ".join(failed), next_action(rec.root), code=5)


def _qc_passed(rec) -> bool:
    """The latest qc came after the last film/reel assembly and passed (R26)."""
    events = rec.data["events"]
    last_media = max((i for i, e in enumerate(events)
                      if e["stage"] in ("film", "reel") and e["result"] == "assembled"), default=-1)
    qcs = [(i, e) for i, e in enumerate(events) if e["stage"] == "qc"]
    return bool(qcs) and qcs[-1][0] > last_media and qcs[-1][1]["result"] == "pass"


def cmd_bundle_audio(args):
    if getattr(args, "narration_only", False):  # owner decision 29 Nov 2026; logic in eav/narration_bundle.py
        from eav import narration_bundle
        return narration_bundle.cmd(args)
    rec = _record(args.root)
    plan, src = _plan(rec), _json(rec.root / "source.json")
    lang = plan["language"]
    bundle = Path(args.out)
    if bundle.exists() and any(bundle.iterdir()):
        raise Stop(f"{bundle} is not empty", "Pass a new --out directory")
    scene_film = {}
    for i, f in enumerate(plan["plan"]["films"], 1):
        for sc in f["scenes"]:
            scene_film[sc["scene_id"]] = (i, sc)
    films = [_film_target(i) for i in range(1, len(plan["plan"]["films"]) + 1)]
    if not all(_current_films(rec, t) for t in films) or not _qc_passed(rec):
        raise Stop("bundle-audio needs every film assembled and a passing qc after the last assembly",
                   f"{PROG} qc --root {rec.root}, fix any failure, then the owner's review")
    if args.dry and (args.score_dir or args.score_route):
        raise Stop("--dry excludes --score-dir and --score-route", "Choose one")
    if not args.dry:
        if not args.score_dir:
            raise Stop("Maison audio carries narration with its background score: pass --score-dir "
                       "<dir> holding <unit_id>.wav per chapter (from `earnalism-audiobook-score`), or "
                       "--dry for narration only (recorded in the evidence draft)",
                       "Prepare one score bed per chapter, then rerun bundle-audio --score-dir <dir>")
        if not args.score_route:
            raise Stop("the evidence record must name the score's route and licence: pass --score-route "
                       "vcsl (CC0 VCSL editorial score) or ace-step:<imported music job id> (Apache-2.0)",
                       "Rerun bundle-audio with --score-route")
        args.score_route = _score_route(rec, args.score_route)
        missing = [u["unit_id"] for u in src["units"]
                   if not (Path(args.score_dir) / f"{u['unit_id']}.wav").is_file()]
        if missing:
            raise Stop(f"no chapter score for unit(s) {', '.join(missing)} in {args.score_dir}",
                       "Add <unit_id>.wav for every chapter, or rerun with --dry")
    groups, all_units = [], []
    for i, f in enumerate(plan["plan"]["films"], 1):
        units = [u for sc in f["scenes"] for u in voice_units(sc, {"description": ""}, None, lang)]
        all_units += units
        job = _latest_job(rec, "narration", _film_target(i))
        if job:  # a missing job is refused per chapter below
            groups.append((job, units))
    args.qc_accepted = _accept_qc(args, all_units)
    args.suspect_truncated = _truncation_gate(rec, groups, args.qc_accepted, "bundle-audio")
    args.quality = {job["job_id"]: q for job, _ in groups
                    for q in [_quality_gate(rec, job, args, "bundle-audio")] if q}
    created = not bundle.exists()
    try:
        return _write_audio_bundle(rec, plan, src, lang, bundle, scene_film, args)
    except BaseException:  # the bundle was empty: leave nothing half-written behind
        if created:
            shutil.rmtree(bundle, ignore_errors=True)
        elif bundle.is_dir():
            for child in bundle.iterdir():
                shutil.rmtree(child) if child.is_dir() else child.unlink()
        raise


def _write_audio_bundle(rec, plan, src, lang, bundle, scene_film, args):
    rows, prov_units, job_ids, run_ids = [], {}, set(), []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        bundle.mkdir(parents=True, exist_ok=True)
        for n, unit in enumerate(src["units"], 1):
            anchors = {p["anchor_id"] for p in unit["paragraphs"]}
            mine = [(fi, sc) for fi, sc in scene_film.values() if set(sc["anchor_ids"]) <= anchors]
            films_used = {fi for fi, _ in mine}
            if not mine or len(films_used) != 1:
                raise Stop(f"unit {unit['unit_id']} has no single planned film", "Re-plan the title")
            fi = films_used.pop()
            job = _latest_job(rec, "narration", _film_target(fi))
            if not job:
                raise Stop(f"unit {unit['unit_id']}: narration not imported yet"
                           + _incomplete(rec, "narration", _film_target(fi)), next_action(rec.root))
            job_ids.add(job["job_id"])
            run_ids += [c for c in _chunk_ids(job) if c not in run_ids]  # chunk order
            units, tags, spoken = [], [], {}
            for _, sc in mine:
                vus = voice_units(sc, {"description": ""}, None, lang)
                tg = []
                for b in sc["blocks"]:  # a block's parts with their exact joiners rebuild the block
                    parts = block_parts(b["text"], lang)
                    tg += [b["anchor_id"]] * len(parts)
                    spoken.setdefault(b["anchor_id"], []).append(
                        (vus[len(tg) - len(parts):len(tg)], parts))
                if len(tg) != len(vus):
                    raise Stop(f"scene {sc['scene_id']}: unit/anchor mismatch", "Report as a bug")
                units += vus
                tags += tg
            for p in unit["paragraphs"]:
                said = " ".join("".join(u["text"] + j for u, (_, _, j) in zip(us, parts))
                                for us, parts in spoken.get(p["anchor_id"], []))
                if said != " ".join(p["text"].split()):
                    raise Stop(f"paragraph {p['anchor_id']}: spoken units do not reproduce its text "
                               "exactly", "Refuse; never publish narration that differs from the book")
            chapter = td / f"unit-{n:03d}.wav"
            timing, prov = _measured_track(rec, units, job, chapter)
            master, score_sha = td / f"unit-{n:03d}-master.wav", None
            try:
                if args.dry:  # narration only, same -16 LUFS / -1 dBTP gate
                    mix.master(chapter, master, FILM_LUFS)
                    mastered = "eav.mix.master"
                else:  # R10: narration + best-fit score, ducked, -16 LUFS
                    bed = Path(args.score_dir) / f"{unit['unit_id']}.wav"
                    _check_bed(bed, timing[-1]["end"], f"chapter {unit['unit_id']} narration")
                    score_sha = sha256_file(bed)
                    cut = td / f"unit-{n:03d}-score.wav"
                    _ff("-i", bed, "-t", f"{timing[-1]['end']:.3f}", "-ar", 48000, "-ac", 2, cut)
                    mix.duck_and_master(chapter, cut, master, FILM_LUFS)
                    mastered = "eav.mix.duck_and_master"
            except ValueError as e:
                raise Stop(f"QC failure: {unit['unit_id']}: {e}",
                           "Re-balance that chapter (score bed or narration level) and rerun", code=5)
            mp3 = bundle / f"unit-{n:03d}.mp3"  # stereo keeps the master's measured loudness
            _ff("-i", master, "-ar", 48000, "-ac", 2, "-c:a", "libmp3lame", "-b:a", "96k", mp3)
            dur_ms = round(film._duration(mp3) * 1000)
            segs = []
            for p in unit["paragraphs"]:
                times = [t for t, a in zip(timing, tags) if a == p["anchor_id"]]
                start, end = round(times[0]["start"] * 1000), round(times[-1]["end"] * 1000)
                if end > dur_ms:
                    if end - dur_ms > MP3_END_SLACK_MS:
                        raise Stop(f"{mp3.name}: measured narration ends after the MP3", "Report as a bug")
                    end = dur_ms
                segs.append({"anchor_id": p["anchor_id"], "start_offset_chars": 0,
                             "end_offset_chars": len(p["text"]), "start_ms": start, "end_ms": end})
            rows.append({"unit_id": unit["unit_id"], "mp3": mp3.name, "segments": segs})
            prov_units[unit["unit_id"]] = {
                "narration_job_id": job["job_id"], "wav_sha256": prov["wav_sha256"],
                "chapter_wav_sha256": prov["track_sha256"], "mastered_with": mastered,
                "score_sha256": score_sha,
                "mp3_sha256": sha256_file(mp3), "mp3_duration_ms": dur_ms,
                "encoder": "ffmpeg libmp3lame 96 kbps CBR stereo 48 kHz",
                # gaps between consecutive voice units, [end_ms, next_start_ms]: where the preview may end
                "voice_unit_pauses_ms": [[round(a["end"] * 1000), round(b["start"] * 1000)]
                                         for a, b in zip(timing, timing[1:]) if b["start"] > a["end"]]}
            if "narration_chunk_job_ids" in prov:
                prov_units[unit["unit_id"]]["narration_chunk_job_ids"] = prov["narration_chunk_job_ids"]
            # multi-voice narration: who voiced each unit; expressive: pauses and room tone
            for k in ("cast", "unit_voices", "expressive"):
                if k in prov:
                    prov_units[unit["unit_id"]][k] = prov[k]
            if "replaced_units" in prov:  # units voiced by their redone take (--redo-units)
                prov_units[unit["unit_id"]]["replaced_units"] = prov["replaced_units"]
                run_ids += [v["job_id"] for v in prov["replaced_units"].values()
                            if v["job_id"] not in run_ids]
    ids = sorted(job_ids)
    provenance = {"method": "eav.film.narration_track", "measured_with": "ffprobe",
                  "narration_job_id": ids[0] if len(ids) == 1 else ids, "units": prov_units}
    timing_path = _write_json(bundle / "timing.json", {"units": rows, "provenance": provenance})
    audio = [v["mp3_sha256"] for v in prov_units.values()]
    draft = _write_json(rec.root / "maison" / EVIDENCE_DRAFT, {
        "schema": EVIDENCE_SCHEMA,
        "status": "DRAFT_NOT_APPROVED: complete territories, term per territory, text-source licence "
                  "and cover provenance, then obtain the owner's approval; this CLI never marks clearance",
        "edition_slug": rec.data["title_slug"], "edition_id": rec.data["source"].get("edition_id"),
        "source_revision_id": rec.data["source"]["revision_id"],
        "source_content_sha256": rec.data["source"]["content_sha256"],
        "territories": [], "territories_note": "must equal the active whitelist "
        "(contracts/publication-policy.json / MAISON_PUBLICATION_TERRITORIES)",
        "formats": ["reader", "audio"], "audio_sha256": audio,
        "timing_json_sha256": sha256_file(timing_path), "term_per_territory": {},
        "text_source_licence": None, "cover_provenance": None,
        "generators": [{"model": colab_jobs.NARRATION_REPO, "revision": colab_jobs.NARRATION_REVISION,
                        "licence": "Apache-2.0", "job_ids": list(run_ids),
                        "voice": plan["voice"]["preset_key"]}],
        "dry_narration": bool(args.dry),
        "music": None if args.dry else {
            **_music_licence(args.score_route),
            "mix": "per-chapter score bed, ducked under speech (eav.mix.duck_and_master, -16 LUFS)",
            "score_sha256": {u: v["score_sha256"] for u, v in prov_units.items()}},
        "owner_must_complete": ["territories", "term_per_territory", "text_source_licence",
                                "cover_provenance", "status", "owner_approval"],
        "owner_approval": None,
        "owner_approval_required": {"by": "<who approved>", "at": "<ISO 8601 time>"}})
    rec.add_artifact("evidence_draft", draft, {"bundle": str(bundle), "audio_sha256": audio})
    rec.event("bundle_audio", "drafted", {"bundle": str(bundle), "audio_sha256": audio,
                                          "timing_json_sha256": sha256_file(timing_path),
                                          "suspect_truncated": args.suspect_truncated,
                                          "qc_accepted": sorted(args.qc_accepted),
                                          **({"quality": args.quality} if getattr(args, "quality", None) else {})})
    print(f"Wrote Maison audio bundle {bundle} ({len(rows)} chapter MP3s, measured timing.json with "
          f"provenance) and evidence DRAFT {draft}, from narration job(s) {', '.join(ids)}"
          + (f" (chunks {', '.join(run_ids)})" if sorted(run_ids) != ids else "") + ".")
    print(f"Maison audio: complete and owner-approve the draft, save it under docs/evidence/, then on the "
          f"server: python manage.py attach_audiovisual_audio stage {rec.data['title_slug']} --publisher "
          f"<public_id> --bundle {bundle} --evidence docs/evidence/<file>.json; browser-test the staged "
          "revision, then attach_audiovisual_audio publish --browser-report <report.json>.")


def cmd_preview(args):
    rec = _record(args.root)
    src = _json(rec.root / "source.json")
    chapter = Path(args.bundle) / "unit-001.mp3"
    if not src["units"] or not chapter.is_file():
        raise Stop(f"{chapter} not found", f"{PROG} bundle-audio --root {rec.root} --out <bundle dir>")
    unit_id = src["units"][0]["unit_id"]
    try:  # the narration the bundle's chapter 1 was built from must still be the current one
        used = _json(Path(args.bundle) / "timing.json")["provenance"]["units"][unit_id]["narration_job_id"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Stop(f"{args.bundle}/timing.json does not name chapter 1's narration job ({e})",
                   f"{PROG} bundle-audio --root {rec.root} --out <new bundle dir>")
    job = _find(rec, used)
    current = _latest_job(rec, "narration", job["target"]) if job is not None else None
    if current is None or current["job_id"] != used:
        raise Stop(f"the bundle's chapter 1 was built from narration job {used}, which is not the "
                   f"current narration ({current['job_id'] if current else 'none'}; a retired or "
                   "replaced job is never used)",
                   f"{PROG} bundle-audio --root {rec.root} --out <new bundle dir>, then preview it")
    chapter_prov = _json(Path(args.bundle) / "timing.json")["provenance"]["units"][unit_id]
    keys = set(chapter_prov.get("wav_sha256") or {})
    built = {k: v["sha256"] for k, v in (chapter_prov.get("replaced_units") or {}).items()}
    now = {k: d["sha256"] for k, d in _replacements(rec, current).items() if k in keys}
    if built != now:
        raise Stop(f"the bundle's chapter 1 was built with redone narration take(s) "
                   f"{', '.join(f'{k} ({v[:12]})' for k, v in sorted(built.items())) or 'none'}, but "
                   f"the current ones are {', '.join(f'{k} ({v[:12]})' for k, v in sorted(now.items())) or 'none'}",
                   f"Re-assemble the film and rerun qc, then {PROG} bundle-audio --root {rec.root} "
                   "--out <new bundle dir>, then preview it")
    quality_ = _quality_gate(rec, current, args, "preview")
    out = Path(args.out)
    if out.exists() and any(out.iterdir()):
        raise Stop(f"{out} is not empty", "Pass a new --out directory")
    out.mkdir(parents=True, exist_ok=True)
    try:
        bundle_timing = _json(Path(args.bundle) / "timing.json")
        pauses = (((bundle_timing.get("provenance") or {}).get("units") or {}).get(unit_id) or {}).get(
            "voice_unit_pauses_ms")
        segments = ([{"start_ms": 0, "end_ms": pauses[0][0]}]
                    + [{"start_ms": a[1], "end_ms": b[0]} for a, b in zip(pauses, pauses[1:])]
                    + [{"start_ms": pauses[-1][1], "end_ms": pauses[-1][1] + 1}] if pauses else
                    next((u.get("segments") for u in bundle_timing.get("units") or []
                          if u.get("unit_id") == unit_id), None))
        record = preview.cut_preview(chapter, out / "preview.mp3", unit_id, segments)
    except ValueError as e:
        shutil.rmtree(out, ignore_errors=True)
        raise Stop(f"preview: {e}", "Give chapter 1 narration a pause within its first two minutes",
                   code=5)
    record["source_mp3_sha256"] = sha256_file(chapter)
    record["narration_job_id"] = used
    if quality_:
        record["quality"] = quality_
    path = _write_json(out / "preview.json", record)
    rec.event("preview", "cut", {"sha256": record["sha256"], "duration_ms": record["duration_ms"],
                                 "narration_job_id": used})
    print(f"Wrote preview clip {out / 'preview.mp3'} ({record['duration_ms']} ms, {record['bytes']} bytes) "
          f"from narration job {_used(current)} and measurement record {path}. Server: stage it as a preview_audio asset; its asset_id completes "
          "revision.validation_evidence['audio_preview'].")


def cmd_status(args):
    root = Path(args.root)
    if (root / "record.json").is_file():
        rec = Record.load(root)
        s, title, month = rec.data["source"], rec.data["title_slug"], _month()
        ledger = _ledger(rec, args)
        print(f"{title}: revision {s['revision_id']} ({s['language']}), "
              f"{_title_spent(ledger, rec):.2f} CU spent/reserved for this title (lifetime cap "
              f"{budget.TITLE_CAP:g}), {ledger.spent(None, month):.2f} CU this month (all titles), "
              f"{_remaining(ledger, rec, month):.2f} CU remaining ({month}).")
        print(f"modal: ${ledger.modal_month_usd(month):.2f} of ${budget.MODAL_MONTH_CAP_USD:.2f} "
              f"this month; title: ${ledger.modal_title_usd(title, s.get('edition_id')):.2f} of "
              f"${budget.MODAL_TITLE_CAP_USD:.2f} (UTC month {month}; the CU above are Colab work "
              "only, including Colab work on jobs that later moved to Modal)")
        for j in _jobs(rec):
            closed = next((e["detail"] for e in rec.data["events"] if e["result"] == "closed"
                           and e["detail"].get("job_id") == j["job_id"]), None)
            on_modal = ledger.is_modal_job(j["job_id"])
            spent = (f"{closed['usd']:.2f} USD on Modal + {closed['units']:.2f} CU Colab"
                     if closed and "usd" in closed else f"{closed['units']:.2f} CU" if closed else "")
            state = ("imported" if j["imported"] else "superseded" if j["superseded"]
                     else f"closed (ran, not imported; {spent} settled)" if j["closed"]
                     else "supersede/close unfinished: rerun it" if j["unfinished"]
                     else (f"on Modal ({ledger.colab_units_before_modal(j['job_id']):.2f} CU of "
                           "Colab work kept, rest of the reservation released)") if on_modal
                     else "waiting for Colab")
            if j["retired"]:
                state = f"retired, never used as current ({state})"
            elif j["imported"] and _text_stale(rec, j):
                state = ("imported but STALE: made from the text before the source was rebased to "
                         f"{s['revision_id']}; film, bundle-audio and preview never use it")
            c = j["chunk"]
            part = f" chunk {c['index']}/{c['of']} of {c['group']}" if c else ""
            if j["redo"]:
                part = (f" redo of {j['redo']['source_job_id']} unit(s) "
                        f"{', '.join(j['redo']['unit_keys'])}")
            print(f"  {j['job_id']} {j['kind']} {j['target']}{part}: {state} "
                  f"(forecast {j['forecast_units']:.2f} CU)")
        for g in _logical(rec):
            if "of" in g:
                done = sum(c["imported"] for c in g["chunks"])
                state = ("retired: kept on record, never used as current" if g["retired"] else
                         "complete" if g["imported"] else
                         "dead: superseded" if g["superseded"] else
                         "incomplete: chunk " + ", ".join(map(str, sorted(g["missing"])))
                         + " closed; rebuild it with job --replace-chunk" if g["closed"]
                         else "incomplete")
                print(f"  group {g['job_id']} {g['kind']} {g['target']}: {done} of {g['of']} chunks "
                      f"imported ({state})")
        _status_redos(rec)
        _status_quality(rec)
        _status_cast(rec)
        rebases = [e["detail"] for e in rec.data["events"] if e["stage"] == "rebase_source"
                   and e["result"] == "ok"]
        if rebases:
            d = rebases[-1]
            print(f"  source rebased from {d['old_revision_id']} to {d['new_revision_id']} "
                  f"({len(d['changed_paragraphs'])} paragraph(s) changed: "
                  + (", ".join(f"¶{c['ordinal']}" for c in d["changed_paragraphs"]) or "none")
                  + "): film narration "
                  + ("is rebuilt from the corrected text (`job narration`); " if d["narration_stale"]
                     else "is unaffected (no narrated text changed); ")
                  + "stills and music are kept (text-independent: scene ids and still keys unchanged)")
        targets = list(dict.fromkeys(j["target"] for j in _jobs(rec) if j["kind"] == "stills"))
        for t in targets:  # per-key rule: which imported job supplies each still
            have, missing = _stills_view(rec, t)
            if not have and not missing:
                continue
            print(f"  stills {t}: {len(have)} key(s) supplied (per key, the most recently imported "
                  "non-retired job)" + (f"; no imported still yet for {', '.join(missing)}" if missing else ""))
            for job_id, keys in _stills_sources(have).items():
                print(f"    {job_id}: {', '.join(keys)}")
            for k, v in have.items():
                if "retouch" in v:
                    r = v["retouch"]
                    print(f"    retouched {k}: {r['path']} (from {r['source_path']}; {r['reason']})"
                          + ("" if v["intact"] else " -- MODIFIED or missing since recorded: restore "
                             "it from git or retouch-undo it"))
            for a in _stale_retouches(rec, t):
                m = a["meta"]
                print(f"    stale retouch {m['key']}: {a['path']} was made from {m['source_job_id']}, "
                      "which a newer stills import replaced for that key (not used; retouch the new "
                      "still if it still needs it)")


def _status_cast(rec):
    """The cast in use: from the latest film narration built with one, else what job narration
    would use now (or why it cannot)."""
    path = cast.cast_path(rec.root)
    built = None
    for j in sorted((j for j in _logical(rec) if j["kind"] == "narration" and not j.get("redo")
                     and str(j["target"] or "").startswith("film-") and not j["retired"]),
                    key=lambda j: j["order"]):
        rows, summary = _job_units(rec, j)
        if summary:
            built = (j, rows, summary)
    if built:
        j, rows, c = built
        n = sum(1 for r in rows.values() if r.get("segments"))
        print(f"  cast {_used(j)} {j['target']}: narrator {c['narrator']['speaker']} "
              f"({c['narrator']['gender']}, {c['narrator']['slot']}); characters "
              + (", ".join(f"{k} {v}" for k, v in c["characters"].items()) or "none")
              + f"; {n} segmented unit(s) of {len(rows)}")
    if not path.is_file():
        if not built:
            print("  cast: none (single-voice narration with the plan voice)")
        return
    if not (rec.root / "plan.json").is_file():
        print(f"  cast file {path}: checked against the source once the title is planned")
        return
    try:
        data, _ = _current_cast(rec, _plan(rec))
    except Stop as e:
        print(f"  cast file {path}: STALE or invalid, refused by job narration ({str(e)[:240]})")
        return
    lang = _plan(rec)["language"]
    try:
        c = cast.job_cast(data, cast.load_voices(language=lang), sha256_file(path), language=lang)
    except (KeyError, ValueError) as e:  # VoicesNotChosen is a ValueError
        print(f"  cast file {path}: narrator {data['narrator']['gender']}, "
              f"{len(data['characters'])} character(s), {len(data['units'])} segmented unit(s); "
              f"{e}")
        return
    if not built or built[2]["cast_sha256"] != c["cast_sha256"]:
        print(f"  cast file {path} (next film narration): narrator {c['narrator']['speaker']} "
              f"({c['narrator']['gender']}, {c['narrator']['slot']}); characters "
              + ", ".join(f"{k} {v['speaker']}" for k, v in c["characters"].items())
              + f"; {len(c['segments'])} segmented unit(s)")


def _status_redos(rec):
    """Per narration job: which units a redone take supplies, and redone takes still suspect."""
    jobs = {j["job_id"]: j for j in _jobs(rec)}
    for g in _logical(rec):
        if g["kind"] != "narration" or g.get("redo") or g["retired"]:
            continue
        members = set(_chunk_ids(g))
        replaced = _replacements(rec, g)
        flagged = {}
        for e in rec.data["events"]:
            d = e["detail"]
            if e["stage"] == "narration" and e["result"] in ("unit_replaced", "unit_redo_suspect") \
                    and d.get("source_job_id") in members:
                flagged[d["unit_key"]] = (e["result"], d)  # the latest redo of each unit
        if not replaced and not flagged:
            continue
        print(f"  narration {g['job_id']} {g['target']}: per-unit redo takes (originals kept on disk)")
        for k, d in sorted(replaced.items()):
            print(f"    {k}: uses {d['path']} ({d['seconds']:.2f} s, from {d['job_id']}) in place of "
                  f"{d['original_path']}")
        for k, (result, d) in sorted(flagged.items()):
            redo = jobs.get(d["job_id"]) or {}
            if result == "unit_redo_suspect" and not redo.get("retired"):
                use = replaced[k]["path"] if k in replaced else d["original_path"]
                print(f"    {k}: redone take {d['path']} ({d['seconds']:.2f} s, {d['job_id']}) is still "
                      f"suspect_truncated ({'; '.join(d['suspect']['reasons'])}); {use} stays in use "
                      "and flagged")
            elif result == "unit_replaced" and k not in replaced:
                print(f"    {k}: redo {d['job_id']} retired; back to "
                      f"{_replacements(rec, g).get(k, {}).get('path', d['original_path'])}")


REPO = Path(__file__).resolve().parents[4]
FONTS = {"bn": REPO / "billing" / "fonts" / "MaisonSansBengali.ttf",
         "en": REPO / "billing" / "fonts" / "MaisonSansLatin.ttf"}


def cmd_social(args):
    """Write the posting kit: tagged links, film descriptions, reel posts and quote cards."""
    rec = _record(args.root)
    plan = _plan(rec)
    _film_score_gate(rec, args, "social")  # a film description ships the film: its score passes (or accepted)
    src = _json(rec.root / "source.json")  # the cleared export init copied in (units and text)
    lang, campaign = plan["language"], rec.data["title_slug"]
    url = lambda source, content: social.campaign_url(args.site, src["edition_id"], campaign, source, content)
    out = rec.root / "social"
    links, written = {}, []
    tags = list(reel.REQUIRED_TAGS)
    for n, f in enumerate(plan["plan"]["films"], 1):
        t = _film_target(n)
        art = next((a for a in reversed(rec.data["artifacts"]) if a["kind"] == "film" and a["meta"].get("target") == t), None)
        if art is None:
            continue
        timing = _json(rec.root / "film" / t / "timing.json")["units"]
        units = [u for u in src["units"] if u["unit_id"] in f["unit_ids"]]
        marks = social.chapters(units, f["scenes"], timing)
        music = _music_licence(art["meta"]["score"]["route"])
        credits = [f"Text: {args.author}, public domain in our publishing regions.",
                   "Narration: Earnalism Voice (AI narration).",
                   f"Music: {music['source_and_licence'].split(',')[0]}, {music['licence']}.",
                   "Visuals: AI-generated illustrations."]
        links[f"youtube-{t}"] = url("youtube", t)
        path = out / f"youtube-{t}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(social.film_description(args.title, args.author, links[f"youtube-{t}"], marks, credits, tags),
                        encoding="utf-8")
        written.append((path, {"target": t, "chapters": len(marks)}))
    for folder in sorted((rec.root / "reels").glob("reel-*")) if (rec.root / "reels").is_dir() else []:
        caption = folder / "caption.txt"
        if not (caption.is_file() and (folder / f"{folder.name}.mp4").is_file()):
            continue
        for platform, clickable in (("youtube", True), ("facebook", True), ("instagram", False)):
            key = f"{platform}-{folder.name}"
            links[key] = url(platform, folder.name)
            path = out / f"{key}.txt"
            path.write_text(social.reel_post(caption.read_text(encoding="utf-8"), links[key], clickable), encoding="utf-8")
            written.append((path, {"target": folder.name, "platform": platform}))
    for i, quote in enumerate(args.quote or [], 1):
        text = social.verify_quote(quote, src["units"])
        content = f"quote-{i}"
        links[f"instagram-{content}"] = url("instagram", content)
        path = out / f"{content}.png"
        info = social.quote_card(text, args.author, "theearnalism.com", FONTS.get(lang, FONTS["en"]), FONTS["en"],
                                 path, Path(args.background) if args.background else None, marks=lang != "bn")
        written.append((path, {"target": content, **info}))
    if not written:
        raise Stop("nothing to write: no assembled film, finished reel or --quote yet", next_action(rec.root))
    _write_json(out / "links.json", links)
    written.append((out / "links.json", {"count": len(links)}))
    for path, meta in written:
        rec.add_artifact("social_kit", path, meta)
    rec.event("social", "kit_written", {"files": len(written), "site": args.site})
    print(f"Social kit: {len(written)} file(s) in {out}. Nothing is posted; posting needs the owner's "
          "destination instruction and turning on each platform's AI-content label.")


def _retouch_target(args) -> str:
    given = [x for x in (args.target, args.film, args.reel) if x is not None]
    if len(given) != 1:
        raise Stop("name the still's target exactly once: --target film-NN|reel-N, --film N or --reel N",
                   f"{PROG} {args.command} {args.key} --root {args.root} --film 1 ...")
    if args.film is not None:
        return _film_target(args.film)
    if args.reel is not None:
        return f"reel-{args.reel}"
    if not re.fullmatch(r"film-\d{2,}|reel-\d+", args.target):
        raise Stop(f"--target {args.target!r} is not film-NN or reel-N", "Pass e.g. --target film-01")
    return args.target


def _rel(rec, path) -> str:
    return Path(path).resolve().relative_to(rec.root.resolve()).as_posix()


def _next_retouch_n(rec, key) -> int:
    """n for <key>-<n>.png: one past every recorded retouch of the key (any target) and every
    file already in stills/retouch/, so a number is never reused."""
    taken = [a["meta"]["n"] for a in rec.data["artifacts"]
             if a["kind"] == "still_retouch" and a["meta"].get("key") == key]
    folder = rec.root / "stills" / RETOUCH_DIR
    if folder.is_dir():
        pat = re.compile(re.escape(key) + r"-(\d+)\.png")
        taken += [int(m.group(1)) for p in folder.iterdir() if (m := pat.fullmatch(p.name))]
    return max(taken, default=0) + 1


def cmd_retouch(args):
    """Paint small defects (a bindi dot, an earring, stray lettering) out of the still that
    currently supplies a key, deterministically and at $0; the result supplies that key while
    its source import stays current."""
    from PIL import Image

    from . import retouch

    rec = _record(args.root)
    t = _retouch_target(args)
    redo = (f"{PROG} retouch {args.key} --root {rec.root} --target {t} --region x,y,w,h[:ellipse|rect] "
            "--reason \"<what is removed>\"")
    reason = (args.reason or "").strip()
    if not reason:
        raise Stop("--reason is empty: say what the retouch removes (e.g. \"bindi dot on the "
                   "widow's forehead\")", redo)
    if any(j["job_id"] == RETOUCH_DIR for j in _jobs(rec)):
        raise Stop(f"a job named {RETOUCH_DIR} owns stills/{RETOUCH_DIR}/; retouches cannot be kept apart",
                   "Report this; never retouch into an imported job's folder")
    have = _stills_by_key(rec, t)
    cur = have.get(args.key)
    if cur is None:
        raise Stop(f"{t} has no current still for key {args.key!r} (no imported, non-retired stills "
                   "job supplies it)", next_action(rec.root))
    _check_retouches(rec, t, {args.key: cur})
    try:
        regions = [retouch.parse_region(r) for r in args.region or []]
        src = cur["path"]
        src_sha = sha256_file(src)
        with Image.open(src) as im:
            im.load()
            out_img, method = retouch.retouch(im, regions, retouch.seed_from_sha(src_sha))
    except ValueError as e:
        raise Stop(f"retouch refused: {e}", "Retouch is for small defects only; to change a "
                   "character or the composition, write a new prompt and build a stills job for "
                   "that key (references/film-recipe.md)")
    n = _next_retouch_n(rec, args.key)
    out = rec.root / "stills" / RETOUCH_DIR / f"{args.key}-{n}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f".{out.name}.tmp")
    out_img.save(tmp, format="PNG")
    os.replace(tmp, out)
    prev = cur.get("retouch")
    meta = {"target": t, "key": args.key, "n": n, "source_path": _rel(rec, src),
            "source_sha256": src_sha, "source_job_id": cur["job_id"],
            "source_retouch": prev["path"] if prev else None, "regions": regions,
            "method": method, "output_sha256": sha256_file(out), "reason": reason}
    art = rec.add_artifact("still_retouch", out, meta)
    rec.event("retouch", "applied", {**meta, "path": art["path"]})
    print(f"Retouched {t} key {args.key}: {art['path']} from {meta['source_path']} "
          f"(job {cur['job_id']}{', retouch ' + str(prev['n']) if prev else ''}); {len(regions)} "
          f"region(s), {method['masked_pixels']} px masked, {method['iterations']} iterations"
          f"{'' if method['converged'] else ' (iteration cap reached)'}; sha256 {art['sha256'][:12]}. "
          "It supplies the key while that import stays current; look at it before the film uses it.")


def cmd_retouch_undo(args):
    """Retire the newest current retouch of a key: the key falls back to the retouch before it,
    else to its imported still. Kept on record (artifact, file, events)."""
    rec = _record(args.root)
    t = _retouch_target(args)
    reason = (args.reason or "").strip()
    if not reason:
        raise Stop("--reason is empty: say why the retouch is retired",
                   f"{PROG} retouch-undo {args.key} --root {rec.root} --target {t} --reason \"<why>\"")
    base = _stills_by_key(rec, t, retouched=False).get(args.key)
    chain = [a for a in _retouches(rec, t, args.key) if not a["undone"]
             and base is not None and a["meta"]["source_job_id"] == base["job_id"]]
    if not chain:
        stale = [a["path"] for a in _retouches(rec, t, args.key) if not a["undone"]]
        raise Stop(f"{t} key {args.key!r} has no current retouch"
                   + (f" (stale, already unused: {', '.join(stale)})" if stale else ""),
                   f"{PROG} status --root {rec.root}")
    head = chain[-1]
    rec.event("retouch", "undone", {"target": t, "key": args.key, "path": head["path"],
                                    "n": head["meta"]["n"], "reason": reason})
    now = _stills_by_key(rec, t)[args.key]
    print(f"Retired retouch {head['path']} of {t} key {args.key} (kept on record); the key is now "
          f"supplied by {_rel(rec, now['path'])}.")


COMMANDS = {"init": cmd_init, "plan": cmd_plan, "rebase-source": cmd_rebase_source, "job": cmd_job, "audition": cmd_audition, "import": cmd_import,
            "retouch": cmd_retouch, "retouch-undo": cmd_retouch_undo,
            "supersede": cmd_supersede, "close": cmd_close, "retire": cmd_retire,
            "modal-run": cmd_modal_run, "modal-settle": cmd_modal_settle,
            "modal-request": cmd_modal_request, "r2-upload": cmd_r2_upload,
            "modal-fetch": cmd_modal_fetch, "r2-probe": cmd_r2_probe, "modal-replay": cmd_modal_replay,
            "film": cmd_film, "reel": cmd_reel, "qc": cmd_qc, "status": cmd_status,
            "bundle-audio": cmd_bundle_audio, "preview": cmd_preview, "social": cmd_social,
            "score": cmd_score, "film-score": cmd_film_score}


def _parser():
    p = argparse.ArgumentParser(prog=PROG, description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, **kw):
        s = sub.add_parser(name, **kw)
        s.add_argument("--root", required=True)
        s.add_argument("--ledger", help="init pins it in record.json; later commands refuse any other")
        return s

    s = add("init")
    s.add_argument("source")
    s.add_argument("--slug")
    add("plan").add_argument("--wpm", type=float, default=120)
    s = add("rebase-source")
    s.add_argument("source", help="the corrected export of the same edition")
    s.add_argument("--reason", required=True, help="why the text was corrected (owner approval)")
    s = add("job")
    s.add_argument("kind", choices=colab_jobs.KINDS)
    s.add_argument("--rates", required=True)
    s.add_argument("--spec")
    s.add_argument("--film", type=int, default=1)
    s.add_argument("--reel", type=int)
    s.add_argument("--clause", help="optional appended voice clause, <= 12 words")
    s.add_argument("--job-id")
    s.add_argument("--redo-units", metavar="JOB_ID:UNIT_KEY[,UNIT_KEY...]",
                   help="narration only: redo just those units of an imported film narration job "
                        "(a chunk id for a chunked job) as <job_id>-u<k>, with its own settings; on "
                        "import each take that passes the truncation check replaces the unit's take")
    s.add_argument("--replace-chunk", help="a closed or superseded chunk id: rebuild only its items "
                   "as <chunk id>-r<k>; the group's other chunks are kept")
    s = add("audition")
    s.add_argument("--rates", required=True)
    s.add_argument("--from", dest="source", help="the title (a sibling title root's slug) or the "
                   "cast.json whose story supplies the 3 passages (default: this root's own cast)")
    s.add_argument("--job-id", help="a fresh take of the same passages (default audition-<hash>)")
    s.add_argument("--style-audition", action="store_true",
                   help="the expressive layer instead: 4 of the cast story's own lines (calm "
                   "narration, a sad/fear narration line, two character lines with different "
                   "emotions) in the chosen voices with their composed descriptions, as job "
                   "style-audition-<hash>")
    s = add("import")
    s.add_argument("job_id")
    s.add_argument("--from", dest="source", required=True)
    s.add_argument("--units", type=float, help="the CU Colab shows; for a job run with modal-run: "
                   "only the CU of any Colab run after the move (optional, default 0)")
    s.add_argument("--archive-sha256")
    s = add("modal-run")
    s.add_argument("job_id")
    s.add_argument("--download", help="where the job folder lands (default <root>/modal-downloads)")
    s.add_argument("--dry-run", action="store_true", help="check and print the remote plan and forecast; run nothing")
    s.add_argument("--colab-units", type=float, help="required for a run: the CU Colab already showed "
                   "for this job (0 if it never ran there); they stay on the Colab caps")
    s.add_argument("--request", action="store_true", help="the modal-jobs workflow: run the job's "
                   "request file, reusing its pending row and --colab-units")
    s = add("modal-request")
    s.add_argument("job_id")
    s.add_argument("--colab-units", type=float, help="required: as on modal-run, the CU Colab already "
                   "showed for this job (0 if it never ran there); at most its CU reservation")
    s.add_argument("--abandon", action="store_true", help="refuse a running request that never "
                   "reached Modal (no modal_contacted_at): release its row, restore the reservation")
    s.add_argument("--reason", help="with --abandon: why the run never reached Modal")
    s = add("r2-upload")
    s.add_argument("job_id")
    s.add_argument("--from", dest="source", required=True, help="the downloaded job folder")
    s = add("r2-probe")
    s.add_argument("job_id")
    s = add("modal-replay")
    s.add_argument("job_id")
    s.add_argument("--saved", required=True, help="folder with this run's request.json and ledger.json")
    s = add("modal-fetch")
    s.add_argument("job_id")
    s.add_argument("--into", help="where the job folder lands (default <root>/.downloads/<job_id>)")
    s = add("modal-settle")
    s.add_argument("job_id")
    s.add_argument("--usd", type=float, required=True, help="the amount the Modal dashboard billed")
    s.add_argument("--run", help="the run_id of the row to reconcile (a pending or finished row)")
    s = add("supersede")
    s.add_argument("job_id")
    s.add_argument("--reason", required=True)
    s.add_argument("--group", action="store_true",
                   help="a chunk (or group id): supersede every never-run chunk of its group together")
    s = add("close")
    s.add_argument("job_id")
    s.add_argument("--units", type=float, help="the CU Colab shows the run used; for a job run with "
                   "modal-run: only the CU of any Colab run after the move (optional, default 0)")
    s.add_argument("--reason", required=True)
    s = add("retire")
    s.add_argument("job_id", help="a plain job id or a chunk group id")
    s.add_argument("--reason", required=True, help="what replaced it")
    s.add_argument("--discard-finished", action="store_true",
                   help="owner only: also retire a job whose Modal run finished (ok), giving up its "
                   "paid outputs (re-request or import recovers them instead)")
    for name in ("retouch", "retouch-undo"):
        s = add(name)
        s.add_argument("key", help="the still's key, e.g. s03-2 or shot-04")
        s.add_argument("--target", help="film-NN or reel-N")
        s.add_argument("--film", type=int)
        s.add_argument("--reel", type=int)
        s.add_argument("--reason", required=True,
                       help="what is removed" if name == "retouch" else "why the retouch is retired")
        if name == "retouch":
            s.add_argument("--region", action="append", metavar="X,Y,W,H[:ellipse|rect]",
                           help="in the still's own pixels; repeatable; ellipse by default; each "
                           "<= 3%% of the image, all together <= 6%%")
    s = add("film")
    s.add_argument("--film", type=int, default=1)
    s.add_argument("--logo", required=True)
    s.add_argument("--end-card", required=True)
    s.add_argument("--score")
    s.add_argument("--score-route", help="vcsl or ace-step:<imported music job id>")
    s.add_argument("--cues-job")
    s.add_argument("--accept-qc", metavar="UNIT_KEY,...",
                   help="suspect_truncated narration units the owner listened to and accepts")
    s.add_argument("--accept-score", type=float, metavar="SCORE",
                   help="expressive titles: the exact current narration quality score (below the "
                        "gate) the owner accepts after listening to its flagged lines")
    s = add("reel")
    s.add_argument("n", type=int)
    s.add_argument("--script")
    s.add_argument("--plan-shots", action="store_true",
                   help="plan the shots from the imported, measured reel narration")
    s.add_argument("--score")
    s.add_argument("--score-route", help="vcsl or ace-step:<imported music job id>")
    s.add_argument("--hashtags", nargs="*")
    s.add_argument("--accept-qc", metavar="UNIT_KEY,...",
                   help="assembly: suspect_truncated reel narration units the owner listened to and accepts")
    accept_film = dict(type=float, action="append", metavar="SCORE",
                       help="the exact current film quality score (below the gate, 80) of a film the "
                            "owner reviewed and accepts; repeat per film; recorded")
    add("qc").add_argument("--accept-film-score", **accept_film)
    add("status")
    s = add("bundle-audio")
    s.add_argument("--out", required=True)
    s.add_argument("--score-dir", help="<unit_id>.wav score bed per chapter (default route)")
    s.add_argument("--score-route", help="with --score-dir: vcsl or ace-step:<imported music job id>")
    s.add_argument("--dry", action="store_true", help="narration only; recorded in the evidence draft")
    s.add_argument("--accept-qc", metavar="UNIT_KEY,...",
                   help="suspect_truncated narration units the owner listened to and accepts")
    s.add_argument("--accept-score", type=float, metavar="SCORE",
                   help="expressive titles: the exact current narration quality score (below the "
                        "gate) the owner accepts after listening to its flagged lines")
    s.add_argument("--narration-only", action="store_true", help="owner-approved narration only (no films, qc or score bed): needs maison/narration-only-approval.json naming the current takes; see eav/narration_bundle.py")
    s = add("preview")
    s.add_argument("--bundle", required=True, help="the bundle-audio output holding unit-001.mp3")
    s.add_argument("--out", required=True)
    s.add_argument("--accept-score", type=float, metavar="SCORE",
                   help="expressive titles: the exact current narration quality score (below the "
                        "gate) the owner accepts after listening to its flagged lines")
    s = add("score")
    s.add_argument("job_id", help="the film narration job or chunk group id (a chunk id names its group)")
    s.add_argument("--redo", action="store_true", help="below the gate: build the redo jobs of the "
                   "flagged lines (one job narration --redo-units per chunk)")
    s.add_argument("--rates", help="with --redo: the measured rates.json, as job narration takes")
    s = add("film-score")
    s.add_argument("film_id", help="the assembled film: 1, 01 or film-01")
    s = add("social")
    s.add_argument("--accept-film-score", **accept_film)
    s.add_argument("--site", required=True, help="bare https origin, e.g. https://theearnalism.com")
    s.add_argument("--title", required=True, help="display title exactly as on the edition")
    s.add_argument("--author", required=True)
    s.add_argument("--quote", action="append", help="exact words from the book; one card each")
    s.add_argument("--background", help="an imported still to darken behind quote cards")
    return p


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        COMMANDS[args.command](args)
    except Stop as e:
        print(f"STOP: {e}")
        print(f"Next: {e.next_action}")
        return e.code
    except (OSError, json.JSONDecodeError, subprocess.CalledProcessError) as e:
        print(f"STOP: {type(e).__name__}: {e}")
        print("Next: fix the named file or input and rerun the same command")
        return 2
    except ValueError as e:  # a helper refused its input: report it, never a traceback
        print(f"STOP: {e}")
        print(f"Next: fix the input it names, then rerun; {PROG} status --root {args.root}")
        return 2
    print(f"Next: {next_action(args.root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
