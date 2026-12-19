"""audio-check (eav/audiocheck.py): R-C1 word error rate, R-C2 narration short-term floor, R-C3 music margin.

Synthetic audio is built with numpy + the wave module (seeded Gaussian noise scaled to a stated RMS) and measured by
ffmpeg's ebur128. Constructed level -> reading: white noise at X dBFS RMS reads X + 3.1 LU on the K-weighted scale
(observed: -20 dBFS RMS reads -16.9 LUFS), so absolute assertions allow 0.3 LU; two stems built from the same noise
shape differ by exactly their gain difference, so margins are asserted to 0.3 LU as well."""
import json
import shutil
import wave
from pathlib import Path

import numpy as np
import pytest

from eav import audiocheck as ac
from eav import cli

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is needed")
SR = 48000
K_OFFSET = 3.1           # observed: white noise at -20 dBFS RMS reads -16.9 LUFS
CONTRACT = Path(__file__).resolve().parents[4] / "production/audiovisual/earth-stops/prove/contract-v1.json"


def noise(sec, db, seed=1):
    x = np.random.default_rng(seed).standard_normal(int(SR * sec))
    return x / np.sqrt((x ** 2).mean()) * 10 ** (db / 20)


def silence(sec):
    return np.zeros(int(SR * sec))


def write(path, *parts):
    x = np.concatenate(parts)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return str(path)


# ------------------------------------------------------------------ R-C1 arithmetic
def test_wer_identical_is_zero():
    r = ac.word_error_rate("the cat sat on the mat", "The cat sat on the mat.")
    assert (r["rate"], r["errors"], r["reference_words"], r["differences"]) == (0.0, 0, 6, [])


def test_wer_each_error_type_hand_computed():
    ref = "one two three four five six seven eight nine ten"          # 10 words
    sub = ac.word_error_rate(ref, "one two three FORE five six seven eight nine ten")
    assert (sub["substitutions"], sub["deletions"], sub["insertions"], sub["rate"]) == (1, 0, 0, 0.1)
    assert sub["differences"] == [{"op": "substitution", "ref": "four", "hyp": "fore", "ref_index": 3, "hyp_index": 3}]
    dele = ac.word_error_rate(ref, "one two three five six seven eight nine ten")
    assert (dele["substitutions"], dele["deletions"], dele["insertions"], dele["rate"]) == (0, 1, 0, 0.1)
    assert dele["differences"][0]["op"] == "deletion" and dele["differences"][0]["ref"] == "four"
    ins = ac.word_error_rate(ref, "one two three four five six seven eight nine ten eleven")
    assert (ins["substitutions"], ins["deletions"], ins["insertions"], ins["rate"]) == (0, 0, 1, 0.1)
    assert ins["differences"][0] == {"op": "insertion", "ref": None, "hyp": "eleven", "ref_index": None, "hyp_index": 10}
    mixed = ac.word_error_rate("a b c d", "a x c d e")      # b->x, +e
    assert (mixed["substitutions"], mixed["deletions"], mixed["insertions"], mixed["rate"]) == (1, 0, 1, 0.5)
    assert ac.word_error_rate("a b c", "")["rate"] == 1.0   # every word deleted
    assert ac.word_error_rate("a", "x y z")["rate"] == 3.0  # insertions can pass 100 per cent


def test_wer_ceiling_boundary_100_words():
    ref = " ".join(f"w{i}" for i in range(100))
    three = " ".join("zz" if i < 3 else f"w{i}" for i in range(100))
    four = " ".join("zz" if i < 4 else f"w{i}" for i in range(100))
    assert ac.word_error_rate(ref, three)["rate"] == pytest.approx(0.03)
    assert ac.word_error_rate(ref, four)["rate"] == pytest.approx(0.04)


def test_normalisation_rules_same_on_both_sides():
    n = ac.normalise
    assert n("Hello, WORLD -- it's \"fine\"!") == ["hello", "world", "its", "fine"]
    assert n("It\u2019s") == n("its")                                  # curly apostrophe
    assert n("1,000 km") == ["1000", "km"]                             # digit-group comma
    assert n("3.8 centimetres. Then") == ["3.8", "centimetres", "then"]   # decimal point kept, sentence stop dropped
    assert n("5km and 5 km") == ["5", "km", "and", "5", "km"]          # digit/letter boundary split
    assert n("well-known 12/3") == ["well", "known", "12", "3"]
    assert n("10%") == ["10", "%"] and n("20\u00b0C") == ["20", "\u00b0", "c"]
    assert n("\u00a350") == ["\u00a3", "50"]
    assert ac.word_error_rate("The Moon, 1,000 km away.", "the moon 1000 km away")["rate"] == 0.0


