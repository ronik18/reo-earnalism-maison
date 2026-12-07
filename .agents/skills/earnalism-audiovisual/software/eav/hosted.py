"""The hosted-clip route (owner approval 7 Dec 2026, references/hosted-clips.md): clips made on vidIQ with MiniMax H3 768p or
Veo 3.1 Lite/Fast 720p, imported by hash for the shots whose approved plan motion is `hosted`.

eav never calls a provider and spends nothing: root runs the vidIQ call and writes a spec (`eav import-hosted --spec
hosted.json`, schema eav.hosted-clips/1). This module verifies the spec's clips and holds the rules the import enforces:

  models  only the three allowed models, each at its one resolution; any other hosted model is refused.
  terms   references/hosted-terms.json (eav.hosted-terms/1): a model is imported only when the owner has recorded the
          terms version, the date read, who read them and that commercial use of the outputs is allowed. The shipped file
          leaves them null: nothing hosted is imported until the owner fills them. eav states no provider terms.
  sizes   the clip's size must be the plan shot's hosted_res (1344x768 or 1280x720); the encoder scales to
          film.CLIP_SCALE_W and crops only that overscan; the receipt records source size, scale factor and crop.
  length  one clip covers its shot alone plus shotplan.CHAIN_MARGIN frames at the film rate (24 fps), by the clip's
          measured fps; never frozen, looped or slowed.
  caps    2,640 credits per film and 3,600 per month (the UTC month of the import, from the clock here, never from the
          spec) are hard refusals, counted from a credit ledger kept beside the
          allowance ledger (<ledger>.hosted-credits.json). The dollar cap needs the owner's usd_per_credit
          (references/hosted-policy.json); without it that check is reported as unchecked.
  drift   the clip's first and last frame against its start still (the owner's picked still of that shot).
"""
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from . import film, shotplan
from .adopt import Refused
from .record import sha256_file

REFS = Path(__file__).resolve().parents[2] / "references"
TERMS_PATH = REFS / "hosted-terms.json"
POLICY_PATH = REFS / "hosted-policy.json"
SPEC_SCHEMA = "eav.hosted-clips/1"
TERMS_SCHEMA = "eav.hosted-terms/1"
POLICY_SCHEMA = "eav.hosted-policy/1"
LEDGER_SCHEMA = "eav.hosted-credits/1"
PROVIDER = "vidIQ"
# model -> (resolution label, source size). Owner approval, 7 Dec 2026: these three and no other hosted model.
MODELS = {"minimax-h3": ("768p", "1344x768"), "veo-3.1-lite": ("720p", "1280x720"), "veo-3.1-fast": ("720p", "1280x720")}
FILM_CREDIT_CAP = 2640     # vidIQ credits per film: a hard refusal. 900 until 7 Dec 2026, raised for the Bharat Chapter 1 hybrid film (22 Veo 3.1 Lite clips = 1,760 credits, plus one retake of half = 2,640) on the owner's words "Raise the month or title cap as much as needed. Do not compromise on quality."
MONTH_CREDIT_CAP = 3600    # vidIQ credits per calendar month (UTC month of the import clock), all titles: a hard refusal
TITLE_USD_CAP = 10.0       # US$ per title: checked only with the owner's usd_per_credit
MIN_FPS, MAX_FPS = 23.5, 60.5   # below the film rate a clip would repeat frames; above, frames are dropped, never interpolated
# Drift against the start still: first-cut, UNCALIBRATED (recorded in every receipt). The first frame of an image-to-video
# clip should be the still; the last frame may move, so it is held to a loose colour distance only.
FIRST_FRAME_MAD_MAX = 0.10      # mean |difference| of 64x36 greyscale, 0..1
LAST_FRAME_HIST_MAX = 0.45      # mean per-channel Bhattacharyya distance of 16-bin histograms, 0..1
DECISION_KIND = "hosted"   # listed in scripts/decide.py
APPROVAL = "route approved by the owner in chat 7 Dec 2026 (design note hosted-clip route)"
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
ENTRY_FIELDS = ("shot", "provider", "model", "resolution", "prompt", "start_still_sha256", "job_id", "credits", "file",
                "sha256", "retrieved_at")


