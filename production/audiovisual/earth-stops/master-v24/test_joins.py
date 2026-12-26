#!/usr/bin/env python3
"""Offline checks of the join gate, the moved shot 65 pin and the inputs version 8 takes unchanged. No media is decoded."""
import hashlib
import json
from pathlib import Path

import joins as J

V = Path(__file__).resolve().parent
E = V.parent
NEW65 = "225c2c1e301ef1f3855b7ee6d32678227156fe6f08f5fce44bb2ff5b5db92fab"


def film(**redrawn):
    """64 and 65 and their neighbour; a keyword s64="b" gives shot 64 another sha256."""
    return {n: (None, redrawn.get(f"s{n}", "a"), 10) for n in (63, 64, 65)}


def record(sha65):
    return {"sources": [{"role": "hold_frame_of", "sha256": sha65}]}


def register(clips, base, end="e"):
    return {"joins": [{"from": m, "to": n, "from_sha256": clips[m][1], "to_sha256": end if n == J.END else clips[n][1]}
                      for m, n in J.cuts(clips, base) + [(65, J.END)]]}


def test_every_cut_that_touches_a_redrawn_shot_needs_a_row():
    base, clips = film(), film(s64="b")
    assert J.cuts(clips, base) == [(63, 64), (64, 65)]
    assert J.problems(clips, base, register(clips, base), "e", record("a")) == []
    assert len(J.problems(clips, base, {}, "e", record("a"))) == 3


def test_a_join_checked_with_a_superseded_clip_is_refused():
    base = film()
    was, now = film(s65="b"), film(s64="c", s65="b")          # shot 64 redrawn after shot 65 was checked against it
    bad = J.problems(now, base, register(was, base), "e", record("b"))
    assert any("64 to 65" in line for line in bad)


def test_an_end_sequence_holding_a_superseded_card_is_refused():
    base, clips = film(), film(s65="b")
    bad = J.problems(clips, base, register(clips, base), "e", record("a"))
    assert bad == ["the end sequence holds a superseded clip of shot 65: rebuild it (master-v24d/end_v13.py) and pin it"]
    assert J.problems(clips, base, register(clips, base, end="old"), "e", record("b"))      # another end sequence file


def test_a_continuous_cut_that_got_worse_is_what_the_write_step_refuses():
    assert J.worse([2.7, 1.3], [6.0, 4.0]) and J.worse([9.6, 4.5], [9.6, 6.0])
    assert not J.worse([9.6, 4.6], [4.1, 0.4]) and not J.worse([43.2, 39.5], [60.0, 50.0])


def test_the_pins_of_shot_65_and_the_end_sequence_agree():
    path, sha, rec = J.end_pin()
    assert f'SHOT65 = "{NEW65}"' in (V / "run_master.py").read_text()
    assert [s["sha256"] for s in rec["sources"] if s["role"] == "hold_frame_of"] == [NEW65]
    assert rec["output"]["sha256"] == sha and rec["output"]["frames"] == 456


def test_narration_sound_captions_timing_and_frames_are_version_8s():
    now, was = (json.loads((d / "inputs/build-inputs.json").read_text())["files"] for d in (V, E / "master-v23"))
    for key in ("description", "timing", "watermark_lockup"):
        assert now[key] == was[key]
        assert hashlib.sha256((E / now[key]["path"]).read_bytes()).hexdigest() == now[key]["sha256"]
    assert (V / "inputs/captions.sha256").read_bytes() == (E / "master-v23/inputs/captions.sha256").read_bytes()
    pins = lambda d: [line.split("#")[0].strip() for line in (d / "run_master.py").read_text().splitlines()
                      if line.startswith(("B.MIX", "SRT =", "TRIM ="))]
    assert pins(V) == pins(E / "master-v23")
    assert (V / "join_end.py").read_bytes() == (E / "master-v23/join_end.py").read_bytes()
    assert '"$frames" = 13323' in (V / "release_build.sh").read_text()


def test_the_rows_copied_from_version_8_are_the_clips_its_edit_list_read():
    rows = json.loads((E / "master-v23/inputs/picture-fixes.json").read_text())["rows"]
    base = J.base_clips()
    assert len(base) == 65 and all(base[r["shot"]][1] == r["sha256"] for r in rows)
