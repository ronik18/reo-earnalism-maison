"""provider_spend: the hosted-provider reservation ledger (Gemini, Runway, Runpod). Contacts no provider."""
import json
import os
import subprocess
import sys
import textwrap
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from eav import provider_spend as ps

SOFTWARE = Path(__file__).resolve().parents[1]
POLICY = SOFTWARE.parent / "references" / "provider-spend-policy.json"
DEC = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
JAN = datetime(2027, 1, 2, 9, 0, tzinfo=timezone.utc)
H1, H2 = "a" * 64, "b" * 64


def _policy(**gemini):
    """The shipped policy with every Gemini price marked first-hand (tests only), plus overrides on gemini."""
    p = json.loads(POLICY.read_text(encoding="utf-8"))
    for m in p["providers"]["gemini"]["models"].values():
        m["price_read"]["first_hand"] = True
    p["providers"]["gemini"]["tools"]["search_grounding"]["price_read"]["first_hand"] = True
    p["providers"]["gemini"].pop("release_reserve_usd", None)   # the reserve has its own tests, below
    p["providers"]["gemini"].update(gemini)
    return p


def _receipt(d: Path, provider="gemini"):
    checks = ([{"check": "models.list", "ok": True, "http_status": 200, "model": "gemini-3.1-flash-lite",
                "date": "2026-12-17T10:00Z"},
               {"check": "text_smoke", "ok": True, "http_status": 200, "model": "gemini-3.1-flash-lite",
                "date": "2026-12-17T10:01Z"}] if provider == "gemini" else
              [{"check": "balance_read", "ok": True, "http_status": 200, "balance": "10000", "date": "2026-12-17"}])
    path = d / f"{provider}-readiness.json"
    path.write_text(json.dumps({"schema": "eav.provider-readiness/1", "provider": provider, "runtime": "test",
                                "checks": checks}), encoding="utf-8")
    return path


@pytest.fixture
def env(tmp_path):
    ledger = tmp_path / "spend" / "provider-ledger.jsonl"
    ledger.parent.mkdir()
    _receipt(ledger.parent, "gemini")
    _receipt(ledger.parent, "runway")
    _receipt(ledger.parent, "runpod")
    policy = _policy()
    for prov, month in (("gemini", "2026-12"), ("gemini", "2027-01"), ("runway", "2026-12"), ("runpod", "2026-12")):
        r = ps.record_month(ledger, policy, provider=prov, project="earnalism", month=month, baseline_usd="0",
                            read_at="2026-12-17T10:00Z", source="billing page", now=DEC)
        assert r["ok"], r
    return ledger, policy


def _gem(ledger, policy, rid, text=10_000, out=8192, attempt=1, model="gemini-3.1-flash-lite", now=DEC, **req):
    request = {"input_tokens": {"text": text}, "max_output_tokens": out}
    request.update(req)
    return ps.reserve(ledger, policy, provider="gemini", project="earnalism", request_id=rid, attempt=attempt,
                      model=model, model_version="001", candidate_sha256=H1, source_sha256=H2, request=request, now=now)


def _runway(ledger, policy, rid, credits, attempt=1, now=DEC):
    return ps.reserve(ledger, policy, provider="runway", project="earnalism", request_id=rid, attempt=attempt,
                      model="gen4_turbo", model_version="2026-12", candidate_sha256=H1, source_sha256=H2,
                      request={"units": credits}, now=now)


def _rows(ledger):
    return [json.loads(l) for l in ledger.read_text(encoding="utf-8").splitlines()]


# ---------------------------------------------------------------- 1 and 2: reserve worst case, hard cap
def test_reserve_records_worst_case_before_the_call(env):
    ledger, policy = env
    v = _gem(ledger, policy, "r1")
    assert v["verdict"] == "ok", v
    # 10,000 text tokens at 0.25 + 8,192 output tokens at 1.50 per million
    assert Decimal(v["worst_case_usd"]) == Decimal("0.0025") + Decimal("0.012288")
    row = _rows(ledger)[-1]
    assert row["row"] == "reserve" and row["worst_case_usd"] == v["worst_case_usd"]


def test_hard_cap_counts_settled_reserved_and_unknown(env):
    ledger, policy = env
    assert _runway(ledger, policy, "a", 2000)["verdict"] == "ok"
    assert _runway(ledger, policy, "b", 2000)["verdict"] == "ok"
    ps.settle(ledger, policy, "a#1", outcome="ok", billed_usd="20", now=DEC)      # settled 20
    ps.settle(ledger, policy, "b#1", outcome="unknown", now=DEC)                  # ambiguous: 20 kept
    v = _runway(ledger, policy, "c", 1001)                                         # 40 + 10.01 > 50
    assert v["verdict"] == "refused" and any("hard maximum" in r for r in v["reasons"]), v
    assert _runway(ledger, policy, "d", 1000)["verdict"] == "ok"                   # exactly 50


def test_pilot_total_across_providers(env):
    ledger, policy = env
    policy["pilot"]["hard_usd"] = "60"
    assert _runway(ledger, policy, "a", 5000)["verdict"] == "ok"   # 50
    v = ps.reserve(ledger, policy, provider="runpod", project="earnalism", request_id="p", attempt=1, model="L4",
                   model_version="x", candidate_sha256=H1, source_sha256=H2, request={"units": "10.01"}, now=DEC)
    assert v["verdict"] == "refused" and any("pilot" in r for r in v["reasons"]), v