def _now() -> datetime:
    """The import clock (UTC); tests replace it."""
    return datetime.now(timezone.utc)


def _load_json(path, schema, what):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"{what} {path} cannot be read: {e}") from None
    if not isinstance(doc, dict) or doc.get("schema") != schema:
        raise Refused(f"{what} {path} is not schema {schema}")
    return doc


def terms_problems(model: str, path=None) -> list:
    """Why `model`'s terms are not recorded ([] only when the owner filled terms_version, read_on, read_by and set
    commercial_use true). A missing file, model, null or blank field, or commercial_use false each refuse."""
    path = path or TERMS_PATH
    try:
        doc = _load_json(path, TERMS_SCHEMA, "the hosted terms record")
    except Refused as e:
        return [str(e)]
    row = (doc.get("models") or {}).get(model)
    if not isinstance(row, dict):
        return [f"{path} has no entry for {model}"]
    out = [f"{k} is not recorded" for k in ("terms_version", "read_on", "read_by")
           if not isinstance(row.get(k), str) or not row[k].strip()]
    if not out and _date(row["read_on"]) is None:
        out.append("read_on is not a date (YYYY-MM-DD)")
    elif not out and _date(row["read_on"]).replace(tzinfo=timezone.utc) > _now():
        out.append("read_on is in the future")
    if row.get("commercial_use") is None:
        out.append("commercial_use is not recorded")
    elif row.get("commercial_use") is not True:
        out.append("commercial_use is not true: the recorded terms do not allow commercial use of the outputs")
    return out


def terms_record(model: str, path=None) -> dict:
    """The recorded terms of `model` (only after terms_problems is empty)."""
    row = _load_json(path or TERMS_PATH, TERMS_SCHEMA, "the hosted terms record")["models"][model]
    return {k: row[k] for k in ("terms_version", "read_on", "read_by", "commercial_use")}


def _date(text):
    try:
        return datetime.strptime(str(text), "%Y-%m-%d")
    except ValueError:
        return None


def usd_per_credit(path=None):
    """The owner's credit-to-dollar rate from the policy file, or None while the owner has not given one."""
    doc = _load_json(path or POLICY_PATH, POLICY_SCHEMA, "the hosted policy")
    v = doc.get("usd_per_credit")
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
        raise Refused(f"{path or POLICY_PATH}: usd_per_credit must be a number above 0, or null while unknown")
    return float(v)


def retrieved_utc(text) -> datetime:
    try:
        when = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        raise Refused(f"retrieved_at {text!r} is not an ISO time") from None
    when = when if when.tzinfo else when.replace(tzinfo=timezone.utc)
    if when > _now():
        raise Refused(f"retrieved_at {text!r} is in the future")
    return when.astimezone(timezone.utc)   # an audit value only: the month bucket is the import clock's


def current_month() -> str:
    """The UTC month of this import: the bucket every credit is counted in (never the spec's retrieved_at)."""
    return _now().strftime("%Y-%m")


def inside(base, rel) -> Path:
    """`rel` as a real file path inside `base`: relative, no `..`, no symlink on the way, resolved inside `base`."""
    why = "the clip file must be a relative path inside the spec's own folder (no absolute path, `..` or symlink)"
    pure = PurePosixPath(str(rel).replace("\\", "/"))
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        raise Refused(f"{rel!r}: {why}")
    base = Path(base).resolve()
    cur = base
    for part in pure.parts:
        cur = cur / part
        if cur.is_symlink():
            raise Refused(f"{rel!r}: {why}")
    real = cur.resolve()
    if base not in real.parents:
        raise Refused(f"{rel!r}: {why}")
    return real


