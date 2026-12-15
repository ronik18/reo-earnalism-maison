import unittest
import wave

import numpy as np
import pytest

from eav import cue
from tests._media import rms_db, samples

SR = 48000
TOTAL = 12.0
_rng = np.random.default_rng(3)


def _wav(path, x):
    x = np.asarray(x, np.float32)
    st = np.stack([x, x], axis=1) if x.ndim == 1 else x
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())


def _t(s):
    return np.arange(int(s * SR)) / SR


def _tone(freqs, s, amp=0.3):
    return amp * sum(np.sin(2 * np.pi * f * _t(s)) for f in freqs) / len(freqs)


def _stems(d, s=14.0):
    d.mkdir(parents=True, exist_ok=True)
    t = _t(s)
    _wav(d / "drone.wav", _tone([146.83, 293.66], s) * (1 + 0.1 * np.sin(2 * np.pi * 0.2 * t)))
    kick = np.zeros(len(t))                               # 2 Hz pulse of 60 Hz thumps: no tonic, low, pulsed
    for b in np.arange(0, s, 0.5):
        i = int(b * SR)
        m = min(int(0.12 * SR), len(t) - i)
        kick[i:i + m] = 0.6 * np.sin(2 * np.pi * 60 * t[:m]) * np.exp(-t[:m] * 30)
    _wav(d / "kick.wav", kick)
    pluck = np.zeros(len(t))                              # sparse irregular plucks on G / C
    for b, f in zip([0.7, 2.9, 3.6, 6.2, 8.8, 9.5, 11.7], [392, 523, 392, 523, 392, 523, 392]):
        i = int(b * SR)
        m = min(int(0.9 * SR), len(t) - i)
        pluck[i:i + m] = 0.4 * np.sin(2 * np.pi * f * t[:m]) * np.exp(-t[:m] * 4)
    _wav(d / "pluck.wav", pluck)
    _wav(d / "chord.wav", _tone([293.66, 369.99, 440.0], s) * (1 + 0.2 * np.sin(2 * np.pi * 0.1 * t)))
    return d


def _voice(path, total=TOTAL, amp=0.3, always=False):
    t = _t(total)
    gate = np.ones(len(t)) if always else ((t % 3.0) < 1.8).astype(float)   # speech 0-1.8 s, gap 1.8-3 s, repeating
    _wav(path, amp * np.sin(2 * np.pi * 220 * t) * gate)
    return path


def _noise(path, s, amp=0.1):
    _wav(path, amp * _rng.standard_normal(int(s * SR)))


def _mix(tmp_path, peak_at=7.0, total=TOTAL, cuts=(0.0, 2.5, 5.0, 6.0), amb=(), foley=(), amp=0.3, always=False,
         voice_total=None):
    stems = _stems(tmp_path / "stems")
    voice = _voice(tmp_path / "v.wav", voice_total or total, amp, always)
    out = tmp_path / "scene.wav"
    r = cue.scene_mix(voice, list(cuts), peak_at, {k: stems / f"{n}.wav" for k, n in
                      (("drone", "drone"), ("solo", "pluck"), ("phrase", "chord"))}, list(amb), list(foley), out, total)
    return r, out


def test_pick_prefers_tonic_and_low_pulse(tmp_path):
    d = _stems(tmp_path / "stems")
    pick = cue.pick_stems(d, "D")
    assert set(pick) == {"drone", "solo", "phrase"}
    assert pick["drone"] == "drone"
    assert len(set(pick.values())) == 3 and "kick" not in pick.values()
    assert pick["phrase"] == "chord" or pick["solo"] == "chord"
    p = cue.write_pick(d, "D", pick)
    assert p.parent == d and p.suffix == ".json"


def test_music_silent_at_peak(tmp_path):
    stems = _stems(tmp_path / "stems")
    dec = {r: cue.rms_norm(cue.read(stems / f"{n}.wav", af=cue.HIGHPASS), db)
           for r, n, db in (("drone", "drone", -22), ("solo", "pluck", -19), ("phrase", "chord", -20))}
    bus = cue.music_bus(dec, [0.0, 2.5, 5.0, 6.0], 7.0, TOTAL)
    win = bus[int(7.0 * SR):int(7.4 * SR)]
    assert rms_db(win) < -80
    assert rms_db(bus[int(6.0 * SR):int(6.9 * SR)]) > -40       # music holds right up to the peak
    assert rms_db(bus[int(7.6 * SR):int(9 * SR)]) > -40         # and returns after


def test_peak_silence_at_scene_end_is_clipped(tmp_path):
    stems = _stems(tmp_path / "stems")
    dec = {r: cue.rms_norm(cue.read(stems / f"{n}.wav", af=cue.HIGHPASS), -20)
           for r, n in (("drone", "drone"), ("solo", "pluck"), ("phrase", "chord"))}
    bus = cue.music_bus(dec, [0.0, 2.5, 5.0], 11.8, TOTAL)       # 11.8 + 0.4 > 12
    assert bus.shape == (int(TOTAL * SR), 2)
    assert rms_db(bus[int(11.8 * SR):]) < -80
    assert rms_db(bus[int(10.0 * SR):int(11.7 * SR)]) > -40
    r, out = _mix(tmp_path, peak_at=11.8)
    assert out.is_file() and r["lufs"] is not None


def test_peak_silence_is_recorded_for_the_qc_gate(tmp_path):
    r, _ = _mix(tmp_path)
    assert r["music_bus_peak_rms_db"] < -80          # spec 7: silence at the peak, measured on the music-only bus
    r, _ = _mix(tmp_path, peak_at=11.95)              # clipped to the scene end: still recorded, still silent
    assert r["music_bus_peak_rms_db"] < -80


