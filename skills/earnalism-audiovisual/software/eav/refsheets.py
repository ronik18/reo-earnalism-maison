"""reference-v1 pictures (spec 2026-12-14 sections 3.2 and 3.3): frozen references and composed shot edits.

- `freeze` records the owner's picks of the sheets job's candidates (anchor sheets, location plates) by sha256 in
  <root>/refs/refs.json, with who picked and the owner's words, and only of a candidate the check line found clean; a
  frozen name is replaced only when asked.
- `compose` turns shot rows into a Qwen-Image-Edit spec (colab_jobs edit kind): the location plate is the source and
  the character anchors (at most colab_jobs.MAX_EDIT_REFS) are the refs, both named {"ref": <frozen name>} so the
  builder resolves them through refs.json and refuses any picture that changed since it was frozen. A shot with no
  cast is a reframe of the plate; a third character is added in a second pass from pass 1's pick (`second_pass`).
- `batches` cuts items into jobs of 40 to 60 shots, never inside a scene.
- geometry guides (22 Dec 2026): `register_guides` records the studio's own 3D renderings (a clay picture and its
  matte, optionally depth and edge maps) by sha256 in <root>/refs/guides.json, only with an independent review that
  passed; `guide_source` is what a reference edit made from one carries (the clay as its source), and
  `check_guide_job` re-reads a built job against the registry. A guide is never frozen and never a reference: the
  freeze refuses a pick of any job that is a guide's own picture, by its bytes or by its decoded pixels, and reads
  the registry, the record's own registrations and the review's report again for a candidate made from one.
  The review's report holds one line "guide-review: <guide> PASS by <reviewer>", and no other line that names the
  guide beside a verdict, NO or FAIL in any form (`_said`); a guide that shows a child also has a "child" matte (the
  whole child and nothing else, one connected region, which its reviewer answers for by the map's sha256) and a
  "garment" matte inside it that covers from importcheck.GARMENT_SHARE_MIN to importcheck.GARMENT_SHARE_MAX of it,
  sampling boxes the tool places on the child's own figure on the frozen sheet, and, for each candidate, a
  reviewer's recorded answer that the child is clothed (`answer_child_clothed`), read by the same rule.
The prompt guards come from the learned rules (Lane L2's learning/rules.json guards, or guards_for as a function),
per kind and per shot, within the instruction limit.
"""
import hashlib
import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path

from . import colab_jobs, lexlint
from . import indreview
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
# Geometry guides: a rendering of the studio's own 3D scene that fixes shape (a hand's digits, a scale) for one sheet.
GUIDE = re.compile(r"guide-[a-z0-9]+(?:-[a-z0-9]+)+")        # guide-<subject>-<state>
GUIDES_SCHEMA = "eav.guides/1"
GUIDES_DIR, GUIDES_NAME = "guides", "guides.json"   # <root>/refs/guides/<name>--<map>.png and <root>/refs/guides.json
GUIDE_MAPS = {"clay": ("RGB",), "matte": ("L",), "depth": ("L", "I", "I;16"), "edge": ("L",), "garment": ("L",),
              "child": ("L",)}   # garment and child: only for a guide that shows a child (the child alone; its garment)
GUIDE_NAMED = re.compile(r"(?:anchor|plate)-guide(?:-.*)?")   # a reference is never named after a guide
CHILD_FRAME_MIN = 0.01          # the least share of the frame a child's own matte covers (not a dot)
REVIEW_LINE = re.compile(r"guide-review: (\S+) ([A-Za-z]+) by (.+)")           # one line of a guide review's report
ANSWER_LINE = re.compile(r"child-clothed: ([0-9a-f]{64}) ([A-Za-z]+) by (.+)")   # one line of a candidate's review
GUIDE_SOURCE_MAP = "clay"       # the only map an edit may start from: a depth or an edge map as the source turns the
#                                 paste rule over (measured 22 Dec 2026: clay against its own depth map -0.92 to -0.96)
GUIDE_ORIGIN = "studio rendering"
GUIDE_SOURCE_JOB = "guide"      # an item's source_job when its source is a guide: no recorded job has this id
MATTE_AGREES = 0.95             # the least overlap of a guide's matte with its own clay figure (measured 0.97 to 0.98)
GARMENT_INSIDE = 0.95           # the least share of a garment matte that lies inside the figure's matte
GUIDE_KEEP = ("Keep the shape of the first picture exactly: the position, pose, proportions and outline of the figure "
              "and the number and place of every finger and limb. Repaint every surface in the 2D animated "
              "feature-film illustration style, with line art and cel shading; nothing of the grey render's shading "
              "or colour remains.")
CHILD_CLOTHED = "The child is fully clothed, exactly as on the child's reference sheet."
CHILD_NEGATIVE = ("nude", "naked", "unclothed", "bare chest", "bare torso", "bare legs", "underwear")
_HEX64 = re.compile(r"[0-9a-f]{64}")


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
    if isinstance(name, str) and (GUIDE.fullmatch(name) or GUIDE_NAMED.fullmatch(name)):
        raise RefStop(f"{name!r} is a geometry guide, not a reference: a guide fixes shape for one sheet's candidates "
                      "and is never frozen, never resolved as an anchor or a plate and never an identity (and no "
                      "anchor or plate is named after one)")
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