def test_normalisation_does_not_invent_leniency():
    assert ac.word_error_rate("five centimetres", "5 centimetres")["errors"] == 1        # number word vs digit
    assert ac.word_error_rate("ten percent", "10%")["errors"] >= 2                        # symbol vs spoken name
    assert ac.word_error_rate("colour", "color")["errors"] == 1                           # spelling variant
    assert ac.word_error_rate("it is", "it's")["errors"] == 2                             # contraction vs expansion


def test_wer_hypothesis_forms_and_empty_reference():
    words = [{"text": "the", "start": 0, "end": .2}, {"text": " ", "type": "spacing"}, {"text": "moon,", "start": .3, "end": .6}]
    assert ac.word_error_rate("the moon", words)["rate"] == 0.0
    assert ac.word_error_rate("the moon", ["the", "moon"])["rate"] == 0.0
    with pytest.raises(ValueError):
        ac.word_error_rate("... --", "x")
    with pytest.raises(ValueError):
        ac.word_error_rate("a b", [{"nope": 1}])


# ------------------------------------------------------------------ R-C2 narration short-term
def test_steady_narration_passes_and_reads_the_constructed_level(tmp_path):
    p = write(tmp_path / "n.wav", noise(12, -20))
    r = ac.narration_short_term(p, -18.0)
    assert r["status"] == "pass" and r["below_floor_at_s"] == []
    assert r["min_lufs"] == pytest.approx(-20 + K_OFFSET, abs=0.3)
    assert r["speech_windows"] == r["windows_total"] > 80      # 12 s: reports from t = 3.0 s to 12.0 s, every 0.1 s


def test_quiet_passage_is_caught_below_the_floor(tmp_path):
    p = write(tmp_path / "n.wav", noise(8, -20), noise(8, -34, seed=2), noise(8, -20, seed=3))
    r = ac.narration_short_term(p, -25.0)
    assert r["status"] == "fail"
    assert r["min_lufs"] == pytest.approx(-34 + K_OFFSET, abs=0.3)
    below = r["below_floor_at_s"]
    # windows that END inside or just after the quiet 8-16 s passage; none from before it, none once 3 s of loud speech follow
    assert below and all(8.0 < t < 19.0 for t in below)
    assert 13.0 in below and 5.0 not in below and 21.0 not in below


def test_silence_only_windows_are_not_counted_as_speech(tmp_path):
    p = write(tmp_path / "n.wav", noise(8, -20), silence(10), noise(8, -20, seed=3))
    series = ac.short_term_series(p)
    r = ac.narration_short_term(p, -22.0)     # edge windows hold half speech (-19.9 LUFS): above this floor
    silent = [t for t, s in series if 11.5 <= t <= 14.5]     # window [t-3, t] lies inside the 8-18 s silence
    assert silent and all(s <= -60 for t, s in series if 11.5 <= t <= 14.5)
    assert r["status"] == "pass" and r["below_floor_at_s"] == []
    assert r["speech_windows"] < r["windows_total"]
    full = ac.narration_short_term(p, -18.0, min_speech_fraction=1.0)    # only windows entirely in speech
    assert full["status"] == "pass" and full["min_lufs"] == pytest.approx(-20 + K_OFFSET, abs=0.3)
    # the same stem with silent windows wrongly counted (fraction 0) would fail the floor: they read at the -70 clamp
    assert ac.narration_short_term(p, -22.0, min_speech_fraction=0.0)["status"] == "fail"
    spans = ac.speech_spans(p)
    assert len(spans) == 2 and (round(spans[0][0]), round(spans[0][1])) == (0, 8) and round(spans[1][0]) == 18
    # at least half of the 3 s window (1.5 s) must be speech: window ends <= 9.5 s (8 s of speech behind) or >= 19.5 s
    assert all(t <= 9.55 or t >= 19.45 for t, _ in ac.speech_windows(series, spans, 0.5))


