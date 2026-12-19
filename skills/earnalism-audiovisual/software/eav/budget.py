"""Compute-unit forecast and the standing Colab Pro allowance ledger.

Allowance: 60 units per title over the title's whole life (all months) unless the
owner raised it in title-caps.json (pinned in the record, else next to the ledger or in the
nearest folder above it). The month cap across titles (100 units until 14 Dec 2026) is lifted to MONTH_CAP,
a code ceiling that is no cap in practice (owner, 14 Dec 2026). Reservations count as spent until
settled with the actual units.
Modal (owner decision of 29 Nov 2026): one route, the modal-jobs workflow (`eav modal-request` /
`modal-run`, modal_run.py), whose runs are append-only `modal_spend` rows (one record per month in the ledger
file, next to the reservation entries). Entries an older HTTPS-route submit left ("route": "modal" and "modal":
{month, usd_forecast, usd_estimate, ...} on the entry) are still read and counted.
These CU caps apply to Colab work only.
Modal runs are capped in dollars only, from rates.json (never a default; a missing or invalid value refuses):
modal_month_cap_usd per UTC month, shared by every Modal job of every title, and
modal_title_cap_usd per title over the title's whole life (both figures are rates.json's; neither is stated here), or the title's entry in
modal_title_cap_usd_overrides (the titles named there carry an owner-set cap). A month's Modal spend is fail closed
(Ledger.modal_spent): the owner's latest bill for it (`eav modal-reconcile`), plus every estimate or billed
amount settled after that bill, plus every open forecast (a pending row at its worst case). A job is reserved in CU at build time; when it is run on Modal its
reservation entry is marked `runner: "modal"`; the CU Colab already used on it (`colab_units`,
0 if it never ran there) stay counted against the CU caps and the rest of the reservation is
released (the original forecast is kept as `reserved_units`). Such a job settles with both
portions: the Modal rows in USD (`usd`, with `cu_equivalent` kept as information only) and its
Colab CU (those recorded at the move plus any Colab run after it) against the CU caps.
A Modal row's `usd` is an estimate (wall seconds x the job kind's GPU rate x MODAL_OVERHEAD_FACTOR, see
modal_run) until `eav modal-settle` replaces it with the amount the Modal dashboard billed
(`billed: true`, the estimate kept as `estimated_usd`); the caps always read the rows.
run_ids are `<job_id>#<n>` and are never reused: n is one more than the highest n ever issued for
the job, counting rows that were released since (the job's entry keeps `modal_runs_issued`).
Every read-modify-write (reserve, settle, the Modal marks, rows and bills) takes the ledger lock (Ledger.locked).
"""
import contextlib
import fcntl
import json
import math
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

TITLE_CAP = 60.0
# owner, 14 Dec 2026: "Remove all per month cap on the resource usage." The Colab month cap (was 100 CU, the Colab Pro
# plan's monthly units) is lifted to this code ceiling, which is no cap in practice. Colab itself still stops when the
# account runs out of units; the per-title caps (TITLE_CAP, title-caps.json) stand.
MONTH_CAP = 100000.0
# Modal (owner approval 29 Nov 2026, docs/PENDING_VALIDATIONS.md): up to US$100 per calendar month; the cap in force
# is `modal_month_cap_usd` of rates.json, never above MODAL_APPROVED_CEILING_USD below. Modal's own workspace spending
# limit (US$42.50 on the Starter plan) is a provider setting outside the repository. A ledger entry of a job submitted to Modal carries "modal": {month, usd_forecast, ...};
# settling it adds "usd_estimate" (container clock + start overhead + margin, never Modal's bill) beside the CU
# "units". The owner's real monthly bill, recorded with `modal-reconcile`, lives in <ledger>.modal-bills.json; the cap
# uses whichever is higher, the bill or the sum of the estimates.
# Controller ruling, 29 Nov 2026: a Modal job's entry carries "route": "modal"; it counts against the title's
# lifetime CU cap and cost-report, never against the 100 CU Colab month cap.
MODAL_APPROVED_CEILING_USD = 100000.0   # owner, 9 Dec 2026: "Consider no cap on modal." (was US$100): the code ceiling; the configured cap may only be lower
ROUTE_MODAL = "modal"
USD_PER_CU = 0.10  # information only (cu_equivalent); Modal spend never counts against CU caps
# "restarted": Modal started the run's container again and the run marker stopped it (modal_run.RUN_MARKER)
MODAL_STATUSES = ("ok", "failed", "hard_stopped", "restarted", "pending", "settled")
# An archived, superseded record kept on the ledger under its original id plus this suffix: its spend is
# counted; it is never a job again.
# calibration: references/calibration/provenance.json "budget.ARCHIVED_SEP"
ARCHIVED_SEP = "~archived-"
# The ledger lock this process holds, per lock path: [owning thread's ident, depth]. Ledger.locked is re-entrant for
# the thread that holds it and for no other: a second thread of the same process waits on the file lock like any
# other process does (each acquisition opens the lock file anew, and flock is per open file).
_HELD = {}


def _locked(method):
    """Run a Ledger read-modify-write under the ledger lock (re-entrant within the holding thread)."""
    import functools

    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        with self.locked():
            return method(self, *args, **kwargs)
    return wrapper


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _when(value):
    """An ISO time as a comparable UTC datetime; None for a missing or unreadable one."""
    try:
        when = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)
MARGIN = 1.15
MIN_ITEMS = 1
# The wan22 batch contract allocates at least 600 s per job, so a reel batch reserves at least that.
REEL_MIN_SECONDS = 600


class BudgetExceeded(Exception):
    pass


# One Colab session: a run on the fallback L4 is reserved at most this long. A film job that needs more renders
# the clips that fit under its hard stop, writes an INCOMPLETE manifest and is finished by `--resume`, which
# reserves the rest before it runs.
SESSION_S = 4200


def gpu_seconds(job: dict, rates: dict, gpu: str = None) -> float:
    """Wall-clock seconds one full run of the job takes on `gpu` (default: the job's preferred GPU). Only
    film_clips differs by GPU: the A100 clip is measured faster than the L4 clip; every other kind is measured
    on an L4 and takes the same seconds on either."""
    if job["kind"] == "sfx":   # CPU only: the fetch's own budget, its set-up and the WAV conversion, margin included
        return (job["sfx_s"] + job["setup_s"] + job["wav_s"]) * MARGIN
    rate = rates[job["kind"]]
    if job["kind"] == "reel_clips":
        return max(job["items"] * job["takes"] * rate["clip_s"] * MARGIN, REEL_MIN_SECONDS)
    if job["kind"] == "film_clips":  # measured seconds per finished clip by resolution and GPU, margin on the clips
        hd = rate["clip_s_hd_a100"] if (gpu or job["gpu"]) == "a100" else rate["clip_s_hd"]
        return ((job["hd"] * hd + job["sd"] * rate["clip_s_sd"]) * job["takes"] * MARGIN
                + job["decode_s"] + job["export_s"] + job.get("sfx_s", 0) + job.get("depth_s", 0))
    return ((job["steps"] * rate["s_per_step"] * job["items"] * job["takes"]
             + job["decode_s"] + job["export_s"]) * MARGIN + job.get("gate_s", 0))


def _preferred(job: dict):
    if job["kind"] == "reel_clips":
        return None
    if job["kind"] == "sfx":
        return "cpu"
    return job["gpu"] if job["kind"] == "film_clips" else job.get("gpu", "l4")


def _gpus(job: dict) -> list:
    return [_preferred(job), *([job["fallback_gpu"]] if job.get("fallback_gpu") else [])]


def run_seconds(job: dict, rates: dict, gpu: str = None) -> float:
    """The seconds reserved for a run on `gpu`: the full run, except a film run on the fallback L4, which is
    one session at most (the notebook stops at its hard stop and the rest is resumed)."""
    secs = gpu_seconds(job, rates, gpu)
    if job["kind"] == "film_clips" and gpu and gpu == job.get("fallback_gpu") and gpu != job["gpu"]:
        return min(secs, SESSION_S)
    return secs


def cpu_rate(rates: dict) -> float:
    """CU per hour of a Colab CPU runtime: the top-level units_per_hour_cpu of rates.json. Never defaulted."""
    v = rates.get("units_per_hour_cpu") if isinstance(rates, dict) else None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0:
        raise ValueError("rates.json has no units_per_hour_cpu (CU per hour of a Colab CPU runtime, from Colab's "
                         "resource panel or its published rates); a sfx job is never forecast without it")
    return v


