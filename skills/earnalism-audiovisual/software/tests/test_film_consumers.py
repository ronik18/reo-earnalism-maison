"""Task 11: the film-stage consumers (stills prompt prefix, pace advice, cast assignment, the score arc's music route,
specs and edge stings) read the owner-CONFIRMED input only (makeinputs.require). A title with no proposal behaves
byte-identically to before P3; a proposal the owner has not confirmed (or whose confirmation is stale) is refused
naming the exact owner make-confirm command. No network, no spend: tmp_path titles, the fixture roster and the CC0
VCSL samples read in place."""
import hashlib
import json
import re
import zipfile
from pathlib import Path
from unittest import mock

import pytest

from eav import budget, cli, colab_jobs, compose, cue, eleven, makeinputs, orchestrate, scorearc, shotplan, stylepacks
from eav.record import Record

from tests._makeharness import network_blocked
from tests import _media as media
from tests._media import ff, skip_unless_recorded_toolchain
from tests.test_cli import run
from tests.test_colab_jobs import RATES
from tests.test_makequote import eled, inputs_for, rates_copy, reconfirm, t  # noqa: F401  (fixtures)
from tests.test_p3_characterization import STILLS_SPEC, bundle_sha, frozen, scene_mix_result

FIRST, SECOND = "f01s001", "f01s002"
LAST_EP1 = FIRST          # the fixture's two scenes make two one-scene episodes


@pytest.fixture(autouse=True)
def _offline():
    with network_blocked():
        yield


def episodes_plan(t, split=((FIRST,), (SECOND,))):
    """A two-episode plan for the Title (planned on its measured scene timing, as `episodes --plan` writes it)."""
    doc = {"schema": "eav.episodes/1", "film": 1, "head_s": 0, "tail_s": 0, "acts": [],
           "episodes": [{"n": k + 1, "scenes": list(s)} for k, s in enumerate(split)],
           "scenes": {sid: {"episode": k + 1, "episode_end": sid == s[-1]}
                      for k, s in enumerate(split) for sid in s}}
    (t.fdir).mkdir(parents=True, exist_ok=True)
    (t.fdir / "episodes.plan.json").write_text(json.dumps(doc), encoding="utf-8")


def gated_voice(t, sid, total=11.5):
    """A speech-like narration (bursts and gaps, 48 kHz) of the scene's measured length, where the Title's own is a
    continuous tone the master would have to limit."""
    out = t.fdir / "voice" / f"{sid}.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    ff("-f", "lavfi", "-i", f"aevalsrc=0.3*sin(2*PI*220*t)*lt(mod(t\\,3)\\,1.8):s=48000:d={total}", "-ac", "1", str(out))


def ready_scene(t, sid):
    t.timing(sid)
    t.paper_edit(sid)
    t.approve(sid)


def stills_bundle(t, spec=None):
    """The stills job.json (parsed) built on the title's own record."""
    rec = t.rec()
    out = t.root / "jobs"
    out.mkdir(exist_ok=True)
    ledger = budget.Ledger(t.d / "bundle-ledger.json")
    r = colab_jobs.build_job("stills", rec, dict(spec or STILLS_SPEC), ledger, RATES, out, month="2026-11")
    with zipfile.ZipFile(r["inputs_zip"]) as z:
        return json.loads(z.read("job.json"))


def pack_of(t):
    return makeinputs.resolved(t.rec(), t.root, "style_pack")


