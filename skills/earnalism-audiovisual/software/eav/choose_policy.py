"""The pick-judge decision rule, read from references/choose-policy.json (schema eav.choose-policy/1).

Weights, the per-dimension floor, the winning margin and the reviewer count live in data, never in code. The file
carries its own `bounds`, which may only narrow the pinned limits of policy_tune.HARD_BOUNDS (a wider one is refused);
a value outside them, `min_reviewers` under 2, `evidence_below` outside the scale, a NaN or Infinity anywhere (a hand
edit; Python's JSON reader accepts both), a missing key or weights that do not sum to 1 is refused with an error naming
the field. Stills drop `motion` and renormalise the remaining weights."""
import json
import math
import os
import tempfile
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "references" / "choose-policy.json"
POLICY_SCHEMA = "eav.choose-policy/1"
DIMENSIONS = ("composition", "anatomy", "period", "identity", "motion", "story")
KINDS = ("still", "clip")
_SUM_TOL = 1e-6


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _validate(doc, path):
    def bad(field, why):
        raise ValueError(f"{path}: {field}: {why}")
    def finite(field, v):
        if _num(v) and not math.isfinite(v):
            bad(field, f"must be a finite number, not {v!r} (NaN and Infinity are refused)")
    if not isinstance(doc, dict):
        bad("policy", "must be a JSON object")
    for key in ("schema", "version", "scale", "weights", "min_dimension", "margin", "min_reviewers",
                "evidence_below", "bounds"):
        if key not in doc:
            bad(key, "missing")
    if doc["schema"] != POLICY_SCHEMA:
        bad("schema", f"must be {POLICY_SCHEMA!r}")
    if not isinstance(doc["version"], int) or isinstance(doc["version"], bool) or doc["version"] < 1:
        bad("version", "must be a positive integer")
    bounds = doc["bounds"]
    if not isinstance(bounds, dict):
        bad("bounds", "must be an object")
    from eav import policy_tune          # the hard limits live there; imported here to avoid an import cycle
    for key in ("margin", "min_dimension", "weight"):
        rng = bounds.get(key)
        for x in rng if isinstance(rng, list) else ():
            finite(f"bounds.{key}", x)
        if not (isinstance(rng, list) and len(rng) == 2 and all(_num(x) for x in rng) and rng[0] <= rng[1]):
            bad(f"bounds.{key}", "must be [low, high] numbers")
        hlo, hhi = policy_tune.HARD_BOUNDS[key]
        if rng[0] < hlo or rng[1] > hhi:       # a file may narrow the pinned limits, never widen them
            bad(f"bounds.{key}", f"{rng} is wider than the pinned limits [{hlo}, {hhi}]")
    scale = doc["scale"]
    for x in scale if isinstance(scale, list) else ():
        finite("scale", x)
    if not (isinstance(scale, list) and len(scale) == 2 and all(_num(x) for x in scale) and scale[0] < scale[1]):
        bad("scale", "must be [low, high] numbers")
    for key in ("margin", "min_dimension", "min_reviewers", "evidence_below"):
        finite(key, doc[key])
        if not _num(doc[key]):
            bad(key, "must be a number")
    if not scale[0] <= doc["evidence_below"] <= scale[1]:
        bad("evidence_below", f"{doc['evidence_below']} is outside the scale [{scale[0]}, {scale[1]}]")
    for key in ("margin", "min_dimension"):
        lo, hi = bounds[key]
        if not lo <= doc[key] <= hi:
            bad(key, f"{doc[key]} is outside its bounds [{lo}, {hi}]")
    if doc["min_reviewers"] < policy_tune.MIN_REVIEWERS_FLOOR or doc["min_reviewers"] != int(doc["min_reviewers"]):
        bad("min_reviewers", f"must be a whole number of at least {policy_tune.MIN_REVIEWERS_FLOOR}")
    weights = doc["weights"]
    if not isinstance(weights, dict) or set(weights) != set(DIMENSIONS):
        bad("weights", f"must have exactly the dimensions {', '.join(DIMENSIONS)}")
    lo, hi = bounds["weight"]
    for dim, w in weights.items():
        finite(f"weights.{dim}", w)
        if not _num(w):
            bad(f"weights.{dim}", "must be a number")
        if not lo <= w <= hi:
            bad(f"weights.{dim}", f"{w} is outside its bounds [{lo}, {hi}]")
    if abs(sum(weights.values()) - 1.0) > _SUM_TOL:
        bad("weights", f"must sum to 1.0, not {sum(weights.values())}")


def load_policy(path: Path | None = None) -> dict:
    """Load and validate the policy (default: references/choose-policy.json beside the package)."""
    path = Path(path) if path is not None else PATH
    try:
        doc = json.loads(path.read_text("utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"{path}: not valid JSON: {e}") from e
    _validate(doc, path)
    return doc


def save_policy(policy: dict, path: Path | None = None) -> Path:
    """Validate `policy`, then replace the file atomically (temp file + os.replace); ValueError and nothing written when invalid.

    Mirror rule: the default file is references/choose-policy.json, which exists twice (skills/earnalism-audiovisual/ and
    .agents/skills/earnalism-audiovisual/). After a change, copy it to the other tree, commit both together, and rerun
    `choose --backtest` (choose-state.json names the policy version and goes stale)."""
    path = Path(path) if path is not None else PATH
    _validate(policy, path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(policy, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


def weights_for(policy: dict, kind: str) -> dict[str, float]:
    """The dimension weights for 'still' (no motion, renormalised to 1) or 'clip' (all six)."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}, not {kind!r}")
    weights = dict(policy["weights"])
    if kind == "still":
        weights.pop("motion")
    total = sum(weights.values())
    return {dim: w / total for dim, w in weights.items()}
