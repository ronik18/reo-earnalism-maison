"""The import check of an edit job's candidates (lessons 1 and 9 of the Bengali pilot's 14 Dec 2026 batch).

Run on every edit job at import (and by `pick` when the report is missing), local, CPU and deterministic:

  ref_paste    the candidate is closer to one of its reference images than to its own source layout: the Pearson
               correlation of the 64x64 grey thumbnails, candidate against each ref, is at least REF_MIN and above the
               correlation against the source (image 1). Qwen-Image-Edit-2511, given a close-up face anchor as image 2
               for an identity fix, pasted the anchor whole (16 of 22 candidates of legs 05-08). On the 177 candidates
               of the 14 Dec batch with an independent canon review this flags 38 of the 42 reference leaks and no other
               candidate. A candidate with no refs passes. `pick` refuses a flagged candidate without a recorded
               `--override-ref-paste KEY="reason"` (a person looked).
  black_bands  a flat band along an edge: at least BAND_MIN_PX lines from the edge with a spread of at most BAND_SPREAD
               and a mean of at most BAND_DARK that stay within 6 of the first line, ending with a step of at least
               BAND_STEP into the picture before a quarter of the side (a dark painted wall has no step). This catches
               the dark 7-9 px bottom strip and the letterbox bars of the batch (f01s026-4, f01s027-5); qc's black_bars
               and film.still_band need 2% of the height (15 px here). The fix recipe is "centre_crop_rescale"
               (references/fix-recipes.json; film.trim_still_bands does it on CPU).
  mask_outside a masked edit (an item with "mask", reference fixes of 15 Dec 2026) changed only its grown, feathered
               boxes: every pixel the notebook's mask_alpha gives weight 0 equals the source's, exactly, in every
               channel. Both files are compared as decoded, never converted: a candidate of another size, mode
               (RGB against RGBA, say), bit depth or of a lossy format (anything but PNG) fails, because a conversion
               is a change outside the mask too (patchgate.outside; MASK_TOLERANCE is 0 and is not a setting). The row
               carries the leak's pixel count, share, bounding box and its distribution around the mask (by_side),
               and the mask's identity (its boxes, grow, feather, the sha256 of the rebuilt mask and of the helper
               block that built it). A masked item ALWAYS has this row: "unreviewed" when the check could not run
               (no source in inputs.zip, a mask that cannot be rebuilt), and only "pass" lets the candidate through
               `pick` (cli) or a reference freeze (refsheets); there is no override. A fail or an unreviewed row is
               also one `mask_leak` row of the defect ledger (`leak_row`; once per candidate sha256), written at
               import, or by `pick` / the freeze when an older report had none.

`check_files(root, job_id, inputs_zip, files, resolve)` writes review/import-check-<job>.json (eav.import-check/1,
check_version CHECK_VERSION: per candidate key, file, sha256 and its verdicts) and appends one gate row per flagged candidate and kind to learning/defects.jsonl (features from the plan's
shot, when it has one). Nothing here contacts a network or changes an image.
"""
import hashlib
import io
import json
import time
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from . import defects, patchgate

SCHEMA = "eav.import-check/1"
CHECK_VERSION = 3          # 3: exact outside check plus paired inside-patch review signals
LOSSLESS = ("PNG",)        # the formats a masked edit may be delivered in
LEAK_KIND = "mask_leak"    # references/defect-kinds.json
LEAK_RECOVERY = ("rerun the item (job edit with the same mask; a new seed), or widen the mask in the paper edit if the "
                 "fix needs more room; the source stays the reference until a candidate passes")
THUMB = 64
REF_MIN = 0.4
BAND_MIN_PX = 4
BAND_SPREAD = 8.0
BAND_DARK = 64.0
BAND_STEP = 15.0
SIDES = ("top", "bottom", "left", "right")
MASK_TOLERANCE = 0


def _vec(img) -> np.ndarray:
    g = img.convert("L").resize((THUMB, THUMB), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float64).ravel()
    a = a - a.mean()
    n = np.linalg.norm(a)
    return a / n if n else a


def similarity(a, b) -> float:
    """The Pearson correlation of two pictures' 64x64 grey thumbnails (-1 to 1)."""
    return float(np.dot(_vec(a), _vec(b)))


def ref_paste(candidate, source, refs) -> dict:
    """{"verdict": "fail" | "pass", "source_corr", "ref_corr", "ref"}: fail when the candidate is closer to a ref than
    to its source (ref_corr >= REF_MIN and ref_corr > source_corr). `refs` is [(name, image)]."""
    s = similarity(candidate, source)
    best = max(((similarity(candidate, img), name) for name, img in refs), default=(None, None))
    out = {"source_corr": round(s, 4), "ref_corr": None if best[0] is None else round(best[0], 4), "ref": best[1]}
    paste = best[0] is not None and best[0] >= REF_MIN and best[0] > s
    return {"verdict": "fail" if paste else "pass", **out}


