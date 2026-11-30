"""eav film-estimate (owner decision C, 30 Nov 2026): the batched figure of a whole film before any GPU job, split
between the title's remaining Modal cap and Colab CU. Rates are a copy of production/audiovisual/rates.json."""
import copy
import hashlib
import json
from pathlib import Path

import pytest

from eav import cli, filmestimate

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


def test_batched_is_cheaper_than_per_scene():
    plans = {f"f01s{k:03d}": _sp(f"f01s{k:03d}", wan_at=5 if k % 3 == 0 else None) for k in range(1, 29)}
    est = filmestimate.estimate(plans, RATES, candidates=3)
    assert est["usd"] < sum(cli._scene_usd(sp, RATES) for sp in plans.values())
    assert est["shots"] == 28 * 12 and est["stills_jobs"] >= 1
    assert all(j["seconds"] <= 3600 for j in est["jobs"] if j["kind"] == "stills")
    assert all(j["seconds"] <= cli.colab_jobs.FILM_SESSION_S for j in est["jobs"] if j["kind"] == "film_clips")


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
    assert all_modal["colab_jobs"] == 0 and all_modal["modal_usd"] == pytest.approx(est["usd"])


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