# ------------------------------------------------------------------------------------------------ stills prefix
def test_stills_prefix_only_with_confirmed_pack(t):
    # no proposal at all: byte-identical to the frozen bundle of Task 1
    assert bundle_sha("stills", STILLS_SPEC, t.d / "plain") == frozen()["stills_bundle"]
    base = stills_bundle(t)
    assert "style_pack" not in base and [i["prompt"] for i in base["items"]] == [
        f"{s['prompt']} {colab_jobs.HOUSE_STYLE}" for s in STILLS_SPEC["items"]]
    inputs_for(t.root, ["en"])
    t.rec().data  # the record is unchanged by confirming; the next build reads the confirmed pack
    got = stills_bundle(t, {**STILLS_SPEC, "job_id": "stills-packed"})
    pack = pack_of(t)
    prefix = pack["definition"]["visual"]["prompt_prefix"]
    for it, s in zip(got["items"], STILLS_SPEC["items"]):
        assert it["prompt"] == f"{prefix} {s['prompt']} {colab_jobs.HOUSE_STYLE}"
        assert it["prompt"].startswith(prefix) and it["prompt"].endswith(colab_jobs.HOUSE_STYLE)
    assert got["style_pack"] == {"id": pack["pack"], "version": pack["definition"]["version"],
                                 "sha256": stylepacks.sha256(pack["pack"])}


def test_stills_prefix_counts_toward_the_t5_limit(t):
    inputs_for(t.root, ["en"])
    prefix = pack_of(t)["definition"]["visual"]["prompt_prefix"]
    words, content = [], ""
    while colab_jobs.estimate_t5_tokens(f"{content} {colab_jobs.HOUSE_STYLE}") <= colab_jobs.T5_ESTIMATE_LIMIT - 1:
        words.append("lamp")
        content = " ".join(words)
    content = " ".join(words[:-1])          # fits alone with the house style ...
    assert colab_jobs.estimate_t5_tokens(f"{content} {colab_jobs.HOUSE_STYLE}") <= colab_jobs.T5_ESTIMATE_LIMIT
    assert colab_jobs.estimate_t5_tokens(f"{prefix} {content} {colab_jobs.HOUSE_STYLE}") > colab_jobs.T5_ESTIMATE_LIMIT
    with pytest.raises(ValueError, match="over its limit"):    # ... and is refused once the prefix is added
        stills_bundle(t, {"job_id": "stills-long", "items": [{"key": "a", "prompt": content, "seed": 1}]})


def test_stills_refuse_a_pack_that_is_only_proposed(t):
    inputs_for(t.root, ["en"], confirm=())
    with pytest.raises(ValueError) as e:
        stills_bundle(t)
    msg = str(e.value)
    assert "proposed" in msg and "make-confirm" in msg and "--slot treatment+style_pack" in msg and "--record --sha" in msg
    assert not (t.root / "jobs").exists() or not any((t.root / "jobs").iterdir())


def test_stills_stale_confirmation_gives_no_prefix(t):
    inputs_for(t.root, ["en"])
    p = makeinputs.path(t.root, "style_pack")
    doc = json.loads(p.read_text())
    doc["reasons"] = list(doc.get("reasons") or []) + ["edited after the owner confirmed it"]
    p.write_text(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="make-confirm"):
        stills_bundle(t)


def _mix_in(tmp_path, name, **kw):
    d = tmp_path / name
    d.mkdir()
    return scene_mix_result(d, **kw)


def test_no_arc_mix_deterministic_and_unchanged_by_p3(tmp_path):
    """Any toolchain: two runs of the no-arc mix are byte-identical, and the no-arc call is byte-identical to the run
    with every steer/arc input explicitly absent (compared with fresh runs in this environment)."""
    a, b = _mix_in(tmp_path, "a"), _mix_in(tmp_path, "b")
    c = _mix_in(tmp_path, "c", steer=cue.Steer())
    assert a == b                                                   # determinism: mix, bed and every measurement
    assert a == c                                                   # no steer/arc input: nothing moves
    assert a["mix"]["bed_sha256"] == a["bed_wav_sha256"]


