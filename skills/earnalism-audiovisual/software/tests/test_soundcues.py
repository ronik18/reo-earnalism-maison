import json
import unicodedata
import wave

import numpy as np
import pytest

from eav import soundcues as sc

SR = 48000


def _wav(path, lead_s, hit_s=0.2, total_s=1.5, amp=0.5):
    """Silence for lead_s, then a decaying noise burst: its first strong hit is at lead_s."""
    n = int(SR * total_s)
    x = np.zeros(n)
    a = int(SR * lead_s)
    b = min(n, a + int(SR * hit_s))
    t = np.arange(b - a) / SR
    x[a:b] = amp * np.exp(-t * 12) * np.sin(2 * np.pi * 900 * t)
    pcm = (x * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


@pytest.fixture()
def lib(tmp_path):
    d = tmp_path / "sfx"
    d.mkdir()
    lic = {}
    for name, lead in (("coins-clinking.wav", 0.5), ("horse-stamp-and-harness.wav", 0.25), ("rain-and-wind.wav", 0.0),
                       ("night-crickets.wav", 0.0), ("day-room-tone.wav", 0.0), ("footsteps-on-brick.wav", 0.1)):
        _wav(d / name, lead, total_s=3.0 if "rain" in name or "night" in name or "room" in name else 1.5)
        lic[name] = {"licence": "CC0-1.0"}
    (d / "licences.json").write_text(json.dumps(lic))
    return d


def w(t, a, b):
    return {"t": t, "start": a, "end": b}


def test_transient_is_measured_not_assumed(lib):
    assert sc.transient_s(lib / "coins-clinking.wav") == pytest.approx(0.5, abs=0.02)
    assert sc.transient_s(lib / "horse-stamp-and-harness.wav") == pytest.approx(0.25, abs=0.02)


def test_foley_lands_its_hit_on_the_word_onset_english(lib):
    words = [w("He", 0.0, 0.2), w("counted", 0.25, 0.8), w("the", 0.85, 0.95), w("coins", 4.0, 4.5), w("slowly.", 4.6, 5.2)]
    r = sc.propose(words, lib, 6.0, lang="en")
    f = [x for x in r["foley"] if x["path"].endswith("coins-clinking.wav")]
    assert len(f) == 1
    # the file's hit is 0.5 s in; the word starts at 4.0; lead -0.04 puts the hit 0.04 s before the word
    assert f[0]["at"] + 0.5 == pytest.approx(4.0 - 0.04, abs=0.02)
    assert f[0]["why"] == "coins"


def test_bengali_case_endings_match_the_stem(lib):
    words = [w("সে", 0.0, 0.2), w("ঘোড়ায়", 2.0, 2.6), w("চড়ে", 2.7, 3.0), w("এল।", 3.1, 3.5)]
    r = sc.propose(words, lib, 5.0, lang="bn")
    assert [Path_name(x) for x in r["foley"]] == ["horse-stamp-and-harness.wav"]
    assert r["foley"][0]["at"] + 0.25 == pytest.approx(2.0 - 0.04, abs=0.02)


def Path_name(x):
    return x["path"].rsplit("/", 1)[-1]


def test_language_is_detected_from_the_script(lib):
    en = sc.propose([w("The", 0, .2), w("coins", 1, 1.4)], lib, 3.0)
    bn = sc.propose([w("মোহর", 1.0, 1.4), w("গুনল।", 1.5, 2.0)], lib, 3.0)
    assert en["language"] == "en" and bn["language"] == "bn"
    assert en["foley"] and bn["foley"]


def test_english_does_not_fire_on_look_alike_words(lib):
    r = sc.propose([w("The", 0, .2), w("coinage", 1, 1.4), w("ranged", 1.5, 2.0)], lib, 3.0, lang="en")
    assert r["foley"] == []


def test_a_sound_repeats_no_closer_than_its_gap(lib):
    words = [w("coins", 1.0, 1.3), w("and", 1.4, 1.5), w("coins", 3.0, 3.3), w("coins", 9.0, 9.3)]
    r = sc.propose(words, lib, 12.0, lang="en")
    assert [x["word_at"] for x in r["foley"]] == [1.0, 9.0]


def test_dense_one_shots_are_thinned(lib):
    words = [w("coins", 1.0, 1.2), w("horse", 2.0, 2.2), w("footsteps", 3.0, 3.2), w("coins", 3.5, 3.7)]
    lex = sc.load_lexicon()
    lex["defaults"]["max_foley_per_10s"] = 2
    r = sc.propose(words, lib, 8.0, lexicon=lex, lang="en")
    assert len(r["foley"]) == 2
    assert any("more than 2 one-shots in 10 s" in x for x in r["warnings"])


def test_unlicensed_or_missing_sounds_are_skipped_with_a_warning(lib, tmp_path):
    lic = json.loads((lib / "licences.json").read_text())
    del lic["coins-clinking.wav"]
    (lib / "licences.json").write_text(json.dumps(lic))
    r = sc.propose([w("coins", 1.0, 1.4)], lib, 3.0, lang="en")
    assert r["foley"] == [] and any("no licence record" in x for x in r["warnings"])
    (lib / "horse-stamp-and-harness.wav").unlink()
    r = sc.propose([w("horse", 1.0, 1.4)], lib, 3.0, lang="en")
    assert any("not in the sound library" in x for x in r["warnings"])


def test_bed_starts_with_its_sentence_and_a_base_bed_fills_the_rest(lib):
    words = [w("Quiet", 0.0, 0.5), w("house.", 0.6, 1.2), w("Rain", 6.0, 6.4), w("fell", 6.5, 6.9), w("softly.", 7.0, 7.6)]
    r = sc.propose(words, lib, 20.0, lang="en", base_bed="day-room-tone.wav")
    names = [Path_name(b) for b in r["ambience"]]
    assert names[0] == "day-room-tone.wav" and "rain-and-wind.wav" in names
    rain = next(b for b in r["ambience"] if Path_name(b) == "rain-and-wind.wav")
    assert rain["at"] == 6.0                           # the start of the sentence that holds the word
    assert rain["at"] + rain["dur"] <= 20.0
    assert r["ambience_share"] == 1.0


def test_thin_ambience_without_a_base_bed_warns(lib):
    r = sc.propose([w("A", 0, .2), w("word.", .3, .6)], lib, 20.0, lang="en")
    assert any("under the 80% target" in x for x in r["warnings"])


def test_peak_is_the_end_of_the_sentence_with_a_peak_word(lib):
    words = [w("He", 0, .2), w("wept", .3, .8), w("quietly,", .9, 1.4), w("alone.", 1.5, 2.2), w("Then", 3.0, 3.3), w("morning.", 3.4, 4.0)]
    r = sc.propose(words, lib, 6.0, lang="en")
    assert r["peak_at"] == 2.2
    assert sc.propose([w("Plain", 0, .3), w("text.", .4, .8)], lib, 3.0, lang="en")["peak_at"] is None


def test_bengali_peak_phrase_matches_across_two_words(lib):
    words = [w("তার", 0, .2), w("চোখের", .3, .6), w("জল", .7, 1.0), w("পড়ল।", 1.1, 1.6)]
    assert sc.propose(words, lib, 4.0, lang="bn")["peak_at"] == 1.6


def test_bad_inputs_are_refused(lib):
    with pytest.raises(sc.SoundcueError):
        sc.propose([], lib, 3.0)
    with pytest.raises(sc.SoundcueError):
        sc.propose([{"t": "x", "start": 2.0, "end": 1.0}], lib, 3.0)


def test_lexicon_is_valid_and_every_sound_has_a_trigger():
    lex = sc.load_lexicon()
    assert lex["schema"] == sc.LEXICON_SCHEMA
    for e in lex["entries"]:
        assert e["kind"] in ("foley", "ambience") and e["en"] and e["bn"], e["sound"]
        for stem in e["en"] + e["bn"]:
            assert len("".join(unicodedata.normalize("NFC", stem).split())) >= sc.MIN_STEM, stem


def test_cli_writes_the_fx_document(lib, tmp_path, capsys):
    words = tmp_path / "words.json"
    words.write_text(json.dumps({"words": [w("The", 0, .2), w("coins", 1.0, 1.4)]}))
    out = tmp_path / "fx.json"
    assert sc.main(["--words", str(words), "--library", str(lib), "--seconds", "3", "--out", str(out)]) == 0
    doc = json.loads(out.read_text())
    assert doc["schema"] == "eav.soundcues/1" and doc["foley"][0]["why"] == "coins"
    assert "coins-clinking.wav" in capsys.readouterr().out


def test_words_from_units_spreads_by_length():
    w = sc.words_from_units([{"start": 10.0, "end": 12.0, "text": "ab cdef"}])
    assert [e["t"] for e in w] == ["ab", "cdef"]
    assert w[0]["start"] == 10.0 and abs(w[0]["end"] - (10 + 2 * 2 / 6)) < 0.01 and w[1]["end"] == 12.0


def test_words_from_units_rejects_empty_span():
    import pytest
    with pytest.raises(ValueError):
        sc.words_from_units([{"start": 3.0, "end": 3.0, "text": "x"}])
