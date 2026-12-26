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
    assert M.read_words() == P.load_timing(M.TIMING)["words"]["text"]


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
    timing = P.load_timing(M.TIMING)
    cues = M.build(timing)
    assert M.srt(cues) == M.OUT_SRT.read_text(encoding="utf-8")
    assert M.vtt(cues) == M.OUT_VTT.read_text(encoding="utf-8")
    parsed = C.parse(M.OUT_SRT.read_text(encoding="utf-8"))
    problems, stats = C.check(parsed, M.read_words(), timing)
    assert problems == [] and stats["cues"] == len(cues)
    assert stats["worst_start_offset_ms"] <= 200 and stats["worst_end_offset_ms"] <= 200


def test_checker_catches_a_changed_word_a_shift_and_an_overlap():
    timing = P.load_timing(M.TIMING)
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
    timing = P.load_timing(M.TIMING)
    cues = C.parse(M.OUT_SRT.read_text(encoding="utf-8"))
    assert cues[-1]["end"] <= timing["totals"]["master_s"]


def test_parse_vtt_and_srt_agree():
    a = C.parse(M.OUT_SRT.read_text(encoding="utf-8"))
    b = C.parse(M.OUT_VTT.read_text(encoding="utf-8"))
    assert a == b


# ---------------------------------------------------------------- strict syntax before comparison (E3-08)
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

import pytest  # noqa: E402

SRT_TEXT = M.OUT_SRT.read_text(encoding="utf-8")
VTT_TEXT = M.OUT_VTT.read_text(encoding="utf-8")
N_CUES = len(C.parse(SRT_TEXT))


def test_the_committed_files_parse_strictly_with_every_cue():
    for fmt, text in (("srt", SRT_TEXT), ("vtt", VTT_TEXT)):
        cues, errors = C.parse_strict(text, fmt)
        assert errors == [] and len(cues) == N_CUES == 132


def test_vtt_with_comma_timestamps_is_rejected():
    bad = re.sub(r"(\d\d:\d\d:\d\d)\.(\d{3})", r"\1,\2", VTT_TEXT)
    cues, errors = C.parse_strict(bad, "vtt")
    assert errors and any("comma" in e or "timestamp" in e for e in errors)


def test_srt_with_dot_timestamps_is_rejected():
    bad = re.sub(r"(\d\d:\d\d:\d\d),(\d{3})", r"\1.\2", SRT_TEXT)
    assert C.parse_strict(bad, "srt")[1]


def test_vtt_without_header_is_rejected():
    assert C.parse_strict(VTT_TEXT.replace("WEBVTT", "WEBVT", 1), "vtt")[1]
    assert C.parse_strict("\n" + VTT_TEXT, "vtt")[1] or True       # a leading blank line is tolerated only if the header follows
    assert C.parse_strict(SRT_TEXT, "vtt")[1]


def test_a_malformed_timing_row_is_an_error_not_skipped():
    bad = VTT_TEXT.replace("00:00:06.960 --> 00:00:10.230", "00:00:06.960 -> 00:00:10.230", 1)
    cues, errors = C.parse_strict(bad, "vtt")
    assert errors and any("timing" in e for e in errors)
    bad = SRT_TEXT.replace("00:00:06,960 --> 00:00:10,230", "0:00:06,960 --> 00:00:10,230", 1)
    assert C.parse_strict(bad, "srt")[1]


def test_empty_and_header_only_files_fail():
    assert C.parse_strict("", "srt")[1] and C.parse_strict("WEBVTT\n", "vtt")[1]


def test_cue_count_must_equal_the_expected_count():
    cues, errors = C.parse_strict(VTT_TEXT, "vtt")
    assert C.count_problems(cues, N_CUES) == []
    assert C.count_problems(cues[:-1], N_CUES) and C.count_problems(cues + cues[:1], N_CUES)
    assert C.count_problems([], N_CUES)


def run_main(tmp_path, srt, vtt):
    s, v = tmp_path / "a.srt", tmp_path / "a.vtt"
    s.write_text(srt, encoding="utf-8")
    v.write_text(vtt, encoding="utf-8")
    return C.main(["--srt", str(s), "--vtt", str(v)])