def modal_month_cap(rates: dict) -> float:
    """US$ per calendar month Modal may cost: the top-level modal_month_cap_usd of rates.json, above 0 and at most the
    approved US$100000 (owner, 9 Dec 2026: no cap). Never defaulted: a missing or invalid value refuses."""
    v = rates.get("modal_month_cap_usd") if isinstance(rates, dict) else None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) \
            or v <= 0 or v > MODAL_APPROVED_CEILING_USD:
        raise ValueError("rates.json has no valid modal_month_cap_usd (the owner's Modal month cap in US$, above 0 and "
                         "at most the approved US$100000 (owner: no cap); Modal's Starter plan allows US$42.50); nothing is submitted "
                         "to Modal without it")
    return float(v)


def known_title_slugs(audiovisual_dir) -> frozenset:
    """The title slugs production/audiovisual holds: its sub-folders that carry a record.json (a folder such as
    modal-requests is not a title). The keys of modal_title_cap_usd_overrides are checked against these."""
    d = Path(audiovisual_dir)
    try:
        return frozenset(p.name for p in d.iterdir() if p.is_dir() and (p / "record.json").is_file())
    except OSError:
        return frozenset()


def _cap_number(v) -> bool:
    return not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v)


def modal_title_cap(rates: dict, slug, known_slugs=None) -> float:
    """US$ the title `slug` may spend on Modal over its whole life: its entry in modal_title_cap_usd_overrides of
    rates.json if it has one (the titles named in rates.json modal_title_cap_usd_overrides), else the
    top-level modal_title_cap_usd (US$6, the dollar value of the 60 CU title cap at 0.10/CU); above 0 and at most the
    month cap. Never defaulted. An overrides value that is not a dict, names a slug outside known_slugs (the title
    folders of production/audiovisual, known_title_slugs; None means they cannot be checked) or holds a cap that is not
    a number, is at most 0, below modal_title_cap_usd or above the month cap refuses every title (ValueError)."""
    month = modal_month_cap(rates)
    v = rates.get("modal_title_cap_usd")
    if not _cap_number(v) or v <= 0 or v > month:
        raise ValueError("rates.json has no valid modal_title_cap_usd (the owner's Modal cap per title in US$, above 0 "
                         "and at most modal_month_cap_usd; US$6); nothing is requested from Modal without it")
    if "modal_title_cap_usd_overrides" not in rates:
        return float(v)
    overrides = rates["modal_title_cap_usd_overrides"]
    why = "nothing is requested from Modal for any title until it is fixed"
    if not isinstance(overrides, dict):
        raise ValueError(f"rates.json modal_title_cap_usd_overrides is not a mapping of title slug to US$; {why}")
    if known_slugs is None:
        raise ValueError("rates.json modal_title_cap_usd_overrides cannot be checked against the title folders of "
                         f"production/audiovisual; {why}")
    unknown = sorted(str(k) for k in overrides if k not in known_slugs)
    if unknown:
        raise ValueError(f"rates.json modal_title_cap_usd_overrides names unknown title slug(s) {', '.join(unknown)} "
                         f"(no production/audiovisual/<slug> folder with a record.json); {why}")
    for k, cap in overrides.items():
        if not _cap_number(cap) or cap <= 0 or cap < v or cap > month:
            raise ValueError(f"rates.json modal_title_cap_usd_overrides[{k!r}] = {cap!r} is not a US$ cap of at least "
                             f"modal_title_cap_usd ({float(v):g}) and at most modal_month_cap_usd ({month:g}); {why}")
    return float(overrides.get(slug, v))


def modal_caps(rates: dict, slug, known_slugs=None) -> dict:
    """{"month": modal_month_cap_usd, "title": the title's cap (modal_title_cap)} of rates.json; ValueError when
    either is missing or invalid (fail closed)."""
    if not isinstance(rates, dict):
        raise ValueError("rates.json is not a mapping; nothing is requested from Modal without its caps")
    return {"month": modal_month_cap(rates), "title": modal_title_cap(rates, slug, known_slugs)}


def units_per_hour(job: dict, rates: dict, gpu: str = None) -> float:
    """CU per hour on `gpu`. A100 non-film jobs use the measured A100 rate (units_per_hour_a100 of their own
    entry, else film_clips'); a rate that is not measured stops the forecast, it is never defaulted."""
    gpu = gpu or _preferred(job)
    if gpu == "cpu":   # the sound job runs on a CPU runtime
        return cpu_rate(rates)
    rate = rates[job["kind"]]
    if job["kind"] == "film_clips":
        return rate["units_per_hour_" + gpu]
    if gpu == "a100":
        v = rate.get("units_per_hour_a100") or (rates.get("film_clips") or {}).get("units_per_hour_a100")
        if not v:
            raise ValueError(f"rates.json has no measured units_per_hour_a100 for {job['kind']} (or film_clips): "
                             "an A100 job cannot be forecast")
        return v
    return rate["units_per_hour"]


def forecast_seconds(job: dict, rates: dict) -> float:
    """Wall-clock seconds the job may use, margin included; the notebooks stop at this time.

    reel_clips is forecast from the measured end-to-end seconds per finished Wan clip
    (rates clip_s: load, denoise, decode and export), never from a step count alone. A job with an L4
    fallback (job["fallback_gpu"]) reserves the longer of the preferred and the fallback run."""
    return max(run_seconds(job, rates, g) for g in _gpus(job))


def forecast(job: dict, rates: dict) -> float:
    """Colab units the job reserves: the larger CU figure of the preferred run (at its GPU's rate) and the
    fallback run (at the L4's rate)."""
    return max(run_seconds(job, rates, g) / 3600 * units_per_hour(job, rates, g) for g in _gpus(job))


def fit_reel_job(job: dict, rates: dict, remaining_units: float):
    """Cut takes to 1 first, then items (shots, down to 1). Returns a copy or None."""
    fitted = dict(job)
    while True:
        if forecast(fitted, rates) <= remaining_units:
            return fitted
        if fitted["takes"] > 1:
            fitted["takes"] -= 1
        elif fitted["items"] > MIN_ITEMS:
            fitted["items"] -= 1
        else:
            return None


CAPS_FILE = "title-caps.json"


def caps_path(ledger_path, pinned=None):
    """The title-caps.json that sets the ledger's lifetime caps (G11): the one pinned in the record (`pinned`),
    else the one beside the ledger, else the nearest one in a folder above the ledger (a scratch or test ledger
    inside a title's tree reads the real caps), else None (TITLE_CAP for every title, which callers print)."""
    if pinned is not None:
        return Path(pinned)
    here = Path(ledger_path).resolve().parent
    for folder in (here, *here.parents):
        if (folder / CAPS_FILE).is_file():
            return folder / CAPS_FILE
    return None


def title_cap(ledger_path, title, caps=None) -> float:
    """Lifetime cap for one title: its entry in caps_path(ledger_path, caps), else TITLE_CAP. A pinned caps file
    that is missing is an error, never a silent TITLE_CAP."""
    path = caps_path(ledger_path, caps)
    if path is None:
        return TITLE_CAP
    if not path.is_file():
        raise ValueError(f"the pinned {CAPS_FILE} {path} does not exist; the caps are never assumed")
    caps = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(caps, dict):
        raise ValueError(f"{path.name} must be a JSON object of title -> units")
    for slug, cap in caps.items():
        if isinstance(cap, bool) or not isinstance(cap, (int, float)) \
                or not math.isfinite(cap) or cap <= 0:
            raise ValueError(f"{path.name}: cap for {slug!r} must be a finite number > 0, got {cap!r}")
    return float(caps.get(title, TITLE_CAP))


def _check_units(units) -> float:
    if isinstance(units, bool) or not isinstance(units, (int, float)) \
            or not math.isfinite(units) or units < 0:
        raise ValueError(f"units must be a finite number >= 0, got {units!r}")
    return units


EDITION_ROOTS = "edition-roots.json"   # beside the ledger: the owner's rulings that one edition may hold two roots


def allowed_roots(ledger_path, edition_id) -> set:
    """R26 exception: the title roots (relative to the ledger's folder) that the owner ruled may share one
    edition, from edition-roots.json beside the ledger; empty when there is no ruling for it. The lifetime
    title cap stays keyed by edition_id, so a ruled sibling root shares the cap and never restarts it."""
    path = Path(ledger_path).parent / EDITION_ROOTS
    if edition_id is None or not path.is_file():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path} is not readable JSON: {exc}") from None
    editions = data.get("editions") if isinstance(data, dict) else None
    if data.get("schema") != "eav.edition-roots/1" or not isinstance(editions, dict):
        raise ValueError(f"{path} needs schema eav.edition-roots/1 and an editions map")
    row = editions.get(edition_id)
    if row is None:
        return set()
    roots = row.get("roots") if isinstance(row, dict) else None
    if (not isinstance(roots, list) or len(roots) < 2 or not all(isinstance(r, str) and r for r in roots)
            or row.get("ruled_by") != "owner" or not str(row.get("ruling") or "").strip()
            or not str(row.get("ruled_on") or "").strip()):
        raise ValueError(f"{path}: edition {edition_id} needs roots (two or more), ruled_by \"owner\", "
                         "ruled_on and the ruling text")
    return set(roots)