def bands(img) -> dict:
    """{side: px} of the flat dark bands along the picture's edges (see the module doc)."""
    y = np.asarray(img.convert("L"), dtype=np.float64)
    out = {}
    for name, lines in zip(SIDES, (y, y[::-1], y.T, y.T[::-1])):
        m, s = lines.mean(axis=1), lines.std(axis=1)
        cap = len(m) // 4
        n = 0
        while n < cap and s[n] <= BAND_SPREAD and m[n] <= BAND_DARK and abs(m[n] - m[0]) <= 6:
            n += 1
        if BAND_MIN_PX <= n < cap and m[n:n + 3].mean() - m[:n].mean() >= BAND_STEP:
            out[name] = n
    return out


def _mask_identity(size, mask, alpha=None) -> dict:
    """What a mask_outside row says about the mask it judged against: the spec, and (when it could be rebuilt) the
    sha256 of the allowed region and its size, with the sha256 of the helper block that rebuilt it."""
    from .colab_jobs import edit_cell_helper_sha256
    out = {k: mask.get(k) for k in ("boxes", "grow", "feather")} if isinstance(mask, dict) else {"spec": repr(mask)}
    out["size"] = list(size)
    out["helpers_sha256"] = edit_cell_helper_sha256()
    if alpha is not None:
        allowed = np.ascontiguousarray(alpha > 0)
        out["allowed_px"] = int(allowed.sum())
        out["sha256"] = hashlib.sha256(json.dumps([out["size"], out.get("boxes"), out.get("grow"), out.get("feather")])
                                       .encode("utf-8") + np.packbits(allowed).tobytes()).hexdigest()
    return out


def mask_outside(candidate, source, mask) -> dict:
    """{"verdict": "pass" | "fail" | "unreviewed", "max_diff", "pixels", "share", "bbox", "by_side", "mask", "detail"}:
    the candidate against its source outside a masked item's grown and feathered boxes (mask_alpha == 0), both as
    decoded (see the module doc). "unreviewed" only when the mask cannot be rebuilt from the item."""
    from .colab_jobs import edit_cell_helpers
    blank = {"max_diff": None, "pixels": None, "share": None, "bbox": None, "by_side": None, "tolerance": MASK_TOLERANCE}
    try:
        alpha = np.asarray(edit_cell_helpers()["mask_alpha"](source.size, mask["boxes"], int(mask["grow"]),
                                                             int(mask["feather"])))
    except (KeyError, TypeError, ValueError) as e:
        return {"verdict": "unreviewed", **blank, "mask": _mask_identity(source.size, mask),
                "detail": f"the item's mask cannot be rebuilt ({type(e).__name__}: {e})"}
    ident = _mask_identity(source.size, mask, alpha)
    fmt = getattr(candidate, "format", None)
    if fmt is not None and fmt not in LOSSLESS:
        return {"verdict": "fail", **blank, "mask": ident,
                "detail": f"the candidate is a {fmt} file; a masked edit is delivered as lossless {' or '.join(LOSSLESS)}"}
    res = patchgate.outside(source, candidate, alpha > 0)
    return {"verdict": res["verdict"], "max_diff": res["max_diff"], "pixels": res["pixels"], "share": res["share"],
            "bbox": res["bbox"], "by_side": res["by_side"], "tolerance": MASK_TOLERANCE, "mask": ident,
            **({"detail": res["detail"]} if res["detail"] else {})}


def leak_row(job_id, stem, sha, leak: dict, stage: str, shot=None, source_sha=None, model=None, at=None) -> dict:
    """The defect-ledger row of a masked edit that did not pass mask_outside (kind LEAK_KIND, source "gate"): the
    candidate and its source by sha256, the mask's identity, what leaked and where, the stage that refused it, the
    model configuration of the job, the reason, the recovery and the disposition. `leak` is the mask_outside row."""
    verdict = leak.get("verdict")
    reason = leak.get("detail") or (f"{leak.get('pixels')} pixel(s) outside the mask differ from the source (largest "
                                    f"difference {leak.get('max_diff')})" if verdict == "fail" else
                                    "the candidate has no passing mask_outside row")
    return {"kind": LEAK_KIND, "key": stem.rsplit("--c", 1)[0], "source": "gate", "at": at or _now(),
            "features": defects.features(shot or {}), "detector": "mask_outside", "sha256": sha, "job": job_id,
            "detail": {"candidate": stem, "candidate_sha256": sha, "source_sha256": source_sha,
                       "mask": leak.get("mask"), "check_version": CHECK_VERSION, "verdict": verdict,
                       "severity": "blocking", "pixels": leak.get("pixels"), "share": leak.get("share"),
                       "max_diff": leak.get("max_diff"), "bbox": leak.get("bbox"), "by_side": leak.get("by_side"),
                       "stage": stage, "model": model, "reason": reason, "recovery": LEAK_RECOVERY,
                       "disposition": "rejected: not pickable, not freezable; the source is unchanged"}}


