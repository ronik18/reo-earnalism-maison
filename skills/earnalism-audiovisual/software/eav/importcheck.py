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
               boxes: every pixel the notebook's mask_alpha gives weight 0 equals the source's (both decoded from PNG,
               RGB; the composite copies those pixels, so the largest difference allowed is MASK_TOLERANCE). A fail
               means the paste-back did not hold, and `pick` refuses the candidate. Only masked items carry this row.

`check_files(root, job_id, inputs_zip, files, resolve)` writes review/import-check-<job>.json (eav.import-check/1: per candidate key, file, sha256 and both
verdicts) and appends one gate row per flagged candidate and kind to learning/defects.jsonl (features from the plan's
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

from . import defects

SCHEMA = "eav.import-check/1"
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


def mask_outside(candidate, source, mask) -> dict:
    """{"verdict": "pass" | "fail", "max_diff", "pixels"}: the candidate against its source outside a masked item's
    grown and feathered boxes (mask_alpha == 0); "pixels" counts the outside pixels that differ."""
    from .colab_jobs import edit_cell_helpers
    cand, src = np.asarray(candidate.convert("RGB")), np.asarray(source.convert("RGB"))
    if cand.shape != src.shape:
        return {"verdict": "fail", "max_diff": None, "pixels": None,
                "detail": f"the candidate is {cand.shape[1]}x{cand.shape[0]}, its source {src.shape[1]}x{src.shape[0]}"}
    alpha = edit_cell_helpers()["mask_alpha"]((src.shape[1], src.shape[0]), mask["boxes"], int(mask["grow"]),
                                              int(mask["feather"]))
    diff = np.abs(cand.astype(np.int16) - src.astype(np.int16)).max(axis=2)[alpha == 0]
    worst = int(diff.max()) if diff.size else 0
    return {"verdict": "fail" if worst > MASK_TOLERANCE else "pass", "max_diff": worst,
            "pixels": int((diff > MASK_TOLERANCE).sum())}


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


def check_files(root, job_id, inputs_zip, files: dict, resolve=None) -> dict:
    """The eav.import-check/1 document of one edit job's candidates ({stem: path}); writes it and the defect rows."""
    root = Path(root)
    z, items = _items(inputs_zip)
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
            if isinstance(item.get("mask"), dict):
                row["mask_outside"] = mask_outside(cand, _open(z, item["source"]), item["mask"])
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
        out.append(row)
    z.close()
    doc = {"schema": SCHEMA, "job": job_id, "ref_min": REF_MIN, "candidates": out}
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
