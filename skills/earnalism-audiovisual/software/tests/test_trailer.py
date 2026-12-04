"""trailer: whole-sentence segments of the finished film between its own cards."""
import json
import re
from pathlib import Path

import pytest

from eav import film, makestate, promo, shotscore, trailer

from tests import _promofix as fx

PINS = Path(__file__).parent / "fixtures" / "p5" / "promo-pins.json"
LABEL = makestate.AI_LABEL


@pytest.fixture(scope="module")
def spec():
    return fx.small_spec()


@pytest.fixture(scope="module")
def watched(tmp_path_factory):
    return fx.build(tmp_path_factory.mktemp("trailer"))


@pytest.fixture(scope="module")
def cards(tmp_path_factory):
    d = tmp_path_factory.mktemp("cards")
    fx.cards(d)
    return d


@pytest.fixture(scope="module")
def segs(spec):
    return trailer.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), spec)


@pytest.fixture(scope="module")
def made(watched, cards, segs, spec, tmp_path_factory):
    out = tmp_path_factory.mktemp("out") / "trailer.mp4"
    return out, trailer.render(watched.mp4, segs, cards, out, language="en", spec=spec)


def test_plan_is_whole_sentences_best_scored_in_film_order(segs, spec):
    assert segs == trailer.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), spec)   # deterministic
    assert [s["t0"] for s in segs] == sorted(s["t0"] for s in segs)
    xf = spec["trailer"]["crossfade_s"]
    first = fx.UNITS[0]
    assert segs[0]["t0"] == pytest.approx(first[1] - xf)   # episode 1's hook opens it
    starts = {a for _, a, _ in fx.UNITS}
    ends = {b for _, _, b in fx.UNITS}
    for s in segs:   # every segment is whole sentences plus the silence around them
        assert any(s["t0"] + xf == pytest.approx(a) for a in starts) and any(s["t1"] - xf == pytest.approx(b) for b in ends)
        assert set(s) == {"t0", "t1", "scene", "shot"}
    assert all(a["t1"] <= b["t0"] + 1e-9 for a, b in zip(segs, segs[1:]))
    assert not any(s["scene"] == "s04" or s["t1"] > 29.5 for s in segs)   # nothing from the resolution
    # the best-scored shot among the cut sentences is the one named, and the highest-scoring sentence is in
    assert any(s["scene"] == "s02" and s["shot"] == 2 for s in segs)
    cards_s = sum(spec["trailer"]["card_seconds"].values())
    total = cards_s + sum(s["t1"] - s["t0"] for s in segs) - xf * (len(segs) + 1)
    lo, hi = spec["trailer"]["seconds"]
    assert lo <= total <= hi


def test_plan_prefers_higher_scores(spec):
    low = [{**r, "score": 10 if r["scene"] == "s02" else r["score"]} for r in fx.shot_rows()]
    a = trailer.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), spec)
    b = trailer.plan(fx.timing(), low, fx.episodes_plan(), spec)
    assert any(s["scene"] == "s02" for s in a) and a != b
    assert sum(s["scene"] == "s02" for s in b) < sum(s["scene"] == "s02" for s in a)


def test_plan_never_scores_an_unscored_sentence(spec):
    rows = [{**r, "score": None} if r["scene"] == "s02" else r for r in fx.shot_rows()]
    assert not any(s["scene"] == "s02" for s in trailer.plan(fx.timing(), rows, fx.episodes_plan(), spec))


def test_every_segment_is_a_film_range(watched, made, segs):
    out, got = made
    assert [{k: s[k] for k in ("t0", "t1", "scene", "shot")} for s in got["segments"]] == segs
    dur = promo.probe(watched.mp4)["seconds"]
    for s in got["segments"]:
        assert 0 <= s["t0"] < s["t1"] <= dur + 1e-6
        t_cut, t_film = fx.mid_times(s)
        a, b = fx.frame(out, t_cut), fx.frame(watched.mp4, t_film)
        assert fx.psnr(a, b) > 30, (s, fx.psnr(a, b))
    # a frame of the wrong film time is not a match (the check can fail)
    last = got["segments"][-1]
    t_cut, t_film = fx.mid_times(last)
    assert fx.psnr(fx.frame(out, t_cut), fx.frame(watched.mp4, t_film + 0.5)) < 25


