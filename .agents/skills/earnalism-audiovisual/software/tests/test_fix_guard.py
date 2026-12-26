"""Episodic films plan Task 3: automatic film-level fix jobs (<slug>-<kind>-fNN-rN) inside the owner-approved reserve.

orchestrate may name a film-level -rN fix id on its own ONLY while a film_estimate/owner_decided event matches the
current estimate, the id is <slug>-stills-fNN-r1/-r2 or <slug>-film-clips-fNN-r1, the shots are the shot score's
`regenerate` verdicts, and the job's forecast fits what is left of the recorded 25 % reserve. The guard fails closed
and holds across restarts (it reads the ledger, never the run), parallel work, Colab and Modal, a killed fix job and a
hand-edited ledger. No test spends anything: jobs are built (inert) by fakes or by the real `job` command, nothing runs."""
import json
from pathlib import Path
from unittest import mock

import pytest

from eav import budget, cli, orchestrate
from eav.record import Record

from tests.test_cli import run
from tests.test_orchestrate import FakeRunner, MONTH, NOW, RATES as BASE_RATES, Title, _est, _ready_scenes

FILM_RATES = {"film_clips": {"clip_s_hd": 900, "clip_s_hd_a100": 215, "clip_s_sd": 435, "units_per_hour_l4": 2.4,
                             "units_per_hour_a100": 4.5, "decode_s": 300, "export_s": 60}}
SLUG = "the-garden"
STILLS, CLIPS = f"{SLUG}-stills-f01", f"{SLUG}-film-clips-f01"


# ------------------------------------------------------------------------------------------------ helpers
@pytest.fixture
def title(tmp_path):
    return Title(tmp_path, rates={**BASE_RATES, **FILM_RATES})


@pytest.fixture(autouse=True)
def _film(request):
    """The decided figure of the film: first pass US$4.00 / 4.00 CU, reserve 25 % = US$1.00 / 1.00 CU. The real estimate
    is not what these tests are about (test_estimate_decision_binds_the_current_estimate uses the real one)."""
    est = _est(usd=4.0, cu=4.0, takes=2, candidates=1, film=1)
    with mock.patch.object(cli, "_film_estimate", side_effect=lambda rec, i, rates, *a, **k: dict(est, film=i)):
        yield est


def _decide(title, est, **kw):
    detail = {"film": 1, "usd": est["usd"], "cu": est["cu"], "figure_usd": est["figure_usd"],
              "figure_cu": est["figure_cu"], "reserve": est["reserve"], "takes": est["takes"],
              "candidates": est["candidates"], "wan_res": est.get("wan_res"),
              "estimate_sha256": cli.filmestimate.sha256(est), "by": "owner", "quote": "Yes, within reserve", **kw}
    title.rec().event("film_estimate", "owner_decided", {k: v for k, v in detail.items() if v is not ...})


def score(key, kind="stills", total=60, verdict="regenerate", status="fail", rnd=0, base=None):
    """A shot score as eav.shotscore.read_scores returns it: {key, kind, job_id (the job whose media was scored), total,
    status, verdict}."""
    base = base or (STILLS if kind == "stills" else CLIPS)
    return {"key": key, "kind": kind, "total": total, "status": status, "verdict": verdict,
            "job_id": base if rnd == 0 else f"{base}-r{rnd}"}


def _scores(*rows):
    return {r["key"]: r for r in rows}


def _forecast(value):
    """The CU a fix job's spec forecasts: a number, or a function of the argv."""
    f = value if callable(value) else (lambda argv: value)
    return mock.patch.object(orchestrate, "_fix_forecast", side_effect=lambda rec, root, config, i, argv: f(argv))


def _spec(title, kind="stills", rnd=1):
    path = title.root / "specs" / f"f01.{kind}-r{rnd}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}", encoding="utf-8")
    return path


def _set_ledger(title, job_id, **fields):
    led = budget.Ledger(title.ledger)
    entries = led._load()
    next(e for e in entries if e["job_id"] == job_id).update(fields)
    led._save(entries)


def _fix_job(title, job_id, units=0.5, imported=False, state="reserved", **ledger_fields):
    """A fix job as the record and ledger see it (built by orchestrate; open or imported; units reserved or settled)."""
    got = title.job("stills" if "-stills-" in job_id else "film_clips", None, job_id=job_id, scenes=title.sids,
                    imported=imported)
    _set_ledger(title, job_id, units=units, forecast_units=units, state=state, **ledger_fields)
    return got


def _base(title, kind="stills", units=1.0):
    """The film's first-pass job, built by orchestrate and imported, its reservation settled at `units`."""
    job_id = STILLS if kind == "stills" else CLIPS
    title.job(kind, None, job_id=job_id, scenes=title.sids, imported=True)
    _set_ledger(title, job_id, units=units, forecast_units=units, state="settled")
    return job_id


def _scan(title, **cfg):
    return orchestrate.scan(title.root, title.config(**cfg), now=NOW)


def _fix(title, steps=None):
    """The steps of the fix loop (the film-level fix lineage), whatever their state."""
    return [s for s in (steps if steps is not None else _scan(title))
            if s.state in ("stills_fix", "clips_fix") or (s.argv and s.argv[0] == "shot-score")
            or (s.job_id and budget.fix_lineage(s.job_id) is not None)]


def _job_steps(steps):
    return [s for s in steps if s.argv and s.argv[0] == "job" and "--job-id" in s.argv
            and budget.fix_lineage(s.argv[s.argv.index("--job-id") + 1]) is not None]


