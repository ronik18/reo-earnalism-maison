"""Compute-unit forecast and the standing Colab Pro allowance ledger.

Allowance: 60 units per title over the title's whole life (all months) unless the
owner raised it in title-caps.json (pinned in the record, else next to the ledger or in the
nearest folder above it), and 100 units per calendar
month across titles. Reservations count as spent until
settled with the actual units.
The ledger assumes one writer process at a time.
"""
import contextlib
import fcntl
import json
import math
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

TITLE_CAP = 60.0
MONTH_CAP = 100.0
# Modal (owner approval 29 Nov 2026, docs/PENDING_VALIDATIONS.md): up to US$100 per calendar month; the cap in force
# is `modal_month_cap_usd` of rates.json (US$42.50, Modal's Starter plan limit), also set as Modal's own workspace
# spending limit, and never above the approved US$100. A ledger entry of a job submitted to Modal carries "modal": {month, usd_forecast, ...};
# settling it adds "usd_estimate" (container clock + start overhead + margin, never Modal's bill) beside the CU
# "units". The owner's real monthly bill, recorded with `modal-reconcile`, lives in <ledger>.modal-bills.json; the cap
# uses whichever is higher, the bill or the sum of the estimates.
# Controller ruling, 29 Nov 2026: a Modal job's entry carries "route": "modal"; it counts against the title's
# lifetime CU cap and cost-report, never against the 100 CU Colab month cap.
MODAL_APPROVED_CEILING_USD = 100.0   # what the owner approved; the configured cap may only be lower
ROUTE_MODAL = "modal"
_HELD = {}   # ledger lock depth per lock path in this process (Ledger.locked is re-entrant)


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
    approved US$100. Never defaulted: a missing or invalid value refuses."""
    v = rates.get("modal_month_cap_usd") if isinstance(rates, dict) else None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) \
            or v <= 0 or v > MODAL_APPROVED_CEILING_USD:
        raise ValueError("rates.json has no valid modal_month_cap_usd (the owner's Modal month cap in US$, above 0 and "
                         "at most the approved US$100; Modal's Starter plan allows US$42.50); nothing is submitted "
                         "to Modal without it")
    return float(v)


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


class Ledger:
    def __init__(self, path: Path, caps=None):
        self.path = Path(path)
        self.caps = caps   # a title-caps.json pinned in the record (G11), else caps_path finds it

    def _load(self) -> list:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, entries: list) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".ledger-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(entries, f, indent=2)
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
        take it (released when the process ends; re-entrant within one process)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = str(self.path.resolve()) + ".lock"
        if _HELD.get(lock):
            _HELD[lock] += 1
            try:
                yield
            finally:
                _HELD[lock] -= 1
            return
        with open(lock, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            _HELD[lock] = 1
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
                root=None, resume_of=None, route=None) -> None:
        """Reserve `units` for job_id within the title (lifetime) and month caps. `resume_of` links a resumed
        session's reservation to its job: settling that job settles the link too (see settle). route "modal": the
        job runs on Modal, so the Colab month cap does not apply to it (the title cap does)."""
        _check_units(units)
        with self.locked():
            self._reserve(title, month, units, job_id, edition_id, root, resume_of, route)

    def _reserve(self, title, month, units, job_id, edition_id, root, resume_of, route) -> None:
        entries = self._load()
        if any(e["job_id"] == job_id for e in entries):
            raise ValueError(f"duplicate job_id: {job_id!r}")
        if edition_id is not None and root is not None:
            others = {e.get("root") for e in entries
                      if e.get("edition_id") == edition_id and e.get("root") not in (None, root)}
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

    def _modal_month(self, entries, month) -> float:
        """bill + estimates of jobs settled after the bill + forecasts of every job still open (X1); with no bill,
        every settled estimate + every open forecast. Each entry counts once: open at its forecast, settled at its
        estimate."""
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
        return total

    def modal_spent(self, month: str) -> float:
        """Modal dollars recorded for `month`: the latest bill recorded by modal-reconcile, plus the usd_estimate of
        every Modal job settled after its recorded_at, plus the usd_forecast of every Modal job still open; with no
        bill, every settled estimate plus every open forecast. An unreadable bills file raises."""
        return self._modal_month(self._load(), month)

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

    def settle(self, job_id: str, actual_units: float, modal: dict = None) -> None:
        """Settle a reservation at the actual units. Its open resume reservations (resume_of = job_id) settle with
        it, so the job's actual units (all its sessions) count once. N2: the actual units are booked session by
        session in reservation order, each session's entry (and so its month) taking up to what it reserved and the
        last one any excess, so a resume reserved in a later month is not booked to the job's first month.
        Refused (BudgetExceeded, nothing saved) when the actual units are more than was reserved and would take the
        title past its lifetime cap or a month past its cap: the owner holds the job, never a silent overrun (final
        review I5)."""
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


def fix_lineage(job_id: str):
    """(base, N) for an id carrying -rN (its first -rN segment), else None (a first attempt's id)."""
    m = _FIX.search(job_id)
    return (job_id[:m.start()], int(m.group(1))) if m else None


def _fix_tail(job_id: str) -> str:
    """What follows the first -rN segment ("-house" in x-r1-house), "" when nothing does."""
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
    return _FIX.sub("", job_id, count=1)


def next_fix_id(job_id: str) -> str:
    """The id of the next fix of job_id: base-r1 after a first attempt, base-r(N+1) after the -rN fix."""
    lineage = fix_lineage(job_id)
    if lineage is None:
        return f"{job_id}-r1"
    m = _FIX.search(job_id)
    return f"{job_id[:m.start()]}-r{lineage[1] + 1}{job_id[m.end():]}"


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
                              "resumes": 0, "no_forecast": 0})
        units = float(e["units"])
        k["settled_cu"] += units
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
            if fix_lineage(jid) is not None:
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
        for f in ("settled_cu", "forecast_cu", "overrun_cu"):
            k[f] = round(k[f], 4)
        k["legacy_first_ids"].sort()
    return {"title": title, "kinds": dict(sorted(kinds.items())), "open_reservations": open_n,
            "settled_total_cu": round(sum(k["settled_cu"] for k in kinds.values()), 4),
            "scenes": [{"scene": s, "settled_cu": round(v, 4)} for s, v in sorted(scenes.items())]}
