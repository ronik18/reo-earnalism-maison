"""The reference-v1 model policy (spec 2026-12-14 section 3.1; owner-approved 14 Dec 2026).

A title opts in with `"pipeline": "reference-v1"` in its record.json. A record without the key is the legacy pipeline
and every builder behaves exactly as before. `references/model-policy.json` lists the models each role may use:
plates and sheets Qwen/Qwen-Image, shot stills and fixes Qwen/Qwen-Image-Edit-2511, motion kling-4, veo-3.1-lite,
seedance-2.5 and minimax-h3 (hosted, image-to-video only) plus the camera glide. For such a title the job builders refuse a job by
what it would load (`loads`), not by its kind's name: the policy's refused_loads are FLUX.1-schnell (the stills job),
Wan 2.2 (a film_clips job with clips, every reel_clips job) and SDXL inpainting (the GPU retouch job), each refused
with a PolicyStop that names the policy. A depth-only film_clips job (Depth Anything V2 Small, for the camera glide)
and the local CPU retouch tool load none of them and stay allowed.
"""
import json
from pathlib import Path

PIPELINE = "reference-v1"
POLICY_PATH = Path(__file__).resolve().parents[2] / "references" / "model-policy.json"
POLICY_REF = "references/model-policy.json"
SCHEMA = "eav.model-policy/1"
RECORD_FILE = "record.json"
ROLES = ("sheets", "edit", "motion", "glide")
KIND_ROLES = {"sheets": "sheets", "edit": "edit"}   # GPU job kinds whose model the policy names
MODEL_KEYS = ("model", "repo", "model_repo")
FLUX, WAN, SDXL_INPAINT, DEPTH = "FLUX.1-schnell", "Wan 2.2", "SDXL inpainting", "Depth Anything V2 Small"


class PolicyStop(ValueError):
    """A job the title's pipeline policy refuses (a ValueError, so every builder caller reports it as a Stop)."""


def pipeline_of(root):
    """The title's `pipeline` from <root>/record.json, or None for a legacy title (no key, no root, no record)."""
    if root is None:
        return None
    path = Path(root) / RECORD_FILE
    if not path.is_file():
        return None
    value = json.loads(path.read_text(encoding="utf-8")).get("pipeline")
    return value


def load_policy() -> dict:
    """references/model-policy.json, checked for its schema, pipeline and roles (ValueError otherwise)."""
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    if policy.get("schema") != SCHEMA or policy.get("pipeline") != PIPELINE:
        raise ValueError(f"{POLICY_REF} must carry schema {SCHEMA!r} and pipeline {PIPELINE!r}")
    roles = policy.get("roles")
    if not isinstance(roles, dict) or any(not isinstance(roles.get(r), list) or not roles[r] for r in ROLES):
        raise ValueError(f"{POLICY_REF} must list models for every role: {', '.join(ROLES)}")
    refused = policy.get("refused_loads")
    if not isinstance(refused, dict) or not refused or not all(isinstance(v, str) for v in refused.values()):
        raise ValueError(f"{POLICY_REF} needs refused_loads {{model family: what it makes}}")
    return policy


def allowed(role: str) -> tuple:
    """The models (or, for glide, the method) the policy allows for `role`: sheets, edit, motion or glide."""
    roles = load_policy()["roles"]
    if role not in roles:
        raise ValueError(f"{role!r} is not a role of {POLICY_REF} (roles: {', '.join(sorted(roles))})")
    return tuple(roles[role])


def depth_only(spec) -> bool:
    """A film_clips spec that makes no clip: no items (missing or an empty list) and at least one depth still."""
    spec = spec or {}
    items = spec.get("items")
    return (items is None or items == []) and bool(spec.get("depth_stills"))


def loads(kind: str, spec: dict) -> tuple:
    """The model families a GPU job of `kind` would load (the ones the policy can refuse): stills FLUX.1-schnell,
    retouch SDXL inpainting, reel_clips Wan 2.2, film_clips Wan 2.2 unless it is depth-only (`depth_only`), and always
    Depth Anything V2 Small. A film_clips spec that is not plainly depth-only counts as loading Wan (fail closed).
    Other kinds load nothing the policy names (sheets and edit are checked by role)."""
    if kind == "stills":
        return (FLUX,)
    if kind == "retouch":
        return (SDXL_INPAINT,)
    if kind == "reel_clips":
        return (WAN,)
    if kind == "film_clips":
        return (DEPTH,) if depth_only(spec) else (WAN, DEPTH)
    return ()


def check_job(root, kind: str, spec: dict) -> None:
    """Refuse a job the title's pipeline does not allow (PolicyStop); None when it may be built.

    Legacy titles (no `pipeline` key) are never checked. A reference-v1 title refuses a job by what it would load
    (`loads`): any model family under the policy's refused_loads; and, for a kind whose role the policy names, any
    model in the spec that the role does not list. An unknown pipeline value is refused rather than read as legacy."""
    pipeline = pipeline_of(root)
    if pipeline is None:
        return None
    if pipeline != PIPELINE:
        raise PolicyStop(f"record.json pipeline {pipeline!r} is unknown; the only pipeline policy is {PIPELINE!r} "
                         f"({POLICY_REF}); a legacy title has no pipeline key")
    policy = load_policy()
    refused = policy["refused_loads"]
    for family in loads(kind, spec):
        if family in refused:
            hint = (" A camera glide's depth maps need only a depth-only film_clips job (no items, only "
                    "depth_stills)." if kind == "film_clips" else
                    " A small fix is the local CPU retouch tool (eav retouch) or a Qwen-Image-Edit edit job."
                    if kind == "retouch" else "")
            raise PolicyStop(f"this title runs the {PIPELINE} pipeline: this {kind} job would load {family} "
                             f"({refused[family]}), which {POLICY_REF} refuses; shot stills are Qwen-Image-Edit "
                             f"compositions of the frozen sheets and plates (refpipe-compose) and motion is hosted "
                             f"image-to-video or the camera glide.{hint}")
    role = KIND_ROLES.get(kind)
    if role is None:
        return None
    models = tuple(policy["roles"][role])
    for key in MODEL_KEYS:
        value = (spec or {}).get(key)
        if value is not None and value not in models:
            raise PolicyStop(f"this title runs the {PIPELINE} pipeline: a {kind} job may use only "
                             f"{', '.join(models)} ({POLICY_REF} role {role}), not {value!r}")
    return None
