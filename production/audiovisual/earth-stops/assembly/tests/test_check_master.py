import json
import struct
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import assemble as A  # noqa: E402
import check_master as C  # noqa: E402
import plan as P  # noqa: E402


def box(typ, payload=b""):
    return struct.pack(">I4s", 8 + len(payload), typ) + payload


def test_faststart_atoms():
    fast = C.top_level_atoms(box(b"ftyp", b"x" * 8) + box(b"moov", b"y" * 20) + box(b"mdat", b"z" * 50))
    slow = C.top_level_atoms(box(b"ftyp", b"x" * 8) + box(b"mdat", b"z" * 50) + box(b"moov", b"y" * 20))
    assert [a[0] for a in fast] == ["ftyp", "moov", "mdat"] and C.is_faststart(fast)
    assert not C.is_faststart(slow)
    assert not C.is_faststart(C.top_level_atoms(box(b"ftyp") + box(b"mdat")))


def test_static_runs_and_flags():
    step = [0, 0.5, 0, 0, 0, 0.2, 0, 0, 0, 0, 0]
    win = [0] * 11
    fl = C.change_flags(step, win, 0.1, 0.5)
    assert fl == [True, True, False, False, False, True, False, False, False, False, False]
    assert C.static_runs(fl) == [(2, 3), (6, 5)]
    assert C.static_runs(fl, 4) == [(6, 5)]
    # a slow drift: tiny steps, but the window difference catches it
    fl = C.change_flags([0, .05, .05, .05, .05], [0, 0, 0, .6, .6], 0.1, 0.5)
    assert fl == [True, False, False, True, True]
    assert C.static_runs([True, True]) == [] and C.static_runs([False] * 3) == [(0, 3)]


def test_diffs_on_synthetic_frames():
    f = np.zeros((30, 90, 160), np.uint8)
    f[10:] = 40          # a cut at frame 10
    step, win = C.diffs(f, 12)
    assert step[10] == 40 and step[9] == 0 and step[11] == 0
    assert win[12] == 40 and win[22] == 0 and win[11] == 0      # win[i] compares with i-12: frame 12 against 0
    assert win[21] == 40 and win[22] == 0


def test_static_interval_exactly_six_seconds_is_allowed():
    n = 24 * 12
    fl = [True] + [False] * (24 * 6) + [True] + [False] * (24 * 6 + 1) + [True] * 3
    runs = C.static_runs(fl, 24 * 6 + 1)
    assert runs == [(24 * 6 + 2, 24 * 6 + 1)]


def test_overlapping_shots_and_tc():
    t = P.load_timing()
    s2 = t["shots"][1]
    assert C.overlapping_shots(t, s2["start_frame"], s2["frames"]) == [2]
    assert C.overlapping_shots(t, s2["start_frame"] - 1, 3) == [1, 2]
    assert C.tc(24 * 61 + 12) == "1:01.50"


def test_boundary_report():
    t = P.load_timing()
    step = np.zeros(t["totals"]["master_frames"], np.float32)
    step[t["shots"][3]["start_frame"]] = 5.0
    br = C.boundary_report(t, step, 0.1)
    assert len(br) == 64
    vis = [b[0] for b in br if b[3]]
    assert vis == [4]


def test_plate_share_matches_timing_report():
    t, p = P.load_timing(), P.load_plan()
    r = C.plate_share_report(t, p)
    assert r["counted_frames"] == 5511 and r["master_frames"] == 12738
    assert abs(r["share"] - 0.4326) < 1e-4 and r["pass"]
    assert 49 not in r["shots_counted"] and 50 not in r["shots_counted"]      # the plan's own 'no': planet under a third of the frame
    assert 1 in r["shots_counted"] and 65 not in r["shots_counted"]
    r2 = C.plate_share_report(t, p, exclude=[34])
    frames34 = next(s["frames"] for s in t["shots"] if s["shot"] == 34)
    assert r2["counted_frames"] == 5511 - frames34 and 34 not in r2["shots_counted"]


def test_plate_share_fails_below_35_percent():
    t, p = P.load_timing(), P.load_plan()
    few = {k: dict(v, counts="no") for k, v in p.items()}
    for k in (1, 2, 3):
        few[k]["counts"] = "yes"
    assert not C.plate_share_report(t, few)["pass"]


def test_plan_parse():
    p = P.load_plan()
    assert len(p) == 65 and p[1]["mode"] == "P" and p[6]["mode"] == "V" and p[20]["mode"] == "C"
    assert p[49]["counts"] == "no" and p[1]["plate"].startswith("MV-1")


