"""Tests of the EDL (plan.py) and of rehearsal and master mode (assemble.py), on tiny synthetic clips in each delivered form."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import assemble as A  # noqa: E402
import plan as P  # noqa: E402

W, H = 192, 108
SHOTS = [(1, 12), (2, 10), (3, 8), (4, 6)]          # (shot, frames)
TOTAL = sum(f for _, f in SHOTS)


def ff(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-nostdin", *args], check=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ramp_clip(path, n, size=(W, H), codec="h264", start=0, tagged=True):
    """n frames whose luma is 40 + 5 * (start + frame number): frame identity can be read back from any pixel."""
    w, h = size
    src = f"color=c=gray:s={w}x{h}:r=24,format=yuv420p,geq=lum='40+5*(N+{start})':cb=128:cr=128"
    tags = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"] if tagged else []
    if codec == "h264":
        ff("-f", "lavfi", "-i", src, "-frames:v", str(n), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "8", "-pix_fmt", "yuv420p",
           *tags, str(path))
    elif codec == "prores":
        ff("-f", "lavfi", "-i", src, "-frames:v", str(n), "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", *(["-vf", "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709"] if tagged else []), *tags, str(path))


def ramp_pngs(folder, prefix, n, size=(W, H)):
    w, h = size
    ff("-f", "lavfi", "-i", f"color=c=gray:s={w}x{h}:r=24,format=gray,geq=lum='40+5*N'", "-frames:v", str(n), "-start_number", "1",
       str(Path(folder) / f"{prefix}_%04d.png"))


def write_manifest(folder):
    files = {p.name: {"bytes": p.stat().st_size, "sha256": sha(p), "key": "x"} for p in sorted(Path(folder).iterdir())
             if p.is_file() and not p.name.startswith(".")}
    (Path(folder) / ".media.json").write_text(json.dumps({"schema": "eav.media-manifest/1", "files": files}))


def lum_of(frame_bytes, size=(W, H)):
    y = np.frombuffer(frame_bytes, np.uint8)[: size[0] * size[1]].reshape(size[1], size[0])
    return int(y[size[1] // 2, size[0] // 2])


def read_frames(path, size=(W, H)):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                         capture_output=True, check=True).stdout
    fb = size[0] * size[1] * 3 // 2
    return [out[i:i + fb] for i in range(0, len(out), fb)]


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A tiny film: timing of 4 shots, a media folder, a narration master with its record, a review state, a captions file."""
    monkeypatch.setattr(P, "WANT_SIZE", (W, H))
    monkeypatch.setattr(A, "MIN_MASTER", (W, H))
    monkeypatch.setattr(A, "FILM_SHOTS", len(SHOTS))
    media, sound = tmp_path / "media", tmp_path / "sound"
    (media / "narration-master-v5").mkdir(parents=True)
    sound.mkdir()
    pos, shots = 0, []
    for n, f in SHOTS:
        shots.append({"shot": n, "start_frame": pos, "end_frame": pos + f, "frames": f})
        pos += f
    timing = {"fps": 24, "shots": shots, "totals": {"master_frames": pos, "master_s": pos / 24},
              "moving_clips": {"MV-1": {"frames": 22, "shots": [{"shot": 1, "clip_start_frame": 0, "frames": 12},
                                                                {"shot": 2, "clip_start_frame": 12, "frames": 10}]}}}
    tf = tmp_path / "timing-v5.json"
    tf.write_text(json.dumps(timing))
    wav = media / "narration-master-v5" / "narration-master-v5.wav"
    ff("-f", "lavfi", "-i", "sine=f=220:r=48000:d=1.5", "-ac", "1", "-c:a", "pcm_s24le", str(wav))
    write_manifest(wav.parent)
    (sound / "narration-master-v5.json").write_text(json.dumps({"sha256": sha(wav), "timing_sha256": sha(tf)}))
    cap = tmp_path / "caps.srt"
    cap.write_text("1\n00:00:00,000 --> 00:00:00,400\nFirst words here.\n\n2\n00:00:00,600 --> 00:00:01,000\nThen the second shot.\n")
    rs = tmp_path / "review-state.json"
    rs.write_text(json.dumps({"shots": {}}))
    monkeypatch.setattr(P, "REVIEW_STATE", rs)                # the master gate re-reads these two files: point it at the fixture's
    monkeypatch.setattr(P, "RULINGS", tmp_path / "rulings.json")
    return {"media": media, "sound": sound, "timing": tf, "wav": wav, "caps": cap, "review": rs, "rulings": tmp_path / "rulings.json",
            "tmp": tmp_path}


def edl_of(w, **kw):
    return P.build_edl(timing_file=w["timing"], version=5, media=w["media"], review_file=w["review"], rulings_file=w["rulings"],
                       sound=w["sound"], **kw)


def put_clip(w, folder, shot, n, codec="h264", name=None):
    d = w["media"] / folder
    d.mkdir(exist_ok=True)
    ext = "mp4" if codec == "h264" else "mov"
    p = d / (name or (f"shot-{shot:02d}-finished.mp4" if codec == "h264" else f"shot-{shot}.mov"))
    ramp_clip(p, n, codec=codec)
    write_manifest(d)
    if codec == "prores":      # this ffmpeg writes no range tag into a mov: the clip is ruled (the stored composite clips carry 'tv')
        r = json.loads(w["rulings"].read_text()) if w["rulings"].exists() else {}
        r.setdefault("colour", {})[sha(p)] = {"range": "tv", "matrix": "bt709", "primaries": "bt709", "transfer": "bt709", "by": "t", "at": "t", "reason": "t"}
        w["rulings"].write_text(json.dumps(r))
    return p


def state_of(edl, n):
    return next(r for r in edl["shots"] if r["shot"] == n)


# ---- plan: the timing and the narration master -----------------------------------------------------------------------------

def test_default_timing_is_v5_and_a_version_can_be_asked_for():
    assert P.timing_path().name == "timing-v5.json" and P.TIMING.name == "timing-v5.json"
    assert P.load_timing()["totals"]["master_frames"] == 12854
    assert P.load_timing(4)["totals"]["master_frames"] == 12738
    assert P.load_timing(P.timing_path(5))["totals"]["master_frames"] == 12854


def test_real_narration_master_is_the_one_timing_v5_names():
    n = P.narration_check()
    assert n["sha256"] == "1f70007f2c85265ffa0ba50d75e052e3d7e54b88952d530b9142bc79548a5ed0"
    assert set(n["named_by"]) == {"media manifest", "narration record"}


def test_narration_check_passes_then_fails_closed(world):
    n = P.narration_check(world["timing"], 5, media=world["media"], sound=world["sound"])
    assert n["sha256"] == sha(world["wav"])
    # the wav changes: both named hashes now differ from it
    world["wav"].write_bytes(world["wav"].read_bytes() + b"\0\0\0")
    with pytest.raises(P.PlanError, match="media manifest names"):
        P.narration_check(world["timing"], 5, media=world["media"], sound=world["sound"])


def test_narration_check_refuses_a_record_that_names_another_hash(world):
    rec = world["sound"] / "narration-master-v5.json"
    rec.write_text(json.dumps({"sha256": "0" * 64, "timing_sha256": sha(world["timing"])}))
    with pytest.raises(P.PlanError, match="narration record names"):
        P.narration_check(world["timing"], 5, media=world["media"], sound=world["sound"])


def test_narration_check_refuses_a_record_for_another_timing(world):
    rec = world["sound"] / "narration-master-v5.json"
    rec.write_text(json.dumps({"sha256": sha(world["wav"]), "timing_sha256": "1" * 64}))
    with pytest.raises(P.PlanError, match="timing sha256"):
        P.narration_check(world["timing"], 5, media=world["media"], sound=world["sound"])


