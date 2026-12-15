"""eav film-estimate (owner decision C, 30 Nov 2026): the batched figure of a whole film before any GPU job, split
between the title's remaining Modal cap and Colab CU. Rates are a copy of production/audiovisual/rates.json."""
import copy
import hashlib
import json
from pathlib import Path

import pytest

from eav import budget, cli, colab_jobs, filmestimate, modal_run

RATES_PATH = Path(__file__).resolve().parents[4] / "production" / "audiovisual" / "rates.json"
RATES = copy.deepcopy(json.loads(RATES_PATH.read_text(encoding="utf-8")))


def _sp(sid="f01s001", n=12, wan_at=None):
    """A scene of n 5 s shots (glides), shot wan_at a 7.2 s Wan shot at 896x512."""
    shots, t = [], 0.0
    for i in range(1, n + 1):
        d = 7.2 if i == wan_at else 5.0
        shots.append({"n": i, "start": round(t, 3), "end": round(t + d, 3), "motion": "wan" if i == wan_at else "glide",
                      "wan_res": "896x512" if i == wan_at else None, "transition_in": "cut"})
        t += d
    return {"scene_id": sid, "shots": shots, "seconds": t}


def test_estimate_matches_scene_usd_for_one_scene():
    for wan_at in (None, 5):
        sp = _sp(wan_at=wan_at)
        est = filmestimate.estimate({sp["scene_id"]: sp}, RATES, candidates=3, takes=1)
        assert est["usd"] == pytest.approx(cli._scene_usd(sp, RATES), abs=0.01)
        assert est["stills_jobs"] == 1 and est["clips_jobs"] == 1
        assert est["shots"] == 12 and est["wan_clips"] == (2 if wan_at else 0)


PLANS_3 = {f"f01s{k:03d}": _sp(f"f01s{k:03d}", n=12, wan_at=5 if k == 2 else None) for k in range(1, 4)}
PLANS_28 = {f"f01s{k:03d}": _sp(f"f01s{k:03d}", wan_at=5 if k % 3 == 0 else None) for k in range(1, 29)}


def test_film_wide_shape_ids_and_counts():
    """Plan D1: one stills job and one film_clips job for the whole film (ids <slug>-stills-fNN, -film-clips-fNN),
    not one per scene. Fails if the estimate prices a job per scene or names jobs without the film number."""
    est = filmestimate.estimate(PLANS_3, RATES, candidates=1, film=1, slug="thakurda")
    stills = [j for j in est["jobs"] if j["kind"] == "stills"]
    clips = [j for j in est["jobs"] if j["kind"] == "film_clips"]
    assert [j["job"] for j in stills] == ["thakurda-stills-f01"] and len(clips) == 1
    assert clips[0]["job"] == "thakurda-film-clips-f01"
    assert all(j["scenes"] == sorted(PLANS_3) for j in est["jobs"]) and est["shape"] == "film"
    assert est["stills_jobs"] == 1 and est["clips_jobs"] == 1 and est["takes"] == filmestimate.WAN_TAKES == 2
    assert filmestimate.estimate(PLANS_3, RATES, film=2, slug="x")["jobs"][0]["job"] == "x-stills-f02"


def test_chunk_and_session_suffixes_follow_the_job_builder():
    """Chunks are <id>-c<i>of<n> (colab_jobs.chunk_job_id), sessions <id>-<k>: the ids `job` writes. Fails if a
    split stills job or a split film_clips job is named without them."""
    est = filmestimate.estimate(PLANS_28, RATES, candidates=3, film=1, slug="t")
    stills = [j["job"] for j in est["jobs"] if j["kind"] == "stills"]
    n = len(stills)
    assert n > 1 and stills == [f"t-stills-f01-c{i}of{n}" for i in range(1, n + 1)]
    clips = [j["job"] for j in est["jobs"] if j["kind"] == "film_clips"]
    assert len(clips) > 1 and clips == [f"t-film-clips-f01-{k}" for k in range(1, len(clips) + 1)]
    assert all(j["seconds"] <= colab_jobs.MAX_CHUNK_SECONDS for j in est["jobs"] if j["kind"] == "stills")
    assert all(j["seconds"] <= colab_jobs.FILM_SESSION_S for j in est["jobs"] if j["kind"] == "film_clips")