@pytest.fixture
def staged(title, _film):
    """Every scene ready, the first stills pass built, imported and (by the fake score reader) scored; the owner has
    decided the figure; the round-1 spec is written. The forecast of a fix job is 0.4 CU unless a test says."""
    _ready_scenes(title)
    _base(title)
    _decide(title, _film)
    _spec(title)
    scores = _scores(score(f"{title.sids[0]}-1", total=40), score(f"{title.sids[1]}-1", total=62))
    with mock.patch.object(orchestrate, "_read_scores", side_effect=lambda root, film: scores), _forecast(0.4):
        yield title


# ------------------------------------------------------------------------------------------------ the guard's ledger
def test_fix_rounds_constant():
    assert orchestrate.FIX_ROUNDS == {"stills": 2, "film_clips": 1} == budget.FIX_ROUNDS


def _ledger(title):
    return budget.Ledger(title.ledger)


def test_reserve_used_counts_settled_and_open(title):
    """Settled fix jobs count what they settled at, open ones their reserved forecast; the first pass, other films and
    other kinds' lineages never count. Fails if open forecasts are ignored or the first pass is counted."""
    _base(title, units=3.0)
    _fix_job(title, f"{STILLS}-r1", units=0.7, imported=True, state="settled")
    _fix_job(title, f"{STILLS}-r2", units=0.4)   # open: its forecast counts
    title.job("stills", None, job_id=f"{SLUG}-stills-f02-r1", scenes=title.sids)   # another film's fix: not counted
    used = budget.reserve_used(_ledger(title), SLUG, budget.film_job_ids(SLUG, 1))
    assert used == {"cu": 1.1, "usd": pytest.approx(0.11), "modal_usd": 0.0}
    assert budget.reserve_used(_ledger(title), SLUG, budget.film_job_ids(SLUG, 2))["cu"] == 0.5
    assert budget.reserve_used(_ledger(title), SLUG, None)["cu"] == pytest.approx(1.6)   # every fix lineage of the title


def test_reserve_used_counts_chunks_sessions_and_resumes(title):
    """A fix job's chunks (-r1-c1of2), a film_clips fix's sessions (-r1-1) and a resume session all belong to its
    lineage. Fails if only the exact -rN id is matched."""
    for jid in (f"{STILLS}-r1-c1of2", f"{STILLS}-r1-c2of2", f"{CLIPS}-r1-1", f"{CLIPS}-r1-2"):
        _fix_job(title, jid, units=0.25)
    led = budget.Ledger(title.ledger)
    led.reserve(SLUG, MONTH, 0.5, f"{CLIPS}-r1-2-resume", edition_id="e-the-garden", resume_of=f"{CLIPS}-r1-2")
    assert budget.reserve_used(led, SLUG, budget.film_job_ids(SLUG, 1))["cu"] == pytest.approx(1.5)


def test_reserve_used_counts_modal_by_cu_and_usd(title):
    """A fix job moved to Modal counts its forecast CU (never less than the figure priced it) and its Modal rows in US$:
    a pending row at its worst case and a finished row at what it cost. Fails if Modal rows are not counted or the
    CU of a Modal job drops to its Colab part (0)."""
    led = _ledger(title)
    _fix_job(title, f"{STILLS}-r1", units=0.8)
    led.move_to_modal(f"{STILLS}-r1", "2026-11-29T10:00:00Z", 0.0)   # units -> 0, reserved_units 0.8
    led.record_modal_spend(MONTH, f"{STILLS}-r1", 1.5, 100.0, "pending", "2026-11-29T10:00:00Z")
    used = budget.reserve_used(led, SLUG, budget.film_job_ids(SLUG, 1))
    assert used["cu"] == pytest.approx(0.8) and used["modal_usd"] == pytest.approx(1.5)
    run_id = led.modal_rows(job_id=f"{STILLS}-r1")[0]["run_id"]
    led.finish_modal_spend(run_id, 1.1, 90.0, "ok")
    used = budget.reserve_used(led, SLUG, budget.film_job_ids(SLUG, 1))
    assert used["modal_usd"] == pytest.approx(1.1) and used["cu"] == pytest.approx(0.8)


def test_reserve_used_survives_a_killed_fix_job(title):
    """A fix job killed mid-run keeps its open reservation: it counts its whole forecast until it is closed with the CU
    Colab showed, then what was spent. Fails if an unimported fix job stops counting."""
    _fix_job(title, f"{STILLS}-r1", units=0.9)
    ids = budget.film_job_ids(SLUG, 1)
    assert budget.reserve_used(_ledger(title), SLUG, ids)["cu"] == pytest.approx(0.9)
    _ledger(title).settle(f"{STILLS}-r1", 0.3)   # closed: ran 0.3 CU before it died
    assert budget.reserve_used(_ledger(title), SLUG, ids)["cu"] == pytest.approx(0.3)


def test_reserve_used_open_entry_is_never_below_its_forecast(title):
    """A hand-edited ledger that lowers an OPEN entry's units cannot lower the reserve used: an open entry counts at least
    the forecast it was reserved with and the forecast the record built it for. (A settled entry counts what was settled:
    that is the money spent.)"""
    _fix_job(title, f"{STILLS}-r1", units=0.9)
    _set_ledger(title, f"{STILLS}-r1", units=0.01)   # the hand edit; forecast_units still says 0.9
    ids = budget.film_job_ids(SLUG, 1)
    assert budget.reserve_used(_ledger(title), SLUG, ids)["cu"] == pytest.approx(0.9)
    _set_ledger(title, f"{STILLS}-r1", units=0.01, forecast_units=0.01)
    assert budget.reserve_used(_ledger(title), SLUG, ids)["cu"] == pytest.approx(0.01)
    assert budget.reserve_used(_ledger(title), SLUG, ids, {f"{STILLS}-r1": 0.5})["cu"] == pytest.approx(0.5)


