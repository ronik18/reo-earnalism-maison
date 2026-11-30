"""eav.scenevoice: scene voices cut from the owner-approved Parler (Listen) track."""
import numpy as np
import pytest

from eav import scenevoice

RATE = 24000
ROOM = {"dbfs": -62.0, "fade_ms": 10, "smooth_ms": 0.5}


def _scenes():
    s1 = {"scene_id": "f01s001", "text": "Ek dui tin. Char panch."}
    s2 = {"scene_id": "f01s002", "text": "Chhoy saat aat.\n\nNoy dosh egaro baro."}
    units = [
        {"unit_key": "f01s001-001", "text": "Ek dui tin."},
        {"unit_key": "f01s001-002", "text": "Char panch."},
        {"unit_key": "f01s002-001", "text": "Chhoy saat aat."},
        {"unit_key": "f01s002-002", "text": "Noy dosh"},
        {"unit_key": "f01s002-003", "text": "egaro baro."},
    ]
    return s1, s2, units


def test_scene_units_tile_the_scene_text():
    s1, s2, units = _scenes()
    got = scenevoice.scene_units(s2, units)
    assert [u["unit_key"] for u in got] == ["f01s002-001", "f01s002-002", "f01s002-003"]
    assert [u["unit_key"] for u in scenevoice.scene_units(s1, units)] == ["f01s001-001", "f01s001-002"]
    bad = [dict(u) for u in units]
    bad[3]["text"] = "Noy elevenish"
    with pytest.raises(ValueError, match="do not spell"):
        scenevoice.scene_units(s2, bad)


def _track():
    """Three 'units' of 220 Hz tone with known pauses between them, plus 0.3 s of edge silence."""
    rng = np.random.default_rng(7)
    durs, gaps = (1.0, 1.5, 0.7), (0.4, 0.25)
    parts, timing, t = [np.zeros(int(0.3 * RATE), np.float32)], [], 0.3
    for i, d in enumerate(durs):
        n = int(d * RATE)
        parts.append((0.2 * rng.standard_normal(n)).astype(np.float32))
        timing.append({"unit_key": f"f01s001-{i + 1:03d}", "start": round(t, 3), "end": round(t + d, 3)})
        t += d
        if i < len(gaps):
            parts.append((0.001 * rng.standard_normal(int(gaps[i] * RATE))).astype(np.float32))
            t += gaps[i]
    parts.append(np.zeros(int(0.3 * RATE), np.float32))
    return np.concatenate(parts), timing


def test_slice_keeps_inner_samples_exactly():
    track, timing = _track()
    keys = [t["unit_key"] for t in timing]
    out, offs = scenevoice.slice_scene(track, RATE, timing, keys, ROOM, "f01s001")
    a, b = int(round(timing[0]["start"] * RATE)), int(round(timing[-1]["end"] * RATE))
    lead, tail = int(0.85 * RATE), int(2.0 * RATE)
    assert np.array_equal(out[lead:-tail], track[a:b])
    span = timing[-1]["end"] - timing[0]["start"]
    assert abs(len(out) - (span + 0.85 + 2.0) * RATE) <= 1
    assert [o["unit_key"] for o in offs] == keys
    for o, t in zip(offs, timing):
        assert o["start"] == pytest.approx(t["start"] - timing[0]["start"] + 0.85, abs=1e-6)
        assert o["end"] == pytest.approx(t["end"] - timing[0]["start"] + 0.85, abs=1e-6)
    assert out[:lead].any() and out[-tail:].any()   # room tone, never digital silence


def test_slice_is_deterministic():
    track, timing = _track()
    keys = [t["unit_key"] for t in timing]
    a, _ = scenevoice.slice_scene(track, RATE, timing, keys, ROOM, "f01s001")
    b, _ = scenevoice.slice_scene(track, RATE, timing, keys, ROOM, "f01s001")
    assert a.tobytes() == b.tobytes()
    c, _ = scenevoice.slice_scene(track, RATE, timing, keys, ROOM, "f01s009")
    lead = int(0.85 * RATE)
    assert not np.array_equal(a[:lead], c[:lead])
    assert not np.array_equal(a[-int(2.0 * RATE):], c[-int(2.0 * RATE):])



# Task 2: in-unit boundary guard and in-unit timing rows

