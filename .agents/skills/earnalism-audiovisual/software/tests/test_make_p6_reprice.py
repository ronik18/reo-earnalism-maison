"""P6 root ruling F6, second half: the decided quote (G2) stays the plan-level figure and says in words that the later
paid jobs are bounded by the hard Modal caps (rates.json, read, never typed) and are re-priced on the approved shot plans.
At the shot-plan approval point (every scene's shot plan approved by the reviewer) the quote re-prices the film's paid
jobs as the approved plans build them, each at the router's worst case (filmestimate.router_worst_usd), plus the decided
reserve: within the decided figure nothing reopens; above it G2 reopens by the drift rule; when the approved jobs do not
fit the caps at all (Modal title/month room, the rest on Colab within its CU caps) make builds no paid job and names what
to cut (exit 3, one Next line). `film-estimate` shows the worst case, the minimum plan for information. A title without
the `make/p6_aware` marker is unchanged. No spend, no network."""
import json

import pytest

from eav import budget, cli, filmestimate, makequote, shotplan

from tests.test_make_p6_quote import measured, p6
from tests.test_makequote import FRAMES, eled, q, rates_copy, t   # noqa: F401 (fixtures)
from tests.test_orchestrate import _stills_ready

FILM_KEYS = ("film", "basis", "priced", "estimate_sha256", "figure_usd", "figure_cu", "worst_usd", "shotplan")


def decision(got, **film_over):
    """A recorded decision on quote `got` (the keys make-quote --record binds), its one film's entries overridden."""
    films = [{**{k: f[k] for k in FILM_KEYS if k in f}, **film_over} for f in got["films"]]
    return {"source_sha256": got["source_sha256"], "credits": got["eleven"]["credits"], "langs": ["en"], "films": films}


def approved_estimate(t):
    rates = json.loads(t.rates.read_text())
    plans = {sid: shotplan.require_approved(t.fdir, sid) for sid in t.sids}
    return filmestimate.estimate(plans, rates, cli.stills_candidates(t.root, {**FRAMES}), cli.FILM_ESTIMATE_WAN_RES,
                                 film=1, slug=t.slug, worst=True)


# ------------------------------------------------------------------------------------------------ the G2 quote's words
def test_g2_quote_states_the_hard_caps_in_words_and_the_reprice(t, eled):
    measured(p6(t))
    got = q(t, eled)
    caps = budget.modal_caps(json.loads(t.rates.read_text()), t.slug, budget.known_title_slugs(t.ledger.parent))
    lines = makequote.text_lines(got)
    [ln] = [x for x in lines if x.startswith("Later paid jobs")]
    assert f"US${caps['title']:.2f}" in ln and f"US${caps['month']:.2f}" in ln
    assert "rates.json modal_title_cap_usd" in ln and "rates.json modal_month_cap_usd" in ln
    assert "re-priced" in ln and "approved shot plans" in ln and "worst case" in ln


def test_without_the_marker_no_cap_words_and_no_reprice(t, eled):
    measured(t)
    _stills_ready(t)
    got = q(t, eled)
    assert not [x for x in makequote.text_lines(got) if x.startswith("Later paid jobs")]
    assert "shotplan" not in got["films"][0]


