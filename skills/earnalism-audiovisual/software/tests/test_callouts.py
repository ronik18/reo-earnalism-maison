"""C4 callout cartouches and C5 slide transition (references/sekalnama-study.md): both opt-in. A default plan (no
`slide`, no `callouts`) keeps its exact shot cache keys and its exact filter graph."""
import copy
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pytest

from eav import callouts, film, qc, shotplan
from tests import _media as m
from tests import test_shotplan as tsp

# Pinned from the code BEFORE C4/C5 existed (git HEAD of film.py): a default shot's cache key and the picture part of
# a default three-clip assembly (one 0.5 s dissolve, one hard cut, the default fade-out).
DEFAULT_KEY = "a68bec5a50b7599632a307e12dec84217f92539d0b7b861ef8f4c3b4e0d20d45"
DEFAULT_GRAPH = [
    "[0:v]settb=AVTB,fps=24,format=yuv420p,setsar=1,trim=end_frame=24,setpts=PTS-STARTPTS[v0]",
    "[1:v]settb=AVTB,fps=24,format=yuv420p,setsar=1,trim=end_frame=24,setpts=PTS-STARTPTS[v1]",
    "[2:v]settb=AVTB,fps=24,format=yuv420p,setsar=1,trim=end_frame=24,setpts=PTS-STARTPTS[v2]",
    "[v0][v1]xfade=transition=fade:duration=0.500000:offset=0.500000[x0]",
    "[x0][v2]xfade=transition=fade:duration=0.041667:offset=1.458333[x1]",
    "[x1]format=yuv444p16le,fade=t=out:s=21:n=38,format=yuv420p[pf]",
    "[pf]null[body]",
    "[body]null[vv]",
    "[vv]null[v]",
]