def unruled_roots(ledger_path, edition_id, here, roots) -> set:
    """The roots of `roots` other than `here` that no owner ruling lets share the edition with `here`."""
    others = set(roots) - {here}
    allowed = allowed_roots(ledger_path, edition_id)
    return others - allowed if here in allowed else others


AUTHORITY_KINDS = ("section_s",)   # the one-time authorities a reservation can be tagged with; closed
_AUTHORITY_KEYS = ("kind", "authority_sha256", "contract_sha256")
_SHA256_HEX = re.compile(r"[0-9a-f]{64}")


def check_authority(authority) -> dict:
    """The authority tag of a reservation, validated and returned as a new dict in fixed key order: exactly
    {"kind": one of AUTHORITY_KINDS, "authority_sha256", "contract_sha256"}, each hash 64 lowercase hex characters.
    Anything else raises ValueError (no extra key, no missing key, no other type)."""
    if not isinstance(authority, dict) or set(authority) != set(_AUTHORITY_KEYS):
        raise ValueError("an authority tag has exactly the keys " + ", ".join(_AUTHORITY_KEYS))
    if not isinstance(authority["kind"], str) or authority["kind"] not in AUTHORITY_KINDS:
        raise ValueError(f"unknown authority kind {authority['kind']!r}; known: {', '.join(AUTHORITY_KINDS)}")
    for key in _AUTHORITY_KEYS[1:]:
        value = authority[key]
        if not isinstance(value, str) or not _SHA256_HEX.fullmatch(value):
            raise ValueError(f"authority {key} is not 64 lowercase hex characters")
    return {key: authority[key] for key in _AUTHORITY_KEYS}