def test_voice_over_music_in_range_16_to_18(tmp_path):
    r, _ = _mix(tmp_path)
    assert 16.0 <= r["voice_over_music_db"] <= 18.0, r


def test_margin_holds_for_quiet_and_loud_voices(tmp_path):
    for i, amp in enumerate((0.05, 0.15, 0.6)):
        d = tmp_path / str(i)
        d.mkdir()
        r, _ = _mix(d, amp=amp)
        assert 16.0 <= r["voice_over_music_db"] <= 18.0, (amp, r)
        assert abs(r["lufs"] + 16) <= 1.0 and r["true_peak"] <= -1.5


def test_true_peak_over_limit_is_refused(tmp_path, monkeypatch):
    import pytest
    from eav import mix
    real = mix.linear_gain_gated
    monkeypatch.setattr(mix, "linear_gain_gated", lambda pre, out, t: {**real(pre, out, t), "true_peak": -1.2})
    with pytest.raises(ValueError, match="true peak"):
        _mix(tmp_path)


def test_no_end_fade_voice_and_room_tone_survive_to_the_end(tmp_path):
    n1 = tmp_path / "amb.wav"
    _noise(n1, TOTAL)
    _, out = _mix(tmp_path, always=True, amb=[{"path": n1, "at": 0.0, "gain_db": -36, "fin": 0.0, "fout": 0.0}])
    y = samples(out)
    assert np.abs(y[-int(0.05 * SR):]).max() > 1e-3
    assert abs(rms_db(y[-SR:]) - rms_db(y[-3 * SR:-2 * SR])) < 1.5


def test_voice_length_must_match_plan(tmp_path):
    import pytest
    with pytest.raises(ValueError, match="voice"):
        _mix(tmp_path, voice_total=TOTAL + 0.5)
    with pytest.raises(ValueError, match="voice"):
        _mix(tmp_path / "x" if (tmp_path / "x").mkdir() is None else tmp_path, voice_total=TOTAL - 0.2)
    _mix(tmp_path / "ok" if (tmp_path / "ok").mkdir() is None else tmp_path, voice_total=TOTAL + 0.03)


def test_output_is_stereo_and_meets_loudness(tmp_path):
    n1, n2 = tmp_path / "amb.wav", tmp_path / "pot.wav"
    _noise(n1, 6.0)
    _noise(n2, 1.0)
    r, out = _mix(tmp_path, amb=[{"path": n1, "at": 0.0, "gain_db": -36, "fin": 1.0, "fout": 1.0}],
                  foley=[{"path": n2, "at": 7.9, "gain_db": -24, "fin": 0.0, "fout": 0.3, "start": 0.0, "dur": 0.8}])
    assert cue.read(out).shape[1] == 2
    assert abs(r["lufs"] + 16) <= 1.0 and r["true_peak"] <= -1.5
    y = samples(out)
    assert len(y) >= int((TOTAL - 0.05) * SR) and len(y) <= int((TOTAL + 0.05) * SR)


# ----------------------------------------------------------------------------- CLI
def _music_job(root, job_id, scene, roles):
    """An imported ACE-Step music job as the record sees it, its job.json items labelled by role."""
    import json, zipfile
    from eav.record import Record
    rec = Record.load(root)
    jd = root / "jobs" / job_id
    jd.mkdir(parents=True)
    with zipfile.ZipFile(jd / "inputs.zip", "w") as z:
        z.writestr("job.json", json.dumps({"items": [{"key": k, "role": r} for k, r in roles.items()],
                                           **({"scene": scene} if scene else {})}))
    for name in ("build-manifest.json", "music.ipynb"):
        (jd / name).write_text("{}")
    rec.add_artifact("colab_job", jd / "music.ipynb", {"job_id": job_id, "job_kind": "music", "forecast_units": 0.0,
                                                       "month": "2026-11", "inputs_zip": f"jobs/{job_id}/inputs.zip",
                                                       "manifest": f"jobs/{job_id}/build-manifest.json"})
    rec.event("cli", "job_target", {"job_id": job_id, "target": "film-01", "kind": "music",
                                    **({"scene": scene} if scene else {})})
    _stems(root / "music" / job_id)
    rec.event("import", "accepted", {"job_id": job_id})


ROLES = {"drone": "drone", "kick": "drone", "pluck": "solo", "chord": "phrase"}


def _cli_title(tmp_path):
    from tests.test_shotplan import _title
    root, run = _title(tmp_path)
    _music_job(root, "m1", "f01s014", ROLES)
    return root, run


def _approved(root, run):
    import json
    for extra in ([], ["--approve", "--by", "claude", "--reviewer", "rev"]):
        assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", *extra)[0] == 0
    sp = json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    (root / "film" / "film-01" / "voice").mkdir(exist_ok=True)
    _voice(root / "film" / "film-01" / "voice" / "f01s014.wav", sp["seconds"])
    return sp


