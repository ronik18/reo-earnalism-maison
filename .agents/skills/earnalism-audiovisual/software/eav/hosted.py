"""The hosted-clip route (owner approval 7 Dec 2026, widened 9 Dec 2026; references/hosted-clips.md): clips made on a hosted
or local tool the owner has accepted (vidIQ, ElevenLabs' video models, Canva, a local Blender render; see MODELS), imported by
hash for the shots whose approved plan motion is `hosted`.

eav never calls a provider, never renders and spends nothing: root runs the call (or the Blender render) and writes a spec
(`eav import-hosted --spec hosted.json`, schema eav.hosted-clips/1) naming the clip file, its hash and the job. This module
verifies the spec's clips and holds the rules the import enforces:

  models  only the models in MODELS, each at its one resolution and each from its one provider (MODEL_PROVIDER): a spec that
          claims another provider for a model (kling-4 as vidIQ) or any unlisted model or resolution is refused.
  terms   references/hosted-terms.json (eav.hosted-terms/1): a model is imported only when the owner has recorded the
          terms version, the date read, who read them and that commercial use of the outputs is allowed. A null entry
          (minimax-h3 still) refuses the model. eav states no provider terms and never fills the file.
  sizes   the clip's size must be the plan shot's hosted_res and the model's own size (1344x768, 1280x720 or 1920x1080); the
          encoder scales to film.CLIP_SCALE_W and crops only that overscan; the receipt records source size, scale factor
          and crop.
  length  one clip covers its shot alone plus shotplan.CHAIN_MARGIN frames at the film rate (24 fps), by the clip's
          measured fps; never frozen, looped or slowed.
  caps    vidIQ credits only: 2,640 per film and 3,600 per month (the UTC month of the import, from the clock here, never
          from the spec) are hard refusals, counted from a credit ledger kept beside the allowance ledger
          (<ledger>.hosted-credits.json); the dollar cap needs the owner's usd_per_credit (references/hosted-policy.json;
          without it that check is reported as unchecked) and is a vidIQ rate. Every ledger row carries its provider (a row
          without one is read from its model, so old rows count as vidIQ). Other providers' credits (ElevenLabs credits, Canva
          AI limit, 0 for a local render) are counted per provider and reported in the adoption totals and the decision
          row; their cap is read from hosted-policy.json `provider_caps`: a number is a hard refusal, null is unchecked and
          reported (the owner has given no number, so none is invented).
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

from . import film, motionplan, shotplan
from .adopt import Refused
from .record import sha256_file

REFS = Path(__file__).resolve().parents[2] / "references"
TERMS_PATH = REFS / "hosted-terms.json"
POLICY_PATH = REFS / "hosted-policy.json"
SPEC_SCHEMA = "eav.hosted-clips/1"
TERMS_SCHEMA = "eav.hosted-terms/1"
POLICY_SCHEMA = "eav.hosted-policy/1"
LEDGER_SCHEMA = "eav.hosted-credits/1"
PROVIDER = "vidIQ"   # the original route and the only provider whose credits the code caps (kept: cli.py reads it)
ELEVENLABS, CANVA, BLENDER = "ElevenLabs", "Canva", "Blender (local)"
# model (spec `model`, the tool-routing.json key) -> the one provider that makes it. Owner acceptance 9 Dec 2026 (chat,
# quoted in references/hosted-terms.json) added every model below the three of 7 Dec 2026 and seedance-2.5.
MODEL_PROVIDER = {"minimax-h3": PROVIDER, "veo-3.1-lite": PROVIDER, "veo-3.1-fast": PROVIDER, "seedance-2.5": PROVIDER,
                  "kling-4": ELEVENLABS, "veo-3.1": ELEVENLABS, "runway-gen4.5": ELEVENLABS,
                  "veo-3.1-lite-el": ELEVENLABS,   # Veo 3.1 Lite bought with ElevenLabs credits (10 Dec 2026, vidIQ credits spent)
                  "canva-create-video": CANVA, "blender-local": BLENDER}
PROVIDERS = tuple(dict.fromkeys(MODEL_PROVIDER.values()))
# model -> (resolution label, source size): native sizes of references/tool-routing.json. A model is accepted at that one
# resolution only; Blender is a local render by root at the film's own 720p geometry.
MODELS = {"minimax-h3": ("768p", "1344x768"), "veo-3.1-lite": ("720p", "1280x720"), "veo-3.1-fast": ("720p", "1280x720"),
          "seedance-2.5": ("720p", "1280x720"), "kling-4": ("1080p", "1920x1080"), "veo-3.1": ("720p", "1280x720"),
          "runway-gen4.5": ("720p", "1280x720"), "veo-3.1-lite-el": ("720p", "1280x720"), "canva-create-video": ("720p", "1280x720"),
          "blender-local": ("720p", "1280x720")}
# Providers whose credits are metered and so must be a whole number above 0; Canva (plan AI limit, which eav does not price)
# and a local Blender render may record 0 (unmetered).
METERED = (PROVIDER, ELEVENLABS)
CREDIT_UNIT = {PROVIDER: "vidIQ credits", ELEVENLABS: "ElevenLabs credits", CANVA: "Canva AI limit (plan quota, not priced by eav)",
               BLENDER: "none (local render)"}
FILM_CREDIT_CAP = 2640     # vidIQ credits per film (vidIQ rows only: other providers have provider_caps in hosted-policy.json): a hard refusal. 900 until 7 Dec 2026, raised for the Bharat Chapter 1 hybrid film (22 Veo 3.1 Lite clips = 1,760 credits, plus one retake of half = 2,640) on the owner's words "Raise the month or title cap as much as needed. Do not compromise on quality."
MONTH_CREDIT_CAP = 100000000  # vidIQ credits per calendar month (UTC month of the import clock), all titles: 3600 until 14 Dec 2026, lifted to this code ceiling (no cap in practice) on the owner's words "Remove all per month cap on the resource usage."; the per-film cap stands
TITLE_USD_CAP = 10.0       # US$ per title: checked only with the owner's usd_per_credit
MIN_FPS, MAX_FPS = 23.5, 60.5   # below the film rate a clip would repeat frames; above, frames are dropped, never interpolated
# Drift against the start still: first-cut, UNCALIBRATED (recorded in every receipt). The first frame of an image-to-video
# clip should be the still; the last frame may move, so it is held to a loose colour distance only.
FIRST_FRAME_MAD_MAX = 0.10      # mean |difference| of 64x36 greyscale, 0..1
LAST_FRAME_HIST_MAX = 0.45      # mean per-channel Bhattacharyya distance of 16-bin histograms, 0..1
DECISION_KIND = "hosted"   # listed in scripts/decide.py
APPROVAL = "route approved by the owner in chat 7 Dec 2026 (design note hosted-clip route)"   # unchanged: tests and decisions.jsonl read it
APPROVAL_TOOLS = "tool terms accepted by the owner in chat 9 Dec 2026 (references/hosted-terms.json)"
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


def provider_caps(path=None) -> dict:
    """The owner's credit caps of the non-vidIQ providers from hosted-policy.json `provider_caps`:
    {provider: {"film": int|None, "month": int|None}}. A provider whose value is null (or that is absent, or a file without
    the key) has no cap: its credits are counted and reported, never checked. A number is given as
    {"film": N, "month": M} (either may be null) and is a hard refusal. vidIQ's caps are in code, so vidIQ here is refused."""
    doc = _load_json(path or POLICY_PATH, POLICY_SCHEMA, "the hosted policy")
    raw = doc.get("provider_caps")
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise Refused(f"{path or POLICY_PATH}: provider_caps must be an object of provider -> null or {{film, month}}")
    out = {}
    for prov, v in raw.items():
        if prov not in PROVIDERS or prov == PROVIDER:
            raise Refused(f"{path or POLICY_PATH}: provider_caps names {prov!r}; allowed: "
                          f"{', '.join(p for p in PROVIDERS if p != PROVIDER)} (vidIQ's caps are in code)")
        if v is None:
            out[prov] = {"film": None, "month": None}
            continue
        if not isinstance(v, dict) or set(v) - {"film", "month"}:
            raise Refused(f"{path or POLICY_PATH}: provider_caps[{prov}] must be null or {{\"film\": N|null, \"month\": N|null}}")
        row = {}
        for k in ("film", "month"):
            n = v.get(k)
            if n is not None and (isinstance(n, bool) or not isinstance(n, int) or n <= 0):
                raise Refused(f"{path or POLICY_PATH}: provider_caps[{prov}].{k} must be a whole number above 0, or null")
            row[k] = n
        out[prov] = row
    return out