def record_leak(root, row: dict) -> bool:
    """Append a leak_row once per candidate sha256 (whatever stage saw it first); True when it was written."""
    if any(r.get("source") == "gate" and r.get("detector") == "mask_outside" and r.get("sha256") == row["sha256"]
           for r in defects.read(root)):
        return False
    return defects.append(root, row)


def masked_stems(inputs_zip) -> dict:
    """{candidate stem: mask spec} of the items of an edit job's inputs.zip that carry a mask ({} for a job without)."""
    z, items = _items(inputs_zip)
    z.close()
    return {k: i["mask"] for k, i in items.items() if i.get("mask") is not None}


def _sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


def report_path(root, job_id) -> Path:
    return Path(root) / "review" / f"import-check-{job_id}.json"


def _items(inputs_zip) -> tuple:
    z = zipfile.ZipFile(inputs_zip)
    doc = json.loads(z.read("job.json"))
    return z, {i["key"]: i for i in doc.get("items") or [] if isinstance(i, dict) and i.get("key")}


def _open(z, member):
    return Image.open(io.BytesIO(z.read(member)))


def check_files(root, job_id, inputs_zip, files: dict, resolve=None, model=None) -> dict:
    """The eav.import-check/1 document of one edit job's candidates ({stem: path}); writes it and the defect rows.
    `model` is the job's recorded model configuration (its manifest's model block), kept on a mask-leak row."""
    root = Path(root)
    z, items = _items(inputs_zip)
    any_mask = any(i.get("mask") is not None for i in items.values())
    seen = {(r.get("sha256"), r.get("detector")) for r in defects.read(root) if r.get("source") == "gate"}
    out = []
    for stem, path in sorted(files.items()):
        item = items.get(stem)
        sha = _sha(path)
        cand = Image.open(path)
        row = {"key": stem, "file": Path(path).name, "sha256": sha}
        if item is None or not item.get("source"):
            row["ref_paste"] = {"verdict": "unreviewed", "detail": "the candidate has no item with a source in inputs.zip"}
        else:
            refs = [(r.get("member"), _open(z, r["member"])) for r in item.get("refs") or [] if r.get("member")]
            row["ref_paste"] = ref_paste(cand, _open(z, item["source"]), refs)
        if item is None and any_mask:   # a file of a job with masked items that matches no item: masked or not is unknown
            row["masked"] = True
            row["mask_outside"] = {"verdict": "unreviewed",
                                   "detail": "the candidate matches no item of inputs.zip, in a job with masked items"}
        if item is not None and item.get("mask") is not None:   # a masked item always carries the row; only "pass" passes
            row["masked"] = True
            if not item.get("source"):
                row["mask_outside"] = {"verdict": "unreviewed", "mask": _mask_identity(cand.size, item["mask"]),
                                       "detail": "the masked item has no source in inputs.zip"}
            else:
                row["mask_outside"] = mask_outside(cand, _open(z, item["source"]), item["mask"])
                row["source_sha256"] = hashlib.sha256(z.read(item["source"])).hexdigest()
                try:
                    from .colab_jobs import edit_cell_helpers
                    source = _open(z, item["source"])
                    m = item["mask"]
                    alpha = edit_cell_helpers()["mask_alpha"](source.size, m["boxes"], int(m["grow"]), int(m["feather"]))
                    row["patch_inside"] = patchgate.inspect_patch(source, cand, np.asarray(alpha) > 0)
                except (KeyError, TypeError, ValueError):
                    row["patch_inside"] = {"verdict": "unreviewed", "detail": "the patch region cannot be rebuilt"}
        b = bands(cand)
        row["black_bands"] = ({"verdict": "fail", "sides": b, "recipe": "centre_crop_rescale"} if b
                              else {"verdict": "pass", "sides": {}})
        shot = resolve(stem) if resolve else None
        for det, kind in (("ref_paste", "ref_paste"), ("black_bands", "black_bands")):
            if row[det]["verdict"] == "fail" and (sha, det) not in seen:
                defects.append(root, {"kind": kind, "key": stem.rsplit("--c", 1)[0], "source": "gate", "at": _now(),
                                      "features": defects.features(shot or {}), "detector": det, "sha256": sha,
                                      "job": job_id, "detail": {k: v for k, v in row[det].items() if k != "verdict"}})
                seen.add((sha, det))
        leak = row.get("mask_outside")
        if leak is not None and leak["verdict"] != "pass":
            record_leak(root, leak_row(job_id, stem, sha, leak, "import", shot, row.get("source_sha256"), model))
        out.append(row)
    z.close()
    doc = {"schema": SCHEMA, "check_version": CHECK_VERSION, "job": job_id, "ref_min": REF_MIN, "candidates": out}
    path = report_path(root, job_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return doc


def load(root, job_id):
    """The job's report, or None when there is none or it is not an eav.import-check/1 document."""
    try:
        doc = json.loads(report_path(root, job_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and doc.get("schema") == SCHEMA else None


def by_sha(doc) -> dict:
    return {c["sha256"]: c for c in (doc or {}).get("candidates") or [] if isinstance(c, dict) and c.get("sha256")}