def test_cue_cli_pick_then_mix_needs_approved_plan(tmp_path):
    import json
    root, run = _cli_title(tmp_path)
    code, out = run("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--stems", "m1", "--pick", "--tonic", "D")
    assert code == 0 and '"drone": "drone"' in out and (root / "music" / "m1" / "cue-pick.json").is_file()
    code, out = run("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--stems", "m1")
    assert code == 2 and "no shot plan" in out                       # R11: nothing is built before approval
    sp = _approved(root, run)
    code, out = run("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--stems", "m1")
    assert code == 0, out
    res = json.loads((root / "film" / "film-01" / "audio" / "f01s014.mix.json").read_text(encoding="utf-8"))
    assert res["peak_at"] == sp["peak"]["at"] and abs(res["lufs"] + 16) <= 1 and res["true_peak"] <= -1.5
    assert res["music_bus_peak_rms_db"] < -80 and "fx" in res
    assert res["stems_job"] == "m1" and res["voice"].endswith("f01s014.wav")


def test_cue_refuses_stems_that_are_not_the_scenes_own_imported_music_job(tmp_path):
    """I9/F13: a folder copied in by hand, another scene's job, an unbound job, or a job another scene's mix
    already used is refused: a scene never borrows another scene's cue."""
    import json
    root, run = _cli_title(tmp_path)
    _stems(root / "music" / "copied")
    base = ("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--pick", "--tonic", "D", "--stems")
    code, out = run(*base, "copied")
    assert code == 2 and "not an imported music job" in out
    _music_job(root, "m-other", "f01s013", ROLES)
    code, out = run(*base, "m-other")
    assert code == 2 and "scene f01s013" in out
    _music_job(root, "m-unbound", None, ROLES)
    code, out = run(*base, "m-unbound")
    assert code == 2 and "not bound to a scene" in out
    audio = root / "film" / "film-01" / "audio"
    audio.mkdir(parents=True)
    (audio / "f01s013.mix.json").write_text(json.dumps({"scene": "f01s013", "stems_job": "m1"}))
    code, out = run(*base, "m1")
    assert code == 2 and "never borrows" in out


def test_cue_pick_keeps_each_role_in_its_family(tmp_path):
    """I9/F7: the drone comes from the drone family (never the esraj), the phrase from the phrase family."""
    d = _stems(tmp_path / "stems")
    pick = cue.pick_stems(d, "D", {"drone": "drone", "kick": "drone", "pluck": "solo", "chord": "phrase"})
    assert pick == {"drone": "drone", "solo": "pluck", "phrase": "chord"}
    pick = cue.pick_stems(d, "D", {"drone": "solo", "kick": "drone", "pluck": "solo", "chord": "phrase"})
    assert pick["drone"] == "kick"          # the only drone, whatever its pulse: never a solo stem as the drone
    with pytest.raises(ValueError, match="no phrase stem"):
        cue.pick_stems(d, "D", {"drone": "drone", "kick": "drone", "pluck": "solo", "chord": "solo"})
    assert cue.stem_role("p3-drone-2") == "drone" and cue.stem_role("p3-esraj-4") is None
    assert cue.stem_role("p3-esraj-4", "solo") == "solo"


def test_cue_refuses_a_manual_stem_outside_its_family(tmp_path):
    root, run = _cli_title(tmp_path)
    _approved(root, run)
    code, out = run("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--stems", "m1",
                    "--drone", "pluck", "--solo", "drone", "--phrase", "chord")
    assert code == 2 and "pluck as the drone" in out


def test_cue_fx_needs_a_licence_record_for_every_sound(tmp_path):
    """I10: every ambience or foley file needs a CC0 or author-released public-domain record in the licences.json
    beside it; anything else fails closed. The record's basis is copied into mix.json."""
    import json
    root, run = _cli_title(tmp_path)
    _approved(root, run)
    sfx = tmp_path / "sfx"
    sfx.mkdir()
    _noise(sfx / "wheels.wav", 2.0, 0.01)
    fx = sfx / "fx.json"
    fx.write_text(json.dumps({"ambience": [{"path": "wheels.wav", "at": 0.5, "gain_db": -40, "fin": 0.2, "fout": 0.2}]}))
    args = ("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--stems", "m1", "--drone", "drone",
            "--solo", "pluck", "--phrase", "chord", "--fx", fx)
    code, out = run(*args)
    assert code == 2 and "without a licence" in out and "wheels.wav" in out
    (sfx / "licences.json").write_text(json.dumps({"wheels.wav": {"title": "wheels", "licence": "CC BY 4.0",
                                                                  "author": "x", "basis": {"rule": "cc0"}}}))
    code, out = run(*args)
    assert code == 2 and "CC BY 4.0" in out
    (sfx / "licences.json").write_text(json.dumps({"wheels.wav": {"title": "wheels", "licence": "CC0-1.0",
                                                                  "author": "Earnalism", "basis": {"rule": "cc0-synthesis"}}}))
    code, out = run(*args)
    assert code == 0, out
    res = json.loads((root / "film" / "film-01" / "audio" / "f01s014.mix.json").read_text(encoding="utf-8"))
    assert res["fx"]["ambience"][0]["licence"]["basis"] == "cc0-synthesis"
    rec = {"title": "File:Crows.ogg", "licence": "Public domain", "author": "x", "basis": {"rule": "author-release"}}
    assert cue.licence_ok(rec) == "author-release"
    assert cue.licence_ok({**rec, "basis": {"rule": "pd-us"}}) is None