def test_no_arc_mix_structure_matches_frozen(tmp_path):
    """Any toolchain: the measurements and margins equal the frozen ones, the audio-analysis floats within 0.05 dB.
    The file hashes (bed_sha256, voice_sha256) are bytes of the toolchain, the byte pin's business."""
    got, want = _mix_in(tmp_path, "a")["mix"], frozen()["scene_mix"]["mix"]
    assert set(got) == set(want)
    for k in want:
        if k.endswith("_sha256"):
            assert len(got[k]) == 64
        else:
            assert got[k] == pytest.approx(want[k], abs=0.05), k


def test_no_arc_mix_byte_identical(tmp_path):
    """cue.scene_mix on the Task 1 fixture: no arc, and no confirmed input anywhere, is the frozen sha. The bytes are
    those of the numpy/ffmpeg build that froze them, so the pin applies only on the recorded toolchain."""
    want = frozen()["scene_mix"]
    skip_unless_recorded_toolchain(want["toolchain"])
    got = scene_mix_result(tmp_path)
    assert got["mix_wav_sha256"] == want["mix_wav_sha256"] and got["bed_wav_sha256"] == want["bed_wav_sha256"]
    assert got["mix"] == want["mix"]


def test_byte_pin_is_skipped_on_another_toolchain(monkeypatch):
    other = {**media.toolchain_fingerprint(), "ffmpeg": "ffmpeg version 0.0-other"}
    monkeypatch.setattr(media, "toolchain_fingerprint", lambda: other)
    with pytest.raises(pytest.skip.Exception) as e:
        skip_unless_recorded_toolchain(frozen()["scene_mix"]["toolchain"])
    assert "0.0-other" in str(e.value) and "6.1.1" in str(e.value)


# ------------------------------------------------------------------------------------------------ score-arc command
def score_arc(t, *extra, film=1):
    return run("score-arc", "--root", t.root, "--film", film, *extra)


def confirmed_title(t, eled, **choose):
    t.config(closing="Thus ends the tale.")
    inputs_for(t.root, ["en"], choose=choose or None)
    episodes_plan(t)
    for sid in t.sids:
        t.timing(sid)
    return t


def test_score_arc_refuses_unconfirmed(t):
    inputs_for(t.root, ["en"], confirm=("treatment", "cast"))      # the arc is proposed; the owner has not confirmed it
    code, out = score_arc(t, "--write-specs")
    assert code == 2 and "Next:" in out
    nxt = out.split("Next:")[-1]
    assert "make-confirm" in nxt and "--slot score_arc" in nxt and "--record --sha" in nxt
    sha = makeinputs.read_proposal(t.root, "score_arc")[1]
    assert sha in nxt                                              # the exact command, with the exact proposal sha
    assert not (t.root / "specs").exists() or not list((t.root / "specs").glob("*.json"))


def test_score_arc_without_any_proposal_names_make(t):
    code, out = score_arc(t)
    assert code == 2 and "Next:" in out and " make --root " in out.split("Next:")[-1]


def test_score_arc_write_specs_never_overwrites(t, eled):
    confirmed_title(t, eled)
    (t.root / "specs").mkdir(exist_ok=True)
    mine = t.root / "specs" / f"{FIRST}.cue.json"
    mine.write_bytes(b'{"tonic": "A"}\n')                         # written by hand after the arc was confirmed
    code, out = score_arc(t, "--write-specs")
    assert code == 0, out
    assert mine.read_bytes() == b'{"tonic": "A"}\n'
    for name in (f"{FIRST}.music.json", f"{FIRST}.fx.json", f"{SECOND}.music.json", f"{SECOND}.cue.json"):
        assert (t.root / "specs" / name).is_file(), name
    arc = makeinputs.resolved(t.rec(), t.root, "score_arc")
    assert json.loads((t.root / "specs" / f"{SECOND}.cue.json").read_text())["tonic"] == arc["motif"]["tonic"]
    before = {p.name: p.read_bytes() for p in (t.root / "specs").glob("*.json")}
    code, out = score_arc(t, "--write-specs")                      # a second run changes nothing
    assert code == 0 and "Wrote 0 file(s)" in out
    assert {p.name: p.read_bytes() for p in (t.root / "specs").glob("*.json")} == before