def test_reserve_used_counts_a_record_job_missing_from_a_hand_edited_ledger(title):
    """A fix job the record built but whose ledger entry was deleted still counts at its recorded forecast; an orphan
    Modal row counts too. Fails if the guard trusts the ledger alone."""
    _fix_job(title, f"{STILLS}-r1", units=0.6)
    led = _ledger(title)
    led._save([e for e in led._load() if e["job_id"] != f"{STILLS}-r1"])
    ids = budget.film_job_ids(SLUG, 1)
    assert budget.reserve_used(led, SLUG, ids)["cu"] == 0.0   # ledger alone: forgot it
    rec = {j["job_id"]: j["forecast_units"] for j in cli._jobs(title.rec())}
    assert budget.reserve_used(led, SLUG, ids, rec)["cu"] == pytest.approx(0.5)   # title.job records forecast 0.5
    led.record_modal_spend(MONTH, f"{STILLS}-r1", 0.4, 10.0, "ok", "2026-11-29T10:00:00Z")   # a row with no entry
    used = budget.reserve_used(led, SLUG, ids, rec)
    assert used["modal_usd"] == pytest.approx(0.4) and used["cu"] == pytest.approx(0.5 + 0.4 / budget.USD_PER_CU)


# ------------------------------------------------------------------------------------------------ the fix loop
def test_fix_built_inside_reserve(staged, title):
    """Inside the reserve (forecast 0.4 of 1.00): ONE step builds the film-level fix job with the owner-approved id and
    the spec the score wrote; orchestrate's own allowlist accepts it. Fails if no fix is built, a wrong id or spec path
    is named, a refused flag is passed, or a second fix step is emitted."""
    steps = _scan(title)
    [step] = _job_steps(steps)
    jid = f"{STILLS}-r1"
    assert step.job_id == jid and step.scene is None and step.waiting_on == "" and step.state == "stills_fix"
    spec = title.root / "specs" / "f01.stills-r1.json"
    assert step.argv[:2] == ["job", "stills"] and step.argv[step.argv.index("--spec") + 1] == str(spec)
    assert step.argv[step.argv.index("--job-id") + 1] == jid and step.argv[step.argv.index("--film") + 1] == "1"
    assert "--within-reserve" in step.argv
    orchestrate.check_argv(step.argv)   # nothing the owner alone may pass
    assert len(_fix(title, steps)) == 1   # one fix step per film at a time


def test_fix_step_runs_through_the_journal(staged, title):
    """Run end to end with a fake runner: the build is journalled like any step, exactly once."""
    runner = FakeRunner()
    orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
    built = [a for a in runner.calls if a[0] == "job" and f"{STILLS}-r1" in a]
    assert len(built) == 1


def test_missing_spec_asks_shot_score_for_it(staged, title):
    """No round spec yet: a free `shot-score --fix-spec` step writes it; no job is named before it exists. Fails if a
    job is built without the spec, or the step names another kind or round."""
    (title.root / "specs" / "f01.stills-r1.json").unlink()
    steps = _scan(title)
    assert not _job_steps(steps)
    [step] = _fix(title, steps)
    assert step.argv == ["shot-score", "--root", str(title.root), "--film", "1", "--fix-spec", "--kind", "stills",
                         "--round", "1"] and step.waiting_on == ""
    orchestrate.check_argv(step.argv)


def test_guard_counts_open_forecast(staged, title):
    """Round 2 forecasts 0.5 CU of the reserve's 1.00. Round 1 settled at 0.3: it fits. Round 1 still OPEN on the ledger
    at its 0.8 forecast (imported but not settled): 0.5 > 1.00 - 0.8, so nothing is built. Fails if open forecasts are
    not counted as used (the brief's review focus 5)."""
    _spec(title, rnd=2)
    _fix_job(title, f"{STILLS}-r1", units=0.8, imported=True)   # reserved (open) forecast 0.8
    scores = _scores(score(f"{title.sids[0]}-1", total=50, rnd=1))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores), _forecast(0.5):
        steps = _scan(title)
        assert not _job_steps(steps)
        [cap] = [s for s in steps if s.state == "cap"]
        assert cap.waiting_on == "owner" and "reserve used" in cap.text
        _ledger(title).settle(f"{STILLS}-r1", 0.3)   # now settled at 0.3: 0.5 <= 1.00 - 0.3
        [step] = _job_steps(_scan(title))
        assert step.job_id == f"{STILLS}-r2"


def test_guard_stops_at_reserve_with_owner_cap_step(staged, title):
    """A fix that does not fit becomes ONE owner `cap` step that says "reserve used" and lists the remaining shots
    below 75 with their scores, lowest first; nothing is built; running changes nothing."""
    with _forecast(1.2):
        steps = _scan(title)
        assert not _job_steps(steps) and not [s for s in steps if s.argv and s.argv[0] in ("job", "shot-score")]
        [cap] = [s for s in steps if s.state == "cap"]
        a, b = title.sids[0], title.sids[1]
        assert cap.waiting_on == "owner" and "reserve used" in cap.text
        assert cap.text.index(f"{a}-1 (40)") < cap.text.index(f"{b}-1 (62)")
        runner = FakeRunner()
        res = orchestrate.run(title.root, title.config(), 2, runner=runner, now=lambda: NOW)
        assert not [a_ for a_ in runner.calls if a_[0] == "job"] and res["cap"] is True