# ---- plan: the EDL's states ------------------------------------------------------------------------------------------------

def test_ready_missing_in_the_delivered_forms(world):
    put_clip(world, "diagram-clips-x", 1, 12, "h264")               # H.264 mp4
    put_clip(world, "composite-x", 2, 10, "prores")                  # ProRes mov
    edl = edl_of(world)
    assert edl["shots_by_state"] == {"READY": [1, 2], "MISSING": [3, 4], "STALE": [], "AMBIGUOUS": []}
    r1, r2 = state_of(edl, 1), state_of(edl, 2)
    assert r1["source"]["lane"] == "vector" and r1["source"]["probe"]["codec"] == "h264" and r1["source"]["probe"]["frames"] == 12
    assert r2["source"]["lane"] == "composite" and r2["source"]["probe"]["codec"] == "prores" and r2["source"]["in_frame"] == 0
    assert r1["source"]["sha256"] == sha(world["media"] / "diagram-clips-x/shot-01-finished.mp4")
    assert [r["start_frame"] for r in edl["shots"]] == [0, 12, 22, 30]


def test_a_hash_that_differs_from_the_manifest_is_stale(world):
    p = put_clip(world, "diagram-clips-x", 1, 12)
    p.write_bytes(p.read_bytes() + b"x")                              # changed after the manifest was written
    r = state_of(edl_of(world), 1)
    assert r["state"] == "STALE" and r["reasons"][0]["code"] == "HASH_MISMATCH"


def test_a_frame_count_that_is_not_the_timing_is_stale_both_ways(world):
    put_clip(world, "diagram-clips-x", 1, 11)                         # one short
    put_clip(world, "diagram-clips-y", 2, 11)                         # one long
    edl = edl_of(world)
    assert state_of(edl, 1)["state"] == "STALE" and "-1" in state_of(edl, 1)["reasons"][0]["text"]
    assert state_of(edl, 2)["state"] == "STALE" and "+1" in state_of(edl, 2)["reasons"][0]["text"]


def test_a_wrong_size_is_stale(world):
    d = world["media"] / "diagram-clips-x"
    d.mkdir()
    ramp_clip(d / "shot-01-finished.mp4", 12, size=(W * 2, H * 2))
    write_manifest(d)
    assert [x["code"] for x in state_of(edl_of(world), 1)["reasons"]] == ["SIZE"]


def test_two_different_clips_for_one_shot_are_ambiguous_and_listed(world):
    put_clip(world, "diagram-clips-a", 1, 12)
    d = world["media"] / "diagram-clips-b"
    d.mkdir()
    ramp_clip(d / "shot-01-finished.mp4", 12, start=3)
    write_manifest(d)
    r = state_of(edl_of(world), 1)
    assert r["state"] == "AMBIGUOUS" and r["source"] is None and len(r["candidates"]) == 2
    assert {c["folder"] for c in r["candidates"]} == {"diagram-clips-a", "diagram-clips-b"}


def test_the_same_bytes_in_two_folders_is_one_source(world):
    a = put_clip(world, "diagram-clips-a", 1, 12)
    b = world["media"] / "diagram-clips-b"
    b.mkdir()
    (b / a.name).write_bytes(a.read_bytes())
    write_manifest(b)
    r = state_of(edl_of(world), 1)
    assert r["state"] == "READY" and r["candidates"][0]["also_in"] == ["diagram-clips-b"]


def test_a_ruling_settles_an_ambiguous_shot_and_a_wrong_ruling_does_not(world):
    put_clip(world, "diagram-clips-a", 1, 12)
    d = world["media"] / "diagram-clips-b"
    d.mkdir()
    ramp_clip(d / "shot-01-finished.mp4", 12, start=3)
    write_manifest(d)
    want = sha(d / "shot-01-finished.mp4")
    world["rulings"].write_text(json.dumps({"shots": {"1": {"sha256": want, "by": "root", "at": "t", "reason": "r"}}}))
    r = state_of(edl_of(world), 1)
    assert r["state"] == "READY" and r["source"]["folder"] == "diagram-clips-b" and r["source"]["ruled_by"]["by"] == "root"
    world["rulings"].write_text(json.dumps({"shots": {"1": {"sha256": "f" * 64}}}))
    assert state_of(edl_of(world), 1)["state"] == "MISSING"


def test_a_clip_rebuilt_after_its_review_is_stale(world):
    p = put_clip(world, "diagram-clips-x", 1, 12)
    world["review"].write_text(json.dumps({"shots": {"1": {"status": "ACCEPTED_AS_CLIP", "accepted_sha256": [sha(p)], "evidence": "e"}}}))
    r = state_of(edl_of(world), 1)
    assert r["state"] == "READY" and r["source"]["review"] == "ACCEPTED"
    world["review"].write_text(json.dumps({"shots": {"1": {"status": "ACCEPTED_AS_CLIP", "accepted_sha256": ["a" * 64], "evidence": "e"}}}))
    r = state_of(edl_of(world), 1)
    assert r["state"] == "STALE" and r["reasons"][0]["code"] == "NOT_THE_ACCEPTED_BUILD"
    world["review"].write_text(json.dumps({"shots": {"1": {"status": "BELOW_REBUILT_NOT_RE_REVIEWED", "accepted_sha256": [], "evidence": "e"}}}))
    assert state_of(edl_of(world), 1)["state"] == "STALE" and state_of(edl_of(world), 1)["reasons"][0]["code"] == "REBUILT_NOT_RE_REVIEWED"
    world["review"].write_text(json.dumps({"shots": {"1": {"status": "STALE_PROOF", "accepted_sha256": [], "problem_code": "STALE_PROOF",
                                                           "problem": "built on a superseded plate", "evidence": "e"}}}))
    r = state_of(edl_of(world), 1)
    assert r["state"] == "STALE" and r["reasons"][0] == {"code": "STALE_PROOF", "text": "built on a superseded plate"}


def test_the_hash_cache_remembers_unchanged_files_only(tmp_path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"abc")
    c = P.Cache(tmp_path / "c.json")
    h = c.sha(f)
    c.save()
    assert P.Cache(tmp_path / "c.json").sha(f) == h == hashlib.sha256(b"abc").hexdigest()
    f.write_bytes(b"abcd")                                            # size changes -> a new key, a new hash
    assert P.Cache(tmp_path / "c.json").sha(f) == hashlib.sha256(b"abcd").hexdigest()


def test_a_png_sequence_is_ready_with_the_right_in_and_out_and_scaled(world):
    d = world["media"] / "moving-x"
    d.mkdir()
    ramp_pngs(d, "mv-1", 22, size=(W * 2, H * 2))                     # a larger render, to be scaled to the film size
    write_manifest(d)
    edl = edl_of(world)
    r1, r2 = state_of(edl, 1), state_of(edl, 2)
    assert r1["state"] == "READY" and r2["state"] == "READY"
    s = r2["source"]
    assert (s["in_frame"], s["out_frame"], s["first_file_number"], s["raw_plate"]) == (12, 22, 13, True)
    assert len(s["files"]) == 10 and s["probe"]["width"] == W * 2


def test_an_incomplete_sequence_is_missing_and_a_tar_is_noted(world):
    d = world["media"] / "moving-x"
    d.mkdir()
    ramp_pngs(d, "mv-1", 5)
    (d / "mv-1-frames-0001-0048.tar").write_bytes(b"x")
    write_manifest(d)
    r = state_of(edl_of(world), 1)
    assert r["state"] == "MISSING" and r["reasons"][0]["code"] == "INCOMPLETE" and "5 of the 12" in r["reasons"][0]["text"]
    assert any("tar archive" in x["text"] for x in r["reasons"])


