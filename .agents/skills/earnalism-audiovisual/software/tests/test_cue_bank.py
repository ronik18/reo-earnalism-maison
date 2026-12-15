"""cue of a shared mood-bank music job (eav/bankcue.py): allowed only deliberately, never for a wrong-key, weak or
repeated stem. The scene-bound path keeps working."""
import json
import math
import wave
import zipfile

import numpy as np
import pytest

from eav import bankcue, cue
from eav.record import Record
from tests.test_cue import _approved, _cli_title, _t, _tone, _voice

SR = 16000
SCENE = "f01s014"
ORDER = ["f01s012", "f01s013", SCENE, "f01s015"]
D_DORIAN = {"tonic": "D", "mode": "dorian"}
D = [146.83, 293.66]          # D3, D4: the tonic is in the chroma top two
G = [196.0, 392.0]            # G3, G4: it is not (a stem that claims D and plays G)


def _wav16(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def _stem(path, freqs, seconds, pulse=False):
    t = np.arange(int(seconds * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * t) for f in freqs) / len(freqs) * 0.3 * (1 + 0.1 * np.sin(2 * np.pi * 0.2 * t))
    if pulse:                                   # a 2 Hz thump: the rhythm a drone prompt forbids
        x = x + 0.5 * np.sin(2 * np.pi * 500 * t) * (np.mod(t, 0.5) < 0.05)
    _wav16(path, x)


def _bank_job(root, job_id="bank1", seconds=70.0, weak=(), pulsed=(), loop_point=None, bound=None, flat=False):
    """An imported mood-bank music job: moods calm and grave (key of D dorian / D aeolian in each prompt), the three
    roles each. `weak` names stems that claim D in their prompt but play G; `pulsed` stems that carry a 2 Hz thump."""
    rec = Record.load(root)
    jd = root / "jobs" / job_id
    jd.mkdir(parents=True)
    items = []
    for mood, mode in (("calm", "dorian"), ("grave", "aeolian")):
        for n, role in enumerate(cue.ROLES):
            key = f"{mood}-{role}-{100 + n}" if not flat else role
            items.append({"key": key, "role": role, "seed": 100 + n, "duration_s": seconds,
                          "prompt": f"original instrumental {role}, key of D {mode}, no drums",
                          **({"loop_point_s": loop_point} if loop_point else {})})
    with zipfile.ZipFile(jd / "inputs.zip", "w") as z:
        z.writestr("job.json", json.dumps({"items": items, **({"scene": bound} if bound else {})}))
    for name in ("build-manifest.json", "music.ipynb"):
        (jd / name).write_text("{}")
    rec.add_artifact("colab_job", jd / "music.ipynb", {"job_id": job_id, "job_kind": "music", "forecast_units": 0.0,
                                                       "month": "2026-11", "inputs_zip": f"jobs/{job_id}/inputs.zip",
                                                       "manifest": f"jobs/{job_id}/build-manifest.json"})
    rec.event("cli", "job_target", {"job_id": job_id, "target": "film-01", "kind": "music"})
    d = root / "music" / job_id
    d.mkdir(parents=True)
    for it in items:
        _stem(d / f"{it['key']}.wav", G if it["key"] in weak else D, seconds, pulse=it["key"] in pulsed)
    rec.event("import", "accepted", {"job_id": job_id})
    return items


def _title(tmp_path, scene_palette=None, **job):
    """The scene-14 title with a four-scene film plan, a score arc and an imported bank job."""
    root, run = _cli_title(tmp_path)
    plan = json.loads((root / "plan.json").read_text(encoding="utf-8"))
    scene = plan["plan"]["films"][0]["scenes"][0]
    plan["plan"]["films"][0]["scenes"] = [{**scene, "scene_id": sid} for sid in ORDER]
    (root / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    arc = {"scenes": {sid: {"mood": "calm", "palette": {**D_DORIAN, "tempo_bpm": 54}} for sid in ORDER}}
    if scene_palette:
        arc["scenes"][SCENE]["palette"] = scene_palette
    (root / "make" / "inputs").mkdir(parents=True)
    (root / "make" / "inputs" / "score-arc.json").write_text(json.dumps(arc), encoding="utf-8")
    _bank_job(root, **job)
    return root, run


def _bank_args(root, **over):
    a = {"drone": "calm-drone-100", "solo": "calm-solo-101", "phrase": "calm-phrase-102", "bank": "calm",
         "window": (0, 70)}
    a.update(over)
    out = ["cue", "--root", root, "--film", 1, "--scene", SCENE, "--stems", "bank1", "--bank", a["bank"],
           "--drone", a["drone"], "--solo", a["solo"], "--phrase", a["phrase"]]
    if a["window"]:
        out += ["--window", *a["window"]]
    return out + (["--bed"] if a.get("bed") else [])


def _ready(tmp_path, **kw):
    root, run = _title(tmp_path, **kw)
    sp = _approved(root, run)
    assert max(bankcue.stem_reach([s["start"] for s in sp["shots"]], sp["peak"]["at"], sp["seconds"], cue.CARRY_S).values()) < 70
    return root, run, sp


def _mix_doc(root, scene, stems):
    audio = root / "film" / "film-01" / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    (audio / f"{scene}.mix.json").write_text(json.dumps({"scene": scene, "stems_job": "bank1", "stems": stems}))


def _mixjson(root):
    return json.loads((root / "film" / "film-01" / "audio" / f"{SCENE}.mix.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- the scene-bound path is unchanged
def test_bound_job_still_cues(tmp_path):
    root, run = _cli_title(tmp_path)
    _approved(root, run)
    assert run("cue", "--root", root, "--film", 1, "--scene", SCENE, "--stems", "m1", "--pick", "--tonic", "D")[0] == 0
    code, out = run("cue", "--root", root, "--film", 1, "--scene", SCENE, "--stems", "m1")
    assert code == 0, out
    assert "bank" not in _mixjson(root) and "Allowed bank cue" not in out


def test_unbound_job_that_is_not_a_bank_is_still_refused(tmp_path):
    root, run = _title(tmp_path, flat=True)       # keys drone/solo/phrase: no mood, so not a bank
    code, out = run(*_bank_args(root, drone="drone", solo="solo", phrase="phrase"))
    assert code == 2 and "not bound to a scene" in out


# --------------------------------------------------------------------------- the accepted case
def test_bank_job_cues_with_explicit_stems_and_window(tmp_path):
    root, run, sp = _ready(tmp_path)
    _mix_doc(root, "f01s012", {"drone": "calm-drone-100", "solo": "calm-solo-101", "phrase": "calm-phrase-102"})
    code, out = run(*_bank_args(root, window=(2, 62)))             # f01s012 is not adjacent to f01s014: reuse is fine
    assert code == 0, out
    assert "Allowed bank cue" in out and "calm bank of bank1" in out and "D dorian" in out
    doc = _mixjson(root)
    b = doc["bank"]
    assert doc["stems_job"] == "bank1" and doc["stems"]["drone"] == "calm-drone-100"
    assert b["mood"] == "calm" and b["window_s"] == [2.0, 62.0] and b["tonal_claim"] is True and b["looped"] is False
    assert b["scene_key"]["source"] == "palette" and b["objective"]["drone"]["window"]["tonic_in_top2"]
    assert abs(doc["lufs"] + 16) <= 1 and doc["true_peak"] <= -1.5


def test_bank_cue_is_deliberate_not_a_pick(tmp_path):
    root, run, _ = _ready(tmp_path)
    code, out = run("cue", "--root", root, "--film", 1, "--scene", SCENE, "--stems", "bank1", "--pick", "--tonic", "D")
    assert code == 2 and "shared mood bank" in out and "--window" in out
    base = _bank_args(root)
    for drop in ("--window", "--bank", "--phrase"):
        i = base.index(drop)
        cut = base[:i] + base[i + (3 if drop == "--window" else 2):]
        code, out = run(*cut)
        assert code == 2 and "shared mood bank" in out, drop
    assert not (root / "film" / "film-01" / "audio" / f"{SCENE}.mix.wav").exists()


# --------------------------------------------------------------------------- the refusals
def test_bank_refused_when_key_is_incompatible(tmp_path):
    root, run, _ = _ready(tmp_path, scene_palette={"tonic": "A", "mode": "phrygian", "tempo_bpm": 56})
    code, out = run(*_bank_args(root))
    assert code == 2 and "wrong-key score is refused" in out and "A phrygian" in out
    code, out = run(*_bank_args(root, bank="grave", drone="grave-drone-100", solo="grave-solo-101",
                                phrase="grave-phrase-102", bed=True))   # a bed waives the tonal check, never the key
    assert code == 2 and "wrong-key" in out


def test_bank_refused_for_the_wrong_mode_of_the_same_tonic(tmp_path):
    root, run, _ = _ready(tmp_path)             # the scene is D dorian; the grave bank is D aeolian
    code, out = run(*_bank_args(root, bank="grave", drone="grave-drone-100", solo="grave-solo-101",
                                phrase="grave-phrase-102"))
    assert code == 2 and "D aeolian" in out and "D dorian" in out


def test_bank_refused_for_a_scene_with_a_tune_slot_unless_bed(tmp_path):
    root, run, _ = _ready(tmp_path)
    arc = json.loads((root / "make" / "inputs" / "score-arc.json").read_text(encoding="utf-8"))
    arc["scenes"][SCENE]["tune"] = {"id": "t1", **D_DORIAN}
    (root / "make" / "inputs" / "score-arc.json").write_text(json.dumps(arc), encoding="utf-8")
    code, out = run(*_bank_args(root))
    assert code == 2 and "tune slot" in out
    assert run(*_bank_args(root, bed=True))[0] == 0


def test_bank_refused_when_the_scene_declares_no_key(tmp_path):
    root, run, _ = _ready(tmp_path)
    (root / "make" / "inputs" / "score-arc.json").write_text(json.dumps({"scenes": {}}), encoding="utf-8")
    code, out = run(*_bank_args(root))
    assert code == 2 and "no declared key" in out


def test_bank_refused_when_a_stem_failed_its_objective_check(tmp_path):
    root, run = _title(tmp_path, weak=("calm-solo-101",))
    _approved(root, run)
    code, out = run(*_bank_args(root))
    assert code == 2 and "calm-solo-101" in out and "chroma top two" in out
    assert not (root / "film" / "film-01" / "audio" / f"{SCENE}.mix.wav").exists()
    code, out = run(*_bank_args(root, bed=True))   # marked a bed with no tonal claim: the weak tonic is not a claim
    assert code == 0, out
    b = _mixjson(root)["bank"]
    assert b["bed"] is True and b["tonal_claim"] is False and "bed with no tonal claim" in out


def test_bank_refused_for_a_pulsed_drone_even_as_a_bed(tmp_path):
    root, run = _title(tmp_path, pulsed=("calm-drone-100",))
    _approved(root, run)
    for bed in (False, True):
        code, out = run(*_bank_args(root, bed=bed))
        assert code == 2 and "calm-drone-100" in out and "rhythmic pulse" in out


def test_bank_refused_when_reused_in_an_adjacent_scene(tmp_path):
    root, run, _ = _ready(tmp_path)
    for neighbour in ("f01s013", "f01s015"):
        _mix_doc(root, neighbour, {"drone": "calm-drone-100", "solo": "other", "phrase": "other"})
        code, out = run(*_bank_args(root))
        assert code == 2 and f"adjacent scene {neighbour}" in out and "calm-drone-100" in out
        (root / "film" / "film-01" / "audio" / f"{neighbour}.mix.json").unlink()
    assert run(*_bank_args(root))[0] == 0


def test_bank_refused_when_the_stem_would_loop_without_a_loop_point(tmp_path):
    root, run, sp = _ready(tmp_path)
    need = max(bankcue.stem_reach([s["start"] for s in sp["shots"]], sp["peak"]["at"], sp["seconds"], cue.CARRY_S).values())
    code, out = run(*_bank_args(root, window=(0, math.floor(need) - 1)))
    assert code == 2 and "would loop" in out and "no loop point" in out
    code, out = run(*_bank_args(root, window=(60, 90)))
    assert code == 2 and "past the stem" in out


def test_bank_may_loop_only_where_the_job_records_a_loop_point(tmp_path):
    root, run = _title(tmp_path, loop_point=30.0)
    sp = _approved(root, run)
    assert max(bankcue.stem_reach([s["start"] for s in sp["shots"]], sp["peak"]["at"], sp["seconds"], cue.CARRY_S).values()) > 30
    code, out = run(*_bank_args(root, window=(0, 31)))     # not on the recorded point
    assert code == 2 and "loop point at 30.0" in out
    code, out = run(*_bank_args(root, window=(0, 30)))
    assert code == 0, out
    assert _mixjson(root)["bank"]["looped"] is True


# --------------------------------------------------------------------------- units
def test_mood_banks_is_declared_never_guessed():
    full = {m: {r: {"key": f"{m}-{r}-1", "role": r} for r in cue.ROLES} for m in ("calm", "grave")}
    items = [i for m in full.values() for i in m.values()]
    assert set(bankcue.mood_banks({"items": items})["moods"]) == {"calm", "grave"}
    assert bankcue.mood_banks({"items": items})["declared_by"] == "item keys <mood>-<role>-<seed>"
    assert bankcue.mood_banks({"items": items, "mood_bank": True})["declared_by"] == "job.json mood_bank"
    assert bankcue.mood_banks({"items": items, "scene": "f01s001"}) is None            # a scene's own job
    assert bankcue.mood_banks({"items": items[:-1]}) is None                           # a mood missing a role
    assert bankcue.mood_banks({"items": [{"key": "drone", "role": "drone"}]}) is None   # no mood in the key
    tagged = [{"key": f"x{i}", "role": r, "bank": "neutral"} for i, r in enumerate(cue.ROLES)]
    assert set(bankcue.mood_banks({"items": tagged})["moods"]) == {"neutral"}


def test_bank_key_comes_from_the_items_and_must_agree():
    it = lambda role, p: {"key": f"m-{role}-1", "role": role, "prompt": p}
    ok = {r: it(r, "sustained, key of D mixolydian") for r in cue.ROLES}
    assert bankcue.bank_key(ok) == {"tonic": "D", "mode": "mixolydian"}
    with pytest.raises(bankcue.BankRefused, match="different keys"):
        bankcue.bank_key({**ok, "solo": it("solo", "key of F dorian")})
    with pytest.raises(bankcue.BankRefused, match="states no key"):
        bankcue.bank_key({**ok, "solo": it("solo", "a tune")})
    assert bankcue.same_key({"tonic": "C#", "mode": "minor"}, {"tonic": "Db", "mode": "aeolian"})


def test_stem_reach_matches_what_music_bus_reads():
    reach = bankcue.stem_reach([0.0, 10.0, 20.0, 30.0], 40.0, 60.0, cue.CARRY_S)
    # the solo is read from 30 s for the part after the peak (62.5 - 40.4 s): the stem must reach 52.1 s
    assert reach["solo"] == pytest.approx(30 + 62.5 - 40.4)
    assert reach["drone"] == pytest.approx(40.0)          # the opening drone runs 0-40 s; the resumed one needs only 32.1
    assert reach["phrase"] == pytest.approx(1 + 40.0 - 30.0)