def test_score_arc_skip_scene_gets_nothing(t, eled):
    t.config(closing="Thus ends the tale.")
    (t.root / "specs").mkdir(exist_ok=True)
    scored = t.root / "specs" / f"{SECOND}.cue.json"
    scored.write_bytes(b'{"tonic": "G"}\n')                       # already scored before the arc was proposed
    inputs_for(t.root, ["en"])
    episodes_plan(t)
    for sid in t.sids:
        t.timing(sid)
    assert makeinputs.resolved(t.rec(), t.root, "score_arc")["skip_scenes"] == [SECOND]
    code, out = score_arc(t, "--write-specs")
    assert code == 0, out
    assert scored.read_bytes() == b'{"tonic": "G"}\n'
    assert sorted(p.name for p in (t.root / "specs").glob(f"{SECOND}.*")) == [f"{SECOND}.cue.json"]
    assert (t.root / "specs" / f"{FIRST}.music.json").is_file()
    assert "already scored" in out


def test_score_arc_shows_the_plan_without_writing(t, eled):
    confirmed_title(t, eled)
    code, out = score_arc(t)
    assert code == 0 and FIRST in out and SECOND in out and "route vcsl" in out
    assert not (t.root / "specs").exists() or not list((t.root / "specs").glob("*.json"))


def test_score_arc_uses_the_owners_route_not_the_file(t, eled):
    confirmed_title(t, eled, score_arc="ace-step")
    arc = makeinputs.resolved(t.rec(), t.root, "score_arc")
    assert arc["route"] == "ace-step" and makeinputs.read_proposal(t.root, "score_arc")[0]["route"] == "vcsl"
    code, out = score_arc(t, "--write-specs", "--rates", t.rates)
    assert code == 0, out
    spec = json.loads((t.root / "specs" / f"{FIRST}.music.json").read_text())
    assert [i["role"] for i in spec["items"]] == list(cue.ROLES) and "edges" not in spec
    assert not (t.root / "specs" / f"{FIRST}.fx.json").exists()     # no local stings on the paid route
    assert spec == scorearc.music_spec(arc, FIRST, float(t.scenes[FIRST]["seconds"]))


def test_quote_and_build_share_music_jobs_build_side(t, eled):
    from eav import makequote
    confirmed_title(t, eled, score_arc="ace-step")
    spy = mock.Mock(wraps=scorearc.music_jobs)
    with mock.patch.object(scorearc, "music_jobs", spy):
        code, out = score_arc(t, "--rates", t.rates)
        assert code == 0, out
        assert spy.call_count == 1
        arc, plan, rates = spy.call_args.args
        quoted = makequote.quote(t.root, ["en"], t.rates, eleven_ledger=eled,
                                 config={"closing": "Thus ends the tale."})
    assert spy.call_count == 2
    assert spy.call_args_list[0] == spy.call_args_list[1]            # the very same arguments, so the same jobs
    assert arc == makeinputs.resolved(t.rec(), t.root, "score_arc") and arc["route"] == "ace-step"
    jobs = scorearc.music_jobs(arc, plan, rates)
    assert f"{len(jobs)} ACE-Step music job(s), about US${sum(j['usd'] for j in jobs):.2f}" in out
    assert quoted["inputs"]["score"]["jobs"] == len(jobs)


def test_ace_step_route_needs_rates(t, eled):
    confirmed_title(t, eled, score_arc="ace-step")
    (t.root / "orchestrate.json").unlink(missing_ok=True)
    code, out = score_arc(t, "--write-specs")
    assert code == 2 and "rates" in out and not list((t.root / "specs").glob("*.json"))


# ------------------------------------------------------------------------------------------------ job music gates
def local_job(t, sid=FIRST, job_id=None):
    spec = t.root / "specs" / f"{sid}.music.json"
    args = ["job", "music", "--root", t.root, "--film", 1, "--rates", t.rates, "--spec", spec, "--local"]
    return run(*args, *(["--job-id", job_id] if job_id else []))