def _clips(d, n=3, seconds=2, size="320x180"):
    out = []
    for i in range(n):
        p = Path(d) / f"c{i}.mp4"
        m.ff("-f", "lavfi", "-i", f"testsrc2=s={size}:r=24:d={seconds}", "-vf", f"hue=h={i * 90}",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24", str(p))
        out.append(p)
    return out


def _graph_of(monkeypatch, tmp, lens, trans, **kw):
    """The picture part of the filter graph assemble_shots hands ffmpeg (up to the final [v] label), without encoding."""
    clips = _clips(tmp, len(lens), int(max(lens)) + 1)
    audio = Path(tmp) / "a.wav"
    m.sine_wav(audio, sum(lens))
    seen, real = {}, film._ffmpeg

    def fake(args, *a, **k):
        if "-filter_complex_script" not in args:
            return real(args, *a, **k)
        seen["g"] = Path(args[args.index("-filter_complex_script") + 1]).read_text()
        seen["args"] = list(args)

    monkeypatch.setattr(film, "_ffmpeg", fake)
    film.assemble_shots(clips, lens, trans, audio, Path(tmp) / "f.mp4", **kw)
    parts = seen["g"].split(";")
    return parts[:next(i for i, p in enumerate(parts) if p.endswith("[v]")) + 1], seen["args"]


# ---------------------------------------------------------------- C5: the slide transition
def test_slide_is_a_plan_transition_with_one_constant():
    assert "slide" in shotplan.TRANSITIONS
    assert shotplan.SLIDE_S == film.SLIDE_S == 0.6
    assert film.XFADE["slide"] == "slideleft"
    assert [film.transition_seconds(t) for t in ("cut", "match", "dissolve", "slide")] == [0.0, 0.0, 0.8, 0.6]


def _slide_input(**shot2):
    sc = tsp._scene()
    sc["shots"][1]["transition_in"] = "slide"
    sc["shots"][1].update(shot2)
    return sc


def test_plan_accepts_and_refuses_the_slide_transition():
    p = shotplan.plan(_slide_input(), tsp.FIX["timing"], tsp.FIX["bible"])
    assert p["shots"][1]["transition_in"] == "slide"
    assert "callouts" not in p["shots"][1]
    sc = _slide_input(transition_in="wipe")
    with pytest.raises(ValueError, match="transition_in"):
        shotplan.plan(sc, tsp.FIX["timing"], tsp.FIX["bible"])


def test_edit_lengths_accounts_for_the_slide_overlap_exactly_as_a_dissolve():
    for kind, secs in (("dissolve", 0.8), ("slide", 0.6)):
        t = film.transition_seconds(kind)
        assert t == secs
        lens, ov = film.edit_lengths([3.0, 3.0, 3.0], [t, 0.0], 24)
        frames, ovf = [round(x * 24) for x in lens], [round(x * 24) for x in ov]
        assert ovf == [round(secs * 24), 1]
        assert sum(frames) - sum(ovf) == 9 * 24                       # the film is as long as the narration
        first_out = frames[0] - ovf[0]
        assert (first_out + ovf[0] / 2) / 24 == pytest.approx(3.0, abs=1 / 24)  # centred on the planned boundary
    lens, ov = film.edit_lengths([2.0, 1.5], [film.SLIDE_S], 24)
    assert round(ov[0] * 24) == 14
    assert [round(x * 24) for x in lens] == [48 + 7, 36 + 7]                    # each side gives half of 14 frames
    # the plan's own estimate of a shot's render length uses the same overlap
    shots = [{"n": 1, "start": 0.0, "end": 2.0, "transition_in": "cut"},
             {"n": 2, "start": 2.0, "end": 3.5, "transition_in": "slide"}]
    need = shotplan.render_frames(shots)
    assert need[1] == 48 + 1 + 14 // 2                    # its cut (1 frame, whole) and half the slide into shot 2
    assert need[2] == 36 + (14 - 14 // 2) + shotplan._f(shotplan.DISSOLVE_S) // 2    # the other half, and the worst-case exit


def test_assemble_draws_a_slide_as_xfade_slideleft_with_the_right_offset_and_duration(monkeypatch, tmp_path):
    lens, ov = film.edit_lengths([3.0, 3.0, 3.0], [film.SLIDE_S, 0.0], 24)
    g, _ = _graph_of(monkeypatch, tmp_path, lens, ov, kinds=film.xfade_kinds(["slide", "cut"]))
    x = [p for p in g if "xfade" in p]
    f0 = round(lens[0] * 24)
    o0 = round(ov[0] * 24)
    assert o0 == 14
    assert f"xfade=transition=slideleft:duration={14 / 24:.6f}:offset={(f0 - 14) / 24:.6f}" in x[0]
    assert "xfade=transition=fade:" in x[1]          # the hard cut after it is still a 1-frame fade
    assert film.xfade_kinds(["cut", "dissolve", "match"]) is None
    with pytest.raises(ValueError, match="xfade kind"):
        _graph_of(monkeypatch, tmp_path, [1.0, 1.0], [0.5], kinds=["wipeleft"])


def test_a_slide_film_has_the_planned_frame_count_and_is_not_flagged_by_qc(tmp_path):
    clips = _clips(tmp_path, 3, 3, "320x180")
    audio = tmp_path / "a.wav"
    m.sine_wav(audio, 6.0)
    lens, ov = film.edit_lengths([2.0, 2.0, 2.0], [film.SLIDE_S, film.SLIDE_S], 24)
    out = tmp_path / "s.mp4"
    info = film.assemble_shots(clips, lens, ov, audio, out, fade_out_s=0, kinds=film.xfade_kinds(["slide", "slide"]))
    assert info["frames"] == 6 * 24
    assert qc.frame_hitches(out) == []
    assert qc.flashes(out)["max_per_s"] <= qc.FLASH_MAX_PER_S


@pytest.mark.parametrize("a, b", [
    ("geq=lum='30':cb=128:cr=128", "geq=lum='220':cb=128:cr=128"),
    ("geq=lum='if(lt(hypot(X-250,Y-60),40),240,25)':cb=128:cr=128", "geq=lum='if(lt(hypot(X-70,Y-120),50),250,60)':cb=128:cr=128"),
    ("geq=lum='X*255/320':cb=128:cr=128", "geq=lum='255-X*255/320':cb=128:cr=128"),
])
def test_qc_hitch_gate_does_not_read_a_slide_between_unlike_pictures_as_a_hitch(tmp_path, a, b):
    """qc's hitch gate (a lone luma step inside a smooth run) judged on slides over flat, blob and gradient pictures."""
    clips = []
    for i, vf in enumerate((a, b)):
        p = tmp_path / f"s{i}.mp4"
        m.ff("-f", "lavfi", "-i", f"nullsrc=s=320x180:r=24:d=4,{vf}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-crf", "4", str(p))
        clips.append(p)
    audio = tmp_path / "a.wav"
    m.sine_wav(audio, 6.0)
    lens, ov = film.edit_lengths([3.0, 3.0], [film.SLIDE_S], 24)
    out = tmp_path / "slide.mp4"
    film.assemble_shots(clips, lens, ov, audio, out, fade_out_s=0, kinds=["slideleft"])
    assert qc.frame_hitches(out) == []
    assert qc.flashes(out)["max_per_s"] == 0


def test_staged_join_keeps_the_slide_kinds(monkeypatch, tmp_path):
    clips = _clips(tmp_path, 5, 2)
    audio = tmp_path / "a.wav"
    m.sine_wav(audio, 5.0)
    lens, ov = film.edit_lengths([1.0] * 5, [film.SLIDE_S, 0.0, film.SLIDE_S, 0.0])
    kinds = film.xfade_kinds(["slide", "cut", "slide", "cut"])
    plain = film.assemble_shots(clips, lens, ov, audio, tmp_path / "plain.mp4", kinds=kinds)
    seen = []
    real = film._join_segment
    monkeypatch.setattr(film, "_join_segment", lambda *a, **k: (seen.append(a[5] if len(a) > 5 else k.get("K")), real(*a, **k))[1])
    monkeypatch.setattr(film, "STAGE_INPUTS", 2)
    staged = film.assemble_shots(clips, lens, ov, audio, tmp_path / "staged.mp4", kinds=kinds)
    assert staged["frames"] == plain["frames"]
    assert seen == [["slideleft"], ["slideleft"], []]     # segments of 2, 2 and 1 clips; the cut between 2 and 3 is a fade


# ---------------------------------------------------------------- C4: callouts in the plan
CO = {"text": "Calcutta, 1857", "at": 1.0, "dur": 2.0, "pos": "upper-left"}


def _plan_with(*cs):
    sc = tsp._scene()
    sc["shots"][1]["callouts"] = list(cs)
    return shotplan.plan(sc, tsp.FIX["timing"], tsp.FIX["bible"])


def test_plan_carries_callouts_only_when_asked():
    base = tsp._plan()
    assert all("callouts" not in s for s in base["shots"])
    p = _plan_with(CO)
    assert p["shots"][1]["callouts"] == [CO]
    assert [s for s in p["shots"] if "callouts" in s] == [p["shots"][1]]
    assert all(c != "R14" for c, _ in shotplan.check(p))


@pytest.mark.parametrize("bad, why", [
    ({"text": "x" * 25}, "at most 24"),
    ({"text": ""}, "non-empty"),
    ({"text": " pad"}, "non-empty"),
    ({"pos": "middle"}, "pos must be"),
    ({"at": -0.1}, "at >= 0"),
    ({"dur": 0.5}, "dur >= 1"),
    ({"at": 4.0, "dur": 2.0}, "shot is"),            # shot 2 is 5.87 s long
    ({"at": "1"}, "at >= 0"),
])
def test_plan_refuses_a_bad_callout(bad, why):
    with pytest.raises(ValueError, match=why):
        _plan_with({**CO, **bad})


def test_plan_refuses_malformed_callouts():
    for raw in ([], [{"text": "a"}], [{**CO, "extra": 1}], "label", [CO, CO, CO, CO]):
        sc = tsp._scene()
        sc["shots"][1]["callouts"] = raw
        with pytest.raises(ValueError, match="callout"):
            shotplan.plan(sc, tsp.FIX["timing"], tsp.FIX["bible"])


def test_two_callouts_may_share_the_shot_but_not_the_same_place_at_once():
    _plan_with(CO, {**CO, "pos": "lower-right"})                          # same time, different places: fine
    _plan_with(CO, {**CO, "at": 3.0, "dur": 1.5})                         # same place, one after the other: fine
    with pytest.raises(ValueError, match="overlaps callout 1"):
        _plan_with(CO, {**CO, "at": 2.0, "dur": 1.5})


def test_check_reports_r14_for_a_hand_edited_plan():
    p = _plan_with(CO)
    assert not [c for c, _ in shotplan.check(p) if c == "R14"]
    bad = copy.deepcopy(p)
    bad["shots"][1]["callouts"][0]["pos"] = "centre"
    assert [c for c, _ in shotplan.check(bad) if c == "R14"] == ["R14"]
    bad["shots"][1]["callouts"][0] = {**CO, "at": 5.0}                    # runs past the end of the shot
    assert [c for c, _ in shotplan.check(bad) if c == "R14"] == ["R14"]


def test_every_position_is_inside_the_safe_area_and_clear_of_the_caption_bands():
    size = (1920, 1080)
    longest = callouts.box(callouts.estimate_width("x" * callouts.MAX_CHARS, size), "upper-left", size)
    assert (longest[2] - longest[0]) < 0.5 * size[0]                      # two of them fit side by side
    for pos in callouts.POSITIONS:
        b = callouts.box(callouts.estimate_width("x" * callouts.MAX_CHARS, size), pos, size)
        assert callouts.box_problem(b, size) is None, pos
        sx0, sy0, sx1, sy1 = callouts.safe_rect(size)
        assert sx0 <= b[0] and b[2] <= sx1 and sy0 <= b[1] and b[3] <= sy1
    assert callouts.box_problem((0, 500, 400, 560), size) == "leaves the title-safe area"
    assert callouts.box_problem((200, 900, 600, 960), size)               # in the caption band
    assert callouts.box_problem((1500, 120, 1850, 170), size)             # under the logo lockup (top-right)


def test_the_geometry_mirrors_the_captions_and_the_logo():
    W, H = film.FRAME
    fonts, cpx = film._caption_fonts(film._default_fonts_dir(), H)
    assert cpx == callouts.type_px((W, H))
    lines2 = film.caption_baselines(["a", "b"], (W, H), cpx, "bottom")
    assert min(lines2) - cpx >= callouts.CAP_BOTTOM_TOP * H - 1                    # the bottom band starts below the reserve
    top2 = film.caption_baselines(["a", "b"], (W, H), cpx, "top", widest=1e9)      # pushed under the logo
    assert max(top2) + round(cpx * 0.42) <= callouts.CAP_TOP_BOTTOM * H
    lw, mg = int(W * film.LOGO_WIDTH_FRAC), int(W * film.LOGO_MARGIN_FRAC)
    assert mg + int(lw * film.LOGO_ASPECT) < callouts.CAP_TOP_BOTTOM * H           # the logo is inside the top band


def test_the_default_style_is_documented_dark_red_gold_white():
    assert callouts.FILL[0] > 2 * max(callouts.FILL[1:]) and callouts.INK == (255, 255, 255)
    assert callouts.BORDER == film.CARD_GOLD


# ---------------------------------------------------------------- C4: the picture
def _inside_safe(bbox, size):
    sx0, sy0, sx1, sy1 = callouts.safe_rect(size)
    return bbox[0] >= sx0 and bbox[1] >= sy0 and bbox[2] <= sx1 and bbox[3] <= sy1


@pytest.mark.parametrize("text", ["Calcutta, 1857", "ঠাকুরদা কলকাতা ১৮৫৭", "Hemshashi"])
@pytest.mark.parametrize("pos", callouts.POSITIONS)
def test_a_rendered_cartouche_lies_inside_the_safe_area(text, pos):
    size = film.FRAME
    fonts, _ = film._caption_fonts(film._default_fonts_dir(), size[1])
    img = callouts.image([(text, pos)], size, fonts)
    a = np.asarray(img)[:, :, 3]
    ys, xs = np.nonzero(a)
    bbox = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    assert _inside_safe(bbox, size)
    assert callouts.box_problem(bbox, size) is None
    rgb = np.asarray(img)[:, :, :3][a == 255]
    assert (rgb == callouts.FILL).all(axis=1).mean() > 0.5               # mostly the dark red fill
    assert (rgb == callouts.INK).all(axis=1).any() and (rgb == callouts.BORDER).all(axis=1).any()


def test_a_label_too_wide_for_the_safe_area_is_refused_at_the_render():
    size = film.FRAME
    fonts, _ = film._caption_fonts(film._default_fonts_dir(), size[1])
    with pytest.raises(ValueError, match="safe|band"):
        callouts.image([("W" * 60, "upper-left")], size, fonts)


def test_assemble_draws_the_callout_only_while_it_shows_inside_the_safe_area(tmp_path):
    size = (640, 360)
    clips = [tmp_path / "flat.mp4"]
    m.ff("-f", "lavfi", "-i", "color=c=0x303030:s=640x360:r=24:d=4", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-r", "24", str(clips[0]))      # a flat picture: only the label differs from the plain film
    audio = tmp_path / "a.wav"
    m.sine_wav(audio, 4.0)
    plain, with_co = tmp_path / "p.mp4", tmp_path / "c.mp4"
    film.assemble_shots(clips, [4.0], [], audio, plain, fade_out_s=0)
    info = film.assemble_shots(clips, [4.0], [], audio, with_co, fade_out_s=0,
                               callouts=[(1.0, 3.0, "Calcutta, 1857", "upper-left")])
    assert info["frames"] == 96

    def frame(path, n):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"select=eq(n\\,{n})", "-frames:v", "1",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(size[1], size[0], 3).astype(int)

    for n, shown in ((12, False), (36, True), (60, True), (84, False)):
        diff = np.abs(frame(plain, n) - frame(with_co, n)).sum(axis=2) > 24
        if not shown:
            assert diff.sum() < 20, n
            continue
        ys, xs = np.nonzero(diff)
        assert len(xs) > 500, n
        fonts, _ = film._caption_fonts(film._default_fonts_dir(), size[1])
        want = callouts.box(film._line_width("Calcutta, 1857", fonts), "upper-left", size)
        assert callouts.box_problem(want, size) is None and _inside_safe(want, size)
        tol = 8   # the encode's ringing around the label's edge
        assert xs.min() >= want[0] - tol and ys.min() >= want[1] - tol
        assert xs.max() + 1 <= want[2] + tol and ys.max() + 1 <= want[3] + tol


def test_callouts_on_the_film_timeline():
    shot = {"callouts": [CO, {**CO, "at": 3.5, "dur": 1.0, "pos": "lower-right"}]}
    assert callouts.film_timeline([(shot, 10.0), ({}, 20.0)]) == [
        (11.0, 13.0, "Calcutta, 1857", "upper-left"), (13.5, 14.5, "Calcutta, 1857", "lower-right")]


# ---------------------------------------------------------------- the default plan is untouched
def _key_inputs(tmp):
    img = Path(tmp) / "still.png"
    img.write_bytes(b"fixed-bytes")
    shot = {"n": 1, "start": 0.0, "end": 2.0, "motion": "static", "layer": "present", "transition_in": "cut",
            "seconds": 2.0}
    return shot, {"image": img}


def test_default_shot_cache_key_is_byte_identical_to_before(tmp_path):
    shot, assets = _key_inputs(tmp_path)
    assert film.CODE_VERSION == "film-shots-2"
    assert film._shot_key(shot, assets, 24) == DEFAULT_KEY


def test_callouts_and_slide_enter_the_shot_key_only_when_present(tmp_path):
    shot, assets = _key_inputs(tmp_path)
    keys = {film._shot_key(s, assets, 24) for s in (
        shot, {**shot, "callouts": [CO]}, {**shot, "callouts": [{**CO, "text": "other"}]},
        {**shot, "transition_in": "slide"})}
    assert len(keys) == 4
    assert film._shot_key(dict(shot), assets, 24) == DEFAULT_KEY


def test_default_plan_has_no_slide_or_callouts_keys():
    p = tsp._plan()
    assert all("callouts" not in s and s["transition_in"] != "slide" for s in p["shots"])
    assert shotplan.render_frames(p["shots"]) == shotplan.render_frames(copy.deepcopy(p["shots"]))


def test_default_filter_graph_is_unchanged(monkeypatch, tmp_path):
    g, args = _graph_of(monkeypatch, tmp_path, [1.0, 1.0, 1.0], [0.5, 0.0])
    assert g == DEFAULT_GRAPH
    g2, _ = _graph_of(monkeypatch, tmp_path, [1.0, 1.0, 1.0], [0.5, 0.0], kinds=None, callouts=None)
    assert g2 == DEFAULT_GRAPH
    g3, _ = _graph_of(monkeypatch, tmp_path, [1.0, 1.0, 1.0], [0.5, 0.0], callouts=[])
    assert g3 == DEFAULT_GRAPH


def test_the_callout_overlay_is_in_the_graph_before_the_burned_captions(monkeypatch, tmp_path):
    vtt = tmp_path / "c.vtt"
    vtt.write_text("WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nHello\n\n", encoding="utf-8")
    g, args = _graph_of(monkeypatch, tmp_path, [1.0, 1.0, 1.0], [0.5, 0.0],
                        callouts=[(0.5, 1.5, "Calcutta, 1857", "upper-left")])
    assert g[:9][:7] == DEFAULT_GRAPH[:7] and g[7] == "[body]null[vv]"
    assert any(p == "[vv][co]overlay=format=auto:eof_action=pass[vc]" for p in g)
    assert g[-1] == "[vc]null[v]"
    assert args.count("-f") >= 1 and "concat" in args
    g, _ = _graph_of(monkeypatch, tmp_path, [1.0, 1.0, 1.0], [0.5, 0.0], captions_vtt=vtt, burn=True,
                     callouts=[(0.5, 1.5, "Calcutta, 1857", "upper-left")])
    assert "[vv][co]overlay=format=auto:eof_action=pass[vc]" in g
    assert g[-1] == "[vc][cap]overlay=format=auto:eof_action=pass[v]"
    assert g.index("[vv][co]overlay=format=auto:eof_action=pass[vc]") < len(g) - 1