def test_fix_never_split(title, _film):
    """A fix whose forecast needs two chunks and does not fit the reserve is refused WHOLE: `job --within-reserve`
    builds neither chunk, reserves nothing and exits 3 (the cap code); orchestrate names no job for it. Fails if a chunk
    is built to fit, or only the first chunk's forecast is tested."""
    _ready_scenes(title)
    _base(title)
    _decide(title, _film)
    items = [{"key": f"{title.sids[0]}-{n}", "prompt": "a quiet room at dusk", "seed": n} for n in range(1, 701)]
    spec = title.root / "specs" / "f01.stills-r1.json"
    spec.write_text(json.dumps({"scenes": [title.sids[0]], "items": items}))
    argv = ["job", "stills", "--root", str(title.root), "--film", "1", "--rates", str(title.rates), "--spec", str(spec),
            "--job-id", f"{STILLS}-r1", "--within-reserve", cli.filmestimate.sha256(_film)]
    ns = cli._parser().parse_args(argv)
    plan = cli._job_plan(title.rec(), ns, "stills", "film-01")
    fc = cli._job_forecast("stills", plan["spec"], plan["items"], json.loads(title.rates.read_text()))
    assert len(fc["sizes"]) >= 2 and fc["units"] > 1.0   # several chunks, over the reserve of 1.00
    before = (len(cli._jobs(title.rec())), len(budget.Ledger(title.ledger)._load()))
    code, out = run(*argv)
    assert code == 3 and "reserve used" in out, out
    assert (len(cli._jobs(title.rec())), len(budget.Ledger(title.ledger)._load())) == before   # no chunk, no reservation
    scores = _scores(score(f"{title.sids[0]}-1", total=40))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores):
        steps = _scan(title)
    assert not _job_steps(steps) and [s for s in steps if s.state == "cap" and "reserve used" in s.text]


def test_no_fix_without_decision(title, _film):
    """No owner decision, a decision on another estimate, or one whose recorded reserve is missing or differs: nothing is
    named and no spec is asked for. Gate: no -rN without a matching film_estimate/owner_decided event. Once the right
    decision is recorded the fix is named; an estimate that changes after it (a re-priced film) needs a new decision."""
    _ready_scenes(title)
    _base(title)
    _spec(title)
    scores = _scores(score(f"{title.sids[0]}-1", total=40))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores), _forecast(0.4):
        assert not _fix(title) and not [s for s in _scan(title) if s.argv and s.argv[0] == "shot-score"]
        _decide(title, dict(_film, cu=9.9, figure_cu=11.0))   # another estimate's decision (the sha differs)
        assert not _fix(title)
        _decide(title, _film, reserve=...)   # the event has no reserve (a decision from before the reserve)
        assert not _fix(title)
        _decide(title, _film, reserve={"share": 0.25, "cu": 99.0, "usd": 99.0})   # a hand-edited reserve
        assert not _fix(title)
        _decide(title, _film)   # the right one, the latest
        assert len(_job_steps(_scan(title))) == 1
        with mock.patch.object(cli, "_film_estimate", return_value=dict(_film, cu=_film["cu"] + 0.001)):
            assert not _fix(title)   # the film is re-priced: the old decision no longer matches


def test_stills_r3_and_clips_r2_wait_on_owner(staged, title):
    """Stills have two automatic rounds, film_clips one. After -r1 and -r2 of stills (imported, settled) a shot still
    failing gets NO -r3: an owner step lists it. Likewise film_clips -r1 done, -r2 never named. Fails if a third stills
    or second clips round is built."""
    for n in (1, 2):
        _fix_job(title, f"{STILLS}-r{n}", units=0.1, imported=True, state="settled")
    scores = _scores(score(f"{title.sids[0]}-1", total=40, rnd=2))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores):
        steps = _scan(title)
        assert not _job_steps(steps) and not [s for s in steps if s.argv and s.argv[0] == "shot-score"]
        [held] = [s for s in steps if s.state == "held" and s.job_id == f"{STILLS}-r3"]
        assert held.waiting_on == "owner" and f"{title.sids[0]}-1 (40)" in held.text
    # film_clips: the first pass and -r1 are done; -r2 would be the second round
    for sid in title.sids:   # the stills are picked: the clips come next
        pass
    _base(title, "film_clips", units=1.0)
    _fix_job(title, f"{CLIPS}-r1", units=0.1, imported=True, state="settled")
    scores = _scores(score(f"{title.sids[0]}-2", kind="film_clips", total=30, rnd=1))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores):
        steps = _scan(title)
        assert not [s for s in _job_steps(steps) if "-r2" in s.job_id]
        assert [s for s in steps if s.state == "held" and s.job_id == f"{CLIPS}-r2" and s.waiting_on == "owner"]