@pytest.mark.parametrize("change,needle", [
    ("unknown_provider", "no policy entry"),
    ("unsupported_model", "unsupported model"),
    ("unknown_price", "unknown price"),
    ("cache_unpriced", "unknown price"),
    ("negative", "not a finite amount"),
    ("nan", "not a finite amount"),
    ("float", "not a finite amount"),
    ("no_baseline", "billing baseline"),
    ("not_first_hand", "first-hand"),
    ("no_price_read", "price_read"),
    ("output_cap", "output cap"),
    ("wrong_project", "project"),
])
def test_fail_closed(env, change, needle):
    ledger, policy = env
    kw = dict(provider="gemini", project="earnalism", request_id="x", attempt=1, model="gemini-3.1-flash-lite",
              model_version="1", candidate_sha256=H1, source_sha256=H2,
              request={"input_tokens": {"text": 1000}, "max_output_tokens": 1000}, now=DEC)
    if change == "unknown_provider":
        kw["provider"] = "openai"
    elif change == "unsupported_model":
        kw["model"] = "gemini-9"
    elif change == "unknown_price":
        policy["providers"]["gemini"]["models"]["gemini-4-hydrogen"]["input_usd_per_mtok"].pop("audio", None)   # fixture: no audio rate
        kw.update(model="gemini-4-hydrogen", request={"input_tokens": {"audio": 1000}, "max_output_tokens": 10})
    elif change == "cache_unpriced":
        kw["request"]["cached_tokens"] = 500
    elif change == "negative":
        kw["request"]["max_output_tokens"] = -1
    elif change == "nan":
        kw.update(provider="runway", model="gen4_turbo", request={"units": "NaN"})
    elif change == "float":
        kw.update(provider="runway", model="gen4_turbo", request={"units": 1.5})
    elif change == "no_baseline":
        kw["now"] = datetime(2027, 2, 1, tzinfo=timezone.utc)
    elif change == "not_first_hand":
        policy["providers"]["gemini"]["models"]["gemini-3.1-flash-lite"]["price_read"]["first_hand"] = False
    elif change == "no_price_read":
        del policy["providers"]["gemini"]["models"]["gemini-3.1-flash-lite"]["price_read"]
    elif change == "output_cap":
        kw["request"]["max_output_tokens"] = 8193
    elif change == "wrong_project":
        kw["project"] = "other"
    v = ps.reserve(ledger, policy, **kw)
    assert v["verdict"] == "refused" and any(needle in r for r in v["reasons"]), v


def test_shipped_policy_refuses_gemini_until_prices_are_read_first_hand(env):
    """Models read first-hand price (16 and 17 Dec 2026); gemini-4-carbon has not been read and still refuses."""
    ledger, _ = env
    shipped = ps.load_policy(POLICY)
    models = shipped["providers"]["gemini"]["models"]
    assert models["gemini-3.1-flash-lite"]["price_read"]["first_hand"] is True
    assert "aistudio.google.com/docs/pricing" in models["gemini-3.1-flash-lite"]["price_read"]["source_url"]
    for model in ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"):
        assert models[model]["price_read"]["first_hand"] is True and models[model]["input_usd_per_mtok"]["audio"]
    for model in ("gemini-4-carbon",):
        v = _gem(ledger, shipped, f"s-{model}", model=model)
        assert v["verdict"] == "refused" and any("first-hand" in r for r in v["reasons"]), v
    v = _gem(ledger, shipped, "s-lite")          # priced now; this fixture has receipts and a baseline
    assert v["verdict"] == "ok" and v["worst_case_usd"] == "0.014788", v


def test_missing_or_corrupt_ledger_refuses(env):
    ledger, policy = env
    assert _runway(ledger, policy, "a", 10)["verdict"] == "ok"
    with ledger.open("a", encoding="utf-8") as f:
        f.write("{not json\n")
    v = _runway(ledger, policy, "b", 10)
    assert v["verdict"] == "refused" and any("corrupt" in r for r in v["reasons"]), v
    ledger.unlink()      # the anchor says it existed
    v = _runway(ledger, policy, "c", 10)
    assert v["verdict"] == "refused" and any("missing" in r for r in v["reasons"]), v


def test_float_amount_in_a_ledger_row_is_corrupt(env):
    ledger, policy = env
    rows = _rows(ledger)
    rows[0]["baseline_usd"] = 0.5
    ledger.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    v = _runway(ledger, policy, "a", 10)
    assert v["verdict"] == "refused" and any("corrupt" in r for r in v["reasons"]), v


def test_policy_without_a_limit_refuses_the_provider(env):
    ledger, policy = env
    del policy["providers"]["runway"]["hard_usd"]
    v = _runway(ledger, policy, "a", 10)
    assert v["verdict"] == "refused" and any("no hard_usd" in r for r in v["reasons"]), v


# ---------------------------------------------------------------- 3: soft threshold
def test_soft_threshold_names_a_cheaper_model(env):
    ledger, policy = env
    # hydrogen: 5,000,000 input tokens at 1.50 = 7.50, plus 8,192 output at 7.50 = 7.56144
    v = _gem(ledger, policy, "a", text=5_000_000, model="gemini-4-hydrogen")
    assert v["verdict"] == "ok", v
    v = _gem(ledger, policy, "b", text=400_000, model="gemini-4-hydrogen")
    assert v["verdict"] == "ok_soft_warning", v
    assert "gemini-3.1-flash-lite" in v["action"] and v["reasons"]


def test_soft_threshold_without_cheaper_model_says_reduce_or_hold(env):
    ledger, policy = env
    assert _gem(ledger, policy, "a", text=29_000_000)["verdict"] == "ok"        # 7.262288
    v = _gem(ledger, policy, "b", text=4_000_000)
    assert v["verdict"] == "ok_soft_warning" and "no cheaper qualified model" in v["action"], v


def test_soft_action_hold_refuses(env):
    ledger, _ = env
    policy = _policy(soft_action="hold")
    assert _gem(ledger, policy, "a", text=29_000_000)["verdict"] == "ok"
    v = _gem(ledger, policy, "b", text=4_000_000)
    assert v["verdict"] == "refused" and any("hold" in r for r in v["reasons"]), v


def test_gemini_month_hard_cap(env):
    ledger, policy = env
    assert _gem(ledger, policy, "a", text=39_000_000)["verdict"] == "ok_soft_warning"   # 9.762288
    v = _gem(ledger, policy, "b", text=1_000_000)
    assert v["verdict"] == "refused" and any("hard maximum" in r for r in v["reasons"]), v


# ---------------------------------------------------------------- 4: retries and ambiguous outcomes
def test_retries_bounded_and_each_attempt_reserves(env):
    ledger, policy = env
    assert _runway(ledger, policy, "j", 100)["verdict"] == "ok"
    ps.settle(ledger, policy, "j#1", outcome="failed", billed_usd="0", now=DEC)
    v2 = _runway(ledger, policy, "j", 100, attempt=2)
    assert v2["verdict"] == "ok" and v2["key"] == "j#2"
    ps.settle(ledger, policy, "j#2", outcome="failed", billed_usd="0", now=DEC)
    v3 = _runway(ledger, policy, "j", 100, attempt=3)
    assert v3["verdict"] == "refused" and any("attempts" in r for r in v3["reasons"]), v3
    assert sum(1 for r in _rows(ledger) if r["row"] == "reserve") == 2