class SfxQueryMatchTests(unittest.TestCase):
    def test_title_or_description_must_name_a_query_word(self):
        from eav import cue
        rec = {"title": "File:Broom sweeping.ogg"}
        self.assertTrue(cue.sfx_matches_query(rec, "broom sweeping floor"))
        self.assertTrue(cue.sfx_matches_query({"title": "File:Crows 2.ogg"}, "crow cawing"))      # plural stemmed
        self.assertFalse(cue.sfx_matches_query({"title": "File:Crowd noise.ogg"}, "crow cawing"))  # whole words
        self.assertFalse(cue.sfx_matches_query({"title": "File:Toothbrush.ogg"}, "broom sweeping"))
        self.assertTrue(cue.sfx_matches_query({"title": "File:Morning.ogg", "description": "a broom on tiles"},
                                              "broom"))
        self.assertFalse(cue.sfx_matches_query({}, "broom"))
        self.assertFalse(cue.sfx_matches_query(rec, "the and of"))      # no usable search word: never a match


# ----------------------------------------------------------------------------- score feedback (Task 2)
SHA_MIX, SHA_PLAN = "a" * 64, "b" * 64
ROLES2 = {"drone": "drone", "kick": "solo", "pluck": "solo", "chord": "phrase"}   # two solos: one can be replaced


def _mixdoc(**over):
    return {"scene": "f01s014", "stems_job": "m1", "stems": {"drone": "drone", "solo": "pluck", "phrase": "chord"},
            "bed_sha256": "c" * 64, "voice_sha256": "d" * 64, "keep": [], **over}


def _fb(**over):
    doc = {"schema": cue.FEEDBACK_SCHEMA, "scene": "f01s014", "candidate_sha256": SHA_MIX,
           "base_plan_sha256": SHA_PLAN, "reviewer": "owner", "method": "listening",
           "reviewed_at": "2026-11-29T10:00:00Z", "feedback": "keep the opening; the solo at 6 s is too bright",
           "keep": [{"start_ms": 2000, "end_ms": 5000, "note": "the opening drone"}],
           "notes": [{"start_ms": 6000, "end_ms": 9000, "target": "solo", "ask": "replace_stem", "text": "too bright"}]}
    doc.update(over)
    return doc


def _note(target, ask, start_ms=6000, end_ms=9000, text="x"):
    return {"start_ms": start_ms, "end_ms": end_ms, "target": target, "ask": ask, "text": text}


def _valid(doc, mixdoc=None, pending=()):
    return cue.validate_feedback(doc, mixdoc or _mixdoc(), SHA_MIX, SHA_PLAN, TOTAL, pending=pending)


def test_feedback_schema_reuses_audiobook_score_fields():
    v = _valid(_fb())
    assert {"schema", "candidate_sha256", "base_plan_sha256", "feedback", "keep", "notes"} <= set(v)
    assert {"start_ms", "end_ms"} <= set(v["keep"][0])
    assert {"start_ms", "end_ms", "target", "ask", "text"} <= set(v["notes"][0])
    assert v["reviewed_stems"] == _mixdoc()["stems"] and v["reviewed_bed_sha256"] == "c" * 64
    doc = _fb()
    del doc["feedback"]
    with pytest.raises(ValueError, match="feedback"):
        _valid(doc)
    with pytest.raises(ValueError, match="schema"):
        _valid(_fb(schema="earnalism.audiobook_score.edit.v1"))


def test_feedback_bound_to_current_mix():
    with pytest.raises(ValueError, match="not the current mix"):
        _valid(_fb(candidate_sha256="e" * 64))
    with pytest.raises(ValueError, match="mix.json"):
        _valid(_fb(base_plan_sha256="e" * 64))


def test_narration_target_refused():
    for target in ("voice", "narration"):
        with pytest.raises(ValueError, match="never changes narration"):
            _valid(_fb(notes=[_note(target, "quieter")]))


def test_keep_overlapping_note_refused():
    with pytest.raises(ValueError, match="overlap"):
        _valid(_fb(notes=[_note("solo", "quieter", 4000, 6000)]))
    with pytest.raises(ValueError, match="overlap"):
        _valid(_fb(keep=[{"start_ms": 0, "end_ms": 3000}, {"start_ms": 2500, "end_ms": 4000}], notes=[]))
    earlier = _mixdoc(keep=[{"start_ms": 6500, "end_ms": 7000, "bed_sha256": "f" * 64}])   # a KEEP carried by the mix
    with pytest.raises(ValueError, match="overlap"):
        _valid(_fb(keep=[]), earlier)
    # fix I2: a KEEP's 50 ms joins lie outside it, so a note must stay 50 ms clear of it (else old audio leaks in)
    for start in (6000, 6049):
        with pytest.raises(ValueError, match="overlap"):
            _valid(_fb(keep=[{"start_ms": 2000, "end_ms": 6000}], notes=[_note("music", "no_music", start, 7000)]))
    with pytest.raises(ValueError, match="overlap"):
        _valid(_fb(keep=[], notes=[_note("music", "no_music", 7020, 8000)]), earlier)
    _valid(_fb(keep=[{"start_ms": 2000, "end_ms": 6000}], notes=[_note("music", "no_music", 6050, 7000)]))
    _valid(_fb(keep=[{"start_ms": 6000, "end_ms": 8000}], notes=[]), earlier)   # a KEEP over a KEEP: both stay exact


def test_keep_and_note_of_two_records_on_one_mix_refused():
    """Fix I3: a second record on the same mix may not put a note on the first record's KEEP, or the reverse."""
    first = _valid(_fb(keep=[{"start_ms": 2000, "end_ms": 5000}], notes=[]))
    pending = [("f01s014-aaaaaaaaaaaa.json", first)]
    with pytest.raises(ValueError, match="f01s014-aaaaaaaaaaaa.json"):
        _valid(_fb(keep=[], notes=[_note("music", "no_music", 3000, 4000)]), pending=pending)
    noted = _valid(_fb(keep=[], notes=[_note("music", "no_music", 3000, 4000)]))
    with pytest.raises(ValueError, match="f01s014-aaaaaaaaaaaa.json.*overlap|overlap.*f01s014-aaaaaaaaaaaa.json"):
        _valid(_fb(keep=[{"start_ms": 2000, "end_ms": 5000}], notes=[]), pending=[("f01s014-aaaaaaaaaaaa.json", noted)])
    _valid(_fb(keep=[], notes=[_note("music", "no_music", 6000, 7000)]), pending=pending)


