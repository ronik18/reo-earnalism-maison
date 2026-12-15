"""Spend preflight (spec 2026-12-14 section 3.7): before any job, read what each provider can still pay for and stop
with what is missing, instead of queuing jobs that fail (14 Dec 2026: 17 RunPod jobs of a Bengali pilot failed with "balance
too low").

`check(need, fetchers, require)` compares each provider's balance with what the planned jobs need:
- ok: have >= need; low: have < need (always a stop, with the shortfall);
- unread: the fetcher raised, is missing, or returned something that is not a finite number. An unread balance never
  passes: for a provider listed in `require` it is a stop, otherwise a warning, and the verdict never says covered;
- need_unknown: a required provider whose need was neither given nor computed is a stop too.
The verdict says the balances cover the planned jobs (`covered`, exit 0 of preflight-spend) only when at least one
need was given and every provider with a given need was read (vidIQ: given) and covers it; anything less (no need
given, any balance unread, any stop) is not covered and exits 1.
The real fetchers read two balances and change nothing: RunPod's GraphQL `myself { clientBalance }` (US$, key from
RUNPOD_API_KEY) and ElevenLabs' subscription (character_limit - character_count, key from ELEVENLABS_API_KEY). vidIQ is
reachable only through its MCP, so its balance is passed in. Keys travel only in request headers and are never
printed, logged or returned."""
import json
import math
import os
import urllib.request

PROVIDERS = {"runpod": "runpod_usd", "elevenlabs": "elevenlabs_credits", "vidiq": "vidiq_credits"}
UNITS = {"runpod": "US$", "elevenlabs": "characters", "vidiq": "credits"}
RUNPOD_URL = "https://api.runpod.io/graphql"
RUNPOD_QUERY = "{ myself { clientBalance } }"
ELEVEN_URL = "https://api.elevenlabs.io/v1/user/subscription"
RUNPOD_KEY_ENV, ELEVEN_KEY_ENV = "RUNPOD_API_KEY", "ELEVENLABS_API_KEY"
TIMEOUT_S = 20
USER_AGENT = "eav-preflight/1.0"   # Cloudflare in front of RunPod refuses Python's default agent (runpod_run.USER_AGENT)


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _why(e: Exception) -> str:
    """The error's type and first line, short; the fetchers never put a key in a URL or a message."""
    text = str(e).splitlines()[0] if str(e) else ""
    return (type(e).__name__ + (": " + text if text else ""))[:160]


FLAGS = {"runpod": "--runpod-usd", "elevenlabs": "--elevenlabs-credits", "vidiq": "--vidiq-credits"}
SOURCES = {"runpod": "read", "elevenlabs": "read", "vidiq": "given"}   # vidIQ's balance is the caller's MCP read


def check(need: dict, fetchers: dict, require=()) -> dict:
    """{"ok", "covered", "verdict", "providers": {name: {"status", "have", "need", "source"[, "reason"]}},
    "problems": [str], "warnings": [str]}.

    A need of None was neither given nor computed: for a provider in `require` that is a stop (need_unknown),
    otherwise the provider is not planned and not read. `ok` is False on any stop. `covered` (the only case the
    verdict says the balances cover the planned jobs, and preflight-spend's only exit 0) needs no stop, at least one
    given need, and every provider with a given need read (or, for vidIQ, given) and at least its need: an unread
    balance, required or not, is never covered."""
    if not isinstance(need, dict) or set(need) != set(PROVIDERS.values()):
        raise ValueError(f"need must name exactly {', '.join(PROVIDERS.values())}")
    for k, v in need.items():
        if v is not None and (not _number(v) or v < 0):
            raise ValueError(f"need {k} must be a number of at least 0 (or None: not given), not {v!r}")
    require = list(dict.fromkeys(require or ()))
    unknown = [r for r in require if r not in PROVIDERS]
    if unknown:
        raise ValueError(f"--require names unknown provider(s) {', '.join(unknown)}; known: {', '.join(PROVIDERS)}")
    providers, problems, warnings = {}, [], []
    for name, key in PROVIDERS.items():
        want, unit, source = need[key], UNITS[name], SOURCES[name]
        if want is None:
            if name in require:
                providers[name] = {"status": "need_unknown", "have": None, "need": None, "source": source}
                problems.append(f"{name}: --require {name} but its need was neither given ({FLAGS[name]}) nor "
                                "computed; a balance cannot be said to cover an unknown need")
            else:
                providers[name] = {"status": "not_planned", "have": None, "need": None, "source": source}
            continue
        fetch = (fetchers or {}).get(name)
        have, reason = None, None
        if not callable(fetch):
            reason = "no reader for this provider"
        else:
            try:
                got = fetch()
            except Exception as e:   # a balance that cannot be read is unread, never ok
                reason = _why(e)
            else:
                if _number(got):
                    have = got
                else:
                    reason = f"the reader returned {type(got).__name__}, not a balance"
        if have is None:
            providers[name] = {"status": "unread", "have": None, "need": want, "source": source, "reason": reason}
            line = f"{name}: balance unread ({reason}); need {want:g} {unit}"
            if name in require:
                problems.append(line + f"; --require {name} stops on an unread balance")
            else:
                warnings.append(line + "; not required, so not a stop, but not covered either (exit 1)")
        elif have < want:
            providers[name] = {"status": "low", "have": have, "need": want, "source": source}
            problems.append(f"{name}: have {have:g} {unit} but the planned jobs need {want:g} {unit} (short by "
                            f"{want - have:g}); add funds or plan fewer jobs before building any")
        else:
            providers[name] = {"status": "ok", "have": have, "need": want, "source": source}
    ok = not problems
    planned = [n for n, p in providers.items() if p["need"] is not None]
    unread = [n for n in planned if providers[n]["status"] == "unread"]
    covered = ok and bool(planned) and all(providers[n]["status"] == "ok" for n in planned)
    if not ok:
        verdict = "preflight-spend: not enough to start; nothing was queued"
    elif covered:
        verdict = f"preflight-spend: OK, the balances cover the planned jobs (read: {', '.join(planned)})"
    elif unread:
        verdict = (f"preflight-spend: NOT COVERED: balance(s) unread: {', '.join(unread)}; an unread balance never "
                   "passes; nothing was queued")
    else:
        verdict = ("preflight-spend: NOT CHECKED: no need was given (--runpod-usd, --elevenlabs-credits, "
                   "--vidiq-credits), so no balance is said to cover the planned jobs; nothing was queued")
    return {"ok": ok, "covered": covered, "verdict": verdict, "providers": providers, "problems": problems,
            "warnings": warnings}


