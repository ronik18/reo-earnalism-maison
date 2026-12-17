import copy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "assembly"))
import check_captions as C  # noqa: E402
import make_captions as M  # noqa: E402
import plan as P  # noqa: E402


def test_script_equals_timing_words():
    assert M.read_words() == P.load_timing()["words"]["text"]


def test_no_break_inside_number_with_unit_or_fixed_phrase():
    w = "at 1,674 kilometres an hour".split()
    assert M.break_cost(w, 1) is None          # 1,674 | kilometres
    w = "Newton's first law says".split()
    assert M.break_cost(w, 0) is None and M.break_cost(w, 1) is None
    w = "from about minus 178 to plus 117 degrees".split()
    assert M.break_cost(w, 3) is None          # minus | 178
    assert M.break_cost("It ends. Then".split(), 1) == 0.0


def test_wrap_limits():
    two = M.wrap("Stand on the equator and you are moving east at about 1,674 kilometres".split())
    assert len(two) == 2 and all(len(x) <= 42 for x in two)
    assert M.wrap(("word " * 30).split()) is None
    assert M.wrap(["Hi."]) == ["Hi."]


def test_segment_respects_duration_and_chars():
    words = ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen. " * 3).split()
    start = [i * 0.4 for i in range(len(words))]
    end = [s + 0.3 for s in start]
    rs = M.segment(words, start, end)
    assert rs[0][0] == 0 and rs[-1][1] == len(words)
    assert all(a[1] == b[0] for a, b in zip(rs, rs[1:]))
    for i, j in rs:
        assert end[j - 1] - start[i] <= M.DUR_MAX
        assert M.wrap(words[i:j]) is not None


def test_timestamps():
    assert M.ts(3661.5) == "01:01:01,500" and M.ts(0.0, False) == "00:00:00.000"


def test_written_files_pass_and_are_current():
    timing = P.load_timing()
    cues = M.build(timing)
    assert M.srt(cues) == M.OUT_SRT.read_text(encoding="utf-8")
    assert M.vtt(cues) == M.OUT_VTT.read_text(encoding="utf-8")
    parsed = C.parse(M.OUT_SRT.read_text(encoding="utf-8"))
    problems, stats = C.check(parsed, M.read_words(), timing)
    assert problems == [] and stats["cues"] == len(cues)
    assert stats["worst_start_offset_ms"] <= 200 and stats["worst_end_offset_ms"] <= 200


def test_checker_catches_a_changed_word_a_shift_and_an_overlap():
    timing = P.load_timing()
    words = M.read_words()
    cues = C.parse(M.OUT_SRT.read_text(encoding="utf-8"))
    bad = copy.deepcopy(cues)
    bad[5]["lines"][0] = bad[5]["lines"][0].replace(" ", " not ", 1)
    assert any("differs from the script" in p for p in C.check(bad, words, timing)[0])
    bad = copy.deepcopy(cues)
    for c in bad[10:]:
        c["start"] += 0.3
        c["end"] += 0.3
    assert any("from its first word" in p for p in C.check(bad, words, timing)[0])
    bad = copy.deepcopy(cues)
    bad[3]["end"] = bad[4]["start"] + 0.1
    assert any("overlaps" in p for p in C.check(bad, words, timing)[0])
    bad = copy.deepcopy(cues)
    bad[2]["end"] = bad[2]["start"] + 0.5
    assert any("duration" in p for p in C.check(bad, words, timing)[0])
    bad = copy.deepcopy(cues)
    bad[1]["lines"] = ["x" * 43]
    assert any("43 characters" in p for p in C.check(bad, words, timing)[0])


def test_last_cue_inside_master():
    timing = P.load_timing()
    cues = C.parse(M.OUT_SRT.read_text(encoding="utf-8"))
    assert cues[-1]["end"] <= timing["totals"]["master_s"]


def test_parse_vtt_and_srt_agree():
    a = C.parse(M.OUT_SRT.read_text(encoding="utf-8"))
    b = C.parse(M.OUT_VTT.read_text(encoding="utf-8"))
    assert a == b
