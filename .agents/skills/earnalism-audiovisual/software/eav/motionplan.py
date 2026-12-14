"""Hosted-motion roles and the 1-in-10 cap of a reference-v1 film (spec 3.6).

`check(shots, routing)` judges a whole shot list; `check_request(root, request)` judges one hosted clip request
against the title's shot plan and does nothing for a legacy title (record.json without `pipeline: "reference-v1"`).
The rules come from references/tool-routing.json (`roles`, `reference_v1`)."""
import json
from pathlib import Path

PIPELINE = "reference-v1"
POLICY = "references/model-policy.json and references/tool-routing.json"
# hosted.MODELS keys that are a purchase route of a reference_v1 tool, not another model: Veo 3.1 Lite bought with
# ElevenLabs credits is Veo 3.1 Lite (Task R decision, 14 Dec 2026), so it takes that tool's roles and counts in the cap.
TOOL_ALIASES = {"veo-3.1-lite-el": "veo-3.1-lite"}


def _has_motion(shot) -> bool:
    """A hosted shot: a real shot plan marks it `motion: "hosted"`; a request-shaped shot names a tool or a role."""
    return shot.get("motion") == "hosted" or bool(shot.get("motion_tool") or shot.get("motion_role"))


def _limit(share, total: int) -> int:
    """The most hosted shots `total` shots may hold: floor(share * total), never rounded up (share 0 allows none)."""
    return int((share or 0) * total + 1e-9)


def check(shots: list, routing: dict) -> list:
    """[(code, message)]. M1 more than 1 hosted shot in 10; M2 a tool outside reference_v1.tools; M3 a role the tool does
    not take; M4 a hosted shot without a start still (text-to-video is refused)."""
    policy = routing.get("reference_v1") or {}
    roles = routing.get("roles") or {}
    allowed = policy.get("tools") or []
    share = policy.get("max_motion_share", 0.1)
    out = []
    moving = [s for s in shots if _has_motion(s)]
    if len(moving) > _limit(share, len(shots)):
        out.append(("M1", f"{len(moving)} hosted motion shots in {len(shots)}: at most {share:g} of a film's shots "
                          f"({_limit(share, len(shots))} here)"))
    for s in moving:
        n, tool, role = s.get("n"), s.get("motion_tool"), s.get("motion_role")
        if tool not in allowed:
            out.append(("M2", f"shot {n}: motion tool {tool!r} is not one of {', '.join(allowed)}"))
        elif role not in (roles.get(tool) or []):
            out.append(("M3", f"shot {n}: {tool} takes the roles {', '.join(roles.get(tool) or [])}, not {role!r}"))
        if tool and not s.get("start_still"):
            out.append(("M4", f"shot {n}: a hosted clip needs a start still; text-to-video is refused"))
    return out


def _pipeline(root) -> str:
    try:
        return str(json.loads((Path(root) / "record.json").read_text(encoding="utf-8")).get("pipeline") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def _film_plan(root, scene):
    """(shot count of the film holding `scene`, hosted shot numbers by scene) from the approved/draft plans on disk."""
    if not scene:
        return None
    for f in sorted((Path(root) / "film").glob(f"*/shots/{scene}.json")):
        total, hosted = 0, set()
        for p in sorted(f.parent.glob("*.json")):
            if p.name.endswith((".input.json", ".timing.json")):
                continue
            try:
                sp = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for s in sp.get("shots") or []:
                total += 1
                if s.get("motion") == "hosted":
                    hosted.add((sp.get("scene_id", p.stem), s.get("n")))
        return total, hosted
    return None


def check_request(root, request: dict) -> None:
    """Raise ValueError for a hosted clip request a reference-v1 title may not make; a legacy title is not checked.
    request: model (tool), role, start_still (or start_still_sha256), shot, scene, and optionally `shots` (the film's
    shot count, used only when no plan is on disk). A reference-v1 request whose cap cannot be verified (no plan on
    disk and no count) is refused: the check fails safe."""
    if _pipeline(root) != PIPELINE:
        return
    from . import orchestra
    routing = orchestra.load_routing()
    n, tool = request.get("shot"), str(request.get("model") or "").strip().lower()
    tool = TOOL_ALIASES.get(tool, tool)
    shot = {"n": n, "motion_tool": tool, "motion_role": request.get("role"),
            "start_still": request.get("start_still") or request.get("start_still_sha256")}
    problems = [m for c, m in check([shot], routing) if c != "M1"]
    plan = _film_plan(root, request.get("scene"))
    others = 0
    if plan:                       # the plan on disk wins over any count the caller passes
        total = plan[0]
        others = len([h for h in plan[1] if h != (request.get("scene"), n)])
    else:
        total = request.get("shots")
    if not total:
        problems.append(f"cannot verify the hosted-motion cap: no shot plan on disk for scene {request.get('scene')!r} "
                        "and no shot count")
    else:
        share = (routing.get("reference_v1") or {}).get("max_motion_share", 0.1)
        if others + 1 > _limit(share, total):
            problems.append(f"{others + 1} hosted motion shots in {total}: at most {share:g} of a film's shots "
                            f"({_limit(share, total)} here)")
    if problems:
        raise ValueError(f"{PIPELINE} title ({POLICY}): " + "; ".join(problems))