def test_ambiguous_outcome_is_counted_and_not_retried(env):
    ledger, policy = env
    assert _runway(ledger, policy, "j", 1000)["verdict"] == "ok"
    s = ps.settle(ledger, policy, "j#1", outcome="unknown", now=DEC)
    assert Decimal(s["counted_usd"]) == Decimal("10")
    v = _runway(ledger, policy, "j", 1000, attempt=2)
    assert v["verdict"] == "refused" and any("unreconciled" in r for r in v["reasons"]), v
    assert ps.release(ledger, "j#1", reason="never sent", now=DEC)["ok"] is False   # cannot be released as free
    ps.settle(ledger, policy, "j#1", outcome="failed", billed_usd="0", now=DEC)     # reconciled from the bill
    assert _runway(ledger, policy, "j", 1000, attempt=2)["verdict"] == "ok"


def test_retry_needs_the_previous_attempt_closed(env):
    ledger, policy = env
    assert _runway(ledger, policy, "j", 10)["verdict"] == "ok"
    v = _runway(ledger, policy, "j", 10, attempt=2)
    assert v["verdict"] == "refused" and any("unreconciled" in r for r in v["reasons"]), v


# ---------------------------------------------------------------- 5: record contents and redaction
def test_record_fields_and_no_secret(env):
    ledger, policy = env
    _gem(ledger, policy, "rec")
    row = _rows(ledger)[-1]
    for k in ("provider", "project", "month", "request_id", "model", "model_version", "candidate_sha256",
              "source_sha256", "worst_case_usd"):
        assert row[k] not in (None, ""), k


@pytest.mark.parametrize("secret", ["AIza" + "Sy" + "A" * 33, "Bearer " + "abc.def-ghi" * 3,
                                    "rpa_" + "X" * 30, "key_" + "f" * 64])
def test_redaction_guard_refuses_a_secret(env, secret):
    ledger, policy = env
    before = ledger.read_bytes()
    v = ps.reserve(ledger, policy, provider="runway", project="earnalism", request_id="s", attempt=1,
                   model="gen4_turbo", model_version=secret, candidate_sha256=H1, source_sha256=H2,
                   request={"units": 1}, now=DEC)
    assert v["verdict"] == "refused" and any("secret" in r for r in v["reasons"]), v
    assert ledger.read_bytes() == before
    assert secret not in json.dumps(v)


def test_settle_with_a_secret_in_usage_is_refused(env):
    ledger, policy = env
    _runway(ledger, policy, "s", 1)
    r = ps.settle(ledger, policy, "s#1", outcome="ok", billed_usd="0.01",
                  usage={"note": "Authorization: Bearer " + "z" * 30}, now=DEC)
    assert r["ok"] is False and any("secret" in x for x in r["reasons"])


# ---------------------------------------------------------------- 6 and 7: usage pricing and reconciliation
def test_gemini_usage_metadata_priced_and_billing_kept_apart(env):
    ledger, policy = env
    _gem(ledger, policy, "u", grounding_requests=1)
    meta = {"promptTokenCount": 2000, "candidatesTokenCount": 300, "thoughtsTokenCount": 100, "totalTokenCount": 2400,
            "promptTokensDetails": [{"modality": "TEXT", "tokenCount": 1500}, {"modality": "AUDIO", "tokenCount": 500}]}
    usage = ps.gemini_usage(meta, grounding_requests=1)
    cost = ps.usage_cost(policy, "gemini", "gemini-3.1-flash-lite", usage)
    # 1500*0.25 + 500*0.50 + 400*1.50 per million + 1 grounded request at 0.014
    assert cost == Decimal("0.000375") + Decimal("0.00025") + Decimal("0.0006") + Decimal("0.014")
    s = ps.settle(ledger, policy, "u#1", outcome="ok", usage=usage, now=DEC)
    assert s["ok"] and s["usage_usd"] == str(cost) and s["billed_usd"] is None and s["reconciled"] is False
    s = ps.settle(ledger, policy, "u#1", outcome="ok", usage=usage, billed_usd="0.02", now=DEC)
    assert s["reconciled"] is True and Decimal(s["counted_usd"]) == Decimal("0.02")


def test_unknown_cost_keeps_the_reservation(env):
    ledger, policy = env
    v = _gem(ledger, policy, "u")
    usage = {"input_tokens": {"text": 10}, "output_tokens": 10, "cached_tokens": 5}   # caching has no rate
    s = ps.settle(ledger, policy, "u#1", outcome="ok", usage=usage, now=DEC)
    assert s["usage_usd"] is None and s["counted_usd"] == v["worst_case_usd"]


def test_grounding_priced_without_free_allowance(env):
    ledger, policy = env
    v = _gem(ledger, policy, "g", text=0, out=1, grounding_requests=1000)
    assert Decimal(v["worst_case_usd"]) == Decimal("14") + Decimal("0.0000015").quantize(Decimal("0.000001"),
                                                                                           rounding="ROUND_CEILING")


# ---------------------------------------------------------------- 8: exact arithmetic
def test_no_float_in_stored_amounts(env):
    ledger, policy = env
    _gem(ledger, policy, "d", text=3, out=7)
    for line in ledger.read_text(encoding="utf-8").splitlines():
        json.loads(line, parse_float=lambda s: pytest.fail(f"float in ledger: {s}"))
    assert all(isinstance(Decimal(r["worst_case_usd"]), Decimal) for r in _rows(ledger) if r["row"] == "reserve")


# ---------------------------------------------------------------- 9: month boundary
def test_reserved_in_one_month_settled_in_the_next_counts_where_reserved(env):
    ledger, policy = env
    v = _gem(ledger, policy, "m", text=29_000_000, now=DEC)    # 7.262288 in December
    assert v["month"] == "2026-12"
    ps.settle(ledger, policy, "m#1", outcome="ok", billed_usd="7", now=JAN)
    st = ps.status(ledger, policy, now=JAN)
    assert Decimal(st["providers"]["gemini"]["months"]["2026-12"]["counted_usd"]) == Decimal("7")
    assert "2027-01" not in st["providers"]["gemini"]["months"] or \
        Decimal(st["providers"]["gemini"]["months"]["2027-01"]["counted_usd"]) == 0
    # December stays capped even after January began: a late December reservation is not possible (the clock
    # says January), and January has its own US$10
    assert _gem(ledger, policy, "n", text=29_000_000, now=JAN)["month"] == "2027-01"