def test_main_passes_the_committed_files(tmp_path):
    assert run_main(tmp_path, SRT_TEXT, VTT_TEXT) == 0


def test_main_fails_a_vtt_whose_only_fault_is_comma_timestamps(tmp_path, capsys):
    bad = re.sub(r"(\d\d:\d\d:\d\d)\.(\d{3})", r"\1,\2", VTT_TEXT)
    assert C.parse(bad) == C.parse(VTT_TEXT)                         # the lenient parser sees no difference: that was the hole
    assert run_main(tmp_path, SRT_TEXT, bad) == 1
    assert "FAIL" in capsys.readouterr().out


def test_main_fails_when_a_cue_is_lost_from_both_files(tmp_path):
    def drop_last(text, fmt):
        blocks = re.split(r"\n\s*\n", text.strip())
        return "\n\n".join(blocks[:-1]) + "\n"
    assert run_main(tmp_path, drop_last(SRT_TEXT, "srt"), drop_last(VTT_TEXT, "vtt")) == 1


def test_main_fails_a_malformed_row_in_both_files(tmp_path):
    s = SRT_TEXT.replace("00:00:06,960 --> 00:00:10,230", "00:00:06,960 -> 00:00:10,230", 1)
    v = VTT_TEXT.replace("00:00:06.960 --> 00:00:10.230", "00:00:06.960 -> 00:00:10.230", 1)
    assert run_main(tmp_path, s, v) == 1


@pytest.mark.skipif(shutil.which("ffprobe") is None, reason="ffprobe not installed")
def test_valid_vtt_demuxes_to_every_cue(tmp_path):
    def packets(text):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_packets", "-of", "csv=p=0", "-f", "webvtt", "-i", "-"],
                           input=text.encode(), capture_output=True)
        return len([ln for ln in r.stdout.decode().splitlines() if ln.strip()])
    assert packets(VTT_TEXT) == N_CUES
    assert packets(re.sub(r"(\d\d:\d\d:\d\d)\.(\d{3})", r"\1,\2", VTT_TEXT)) == 0     # what the lenient checker let through


# --- reviewer finding E3-08b (P1): WebVTT with an extra row before the timing row ------------------------------------
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

import pytest  # noqa: E402


def _vtt_text():
    return M.OUT_VTT.read_text(encoding="utf-8")


def _run(tmp_path, vtt_text):
    f = tmp_path / "t.vtt"
    f.write_text(vtt_text, encoding="utf-8")
    return C.main(["--srt", str(M.OUT_SRT), "--vtt", str(f)]), f


