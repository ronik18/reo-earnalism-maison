"""reference-v1 pictures (spec 2026-12-14 sections 3.2 and 3.3): frozen references and composed shot edits.

- `freeze` records the owner's picks of the sheets job's candidates (anchor sheets, location plates) by sha256 in
  <root>/refs/refs.json, with who picked and the owner's words, and only of a candidate the check line found clean; a
  frozen name is replaced only when asked.
- `compose` turns shot rows into a Qwen-Image-Edit spec (colab_jobs edit kind): the location plate is the source and
  the character anchors (at most colab_jobs.MAX_EDIT_REFS) are the refs, both named {"ref": <frozen name>} so the
  builder resolves them through refs.json and refuses any picture that changed since it was frozen. A shot with no
  cast is a reframe of the plate; a third character is added in a second pass from pass 1's pick (`second_pass`).
- `batches` cuts items into jobs of 40 to 60 shots, never inside a scene.
The prompt guards come from the learned rules (Lane L2's learning/rules.json guards, or guards_for as a function),
per kind and per shot, within the instruction limit.
"""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from . import colab_jobs, lexlint
from .record import Record

SCHEMA = "eav.refs/1"
REFS_DIR, REFS_NAME = "refs", "refs.json"
ANCHOR = re.compile(r"anchor-[a-z0-9]+(?:-[a-z0-9]+)+")      # anchor-<name>-<state>
PLATE = re.compile(r"plate-[a-z0-9]+(?:-[a-z0-9]+)+")        # plate-<location>-<tod>
SHOT_KEY = re.compile(r"(f[0-9]{2})s[0-9]{3}-[1-9][0-9]*")    # f01s007-4: film 01, scene f01s007, shot 4
_PART = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_CAST = 3            # two anchors in pass 1, the third in pass 2 (reference-v1 shot rules: at most 3 faces)
DEFAULT_CANDIDATES = 3
BATCH_LO, BATCH_HI = 40, 60
BASE_NEGATIVE = "extra fingers, fused hands, extra limbs, extra people, text, lettering, watermark"
HANDS = "Hands rest or stay out of frame; every visible hand has five fingers."
SPEC_SCHEMA = "eav.sheets-input/1"


FIX_KINDS = ("touchup", "edit")   # reference fixes of a sheet or plate (target refs) whose clean candidate may be frozen


class RefStop(ValueError):
    """A reference that cannot be used: not frozen, not a recorded image, or changed since it was frozen."""


def path(root) -> Path:
    return Path(root) / REFS_DIR / REFS_NAME


def _empty() -> dict:
    return {"schema": SCHEMA, "anchors": {}, "plates": {}}


