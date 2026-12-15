"""The pick judge's review schema and decision rule (pure: no writes, no network, no subprocess).

`load_review` reads one reviewer's JSON file and checks it against the blind request it answers. `decide` applies
the rule from the spec and the policy (references/choose-policy.json) to the validated reviews:

- ineligible (certain-fail) candidates are removed: none left is `no_pick_redo`, one left is `only_eligible`
  (no reviews needed);
- a single eligible candidate whose gate says "review" is `needs_owner` (nobody compared it with anything, and the
  gate asks for a look): only an eligible candidate with a clean or absent verdict is `only_eligible`;
- otherwise `pick` only when enough distinct critics answered, every critic names the same eligible winner, that
  winner is the weighted-score leader, no reviewer scored it under `min_dimension`, its lead over the runner-up is
  at least `margin`, at least one devil's advocate review is present and, when the winner's gate says "review", a
  reviewer gave evidence about it; anything else is `needs_owner` and `reasons[0]` names the failing condition.

A candidate's score is the sum over the judged dimensions of weight * the mean of the critics' scores. Quorum
(`min_reviewers`) counts critics only; a devil's advocate is an extra voice: it may name another winner and its note
is always recorded, but its scores do not enter the mean. Every critic's and the advocate's own score for the leader
must reach `min_dimension` on every judged dimension. A still does not judge `motion`."""
import json
from dataclasses import dataclass
from pathlib import Path

from eav import choose_policy
from eav.choose_evidence import Candidate

REVIEW_SCHEMA = "eav.choose-review/1"
ROLES = ("critic", "devils_advocate")
SCORE_MAX = 4          # scores are whole numbers 0..SCORE_MAX; pinned to the policy's scale by a test
EVIDENCE_BELOW = 3     # a score under this needs evidence; pinned to the policy's evidence_below by a test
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
    for field in ("request_sha256", "scope"):
        if not isinstance(request.get(field), str) or not request[field].strip():
            bad(f"the request has no {field}")
    if request.get("kind") not in choose_policy.KINDS:
        bad(f"the request has no valid kind (one of {', '.join(choose_policy.KINDS)})")
    if doc.get("request_sha256") != request["request_sha256"]:
        bad("request_sha256 does not match the request this review should answer")
    if doc.get("scope") != request["scope"]:
        bad(f"scope {doc.get('scope')!r} is not the request's scope {request['scope']!r}")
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
    lo, hi, below = 0, SCORE_MAX, EVIDENCE_BELOW
    dims = _dims(request["kind"])
    scores, evidence = doc.get("scores"), doc.get("evidence", {})
    if not isinstance(scores, dict):
        bad("scores must be an object {label: {dimension: int}}")
    if not isinstance(evidence, dict):
        bad("evidence must be an object {label: {dimension: text}}")
    for field, block in (("scores", scores), ("evidence", evidence)):
        for label in block:
            if label not in labels:
                bad(f"{field} names label {label!r}, which is not in the request ({', '.join(labels)})")
    for label, block in evidence.items():     # evidence is {label: {judged dimension: text}}, nothing else
        if not isinstance(block, dict):
            bad(f"evidence for label {label} must be an object {{dimension: text}}")
        for dim, text in block.items():
            if dim not in dims:
                bad(f"evidence for label {label} names {dim!r}, which is not a judged dimension "
                    f"({', '.join(dims)})")
            if not isinstance(text, str):
                bad(f"evidence for label {label} dimension {dim} must be text, not {type(text).__name__}")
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


def _norm(name: str) -> str:
    return name.strip().casefold()


def decide(candidates: list, reviews: list, labels: dict, policy: dict, kind: str) -> Decision:
    """Apply the decision rule. `labels` maps label -> candidate key (labels.private.json["labels"]); `reviews` are
    already validated by `load_review`. Never returns an ineligible candidate as the winner."""
    weights = choose_policy.weights_for(policy, kind)
    keys_seen = list(labels.values())
    for key in sorted({k for k in keys_seen if keys_seen.count(k) > 1}):
        raise ReviewError(f"labels are not one-to-one: more than one label maps to candidate {key}")
    eligible = [c for c in candidates if c.eligible]
    if not eligible:
        return Decision("no_pick_redo", None, {}, None,
                        ["every candidate is a certain fail: nothing to pick, redo the shot (see lessons.md)"])
    if len(eligible) == 1:
        only = eligible[0]
        if only.level == "review":
            return Decision("needs_owner", None, {}, None,
                            [f"the only eligible candidate ({only.key}) needs review ({only.why}); no reviewer "
                             "compares it with another, so the owner decides"])
        return Decision("only_eligible", only.key, {}, None,
                        [f"only one eligible candidate ({only.key}); no review needed"])

    keys = {c.key for c in eligible}
    all_keys = {c.key for c in candidates}
    by_key = {key: label for label, key in labels.items()}
    for c in eligible:
        if c.key not in by_key:
            raise ReviewError(f"eligible candidate {c.key} has no label in the request")
    for field in ("request_sha256", "scope"):
        if len({r.get(field) for r in reviews}) > 1 or any(not r.get(field) for r in reviews):
            raise ReviewError(f"the reviews do not all answer one request: {field} differs or is missing")
    names = [_norm(r["reviewer"]) for r in reviews]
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
    notes = [f"devil's advocate {r['reviewer']} (winner {r['winner']}): {r.get('runner_up_wins_if', '').strip()}"
             for r in advocates]
    scores, margin = {}, None

    def needs(*why):
        return Decision("needs_owner", None, scores, margin, list(why) + notes)

    for c in eligible if critics else []:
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
    if len(critics) < n_min:
        return needs(f"needs {n_min} independent critics (min_reviewers), got {len(critics)}; "
                     f"a devil's advocate does not count")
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
    low = []
    for r in critics + advocates:
        who = "critic" if r["role"] == "critic" else "devil's advocate"
        for dim in weights:
            try:
                v = r["scores"][label][dim]
            except KeyError as e:
                raise ReviewError(f"review by {r['reviewer']} has no score for label {label} dimension {dim}") from e
            if v < policy["min_dimension"]:
                cited = ((r.get("evidence") or {}).get(label) or {}).get(dim, "no evidence given")
                low.append(f"{who} {r['reviewer']} scored the leader {label} {v} on {dim}, under min_dimension "
                           f"{policy['min_dimension']}: {cited}")
    if low:
        return needs(*low)
    if margin + _EPS < policy["margin"]:
        return needs(f"the lead over the runner-up is {margin}, under the margin {policy['margin']}")
    if not advocates:
        return needs("a pick needs at least one devil's advocate review (role devils_advocate), and none answered")
    won = next(c for c in eligible if c.key == leader)
    if won.level == "review":
        cited = [f"{r['reviewer']} {dim}: {txt}" for r in critics + advocates
                 for dim, txt in ((r.get("evidence") or {}).get(label) or {}).items()
                 if dim in weights and isinstance(txt, str) and txt.strip()]
        if not cited:
            return needs(f"the winner {label} needs review ({won.why}) and no reviewer gave evidence about it: "
                         "a gate that asks for a look needs a reviewer's written look at that candidate")
    return Decision("pick", leader, scores, margin, notes)