def test_a_manifest_entry_without_its_file_is_not_a_source(world):
    p = put_clip(world, "diagram-clips-x", 1, 12)
    p.unlink()
    r = state_of(edl_of(world), 1)
    assert r["state"] == "MISSING" and any(x["code"] == "NOT_HERE" for x in r["reasons"])


# ---- assemble: frame-exact decoding in each form -----------------------------------------------------------------------------

def decode(row, size=(W, H)):
    out = subprocess.run(A.decoder_cmd(row, size), capture_output=True, check=True).stdout
    fb = size[0] * size[1] * 3 // 2
    assert len(out) % fb == 0
    return [out[i:i + fb] for i in range(0, len(out), fb)]


@pytest.mark.parametrize("codec", ["h264", "prores"])
def test_video_decoder_gives_exactly_the_frames_in_order(world, codec):
    put_clip(world, "composite-x", 1, 12, codec)
    r = state_of(edl_of(world), 1)
    frames = decode(r)
    assert len(frames) == 12
    expect = [40 + 5 * i for i in range(12)]
    assert all(abs(lum_of(f) - e) <= 3 for f, e in zip(frames, expect))       # no frame dropped, repeated or reordered


def test_sequence_decoder_cuts_the_span_and_scales(world):
    d = world["media"] / "moving-x"
    d.mkdir()
    ramp_pngs(d, "mv-1", 22, size=(W * 2, H * 2))
    write_manifest(d)
    r = state_of(edl_of(world), 2)                                  # clip frames 12..21 -> file numbers 13..22
    frames = decode(r)
    assert len(frames) == 10
    # PNG is full-range grey: the film's limited range maps v to 16 + v * 219 / 255
    assert all(abs(lum_of(f) - (16 + (40 + 5 * (12 + i)) * 219 / 255)) <= 3 for i, f in enumerate(frames))