def _import_rows_hold(root, record, name: str, job: str, fname: str, file: Path, digest: str, repo=None,
                      known=None) -> dict:
    """The import check's rows at the last stage before a reference is fixed (22 Dec 2026: until then only `pick`
    read the paste row, and a reference is frozen without a pick). For a candidate of an edit job, on the very bytes
    being frozen and with the job's own inputs.zip: `ref_paste` must pass (the candidate is not one of its references
    pasted whole), and for an item made from a geometry guide so must `guide_follow`, `guide_repaint` and, when the
    guide shows a child, `child_clothed` (importcheck.rows_hold: a failed, an unreviewed and a missing row all
    refuse). When the zip is not in this checkout, the import check's own row for this very sha256 stands in: only a
    report of the current check_version counts, and only a row that says what its source was.

    No picture of a registered guide gets in by another door (`known`: `_known_maps`): a source that is a guide's map,
    by its bytes or by its decoded pixels, is accepted only as the registered clay of a guided item of that guide,
    and a reference is never a guide's map.

    A guided candidate is also held to the registry as it is now, read again here: the guide stands in the file with
    the row the job was built from, which is the row the record last registered; its review's report (in `repo`)
    still hashes as registered; a map present in the checkout is still the registered file; the guide is for this
    very sheet; the clay and matte the job packed, the repaint floor and what the child's row was measured with are
    the registered ones. And a candidate whose guide shows a child needs an independent reviewer's recorded answer
    on these very bytes (`answer_child_clothed`): the colour rule cannot tell a pale garment from pale skin.

    Returns {"verdict": "pass", "rows", "check_version", "how"}; RefStop otherwise. Nothing overrides it: the override
    of `pick` is for a shot's still, and a reference is canon for every shot made from it. The way on from a refusal
    is a new job with corrected inputs, and the refusal says so."""
    from PIL import Image

    from . import importcheck
    known = _known_maps(root, record) if known is None else known
    stem = Path(fname).stem
    how = "inputs.zip"
    try:
        z, items = importcheck._items(_job_zip(root, record, job))
    except importcheck.UNREADABLE as e:
        doc = importcheck.load(root, job)
        row = importcheck.by_sha(doc).get(digest) if (doc or {}).get("check_version") == importcheck.CHECK_VERSION else None
        told = ("source_sha256", *(("source_pixels_sha256", "ref_sha256", "ref_pixels_sha256") if known else ()))
        if row is None or any(not row.get(k) and row.get(k) != [] for k in told):
            raise RefStop(f"{job}/{fname}: the job's inputs.zip cannot be read ({type(e).__name__}: {e}) and "
                          f"review/import-check-{job}.json holds no current row for this file that says what its "
                          "source and references were; a reference edit is frozen only when its import check "
                          "passed: put the job's inputs.zip back (it is in the exchange) and run the import check "
                          "again") from None
        how = f"review/import-check-{job}.json"
    else:
        with z:
            item = items.get(stem)
            if item is None:
                raise RefStop(f"{job}/{fname} is not an item of the job's inputs.zip; a reference edit is frozen only "
                              "when its import check can be made")
            try:
                with Image.open(file) as cand:
                    row = {"ref_paste": importcheck.paste_row(z, item, cand), **importcheck.guide_rows(z, item, cand)}
            except importcheck.UNREADABLE as e:
                row = {"ref_paste": {"verdict": "unreviewed", "detail": "the candidate, its source or a reference "
                                     f"cannot be read ({type(e).__name__}: {e})"},
                       **({"guided": True} if isinstance(item, dict) and item.get("source_guide") is not None else {})}
            row.update(importcheck.inputs_identity(z, item))
    own = (row.get("guide"), GUIDE_SOURCE_MAP)
    hits = sorted({h for d in (row.get("source_sha256"), row.get("source_pixels_sha256")) for h in known.get(d, ())})
    if hits and not (row.get("guided") and own in known.get(row.get("source_sha256"), ())):
        raise RefStop(f"{job}/{fname}: its source is the {hits[0][1]} map of the registered guide {hits[0][0]} (by its "
                      f"bytes or by its pixels), and it is not a guided item made from that guide's registered "
                      f"{GUIDE_SOURCE_MAP} file; a guide enters a job only as a registered source, by its clay, with "
                      "its rows owed (the import check then holds the result to the guide's shape)")
    as_ref = sorted({h for d in (*(row.get("ref_sha256") or ()), *(row.get("ref_pixels_sha256") or ()))
                     for h in known.get(d, ())})
    if as_ref:
        raise RefStop(f"{job}/{fname}: one of its references is the {as_ref[0][1]} map of the registered guide "
                      f"{as_ref[0][0]}; a guide gives shape to one item as its source and is never an identity")
    why = importcheck.rows_hold(row)
    if why:
        paste = any(w.startswith("ref_paste") for w in why)
        raise RefStop(f"{job}/{fname}: the import check does not let this candidate be a reference: {'; '.join(why)}. "
                      "A reference is frozen only when it is not a pasted reference and, made from a guide, kept the "
                      "guide's shape, is not the rendering under added colour and shows a clothed child; nothing "
                      "overrides this at the freeze (the pick's override is for a shot's still and does not reach "
                      "it). The way on is a new job with corrected inputs"
                      + (": for a fix that the paste rule reads as its reference, a masked edit of the defect alone, "
                         "or the same fix without the look-alike reference" if paste else ": rerun the item"))
    held = {"verdict": "pass", "rows": ["ref_paste"], "check_version": importcheck.CHECK_VERSION, "how": how}
    if row.get("guided"):
        gname = row.get("guide")
        reg = load_guides(root)["guides"].get(gname) if isinstance(gname, str) else None
        if reg is None:
            raise RefStop(f"{job}/{fname} was made from the guide {gname!r}, which is not registered in "
                          "refs/guides.json; a guided candidate is frozen only while its guide stands")
        if repo is None:
            raise RefStop(f"{job}/{fname} was made from the guide {gname}: its freeze reads the guide's review again "
                          "and needs the repository (freeze it with refpipe-freeze)")
        if row.get("guide_row_sha256") != guide_row_sha256(reg):   # the record's own copy: `_known_maps`, above
            raise RefStop(f"{job}/{fname}: the guide {gname} is registered with another row "
                          f"({guide_row_sha256(reg)[:12]}) than the one its job was built from "
                          f"({str(row.get('guide_row_sha256'))[:12]}); build the job again from the guide as it stands")
        if reg.get("for") != name:
            raise RefStop(f"{job}/{fname} was made from the guide {gname}, registered for {reg.get('for')}, not for "
                          f"{name}")
        review = reg.get("review") or {}
        if review.get("verdict") != "pass" or _same_person(review.get("by"), reg.get("made_by")) \
                or hashlib.sha256(_report_bytes(repo, review.get("report"))).hexdigest() != review.get("sha256"):
            raise RefStop(f"{job}/{fname}: the review of its guide {gname} no longer stands (its verdict is not "
                          "\"pass\", its reviewer is its maker, or its report changed since it was registered)")
        for which, m in reg["maps"].items():   # a checkout may lack the pictures; one that has them has the registered ones
            p = guide_file(root, gname, which)
            if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() != m.get("sha256"):
                raise RefStop(f"{job}/{fname}: the {which} map of its guide {gname} in this title's folder is not the "
                              "registered file; register the guide again or put the registered picture back")
        if (row.get("guide_sha256"), row.get("guide_matte_sha256")) != (reg["maps"]["clay"]["sha256"],
                                                                        reg["maps"]["matte"]["sha256"]):
            raise RefStop(f"{job}/{fname}: the clay and matte its job packed are not the ones registered for "
                          f"{gname} now (the guide was registered again since the job was built)")
        if row["guide_repaint"].get("min") != (reg.get("tool") or {}).get("repaint_min_chroma"):
            raise RefStop(f"{job}/{fname}: its repaint row was judged against a floor of "
                          f"{row['guide_repaint'].get('min')}, and the guide {gname} is registered with "
                          f"{(reg.get('tool') or {}).get('repaint_min_chroma')}")
        said = row.get("owes")
        held["rows"] += [n for n in (*importcheck.GUIDE_ROWS, importcheck.CHILD_ROW)
                         if n in row and (n != importcheck.CHILD_ROW or not isinstance(said, list) or n in said)]
        held.update({"guide": gname, "guide_sha256": row["guide_sha256"], "guide_row_sha256": row["guide_row_sha256"]})
        if reg.get("shows_child"):
            if importcheck.CHILD_ROW not in held["rows"]:
                raise RefStop(f"{job}/{fname}: its guide {gname} shows a child and the candidate carries no "
                              f"{importcheck.CHILD_ROW} row")
            c = reg.get("child") or {}
            want = {"garment_sha256": ((reg["maps"].get("garment")) or {}).get("sha256"),
                    "reference_sha256": (reg.get("tool") or {}).get("child_reference_sha256"),
                    "garment_box": c.get("garment_box"), "skin_box": c.get("skin_box")}
            if row.get("child_facts") != want:
                raise RefStop(f"{job}/{fname}: its {importcheck.CHILD_ROW} row was not measured with the garment "
                              f"matte, the child's sheet and the sampling boxes registered for {gname}")
            held["child_answer"] = _child_answer(root, repo, reg, gname, digest, f"{job}/{fname}")
    return held


def _child_answer(root, repo, reg, gname, digest, what) -> dict:
    """The recorded answer of an independent reviewer that the child on this very candidate is clothed, read again:
    the answer names this guide, its reviewer is not the guide's maker, and its report still hashes as recorded and
    still says "child-clothed: <sha256> YES by <reviewer>". RefStop otherwise."""
    ans = (load_guides(root).get("answers") or {}).get(digest)
    if not isinstance(ans, dict):
        raise RefStop(f"{what}: its guide {gname} shows a child, and no independent reviewer's answer that the child "
                      "on this very candidate is clothed is recorded (refpipe-guides --answer-clothed JOB FILE --by "
                      "WHO --report PATH). The colour rule is a guard and cannot tell a pale garment from pale skin; "
                      "this answer is a condition of the freeze")
    text = _report_bytes(repo, ans.get("report"))
    try:
        verdict, who = _said(text, ANSWER_LINE, digest)
    except RefStop as why:
        raise RefStop(f"{what}: the recorded clothing answer no longer stands: {why}") from None
    if (ans.get("guide") != gname or verdict != "YES" or _identity(who) != _identity(ans.get("by"))
            or _same_person(ans.get("by"), reg.get("made_by"))
            or hashlib.sha256(text).hexdigest() != ans.get("sha256")):
        raise RefStop(f"{what}: the recorded clothing answer no longer stands (it is of another guide, its report "
                      "changed or does not say YES by that reviewer, or the reviewer is the guide's maker)")
    return {"by": ans["by"], "report": ans["report"], "sha256": ans["sha256"]}


