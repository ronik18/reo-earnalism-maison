"""Hosted-provider spend ledger (Gemini, Runway, Runpod): reserve the worst case before a billable call, settle or
release after it. Contacts no provider, reads no credential and never stores one.

Limits are data, in references/provider-spend-policy.json (owner, 16 Dec 2026): Gemini soft US$8 and hard US$10 per
month, Runway US$50 in total (5,000 credits at US$0.01, AD-15), Runpod US$15 in total, US$75 across the three. A
provider, model, modality, tool or limit the policy does not name is refused; so is a price without a `price_read`
(source, date, reader) or one not read first-hand (AD-13).

Rules:
- reserve takes an OS file lock round read-check-append. The check counts every reservation still open, every
  settled cost, every unreconciled or unknown attempt at its worst case and the provider's recorded billing baseline
  (spend outside this ledger, `month` rows). A month-limited provider needs a baseline row for the reservation's month,
  a total-limited one at least one row (the highest counts).
- verdicts: ok, ok_soft_warning (past the soft threshold: reserved, with the action to take: route to the policy's
  cheaper qualified model or reduce scope, or hold), refused (with reasons; nothing written).
- an attempt is `<request_id>#<attempt>`, attempts are bounded by max_attempts and each reserves its own worst case.
  A retry needs the previous attempt closed: released (never sent) or failed with a known cost. An open attempt or
  one settled `unknown` (timeout, connection lost after send) stays counted at its worst case and blocks the retry.
- the same request id with the same inputs returns the first verdict and reserves once; with other inputs it refuses.
- settle records usage priced from the policy (`usage_usd`) and the provider's displayed bill (`billed_usd`) apart;
  the higher known figure counts; with neither, or outcome unknown, the reservation's worst case counts.
- usage has a known cost only when it is complete: input tokens (at least one) and an explicit output count (0 is
  a real value), and for Gemini a usageMetadata whose counts are non-negative integers that add up to its
  totalTokenCount. Missing, partial or inconsistent usage is never priced as zero: the worst case stays counted
  (`usage_incomplete`) and the attempt cannot be retried until its cost is known.
- money is decimal.Decimal, stored as strings rounded up to the micro-dollar; a JSON float anywhere in the ledger or
  the policy is corrupt.
- month: the UTC calendar month of the reservation. A reservation counts in the month it was reserved, wherever it
  is settled. Google bills in Pacific time and a local-currency cap may differ; neither moves a row.
- the ledger is append-only JSON lines (settle and release are new rows) beside an anchor file; a ledger that is
  missing while its anchor exists, or unreadable, refuses everything.
- a row that looks like it holds an API key or bearer token is refused before it is written.
- readiness is separate from money: gemini needs a receipt of an authenticated models.list and a text smoke test,
  runway and runpod a balance-read receipt, each with date, HTTP status and model or balance. None is shipped.
This ledger is not a project-wide guarantee: other clients or keys can spend outside it (LIMITATION).
"""
import contextlib
import fcntl
import json
import os
import re
from datetime import datetime, timezone
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from pathlib import Path

SCHEMA = "eav.provider-spend/1"
_HERE = Path(__file__).resolve()
REPO = next((p for p in _HERE.parents if (p / "AGENTS.md").is_file()), _HERE.parents[4])
DEFAULT_LEDGER = REPO / "docs" / "media-studio" / "spend" / "provider-ledger.jsonl"
DEFAULT_POLICY = _HERE.parents[2] / "references" / "provider-spend-policy.json"
USD_Q = Decimal("0.000001")
MTOK = Decimal(1_000_000)
OUTCOMES = ("ok", "failed", "unknown")
LIMITATION = ("This ledger is not a project-wide guarantee: other clients, keys or consoles can spend on the same "
              "provider accounts outside it; only the provider's own billing sees all spend.")
GATES = {"gemini": (("models.list", "text_smoke"), "model", "authentication and smoke tests not recorded"),
         "runway": (("balance_read",), "balance", "balance read not recorded"),
         "runpod": (("balance_read",), "balance", "balance read not recorded")}
SECRET_PATTERNS = [re.compile(p) for p in (
    r"AIza[0-9A-Za-z_\-]{30,}",                       # Google API key
    r"(?i)\bbearer\s+[A-Za-z0-9._~+/\-]{8,}",         # bearer token
    r"\bya29\.[0-9A-Za-z_\-]{20,}",                   # Google OAuth access token
    r"\bsk-[A-Za-z0-9_\-]{16,}",
    r"\brpa_[A-Za-z0-9]{16,}",                        # Runpod
    r"\bkey_[0-9a-fA-F]{32,}",                        # Runway
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(?i)\"[^\"]*(api[_-]?key|secret|password|access[_-]?token|authorization)[^\"]*\"\s*:")]
_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:\-]{1,128}$")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class Refusal(Exception):
    pass


def _no_float(s):
    raise ValueError(f"a JSON float ({s}) where an amount must be a decimal string")


def _loads(text: str):
    return json.loads(text, parse_float=_no_float, parse_constant=_no_float)


