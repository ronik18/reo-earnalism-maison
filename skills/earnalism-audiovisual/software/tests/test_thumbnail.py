"""thumbnail: the best-scored owner-picked still with the export's title; label line on a derived language."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np
import pytest
from PIL import Image

from eav import cli, film, makestate, promo, thumbnail

from tests import _promofix as fx

PINS = Path(__file__).parent / "fixtures" / "p5" / "promo-pins.json"
LABEL = makestate.AI_LABEL
SCENES = ["s01", "s02", "s03"]


def _still(path: Path, seed=0, size=(640, 360)) -> Path:
    """A deterministic gradient picture: a still of the film."""
    img = Image.new("RGB", size)
    px = img.load()
    for x in range(size[0]):
        for y in range(size[1]):
            px[x, y] = ((x * 255 // size[0] + seed * 40) % 256, (y * 255 // size[1]) % 256, (x + y + seed * 17) % 256)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def _picks(tmp_path, picked):
    """cli._scene_picks stand-in: only the picked keys, with real files and their sha256."""
    files = {}
    for i, key in enumerate(picked):
        p = _still(tmp_path / "stills" / f"{key}.png", seed=i)
        files[key] = {"path": p, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "job_id": f"job-{key}", "candidate": 1}

    def scene_picks(rec, t, sid):
        return {k: v for k, v in files.items() if k.rpartition("-")[0] == sid}
    return files, scene_picks


def _pick(tmp_path, picked, scores):
    files, sp = _picks(tmp_path, picked)
    plan = {"plan": {"films": [{"scenes": [{"scene_id": s} for s in SCENES]}]}}
    with mock.patch.object(cli, "_plan", return_value=plan), mock.patch.object(cli, "_scene_picks", sp):
        return files, thumbnail.pick(SimpleNamespace(root=tmp_path), tmp_path, "film-01",
                                     {k: {"total": v} for k, v in scores.items()})


def test_pick_is_owner_picked_and_best_scored(tmp_path):
    scores = {"s01-1": 80.0, "s01-2": 99.0, "s02-1": 91.0, "s02-2": 70.0, "s03-1": 60.0}
    files, got = _pick(tmp_path, ["s01-1", "s02-1", "s03-1"], scores)   # s01-2 scores higher but the owner never picked it
    assert got["key"] == "s02-1" and got["score"] == 91.0 and got["job_id"] == "job-s02-1"
    assert got["sha256"] == files["s02-1"]["sha256"] and got["path"] == files["s02-1"]["path"]
    assert hashlib.sha256(Path(got["path"]).read_bytes()).hexdigest() == got["sha256"]
    # a tie goes to the shot earlier in the film
    _, tie = _pick(tmp_path / "t", ["s03-1", "s02-1"], {"s03-1": 88.0, "s02-1": 88.0})
    assert tie["key"] == "s02-1"
    # an unscored pick is not a candidate; nothing picked is a wait, never an unpicked fallback
    _, only = _pick(tmp_path / "u", ["s01-1", "s02-1"], {"s02-1": 50.0, "s01-2": 99.0})
    assert only["key"] == "s02-1"
    with pytest.raises(ValueError, match="unpicked candidate"):
        _pick(tmp_path / "n", [], scores)
    with pytest.raises(ValueError, match="no owner-picked"):
        _pick(tmp_path / "m", ["s01-1"], {"s01-2": 99.0})


def test_pick_reads_no_candidate_that_was_not_picked(tmp_path):
    seen = []
    plan = {"plan": {"films": [{"scenes": [{"scene_id": s} for s in SCENES]}]}}
    files, sp = _picks(tmp_path, ["s02-1"])

    def spy(rec, t, sid):
        seen.append(sid)
        return sp(rec, t, sid)
    with mock.patch.object(cli, "_plan", return_value=plan), mock.patch.object(cli, "_scene_picks", spy):
        got = thumbnail.pick(SimpleNamespace(root=tmp_path), tmp_path, "film-01", {"s02-1": {"total": 70.0}, "s01-1": {"total": 99.0}})
    assert got["key"] == "s02-1" and seen == SCENES


def _write_source(root: Path, **doc):
    root.mkdir(parents=True, exist_ok=True)
    (root / "source.json").write_text(json.dumps(doc), encoding="utf-8")


def test_title_from_export_only(tmp_path):
    _write_source(tmp_path / "a", title="  An  Export  Title ", translations={"en": {"title": "Not Drawn"}}, units=[])
    assert thumbnail.title_of(tmp_path / "a", "bn") == "An Export Title"
    assert thumbnail.title_of(tmp_path / "a", "en", derived=True) == "Not Drawn"
    # the child root's own source.json carries translations[lang].title as its title
    _write_source(tmp_path / "child", title="Child Title", ai_translation=True, units=[])
    assert thumbnail.title_of(tmp_path / "child", "en", derived=True) == "Child Title"
    # a unit's title is the export's when the document names none
    _write_source(tmp_path / "u", units=[{"title": "Unit Title"}])
    assert thumbnail.title_of(tmp_path / "u", "bn") == "Unit Title"
    # a missing title names the field and nothing is filled in
    _write_source(tmp_path / "none", units=[{}], translations={"en": {"closing": "x"}})
    with pytest.raises(ValueError, match=r"no title\b"):
        thumbnail.title_of(tmp_path / "none", "bn")
    with pytest.raises(ValueError, match=r"translations\[en\]\.title"):
        thumbnail.title_of(tmp_path / "none", "en", derived=True)
    _write_source(tmp_path / "plain", title="Source Title", units=[])   # not a translation: the source title is never borrowed
    with pytest.raises(ValueError, match=r"translations\[en\]\.title"):
        thumbnail.title_of(tmp_path / "plain", "en", derived=True)
    with pytest.raises(ValueError, match="source.json"):
        thumbnail.title_of(tmp_path / "missing", "bn")
    with pytest.raises(ValueError, match="title"):
        thumbnail.render(_still(tmp_path / "s.png"), "  ", tmp_path / "o.png", language="en")


def test_render_size_title_and_no_logo(tmp_path):
    still = _still(tmp_path / "s.png")
    out = tmp_path / "t" / "thumbnail.png"
    got = thumbnail.render(still, "A Test Title", out, language="en")
    img = Image.open(out)
    assert img.size == (1280, 720) == tuple(got["size"]) and img.format == "PNG"
    meta = json.loads((out.parent / "thumbnail.json").read_text(encoding="utf-8"))
    assert meta["strings"] == ["A Test Title"] == got["strings"] and meta["label"] is None and meta["logo"] is None
    assert meta["still_sha256"] == hashlib.sha256(still.read_bytes()).hexdigest()
    assert {r: f["sha256"] for r, f in meta["fonts"].items()} == {
        r: hashlib.sha256((film._default_fonts_dir() / n).read_bytes()).hexdigest() for r, n in film.FONT_FILES.items()}
    assert got["sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    # everything above the title band is the still, cover-cropped: no logo or other pixel is drawn
    spec = promo.spec()["thumbnail"]
    band = round(720 * spec["band_frac"])
    expect = thumbnail._cover(Image.open(still).convert("RGB"), (1280, 720))
    top = (0, 0, 1280, 720 - band)
    assert np.array_equal(np.asarray(img.convert("RGB").crop(top)), np.asarray(expect.crop(top)))
    assert thumbnail.LOGO_HOOK is None and thumbnail.logo_asset_path() is None
    assert "logo_asset_path" not in Path(thumbnail.__file__).read_text(encoding="utf-8").split("def render", 1)[1]


def test_no_logo_is_drawn_whatever_the_hook_holds(tmp_path):
    """The hook is a named place, not a drawing: render never reads it."""
    still = _still(tmp_path / "s.png")
    a = thumbnail.render(still, "A Test Title", tmp_path / "a" / "t.png", language="en")
    logo = tmp_path / "logo.png"
    Image.new("RGB", (200, 60), (255, 0, 0)).save(logo)
    with mock.patch.object(thumbnail, "LOGO_HOOK", logo):
        b = thumbnail.render(still, "A Test Title", tmp_path / "b" / "t.png", language="en")
    assert a["sha256"] == b["sha256"]


def test_thumbnail_label_line_on_derived_only(tmp_path):
    still = _still(tmp_path / "s.png")
    line = film.label_line(LABEL, "en")
    src = thumbnail.render(still, "A Test Title", tmp_path / "s" / "t.png", language="en", role="source")
    der = thumbnail.render(still, "A Test Title", tmp_path / "d" / "t.png", label=LABEL, language="en", role="translation")
    assert line not in src["strings"] and src["label"] is None
    assert der["strings"] == ["A Test Title", line] and der["label"] == line
    assert json.loads((tmp_path / "d" / "thumbnail.json").read_text("utf-8"))["strings"] == [*der["strings"]]
    assert json.loads((tmp_path / "s" / "thumbnail.json").read_text("utf-8"))["label"] is None
    assert src["sha256"] != der["sha256"]
    with pytest.raises(ValueError, match="translation"):
        thumbnail.render(still, "A Test Title", tmp_path / "x" / "t.png", label=None, language="en", role="translation")
    with pytest.raises(ValueError):
        thumbnail.render(still, "A Test Title", tmp_path / "y" / "t.png", label="AI-translated", language="en", role="translation")
    with pytest.raises(ValueError):
        thumbnail.render(still, "A Test Title", tmp_path / "z" / "t.png", label=LABEL, language="en", role="source")
    assert not any((tmp_path / n).exists() for n in "xyz")


def test_label_is_held_to_the_constant_without_a_role(tmp_path):
    for bad in ("AI-translated", "ai translation"):
        with pytest.raises(ValueError, match="translation"):
            thumbnail.render(_still(tmp_path / "s.png"), "A Test Title", tmp_path / "x" / "t.png", label=bad, language="en")
    assert not (tmp_path / "x").exists()


def test_disclosure_text_chunk(tmp_path):
    out = tmp_path / "t.png"
    thumbnail.render(_still(tmp_path / "s.png"), "A Test Title", out, language="en")
    text = Image.open(out).text
    assert film.DISCLOSURE_META in text.values() and text["Comment"] == text["Description"] == film.DISCLOSURE_META
    assert b"tEXt" in out.read_bytes()


def test_bengali_title_shaped(tmp_path):
    still = _still(tmp_path / "s.png")
    title = "ঠাকুর্দ্দা ক্ষুধা"   # conjuncts (rda, kssa) need raqm
    got = thumbnail.render(still, title, tmp_path / "b" / "t.png", language="bn")
    assert got["strings"] == [title] and Image.open(tmp_path / "b" / "t.png").size == (1280, 720)
    plain = thumbnail.render(still, "Plain", tmp_path / "p" / "t.png", language="bn")
    assert got["sha256"] != plain["sha256"]
    with mock.patch.object(film, "_shaping_available", return_value=False):
        with pytest.raises(ValueError, match="libraqm"):
            thumbnail.render(still, title, tmp_path / "c" / "t.png", language="bn")
    assert not (tmp_path / "c").exists()


def test_thumbnail_deterministic(tmp_path):
    still = _still(tmp_path / "s.png")
    a = thumbnail.render(still, "A Test Title", tmp_path / "a" / "t.png", label=LABEL, language="en", role="translation")
    b = thumbnail.render(still, "A Test Title", tmp_path / "b" / "t.png", label=LABEL, language="en", role="translation")
    assert a["sha256"] == b["sha256"]
    assert (tmp_path / "a" / "thumbnail.json").read_bytes() == (tmp_path / "b" / "thumbnail.json").read_bytes()


def test_thumbnail_bytes_frozen(tmp_path):
    rec = json.loads(PINS.read_text(encoding="utf-8"))["thumbnail"]
    fx.skip_unless_recorded(rec)
    still = _still(tmp_path / "s.png")
    assert thumbnail.render(still, "A Test Title", tmp_path / "t.png", label=LABEL, language="en")["sha256"] == rec["sha256"]
