"""P6 root ruling (F6): the quote the owner decides is an upper bound on what the router can reserve. On a P6-aware title
(`make/p6_aware`) the Modal figure of the whole-run quote prices every planned film job at the worst case modal-request
reserves for it (modal_run.plan of the job as the build writes it), the R1-minimum plan's figure is shown for information
only, the cap check ("fits") is against the worst case, and a quote taken after spending subtracts the film's own
pending and settled Modal rows (cli._film_modal_usd) so a re-quote never counts them twice. A title without the marker
keeps today's numbers (every committed golden and frozen pin walks such a title). No network, no spend."""
import json
from pathlib import Path

import pytest

from eav import budget, cli, colab_jobs, filmestimate, make, makequote, modal_run, orchestrate
from eav.budget import Ledger
from eav.record import Record

from tests.test_makequote import FRAMES, NOW, eled, q, rates_copy, t   # noqa: F401 (fixtures)
from tests.test_orchestrate import _stills_ready

RATES = rates_copy()
MONTH = NOW.strftime("%Y-%m")


def _sp(sid, n=6, wan_at=None, wan_s=4.5, res="896x512"):
    """A scene of n 5 s glide shots; shot wan_at a Wan shot of wan_s seconds at `res`."""
    shots, t0 = [], 0.0
    for i in range(1, n + 1):
        d = wan_s if i == wan_at else 5.0
        shots.append({"n": i, "start": round(t0, 3), "end": round(t0 + d, 3), "motion": "wan" if i == wan_at else "glide",
                      "wan_res": res if i == wan_at else None, "transition_in": "cut"})
        t0 += d
    return {"scene_id": sid, "shots": shots, "seconds": t0}


GLIDES_ONLY = {"f01s001": _sp("f01s001"), "f01s002": _sp("f01s002", n=4)}               # no Wan clip priced (the pilot's case)
WITH_WAN = {"f01s001": _sp("f01s001", wan_at=3), "f01s002": _sp("f01s002", n=4, wan_at=2)}


# ------------------------------------------------------------------------------------------------ the built job's worst case
class _Built:
    def __init__(self, tmp_path):
        self.root = tmp_path / "rec"
        self.record = Record.create(self.root, "garden-book", {"x": 1})
        self.ledger = Ledger(tmp_path / "ledger.json")
        self.out = self.root / "jobs"
        self.out.mkdir()
        self.art = tmp_path / "art"
        self.art.mkdir()
        self.n = 0

    def worst(self, kind, spec):
        """The worst case orchestrate.choose_route admits and modal-request reserves for the job the build writes."""
        self.n += 1
        r = colab_jobs.build_job(kind, self.record, {"job_id": f"probe-{self.n}", **spec}, self.ledger, RATES, self.out,
                                 month=MONTH)
        job = {"kind": kind, "notebook": r["notebook"], "inputs_zip": r["inputs_zip"], "manifest": r["manifest"]}
        return orchestrate.forecast_usd(job, RATES)

    def png(self, name):
        (self.art / name).write_bytes(b"png-" + name.encode())
        return name

    def stills_spec(self, images):
        return {"items": [{"key": f"s{i:02d}", "prompt": "a quiet lamp on a table", "seed": i} for i in range(images)]}

    def clips_spec(self, est_plans, takes):
        """The film_clips spec of the plans' Wan chains (take 2 from the same still) and glide depth stills."""
        items, depth = [], []
        for sid in sorted(est_plans):
            for s in est_plans[sid]["shots"]:
                key = f"{sid}-{s['n']}".lower()
                if s["motion"] != "wan":
                    depth.append(self.png(f"{key}.png"))
                    continue
                w, h = (int(x) for x in s["wan_res"].split("x"))
                clips = filmestimate._shots(est_plans[sid], "896x512")[s["n"] - 1][3]
                for t in range(1, takes + 1):
                    chain = key if t == 1 else f"{key}-t2"
                    img = self.png(f"{key}.png")
                    for k in range(clips):
                        items.append({"key": chain if k == 0 else f"{chain}-c{k}", "image": img if k == 0 else None,
                                      "continue_from": None if k == 0 else (chain if k == 1 else f"{chain}-c{k - 1}"),
                                      "seed": 1, "prompt": "a lamp, static camera", "width": w, "height": h})
        return {"art_dir": str(self.art), "items": items, "depth_stills": depth}


