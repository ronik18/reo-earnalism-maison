"""What the planned GPU work needs, for preflight-spend (spec 3.7) and the spend facts of a request (lesson 14 of the
Bengali pilot's 14 Dec 2026 batch). Reads files only; contacts no provider.

  runpod_need(requests_dir, include=None)  the US$ the open RunPod requests are expected to draw, with headroom: each
                                           open request (status requested or running, backend runpod) counts its
                                           `expected_usd` (the measured rate) when it has one, else its
                                           `worst_case_usd`, plus `include` (a request about to be written); the sum
                                           is multiplied by NEED_HEADROOM. None when nothing is planned: a need is
                                           never 0 by default, so preflight-spend with --require runpod then stops on
                                           an unknown need. The worst case stays the ledger reservation; it is not
                                           the balance need (measured 14 Dec 2026: seven parallel edit legs reserved
                                           US$78 between them and drew US$9.7, so a worst-case need would have refused
                                           a batch that the balance of about US$19 covered).
  expected_usd(kind, items, rates)         (US$, basis) at the measured rate of rates.json `runpod_measured`, or None
                                           when the kind has no measured row. The expected figure is what the owner
                                           reads; the worst case is only a reservation.
"""
import json
from pathlib import Path

OPEN = ("requested", "running")
NEED_HEADROOM = 1.25   # the expected figure is an average (145-227 s per edit candidate); a quarter above it
MEASURED_KEY = "runpod_measured"


def open_runpod(requests_dir) -> list:
    """[(job id, US$)] of the open RunPod requests: its expected_usd when recorded, else its worst_case_usd (which every
    open request must carry); an unreadable request is an error, never skipped."""
    out = []
    for p in sorted(Path(requests_dir).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(d, dict):
            raise ValueError(f"{p}: not a request object")
        if d.get("status") in OPEN and d.get("backend") == "runpod":
            usd = d.get("worst_case_usd")
            if isinstance(usd, bool) or not isinstance(usd, (int, float)) or usd < 0:
                raise ValueError(f"{p}: an open RunPod request without a worst_case_usd")
            exp = d.get("expected_usd")
            planned = float(exp) if isinstance(exp, (int, float)) and not isinstance(exp, bool) and exp > 0 else usd
            out.append((d.get("job_id") or p.stem, float(planned)))
    return out


def runpod_need(requests_dir, include=None):
    """(US$ or None, [(job id, US$)]): the open RunPod requests' planned draw, with `include` (job id, US$) added once,
    times NEED_HEADROOM."""
    rows = [r for r in open_runpod(requests_dir) if not include or r[0] != include[0]]
    if include:
        rows.append((include[0], float(include[1])))
    return (round(sum(u for _, u in rows) * NEED_HEADROOM, 6) if rows else None), rows


def items_of(inputs_zip) -> int:
    """The number of items (candidates, for an edit or sheets job) in a built job's inputs.zip job.json."""
    import zipfile
    with zipfile.ZipFile(inputs_zip) as z:
        doc = json.loads(z.read("job.json"))
    return len(doc.get("items") or [])


def expected_usd(kind, items: int, rates: dict):
    row = ((rates or {}).get(MEASURED_KEY) or {}).get(kind)
    if not isinstance(row, dict) or not isinstance(row.get("usd_per_item"), (int, float)):
        return None
    return round(items * float(row["usd_per_item"]), 2), row.get("source") or "measured"
