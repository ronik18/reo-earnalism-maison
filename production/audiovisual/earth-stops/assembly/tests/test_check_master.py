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
    assert r["counted_frames"] == 5515 and r["master_frames"] == 12854
    assert abs(r["share"] - 0.4290) < 1e-4 and r["pass"]
    assert 49 not in r["shots_counted"] and 50 not in r["shots_counted"]      # the plan's own 'no': planet under a third of the frame
    assert 1 in r["shots_counted"] and 65 not in r["shots_counted"]
    r2 = C.plate_share_report(t, p, exclude=[34])
    frames34 = next(s["frames"] for s in t["shots"] if s["shot"] == 34)
    assert r2["counted_frames"] == 5515 - frames34 and 34 not in r2["shots_counted"]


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


def test_audio_rules_and_names(tmp_path):
    ok = {"has_audio": True, "duration": 530.75}
    assert A.audio_problem(ok, 530.75, False) is None
    assert A.audio_problem({"has_audio": True, "duration": 521.2}, 530.75, False)
    assert A.audio_problem({"has_audio": True, "duration": 521.2}, 530.75, True) is None
    assert A.audio_problem({"has_audio": True, "duration": 540.0}, 530.75, True)
    assert A.audio_problem({"has_audio": False, "duration": 0}, 530.75, True)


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


# ---------------------------------------------------------------- the decoder's own success (E3-07)
# Popen and ffprobe are replaced and the decoded picture is shrunk (SMALL = 4x2), so no media file and no ffmpeg run.
import io  # noqa: E402

import pytest  # noqa: E402

TINY = (4, 2)
FRAME_BYTES = TINY[0] * TINY[1]


class FakePopen:
    def __init__(self, data, returncode=0):
        self.stdout = io.BytesIO(data)
        self.returncode = returncode

    def wait(self):
        return self.returncode


def frames_bytes(n):
    """n distinct tiny frames: every frame differs from the one before, so no static interval and every shot start is visible."""
    return b"".join(bytes([(i % 2) * 120]) * FRAME_BYTES for i in range(n))


@pytest.fixture
def tiny(monkeypatch):
    monkeypatch.setattr(C, "SMALL", TINY)
    return P.load_timing()["totals"]["master_frames"]


def fake_decoder(monkeypatch, data, returncode=0):
    monkeypatch.setattr(C.subprocess, "Popen", lambda cmd, **k: FakePopen(data, returncode))


def test_decoder_exit_status_is_checked(tiny, monkeypatch):
    fake_decoder(monkeypatch, frames_bytes(10), returncode=1)
    with pytest.raises(C.DecodeError, match="exit"):
        C.decode_small("m.mp4")


def test_empty_decode_with_exit_zero_is_an_error(tiny, monkeypatch):
    fake_decoder(monkeypatch, b"", returncode=0)
    with pytest.raises(C.DecodeError, match="no frames"):
        C.decode_small("m.mp4")


def test_trailing_partial_frame_is_an_error(tiny, monkeypatch):
    fake_decoder(monkeypatch, frames_bytes(10) + b"\x00" * (FRAME_BYTES - 1), returncode=0)
    with pytest.raises(C.DecodeError, match="partial"):
        C.decode_small("m.mp4")


def test_whole_frame_decode_is_returned(tiny, monkeypatch):
    fake_decoder(monkeypatch, frames_bytes(10))
    assert C.decode_small("m.mp4").shape == (10, TINY[1], TINY[0])


GOOD_INFO = {"video": {"width": 1920, "height": 1080, "codec_name": "h264", "profile": "High", "pix_fmt": "yuv420p", "r_frame_rate": "24/1"},
             "audio": {"codec_name": "aac", "sample_rate": "48000", "duration": "530.75"}, "duration": 530.75}


def run_main(monkeypatch, tmp_path, data, returncode=0, probe_frames=None):
    (tmp_path / "m.sidecar.json").write_text(json.dumps({"release_master": True, "stamp": None}))
    t = P.load_timing()
    mf = t["totals"]["master_frames"]
    monkeypatch.setattr(C, "ffprobe", lambda path: dict(GOOD_INFO, frames=mf if probe_frames is None else probe_frames))
    monkeypatch.setattr(C, "read_atoms", lambda path: [("ftyp", 0, 8), ("moov", 8, 8), ("mdat", 16, 8)])
    monkeypatch.setattr(P, "sha256", lambda path: "0" * 64)
    fake_decoder(monkeypatch, data, returncode)
    rep = tmp_path / "report.json"
    rc = C.main([str(tmp_path / "m.mp4"), "--report", str(rep)])
    return rc, json.loads(rep.read_text())