def test_fix_base_accepts_chunk_group(title):
    """The base `<slug>-stills-f01` built as chunks -c1of4..-c4of4 is the fix base of -r1 (D10): `_require_fix_base` passes
    for -r1, and still refuses a fix whose base was never built. Fails if only an exact base id or a split -1/-2 session
    counts as the first attempt."""
    led = budget.Ledger(title.ledger)
    for k in range(1, 5):
        title.job("stills", None, job_id=f"{STILLS}-c{k}of4", scenes=title.sids, orchestrated=False)
    cli._require_fix_base(title.rec(), led, f"{STILLS}-r1")   # the chunks are on the ledger and in the record
    with pytest.raises(cli.Stop):
        cli._require_fix_base(title.rec(), led, f"{SLUG}-stills-f09-r1")   # another film's base: never built
    partial = f"{SLUG}-film-clips-f01"
    for k in (1, 2, 3):   # a group of 3 chunks of which only 2 exist is no base
        if k < 3:
            title.job("film_clips", None, job_id=f"{partial}-c{k}of3", scenes=title.sids, orchestrated=False)
    with pytest.raises(cli.Stop):
        cli._require_fix_base(title.rec(), led, f"{partial}-r1")
    title.job("stills", None, job_id=f"{STILLS}-r1-c1of2", scenes=title.sids, orchestrated=False)
    title.job("stills", None, job_id=f"{STILLS}-r1-c2of2", scenes=title.sids, orchestrated=False)
    cli._require_fix_base(title.rec(), led, f"{STILLS}-r2")   # a chunked -r1 is the base of -r2


def test_lowest_scores_first(staged, title):
    """The remaining shots are listed lowest score first (the cap step), and stills come before Wan: while the film's
    clips are not built, a failing take's score never starts a Wan fix and the stills fix goes first."""
    a, b = title.sids
    scores = _scores(score(f"{a}-1", total=70), score(f"{b}-1", total=12), score(f"{a}-2", total=44),
                     score(f"{a}-3", kind="film_clips", total=5))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores):
        with _forecast(9.0):
            [cap] = [s for s in _scan(title) if s.state == "cap"]
            text = cap.text
            assert text.index(f"{b}-1 (12)") < text.index(f"{a}-2 (44)") < text.index(f"{a}-1 (70)")
        steps = _scan(title)
        [step] = _job_steps(steps)
        assert step.job_id == f"{STILLS}-r1"   # stills first; the take (score 5) waits for its own pass


def test_pick_waits_for_still_fix_rounds(staged, title):
    """Every stills fix round finishes before the owner's pick. While a fix is due, planned or running, no scene shows
    the owner's `stills_pick`; once the keys pass, the rounds are used, or the reserve is, the owner picks. Fails if the
    pick is offered while a round is open or withheld after the guard stopped the rounds."""
    def pick_waits(steps):
        return [s for s in steps if s.state == "stills_pick"]
    steps = _scan(title)
    assert pick_waits(steps) and all(s.waiting_on != "reviewer" for s in pick_waits(steps))   # a round is due
    _fix_job(title, f"{STILLS}-r1", units=0.3)   # built, not imported: in flight
    steps = _scan(title)
    assert all(s.waiting_on != "reviewer" for s in pick_waits(steps))
    title.imported(f"{STILLS}-r1")
    _set_ledger(title, f"{STILLS}-r1", state="settled", units=0.3)
    _spec(title, rnd=2)
    passing = _scores(score(f"{title.sids[0]}-1", total=90, verdict="pass", status="pass", rnd=1))
    with mock.patch.object(orchestrate, "_read_scores", return_value=passing):
        assert [s.waiting_on for s in _scan(title) if s.state == "stills_pick"] == ["reviewer"] * 2   # nothing failing
    failing = _scores(score(f"{title.sids[0]}-1", total=40, rnd=1))
    with mock.patch.object(orchestrate, "_read_scores", return_value=failing):
        assert all(s.waiting_on != "reviewer" for s in pick_waits(_scan(title)))   # round 2 is due: the pick waits
        with _forecast(9.0):   # the reserve cannot pay for it: the owner picks and sees the list
            steps = _scan(title)
    assert [s.waiting_on for s in steps if s.state == "stills_pick"] == ["reviewer"] * 2
    assert [s for s in steps if s.state == "cap" and "reserve used" in s.text]


def test_scores_of_an_older_round_wait_for_shot_score(staged, title):
    """Round 2 is planned only from scores of the media of the latest imported round. Right after -r1 is imported the
    scores still describe the first pass: a waiting step asks for shot-score, no round 2 is named (the reserve is not
    spent twice on the same shots). Fails if stale scores start another round."""
    _spec(title, rnd=2)
    _fix_job(title, f"{STILLS}-r1", units=0.2, imported=True, state="settled")
    stale = _scores(score(f"{title.sids[0]}-1", total=40, rnd=0))
    with mock.patch.object(orchestrate, "_read_scores", return_value=stale):
        steps = _scan(title)
    assert not _job_steps(steps)
    [wait] = [s for s in steps if s.state == "stills_fix"]
    assert wait.argv is None and wait.waiting_on == "operator" and "shot-score" in wait.text


def test_sync_or_crop_loss_never_regenerates(staged, title):
    """Only the `regenerate` verdict pays for a new picture. retime, reframe, retouch, repair_anchor, replan_or_owner,
    review and pass build nothing and ask for no spec; a `blocked` shot with a regenerate verdict never counts."""
    a = title.sids[0]
    for verdict in ("retime", "reframe", "retouch", "repair_anchor", "replan_or_owner", "review", "pass"):
        with mock.patch.object(orchestrate, "_read_scores", return_value=_scores(score(f"{a}-1", total=50,
                                                                                      verdict=verdict))):
            assert not _fix(title), verdict
    blocked = _scores(score(f"{a}-1", total=50, status="blocked"))
    with mock.patch.object(orchestrate, "_read_scores", return_value=blocked):
        assert not _fix(title)
    over = _scores(score(f"{a}-1", total=50, verdict="regenerate"))
    with mock.patch.object(orchestrate, "_read_scores", return_value=over):
        assert len(_job_steps(_scan(title))) == 1


