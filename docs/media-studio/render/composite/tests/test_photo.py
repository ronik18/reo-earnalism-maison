"""Shot 24 on the NASA photograph: the picture is crop and Lanczos resample only; the caption is whole on every frame; everything
hypothetical is inside the inset; the credit record is keyed to the source and the crop; the tag is 'Today'."""
import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import photo as X       # noqa: E402
import credits as CR    # noqa: E402

pytestmark = pytest.mark.skipif(not (X.ROOT / "production/audiovisual/earth-stops/media/shot24-photo-proof/source-iss071e067117.jpg").exists(),
                                reason="the source photograph is not in this checkout")


@pytest.fixture(scope="module")
def spec():
    return X.load()


def clone(s):
    return copy.deepcopy(s)


def test_spec_is_ok(spec):
    assert X.check(spec) == []
    assert spec["frames"] == 88 and spec["case_tag"] == "Today"


def test_any_operation_but_crop_and_resample_is_refused(spec):
    for op in ("sharpen", "grade", "gain", "denoise", "deblock", "dither", "grain"):
        bad = clone(spec)
        bad["photo"]["ops"] = ["crop", "resample", op]
        assert any("only" in p for p in X.spec_problems(bad)), op
    bad = clone(spec)
    bad["photo"]["resample"] = "bicubic"
    assert any("Lanczos" in p for p in X.spec_problems(bad))
    bad = clone(spec)
    bad["photo"]["sharpen"] = 0.3
    assert any("unknown fields" in p for p in X.spec_problems(bad))


def test_a_window_that_would_enlarge_a_pixel_at_4k_is_refused(spec):
    bad = clone(spec)
    bad["photo"]["window"]["w"] = 3200
    assert any("enlarged at 3840" in p for p in X.spec_problems(bad))
    ok = clone(spec)
    ok["photo"]["window"]["w"] = 3840
    ok["photo"]["window"]["y0"] = 1700
    assert not any("enlarged" in p for p in X.spec_problems(ok))
    out = clone(spec)
    out["photo"]["window"]["drift_px"] = 4000
    assert any("leaves the source" in p for p in X.spec_problems(out))


def test_the_window_scale_never_enlarges_at_1080_or_3840(spec):
    for i in range(spec["frames"]):
        b = X.window_box(spec, i)
        assert (b[2] - b[0]) >= 3840 and 1920 / (b[2] - b[0]) < 1 and 3840 / (b[2] - b[0]) <= 0.75 + 1e-9


def test_caption_is_exact_and_on_every_frame(spec):
    assert spec["caption"]["text"] == "NASA photograph from the ISS, 8 May 2024 \u2014 an orbital sunset on today\u2019s rotating Earth."
    for i in range(spec["frames"]):
        lines = [p for p in X.frame_prims(spec, i) if p.get("part") == "caption"]
        assert [p["shown"] for p in lines] == spec["caption"]["lines"] and all(p["alpha"] == 1.0 for p in lines), i
    bad = clone(spec)
    bad["caption"]["text"] = bad["caption"]["text"].replace("\u2019", "'")
    assert X.caption_problems(bad)
    bad = clone(spec)
    bad["caption"]["lines"][1] = "an orbital sunset on a stopped Earth."
    assert X.caption_problems(bad)


def test_caption_size_zone_and_phone_rule(spec):
    assert X.P.cap_px("credit") >= X.PHONE_CAP_MIN
    for p in X.static_prims(spec):
        if p.get("part") == "caption":
            b = X.P.text_box(p)
            assert b[3] <= X.C.CAPTION_TOP - X.CLEAR and b[0] >= X.P.SAFE[0] and b[2] <= X.P.SAFE[2]
    bad = clone(spec)
    bad["caption"]["baselines"] = [900, 944]
    assert X.caption_problems(bad)


