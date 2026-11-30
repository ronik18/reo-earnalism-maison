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
        est = filmestimate.estimate({sp["scene_id"]: sp}, RATES, candidates=3)
        assert est["usd"] == pytest.approx(cli._scene_usd(sp, RATES), abs=0.01)
        assert est["stills_jobs"] == 1 and est["clips_jobs"] == 1
        assert est["shots"] == 12 and est["wan_clips"] == (2 if wan_at else 0)


def test_film_is_priced_as_the_per_scene_jobs():
    """Defect A (30 Nov 2026): orchestrate builds one job per scene and kind (<slug>-<kind>-<scene>), each with its
    own set-up, so the film's figure is the sum of the scenes' figures: no batching across scenes."""
    plans = {f"f01s{k:03d}": _sp(f"f01s{k:03d}", wan_at=5 if k % 3 == 0 else None) for k in range(1, 29)}
    est = filmestimate.estimate(plans, RATES, candidates=3)
    assert est["usd"] == pytest.approx(sum(cli._scene_usd(sp, RATES) for sp in plans.values()), abs=0.01)
    assert est["shots"] == 28 * 12 and est["stills_jobs"] == 28 and est["clips_jobs"] == 28
    assert {j["scene"] for j in est["jobs"]} == set(plans)
    assert all(j["seconds"] <= 3600 for j in est["jobs"] if j["kind"] == "stills")
    assert all(j["seconds"] <= cli.colab_jobs.FILM_SESSION_S for j in est["jobs"] if j["kind"] == "film_clips")


def _job_computes(tmp, sid, shots, candidates, wan_res, rates):
    """The compute blocks `job` reserves for one scene, built from real specs with the build's own functions: the
    stills job (cmd_job: chunk_sizes, each chunk derived as _chunk_plan derives it) and the film_clips job
    (_film_clips_scene_spec's depth stills of the glide shots, split_film_spec's sessions)."""
    out = []
    spec = {"scene": sid, "items": [{"key": f"{sid}-{n}", "candidates": candidates} for n in range(1, len(shots) + 1)]}
    full = colab_jobs.derive_compute("stills", spec, rates, colab_jobs.job_items("stills", spec))
    out += [colab_jobs.derive_compute("stills", spec, rates, k) for k in colab_jobs.chunk_sizes(full, rates)]
    art = tmp / sid
    art.mkdir()
    items, depth = [], []
    w, h = (int(x) for x in wan_res.split("x"))
    for n, (_, _, motion, clips) in enumerate(shots, 1):
        key = f"{sid}-{n}"
        (art / f"{key}.png").write_bytes(key.encode())
        if motion == "glide":
            depth.append(f"{key}.png")
        for k in range(clips if motion == "wan" else 0):
            items.append({"key": key if k == 0 else f"{key}-c{k}", "image": f"{key}.png" if k == 0 else None,
                          "continue_from": None if k == 0 else (key if k == 1 else f"{key}-c{k - 1}"),
                          "seed": 1, "prompt": "a beat", "width": w, "height": h, "shot": n})
    if items or depth:
        film = {"scene": sid, "art_dir": str(art), "items": items, **({"depth_stills": depth} if depth else {})}
        out += [colab_jobs.derive_compute("film_clips", sub, rates, colab_jobs.job_items("film_clips", sub))
                for sub in colab_jobs.split_film_spec(film, rates)]
    return out


def test_estimate_equals_the_sum_of_the_per_scene_job_forecasts(tmp_path):
    """The figure the owner decides on is what the build reserves: per scene, per kind, each job (stills chunk or
    film_clips session) with its own set-up, priced with budget.forecast / budget.gpu_seconds on the job's compute
    block. The fixture film has a scene whose stills need two chunks and one whose clips need two sessions."""
    glide = lambda a: (a, a + 5.0, "glide", 0)   # noqa: E731
    plans = {
        "f01s001": {"shots": [glide(0.0), (5.0, 12.2, "wan", 2), glide(12.2), glide(17.2)]},
        "f01s002": {"shots": [glide(5.0 * k) for k in range(40)]},                       # 120 stills: 2 chunks
        "f01s003": {"shots": [glide(0.0), (5.0, 12.2, "wan", 2), glide(12.2), (17.2, 24.4, "wan", 2)]},  # 2 sessions
    }
    computes = []
    for sid, plan in plans.items():
        computes += _job_computes(tmp_path, sid, plan["shots"], 3, "1280x704", RATES)
    est = filmestimate.estimate(plans, RATES, candidates=3, wan_res="1280x704")
    kinds = [c["kind"] for c in computes]
    assert kinds.count("stills") == 4 and kinds.count("film_clips") == 4   # stills 1 + 2 + 1, film_clips 1 + 1 + 2
    assert len(est["jobs"]) == len(computes)
    assert est["stills_jobs"] == kinds.count("stills") and est["clips_jobs"] == kinds.count("film_clips")
    assert est["cu"] == pytest.approx(round(sum(budget.forecast(c, RATES) for c in computes), 3), abs=1e-3)
    usd = sum(modal_run.usd_estimate(budget.gpu_seconds(c, RATES), [filmestimate.GPU_NAMES[c.get("gpu", "l4")]],
                                     RATES) for c in computes)
    assert est["usd"] == pytest.approx(usd, abs=1e-3)
    assert sorted(j["cu"] for j in est["jobs"]) == pytest.approx(sorted(budget.forecast(c, RATES) for c in computes))
    assert [j["scene"] for j in est["jobs"]] == ["f01s001"] * 2 + ["f01s002"] * 3 + ["f01s003"] * 3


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
    assert sd["wan_clips"] == hd["wan_clips"] == 2 and sd["clips_usd"] < hd["clips_usd"]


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
    assert "against the title's 60 CU" in out and "the month's 100 CU" in out, out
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
    est = {"cu": 16.8}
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