def geometry(width: int, height: int) -> dict:
    """What film._encode_wan does to a source of this size: scale to film.CLIP_SCALE_W wide, then centre-crop to the
    canvas. Only the overscan is cropped; the receipt records it."""
    W, H = film.FRAME
    factor = film.CLIP_SCALE_W / width
    scaled_h = int(round(height * factor / 2.0)) * 2
    if scaled_h < H:
        raise Refused(f"a {width}x{height} clip scaled to {film.CLIP_SCALE_W} wide is only {scaled_h} tall: it would not "
                      f"cover the {W}x{H} canvas (other aspect ratios are refused)")
    cx, cy = (film.CLIP_SCALE_W - W) // 2, (scaled_h - H) // 2
    return {"source_size": f"{width}x{height}", "scale_factor": round(factor, 4),
            "scaled_size": [film.CLIP_SCALE_W, scaled_h], "crop_px_each_side": {"x": cx, "y": cy},
            "cropped_fraction_of_source": {"x": round(2 * cx / film.CLIP_SCALE_W, 4), "y": round(2 * cy / scaled_h, 4)},
            "canvas": [W, H]}


# ----------------------------------------------------------------------------------------------- one spec entry
def vet_entry(entry, base: Path, n: int, shot: dict, need_frames: int, terms_path=None) -> dict:
    """Everything about one clip that can be verified without the record: its fields, model, terms, hash, size, fps and
    length. Returns {"path", "sha256", "receipt"} or raises Refused (nothing written)."""
    if not isinstance(entry, dict):
        raise Refused(f"clips entry for shot {n} is not an object")
    missing = [k for k in ENTRY_FIELDS if entry.get(k) in (None, "")]
    if missing:
        raise Refused(f"shot {n}: the clip entry lacks {', '.join(missing)} (needs {', '.join(ENTRY_FIELDS)})")
    if str(entry["provider"]).strip().lower() != PROVIDER.lower():
        raise Refused(f"shot {n}: provider {entry['provider']!r} is not {PROVIDER}; no other hosted provider is allowed")
    model = str(entry["model"]).strip().lower()
    if model not in MODELS:
        raise Refused(f"shot {n}: hosted model {entry['model']!r} is not allowed (only {', '.join(sorted(MODELS))})")
    res_label, size = MODELS[model]
    if str(entry["resolution"]).strip().lower() != res_label:
        raise Refused(f"shot {n}: {model} is allowed only at {res_label}, not {entry['resolution']!r}")
    why = terms_problems(model, terms_path)
    if why:
        raise Refused(f"shot {n}: the terms of {model} are not recorded by the owner ({'; '.join(why)}); nothing hosted is "
                      "imported until references/hosted-terms.json is filled in by the owner")
    if shot.get("hosted_res") != size:
        raise Refused(f"shot {n}: the approved plan wants hosted_res {shot.get('hosted_res')} but {model} makes {size}")
    credits = entry["credits"]
    if isinstance(credits, bool) or not isinstance(credits, int) or credits <= 0:
        raise Refused(f"shot {n}: credits must be a whole number above 0, not {credits!r}")
    for k in ("job_id", "prompt", "start_still_sha256", "sha256", "file"):
        if not isinstance(entry[k], str) or not entry[k].strip():
            raise Refused(f"shot {n}: {k} must be a non-empty string")
    for k in ("start_still_sha256", "sha256"):
        if len(entry[k]) != 64 or any(c not in "0123456789abcdef" for c in entry[k]):
            raise Refused(f"shot {n}: {k} must be a lowercase hex sha256")
    retrieved_utc(entry["retrieved_at"])
    path = inside(base, entry["file"])
    if not path.is_file():
        raise Refused(f"shot {n}: clip file {path} does not exist")
    got = sha256_file(path)
    if got != entry["sha256"]:
        raise Refused(f"shot {n}: {path.name} has sha256 {got[:12]}... but the spec says {entry['sha256'][:12]}...; it is "
                      "not the clip the spec names")
    try:
        p = film.probe_clip(path)
    except (subprocess.CalledProcessError, OSError, KeyError, ValueError, IndexError) as e:
        raise Refused(f"shot {n}: {path.name} cannot be probed as a video ({e})") from None
    if f"{p['width']}x{p['height']}" != size:
        raise Refused(f"shot {n}: {path.name} is {p['width']}x{p['height']}, not the {size} of {model} {res_label}; other "
                      "sizes and aspect ratios are refused")
    if not MIN_FPS <= p["fps"] <= MAX_FPS:
        raise Refused(f"shot {n}: {path.name} runs at {p['fps']:g} fps, outside {MIN_FPS:g}-{MAX_FPS:g}: below the film's "
                      f"{film.SHOT_FPS} fps it would repeat frames")
    cover = film.frames_at_film_rate(p["frames"], p["fps"])
    if cover < need_frames + shotplan.CHAIN_MARGIN:
        raise Refused(f"shot {n} renders {need_frames} frames plus a {shotplan.CHAIN_MARGIN}-frame margin, but the clip plays "
                      f"{cover} at {film.SHOT_FPS} fps ({p['frames']} frames at {p['fps']:g} fps, {p['seconds']:.2f} s): a "
                      "hosted clip covers its shot alone and is never frozen, looped or slowed; re-plan the shot shorter "
                      "or make a longer clip")
    receipt = {"provider": PROVIDER, "model": model, "resolution": res_label, "vidiq_job_id": entry["job_id"],
               "credits": credits, "prompt": entry["prompt"], "start_still_sha256": entry["start_still_sha256"],
               "retrieved_at": entry["retrieved_at"], "file": path.name, "sha256": got,
               "source": {"size": size, "frames": p["frames"], "fps": round(p["fps"], 4), "seconds": p["seconds"]},
               "film_frames_covered": cover, "needs_frames": need_frames + shotplan.CHAIN_MARGIN,
               "geometry": geometry(p["width"], p["height"]), "terms": terms_record(model, terms_path)}
    return {"path": path, "sha256": got, "receipt": receipt}


