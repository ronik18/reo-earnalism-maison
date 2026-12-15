"""Language and voice constants live in data (references/languages.json, the voice roster, voicecheck calibration).

Part 1 is a CHARACTERIZATION: it calls the real functions on fixed inputs and pins today's results for en and bn, so
moving a constant to data cannot change a title's behaviour. The frozen copies below are test data (tests are exempt
from the title-literal guard). Part 2 tests the data module itself."""
import json
import unicodedata
from pathlib import Path

import pytest

from eav import cli, eleven, film, makequote, passages, qc, sources, voicecheck

FIXTURES = Path(__file__).resolve().parent / "fixtures"
REPO = Path(__file__).resolve().parents[3]

FROZEN_STORY_PROFILE = {"en": "en_tisha", "bn": "bn_arnav"}
FROZEN_LIMITS = {"duration_pct": 0.12, "pitch_median_st": 1.5, "pitch_spread_st": 3.0, "monotone_st": 1.5,
                 "monotone_frac": 0.20, "max_run_s": 9.0, "pause_s": 0.15, "tail_db": -50.0, "brightness_db": 2.0,
                 "jump_ratio": 1.5, "clicks_per_s": 0.2, "zero_run_s": 0.05, "join_lu": 1.5, "join_st": 1.5,
                 "true_peak_db": -0.1}
FROZEN_ELEVEN_LIMITS = {"pitch_gross_st": 8.0, "duration_long_ratio": 2.0, "duration_long_s": 4.0,
                        "duration_short_ratio": 0.55, "duration_short_s": 1.0, "zero_run_s": 0.05,
                        "clip_level": 0.999, "clip_samples": 8, "silent_level_db": -45.0, "silent_speech_s": 0.3}
FROZEN_WORDS = {"WORDS_MARGIN": 0.05, "WORDS_CEILING": 0.15, "WORDS_MIN_TAKES": 3, "JUMP_FLOOR": 0.1}
FROZEN_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def frozen_normalise(text: str) -> str:
    """The function as it was before the digit map moved: Bengali digits only."""
    t = unicodedata.normalize("NFC", str(text)).lower().translate(FROZEN_BN_DIGITS)
    t = "".join(" " if c.isspace() else c for c in t
                if c not in "‌‍" and not unicodedata.category(c).startswith("P"))
    return " ".join(t.split())


# ============================================================================== part 1: characterization
def test_story_profile_equal_frozen():
    assert cli.STORY_PROFILE == FROZEN_STORY_PROFILE
    assert list(cli.STORY_PROFILE) == ["en", "bn"]


def test_voicecheck_limits_equal_frozen():
    assert voicecheck.LIMITS == FROZEN_LIMITS
    assert voicecheck.ELEVEN_LIMITS == FROZEN_ELEVEN_LIMITS
    for name in ("WORDS_MARGIN", "WORDS_CEILING", "WORDS_MIN_TAKES", "JUMP_FLOOR"):
        assert getattr(voicecheck, name) == FROZEN_WORDS[name] and type(getattr(voicecheck, name)) is type(FROZEN_WORDS[name])
    assert [type(v) for v in voicecheck.LIMITS.values()] == [type(v) for v in FROZEN_LIMITS.values()]
    assert [type(v) for v in voicecheck.ELEVEN_LIMITS.values()] == [type(v) for v in FROZEN_ELEVEN_LIMITS.values()]
    assert list(voicecheck.LIMITS) == list(FROZEN_LIMITS) and list(voicecheck.ELEVEN_LIMITS) == list(FROZEN_ELEVEN_LIMITS)


def test_words_threshold_pinned():
    assert voicecheck.words_threshold({}) == (0.15, True)
    assert voicecheck.words_threshold({"words_cer_median": 0.02, "words_cer_n": 2}) == (0.15, True)
    assert voicecheck.words_threshold({"words_cer_median": 0.02, "words_cer_n": 3}) == (0.07, False)