def load(root) -> dict:
    """<root>/refs/refs.json, or the empty document when nothing is frozen yet."""
    p = path(root)
    if not p.is_file():
        return _empty()
    doc = json.loads(p.read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA or not isinstance(doc.get("anchors"), dict) \
            or not isinstance(doc.get("plates"), dict):
        raise RefStop(f"{p} is not an {SCHEMA} document ({{schema, anchors, plates}})")
    return doc


def section(name: str) -> str:
    """"anchors" or "plates" for a reference name; RefStop for anything else."""
    if isinstance(name, str) and ANCHOR.fullmatch(name):
        return "anchors"
    if isinstance(name, str) and PLATE.fullmatch(name):
        return "plates"
    raise RefStop(f"{name!r} is neither an anchor (anchor-<name>-<state>) nor a plate (plate-<location>-<tod>)")


def _recorded(record, job, name) -> tuple:
    """(path, recorded sha256, disk bytes) of an image of an imported, un-ended image job; RefStop otherwise."""
    _, files = colab_jobs._imported_images(record)
    if not isinstance(name, str) or Path(name).name != name or (job, name) not in files:
        raise RefStop(f"{job}/{name} is not a recorded image of an imported sheets, stills, retouch, touchup or "
                      "edit job (an ended job's images never count)")
    p, digest = files[(job, name)]
    data = p.read_bytes() if p.is_file() else b""
    if hashlib.sha256(data).hexdigest() != digest:
        raise RefStop(f"{job}/{name} changed since import (sha256 differs from the record's {digest[:12]})")
    return p, digest, data


def _write(root, doc: dict) -> Path:
    p = path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".refs-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(doc, indent=2, sort_keys=True) + "\n")
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return p


CHECK_SCHEMA = "eav.check-candidates/1"   # Lane L2's check line report: <root>/review/check-<job>.json
MAX_QUOTE = 2000


def check_report(root, job: str) -> Path:
    return Path(root) / "review" / f"check-{job}.json"


SIGNED_OFF_SEVERITIES = ("medium", "low")   # what the owner's sign-off may carry; anything else is never frozen
NEVER_SIGNED_OFF = ("heal_ground", "fix_outside")   # checkline.FIX_DETECTORS: the mask and heal rules take no sign-off


def _signed_off(root, job: str, fname: str, digest: str, rows: list) -> dict:
    """What the owner's sign-off by name carries for a candidate the check line does not call clean (owner, 16 Dec 2026:
    "No high defect, you sign off"). A reviewer must have looked at this very picture (review/still-review.json holds a
    record of its sha256) and recorded no defect above medium; a picture nobody reviewed is never frozen. Returns
    {"defects": the reviewer's medium and low defects, "machine": the check line's own rows that did not pass
    (fail:<detector>, unreviewed:<detector>)}, listed at the freeze and kept in refs.json. RefStop on a high, critical
    or unknown severity, on a mask or heal row (those take no sign-off), and when the check report and the review
    record disagree."""
    from . import stillreview
    again = f"run the check line again (check-candidates --job {job})"
    try:
        rec = stillreview.load(root)["records"].get(digest)
    except (OSError, ValueError) as e:
        raise RefStop(f"{job}/{fname}: the still review cannot be read ({e}); a sign-off needs a reviewer's record") from None
    if not isinstance(rec, dict):
        raise RefStop(f"{job}/{fname} was not reviewed (no record of {digest[:12]} in review/still-review.json); a "
                      "picture nobody looked at is never frozen, with or without a sign-off")
    found = [d for d in (rec.get("defects") or []) if isinstance(d, dict)]
    if len(found) != len(rec.get("defects") or []):
        raise RefStop(f"{job}/{fname}: its review record holds a defect that is not an object; a sign-off needs a "
                      "readable record")
    worst = sorted({str(d.get("severity")) for d in found if d.get("severity") not in SIGNED_OFF_SEVERITIES})
    if worst:
        raise RefStop(f"{job}/{fname}: the reviewer recorded {', '.join(worst)} defect(s) ("
                      + "; ".join(f"{d.get('severity')} {d.get('kind')}" for d in found
                                  if d.get("severity") not in SIGNED_OFF_SEVERITIES)
                      + "); the owner's sign-off covers medium and low defects only: fix the sheet or pick another")
    machine = []
    for r in sorted({str(r) for c in rows for r in (c.get("reasons") or [])}):
        parts = r.split(":")
        if parts[0] in ("fail", "unreviewed") and len(parts) == 2 and parts[1] not in NEVER_SIGNED_OFF + ("review",):
            machine.append(r)
        elif parts[0] == "review" and len(parts) >= 3 and parts[1] in SIGNED_OFF_SEVERITIES:
            continue   # the reviewer's own defect: listed from the review record
        elif len(parts) == 2 and parts[1] in NEVER_SIGNED_OFF:
            raise RefStop(f"{job}/{fname}: {r} on the check line; the mask and heal rules take no sign-off")
        else:
            raise RefStop(f"{job}/{fname}: the check line report says {r}, which its review record does not bear out; "
                          f"{again}")
    if not found and not machine:
        raise RefStop(f"{job}/{fname} is not clean on the check line and neither its report nor its review record "
                      f"says why; {again}")
    return {"defects": [{k: d[k] for k in ("severity", "kind", "detail") if d.get(k) is not None} for d in found],
            "machine": machine, "reviewer": rec.get("reviewer"), "reviewed_at": rec.get("at")}


def _not_reviewed_worse_since(root, job: str, fname: str, digest: str) -> None:
    """The check report is a stored file: a defect a reviewer recorded on this very picture after it was written is not
    in it. A candidate the report calls clean is frozen only while its review record, read now, holds no defect above
    low (the check line's own rule); RefStop otherwise, and when the review cannot be read (final review, 16 Dec 2026)."""
    from . import stillreview
    try:
        rec = stillreview.load(root)["records"].get(digest)
    except (OSError, ValueError) as e:
        raise RefStop(f"{job}/{fname}: the still review cannot be read ({e}); nothing is frozen on an unreadable "
                      "review") from None
    worse = [d for d in ((rec or {}).get("defects") or []) if not isinstance(d, dict) or d.get("severity") != "low"]
    if worse:
        raise RefStop(f"{job}/{fname}: a reviewer recorded "
                      + ", ".join(f"{d.get('severity')} {d.get('kind')}" if isinstance(d, dict) else "an unreadable defect"
                                  for d in worse)
                      + f" on this picture after the check line report was written; run the check line again "
                        f"(check-candidates --job {job})")


def _clean_check(root, job: str, fname: str, digest: str, signoff: bool = False) -> tuple:
    """(report, signed_off). The check line report that calls this very candidate (file and sha256) clean, with None;
    or, with `signoff` (the owner named this sheet for sign-off), the report and what the sign-off carries
    (`_signed_off`). RefStop otherwise."""
    p = check_report(root, job)
    how = f"run the check line on it first (check-candidates --job {job}) and freeze a clean candidate"
    if not p.is_file():
        raise RefStop(f"{job}/{fname} has no check line report (review/{p.name} is missing); {how}")
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        raise RefStop(f"{p} is not readable JSON; {how}") from None
    if not isinstance(doc, dict) or doc.get("schema") != CHECK_SCHEMA or doc.get("job") != job \
            or not isinstance(doc.get("candidates"), list):
        raise RefStop(f"{p} is not an {CHECK_SCHEMA} report of {job}; {how}")
    rows = [c for c in doc["candidates"] if isinstance(c, dict) and c.get("file") == fname]
    if not rows:
        raise RefStop(f"{job}/{fname} is not in the check line report {p.name}; {how}")
    same = [c for c in rows if c.get("sha256") == digest]
    if not same:
        raise RefStop(f"{job}/{fname}: the check line report saw another picture (its sha256 differs from the "
                      f"record's {digest[:12]}); {how}")
    if any(c.get("clean") is True for c in same):
        _not_reviewed_worse_since(root, job, fname, digest)
        return p, None
    if not signoff:
        why = ", ".join(str(r) for c in same for r in (c.get("reasons") or [])) or "not clean"
        raise RefStop(f"{job}/{fname} is not clean on the check line ({why}); a reference is frozen only from a "
                      "clean candidate, or, when a reviewer looked and recorded no high or critical defect, with the "
                      "owner's sign-off of this sheet by name (refpipe-freeze --signoff NAME)")
    return p, _signed_off(root, job, fname, digest, same)


def _mask_holds(root, record, job: str, fname: str, file: Path, digest: str):
    """The mask rule at the last stage before a reference is fixed. A candidate of an edit job whose item carries a
    mask is compared again, on the very bytes being frozen, with its source from the job's inputs.zip (importcheck.
    mask_outside: exact, every channel, as decoded). When the zip is not in this checkout (it is built for the run and
    kept in the exchange), the import check's own row for this very sha256 stands in, and only a report of the current
    check_version counts. Returns {"verdict": "pass", "mask_sha256", "check_version", "how"} for a masked item, None
    for an item without a mask; RefStop (and one mask_leak row of the defect ledger, stage "freeze") when a pixel
    outside the mask differs or neither comparison can be made. Nothing overrides it."""
    import io
    import zipfile

    from PIL import Image

    from . import importcheck
    art = next((a for a in record.data["artifacts"]
                if a["kind"] == "colab_job" and a["meta"].get("job_id") == job and a["meta"].get("inputs_zip")), None)
    stem = Path(fname).stem
    leak, source_sha, how = None, None, "inputs.zip"
    try:
        if art is None:
            raise OSError("the record holds no inputs.zip for the job")
        z, items = importcheck._items(Path(root) / art["meta"]["inputs_zip"])
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        doc = importcheck.load(root, job)
        row = importcheck.by_sha(doc).get(digest) if (doc or {}).get("check_version") == importcheck.CHECK_VERSION else None
        if row is None:
            raise RefStop(f"{job}/{fname}: the job's inputs.zip cannot be read ({type(e).__name__}: {e}) and "
                          f"review/import-check-{job}.json holds no current row for this file; a reference fix is "
                          "frozen only when its mask was checked: put the job's inputs.zip back (it is in the exchange) "
                          "and run the import check again") from None
        if row.get("mask_outside") is None:
            if row.get("masked"):   # a masked edit whose comparison was never made is not "no mask"
                raise RefStop(f"{job}/{fname}: review/import-check-{job}.json says this is a masked edit and holds no "
                              "comparison outside the mask for it; put the job's inputs.zip back (it is in the "
                              "exchange) and run the import check again")
            return None
        leak, source_sha, how = row["mask_outside"], row.get("source_sha256"), f"review/import-check-{job}.json"
    else:
        with z:
            item = items.get(stem)
            if item is None:
                raise RefStop(f"{job}/{fname} is not an item of the job's inputs.zip; a reference fix is frozen only "
                              "when its mask can be checked")
            if item.get("mask") is None:
                return None
            try:
                data = z.read(item["source"])
                source_sha = hashlib.sha256(data).hexdigest()
                with Image.open(file) as cand, Image.open(io.BytesIO(data)) as src:
                    leak = importcheck.mask_outside(cand, src, item["mask"])
            except (OSError, KeyError, TypeError, ValueError) as e:
                leak = {"verdict": "unreviewed",
                        "detail": f"the candidate or its source cannot be read ({type(e).__name__}: {e})"}
    if leak.get("verdict") != "pass":
        model = next((a["meta"].get("model") for a in record.data["artifacts"]
                      if a["meta"].get("job_id") == job and isinstance(a["meta"].get("model"), dict)), None)
        importcheck.record_leak(root, importcheck.leak_row(job, stem, digest, leak, "freeze", None, source_sha, model))
        what = (f"{leak.get('pixels')} pixel(s) outside its mask differ from the source (largest difference "
                f"{leak.get('max_diff')})" if leak.get("pixels") else leak.get("detail") or "the mask check did not pass")
        raise RefStop(f"{job}/{fname}: {what}; a masked fix is frozen only when every pixel outside its mask is the "
                      "source's (rerun the item; recorded in learning/defects.jsonl)")
    return {"verdict": "pass", "mask_sha256": (leak.get("mask") or {}).get("sha256"),
            "check_version": importcheck.CHECK_VERSION, "how": how}


def precision_problem(record, job: str):
    """Why an edit job's candidates are not frozen as references, or None when its manifest records a bf16 run of the
    transformer (the model block's transformer_precision, which the importer copies onto every candidate). Measured
    15 Dec 2026: a masked reference-fix batch run 4-bit on an L4 kept every pixel outside its masks and came out grainy
    inside them on 18 of 18 candidates; a frozen reference is canon for every shot made from it. Fail closed (audit of
    16 Dec 2026): a manifest that records no precision (a notebook from before the cell recorded it, or a job the
    record holds no manifest for) cannot be shown to be a bf16 run and is judged like a quantized one. For edit jobs
    only: a sheets candidate frozen directly and a touch-up have no transformer precision to record. The freeze
    refuses on it (`_full_precision`); import and exchange-collect print it as a warning and import all the same."""
    model = next((a["meta"].get("model") for a in record.data["artifacts"]
                  if a["meta"].get("job_id") == job and isinstance(a["meta"].get("model"), dict)), None)
    precision = (model or {}).get("transformer_precision")
    again = "build the fix again with \"min_vram_gib\": 70 and run it on a GPU with at least 70 GiB"
    if precision is None:
        return ("the edit job's manifest records no transformer precision (it ran on a notebook from before the cell "
                "recorded it, or the record holds no manifest of the run), so it cannot be shown to be a bf16 run; a "
                f"reference is frozen only from a bf16 run: {again}")
    if precision != "bf16":
        return (f"the edit job ran the model at {precision} on {(model or {}).get('gpu')}, not bf16; a reference is "
                f"frozen only from a bf16 run (a quantized run came out grainy inside the mask): {again}")
    return None


def _full_precision(record, job: str, fname: str) -> None:
    """Refuse a reference fix unless its edit job's manifest records a bf16 run (`precision_problem`)."""
    problem = precision_problem(record, job)
    if problem:
        raise RefStop(f"{job}/{fname}: {problem}")


def _attestation(by, quote) -> tuple:
    if not isinstance(by, str) or not by.strip():
        raise RefStop("freeze needs --by: who picked (the owner's picks stay the owner's)")
    if not isinstance(quote, str) or not quote.strip() or len(quote) > MAX_QUOTE:
        raise RefStop(f"freeze needs --quote: the owner's own words choosing these picks (1 to {MAX_QUOTE} "
                      "characters)")
    return by.strip(), quote.strip()


def freeze(root, picks: dict, by: str = None, quote: str = None, replace=False, signoff=()) -> Path:
    """Freeze the owner's picks: {name: {"job", "file"}} -> refs/refs.json {name: {job, file, sha256, by, quote,
    check}}.

    `by` (who picked) and `quote` (the owner's words) are required and recorded in each entry and in the
    refs/frozen event. Each pick must be a candidate of that very sheet or plate (<name>--c<N>.png) in an imported
    sheets job, or in a reference fix of one (a touchup or edit job whose target is "refs": a healed plate, a masked
    edit of an anchor; owner 15 Dec 2026), unchanged since import, that the check line (Lane L2's
    review/check-<job>.json) found clean with the same sha256; a masked edit is also compared with its source once more
    (`_mask_holds`: exact outside the mask, or no freeze). A frozen name keeps its pick unless `replace` is True (or names it); freezing the same pick again
    keeps the pick and records the new attestation. All or nothing: on any refusal refs.json is left as it was.

    `signoff` names the picks the owner signs off although the check line does not call them clean (owner, 16 Dec
    2026): a reviewed candidate with no defect above medium (`_signed_off`). What the sign-off carries is kept in the
    entry ("signed_off") and in the refs/frozen event. A name not in `signoff` still needs a clean candidate; the mask
    and precision checks of an edit are the same with and without it."""
    root = Path(root)
    by, quote = _attestation(by, quote)
    if not isinstance(picks, dict) or not picks:
        raise RefStop("picks must be a non-empty {name: {job, file}}")
    signoff = set(signoff or ())
    if signoff - set(picks):
        raise RefStop(f"--signoff names {', '.join(sorted(signoff - set(picks)))}, which the picks do not hold; a "
                      "sign-off is of a pick, by its name")
    carried = {}
    record = Record.load(root)
    jobs, _ = colab_jobs._imported_images(record)
    doc = load(root)
    allowed = set(picks) if replace is True else set(replace or ())
    for name, pick in picks.items():
        sec = section(name)
        if not isinstance(pick, dict) or set(pick) - {"job", "file"}:
            raise RefStop(f"the pick of {name} must be {{job, file}}, not {pick!r}")
        job, fname = pick.get("job"), pick.get("file")
        file, digest, _ = _recorded(record, job, fname)
        kind, target = jobs[job]
        if not (kind == "sheets" or (kind in FIX_KINDS and target == colab_jobs.SHEETS_TARGET)):
            raise RefStop(f"{name}: {job} is a {kind} job of {target}; references are frozen from sheets jobs and from "
                          f"{' or '.join(FIX_KINDS)} jobs of {colab_jobs.SHEETS_TARGET} (reference fixes) only")
        if colab_jobs.CANDIDATE_SUFFIX.sub("", Path(fname).stem) != name:
            raise RefStop(f"{name}: {fname} is another sheet's or plate's file")
        report, signed = _clean_check(root, job, fname, digest, signoff=name in signoff)
        if signed is not None:
            carried[name] = signed
        _full_precision(record, job, fname) if kind == "edit" else None
        held = _mask_holds(root, record, job, fname, file, digest) if kind == "edit" else None
        entry = {"job": job, "file": fname, "sha256": digest}
        old = doc[sec].get(name)
        if old is not None and {k: old.get(k) for k in entry} != entry and name not in allowed:
            raise RefStop(f"{name} is frozen to {old['job']}/{old['file']} ({old['sha256'][:12]}); a new pick "
                          "replaces it only with replace (refpipe-freeze --replace NAME)")
        doc[sec][name] = {**entry, "by": by, "quote": quote, "check": report.relative_to(root).as_posix(),
                          **({} if held is None else {"mask_check": held}),
                          **({} if signed is None else {"signed_off": signed})}
    out = _write(root, doc)
    record.event("refs", "frozen", {"names": sorted(picks), "by": by, "quote": quote,
                                    "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                                    **({"signed_off": carried} if carried else {})})
    return out


BIBLE = Path("specs") / "world-bible.json"


def bible_id(who: str, chars) -> str:
    """The world-bible character id an anchor's <who> names: the id itself, or the id without its underscores (an anchor
    name has none: anchor-oldhero-winter is old_hero); None when the bible has no such character."""
    if not isinstance(chars, dict):
        return None
    if who in chars:
        return who
    return next((c for c in sorted(chars) if str(c).replace("_", "") == who), None)


def bind_bible(root, repo) -> list:
    """Name the frozen anchors in the world bible (lesson 6 of 14 Dec 2026: an anchor is the owner's frozen pick): for
    every character with a frozen anchor-<who>-<state>, characters[who].anchor_files[state] = {path (repo-relative),
    sha256, ref} and characters[who].anchor_file = the state named by its "default_state", else its first frozen state.
    A character the bible does not have is listed, never added. Returns [(who, state)] bound; writes nothing when the
    bible is missing or nothing changes."""
    root, repo = Path(root), Path(repo).resolve()
    bp = root / BIBLE
    if not bp.is_file():
        return []
    bible = json.loads(bp.read_text(encoding="utf-8"))
    chars = bible.get("characters") if isinstance(bible, dict) else None
    if not isinstance(chars, dict):
        raise RefStop(f"{bp} has no characters object: the frozen anchors cannot be named in it")
    record = Record.load(root)
    bound, missing = [], []
    for name in sorted(load(root)["anchors"]):
        short, state = _who(name), name[len("anchor-") + len(_who(name)) + 1:]
        ref = resolve(root, name, record)
        who = bible_id(short, chars)
        if who is None or not isinstance(chars[who], dict):
            missing.append(short)
            continue
        p, _, _ = _recorded(record, ref["job"], ref["file"])
        entry = {"path": p.resolve().relative_to(repo).as_posix(), "sha256": ref["sha256"], "ref": name}
        chars[who].setdefault("anchor_files", {})[state] = entry
        bound.append((who, state))
    for who in sorted({w for w, _ in bound}):
        files = chars[who]["anchor_files"]
        state = chars[who].get("default_state") if chars[who].get("default_state") in files else sorted(files)[0]
        chars[who]["anchor_file"] = {k: files[state][k] for k in ("path", "sha256")}
    if missing:
        raise RefStop(f"frozen anchors of {', '.join(sorted(set(missing)))} name no character of {bp}: add the "
                      "character to the bible (its id is the anchor's <who>), then freeze again")
    text = json.dumps(bible, indent=1, ensure_ascii=False) + "\n"
    if bound and text != bp.read_text(encoding="utf-8"):
        tmp = bp.with_suffix(".json.tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, bp)
    return bound


def resolve(root, name: str, record=None) -> dict:
    """{name, job, file, sha256, data} of a frozen reference whose picture is unchanged: the frozen sha256, the
    record's and the file's must all agree (RefStop names the reference otherwise)."""
    sec = section(name)
    entry = load(root)[sec].get(name)
    if not isinstance(entry, dict):
        raise RefStop(f"{name} is not frozen in refs/refs.json; freeze the owner's pick first (refpipe-freeze)")
    record = record or Record.load(root)
    try:
        _, digest, data = _recorded(record, entry.get("job"), entry.get("file"))
    except RefStop as e:
        raise RefStop(f"{name}: {e}") from None
    if digest != entry.get("sha256"):
        raise RefStop(f"{name}: {entry['job']}/{entry['file']} sha256 {digest[:12]} differs from the frozen "
                      f"{str(entry.get('sha256'))[:12]}; it changed since it was frozen (freeze again with replace)")
    return {"name": name, "job": entry["job"], "file": entry["file"], "sha256": digest, "data": data}


def anchor_name(cast: str) -> str:
    """A cast entry as its anchor name: "hero-winter" or "anchor-hero-winter" -> "anchor-hero-winter"."""
    if not isinstance(cast, str) or not cast:
        raise RefStop(f"a cast entry must be an anchor name, not {cast!r}")
    name = cast if cast.startswith("anchor-") else "anchor-" + cast
    if not ANCHOR.fullmatch(name):
        raise RefStop(f"cast {cast!r} is not an anchor name (<name>-<state>)")
    return name


def _who(anchor: str) -> str:
    return anchor[len("anchor-"):].split("-")[0]


LEARNED_SCHEMA = "eav.learned-rules/1"   # Lane L2's learning/rules.json; its "guards" are {kind: {positive, negative}}
# The picture kinds of Lane L2's taxonomy (learnrules.GUARDS), most important first. compose adds to each shot only
# the guards of the kinds that shot can show, in this order, while its instruction stays within MAX_INSTRUCTION; the
# rest are dropped and recorded in the compose manifest, never a refusal. A kind not listed here (a newer taxonomy)
# is shown by every shot, after these.
# blood_violence comes right after identity, hands and fingers (anti-goal A5: no blood on a still), so a long guard
# set never drops it first
GUARD_PRIORITY = ("identity", "hands", "fingers", "blood_violence", "extra_figure", "limbs", "costume", "lettering",
                  "floating_part", "legs", "ghosting", "face_in_object", "gesture", "edge_tear", "hair_edge")
# the kinds only a shot with people can show; a plate reframe (no cast) shows the others
PEOPLE_KINDS = frozenset(("identity", "hands", "fingers", "limbs", "legs", "gesture", "costume", "hair_edge"))


def shot_kinds(cast_count: int, known=()) -> list:
    """The guard kinds a shot with `cast_count` characters can show, by priority, then any other `known` kind."""
    kinds = [k for k in GUARD_PRIORITY if cast_count or k not in PEOPLE_KINDS]
    return kinds + [k for k in known if k not in GUARD_PRIORITY and k not in kinds]


def _guard_source(guards):
    """(known kinds, fetch(kind) -> (positive, negative)) of compose's guards: None; the learned rules document
    (eav.learned-rules/1) or its {kind: {"positive", "negative"}} guards; or a function kinds -> {"positive",
    "negative"} (Lane L2's guards_for bound to the rules: `lambda kinds: learnrules.guards_for(rules, kinds)`),
    called with one kind at a time."""
    def pair(kind, g):
        if not isinstance(g, dict) or set(g) - {"positive", "negative"} \
                or not all(isinstance(g.get(k, ""), str) for k in ("positive", "negative")):
            raise RefStop(f"guard {kind!r} must be {{\"positive\": str, \"negative\": str}}, not {g!r}")
        return g.get("positive", "").strip().rstrip(".;"), g.get("negative", "").strip()

    if guards is None:
        return (), lambda kind: ("", "")
    if callable(guards):
        return (), lambda kind: pair(kind, guards([kind]))
    if isinstance(guards, dict) and guards.get("schema") == LEARNED_SCHEMA:
        guards = guards.get("guards") or {}
    if not isinstance(guards, dict) or ("positive" in guards and isinstance(guards.get("positive"), str)):
        raise RefStop("guards must be per kind, {kind: {\"positive\", \"negative\"}} (the learned rules' guards, "
                      "learning/rules.json) or guards_for as a function, so each shot gets only the kinds it can "
                      f"show; not {str(guards)[:80]!r}")
    table = {str(k): pair(k, v) for k, v in guards.items()}
    return tuple(table), lambda kind: table.get(kind, ("", ""))


def _guarded(text: str, kinds: list, fetch, key: str) -> tuple:
    """(instruction, negative, manifest) of one shot: `text`, then the positive clauses of `kinds` in order while the
    instruction stays within MAX_INSTRUCTION; BASE_NEGATIVE, then the kinds' negative terms while they fit."""
    limit = colab_jobs.MAX_INSTRUCTION
    if len(text) > limit:
        raise RefStop(f"shot {key}: its own instruction (without any guard) is {len(text)} characters; at most "
                      f"{limit} (shorten the subject or framing)")
    clauses, applied, dropped, neg_dropped = [], [], [], []
    # lesson 15: a head change's negative carries the crown terms (any guard clause may name the head too)
    whole = " ".join([text] + [fetch(k)[0] for k in kinds])
    negative = _merge_negative(BASE_NEGATIVE, ", ".join(lexlint.missing_head_negative(whole, BASE_NEGATIVE)))
    for kind in kinds:
        pos, neg = fetch(kind)
        if not pos and not neg:
            continue
        if pos:
            trial = clauses + [pos]
            joined = "; ".join(trial)
            if len(text + " " + joined[0].upper() + joined[1:] + ".") <= limit:
                clauses = trial
                applied.append(kind)
            else:
                dropped.append(kind)
        if neg:
            merged = _merge_negative(negative, neg)
            if len(merged) <= limit:
                negative = merged
            else:
                neg_dropped.append(kind)
    if clauses:
        joined = "; ".join(clauses)
        text = text + " " + joined[0].upper() + joined[1:] + "."
    return text, negative, {"kinds": list(kinds), "applied": applied, "dropped": dropped,
                            "negative_dropped": neg_dropped, "chars": len(text), "limit": limit}


def _merge_negative(*parts) -> str:
    seen, out = set(), []
    for part in parts:
        for term in (part or "").split(","):
            t = term.strip()
            if t and t.lower() not in seen:
                seen.add(t.lower())
                out.append(t)
    return ", ".join(out)


def _seed(key: str) -> int:
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % (2 ** 31)


def _target_of(keys) -> str:
    films = {m.group(1) for m in (SHOT_KEY.fullmatch(k) if isinstance(k, str) else None for k in keys) if m}
    if len(films) != 1 or any(not (isinstance(k, str) and SHOT_KEY.fullmatch(k)) for k in keys):
        raise RefStop("shot keys must be shot keys of one film (fNNsNNN-N), so the edit's target is that film; "
                      f"got {sorted(map(str, keys))[:5]}")
    return f"film-{films.pop()[1:]}"


def _text(shot: dict, field: str, key) -> str:
    v = shot.get(field)
    if not isinstance(v, str) or not v.strip():
        raise RefStop(f"shot {key!r} needs a non-empty {field}")
    return v.strip().rstrip(".")


_LIGHT = {"day": ", by plain bright daylight"}
MAX_TRAITS = 120


def _bible(root) -> dict:
    """<root>/specs/world-bible.json as a dict, or {} when it is missing or unreadable (the place name then falls back
    to the plate's location; two placed sheets then refuse, since no character has shot_traits)."""
    try:
        doc = json.loads((Path(root) / BIBLE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc if isinstance(doc, dict) else {}


def _place_name(bible: dict, loc: str) -> str:
    """The place's own name for the opening of a composed shot: the words before the first colon of the bible's
    places[<location with underscores>] ("Kailas babu's small rented front room"), else "the <location>"."""
    places = bible.get("places") if isinstance(bible.get("places"), dict) else {}
    desc = places.get(loc.replace("-", "_"))
    head = desc.split(":", 1)[0].strip() if isinstance(desc, str) and ":" in desc else ""
    return head if 0 < len(head) <= 80 else "the " + loc.replace("-", " ")


def _traits(bible: dict, anchor: str, need: bool) -> tuple:
    """(traits, noun) of one placed anchor from characters[<who>].shot_traits (one phrase of at most MAX_TRAITS
    characters) and the optional shot_noun (default "person"). `need` makes a missing shot_traits a RefStop;
    otherwise ("", "person")."""
    who = _who(anchor)
    chars = bible.get("characters")
    cid = bible_id(who, chars)
    entry = chars[cid] if cid is not None and isinstance(chars[cid], dict) else {}
    traits = entry.get("shot_traits")
    # Normalised before the required check: "." or " ... " is no trait, and must not pass as one.
    traits = traits.strip(" \t\r\n.") if isinstance(traits, str) else ""
    if not any(ch.isalnum() for ch in traits):
        if need:
            raise RefStop(f"two reference sheets are placed together, and {who} has no shot_traits in "
                          f"{BIBLE.as_posix()} (characters.{cid or who}.shot_traits: one phrase of visible traits, "
                          "e.g. \"white side hair, a full white moustache, a white kurta\"); naming a character "
                          "by name alone drew the wrong person in 4 of 4 measured candidates")
        return "", "person"
    if len(traits) > MAX_TRAITS:
        raise RefStop(f"characters.{cid}.shot_traits is {len(traits)} characters; at most {MAX_TRAITS}")
    noun = entry.get("shot_noun")
    return traits, (noun.strip() if isinstance(noun, str) and noun.strip() else "person")


def _sheets_sentence(placed: list, bible: dict) -> str:
    """The sentence naming the placed sheets, each character by visible traits ("Kailas, the old man of picture 2
    with ..."): required when two sheets are placed, used when present with one."""
    rows = [(n, _who(a), *_traits(bible, a, need=len(placed) > 1)) for n, a in enumerate(placed, start=2)]
    if len(rows) == 1:
        head = f"Picture 2 is {rows[0][1]}'s reference sheet"
    else:
        head = f"Pictures 2 and 3 are the reference sheets of {rows[0][1]} and {rows[1][1]}, in that order"
    if not all(r[2] for r in rows):
        return head + "."
    who = "; ".join(f"{w[:1].upper() + w[1:]}, the {noun} of picture {n} with {t}" for n, w, t, noun in rows)
    return f"{head}: {who}."


def compose(root, shots: list, guards=None, candidates: int = DEFAULT_CANDIDATES) -> dict:
    """{"pass1": edit spec, "pass2": [pending items], "guards": manifest} for shot rows {key, subject, framing,
    location, tod, cast}.

    Guards (see `_guard_source`) are per kind: each shot gets only the kinds it can show (`shot_kinds`: a plate
    reframe shows no people kinds), by GUARD_PRIORITY, while its instruction fits; the manifest records per pass and
    shot the kinds applied and dropped. A long guard set never refuses a shot.

    0 cast: a reframe of the plate. 1 or 2: the anchors are the refs, in cast order. 3: pass 1 places the first two;
    pass 2 holds {"key", "after", "ref", "instruction", "negative", "seed", "candidates"} for the third, built by
    `second_pass` once pass 1's pick exists. Every plate and anchor is resolved now (frozen, recorded, unchanged)."""
    root = Path(root)
    known, fetch = _guard_source(guards)
    if isinstance(candidates, bool) or not isinstance(candidates, int) \
            or not 1 <= candidates <= colab_jobs.MAX_CANDIDATES:
        raise RefStop(f"candidates must be an integer from 1 to {colab_jobs.MAX_CANDIDATES}, not {candidates!r}")
    if not isinstance(shots, list) or not shots:
        raise RefStop("compose needs a non-empty list of shots")
    record = Record.load(root)
    bible = _bible(root)
    keys = [s.get("key") if isinstance(s, dict) else None for s in shots]
    if len(set(map(str, keys))) != len(keys):
        raise RefStop("a shot key appears twice; one item per shot")
    target = _target_of(keys)
    items, pending, manifest = [], [], {"pass1": {}, "pass2": {}}
    for s, key in zip(shots, keys):
        subject, framing = _text(s, "subject", key), _text(s, "framing", key)
        loc, tod = s.get("location"), s.get("tod")
        if not all(isinstance(v, str) and _PART.fullmatch(v) for v in (loc, tod)):
            raise RefStop(f"shot {key}: location and tod must be lowercase names (plate-<location>-<tod>)")
        plate = f"plate-{loc}-{tod}"
        resolve(root, plate, record)
        cast = s.get("cast") if s.get("cast") is not None else []
        if not isinstance(cast, list) or len(cast) > MAX_CAST:
            raise RefStop(f"shot {key}: cast must be a list of at most {MAX_CAST} anchors (two placed together, a "
                          "third in a second pass)")
        anchors = [anchor_name(c) for c in cast]
        if len(set(anchors)) != len(anchors):
            raise RefStop(f"shot {key}: an anchor appears twice in its cast")
        for a in anchors:
            resolve(root, a, record)
        seed = s.get("seed", _seed(key))
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
            raise RefStop(f"shot {key}: seed must be a non-negative integer, not {seed!r}")
        kinds = shot_kinds(len(anchors), known)
        placed = anchors[:colab_jobs.MAX_EDIT_REFS]
        ok = {"lexical_ok": s["lexical_ok"]} if isinstance(s.get("lexical_ok"), str) and s["lexical_ok"].strip() else {}
        if not anchors:
            text = (f"Reframe this empty location plate as the shot: {framing}. {subject}. Keep the place, its light "
                    "and time of day exactly as in the plate; add no people, animals or lettering.")
        else:
            sheets = _sheets_sentence(placed, bible)
            text = (f"Picture 1 is {_place_name(bible, loc)}; this shot is inside it{_LIGHT.get(tod, '')}. "
                    f"{subject[:1].upper() + subject[1:]}. Framing: {framing}. {sheets} "
                    "Keep each face, hair and costume exactly as on the sheet. "
                    + (f"Leave room for {_who(anchors[2])}, who is added next. " if len(anchors) > 2 else "")
                    + HANDS)
        instruction, negative, manifest["pass1"][key] = _guarded(text, kinds, fetch, key)
        items.append({"key": key, "source": {"ref": plate}, "refs": [{"ref": a} for a in placed],
                      "instruction": instruction, "negative": negative, "seed": seed, "candidates": candidates, **ok})
        if len(anchors) > colab_jobs.MAX_EDIT_REFS:
            third = anchors[colab_jobs.MAX_EDIT_REFS]
            text2 = (f"Add {_who(third)} from the reference sheet (picture 2) into this picture: {subject}. Framing: "
                     f"{framing}. Keep {_who(third)}'s face, hair and costume exactly as on the sheet and everyone and "
                     f"everything already in the picture unchanged. {HANDS}")
            instruction2, negative2, manifest["pass2"][key] = _guarded(text2, kinds, fetch, key)
            pending.append({"key": key, "after": key, "ref": third, "instruction": instruction2,
                            "negative": negative2, "seed": seed, "candidates": candidates, **ok})
    lexical = lexlint.spec_problems("edit", {"items": items + pending})
    if lexical:
        raise RefStop("compose wrote a word the model can draw as an object (references/lexical-hazards.json): "
                      + " | ".join(lexical) + "; reword the shot's subject or framing, or give the shot row a "
                      "\"lexical_ok\" reason")
    return {"pass1": {"target": target, "min_vram_gib": colab_jobs.EDIT_BF16_FROM_GIB, "items": items},
            "pass2": pending, "guards": manifest}


def second_pass(root, pending: list, job_id: str) -> dict:
    """The pass-2 edit spec of `pending` (compose's pass2) from the latest pick of pass 1's edit job `job_id`: each
    item's source is its picked candidate and its one ref is the third anchor (resolved now)."""
    root = Path(root)
    if not isinstance(pending, list) or not pending:
        raise RefStop("second_pass needs compose's pending pass-2 items")
    record = Record.load(root)
    picks = [a for a in record.data["artifacts"] if a["kind"] == "stills_pick" and a["meta"].get("job_id") == job_id]
    choices = picks[-1]["meta"].get("choices") or {} if picks else {}
    items = []
    for p in pending:
        if not isinstance(p, dict) or not {"key", "after", "ref", "instruction"} <= set(p):
            raise RefStop(f"a pass-2 item must carry key, after, ref and instruction, not {p!r}")
        chosen = choices.get(p["after"])
        if not isinstance(chosen, dict) or not isinstance(chosen.get("file"), str):
            raise RefStop(f"{p['after']} has no pick in {job_id} yet; pick pass 1 first (pick --job {job_id})")
        resolve(root, p["ref"], record)
        items.append({"key": p["key"], "source": {"job": job_id, "file": Path(chosen["file"]).name},
                      "refs": [{"ref": p["ref"]}], "instruction": p["instruction"],
                      "negative": p.get("negative", BASE_NEGATIVE), "seed": p.get("seed", _seed(p["key"])),
                      "candidates": p.get("candidates", DEFAULT_CANDIDATES),
                      **({"lexical_ok": p["lexical_ok"]} if p.get("lexical_ok") else {})})
    return {"target": _target_of([i["key"] for i in items]), "min_vram_gib": colab_jobs.EDIT_BF16_FROM_GIB,
            "items": items}


def _scene(item) -> str:
    if not isinstance(item, dict) or not isinstance(item.get("key"), str):
        raise RefStop(f"a batch item needs a key, not {item!r}")
    return item["scene"] if isinstance(item.get("scene"), str) else item["key"].rsplit("-", 1)[0]


def batches(items: list, lo: int = BATCH_LO, hi: int = BATCH_HI) -> list:
    """Items cut into batches of whole scenes, in order: a batch grows scene by scene while it stays within `hi`;
    a scene is never split (one larger than `hi` is a batch of its own), and the last batch may be smaller than
    `lo`. A batch below `lo` before the last happens only when the next scene would push it past `hi`."""
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in (lo, hi)) or lo > hi:
        raise RefStop(f"batch bounds must be integers with 1 <= lo <= hi, not lo={lo!r}, hi={hi!r}")
    scenes, order = {}, []
    for it in items or []:
        sid = _scene(it)
        if sid not in scenes:
            scenes[sid] = []
            order.append(sid)
        elif order[-1] != sid:
            raise RefStop(f"scene {sid}'s items are not together; list each scene's shots in one run")
        scenes[sid].append(it)
    out, cur = [], []
    for sid in order:
        group = scenes[sid]
        if cur and len(cur) + len(group) > hi:
            out.append(cur)
            cur = []
        cur = cur + group
    if cur:
        out.append(cur)
    return out


def sheets_spec(entries: dict) -> dict:
    """A sheets job spec from {"anchors": [{name, state, prompt, negative?, seed, width?, height?}], "plates":
    [{location, tod, prompt, negative?, seed, width?, height?}]}: three candidates each, at 1328x1328 unless an
    entry names another Qwen-Image size. The builder (colab_jobs, kind sheets) validates every field."""
    if not isinstance(entries, dict) or not (entries.get("anchors") or entries.get("plates")):
        raise RefStop("the sheets input needs anchors and/or plates")
    items = []
    for kind, a, b in (("anchor", "name", "state"), ("plate", "location", "tod")):
        for e in entries.get(kind + "s") or []:
            if not isinstance(e, dict) or not all(isinstance(e.get(k), str) and _PART.fullmatch(e[k]) for k in (a, b)):
                raise RefStop(f"each {kind} needs lowercase {a} and {b}, not {e!r}")
            item = {"key": f"{kind}-{e[a]}-{e[b]}", "prompt": e.get("prompt"), "seed": e.get("seed"),
                    "candidates": colab_jobs.SHEETS_CANDIDATES,
                    "width": e.get("width", colab_jobs.SHEETS_SIZES[0][0]),
                    "height": e.get("height", colab_jobs.SHEETS_SIZES[0][1])}
            if e.get("negative") is not None:
                item["negative"] = e["negative"]
            items.append(item)
    return {"target": colab_jobs.SHEETS_TARGET, "min_vram_gib": colab_jobs.SHEETS_MIN_VRAM_GIB, "items": items}
