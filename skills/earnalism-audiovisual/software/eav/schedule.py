"""Parallel job scheduling (spec 3.7). `ready` is pure; `state_of` reads a title root.

state_of reads (a missing or unreadable file reads "todo"; a status is "todo", "running" or "done"):
  owner_sitting_done  <root>/owner-sitting.json, only with content: {"schema": "eav.owner-sitting/1", "quote": <the
                      owner's words, non-empty>, "at": <ISO date>}. A missing, empty or invalid file is not done.
  jobs ledger         <root>/record.json events and artifacts, as cli._jobs reads them: a job is built (artifact kind
                      colab_job, meta job_kind), imported (event import/accepted) or ended (job/superseded, job/closed,
                      job/retired). narration and music: done when every live job of that kind is imported (and one
                      exists), running when a live job is built and not imported, else todo.
  sheets              done when <root>/refs/refs.json (eav.refs/1, L1's frozen picks) holds anchors and plates that all
                      carry a sha256 and no live job of kind "sheets" is unimported; running while a live sheets job is
                      built and not imported; "awaiting_pick" when
                      the sheets job is imported but the owner's picks are not frozen (ready never offers it again and
                      it takes no parallel slot); else todo. (Whether every cast member is frozen is the owner's sitting.)
  scenes              each <root>/film/film-NN/shots/<scene>.json (not .input/.timing): plan_approved = shotplan.
                      require_approved (approval, input and timing bindings unchanged); stills done when every shot
                      with motion != "sketch" has a pick (an artifact of kind stills_pick whose choices hold
                      "<scene>-<n>"), running when a live scene-bound stills/edit job is built and not imported;
                      render done when <root>/film/film-NN/film-NN-<scene>.mp4 exists (cli film --shots --scene).
  running             count of "running" statuses above
"""
import json
from datetime import date
from pathlib import Path

from . import shotplan

SITTING_SCHEMA = "eav.owner-sitting/1"
PICK_KINDS = ("stills", "retouch", "touchup", "edit")


def ready(state: dict, max_parallel: int = 8) -> list:
    """The actions that may start now, in scene order, at most max_parallel - running of them."""
    room = max_parallel - int(state.get("running") or 0)
    out = []
    if not state.get("owner_sitting_done") or room <= 0:
        return out
    for name in ("narration", "sheets", "music"):
        if state.get(name, "todo") == "todo":
            out.append({"action": name, "scene": None})
    sheets_done = state.get("sheets") == "done"
    for scene, s in (state.get("scenes") or {}).items():
        if s.get("plan_approved") and sheets_done and s.get("stills", "todo") == "todo":
            out.append({"action": "stills", "scene": scene})
        elif s.get("stills") == "done" and s.get("render", "todo") == "todo":
            out.append({"action": "render", "scene": scene})
    return out[:room]


def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def sitting_done(root) -> bool:
    d = _json(Path(root) / "owner-sitting.json")
    if not isinstance(d, dict) or d.get("schema") != SITTING_SCHEMA:
        return False
    if not isinstance(d.get("quote"), str) or not d["quote"].strip():
        return False
    try:
        date.fromisoformat(str(d.get("at"))[:10])
    except ValueError:
        return False
    return True


def _jobs(rec) -> list:
    """[{job_id, kind, scene, scenes, imported, ended}] from a record.json document (cli._jobs on the raw file)."""
    events = rec.get("events") or []
    scope = {}
    for e in events:
        if e.get("stage") == "cli" and e.get("result") == "job_target":
            scope[e["detail"]["job_id"]] = e["detail"]
    def ids(stage, *results):
        return {e["detail"].get("job_id") for e in events if e.get("stage") == stage and e.get("result") in results}
    imported, ended = ids("import", "accepted"), ids("job", "superseded", "closed")
    ended |= ids("job", "superseding", "closing")   # an unfinished supersede or close is already ended (cli._jobs)
    for e in events:
        if e.get("stage") == "job" and e.get("result") == "retired":
            ended |= set(e["detail"].get("jobs", []))
    out = []
    for a in rec.get("artifacts") or []:
        m = a.get("meta") or {}
        if a.get("kind") != "colab_job" or not m.get("job_id"):
            continue
        jid, d = m["job_id"], scope.get(m["job_id"], {})
        out.append({"job_id": jid, "kind": m.get("job_kind"), "scene": d.get("scene"), "scenes": d.get("scenes") or [],
                    "imported": jid in imported, "ended": jid in ended})
    return [j for j in out if not j["ended"]]


def _kind_status(jobs, kind) -> str:
    mine = [j for j in jobs if j["kind"] == kind]
    if not mine:
        return "todo"
    if all(j["imported"] for j in mine):
        return "done"
    return "running"


def _sheets_status(root, jobs) -> str:
    """done: refs.json holds anchors and plates, each frozen with a sha256, and no live sheets job is unimported;
    running: a live sheets job (kind "sheets") is built and not imported, or a freeze is still to come for it."""
    mine = [j for j in jobs if j["kind"] == "sheets"]
    if any(not j["imported"] for j in mine):
        return "running"
    refs = _json(Path(root) / "refs" / "refs.json")
    if isinstance(refs, dict) and refs.get("schema") == "eav.refs/1":
        frozen = [e for sec in ("anchors", "plates") for e in (refs.get(sec) or {}).values()]
        if refs.get("anchors") and refs.get("plates") and all(isinstance(e, dict) and e.get("sha256") for e in frozen):
            return "done"
    return "awaiting_pick" if mine else "todo"   # imported candidates wait for the owner's picks: never offered again


def _picked(rec) -> set:
    keys = set()
    for a in rec.get("artifacts") or []:
        if a.get("kind") == "stills_pick":
            keys |= set(((a.get("meta") or {}).get("choices") or {}))
    return keys


def state_of(root) -> dict:
    root = Path(root)
    rec = _json(root / "record.json")
    rec = rec if isinstance(rec, dict) else {}
    jobs = _jobs(rec)
    state = {"owner_sitting_done": sitting_done(root), "narration": _kind_status(jobs, "narration"),
             "sheets": _sheets_status(root, jobs), "music": _kind_status(jobs, "music"), "scenes": {}}
    picked = _picked(rec)
    for plan in sorted(root.glob("film/*/shots/*.json")):
        if plan.name.endswith((".input.json", ".timing.json")):
            continue
        sp = _json(plan)
        if not isinstance(sp, dict):
            continue
        scene, film = sp.get("scene_id", plan.stem), plan.parent.parent
        try:
            shotplan.require_approved(film, scene)
            approved = True
        except (shotplan.NotApproved, OSError, ValueError, KeyError):
            approved = False
        need = [f"{scene}-{s.get('n')}" for s in sp.get("shots") or [] if s.get("motion") != "sketch"]
        if need and all(k in picked for k in need) or not need:
            stills = "done"
        elif any(j["kind"] in PICK_KINDS and not j["imported"] and (j["scene"] == scene or scene in j["scenes"])
                 for j in jobs):
            stills = "running"
        else:
            stills = "todo"
        render = "done" if any(film.glob(f"film-*-{scene}.mp4")) else "todo"
        state["scenes"][scene] = {"plan_approved": approved, "stills": stills, "render": render}
    state["running"] = sum(1 for k in ("narration", "sheets", "music") if state[k] == "running") + sum(
        1 for s in state["scenes"].values() for k in ("stills", "render") if s[k] == "running")
    return state