def _fixture_strings():
    out = []

    def walk(n):
        if isinstance(n, str):
            out.append(n)
        elif isinstance(n, dict):
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    for p in sorted(FIXTURES.rglob("*.json")):
        try:
            walk(json.loads(p.read_text("utf-8")))
        except ValueError:
            pass
    for p in sorted((REPO / "production" / "audiovisual").glob("*/source.json")):
        walk(json.loads(p.read_text("utf-8")))
    for p in sorted(FIXTURES.rglob("*.md")) + sorted(FIXTURES.rglob("*.txt")):
        out.append(p.read_text("utf-8"))
    return out


def test_normalise_unchanged_on_existing_texts():
    texts = _fixture_strings()
    assert len(texts) > 200, "the fixture corpus was not read"
    extra = ["", "  ", "১২৩ abc ২০২৬", "Hello, World! — “quoted” ।", "ক‌ষ  ক‍ষ", "ÀÉ ǅ ß", "٠١٢ ०१२ 123"]
    changed = [t for t in texts + extra if voicecheck.normalise(t) != frozen_normalise(t)
               and not any(unicodedata.category(c) == "Nd" and unicodedata.decimal(c) is not None
                           and not (0x09E6 <= ord(c) <= 0x09EF) and c not in "0123456789" for c in t)]
    assert not changed, changed[:3]
    assert voicecheck.normalise("১২৩") == "123" == frozen_normalise("১২৩")
    assert voicecheck.normalise("১২৩ abc ২০২৬") == "123 abc 2026"


def test_caption_cps_pinned_through_check_captions():
    def vtt(chars, secs=1.0):
        return f"WEBVTT\n\n00:00:00.000 --> 00:00:{secs:06.3f}\n{'a' * chars}\n"
    assert qc.check_captions(vtt(15), "bn") == []
    bad = qc.check_captions(vtt(16), "bn")
    assert len(bad) == 1 and "at most 15" in bad[0]
    assert qc.check_captions(vtt(16), "en") == [] and qc.check_captions(vtt(20), "en") == []
    bad = qc.check_captions(vtt(21), "en")
    assert len(bad) == 1 and "at most 20" in bad[0]
    assert qc.check_captions(vtt(20), "xx") == [] and "at most 20" in qc.check_captions(vtt(21), "xx")[0]


def test_caption_cues_pinned_through_film():
    timing = [{"unit_key": "a", "start": 0.0, "end": 2.0}]
    units = [{"unit_key": "a", "text": "ক" * 31}]
    assert film._caption_cues(timing, units, "bn", 0.0)[0][:2] == (0, 2067)
    assert film._caption_cues(timing, units, "en", 0.0)[0][:2] == (0, 2000)
    assert film._caption_cues(timing, units, "xx", 0.0)[0][:2] == (0, 2000)
    units = [{"unit_key": "a", "text": "ক" * 41}]
    assert film._caption_cues(timing, units, "bn", 0.0)[0][:2] == (0, 2734)
    assert film._caption_cues(timing, units, "en", 0.0)[0][:2] == (0, 2050)


def test_passage_cps_pinned():
    assert passages.CPS_BN == 13.0
    text = " ".join(f"এই বাক্য {i:02d} ছোট কথা" + "ক" * 30 + "।" for i in range(40))
    assert passages.split_passages(text) == passages.split_passages(text, cps=13.0)
    assert passages.split_passages(text) != passages.split_passages(text, cps=9.0)
    assert passages.expected_durations([260, 130], [20.0, 10.0]) == ([20.0, 10.0], False)
    assert passages.expected_durations([260], [1.0])[0] == [260 / 13.0]


def test_script_range_check_pinned():
    block = lambda t: [{"text": t}]
    sources._check_script("bn", block("এই বাংলা লেখা"))
    sources._check_script("en", block("plain english text"))
    with pytest.raises(ValueError, match="only 0% of the letters are Bengali"):
        sources._check_script("bn", block("plain english text"))
    with pytest.raises(ValueError, match="100% of the letters are Bengali"):
        sources._check_script("en", block("এই বাংলা লেখা"))
    sources._check_script("bn", block("ক" * 6 + "abcd"))        # 60 percent: still Bengali
    with pytest.raises(ValueError, match="no letters"):
        sources._check_script("bn", block("123 ..."))