def _amount(v, what) -> Decimal:
    """A finite US$ (or unit) amount of at least 0 from a decimal string or an int; a float, bool or NaN refuses."""
    try:
        if isinstance(v, bool) or not isinstance(v, (str, int)):
            raise InvalidOperation
        d = Decimal(v)
        if not d.is_finite() or d < 0:
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        raise Refusal(f"{what}: {str(v)[:40]!r} is not a finite amount of at least 0") from None
    return d


def _count(v, what) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise Refusal(f"{what}: {str(v)[:40]!r} is not a finite amount of at least 0 (a whole number)")
    return v


def _usd(d: Decimal) -> str:
    return str(d.quantize(USD_Q, rounding=ROUND_CEILING))


def has_secret(obj) -> bool:
    """True when the JSON text of `obj` looks like it holds an API key, bearer token or a field named for one."""
    text = obj if isinstance(obj, str) else json.dumps(obj, default=str)
    return any(p.search(text) for p in SECRET_PATTERNS)


def _utc(now=None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return now.astimezone(timezone.utc) if now.tzinfo else now.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- policy
def load_policy(path=None) -> dict:
    """The owner's policy file; a float anywhere in it refuses (amounts are decimal strings)."""
    p = Path(path or DEFAULT_POLICY)
    policy = _loads(p.read_text(encoding="utf-8"))
    if not isinstance(policy, dict) or policy.get("schema") != "eav.provider-spend-policy/1":
        raise ValueError(f"{p}: not an eav.provider-spend-policy/1 file")
    return policy


def _provider_policy(policy, provider) -> dict:
    pp = ((policy or {}).get("providers") or {}).get(provider)
    if not isinstance(pp, dict):
        raise Refusal(f"{provider}: no policy entry; a provider without one is refused")
    if pp.get("limit") not in ("month", "total"):
        raise Refusal(f"{provider}: the policy names no limit period (month or total)")
    if "hard_usd" not in pp:
        raise Refusal(f"{provider}: the policy has no hard_usd; a provider without a limit is refused")
    hard = _amount(pp["hard_usd"], f"{provider} hard_usd")
    if pp.get("soft_usd") is not None and _amount(pp["soft_usd"], f"{provider} soft_usd") > hard:
        raise Refusal(f"{provider}: soft_usd is above hard_usd")
    if pp.get("release_reserve_usd") is not None and _amount(pp["release_reserve_usd"],
                                                             f"{provider} release_reserve_usd") > hard:
        raise Refusal(f"{provider}: release_reserve_usd is above hard_usd")
    if isinstance(pp.get("max_attempts"), bool) or not isinstance(pp.get("max_attempts"), int) \
            or pp["max_attempts"] < 1:
        raise Refusal(f"{provider}: the policy has no max_attempts (at least 1)")
    if pp.get("pricing") not in ("tokens", "units"):
        raise Refusal(f"{provider}: unknown price: the policy names no pricing (tokens or units)")
    pilot = (policy or {}).get("pilot") or {}
    if provider not in (pilot.get("providers") or []) or "hard_usd" not in pilot:
        raise Refusal(f"{provider}: not inside the policy's pilot envelope (pilot.providers and pilot.hard_usd)")
    return pp


def _price_read_ok(pr, what, now=None):
    if not isinstance(pr, dict) or not all(isinstance(pr.get(k), str) and pr[k].strip()
                                           for k in ("source_url", "date", "read_by")):
        raise Refusal(f"{what}: unknown price: no price_read (source_url, date, read_by); an unread price commits "
                      "no spend (AD-13)")
    if pr.get("first_hand") is not True:
        raise Refusal(f"{what}: price not read first-hand (AD-13); re-read it from the provider's page and set "
                      "price_read.first_hand before any spend")
    until = pr.get("valid_through")
    if until is not None:      # the last UTC day the read price holds (a promotional rate, a dated price change)
        try:
            if not isinstance(until, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", until):
                raise ValueError(until)
            last = datetime.strptime(until, "%Y-%m-%d").date()
        except ValueError:
            raise Refusal(f"{what}: unreadable price_read.valid_through {str(until)[:20]!r} (YYYY-MM-DD); a price "
                          "whose last valid day cannot be read commits no spend") from None
        if now is not None and _utc(now).date() > last:
            raise Refusal(f"{what}: the price read expired after {until} UTC (price_read.valid_through); re-read the "
                          "provider's page and record the new rates before any spend")


def worst_case(policy, provider, model, request, now=None) -> Decimal:
    """The most one billable operation can cost, rounded up to the micro-dollar; Refusal when it cannot be priced.
    `now` (a reservation or a plan gives it) also refuses a price read past its `valid_through` day; pricing the usage
    of a request that was already reserved gives no `now`, so an old reservation still settles after the day passes.
    tokens: {"input_tokens": {modality: n}, "max_output_tokens": n (thinking included), "grounding_requests": n,
    "cached_tokens": n}; units: {"units": decimal string or int} (Runway credits, Runpod US$)."""
    pp = _provider_policy(policy, provider)
    if not isinstance(request, dict):
        raise Refusal(f"{provider}: the request must be an object")
    if pp["pricing"] == "units":
        if model not in (pp.get("models") or []):
            raise Refusal(f"{provider}: unsupported model {str(model)[:60]!r} (not in the policy)")
        _price_read_ok(pp.get("price_read"), provider, now)
        extra = sorted(set(request) - {"units"})
        if extra:
            raise Refusal(f"{provider}: unknown price for request field(s) {', '.join(extra)}")
        total = _amount(request.get("units"), f"{provider} units") * _amount(pp.get("usd_per_unit"), "usd_per_unit")
        return total.quantize(USD_Q, rounding=ROUND_CEILING)
    m = (pp.get("models") or {}).get(model)
    if not isinstance(m, dict):
        raise Refusal(f"{provider}: unsupported model {str(model)[:60]!r} (not in the policy)")
    _price_read_ok(m.get("price_read"), f"{provider} {model}", now)
    extra = sorted(set(request) - {"input_tokens", "max_output_tokens", "grounding_requests", "cached_tokens"})
    if extra:
        raise Refusal(f"{provider} {model}: unknown price for request field(s) {', '.join(extra)}")
    inputs = request.get("input_tokens")
    if not isinstance(inputs, dict):
        raise Refusal(f"{provider} {model}: input_tokens must map each modality to a token count")
    total = Decimal(0)
    for modality, n in inputs.items():
        n = _count(n, f"input_tokens.{modality}")
        rate = (m.get("input_usd_per_mtok") or {}).get(modality)
        if rate is None:
            raise Refusal(f"{provider} {model}: unknown price: no {modality} input rate in the policy")
        total += n * _amount(rate, "input rate") / MTOK
    out = _count(request.get("max_output_tokens"), "max_output_tokens")
    cap = m.get("max_output_tokens")
    if not isinstance(cap, int) or out > cap:
        raise Refusal(f"{provider} {model}: max_output_tokens {out} is above the policy's output cap {cap}")
    total += out * _amount(m.get("output_usd_per_mtok"), "output rate") / MTOK
    if _count(request.get("cached_tokens", 0), "cached_tokens"):
        raise Refusal(f"{provider} {model}: unknown price: context caching and cache storage have no rate in the policy")
    grounded = _count(request.get("grounding_requests", 0), "grounding_requests")
    if grounded:
        tool = (pp.get("tools") or {}).get("search_grounding")
        if not isinstance(tool, dict):
            raise Refusal(f"{provider}: unknown price: search grounding has no rate in the policy")
        _price_read_ok(tool.get("price_read"), f"{provider} search_grounding", now)
        total += grounded * _amount(tool.get("usd_per_request"), "grounding rate")   # no free allowance assumed
    return total.quantize(USD_Q, rounding=ROUND_CEILING)


def _token_count(v):
    """A reported token count as a non-negative int, or None when it is not one (bool, float, string, negative)."""
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None


def gemini_usage(meta: dict, grounding_requests=0) -> dict:
    """Gemini `usageMetadata` as a usage object: prompt tokens by modality (any not broken down, tool-use prompt
    tokens included, are `unattributed` and priced at the model's highest input rate), output = candidates +
    thoughts, cachedContentTokenCount as cached_tokens (no rate: cost unknown).
    Fail closed: the object carries `incomplete` (a reason) and so has no known cost unless the metadata gives a
    positive promptTokenCount and a totalTokenCount that equals prompt + candidates + thoughts + tool-use prompt
    tokens, every count a non-negative integer. An absent candidatesTokenCount with a total that adds up is a
    genuinely reported zero (a blocked answer), not a gap."""
    why, m = None, meta if isinstance(meta, dict) else {}
    if not isinstance(meta, dict) or not meta:
        why = "no usage metadata"
    fields = ("promptTokenCount", "candidatesTokenCount", "thoughtsTokenCount", "toolUsePromptTokenCount",
              "cachedContentTokenCount", "totalTokenCount")
    n = {k: _token_count(m[k]) if k in m and m[k] is not None else 0 for k in fields}
    bad = [k for k in fields if n[k] is None]
    if bad and not why:
        why = f"{', '.join(bad)} is not a non-negative integer"
    n = {k: v or 0 for k, v in n.items()}
    inputs = {}
    details = m.get("promptTokensDetails") or []
    for d in details if isinstance(details, list) else [None]:
        c = _token_count(d.get("tokenCount", 0)) if isinstance(d, dict) else None
        if c is None:
            why = why or "promptTokensDetails holds an entry that is not a modality with a non-negative integer count"
            continue
        mod = str(d.get("modality", "")).lower() or "unattributed"
        inputs[mod] = inputs.get(mod, 0) + c
    if not why:
        if m.get("promptTokenCount") is None or n["promptTokenCount"] <= 0:
            why = "promptTokenCount is missing or zero"
        elif m.get("totalTokenCount") is None:
            why = "totalTokenCount is missing"
        elif sum(inputs.values()) > n["promptTokenCount"]:
            why = "promptTokensDetails add up to more than promptTokenCount"
        elif n["promptTokenCount"] + n["candidatesTokenCount"] + n["thoughtsTokenCount"] \
                + n["toolUsePromptTokenCount"] != n["totalTokenCount"]:
            why = "the counts do not add up to totalTokenCount"
    rest = n["promptTokenCount"] - sum(inputs.values()) + n["toolUsePromptTokenCount"]
    if rest > 0:
        inputs["unattributed"] = inputs.get("unattributed", 0) + rest
    usage = {"input_tokens": inputs, "output_tokens": n["candidatesTokenCount"] + n["thoughtsTokenCount"],
             "grounding_requests": int(grounding_requests or 0), "cached_tokens": n["cachedContentTokenCount"]}
    if why:
        usage["incomplete"] = why
    return usage


def usage_cost(policy, provider, model, usage):
    """Reported usage priced from the policy's rate table (Decimal), or None when the cost is not known: a part has
    no rate, or the usage is incomplete. Token-priced usage is complete only with `input_tokens` (a mapping with
    at least one token: a request that was sent has input) and an explicit `output_tokens` (0 is a real value);
    an absent side is never priced as zero, and a usage object marked `incomplete` has no known cost."""
    try:
        pp = _provider_policy(policy, provider)
        if usage.get("incomplete"):
            return None
        if pp["pricing"] == "units":
            return worst_case(policy, provider, model, {"units": usage.get("units")})
        m = pp["models"][model]
        rates = {k: _amount(v, "rate") for k, v in (m.get("input_usd_per_mtok") or {}).items()}
        inputs = usage.get("input_tokens")
        if not isinstance(inputs, dict) or not inputs or "output_tokens" not in usage:
            return None
        total, tokens_in = Decimal(0), 0
        for mod, n in inputs.items():
            rate = max(rates.values()) if mod == "unattributed" and rates else rates.get(mod)
            if rate is None:
                return None
            tokens_in += _count(n, mod)
            total += _count(n, mod) * rate / MTOK
        if tokens_in <= 0:
            return None
        total += _count(usage["output_tokens"], "output") * _amount(m["output_usd_per_mtok"], "rate") / MTOK
        if _count(usage.get("cached_tokens", 0), "cached"):
            return None
        grounded = _count(usage.get("grounding_requests", 0), "grounding")
        if grounded:
            total += grounded * _amount(pp["tools"]["search_grounding"]["usd_per_request"], "rate")
        return total.quantize(USD_Q, rounding=ROUND_CEILING)
    except (Refusal, KeyError, TypeError, AttributeError, ValueError):
        return None


# ---------------------------------------------------------------- readiness
def ready(provider, evidence_path, checks=None):
    """(True, "") only when the receipt records every check the provider's gate needs (or `checks`, a smoke block's
    requires_checks), each with ok true, HTTP 200, a date and its model (gemini) or balance (runway, runpod); else
    (False, the gate's reason)."""
    gate = GATES.get(provider)
    if not gate:
        return False, f"{provider}: no readiness gate is defined"
    full, field, reason = gate
    if checks is not None:
        if not isinstance(checks, list) or not checks or not set(checks) <= set(full):
            return False, f"{provider}: the smoke block's requires_checks must name checks of the readiness gate"
        reason = f"smoke readiness not recorded: {', '.join(checks)}"
    checks = full if checks is None else checks
    try:
        text = Path(evidence_path).read_text(encoding="utf-8")
        doc = json.loads(text)
        if has_secret(text) or not isinstance(doc, dict) or doc.get("provider") != provider:
            return False, reason
        found = {c.get("check"): c for c in doc.get("checks") or [] if isinstance(c, dict)}
        for name in checks:
            c = found.get(name) or {}
            datetime.fromisoformat(str(c.get("date")).replace("Z", "+00:00"))
            if c.get("ok") is not True or c.get("http_status") != 200 or isinstance(c.get("http_status"), bool) \
                    or not str(c.get(field) or "").strip():
                return False, reason
    except (OSError, ValueError, TypeError):
        return False, reason
    return True, ""


def gemini_ready(evidence_path) -> bool:
    """False unless the receipt records an authenticated models.list and a text smoke test (date, HTTP 200, model)."""
    return ready("gemini", evidence_path)[0]


runway_ready = lambda evidence_path: ready("runway", evidence_path)[0]   # noqa: E731  (balance-read receipt)
runpod_ready = lambda evidence_path: ready("runpod", evidence_path)[0]   # noqa: E731  (balance-read receipt)


# ---------------------------------------------------------------- ledger
def _anchor(ledger: Path) -> Path:
    return ledger.with_name(ledger.name + ".anchor")


@contextlib.contextmanager
def _locked(ledger: Path):
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(str(ledger) + ".lock", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _read(ledger: Path):
    """(states {key: {reserve, settles, released}}, baselines {(provider, month): Decimal}); Refusal on a missing
    ledger whose anchor exists, or on any unreadable row."""
    if not ledger.exists():
        if _anchor(ledger).exists():
            raise Refusal(f"ledger missing: {ledger.name} was created (its anchor exists) but is gone; restore it")
        return {}, {}
    if not _anchor(ledger).exists():
        raise Refusal(f"ledger corrupt: {ledger.name} has no anchor file")
    states, baselines = {}, {}
    for n, line in enumerate(ledger.read_text(encoding="utf-8").splitlines(), 1):
        try:
            row = _loads(line)
            if not isinstance(row, dict) or row.get("schema") != SCHEMA:
                raise ValueError("not a provider-spend row")
            kind, key = row.get("row"), row.get("key")
            if kind == "month":
                k = (row["provider"], row["month"])
                baselines[k] = max(baselines.get(k, Decimal(0)), _amount(row["baseline_usd"], "baseline"))
            elif kind == "reserve":
                if key in states:
                    raise ValueError(f"key {key} reserved twice")
                _amount(row["worst_case_usd"], "worst case")
                states[key] = {"reserve": row, "settles": [], "released": None}
            elif kind in ("settle", "release") and key in states:
                if kind == "settle":
                    _amount(row["counted_usd"], "counted")
                    states[key]["settles"].append(row)
                else:
                    states[key]["released"] = row
            else:
                raise ValueError(f"unknown row {kind!r} or key not reserved")
        except (ValueError, KeyError, TypeError, Refusal) as e:
            raise Refusal(f"ledger corrupt at line {n}: {str(e)[:120]}") from None
    return states, baselines


def _append(ledger: Path, row: dict):
    if has_secret(row):
        raise Refusal("a field looks like a secret (API key or bearer token); nothing is recorded")
    if not _anchor(ledger).exists():
        _anchor(ledger).write_text(json.dumps({"schema": SCHEMA, "ledger": ledger.name,
                                               "created_at": _utc().isoformat()}) + "\n", encoding="utf-8")
    fd = os.open(ledger, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, (json.dumps(row, sort_keys=True) + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def _counted(st) -> Decimal:
    if st["released"]:
        return Decimal(0)
    if not st["settles"]:
        return Decimal(st["reserve"]["worst_case_usd"])
    return Decimal(st["settles"][-1]["counted_usd"])


def _closed_known(st) -> bool:
    """Settled with an outcome other than unknown and at least one known cost."""
    last = st["settles"][-1] if st["settles"] else None
    return bool(last) and last["outcome"] != "unknown" and (last.get("usage_usd") is not None
                                                            or last.get("billed_usd") is not None)


def _reconciled(st) -> bool:
    last = st["settles"][-1] if st["settles"] else None
    return bool(last) and last["outcome"] != "unknown" and last.get("billed_usd") is not None


def _spent(policy, provider, states, baselines, month=None) -> Decimal:
    """Baseline plus counted rows: one month's for a month-limited provider (month given), else all of them."""
    if month is not None:
        rows = [s for s in states.values() if s["reserve"]["provider"] == provider and s["reserve"]["month"] == month]
        return baselines.get((provider, month), Decimal(0)) + sum((_counted(s) for s in rows), Decimal(0))
    rows = [s for s in states.values() if s["reserve"]["provider"] == provider]
    marks = [v for (p, _), v in baselines.items() if p == provider]
    base = sum(marks, Decimal(0)) if _provider_policy(policy, provider)["limit"] == "month" else max(marks, default=0)
    return Decimal(base) + sum((_counted(s) for s in rows), Decimal(0))


_INPUTS = ("provider", "project", "model", "model_version", "candidate_sha256", "source_sha256", "request", "purpose")
PURPOSES = ("work", "smoke", "release")


def reserve(ledger, policy, *, provider, project, request_id, attempt, model, model_version, candidate_sha256,
            source_sha256, request, readiness=None, now=None, purpose="work") -> dict:
    """Reserve one attempt's worst case, or refuse with reasons (nothing written). See the module rules.
    purpose "smoke" draws on the provider's `smoke` policy block (owner-authorised smoke tests): the receipt needs only
    its requires_checks, the model must be its model, one attempt, no grounding or caching, at most max_requests
    unreleased smoke reservations and their counted sum at most its hard_usd; every other check stays.
    purpose "release" marks a release-blocking review (a final master, or the check of a correction a release waits
    for): where the policy keeps `release_reserve_usd` of the hard maximum back, only this purpose may draw on it."""
    ledger, now = Path(ledger), _utc(now)
    key, month = f"{request_id}#{attempt}", now.strftime("%Y-%m")
    out = {"verdict": "refused", "reasons": [], "action": None, "worst_case_usd": None, "key": key, "month": month,
           "duplicate": False}
    given = dict(zip(_INPUTS, (provider, project, model, model_version, candidate_sha256, source_sha256, request,
                               purpose)))
    if has_secret(given) or has_secret(str(request_id)):
        out.update(key=None, reasons=["a field looks like a secret (API key or bearer token); nothing is recorded"])
        return out
    bad = [w for w, ok in (("request_id", isinstance(request_id, str) and _REQUEST_ID.match(request_id)),
                           ("attempt", isinstance(attempt, int) and not isinstance(attempt, bool) and attempt >= 1),
                           ("candidate_sha256", isinstance(candidate_sha256, str) and _SHA.match(candidate_sha256)),
                           ("source_sha256", isinstance(source_sha256, str) and _SHA.match(source_sha256)),
                           ("model_version", isinstance(model_version, str) and model_version.strip()),
                           ("purpose (work, smoke or release)", purpose in PURPOSES)) if not ok]
    if bad:
        out["reasons"] = [f"invalid {', '.join(bad)}"]
        return out
    with _locked(ledger):
        try:
            states, baselines = _read(ledger)
            pp = _provider_policy(policy, provider)
        except Refusal as e:
            out["reasons"] = [str(e)]
            return out
        if key in states:
            first = states[key]["reserve"]
            if any(first.get(k, "work" if k == "purpose" else None) != v for k, v in given.items()):
                out["reasons"] = [f"request id {key} was already used with different inputs"]
                return out
            out.update({k: first[k] for k in ("verdict", "reasons", "action", "worst_case_usd", "month")},
                       duplicate=True)
            return out
        reasons, worst = out["reasons"], None
        smoke = pp.get("smoke") if purpose == "smoke" else None
        if purpose == "smoke" and not isinstance(smoke, dict):
            out["reasons"] = [f"{provider}: no smoke block in the policy; smoke reservations are refused"]
            return out
        ok, why = ready(provider, readiness or ledger.parent / f"{provider}-readiness.json",
                        smoke.get("requires_checks") if smoke else None)
        if not ok:
            reasons.append(why)
        if smoke:
            if model != smoke.get("model"):
                reasons.append(f"{provider}: smoke tests use only {smoke.get('model')}, not {str(model)[:60]!r}")
            if attempt != 1 or attempt > smoke.get("max_attempts", 1):
                reasons.append("smoke tests are not retried: only attempt 1 is allowed")
            if isinstance(request, dict) and (request.get("grounding_requests", 0) != 0
                                              or request.get("cached_tokens", 0) != 0):
                reasons.append("smoke tests use no grounding, search, tools or caching "
                               "(grounding_requests and cached_tokens must be 0)")
        if pp.get("projects") is not None and project not in pp["projects"]:
            reasons.append(f"{provider}: project {str(project)[:40]!r} is not in the policy's projects")
        if attempt > pp["max_attempts"]:
            reasons.append(f"retries exhausted: attempt {attempt} is past max_attempts {pp['max_attempts']}")
        elif attempt > 1:
            prev = states.get(f"{request_id}#{attempt - 1}")
            if prev is None:
                reasons.append(f"attempt {attempt - 1} of {request_id} was never reserved")
            elif prev["settles"] and prev["settles"][-1]["outcome"] == "ok":
                reasons.append(f"attempt {attempt - 1} of {request_id} already succeeded; no retry")
            elif not prev["released"] and not _closed_known(prev):
                reasons.append(f"attempt {attempt - 1} of {request_id} is open or unreconciled (counted at its worst "
                               "case); settle it from the provider's record, or release it if it was never sent")
        try:
            worst = worst_case(policy, provider, model, request, now=now)
        except Refusal as e:
            reasons.append(str(e))
        has_base = (provider, month) in baselines if pp["limit"] == "month" else \
            any(p == provider for p, _ in baselines)
        if not has_base:
            reasons.append(f"{provider}: no billing baseline recorded for {month if pp['limit'] == 'month' else 'the pilot'}"
                           " (provider-spend month)")
        warning = False
        if worst is not None:
            out["worst_case_usd"] = _usd(worst)
            hard = _amount(pp["hard_usd"], "hard_usd")
            period = _spent(policy, provider, states, baselines, month if pp["limit"] == "month" else None)
            if period + worst > hard:
                reasons.append(f"{provider}: hard maximum US${hard} would be passed (counted US${period} + this "
                               f"US${worst})")
            elif purpose == "work" and pp.get("release_reserve_usd") is not None:
                kept = _amount(pp["release_reserve_usd"], "release_reserve_usd")
                if period + worst > hard - kept:
                    reasons.append(f"{provider}: US${kept} of the hard maximum is kept for release-blocking reviews "
                                   f"(purpose release); other work stops at US${hard - kept} (counted US${period} + "
                                   f"this US${worst})")
            pilot = policy["pilot"]
            try:
                used = sum((_spent(policy, p, states, baselines) for p in pilot["providers"]), Decimal(0))
                if used + worst > _amount(pilot["hard_usd"], "pilot hard_usd"):
                    reasons.append(f"pilot envelope US${pilot['hard_usd']} would be passed (counted US${used} + "
                                   f"this US${worst})")
            except Refusal as e:
                reasons.append(f"pilot envelope cannot be counted: {e}")
            if smoke:
                mine = [s for s in states.values() if s["reserve"]["provider"] == provider and not s["released"]
                        and s["reserve"].get("purpose", "work") == "smoke"]
                limit = smoke.get("max_requests")
                if not isinstance(limit, int) or isinstance(limit, bool) or len(mine) + 1 > limit:
                    reasons.append(f"{provider}: smoke request limit {limit} reached ({len(mine)} already reserved)")
                try:
                    cap = _amount(smoke.get("hard_usd"), "smoke hard_usd")
                    held = sum((_counted(s) for s in mine), Decimal(0))
                    if held + worst > cap:
                        reasons.append(f"{provider}: smoke allowance US${cap} would be passed (counted US${held} + "
                                       f"this US${worst})")
                except Refusal as e:
                    reasons.append(str(e))
            soft = pp.get("soft_usd")
            if not reasons and soft is not None and period + worst > _amount(soft, "soft_usd"):
                if pp.get("soft_action") == "hold":
                    reasons.append(f"{provider}: soft threshold US${soft} reached; the policy says hold")
                else:
                    warning = True
                    out["action"] = _soft_action(policy, provider, model, request, soft)
        if reasons:
            return out
        out["verdict"] = "ok_soft_warning" if warning else "ok"
        if warning:
            reasons.append(f"{provider}: past the soft threshold US${soft} this month")
        row = {"schema": SCHEMA, "row": "reserve", "key": key, "request_id": request_id, "attempt": attempt,
               "month": month, "worst_case_usd": out["worst_case_usd"], "verdict": out["verdict"],
               "reasons": list(reasons), "action": out["action"], "written_at": now.isoformat(), **given}
        try:
            _append(ledger, row)
        except Refusal as e:
            out.update(verdict="refused", reasons=[str(e)])
    return out


def _soft_action(policy, provider, model, request, soft) -> str:
    cheaper = ((_provider_policy(policy, provider).get("models") or {}).get(model) or {}).get("cheaper_qualified")
    if cheaper:
        try:
            return (f"route to the cheaper qualified model {cheaper} (worst case "
                    f"US${worst_case(policy, provider, cheaper, request)}) or reduce scope; required coverage is not "
                    "dropped: hold if neither keeps it")
        except Refusal as e:
            return f"the cheaper model {cheaper} is not available ({e}); reduce scope or hold"
    return "no cheaper qualified model is available: reduce scope or hold; required coverage is not dropped"


def settle(ledger, policy, key, *, outcome, usage=None, billed_usd=None, now=None) -> dict:
    """Record what an attempt cost: usage priced from the policy and the displayed bill, kept apart. An attempt can
    be settled again until its bill is recorded (reconciled)."""
    ledger, now = Path(ledger), _utc(now)
    out = {"ok": False, "reasons": [], "key": key, "counted_usd": None, "usage_usd": None, "billed_usd": None,
           "reconciled": False}
    if has_secret({"usage": usage, "billed": billed_usd}):
        out["reasons"] = ["a field looks like a secret (API key or bearer token); nothing is recorded"]
        return out
    if outcome not in OUTCOMES:
        out["reasons"] = [f"outcome must be one of {', '.join(OUTCOMES)}"]
        return out
    with _locked(ledger):
        try:
            states, _ = _read(ledger)
            st = states.get(key)
            if st is None:
                raise Refusal(f"{key} was never reserved")
            if st["released"]:
                raise Refusal(f"{key} was released; it cannot be settled")
            if _reconciled(st):
                raise Refusal(f"{key} is already settled and reconciled with the provider's bill")
            billed = None if billed_usd is None else _amount(billed_usd, "billed_usd")
        except Refusal as e:
            out["reasons"] = [str(e)]
            return out
        r = st["reserve"]
        used = None if usage is None else usage_cost(policy, r["provider"], r["model"], usage)
        known = [d for d in (used, billed) if d is not None]
        worst = Decimal(r["worst_case_usd"])
        counted = max([worst, *known]) if outcome == "unknown" or not known else max(known)
        out.update(ok=True, counted_usd=_usd(counted), usage_usd=None if used is None else _usd(used),
                   billed_usd=None if billed is None else _usd(billed),
                   reconciled=outcome != "unknown" and billed is not None,
                   usage_incomplete=usage is not None and used is None)
        if out["usage_incomplete"]:
            out["reasons"] = ["the usage given has no known cost (incomplete, or a part has no rate): "
                              + ("the reservation's worst case stays counted" if billed is None else
                                 "only the displayed bill is counted")]
        row = {"schema": SCHEMA, "row": "settle", "key": key, "outcome": outcome, "usage": usage,
               "usage_usd": out["usage_usd"], "billed_usd": out["billed_usd"], "counted_usd": out["counted_usd"],
               "reconciled": out["reconciled"], "usage_incomplete": out["usage_incomplete"],
               "written_at": now.isoformat()}
        try:
            _append(ledger, row)
        except Refusal as e:
            out.update(ok=False, reasons=[str(e)])
    return out


def release(ledger, key, *, reason, now=None) -> dict:
    """Free an attempt that was never sent. A settled (or ambiguous) attempt cannot be released."""
    ledger, now = Path(ledger), _utc(now)
    with _locked(ledger):
        try:
            states, _ = _read(ledger)
            st = states.get(key)
            if st is None or st["released"] or st["settles"]:
                raise Refusal(f"{key} is not an open reservation (never reserved, settled or already released)")
            _append(ledger, {"schema": SCHEMA, "row": "release", "key": key, "reason": str(reason),
                             "written_at": now.isoformat()})
        except Refusal as e:
            return {"ok": False, "reasons": [str(e)], "key": key}
    return {"ok": True, "reasons": [], "key": key}


def read_states(ledger, lock=True) -> dict:
    """The ledger's attempts {key: {reserve, settles, released}}, read under its lock (a missing ledger is {}); Refusal
    on a corrupt one. For callers that number attempts or look an attempt up before they reserve. lock=False reads
    without creating the lock file (a read-only checkout, the workflow runner)."""
    ledger = Path(ledger)
    if not lock:
        return _read(ledger)[0]
    with _locked(ledger):
        return _read(ledger)[0]


def record_month(ledger, policy, *, provider, project, month, baseline_usd, read_at, source, now=None) -> dict:
    """Record the provider's displayed spend outside this ledger for a UTC month (the billing baseline)."""
    ledger, now = Path(ledger), _utc(now)
    with _locked(ledger):
        try:
            _read(ledger)
            _provider_policy(policy, provider)
            if not isinstance(month, str) or not _MONTH.match(month):
                raise Refusal(f"month {str(month)[:20]!r} is not YYYY-MM (UTC)")
            _append(ledger, {"schema": SCHEMA, "row": "month", "provider": provider, "project": project,
                             "month": month, "baseline_usd": _usd(_amount(baseline_usd, "baseline_usd")),
                             "read_at": str(read_at), "source": str(source), "written_at": now.isoformat()})
        except Refusal as e:
            return {"ok": False, "reasons": [str(e)]}
    return {"ok": True, "reasons": []}


def status(ledger, policy, readiness_dir=None, now=None) -> dict:
    ledger = Path(ledger)
    out = {"limitation": LIMITATION, "month": _utc(now).strftime("%Y-%m"), "ledger_error": None, "providers": {}}
    with _locked(ledger):
        try:
            states, baselines = _read(ledger)
        except Refusal as e:
            out["ledger_error"] = str(e)
            return out
    for provider, pp in (policy.get("providers") or {}).items():
        mine = {k: s for k, s in states.items() if s["reserve"]["provider"] == provider}
        months = {}
        for (p, m), base in baselines.items():
            if p == provider:
                months.setdefault(m, {"baseline_usd": _usd(base), "counted_usd": "0.000000"})
        for s in mine.values():
            m = months.setdefault(s["reserve"]["month"], {"baseline_usd": None, "counted_usd": "0.000000"})
            m["counted_usd"] = _usd(Decimal(m["counted_usd"]) + _counted(s))
        ok, why = ready(provider, Path(readiness_dir or ledger.parent) / f"{provider}-readiness.json")
        out["providers"][provider] = {
            "limit": pp.get("limit"), "hard_usd": pp.get("hard_usd"), "soft_usd": pp.get("soft_usd"),
            "ready": ok, "gate": why or "open", "months": dict(sorted(months.items())),
            "open": sorted(k for k, s in mine.items() if not s["released"] and not s["settles"]),
            "unreconciled": sorted(k for k, s in mine.items() if s["settles"] and not _reconciled(s))}
    return out


def status_lines(st: dict) -> list:
    lines = [st["limitation"], f"month (UTC): {st['month']}"]
    if st.get("ledger_error"):
        return lines + [f"STOP: {st['ledger_error']}"]
    for p, d in st["providers"].items():
        lines.append(f"{p}: limit {d['limit']} hard US${d['hard_usd']}"
                     + (f" soft US${d['soft_usd']}" if d.get("soft_usd") else "")
                     + f"; readiness: {'open' if d['ready'] else d['gate']}")
        for m, v in d["months"].items():
            lines.append(f"  {m}: counted US${v['counted_usd']} baseline US${v['baseline_usd']}")
        if d["open"] or d["unreconciled"]:
            lines.append(f"  open: {', '.join(d['open']) or '-'}; unreconciled: {', '.join(d['unreconciled']) or '-'}")
    return lines


# ---------------------------------------------------------------- CLI
def cmd(args) -> int:
    policy, c = load_policy(args.policy), args.spend_command
    if c == "status":
        st = status(args.ledger, policy)
        print("\n".join(status_lines(st)))
        return 1 if st["ledger_error"] else 0
    try:
        if c == "reserve":
            r = reserve(args.ledger, policy, provider=args.provider, project=args.project, request_id=args.request_id,
                        attempt=args.attempt, model=args.model, model_version=args.model_version,
                        candidate_sha256=args.candidate_sha256, source_sha256=args.source_sha256,
                        request=_loads(args.request), readiness=args.readiness, purpose=args.purpose)
            ok = r["verdict"] != "refused"
        elif c == "settle":
            usage = _loads(args.usage) if args.usage else None
            if args.gemini_usage_metadata:
                usage = gemini_usage(_loads(args.gemini_usage_metadata), args.grounding_requests)
            r = settle(args.ledger, policy, args.key, outcome=args.outcome, usage=usage, billed_usd=args.billed_usd)
            ok = r["ok"]
        elif c == "release":
            r = release(args.ledger, args.key, reason=args.reason)
            ok = r["ok"]
        else:
            r = record_month(args.ledger, policy, provider=args.provider, project=args.project, month=args.month,
                             baseline_usd=args.baseline_usd, read_at=args.read_at, source=args.source)
            ok = r["ok"]
    except ValueError as e:
        r, ok = {"verdict": "refused", "reasons": [f"unreadable JSON argument: {str(e)[:120]}"]}, False
    print(json.dumps(r, indent=1, sort_keys=True))
    return 0 if ok else 1