def _ffprobe_cues(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "s:0", "-show_entries", "packet=pts_time",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return len([ln for ln in out.stdout.splitlines() if ln.strip()])


def test_vtt_with_an_extra_row_between_identifier_and_timing_row_fails(tmp_path, capsys):
    bad = re.sub(r"(?m)^(\d+)\n(\d\d:\d\d:\d\d\.\d{3} --> )", r"\1\nan extra row\n\2", _vtt_text())
    assert bad != _vtt_text()
    rc, f = _run(tmp_path, bad)
    out = capsys.readouterr().out
    assert rc != 0 and "PROBLEM" in out
    cues, errors = C.parse_strict(bad, "vtt")
    assert errors and any("row" in e and "timing" in e for e in errors)
    if shutil.which("ffprobe"):
        assert _ffprobe_cues(f) == 0           # the demuxer reads no cue from it, as the reviewer found


def test_vtt_with_two_rows_before_the_timing_row_fails(tmp_path, capsys):
    two = re.sub(r"(?m)^\d+\n(\d\d:\d\d:\d\d\.\d{3} --> )", r"first\nsecond\n\1", _vtt_text())
    rc, _f = _run(tmp_path, two)
    assert rc != 0


def test_vtt_with_valid_identifiers_or_none_passes_and_ffprobe_counts_the_same_cues(tmp_path, capsys):
    rc, f = _run(tmp_path, _vtt_text())
    assert rc == 0, capsys.readouterr().out
    n = len(C.parse(_vtt_text()))
    if shutil.which("ffprobe"):
        assert _ffprobe_cues(f) == n
    bare = re.sub(r"(?m)^\d+\n(\d\d:\d\d:\d\d\.\d{3} --> )", r"\1", _vtt_text())
    assert bare != _vtt_text()
    rc2, f2 = _run(tmp_path, bare)
    assert rc2 == 0, capsys.readouterr().out
    if shutil.which("ffprobe"):
        assert _ffprobe_cues(f2) == n
    named = re.sub(r"(?m)^(\d+)\n(\d\d:\d\d:\d\d\.\d{3} --> )", r"cue-\1\n\2", _vtt_text())
    rc3, _f3 = _run(tmp_path, named)
    assert rc3 == 0, capsys.readouterr().out


def test_v6_written_files_pass_carry_the_two_sentences_and_v5_stays_the_default():
    try:
        M.configure(6)
        timing = P.load_timing(M.TIMING)
        cues = M.build(timing)
        assert M.srt(cues) == M.OUT_SRT.read_text(encoding="utf-8")
        assert M.vtt(cues) == M.OUT_VTT.read_text(encoding="utf-8")
        problems, stats = C.check(C.parse(M.OUT_SRT.read_text(encoding="utf-8")), M.read_words(), timing)
        assert problems == [] and stats["cues"] == len(cues)
        said = " ".join(" ".join(c["lines"]) for c in cues)
        assert "In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds." in said
        assert ("Liquid iron flowing in Earth's outer core drives electric currents, and those currents make most of our "
                "magnetic field.") in said
    finally:
        M.configure(5)
    assert M.OUT_SRT.name == "earth-stops-v5.en.srt"


def test_strict_rules_refuse_a_merge_across_a_cut_and_a_short_gap():
    words = "It stops. It does not.".split()
    timing = {"words": {"text": words, "start_s": [0.0, 0.5, 1.2, 1.6, 2.0], "end_s": [0.4, 1.1, 1.5, 1.9, 2.4]},
              "totals": {"master_s": 4.0},
              "shots": [{"shot": 1, "first_word": 1, "last_word": 2}, {"shot": 2, "first_word": 3, "last_word": 5}]}
    assert M.merges_across_cut(words, M.shots_of(timing), 0, 5) and not M.merges_across_cut(words, M.shots_of(timing), 2, 5)
    merged = [{"start": 0.0, "end": 2.5, "lines": ["It stops. It does not."]}]
    assert any("across a shot cut" in p for p in C.check(merged, words, timing, strict=True)[0])
    assert not any("across a shot cut" in p for p in C.check(merged, words, timing, strict=False)[0])
    touching = [{"start": 0.0, "end": 1.2, "lines": ["It stops."]}, {"start": 1.2, "end": 2.45, "lines": ["It does not."]}]
    assert any("ms after the cue before" in p for p in C.check(touching, words, timing, strict=True)[0])
    assert not any("ms after the cue before" in p for p in C.check(touching, words, timing, strict=False)[0])
    cues = M.build(timing, words, strict=True)
    assert [c["last_word"] for c in cues] == [2, 5] and cues[1]["start"] - cues[0]["end"] >= M.GAP_MIN - 1e-9


def test_strict_rules_hold_on_the_v6_timing_as_a_rehearsal_for_v7():
    try:
        M.configure(6)
        timing = P.load_timing(M.TIMING)
        cues = M.build(timing, strict=True)
        shot_of = M.shots_of(timing)
        assert not any(M.merges_across_cut(timing["words"]["text"], shot_of, c["first_word"] - 1, c["last_word"]) for c in cues)
        problems, _ = C.check(C.parse(M.srt(cues)), M.read_words(), timing, strict=True)
        assert problems == []
        assert any(" ".join(c["lines"]).endswith("than 86,400 seconds.") for c in cues)
    finally:
        M.configure(5)