class Ledger:
    def __init__(self, path: Path, caps=None):
        self.path = Path(path)
        self.caps = caps   # a title-caps.json pinned in the record (G11), else caps_path finds it

    def _raw(self) -> list:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _load(self) -> list:
        """The reservation entries (modal_spend records are kept apart; old ledgers have none)."""
        return [e for e in self._raw() if "modal_spend" not in e]

    def _modal_records(self) -> list:
        return [e for e in self._raw() if "modal_spend" in e]

    def _save(self, entries: list) -> None:
        self._write(list(entries) + self._modal_records())

    def _write(self, everything: list) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".ledger-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(everything, f, indent=2)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    @staticmethod
    def _mine(e, title, edition_id) -> bool:
        """The title cap is keyed by the export's edition_id (R26); an entry written before
        edition keying (no edition_id) is matched by its slug."""
        if title is None and edition_id is None:
            return True
        if e.get("edition_id") is not None:
            return edition_id is not None and e["edition_id"] == edition_id
        return title is not None and e["title"] == title

    @classmethod
    def _sum(cls, entries, title, month, edition_id=None, colab_only=False) -> float:
        """Units for one title (None = all titles) in one month (None = all months); colab_only leaves out the
        Modal route's entries (the Colab month cap)."""
        return float(sum(e["units"] for e in entries
                         if (month is None or e["month"] == month)
                         and not (colab_only and e.get("route") == ROUTE_MODAL)
                         and cls._mine(e, title, edition_id)))

    def spent(self, title, month, edition_id=None, colab_only=False) -> float:
        return self._sum(self._load(), title, month, edition_id, colab_only)

    @contextlib.contextmanager
    def locked(self):
        """An exclusive lock on the ledger for a read-modify-write: reserve, settle, the Modal marks and the bills all
        take it (released when the process ends; re-entrant within the thread that holds it, and only there: another
        thread of this process waits exactly as another process would)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = str(self.path.resolve()) + ".lock"
        me = (os.getpid(), threading.get_ident())     # a forked child inherits _HELD and the thread id: the pid tells them apart
        held = _HELD.get(lock)
        if held and held[0] == me:
            held[1] += 1
            try:
                yield
            finally:
                held[1] -= 1
            return
        with open(lock, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            _HELD[lock] = [me, 1]
            try:
                yield
            finally:
                _HELD.pop(lock, None)
                fcntl.flock(f, fcntl.LOCK_UN)

    def roots(self, edition_id) -> set:
        """Title roots (relative to the ledger's folder) that reserved for this edition."""
        return {e["root"] for e in self._load()
                if e.get("edition_id") == edition_id and e.get("root") is not None}

    def reserve(self, title, month: str, units: float, job_id: str, edition_id=None,
                root=None, resume_of=None, route=None, *, authority=None) -> None:
        """Reserve `units` for job_id within the title (lifetime) and month caps. `resume_of` links a resumed
        session's reservation to its job: settling that job settles the link too (see settle). route "modal": the
        job runs on Modal, so the Colab month cap does not apply to it (the title cap does).
        `authority` (keyword only; None for every ordinary job, whose row is then written exactly as before): a
        closed tag naming the one-time authority this reservation is made under (see check_authority). It is kept
        on the row through settle, so a register can find its own reservations on the ledger after its record and
        marker are gone (authority_entries). The tag changes no cap and no sum; it is what the caller declares,
        never proof that a row without it belongs to no authority."""
        _check_units(units)
        tag = None if authority is None else check_authority(authority)
        with self.locked():
            self._reserve(title, month, units, job_id, edition_id, root, resume_of, route, tag)

    def authority_entries(self, kind=None) -> list:
        """Copies of the reservation rows that carry an authority tag (every state, ledger order); `kind` keeps one
        kind. A tag that does not have the closed shape raises (a hand-edited ledger is not read as no tag). For a
        read that a reserve depends on, call this inside `with ledger.locked()`."""
        out = []
        for e in self._load():
            if "authority" not in e:
                continue
            try:
                tag = check_authority(e["authority"])
            except ValueError as err:
                raise ValueError(f"ledger row {e.get('job_id')!r}: {err}") from None
            if kind is None or tag["kind"] == kind:
                out.append({**e, "authority": tag})
        return out

    def _reserve(self, title, month, units, job_id, edition_id, root, resume_of, route, authority=None) -> None:
        entries = self._load()
        if any(e["job_id"] == job_id for e in entries):
            raise ValueError(f"duplicate job_id: {job_id!r}")
        if edition_id is not None and root is not None:
            others = unruled_roots(self.path, edition_id, root,
                                   {e.get("root") for e in entries
                                    if e.get("edition_id") == edition_id and e.get("root") is not None})
            if others:
                raise ValueError(f"edition {edition_id} already has a title root on this ledger "
                                 f"({', '.join(sorted(others))}); one root per edition")
        cap = title_cap(self.path, title, self.caps)
        if self._sum(entries, title, None, edition_id) + units > cap:  # lifetime, all months
            raise BudgetExceeded(f"title cap {cap:g} units exceeded for {title!r}")
        if route != ROUTE_MODAL and self._sum(entries, None, month, colab_only=True) + units > MONTH_CAP:
            raise BudgetExceeded(f"month cap {MONTH_CAP:g} units exceeded for {month}")
        entry = {"job_id": job_id, "title": title, "month": month, "units": units,
                 "state": "reserved", "forecast_units": units}   # settle overwrites units; the forecast stays
        if route == ROUTE_MODAL:
            entry["route"] = ROUTE_MODAL
        if edition_id is not None:
            entry.update(edition_id=edition_id, root=root)
        if resume_of is not None:
            entry["resume_of"] = resume_of
        if authority is not None:
            entry["authority"] = authority
        entries.append(entry)
        self._save(entries)

    @staticmethod
    def _modal_usd(e) -> float:
        m = e.get("modal") or {}
        return float(m["usd_estimate"] if "usd_estimate" in m else m.get("usd_forecast", 0.0))

    @property
    def bills_path(self) -> Path:
        return self.path.with_name(self.path.stem + ".modal-bills.json")

    def _bills(self) -> dict:
        """The bills file: {} when it does not exist; an existing file that cannot be read or has the wrong shape
        raises (N2: the cap never runs without a bill the owner recorded)."""
        if not self.bills_path.exists():
            return {}
        try:
            bills = json.loads(self.bills_path.read_text(encoding="utf-8"))
            months = bills.get("months", {})
            if not isinstance(months, dict) or not isinstance(bills.get("history", []), list):
                raise ValueError("wrong shape")
            for m, row in months.items():
                _check_units(row["usd"])
                if _when(row["recorded_at"]) is None:
                    raise ValueError(f"{m} has no readable recorded_at")
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            raise ValueError(f"the Modal bills file {self.bills_path} cannot be read ({e}); nothing is submitted or "
                             "recorded until it is repaired from its history or the owner's figures") from None
        return bills

    def modal_bill(self, month: str):
        """The owner's latest Modal bill recorded for `month` (modal-reconcile) as {"usd", "recorded_at", ...}, or
        None when none is recorded."""
        return self._bills().get("months", {}).get(month)

    def record_modal_bill(self, month: str, usd: float, note: str) -> None:
        """Record the US$ Modal's usage page shows for `month` (the latest figure replaces the last one; each is kept
        in the history)."""
        _check_units(usd)
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month or ""):
            raise ValueError(f"--month must be YYYY-MM, not {month!r}")
        with self.locked():
            bills = self._bills()   # raises on an unreadable file: it is never overwritten
            row = {"usd": round(float(usd), 6), "recorded_at": _utcnow(), "note": note}
            bills.setdefault("months", {})[month] = row
            bills.setdefault("history", []).append({"month": month, **row})
            tmp = self.bills_path.with_name(self.bills_path.name + ".tmp")
            tmp.write_text(json.dumps(bills, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            os.replace(tmp, self.bills_path)

    def _modal_month(self, entries, month, exclude_run_id=None) -> float:
        """bill + estimates of jobs settled after the bill + forecasts of every job still open (X1); with no bill,
        every settled estimate + every open forecast. Each entry counts once: open at its forecast, settled at its
        estimate. The workflow's modal_spend rows of the month count the same way: a pending row (open) at its
        worst-case forecast whatever the bill covers; a finished or billed row at its usd (the estimate, or the
        billed actual) unless it settled (settled_at) at or before the bill's recorded_at; a row with no settled_at
        always counts (conservative). exclude_run_id leaves out the row being re-checked."""
        mine = [e for e in entries if (e.get("modal") or {}).get("month") == month]
        bill = self.modal_bill(month)
        cut = _when(bill["recorded_at"]) if bill is not None else None
        total = float(bill["usd"]) if bill is not None else 0.0
        for e in mine:
            m = e["modal"]
            if e["state"] != "settled" or "usd_estimate" not in m:   # open: in flight, whatever the bill covers
                total += float(m.get("usd_forecast", 0.0))
                continue
            settled = _when(m.get("settled_at"))
            if cut is None or settled is None or settled > cut:     # a missing time counts (conservative)
                total += float(m["usd_estimate"])
        for r in self.modal_rows(month=month, exclude_run_id=exclude_run_id):
            if r["status"] == "pending":                            # open: in flight, whatever the bill covers
                total += float(r["usd"])
                continue
            settled = _when(r.get("settled_at"))
            # a Modal bill never covers a RunPod row: those always count at their own figure
            if cut is None or settled is None or settled > cut or r.get("backend", "modal") != "modal":
                total += float(r["usd"])
        return total

    def modal_spent(self, month: str, exclude_run_id=None) -> float:
        """Modal dollars recorded for `month`, shared by every Modal job of every title: the latest bill recorded by
        modal-reconcile, plus every estimate (or billed amount) settled after its recorded_at, plus the forecast of
        every Modal job or run still open; with no bill, every settled figure plus every open forecast. An unreadable
        bills file raises ValueError (nothing is requested or submitted then)."""
        return self._modal_month(self._load(), month, exclude_run_id)

    def mark_modal(self, job_id: str, month: str, usd_forecast: float, detail: dict, *,
                   cap: float) -> None:
        """Before a job is submitted to Modal: record its dollar forecast on its open reservation, refused
        (BudgetExceeded, nothing saved) when the month's recorded Modal spend plus the forecast would pass `cap`.
        Marking a job already marked keeps the first mark (it is never counted twice)."""
        _check_units(usd_forecast)
        with self.locked():
            entries = self._load()
            entry = next((e for e in entries if e["job_id"] == job_id), None)
            if entry is None or entry["state"] != "reserved":
                raise ValueError(f"job {job_id!r} has no open reservation on {self.path}")
            spent = self._modal_month(entries, month)   # X3: the bills check runs for a job already marked too
            if entry.get("modal"):
                return
            if spent + usd_forecast > cap + 1e-9:
                raise BudgetExceeded(f"Modal month cap US${cap:.2f} exceeded for {month}: US${spent:.2f} recorded + "
                                     f"US${usd_forecast:.2f} forecast for {job_id}")
            entry["modal"] = {**detail, "month": month, "usd_forecast": round(usd_forecast, 6), "marked_at": _utcnow()}
            self._save(entries)

    def unmark_modal(self, job_id: str) -> None:
        """A submit Modal refused (nothing ran): its dollar forecast no longer counts."""
        with self.locked():
            entries = self._load()
            entry = next((e for e in entries if e["job_id"] == job_id), None)
            if entry is not None and entry["state"] == "reserved" and \
                    "usd_estimate" not in (entry.get("modal") or {}):
                entry.pop("modal", None)
                self._save(entries)

    def modal_rows(self, month=None, job_id=None, exclude_run_id=None) -> list:
        """Modal spend rows, oldest first, optionally for one UTC month and/or one job, optionally
        without one row (a request's own pending row while it is re-checked)."""
        return [r for rec in self._modal_records()
                if month is None or rec["modal_spend"] == month
                for r in rec["rows"] if (job_id is None or r["job_id"] == job_id)
                and (exclude_run_id is None or r.get("run_id") != exclude_run_id)]

    def modal_month_usd(self, month: str, exclude_run_id=None) -> float:
        return float(sum(r["usd"] for r in self.modal_rows(month=month, exclude_run_id=exclude_run_id)))

    def modal_job_usd(self, job_id: str):
        """(total usd of every Modal session of the job, number of rows)."""
        rows = self.modal_rows(job_id=job_id)
        return float(sum(r["usd"] for r in rows)), len(rows)

    def modal_units(self, job_id: str):
        """CU-equivalent of the job's Modal rows (usd / USD_PER_CU, 2 decimals), None if no rows.
        Information only: Modal spend never counts against the CU caps."""
        usd, n = self.modal_job_usd(job_id)
        return round(usd / USD_PER_CU, 2) if n else None

    def modal_title_usd(self, title, edition_id=None, exclude_run_id=None) -> float:
        """Lifetime Modal spend of one title (every month, pending rows included): the rows of every job whose
        reservation entry belongs to the title (an archived record's rows by its archived id or its original id),
        plus the forecast or estimate an older HTTPS-route submit left on such an entry."""
        mine = [e for e in self._load() if self._mine(e, title, edition_id)]
        jobs = {e["job_id"] for e in mine} | {original_id(e["job_id"]) for e in mine if archived(e["job_id"])}
        return float(sum(r["usd"] for r in self.modal_rows(exclude_run_id=exclude_run_id)
                         if r["job_id"] in jobs)
                     + sum(self._modal_usd(e) for e in mine if e.get("modal")))

    @staticmethod
    def _over(spent: float, worst_case_usd: float, cap: float) -> bool:
        return round(spent + worst_case_usd, 9) > cap

    def check_modal_month(self, month: str, worst_case_usd: float, exclude_run_id=None, *, cap: float) -> None:
        """The shared month cap (`cap`: modal_month_cap_usd of rates.json) against modal_spent(month): the bill, what
        settled after it and every open forecast. An unreadable bills file raises ValueError."""
        spent = self.modal_spent(month, exclude_run_id)
        if self._over(spent, worst_case_usd, cap):
            raise BudgetExceeded(
                f"Modal month cap {cap:.2f} USD (shared by every title) would be exceeded for {month}: "
                f"spent {spent:.2f} USD, worst-case forecast {worst_case_usd:.2f} USD, "
                f"remaining {max(cap - spent, 0):.2f} USD")

    def check_modal_title(self, title, worst_case_usd: float, edition_id=None,
                          exclude_run_id=None, *, cap: float) -> None:
        """The per-title cap (`cap`: modal_title_cap(rates, title), modal_title_cap_usd of rates.json or the title's
        modal_title_cap_usd_overrides entry) over the title's whole life."""
        spent = self.modal_title_usd(title, edition_id, exclude_run_id)
        if self._over(spent, worst_case_usd, cap):
            raise BudgetExceeded(
                f"Modal title cap {cap:.2f} USD (lifetime) would be exceeded for "
                f"{title!r}: spent {spent:.2f} USD, worst-case forecast {worst_case_usd:.2f} USD, "
                f"remaining {max(cap - spent, 0):.2f} USD")

    def check_modal(self, month: str, title, worst_case_usd: float, edition_id=None,
                    exclude_run_id=None, *, caps: dict) -> None:
        """Both Modal dollar caps (`caps`: modal_caps(rates)), checked before Modal is contacted (pending rows count).
        exclude_run_id leaves out the row whose worst case is being re-checked (modal-run --request)."""
        self.check_modal_month(month, worst_case_usd, exclude_run_id, cap=caps["month"])
        self.check_modal_title(title, worst_case_usd, edition_id, exclude_run_id, cap=caps["title"])

    @_locked
    def move_to_modal(self, job_id: str, at: str, colab_units: float) -> float:
        """The job is run on Modal: colab_units (the CU Colab already showed for this job, 0 if it
        never ran there) stay counted against the CU caps; the rest of the reservation is released
        (the forecast is kept as reserved_units). A later modal-run of the same job passes the
        cumulative Colab CU again: it may grow (a Colab session in between), never shrink.
        Returns the CU released by this call."""
        _check_units(colab_units)
        entries = self._load()
        entry = next((e for e in entries if e["job_id"] == job_id), None)
        if entry is None:
            raise KeyError(job_id)
        if entry["state"] != "reserved":
            raise ValueError(f"job {job_id!r} is already settled; it cannot move to Modal")
        reserved = entry.get("reserved_units", entry["units"]) if entry.get("runner") == "modal" \
            else entry["units"]
        if colab_units > reserved:
            raise ValueError(f"job {job_id!r} reserved {reserved:g} CU; --colab-units {colab_units:g} "
                             "cannot exceed the reservation (ask the owner if Colab showed more)")
        if entry.get("runner") == "modal":
            recorded = entry.get("colab_units", 0.0)
            if colab_units < recorded:
                raise ValueError(f"job {job_id!r} already recorded {recorded:g} CU of Colab work; "
                                 f"--colab-units {colab_units:g} would lower it")
            if colab_units != recorded:
                entry.update(colab_units=colab_units, units=colab_units)
                self._save(entries)
            return 0.0
        released = max(entry["units"] - colab_units, 0.0)
        entry.update(reserved_units=entry["units"], units=colab_units, colab_units=colab_units,
                     runner="modal", moved_to_modal_at=at)
        self._save(entries)
        return released

    @_locked
    def undo_move_to_modal(self, job_id: str) -> bool:
        """A request refused before Modal was contacted: if the job has no Modal row other than
        pending ones (it never reached Modal), restore its CU reservation (units = reserved_units)
        and drop the move, so the Colab caps and `supersede` treat it as before the request.
        Returns True if the move was undone; a job that already ran on Modal stays moved."""
        entries = self._load()
        entry = next((e for e in entries if e["job_id"] == job_id), None)
        if entry is None or entry["state"] != "reserved" or entry.get("runner") != "modal":
            return False
        if any(r["status"] != "pending" for r in self.modal_rows(job_id=job_id)):
            return False
        entry["units"] = entry.pop("reserved_units", entry["units"])
        for key in ("runner", "colab_units", "moved_to_modal_at"):
            entry.pop(key, None)
        self._save(entries)
        return True

    def cap_overrun(self, job_id: str):
        """After a reservation was restored (undo_move_to_modal): a sentence naming each CU cap the
        job's title or month now exceeds, or None. The restored CU were cap-checked when the job was
        built, but another job may have reserved the released CU since; nothing new can then be
        reserved until the total is under the cap again, and this job must be held for the owner
        rather than run in Colab."""
        entries = self._load()
        entry = next((e for e in entries if e["job_id"] == job_id), None)
        if entry is None:
            return None
        over = []
        title = self._sum(entries, entry.get("title"), None, entry.get("edition_id"))
        cap = title_cap(self.path, entry.get("title"), self.caps)
        if title > cap + 1e-9:
            over.append(f"the title cap ({title:.2f} of {cap:g} CU)")
        month = self._sum(entries, None, entry["month"], colab_only=True)
        if month > MONTH_CAP + 1e-9:
            over.append(f"the {entry['month']} month cap ({month:.2f} of {MONTH_CAP:g} CU)")
        if not over:
            return None
        return (f"the restored reservation of {job_id} leaves {' and '.join(over)} exceeded: hold "
                "this job for the owner; do not run it in Colab")

    def colab_units_before_modal(self, job_id: str) -> float:
        """The Colab CU recorded when the job moved to Modal (0 if none or not moved)."""
        entry = next((e for e in self._load() if e["job_id"] == job_id), None)
        return float(entry.get("colab_units", 0.0)) if entry else 0.0

    def is_modal_job(self, job_id: str) -> bool:
        """Run on Modal: moved there, or (a ledger from before the move was recorded) has rows."""
        entry = next((e for e in self._load() if e["job_id"] == job_id), None)
        return bool(entry and entry.get("runner") == "modal") or bool(self.modal_rows(job_id=job_id))

    @staticmethod
    def run_number(run_id) -> int:
        """n of a run_id `<job_id>#<n>` (0 if it has no numeric suffix)."""
        n = str(run_id).rpartition("#")[2]
        return int(n) if n.isdigit() else 0

    @_locked
    def record_modal_spend(self, month: str, job_id: str, usd: float, seconds: float,
                           status: str, at: str, local: bool = False, backend: str = "modal") -> str:
        """Append one row to the month's modal_spend record. Returns the row's run_id.
        A "pending" row is a provisional worst-case charge written before Modal is contacted.
        local=True marks a row of a local modal-run (no request file follows its result).
        The run_id is `<job_id>#<n>`, n = 1 + the highest n ever issued for the job: its rows in
        every month and the entry's `modal_runs_issued` (which remembers released rows)."""
        if status not in MODAL_STATUSES:
            raise ValueError(f"unknown modal status {status!r}")
        _check_units(usd)
        _check_units(seconds)
        everything = self._raw()
        rows = [r for rec in everything if "modal_spend" in rec for r in rec["rows"]]
        open_rows = [r["run_id"] for r in rows if r.get("job_id") == job_id and r.get("status") == "pending"]
        if status == "pending" and open_rows:   # fix round 3, I2: never resubmit over an unsettled run
            raise ValueError(
                f"job {job_id!r} still has the pending Modal row {', '.join(open_rows)} (an abandoned request or an "
                "interrupted run that may have reached Modal); nothing was requested. Check the Modal dashboard and "
                f"record what it billed first: eav modal-settle {job_id} --root <title root> --usd <billed, 0 if none> "
                f"--run {open_rows[0]}")
        entry = next((e for e in everything if "modal_spend" not in e and e.get("job_id") == job_id),
                     None)
        issued = max([self.run_number(r.get("run_id")) for r in rows if r.get("job_id") == job_id]
                     + [int((entry or {}).get("modal_runs_issued", 0))])
        run_id = f"{job_id}#{issued + 1}"
        if any(r.get("run_id") == run_id for r in rows):
            raise ValueError(f"run_id {run_id} is already on the ledger")
        if entry is not None:
            entry["modal_runs_issued"] = issued + 1
        row = {"run_id": run_id, "job_id": job_id, "usd": usd, "seconds": seconds, "at": at,
               "status": status}
        if local:
            row["local"] = True
        if backend != "modal":   # 13 Dec 2026: a RunPod run (references/runpod-route.md); no field means Modal
            row["backend"] = backend
        if status != "pending":   # a finished row written directly: it settles now
            row["settled_at"] = _utcnow()
        for rec in everything:
            if rec.get("modal_spend") == month:
                rec["rows"].append(row)
                break
        else:
            everything.append({"modal_spend": month, "rows": [row]})
        self._write(everything)
        return run_id

    @_locked
    def finish_modal_spend(self, run_id: str, usd: float, seconds: float, status: str) -> float:
        """Replace a row in place (a pending worst-case charge becomes the actual spend). Returns
        the usd recorded. The wall-clock estimate of a pending row is recorded at most at the row's
        worst case: the caps were checked against that figure, and what Modal bills the function is
        bounded by its timeout, while the wall clock also holds image build and GPU queue time
        (unbilled GPU time). The uncapped estimate stays on the row as wall_estimate_usd;
        `modal-settle` replaces either with the billed amount."""
        if status not in MODAL_STATUSES or status == "pending":
            raise ValueError(f"unknown modal status {status!r}")
        _check_units(usd)
        _check_units(seconds)
        everything = self._raw()
        for rec in everything:
            for row in rec.get("rows", ()):
                if row.get("run_id") == run_id:
                    worst = row["usd"] if row.get("status") == "pending" else None
                    recorded = usd
                    # a restarted run (I1) may have run past its timeout once already: never clipped
                    if worst is not None and usd > worst and status != "restarted":
                        recorded = worst
                        row["wall_estimate_usd"] = usd
                    row.update(usd=recorded, seconds=seconds, status=status, settled_at=_utcnow())
                    self._write(everything)
                    return recorded
        raise KeyError(run_id)

    def _take_row(self, everything, run_id):
        """Remove and return the row run_id (dropping a month record left empty)."""
        for rec in everything:
            for i, row in enumerate(rec.get("rows", ())):
                if row.get("run_id") == run_id:
                    del rec["rows"][i]
                    if "modal_spend" in rec and not rec["rows"]:
                        everything.remove(rec)
                    return row
        raise KeyError(run_id)

    @staticmethod
    def _put_row(everything, month, row):
        for rec in everything:
            if rec.get("modal_spend") == month:
                rec["rows"].append(row)
                return
        everything.append({"modal_spend": month, "rows": [row]})

    @_locked
    def move_modal_row(self, run_id: str, month: str) -> None:
        """Move a pending row (same run_id) into month: a request run in a later UTC month counts
        against that month's cap."""
        everything = self._raw()
        row = self._take_row(everything, run_id)
        if row["status"] != "pending":
            raise ValueError(f"row {run_id} is {row['status']}, not pending")
        self._put_row(everything, month, row)
        self._write(everything)

    @_locked
    def release_pending_modal(self, run_id: str) -> None:
        """Delete a pending row of a run that never contacted Modal (a refused request). The job's
        entry remembers the month the row counted in (`released_runs`), where a later modal-settle
        writes it again if that run was billed after all."""
        everything = self._raw()
        month = next((rec["modal_spend"] for rec in everything if "modal_spend" in rec
                      and any(r.get("run_id") == run_id for r in rec["rows"])), None)
        row = self._take_row(everything, run_id)
        if row["status"] != "pending":
            raise ValueError(f"row {run_id} is {row['status']}, not pending; it is never released")
        entry = next((e for e in everything if "modal_spend" not in e
                      and e.get("job_id") == row.get("job_id")), None)
        if entry is not None and month is not None:
            entry.setdefault("released_runs", {})[run_id] = month
        self._write(everything)

    def released_month(self, job_id: str, run_id: str):
        """The UTC month a released row of the job counted in (None if not recorded)."""
        entry = next((e for e in self._load() if e["job_id"] == job_id), None)
        return ((entry or {}).get("released_runs") or {}).get(run_id)

    @_locked
    def _refresh_settled_usd(self, job_id: str) -> None:
        """A settled entry records its Modal rows in USD (settle); a row billed after the settle
        (a reconciled estimate, or a released row billed after all) updates that figure."""
        usd, n = self.modal_job_usd(job_id)
        entries = self._load()
        entry = next((e for e in entries if e["job_id"] == job_id), None)
        if entry is None or entry["state"] != "settled" or not n:
            return
        entry.setdefault("reserved_units", entry["units"])
        entry.setdefault("colab_units", entry["units"])
        entry.update(runner="modal", usd=round(usd, 6), cu_equivalent=round(usd / USD_PER_CU, 2))
        self._save(entries)

    @_locked
    def replay_job(self, job_id: str, saved: list) -> None:
        """Re-apply one job's ledger state from saved (another copy of this ledger file) onto this
        one: the job's reservation entry is replaced by the saved entry, and the job's Modal rows here
        become exactly its saved rows (each in its saved month; a row the saved copy lacks, such as a
        released pending row, is dropped). Every other job's entry and rows stay as they are here."""
        everything = self._raw()
        entry = next((e for e in saved if "modal_spend" not in e and e.get("job_id") == job_id), None)
        if entry is not None:
            for i, e in enumerate(everything):
                if "modal_spend" not in e and e.get("job_id") == job_id:
                    everything[i] = entry
                    break
            else:
                everything.insert(sum(1 for e in everything if "modal_spend" not in e), entry)
        # this job's rows here become exactly its saved rows: a row the saved copy no longer has (a
        # released pending row of a refused request) is dropped, never resurrected. One exception:
        # a row reconciled from the bill here (billed: true, e.g. root's modal-settle of an older
        # run while this one was in flight) is kept as it is here, never reverted to an estimate.
        billed_here, emptied = {}, set()
        for rec in everything:
            if "modal_spend" in rec:
                mine = [r for r in rec["rows"] if r.get("job_id") == job_id]
                billed_here.update({r.get("run_id"): (rec["modal_spend"], r) for r in mine
                                    if r.get("billed")})
                rec["rows"] = [r for r in rec["rows"] if r.get("job_id") != job_id]
                if mine and not rec["rows"]:
                    emptied.add(rec["modal_spend"])
        everything = [r for r in everything if "modal_spend" not in r or r["modal_spend"] not in emptied]
        for rec in saved:
            if "modal_spend" not in rec:
                continue
            for row in rec["rows"]:
                if row.get("job_id") == job_id:
                    here = billed_here.get(row.get("run_id"))
                    if here is not None and not row.get("billed"):
                        continue  # the billed copy here is put back below
                    billed_here.pop(row.get("run_id"), None)
                    self._put_row(everything, rec["modal_spend"], dict(row))
        for month, row in billed_here.values():
            self._put_row(everything, month, dict(row))
        self._write(everything)

    def pending_modal_runs(self, job_id: str) -> list:
        return [r for r in self.modal_rows(job_id=job_id) if r["status"] == "pending"]

    @_locked
    def _bill(self, run_id: str, usd: float, status: str) -> None:
        """Row run_id takes the billed usd (billed: true); its first estimate stays as estimated_usd."""
        everything = self._raw()
        for rec in everything:
            for row in rec.get("rows", ()):
                if row.get("run_id") == run_id:
                    row.setdefault("estimated_usd", row["usd"])
                    row.setdefault("settled_at", _utcnow())   # when the run settled: compared with the owner's bill
                    row.update(usd=usd, status=status, billed=True)
                    self._write(everything)
                    return
        raise KeyError(run_id)

    @_locked
    def settle_pending_modal(self, job_id: str, usd: float) -> int:
        """Replace the job's pending rows with the billed amount: the first takes usd, any others 0
        (usd is the total billed for those runs). Returns how many rows were replaced."""
        _check_units(usd)
        pending = self.pending_modal_runs(job_id)
        if not pending:
            raise KeyError(job_id)
        for i, row in enumerate(pending):
            self._bill(row["run_id"], usd if i == 0 else 0.0, "settled")
        return len(pending)

    def unbilled_modal_runs(self, job_id: str) -> list:
        """The job's finished rows still holding an estimate (not pending, not settled, not billed)."""
        return [r for r in self.modal_rows(job_id=job_id)
                if r["status"] not in ("pending", "settled") and not r.get("billed")]

    @_locked
    def bill_modal_run(self, job_id: str, usd: float, run_id=None, month=None, at=None) -> list:
        """Reconcile from the Modal bill. Without run_id: the job's pending rows (see
        settle_pending_modal), else its one unbilled finished row. With run_id: that row of the
        job, pending (it becomes settled) or finished (it keeps its status). The row records
        billed: true and keeps its estimate as estimated_usd. A run_id this ledger issued for the
        job whose row was released (an abandoned request that did reach Modal after all) is written
        again as a settled, billed row into the month it counted in when released (recorded on the
        entry), else into `month` (the caller passes the request's month). A settled entry's usd
        follows its billed rows. Returns the run_ids changed.
        KeyError: nothing to bill; ValueError: ambiguous or not this job's row."""
        _check_units(usd)
        rows = self.modal_rows(job_id=job_id)
        if run_id is not None and month is not None and not any(r["run_id"] == run_id for r in rows):
            entry = next((e for e in self._load() if e["job_id"] == job_id), None)
            issued = int((entry or {}).get("modal_runs_issued", 0))
            if run_id.rpartition("#")[0] == job_id and 1 <= self.run_number(run_id) <= issued:
                everything = self._raw()
                self._put_row(everything, self.released_month(job_id, run_id) or month, {
                    "run_id": run_id, "job_id": job_id, "usd": usd, "seconds": 0.0, "at": at,
                    "status": "settled", "billed": True, "estimated_usd": 0.0, "settled_at": _utcnow(),
                    "restored": "a released row billed after all"})
                self._write(everything)
                self._refresh_settled_usd(job_id)
                return [run_id]
        if run_id is None:
            pending = [r for r in rows if r["status"] == "pending"]
            if pending:
                self.settle_pending_modal(job_id, usd)
                self._refresh_settled_usd(job_id)
                return [r["run_id"] for r in pending]
            todo = self.unbilled_modal_runs(job_id)
            if not todo:
                raise KeyError(job_id)
            if len(todo) > 1:
                raise ValueError(f"job {job_id!r} has {len(todo)} unbilled runs "
                                 f"({', '.join(r['run_id'] for r in todo)}); name one with --run")
            run_id = todo[0]["run_id"]
        row = next((r for r in rows if r["run_id"] == run_id), None)
        if row is None:
            raise ValueError(f"run {run_id} is not a Modal row of job {job_id!r}")
        self._bill(run_id, usd, "settled" if row["status"] == "pending" else row["status"])
        self._refresh_settled_usd(job_id)
        return [run_id]

    def settle(self, job_id: str, actual_units: float, modal: dict = None) -> None:
        """Settle a reservation at the actual units. Its open resume reservations (resume_of = job_id) settle with
        it, so the job's actual units (all its sessions) count once. N2: the actual units are booked session by
        session in reservation order, each session's entry (and so its month) taking up to what it reserved and the
        last one any excess, so a resume reserved in a later month is not booked to the job's first month.
        Refused (BudgetExceeded, nothing saved) when the actual units are more than was reserved and would take the
        title past its lifetime cap or a month past its cap: the owner holds the job, never a silent overrun (final
        review I5).
        A job run on the workflow route (modal_spend rows, or moved there) also records its Modal rows in USD
        (usd / cu_equivalent as information); actual_units is then its Colab portion only (0 if it ran only on
        Modal), counted against the CU caps."""
        _check_units(actual_units)
        with self.locked():
            self._settle(job_id, actual_units, modal)

    def _settle(self, job_id, actual_units, modal) -> None:
        entries = self._load()
        entry = next((e for e in entries if e["job_id"] == job_id), None)
        if entry is None:
            raise KeyError(job_id)
        if entry["state"] == "settled":
            raise ValueError(f"job already settled: {job_id!r}")
        linked = [e for e in entries if e.get("resume_of") == job_id and e["state"] == "reserved"]
        chain = [entry, *linked]
        held = sum(e["units"] for e in chain)
        share, left = [], actual_units
        for i, e in enumerate(chain):   # each session up to its reservation, the last one the rest
            part = left if i == len(chain) - 1 else min(left, e["units"])
            share.append(part)
            left -= part
        if actual_units > held + 1e-9:
            after = [e for e in entries if all(e is not c for c in chain)]
            edition = entry.get("edition_id")
            title_now = self._sum(after, entry["title"], None, edition) + actual_units
            cap = title_cap(self.path, entry["title"], self.caps)
            if title_now > cap + 1e-9:
                raise BudgetExceeded(f"settling {job_id} at {actual_units:g} units would take {entry['title']!r} to "
                                     f"{title_now:.2f} units, past its lifetime cap {cap:g}")
            for month in sorted({e["month"] for e in chain} if entry.get("route") != ROUTE_MODAL else ()):
                month_now = (self._sum(after, None, month, colab_only=True)
                             + sum(p for e, p in zip(chain, share) if e["month"] == month))
                if month_now > MONTH_CAP + 1e-9:
                    raise BudgetExceeded(f"settling {job_id} at {actual_units:g} units would take {month} to "
                                         f"{month_now:.2f} units, past the month cap {MONTH_CAP:g}")
        if modal is not None:   # a Modal job: its estimated dollars beside the CU figure
            if not entry.get("modal"):
                raise ValueError(f"job {job_id!r} was never submitted to Modal; it has no Modal spend to settle")
            _check_units(modal.get("usd_estimate"))
            entry["modal"] = {**entry["modal"], **modal, "usd_estimate": round(modal["usd_estimate"], 6),
                              "settled_at": _utcnow()}
        elif entry.get("modal"):
            raise ValueError(f"job {job_id!r} was submitted to Modal: settle it with its estimated dollars")
        usd, n = self.modal_job_usd(job_id)
        if entry.get("runner") == "modal" or n:   # the workflow route: its rows in USD beside the Colab CU
            entry.setdefault("reserved_units", entry["units"])
            entry.update(runner="modal", colab_units=actual_units, usd=round(usd, 6),
                         cu_equivalent=round(usd / USD_PER_CU, 2))
        for e, part in zip(chain, share):
            e["units"], e["state"] = round(part, 6), "settled"
        self._save(entries)


_SCENE = re.compile(r"f\d+s\d+")
_FIX = re.compile(r"-r(\d+)(?=-|$)")

# Job naming (owner, 29 Nov 2026): a first attempt carries no -rN suffix; -r1 is the first fix of a job, -r2 the
# second, and so on. A fix id is base-rN[tail]: base is the id before its first -rN segment and the tail anything after
# it (such as -house); the fix x-r1-house follows the first attempt x-house (or the bare base x). Historical ids stay
# as they are: a -rN id with no earlier job (such as stills-f01s014-scene-r1) was a first attempt, and cost_summary
# counts it as a legacy first attempt, not a fix.
FIRST_ATTEMPT_RULE = "-r1 means a fix: the first attempt has no suffix"


def archived(job_id: str) -> bool:
    """An archived record kept on the ledger (<original id>~archived-<line>): counted, never a job again."""
    return ARCHIVED_SEP in str(job_id)


def original_id(job_id: str) -> str:
    """The job id an archived record was kept from (the id itself for any other entry)."""
    return str(job_id).split(ARCHIVED_SEP, 1)[0]


def fix_lineage(job_id: str):
    """(base, N) for an id carrying -rN (its first -rN segment), else None (a first attempt's id). An archived
    record's lineage is that of its original id."""
    job_id = original_id(job_id)
    m = _FIX.search(job_id)
    return (job_id[:m.start()], int(m.group(1))) if m else None


def _fix_tail(job_id: str) -> str:
    """What follows the first -rN segment ("-house" in x-r1-house), "" when nothing does."""
    job_id = original_id(job_id)
    m = _FIX.search(job_id)
    return job_id[m.end():] if m else ""


def first_attempts(job_id: str) -> list:
    """The ids that count as the first attempt of the -rN id job_id: the id without its -rN segment (tail kept) and,
    when there is a tail, the bare base."""
    base, _ = fix_lineage(job_id)
    first = first_attempt_id(job_id)
    return [first] if first == base else [first, base]


def earlier_attempt(job_id: str, ids) -> str:
    """The id among `ids` that makes the -rN id `job_id` a fix, or None (job_id carries no -rN, or none is there):
    - one of its first attempts (first_attempts: x-house or x for x-r1-house), or one session x-K of such a first
      attempt split into sessions, counted only when its sessions x-1 and x-2 are both there (a split always leaves
      both), so an unrelated stills-film-01 is no session of stills-film;
    - the same base at -r(N-1), with the same tail or none (x-r1-house or x-r1 for x-r2-house, never x-r1-judge)."""
    lineage = fix_lineage(job_id)
    if lineage is None:
        return None
    base, n = lineage
    tail = _fix_tail(job_id)
    ids = [i for i in ids if i != job_id]
    have = set(ids)
    firsts = first_attempts(job_id)
    split = [re.compile(re.escape(f) + r"-[1-9]\d*") for f in firsts if f"{f}-1" in have and f"{f}-2" in have]
    for other in ids:
        if other in firsts or any(p.fullmatch(other) for p in split):
            return other
        if fix_lineage(other) == (base, n - 1) and _fix_tail(other) in (tail, ""):
            return other
    return None


def first_attempt_id(job_id: str) -> str:
    """job_id without its -rN segment: the id its first attempt carries."""
    return _FIX.sub("", original_id(job_id), count=1)


def next_fix_id(job_id: str) -> str:
    """The id of the next fix of job_id: base-r1 after a first attempt, base-r(N+1) after the -rN fix."""
    lineage = fix_lineage(job_id)
    if lineage is None:
        return f"{job_id}-r1"
    m = _FIX.search(job_id)
    return f"{job_id[:m.start()]}-r{lineage[1] + 1}{job_id[m.end():]}"


# Film-level fix lineage (episodic films plan Task 3, owner answer 3 of 30 Nov 2026, "Yes, within reserve"): a film's
# one stills job is <slug>-stills-fNN and its one film_clips job <slug>-film-clips-fNN; fix round N of either is that id
# plus -rN (chunks -cIofN and sessions -K follow). Only these ids are named by orchestrate, only up to FIX_ROUNDS, and
# only inside the reserve the owner recorded with the film's figure.
FIX_ROUNDS = {"stills": 2, "film_clips": 1}


def film_job_id(slug: str, kind: str, film: int) -> str:
    """The id of film `film`'s one job of `kind` (stills or film_clips): <slug>-stills-f01, <slug>-film-clips-f01."""
    return f"{slug}-{kind.replace('_', '-')}-f{int(film):02d}"


def film_job_ids(slug: str, film: int) -> frozenset:
    return frozenset(film_job_id(slug, k, film) for k in FIX_ROUNDS)


def reserve_used(ledger, title: str, film_ids=None, record_forecasts=None) -> dict:
    """{"cu", "usd", "modal_usd"}: what the fix jobs of a film (every job whose id has the -rN lineage of one of
    `film_ids`: the fix itself, its chunks -cIofN, its sessions -K and its resumes; None = every fix lineage of
    `title`) have used of the film's reserve. Fail closed, from the ledger first:
    - cu: a Colab job counts its units (the forecast while it is open, never below the forecast it was reserved with,
      what was settled after); a job that ran on Modal counts the larger of its units and its reserved_units (the CU
      forecast it was built with), so a Modal job
      is never cheaper in CU than the figure priced it; a Modal row with no reservation entry counts at USD_PER_CU.
    - modal_usd: every Modal row of those jobs (a pending row at its worst case, a finished one at what it cost) and
      an older HTTPS-route entry's estimate.
    - usd: modal_usd plus the Colab CU at USD_PER_CU (information; the guard compares cu and modal_usd).
    `record_forecasts` {job_id: forecast_units} of the record's own job rows: a fix job the record built that has no
    entry on the ledger (a hand-edited ledger) counts at its recorded forecast. An entry of another title whose id is
    in the lineage counts too. Never negative."""
    ids = None if film_ids is None else frozenset(film_ids)

    def mine(job_id, entry_title=None) -> bool:
        lineage = fix_lineage(str(job_id))
        if lineage is None:
            return False
        return (lineage[0] in ids) if ids is not None else entry_title == title

    cu = colab_cu = modal_usd = 0.0
    on_ledger = set()
    for e in ledger._load():
        if not (mine(e["job_id"], e.get("title")) or mine(e.get("resume_of") or "", e.get("title"))):
            continue
        on_ledger.add(original_id(e["job_id"]))
        units = float(e["units"])
        recorded = float((record_forecasts or {}).get(e["job_id"]) or 0.0)
        if e.get("runner") == "modal":
            units = max(units, float(e.get("reserved_units") or 0.0), float(e.get("forecast_units") or 0.0))
        elif e.get("state") != "settled":   # open: never below what was reserved or what the record built it for
            units = max(units, float(e.get("forecast_units") or 0.0), recorded)
            colab_cu += units
        else:
            colab_cu += units
        cu += units
        if e.get("modal"):
            modal_usd += ledger._modal_usd(e)
    for r in ledger.modal_rows():
        if not mine(r["job_id"], title):
            continue
        modal_usd += float(r["usd"])
        if original_id(r["job_id"]) not in on_ledger:   # a row with no reservation: its dollars as CU
            cu += float(r["usd"]) / USD_PER_CU
    for jid, forecast in (record_forecasts or {}).items():
        if mine(jid, title) and original_id(jid) not in on_ledger:
            cu += float(forecast)
            colab_cu += float(forecast)
    return {"cu": round(max(cu, 0.0), 6), "usd": round(modal_usd + colab_cu * USD_PER_CU, 6),
            "modal_usd": round(max(modal_usd, 0.0), 6)}


def _kind(job_id: str, title: str) -> str:
    """The job kind a ledger id starts with (stills-, clips-, motion-, narration-, music-, ...), after the
    title slug when the id begins with it."""
    parts = job_id.split("-")
    return parts[1] if parts[0] == title and len(parts) > 1 else parts[0]


def cost_summary(entries: list, title: str) -> dict:
    """What `title` actually spent, from SETTLED reservations only (a reserved entry is not a cost yet and a
    forecast is never summed as one). Per job kind: jobs, settled_cu, forecast_cu (the reserved units of those
    jobs that recorded one: reserve keeps `forecast_units`, settle leaves it; an older entry has none and is
    counted in `no_forecast`), overrun_cu (settled above forecast, summed), fixes (-rN jobs with an earlier job of
    their base before them in the ledger: see earlier_attempt), legacy_first and legacy_first_ids (historical -rN
    jobs whose base never existed before them: first attempts, not fixes), zero_cost (settled at 0: never ran, or
    retired). A resume reservation (`resume_of`) is not a job: it is counted in
    `resumes` and belongs to the chain of the job it resumes. Forecast and overrun are taken per chain (the job and
    its resumes), because settle books the job's entry at most what it reserved and the excess on the last resume:
    the chain's forecast is the sum of its entries' forecasts and its overrun is the chain's settled total above
    that, floored at 0. A chain any of whose entries has no recorded forecast counts in `no_forecast` and adds to
    neither figure. Per scene (the fNNsNNN in the id): settled_cu.
    Both cost styles are read: Colab CU in `units`, and Modal dollars as `settled_usd` (the workflow route's settled
    `usd` with 0 or Colab-only units, the HTTPS route's modal.usd_estimate). An archived record
    (<id>~archived-<line>, see ARCHIVED_SEP) is settled spend and counts in its kind's totals and in `archived`;
    it is never counted as a fix or a legacy first attempt.
    Naming convention (owner, 29 Nov 2026): a first attempt carries no -rN; -r1 is the first fix, -r2 the second.
    A -rN job counts as a fix when an earlier entry of the title (any state) is its base or the same base at
    -r(N-1); a historical -rN id with none (stills-f01s014-scene-r1) is a legacy first attempt, never a fix."""
    kinds, scenes, chains = {}, {}, {}
    open_n, seen = 0, []
    for e in entries:
        if e.get("title") != title:
            continue
        before, seen = seen, seen + [e["job_id"]]
        if e["state"] != "settled":
            open_n += 1
            continue
        jid = e["job_id"]
        root = e.get("resume_of") or jid
        k = kinds.setdefault(_kind(root, title),
                             {"jobs": 0, "settled_cu": 0.0, "forecast_cu": 0.0, "overrun_cu": 0.0,
                              "fixes": 0, "legacy_first": 0, "legacy_first_ids": [], "zero_cost": 0,
                              "resumes": 0, "no_forecast": 0, "settled_usd": 0.0, "archived": 0})
        units = float(e["units"])
        k["settled_cu"] += units
        k["settled_usd"] += float(e.get("usd") or 0.0) + float((e.get("modal") or {}).get("usd_estimate") or 0.0)
        chain = chains.setdefault(root, {"kind": k, "settled": 0.0, "forecast": 0.0, "known": True, "job": False})
        chain["settled"] += units
        if e.get("forecast_units") is None:
            chain["known"] = False
        else:
            chain["forecast"] += float(e["forecast_units"])
        if e.get("resume_of"):
            k["resumes"] += 1
        else:
            chain["job"] = True
            k["jobs"] += 1
            if archived(jid):
                k["archived"] += 1
            elif fix_lineage(jid) is not None:
                if earlier_attempt(jid, before):
                    k["fixes"] += 1
                else:
                    k["legacy_first"] += 1
                    k["legacy_first_ids"].append(jid)
            k["zero_cost"] += units == 0
        m = _SCENE.search(jid)
        if m:
            scenes[m.group()] = scenes.get(m.group(), 0.0) + units
    for c in chains.values():   # the job and its resumes together: settle may book the excess on a resume
        k = c["kind"]
        if not c["known"]:
            k["no_forecast"] += c["job"]
            continue
        k["forecast_cu"] += c["forecast"]
        k["overrun_cu"] += max(0.0, c["settled"] - c["forecast"])
    for k in kinds.values():
        for f in ("settled_cu", "forecast_cu", "overrun_cu", "settled_usd"):
            k[f] = round(k[f], 4)
        k["legacy_first_ids"].sort()
    return {"title": title, "kinds": dict(sorted(kinds.items())), "open_reservations": open_n,
            "settled_total_cu": round(sum(k["settled_cu"] for k in kinds.values()), 4),
            "settled_total_usd": round(sum(k["settled_usd"] for k in kinds.values()), 4),
            "scenes": [{"scene": s, "settled_cu": round(v, 4)} for s, v in sorted(scenes.items())]}
