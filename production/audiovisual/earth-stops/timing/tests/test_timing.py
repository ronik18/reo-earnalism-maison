"""Fast checks of timing-v1.json and make_timing.py (no network; ffmpeg and ffprobe decode the local mp3 files)."""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TIMING = HERE.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_timing", TIMING / "make_timing.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mt():
    return _load()


@pytest.fixture(scope="module")
def inputs(mt):
    return mt.load_inputs()


@pytest.fixture(scope="module")
def doc():
    return json.loads((TIMING / "timing-v1.json").read_text(encoding="utf-8"))


def test_words_count_order_and_no_overlap(doc):
    w = doc["words"]
    assert w["count"] == 1393 == len(w["text"]) == len(w["start_s"]) == len(w["end_s"])
    prev_end = 0.0
    for i, (a, b) in enumerate(zip(w["start_s"], w["end_s"])):
        assert a >= prev_end - 1e-9, f"word {i + 1} starts before the previous word ends"
        assert b >= a, f"word {i + 1} ends before it starts"
        prev_end = b


def test_words_equal_the_reading_passages(doc):
    passages = json.loads((TIMING.parent / "voice/passages-v1.json").read_text(encoding="utf-8"))["passages"]
    assert [x for p in passages for x in p["text"].split()] == doc["words"]["text"]


def test_shots_cover_master_exactly(doc):
    shots = doc["shots"]
    assert len(shots) == 65
    assert shots[0]["start_frame"] == 0
    for a, b in zip(shots, shots[1:]):
        assert a["end_frame"] == b["start_frame"], f"gap or overlap between shots {a['shot']} and {b['shot']}"
    assert all(s["frames"] == s["end_frame"] - s["start_frame"] > 0 for s in shots)
    assert shots[-1]["end_frame"] == doc["totals"]["master_frames"]
    assert shots[-1]["frames"] == 108


def test_frames_sum_and_seconds_agree(doc):
    assert sum(s["frames"] for s in doc["shots"]) == doc["totals"]["master_frames"]
    assert doc["totals"]["master_s"] == pytest.approx(doc["totals"]["master_frames"] / 24, abs=1e-4)
    for s in doc["shots"]:
        assert s["duration_s"] == pytest.approx(s["frames"] / 24, abs=1e-4)


def test_shot_boundaries_sit_before_the_first_word(doc):
    w = doc["words"]
    for s in doc["shots"]:
        if s["first_word"] is None:
            continue
        first_start = w["start_s"][s["first_word"] - 1]
        assert s["start_frame"] / 24 <= first_start + 1e-9, f"shot {s['shot']} starts after its first word"
        if s["shot"] > 1:
            assert s["start_frame"] / 24 > w["start_s"][s["first_word"] - 2], f"shot {s['shot']} starts before the previous word begins"


def test_every_sentence_and_word_in_exactly_one_place(doc):
    shots = doc["shots"]
    seen = {}
    for s in shots:
        for sid in s["sentences"]:
            seen.setdefault(sid, []).append(s["shot"])
    assert sorted(seen) == list(range(1, 76))
    assert sorted(k for k, v in seen.items() if len(v) > 1) == [29, 31, 68]      # the three sentences the plan splits
    assert all(len(v) <= 2 for v in seen.values())
    words = []
    for s in shots:
        if s["first_word"]:
            words += list(range(s["first_word"], s["last_word"] + 1))
            assert s["last_word"] - s["first_word"] + 1 == s["words"]
    assert words == list(range(1, 1394))


def test_pauses_land_where_the_plan_puts_them(doc):
    ps = {p["id"]: p for p in doc["pauses"]}
    assert len(ps) == 12 and sum(p["planned_ms"] for p in ps.values()) == 14500
    for pid, p in ps.items():
        if pid != "P11":
            assert p["measured_ms"] == p["applied_ms"], pid
            assert (p["applied_ms"] != p["planned_ms"]) == (pid == "P12"), pid
    assert ps["P11"]["measured_ms"] < ps["P11"]["planned_ms"]       # inside a passage: the voice's own gap