def test_narrator_cps_bn_unchanged_and_default_cut():
    assert eleven.CPS == 10.6 and (eleven.MIN_S, eleven.MAX_S) == (20.0, 45.0)
    assert makequote._narrator_cps("bn")[0] == 10.6
    text = " ".join("এই একটি বাক্য আছে এখানে সুন্দর করে লেখা" + "ক" * 12 + "।" for _ in range(40))
    assert eleven.cut_narration(text) == eleven.cut_narration(text, cps=10.6)
    assert eleven.cut_narration(text) != eleven.cut_narration(text, cps=7.0)


# ============================================================================== part 2: the data module
from eav import languages  # noqa: E402

PINNED_LANGUAGES = {
    "en": {"story_profile": "en_tisha", "caption_cps": 20.0, "passage_cps_estimate": 13.0, "script_range": None},
    "bn": {"story_profile": "bn_arnav", "caption_cps": 15.0, "passage_cps_estimate": 13.0,
           "script_range": ["ঀ", "৿"]}}


def _mismatches():
    """Every way the loaded data differs from the pinned characterization (empty when equal)."""
    out = []
    if languages.codes() != tuple(PINNED_LANGUAGES):
        out.append(("codes", languages.codes()))
    for code, want in PINNED_LANGUAGES.items():
        row = languages.get(code)
        for k, v in want.items():
            if row[k] != v or type(row[k]) is not type(v):
                out.append((code, k, row[k]))
    return out


def test_language_profile_values_equal_pinned_characterization():
    assert _mismatches() == []
    assert languages.caption_cps("bn") == 15.0 and languages.caption_cps("en") == 20.0
    assert languages.passage_cps("bn") == 13.0 == passages.CPS_BN and languages.passage_cps("en") == 13.0
    assert languages.story_profile("en") == "en_tisha" and languages.story_profile("bn") == "bn_arnav"
    assert languages.script("bn") == ("Bengali", 0x0980, 0x09FF) and languages.script("en") is None
    assert json.loads(languages.PATH.read_text("utf-8"))["default_caption_cps"] == 20.0


def test_caption_cps_equal_frozen():
    assert languages.caption_cps("bn") == 15.0
    for other in ("en", "xx", "fr"):
        assert languages.caption_cps(other) == 20.0     # frozen default, also for a language with no row


def test_mutated_data_value_fails_the_characterization(tmp_path, monkeypatch):
    for k, v in (("caption_cps", 16.0), ("passage_cps_estimate", 12.0), ("story_profile", "x"),
                 ("script_range", ["ঀ", "৾"])):
        doc = json.loads(languages.PATH.read_text("utf-8"))
        doc["languages"]["bn"][k] = v
        p = tmp_path / f"languages-{k}.json"
        p.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        monkeypatch.setattr(languages, "PATH", p)
        assert _mismatches(), k
    monkeypatch.undo()
    assert _mismatches() == []


def test_unknown_language_profile_refused_with_clear_error():
    for fn in (languages.get, languages.story_profile, languages.passage_cps, languages.script):
        with pytest.raises(ValueError, match=r"language 'fr' is not in .*references/languages\.json"):
            fn("fr")
    assert languages.codes() == ("en", "bn")


def test_bad_language_file_is_refused_naming_it(tmp_path, monkeypatch):
    good = json.loads(languages.PATH.read_text("utf-8"))
    cases = {"schema": lambda d: d.update(schema="x"),
             "caption": lambda d: d["languages"]["bn"].update(caption_cps=0),
             "profile": lambda d: d["languages"]["en"].update(story_profile=""),
             "range": lambda d: d["languages"]["bn"].update(script_range=["z", "a"]),
             "name": lambda d: d["languages"]["bn"].update(script_name=None),
             "default": lambda d: d.pop("default_caption_cps")}
    for name, mutate in cases.items():
        d = json.loads(json.dumps(good))
        mutate(d)
        p = tmp_path / f"bad-{name}.json"
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        monkeypatch.setattr(languages, "PATH", p)
        with pytest.raises(ValueError, match=f"bad-{name}.json"):
            languages.codes()
    monkeypatch.setattr(languages, "PATH", tmp_path / "missing.json")
    with pytest.raises(ValueError, match="missing.json"):
        languages.codes()


def test_story_profile_built_from_data():
    assert cli.STORY_PROFILE == {c: languages.story_profile(c) for c in languages.codes()} == FROZEN_STORY_PROFILE