def test_load_feedback_and_optional_media_sha(tmp_path):
    import json
    p = tmp_path / "f01s014-aaaaaaaaaaaa.json"
    p.write_text(json.dumps(_valid(_fb(reviewed_media_sha256="9" * 64))), encoding="utf-8")
    assert cue.load_feedback(p)["reviewed_media_sha256"] == "9" * 64
    p.write_text(json.dumps({"schema": "other"}), encoding="utf-8")
    with pytest.raises(ValueError, match="schema"):
        cue.load_feedback(p)
    with pytest.raises(ValueError, match="reviewed_media_sha256"):
        _valid(_fb(reviewed_media_sha256="not a sha"))


def test_span_outside_scene_refused():
    with pytest.raises(ValueError, match="outside the scene"):
        _valid(_fb(notes=[_note("music", "quieter", 11000, 12001)]))
    with pytest.raises(ValueError, match="outside the scene"):
        _valid(_fb(keep=[{"start_ms": -1, "end_ms": 100}]))
    with pytest.raises(ValueError, match="start"):
        _valid(_fb(notes=[_note("music", "quieter", 7000, 7000)]))
    with pytest.raises(ValueError, match="whole ms"):
        _valid(_fb(notes=[_note("music", "quieter", 6000.5, 7000)]))


def test_replace_stem_note_excludes_key_from_next_pick(tmp_path):
    d = _stems(tmp_path / "stems")
    pick = cue.pick_stems(d, "D", ROLES2)
    fb = _valid(_fb(keep=[], notes=[_note("solo", "replace_stem")]), _mixdoc(stems=pick))
    steer = cue.steer_from([fb], [])
    assert steer.exclude == [pick["solo"]] and fb["reviewed_stems_job"] == "m1"
    assert cue.steer_from([fb], [], stems_job="m1").exclude == [pick["solo"]]
    assert cue.steer_from([fb], [], stems_job="m1-r1").exclude == []    # fix I4: a fix job may reuse the key
    again = cue.pick_stems(d, "D", ROLES2, exclude=steer.exclude)
    assert again["solo"] != pick["solo"] and ROLES2[again["solo"]] == "solo"
    assert again["drone"] == pick["drone"] and again["phrase"] == pick["phrase"]
    with pytest.raises(ValueError, match="fix music job"):
        cue.pick_stems(d, "D", ROLES2, exclude=["kick", "pluck"])
    with pytest.raises(ValueError, match="stem role"):
        _valid(_fb(keep=[], notes=[_note("music", "replace_stem")]))


def test_quieter_note_lowers_stem_2db_bounded_6(tmp_path):
    one = _valid(_fb(keep=[], notes=[_note("solo", "quieter")]))
    assert cue.steer_from([one], []).stem_gain_db == {"solo": -2.0}
    four = _valid(_fb(keep=[], notes=[_note("solo", "quieter", 1000 * i, 1000 * i + 500) for i in range(4)]))
    assert cue.steer_from([four], []).stem_gain_db == {"solo": -6.0}
    up = _valid(_fb(keep=[], notes=[_note("drone", "louder")]))
    assert cue.steer_from([one, up], []).stem_gain_db == {"solo": -2.0, "drone": 2.0}
    stems = _stems(tmp_path / "stems")                                # the offsets are applied in the music bus
    dec = {r: cue.rms_norm(cue.read(stems / f"{n}.wav", af=cue.HIGHPASS), -20)
           for r, n in (("drone", "drone"), ("solo", "pluck"), ("phrase", "chord"))}
    bus = cue.music_bus(dec, [0.0, 2.5, 5.0, 6.0], 7.0, TOTAL)
    low = cue.music_bus(dec, [0.0, 2.5, 5.0, 6.0], 7.0, TOTAL, gain_db={"drone": -6.0, "solo": -6.0, "phrase": -6.0})
    assert np.allclose(low, bus * cue.db(-6.0), atol=1e-6)


def test_music_quieter_moves_margin_within_16_18():
    three = _valid(_fb(keep=[], notes=[_note("music", "quieter", 1000 * i, 1000 * i + 500) for i in range(3)]))
    assert cue.steer_from([three], []).margin_db == 18.0
    one_up = _valid(_fb(keep=[], notes=[_note("music", "louder")]))
    assert cue.steer_from([one_up], []).margin_db == 16.0
    assert cue.steer_from([one_up, one_up], []).margin_db == 16.0
    assert cue.steer_from([], []).margin_db == cue.MARGIN_DB


def test_no_music_note_zeroes_span_with_fades(tmp_path):
    fb = _valid(_fb(keep=[], notes=[_note("music", "no_music", 3000, 5000)]))
    steer = cue.steer_from([fb], [])
    assert steer.silences == [(3.0, 5.0)]
    r, out = _mix_steered(tmp_path, steer)
    bed = cue.read(r["bed"])
    span = bed[int(3.0 * SR):int(5.0 * SR)]
    assert 20 * np.log10(float(np.sqrt(np.mean(span ** 2))) + 1e-10) == -200.0      # exact zeros
    assert rms_db(bed[int(2.4 * SR) - 4800:int(2.6 * SR)]) > -60                     # 400 ms outside: music
    assert rms_db(bed[int(5.4 * SR):int(5.6 * SR)]) > -60
    assert 16.0 <= r["voice_over_music_db"] <= 18.0


