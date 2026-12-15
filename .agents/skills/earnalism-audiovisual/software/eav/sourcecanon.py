"""The source canon pass of an edit spec (batch lesson 19, the Bengali pilot's legs r2-01/02, 14 Dec 2026).

Most failed edit candidates kept a canon fault their SOURCE still already had (Kailas with a full head of hair, a cap
or black eyebrows) while the instruction fixed something else (a passer-by, the hands): the asked fix worked and the
shot still failed canon. So before an edit item is built, its source still is canon-reviewed against the bible for
every character in it (`still-review sheet` / `still-review record` over the source's sha256), and every open fault of
that review is named by the item on that source: listed in its "source_faults" (the defect's detail, or
"<kind>: <detail>") and folded into its instruction, or listed in "source_faults_later" for a second, sequenced edit
job on this job's pick (a job holds one item per still). A deferred fault cannot be lost: the sequenced job's source is
the new candidate, whose own canon review must name it again.

`problems(items, sha_of, review, pipeline)` returns [("S10", message)]:
  - a source with open defects that no item on it lists, on any pipeline;
  - on reference-v1, a source still that was never canon-reviewed (a frozen plate source is canon already: sha_of
    returns None for it, and for a source it cannot resolve, which the builder refuses on its own).
A render defect (one bound to a camera) is not a fault of the still's pixels and is skipped. No bypass flag: a known
fault is fixed or the shot is not edited from that source.
"""

CODE = "S10"


def _faults(rec) -> list:
    return [d for d in (rec or {}).get("defects") or [] if isinstance(d, dict) and not d.get("camera_sha256")]


def _named(item) -> set:
    out = set()
    for f in list(item.get("source_faults") or []) + list(item.get("source_faults_later") or []):
        if isinstance(f, str) and f.strip():
            out.add(" ".join(f.lower().split()))
    return out


def _label(d) -> tuple:
    kind, detail = str(d.get("kind") or "").strip(), str(d.get("detail") or "").strip()
    return " ".join(detail.lower().split()), " ".join(f"{kind}: {detail}".lower().split())


def problems(items, sha_of, review, pipeline) -> list:
    records = (review or {}).get("records") or {}
    by_source, keys = {}, {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        sha = sha_of(it)
        if sha is None:
            continue
        by_source.setdefault(sha, set()).update(_named(it))
        keys.setdefault(sha, []).append(str(it.get("key") or "?"))
    out = []
    for sha, named in by_source.items():
        who = ", ".join(keys[sha])
        rec = records.get(sha)
        if rec is None:
            if pipeline == "reference-v1":
                out.append((CODE, f"{who}: the source still {sha[:12]} has no canon review; review it against the "
                                  "bible for every character in it (still-review sheet, then still-review record) "
                                  "before the edit batch (lesson 19)"))
            continue
        for d in _faults(rec):
            if not (set(_label(d)) & named):
                out.append((CODE, f"{who}: the source still keeps the canon fault \"{d.get('kind')}: "
                                  f"{d.get('detail')}\" ({d.get('severity')}, still-review) that no item on it names; "
                                  "fold the fix into the instruction and list the fault in \"source_faults\", or add "
                                  "a sequenced item on the same source for it (lesson 19)"))
    return out