@pytest.mark.parametrize("plans", [GLIDES_ONLY, WITH_WAN], ids=["no-wan-clips-priced", "wan-clips"])
def test_planned_worst_case_is_what_the_router_reserves_for_the_built_jobs(tmp_path, plans):
    """Each planned job's worst_usd is the worst case modal_run.plan gives the job the build writes for that plan (the
    figure orchestrate.choose_route admits and modal-request reserves), including a plan with no Wan clip priced (the
    film_clips job is then depth maps only). Fails if the quote's bound is the job's estimate instead."""
    est = filmestimate.estimate(plans, RATES, candidates=1, takes=2, worst=True)
    stills = [j for j in est["jobs"] if j["kind"] == "stills"]
    clips = [j for j in est["jobs"] if j["kind"] == "film_clips"]
    assert len(stills) == 1 and len(clips) == 1
    b = _Built(tmp_path)
    built_stills = b.worst("stills", b.stills_spec(est["shots"]))
    built_clips = b.worst("film_clips", b.clips_spec(plans, est["takes"]))
    assert stills[0]["worst_usd"] == pytest.approx(built_stills, abs=1e-6)
    assert clips[0]["worst_usd"] == pytest.approx(built_clips, abs=1e-6)
    assert est["worst_usd"] == pytest.approx(built_stills + built_clips, abs=1e-4)
    assert est["worst_usd"] > est["usd"]   # the router's worst case is above the estimate (timeout margins)
    if plans is GLIDES_ONLY:
        assert est["wan_clips"] == 0


def test_worst_flag_leaves_the_estimate_and_its_sha_unchanged():
    for plans in (GLIDES_ONLY, WITH_WAN):
        plain = filmestimate.estimate(plans, RATES, candidates=1)
        full = filmestimate.estimate(plans, RATES, candidates=1, worst=True)
        assert filmestimate.without_worst(full) == plain
        assert filmestimate.sha256(filmestimate.without_worst(full)) == filmestimate.sha256(plain)
        assert "worst_usd" not in plain and all("worst_usd" not in j for j in plain["jobs"])


# ------------------------------------------------------------------------------------------------ the quote
def p6(t):
    """Mark the title P6-aware, as make's first run journals it."""
    t.rec().event(*make.P6_AWARE_EVENT, {})
    return t


def measured(t):
    for sid in t.sids:
        t.timing(sid)
    return t


def router_bound(q, t):
    """What the router would reserve at most for every planned film job that goes on Modal, plus the reserve on Modal:
    the planned jobs' worst cases, recomputed here from the estimate."""
    rates = json.loads(t.rates.read_text())
    total = 0.0
    for f in q["films"]:
        est = cli._film_estimate(t.rec(), f["film"], rates, cfg={**FRAMES}, worst=True)
        total += sum(j["worst_usd"] for j in est["jobs"])
    return total


def test_p6_decided_modal_figure_bounds_every_reservation_of_the_plan(t, eled):
    measured(p6(t))
    got = q(t, eled)
    [f] = got["films"]
    assert f["basis"] == "measured" and f["priced"]
    rates = json.loads(t.rates.read_text())
    est = cli._film_estimate(t.rec(), 1, rates, cfg={**FRAMES}, worst=True)
    assert est["wan_clips"] == 0   # the fixture's R1-minimum plan prices no Wan clip: the pilot's case
    bound = router_bound(got, t)
    assert got["modal"]["usd"] >= bound - 1e-6 and got["modal"]["fits"]
    assert f["worst_usd"] == pytest.approx(est["worst_usd"] + est["reserve"]["usd"], abs=1e-4)
    # any reservation the router would make for one of the plan's jobs is inside the decided figure
    assert all(j["worst_usd"] <= got["modal"]["usd"] + 1e-9 for j in est["jobs"])
    # the R1-minimum figure is kept, for information, with the sha film-estimate binds
    assert f["figure_usd"] == est["figure_usd"] and f["estimate_sha256"] == filmestimate.sha256(
        filmestimate.without_worst(est))
    assert got["modal"]["minimum_usd"] < got["modal"]["usd"]
    lines = makequote.text_lines(got)
    assert any("worst case" in ln and "for information" in ln for ln in lines if ln.startswith("Film 1")), lines
    assert any(ln.startswith("Modal:") and "worst case" in ln and "for information" in ln for ln in lines), lines