def _words36():
    """36 two-letter words: at 0.05 s per spoken character, 3.6 s of speech."""
    return " ".join(["ab"] * 36)


def test_split_unit_at_nearest_pause():
    text = _words36()
    pos = len(" ".join(["ab"] * 23))   # after word 23: 46 of 72 spoken chars, 2.3 s of speech
    pauses = [(1.2, 1.4), (2.6, 2.8)]   # the speech-time estimate 2.3 s lies at 2.5 s on the timeline
    got = scenevoice.split_unit_at(text, pos, pauses, (0.0, 4.0))
    assert got == pytest.approx(2.7)


def test_split_unit_at_refuses_without_pause():
    text = _words36()
    pos = len(" ".join(["ab"] * 23))
    with pytest.raises(ValueError, match="no measured pause"):
        scenevoice.split_unit_at(text, pos, [(1.2, 1.4)], (0.0, 3.8))
    with pytest.raises(ValueError, match="no measured pause"):   # a pause shorter than 0.15 s never counts
        scenevoice.split_unit_at(text, pos, [(1.2, 1.4), (2.5, 2.6)], (0.0, 3.9))


def test_unit_rows_merge_unmatched_commas():
    # 15 spoken chars at 0.1 s each; a 0.3 s pause after comma 2 only (Parler does not pause at most commas)
    text = "aa bb, cc dd, ee ff"
    rows, breaths = scenevoice.unit_rows(text, 0.0, 1.8, [(1.0, 1.3)])
    assert len(rows) == 2
    assert rows[0]["text"] == "aa bb, cc dd," and "," in rows[0]["text"][:-1]
    assert rows[1]["text"] == "ee ff"
    assert (rows[0]["start"], rows[0]["end"], rows[1]["start"], rows[1]["end"]) == (0.0, 1.0, 1.3, 1.8)
    assert all(r["split"] == "pause" for r in rows)
    assert breaths == []


def test_unit_rows_breath_split_by_position():
    text = "ek dui tin char panch chhoy saat aat noy dosh"
    dur = 3.0
    mid = 0.6 * dur
    pause = (mid - 0.1, mid + 0.1)
    rows, breaths = scenevoice.unit_rows(text, 10.0, 10.0 + dur, [(10.0 + pause[0], 10.0 + pause[1])])
    assert len(rows) == 2
    assert scenevoice.shotplan._words("".join(r["text"] for r in rows)) == scenevoice.shotplan._words(text)
    assert rows[1]["split"] == "position"
    assert rows[0]["end"] == pytest.approx(10.0 + pause[0]) and rows[1]["start"] == pytest.approx(10.0 + pause[1])
    k = round(mid * len(text) / dur)
    spaces = [i for i, c in enumerate(text) if c == " "]
    assert len(rows[0]["text"]) == min(spaces, key=lambda i: abs(i - k))
    assert breaths == [(10.0 + pause[0], 10.0 + pause[1])]


def test_unit_rows_ignore_short_pause():
    text = "ek dui tin char panch chhoy saat aat noy dosh"
    rows, breaths = scenevoice.unit_rows(text, 0.0, 3.0, [(1.74, 1.86)])
    assert len(rows) == 1 and rows[0]["text"] == text and rows[0]["split"] == "pause"
    assert (rows[0]["start"], rows[0]["end"]) == (0.0, 3.0)
    assert breaths == []


# Fix round 1 (review I1): an English sentence-final "." inside a unit is a timing boundary that snaps to its pause

def _spoken(text, rate=0.06):
    return scenevoice.retime._spoken_len(text) * rate


def test_unit_rows_english_full_stop_snaps_to_its_pause():
    a, b = "The Giant was very angry indeed.", "He built a wall."
    text = f"{a} {b}"
    t1 = _spoken(a)
    pause = (t1, t1 + 0.5)
    end = pause[1] + _spoken(b)
    rows, breaths = scenevoice.unit_rows(text, 0.0, end, [pause])
    assert [r["text"] for r in rows] == [a, b]
    assert [r["split"] for r in rows] == ["pause", "pause"]
    assert (rows[0]["end"], rows[1]["start"]) == (pytest.approx(pause[0]), pytest.approx(pause[1]))
    assert breaths == []