# ---------------------------------------------------------------- 10: limitation
def test_status_states_the_limitation(env):
    ledger, policy = env
    lines = ps.status_lines(ps.status(ledger, policy, now=DEC))
    assert any("not a project-wide guarantee" in l for l in lines)


# ---------------------------------------------------------------- 11: concurrency, recovery, idempotency
def test_duplicate_request_id_is_idempotent(env):
    ledger, policy = env
    v1 = _runway(ledger, policy, "dup", 100)
    v2 = _runway(ledger, policy, "dup", 100)
    assert v1["verdict"] == v2["verdict"] == "ok" and v2["duplicate"] is True
    assert sum(1 for r in _rows(ledger) if r["row"] == "reserve") == 1
    v3 = ps.reserve(ledger, policy, provider="runway", project="earnalism", request_id="dup", attempt=1,
                    model="gen4_turbo", model_version="2026-12", candidate_sha256=H2, source_sha256=H2,
                    request={"units": 100}, now=DEC)
    assert v3["verdict"] == "refused" and any("different inputs" in r for r in v3["reasons"])


def test_killed_between_reserve_and_settle_stays_counted(env, tmp_path):
    ledger, policy = env
    pol = tmp_path / "policy.json"
    pol.write_text(json.dumps(policy), encoding="utf-8")
    code = textwrap.dedent(f"""
        import os, sys
        from datetime import datetime, timezone
        from eav import provider_spend as ps
        v = ps.reserve({str(ledger)!r}, ps.load_policy({str(pol)!r}), provider="runway", project="earnalism",
                       request_id="k", attempt=1, model="gen4_turbo", model_version="x", candidate_sha256="a"*64,
                       source_sha256="b"*64, request={{"units": 4000}},
                       now=datetime(2026, 12, 20, tzinfo=timezone.utc))
        assert v["verdict"] == "ok", v
        os._exit(9)   # killed before settle
    """)
    r = subprocess.run([sys.executable, "-c", code], cwd=SOFTWARE, env={**os.environ, "PYTHONPATH": str(SOFTWARE)})
    assert r.returncode == 9
    v = _runway(ledger, policy, "after", 1001)
    assert v["verdict"] == "refused", v
    st = ps.status(ledger, policy, now=DEC)
    assert "k#1" in st["providers"]["runway"]["open"]


def test_processes_racing_for_the_last_capacity(env, tmp_path):
    ledger, policy = env
    pol = tmp_path / "policy.json"
    pol.write_text(json.dumps(policy), encoding="utf-8")
    go = tmp_path / "go"
    code = textwrap.dedent(f"""
        import sys, time, os
        from datetime import datetime, timezone
        from eav import provider_spend as ps
        while not os.path.exists({str(go)!r}):
            time.sleep(0.002)
        v = ps.reserve({str(ledger)!r}, ps.load_policy({str(pol)!r}), provider="runway", project="earnalism",
                       request_id="race-" + sys.argv[1], attempt=1, model="gen4_turbo", model_version="x",
                       candidate_sha256="a"*64, source_sha256="b"*64, request={{"units": 1500}},
                       now=datetime(2026, 12, 20, tzinfo=timezone.utc))
        print(v["verdict"])
    """)
    procs = [subprocess.Popen([sys.executable, "-c", code, str(i)], cwd=SOFTWARE, stdout=subprocess.PIPE, text=True,
                              env={**os.environ, "PYTHONPATH": str(SOFTWARE)}) for i in range(8)]
    time.sleep(0.5)
    go.write_text("go")
    out = [p.communicate(timeout=60)[0].strip() for p in procs]
    assert out.count("ok") == 3 and out.count("refused") == 5, out     # 3 x 15 = 45 <= 50 < 60
    assert sum(1 for r in _rows(ledger) if r["row"] == "reserve") == 3


def test_release_frees_an_unsent_reservation_once(env):
    ledger, policy = env
    _runway(ledger, policy, "r", 5000)
    assert _runway(ledger, policy, "x", 1)["verdict"] == "refused"
    assert ps.release(ledger, "r#1", reason="never sent", now=DEC)["ok"]
    assert ps.release(ledger, "r#1", reason="again", now=DEC)["ok"] is False
    assert _runway(ledger, policy, "x", 1)["verdict"] == "ok"
    assert [r["row"] for r in _rows(ledger)][-3:] == ["reserve", "release", "reserve"]   # history never rewritten


# ---------------------------------------------------------------- 12: readiness gates
def test_gemini_gate_closed_without_receipt(env):
    ledger, policy = env
    (ledger.parent / "gemini-readiness.json").unlink()
    assert ps.gemini_ready(ledger.parent / "gemini-readiness.json") is False
    v = _gem(ledger, policy, "g")
    assert v["verdict"] == "refused" and "authentication and smoke tests not recorded" in v["reasons"], v


@pytest.mark.parametrize("drop", ["models.list", "text_smoke"])
def test_gemini_gate_needs_both_checks(tmp_path, drop):
    path = _receipt(tmp_path)
    d = json.loads(path.read_text())
    d["checks"] = [c for c in d["checks"] if c["check"] != drop]
    path.write_text(json.dumps(d))
    assert ps.gemini_ready(path) is False


def test_gemini_gate_needs_status_date_and_model(tmp_path):
    path = _receipt(tmp_path)
    assert ps.gemini_ready(path) is True
    for field, bad in (("http_status", 401), ("date", ""), ("model", ""), ("ok", False)):
        d = json.loads(path.read_text())
        d["checks"][1][field] = bad
        p2 = tmp_path / f"bad-{field}.json"
        p2.write_text(json.dumps(d))
        assert ps.gemini_ready(p2) is False, field