def answer_child_clothed(root, job: str, fname: str, by: str, report: str, repo) -> dict:
    """Record an independent reviewer's answer that the child on one candidate is clothed: a condition of freezing a
    candidate made from a guide that shows a child. The candidate is a recorded image of `job`, made from a
    registered guide that shows a child; `by` is not the guide's maker; the report (inside the repository) holds
    exactly one line "child-clothed: <the candidate's sha256> YES by <by>". Nothing is trusted later either: the
    freeze reads the report again. Returns the answer; one refs/child_answer event."""
    from . import importcheck
    root = Path(root)
    record = Record.load(root)
    _, digest, _ = _recorded(record, job, fname)
    try:
        z, items = importcheck._items(_job_zip(root, record, job))
        with z:
            g = (items.get(Path(fname).stem) or {}).get("source_guide") or {}
    except importcheck.UNREADABLE as e:
        raise RefStop(f"{job}: its inputs.zip cannot be read ({type(e).__name__}: {e})") from None
    gname = g.get("name") if isinstance(g, dict) else None
    doc = load_guides(root)
    reg = doc["guides"].get(gname) if isinstance(gname, str) else None
    if reg is None or not reg.get("shows_child"):
        raise RefStop(f"{job}/{fname} was not made from a registered guide that shows a child; there is no clothing "
                      "answer to record for it")
    if not _line(by) or _same_person(by, reg.get("made_by")):
        raise RefStop(f"the reviewer {by!r} must be named in plain ASCII and must not be the maker of the guide "
                      f"{gname}; a maker never answers for their own guide's results")
    text = _report_bytes(repo, report)
    verdict, who = _said(text, ANSWER_LINE, digest)
    if verdict != "YES" or _identity(who) != _identity(by):
        raise RefStop(f"the report says \"{verdict} by {who}\" of {digest[:12]}, not \"YES by {by}\"; a candidate "
                      "whose child is not clothed is never frozen")
    ans = {"job": job, "file": fname, "guide": gname, "by": by.strip(), "report": Path(report).as_posix(),
           "sha256": hashlib.sha256(text).hexdigest()}
    doc.setdefault("answers", {})[digest] = ans
    p = guides_path(root)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".guides-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    record.event("refs", "child_answer", {"candidate_sha256": digest, **ans})
    return ans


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