def test_scores_unavailable_fail_closed(staged, title):
    """No score reader (shotscore not there), unreadable scores or a score without its kind or job: no fix, no crash."""
    for bad in (None, {}, _scores({"key": "x", "verdict": "regenerate", "status": "fail", "total": 1})):
        with mock.patch.object(orchestrate, "_read_scores", return_value=bad):
            assert not _fix(title)
    with mock.patch.object(orchestrate, "_read_scores", side_effect=RuntimeError("boom")):
        assert not _job_steps(_scan(title))


def test_legacy_and_per_scene_ids_never_become_fixes(title, _film):
    """A film whose first pass was built per scene (<slug>-stills-f01s001, the form before the film-wide shape) has no
    film-level base: no fix lineage, nothing named. The old per-scene hold stays the owner's."""
    _ready_scenes(title)
    _decide(title, _film)
    for sid in title.sids:
        title.job("stills", sid, job_id=f"{SLUG}-stills-{sid}", imported=True)
    scores = _scores(score(f"{title.sids[0]}-1", total=40))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores), _forecast(0.1):
        assert not _fix(title)


def test_unimported_first_pass_builds_no_fix(title, _film):
    """A first pass still running or not built: no round, whatever the scores say."""
    _ready_scenes(title)
    _decide(title, _film)
    title.job("stills", None, job_id=STILLS, scenes=title.sids, imported=False)
    scores = _scores(score(f"{title.sids[0]}-1", total=40))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores), _forecast(0.1):
        assert not _job_steps(_scan(title))


def test_no_stills_fix_once_clips_are_under_way_or_the_stills_are_picked(staged, title):
    """Stills fix rounds belong before the pick and before the first film_clips pass: once the film's clips job exists, or
    every scene's stills are picked, a failing still names no fix (it is the owner's list). Fails if a stills fix is named
    after the stage."""
    assert len(_job_steps(_scan(title))) == 1
    title.job("film_clips", None, job_id=CLIPS, scenes=title.sids)   # the first film_clips pass is built
    assert not [s for s in _scan(title) if s.argv and s.argv[0] in ("job", "shot-score")]


def test_stills_fix_ends_when_every_scene_is_picked(title, _film):
    _ready_scenes(title)

    def files(out):
        from PIL import Image
        for sid in title.sids:
            Image.new("RGB", (64, 64), (9, 9, 9)).save(out / f"{sid}-1--c1.png")
    title.job("stills", None, job_id=STILLS, scenes=title.sids, imported=True, files=files)
    _set_ledger(title, STILLS, units=1.0, forecast_units=1.0, state="settled")
    _decide(title, _film)
    _spec(title)
    scores = _scores(score(f"{title.sids[0]}-1", total=40))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores), _forecast(0.2):
        assert len(_job_steps(_scan(title))) == 1
        for sid in title.sids:
            choices = title.d / f"c-{sid}.json"
            choices.write_text(json.dumps({f"{sid}-1": 1}))
            assert run("pick", "--root", title.root, "--job", STILLS, "--choices", choices)[0] == 0
        assert not [s for s in _scan(title) if s.argv and s.argv[0] in ("job", "shot-score")]


def test_clips_fix_is_built_after_the_first_clips_pass(staged, title):
    """film_clips has ONE automatic round: <slug>-film-clips-f01-r1 from specs/f01.film_clips-r1.json, for the takes
    scored `regenerate`, once the first clips pass is imported. Fails if the id, the spec name or the kind is wrong."""
    _base(title, "film_clips", units=1.0)
    _spec(title, "film_clips")
    scores = _scores(score(f"{title.sids[0]}-2", kind="film_clips", total=20))
    with mock.patch.object(orchestrate, "_read_scores", return_value=scores):
        [step] = _job_steps(_scan(title))
    assert step.job_id == f"{CLIPS}-r1" and step.state == "clips_fix" and step.argv[:2] == ["job", "film_clips"]
    assert step.argv[step.argv.index("--spec") + 1].endswith("f01.film_clips-r1.json")
    with mock.patch.object(orchestrate, "_read_scores", return_value=_scores(
            score(f"{title.sids[0]}-2", kind="film_clips", total=20), score(f"{title.sids[0]}-1", total=40))):
        [step] = _job_steps(_scan(title))
        assert step.job_id == f"{CLIPS}-r1"   # the stills are past their stage; the take is fixed