def test_runway_and_runpod_gates(env):
    ledger, policy = env
    assert ps.runway_ready(ledger.parent / "runway-readiness.json") is True
    assert ps.runpod_ready(ledger.parent / "runpod-readiness.json") is True
    (ledger.parent / "runway-readiness.json").unlink()
    v = _runway(ledger, policy, "g", 1)
    assert v["verdict"] == "refused" and "balance read not recorded" in v["reasons"], v


def test_no_receipt_is_shipped_without_its_evidence():
    """A readiness receipt in the repository must point every check at an evidence file that exists there, and a
    balance receipt records that the balance was read and what it covers, never the figure (the repository is
    public). Runway's must cover its cap. Runpod's (first written on 16 Dec 2026, for the first job of the programme)
    may instead say that the balance is below the cap and covers the one named reservation it was read for: the
    account is prepaid, so the balance and not the cap is then the limit, and the ledger's hard cap still applies."""
    repo = SOFTWARE.parents[2]
    spend = repo / "docs" / "media-studio" / "spend"
    for name, checks in (("gemini", ("models.list", "text_smoke")), ("runway", ("balance_read",)),
                         ("runpod", ("balance_read",))):
        receipt = spend / f"{name}-readiness.json"
        if not receipt.exists():
            continue
        text = receipt.read_text(encoding="utf-8")
        doc = json.loads(text)
        assert doc["provider"] == name and doc["checks"] and not ps.has_secret(text)
        for c in doc["checks"]:
            assert c["check"] in checks and (repo / c["evidence"]).is_file(), c
            if c["check"] == "balance_read":
                evidence = (repo / c["evidence"]).read_text(encoding="utf-8")
                seen = json.loads(evidence)
                assert not any(ch.isdigit() for ch in c["balance"].replace("5,000", "")), c["balance"]
                assert '"creditBalance":' not in evidence and '"clientBalance":' not in evidence
                assert "not recorded" in str(seen.get("balance", "not recorded"))
                if name == "runpod" and seen["covers_cap"] is not True:
                    assert seen["covers_cap"] is False and seen["covers_reservation"] is True
                    assert str(seen.get("reservation") or "").strip() and "below" in c["balance"]
                else:
                    assert seen["covers_cap"] is True
        assert ps.ready(name, receipt) == (True, "")


# ---------------------------------------------------------------- 13: location and append-only
def test_ledger_created_on_first_write_and_append_only(tmp_path):
    ledger = tmp_path / "deep" / "provider-ledger.jsonl"
    assert not ledger.exists()
    policy = _policy()
    ps.record_month(ledger, policy, provider="runway", project="earnalism", month="2026-12", baseline_usd="0",
                    read_at="2026-12-17", source="dashboard", now=DEC)
    first = ledger.read_bytes()
    _receipt(ledger.parent, "runway")
    _runway(ledger, policy, "a", 10)
    assert ledger.read_bytes().startswith(first)
    assert ps.DEFAULT_LEDGER.as_posix().endswith("docs/media-studio/spend/provider-ledger.jsonl")


# ---------------------------------------------------------------- CLI
def test_cli_status_and_refusal(env, capsys):
    from eav import cli
    ledger, policy = env
    pol = ledger.parent / "policy.json"
    pol.write_text(json.dumps(policy))
    rc = cli.main(["provider-spend", "status", "--ledger", str(ledger), "--policy", str(pol)])
    out = capsys.readouterr().out
    assert rc == 0 and "not a project-wide guarantee" in out
    rc = cli.main(["provider-spend", "reserve", "--ledger", str(ledger), "--policy", str(pol), "--provider", "openai",
                   "--project", "earnalism", "--request-id", "z", "--model", "m", "--model-version", "1",
                   "--candidate-sha256", H1, "--source-sha256", H2, "--request", '{"units": 1}'])
    out = capsys.readouterr().out
    assert rc == 1 and "refused" in out


# ---------------------------------------------------------------- smoke allowance (owner, 16 Dec 2026)
def _models_list_only(d: Path):
    path = d / "gemini-readiness.json"
    doc = json.loads(_receipt(d).read_text())
    doc["checks"] = [c for c in doc["checks"] if c["check"] == "models.list"]
    path.write_text(json.dumps(doc))
    return path


def _smoke(ledger, policy, rid, text=100, out=64, attempt=1, model="gemini-3.1-flash-lite", **req):
    request = {"input_tokens": {"text": text}, "max_output_tokens": out}
    request.update(req)
    return ps.reserve(ledger, policy, provider="gemini", project="earnalism", request_id=rid, attempt=attempt,
                      model=model, model_version="001", candidate_sha256=H1, source_sha256=H2, request=request,
                      now=DEC, purpose="smoke")


@pytest.fixture
def smoke_env(env):
    ledger, policy = env
    _models_list_only(ledger.parent)
    return ledger, policy


def test_shipped_policy_has_the_smoke_block():
    smoke = ps.load_policy(POLICY)["providers"]["gemini"]["smoke"]
    assert smoke["model"] == "gemini-3.1-flash-lite" and smoke["max_requests"] == 4
    assert smoke["hard_usd"] == "0.02" and smoke["max_attempts"] == 1 and smoke["requires_checks"] == ["models.list"]


def test_smoke_allowed_with_models_list_only_receipt(smoke_env):
    ledger, policy = smoke_env
    v = _smoke(ledger, policy, "smoke-text")
    assert v["verdict"] == "ok", v
    assert _rows(ledger)[-1]["purpose"] == "smoke"


def test_work_still_needs_the_full_gate_with_models_list_only(smoke_env):
    ledger, policy = smoke_env
    v = _gem(ledger, policy, "work")
    assert v["verdict"] == "refused" and "authentication and smoke tests not recorded" in v["reasons"], v


def test_smoke_refused_without_receipt(smoke_env):
    ledger, policy = smoke_env
    (ledger.parent / "gemini-readiness.json").unlink()
    v = _smoke(ledger, policy, "s")
    assert v["verdict"] == "refused" and any("smoke readiness not recorded" in r for r in v["reasons"]), v


def test_smoke_receipt_with_a_secret_is_refused(smoke_env):
    ledger, policy = smoke_env
    path = ledger.parent / "gemini-readiness.json"
    doc = json.loads(path.read_text())
    doc["note"] = "AIza" + "Sy" + "Q" * 33
    path.write_text(json.dumps(doc))
    assert _smoke(ledger, policy, "s")["verdict"] == "refused"