def test_local_music_refuses_a_proposed_arc(t):
    inputs_for(t.root, ["en"], confirm=("treatment", "cast"))
    spec = t.root / "local.json"
    spec.write_text(json.dumps({"scene": FIRST, "seconds": 7.5}), encoding="utf-8")
    code, out = run("job", "music", "--root", t.root, "--rates", t.rates, "--spec", spec, "--local")
    assert code == 2 and "--slot score_arc" in out and "make-confirm" in out
    assert not [j for j in cli._jobs(t.rec()) if j["kind"] == "music"]


def test_local_music_refuses_without_any_arc_and_ignores_a_named_file(t):
    spec = t.root / "local.json"
    spec.write_text(json.dumps({"scene": FIRST, "seconds": 7.5}), encoding="utf-8")
    code, out = run("job", "music", "--root", t.root, "--rates", t.rates, "--spec", spec, "--local")
    assert code == 2 and " make --root " in out
    spec.write_text(json.dumps({"scene": FIRST, "seconds": 7.5, "arc": "arc.json"}), encoding="utf-8")
    code, out = run("job", "music", "--root", t.root, "--rates", t.rates, "--spec", spec, "--local")
    assert code == 2 and "confirmed" in out


def test_local_music_uses_the_confirmed_route(t, eled):
    confirmed_title(t, eled, score_arc="ace-step")        # the file says vcsl; the owner chose ace-step
    assert makeinputs.read_proposal(t.root, "score_arc")[0]["route"] == "vcsl"
    spec = t.root / "local.json"
    spec.write_text(json.dumps({"scene": FIRST, "seconds": 7.5}), encoding="utf-8")
    code, out = run("job", "music", "--root", t.root, "--rates", t.rates, "--spec", spec, "--local")
    assert code == 2 and "vcsl" in out
    assert not [j for j in cli._jobs(t.rec()) if j["kind"] == "music"]


def test_paid_music_job_follows_the_confirmed_route(t, eled):
    confirmed_title(t, eled)                                       # vcsl confirmed: a paid job would spend against it
    score_arc(t, "--write-specs")
    code, out = run("job", "music", "--root", t.root, "--film", 1, "--rates", t.rates, "--spec",
                    t.root / "specs" / f"{FIRST}.music.json")
    assert code == 2 and "vcsl" in out and "--local" in out
    assert not [j for j in cli._jobs(t.rec()) if j["kind"] == "music"]


def test_paid_music_job_refuses_a_proposed_arc(t):
    inputs_for(t.root, ["en"], confirm=("treatment", "cast"))
    spec = t.root / "m.json"
    spec.write_text(json.dumps(scorearc.music_spec(
        dict(makeinputs.read_proposal(t.root, "score_arc")[0], route="ace-step"), FIRST, 7.5)), encoding="utf-8")
    code, out = run("job", "music", "--root", t.root, "--film", 1, "--rates", t.rates, "--spec", spec)
    assert code == 2 and "--slot score_arc" in out


def test_ace_step_job_builds_from_the_written_spec(t, eled):
    confirmed_title(t, eled, score_arc="ace-step")
    assert score_arc(t, "--write-specs", "--rates", t.rates)[0] == 0
    ready_scene(t, FIRST)
    code, out = run("job", "music", "--root", t.root, "--film", 1, "--rates", t.rates, "--spec",
                    t.root / "specs" / f"{FIRST}.music.json")
    assert code == 0, out
    assert [j["kind"] for j in cli._jobs(t.rec())] == ["music"]