# ----------------------------------------------------------------------------------------------- credit ledger
class Credits:
    """The hosted credit ledger, a file beside the pinned allowance ledger (<stem>.hosted-credits.json), shared by every title
    so the monthly cap is one cap. Reads and writes happen under the allowance ledger's lock."""

    def __init__(self, ledger):
        self.ledger = ledger
        self.path = Path(ledger.path).with_name(Path(ledger.path).stem + ".hosted-credits.json")

    def rows(self) -> list:
        if not self.path.exists():
            return []
        try:
            doc = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(doc, dict) or doc.get("schema") != LEDGER_SCHEMA or not isinstance(doc.get("rows"), list):
                raise ValueError(f"not an {LEDGER_SCHEMA} document with a rows list")
            for i, r in enumerate(doc["rows"], 1):
                bad = self._row_problem(r)
                if bad:
                    raise ValueError(f"row {i}: {bad}")
            return doc["rows"]
        except (OSError, ValueError) as e:
            raise Refused(f"the hosted credit ledger {self.path} cannot be read ({e}); a missing or unreadable ledger is "
                          "never counted as empty, so no clip is imported until it is repaired") from None

    @staticmethod
    def _row_problem(r):
        if not isinstance(r, dict):
            return "not an object"
        for k in ("job_id", "title", "film"):
            if not isinstance(r.get(k), str) or not r[k].strip():
                return f"{k} is not a non-empty string"
        if isinstance(r.get("credits"), bool) or not isinstance(r.get("credits"), int) or r["credits"] <= 0:
            return "credits is not a whole number above 0"
        if not isinstance(r.get("month"), str) or not _MONTH.match(r["month"]):
            return "month is not YYYY-MM"
        return None

    @staticmethod
    def _same(old, new) -> bool:
        """`old` on the ledger is the very row `new` would add (a retry after a crash), so it is counted once."""
        return all(old.get(k) == new.get(k) for k in ("title", "film", "scene", "shot", "key", "clip_sha256", "credits",
                                                      "model"))

    def check(self, new: list, title: str, film_target: str, rate=None) -> dict:
        """Refuse when `new` ([{"job_id", "credits", "month"}]) would push the film past FILM_CREDIT_CAP, a month past
        MONTH_CREDIT_CAP, reuse a vidIQ job already counted for another clip, or (with the owner's rate) the title past
        TITLE_USD_CAP. A row already on the ledger for the same job and the same clip (the leftover of a crashed import) is
        counted once, not refused and not added again. Returns the totals after the import; `fresh()` says what to append."""
        rows = self.rows()
        fresh = self.fresh(new, rows)
        counted = [r for r in new if r not in fresh]   # already on the ledger, equal to what `new` says
        film_now = sum(r["credits"] for r in rows if r["title"] == title and r["film"] == film_target)
        title_now = sum(r["credits"] for r in rows if r["title"] == title)
        add = sum(r["credits"] for r in fresh)
        new = fresh
        if film_now + add > FILM_CREDIT_CAP:
            raise Refused(f"{film_target} would hold {film_now + add} hosted credits ({film_now} on the ledger + {add}), over "
                          f"the {FILM_CREDIT_CAP} per film; nothing is imported")
        for month in sorted({r["month"] for r in new}):
            now = sum(r["credits"] for r in rows if r["month"] == month)
            more = sum(r["credits"] for r in new if r["month"] == month)
            if now + more > MONTH_CREDIT_CAP:
                raise Refused(f"{month} would hold {now + more} hosted credits across all titles ({now} on the ledger + "
                              f"{more}), over the {MONTH_CREDIT_CAP} per month; nothing is imported")
        usd = {"checked": False, "reason": "unchecked: the owner has not given a credit-to-dollar rate "
                                           "(references/hosted-policy.json usd_per_credit)"}
        if rate is not None:
            total = round((title_now + add) * rate, 4)
            if total > TITLE_USD_CAP + 1e-9:
                raise Refused(f"{title} would hold {title_now + add} hosted credits = US${total:g} at US${rate:g} a credit, "
                              f"over the US${TITLE_USD_CAP:g} per title; nothing is imported")
            usd = {"checked": True, "usd_per_credit": rate, "title_usd_after": total, "cap_usd": TITLE_USD_CAP}
        months = sorted({r["month"] for r in fresh} | {r["month"] for r in counted})
        return {"film_credits_after": film_now + add, "film_cap": FILM_CREDIT_CAP,
                "month_credits_after": {m: sum(r["credits"] for r in rows if r["month"] == m)
                                        + sum(r["credits"] for r in fresh if r["month"] == m) for m in months},
                "month_cap": MONTH_CREDIT_CAP, "usd": usd}

    def fresh(self, new: list, rows: list = None) -> list:
        """The rows of `new` not yet on the ledger. Refuses a vidIQ job already counted for a different clip, or twice
        in `new`."""
        rows = self.rows() if rows is None else rows
        by_id = {r["job_id"]: r for r in rows}
        out, ids = [], set()
        for r in new:
            old = by_id.get(r["job_id"])
            if r["job_id"] in ids or (old is not None and not self._same(old, r)):
                raise Refused(f"vidIQ job {r['job_id']} is already on the hosted credit ledger for a different clip (its "
                              "credits are counted once)")
            ids.add(r["job_id"])
            if old is None:
                out.append(r)
        return out

    def remove(self, job_ids) -> None:
        """Take back rows whose import failed after they were counted."""
        gone = set(job_ids)
        self._write([r for r in self.rows() if r["job_id"] not in gone])

    def append(self, new: list) -> None:
        """Add the rows not yet on the ledger (a leftover row of the same clip is kept as it is, never doubled)."""
        rows = self.rows()
        self._write(rows + self.fresh(new, rows))

    def _write(self, rows: list) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".hosted-credits-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"schema": LEDGER_SCHEMA, "rows": rows}, f, indent=1)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)