def test_fifth_smoke_request_refused(smoke_env):
    ledger, policy = smoke_env
    for i in range(4):
        assert _smoke(ledger, policy, f"s{i}", text=10, out=10)["verdict"] == "ok"
    v = _smoke(ledger, policy, "s4", text=10, out=10)
    assert v["verdict"] == "refused" and any("smoke request limit 4" in r for r in v["reasons"]), v


def test_released_smoke_frees_its_slot(smoke_env):
    ledger, policy = smoke_env
    for i in range(4):
        _smoke(ledger, policy, f"s{i}", text=10, out=10)
    assert ps.release(ledger, "s0#1", reason="never sent", now=DEC)["ok"]
    assert _smoke(ledger, policy, "s4", text=10, out=10)["verdict"] == "ok"


def test_smoke_aggregate_above_two_cents_refused(smoke_env):
    ledger, policy = smoke_env
    assert _smoke(ledger, policy, "a", text=60_000)["verdict"] == "ok"            # 0.015 + 0.000096
    v = _smoke(ledger, policy, "b", text=20_000)                                  # + 0.005096 > 0.02
    assert v["verdict"] == "refused" and any("smoke allowance US$0.02" in r for r in v["reasons"]), v


def test_smoke_attempt_two_refused(smoke_env):
    ledger, policy = smoke_env
    _smoke(ledger, policy, "a")
    ps.settle(ledger, policy, "a#1", outcome="failed", billed_usd="0", now=DEC)
    v = _smoke(ledger, policy, "a", attempt=2)
    assert v["verdict"] == "refused" and "smoke tests are not retried: only attempt 1 is allowed" in v["reasons"]


def test_smoke_wrong_model_refused(smoke_env):
    ledger, policy = smoke_env
    v = _smoke(ledger, policy, "a", model="gemini-4-hydrogen")
    assert v["verdict"] == "refused" and any("smoke tests use only gemini-3.1-flash-lite" in r for r in v["reasons"])


def test_smoke_grounding_refused(smoke_env):
    ledger, policy = smoke_env
    v = _smoke(ledger, policy, "a", grounding_requests=1)
    assert v["verdict"] == "refused" and any("smoke tests use no grounding" in r for r in v["reasons"]), v


def test_smoke_without_a_policy_block_refused(smoke_env):
    ledger, policy = smoke_env
    del policy["providers"]["gemini"]["smoke"]
    v = _smoke(ledger, policy, "a")
    assert v["verdict"] == "refused" and any("no smoke block" in r for r in v["reasons"]), v
    _receipt(ledger.parent, "runway")
    v = ps.reserve(ledger, policy, provider="runway", project="earnalism", request_id="r", attempt=1,
                   model="gen4_turbo", model_version="x", candidate_sha256=H1, source_sha256=H2,
                   request={"units": 1}, now=DEC, purpose="smoke")
    assert v["verdict"] == "refused" and any("no smoke block" in r for r in v["reasons"]), v


def test_unknown_purpose_refused(smoke_env):
    ledger, policy = smoke_env
    v = ps.reserve(ledger, policy, provider="gemini", project="earnalism", request_id="a", attempt=1,
                   model="gemini-3.1-flash-lite", model_version="1", candidate_sha256=H1, source_sha256=H2,
                   request={"input_tokens": {"text": 1}, "max_output_tokens": 1}, now=DEC, purpose="test")
    assert v["verdict"] == "refused" and any("purpose" in r for r in v["reasons"]), v


def test_smoke_keeps_the_month_baseline_and_first_hand_checks(smoke_env):
    ledger, policy = smoke_env
    policy["providers"]["gemini"]["models"]["gemini-3.1-flash-lite"]["price_read"]["first_hand"] = False
    v = _smoke(ledger, policy, "a")
    assert v["verdict"] == "refused" and any("first-hand" in r for r in v["reasons"]), v


def test_smoke_purpose_is_part_of_idempotency(smoke_env):
    ledger, policy = smoke_env
    assert _smoke(ledger, policy, "a")["verdict"] == "ok"
    assert _smoke(ledger, policy, "a")["duplicate"] is True
    v = _gem(ledger, policy, "a")
    assert v["verdict"] == "refused" and any("different inputs" in r for r in v["reasons"]), v


@pytest.mark.parametrize("text,ok_count", [(10, 4), (30_000, 2)])   # count-bound, then money-bound (0.0076 each)
def test_concurrent_smoke_never_passes_four_or_two_cents(smoke_env, tmp_path, text, ok_count):
    ledger, policy = smoke_env
    pol = tmp_path / "policy.json"
    pol.write_text(json.dumps(policy), encoding="utf-8")
    go = tmp_path / "go"
    code = textwrap.dedent(f"""
        import sys, time, os
        from datetime import datetime, timezone
        from eav import provider_spend as ps
        while not os.path.exists({str(go)!r}):
            time.sleep(0.002)
        v = ps.reserve({str(ledger)!r}, ps.load_policy({str(pol)!r}), provider="gemini", project="earnalism",
                       request_id="smoke-" + sys.argv[1], attempt=1, model="gemini-3.1-flash-lite", model_version="1",
                       candidate_sha256="a"*64, source_sha256="b"*64,
                       request={{"input_tokens": {{"text": {text}}}, "max_output_tokens": 64}},
                       now=datetime(2026, 12, 20, tzinfo=timezone.utc), purpose="smoke")
        print(v["verdict"])
    """)
    procs = [subprocess.Popen([sys.executable, "-c", code, str(i)], cwd=SOFTWARE, stdout=subprocess.PIPE, text=True,
                              env={**os.environ, "PYTHONPATH": str(SOFTWARE)}) for i in range(8)]
    time.sleep(0.5)
    go.write_text("go")
    out = [p.communicate(timeout=60)[0].strip() for p in procs]
    assert out.count("ok") == ok_count and out.count("refused") == 8 - ok_count, out
    rows = [r for r in _rows(ledger) if r["row"] == "reserve" and r.get("purpose") == "smoke"]
    assert len(rows) == ok_count <= 4
    assert sum(Decimal(r["worst_case_usd"]) for r in rows) <= Decimal("0.02")


# ---------------------------------------------------------------- supervisor finding C-018: incomplete usage fails closed
FLASH = "gemini-3.1-flash-lite"