def test_everything_hypothetical_is_inside_the_inset(spec):
    box = tuple(spec["inset"]["box"])
    for i in (0, 20, 40, 87):
        for p in X.frame_prims(spec, i):
            if p["k"] == "text" and p.get("part") == "inset":
                assert X._inside(X.P.text_box(p), box)
    bad = clone(spec)
    bad["inset"]["sets_xy"] = [300, 700]                                      # a label on the photograph
    assert any("outside the inset" in p for p in X.inset_problems(bad, frames=[87]))
    bad = clone(spec)
    bad["inset"]["clock"]["xy"] = [100, 600]
    assert any("clock" in p for p in X.inset_problems(bad, frames=[87]))


def test_the_inset_clears_the_band_and_the_caption(spec):
    assert X.clearance_problems(spec, frames=[0, 30, 60, 87]) == []
    bad = clone(spec)
    bad["inset"]["box"][3] = 640                                              # down onto the limb band
    assert any("band" in p for p in X.clearance_problems(bad, frames=[0]))
    bad = clone(spec)
    bad["caption"]["x"], bad["caption"]["baselines"] = 1300, [200, 244]
    assert any("covers the caption" in p for p in X.clearance_problems(bad, frames=[0]))


def test_the_tag_is_today_and_nothing_outside_the_inset_names_the_stopped_earth(spec):
    assert spec["case_tag"] == "Today" and X.tag_problems(spec) == []
    bad = clone(spec)
    bad["case_tag"] = "Case 3: no spin left"
    assert any("tagged 'Today'" in p for p in X.tag_problems(bad))
    bad = clone(spec)
    bad["caption"]["lines"][1] = "a year on a stopped Earth."
    # caption lines are the exact string: they fail on the caption rule too
    assert X.caption_problems(bad)


def test_forbidden_wording_is_refused(spec):
    for s in ("view from a point 400 km above 5 N, held still", CR.BASIS_CREDIT, CR.CLOUDS, CR.STARS, "NASA endorses this film"):
        bad = clone(spec)
        bad["inset"]["sets_label"] = s
        assert X.inset_problems(bad, frames=[0]), s
    bad = clone(spec)
    bad["inset"]["heading"] = "schematic"
    assert any("mark" in p for p in X.inset_problems(bad, frames=[0]))


def test_no_compass_word_outside_the_inset(spec):
    bad = clone(spec)
    bad["caption"]["lines"] = ["NASA photograph from the ISS, 8 May 2024 \u2014 looking west", "x"]
    assert X.caption_problems(bad)
    assert not any(p["k"] == "text" and X.COMPASS.search(p["shown"]) for p in X.static_prims(spec) if p.get("part") != "inset")


def test_the_credit_record_is_keyed_to_the_source_and_the_crop(spec):
    ph = spec["photo"]
    boxes = {"first": X.window_box(spec, 0), "last": X.window_box(spec, 87)}
    assert CR.photo_credit_problems(ph["sha256"], boxes, spec["caption"]["text"]) == []
    assert CR.photo_credit_problems("0" * 64, boxes, spec["caption"]["text"])
    moved = {"first": (1568, 1524, 6688, 4404), "last": (2000, 1524, 7120, 4404)}
    assert any("keyed to the crop" in p for p in CR.photo_credit_problems(ph["sha256"], moved, spec["caption"]["text"]))
    assert any("wording" in p for p in CR.photo_credit_problems(ph["sha256"], boxes, "NASA photograph"))
    bad = clone(spec)
    bad["photo"]["window"]["drift_px"] = 300
    assert any("keyed to the crop" in p for p in X.spec_problems(bad))
    assert "Earth Science and Remote Sensing Unit" in CR.PHOTO_RECORD[ph["sha256"]]["credits_and_description"]


def test_the_picture_is_untouched_away_from_overlays(spec):
    r = X.integrity(spec, frames=[0, 1, 43, 87])
    assert r["differing_pixels"] == 0 and r["max_diff"] == 0 and r["free_pixels"] > 1_500_000 * 4
    fr, a, ph = X.render_frame(spec, 5, True)
    rebuilt = X.photo_layer(spec, 5)
    assert np.array_equal(fr[a <= 0], rebuilt[a <= 0])
    # a processed photograph is caught: add a sharpen to the rebuilt layer and the free pixels differ
    from PIL import ImageFilter, Image
    sharp = np.asarray(Image.fromarray(rebuilt).filter(ImageFilter.UnsharpMask(2, 80, 0)))
    assert not np.array_equal(fr[a <= 0], sharp[a <= 0])