def test_word_timings_decide_the_speech_windows(tmp_path):
    p = write(tmp_path / "n.wav", noise(8, -20), noise(8, -40, seed=2), noise(8, -20, seed=3))
    words = [{"text": "a", "start": 0.0, "end": 7.9}, {"text": "b", "start": 16.1, "end": 24.0}]
    r = ac.narration_short_term(p, -25.0, words=words)    # the quiet passage is declared a pause: not measured
    assert r["speech_source"] == "word_timings"
    assert r["speech_windows"] < r["windows_total"]
    assert r["status"] == "pass"    # edge windows hold 1.6 s of loud speech, about -19.6 LUFS, above the -25 floor
    all_words = [{"text": "a", "start": 0.0, "end": 24.0}]
    assert ac.narration_short_term(p, -25.0, words=all_words)["status"] == "fail"


def test_stem_shorter_than_one_window_is_not_run(tmp_path):
    r = ac.narration_short_term(write(tmp_path / "s.wav", noise(2, -20)), -18.0)
    assert r["status"] == "not_run" and "3 s" in r["reason"]


# ------------------------------------------------------------------ R-C3 music under speech
def test_music_too_close_fails_and_twelve_or_more_under_passes(tmp_path):
    nar = write(tmp_path / "nar.wav", noise(10, -20))
    close = write(tmp_path / "close.wav", noise(10, -26, seed=2))      # 6 dB under
    far = write(tmp_path / "far.wav", noise(10, -34, seed=2))          # 14 dB under
    edge = write(tmp_path / "edge.wav", noise(10, -32, seed=2))        # 12 dB under: the threshold itself
    bad = ac.music_under_speech(nar, close, 12.0)
    assert bad["status"] == "fail" and bad["min_margin_lu"] == pytest.approx(6.0, abs=0.3)
    assert bad["below_margin_at_s"] and bad["speech_windows"] > 60
    good = ac.music_under_speech(nar, far, 12.0)
    assert good["status"] == "pass" and good["min_margin_lu"] == pytest.approx(14.0, abs=0.3)
    assert good["below_margin_at_s"] == []
    assert ac.music_under_speech(nar, edge, 11.5)["status"] == "pass"
    assert ac.music_under_speech(nar, edge, 12.5)["status"] == "fail"


def test_music_loud_in_the_pause_does_not_fail_the_margin(tmp_path):
    nar = write(tmp_path / "nar.wav", noise(8, -20), silence(10), noise(8, -20, seed=3))
    mus = write(tmp_path / "mus.wav", noise(8, -36, seed=4), noise(10, -16, seed=5), noise(8, -36, seed=6))
    r = ac.music_under_speech(nar, mus, 12.0, min_speech_fraction=1.0)   # windows entirely inside the narration's speech
    assert r["status"] == "pass" and r["min_margin_lu"] == pytest.approx(16.0, abs=0.3)
    # counting every window, pause windows included, the loud pause music would be caught: they are what is left out
    assert ac.music_under_speech(nar, mus, 12.0, min_speech_fraction=0.0)["status"] == "fail"


def test_music_margin_measures_only_narration_speech_windows_not_the_pause(tmp_path):
    nar = write(tmp_path / "nar.wav", noise(8, -20), silence(10), noise(8, -20, seed=3))
    mus = write(tmp_path / "mus.wav", noise(26, -26, seed=4))          # steady, 6 dB under everywhere
    r = ac.music_under_speech(nar, mus, 12.0)
    assert r["status"] == "fail"
    assert all(t < 11.5 or t > 19.0 for t in r["below_margin_at_s"])    # none inside the silent middle


# ------------------------------------------------------------------ the whole run, the report, the CLI
def _title(tmp_path, music_db=-34):
    nar = write(tmp_path / "nar.wav", noise(10, -20))
    mus = write(tmp_path / "mus.wav", noise(10, music_db, seed=2))
    master = write(tmp_path / "master.wav", noise(10, -17.1, seed=7))   # reads about -14 LUFS
    script = tmp_path / "script.txt"
    script.write_text("The Moon is far away, about 384,400 km.", encoding="utf-8")
    tr = tmp_path / "tr.json"
    tr.write_text(json.dumps([{"text": w, "start": i * .5, "end": i * .5 + .4} for i, w in
                              enumerate("the moon is far away about 384400 km".split())]), encoding="utf-8")
    return {"master": master, "narration": nar, "music": mus, "script": str(script), "transcript": str(tr)}