def test_two_takes_double_the_clips():
    """Each Wan shot is `takes` full chains. Fails if takes is ignored, or only one chain is priced."""
    plans = {"f01s001": _sp(wan_at=5), "f01s002": _sp("f01s002", wan_at=3)}
    one = filmestimate.estimate(plans, RATES, takes=1)
    two = filmestimate.estimate(plans, RATES, takes=2)
    default = filmestimate.estimate(plans, RATES)
    assert two["wan_clips"] == 2 * one["wan_clips"] and two["clips_usd"] > one["clips_usd"]
    assert two["wan_shots"] == one["wan_shots"] and default == two
    assert (one["takes"], two["takes"]) == (1, 2)
    with pytest.raises(ValueError):
        filmestimate.estimate(plans, RATES, takes=0)


def test_second_take_reuses_the_still_and_its_depth_map():
    """Take 2 starts from the same still (seed differs): two takes cost the clips, not another still or depth map.
    Fails if take 2 is priced with its own image (a larger depth_s)."""
    plans = {"f01s001": _sp(wan_at=5)}
    one = filmestimate.estimate(plans, RATES, candidates=1, takes=1)
    two = filmestimate.estimate(plans, RATES, candidates=1, takes=2)
    assert two["stills_usd"] == one["stills_usd"]
    base = filmestimate._clips_job([("f01s001-5", 2, "896x512", "f01s001-5.png")], 0, RATES)
    both = filmestimate._clips_job([("f01s001-5", 2, "896x512", "f01s001-5.png"),
                                    ("f01s001-5-t2", 2, "896x512", "f01s001-5.png")], 0, RATES)
    assert both["hd"] + both["sd"] == 2 * (base["hd"] + base["sd"])
    extra = (both["depth_s"] - base["depth_s"])
    assert extra == pytest.approx(2 * RATES["film_clips"].get("depth_s_per_image", colab_jobs.DEPTH_S_PER_IMAGE))


def test_reserve_is_a_quarter_and_inside_the_hash():
    """The 25 % reserve is in the dict, so in the hash the owner records. Fails if the reserve is outside the dict,
    not a quarter, or a change to it leaves the hash unchanged."""
    est = filmestimate.estimate(PLANS_3, RATES)
    assert filmestimate.RESERVE_SHARE == 0.25 and est["reserve"]["share"] == 0.25
    assert est["reserve"]["cu"] == round(0.25 * est["cu"], 3)
    assert est["reserve"]["usd"] == round(0.25 * est["usd"], 4)
    assert est["figure_usd"] == round(est["usd"] + est["reserve"]["usd"], 4)
    assert est["figure_cu"] == round(est["cu"] + est["reserve"]["cu"], 3)
    changed = {**est, "reserve": {**est["reserve"], "cu": est["reserve"]["cu"] + 1}}
    assert filmestimate.sha256(est) != filmestimate.sha256(changed)
    assert filmestimate.sha256(est) != filmestimate.sha256({**est, "takes": 1})


def test_batched_is_cheaper_than_per_scene_setups():
    """28 scenes: one set-up per kind, not 56. Fails if jobs are priced per scene."""
    per_scene_cu = sum(filmestimate.estimate({sid: p}, RATES, candidates=3)["cu"] for sid, p in PLANS_28.items())
    batched = filmestimate.estimate(PLANS_28, RATES, candidates=3)
    assert batched["cu"] < per_scene_cu and batched["usd"] < sum(
        filmestimate.estimate({sid: p}, RATES, candidates=3)["usd"] for sid, p in PLANS_28.items())
    assert batched["shots"] == 28 * 12


def test_split_counts_the_reserve_on_colab_unless_the_whole_reserve_fits_modal():
    """Fix jobs are whole jobs, so what Modal has left after the first pass is only usable whole: the reserve's CU
    joins the Colab part unless all of it fits. Fails if the reserve is dropped from colab_cu, or counted on Colab
    when Modal has room for all of it."""
    est = filmestimate.estimate(PLANS_28, RATES, candidates=1)
    sp = filmestimate.split(est, 5.34)
    first_pass_colab = sum(j["cu"] for j in est["jobs"][sp["modal_jobs"]:])
    assert sp["colab_cu"] == pytest.approx(round(first_pass_colab + est["reserve"]["cu"], 3), abs=1e-3)
    assert sp["reserve_on_modal_usd"] == 0
    rich = filmestimate.split(est, est["figure_usd"] + 1)
    assert rich["colab_cu"] == 0 and rich["reserve_on_modal_usd"] == est["reserve"]["usd"]
    edge = filmestimate.split(est, est["usd"] + est["reserve"]["usd"] - 0.01)   # the reserve is 0.01 short
    assert edge["colab_cu"] == pytest.approx(est["reserve"]["cu"], abs=1e-3) and edge["reserve_on_modal_usd"] == 0