def test_timing_cues_and_the_clock_lap(spec):
    assert X.timing_problems(spec) == []
    assert X.clock_state(spec, X.cue(spec, "year"))["progress"] == 1.0 and X.clock_state(spec, X.cue(spec, "come"))["progress"] == 0.0
    assert X.dynamic_prims(spec, 0.0)[0]["alpha"] == 1.0 and X.dynamic_prims(spec, 0.0)[1]["alpha"] < 0.01   # the label is whole from frame 0, 'a year' arrives with the clock


def test_4k_still_uses_the_photograph_at_its_own_scale(spec):
    ph = X.photo_layer(spec, 0, (3840, 2160))
    assert ph.shape == (2160, 3840, 3)
    fr = X.render_still_4k(spec, 0)
    assert fr.shape == (2160, 3840, 3)


# ---- revision 2 (independent finished-shot review S24-01 to S24-10)

def test_word_ceiling_and_the_inset_text_set(spec):
    assert X.words_on_screen(spec) <= X.WORD_CEILING and X.words_on_screen(spec) == 26
    shown = sorted(p["shown"] for p in X.frame_prims(spec, 87) if p["k"] == "text" and p.get("part") == "inset")
    assert shown == sorted(["schematic: a stopped Earth", "sets in the east", "a year"])
    bad = clone(spec)
    bad["inset"]["year_label"] = "1 day = 1 year, at some longitudes"
    assert X.inset_problems(bad, frames=[87])
    # the old labelled latitude inset (band and polar notes, leaders) no longer belongs to this shot
    assert not any(p["k"] != "text" and p.get("part") == "inset" for p in X.frame_prims(spec, 87))


def test_tag_caption_heading_and_label_are_whole_from_frame_0(spec):
    f0 = {p["key"]: p["alpha"] for p in X.frame_prims(spec, 0) if p["k"] == "text"}
    assert f0["case_tag"] >= 0.999 and f0["caption"] >= 0.999 and f0["heading"] >= 0.999 and f0["sets"] == 1.0   # revision 3: no fade
    bad = clone(spec)
    bad["inset"]["heading"] = "schematic: a stopped Earth"
    ink = {p["key"]: p["colour"] for p in X.frame_prims(spec, 0) if p["k"] == "text"}
    lum = lambda h: float(X.C.rel_lum(np.array(X.P.hexrgb(h), np.float32)[None])[0])   # noqa: E731
    assert lum(ink["heading"]) >= lum(ink["sets"])                                        # the heading is never dimmer than the label


def test_the_glyph_is_a_disc(spec):
    g = spec["inset"]["globe"]
    tile = X.LP.lat_globe(g["diameter"], 1.0, g["tilt_deg"])
    assert tile.shape[0] == tile.shape[1] == g["diameter"] + 4
    for y, x in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
        assert tile[y, x, 3] == 0                                    # the bounding box's corners are ground: nothing is drawn there
    cv = X.overlay_canvas(spec, 87)
    x0, y0, x1, y1 = [int(v * X.S2) for v in X.globe_box(spec)]
    arr = np.asarray(cv)
    box = tuple(spec["inset"]["box"])
    ref = arr[int((box[1] + 6) * X.S2), int((box[0] + 6) * X.S2)]                 # the inset's own background
    for y, x in ((y0 + 2, x0 + 2), (y0 + 2, x1 - 3), (y1 - 3, x0 + 2), (y1 - 3, x1 - 3)):
        assert tuple(arr[y, x]) == tuple(ref)
    bad = clone(spec)
    bad["inset"]["globe"]["diameter"] = 100
    assert any("diameter" in p for p in X.inset_problems(bad, frames=[87]))