def test_cuts_only_in_pauses(segs):
    rows = [{"start": a, "end": b} for _, a, b in fx.UNITS]
    for s in segs:
        assert shotscore.pause_ok(s["t0"], rows) and shotscore.pause_ok(s["t1"], rows)
    assert not shotscore.pause_ok(10.0, rows)   # mid-sentence is no pause (the helper discriminates)


def test_no_cut_inside_a_short_pause(spec):
    """Two sentences only 0.05 s apart are never cut apart, and a pause too short for the crossfade holds no cut."""
    rows = [{**t, "start": 16.55} if t["unit_key"] == "s02-002" else t for t in fx.timing()]
    got = trailer.plan(rows, fx.shot_rows(), fx.episodes_plan(), spec)
    cuts = [c for s in got for c in (s["t0"], s["t1"])]
    assert not any(16.2 <= c <= 16.9 for c in cuts)   # the best-scored sentence starts after that short gap: it is not cut
    pause = [{"start": a, "end": b} for _, a, b in fx.UNITS]
    assert all(shotscore.pause_ok(c, pause) for c in cuts if c < 16.2 or c > 16.9)


def test_no_text_beyond_cards_and_film(watched, cards, segs, spec):
    g = trailer.graph(watched.mp4, segs, cards, language="en", spec=spec)
    assert "drawtext" not in g["video"] and "subtitles" not in g["video"] and "drawtext" not in g["audio"]
    meta = json.loads((cards / "cards.json").read_text(encoding="utf-8"))
    assert meta["title_line"] == "A Test Title — An Author" and "label" not in meta
    lab = trailer.graph(watched.mp4, segs, cards, label=LABEL, language="en", role="translation", spec=spec)
    assert lab["video"].count("drawtext") == 1
    drawn = re.findall(r":text=([^:]+):fontcolor", lab["video"])
    assert drawn == [film.label_line(LABEL, "en")]


def test_trailer_end_card_label_on_derived_only(watched, cards, segs, spec, tmp_path):
    line = film.label_line(LABEL, "en")
    derived = trailer.graph(watched.mp4, segs, cards, label=LABEL, language="en", role="translation", spec=spec)
    assert line in derived["video"] and derived["video"].count(line) == 1
    src = trailer.graph(watched.mp4, segs, cards, language="en", role="source", spec=spec)
    assert line not in src["video"] and "drawtext" not in src["video"]
    with pytest.raises(ValueError, match="translation"):
        trailer.render(watched.mp4, segs, cards, tmp_path / "x.mp4", label=None, language="en", role="translation", spec=spec)
    with pytest.raises(ValueError, match="label"):
        trailer.graph(watched.mp4, segs, cards, label=LABEL, language="en", role="source", spec=spec)
    with pytest.raises(ValueError):
        trailer.graph(watched.mp4, segs, cards, label="AI-translated", language="en", role="translation", spec=spec)
    assert not (tmp_path / "x.mp4").exists()
    # cards made with a label would draw it twice: refused
    labelled = tmp_path / "labelled"
    fx.cards(labelled, label=LABEL)
    with pytest.raises(ValueError, match="without one"):
        trailer.graph(watched.mp4, segs, labelled, label=LABEL, language="en", spec=spec)


def test_label_is_held_to_the_constant_without_a_role(watched, cards, segs, spec, tmp_path):
    for bad in ("AI-translated", "ai translation", ""):
        with pytest.raises(ValueError, match="translation"):
            trailer.graph(watched.mp4, segs, cards, label=bad, language="en", spec=spec)
        with pytest.raises(ValueError, match="translation"):
            trailer.render(watched.mp4, segs, cards, tmp_path / "x.mp4", label=bad, language="en", spec=spec)
    assert not (tmp_path / "x.mp4").exists()
    assert promo.role_of(None) == "source" and promo.role_of(LABEL) == "translation"


def test_derived_trailer_renders_with_its_label(watched, cards, segs, spec, tmp_path):
    out = tmp_path / "derived.mp4"
    got = trailer.render(watched.mp4, segs, cards, out, label=LABEL, language="en", role="translation", spec=spec)
    plain = trailer.render(watched.mp4, segs, cards, tmp_path / "plain.mp4", language="en", role="source", spec=spec)
    end = got["seconds"] - 0.6
    a, b = fx.frame(out, end), fx.frame(tmp_path / "plain.mp4", end)
    assert fx.psnr(a, b) < 45   # the label line is on the derived END card and not on the source's
    assert got["seconds"] == pytest.approx(plain["seconds"], abs=0.05)