# ----------------------------------------------------------------------------------------------- drift against the start still
def _png(clip: Path, out: Path, last: bool) -> Path:
    args = ["ffmpeg", "-y", "-hide_banner", "-v", "error"] + (["-sseof", "-0.5"] if last else []) + \
           ["-i", str(clip)] + (["-update", "1"] if last else ["-frames:v", "1"]) + [str(out)]
    subprocess.run(args, check=True)
    return out


def _small(img, size):
    from PIL import ImageOps
    return ImageOps.fit(img.convert("RGB"), size)


def drift(clip, still, work: Path = None) -> dict:
    """The clip's first and last frame against its start still: {"first_mad", "last_hist", "pass", "notes", thresholds}.
    Uncalibrated first-cut thresholds (recorded); a failure holds the clip, the reviewer looks at it."""
    import numpy as np
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        td = Path(work or td)
        first = Image.open(_png(Path(clip), td / "first.png", False))
        last = Image.open(_png(Path(clip), td / "last.png", True))
        ref = Image.open(still)
        w, h = first.size
        a = np.asarray(_small(ref, (w, h)).resize((64, 36)).convert("L"), dtype=float) / 255.0
        b = np.asarray(first.convert("L").resize((64, 36)), dtype=float) / 255.0
        mad = float(np.abs(a - b).mean())
        r, l = np.asarray(_small(ref, (w, h)).resize((64, 36))), np.asarray(last.convert("RGB").resize((64, 36)))
        dists = []
        for c in range(3):
            p = np.histogram(r[..., c], bins=16, range=(0, 256))[0].astype(float)
            q = np.histogram(l[..., c], bins=16, range=(0, 256))[0].astype(float)
            p, q = p / p.sum(), q / q.sum()
            dists.append(math.sqrt(max(0.0, 1.0 - float(np.sqrt(p * q).sum()))))
        hist = float(np.mean(dists))
    notes = []
    if mad > FIRST_FRAME_MAD_MAX:
        notes.append(f"first frame differs from the start still by {mad:.3f} (limit {FIRST_FRAME_MAD_MAX})")
    if hist > LAST_FRAME_HIST_MAX:
        notes.append(f"last frame's colours are {hist:.3f} from the start still's (limit {LAST_FRAME_HIST_MAX})")
    return {"first_mad": round(mad, 4), "last_hist": round(hist, 4), "pass": not notes, "notes": notes,
            "thresholds": {"first_mad_max": FIRST_FRAME_MAD_MAX, "last_hist_max": LAST_FRAME_HIST_MAX,
                           "calibrated": False}}