def test_the_inset_sits_in_the_dark_top_right_and_is_opaque(spec):
    b = spec["inset"]["box"]
    assert b[0] >= 1100 and b[1] < 100 and (b[2] - b[0]) * (b[3] - b[1]) < 0.5 * 1088 * 384
    assert X.INSET_FILL == 1.0
    top, _ = X.band_extent(X.photo_layer(spec, 0), b[0], b[2])
    assert b[3] + X.CLEAR <= top


def test_every_frame_equals_the_photograph_away_from_overlays(spec):
    r = X.integrity(spec)
    assert r["frames"] == 88 and r["differing_pixels"] == 0 and r["max_diff"] == 0


# ================================================================== shot 34: NASA's 2012 composite of satellite observations (contract v4 R-E8)

_S34 = X.load34() if hasattr(X, "load34") else None
needs34 = pytest.mark.skipif(_S34 is None or not X.source_path34(_S34).exists(), reason="the shot 34 source is not on this host")


@pytest.fixture(scope="module")
def spec34():
    return X.load34()


@needs34
def test_shot34_spec_is_ok_on_sampled_frames(spec34):
    assert X.check34(spec34, frames=[0, 77, 155]) == []
    assert X.ruled34(spec34) and X.ruled34(spec34)[0].startswith("NOT MET")   # the rows gap is held open, visible, not passed
    bad = clone(spec34)
    bad["rulings"] = {}
    assert any("text rows" in p for p in X.check34(bad, frames=[0]))
    assert spec34["frames"] == 156 and spec34["case_tag"] == "Today"
    assert X.C.sha256(X.source_path34(spec34)) == "a2d98cb05cb99433027d24290ef4742aeff58ebb1b7b51ec3c51bdb581cdedd2"


@needs34
def test_shot34_window_is_the_amendments_and_never_enlarges(spec34):
    assert X.window_box(spec34, 0) == (0.0, 840.0, 3328.0, 2712.0)            # revision 2: 96 source px higher than revision 1
    assert X.window_box(spec34, 155) == (128.0, 840.0, 3456.0, 2712.0)
    assert "source_fallback" not in spec34["photo"] and X.source_path34(spec34) == X.ROOT / spec34["photo"]["source"]
    for i in range(spec34["frames"]):
        assert X.reduction34(spec34, i) >= X.MIN_REDUCTION and abs(X.reduction34(spec34, i) - 3328 / 1920) < 1e-9
    bad = clone(spec34)
    bad["photo"]["window"]["w"] = 1600
    assert any("enlarged" in p for p in X.spec_problems34(bad))
    bad = clone(spec34)
    bad["photo"]["window"]["law"] = "ease"
    assert any("law" in p for p in X.spec_problems34(bad))
    bad = clone(spec34)
    bad["photo"]["window"]["drift_px"] = 5000
    assert any("leaves the source" in p for p in X.spec_problems34(bad))


@needs34
def test_shot34_only_crop_and_resample(spec34):
    for op in ("sharpen", "grade", "denoise", "dither", "glow", "stars"):
        bad = clone(spec34)
        bad["photo"]["ops"] = ["crop", "resample", op]
        assert any("only" in p for p in X.spec_problems34(bad)), op
    bad = clone(spec34)
    bad["photo"]["gain"] = 1.1
    assert any("unknown fields" in p for p in X.spec_problems34(bad))
    bad = clone(spec34)
    bad["photo"]["sha256"] = "0" * 64
    assert any("sha256" in p for p in X.spec_problems34(bad))


