"""filmreel: a 9:16 draft cut from the finished film with soft captions of its own words; nothing burned in."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

from eav import film, makestate, promo, reel, trailer, filmreel, site

from tests import _promofix as fx
from tests.test_p5_characterization import frozen, reel_block

PINS = Path(__file__).parent / "fixtures" / "p5" / "promo-pins.json"
LABEL = makestate.AI_LABEL
REEL_PY_SHA256 = "1a9e5b748502956323b8077f23496be579c6ae1988c02068e2296d5bb0d89643"   # eav/reel.py as P5 found it


@pytest.fixture(scope="module")
def spec():
    return fx.small_spec()


@pytest.fixture(scope="module")
def watched(tmp_path_factory):
    return fx.build(tmp_path_factory.mktemp("filmreel"))


@pytest.fixture(scope="module")
def cards(tmp_path_factory):
    d = tmp_path_factory.mktemp("cards")
    fx.cards(d)
    return d


@pytest.fixture(scope="module")
def segs(spec):
    return filmreel.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), spec)


@pytest.fixture(scope="module")
def made(watched, cards, segs, spec, tmp_path_factory):
    d = tmp_path_factory.mktemp("reel")
    vtt = d / "reel.vtt"
    vtt.write_text(filmreel.captions(fx.timing(), fx.units(), "en", segs, spec=spec), encoding="utf-8")
    return d / "reel.mp4", vtt, filmreel.render(watched.mp4, segs, vtt, cards, d / "reel.mp4", language="en", spec=spec)


def _gray(path, t, size):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", str(path), "-frames:v", "1", "-vf",
                          "format=gray", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).astype(float).reshape(size[1], size[0])


def test_plan_is_whole_sentences_within_the_spec(segs, spec):
    assert segs == filmreel.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), spec)
    rl = spec["reel"]
    xf = rl["crossfade_s"]
    total = rl["card_seconds"] + sum(s["t1"] - s["t0"] for s in segs) - xf * len(segs)
    assert 0 < total <= rl["max_seconds"]
    assert not any(s["scene"] == "s04" for s in segs) and [s["t0"] for s in segs] == sorted(s["t0"] for s in segs)
    starts = {a for _, a, _ in fx.UNITS}
    assert all(any(s["t0"] + xf == pytest.approx(a) for a in starts) for s in segs)
    tight = {**spec, "reel": {**rl, "max_seconds": 1.0}}
    with pytest.raises(ValueError, match="fits"):
        filmreel.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), tight)


def test_reel_is_nine_by_sixteen(made, spec):
    out, vtt, got = made
    info = promo.probe(out)
    assert (info["width"], info["height"]) == (1080, 1920) == (got["width"], got["height"]) == (reel.W, reel.H)
    assert info["seconds"] <= spec["reel"]["max_seconds"] and info["audio"]
    assert info["tags"].get("comment") == film.DISCLOSURE_META


def test_picture_is_the_whole_film_frame_with_nothing_drawn(watched, made):
    out, vtt, got = made
    ph = round(1080 * fx.SIZE[1] / fx.SIZE[0])
    top = (1920 - ph) // 2
    bar = np.array([sum(film.CARD_BG) / 3.0])   # the Maison canvas colour in gray, loosely
    for s in got["segments"]:
        t_cut, t_film = fx.mid_times(s)
        f = _gray(out, t_cut - 0.004, (1080, 1920))
        ref = fx.frame(watched.mp4, t_film, (1080, ph)).reshape(ph, 1080)
        band = f[top:top + ph]
        assert fx.psnr(band, ref) > 28, fx.psnr(band, ref)           # the whole 16:9 frame, scaled, not a crop of it
        assert fx.psnr(band[:, :60], ref[:, :60]) > 26 and fx.psnr(band[:, -60:], ref[:, -60:]) > 26   # both edges are there
        above, below = f[:top - 2], f[top + ph + 2:]
        for region in (above, below):                                  # nothing is burned into the bars
            assert region.max() - region.min() <= 2 and abs(region.mean() - bar[0]) < 8


def _words(lines) -> list:
    return [w for l in lines for w in l.split()]


def test_caption_words_are_film_words(segs, spec, made):
    vtt = filmreel.captions(fx.timing(), fx.units(), "en", segs, spec=spec)
    cues = filmreel.parse_vtt(vtt)
    film_cues = filmreel.parse_vtt(film.captions(fx.timing(), fx.units(), "en"))
    want = []
    for s in segs:
        want += [c[2] for c in film_cues if s["t0"] <= (c[0] + c[1]) / 2 <= s["t1"]]
    assert [c[2] for c in cues] == want and cues
    # and they are the narrated sentences of those ranges, in order
    spoken = [fx.TEXTS[k] for k, a, b in fx.UNITS if any(s["t0"] <= (a + b) / 2 <= s["t1"] for s in segs)]
    assert _words([l for c in cues for l in c[2]]) == _words(spoken)
    # re-timed into the reel, in order, never negative, ending inside the reel
    assert [c[0] for c in cues] == sorted(c[0] for c in cues) and cues[0][0] >= 0
    assert all(a < b for a, b, _ in cues)
    assert made[2]["seconds"] >= cues[-1][1]
    # the sidecar on disk is exactly that text
    assert made[1].read_text(encoding="utf-8") == vtt


def test_caption_retiming_matches_the_render(segs, spec, made):
    got = made[2]
    fps = spec["reel"]["fps"]
    assert [round(a, 6) for a in filmreel.positions(segs, fps, spec["reel"]["crossfade_s"])] == [s["at"] for s in got["segments"]]


def test_soft_captions_only(watched, cards, segs, spec, made):
    out, vtt, got = made
    assert promo.probe(out)["subtitles"] == ["mov_text"] and vtt.is_file() and got["captions_sha256"] == hashlib.sha256(vtt.read_bytes()).hexdigest()
    g = filmreel.graph(watched.mp4, segs, cards, language="en", spec=spec)
    assert "subtitles" not in g["video"] and "drawtext" not in g["video"] and "ass=" not in g["video"]
    # the track carries the sidecar's cue text
    txt = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-map", "0:s:0", "-f", "webvtt", "-"], check=True,
                         capture_output=True, text=True).stdout
    assert _words([l for c in filmreel.parse_vtt(txt) for l in c[2]]) == _words([l for c in filmreel.parse_vtt(vtt.read_text("utf-8")) for l in c[2]])
    for bad in ("burn", "hard"):
        raw = json.loads(promo.SPEC_PATH.read_text(encoding="utf-8"))
        assert raw["reel"]["captions"] == "soft" and bad not in json.dumps(raw["reel"])


def test_reel_label_on_card_sidecar_and_post(watched, cards, segs, spec, tmp_path):
    line = film.label_line(LABEL, "en")
    src_vtt = filmreel.captions(fx.timing(), fx.units(), "en", segs, spec=spec)
    der_vtt = filmreel.captions(fx.timing(), fx.units(), "en", segs, label=LABEL, spec=spec)
    assert f"NOTE {line}" not in src_vtt and "NOTE" not in src_vtt
    lines = der_vtt.split("\n")
    assert lines[0] == "WEBVTT" and lines[2] == f"NOTE {line}"
    assert filmreel.parse_vtt(der_vtt) == filmreel.parse_vtt(src_vtt)   # the NOTE changes no cue
    side = tmp_path / "d.vtt"
    side.write_text(der_vtt, encoding="utf-8")
    g_der = filmreel.graph(watched.mp4, segs, cards, label=LABEL, language="en", role="translation", spec=spec)
    g_src = filmreel.graph(watched.mp4, segs, cards, language="en", role="source", spec=spec)
    assert line in g_der["video"] and g_der["video"].count("drawtext") == 1
    assert "drawtext" not in g_src["video"] and line not in g_src["video"]
    out = tmp_path / "d.mp4"
    got = filmreel.render(watched.mp4, segs, side, cards, out, label=LABEL, language="en", role="translation", spec=spec)
    assert promo.probe(out)["subtitles"] == ["mov_text"] and got["captions_sha256"] == hashlib.sha256(side.read_bytes()).hexdigest()
    # a derived language without the label is refused on every surface
    with pytest.raises(ValueError, match="translation"):
        filmreel.render(watched.mp4, segs, side, cards, tmp_path / "n.mp4", label=None, language="en", role="translation", spec=spec)
    plain = tmp_path / "plain.vtt"
    plain.write_text(src_vtt, encoding="utf-8")
    with pytest.raises(ValueError, match="sidecar"):
        filmreel.render(watched.mp4, segs, plain, cards, tmp_path / "m.mp4", label=LABEL, language="en", role="translation", spec=spec)
    with pytest.raises(ValueError, match="missing"):
        filmreel.render(watched.mp4, segs, tmp_path / "none.vtt", cards, tmp_path / "k.mp4", language="en", spec=spec)
    assert not any((tmp_path / n).exists() for n in ("n.mp4", "m.mp4", "k.mp4"))
    # the post text
    body = [l for c in filmreel.parse_vtt(src_vtt) for l in c[2]]
    post_src = filmreel.post_text("A Test Title", body)
    post_der = filmreel.post_text("A Test Title", body, label=LABEL, language="en")
    assert line in post_der and line not in post_src and LABEL not in post_src
    for post in (post_src, post_der):
        assert post.count(reel.CAPTION_DISCLOSURE) == 1 and all(t in post for t in site.tags(reel.REQUIRED_TAGS))
        assert post.startswith("A Test Title\n\n") and all(l in post for l in body)
    assert filmreel.post_text("T", [reel.CAPTION_DISCLOSURE, "x"]).count(reel.CAPTION_DISCLOSURE) == 1
    with pytest.raises(ValueError):
        filmreel.post_text("", body)
    with pytest.raises(ValueError):
        filmreel.post_text("T", [])


def test_label_is_held_to_the_constant_without_a_role(watched, cards, segs, spec, tmp_path):
    side = tmp_path / "x.vtt"
    side.write_text(filmreel.captions(fx.timing(), fx.units(), "en", segs, spec=spec), encoding="utf-8")
    for bad in ("AI-translated", "ai translation"):
        with pytest.raises(ValueError, match="translation"):
            filmreel.graph(watched.mp4, segs, cards, label=bad, language="en", spec=spec)
        with pytest.raises(ValueError, match="translation"):
            filmreel.render(watched.mp4, segs, side, cards, tmp_path / "x.mp4", label=bad, language="en", spec=spec)
        with pytest.raises(ValueError, match="translation"):
            filmreel.captions(fx.timing(), fx.units(), "en", segs, label=bad, spec=spec)
    assert not (tmp_path / "x.mp4").exists()


def test_reel_route_untouched():
    assert hashlib.sha256((Path(reel.__file__)).read_bytes()).hexdigest() == REEL_PY_SHA256
    assert reel_block() == frozen()["reel"]
    assert (reel.W, reel.H, reel.FPS) == (1080, 1920, 24) and "crop=" in Path(reel.__file__).read_text(encoding="utf-8")
    # the film-cut reel is a different module and never the Squint route's assembly
    src = Path(filmreel.__file__).read_text(encoding="utf-8")
    assert "reel.assemble" not in src and "crop=" not in src


def test_filmreel_deterministic(watched, cards, segs, spec, made, tmp_path):
    out, vtt, got = made
    again = filmreel.render(watched.mp4, segs, vtt, cards, tmp_path / "again.mp4", language="en", spec=spec)
    assert again["sha256"] == got["sha256"]


def test_filmreel_bytes_frozen(made):
    rec = json.loads(PINS.read_text(encoding="utf-8"))["filmreel"]
    fx.skip_unless_recorded(rec)
    assert made[2]["sha256"] == rec["sha256"] and made[2]["captions_sha256"] == rec["captions_sha256"]


def test_reel_loudness_and_peak(made, spec):
    from eav import mix
    m = mix.measure(made[0])
    ld = spec["loudness"]
    assert abs(m["lufs"] - ld["target"]) <= ld["tolerance"] and m["true_peak"] <= ld["true_peak_max"]