def test_title_without_inputs_builds_music_as_before(t):
    ready_scene(t, FIRST)
    spec = t.root / "m.json"
    spec.write_text(json.dumps({"scene": FIRST, "items": [{"key": "m1", "role": "drone", "prompt": "soft piano",
                                                           "seed": 3, "duration_s": 30}]}), encoding="utf-8")
    code, out = run("job", "music", "--root", t.root, "--film", 1, "--rates", t.rates, "--spec", spec)
    assert code == 0, out


def sceneless_music_spec(t):
    spec = t.root / "m-sceneless.json"
    spec.write_text(json.dumps({"items": [{"key": "m1", "role": "drone", "prompt": "soft piano", "seed": 3,
                                           "duration_s": 30}]}), encoding="utf-8")
    return spec


def test_scene_less_paid_music_refused_under_vcsl_route(t, eled):
    confirmed_title(t, eled)                                       # vcsl confirmed by the owner
    ready_scene(t, FIRST)
    code, out = run("job", "music", "--root", t.root, "--film", 1, "--rates", t.rates, "--spec", sceneless_music_spec(t))
    assert code == 2 and "make-confirm" in out and "--slot score_arc --choose ace-step" in out
    assert not [j for j in cli._jobs(t.rec()) if j["kind"] == "music"]


def test_paid_music_allowed_when_owner_chose_ace_step(t, eled):
    confirmed_title(t, eled, score_arc="ace-step")
    ready_scene(t, FIRST)
    code, out = run("job", "music", "--root", t.root, "--film", 1, "--rates", t.rates, "--spec", sceneless_music_spec(t))
    assert code == 0, out
    assert [j["kind"] for j in cli._jobs(t.rec())] == ["music"]


def test_title_without_arc_unchanged(t):
    ready_scene(t, FIRST)
    code, out = run("job", "music", "--root", t.root, "--film", 1, "--rates", t.rates, "--spec", sceneless_music_spec(t))
    assert code == 0, out


# ------------------------------------------------------------------------------------------------ edge stings
def test_edge_stings_reach_the_scene_mix(t, eled):
    confirmed_title(t, eled)
    assert score_arc(t, "--write-specs")[0] == 0
    fx = json.loads((t.root / "specs" / f"{LAST_EP1}.fx.json").read_text())
    [sting] = fx["foley"]
    assert sting["path"].endswith(f"{LAST_EP1}-cliffhanger_sting.wav")
    arc = makeinputs.resolved(t.rec(), t.root, "score_arc")
    want_dur = arc["edges"]["cliffhanger_sting_s"]
    assert sting["at"] == pytest.approx(11.5 - want_dur)            # the measured scene length, the sting at its tail
    cuej = json.loads((t.root / "specs" / f"{LAST_EP1}.cue.json").read_text())
    assert cuej == {"tonic": arc["motif"]["tonic"], "fx": f"specs/{LAST_EP1}.fx.json"}
    music = json.loads((t.root / "specs" / f"{LAST_EP1}.music.json").read_text())
    assert music["seconds"] == 11.5 and [e["kind"] for e in music["edges"]] == ["cliffhanger_sting"]
    # compose, import and mix for real: the sting is in the scene's mix, within the cue's own gates
    job = orchestrate._job_id(t.slug, "music", LAST_EP1)
    code, out = local_job(t, job_id=job)
    assert code == 0, out
    assert run("import", job, "--root", t.root, "--from", t.root / "jobs" / job / "outputs")[0] == 0
    gated_voice(t, LAST_EP1)
    t.paper_edit(LAST_EP1)
    t.approve(LAST_EP1)
    code, out = run("cue", "--root", t.root, "--film", 1, "--scene", LAST_EP1, "--stems", job, "--pick", "--tonic",
                    arc["motif"]["tonic"])
    assert code == 0, out
    code, out = run("cue", "--root", t.root, "--film", 1, "--scene", LAST_EP1, "--stems", job, "--fx",
                    t.root / cuej["fx"])
    assert code == 0, out
    mix = json.loads((t.fdir / "audio" / f"{LAST_EP1}.mix.json").read_text())
    assert mix["true_peak"] <= cue.TRUE_PEAK_MAX
    assert cue.MARGIN_RANGE[0] <= mix["voice_over_music_db"] <= cue.MARGIN_RANGE[1]
    [placed] = mix["fx"]["foley"]
    assert placed["path"].endswith(f"{LAST_EP1}-cliffhanger_sting.wav")
    assert placed["licence"]["licence"] == cue.OWNED_LICENCE and placed["licence"]["basis"] == cue.OWNED_RULE