TH = {"max_wer": 0.03, "integrated_target": -14.0, "integrated_tolerance": 1.0, "max_true_peak": -1.0,
      "min_short_term": -18.0, "min_margin": 12.0}


def test_full_report_values_hashes_and_judged_by(tmp_path):
    inputs = _title(tmp_path)
    rep = ac.run_audio_checks(**inputs, thresholds=TH)
    assert rep["judged_by"] == "measurement"
    assert rep["overall"] == "pass" and (rep["ran"], rep["failed"], rep["not_run"]) == (4, 0, 0)
    assert set(rep["checks"]) == set(ac.CHECKS)
    assert rep["checks"]["word_error_rate"]["rate"] == 0.0
    assert rep["checks"]["master_loudness"]["integrated_lufs"] == pytest.approx(-14.0, abs=0.5)
    assert rep["checks"]["master_loudness"]["true_peak_dbtp"] <= -1.0
    for k, p in inputs.items():
        assert rep["inputs"][k]["sha256"] == ac.sha256_of(p) and len(rep["inputs"][k]["sha256"]) == 64
    assert rep["thresholds"] == TH
    json.dumps(rep)


def test_failures_are_reported_per_check(tmp_path):
    inputs = _title(tmp_path, music_db=-24)                              # music only 4 dB under
    inputs["transcript"] = str(tmp_path / "wrong.txt")
    Path(inputs["transcript"]).write_text("the moon is far away about 5 km", encoding="utf-8")
    rep = ac.run_audio_checks(**inputs, thresholds=TH)
    assert rep["overall"] == "fail"
    assert rep["checks"]["music_under_speech"]["status"] == "fail"
    assert rep["checks"]["word_error_rate"]["status"] == "fail"
    assert rep["checks"]["narration_short_term"]["status"] == "pass"


def test_missing_input_is_not_run_never_a_pass(tmp_path):
    inputs = _title(tmp_path)
    rep = ac.run_audio_checks(narration=inputs["narration"], thresholds=TH)
    assert rep["checks"]["narration_short_term"]["status"] == "pass"
    for k in ("word_error_rate", "master_loudness", "music_under_speech"):
        assert rep["checks"][k]["status"] == "not_run" and rep["checks"][k]["reason"]
    assert rep["overall"] == "incomplete" and rep["not_run"] == 3
    gone = ac.run_audio_checks(music=inputs["music"], narration=str(tmp_path / "nope.wav"), thresholds=TH)
    assert gone["checks"]["music_under_speech"]["status"] == "not_run"
    assert "file not found" in gone["checks"]["music_under_speech"]["reason"]
    assert gone["inputs"]["narration"]["sha256"] is None
    bad = tmp_path / "bad.wav"
    bad.write_bytes(b"not audio")
    undecodable = ac.run_audio_checks(narration=str(bad), thresholds=TH)
    assert undecodable["checks"]["narration_short_term"]["status"] == "not_run"


def test_missing_threshold_for_a_runnable_check_is_refused(tmp_path):
    with pytest.raises(ValueError, match="min_short_term"):
        ac.run_audio_checks(narration=_title(tmp_path)["narration"], thresholds={})


def test_contract_thresholds_parse_from_the_real_contract():
    assert ac.thresholds_from_contract(CONTRACT) == TH


def test_contract_with_ambiguous_figures_yields_nothing_for_them(tmp_path):
    c = tmp_path / "c.json"
    c.write_text(json.dumps({"requirements": [
        {"id": "R-C1", "threshold": "word error rate no more than 3 per cent or no more than 2 per cent"},
        {"id": "R-C2", "threshold": "integrated -14 LUFS +/- 1; true peak no higher than -1 dBTP"},
        {"id": "R-C3", "threshold": "about twelve LU"}]}), encoding="utf-8")
    assert ac.thresholds_from_contract(c) == {"integrated_target": -14.0, "integrated_tolerance": 1.0, "max_true_peak": -1.0}


def _run(argv, capsys):
    rc = cli.main(["audio-check", *argv])
    return rc, capsys.readouterr().out