def test_no_music_next_to_a_keep_is_exact_zeros(tmp_path):
    """Fix I2: a no_music span 50 ms clear of a KEEP (the closest validation allows) stays exact zeros after the
    splice: the KEEP's join ends where the silence starts."""
    r1, _ = _mix_steered(tmp_path, None)
    keep = {"start_ms": 2000, "end_ms": 5000, "bed_sha256": r1["bed_sha256"], "voice_sha256": r1["voice_sha256"]}
    r2, _ = _mix_steered(tmp_path, cue.Steer(keep=[keep], silences=[(5.05, 6.5)], stem_gain_db={"solo": -2.0}))
    bed1, bed2 = cue.read(r1["bed"]), cue.read(r2["bed"])
    assert np.array_equal(bed2[int(2.0 * SR):int(5.0 * SR)], bed1[int(2.0 * SR):int(5.0 * SR)])
    assert not bed2[int(5.05 * SR):int(6.5 * SR)].any()                             # exact zeros


def _mix_steered(tmp_path, steer, total=TOTAL, out_name="f01s014.mix.wav", amb=()):
    stems = _stems(tmp_path / "stems") if not (tmp_path / "stems").is_dir() else tmp_path / "stems"
    voice = tmp_path / "v.wav"
    if not voice.is_file():
        _voice(voice, total)
    out = tmp_path / "audio" / out_name
    r = cue.scene_mix(voice, [0.0, 2.5, 5.0, 6.0], 7.0, {k: stems / f"{n}.wav" for k, n in
                      (("drone", "drone"), ("solo", "pluck"), ("phrase", "chord"))}, list(amb), [], out, total, steer)
    return r, out


def test_default_steer_reproduces_todays_mix(tmp_path):
    r0, out0 = _mix(tmp_path)
    r1, out1 = _mix_steered(tmp_path, None)
    assert samples(out0).tobytes() == samples(out1).tobytes()
    assert {k: r0[k] for k in r0 if k != "bed"} == {k: r1[k] for k in r0 if k != "bed"}
    assert r1["bed"].endswith(".wav") and len(r1["bed_sha256"]) == 64 and r1["bed_sha256"][:12] in r1["bed"]
    from eav.record import sha256_file
    assert r1["voice_sha256"] == sha256_file(tmp_path / "v.wav") and sha256_file(r1["bed"]) == r1["bed_sha256"]


def test_splice_keep_copies_span_exactly_with_outside_crossfades():
    new = np.ones((20000, 2))
    kept = np.full((20000, 2), 3.0)
    y = cue.splice_keep(new, [(8000, 12000, kept)], 2400)
    assert np.array_equal(y[8000:12000], kept[8000:12000])
    assert np.array_equal(y[:5600], new[:5600]) and np.array_equal(y[14400:], new[14400:])
    assert 1.0 < y[6800, 0] < 3.0 and 1.0 < y[13200, 0] < 3.0          # the joins sit outside the span
    assert np.all(np.diff(y[5600:8000, 0]) >= 0) and np.all(np.diff(y[12000:14400, 0]) <= 0)


def test_gates_still_enforced_after_splice(tmp_path):
    r1, _ = _mix_steered(tmp_path, cue.Steer(margin_db=16.2))
    assert abs(r1["voice_over_music_db"] - 16.2) <= 0.2
    keep = {"start_ms": 1000, "end_ms": 11000, "bed_sha256": r1["bed_sha256"], "voice_sha256": r1["voice_sha256"]}
    r2, _ = _mix_steered(tmp_path, cue.Steer(margin_db=18.0, keep=[keep]))
    assert 16.0 <= r2["voice_over_music_db"] <= 18.0, r2
    loud = cue.read(r1["bed"]) * cue.db(6.0)                          # a kept bed 6 dB too loud: the gate refuses
    sha = cue.write_bed(loud, tmp_path / "audio" / "scratch.wav")
    hot = tmp_path / "audio" / f"f01s014.bed.{sha[:12]}.wav"
    (tmp_path / "audio" / "scratch.wav").rename(hot)
    before = (tmp_path / "audio" / "f01s014.mix.wav").read_bytes()
    with pytest.raises(ValueError, match="voice over music"):
        _mix_steered(tmp_path, cue.Steer(margin_db=18.0, keep=[{**keep, "bed_sha256": sha}]))
    assert (tmp_path / "audio" / "f01s014.mix.wav").read_bytes() == before     # a refused mix is never written


# ----------------------------------------------------------------------------- feedback through the CLI
def _fb_title(tmp_path):
    """A title with an approved plan, a two-solo music job, a pick and mix 1 of f01s014."""
    from tests.test_shotplan import _title
    root, run = _title(tmp_path)
    _music_job(root, "m1", "f01s014", ROLES2)
    _approved(root, run)
    base = ("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--stems", "m1")
    assert run(*base, "--pick", "--tonic", "D")[0] == 0
    code, out = run(*base)
    assert code == 0, out
    return root, run, root / "film" / "film-01" / "audio"