# ------------------------------------------------------------------------------------------------ the re-price
def test_reprice_appears_only_at_the_shot_plan_approval_point(t, eled):
    measured(p6(t))
    before = q(t, eled)
    assert "shotplan" not in before["films"][0]   # no approved plan yet: nothing to re-price
    _stills_ready(t)
    got = q(t, eled)
    f = got["films"][0]
    ap = approved_estimate(t)
    rates = json.loads(t.rates.read_text())
    est = cli._film_estimate(t.rec(), 1, rates, cfg={**FRAMES})
    sp = f["shotplan"]
    # the approved plans' jobs, each at the router's worst case, plus the decided (minimum plan's) reserve
    assert sp["worst_usd"] == pytest.approx(ap["worst_usd"] + est["reserve"]["usd"], abs=1e-4)
    assert (sp["shots"], sp["wan_shots"], sp["wan_clips"], sp["takes"]) == (ap["shots"], ap["wan_shots"],
                                                                          ap["wan_clips"], ap["takes"])
    assert sp["takes"] == est["takes"]   # the decided first pass's takes per Wan shot
    assert sp["fits"] and sp["cut"] == []
    # the decided figure and its sha are untouched: the re-price sits beside them
    for k in ("worst_usd", "figure_usd", "estimate_sha256"):
        assert f[k] == before["films"][0][k]
    line = makequote.film_line(f)
    assert "approved shot plans" in line and f"US${sp['worst_usd']:.2f}" in line


def test_reprice_within_the_decided_figure_reopens_nothing(t, eled):
    measured(p6(t))
    _stills_ready(t)
    got = q(t, eled)
    sp = got["films"][0]["shotplan"]
    d = decision(got, worst_usd=sp["worst_usd"] + 0.01)
    d["films"][0].pop("shotplan")   # decided before the approval point, on a figure that holds the re-price
    assert makequote.drift(d, got) == []
    assert makequote.refusal(got) is None


def test_reprice_above_the_decided_figure_reopens_g2(t, eled):
    measured(p6(t))
    before = q(t, eled)
    d = decision(before)   # decided at G2, before any shot plan existed
    _stills_ready(t)
    got = q(t, eled)
    sp = got["films"][0]["shotplan"]
    assert sp["worst_usd"] > d["films"][0]["worst_usd"] and sp["fits"]   # the fixture's plans add HD Wan clips
    reasons = makequote.drift(d, got)
    assert any("approved shot plans" in r and f"{sp['worst_usd']:g}" in r and f"{d['films'][0]['worst_usd']:g}" in r
               for r in reasons), reasons
    assert makequote.refusal(got) is None
    # the owner's re-decision records the re-price: the same quote no longer drifts
    assert makequote.drift(decision(got), got) == []


def test_reprice_over_the_caps_refuses_and_names_what_to_cut(t, eled, monkeypatch):
    measured(p6(t))
    _stills_ready(t)
    ok = q(t, eled)
    ap = approved_estimate(t)
    # a Modal title cap that holds no job of the approved plans, and a month CU cap with no room: nothing fits
    t.rates.write_text(json.dumps(rates_copy(modal_title_cap_usd=round(min(j["worst_usd"] for j in ap["jobs"]) / 2, 4))))
    monkeypatch.setattr(budget, "MONTH_CAP", 0.0)
    got = q(t, eled)
    sp = got["films"][0]["shotplan"]
    assert not sp["fits"] and sp["cut"]
    text = makequote.refusal(got)
    assert text and text.startswith(makequote.REFUSED)
    wan = [f"{sid}-{s['n']}" for sid in t.sids for s in shotplan.require_approved(t.fdir, sid)["shots"]
           if s["motion"] == "wan"]
    assert any(w in text for w in wan), text   # concrete: the Wan shots of the approved plans
    assert "\n" not in text
    # an over-cap re-price is a refusal, not a G2 re-decision
    assert not [r for r in makequote.drift(decision(ok), got) if "approved shot plans" in r]


def test_reprice_cut_list_makes_the_plans_fit_when_followed(t, eled, monkeypatch):
    """The cuts named are the Wan clips (most clips first, each shot keeping its still) until the remaining jobs fit:
    here the stills job and the reserve fit Modal, the film_clips job does not and Colab has no room."""
    measured(p6(t))
    _stills_ready(t)
    ap = approved_estimate(t)
    rates = json.loads(t.rates.read_text())
    reserve = cli._film_estimate(t.rec(), 1, rates, cfg={**FRAMES})["reserve"]["usd"]
    stills = sum(j["worst_usd"] for j in ap["jobs"] if j["kind"] == "stills")
    t.rates.write_text(json.dumps(rates_copy(modal_title_cap_usd=round(stills + reserve + 0.01, 4))))
    monkeypatch.setattr(budget, "MONTH_CAP", 0.0)
    sp = q(t, eled)["films"][0]["shotplan"]
    assert not sp["fits"]
    wan = [f"{sid}-{s['n']}" for sid in t.sids for s in shotplan.require_approved(t.fdir, sid)["shots"]
           if s["motion"] == "wan"]
    [cut] = sp["cut"]
    assert cut.startswith("drop the Wan clip of shot(s)") and all(w in cut for w in wan), sp["cut"]