def test_cli_exit_codes_and_report_file(tmp_path, capsys):
    t = _title(tmp_path)
    full = ["--master", t["master"], "--narration", t["narration"], "--music", t["music"], "--script", t["script"],
            "--transcript", t["transcript"], "--contract", str(CONTRACT)]
    out = tmp_path / "r" / "report.json"
    rc, text = _run([*full, "--out", str(out)], capsys)
    rep = json.loads(out.read_text())
    assert rc == 0 and rep["overall"] == "pass" and rep["judged_by"] == "measurement" and "Next:" in text
    # one input left out: not_run, non-zero without --allow-missing, zero with it, report still says not_run
    part = ["--narration", t["narration"], "--contract", str(CONTRACT), "--out", str(out)]
    rc, text = _run(part, capsys)
    assert rc == 1 and "Next:" in text and json.loads(out.read_text())["overall"] == "incomplete"
    rc, _ = _run([*part, "--allow-missing"], capsys)
    assert rc == 0 and json.loads(out.read_text())["checks"]["word_error_rate"]["status"] == "not_run"
    # a failing check is never excused by --allow-missing
    rc, _ = _run(["--narration", t["narration"], "--music", t["music"], "--min-short-term", "-10", "--min-margin", "12",
                  "--allow-missing"], capsys)
    assert rc == 1
    # nothing ran at all is not a pass
    rc, _ = _run(["--allow-missing"], capsys)
    assert rc == 1


def test_cli_without_thresholds_says_so_and_explicit_options_override(tmp_path, capsys):
    t = _title(tmp_path)
    rc, text = _run(["--narration", t["narration"]], capsys)
    assert rc == 2 and text.startswith("STOP:") and "min_short_term" in text and "Next:" in text
    rc, _ = _run(["--narration", t["narration"], "--min-short-term", "-18", "--allow-missing"], capsys)
    assert rc == 0
    rc, _ = _run(["--narration", t["narration"], "--contract", str(CONTRACT), "--min-short-term", "-10",
                  "--allow-missing"], capsys)
    assert rc == 1       # the explicit -10 overrides the contract's -18; the steady stem reads about -17


# ------------------------------------------------------------------ supervisor findings AQ-001 and AQ-002
def test_number_signs_are_words_and_change_the_rate():
    wer = lambda a, b: ac.word_error_rate(a, b)["rate"]
    assert wer("Temperature -178 degrees", "Temperature +178 degrees") == pytest.approx(1 / 3)
    assert wer("Temperature -178 degrees", "Temperature 178 degrees") == pytest.approx(1 / 3)
    assert wer("Temperature +178 degrees", "Temperature 178 degrees") == pytest.approx(1 / 3)
    assert wer("Temperature \u2212178 degrees", "Temperature -178 degrees") == 0.0     # U+2212 is the same minus
    assert ac.normalise("-0.5 and +.5, -.25") == ["-0.5", "and", "+0.5", "-0.25"]
    assert ac.normalise(".5") == ac.normalise("0.5") == ["0.5"]


def test_hyphen_and_punctuation_equivalence_is_kept():
    wer = lambda a, b: ac.word_error_rate(a, b)["rate"]
    assert wer("a well-known fact", "a well known fact") == 0.0
    assert wer("pages 3-4", "pages 3 4") == 0.0                 # a hyphen between digits is a range, not a sign
    assert wer("x-1 and a - 5", "x 1 and a 5") == 0.0
    assert wer("Don't stop.", "dont stop") == 0.0
    assert wer("1,674 km/h", "1674 km h") == 0.0


def test_combining_marks_are_kept_so_different_words_differ():
    wer = lambda a, b: ac.word_error_rate(a, b)["rate"]
    assert wer("\u0995\u09be\u09b2", "\u0995\u09c1\u09b2") == 1.0            # Bengali kal / kul: only the vowel sign differs
    assert wer("\u0995\u09be\u09b2", "\u0995\u09be\u09b2") == 0.0
    assert wer("resume", "r\u00e9sum\u00e9") == 1.0                          # an accent is part of the word
    assert wer("r\u00e9sum\u00e9", "re\u0301sume\u0301") == 0.0               # composed and decomposed forms are the same word


BAD_NUMBERS = [float("nan"), float("inf"), float("-inf"), True, "12", None]


@pytest.mark.parametrize("key", sorted(TH))
def test_every_threshold_refuses_nonfinite_and_non_numbers(key):
    for bad in BAD_NUMBERS:
        with pytest.raises(ValueError):
            ac.check_threshold(key, bad)
    assert ac.check_threshold(key, TH[key]) == TH[key]