def _cli_fb(audio, name="fb.json", **over):
    import json
    from eav.record import sha256_file
    doc = _fb(candidate_sha256=sha256_file(audio / "f01s014.mix.wav"),
              base_plan_sha256=sha256_file(audio / "f01s014.mix.json"), **over)
    p = audio.parent.parent.parent.parent / name
    p.write_text(json.dumps(doc), encoding="utf-8")
    return p


def _mixjson(audio):
    import json
    return json.loads((audio / "f01s014.mix.json").read_text(encoding="utf-8"))


def test_keep_span_bed_is_sample_identical_after_remix(tmp_path):
    from eav.record import sha256_file
    root, run, audio = _fb_title(tmp_path)
    m1, mix1 = _mixjson(audio), sha256_file(audio / "f01s014.mix.wav")
    bed1 = cue.read(audio / m1["bed"])
    fb = _cli_fb(audio, keep=[{"start_ms": 2000, "end_ms": 5000, "note": "the opening"}],
                 notes=[_note("solo", "replace_stem", 6000, 9000)])
    base = ("cue", "--root", root, "--film", 1, "--scene", "f01s014")
    code, out = run(*base, "--feedback", fb)
    assert code == 0, out
    code, out = run(*base, "--stems", "m1")
    assert code == 2 and "replaced" in out and m1["stems"]["solo"] in out     # the saved pick names the old solo
    assert run(*base, "--stems", "m1", "--pick", "--tonic", "D")[0] == 0
    code, out = run(*base, "--stems", "m1")
    assert code == 0, out
    m2 = _mixjson(audio)
    assert m2["stems"]["solo"] != m1["stems"]["solo"]
    bed2 = cue.read(audio / m2["bed"])
    assert np.array_equal(bed2[96000:240000], bed1[96000:240000])
    assert not np.array_equal(bed2[300000:600000], bed1[300000:600000])
    assert m2["keep"][0]["bed_sha256"] == m1["bed_sha256"] == sha256_file(audio / m1["bed"])
    assert (m2["keep"][0]["start_ms"], m2["keep"][0]["end_ms"]) == (2000, 5000)
    assert m2["lineage"] == [mix1] and m2["steer"]["exclude"] == [m1["stems"]["solo"]]
    assert m2["feedback"] == [sha256_file(p) for p in (audio / "feedback").glob("*.json")]
    assert m2["listening"] == "unassessed"


def test_keep_carries_through_a_second_remix(tmp_path):
    from eav.record import sha256_file
    root, run, audio = _fb_title(tmp_path)
    m1 = _mixjson(audio)
    bed1 = cue.read(audio / m1["bed"])
    base = ("cue", "--root", root, "--film", 1, "--scene", "f01s014")
    assert run(*base, "--feedback", _cli_fb(audio, notes=[_note("music", "quieter", 6000, 9000)]))[0] == 0
    code, out = run(*base, "--stems", "m1")
    assert code == 0, out
    mix2 = sha256_file(audio / "f01s014.mix.wav")
    code, out = run(*base, "--stems", "m1")
    assert code == 0, out
    m3 = _mixjson(audio)
    bed3 = cue.read(audio / m3["bed"])
    assert np.array_equal(bed3[96000:240000], bed1[96000:240000])
    assert m3["keep"] == [{"start_ms": 2000, "end_ms": 5000, "bed_sha256": m1["bed_sha256"],
                           "voice_sha256": m1["voice_sha256"]}]
    assert m3["lineage"][-1] == mix2 and len(m3["lineage"]) == 2 and m3["steer"]["margin_db"] == 18.0


def test_void_keeps_after_narration_change_is_owner_gated(tmp_path):
    """Fix I1: after new narration, `cue --void-keeps --by <name> --reason <text>` voids the KEEPs of the old
    narration (recorded as voided_keep and cue/keeps_voided); they are never applied again and the feedback record
    stays. Without the flag the refusal stands, and with nothing to void the flag is refused."""
    import json
    from eav.record import Record, sha256_file
    root, run, audio = _fb_title(tmp_path)
    base = ("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--stems", "m1")
    code, out = run(*base, "--void-keeps", "--by", "owner", "--reason", "nothing yet")
    assert code == 2 and "nothing to void" in out
    fbp = _cli_fb(audio, notes=[_note("solo", "quieter", 6000, 9000)])
    assert run("cue", "--root", root, "--film", 1, "--scene", "f01s014", "--feedback", fbp)[0] == 0
    record = next((audio / "feedback").glob("*.json"))
    kept_bytes = record.read_bytes()
    m1 = _mixjson(audio)
    voice = root / "film" / "film-01" / "voice" / "f01s014.wav"
    _voice(voice, cue.read(voice).shape[0] / SR, amp=0.31)
    new_voice = sha256_file(voice)
    code, out = run(*base)
    assert code == 2 and "narration changed" in out and "--void-keeps" in out
    code, out = run(*base, "--void-keeps")
    assert code == 2 and "--by" in out
    code, out = run(*base, "--void-keeps", "--by", "owner", "--reason", "new take of passage 3")
    assert code == 0, out
    m2 = _mixjson(audio)
    assert m2["keep"] == [] and m2["voice_sha256"] == new_voice and m2["steer"]["stem_gain_db"] == {"solo": -2.0}
    assert m2["voided_keep"] == [{"start_ms": 2000, "end_ms": 5000, "bed_sha256": m1["bed_sha256"],
                                  "voice_sha256": m1["voice_sha256"], "voided_for_voice_sha256": new_voice,
                                  "by": "owner", "reason": "new take of passage 3", "at": m2["voided_keep"][0]["at"]}]
    ev = [e for e in Record.load(root).data["events"] if (e["stage"], e["result"]) == ("cue", "keeps_voided")]
    assert len(ev) == 1 and ev[0]["detail"]["by"] == "owner" and ev[0]["detail"]["voice_sha256"] == new_voice
    code, out = run(*base)                                            # voided once: never applied again
    assert code == 0, out
    assert _mixjson(audio)["keep"] == [] and len(_mixjson(audio)["voided_keep"]) == 1
    assert record.read_bytes() == kept_bytes                          # the owner's record is never rewritten