@needs34
def test_shot34_caption_is_the_rights_rows_string_on_every_frame(spec34):
    assert spec34["caption"]["text"] == "NASA composite of satellite observations, 4 January 2012 \u2014 today's rotating Earth."
    assert spec34["caption"]["text"] in X.rights_on_screen34()
    for i in range(spec34["frames"]):
        lines = [p for p in X.frame34_prims(spec34, i) if p.get("part") == "caption"]
        assert [p["shown"] for p in lines] == spec34["caption"]["lines"] and all(p["alpha"] == 1.0 for p in lines), i
    assert X.P.cap_px("credit") * 390 / 1920 >= 6.0
    for s in ("NASA composite of satellite observations, 4 January 2012 \u2014 today\u2019s rotating Earth.",   # one character differs
              "NASA photograph, 4 January 2012 \u2014 today's rotating Earth."):
        bad = clone(spec34)
        bad["caption"]["text"] = s
        assert X.caption_problems34(bad), s
    bad = clone(spec34)
    bad["caption"]["baselines"] = [900, 944, 988, 1032]
    assert X.caption_problems34(bad)
    bad = clone(spec34)
    bad["caption"]["lines"] = ["NASA composite of", "satellite observations, 4", "January 2012 \u2014", "today's rotating Earth."]
    assert any("one line" in p for p in X.caption_problems34(bad))
    bad = clone(spec34)
    bad["caption"]["x"] = 200                                               # into the corner tag's clearance
    assert any("corner tag" in p for p in X.caption_problems34(bad))


@needs34
def test_shot34_credit_record_comes_from_the_rights_row(spec34):
    rec = X.CR.PHOTO_RECORD[spec34["photo"]["sha256"]]
    assert rec["on_screen_caption"] == spec34["caption"]["text"] == X.CR.rights_credit("nasa-bm2012-west-8000", "on_screen")
    assert rec["credits_and_description"] == X.CR.rights_credit("nasa-bm2012-west-8000", "description") is not None
    assert X.CR.photo_credit_problems(spec34["photo"]["sha256"], {"first": X.window_box(spec34, 0), "last": X.window_box(spec34, 155)},
                                      spec34["caption"]["text"]) == []
    bad = clone(spec34)
    bad["photo"]["window"]["y0"] = 936                                      # a crop the record does not hold
    assert X.CR.photo_credit_problems(bad["photo"]["sha256"], {"first": X.window_box(bad, 0), "last": X.window_box(bad, 155)}, bad["caption"]["text"])


@needs34
def test_shot34_inset_holds_the_struck_statement_and_nothing_names_an_agency(spec34):
    shown = sorted(p["shown"] for p in X.frame34_prims(spec34, 155) if p["k"] == "text" and p.get("part") == "inset")
    assert shown == sorted(["textbook picture", "a picture of a planet", "heated as ours is today", "a day that lasts a year:", "not that picture"])
    assert X.wording_problems34(spec34) == []
    for i in (0, 60, 100, 155):
        assert X.inset_problems34(spec34, frames=[i]) == []
    bad = clone(spec34)
    bad["inset"]["statements"][0]["x"] = 700                             # over the planet
    assert any("outside the inset" in p for p in X.inset_problems34(bad, frames=[0]))
    bad = clone(spec34)
    bad["inset"]["heading"] = "NASA says: textbook picture"
    assert X.inset_problems34(bad, frames=[0]) and X.wording_problems34(bad)
    bad = clone(spec34)
    bad["case_tag"] = "Case 3: no spin left"
    assert X.wording_problems34(bad)


@needs34
def test_shot34_strike_highlight_and_second_statement_follow_their_cues(spec34):
    f0 = X.frame34_prims(spec34, 0)
    assert not any(p.get("key") == "strike" for p in f0)
    assert all(p["alpha"] < 0.01 for p in f0 if p.get("key") == "day")
    assert all(p["alpha"] == 1.0 for p in f0 if p.get("key") in ("lower", "heading", "caption"))
    last = X.frame34_prims(spec34, 155)
    assert sum(1 for p in last if p.get("key") == "strike") == 2
    assert all(p["alpha"] == 1.0 for p in last if p.get("key") == "day")
    assert [p["colour"] for p in last if p.get("key") == "lower"][1] == X.K.TAKEAWAY
    assert X.timing_problems34(spec34) == []