def test_check_agrees_with_written_file(mt, inputs):
    text, rep, _doc, _R = mt.build(inputs)
    assert text == (TIMING / "timing-v1.json").read_text(encoding="utf-8")
    assert rep == (TIMING / "timing-v1-report.md").read_text(encoding="utf-8")


def test_check_command_exit_code(mt, monkeypatch, capsys):
    assert mt.main(["--check"]) == 0
    assert "matches" in capsys.readouterr().out


def test_a_changed_word_time_changes_the_output(mt, inputs):
    base, _r, _d, _R = mt.build(inputs)
    changed = dict(inputs)
    changed["scribes"] = copy.deepcopy(inputs["scribes"])
    changed["scribes"]["p03"][100]["start"] += 0.04
    text, _r2, _d2, _R2 = mt.build(changed)
    assert text != base


def test_build_is_deterministic(mt, inputs):
    a = mt.build(inputs)[0]
    b = mt.build(inputs)[0]
    assert a == b


def _with_overrides(inputs, ov):
    changed = dict(inputs)
    changed["overrides"] = ov
    return changed


def _ov(pauses, **extra):
    return {"schema": "earth-stops.timing-overrides/1", "pauses": pauses, **extra}


def _p(ms):
    return {"ms": ms, "by": "root", "at": "2026-12-17T08:14Z", "reason": "test"}


def test_override_is_applied_and_recorded(mt, inputs, doc):
    assert doc["pauses"][-1]["id"] == "P12" and doc["pauses"][-1]["override"]["ms"] == 2000
    assert doc["pauses"][-1]["planned_ms"] == 1500 and doc["pauses"][-1]["applied_ms"] == 2000
    assert "overrides" not in doc and any(k.endswith("timing-overrides.json") for k in doc["inputs_sha256"])
    _t, _r, d0, _R = mt.build(_with_overrides(inputs, None))
    _t, _r, d1, _R = mt.build(_with_overrides(inputs, _ov({"P12": _p(2500)})))
    assert d1["pauses"][-1]["applied_ms"] == 2500 and d0["pauses"][-1]["applied_ms"] == 1500
    assert d1["totals"]["master_frames"] > d0["totals"]["master_frames"]
    # a join can be overridden too, and moves everything after it
    _t, _r, d2, _R = mt.build(_with_overrides(inputs, _ov({"P1": _p(2000)})))
    assert d2["pauses"][0]["measured_ms"] == 2000


def test_override_inside_a_passage_is_refused(mt, inputs):
    with pytest.raises(SystemExit) as e:
        mt.build(_with_overrides(inputs, _ov({"P11": _p(1000)})))
    assert e.value.code == 2


@pytest.mark.parametrize("ov", [_ov({"P99": _p(1000)}), _ov({}, surprise=1), _ov({"P12": {"ms": 1, "by": "x"}}),
                                {"schema": "other/1", "pauses": {}}, _ov({}, mv1_stop="plan")])
def test_unknown_or_malformed_override_is_refused(mt, inputs, ov):
    with pytest.raises(SystemExit) as e:
        mt.build(_with_overrides(inputs, ov))
    assert e.value.code == 2


def test_moving_clips_recorded_with_cue_times(doc):
    mc = doc["moving_clips"]
    assert set(mc) == {"MV-1", "MV-2", "MV-3"}
    assert all(c["frames"] > 0 and c["plan_frames"] > 0 for c in mc.values())
    stops = [q for e in mc["MV-1"]["shots"] for q in e["cues"] if q["anchor"] == "stops"]
    assert len(stops) == 1
    # the stop sits at the measured time of the word 'stops' in shot 02, counted from the clip start
    shot2 = doc["shots"][1]
    t = [doc["words"]["start_s"][i] for i in range(shot2["first_word"] - 1, shot2["last_word"]) if doc["words"]["text"][i].strip(",.") == "stops"]
    assert stops[0]["into_clip_s"] == pytest.approx(t[0], abs=1e-3)


# --- timing v2 (script v7.1): the replaced sentence is longer than the one the plan counted ------------------------
@pytest.fixture(scope="module")
def doc2():
    return json.loads((HERE.parent / "timing-v2.json").read_text(encoding="utf-8"))