# ------------------------------------------------------------------------------------------------ step text
MUSIC_TEXT = ("Write music.json for scene {sid} (\"scene\": \"{sid}\", stems with \"role\" drone, solo or phrase, three "
              "seeds each; references/film-recipe.md), then eav job music --root {root} --film 1 --rates "
              "<rates.json> --spec music.json (stems already made for this scene: eav adopt --root {root} --spec "
              "adopt.json, 0 CU)")


def to_music_build(t, sid):
    t.voice(sid)
    t.timing(sid)
    t.paper_edit(sid)
    t.approve(sid)
    job = t.stills(sid, imported=False)
    t.imported(job)
    t.pick(sid, job)
    clips = t.job("film_clips", sid, items=[{"key": f"{sid}-2a", "shot": 2}])
    t.imported(clips)
    state, text = t.state(sid)
    assert state == "music_build"
    return text


def test_music_text_unchanged_without_arc(t):
    text = to_music_build(t, FIRST)
    assert text == MUSIC_TEXT.format(sid=FIRST, root=t.root).replace("eav ", f"{cli.PROG} ")
    inputs_for(t.root, ["en"], confirm=("treatment", "cast"))       # proposed, not confirmed: still the same text
    assert t.state(FIRST)[1] == text


def test_music_text_names_score_arc_when_confirmed(t, eled):
    old = to_music_build(t, FIRST)
    confirmed_title(t, eled)
    new = t.state(FIRST)[1]
    assert new.endswith(old) and new != old
    assert f"score-arc --root {t.root} --film 1 --write-specs" in new and "route vcsl" in new


def music_argv(t):
    cfg = t.config()
    rec = t.rec()
    [s] = orchestrate._scene_steps(rec, t.root, cfg, 1, "film-01", FIRST, orchestrate._ledger(rec),
                                   orchestrate._rates(cfg), "2026-12", set())
    assert s.state == "music_build", s
    return s.argv


def test_orchestrate_builds_a_confirmed_local_route_with_local(t, eled):
    confirmed_title(t, eled)
    score_arc(t, "--write-specs")
    to_music_build(t, FIRST)
    argv = music_argv(t)
    assert argv[:2] == ["job", "music"] and "--local" in argv


def test_orchestrate_builds_the_paid_route_without_local(t, eled):
    confirmed_title(t, eled, score_arc="ace-step")
    score_arc(t, "--write-specs", "--rates", t.rates)
    to_music_build(t, FIRST)
    argv = music_argv(t)
    assert argv[:2] == ["job", "music"] and "--local" not in argv


def test_orchestrate_music_argv_unchanged_without_an_arc(t):
    spec = t.root / "specs" / f"{FIRST}.music.json"
    spec.parent.mkdir(exist_ok=True)
    spec.write_text("{}", encoding="utf-8")
    to_music_build(t, FIRST)
    assert "--local" not in music_argv(t)


# ------------------------------------------------------------------------------------------------ cast assignment
def test_assign_voices_reads_the_confirmed_cast_only(t):
    from tests.test_makequote import ROSTER
    inputs_for(t.root, ["en"], confirm=("treatment",))                 # the cast is proposed, not confirmed
    with mock.patch.object(eleven, "ROSTER", ROSTER):
        with pytest.raises(ValueError) as e:
            eleven._confirmed_cast(t.root)
        assert "make-confirm" in str(e.value) and "--slot cast" in str(e.value)
        inputs_for(t.root, ["en"], confirm=("treatment", "cast"))
        got = eleven._confirmed_cast(t.root)
        assert got["complete"] is True and got["schema"] == makeinputs.autocast.SCHEMA
        spy = mock.Mock(return_value={"speakers": {}})
        with mock.patch.object(eleven, "assign_voices", spy):
            eleven.cmd_split_takes(mock.Mock(assign_voices=True, root=t.root))
        assert spy.call_args.kwargs["confirmed"] == got