@pytest.mark.parametrize("usage", [
    {},                                                        # nothing reported
    {"input_tokens": {"text": 100}},                           # output absent: not priced as zero
    {"output_tokens": 10},                                     # input absent
    {"input_tokens": {}, "output_tokens": 10},                 # a sent request has input
    {"input_tokens": {"text": 0}, "output_tokens": 10},
    {"input_tokens": None, "output_tokens": 10},
    {"input_tokens": {"text": 100}, "output_tokens": None},
    {"input_tokens": {"text": 100}, "output_tokens": "10"},
    {"input_tokens": {"text": 100}, "output_tokens": 10, "incomplete": "the counts do not add up"},
])
def test_incomplete_usage_has_no_known_cost(usage):
    assert ps.usage_cost(_policy(), "gemini", FLASH, usage) is None


def test_a_reported_zero_output_is_a_real_value():
    policy = _policy()
    assert ps.usage_cost(policy, "gemini", FLASH, {"input_tokens": {"text": 100}, "output_tokens": 0}) == \
        Decimal("0.000025")
    blocked = ps.gemini_usage({"promptTokenCount": 120, "totalTokenCount": 120,
                               "promptTokensDetails": [{"modality": "TEXT", "tokenCount": 120}]})
    assert "incomplete" not in blocked and blocked["output_tokens"] == 0
    assert ps.usage_cost(policy, "gemini", FLASH, blocked) == Decimal("0.00003")


@pytest.mark.parametrize("meta, needle", [
    (None, "no usage metadata"),
    ({}, "no usage metadata"),
    ("promptTokenCount: 5", "no usage metadata"),
    ({"candidatesTokenCount": 5, "totalTokenCount": 5}, "promptTokenCount is missing"),
    ({"promptTokenCount": 0, "totalTokenCount": 0}, "promptTokenCount is missing"),
    ({"promptTokenCount": 100, "candidatesTokenCount": 5}, "totalTokenCount is missing"),
    ({"promptTokenCount": 100, "candidatesTokenCount": 5, "totalTokenCount": 200}, "do not add up"),
    ({"promptTokenCount": 100, "totalTokenCount": 105}, "do not add up"),          # the output went unreported
    ({"promptTokenCount": "100", "candidatesTokenCount": 5, "totalTokenCount": 105}, "not a non-negative integer"),
    ({"promptTokenCount": 100, "candidatesTokenCount": -5, "totalTokenCount": 95}, "not a non-negative integer"),
    ({"promptTokenCount": 100, "candidatesTokenCount": 5.0, "totalTokenCount": 105}, "not a non-negative integer"),
    ({"promptTokenCount": True, "totalTokenCount": 1}, "not a non-negative integer"),
    ({"promptTokenCount": 100, "candidatesTokenCount": 5, "totalTokenCount": 105,
      "promptTokensDetails": [{"modality": "TEXT", "tokenCount": 300}]}, "more than promptTokenCount"),
    ({"promptTokenCount": 100, "candidatesTokenCount": 5, "totalTokenCount": 105,
      "promptTokensDetails": [{"modality": "TEXT", "tokenCount": "100"}]}, "promptTokensDetails"),
    ({"promptTokenCount": 100, "candidatesTokenCount": 5, "totalTokenCount": 105,
      "promptTokensDetails": "TEXT 100"}, "promptTokensDetails"),
])
def test_gemini_metadata_that_is_missing_or_inconsistent_is_marked_incomplete(meta, needle):
    usage = ps.gemini_usage(meta)
    assert needle in usage["incomplete"], usage
    assert ps.usage_cost(_policy(), "gemini", FLASH, usage) is None


def test_the_retained_smoke_receipts_are_complete_and_price_as_recorded():
    """The four real responses of 16 Dec 2026 (docs/media-studio/gemini/smoke-20261216.json) still normalise as
    complete and price to the figures settled then."""
    doc = json.loads((ps.REPO / "docs" / "media-studio" / "gemini" / "smoke-20261216.json").read_text("utf-8"))
    policy, total = _policy(), Decimal(0)
    assert len(doc["results"]) == 4
    for r in doc["results"]:
        usage = ps.gemini_usage(r["usage_metadata"])
        assert "incomplete" not in usage, r
        total += ps.usage_cost(policy, "gemini", FLASH, usage)
    assert total == Decimal("0.000407")


@pytest.mark.parametrize("outcome", ["ok", "failed"])
@pytest.mark.parametrize("usage", [{}, {"input_tokens": {"text": 100}}, {"output_tokens": 10}])
def test_settling_with_incomplete_usage_keeps_the_worst_case_and_blocks_the_retry(env, outcome, usage):
    ledger, policy = env
    v = _gem(ledger, policy, "inc")
    s = ps.settle(ledger, policy, "inc#1", outcome=outcome, usage=usage, now=DEC)
    assert s["ok"] and s["usage_usd"] is None and s["usage_incomplete"] is True
    assert s["counted_usd"] == v["worst_case_usd"] and any("worst case stays counted" in x for x in s["reasons"])
    assert _rows(ledger)[-1]["usage_incomplete"] is True
    st = ps.status(ledger, policy, now=DEC)
    assert v["worst_case_usd"] in json.dumps(st)                   # still counted, not freed
    again = _gem(ledger, policy, "inc", attempt=2)
    assert again["verdict"] == "refused" and any("open or unreconciled" in x or "already succeeded" in x
                                                 for x in again["reasons"])


def test_incomplete_gemini_metadata_through_settle_and_the_bill_still_reconciles(env):
    ledger, policy = env
    v = _gem(ledger, policy, "g")
    s = ps.settle(ledger, policy, "g#1", outcome="ok", usage=ps.gemini_usage({}), now=DEC)
    assert s["usage_incomplete"] is True and s["counted_usd"] == v["worst_case_usd"] and s["reconciled"] is False
    s = ps.settle(ledger, policy, "g#1", outcome="ok", usage=ps.gemini_usage({}), billed_usd="0.0004", now=DEC)
    assert s["reconciled"] is True and Decimal(s["counted_usd"]) == Decimal("0.0004") and s["usage_usd"] is None