def row_provider(row) -> str:
    """The provider of a ledger row or a new row: its `provider`, else the one its model belongs to, else vidIQ (a row
    written before the provider field existed has a vidIQ model, so it counts as vidIQ)."""
    return row.get("provider") or MODEL_PROVIDER.get(row.get("model"), PROVIDER)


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
def vet_entry(entry, base: Path, n: int, shot: dict, need_frames: int, terms_path=None, root=None, scene=None) -> dict:
    """Everything about one clip that can be verified without the record: its fields, model, terms, hash, size, fps and
    length. Returns {"path", "sha256", "receipt"} or raises Refused (nothing written).
    `root` is the title root: given, a reference-v1 title's request is first checked by motionplan.check_request
    (role, tool, start still, 1-in-10 cap); a legacy title, or no root, is unchanged. `scene` is the scene of hosted.json
    (the spec file's top-level "scene": the caller must pass it; a clip entry has none); without a plan on disk for it a
    reference-v1 request is refused."""
    if root is not None and isinstance(entry, dict):
        try:
            motionplan.check_request(root, {"shot": n, "scene": scene or entry.get("scene"), "model": entry.get("model"),
                                            "role": entry.get("role") or shot.get("motion_role"),
                                            "start_still": entry.get("start_still") or entry.get("start_still_sha256")})
        except ValueError as e:
            raise Refused(f"shot {n}: {e}") from None
    if not isinstance(entry, dict):
        raise Refused(f"clips entry for shot {n} is not an object")
    missing = [k for k in ENTRY_FIELDS if entry.get(k) in (None, "")]
    if missing:
        raise Refused(f"shot {n}: the clip entry lacks {', '.join(missing)} (needs {', '.join(ENTRY_FIELDS)})")
    model = str(entry["model"]).strip().lower()
    if model not in MODELS:
        raise Refused(f"shot {n}: hosted model {entry['model']!r} is not allowed (only {', '.join(sorted(MODELS))})")
    provider = MODEL_PROVIDER[model]
    if str(entry["provider"]).strip().lower() != provider.lower():
        raise Refused(f"shot {n}: provider {entry['provider']!r} is not {provider!r}, the provider of {model}; each model is "
                      "imported only as made by its own provider")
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
    floor = 1 if provider in METERED else 0
    if isinstance(credits, bool) or not isinstance(credits, int) or credits < floor:
        raise Refused(f"shot {n}: credits must be a whole number " + ("above 0" if floor else "(0 when unmetered)")
                      + f" for {provider}, not {credits!r}")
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
    receipt = {"provider": provider, "model": model, "resolution": res_label, "job_id": entry["job_id"],
               **({"vidiq_job_id": entry["job_id"]} if provider == PROVIDER else {}),
               "credits": credits, "credit_unit": CREDIT_UNIT[provider], "prompt": entry["prompt"], "start_still_sha256": entry["start_still_sha256"],
               "retrieved_at": entry["retrieved_at"], "file": path.name, "sha256": got,
               "source": {"size": size, "frames": p["frames"], "fps": round(p["fps"], 4), "seconds": p["seconds"]},
               "film_frames_covered": cover, "needs_frames": need_frames + shotplan.CHAIN_MARGIN,
               "geometry": geometry(p["width"], p["height"]), "terms": terms_record(model, terms_path)}
    return {"path": path, "sha256": got, "receipt": receipt}