def test_thresholds_out_of_their_domain_are_refused():
    for key, bad in [("max_wer", -0.01), ("max_wer", 1.5), ("integrated_target", 3.0), ("integrated_tolerance", -1.0),
                     ("max_true_peak", 0.5), ("min_short_term", 5.0), ("min_margin", -1.0), ("min_margin", 500.0)]:
        with pytest.raises(ValueError):
            ac.check_threshold(key, bad)
    with pytest.raises(ValueError):
        ac.check_threshold("no_such_threshold", 1.0)


def test_sdk_functions_refuse_bad_thresholds_before_measuring(tmp_path):
    missing = str(tmp_path / "does-not-exist.wav")           # refused on the threshold, never reaching the file
    for bad in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            ac.narration_short_term(missing, bad)
        with pytest.raises(ValueError):
            ac.music_under_speech(missing, missing, bad)
        with pytest.raises(ValueError):
            ac.master_loudness(missing, bad, 1.0, -1.0)
        with pytest.raises(ValueError):
            ac.master_loudness(missing, -14.0, bad, -1.0)
        with pytest.raises(ValueError):
            ac.master_loudness(missing, -14.0, 1.0, bad)


def test_a_quiet_stem_does_not_pass_on_a_nan_floor(tmp_path):
    p = write(tmp_path / "n.wav", noise(10, -38))            # reads about -35 LUFS
    r = ac.narration_short_term(p, -18.0)
    assert r["status"] == "fail" and r["min_lufs"] == pytest.approx(-38 + K_OFFSET, abs=0.3)
    with pytest.raises(ValueError):
        ac.narration_short_term(p, float("nan"))


def test_invalid_window_parameters_are_refused(tmp_path):
    p = write(tmp_path / "n.wav", noise(10, -20))
    for kw in ({"silence_db": float("nan")}, {"silence_db": 3.0}, {"silence_db": -500.0},
               {"bridge_s": -0.1}, {"bridge_s": float("inf")}, {"bridge_s": 60.0},
               {"min_speech_fraction": 1.5}, {"min_speech_fraction": float("nan")}, {"min_speech_fraction": float("inf")},
               {"min_speech_fraction": -0.2}):
        with pytest.raises(ValueError):
            ac.narration_short_term(p, -18.0, **kw)
        with pytest.raises(ValueError):
            ac.music_under_speech(p, p, 12.0, **kw)
    assert ac.narration_short_term(p, -18.0, min_speech_fraction=1.0)["status"] == "pass"


def test_full_run_with_a_nan_margin_is_refused_not_passed(tmp_path):
    inputs = _title(tmp_path, music_db=-20)                  # music as loud as the narration
    rep = ac.run_audio_checks(**inputs, thresholds=TH)
    assert rep["overall"] == "fail" and rep["checks"]["music_under_speech"]["status"] == "fail"
    for key in TH:
        for bad in (float("nan"), float("inf"), float("-inf")):
            with pytest.raises(ValueError):
                ac.run_audio_checks(**inputs, thresholds={**TH, key: bad})
    with pytest.raises(ValueError):
        ac.run_audio_checks(**inputs, thresholds={**TH, "made_up": 1.0})


def test_cli_refuses_nonfinite_thresholds_and_bad_window_options(tmp_path, capsys):
    t = _title(tmp_path, music_db=-20)
    base = ["--master", t["master"], "--narration", t["narration"], "--music", t["music"], "--script", t["script"],
            "--transcript", t["transcript"], "--contract", str(CONTRACT)]
    rc, _ = _run(base, capsys)
    assert rc == 1                                            # the real failure: music at the narration's level
    out = tmp_path / "never.json"
    for opt in ("--min-margin", "--min-short-term", "--max-wer", "--integrated-target", "--integrated-tolerance",
                "--max-true-peak"):
        for bad in ("nan", "inf", "-inf"):
            rc, text = _run([*base, f"{opt}={bad}", "--out", str(out)], capsys)
            assert rc == 2 and text.startswith("STOP:") and "Next:" in text, (opt, bad, text)
            assert not out.exists()                           # no report is written for a refused run
    for opt, bad in (("--silence-db", "nan"), ("--silence-db", "5"), ("--bridge-s", "-1"),
                     ("--bridge-s", "inf"), ("--min-speech-fraction", "nan"), ("--min-speech-fraction", "2")):
        rc, text = _run([*base, f"{opt}={bad}", "--allow-missing"], capsys)
        assert rc == 2 and text.startswith("STOP:"), (opt, bad, text)