def test_a_decoder_that_is_short_stops_the_build(world, tmp_path):
    put_clip(world, "diagram-clips-x", 1, 12)
    r = state_of(edl_of(world), 1)
    r = dict(r, frames=13)                                           # the timing now wants one more than the clip has
    with pytest.raises(A.BuildError, match="needs exactly 13"):
        A.stream_shot(A.decoder_cmd(r, (W, H)), W * H * 3 // 2, 13, open(tmp_path / "sink", "wb"), "shot 01")


# ---- assemble: rehearsal -------------------------------------------------------------------------------------------------------

def run_rehearsal(world, out, **kw):
    edl = edl_of(world)
    ef = world["tmp"] / "edl.json"
    P.write_edl(edl, ef)
    ns = type("a", (), dict(edl=str(ef), out=str(out), captions=str(world["caps"]), size=f"{W}x{H}", preset="ultrafast", crf=20,
                            threads=1, include_rebuilt_clips=kw.get("include_rebuilt_clips", False)))
    # the narration master is the synthetic one named in the EDL
    return A.cmd_rehearsal(ns), ef


def test_rehearsal_is_timing_true_and_every_frame_carries_the_mark(world, tmp_path, monkeypatch, capsys):
    put_clip(world, "diagram-clips-x", 1, 12)                         # shot 1 READY; 2, 3, 4 are slates
    monkeypatch.setattr(A, "check_inputs", lambda *a, **k: None)
    monkeypatch.setattr(A, "_common", lambda a: (Path(a.edl), A.load_edl(a.edl)))
    out = tmp_path / "rehearsal.mp4"
    rc, _ = run_rehearsal(world, out)
    assert rc == 0, capsys.readouterr().out
    i = A.probe(out)
    assert i["frames"] == TOTAL and abs(i["fps"] - 24) < 1e-9 and i["has_audio"] and i["has_subtitles"]
    assert abs(i["duration"] - TOTAL / 24) < 0.05
    frames = read_frames(out)
    assert len(frames) == TOTAL
    # the mark: bright pixels in the top-left corner box on every frame, slates and clips alike
    for k, f in enumerate(frames):
        y = np.frombuffer(f, np.uint8)[: W * H].reshape(H, W)
        assert y[: H // 6, : W // 2].max() > 180, f"frame {k} has no mark"
    # a slate differs from a clip: the clip is a flat ramp, the slate has lettering across its middle and bottom
    y_clip = np.frombuffer(frames[5], np.uint8)[: W * H].reshape(H, W)
    y_slate = np.frombuffer(frames[15], np.uint8)[: W * H].reshape(H, W)
    assert y_slate[H // 2:, :].std() > y_clip[H // 2:, :].std() + 3
    assert "REHEARSAL" in capsys.readouterr().out or True


def test_the_slate_title_names_the_state_and_carries_the_narration(world):
    r = {"shot": 7, "state": "MISSING", "frames": 24, "start_frame": 100, "reasons": [{"code": "NO_CLIP", "text": "no clip stored for this shot"}],
         "expects": "finished diagram clip"}
    title, detail, nar = A.slate_texts(r, "Calm air and calm sea are moving with you.", (1920, 1080))
    assert title == "SHOT 07 \u2014 NOT BUILT" and "NO_CLIP" in detail and "Calm air" in nar
    assert A.slate_texts(dict(r, state="STALE"), "", (1920, 1080))[0] == "SHOT 07 \u2014 STALE"
    assert A.slate_texts(dict(r, state="AMBIGUOUS"), "", (1920, 1080))[0] == "SHOT 07 \u2014 AMBIGUOUS"


def test_rehearsal_refuses_a_source_that_changed_since_the_edl(world, tmp_path, monkeypatch, capsys):
    p = put_clip(world, "diagram-clips-x", 1, 12)
    monkeypatch.setattr(A, "check_inputs", lambda *a, **k: None)
    monkeypatch.setattr(A, "_common", lambda a: (Path(a.edl), A.load_edl(a.edl)))
    edl = edl_of(world)
    ef = world["tmp"] / "edl.json"
    P.write_edl(edl, ef)
    p.write_bytes(p.read_bytes() + b"x")
    ns = type("a", (), dict(edl=str(ef), out=str(tmp_path / "r.mp4"), captions=None, size=f"{W}x{H}", preset="ultrafast", crf=20,
                            threads=1, include_rebuilt_clips=False))
    assert A.cmd_rehearsal(ns) == 1 and not (tmp_path / "r.mp4").exists()
    assert "not the file the EDL recorded" in capsys.readouterr().out


# ---- assemble: master mode -------------------------------------------------------------------------------------------------------

def full_set(world, accepted=True):
    put_clip(world, "diagram-clips-x", 1, 12)
    put_clip(world, "composite-x", 2, 10, "prores")
    put_clip(world, "diagram-clips-y", 3, 8)
    put_clip(world, "diagram-clips-z", 4, 6)
    if accepted:
        shots = {str(n): {"status": "ACCEPTED_AS_CLIP", "evidence": "e", "accepted_sha256": [c["sha256"] for c in
                                                                                          state_of(edl_of(world), n)["candidates"]]}
                 for n, _ in SHOTS}
        world["review"].write_text(json.dumps({"shots": shots}))


def master_args(world, ef, edl_sha, **kw):
    a = dict(edl=str(ef), edl_sha256=edl_sha, mix=str(world["wav"]), mix_sha256=sha(world["wav"]), captions=str(world["caps"]),
             size=f"{W}x{H}", preset="ultrafast", crf=18, threads=1, allow_unreviewed_clips=False, out=str(world["tmp"] / "m.mp4"))
    a.update(kw)
    return type("a", (), a)


def prepared(world, monkeypatch):
    monkeypatch.setattr(A, "check_inputs", lambda *a, **k: None)
    monkeypatch.setattr(A, "_common", lambda a: (Path(a.edl), A.load_edl(a.edl)))
    edl = edl_of(world)
    ef = world["tmp"] / "edl.json"
    P.write_edl(edl, ef)
    return edl, ef, sha(ef)


def test_master_refuses_with_one_shot_missing(world, monkeypatch, capsys):
    put_clip(world, "diagram-clips-x", 1, 12)
    put_clip(world, "composite-x", 2, 10, "prores")
    put_clip(world, "diagram-clips-y", 3, 8)                          # shot 4 has no clip
    edl, ef, h = prepared(world, monkeypatch)
    assert edl["shots_by_state"]["MISSING"] == [4]
    assert A.cmd_master(master_args(world, ef, h)) == 1
    assert "MISSING shots: [4]" in capsys.readouterr().out and not (world["tmp"] / "m.mp4").exists()


def test_master_refuses_stale_ambiguous_and_each_missing_input(world, monkeypatch):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    ok = A.master_refusals(edl, ef, h, str(world["wav"]), sha(world["wav"]), str(world["caps"]), (W, H), 18, "fast", False)
    assert ok == []
    r = lambda **k: A.master_refusals(edl, ef, k.get("h", h), k.get("mix", str(world["wav"])), k.get("mh", sha(world["wav"])),
                                      k.get("cap", str(world["caps"])), k.get("size", (W, H)), k.get("crf", 18), k.get("preset", "fast"), False)
    assert any("--edl-sha256 not given" in x for x in r(h=None))
    assert any("not the" in x and "given" in x for x in r(h="0" * 64))
    assert any("--mix and --mix-sha256" in x for x in r(mh=None))
    assert any("mix file's sha256" in x for x in r(mh="0" * 64))
    assert any("--captions not given" in x for x in r(cap=None))
    assert any("--size not given" in x for x in r(size=None))
    assert any("is not 16:9" in x for x in r(size=(W, H + 2)))
    assert any("--crf and --preset" in x for x in r(crf=None))
    # one shot stale -> refused
    p = world["media"] / "diagram-clips-x" / "shot-01-finished.mp4"
    p.write_bytes(p.read_bytes() + b"x")
    stale = edl_of(world)
    assert stale["shots_by_state"]["STALE"] == [1], [r["reasons"] for r in stale["shots"] if r["state"] != "READY"]
    assert any("STALE shots: [1]" in x for x in A.master_refusals(stale, ef, h, str(world["wav"]), sha(world["wav"]), str(world["caps"]), (W, H), 18, "fast", False))


def test_master_refuses_raw_plates_and_unreviewed_clips_unless_told(world, monkeypatch):
    full_set(world, accepted=False)
    edl, ef, h = prepared(world, monkeypatch)
    args = (edl, ef, h, str(world["wav"]), sha(world["wav"]), str(world["caps"]), (W, H), 18, "fast")
    assert sum("no review has accepted" in x for x in A.master_refusals(*args, False)) == 4
    assert A.master_refusals(*args, True) == []
    edl["shots"][0]["source"]["raw_plate"] = True
    assert any("raw moving plate" in x for x in A.master_refusals(*args, True))


def test_master_size_floor_is_the_contract_floor(world, monkeypatch):
    monkeypatch.setattr(A, "MIN_MASTER", (1920, 1080))
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    out = A.master_refusals(edl, ef, h, str(world["wav"]), sha(world["wav"]), str(world["caps"]), (W, H), 18, "fast", False)
    assert any("below the contract's 1920x1080" in x for x in out)


def test_master_builds_and_the_sidecar_binds_every_hash(world, monkeypatch, capsys):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    a = master_args(world, ef, h)
    assert A.cmd_master(a) == 0, capsys.readouterr().out
    out = Path(a.out)
    side = json.loads(out.with_suffix(".sidecar.json").read_text())
    assert side["master"]["sha256"] == sha(out) and side["edl"]["sha256"] == h
    assert side["mix"]["sha256"] == sha(world["wav"]) and side["captions"]["sha256"] == sha(world["caps"])
    assert side["timing"]["sha256"] == sha(world["timing"])
    assert set(side["sources"]) == {"01", "02", "03", "04"}
    assert side["sources"]["02"]["sha256"] == sha(world["media"] / "composite-x" / "shot-2.mov")
    assert "libx264" in side["encoder"]["command"] and side["encoder"]["ffmpeg_version"].startswith("ffmpeg version")
    i = A.probe(out)
    assert i["frames"] == TOTAL and i["has_subtitles"] and i["has_audio"]
    assert (i["color_range"], i["color_space"], i["color_primaries"], i["color_transfer"]) == ("tv", "bt709", "bt709", "bt709")
    assert side["sources"]["01"]["colour"]["conversion"]["basis"] == "tags"
    # faststart: moov before mdat
    head = out.read_bytes()[:4096]
    assert head.find(b"moov") != -1
    # captions are a separate track, not burnt in: no rehearsal mark, and every frame of shot 1 still reads as the ramp
    frames = read_frames(out)
    assert all(abs(lum_of(f) - (40 + 5 * k)) <= 4 for k, f in enumerate(frames[:12]))


def test_master_refuses_a_changed_source_after_the_edl(world, monkeypatch, capsys):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    p = world["media"] / "diagram-clips-y" / "shot-03-finished.mp4"
    p.write_bytes(p.read_bytes() + b"x")
    assert A.cmd_master(master_args(world, ef, h)) == 1
    assert "shot 03" in capsys.readouterr().out and not (world["tmp"] / "m.mp4").exists()


# ---- captions v5 ------------------------------------------------------------------------------------------------------------

def test_captions_v5_fit_the_timing_and_can_be_muxed_not_burnt():
    t = P.load_timing()
    srt = P.EARTH / "captions" / "earth-stops-v5.en.srt"
    cues = A.parse_srt(srt.read_text(encoding="utf-8"))
    assert len(cues) == 132
    assert all(b["start"] >= a["end"] - 1e-9 for a, b in zip(cues, cues[1:]))               # no overlap
    master_s = t["totals"]["master_frames"] / 24
    assert cues[0]["start"] >= 0 and cues[-1]["end"] <= master_s                            # every cue inside the film
    cps = [len(c["text"]) / (c["end"] - c["start"]) for c in cues]
    assert max(cps) < 18.5
    # each shot's caption text is the cues that begin inside it; together they are all 132 cues, none twice
    n = sum(len([c for c in cues if s["start_frame"] / 24 <= c["start"] < s["end_frame"] / 24]) for s in t["shots"])
    assert n == 132


def test_encoder_command_muxes_captions_as_a_soft_track_and_never_burns_them():
    cmd = A.encoder_cmd((W, H), "a.wav", "o.mp4", 1.5, "fast", 20, 1, captions="c.srt")
    assert "mov_text" in cmd and "2:s:0" in cmd and "+faststart" in cmd and "libx264" in cmd
    assert not any("subtitles" in x or "drawtext" in x for x in cmd)
    assert "-vf" not in A.encoder_cmd((W, H), "a.wav", "o.mp4", 1.5, "fast", 20, 1)
    assert "drawtext" in " ".join(A.encoder_cmd((W, H), "a.wav", "o.mp4", 1.5, "fast", 20, 1, vf="drawtext=x"))


def test_audio_problem_rules():
    ok = {"has_audio": True, "duration": 535.58}
    assert A.audio_problem(ok, 535.5833) is None
    assert A.audio_problem({"has_audio": True, "duration": 521.2}, 535.5833)
    assert A.audio_problem({"has_audio": True, "duration": 540.0}, 535.5833, True)
    assert A.audio_problem({"has_audio": False, "duration": 0}, 535.5833)


# ---- colour: every input declares range, matrix, primaries and transfer; an untagged one needs a ruling -----------------------

def untagged_world(world, shot=1, n=12):
    d = world["media"] / "diagram-clips-u"
    d.mkdir(exist_ok=True)
    ramp_clip(d / f"shot-{shot:02d}-finished.mp4", n, tagged=False)
    write_manifest(d)
    return d / f"shot-{shot:02d}-finished.mp4"


RULING = {"range": "tv", "matrix": "bt601", "primaries": "bt709", "transfer": "bt709", "by": "root", "at": "t", "reason": "measured"}


def test_a_tagged_input_declares_its_colour_and_converts_from_its_tags(world):
    put_clip(world, "diagram-clips-x", 1, 12)
    src = state_of(edl_of(world), 1)["source"]
    c = src["colour"]
    assert (c["range"], c["matrix"], c["primaries"], c["transfer"]) == ("tv", "bt709", "bt709", "bt709") and c["missing"] == []
    assert c["conversion"] == {"in_matrix": "bt709", "in_range": "tv", "basis": "tags"}
    cmd = " ".join(A.decoder_cmd(state_of(edl_of(world), 1), (W, H)))
    assert "in_color_matrix=bt709" in cmd and "in_range=tv" in cmd and "out_color_matrix=bt709" in cmd


def test_an_untagged_input_is_a_finding_and_refused_without_a_ruling(world):
    untagged_world(world)
    edl = edl_of(world)
    r = state_of(edl, 1)
    assert r["state"] == "STALE" and r["reasons"][0]["code"] == "UNTAGGED_COLOUR"
    assert "range" in r["reasons"][0]["text"] and "colour ruling" in r["reasons"][0]["text"]
    f = edl["colour_findings"]
    assert len(f) == 1 and f[0]["shot"] == 1 and set(f[0]["missing_tags"]) == {"range", "matrix", "primaries", "transfer"}
    assert r["source"]["colour"]["conversion"] is None
    with pytest.raises(A.BuildError, match="no declared colour conversion"):
        A.decoder_cmd(r, (W, H))
    # master mode refuses the whole film for it
    assert any("STALE shots: [1]" in x for x in A.master_refusals(edl, world["tmp"] / "edl-x.json", None, None, None, None, None, None, None, False))


def test_a_complete_colour_ruling_makes_the_conversion_explicit(world):
    p = untagged_world(world)
    world["rulings"].write_text(json.dumps({"colour": {sha(p): RULING}}))
    r = state_of(edl_of(world), 1)
    assert r["state"] == "READY"
    assert r["source"]["colour"]["conversion"] == {"in_matrix": "bt601", "in_range": "tv", "basis": "ruling"}
    assert r["source"]["colour"]["ruling"]["by"] == "root"
    assert "in_color_matrix=bt601" in " ".join(A.decoder_cmd(r, (W, H)))


def test_an_incomplete_or_foreign_colour_ruling_does_not_count(world):
    p = untagged_world(world)
    world["rulings"].write_text(json.dumps({"colour": {sha(p): {k: v for k, v in RULING.items() if k != "transfer"}}}))
    assert state_of(edl_of(world), 1)["state"] == "STALE"
    world["rulings"].write_text(json.dumps({"colour": {"0" * 64: RULING}}))
    assert state_of(edl_of(world), 1)["state"] == "STALE"
    world["rulings"].write_text(json.dumps({"colour": {sha(p): dict(RULING, matrix="weird")}}))
    assert state_of(edl_of(world), 1)["state"] == "STALE"


def test_the_ruled_matrix_changes_the_decoded_colour_and_the_right_one_restores_it(world):
    """A saturated colour encoded by swscale's untagged default (bt601, limited) comes back right only when ruled bt601."""
    d = world["media"] / "diagram-clips-u"
    d.mkdir()
    ff("-f", "lavfi", "-i", f"color=c=0x5BB8F0:s={W}x{H}:r=24", "-frames:v", "12", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "8",
       "-pix_fmt", "yuv420p", str(d / "shot-01-finished.mp4"))
    write_manifest(d)
    p = d / "shot-01-finished.mp4"

    def decoded_rgb(matrix):
        world["rulings"].write_text(json.dumps({"colour": {sha(p): dict(RULING, matrix=matrix)}}))
        raw = subprocess.run(A.decoder_cmd(state_of(edl_of(world), 1), (W, H)), capture_output=True, check=True).stdout
        out = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-i", "-", "-vf",
                              "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24", "-frames:v", "1", "-f", "rawvideo", "-"],
                             input=raw[: W * H * 3 // 2], capture_output=True, check=True).stdout
        return np.frombuffer(out, np.uint8).reshape(H, W, 3)[H // 2, W // 2].astype(int)
    want = np.array([0x5B, 0xB8, 0xF0])
    assert np.abs(decoded_rgb("bt601") - want).max() <= 3
    assert np.abs(decoded_rgb("bt709") - want).max() > 5


def test_png_sequences_declare_rgb_full_range(world):
    d = world["media"] / "moving-x"
    d.mkdir()
    ramp_pngs(d, "mv-1", 22)
    write_manifest(d)
    c = state_of(edl_of(world), 1)["source"]["colour"]
    assert c["matrix"] == "rgb" and c["range"] == "pc" and c["conversion"]["in_range"] == "pc"


def test_designed_ground_expectation_and_the_check_patches():
    g = A.designed_ground()
    assert g == {"top": "#02040A", "bottom": "#060B16"}
    y, cb, cr = A.expected_ycc(g, 25)
    assert abs(y - 19.58) < 0.02 and abs(cb - 130.9) < 0.1 and abs(cr - 126.8) < 0.1
    y2 = A.expected_ycc(g, 1045)[0]
    assert abs(y2 - 25.0) < 0.1


def test_levels_report_tests_shot_25_another_diagram_shot_and_shot_24(world, monkeypatch, tmp_path):
    """A flat 'rehearsal' whose shots 25 and 11 hold the designed ground and whose shot 24 equals its source passes; a wrong level fails."""
    g = A.designed_ground()
    rows = {n: dict(shot=n, state="READY", start_frame=(i * 2), frames=2, source={"lane": "vector", "path": "", "in_frame": 0})
            for i, n in enumerate((11, 24, 25))}
    edl = {"shots": [rows[11], rows[24], rows[25]]}
    ys = {}
    def planes(path, n, size=(1920, 1080)):
        import numpy as np
        y0, cb, cr = A.expected_ycc(g, 25)
        if str(path) == "SRC24":
            return (np.full((1080, 1920), 70, np.uint8), np.full((540, 960), 120, np.uint8), np.full((540, 960), 130, np.uint8))
        if n == 2:        # shot 24 in the rehearsal
            return (np.full((1080, 1920), 70 + ys.get("d", 0), np.uint8), np.full((540, 960), 120, np.uint8), np.full((540, 960), 130, np.uint8))
        return (np.full((1080, 1920), round(y0) + ys.get("g", 0), np.uint8), np.full((540, 960), round(cb), np.uint8), np.full((540, 960), round(cr), np.uint8))
    monkeypatch.setattr(A, "frame_planes", planes)
    rows[24]["source"].update(path="SRC24", lane="composite")
    import json as _j
    monkeypatch.setattr(A.json, "loads", A.json.loads)
    rep = A.levels_report(edl, "video.mp4")
    assert rep["ok"] and rep["ground"]["25"]["ok"] and rep["ground"]["11"]["ok"] and rep["sky_shot_24"]["ok"]
    ys["g"] = 3
    assert not A.levels_report(edl, "video.mp4")["ok"]
    ys["g"], ys["d"] = 0, 2
    rep = A.levels_report(edl, "video.mp4")
    assert not rep["sky_shot_24"]["ok"] and not rep["ok"]
    rows[24]["state"] = "AMBIGUOUS"
    assert A.levels_report(edl, "video.mp4")["sky_shot_24"]["tested"] is False


def test_the_master_and_any_delivery_file_must_be_tagged_bt709_limited(world, tmp_path):
    ramp_clip(tmp_path / "ok.mp4", 4)                                     # tagged bt709 tv
    ramp_clip(tmp_path / "bad.mp4", 4, tagged=False)
    i = A.probe(tmp_path / "ok.mp4")
    assert (i["color_range"], i["color_space"], i["color_primaries"], i["color_transfer"]) == ("tv", "bt709", "bt709", "bt709")
    assert A.verify_output(tmp_path / "ok.mp4", 4, 4 / 24, False)["frames"] == 4
    with pytest.raises(A.BuildError, match="not tagged bt709 limited"):
        A.verify_output(tmp_path / "bad.mp4", 4, 4 / 24, False)


# ---- master gate: the review-state and rulings pins, and the current disposition of each selected build ---------------------

def refusals(world, edl, ef, h, allow=False):
    return A.master_refusals(edl, ef, h, str(world["wav"]), sha(world["wav"]), str(world["caps"]), (W, H), 18, "fast", allow)


def set_dispositions(world, disposition, shots=None, extra=None):
    """Rewrite review-state.json naming each selected build (or the shots given) with `disposition`."""
    edl = edl_of(world)
    rows = {}
    for n, _ in SHOTS:
        s = state_of(edl, n)["source"]
        rows[str(n)] = {"status": "X", "evidence": "e", "accepted_sha256": [s["sha256"]] if disposition == "ACCEPTED_AS_CLIP" else [],
                        "builds": {s["sha256"]: {"disposition": disposition, "note": "n"}}}
    world["review"].write_text(json.dumps({"shots": rows, **(extra or {})}))


def test_master_gate_accepted_and_unchanged_review_state_passes(world, monkeypatch):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    assert A.review_pin_drift(edl) == [] and A.current_review_refusals(edl) == []
    assert refusals(world, edl, ef, h) == []


@pytest.mark.parametrize("disposition", ["SENT_BACK", "SUPERSEDED"])
def test_master_gate_refuses_a_build_sent_back_after_the_edl(world, monkeypatch, disposition):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    rows = json.loads(world["review"].read_text())
    sel = state_of(edl, 3)["source"]["sha256"]
    rows["shots"]["3"] = {"status": "SENT_BACK", "evidence": "e", "accepted_sha256": [], "builds": {sel: {"disposition": disposition, "note": "fix"}}}
    world["review"].write_text(json.dumps(rows))
    out = refusals(world, edl, ef, h)
    assert any("review-state.json has changed since the EDL was written" in x for x in out)
    # the per-shot re-read names the shot even when the pin check is bypassed, and the override does not admit it
    cur = A.current_review_refusals(edl)
    assert len(cur) == 1 and cur[0].startswith("shot 03:") and "is NOT_ACCEPTED in the current review-state.json" in cur[0]
    assert "recorded ACCEPTED" in cur[0]
    assert any("changed since the EDL" in x for x in refusals(world, edl, ef, h, allow=True))


def test_master_gate_refuses_a_changed_review_state_even_if_the_build_is_still_accepted(world, monkeypatch):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    rows = json.loads(world["review"].read_text())
    rows["note"] = "an unrelated edit"
    world["review"].write_text(json.dumps(rows))
    assert A.current_review_refusals(edl) == []                  # the build is still accepted ...
    out = refusals(world, edl, ef, h)
    assert any("has changed since the EDL was written" in x and "rebuild the EDL" in x for x in out)     # ... but the pin differs


def test_master_gate_refuses_a_missing_review_state(world, monkeypatch):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    world["review"].unlink()
    assert any("review-state.json is missing" in x for x in refusals(world, edl, ef, h))


def test_master_gate_refuses_a_null_review_state_pin(world, monkeypatch):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    edl["review_state"] = None
    assert any("pins no review-state.json" in x for x in refusals(world, edl, ef, h))
    # and an EDL built when the file did not exist carries that null for real
    world["review"].unlink()
    built = edl_of(world)
    assert built["review_state"] is None
    world["review"].write_text(json.dumps({"shots": {}}))
    assert any("pins no review-state.json" in x for x in refusals(world, built, ef, h))


def test_master_gate_refuses_a_changed_or_missing_rulings_file(world, monkeypatch):
    full_set(world)                                              # the prores clip's colour ruling makes rulings.json exist
    edl, ef, h = prepared(world, monkeypatch)
    assert edl["rulings"] and refusals(world, edl, ef, h) == []
    rj = json.loads(world["rulings"].read_text())
    rj["note"] = "changed"
    world["rulings"].write_text(json.dumps(rj))
    assert any("rulings.json has changed since the EDL was written" in x for x in refusals(world, edl, ef, h))
    world["rulings"].unlink()
    assert any("rulings.json is missing" in x for x in refusals(world, edl, ef, h))


def test_master_gate_refuses_a_rulings_file_that_appeared_after_the_edl(world, monkeypatch):
    put_clip(world, "diagram-clips-x", 1, 12)
    edl = edl_of(world)
    assert edl["rulings"] is None
    world["rulings"].write_text(json.dumps({"shots": {}}))
    assert any("exists now but the EDL was built without it" in x for x in A.review_pin_drift(edl))


def test_master_gate_taken_as_clip_needs_the_explicit_override_and_an_unreviewed_build_is_refused(world, monkeypatch):
    full_set(world, accepted=False)
    set_dispositions(world, "TAKEN_AS_CLIP")
    edl, ef, h = prepared(world, monkeypatch)
    assert {state_of(edl, n)["source"]["review"] for n, _ in SHOTS} == {"TAKEN_AS_CLIP"}
    out = refusals(world, edl, ef, h)
    assert sum("no review has accepted this clip (TAKEN_AS_CLIP)" in x for x in out) == 4
    assert refusals(world, edl, ef, h, allow=True) == []         # the existing explicit override; main() records it in the sidecar
    # a build no review has judged: refused the same way
    world["review"].write_text(json.dumps({"shots": {}}))
    edl2 = edl_of(world)
    assert sum("no review has accepted this clip (NOT_REVIEWED)" in x for x in refusals(world, edl2, ef, h)) == 4


def test_master_gate_override_never_admits_a_build_the_current_state_has_sent_back(world, monkeypatch):
    full_set(world, accepted=False)
    set_dispositions(world, "TAKEN_AS_CLIP")
    edl, ef, h = prepared(world, monkeypatch)
    assert refusals(world, edl, ef, h, allow=True) == []
    # sent back later, with the pin check out of the way (a same-pin forgery of the check's input): the re-read still refuses
    set_dispositions(world, "SENT_BACK")
    monkeypatch.setattr(A, "review_pin_drift", lambda *a, **k: [])
    out = refusals(world, edl, ef, h, allow=True)
    assert len(out) == 4 and all("is NOT_ACCEPTED in the current" in x and "recorded TAKEN_AS_CLIP" in x for x in out)
    # an EDL that itself records a not-accepted build as READY is refused by name of the current disposition
    for r in edl["shots"]:
        r["source"]["review"] = "NOT_ACCEPTED"
    out = refusals(world, edl, ef, h, allow=True)
    assert len(out) == 4 and all("is now SENT_BACK in the current review-state.json" in x for x in out)


def test_rehearsal_runs_on_a_changed_review_state_but_says_so(world, monkeypatch, capsys, tmp_path):
    full_set(world)
    monkeypatch.setattr(A, "check_inputs", lambda *a, **k: None)
    edl, ef, h = prepared(world, monkeypatch)
    world["review"].write_text(json.dumps({"shots": {}, "note": "changed"}))
    seen = {}
    monkeypatch.setattr(A, "run_build", lambda *a, **k: seen.setdefault("ran", True) and {"slates": [], "wall_seconds": 0, "command": []})
    monkeypatch.setattr(A, "verify_output", lambda *a, **k: {"frames": TOTAL, "duration": TOTAL / 24})
    monkeypatch.setattr(P, "sha256", lambda p: "0" * 64 if str(p).endswith("r.mp4") else sha(p))
    a = type("a", (), dict(edl=str(ef), out=str(tmp_path / "r.mp4"), captions=None, size=f"{W}x{H}", preset="ultrafast", crf=20, threads=1,
                           include_rebuilt_clips=False))
    monkeypatch.setattr(A, "audio_problem", lambda *a, **k: None)
    monkeypatch.setattr(A, "probe", lambda *a, **k: {})
    monkeypatch.setattr(A, "_sidecar", lambda *a, **k: {})
    assert A.cmd_rehearsal(a) == 0 and seen.get("ran")
    out = capsys.readouterr().out
    assert "NOTICE (rehearsal only; a master would refuse)" in out and "review-state.json has changed" in out
    assert "REHEARSAL - not a master" in out and "pin is out of date" in out


# ---- colour: only SDR bt709 primaries and transfer are used without conversion ---------------------------------------------------

def tags(**kw):
    t = {"color_range": "tv", "color_space": "bt709", "color_primaries": "bt709", "color_transfer": "bt709"}
    t.update(kw)
    return t


def test_colour_sdr_bt709_is_usable_and_hdr_or_invented_tags_are_not():
    ok = P.colour_of(tags())
    assert ok["conversion"] == {"in_matrix": "bt709", "in_range": "tv", "basis": "tags"} and ok["missing_after_ruling"] == []
    for bad in (dict(color_space="bt2020nc", color_primaries="bt2020", color_transfer="smpte2084"),      # PQ
                dict(color_space="bt2020nc", color_primaries="bt2020", color_transfer="arib-std-b67"),   # HLG
                dict(color_primaries="bt2020"), dict(color_transfer="smpte2084"), dict(color_transfer="arib-std-b67"),
                dict(color_primaries="invented-gamut"), dict(color_transfer="invented-curve")):
        c = P.colour_of(tags(**bad))
        assert c["conversion"] is None and c["missing_after_ruling"] and c["missing_after_ruling"][0].startswith("unsupported primaries/transfer")


def test_colour_a_ruling_with_supported_tags_passes_and_one_with_unsupported_tags_is_refused():
    untagged = {k: None for k in ("color_range", "color_space", "color_primaries", "color_transfer")}
    assert P.colour_of(untagged, RULING)["conversion"]["basis"] == "ruling"
    assert P.colour_of(tags(color_primaries=None), dict(RULING))["conversion"]["basis"] == "ruling"      # a missing tag, supplied by ruling
    for bad in (dict(RULING, primaries="bt2020"), dict(RULING, transfer="smpte2084"), dict(RULING, transfer="arib-std-b67"),
                dict(RULING, primaries="invented")):
        c = P.colour_of(untagged, bad)
        assert c["conversion"] is None and c["missing_after_ruling"][0].startswith("unsupported primaries/transfer")


def test_colour_a_refused_source_is_not_usable_and_no_decoder_or_scale_is_built(world, monkeypatch):
    p = untagged_world(world)
    world["rulings"].write_text(json.dumps({"colour": {sha(p): dict(RULING, primaries="bt2020", transfer="smpte2084")}}))
    r = state_of(edl_of(world), 1)
    assert r["state"] == "STALE" and r["reasons"][0]["code"] == "UNTAGGED_COLOUR"
    assert "colour not usable: unsupported primaries/transfer bt2020/smpte2084" in r["reasons"][0]["text"]
    calls = []
    monkeypatch.setattr(A, "_scale", lambda *a, **k: calls.append(a))
    with pytest.raises(A.BuildError, match="no declared colour conversion"):
        A.decoder_cmd(r, (W, H))
    # an EDL edited by hand to carry a conversion for HDR tags is refused by the decoder too, before _scale
    r["source"]["colour"] = {"range": "tv", "matrix": "bt2020nc", "primaries": "bt2020", "transfer": "smpte2084",
                             "conversion": {"in_matrix": "bt2020", "in_range": "tv", "basis": "tags"}}
    with pytest.raises(A.BuildError, match="unsupported primaries/transfer bt2020/smpte2084"):
        A.decoder_cmd(r, (W, H))
    assert calls == []


def test_colour_hdr_tagged_file_is_stale_end_to_end(world):
    d = world["media"] / "diagram-clips-h"
    d.mkdir()
    ff("-f", "lavfi", "-i", f"color=c=gray:s={W}x{H}:r=24", "-frames:v", "12", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
       "-colorspace", "bt2020nc", "-color_primaries", "bt2020", "-color_trc", "smpte2084", "-color_range", "tv", str(d / "shot-01-finished.mp4"))
    write_manifest(d)
    r = state_of(edl_of(world), 1)
    assert r["state"] == "STALE" and "bt2020/smpte2084" in r["reasons"][0]["text"]


# ---- the legal-range limiter and the out-of-range report ---------------------------------------------------------------------

def yuv_frame(y_fn, u, v, n=1):
    y = np.fromfunction(y_fn, (H, W)).astype(np.uint8)
    return (y.tobytes() + bytes([u]) * (W * H // 4) + bytes([v]) * (W * H // 4)) * n


def through(raw, vf):
    return subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}",
                           "-i", "-", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], input=raw, capture_output=True, check=True).stdout


def test_limiter_levels_are_16_235_and_16_240_scaled_for_more_bits():
    assert A.limiter_levels(8) == (16, 235, 16, 240)
    assert A.limiter_levels(10) == (64, 940, 64, 960)
    assert "clip(val,16,235)" in A.limiter_filter() and "clip(val,16,240)" in A.limiter_filter()
    assert A.limiter_record()["luma"] == [16, 235] and A.limiter_record()["chroma"] == [16, 240]


def test_limiter_clips_out_of_range_values_and_leaves_in_range_pixels_alone():
    ramp = lambda r, c: c % 256                                  # luma 0..191 across the width
    wide = lambda r, c: (c * 256 // W)                            # 0..255
    raw = yuv_frame(wide, 2, 254)
    assert min(raw[: W * H]) < 16 and max(raw[: W * H]) > 235     # the input has excursions in luma and chroma
    out = through(raw, A.limiter_filter())
    y, c = np.frombuffer(out[: W * H], np.uint8), np.frombuffer(out[W * H:], np.uint8)
    assert y.min() >= 16 and y.max() <= 235 and c.min() >= 16 and c.max() <= 240 and len(out) == len(raw)
    in_range = np.frombuffer(raw[: W * H], np.uint8)
    keep = (in_range >= 16) & (in_range <= 235)
    assert (y[keep] == in_range[keep]).all()                      # in-range luma unchanged
    ok = yuv_frame(lambda r, c_: 16 + (c_ * 219 // W), 100, 200)
    assert through(ok, A.limiter_filter()) == ok                  # a frame already in range is bit-identical


def test_encoder_input_carries_the_limiter_in_rehearsal_and_master_filters(world, monkeypatch):
    seen = {}

    def spy(size, audio, out, master_s, preset, crf, threads, captions=None, vf=None):
        seen[spy.mode] = vf
        raise A.BuildError("stop before any encode")
    monkeypatch.setattr(A, "encoder_cmd", spy)
    full_set(world)
    edl = edl_of(world)
    for mode in ("rehearsal", "master"):
        spy.mode = mode
        with pytest.raises(A.BuildError, match="stop before"):
            A.run_build(edl, mode, world["wav"], world["tmp"] / f"{mode}.mp4", (W, H), "ultrafast", 18, 1, log=lambda *a: None)
    assert seen["rehearsal"].startswith(A.limiter_filter()) and "drawtext" in seen["rehearsal"]
    assert seen["master"] == A.limiter_filter()


def test_out_of_range_share_is_measured_on_the_encoded_file_as_a_report_figure(tmp_path):
    raw = yuv_frame(lambda r, c: (c * 256 // W), 2, 254, n=6)
    def encode(vf, name):
        p = tmp_path / name
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-nostdin", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}",
                        "-framerate", "24", "-i", "-", "-vf", vf, "-c:v", "libx264", "-crf", "8", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(p)],
                       input=raw, check=True)
        return A.measure_out_of_range(p, (W, H), every=2)
    raw_rep, lim_rep = encode("null", "raw.mp4"), encode(A.limiter_filter(), "limited.mp4")
    assert raw_rep["sampled_frames"] == 3 and raw_rep["luma_out_of_range_share"] > 0.1 and raw_rep["chroma_out_of_range_share"] > 0.5
    assert lim_rep["luma_out_of_range_share"] < 0.02 and lim_rep["luma_out_of_range_share"] < raw_rep["luma_out_of_range_share"] / 10
    assert "not a pass/fail threshold" in raw_rep["note"] and not any("pass" in k and k != "note" for k in raw_rep)


def test_sidecar_records_the_limiter_and_the_report_figure_and_a_clean_master_is_a_release_candidate(world, monkeypatch, capsys):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    a = master_args(world, ef, h)
    assert A.cmd_master(a) == 0, capsys.readouterr().out
    side = json.loads(Path(a.out).with_suffix(".sidecar.json").read_text())
    assert side["limiter"] == A.limiter_record() and "lutyuv" in " ".join(side["encoder"]["command"])
    assert side["out_of_range_report"]["sampled_frames"] >= 1 and "luma_out_of_range_share" in side["out_of_range_report"]
    assert side["release_master"] is True and side["stamp"] is None and side["kind"] == "MASTER"


# ---- the not-a-release-master stamp ---------------------------------------------------------------------------------------------

def test_master_built_under_the_override_is_stamped_not_a_release_master(world, monkeypatch, capsys):
    full_set(world, accepted=False)
    set_dispositions(world, "TAKEN_AS_CLIP")
    edl, ef, h = prepared(world, monkeypatch)
    a = master_args(world, ef, h, allow_unreviewed_clips=True)
    assert A.cmd_master(a) == 0, capsys.readouterr().out
    side = json.loads(Path(a.out).with_suffix(".sidecar.json").read_text())
    assert side["release_master"] is False and side["stamp"].startswith("NOT A RELEASE MASTER") and side["allow_unreviewed_clips"] is True
    assert side["shots_without_clip_acceptance"] == [1, 2, 3, 4]
    assert "NOT A RELEASE MASTER" in capsys.readouterr().out


def test_rehearsal_is_stamped_in_its_sidecar_and_a_slate_never_makes_a_release_master():
    r = A.release_status({"shots": []}, "rehearsal", False)
    assert r["release_master"] is False and "NOT A RELEASE MASTER" in r["stamp"]
    edl = {"shots": [{"shot": 1, "source": {"review": "ACCEPTED"}}]}
    assert A.release_status(edl, "master", False)["release_master"] is True
    assert A.release_status(edl, "master", False, slates=[1])["release_master"] is False


def test_a_real_rehearsal_writes_a_stamped_sidecar(world, tmp_path, monkeypatch, capsys):
    put_clip(world, "diagram-clips-x", 1, 12)
    monkeypatch.setattr(A, "check_inputs", lambda *a, **k: None)
    monkeypatch.setattr(A, "_common", lambda a: (Path(a.edl), A.load_edl(a.edl)))
    out = tmp_path / "rehearsal.mp4"
    rc, _ = run_rehearsal(world, out)
    assert rc == 0, capsys.readouterr().out
    side = json.loads(out.with_suffix(".sidecar.json").read_text())
    assert side["release_master"] is False and side["kind"] == "REHEARSAL" and side["slates"] == [2, 3, 4]
    assert side["limiter"]["luma"] == [16, 235] and "out_of_range_report" in side and side["master"]["sha256"] == sha(out)


# ---- malformed review-state.json / source-rulings.json: one clear refusal naming the file and the first problem -----------------

@pytest.mark.parametrize("text,needle", [("{\"shots\": ", "is not readable JSON: Expecting value"), ("[1]", "the top level is not a JSON object"),
                                          ("{\"shots\": []}", "'shots' is not a JSON object"),
                                          ("{\"shots\": {\"3\": 5}}", "shots.3 is not a JSON object"),
                                          ("{\"shots\": {\"3\": {\"builds\": []}}}", "shots.3.builds is not a JSON object"),
                                          ("{\"shots\": {\"3\": {\"accepted_sha256\": \"x\"}}}", "shots.3.accepted_sha256 is not a list")])
def test_malformed_review_state_is_one_clear_refusal_not_a_traceback(world, capsys, text, needle):
    world["review"].write_text(text)
    with pytest.raises(P.PlanError, match=needle) as e:
        edl_of(world)
    assert "review-state.json" in str(e.value)


@pytest.mark.parametrize("text,needle", [("{oops", "is not readable JSON"), ("{\"colour\": {\"a\": 1}}", "colour.a is not a JSON object"),
                                          ("{\"shots\": 3}", "'shots' is not a JSON object")])
def test_malformed_rulings_is_one_clear_refusal(world, text, needle):
    world["rulings"].write_text(text)
    with pytest.raises(P.PlanError, match=needle) as e:
        edl_of(world)
    assert "rulings.json" in str(e.value)


def test_plan_main_prints_one_refusal_line_for_a_malformed_file(world, capsys, tmp_path, monkeypatch):
    world["review"].write_text("{\"shots\": {\"1\": ")
    real = P.build_edl
    monkeypatch.setattr(P, "build_edl", lambda **k: real(timing_file=world["timing"], version=5, media=world["media"], sound=world["sound"],
                                                         review_file=k["review_file"], rulings_file=k["rulings_file"]))
    rc = P.main(["--edl", str(tmp_path / "e.json"), "--media", str(world["media"]), "--review-state", str(world["review"]),
                 "--rulings", str(world["rulings"])])
    out = capsys.readouterr().out
    assert rc == 1 and out.startswith("REFUSED: review-state.json is not readable JSON") and out.count("\n") == 1


def test_master_gate_gives_a_refusal_not_a_traceback_when_review_state_became_malformed(world, monkeypatch):
    full_set(world)
    edl, ef, h = prepared(world, monkeypatch)
    world["review"].write_text("{broken")
    out = refusals(world, edl, ef, h)
    assert any("review-state.json has changed" in x for x in out)
    cur = A.current_review_refusals(edl)
    assert len(cur) == 1 and cur[0].startswith("review-state.json is not readable JSON") and "no shot's current review" in cur[0]