def _film_computes(tmp, plans, candidates, wan_res, takes, rates):
    """The compute blocks the film-wide build reserves, from real specs and the build's own functions: ONE stills
    spec of every scene's shots (cmd_job: chunk_sizes, each chunk derived as _chunk_plan derives it) and ONE
    film_clips spec of every take's chain and every glide still (split_film_spec's sessions)."""
    out = []
    spec = {"scenes": sorted(plans), "items": [
        {"key": f"{sid}-{n}".lower(), "candidates": candidates}
        for sid in sorted(plans) for n in range(1, len(plans[sid]["shots"]) + 1)]}
    full = colab_jobs.derive_compute("stills", spec, rates, colab_jobs.job_items("stills", spec))
    out += [colab_jobs.derive_compute("stills", spec, rates, k) for k in colab_jobs.chunk_sizes(full, rates)]
    art = tmp / "film"
    art.mkdir()
    items, depth = [], []
    w, h = (int(x) for x in wan_res.split("x"))
    for sid in sorted(plans):
        for n, (_, _, motion, clips) in enumerate(plans[sid]["shots"], 1):
            key = f"{sid}-{n}".lower()
            (art / f"{key}.png").write_bytes(key.encode())
            if motion == "glide":
                depth.append(f"{key}.png")
            for t in range(1, takes + 1 if motion == "wan" else 1):
                head = key if t == 1 else f"{key}-t2"
                for k in range(clips):
                    items.append({"key": head if k == 0 else f"{head}-c{k}", "image": f"{key}.png" if k == 0 else None,
                                  "continue_from": None if k == 0 else (head if k == 1 else f"{head}-c{k - 1}"),
                                  "seed": t, "prompt": "a beat", "width": w, "height": h, "shot": n})
    film = {"scenes": sorted(plans), "art_dir": str(art), "items": items, **({"depth_stills": depth} if depth else {})}
    out += [colab_jobs.derive_compute("film_clips", sub, rates, colab_jobs.job_items("film_clips", sub))
            for sub in colab_jobs.split_film_spec(film, rates)]
    return out


def test_estimate_equals_the_film_wide_job_forecasts(tmp_path):
    """The figure the owner decides on is what the build reserves: one stills job and one film_clips job for the
    film, each chunk or session with its own set-up, priced with budget.forecast / budget.gpu_seconds on the compute
    block derived from the real spec. Fails if the estimate's jobs, CU or US$ differ from those blocks."""
    glide = lambda a: (a, a + 5.0, "glide", 0)   # noqa: E731
    plans = {
        "f01s001": {"shots": [glide(0.0), (5.0, 12.2, "wan", 2), glide(12.2), glide(17.2)]},
        "f01s002": {"shots": [glide(5.0 * k) for k in range(40)]},
        "f01s003": {"shots": [glide(0.0), (5.0, 12.2, "wan", 2), glide(12.2), (17.2, 24.4, "wan", 2)]},
    }
    for takes in (1, 2):
        (tmp_path / f"t{takes}").mkdir()
        computes = _film_computes(tmp_path / f"t{takes}", plans, 3, "1280x704", takes, RATES)
        est = filmestimate.estimate(plans, RATES, candidates=3, wan_res="1280x704", takes=takes)
        kinds = [c["kind"] for c in computes]
        assert est["stills_jobs"] == kinds.count("stills") >= 2   # 132 shots x 3 candidates: more than one chunk
        assert est["clips_jobs"] == kinds.count("film_clips") >= 1
        assert len(est["jobs"]) == len(computes)
        assert est["cu"] == pytest.approx(round(sum(budget.forecast(c, RATES) for c in computes), 3), abs=1e-3)
        usd = sum(modal_run.usd_estimate(budget.gpu_seconds(c, RATES), [filmestimate.GPU_NAMES[c.get("gpu", "l4")]],
                                         RATES) for c in computes)
        assert est["usd"] == pytest.approx(usd, abs=1e-3)
        assert [j["cu"] for j in est["jobs"]] == pytest.approx([budget.forecast(c, RATES) for c in computes])