def test_r_f4_rows():
    v = {"width": 1920, "height": 1080, "codec_name": "h264", "profile": "High", "pix_fmt": "yuv420p", "r_frame_rate": "24/1"}
    a = {"codec_name": "aac", "sample_rate": "48000"}
    atoms = [("ftyp", 0, 32), ("moov", 32, 100), ("mdat", 132, 1000)]
    assert all(ok for _, ok, _ in C.r_f4_rows({"video": v, "audio": a}, atoms))
    bad = dict(v, width=1280, height=720)
    rows = dict((n, ok) for n, ok, _ in C.r_f4_rows({"video": bad, "audio": a}, atoms))
    assert not rows["size >= 1920x1080"] and rows["16:9"]
    rows = dict((n, ok) for n, ok, _ in C.r_f4_rows({"video": dict(v, height=1000), "audio": a}, atoms))
    assert not rows["16:9"]
    rows = dict((n, ok) for n, ok, _ in C.r_f4_rows({"video": v, "audio": dict(a, sample_rate="44100")}, atoms))
    assert not rows["audio 48 kHz"]
    rows = dict((n, ok) for n, ok, _ in C.r_f4_rows({"video": v, "audio": a}, [("ftyp", 0, 8), ("mdat", 8, 9), ("moov", 17, 9)]))
    assert not rows["faststart (moov before mdat)"]


def test_validate_refuses_each_fault():
    t = P.load_timing()
    want = {s["shot"]: s["frames"] for s in t["shots"]}
    good = {n: {"frames": f, "width": 1920, "height": 1080, "fps": 24.0, "codec": "h264"} for n, f in want.items()}
    clips = {n: Path(f"shot-{n:02d}.mp4") for n in want}
    assert A.validate(t, clips, good, (1920, 1080)) == []
    c2 = dict(clips)
    del c2[7]
    assert any("shot 07: no clip" in x for x in A.validate(t, c2, good, (1920, 1080)))
    g = {n: dict(v) for n, v in good.items()}
    g[9]["frames"] += 1
    assert any("shot 09" in x and "+1" in x for x in A.validate(t, clips, g, (1920, 1080)))
    g = {n: dict(v) for n, v in good.items()}
    g[3]["width"], g[3]["height"] = 1280, 720
    assert any("shot 03" in x and "1280x720" in x for x in A.validate(t, clips, g, (1920, 1080)))
    g = {n: dict(v) for n, v in good.items()}
    g[4]["fps"] = 25.0
    assert any("shot 04" in x and "fps" in x for x in A.validate(t, clips, g, (1920, 1080)))
    c3 = dict(clips)
    c3[66] = Path("shot-66.mp4")
    g = dict(good)
    g[66] = good[1]
    assert any("shot 66" in x for x in A.validate(t, c3, g, (1920, 1080)))


def test_audio_rules_and_names(tmp_path):
    ok = {"has_audio": True, "duration": 530.75}
    assert A.audio_problem(ok, 530.75, False) is None
    assert A.audio_problem({"has_audio": True, "duration": 521.2}, 530.75, False)
    assert A.audio_problem({"has_audio": True, "duration": 521.2}, 530.75, True) is None
    assert A.audio_problem({"has_audio": True, "duration": 540.0}, 530.75, True)
    assert A.audio_problem({"has_audio": False, "duration": 0}, 530.75, True)
    for nm in ("shot-01.mp4", "02.mp4", "shot-03-finished.mp4", "notes.txt"):
        (tmp_path / nm).write_bytes(b"")
    assert sorted(A.find_clips(tmp_path)) == [1, 2, 3]
    (tmp_path / "shot-01-finished.mp4").write_bytes(b"")
    try:
        A.find_clips(tmp_path)
        assert False
    except ValueError:
        pass


def test_timing_loader_checks_continuity(tmp_path):
    d = json.loads(P.TIMING.read_text())
    d["shots"][5]["start_frame"] += 1
    f = tmp_path / "t.json"
    f.write_text(json.dumps(d))
    try:
        P.load_timing(f)
        assert False
    except ValueError:
        pass


def test_build_command_flags():
    cmd = A.build_command("l.txt", "a.wav", "o.mp4", (1920, 1080), "medium", 16, 2, 530.75)
    s = " ".join(cmd)
    for x in ("libx264", "-profile:v high", "yuv420p", "+faststart", "-ar 48000", "-c:a aac", "-r 24", "-threads 2"):
        assert x in s
