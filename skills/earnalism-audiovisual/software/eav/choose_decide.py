"""The pick judge's review schema and decision rule (pure: no writes, no network, no subprocess).

`load_review` reads one reviewer's JSON file and checks it against the blind request it answers. `decide` applies
the rule from the spec and the policy (references/choose-policy.json) to the validated reviews:

- ineligible (certain-fail) candidates are removed: none left is `no_pick_redo`, one left is `only_eligible`
  (no reviews needed);
- otherwise `pick` only when enough distinct reviewers answered, every critic names the same eligible winner, that
  winner is the weighted-score leader, its weakest judged dimension is at least `min_dimension` and its lead over the
  runner-up is at least `margin`; anything else is `needs_owner` and `reasons` names the first failing condition.

A candidate's score is the sum over the judged dimensions of weight * the mean of the critics' scores (a devil's
advocate counts toward `min_reviewers` and may name another winner, but its scores do not enter the mean). A still
does not judge `motion`."""
import json
from dataclasses import dataclass
from pathlib import Path

from eav import choose_policy
from eav.choose_evidence import Candidate

REVIEW_SCHEMA = "eav.choose-review/1"
ROLES = ("critic", "devils_advocate")
_EPS = 1e-9


class ReviewError(ValueError):
    """A review file does not match the request it answers, or the reviews cannot be used."""


@dataclass
class Decision:
    status: str                 # "pick", "needs_owner", "no_pick_redo" or "only_eligible"
    winner: str | None          # a candidate key, only for "pick" and "only_eligible"
    scores: dict                # candidate key -> weighted score (4 dp), eligible candidates only
    margin: float | None        # leader minus runner-up; None with fewer than two scored candidates
    reasons: list               # why: the failing condition for needs_owner, notes otherwise


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _dims(kind: str) -> tuple:
    """The dimensions a review must score for this kind (a still does not judge motion)."""
    return tuple(d for d in choose_policy.DIMENSIONS if not (kind == "still" and d == "motion"))


def load_review(path: Path, request: dict) -> dict:
    """Read and validate one review against `request` (the parsed request.json). Raises ReviewError."""
    path = Path(path)

    def bad(why):
        raise ReviewError(f"{path}: {why}")
    try:
        doc = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError) as e:
        raise ReviewError(f"{path}: cannot read review: {e}") from e
    if not isinstance(doc, dict):
        bad("review must be a JSON object")
    if doc.get("schema") != REVIEW_SCHEMA:
        bad(f"schema must be {REVIEW_SCHEMA!r}")
    if doc.get("request_sha256") != request.get("request_sha256"):
        bad("request_sha256 does not match the request this review should answer")
    if doc.get("scope") != request.get("scope"):
        bad(f"scope {doc.get('scope')!r} is not the request's scope {request.get('scope')!r}")
    if not isinstance(doc.get("reviewer"), str) or not doc["reviewer"].strip():
        bad("reviewer must be a non-empty string")
    if doc.get("role") not in ROLES:
        bad(f"role must be one of {', '.join(ROLES)}")
    runner = doc.get("runner_up_wins_if", "")
    if not isinstance(runner, str):
        bad("runner_up_wins_if must be a string")
    if doc["role"] == "devils_advocate" and not runner.strip():
        bad("a devil's advocate must say in runner_up_wins_if what would make its winner win")
    labels = list(request.get("labels") or [])
    if doc.get("winner") not in labels:
        bad(f"winner {doc.get('winner')!r} is not a label of the request ({', '.join(labels)})")
    lo, hi = request.get("scale", [0, 4])
    below = request.get("evidence_below", 3)
    dims = _dims(request.get("kind", "clip"))
    scores, evidence = doc.get("scores"), doc.get("evidence", {})
    if not isinstance(scores, dict):
        bad("scores must be an object {label: {dimension: int}}")
    if not isinstance(evidence, dict):
        bad("evidence must be an object {label: {dimension: text}}")
    for field, block in (("scores", scores), ("evidence", evidence)):
        for label in block:
            if label not in labels:
                bad(f"{field} names label {label!r}, which is not in the request ({', '.join(labels)})")
    for label in labels:
        row = scores.get(label)
        if not isinstance(row, dict):
            bad(f"scores has no entry for label {label}")
        for dim in dims:
            if dim not in row:
                bad(f"label {label} has no score for dimension {dim}")
            v = row[dim]
            if not _is_int(v) or not lo <= v <= hi:
                bad(f"label {label} dimension {dim}: score {v!r} must be a whole number {lo} to {hi}")
            if v < below:
                text = (evidence.get(label) or {}).get(dim) if isinstance(evidence.get(label), dict) else None
                if not isinstance(text, str) or not text.strip():
                    bad(f"label {label} dimension {dim}: a score under {below} needs evidence "
                        f"(what, and where in the frame or at what time)")
    return doc