def test_main_fails_when_the_decoder_exits_nonzero_even_with_all_frames(tiny, monkeypatch, tmp_path):
    rc, rep = run_main(monkeypatch, tmp_path, frames_bytes(tiny), returncode=1)
    assert rc == 1 and rep["all_pass"] is False and rep["decode"]["pass"] is False


def test_main_fails_on_empty_decode_with_a_good_probe(tiny, monkeypatch, tmp_path):
    rc, rep = run_main(monkeypatch, tmp_path, b"", returncode=0)
    assert rc == 1 and rep["all_pass"] is False


def test_main_fails_on_a_partial_decode_of_whole_frames(tiny, monkeypatch, tmp_path):
    rc, rep = run_main(monkeypatch, tmp_path, frames_bytes(tiny - 1))
    assert rc == 1 and rep["all_pass"] is False
    assert rep["decode"]["found"] == tiny - 1 and rep["decode"]["expected"] == tiny


def test_main_fails_on_one_extra_frame(tiny, monkeypatch, tmp_path):
    rc, rep = run_main(monkeypatch, tmp_path, frames_bytes(tiny + 1))
    assert rc == 1 and rep["all_pass"] is False


def test_main_fails_on_a_trailing_partial_frame(tiny, monkeypatch, tmp_path):
    rc, rep = run_main(monkeypatch, tmp_path, frames_bytes(tiny) + b"\x00" * 3)
    assert rc == 1 and rep["all_pass"] is False


def test_main_expected_count_comes_from_the_timing_file_not_a_constant(tiny, monkeypatch, tmp_path):
    rc, rep = run_main(monkeypatch, tmp_path, frames_bytes(tiny))
    assert rep["decode"]["expected"] == P.load_timing()["totals"]["master_frames"] == 12854


def test_main_passes_a_complete_decodable_fixture(tiny, monkeypatch, tmp_path):
    rc, rep = run_main(monkeypatch, tmp_path, frames_bytes(tiny))
    assert rep["decode"]["pass"] is True and rep["R-D1"]["count"] == 0
    assert rc == 0 and rep["all_pass"] is True


# ---- the sidecar's not-a-release-master stamp ----------------------------------------------------------------------------------

def side_for(tmp_path, content):
    m = tmp_path / "m.mp4"
    (tmp_path / "m.sidecar.json").write_text(content if isinstance(content, str) else json.dumps(content))
    return m


def test_check_master_refuses_a_file_whose_sidecar_says_rehearsal(tmp_path, capsys):
    m = side_for(tmp_path, {"release_master": False, "stamp": "REHEARSAL, NOT A RELEASE MASTER: a flow check"})
    rep = tmp_path / "r.json"
    assert C.main([str(m), "--report", str(rep)]) == 1
    assert "REFUSED:" in capsys.readouterr().out
    d = json.loads(rep.read_text())
    assert d["all_pass"] is False and "not a release master" in d["refused"] and "REHEARSAL" in d["refused"]


def test_check_master_refuses_the_unreviewed_override_stamp_and_a_sidecar_without_a_statement(tmp_path):
    m = side_for(tmp_path, {"release_master": False, "stamp": "NOT A RELEASE MASTER: built with --allow-unreviewed-clips"})
    assert "allow-unreviewed-clips" in C.sidecar_refusal(m)
    m = side_for(tmp_path, {"master": {}})
    assert "no release_master statement" in C.sidecar_refusal(m)
    m = side_for(tmp_path, "{broken")
    assert "not readable JSON" in C.sidecar_refusal(m)


def test_check_master_does_not_refuse_a_release_master_sidecar(tmp_path):
    m = side_for(tmp_path, {"release_master": True, "stamp": None})
    assert C.sidecar_refusal(m) is None


def test_check_master_refuses_a_file_with_no_sidecar(tmp_path, capsys):
    rep = tmp_path / "r.json"
    assert C.sidecar_refusal(tmp_path / "other.mp4") == "no sidecar beside the file (other.sidecar.json): it cannot be shown to be a release master"
    assert C.main([str(tmp_path / "other.mp4"), "--report", str(rep)]) == 1
    assert "no sidecar beside the file" in capsys.readouterr().out
    d = json.loads(rep.read_text())
    assert d["all_pass"] is False and "cannot be shown to be a release master" in d["refused"]