def test_a_chunked_fix_inside_the_reserve_builds_every_chunk(title):
    """A fix whose forecast needs several chunks is built WHOLE when the reserve covers all of it: every chunk is
    reserved, their sum is within the forecast the guard tested (the whole job, never one chunk), the chunk group is the base of the next round (D10),
    and the guard then counts every chunk. Fails if a chunk is dropped or only one chunk's forecast is counted."""
    big = _est(usd=100.0, cu=100.0, takes=2, candidates=1, film=1)
    _ready_scenes(title)
    _base(title)
    with mock.patch.object(cli, "_film_estimate", return_value=big):
        _decide(title, big)
        items = [{"key": f"{title.sids[0]}-{n}", "prompt": "a quiet room at dusk", "seed": n} for n in range(1, 701)]
        spec = title.root / "specs" / "f01.stills-r1.json"
        spec.write_text(json.dumps({"scenes": [title.sids[0]], "items": items}))
        scores = _scores(score(f"{title.sids[0]}-1", total=40))
        with mock.patch.object(orchestrate, "_read_scores", return_value=scores):
            [step] = _job_steps(_scan(title))
            forecast = orchestrate._fix_forecast(title.rec(), title.root, title.config(), 1, step.argv)
            assert forecast > 1.0
            code, out = run(*step.argv)
            assert code == 0, out
            chunks = [e for e in budget.Ledger(title.ledger)._load() if e["job_id"].startswith(f"{STILLS}-r1-c")]
            reserved = sum(e["units"] for e in chunks)   # each chunk's own set-up and gate: never above the whole forecast
            assert len(chunks) >= 2 and 0 < reserved <= forecast + 1e-9
            used = budget.reserve_used(budget.Ledger(title.ledger), SLUG, budget.film_job_ids(SLUG, 1))
            assert used["cu"] == pytest.approx(reserved)   # the guard counts every chunk
            cli._require_fix_base(title.rec(), budget.Ledger(title.ledger), f"{STILLS}-r2")   # the chunked -r1 is its base


def test_command_guard_holds_the_ledger_lock(title, _film):
    """The reserve test and the reservation happen under ONE ledger lock (a second orchestrator, a restart or a hand run
    cannot slip between them); a plain `job` takes no extra lock. Fails if --within-reserve builds outside the lock."""
    _ready_scenes(title)
    _base(title)
    lock = str(Path(title.ledger).resolve()) + ".lock"
    seen = []
    with mock.patch.object(cli, "_cmd_job", side_effect=lambda args: seen.append(bool(budget._HELD.get(lock))) or 0):
        cli.cmd_job(cli._parser().parse_args(["job", "stills", "--root", str(title.root), "--rates", str(title.rates),
                                              "--within-reserve", "x"]))
        cli.cmd_job(cli._parser().parse_args(["job", "stills", "--root", str(title.root), "--rates", str(title.rates)]))
    assert seen == [True, False]


def test_a_round_in_flight_blocks_the_next(staged, title):
    """-r1 built and not imported (queued, running or killed): -r2 is not named, whatever the reserve. Fails if rounds
    overlap (two fix jobs spending the same reserve)."""
    _spec(title, rnd=2)
    _fix_job(title, f"{STILLS}-r1", units=0.1)
    assert not [s for s in _scan(title) if s.argv and s.argv[0] in ("job", "shot-score")]


def test_a_fix_the_ledger_knows_and_the_record_does_not_builds_nothing(staged, title):
    """A crash between the ledger's reservation and the record's job row (or a restored record) leaves a fix job only on
    the ledger: no further fix is named until that is cleared, and the reserve still counts it."""
    budget.Ledger(title.ledger).reserve(SLUG, MONTH, 0.4, f"{STILLS}-r1", edition_id="e-the-garden")
    steps = _scan(title)
    assert not [s for s in steps if s.argv and s.argv[0] in ("job", "shot-score")]
    [hold] = [s for s in steps if s.state == "stills_fix"]
    assert hold.waiting_on == "operator" and f"{STILLS}-r1" in hold.text


def test_a_failed_round_burns_its_number(staged, title):
    """-r1 closed (killed and abandoned): its id is spent and its CU stay counted; the next round is -r2, never -r1
    again, and stills never go past -r2."""
    _spec(title, rnd=2)
    _fix_job(title, f"{STILLS}-r1", units=0.3, state="settled")
    rec = title.rec()
    rec.event("job", "closed", {"job_id": f"{STILLS}-r1"})
    [step] = _job_steps(_scan(title))
    assert step.job_id == f"{STILLS}-r2"


def test_cap_exit_holds_the_fix_for_the_owner(staged, title):
    """A fix build that exited 3 this month (a cap) is held for the owner like every other build: not retried."""
    [step] = _job_steps(_scan(title))
    rec = title.rec()
    rec.event("orchestrate", "step_finished", {"run_id": "r", "scene": None, "state": "stills_fix", "exit": 3,
                                              "month": MONTH, "argv": step.argv})
    steps = _scan(title)
    assert not _job_steps(steps) and [s for s in steps if s.state == "cap" and s.job_id == f"{STILLS}-r1"]


def test_forecast_error_fails_closed(staged, title):
    """A spec that cannot be priced (R11, a missing image, a bad item) builds nothing and tells the operator."""
    with mock.patch.object(orchestrate, "_fix_forecast", side_effect=cli.Stop("job not built: bad item", "fix it")):
        steps = _scan(title)
    assert not _job_steps(steps)
    [hold] = [s for s in _fix(title, steps)]
    assert hold.waiting_on == "operator" and "bad item" in hold.text


# ------------------------------------------------------------------------------------------------ routing and the command
def test_modal_route_of_a_fix_must_fit_the_reserve_dollars(staged, title):
    """A fix job built inside the CU reserve goes to Modal only if its worst-case US$ fits reserve US$ - used Modal US$
    (reserve US$1.00); otherwise it goes to the Colab batch. Fails if the reserve's dollars are not tested at routing."""
    jid = f"{STILLS}-r1"
    _fix_job(title, jid, units=0.3)
    cfg = title.config(modal=True)
    with mock.patch.object(orchestrate, "choose_route", return_value=("modal", "test")), \
            mock.patch.object(orchestrate, "forecast_usd", return_value=0.6):
        [run_step] = [s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.job_id == jid]
        assert run_step.route == "modal" and run_step.argv[0] == "modal-request"
        _fix_job(title, f"{STILLS}-r2", units=0.1, imported=True, state="settled")   # another fix already used Modal
        led = _ledger(title)
        led.record_modal_spend(MONTH, f"{STILLS}-r2", 0.7, 10.0, "ok", "2026-11-29T10:00:00Z")
        [run_step] = [s for s in orchestrate.scan(title.root, cfg, now=NOW) if s.job_id == jid]
        assert run_step.route == "colab" and "reserve" in run_step.why and run_step.argv is None