def test_unit_rows_english_abbreviation_is_not_a_sentence_end():
    a, b = "Mr. Smith came home at last.", "He slept."
    text = f"{a} {b}"
    t1 = _spoken(a)
    pause = (t1, t1 + 0.5)
    rows, _ = scenevoice.unit_rows(text, 0.0, pause[1] + _spoken(b), [pause])
    assert [r["text"] for r in rows] == [a, b]
    assert all("।" not in r["text"] for r in rows)   # the local mark never leaks into the text
    marked, _ = scenevoice._sentence_marked(text)
    assert marked.count("।") == 2 and marked.startswith("Mr. ")
    assert scenevoice._sentence_marked("It cost 3.5 rupees... then")[0] == "It cost 3.5 rupees... then"


def test_unit_rows_bengali_danda_snaps_to_its_pause():
    a, b = "সে অনেক রাতে বাড়ি ফিরল।", "তারপর ঘুমাল।"
    text = f"{a} {b}"
    t1 = _spoken(a)
    pause = (t1, t1 + 0.6)
    rows, breaths = scenevoice.unit_rows(text, 0.0, pause[1] + _spoken(b), [pause])
    assert [r["text"] for r in rows] == [a, b]
    assert [r["split"] for r in rows] == ["pause", "pause"] and breaths == []


def test_split_unit_at_english_sentence_end():
    a, b = "The Giant was very angry indeed.", "He built a wall."
    text = f"{a} {b}"
    t1 = _spoken(a)
    got = scenevoice.split_unit_at(text, len(a), [(t1, t1 + 0.5)], (0.0, t1 + 0.5 + _spoken(b)))
    assert got == pytest.approx(t1 + 0.25)


def test_split_unit_at_refuses_mid_word():
    with pytest.raises(ValueError, match="word boundary"):
        scenevoice.split_unit_at("ab cd ef", 4, [(0.2, 0.5)], (0.0, 1.0))


def test_unit_rows_refuse_rows_that_do_not_spell_the_text():
    with pytest.raises(ValueError, match="do not spell"):
        scenevoice.unit_rows("aa bb\n***\ncc dd", 0.0, 2.0, [])


def test_unit_rows_matched_pause_and_breath_in_one_unit():
    a, b = "aa bb cc dd ee ff,", "gg hh ii jj kk ll"
    text = f"{a} {b}"
    t1 = _spoken(a, 0.1)
    p1 = (t1, t1 + 0.4)
    t2 = p1[1] + _spoken("gg hh ii", 0.1)
    p2 = (t2, t2 + 0.2)
    end = p2[1] + _spoken("jj kk ll", 0.1)
    rows, breaths = scenevoice.unit_rows(text, 0.0, end, [p1, p2])
    assert [r["split"] for r in rows] == ["pause", "pause", "position"]
    assert rows[0]["text"] == a and breaths == [p2]
    assert scenevoice.shotplan._words("".join(r["text"] for r in rows)) == scenevoice.shotplan._words(text)


def test_unit_rows_two_breaths_in_one_unit():
    text = "ek dui tin char panch chhoy saat aat noy dosh egaro baro"
    rows, breaths = scenevoice.unit_rows(text, 0.0, 6.0, [(1.9, 2.1), (3.9, 4.1)])
    assert len(rows) == 3 and len(breaths) == 2
    assert [r["split"] for r in rows] == ["pause", "position", "position"]
    assert scenevoice.shotplan._words("".join(r["text"] for r in rows)) == scenevoice.shotplan._words(text)


def test_slice_scene_refuses_missing_key_and_span_outside_track():
    track, timing = _track()
    with pytest.raises(ValueError, match="no timing"):
        scenevoice.slice_scene(track, RATE, timing, ["f01s001-009"], ROOM, "f01s001")
    with pytest.raises(ValueError, match="outside the track"):
        scenevoice.slice_scene(track[:RATE], RATE, timing, [t["unit_key"] for t in timing], ROOM, "f01s001")