def test_length_within_spec_or_refused(watched, cards, spec, tmp_path):
    short = {**spec, "trailer": {**spec["trailer"], "seconds": [60.0, 90.0]}}
    with pytest.raises(ValueError, match="never stretched or padded"):
        trailer.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), short)
    tiny = fx.timing()[:2]
    with pytest.raises(ValueError):
        trailer.plan(tiny, fx.shot_rows(), fx.episodes_plan(), spec)
    one_scene = {**fx.episodes_plan(), "episodes": [{"n": 1, "scenes": ["s01"], "seconds": 8.0}]}
    with pytest.raises(ValueError, match="fewer than two"):
        trailer.plan(fx.timing(), fx.shot_rows(), one_scene, spec)
    over = {**spec, "trailer": {**spec["trailer"], "seconds": [2.0, 3.0]}}
    with pytest.raises(ValueError, match="longer than"):
        trailer.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), over)
    with pytest.raises(ValueError, match="not inside the film"):
        trailer.render(watched.mp4, [{"t0": 30.0, "t1": 40.0, "scene": "s04", "shot": 1}], cards, tmp_path / "o.mp4", language="en", spec=spec)


def test_disclosure_metadata_present(made):
    out, _ = made
    tags = promo.probe(out)["tags"]
    assert film.DISCLOSURE_META in (tags.get("comment"), tags.get("description"))
    assert tags.get("comment") == tags.get("description") == film.DISCLOSURE_META


def test_trailer_streams_and_length(made, spec):
    out, got = made
    info = promo.probe(out)
    assert (info["width"], info["height"]) == fx.SIZE and info["audio"] and info["subtitles"] == []
    lo, hi = spec["trailer"]["seconds"]
    assert lo <= got["seconds"] <= hi and got["seconds"] == pytest.approx(info["seconds"])


def test_trailer_deterministic(watched, cards, segs, spec, made, tmp_path):
    _, got = made
    again = trailer.render(watched.mp4, segs, cards, tmp_path / "again.mp4", language="en", spec=spec)
    assert again["sha256"] == got["sha256"]


def test_trailer_bytes_frozen(made):
    rec = json.loads(PINS.read_text(encoding="utf-8"))["trailer"]
    fx.skip_unless_recorded(rec)
    assert made[1]["sha256"] == rec["sha256"]


def test_loudness_and_peak_gates(watched, cards, segs, made, spec, tmp_path):
    from eav import mix
    out, got = made
    ld = spec["loudness"]
    m = mix.measure(out)
    assert abs(m["lufs"] - ld["target"]) <= ld["tolerance"] and m["true_peak"] <= ld["true_peak_max"] <= film.SHOT_TP_MAX
    assert got["lufs"] == m["lufs"] and got["true_peak"] == m["true_peak"]
    tight = {**spec, "loudness": {**ld, "true_peak_max": -8.7}}
    with pytest.raises(ValueError, match="gates are"):
        trailer.render(watched.mp4, segs, cards, tmp_path / "t.mp4", language="en", spec=tight)
    assert not (tmp_path / "t.mp4").exists()   # a cut that misses a gate is removed, the gate is never relaxed


def test_trailer_build_changes_only_make_promo(spec, tmp_path_factory):
    """A trailer built into a draft folder of a title root leaves every other file of the root byte-identical."""
    rec = fx.build(tmp_path_factory.mktemp("only"))
    fx.cards(rec.root / "cards-src")   # an input the owner's run would already have made
    segs = trailer.plan(fx.timing(), fx.shot_rows(), fx.episodes_plan(), spec)

    def snapshot():
        return {p.relative_to(rec.root).as_posix(): p.read_bytes() for p in rec.root.rglob("*") if p.is_file()}
    before = snapshot()
    d = promo.draft_dir(rec.root, "en")
    got = trailer.render(rec.mp4, segs, rec.root / "cards-src", d / "trailer.mp4", language="en", spec=spec)
    after = snapshot()
    new = set(after) - set(before)
    assert new == {f"{promo.DIR}/en/draft-001/trailer.mp4"} and got["sha256"]
    assert all(after[k] == v for k, v in before.items())