def decision_row(sid, film_target, keys, credits, evidence, totals, facts=None) -> dict:
    """The decisions.jsonl row of one import, in the row shape of scripts/decide.py: facts only (what was imported, from
    which job and terms, against which caps) and the authority string of the route approval, never a quoted sentence."""
    return {"at": _now().isoformat(timespec="seconds"), "kind": DECISION_KIND, "scene": sid,
            "what": f"Imported {len(keys)} hosted clip(s) ({', '.join(keys)}) for {film_target}: {credits} vidIQ credits, "
                    f"film total {totals['film_credits_after']}/{totals['film_cap']}, month "
                    f"{json.dumps(totals['month_credits_after'])}/{totals['month_cap']}; dollar check: "
                    + ("US$" + str(totals['usd']['title_usd_after']) if totals["usd"]["checked"] else "unchecked"),
            "evidence": evidence if not facts else f"{evidence}; {json.dumps(facts, sort_keys=True, ensure_ascii=False)}",
            "authority": APPROVAL}


def log_decision(title_root, row: dict) -> None:
    """Append the row to <title root>/decisions.jsonl (append-only, as scripts/decide.py writes it)."""
    with open(Path(title_root) / "decisions.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({k: v for k, v in row.items() if v is not None}, ensure_ascii=False) + "\n")


def sha_of(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