def test_sentence_end_needs_a_sentence_after_it():
    """Fix round 2 (review minor 1): "no." ends a sentence; "a.m." before a lowercase word and "No. 5" do not."""
    mark = scenevoice.SENTENCE_MARK
    m, _ = scenevoice._sentence_marked("He said no. Then he left.")
    assert m == f"He said no{mark} Then he left{mark}"
    m, _ = scenevoice._sentence_marked("He woke at 7 a.m. then slept.")
    assert m == f"He woke at 7 a.m. then slept{mark}"
    m, _ = scenevoice._sentence_marked("No. 5 was red. “Why?” she asked.")
    assert m == f"No. 5 was red{mark} “Why?” she asked{mark}"


# Task 7: cut candidates and the deterministic R1 minimum

def test_cut_candidates():
    doc = {"timing": [{"start": 0.85, "end": 3.0, "text": "এক দুই।"}, {"start": 3.4, "end": 6.0, "text": "তিন চার"},
                      {"start": 6.2, "end": 8.0, "text": "পাঁচ।"}],
           "speech_end": 8.0, "length_s": 10.0}
    assert scenevoice.cut_candidates(doc) == [0.0, 3.2, 6.1, 8.3, 10.0]


def _cands(*stretches):
    """Candidates every 3 s, except the named (start, end) stretches, which have no cut inside."""
    out, t = [0.0], 0.0
    ends = dict(stretches)
    while t < 40.0 - 1e-9:
        t = ends.get(round(t, 3), round(t + 3.0, 3))
        out.append(min(round(t, 3), 40.0))
    return sorted(set(out))


def test_r1_min_uses_wan_only_where_forced():
    cands = _cands((12.0, 19.2))
    got = scenevoice.r1_min(cands, cands[-1])
    wan = [s for s in got["shots"] if s[2] == "wan"]
    assert len(wan) == 1 and wan[0][:2] == (12.0, 19.2) and wan[0][3] == 2
    assert got["wan_clips"] == 2
    assert all(e - s <= 6.0 + 1e-9 for s, e, m, _ in got["shots"] if m != "wan")
    assert got["shots"][0][0] == 0.0 and got["shots"][-1][1] == cands[-1]
    assert all(a[1] == b[0] for a, b in zip(got["shots"], got["shots"][1:]))
    length = cands[-1]
    assert any(e - s >= 4.0 and s < 0.85 * length and e > 0.70 * length for s, e, _, _ in got["shots"][1:])
    assert got["stills"] == len(got["shots"])
    assert len(got["shots"]) >= -(-length // 6)


def test_r1_min_glides_only_without_a_forced_stretch():
    cands = _cands()
    got = scenevoice.r1_min(cands, cands[-1])
    assert got["wan_clips"] == 0 and all(m == "glide" for _, _, m, _ in got["shots"])


def test_r1_min_none_when_two_forced_stretches():
    cands = _cands((3.0, 10.2), (22.2, 29.4))
    assert scenevoice.r1_min(cands, cands[-1]) is None
    assert scenevoice.r1_min(cands, cands[-1], wan_limit=2)["wan_clips"] == 4


def test_slice_scene_takes_the_track_end_rounded_past_its_last_sample():
    """thakurda smoke (read-only): the last unit's end, rounded to 1 ms, lies one sample past the track's end."""
    track, timing = _track()
    keys = [t["unit_key"] for t in timing]
    b = int(round(timing[-1]["end"] * RATE))
    out, _ = scenevoice.slice_scene(track[:b - 1], RATE, timing, keys, ROOM, "f01s001")
    a = int(round(timing[0]["start"] * RATE))
    assert np.array_equal(out[int(0.85 * RATE):-int(2.0 * RATE)], track[a:b - 1])
    with pytest.raises(ValueError, match="outside the track"):   # more than half a millisecond short is refused
        scenevoice.slice_scene(track[:b - RATE // 1000 - 1], RATE, timing, keys, ROOM, "f01s001")


def test_unit_rows_ignore_the_takes_own_edge_silence():
    """thakurda smoke (read-only): a measured silence that runs into the unit's end (or from its start) is the take's
    own padding, never a breath inside it (it left a 0.1 ms row "আছে?")."""
    text = "শশি ভাল আছে?"
    rows, breaths = scenevoice.unit_rows(text, 61.55, 62.911, [(62.6557, 62.9109)])
    assert len(rows) == 1 and rows[0]["text"] == text and breaths == []
    rows, breaths = scenevoice.unit_rows(text, 61.55, 62.911, [(61.551, 61.8)])
    assert len(rows) == 1 and breaths == []