def test_keep_refused_when_voice_changed(tmp_path):
    from eav.record import sha256_file
    root, run, audio = _fb_title(tmp_path)
    base = ("cue", "--root", root, "--film", 1, "--scene", "f01s014")
    assert run(*base, "--feedback", _cli_fb(audio, notes=[]))[0] == 0
    voice = root / "film" / "film-01" / "voice" / "f01s014.wav"
    _voice(voice, cue.read(voice).shape[0] / SR, amp=0.31)            # a new take: same length, other bytes
    before = {p.name: sha256_file(p) for p in audio.iterdir() if p.is_file()}
    code, out = run(*base, "--stems", "m1")
    assert code == 2 and "narration changed" in out
    assert {p.name: sha256_file(p) for p in audio.iterdir() if p.is_file()} == before   # no mix, no bed written


def test_cue_never_writes_voice(tmp_path):
    from eav.record import sha256_file
    root, run, audio = _fb_title(tmp_path)
    voice = root / "film" / "film-01" / "voice" / "f01s014.wav"
    want, stat = sha256_file(voice), voice.stat().st_mtime_ns
    base = ("cue", "--root", root, "--film", 1, "--scene", "f01s014")
    assert run(*base, "--feedback", _cli_fb(audio, notes=[_note("solo", "quieter", 6000, 9000)]))[0] == 0
    code, out = run(*base, "--stems", "m1")
    assert code == 0, out
    assert sha256_file(voice) == want and voice.stat().st_mtime_ns == stat
    assert _mixjson(audio)["voice_sha256"] == want and _mixjson(audio)["steer"]["stem_gain_db"] == {"solo": -2.0}


def test_peaky_narration_masters_by_one_gain_after_a_peak_limit(tmp_path):
    """Thakurda 7 Dec 2026: narration at -18 LUFS with true peaks near -0.5 dBTP cannot reach -16 LUFS by one linear gain, so
    eight scenes were refused ("not a single linear gain"). A brief peak limiter first takes the overshoot off; the scene
    then masters, keeps the 16-18 dB margin and stays under the true-peak ceiling."""
    stems = _stems(tmp_path / "stems")
    t = _t(TOTAL)
    gate = ((t % 3.0) < 1.8).astype(float)
    v = 0.12 * np.sin(2 * np.pi * 220 * t) * gate
    for b in (0.4, 3.4, 6.4, 9.4):                         # four short, near full-scale consonant peaks
        i = int(b * SR)
        v[i:i + 24] = 0.93 * np.sin(np.linspace(0, np.pi, 24))
    voice = tmp_path / "peaky.wav"
    _wav(voice, v)
    out = tmp_path / "scene.wav"
    r = cue.scene_mix(voice, [0.0, 2.5, 5.0, 6.0], 7.0, {"drone": stems / "drone.wav", "solo": stems / "pluck.wav",
                      "phrase": stems / "chord.wav"}, [], [], out, TOTAL)
    assert r["peak_limited_db"] > 0.0, r
    assert 16.0 <= r["voice_over_music_db"] <= 18.0, r
    assert abs(r["lufs"] + 16) <= 1.0 and r["true_peak"] <= cue.TRUE_PEAK_MAX, r


def test_limiter_does_nothing_when_one_gain_already_fits(tmp_path):
    p = tmp_path / "pre.wav"
    _wav(p, 0.1 * np.sin(2 * np.pi * 220 * _t(6.0)))
    before = p.read_bytes()
    assert cue._limit_peaks_for_one_gain(p, -16.0) == 0.0
    assert p.read_bytes() == before


def test_wide_range_scene_masters_by_one_gain(tmp_path):
    """Bharat Ch1 12 Dec 2026: six scenes whose narration runs from a hush to full voice (loudness range over 11 LU) were
    refused ("not a single linear gain", residual 0.025-0.040) with the peaks already limited: ffmpeg 6.1's loudnorm
    leaves linear mode whenever the measured LRA is over its LRA target, whatever the peaks. The scene master is now one
    measured gain, so a wide-range scene masters and keeps its margin."""
    stems = _stems(tmp_path / "stems")
    t = _t(TOTAL)
    gate = ((t % 3.0) < 1.8).astype(float)
    level = np.where(t < TOTAL / 2, 0.012, 0.2)            # a hushed first half, full voice after
    v = level * np.sin(2 * np.pi * 220 * t) * gate
    voice = tmp_path / "wide.wav"
    _wav(voice, v)
    out = tmp_path / "scene.wav"
    r = cue.scene_mix(voice, [0.0, 2.5, 5.0, 6.0], 7.0, {"drone": stems / "drone.wav", "solo": stems / "pluck.wav",
                      "phrase": stems / "chord.wav"}, [], [], out, TOTAL)
    assert 16.0 <= r["voice_over_music_db"] <= 18.0, r
    assert abs(r["lufs"] + 16) <= 1.0 and r["true_peak"] <= cue.TRUE_PEAK_MAX, r