def report(result: dict) -> list:
    """Printable lines: one per provider, then each warning and problem, then the verdict."""
    lines = []
    for name, p in result["providers"].items():
        have = "unread" if p["have"] is None else f"{p['have']:g}"
        need = "not given" if p["need"] is None else f"{p['need']:g}"
        given = " (balance as given)" if p.get("source") == "given" and p["have"] is not None else ""
        lines.append(f"{name}: {p['status']} (have {have}{given}, need {need} {UNITS[name]})")
    lines += [f"WARNING: {w}" for w in result.get("warnings") or []]
    lines += [f"STOP: {p}" for p in result["problems"]]
    lines.append(result.get("verdict") or ("preflight-spend: not enough to start; nothing was queued"
                                           if not result["ok"] else "preflight-spend: NOT CHECKED"))
    return lines


def _get_json(opener, req) -> dict:
    with opener(req, timeout=TIMEOUT_S) as r:
        return json.loads(r.read())


def real_fetchers(vidiq_balance=None, env=None, opener=None) -> dict:
    """The provider readers: {"runpod", "elevenlabs", "vidiq"} -> callable() returning a number or raising. `env` and
    `opener` default to os.environ and urllib.request.urlopen; tests pass fakes."""
    env = os.environ if env is None else env
    opener = opener or urllib.request.urlopen

    def runpod():
        key = env.get(RUNPOD_KEY_ENV)
        if not key:
            raise RuntimeError(f"{RUNPOD_KEY_ENV} is not set")
        req = urllib.request.Request(RUNPOD_URL, data=json.dumps({"query": RUNPOD_QUERY}).encode(), method="POST",
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                              "Accept": "application/json", "User-Agent": USER_AGENT})
        data = _get_json(opener, req)
        if data.get("errors"):
            raise RuntimeError("RunPod answered with GraphQL errors")
        return ((data.get("data") or {}).get("myself") or {}).get("clientBalance")

    def elevenlabs():
        key = env.get(ELEVEN_KEY_ENV)
        if not key:
            raise RuntimeError(f"{ELEVEN_KEY_ENV} is not set")
        req = urllib.request.Request(ELEVEN_URL, method="GET",
                                     headers={"xi-api-key": key, "Accept": "application/json",
                                              "User-Agent": USER_AGENT})
        data = _get_json(opener, req)
        limit, used = data.get("character_limit"), data.get("character_count")
        if not (_number(limit) and _number(used)):
            raise RuntimeError("the subscription has no character_limit and character_count")
        return limit - used

    def vidiq():
        if vidiq_balance is None:
            raise RuntimeError("vidIQ is read only through its MCP (vidiq_balance); pass --vidiq-balance")
        return vidiq_balance

    return {"runpod": runpod, "elevenlabs": elevenlabs, "vidiq": vidiq}