def test_p6_cap_check_is_against_the_worst_case(t, eled):
    """A title cap between the minimum plan and the worst case: the minimum fits, the worst case does not."""
    measured(p6(t))
    first = q(t, eled)
    cap = round((first["modal"]["minimum_usd"] + router_bound(first, t)) / 2, 4)   # under the jobs' worst case
    t.rates.write_text(json.dumps(rates_copy(modal_title_cap_usd=cap)))
    got = q(t, eled)
    assert got["modal"]["minimum_usd"] <= cap < first["modal"]["usd"]
    # the jobs whose worst case does not fit the cap go to Colab, as the router routes them, and Modal stays in the cap
    assert got["films"][0]["split"]["colab_jobs"] >= 1 and got["modal"]["usd"] <= cap + 1e-9
    # at the minimum plan every job would have fitted Modal: the pre-P6 check would have passed the cap
    rates = json.loads(t.rates.read_text())
    est = cli._film_estimate(t.rec(), 1, rates, cfg={**FRAMES})
    assert filmestimate.split(est, cap)["colab_jobs"] == 0


def test_without_the_marker_the_quote_keeps_its_numbers(t, eled):
    measured(t)
    got = q(t, eled)
    [f] = got["films"]
    rates = json.loads(t.rates.read_text())
    est = cli._film_estimate(t.rec(), 1, rates, cfg={**FRAMES})
    sp = filmestimate.split(est, rates_copy()["modal_title_cap_usd"])
    assert "worst_usd" not in f and "minimum_usd" not in got["modal"] and "own_spent" not in got["modal"]
    assert f["split"] == sp
    assert got["modal"]["usd"] == round(sp["modal_usd"] + sp["reserve_on_modal_usd"], 4)
    assert not any("worst case" in ln for ln in makequote.text_lines(got))


def _spend_own_stills(t, usd, status="pending"):
    """The film's own stills job built (film-wide id) and a Modal row of `usd` recorded for it."""
    job = t.job("stills", None, job_id=orchestrate._film_job_id(t.slug, "stills", 1), scenes=t.sids)
    Ledger(t.ledger).record_modal_spend(MONTH, job, usd, 0.0 if status == "pending" else 100.0, status,
                                        "2026-12-02T09:00:00+00:00")
    return job


@pytest.mark.parametrize("status", ["pending", "ok"])
def test_p6_requote_after_spend_subtracts_the_films_own_jobs(t, eled, status):
    measured(p6(t))
    _stills_ready(t)
    before = q(t, eled)
    w = before["modal"]["usd"]
    spent = round(w / 3, 4)
    _spend_own_stills(t, spent, status)
    assert cli._film_modal_usd(t.rec(), Ledger(t.ledger), "film-01") == pytest.approx(spent)
    after = q(t, eled)
    m = after["modal"]
    assert m["title_spent"] == pytest.approx(spent) and m["own_spent"] == pytest.approx(spent)
    assert m["usd"] == pytest.approx(w - spent, abs=1e-4)          # the initial quote minus spent + pending
    assert m["title_spent"] + m["usd"] == pytest.approx(w, abs=1e-4)   # never counted twice
    assert after["films"][0]["split"] == before["films"][0]["split"]   # the jobs that ran on Modal are not re-routed
    assert after["films"][0]["worst_usd"] == before["films"][0]["worst_usd"] and m["fits"]
    # the owner decided this quote, the re-price of the approved shot plans included (F6 second half: make-quote --record
    # binds `shotplan` too); spending on the film's own jobs then changes no film figure
    d = {"films": [{k: f[k] for k in ("film", "basis", "priced", "estimate_sha256", "figure_usd", "figure_cu",
                                      "worst_usd", "shotplan") if k in f} for f in before["films"]]}
    assert after["films"][0]["shotplan"]["worst_usd"] == before["films"][0]["shotplan"]["worst_usd"]
    assert not [r for r in makequote.drift(d, after) if "film" in r]


def test_p6_requote_never_goes_negative(t, eled):
    measured(p6(t))
    _stills_ready(t)
    w = q(t, eled)["modal"]["usd"]
    _spend_own_stills(t, round(w + 1.0, 4), "ok")
    m = q(t, eled)["modal"]
    assert m["usd"] == 0.0 and m["own_spent"] == pytest.approx(w + 1.0)


def test_p6_other_spend_still_counts(t, eled):
    """Only the film's own jobs are subtracted: another job of the title (not a film GPU job) still counts."""
    measured(p6(t))
    _stills_ready(t)
    w = q(t, eled)["modal"]["usd"]
    other = t.job("stills", None, job_id="the-garden-stills-probe", scenes=t.sids)
    path = t.root / "record.json"   # the job is the title's but no film's: no job_target names a film for it
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["events"] = [e for e in doc["events"]
                     if not (e["stage"] == "cli" and e["result"] == "job_target" and e["detail"]["job_id"] == other)]
    path.write_text(json.dumps(doc), encoding="utf-8")
    Ledger(t.ledger).record_modal_spend(MONTH, other, 0.5, 100.0, "ok", "2026-12-02T09:00:00+00:00")
    m = q(t, eled)["modal"]
    assert m["own_spent"] == 0.0 and m["title_spent"] == pytest.approx(0.5) and m["usd"] == pytest.approx(w, abs=1e-4)