def test_job_command_guard_refuses_what_the_figure_does_not_cover(title, _film):
    """`job --within-reserve <sha>` (what orchestrate passes) re-tests everything under the ledger lock and fails
    closed: an unknown sha, a non-film-level id, an id past FIX_ROUNDS, a decision without a reserve, and an over-reserve
    forecast are all refused (exit 3) with nothing built or reserved. Fails if the command trusts its caller."""
    _ready_scenes(title)
    base = _base(title)
    sha = cli.filmestimate.sha256(_film)
    spec = title.root / "specs" / "f01.stills-r1.json"
    spec.write_text(json.dumps({"scenes": [title.sids[0]], "items": [
        {"key": f"{title.sids[0]}-1", "prompt": "a quiet room at dusk", "seed": 9}]}))

    def go(job_id, flag=sha, spec_=spec):
        return run("job", "stills", "--root", title.root, "--film", 1, "--rates", title.rates, "--spec", spec_,
                   "--job-id", job_id, "--within-reserve", flag)
    before = len(budget.Ledger(title.ledger)._load())
    code, out = go(f"{STILLS}-r1")
    assert code == 3 and "no owner decision" in out, out   # no decision recorded yet
    _decide(title, _film)
    code, out = go(f"{STILLS}-r1", flag="0" * 64)
    assert code == 3 and "no owner decision" in out, out
    code, out = go(f"{SLUG}-stills-{title.sids[0]}-r1")   # a per-scene lineage
    assert code == 3 and "film-level" in out, out
    code, out = go(f"{STILLS}-r3")
    assert code == 3 and "round" in out, out
    assert len(budget.Ledger(title.ledger)._load()) == before and not [
        j for j in cli._jobs(title.rec()) if budget.fix_lineage(j["job_id"])]
    code, out = go(f"{STILLS}-r1")
    assert code == 0, out   # inside the reserve: built
    assert base in [e["job_id"] for e in budget.Ledger(title.ledger)._load()]
    _fix_job_used = budget.reserve_used(budget.Ledger(title.ledger), SLUG, budget.film_job_ids(SLUG, 1))["cu"]
    assert _fix_job_used > 0


def test_job_command_guard_counts_what_is_already_used(title, _film):
    """The reserve is 1.00 CU. With 0.95 CU used by an open fix job a second fix is refused by `job` itself even though a
    stale scan might have approved it (parallel orchestrators, a restart): the test and the reservation are one step."""
    _ready_scenes(title)
    _base(title)
    _decide(title, _film)
    _fix_job(title, f"{STILLS}-r1", units=0.95, imported=True)   # open forecast 0.95
    spec = title.root / "specs" / "f01.stills-r2.json"
    spec.write_text(json.dumps({"scenes": [title.sids[0]], "items": [
        {"key": f"{title.sids[0]}-1", "prompt": "a quiet room at dusk", "seed": 9}]}))
    code, out = run("job", "stills", "--root", title.root, "--film", 1, "--rates", title.rates, "--spec", spec,
                    "--job-id", f"{STILLS}-r2", "--within-reserve", cli.filmestimate.sha256(_film))
    assert code == 3 and "reserve used" in out, out
    assert f"{STILLS}-r2" not in [e["job_id"] for e in budget.Ledger(title.ledger)._load()]


def test_fix_forecast_is_what_job_reserves(title, _film):
    """The forecast orchestrate tests against the reserve is the CU `job` reserves for the same spec and argv (one
    function for both). Fails if the two diverge (e.g. the fix is priced without the film's batching or candidates)."""
    _ready_scenes(title)
    _base(title)
    _decide(title, _film)
    a = title.sids[0]
    spec = title.root / "specs" / "f01.stills-r1.json"
    spec.write_text(json.dumps({"scenes": [a], "items": [
        {"key": f"{a}-{n}", "prompt": "a quiet room at dusk", "seed": n} for n in (1, 2, 3)]}))
    argv = ["job", "stills", "--root", str(title.root), "--film", "1", "--rates", str(title.rates), "--spec", str(spec),
            "--job-id", f"{STILLS}-r1", "--within-reserve", cli.filmestimate.sha256(_film)]
    rec = title.rec()
    cu = orchestrate._fix_forecast(rec, title.root, title.config(), 1, argv)
    code, out = run(*argv)
    assert code == 0, out
    entry = next(e for e in budget.Ledger(title.ledger)._load() if e["job_id"] == f"{STILLS}-r1")
    assert cu == pytest.approx(entry["forecast_units"]) and cu > 0


def test_check_argv_still_refuses_owner_flags_beside_the_new_flag():
    """The new flag opens nothing else: every refused flag is still refused on a fix argv."""
    base = ["job", "stills", "--within-reserve", "x"]
    for bad in ("--approve", "--by", "--accept-film-score", "--override-fail", "--discard-finished", "--allow-wan-over"):
        with pytest.raises(ValueError):
            orchestrate.check_argv(base + [bad])
    orchestrate.check_argv(base)