# ------------------------------------------------------------------------------------------------ film-estimate
def test_film_estimate_shows_the_worst_case_with_the_minimum_for_information(t):
    measured(p6(t))
    from tests.test_cli import run
    code, out = run("film-estimate", "--root", t.root, "--film", "1", "--rates", t.rates)
    assert code == 0, out
    rates = json.loads(t.rates.read_text())
    est = cli._film_estimate(t.rec(), 1, rates, worst=True)
    worst = est["worst_usd"] + est["reserve"]["usd"]
    [ln] = [x for x in out.splitlines() if "worst case" in x]
    assert f"US${worst:.2f}" in ln and "for information" in ln and f"US${est['figure_usd']:.2f}" in ln


def test_film_estimate_without_the_marker_is_unchanged(t):
    measured(t)
    from tests.test_cli import run
    code, out = run("film-estimate", "--root", t.root, "--film", "1", "--rates", t.rates)
    assert code == 0, out
    assert "worst case" not in out


# ------------------------------------------------------------------------------------------------ make, on the pilot title
def _pilot(tmp_path):
    from tests._makeharness import FIXTURES, Harness
    frames = {k: v for k, v in json.loads((FIXTURES / "pilot-lantern-ferry" / "frames.json").read_text(
        encoding="utf-8")).items() if k != "closing"}
    return Harness(tmp_path, "pilot-lantern-ferry", ["en", "bn"], p4=True, real_caps=True, frames=frames, p6=True)


def _at_approval(h, row) -> bool:
    from eav.record import Record
    return makequote.approved_plans(Record.load(h.root), 1) is not None


def test_make_over_the_caps_builds_no_paid_job_and_names_the_cuts(tmp_path, monkeypatch):
    """The pilot title past its shot-plan approval, with a Modal title cap (the harness's own rates copy) that holds no
    approved job and no Colab room this month: make stops before any paid job, on the owner, with the cuts and exit 3;
    a re-run with nobody acting prints the identical wait."""
    from eav import make
    from eav.record import Record
    h = _pilot(tmp_path)
    rows = h.drive(max_runs=60, stop=lambda r: _at_approval(h, r))
    assert _at_approval(h, rows[-1]), [r["next"][:80] for r in rows]
    rates = json.loads(h.rates.read_text())
    rates["modal_title_cap_usd"] = 0.01
    h.rates.write_text(json.dumps(rates))
    monkeypatch.setattr(budget, "MONTH_CAP", 0.0)
    exits, real_run = [], make.run

    def run(*a, **k):
        res = real_run(*a, **k)
        exits.append(res["exit"])
        return res
    monkeypatch.setattr(make, "run", run)
    more = h.drive(max_runs=10, stop=lambda r: r["next"].startswith(makequote.REFUSED))
    last = more[-1]
    assert last["next"].startswith(makequote.REFUSED), [r["next"][:120] for r in more]
    assert (last["stage"], last["gate"], last["waiting_on"]) == ("film", None, "owner") and exits[-1] == 3
    assert "cut:" in last["next"] and "\n" not in last["next"] and "Next:" not in last["next"]
    rec = Record.load(h.root)
    assert not [j for j in cli._jobs(rec) if j["kind"] in ("stills", "film_clips")]   # no paid job was built
    again = h.step()
    assert again["next"] == last["next"] and exits[-1] == 3