def test_p6_drift_on_a_higher_worst_case(t, eled):
    measured(p6(t))
    got = q(t, eled)
    films = [{k: f[k] for k in ("film", "basis", "priced", "estimate_sha256", "figure_usd", "figure_cu", "worst_usd")}
             for f in got["films"]]
    base = {"source_sha256": got["source_sha256"], "credits": got["eleven"]["credits"], "langs": ["en"], "films": films}
    assert makequote.drift(base, got) == []
    lower = {**base, "films": [{**films[0], "worst_usd": films[0]["worst_usd"] - 0.5}]}
    assert any("worst_usd" in r and "exceeds the decided" in r for r in makequote.drift(lower, got))
    none = {**base, "films": [{k: v for k, v in films[0].items() if k != "worst_usd"}]}
    assert any("worst_usd" in r for r in makequote.drift(none, got))


def test_p6_owner_record_binds_the_worst_case(t, eled):
    measured(p6(t))
    t.config(**FRAMES)
    from tests.test_cli import run
    led = t.ledger.parent / "elevenlabs-ledger.json"
    code, out = run("make-quote", "--root", t.root, "--rates", t.rates, "--eleven-ledger", led)
    assert code == 0, out
    sha = next(ln.split()[-1] for ln in out.splitlines() if ln.startswith("Quote sha256"))
    code, out = run("make-quote", "--root", t.root, "--rates", t.rates, "--eleven-ledger", led, "--record", "--sha",
                       sha, "--by", "owner", "--quote", "yes", "--accept-incomplete")
    assert code == 0, out
    d = makequote.decided(t.rec())
    now = json.loads((t.root / "make" / "quote.json").read_text())
    assert d["films"][0]["worst_usd"] == now["films"][0]["worst_usd"] and d["modal_usd"] == now["modal"]["usd"]


def test_p6_paid_music_is_priced_at_the_router_worst_case(t, eled, tmp_path):
    """A confirmed ace-step arc's music jobs are routed and priced at their worst case too; the score keeps its estimate
    (usd, cu) and carries worst_usd, and a higher worst_usd than the decided one reopens G2."""
    from eav import scorearc
    from tests.test_film_consumers import confirmed_title
    confirmed_title(p6(t), eled, score_arc="ace-step")
    got = makequote.quote(t.root, ["en"], t.rates, eleven_ledger=eled, config={"closing": "Thus ends the tale."}, now=NOW)
    score = got["inputs"]["score"]
    arc = makequote.makeinputs.resolved(t.rec(), t.root, "score_arc")
    jobs = scorearc.music_jobs(arc, cli._plan(t.rec()), json.loads(t.rates.read_text()), worst=True)
    assert jobs and score["usd"] == round(sum(j["usd"] for j in jobs), 4)
    # the music kind's worst case is modal_run.modal_cost on its GPU rate: it can sit below the estimate, and it is still
    # exactly what modal-request reserves (and the most the ledger records) for the job
    assert score["worst_usd"] == round(sum(j["worst_usd"] for j in jobs), 4)
    b = _Built(tmp_path)   # each one is what the router reserves for the music job the build writes for that scene
    specs = [scorearc.music_spec(arc, sc["scene_id"], sc["seconds"]) for sc in scorearc._scenes(cli._plan(t.rec()))]
    specs = [sp for sp in specs if sp is not None]
    assert len(specs) == len(jobs)
    for job, spec in zip(jobs, specs):
        assert job["worst_usd"] == pytest.approx(b.worst("music", spec), abs=1e-6)
    assert score["split"]["modal_usd"] == pytest.approx(sum(j["worst_usd"] for j in jobs), abs=1e-4)
    films_worst = sum(f["worst_usd"] for f in got["films"])
    assert got["modal"]["worst_usd"] == pytest.approx(films_worst + score["split"]["modal_usd"], abs=1e-3)
    was = {**score, "worst_usd": score["worst_usd"] - 0.1}
    assert any("score.worst_usd" in r for r in makequote._input_drift({"score": was}, got["inputs"]))