def test_v2_shots_hold_every_word_once(doc2):
    words = []
    for s in doc2["shots"]:
        if s["first_word"]:
            assert s["last_word"] - s["first_word"] + 1 == s["words"]
            words += list(range(s["first_word"], s["last_word"] + 1))
    assert words == list(range(1, doc2["words"]["count"] + 1))


def test_v2_whole_sentence_shots_start_and_end_on_a_sentence(doc2):
    """Found 17 Dec 2026: shot 30 kept the old sentence's 41 words for a 43-word replacement, so shots 31 to 64
    began two words early ("degrees Celsius. Unlike the Moon ...")."""
    text = doc2["words"]["text"]
    ends = (".", "?", "!", '."', '?"', ".'", ".)")
    for s in doc2["shots"]:
        if s["first_word"] and ":" not in s["span"]:
            assert text[s["last_word"] - 1].endswith(ends), (s["shot"], text[s["last_word"] - 1])
            if s["first_word"] > 1:
                assert text[s["first_word"] - 2].endswith(ends), (s["shot"], text[s["first_word"] - 2])
    s30 = next(s for s in doc2["shots"] if s["shot"] == 30)
    assert s30["words"] == 43 and text[s30["last_word"] - 1] == "Celsius."
    s31 = next(s for s in doc2["shots"] if s["shot"] == 31)
    assert text[s31["first_word"] - 1] == "Unlike"


# --- timing v3 (script v7.3): eleven replaced sentences, one of them split into three ------------------------------
@pytest.fixture(scope="module")
def doc3():
    return json.loads((HERE.parent / "timing-v3.json").read_text(encoding="utf-8"))


def test_v3_shots_hold_every_word_once(doc3):
    assert doc3["words"]["count"] == 1362
    words = []
    for s in doc3["shots"]:
        if s["first_word"]:
            assert s["last_word"] - s["first_word"] + 1 == s["words"]
            words += list(range(s["first_word"], s["last_word"] + 1))
    assert words == list(range(1, 1363))
    assert sum(s["frames"] for s in doc3["shots"]) == doc3["totals"]["master_frames"]


def test_v3_whole_sentence_shots_start_and_end_on_a_sentence(doc3):
    text = doc3["words"]["text"]
    ends = (".", "?", "!", '."', '?"', ".'", ".)")
    for s in doc3["shots"]:
        if s["first_word"] and ":" not in s["span"]:
            assert text[s["last_word"] - 1].endswith(ends), (s["shot"], text[s["last_word"] - 1])
            if s["first_word"] > 1:
                assert text[s["first_word"] - 2].endswith(ends), (s["shot"], text[s["first_word"] - 2])


def test_v3_inputs_name_the_version_3_files_and_master_is_in_range(doc3):
    names = set(doc3["inputs_sha256"])
    for need in ("script-v7.3.md", "script-v7.3-reading.md", "passages-v4.json", "takes-v3.json", "timing-overrides-v3.json"):
        assert any(n.endswith(need) for n in names), need
    assert not any(n.endswith(("takes-v2.json", "passages-v2.json")) for n in names)
    assert 480 <= doc3["totals"]["master_s"] <= 600


def test_v3_check_agrees_with_written_file(mt):
    mt.configure("3")
    try:
        text, rep, _d, _R = mt.build()
    finally:
        mt.configure("1")
    assert text == (TIMING / "timing-v3.json").read_text(encoding="utf-8")
    assert rep == (TIMING / "timing-v3-report.md").read_text(encoding="utf-8")


def test_align_sentences_several_replacements_and_a_split(mt):
    old = ["A one.", "B two.", "C three.", "D four.", "E five.", "F six."]
    new = ["A one.", "B changed.", "C three.", "D first part.", "D second part.", "D third part.", "E five.", "F new six."]
    assert mt.align_sentences(old, new) == [(1, 1, 1), (3, 3, 3), (5, 7, 1)]
    assert mt.align_sentences(old, old) == []
    with pytest.raises(SystemExit):                    # a sentence dropped
        mt.align_sentences(old, old[:2] + old[3:])


# --- timing v4 (script v7.4): one sentence of passage 8 in the owner's wording, one take regenerated ---------------
@pytest.fixture(scope="module")
def doc4():
    return json.loads((HERE.parent / "timing-v4.json").read_text(encoding="utf-8"))