def _mean(values) -> float:
    return sum(values) / len(values)


def decide(candidates: list, reviews: list, labels: dict, policy: dict, kind: str) -> Decision:
    """Apply the decision rule. `labels` maps label -> candidate key (labels.private.json["labels"]); `reviews` are
    already validated by `load_review`. Never returns an ineligible candidate as the winner."""
    weights = choose_policy.weights_for(policy, kind)
    eligible = [c for c in candidates if c.eligible]
    if not eligible:
        return Decision("no_pick_redo", None, {}, None,
                        ["every candidate is a certain fail: nothing to pick, redo the shot (see lessons.md)"])
    if len(eligible) == 1:
        only = eligible[0].key
        return Decision("only_eligible", only, {}, None,
                        [f"only one eligible candidate ({only}); no review needed"])

    keys = {c.key for c in eligible}
    all_keys = {c.key for c in candidates}
    by_key = {key: label for label, key in labels.items()}
    for c in eligible:
        if c.key not in by_key:
            raise ReviewError(f"eligible candidate {c.key} has no label in the request")
    names = [r["reviewer"] for r in reviews]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        raise ReviewError(f"reviewer {', '.join(dup)} appears more than once: reviews must be independent")
    for r in reviews:
        for label in list(r.get("scores", {})) + [r.get("winner")]:
            if label not in labels:
                raise ReviewError(f"review by {r['reviewer']} names label {label!r}, which is not in the request")
            if labels[label] not in all_keys:
                raise ReviewError(f"label {label} maps to unknown candidate {labels[label]}")

    critics = [r for r in reviews if r.get("role") == "critic"]
    advocates = [r for r in reviews if r.get("role") == "devils_advocate"]
    reasons = []

    def needs(why):
        return Decision("needs_owner", None, scores, margin, reasons + [why])

    scores, margin = {}, None
    if critics:
        for c in eligible:
            label = by_key[c.key]
            total = 0.0
            for dim, w in weights.items():
                try:
                    total += w * _mean([r["scores"][label][dim] for r in critics])
                except KeyError as e:
                    raise ReviewError(f"a critic review has no score for label {label} dimension {dim}") from e
            scores[c.key] = round(total, 4)
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(ranked) >= 2:
        margin = round(ranked[0][1] - ranked[1][1], 4)

    n_min = int(policy["min_reviewers"])
    if len(reviews) < n_min:
        return needs(f"needs {n_min} independent reviewers (min_reviewers), got {len(reviews)}")
    if not critics:
        return needs("no critic review: a devil's advocate alone cannot score the candidates")
    winners = {r["winner"] for r in critics}
    if len(winners) > 1:
        picks = ", ".join(f"{r['reviewer']} names {r['winner']}" for r in critics)
        return needs(f"critics disagree on the winner ({picks})")
    agreed = next(iter(winners))
    if labels[agreed] not in keys:
        return needs(f"the critics' winner {agreed} is a certain-fail candidate and can never be picked")
    leader = ranked[0][0]
    if labels[agreed] != leader:
        return needs(f"the critics' winner {agreed} is not the weighted-score leader ({by_key[leader]})")
    label = by_key[leader]
    dim_means = {d: _mean([r["scores"][label][d] for r in critics]) for d in weights}
    low_dim = min(dim_means, key=lambda d: (dim_means[d], d))
    if dim_means[low_dim] + _EPS < policy["min_dimension"]:
        return needs(f"the leader's lowest dimension {low_dim} is {round(dim_means[low_dim], 4)}, "
                     f"under min_dimension {policy['min_dimension']}")
    if margin + _EPS < policy["margin"]:
        return needs(f"the lead over the runner-up is {margin}, under the margin {policy['margin']}")
    for r in advocates:
        if r["winner"] != agreed:
            reasons.append(f"devil's advocate {r['reviewer']} argued for {r['winner']}: "
                           f"{r.get('runner_up_wins_if', '').strip()}")
    return Decision("pick", leader, scores, margin, reasons)