@needs34
def test_shot34_inset_sits_on_black_space_beyond_the_glow(spec34):
    rep = {}
    assert X.clearance_problems34(spec34, frames=[0, 40, 80, 120, 155], report=rep) == [] and rep["worst_code"] <= spec34["inset"]["black_code_max"]
    assert rep["caption_worst_code"] <= spec34["caption"]["black_code_max"]
    assert "panel" not in spec34["caption"]                                  # revision 2: nothing over the planet
    bad = clone(spec34)
    bad["inset"]["box"] = [96, 252, 900, 544]                            # into the glow
    assert any("glow" in p for p in X.clearance_problems34(bad, frames=[155]))
    bad = clone(spec34)
    bad["caption"]["x"] = 700                                                # the caption onto the limb
    assert any("caption" in p and "glow" in p for p in X.clearance_problems34(bad, frames=[155]))


@needs34
def test_shot34_picture_is_the_rebuilt_crop_away_from_overlays(spec34):
    r = X.integrity34(spec34, frames=[0, 77, 155])
    assert r["differing_pixels"] == 0 and r["max_diff"] == 0 and r["free_pixels"] > 1_500_000 * 3
    fr, a, _ = X.render_frame34(spec34, 9, True)
    rebuilt = X.photo_layer34(spec34, 9)
    from PIL import ImageFilter, Image
    sharp = np.asarray(Image.fromarray(rebuilt).filter(ImageFilter.UnsharpMask(2, 80, 0)))
    assert np.array_equal(fr[a <= 0], rebuilt[a <= 0]) and not np.array_equal(fr[a <= 0], sharp[a <= 0])


@needs34
def test_shot34_has_no_4k_still():
    assert X.main(["34", "--still4k", "/nonexistent"]) == 2


def test_shot24_revision4_drift_runs_as_shot_23_and_no_faster(spec):
    # R24-02: the picture moves right on screen (the window moves left), as on shot 23 before the cut, at revision 3's rate
    b0, b1 = X.window_box(spec, 0), X.window_box(spec, int(spec["frames"]) - 1)
    assert b1[0] < b0[0] and abs(b0[0] - b1[0]) == 384 and b0[1] == b1[1]
    assert {b0, b1} == {(1568.0, 1524.0, 6688.0, 4404.0), (1952.0, 1524.0, 7072.0, 4404.0)}   # revision 3's windows, run in reverse


def test_photo_encode_and_code_record():
    assert X.ENCODER_PHOTO == "prores-hq-bpm8000" and "-bits_per_mb" in X.C.ENCODERS[X.ENCODER_PHOTO]["args"]
    files = X.code_read([X.SPEC_PATH])["files"]
    assert "docs/media-studio/render/composite/photo.py" in files and "docs/media-studio/render/composite/shots/shot-24.json" in files
    assert all(len(v) == 64 for v in files.values())


# ------------------------------------------------------------------ the contrast gates: known answers (colours are 0..255, relative luminance wants 0..1)
def test_label_contrast_known_answers():
    black = np.zeros((6, 6), np.float32)
    assert X.label_contrast("#FFFFFF", black) == pytest.approx(21.0, abs=1e-3)             # white on black
    assert X.label_contrast("#000000", black) == pytest.approx(1.0, abs=1e-6)
    # mid-grey #777777: (119/255 + 0.055) / 1.055 = 0.49446; ^2.4 = 0.18447; against a backdrop of luminance 0.5: 0.55 / 0.23447 = 2.346
    assert X.label_contrast("#777777", np.full((6, 6), 0.5, np.float32)) == pytest.approx(2.3457, abs=0.01)
    assert X.label_contrast("#777777", np.full((6, 6), 0.5, np.float32)) < X.C.CONTRAST_MIN   # a pair the gate must refuse


def test_the_contrast_gates_of_24_and_34_refuse_dark_text_on_a_bright_picture(monkeypatch, spec):
    def dark(fn):
        def g(*a, **k):
            return [dict(p, colour="#2A2A2A") if p["k"] == "text" else p for p in fn(*a, **k)]
        return g
    assert X.contrast_problems(spec, (0,)) == []                      # the real inks pass
    monkeypatch.setattr(X, "frame_prims", dark(X.frame_prims))
    assert any("contrast" in p for p in X.contrast_problems(spec, (0,)))
    monkeypatch.setattr(X, "frame34_prims", dark(X.frame34_prims))
    assert any("contrast" in p for p in X.contrast_problems34(X.load34(), (0,)))