def test_v4_shots_hold_every_word_once_and_inputs_are_version_4(doc4):
    assert doc4["words"]["count"] == 1358
    words = []
    for s in doc4["shots"]:
        if s["first_word"]:
            words += list(range(s["first_word"], s["last_word"] + 1))
    assert words == list(range(1, 1359))
    assert sum(s["frames"] for s in doc4["shots"]) == doc4["totals"]["master_frames"]
    names = set(doc4["inputs_sha256"])
    for need in ("script-v7.4.md", "script-v7.4-reading.md", "passages-v5.json", "takes-v4.json", "timing-overrides-v4.json"):
        assert any(n.endswith(need) for n in names), need
    assert not any(n.endswith(("takes-v3.json", "passages-v4.json")) for n in names)


def test_v4_shot_39_speaks_the_owners_sentence_and_names_nobody(doc4):
    s39 = next(s for s in doc4["shots"] if s["shot"] == 39)
    said = " ".join(doc4["words"]["text"][s39["first_word"] - 1:s39["last_word"]])
    assert said.startswith("A calculation in scientific lecture notes suggests that") and "Deguen" not in said
    assert "Lasbleis" not in " ".join(doc4["words"]["text"])


def test_v4_check_agrees_with_written_file_and_an_unknown_anchor_override_is_refused(mt):
    mt.configure("4")
    try:
        text, rep, _d, _R = mt.build()
        with pytest.raises(SystemExit):
            mt.check_overrides({"schema": "earth-stops.timing-overrides/1", "anchors": {"39": {"one": {"word": "a"}}}}, set())
    finally:
        mt.configure("1")
    assert text == (TIMING / "timing-v4.json").read_text(encoding="utf-8")
    assert rep == (TIMING / "timing-v4-report.md").read_text(encoding="utf-8")
    assert "the cue anchored on 'one' is placed on 'a'" in rep and "the cue anchored on 'no' is placed on 'all'" in rep



# --- timing v5 (script v7.5): the owner's word "partly" in sentence S43, passage 7 made again, end card 8.0 s -------
@pytest.fixture(scope="module")
def doc5():
    return json.loads((HERE.parent / "timing-v5.json").read_text(encoding="utf-8"))


def test_v5_shots_hold_every_word_once_and_inputs_are_version_5(doc5):
    assert doc5["words"]["count"] == 1359
    words = []
    for s in doc5["shots"]:
        if s["first_word"]:
            words += list(range(s["first_word"], s["last_word"] + 1))
    assert words == list(range(1, 1360))
    assert sum(s["frames"] for s in doc5["shots"]) == doc5["totals"]["master_frames"]
    names = set(doc5["inputs_sha256"])
    for need in ("script-v7.5.md", "script-v7.5-reading.md", "passages-v6.json", "takes-v5.json", "timing-overrides-v5.json",
                 "timing-v4.json", "p07-t03.mp3"):
        assert any(n.endswith(need) for n in names), need
    assert not any(n.endswith(("takes-v4.json", "passages-v5.json", "p07-t02.mp3")) for n in names)


def test_v5_changed_sentence_carries_partly_and_end_card_is_eight_seconds(doc5):
    said = " ".join(doc5["words"]["text"])
    assert "get their shape partly from the planet's turning" in said
    card = doc5["shots"][-1]
    assert card["shot"] == 65 and card["frames"] == 192 and doc5["totals"]["end_card_s"] == 8.0


def test_v5_every_shot_before_the_changed_passage_keeps_its_v4_frames(doc5):
    doc4 = json.loads((HERE.parent / "timing-v4.json").read_text(encoding="utf-8"))
    p7 = next(p for p in doc5["passages"] if p["id"] == "p07")
    first_shot_of_p7 = next(s["shot"] for s in doc5["shots"] if s["first_word"] and s["first_word"] == p7["first_word"])
    assert first_shot_of_p7 == 33
    for o, n in zip(doc4["shots"][:32], doc5["shots"][:32]):
        assert (o["start_frame"], o["end_frame"], o["frames"]) == (n["start_frame"], n["end_frame"], n["frames"]), n["shot"]
    for o, n in zip(doc4["passages"][:6], doc5["passages"][:6]):
        assert (o["start_ms"], o["end_ms"], o["gap_before_ms"]) == (n["start_ms"], n["end_ms"], n["gap_before_ms"]), n["id"]
    moved = next(n["shot"] for o, n in zip(doc4["shots"], doc5["shots"]) if o["start_frame"] != n["start_frame"])
    assert moved == 34
    assert doc5["totals"]["master_frames"] == 12854 and doc4["totals"]["master_frames"] == 12738