def test_assign_voices_without_a_cast_proposal_is_as_before(t):
    assert eleven._confirmed_cast(t.root) is None
    spy = mock.Mock(return_value={"speakers": {}})
    with mock.patch.object(eleven, "assign_voices", spy):
        eleven.cmd_split_takes(mock.Mock(assign_voices=True, root=t.root))
    assert spy.call_args.kwargs["confirmed"] is None


# ------------------------------------------------------------------------------------------------ plan-shots advice
def three_shots(t):
    """The scene's paper edit as three shots (2.9, 2.95 and 5.65 s): every pack's hint excludes at least one."""
    t.timing(FIRST)
    t.paper_edit(FIRST)
    p = shotplan.paths(t.fdir, FIRST)["input"]
    inp = json.loads(p.read_text())
    a, b = inp["shots"]
    inp["shots"] = [dict(a, beats=[0, 0]), dict(a, beats=[1, 1], transition_in="dissolve"), dict(b, beats=[2, 2], plants=[1])]
    inp["peak"] = {"shot": 3, "at": 9.0}
    p.write_text(json.dumps(inp), encoding="utf-8")


def plan_shots(t, *extra):
    bible = t.root / "specs" / "world-bible.json"
    bible.parent.mkdir(exist_ok=True)
    bible.write_text(json.dumps({"characters": {}}), encoding="utf-8")
    return run("plan-shots", "--root", t.root, "--film", 1, "--scene", FIRST, "--bible", bible, *extra)


def non_advice(out):
    return [ln for ln in out.splitlines() if not ln.startswith("P?:") and not ln.startswith("Wrote ")]


def test_pace_advice_is_soft(t):
    three_shots(t)
    base_code, base = plan_shots(t)
    assert not any(ln.startswith("P?: shot") for ln in base.splitlines())
    inputs_for(t.root, ["en"])
    pack = json.loads(json.dumps(pack_of(t)["definition"]))
    sp = json.loads(shotplan.paths(t.fdir, FIRST)["plan"].read_text())
    lo, hi = pack["pacing"]["shot_seconds_hint"]
    long_shots = [s for s in sp["shots"] if not lo <= s["end"] - s["start"] <= hi]
    assert long_shots, "the fixture scene has a shot outside the pack's hint"
    code, out = plan_shots(t)
    assert code == base_code == 0
    advice = [ln for ln in out.splitlines() if ln.startswith("P?: shot")]
    assert len(advice) == len(long_shots) and "advice only, never a refusal" in advice[0]
    assert non_advice(out) == non_advice(base)                       # validate/check results are untouched
    assert shotplan.check(sp) == shotplan.check(json.loads(shotplan.paths(t.fdir, FIRST)["plan"].read_text()))
    # the advice is the pack's own function, applied to the confirmed pack
    assert advice == stylepacks.pace_advice(sp, pack)


def test_pace_advice_never_uses_a_proposed_pack(t):
    three_shots(t)
    base_code, base = plan_shots(t)
    inputs_for(t.root, ["en"], confirm=())
    code, out = plan_shots(t)
    assert code == base_code
    assert not any(ln.startswith("P?: shot") for ln in out.splitlines())
    [note] = [ln for ln in out.splitlines() if ln.startswith("P?:")]
    assert "not confirmed" in note and "make-confirm" in note and "--slot treatment+style_pack" in note
    assert non_advice(out) == non_advice(base)