def test_candidates_scale_stills():
    plans = {"f01s001": _sp(wan_at=5)}
    three = filmestimate.estimate(plans, RATES, candidates=3)
    one = filmestimate.estimate(plans, RATES, candidates=1)
    assert three["stills_usd"] > one["stills_usd"]
    assert three["clips_usd"] == one["clips_usd"]
    with pytest.raises(ValueError):
        filmestimate.estimate(plans, RATES, candidates=0)


def test_r1_min_plans_are_priced_at_the_given_wan_res():
    plan = {"shots": [(0.0, 5.0, "glide", 0), (5.0, 12.2, "wan", 2), (12.2, 17.0, "glide", 0)], "stills": 3,
            "wan_clips": 2}
    sd = filmestimate.estimate({"f01s001": plan}, RATES, 1, "896x512")
    hd = filmestimate.estimate({"f01s001": plan}, RATES, 1, "1280x704")
    assert sd["wan_clips"] == hd["wan_clips"] == 2 * filmestimate.WAN_TAKES and sd["clips_usd"] < hd["clips_usd"]


def test_split_keeps_modal_within_the_cap_and_sends_the_rest_to_colab():
    plans = {f"f01s{k:03d}": _sp(f"f01s{k:03d}", wan_at=5) for k in range(1, 29)}
    est = filmestimate.estimate(plans, RATES, candidates=1)
    sp = filmestimate.split(est, 5.34)
    assert sp["modal_usd"] <= 5.34 and sp["modal_jobs"] + sp["colab_jobs"] == len(est["jobs"])
    assert sp["colab_cu"] > 0
    all_modal = filmestimate.split(est, 1000)
    assert all_modal["colab_jobs"] == 0 and all_modal["modal_usd"] == pytest.approx(est["usd"], abs=1e-3)


# ------------------------------------------------------------------ the CLI, on the scene-voice fixture title
from tests import test_scene_voice_cli as _svc   # noqa: E402  (helpers only; its classes are collected there)
from tests.test_cli import run   # noqa: E402


class _Title(_svc.unittest.TestCase):
    __test__ = False
    setUp = _svc.SceneVoiceTests.setUp
    init_and_plan = _svc.SceneVoiceTests.init_and_plan
    cast_doc = _svc.SceneVoiceTests.cast_doc
    write_cast = _svc.SceneVoiceTests.write_cast
    job_json = _svc.SceneVoiceTests.job_json
    build = _svc.SceneVoiceTests.build
    fake_outputs = _svc.SceneVoiceTests.fake_outputs
    imported = _svc.SceneVoiceTests.imported
    scored = _svc.SceneVoiceTests.scored
    approve = _svc.SceneVoiceTests.approve

    def runTest(self):
        pass