def test_complete_usage_still_frees_the_reservation_down_to_its_cost(env):
    ledger, policy = env
    v = _gem(ledger, policy, "ok")
    meta = {"promptTokenCount": 17, "candidatesTokenCount": 2, "totalTokenCount": 19,
            "promptTokensDetails": [{"modality": "TEXT", "tokenCount": 17}]}
    s = ps.settle(ledger, policy, "ok#1", outcome="ok", usage=ps.gemini_usage(meta), now=DEC)
    assert s["usage_incomplete"] is False and s["reasons"] == [] and s["usage_usd"] == "0.000008"
    assert Decimal(s["counted_usd"]) < Decimal(v["worst_case_usd"])


def test_cli_settle_with_empty_gemini_metadata_keeps_the_worst_case(env, capsys):
    from eav import cli
    ledger, policy = env
    pol = ledger.parent / "policy.json"
    pol.write_text(json.dumps(policy), encoding="utf-8")
    v = _gem(ledger, policy, "cli")
    capsys.readouterr()
    rc = cli.main(["provider-spend", "settle", "--ledger", str(ledger), "--policy", str(pol), "--key", "cli#1",
                   "--outcome", "ok", "--gemini-usage-metadata", "{}"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and out["usage_incomplete"] is True and out["counted_usd"] == v["worst_case_usd"]



# ---------------------------------------------------------------- price expiry and the release reserve (17 Dec 2026)
def _dated(policy, until, model="gemini-3.1-flash-lite"):
    policy["providers"]["gemini"]["models"][model]["price_read"]["valid_through"] = until
    return policy


def test_price_valid_through_last_day_is_allowed_and_the_next_utc_day_is_refused(env):
    ledger, policy = env
    _dated(policy, "2026-12-31")
    last_minute = datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)
    assert _gem(ledger, policy, "exp-a", now=last_minute)["verdict"] == "ok"
    before = _rows(ledger)
    r = _gem(ledger, policy, "exp-b", now=datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc))
    assert r["verdict"] == "refused" and "expired after 2026-12-31" in " ".join(r["reasons"])
    assert _rows(ledger) == before          # a refusal writes nothing


def test_a_reservation_made_before_the_price_expired_still_settles_after_it(env):
    ledger, policy = env
    _dated(policy, "2026-12-31")
    assert _gem(ledger, policy, "exp-c", now=DEC)["verdict"] == "ok"
    s = ps.settle(ledger, policy, "exp-c#1", outcome="ok", now=JAN,
                  usage={"input_tokens": {"text": 900}, "output_tokens": 130})
    assert s["ok"], s
    assert ps.usage_cost(policy, "gemini", "gemini-3.1-flash-lite",
                         {"input_tokens": {"text": 900}, "output_tokens": 130}) is not None


@pytest.mark.parametrize("bad", ["31-12-2026", "2026-13-40", "soon", 20261231, "", "2026-12-31T00:00Z"])
def test_an_unreadable_valid_through_refuses_before_any_row(env, bad):
    ledger, policy = env
    _dated(policy, bad)
    before = _rows(ledger)
    r = _gem(ledger, policy, "exp-d")
    assert r["verdict"] == "refused" and "valid_through" in " ".join(r["reasons"]) and _rows(ledger) == before


def test_the_shipped_promotional_price_carries_an_expiry_the_code_enforces():
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    until = policy["providers"]["gemini"]["models"]["gemini-3.8-flash"]["price_read"]["valid_through"]
    request = {"input_tokens": {"audio": 1000}, "max_output_tokens": 100}
    y, m, d = map(int, until.split("-"))
    ps.worst_case(policy, "gemini", "gemini-3.8-flash", request, now=datetime(y, m, d, 23, 59, tzinfo=timezone.utc))
    with pytest.raises(ps.Refusal, match="expired"):
        ps.worst_case(policy, "gemini", "gemini-3.8-flash", request,
                      now=datetime(y + 1, 1, 1, 0, 0, tzinfo=timezone.utc))


def _purpose(ledger, policy, rid, purpose, text=1_000_000, now=DEC):
    return ps.reserve(ledger, policy, provider="gemini", project="earnalism", request_id=rid, attempt=1,
                      model="gemini-3.1-flash-lite", model_version="001", candidate_sha256=H1, source_sha256=H2,
                      request={"input_tokens": {"text": text}, "max_output_tokens": 8192}, now=now, purpose=purpose)


def test_release_reserve_keeps_part_of_the_hard_maximum_for_release_blocking_reviews(env):
    ledger, _ = env
    policy = _policy(hard_usd="2.00", soft_usd=None, release_reserve_usd="1.00")
    worst = Decimal(_purpose(ledger, policy, "rr-0", "work")["worst_case_usd"])
    fit_work, fit_all = int(Decimal("1.00") / worst), int(Decimal("2.00") / worst)
    assert 2 <= fit_work < fit_all
    for n in range(1, fit_work):
        assert _purpose(ledger, policy, f"rr-{n}", "work")["verdict"] == "ok"
    before = _rows(ledger)
    r = _purpose(ledger, policy, "rr-work-over", "work")
    assert r["verdict"] == "refused" and "kept for release-blocking reviews" in " ".join(r["reasons"])
    assert _rows(ledger) == before                          # a refusal writes nothing
    for n in range(fit_work, fit_all):                      # the kept part is there for purpose release
        assert _purpose(ledger, policy, f"rr-rel-{n}", "release")["verdict"] == "ok"
    r = _purpose(ledger, policy, "rr-rel-over", "release")
    assert r["verdict"] == "refused" and "hard maximum" in " ".join(r["reasons"])    # the hard limit binds every purpose


def test_release_reserve_above_the_hard_maximum_is_a_refused_policy(env):
    ledger, _ = env
    r = _purpose(ledger, _policy(release_reserve_usd="11.00"), "rr-x", "work")
    assert r["verdict"] == "refused" and "release_reserve_usd is above hard_usd" in " ".join(r["reasons"])


def test_the_shipped_policy_keeps_a_release_reserve_inside_the_hard_limit():
    g = json.loads(POLICY.read_text(encoding="utf-8"))["providers"]["gemini"]
    assert Decimal(g["hard_usd"]) == Decimal("10") and Decimal(g["soft_usd"]) == Decimal("8")
    assert Decimal("0") < Decimal(g["release_reserve_usd"]) <= Decimal(g["hard_usd"]) - Decimal(g["soft_usd"])