def freeze(root, picks: dict, by: str = None, quote: str = None, replace=False, signoff=(), repo=None,
           review=False) -> Path:
    """Freeze the owner's picks: {name: {"job", "file"}} -> refs/refs.json {name: {job, file, sha256, by, quote,
    check}}.

    `by` (who picked) and `quote` (the owner's words) are required and recorded in each entry and in the
    refs/frozen event. Each pick must be a candidate of that very sheet or plate (<name>--c<N>.png) in an imported
    sheets job, or in a reference fix of one (a touchup or edit job whose target is "refs": a healed plate, a masked
    edit of an anchor; owner 15 Dec 2026), unchanged since import, that the check line (Lane L2's
    review/check-<job>.json) found clean with the same sha256; a masked edit is also compared with its source once more
    (`_mask_holds`: exact outside the mask, or no freeze), and every candidate of an edit job is held to its import
    check rows (`_import_rows_hold`: not a pasted reference; made from a guide, the guide's shape, repainted, a
    clothed child; no override; `repo` is where a guide's review is read again). No pick of any job is a registered
    guide's own picture, by its bytes or by its decoded pixels (`_known_maps`). A frozen name keeps its pick unless `replace` is True (or names it); freezing the same pick again
    keeps the pick and records the new attestation. All or nothing: on any refusal refs.json is left as it was.

    `signoff` names the picks the owner signs off although the check line does not call them clean (owner, 16 Dec
    2026): a reviewed candidate with no defect above medium (`_signed_off`). What the sign-off carries is kept in the
    entry ("signed_off") and in the refs/frozen event. A name not in `signoff` still needs a clean candidate; the mask
    and precision checks of an edit are the same with and without it.

    `review` True is the freeze with no person (owner, 24 December 2026): each pick's sha256 must be accepted by an
    independent review (eav.indreview, subject reference_sheet); the entry names the reviewer as `by`, cites the
    record and carries no quote. `by`/`quote` are then not passed."""
    root = Path(root)
    if review:
        if by or quote:
            raise RefStop("a freeze on an independent review takes no --by and no --quote: the record names its reviewer")
    else:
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
    chars = _bible(root).get("characters")
    if isinstance(chars, dict):
        lost = [n for n in picks if n.startswith("anchor-") and character_of(n, chars) is None]
        if lost:
            raise RefStop(_unowned(lost, chars, root / BIBLE))
    known = _known_maps(root, record)   # {} for a title that never registered a guide
    allowed = set(picks) if replace is True else set(replace or ())
    for name, pick in picks.items():
        sec = section(name)   # a guide-<...> name stops here: a guide is never frozen
        if not isinstance(pick, dict) or set(pick) - {"job", "file"}:
            raise RefStop(f"the pick of {name} must be {{job, file}}, not {pick!r}")
        job, fname = pick.get("job"), pick.get("file")
        file, digest, _ = _recorded(record, job, fname)
        cited = None
        if review:
            cited, why = indreview.find(root, "reference_sheet", digest)
            if not cited:
                raise RefStop(f"{name}: {indreview.how('reference_sheet', digest)} ({why})")
        if known:   # the bytes, whatever they are called and whatever job holds them
            hit = known.get(digest) or known.get(_pixels(file))
            if hit:
                raise RefStop(f"{name}: {job}/{fname} is the {hit[0][1]} map of the registered guide {hit[0][0]} "
                              "itself (by its bytes or by its pixels); a guide is never frozen, under any name")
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
        rows = _import_rows_hold(root, record, name, job, fname, file, digest, repo=repo, known=known) \
            if kind == "edit" else None
        entry = {"job": job, "file": fname, "sha256": digest}
        old = doc[sec].get(name)
        if old is not None and {k: old.get(k) for k in entry} != entry and name not in allowed:
            raise RefStop(f"{name} is frozen to {old['job']}/{old['file']} ({old['sha256'][:12]}); a new pick "
                          "replaces it only with replace (refpipe-freeze --replace NAME)")
        who = {"by": cited["reviewer"], "independent_review": cited} if review else {"by": by, "quote": quote}
        doc[sec][name] = {**entry, **who, "check": report.relative_to(root).as_posix(),
                          **({} if held is None else {"mask_check": held}),
                          **({} if rows is None else {"import_check": rows}),
                          **({} if signed is None else {"signed_off": signed})}
    out = _write(root, doc)
    who = {"by": sorted({doc[section(n)][n]["by"] for n in picks}), "independent_review": True} if review \
        else {"by": by, "quote": quote}
    record.event("refs", "frozen", {"names": sorted(picks), **who,
                                    "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                                    **({"signed_off": carried} if carried else {})})
    return out


def _pixels(file):
    """importcheck.pixels_sha256 of a picture file; None when it cannot be decoded."""
    from PIL import Image

    from . import importcheck
    try:
        with Image.open(file) as im:
            return importcheck.pixels_sha256(im)
    except (OSError, ValueError):
        return None


def guides_path(root) -> Path:
    return Path(root) / REFS_DIR / GUIDES_NAME


def guide_file(root, name: str, which: str) -> Path:
    return Path(root) / REFS_DIR / GUIDES_DIR / f"{name}--{which}.png"


def load_guides(root) -> dict:
    """<root>/refs/guides.json, or the empty registry when no guide is registered."""
    p = guides_path(root)
    if not p.is_file():
        return {"schema": GUIDES_SCHEMA, "guides": {}}
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise RefStop(f"{p} cannot be read ({type(e).__name__}: {e})") from None
    if (not isinstance(doc, dict) or doc.get("schema") != GUIDES_SCHEMA or not isinstance(doc.get("guides"), dict)
            or any(not isinstance(r, dict) or not isinstance(r.get("maps"), dict) for r in doc["guides"].values())
            or not isinstance(doc.get("answers", {}), dict)):
        raise RefStop(f"{p} is not an {GUIDES_SCHEMA} document ({{schema, guides: {{name: row}}}})")
    return doc


def _identity(value) -> str:
    """Who someone is, for telling a maker from a reviewer: compatibility forms folded (NFKC: a no-break space is a
    space, a full-width letter is the letter), spaces collapsed, case folded. "" for anything that then holds a
    character outside printable ASCII: a look-alike letter of another script or an invisible character does not make
    a second person, it makes no identity at all."""
    if not isinstance(value, str):
        return ""
    t = " ".join(unicodedata.normalize("NFKC", value).split()).casefold()
    return t if t and t.isascii() and t.isprintable() else ""


def _same_person(a, b) -> bool:
    """True unless the two identities are plainly two people. The same person: either identity is empty, the two are
    the same letters and digits once spaces and punctuation are set aside, or the words of one are all among the
    words of the other ("maker" and "maker (reviewer)")."""
    ta, tb = (re.findall(r"[a-z0-9]+", _identity(v)) for v in (a, b))
    return not ta or not tb or "".join(ta) == "".join(tb) or set(ta) <= set(tb) or set(tb) <= set(ta)


def _report_bytes(repo, rel) -> bytes:
    """A review's report, read from inside the repository: RefStop for a path that leaves it (also through a link) or
    is no file there."""
    path = Path(rel) if _line(rel) else None
    if repo is None or path is None or path.is_absolute() or ".." in path.parts:
        raise RefStop(f"the report {rel!r} must be a path inside the repository")
    base, file = Path(repo).resolve(), (Path(repo) / path)
    if file.is_symlink() or not file.resolve().is_relative_to(base) or file.resolve() != base / path:
        raise RefStop(f"the report {path.as_posix()} is a link or leaves the repository")
    if not file.is_file():
        raise RefStop(f"the report {path.as_posix()} is not in the repository")
    return file.read_bytes()


_CONTRARY = re.compile(r"(?<![A-Za-z])(?:no|fail[a-z]*)(?![A-Za-z])", re.IGNORECASE)


def _said(text: bytes, pattern, subject: str):
    """(verdict, who) of the one verdict line a report holds for `subject` (a guide's name, a candidate's sha256).

    A report that says two things says nothing, in whatever form the second is written. Every line that names the
    subject is read: one that also carries the label (in any spelling of its letters: under a bullet, a quote mark, a
    comment mark or an indent, or with other words after the verdict) is a verdict line, and there must be exactly
    one, written exactly as the pattern has it with nothing before it; and any other line that names the subject
    beside the word NO or FAIL (any letter case, FAILED and the like included) defeats the report. RefStop otherwise,
    naming the lines."""
    label = pattern.pattern.split(":")[0]
    squashed = re.sub(r"[^a-z0-9]", "", label)
    names = re.compile(r"(?<![A-Za-z0-9-])" + re.escape(subject) + r"(?![A-Za-z0-9-])", re.IGNORECASE)
    exact, verdicts, contrary = [], [], []
    for n, line in enumerate(text.decode("utf-8", "replace").splitlines(), 1):
        if not names.search(line):
            continue
        m = pattern.fullmatch(line.rstrip())
        if m and m.group(1) == subject:
            exact.append(m)
            verdicts.append(n)
        elif squashed in re.sub(r"[^a-z0-9]", "", line.lower()):
            verdicts.append(n)
        elif _CONTRARY.search(names.sub(" ", line)):
            contrary.append(n)
    if len(verdicts) != 1 or len(exact) != 1:
        raise RefStop(f"the report holds {len(verdicts)} line(s) \"{label}: {subject} <VERDICT> by <reviewer>\""
                      + (f" (line {', '.join(map(str, verdicts))})" if verdicts else "") + "; it must hold exactly "
                      "one, written exactly so with nothing before it: a second line for the same subject, under a "
                      "bullet, a quote mark, a comment mark or an indent, defeats the first")
    if contrary:
        raise RefStop(f"the report names {subject} beside NO or FAIL on line {', '.join(map(str, contrary))}; a "
                      "contrary line in any form defeats the verdict line")
    return exact[0].group(2), exact[0].group(3)


def _known_maps(root, record) -> dict:
    """{sha256 of a file or of its decoded pixels: [(guide, map)]} of every guide this title ever registered, from
    refs/guides.json and from the record's refs/guides_registered events, so a deleted or edited registry hides
    nothing. RefStop when the two disagree: a guide the record registered must stand in the file with the very row
    that was registered, and the file holds no row the record did not register."""
    last = {}
    for e in record.data.get("events") or []:
        if e.get("stage") == "refs" and e.get("result") == "guides_registered":
            for g, row_sha in ((e.get("detail") or {}).get("guides") or {}).items():
                last[g] = (row_sha, ((e["detail"].get("maps") or {}).get(g)) or {})
    rows = load_guides(root)["guides"]
    for g in sorted(set(last) | set(rows)):
        if g not in last or g not in rows or guide_row_sha256(rows[g]) != last[g][0]:
            raise RefStop(f"refs/guides.json and the record disagree on the guide {g} (the file "
                          f"{'holds' if g in rows else 'does not hold'} it; the record "
                          f"{'last registered row ' + last[g][0][:12] if g in last else 'never registered it'}): the "
                          "registry was edited or removed by hand. Restore it, or register the guide again "
                          "(refpipe-guides --register)")
    known = {}
    for g, (_, maps) in last.items():
        for which, digests in maps.items():
            for d in digests:
                known.setdefault(d, []).append((g, which))
    for g, row in rows.items():
        for which, m in row["maps"].items():
            for d in (m.get("sha256"), m.get("pixels_sha256")):
                if d and (g, which) not in known.setdefault(d, []):
                    known[d].append((g, which))
    return known


def guide_row_sha256(row: dict) -> str:
    """The identity of one registry row: the sha256 of its canonical JSON. A built job binds this, not the file's
    hash, so registering a second guide does not unbind a job built from the first."""
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _hex64(value) -> bool:
    return isinstance(value, str) and bool(_HEX64.fullmatch(value))


def _line(value, limit=300) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value) <= limit and "\n" not in value


_GUIDE_INPUT = ("for", "size", "maps", "scene", "measured", "origin", "third_party_assets", "made_by", "shows_child",
                "child_clothed", "clothing", "child", "review", "repaint_min_chroma", "garment_min_share")
_MAP_INPUT = ("sha256", "depth_range_m", "convention", "note")
_CHILD_REVIEW = ("child_clothed_in_every_map", "garment_matte_is_whole_garment", "child_matte_is_whole_child",
                 "child_matte_sha256", "child_reference_sha256", "garment_box", "skin_box")
_REVIEW_KEYS = ("by", "at", "verdict", "report", "sha256", "shows_child", *_CHILD_REVIEW)


def _guide_row(root, name, raw, repo=None, record=None) -> dict:
    """One registry row, built from what a manifest (or an existing row) STATES and what the files GIVE: every map is
    read again from <root>/refs/guides/<name>--<map>.png and its sha256, bytes, mode and size are the file's; the
    tool's own readings (the matte against the clay's figure, the clay's chroma, and for a guide that shows a child
    the child's matte inside the figure, the garment matte inside the child's and its share of it, and
    importcheck.child_sheet's reading of the two sampling boxes on the child's frozen sheet) go under "tool". RefStop
    names the first rule broken. The maker and the reviewer are compared as `_same_person` reads them. With `repo`
    the review's report is read again, from inside the repository: it must hash to the stated sha256, hold exactly
    one line "guide-review: <name> PASS by <the reviewer>", name the sha256 of the clay and of every other map but
    the matte (the matte is bound by the tool's own reading against the reviewed clay), and for a guide that shows a
    child state the sheet's sha256 and both boxes ("garment_box: [x0, y0, x1, y1]", "skin_box: [...]").

    The sampling boxes are on the child's FROZEN SHEET and the mattes are in the GUIDE'S frame: two different
    pictures. So each is bound to the child in its own picture: the boxes to the sheet's figure and to the regions
    their own colours fill on it (a garment covers at least the floor of the figure and more than the skin does,
    which a swapped pair cannot), the garment matte to the child's matte in the guide.

    The garment floor is a share of the child's matte, so that matte must be the whole child: the reviewer answers
    "does the child map cover the whole child and nothing else" (review.child_matte_is_whole_child: true, bound to
    the map by review.child_matte_sha256), and the tool refuses what needs no judgement: a child matte that is not
    one connected region (importcheck.CHILD_ONE_REGION), and a garment matte over more than
    importcheck.GARMENT_SHARE_MAX of it (a garment that is the whole child leaves no head and no hands; a patch given
    as both maps reads 1.0)."""
    import io

    from PIL import Image

    from . import importcheck
    root = Path(root)

    def stop(why):
        raise RefStop(f"guide {name}: {why}")

    if not isinstance(name, str) or not GUIDE.fullmatch(name):
        raise RefStop(f"{name!r} is not a guide name (guide-<subject>-<state>)")
    if not isinstance(raw, dict):
        stop("its row is not an object")
    extra = sorted(set(raw) - set(_GUIDE_INPUT) - {"tool"})
    if extra:
        stop(f"unknown field(s) {', '.join(extra)}")
    sheet = raw.get("for")
    if not isinstance(sheet, str) or not ANCHOR.fullmatch(sheet):
        stop(f"\"for\" must name the one sheet it serves (anchor-<name>-<state>), not {sheet!r}; a plate has no "
             "figure on a plain ground for the silhouette rule to read, so a guide for a plate is not registered")
    size = raw.get("size")
    if (not isinstance(size, list) or len(size) != 2 or any(type(v) is not int for v in size)
            or tuple(size) not in colab_jobs.SHEETS_SIZES):
        stop(f"size {size!r} is not a sheet size ({', '.join(f'{w}x{h}' for w, h in colab_jobs.SHEETS_SIZES)})")
    stated = raw.get("maps")
    if not isinstance(stated, dict) or set(stated) - set(GUIDE_MAPS) or not {"clay", "matte"} <= set(stated):
        stop(f"\"maps\" must hold clay and matte, and of the others only {', '.join(sorted(set(GUIDE_MAPS) - {'clay', 'matte'}))}")
    maps, pictures = {}, {}
    for which in sorted(stated):
        m = stated[which]
        if not isinstance(m, dict) or set(m) - set(_MAP_INPUT) - {"file", "bytes", "mode", "pixels_sha256"} \
                or not _hex64(m.get("sha256")):
            stop(f"map {which} must state its sha256 (64 hex), and beside it only {', '.join(_MAP_INPUT[1:])}")
        path = guide_file(root, name, which)
        if not path.is_file():
            stop(f"{path.relative_to(root).as_posix()} is not in this title's folder (a guide's pictures are kept "
                 "out of git; fetch them from the private store)")
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != m["sha256"]:
            stop(f"map {which}: the file's sha256 {digest[:12]} differs from the stated {m['sha256'][:12]}; the "
                 "picture changed since it was stated")
        try:
            im = Image.open(io.BytesIO(data))
            im.load()
        except (OSError, ValueError) as e:
            stop(f"map {which} cannot be read as a picture ({type(e).__name__}: {e})")
        if im.format != "PNG" or im.mode not in GUIDE_MAPS[which]:
            stop(f"map {which} must be a PNG of mode {' or '.join(GUIDE_MAPS[which])}, not {im.format} {im.mode}")
        if list(im.size) != size:
            stop(f"map {which} is {im.size[0]}x{im.size[1]}, not the row's {size[0]}x{size[1]}")
        maps[which] = {"file": path.relative_to(root).as_posix(), "sha256": digest, "bytes": len(data),
                       "mode": im.mode, "pixels_sha256": importcheck.pixels_sha256(im),
                       **{k: m[k] for k in _MAP_INPUT[1:] if k in m}}
        pictures[which] = im
    scene = raw.get("scene")
    if not isinstance(scene, dict) or not _line(scene.get("script")) or not _hex64(scene.get("sha256")):
        stop("\"scene\" must name the scene script and its sha256 ({script, sha256, ...camera})")
    measured = raw.get("measured")
    if not isinstance(measured, dict) or not measured:
        stop("\"measured\" must hold what the maker measured through the guide's camera (digits, tip positions, gaps)")
    if raw.get("origin") != GUIDE_ORIGIN:
        stop(f"\"origin\" must be {GUIDE_ORIGIN!r}: a guide is the studio's own rendering, never a found picture")
    assets = raw.get("third_party_assets")
    if not isinstance(assets, list) or any(not isinstance(a, dict) or not _line(a.get("name"))
                                           or not _line(a.get("licence")) for a in assets):
        stop("\"third_party_assets\" must be a list, empty or of {name, licence, ...} rows: what the scene uses that "
             "the studio did not make is stated, never left unsaid")
    if not _line(raw.get("made_by")) or not _identity(raw["made_by"]):
        stop("\"made_by\" must say who made the guide, in plain ASCII letters and digits")
    review = raw.get("review")
    if not isinstance(review, dict) or set(review) - set(_REVIEW_KEYS):
        stop(f"\"review\" must be the independent review's row ({', '.join(_REVIEW_KEYS)})")
    if review.get("verdict") != "pass":
        stop(f"its independent review's verdict is {review.get('verdict')!r}, not \"pass\"; a guide is registered only "
             "after a review by someone who did not make it passed it")
    if not _line(review.get("by")) or not _line(review.get("at")) or not _identity(review["by"]):
        stop("its review must say who reviewed it and when (by, at), the reviewer in plain ASCII letters and digits")
    if _same_person(review["by"], raw["made_by"]):
        stop(f"its reviewer is its maker ({_identity(review['by'])!r} against {_identity(raw['made_by'])!r}: the same "
             "words once case, spacing and letter forms are set aside, or one name inside the other); a maker never "
             "passes their own guide")
    report = review.get("report")
    rel = Path(report) if _line(report) else None
    if rel is None or rel.is_absolute() or ".." in rel.parts or not _hex64(review.get("sha256")):
        stop("its review must name the report (a path inside the repository) and the report's sha256")
    shows = raw.get("shows_child")
    if type(shows) is not bool:
        stop("\"shows_child\" must be true or false: whether any map shows a child is stated, never left unsaid")
    if review.get("shows_child") is not shows:
        stop(f"its row says shows_child {str(shows).lower()} and its review says {review.get('shows_child')!r}; the "
             "reviewer answers that question too, and the two must agree")
    text = None
    if repo is not None:
        try:
            text = _report_bytes(repo, report)
            if hashlib.sha256(text).hexdigest() != review["sha256"]:
                stop(f"its review report {rel.as_posix()} changed since the review row was written (sha256 differs)")
            verdict, who = _said(text, REVIEW_LINE, name)
        except RefStop as e:
            if str(e).startswith(f"guide {name}: "):
                raise
            stop(f"its review: {e}")
        if verdict != "PASS" or _identity(who) != _identity(review["by"]):
            stop(f"its review report says \"{verdict} by {who}\" of it, not \"PASS by {review['by']}\"; the pass is "
                 "the report's, never the manifest's alone")
        unnamed = [w for w in sorted(maps) if w != "matte" and maps[w]["sha256"].encode() not in text]
        if unnamed:
            stop(f"its review report does not name the sha256 of the {', '.join(unnamed)} map(s) registered here: "
                 "the review is of other bytes")
    tool = {}
    follow = importcheck.guide_follow(pictures["clay"], pictures["matte"])
    if follow.get("verdict") == "unreviewed" or follow.get("iou", 0) < MATTE_AGREES:
        stop(f"its matte does not outline its own clay figure (overlap {follow.get('iou')}, at least {MATTE_AGREES}"
             f"{'; ' + follow['detail'] if follow.get('detail') else ''}): the matte is of another picture, or the "
             "clay has no plain ground")
    tool["clay_follow_iou"] = follow["iou"]
    floor = raw.get("repaint_min_chroma", importcheck.REPAINT_MIN)
    paint = importcheck.guide_repaint(pictures["clay"], pictures["clay"], pictures["matte"], floor,
                                      exclude=pictures.get("garment") if shows else None)
    if paint.get("verdict") == "unreviewed":
        stop(f"the repaint test cannot be made on it: {paint['detail']}")
    if paint["chroma"] * 2 > paint["min"]:
        stop(f"its clay reads a chroma of {paint['chroma']} inside the matte, more than half the repaint floor "
             f"{paint['min']}: the repaint test could not tell a repainted figure from this rendering")
    tool["clay_chroma"], tool["repaint_min_chroma"] = paint["chroma"], paint["min"]
    child = {}
    if shows:
        if raw.get("child_clothed") is not True or not _line(raw.get("clothing"), 200):
            stop("it shows a child, so the child must be modelled clothed: \"child_clothed\": true and a \"clothing\" "
                 "line saying what the child wears (an unclothed figure of a child is never registered)")
        if review.get("child_clothed_in_every_map") is not True:
            stop("it shows a child and its review did not answer \"is the child clothed in every map\" with yes")
        if review.get("garment_matte_is_whole_garment") is not True:
            stop("it shows a child and its review did not answer \"is the garment matte this child's whole garment\" "
                 "with yes (garment_matte_is_whole_garment)")
        if "garment" not in maps or "child" not in maps:
            stop("it shows a child and lacks a map: \"child\" (the child alone, white on black) and \"garment\" (the "
                 "child's garment, white on black) are both required")
        if review.get("child_matte_is_whole_child") is not True \
                or review.get("child_matte_sha256") != maps["child"]["sha256"]:
            stop("it shows a child and its review did not answer \"does the child map cover the whole child and "
                 "nothing else\" with yes for the very map registered here (child_matte_is_whole_child: true and "
                 f"child_matte_sha256: {maps['child']['sha256'][:12]}...); the garment floor is a share of that map, "
                 "so an undersized map defeats it and only a person can say whose outline it is")
        shape = (size[1], size[0])
        figure, kid, inside = (importcheck._matte(pictures[w], shape) for w in ("matte", "child", "garment"))
        if kid.mean() < CHILD_FRAME_MIN or float((kid & figure).sum() / max(1, kid.sum())) < GARMENT_INSIDE:
            stop(f"its child matte covers {round(float(kid.mean()), 4)} of the frame (at least {CHILD_FRAME_MIN}) and "
                 f"must lie inside the figure's matte (at least {GARMENT_INSIDE} of it): it is not the child of this guide")
        one = importcheck.largest_region(importcheck._small(pictures["child"], "L", Image.BILINEAR) > 127.5)
        if one < importcheck.CHILD_ONE_REGION:
            stop(f"its child matte is not one connected region (its largest region is {round(one, 4)} of it, at least "
                 f"{importcheck.CHILD_ONE_REGION}): a child is one figure, and dots, stripes or scattered patches "
                 "are a sample of one, not its outline")
        floor_g = raw.get("garment_min_share", importcheck.GARMENT_SHARE_MIN)
        if isinstance(floor_g, bool) or not isinstance(floor_g, (int, float)) \
                or not importcheck.GARMENT_SHARE_MIN <= floor_g < 1:
            stop(f"garment_min_share {floor_g!r} is not a share from {importcheck.GARMENT_SHARE_MIN} up to 1 (a guide "
                 "may raise the floor, never lower it)")
        on_child = float((inside & kid).sum() / inside.sum()) if inside.any() else 0.0
        share = float((inside & kid).sum() / kid.sum())
        if on_child < GARMENT_INSIDE:
            stop(f"its garment matte is empty or does not lie on the child ({round(on_child, 4)} of it is inside the "
                 f"child's own matte, at least {GARMENT_INSIDE}): a garment matte on the adult or the ground guards "
                 "nothing")
        if share < floor_g:
            stop(f"its garment matte covers {round(share, 4)} of the child's own matte, under the floor {floor_g}: a "
                 "clothed child's garment is most of the child (a matte of a few pixels would pass a dot of colour)")
        if share > importcheck.GARMENT_SHARE_MAX:
            stop(f"its garment matte covers {round(share, 4)} of the child's matte, over {importcheck.GARMENT_SHARE_MAX}: "
                 "a garment that is the whole child leaves no head and no hands, which a clothed child always shows. "
                 "The child map is the garment's own outline or a patch of it, not the whole child")
        c = raw.get("child")
        if not isinstance(c, dict) or set(c) != {"reference", "garment_box", "skin_box"} \
                or not isinstance(c["reference"], str) or not ANCHOR.fullmatch(c["reference"]):
            stop("\"child\" must be {reference: the child's frozen sheet (anchor-<name>-<state>), garment_box, "
                 "skin_box}: where on that sheet the garment's and the skin's colours are sampled")
        try:
            frozen = resolve(root, c["reference"], record)
        except RefStop as e:
            stop(f"the child's sheet: {e}")
        with Image.open(io.BytesIO(frozen["data"])) as ref:
            on_sheet = importcheck.child_sheet(ref, c["garment_box"], c["skin_box"], floor_g)
        if on_sheet["verdict"] != "pass":
            stop(f"the sampling boxes on {c['reference']}: {on_sheet['detail']}")
        boxes = {"child_reference_sha256": frozen["sha256"], "garment_box": list(c["garment_box"]),
                 "skin_box": list(c["skin_box"])}
        if {k: review.get(k) for k in boxes} != boxes:
            stop("its review row must repeat what the reviewer checked: child_reference_sha256 (the child's frozen "
                 f"sheet as it is now, {frozen['sha256'][:12]}), garment_box and skin_box, equal to the ones registered "
                 "here. When the child's sheet was frozen again since the review, the review is of the earlier "
                 "sheet: have the boxes reviewed on the new one and register it again")
        if text is not None:
            lines = [frozen["sha256"]] + [f"{k}: {json.dumps(boxes[k])}" for k in ("garment_box", "skin_box")]
            missing = [w for w in lines if w.encode() not in text]
            if missing:
                stop(f"its review report does not state {'; '.join(missing)}: the reviewer names the child's sheet by "
                     "its sha256 and both sampling boxes, written exactly so")
        tool.update({"garment_on_child": round(on_child, 4), "garment_share_of_child": round(share, 4),
                     "garment_max_share": importcheck.GARMENT_SHARE_MAX, "child_one_region": round(one, 4),
                     "garment_min_share": float(floor_g), "child_share_of_frame": round(float(kid.mean()), 4),
                     "child_reference_sha256": frozen["sha256"], "child_colours_apart": on_sheet["colours_apart"],
                     "sheet_garment_share": on_sheet["garment_share"], "sheet_skin_share": on_sheet["skin_share"]})
        child = {"child_clothed": True, "clothing": raw["clothing"].strip(),
                 "child": {"reference": c["reference"], "garment_box": list(c["garment_box"]),
                           "skin_box": list(c["skin_box"])},
                 **({"garment_min_share": floor_g} if "garment_min_share" in raw else {})}
    elif any(k in raw for k in ("child_clothed", "clothing", "child", "garment_min_share")) \
            or {"garment", "child"} & set(maps) or any(k in review for k in _CHILD_REVIEW):
        stop("it says it shows no child and carries a child's fields (child_clothed, clothing, child, a garment or "
             "child matte or the review's answers about a child); say which it is")
    return {"for": sheet, "size": list(size), "maps": maps, "scene": dict(scene), "measured": dict(measured),
            "origin": GUIDE_ORIGIN, "third_party_assets": [dict(a) for a in assets], "made_by": raw["made_by"].strip(),
            "shows_child": shows, **child, "review": dict(review),
            **({"repaint_min_chroma": floor} if "repaint_min_chroma" in raw else {}), "tool": tool}


def register_guides(root, manifest: dict, repo, replace=()) -> Path:
    """Register geometry guides: {"guides": {name: {for, size, maps: {clay: {sha256}, matte: {sha256}, ...}, scene,
    measured, origin, third_party_assets, made_by, shows_child, review, ...}}} -> <root>/refs/guides.json.

    Nothing in the manifest is trusted (`_guide_row`): every picture is read again from <root>/refs/guides/ and must
    hash to what the manifest states; the review must have passed, be by someone other than the maker, and its report
    (read from `repo`) must hash as stated and name the bytes registered. A registered name keeps its row unless
    `replace` names it (True for all); registering the same row again changes nothing. All or nothing. One
    refs/guides_registered event records the names and each row's sha256."""
    root = Path(root)
    rows = manifest.get("guides") if isinstance(manifest, dict) else None
    if not isinstance(rows, dict) or not rows or set(manifest) - {"guides", "schema"}:
        raise RefStop("the manifest must be {\"guides\": {\"guide-<subject>-<state>\": {...}}} with at least one guide")
    if repo is None:
        raise RefStop("registering a guide needs the repository, where its review's report is read again")
    record = Record.load(root)
    doc = load_guides(root)
    allowed = set(rows) if replace is True else set(replace or ())
    for name in sorted(rows):
        row = _guide_row(root, name, rows[name], repo=repo, record=record)
        old = doc["guides"].get(name)
        if old is not None and old != row and name not in allowed:
            raise RefStop(f"guide {name} is registered with another row ({guide_row_sha256(old)[:12]}); a new row "
                          "replaces it only with replace (refpipe-guides --register ... --replace NAME), and a job "
                          "built from the old row no longer passes --check-job")
        doc["guides"][name] = row
    p = guides_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".guides-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    record.event("refs", "guides_registered", {
        "guides": {n: guide_row_sha256(doc["guides"][n]) for n in sorted(rows)},
        "maps": {n: {w: [m["sha256"], m["pixels_sha256"]] for w, m in doc["guides"][n]["maps"].items()}
                 for n in sorted(rows)},   # so the title knows its guides' pictures even without the registry file
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    return p


def check_guides(root, repo=None, names=None) -> dict:
    """{name: [problems]} of the registered guides (all, or `names`): each row is built again from its own statements
    and its files and must come out the same. A name that is not registered is a problem too. Reads only."""
    doc = load_guides(root)
    out = {}
    for name in sorted(names if names is not None else doc["guides"]):
        row = doc["guides"].get(name)
        if row is None:
            out[name] = [f"guide {name} is not registered in refs/guides.json (refpipe-guides --register)"]
            continue
        try:
            again = _guide_row(root, name, row, repo=repo)
            out[name] = [] if again == row else [
                f"guide {name}: its row is not what its files and statements give (fields "
                f"{', '.join(sorted(k for k in set(row) | set(again) if row.get(k) != again.get(k)))}); it was "
                "edited by hand or a rule changed: register it again"]
        except RefStop as e:
            out[name] = [str(e)]
    return out


def guide(root, name: str, repo=None) -> dict:
    """The registered row of a guide whose pictures and statements still give that row; RefStop otherwise."""
    if not isinstance(name, str) or not GUIDE.fullmatch(name):
        raise RefStop(f"{name!r} is not a guide name (guide-<subject>-<state>)")
    problems = check_guides(root, repo=repo, names=[name])[name]
    if problems:
        raise RefStop(problems[0])
    return load_guides(root)["guides"][name]


def guide_source(root, name: str, key: str, which: str = GUIDE_SOURCE_MAP, refs=(), repo=None) -> dict:
    """What a reference edit made from a registered guide carries, and the bytes its job packs: the builder's branch
    for a source {"guide": name} of the sheet `key` calls this and adds nothing of its own.

    `refs` are the item's references as the builder resolved them, [{"ref": frozen name, "member", "sha256", "data"}].
    Returns {"source": zip member of the clay, "source_job": "guide", "source_file", "source_sha256", "members":
    {zip member: bytes} (the clay, the matte, a garment matte), "source_guide": the block the import check and
    `check_guide_job` read, "keep": the clause that replaces the fix's keep clause, "instruction_tail",
    "negative_tail": fixed words the builder appends for a guide that shows a child ("" otherwise)}.
    RefStop: an unregistered or changed guide, a guide for another sheet, any map but the clay as the source, a
    reference that is not a frozen anchor (a guide is never an identity, and neither is an unfrozen picture), and a
    guide that shows a child without the child's frozen sheet among the references."""
    import io

    from PIL import Image

    from . import importcheck
    row = guide(root, name, repo=repo)
    if which != GUIDE_SOURCE_MAP:
        raise RefStop(f"guide {name}: only its {GUIDE_SOURCE_MAP} map may be an edit's source, not {which!r} (a depth "
                      "or an edge map as the source turns the paste rule over: an honest result then reads as a paste)")
    if row["for"] != key:
        raise RefStop(f"guide {name} is registered for {row['for']}, not for {key}; a guide serves one sheet")
    refs = list(refs or ())
    for r in refs:
        ref = r.get("ref") if isinstance(r, dict) else None
        if not isinstance(ref, str) or not ANCHOR.fullmatch(ref) or not _hex64(r.get("sha256")) \
                or not isinstance(r.get("data"), bytes) or not isinstance(r.get("member"), str):
            raise RefStop(f"guide {name}: every reference of a guided item is a frozen anchor "
                          f"({{\"ref\": \"anchor-<name>-<state>\"}}), not {ref if ref else 'an unfrozen picture'!r}; a "
                          "guide gives shape and only the owner's frozen picks give identity")
    clay = guide_file(root, name, "clay").read_bytes()
    matte = guide_file(root, name, "matte").read_bytes()
    source, matte_member = f"sources/{GUIDE_SOURCE_JOB}--{name}--clay.png", f"guides/{name}--matte.png"
    members = {source: clay, matte_member: matte}
    with Image.open(io.BytesIO(clay)) as im:
        corr = {r["ref"]: round(importcheck.similarity(im, Image.open(io.BytesIO(r["data"]))), 4) for r in refs}
    block = {"name": name, "map": GUIDE_SOURCE_MAP, "sha256": row["maps"]["clay"]["sha256"], "matte": matte_member,
             "matte_sha256": row["maps"]["matte"]["sha256"], "size": list(row["size"]),
             "row_sha256": guide_row_sha256(row), "scene_sha256": row["scene"]["sha256"],
             "review_sha256": row["review"]["sha256"], "repaint_min_chroma": row["tool"]["repaint_min_chroma"],
             "shows_child": row["shows_child"], "guide_ref_corr": corr}
    instruction_tail = negative_tail = ""
    if row["shows_child"]:
        c = row["child"]
        own = next((r for r in refs if r["ref"] == c["reference"]), None)
        if own is None:
            raise RefStop(f"guide {name} shows a child: its item must name the child's frozen sheet "
                          f"{{\"ref\": \"{c['reference']}\"}} among its references")
        if own["sha256"] != row["tool"]["child_reference_sha256"]:
            raise RefStop(f"guide {name}: {c['reference']} was frozen again since the guide was registered (sha256 "
                          f"{own['sha256'][:12]}, registered {row['tool']['child_reference_sha256'][:12]}); the "
                          "sampling boxes are of the earlier sheet: register the guide again")
        garment = f"guides/{name}--garment.png"
        members[garment] = guide_file(root, name, "garment").read_bytes()
        block["child"] = {"garment": garment, "garment_sha256": row["maps"]["garment"]["sha256"],
                          "clothing": row["clothing"],
                          "reference": {"ref": c["reference"], "member": own["member"], "sha256": own["sha256"],
                                        "garment_box": list(c["garment_box"]), "skin_box": list(c["skin_box"])}}
        instruction_tail = f"{row['clothing'].rstrip('.')}. {CHILD_CLOTHED}"
        negative_tail = ", ".join(CHILD_NEGATIVE)
    return {"source": source, "source_job": GUIDE_SOURCE_JOB, "source_file": f"{name}--clay.png",
            "source_sha256": block["sha256"], "members": members, "source_guide": block, "keep": GUIDE_KEEP,
            "instruction_tail": instruction_tail, "negative_tail": negative_tail}


def _job_zip(root, record, job: str) -> Path:
    """The inputs.zip the record holds for a built job; OSError when it holds none (a zip the record does not name is
    not the job's)."""
    art = next((a for a in record.data["artifacts"]
                if a["kind"] == "colab_job" and a["meta"].get("job_id") == job and a["meta"].get("inputs_zip")), None)
    if art is None:
        raise OSError("the record holds no inputs.zip for the job")
    return Path(root) / art["meta"]["inputs_zip"]


def check_guide_job(root, job: str, repo=None) -> dict:
    """The independent plan check of a built job's guided items, from the job's own inputs.zip, the registry and
    refs.json alone (it trusts nothing the builder printed). {"job", "guided": N, "items": [{key, guide, problems,
    guide_ref_corr}], "problems": [...]}: the job passes only when it holds at least one guided item and no problem.

    Per guided item: the job is an edit of the references; the guide is registered and still gives its row, and the
    row's sha256 is the item's; the row serves this very sheet; the source is the clay, and the clay and matte packed
    in the zip hash to the registry's; no mask and no canvas; every reference is a frozen anchor whose packed bytes
    hash to the frozen sha256; the instruction carries the guide's keep clause and neither of the fix clauses; a
    guide that shows a child has the child's frozen sheet as a reference, its garment matte packed, the clothing
    words in the instruction and every fixed word in the negative prompt. An item that names a guide anywhere
    without the block is a problem too. Reads only."""
    import zipfile

    from . import importcheck
    root = Path(root)
    record = Record.load(root)
    out = {"job": job, "guided": 0, "items": [], "problems": []}
    try:
        z = zipfile.ZipFile(_job_zip(root, record, job))
        doc = json.loads(z.read("job.json"))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        out["problems"].append(f"{job}: its inputs.zip cannot be read ({type(e).__name__}: {e})")
        return out
    registry, frozen = load_guides(root), load(root)

    if not isinstance(doc, dict):
        out["problems"].append(f"{job}: the job.json of its inputs.zip is not an object")
        return out

    def packed(member):
        try:
            return hashlib.sha256(z.read(member)).hexdigest()
        except importcheck.UNREADABLE:   # absent, or damaged: not the registered bytes either way
            return None

    with z:
        for item in doc.get("items") or []:
            if not isinstance(item, dict):
                continue
            g, why = item.get("source_guide"), []
            named = [item.get("source"), item.get("source_job"), item.get("source_file")]
            for r in item.get("refs") or []:
                named += [r.get(k) for k in ("member", "ref", "job", "file")] if isinstance(r, dict) else [r]
            mentions = [v for v in named if isinstance(v, str) and (
                v == GUIDE_SOURCE_JOB or GUIDE.fullmatch(v) or Path(v).name.startswith(("guide-", "guide--"))
                or v.startswith("guides/"))]
            if g is None:
                if mentions:
                    out["problems"].append(f"{item.get('key')}: names a guide ({mentions[0]}) and carries no "
                                           "source_guide block; a guide enters a job only as a registered source")
                continue
            out["guided"] += 1
            name = g.get("name") if isinstance(g, dict) else None
            row = registry["guides"].get(name) if isinstance(name, str) else None
            entry = {"key": item.get("key"), "guide": name, "problems": why,
                     "guide_ref_corr": g.get("guide_ref_corr") if isinstance(g, dict) else None}
            out["items"].append(entry)
            if doc.get("kind") != "edit" or doc.get("target") != colab_jobs.SHEETS_TARGET:
                why.append(f"the job is a {doc.get('kind')} of {doc.get('target')}; a guide serves an edit of "
                           f"{colab_jobs.SHEETS_TARGET} only")
            if row is None:
                why.append(f"guide {name!r} is not registered in refs/guides.json")
                continue
            why += check_guides(root, repo=repo, names=[name])[name]
            if g.get("row_sha256") != guide_row_sha256(row):
                why.append(f"guide {name}: its registry row changed since the job was built (row sha256 "
                           f"{guide_row_sha256(row)[:12]}, the item's {str(g.get('row_sha256'))[:12]})")
            base = colab_jobs.CANDIDATE_SUFFIX.sub("", str(item.get("key")))   # the file the cell writes is the key's
            if row["for"] != base or item.get("base", base) != base:
                why.append(f"guide {name} is registered for {row['for']}, and the item is "
                           f"{base if row['for'] != base else item.get('base')}")
            if g.get("repaint_min_chroma") != row["tool"]["repaint_min_chroma"]:
                why.append(f"the item's repaint floor {g.get('repaint_min_chroma')!r} is not the registered "
                           f"{row['tool']['repaint_min_chroma']}")
            if g.get("map") != GUIDE_SOURCE_MAP or item.get("source_job") != GUIDE_SOURCE_JOB \
                    or item.get("source") != f"sources/{GUIDE_SOURCE_JOB}--{name}--clay.png":
                why.append(f"the item's source is not the guide's {GUIDE_SOURCE_MAP} map")
            for what, member, want in (("clay", item.get("source"), row["maps"]["clay"]["sha256"]),
                                       ("matte", g.get("matte"), row["maps"]["matte"]["sha256"])):
                got = packed(member)
                stated = g.get("sha256" if what == "clay" else "matte_sha256")
                if got != want or stated != want or (what == "clay" and item.get("source_sha256") != want):
                    why.append(f"the {what} packed in the job ({str(got)[:12]}; the item states {str(stated)[:12]}) is "
                               f"not the registered one ({want[:12]})")
            if item.get("mask") is not None or item.get("canvas") is not None:
                why.append("a guided item takes no mask and no canvas (the figure is repainted whole)")
            refs = [r for r in item.get("refs") or [] if isinstance(r, dict)]
            if len(refs) != len(item.get("refs") or []) or len(refs) > colab_jobs.MAX_EDIT_REFS:
                why.append(f"its references are not a list of at most {colab_jobs.MAX_EDIT_REFS} objects")
            for r in refs:
                ref = r.get("ref")
                pick = frozen["anchors"].get(ref) if isinstance(ref, str) and ANCHOR.fullmatch(ref) else None
                if pick is None:
                    why.append(f"reference {ref or r.get('member')!r} is not a frozen anchor of refs/refs.json")
                elif not (packed(r.get("member")) == r.get("sha256") == pick.get("sha256")):
                    why.append(f"reference {ref}: the bytes packed in the job are not the frozen pick's "
                               f"({str(pick.get('sha256'))[:12]})")
            text, negative = str(item.get("instruction") or ""), str(item.get("negative") or "").lower()
            if GUIDE_KEEP not in text or colab_jobs.EDIT_KEEP in text or colab_jobs.EDIT_COMPOSE_KEEP in text:
                why.append("the instruction does not carry the guide's keep clause in place of a fix's (a fix keeps "
                           "colours and shading, and a guide's are grey clay)")
            if g.get("shows_child") is not row["shows_child"]:
                why.append("the item and the registry disagree on whether the guide shows a child")
            if row["shows_child"]:
                c, want = g.get("child") if isinstance(g.get("child"), dict) else {}, row["child"]
                ref = c.get("reference") if isinstance(c.get("reference"), dict) else {}
                own = next((r for r in refs if r.get("ref") == want["reference"]), None)
                if own is None or ref.get("ref") != want["reference"] or ref.get("member") != own.get("member") \
                        or own.get("sha256") != row["tool"]["child_reference_sha256"]:
                    why.append(f"the guide shows a child and the child's frozen sheet {want['reference']} (as it was "
                               "when the guide was registered) is not among the item's references")
                if ref.get("garment_box") != want["garment_box"] or ref.get("skin_box") != want["skin_box"]:
                    why.append("the item's sampling boxes are not the registry's")
                if packed(c.get("garment")) != row["maps"]["garment"]["sha256"]:
                    why.append("the garment matte packed in the job is not the registered one")
                if row["clothing"].rstrip(".") not in text or CHILD_CLOTHED not in text:
                    why.append("the instruction does not carry the fixed clothing words of a guide that shows a child")
                missing = [w for w in CHILD_NEGATIVE if w not in negative]
                if missing:
                    why.append(f"the negative prompt lacks the fixed word(s) {', '.join(missing)}")
            try:   # the margin the paste rule will have: the clay against each reference, measured again
                clay = importcheck._open(z, item["source"])
                entry["guide_ref_corr"] = {r.get("ref"): round(importcheck.similarity(
                    clay, importcheck._open(z, r["member"])), 4) for r in refs}
            except importcheck.UNREADABLE:
                pass
    if not out["guided"] and not out["problems"]:
        out["problems"].append(f"{job} holds no item made from a guide")
    out["problems"] += [f"{i['key']}: {p}" for i in out["items"] for p in i["problems"]]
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


def character_of(anchor: str, chars) -> str:
    """The world-bible character an anchor name belongs to: the one whose "anchor_refs" lists that very name; else the
    one the whole name spells (anchor-rahamat-after is rahamat_after, not rahamat); else the one its <who> names
    (`bible_id`; "mini" cannot name mini_child, so mini_child lists anchor-mini-default). None when no character owns
    it; RefStop when two list it."""
    if not isinstance(chars, dict):
        return None
    owners = [c for c, entry in chars.items() if isinstance(entry, dict) and isinstance(entry.get("anchor_refs"), list)
              and anchor in entry["anchor_refs"]]
    if len(owners) > 1:
        raise RefStop(f"{anchor} is listed in the anchor_refs of {', '.join(sorted(owners))}; one character owns a "
                      "reference sheet")
    if owners:
        return owners[0]
    return bible_id(anchor[len("anchor-"):].replace("-", ""), chars) or bible_id(_who(anchor), chars)


def _unowned(names, chars, bp) -> str:
    return (f"frozen anchors of {', '.join(sorted({_who(n) for n in names}))} name no character of {bp}: add the character to the bible (its "
            "id is the anchor's <who>), or list the anchor in that character's anchor_refs, then freeze again")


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
        who = character_of(name, chars)
        if who is None or not isinstance(chars[who], dict):
            missing.append(name)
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
        raise RefStop(_unowned(missing, chars, bp))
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
    cid = character_of(anchor, chars)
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