@pytest.fixture
def parler_title():
    t = _Title()
    t.setUp()
    t.imported()
    t.approve()
    t.prod_rates = t.d / "prod-rates.json"
    # the production overrides name production title slugs this fixture's checkout does not have
    t.prod_rates.write_text(json.dumps({k: v for k, v in RATES.items()
                                        if not k.startswith("modal_title_cap_usd_overrides")}), encoding="utf-8")
    yield t
    t.doCleanups()


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_cli_film_estimate_is_read_only(parler_title):
    t = parler_title
    record = t.root / "record.json"
    before = _sha(record)
    code, out = run("film-estimate", "--root", t.root, "--film", 1, "--rates", t.prod_rates)   # in memory: no timing
    assert code == 0, out
    assert "1 candidate(s) per shot" in out and "US$" in out, out   # an approved Parler title: 1 (Task 8b)
    assert "against the title's 60 CU" in out and f"the month's {cli.budget.MONTH_CAP:g} CU" in out, out   # month cap lifted 14 Dec 2026
    assert "excludes music; a larger approved plan may cost more" in out, out   # PR #91 review M3
    assert _sha(record) == before and not (t.root / "film" / "film-01" / "voice").exists()
    assert run("scene-voice", "narration-x1", "--root", t.root, "--film", 1)[0] == 0
    before = _sha(record)
    code, out2 = run("film-estimate", "--root", t.root, "--film", 1, "--rates", t.prod_rates)
    assert code == 0 and "1 candidate(s) per shot" in out2, out2   # a Parler title: 1 candidate (Task 8b)
    assert _sha(record) == before
    code, out3 = run("film-estimate", "--root", t.root, "--film", 1, "--rates", t.prod_rates, "--by", "owner")
    assert code == 2 and "--record" in out3
    code, out3 = run("film-estimate", "--root", t.root, "--film", 1, "--rates", t.prod_rates, "--record",
                     "--by", "owner (Earnalism)", "--quote", "Keep the caps; rest on Colab")
    assert code == 0, out3
    rec = cli.Record.load(t.root)
    [ev] = [e["detail"] for e in rec.data["events"] if e["stage"] == "film_estimate"]
    assert ev["film"] == 1 and ev["candidates"] == 1 and len(ev["estimate_sha256"]) == 64
    est = cli._film_estimate(rec, 1, RATES)
    assert ev["usd"] == est["usd"] and cli.film_estimate_decided(rec, 1, est)
    # the figure the owner recorded: the first pass, the reserve and the takes, as hashed
    assert ev["figure_usd"] == est["figure_usd"] and ev["figure_cu"] == est["figure_cu"]
    assert ev["reserve"] == est["reserve"] == {"share": 0.25, "cu": est["reserve"]["cu"], "usd": est["reserve"]["usd"]}
    assert ev["takes"] == est["takes"] == 2 and ev["figure_usd"] > ev["usd"]
    assert est["jobs"][0]["job"].startswith(f"{rec.data['title_slug']}-stills-f01")


def test_estimate_uses_resolved_candidates(parler_title):
    t = parler_title
    assert run("scene-voice", "narration-x1", "--root", t.root, "--film", 1)[0] == 0
    rec = cli.Record.load(t.root)
    assert cli.stills_candidates(t.root) == 1
    one = cli._film_estimate(rec, 1, RATES)
    three = cli._film_estimate(rec, 1, RATES, candidates=3)
    assert one["candidates"] == 1 and three["stills_usd"] > one["stills_usd"]
    (t.root / "orchestrate.json").write_text(json.dumps({"stills_candidates": 2}), encoding="utf-8")
    assert cli._film_estimate(cli.Record.load(t.root), 1, RATES)["candidates"] == 2
    code, out = run("scene-voice", "narration-x1", "--root", t.root, "--film", 1, "--rates", t.prod_rates)
    assert code == 0 and "2 candidate(s) per shot" in out, out


def test_title_cu_check_counts_the_modal_part():
    """Fix round 3 (review minor 3): the ledger charges a Modal job's CU to the title's cap too, so the title check
    takes the whole film's CU; the month check takes only the Colab part (Modal is outside the Colab month cap)."""
    est = {"cu": 13.4, "figure_cu": 16.8}   # the title check takes the figure: the first pass and its reserve
    sp = {"colab_cu": 12.9}
    assert cli._cu_over(est, sp, title_room=15.0, month_room=50.0) == ["the title's"]
    assert cli._cu_over(est, sp, title_room=17.0, month_room=12.0) == ["the month's"]
    assert cli._cu_over(est, sp, title_room=17.0, month_room=13.0) == []


def test_film_estimate_names_orchestrate_json_for_a_bad_candidates_key(parler_title):
    t = parler_title
    (t.root / "orchestrate.json").write_text(json.dumps({"stills_candidates": 0}), encoding="utf-8")
    assert run("scene-voice", "narration-x1", "--root", t.root, "--film", 1)[0] == 0
    code, out = run("film-estimate", "--root", t.root, "--film", 1, "--rates", t.prod_rates)
    assert code == 2 and "stills_candidates" in out and "orchestrate.json" in out.split("Next:")[-1], out