def test_voicecheck_limits_loaded_from_the_calibration_file(tmp_path):
    doc = json.loads(voicecheck.CALIBRATION.read_text("utf-8"))
    assert doc["schema"] == "eav.voicecheck-limits/1" and doc["provenance"]
    assert voicecheck.load_limits()["limits"] == FROZEN_LIMITS
    bad = {**doc, "limits": {**doc["limits"], "max_run_s": "9"}}
    p = tmp_path / "cal.json"
    p.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="cal.json"):
        voicecheck.load_limits(p)
    bad = {**doc, "eleven_limits": {k: v for k, v in doc["eleven_limits"].items() if k != "clip_level"}}
    p.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="cal.json"):
        voicecheck.load_limits(p)


def test_normalise_is_generic_over_decimal_digits():
    assert voicecheck.normalise("১২৩") == "123"
    assert voicecheck.normalise("१२३") == "123"
    assert voicecheck.normalise("٤٥٦ x ๗") == "456 x 7"
    assert voicecheck.normalise("১২৩ ক. ২০২৬") == "123 ক 2026"


def test_narrator_cps_equal_frozen(tmp_path, monkeypatch):
    assert eleven.narrator_cps("bn") == 10.6 == eleven.CPS
    assert eleven.narrator_cps("en") == 14.0   # Magellan, the English narrator (owner, 7 Dec 2026; 60d6687)
    assert eleven.narrator_cps() == 10.6
    roster = json.loads(eleven.ROSTER.read_text("utf-8"))
    for mutate in (lambda r: r["en"]["narrator"].pop("cps"), lambda r: r["en"]["narrator"].update(cps=0),
                   lambda r: r["en"]["narrator"].update(cps=True), lambda r: r["en"].pop("narrator"),
                   lambda r: r.pop("en")):
        r = json.loads(json.dumps(roster))
        mutate(r)
        p = tmp_path / "roster-nocps.json"
        p.write_text(json.dumps(r), encoding="utf-8")
        monkeypatch.setattr(eleven, "ROSTER", p)
        with pytest.raises(ValueError, match="roster-nocps.json.*en narrator cps"):
            eleven.narrator_cps("en")
        assert eleven.narrator_cps("bn") == 10.6
    monkeypatch.setattr(eleven, "ROSTER", tmp_path / "gone.json")
    with pytest.raises(ValueError, match="gone.json"):
        eleven.narrator_cps("bn")


def test_makequote_follows_the_roster_function(tmp_path, monkeypatch):
    assert makequote._narrator_cps("en") == (14.0, "voices-elevenlabs.json en narrator cps")   # Magellan (7 Dec 2026)
    assert makequote._narrator_cps("bn")[0] == 10.6
    r = json.loads(eleven.ROSTER.read_text("utf-8"))
    del r["en"]["narrator"]["cps"]
    p = tmp_path / "r.json"
    p.write_text(json.dumps(r), encoding="utf-8")
    monkeypatch.setattr(eleven, "ROSTER", p)
    assert makequote._narrator_cps("en") == (eleven.CPS, "eleven.CPS")      # no cps in the roster: the fallback


def test_split_takes_default_cps_per_language(monkeypatch):
    args = cli._parser().parse_args(["split-takes", "film-01", "--root", "x"])
    assert args.cps is None                         # resolved per root language, not typed in the parser
    seen = []

    class Stop(Exception):
        pass

    def fake_inputs(root):
        return {}, {"language": lang}, {}

    def fake_scenes(plan, target):
        raise Stop

    monkeypatch.setattr(eleven, "_root_inputs", fake_inputs)
    monkeypatch.setattr(eleven, "_film_scenes", fake_scenes)
    real = eleven.narrator_cps
    monkeypatch.setattr(eleven, "narrator_cps", lambda l: (seen.append(l), real(l))[1])
    for lang in ("bn", "en"):
        with pytest.raises(Stop):
            eleven.split_takes("r", "film-01", "o")
        assert seen[-1] == lang
    seen.clear()
    with pytest.raises(Stop):
        eleven.split_takes("r", "film-01", "o", cps=9.0)      # an explicit --cps is used as given
    assert seen == []