def test_v5_natural_gap_override_is_pinned_and_checked(mt):
    ok = {"schema": "earth-stops.timing-overrides/1", "natural_gap": {"ms": 180, "by": "root", "at": "t", "reason": "r"}}
    mt.check_overrides(ok, set())
    for bad in ({"ms": "180", "by": "root", "at": "t", "reason": "r"}, {"ms": 180, "by": "root", "at": "t"},
                {"ms": 180, "by": "root", "at": "t", "reason": "r", "x": 1}, {"ms": 5000, "by": "root", "at": "t", "reason": "r"}):
        with pytest.raises(SystemExit):
            mt.check_overrides({"schema": "earth-stops.timing-overrides/1", "natural_gap": bad}, set())


def test_v5_check_agrees_with_written_file(mt):
    mt.configure("5")
    try:
        text, rep, d, _R = mt.build()
    finally:
        mt.configure("1")
    assert text == (TIMING / "timing-v5.json").read_text(encoding="utf-8")
    assert rep == (TIMING / "timing-v5-report.md").read_text(encoding="utf-8")
    assert d["totals"]["natural_sentence_gap_s"] == 0.18 and d["totals"]["natural_sentence_gap_measured_s"] == 0.2


# --- timing v6 (script v7.6, PROPOSED): two sentences of 22 December 2026, passages 8 and 12 -------------------------

def test_v6_check_agrees_with_written_file_and_matches_the_proposed_master():
    m = _load()
    m.configure("6")
    text, rep, doc, _ = m.build()
    assert text == (TIMING / "timing-v6.json").read_text(encoding="utf-8")
    assert rep == (TIMING / "timing-v6-report.md").read_text(encoding="utf-8")
    master = json.loads((TIMING.parent / "voice/narration-master-v6.json").read_text(encoding="utf-8"))
    assert doc["totals"]["master_frames"] == master["master_frames"]
    # The proposed master kept the old takes' edge trims (build_narration_master_v6.layout); make_timing measures the joined
    # takes afresh, so passage 8 is kept 4 ms longer and passage 12 2 ms longer: at most 6 ms, under a sixth of a frame.
    for p, q in zip(doc["passages"], master["layout"]):
        assert p["id"] == q["id"] and abs(p["start_ms"] - q["start_ms"]) <= 6 and abs(p["end_ms"] - q["end_ms"]) <= 6, p["id"]


def test_v6_words_are_the_v76_passages_and_shots_before_37_keep_v5_frames():
    v5, v6 = (json.loads((TIMING / f"timing-v{n}.json").read_text(encoding="utf-8")) for n in (5, 6))
    passages = json.loads((TIMING.parent / "voice/passages-v7.json").read_text(encoding="utf-8"))["passages"]
    assert [x for p in passages for x in p["text"].split()] == v6["words"]["text"] and v6["words"]["count"] == 1349
    key = lambda s: (s["start_frame"], s["end_frame"])
    assert [key(s) for s in v5["shots"][:36]] == [key(s) for s in v6["shots"][:36]]
    assert v6["shots"][-1]["frames"] == 192 and len(v6["shots"]) == 65


def test_v7_check_agrees_with_written_files_and_only_shot_60_grows_against_v6():
    here = Path(__file__).resolve().parent.parent
    r = subprocess.run([sys.executable, "-B", str(here / "make_timing.py"), "--version", "7", "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    old, new = (json.loads((here / f"timing-{v}.json").read_text()) for v in ("v6", "v7"))
    grown = [(o["shot"], n["frames"] - o["frames"]) for o, n in zip(old["shots"], new["shots"]) if o["frames"] != n["frames"]]
    assert grown == [(60, 100)] and new["totals"]["master_frames"] == 12879
