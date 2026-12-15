"""Pilot first (lesson 2 of the Bengali pilot's 14 Dec 2026 batch): a GPU edit batch of more than PILOT_OVER candidates is
built only after a pilot job of at most PILOT_MAX shots passed its independent canon review.

An edit spec past PILOT_OVER candidates names its pilot: "pilot": {"job": <an imported, un-ended edit job of this title
with at most PILOT_MAX shots>, "review": <the canon review file, relative to the title root, schema
eav.batch-canon-review/1>}. The review must cover every shot of the pilot job ({items: [{key, job, candidates: [{c,
verdict}]}]}), and at least PASS_RATE of them must have a candidate with verdict "pass". Whether the pilot covers each
instruction kind of the batch (identity head, hand removal, object removal, recolour) is the reviewer's checklist line
(references/reference-pipeline.md), not code. `check` raises ValueError; nothing here reads a network.
"""
import json
import re
from pathlib import Path

PILOT_OVER = 20
PILOT_MAX = 6
PASS_RATE = 0.8   # the plan's pass rate
REVIEW_SCHEMA = "eav.batch-canon-review/1"
_CANDIDATE = re.compile(r"--c\d+$")


def _shots(items) -> set:
    return {_CANDIDATE.sub("", str(i.get("key"))) for i in items or [] if isinstance(i, dict) and i.get("key")}


def check(root, spec: dict, candidates: int, pilot_jobs: dict) -> dict:
    """None when no pilot is needed; else {job, review, passed, shots} of the pilot that clears the batch.
    pilot_jobs: {job id: [its job.json items]} of the title's imported, un-ended edit jobs."""
    if candidates <= PILOT_OVER:
        return None
    p = spec.get("pilot")
    how = (f"build a pilot edit job of at most {PILOT_MAX} shots covering each instruction kind first, have its "
           f"candidates canon-reviewed ({REVIEW_SCHEMA}), then name it in this spec as \"pilot\": "
           "{\"job\": <pilot job>, \"review\": <review file>}")
    if not isinstance(p, dict) or not p.get("job") or not p.get("review"):
        raise ValueError(f"{candidates} candidates is more than {PILOT_OVER}: {how}")
    if p["job"] not in pilot_jobs:
        raise ValueError(f"pilot {p['job']!r} is not an imported, un-ended edit job of this title; {how}")
    shots = _shots(pilot_jobs[p["job"]])
    if not shots or len(shots) > PILOT_MAX:
        raise ValueError(f"pilot {p['job']} has {len(shots)} shots; a pilot has 1 to {PILOT_MAX}")
    path = Path(root) / p["review"]
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"the pilot's canon review {path} cannot be read ({type(e).__name__}); {how}") from None
    if not isinstance(doc, dict) or doc.get("schema") != REVIEW_SCHEMA:
        raise ValueError(f"{path} is not an {REVIEW_SCHEMA} review")
    rows = {str(r.get("key")): r for r in doc.get("items") or [] if isinstance(r, dict) and r.get("job") == p["job"]}
    missing = sorted(shots - set(rows))
    if missing:
        raise ValueError(f"the canon review {p['review']} does not cover pilot shot(s) {', '.join(missing)}")
    passed = sorted(k for k in shots if any(isinstance(c, dict) and c.get("verdict") == "pass"
                                           for c in rows[k].get("candidates") or []))
    if len(passed) < PASS_RATE * len(shots) - 1e-9:
        raise ValueError(f"the pilot {p['job']} passed {len(passed)} of {len(shots)} shots, under {PASS_RATE:.0%}: "
                         "fix the instructions it failed on and pilot again before the batch")
    return {"job": p["job"], "review": p["review"], "passed": len(passed), "shots": len(shots)}