# ----------------------------------------------------------------------------------------------- credit ledger
class Credits:
    """The hosted credit ledger, a file beside the pinned allowance ledger (<stem>.hosted-credits.json), shared by every title
    so the monthly cap is one cap. Reads and writes happen under the allowance ledger's lock. Every row has a provider (see
    row_provider; a row on file without one is read as the provider of its model, so old rows are vidIQ). The film and month
    hard caps are vidIQ's; other providers are counted per provider against policy `provider_caps`."""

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
        if "provider" in r:
            if r["provider"] not in PROVIDERS:
                return f"provider {r['provider']!r} is not one of {', '.join(PROVIDERS)}"
            if r.get("model") in MODEL_PROVIDER and MODEL_PROVIDER[r["model"]] != r["provider"]:
                return f"provider {r['provider']!r} is not the provider of {r['model']}"
        floor = 1 if row_provider(r) in METERED else 0
        if isinstance(r.get("credits"), bool) or not isinstance(r.get("credits"), int) or r["credits"] < floor:
            return "credits is not a whole number" + (" above 0" if floor else " (0 or more)")
        if not isinstance(r.get("month"), str) or not _MONTH.match(r["month"]):
            return "month is not YYYY-MM"
        return None

    @staticmethod
    def _stamp(r) -> dict:
        """`r` with its provider written in (the row as it is stored)."""
        return r if r.get("provider") else {**r, "provider": row_provider(r)}

    @staticmethod
    def _same(old, new) -> bool:
        """`old` on the ledger is the very row `new` would add (a retry after a crash), so it is counted once."""
        return row_provider(old) == row_provider(new) and all(
            old.get(k) == new.get(k) for k in ("title", "film", "scene", "shot", "key", "clip_sha256", "credits", "model"))

    def check(self, new: list, title: str, film_target: str, rate=None, caps=None) -> dict:
        """Refuse when `new` ([{"job_id", "credits", "month", "model"|"provider"}]) would push the film past FILM_CREDIT_CAP or
        a month past MONTH_CREDIT_CAP (vidIQ rows only), exceed a number the owner set in `provider_caps` for another
        provider, reuse a job already counted for another clip (per provider), or (with the owner's rate, vidIQ rows only)
        push the title past TITLE_USD_CAP. A row already on the ledger for the same job and the same clip (the leftover of a
        crashed import) is counted once, not refused and not added again. Returns the totals after the import (vidIQ's under
        the original keys; `providers`: every other provider in `new`, counted and reported, with its cap or the note that it
        is unchecked; `import_credits`: this import's credits per provider); `fresh()` says what to append."""
        rows = self.rows()
        new = [self._stamp(r) for r in new]
        fresh = self.fresh(new, rows)
        counted = [r for r in new if r not in fresh]   # already on the ledger, equal to what `new` says
        vq = lambda xs: [r for r in xs if row_provider(r) == PROVIDER]
        film_now = sum(r["credits"] for r in vq(rows) if r["title"] == title and r["film"] == film_target)
        title_now = sum(r["credits"] for r in vq(rows) if r["title"] == title)
        add = sum(r["credits"] for r in vq(fresh))
        if film_now + add > FILM_CREDIT_CAP:
            raise Refused(f"{film_target} would hold {film_now + add} hosted credits ({film_now} on the ledger + {add}), over "
                          f"the {FILM_CREDIT_CAP} per film; nothing is imported")
        for month in sorted({r["month"] for r in vq(fresh)}):
            now = sum(r["credits"] for r in vq(rows) if r["month"] == month)
            more = sum(r["credits"] for r in vq(fresh) if r["month"] == month)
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
        others = sorted({row_provider(r) for r in new} - {PROVIDER})
        pcaps = (provider_caps() if caps is None else caps) if others else {}
        providers = {}
        for prov in others:
            pr = lambda xs: [r for r in xs if row_provider(r) == prov]
            cap = pcaps.get(prov) or {"film": None, "month": None}
            p_film_now = sum(r["credits"] for r in pr(rows) if r["title"] == title and r["film"] == film_target)
            p_add = sum(r["credits"] for r in pr(fresh))
            if cap["film"] is not None and p_film_now + p_add > cap["film"]:
                raise Refused(f"{film_target} would hold {p_film_now + p_add} {prov} credits ({p_film_now} on the ledger + "
                              f"{p_add}), over the owner's {cap['film']} per film (hosted-policy.json provider_caps); "
                              "nothing is imported")
            months = sorted({r["month"] for r in pr(fresh)} | {r["month"] for r in pr(counted)})
            p_month = {m: sum(r["credits"] for r in pr(rows) if r["month"] == m)
                       + sum(r["credits"] for r in pr(fresh) if r["month"] == m) for m in months}
            for m, total in p_month.items():
                if cap["month"] is not None and total > cap["month"]:
                    raise Refused(f"{m} would hold {total} {prov} credits across all titles, over the owner's {cap['month']} "
                                  "per month (hosted-policy.json provider_caps); nothing is imported")
            checked = cap["film"] is not None or cap["month"] is not None
            providers[prov] = {"unit": CREDIT_UNIT[prov], "film_credits_after": p_film_now + p_add,
                               "month_credits_after": p_month, "cap": dict(cap), "checked": checked,
                               **({} if checked else {"reason": "unchecked: the owner has given no cap for this provider "
                                                                "(references/hosted-policy.json provider_caps is null)"})}
        imported = {}
        for r in new:
            imported[row_provider(r)] = imported.get(row_provider(r), 0) + r["credits"]
        months = sorted({r["month"] for r in vq(fresh)} | {r["month"] for r in vq(counted)})
        return {"film_credits_after": film_now + add, "film_cap": FILM_CREDIT_CAP,
                "month_credits_after": {m: sum(r["credits"] for r in vq(rows) if r["month"] == m)
                                        + sum(r["credits"] for r in vq(fresh) if r["month"] == m) for m in months},
                "month_cap": MONTH_CREDIT_CAP, "usd": usd, "providers": providers, "import_credits": imported}

    def fresh(self, new: list, rows: list = None) -> list:
        """The rows of `new` not yet on the ledger (stamped with their provider). Refuses a job already counted for a
        different clip by the same provider, or twice in `new`."""
        rows = self.rows() if rows is None else rows
        by_id = {(row_provider(r), r["job_id"]): r for r in rows}
        out, ids = [], set()
        for r in new:
            r = self._stamp(r)
            k = (row_provider(r), r["job_id"])
            old = by_id.get(k)
            if k in ids or (old is not None and not self._same(old, r)):
                raise Refused(f"{k[0]} job {r['job_id']} is already on the hosted credit ledger for a different clip (its "
                              "credits are counted once)")
            ids.add(k)
            if old is None:
                out.append(r)
        return out

    def remove(self, job_ids) -> None:
        """Take back rows whose import failed after they were counted. An item is a job id (any provider) or a
        (provider, job id) pair."""
        gone = set(job_ids)
        self._write([r for r in self.rows() if r["job_id"] not in gone and (row_provider(r), r["job_id"]) not in gone])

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
    which job and terms, against which caps) and the authority string of the route approval, never a quoted sentence. Credits
    are named per provider (`totals["import_credits"]`; without it all are vidIQ's, as before 9 Dec 2026), the film and
    month totals are vidIQ's, and every other provider's count and cap (or that it is unchecked) follows."""
    per = totals.get("import_credits") or {PROVIDER: credits}
    spent = ", ".join(f"{n} {p} credits" for p, n in per.items())
    others = "".join(
        f"; {p}: film {t['film_credits_after']}, month {json.dumps(t['month_credits_after'])}, "
        + ("cap " + json.dumps(t["cap"]) if t["checked"] else "cap unchecked (no owner number)")
        for p, t in (totals.get("providers") or {}).items())
    legacy = {"minimax-h3", "veo-3.1-lite", "veo-3.1-fast"}   # accepted 7 Dec 2026; the rest 9 Dec 2026
    widened = bool(facts) and any(c.get("model") not in legacy for c in facts.get("clips", []))
    return {"at": _now().isoformat(timespec="seconds"), "kind": DECISION_KIND, "scene": sid,
            "what": f"Imported {len(keys)} hosted clip(s) ({', '.join(keys)}) for {film_target}: {spent}, "
                    f"film total {totals['film_credits_after']}/{totals['film_cap']}, month "
                    f"{json.dumps(totals['month_credits_after'])}/{totals['month_cap']} (vidIQ caps); dollar check: "
                    + ("US$" + str(totals['usd']['title_usd_after']) if totals["usd"]["checked"] else "unchecked") + others,
            "evidence": evidence if not facts else f"{evidence}; {json.dumps(facts, sort_keys=True, ensure_ascii=False)}",
            "authority": APPROVAL + (f"; {APPROVAL_TOOLS}" if widened else "")}


def log_decision(title_root, row: dict) -> None:
    """Append the row to <title root>/decisions.jsonl (append-only, as scripts/decide.py writes it)."""
    with open(Path(title_root) / "decisions.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({k: v for k, v in row.items() if v is not None}, ensure_ascii=False) + "\n")


def sha_of(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