def test_owner_decision_binds_the_exact_estimate(parler_title):
    """PR #91 review M2: the owner's decision binds the exact estimate (its sha256 and Wan resolution), not any figure
    at or below it."""
    t = parler_title
    assert run("scene-voice", "narration-x1", "--root", t.root, "--film", 1)[0] == 0
    code, out = run("film-estimate", "--root", t.root, "--film", 1, "--rates", t.prod_rates, "--record",
                    "--by", "owner (Earnalism)", "--quote", "Keep the caps; rest on Colab")
    assert code == 0, out
    rec = cli.Record.load(t.root)
    est = cli._film_estimate(rec, 1, RATES)
    assert cli.film_estimate_decided(rec, 1, est)
    assert not cli.film_estimate_decided(rec, 1, dict(est, wan_res="1280x704"))
    cheaper = dict(est, usd=est["usd"] - 1.0)   # a cheaper, different plan is another estimate
    assert not cli.film_estimate_decided(rec, 1, cheaper)
    assert not cli.film_estimate_decided(rec, 1, cli._film_estimate(rec, 1, RATES, candidates=3))


def test_estimate_text_states_figure_and_reserve(parler_title):
    """The owner reads the first pass, the reserve and the figure they record, and that the jobs are film-wide
    batches. Fails if the text still says one job per scene, or omits the reserve or the figure."""
    t = parler_title
    assert run("scene-voice", "narration-x1", "--root", t.root, "--film", 1)[0] == 0
    code, out = run("film-estimate", "--root", t.root, "--film", 1, "--rates", t.prod_rates)
    assert code == 0, out
    est = cli._film_estimate(cli.Record.load(t.root), 1, RATES)
    want = (f"first pass US${est['usd']:.2f} / {est['cu']:.1f} CU + 25 % reserve US${est['reserve']['usd']:.2f} / "
            f"{est['reserve']['cu']:.1f} CU = figure US${est['figure_usd']:.2f} / {est['figure_cu']:.1f} CU")
    assert want in out, out
    assert "film-wide batched jobs" in out and "2 take(s) per Wan shot" in out, out
    assert "one job per scene" not in out and "own set-up" not in out, out
    assert f"the whole figure's {est['figure_cu']:.1f} CU" in out, out   # the title check takes the figure


def test_candidates_is_one_after_scene_voice(parler_title):
    """D8: scene-voice precedes film-estimate, so a title root with a scene-voice manifest prices 1 candidate (the
    default is 3 only for a title without one). Fails if the default drifts back to 3 for an approved title."""
    t = parler_title
    assert run("scene-voice", "narration-x1", "--root", t.root, "--film", 1)[0] == 0
    assert any(t.root.glob("film/film-*/voice/*.scene-voice.json"))
    assert cli.stills_candidates(t.root) == 1
    est = cli._film_estimate(cli.Record.load(t.root), 1, RATES)
    assert est["candidates"] == 1 and est["shots"] > 0
    stills = [j for j in est["jobs"] if j["kind"] == "stills"]
    assert sum(1 for j in stills) >= 1 and est["stills_usd"] == pytest.approx(sum(j["usd"] for j in stills), abs=1e-3)


def test_figure_cu_not_first_pass_decides_the_title_cap():
    """The title CU check takes figure_cu (reserve included). Fails if _cu_over still reads est["cu"]."""
    est = {"cu": 12.0, "figure_cu": 15.0}
    assert cli._cu_over(est, {"colab_cu": 1.0}, title_room=13.0, month_room=50.0) == ["the title's"]
    assert cli._cu_over(est, {"colab_cu": 1.0}, title_room=15.0, month_room=50.0) == []


def test_decision_requires_the_recorded_takes(parler_title):
    """film_estimate_decided also requires `takes` to match the event (design 7.2.3). Fails if the check is dropped:
    an event with the right hash but another take count must not count as the owner's decision."""
    t = parler_title
    assert run("scene-voice", "narration-x1", "--root", t.root, "--film", 1)[0] == 0
    rec = cli.Record.load(t.root)
    est = cli._film_estimate(rec, 1, RATES)
    detail = {"film": 1, "candidates": est["candidates"], "wan_res": est["wan_res"],
              "estimate_sha256": filmestimate.sha256(est), "by": "owner", "quote": "yes"}
    rec.event("film_estimate", "owner_decided", {**detail, "takes": 1})
    assert not cli.film_estimate_decided(rec, 1, est)
    rec.event("film_estimate", "owner_decided", {**detail, "takes": est["takes"]})
    assert cli.film_estimate_decided(rec, 1, est)
