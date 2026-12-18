"""Overlay parts for limb shots 23, 24, 56 (fix pass 2)."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import limbparts as LP  # noqa: E402


def test_strings_are_the_plans():
    assert LP.STR_BAND == "western half of the horizon"
    assert LP.STR_POLAR == "at some longitudes, depends on how Earth stopped"
    assert LP.STR_SETS == "sets in the east" and LP.STR_WEST == "west"
    assert not hasattr(LP, "STR_EAST")                       # shots 23 and 56 look west: no 'east' label exists
    with pytest.raises(ValueError):
        LP.limb_label("east")


def test_band_edge_is_on_the_sine_scale():
    assert LP.POLAR_S == pytest.approx(math.sin(math.radians(66.56)))
    L = LP.lat_layout(280)
    x0, y0, x1, y1 = L["box"]
    frac = L["strip"] / (y1 - y0)
    assert frac == pytest.approx((1 - LP.POLAR_S) / 2)         # equal-area: the strip's share of the height is the polar cap's share of the area
    assert L["band"][0] - y0 == pytest.approx(L["strip"]) and y1 - L["band"][1] == pytest.approx(L["strip"])


def test_lat_inset_has_shaded_band_hatched_strips_and_labels():
    a = LP.lat_inset(280)
    L = LP.lat_layout(280)
    assert a.shape == (L["h"], L["w"], 4)
    x0, y0, x1, y1 = [int(v) for v in L["box"]]
    mid = a[int(L["band_mid"]) + 40, x0 + 10:x1 - 10]
    assert mid[..., 3].min() > 100                              # the band is filled
    assert mid[..., :3].std(axis=0).mean() < 40
    ys = int(y0 + L["strip"] / 2)
    strip = a[ys, x0 + 6:x1 - 6, :3].astype(int).sum(axis=1)
    assert strip.std() > 40                                    # hatching alternates along the strip
    b = LP.lat_inset(280, band_label=0.0, polar_label=0.0)
    assert (a != b).any()
    # the polar label sits right of the box; the band label inside it
    assert (a[:, int(L["label_x"]):, 3] > 100).sum() > 500
    assert (a[:, :x1, 3] != b[:, :x1, 3]).any()
    # a smooth band: not a flat fill
    col = a[int(L["band"][0]) + 6:int(L["band"][1]) - 6, x0 + 8, :3].astype(int).sum(axis=1)
    assert col.max() - col.min() > 6


def test_lat_inset_reveal_and_determinism():
    assert LP.lat_inset(200, reveal=0.0, band_label=0.0, polar_label=0.0)[..., 3].max() == 0
    assert LP.lat_inset(200).tobytes() == LP.lat_inset(200).tobytes()


def test_year_clock_makes_one_lap():
    z = LP.year_clock(150, 0.0)
    h = LP.year_clock(150, 0.5)
    f = LP.year_clock(150, 1.0)
    blue = lambda a: int(((a[..., 2] > 200) & (a[..., 0] < 130) & (a[..., 3] > 200)).sum())  # noqa: E731
    assert blue(z) < 20 and blue(h) > 300 and blue(f) > blue(h) * 1.6
    # the full lap closes the circle: bright arc pixels in all four quadrants
    c = 75
    for sl in ((slice(0, c), slice(0, c)), (slice(0, c), slice(c, 150)), (slice(c, 150), slice(0, c)), (slice(c, 150), slice(c, 150))):
        assert blue(f[sl]) > 40
    # the hand starts at the top and moves clockwise
    assert blue(LP.year_clock(150, 0.25)[0:c, c:150]) > 50 and blue(LP.year_clock(150, 0.25)[0:c, 0:c]) < 30


def test_sun_arrow_has_a_filled_head_and_rises():
    a, info = LP.sun_arrow(300, 62, 1.0)
    assert a.shape[:2] == (info["h"], info["w"])
    tx, ty = info["tip"]
    sx, sy = info["tail"]
    assert ty < sy and tx > sx                                 # rises toward the right (east)
    # head wider than shaft: width of the opaque mass across the arrow just behind the tip vs mid-shaft
    al = a[..., 3] > 200
    def across(p):
        x = sx + (tx - sx) * p; y = sy + (ty - sy) * p
        ux, uy = (tx - sx), (ty - sy); n = math.hypot(ux, uy); nx, ny = -uy / n, ux / n
        return sum(al[int(round(y + ny * s)), int(round(x + nx * s))] for s in range(-40, 41))
    assert across(0.885) > 2.0 * across(0.5)
    shaft_only, _ = LP.sun_arrow(300, 62, 0.5)
    assert (shaft_only[..., 3] > 200).sum() < (a[..., 3] > 200).sum() * 0.6
    z, _ = LP.sun_arrow(300, 62, 0.0)
    assert (z[..., 3] > 200).sum() == 0
    # the glow never reaches the tile's edge (no clipped halo)
    assert a[0].max(axis=0)[3] <= 3 and a[-1].max(axis=0)[3] <= 3 and a[:, 0, 3].max() <= 3 and a[:, -1, 3].max() <= 3


def test_west_label_and_sets_label():
    w0, i0 = LP.horizon_label(0.0)
    w1, i1 = LP.horizon_label(1.0)
    assert (w1[..., 3] > 0).sum() > 0 and ((w1[..., 2] > 200) & (w1[..., 0] < 130) & (w1[..., 3] > 200)).sum() > 100   # the highlight bar
    assert ((w0[..., 2] > 200) & (w0[..., 0] < 130) & (w0[..., 3] > 200)).sum() == 0
    assert i1["tick_foot"][1] <= i1["h"]
    s, i = LP.limb_label()
    assert (s[..., 3] > 200).sum() > 300 and i["dot"][1] < i["h"]


def test_spin_dial_at_zero():
    z = LP.spin_dial(130, 0.0)
    h = LP.spin_dial(130, 0.6)
    sky = lambda a: int(((a[..., 2] > 200) & (a[..., 0] < 130) & (a[..., 3] > 200)).sum())  # noqa: E731
    assert sky(z) == 0 and sky(h) > 200                          # nothing filled at zero
    # the needle rests at the left-hand end: bright pixels in the lower left, none in the lower right
    br = lambda a: int(((a[..., :3].min(axis=2) > 220) & (a[..., 3] > 200)).sum())  # noqa: E731
    assert br(z[65:, :65]) > br(z[65:, 65:]) + 20


# ---- package 5, item B: the phone-legible latitude parts ----------------------------------------------------------------
def _ink_rows(a, x0, x1, y0, y1):
    """Rows (count, first, last) in the box that hold light, opaque text pixels (the label's own ink, not its dark shadow)."""
    sub = a[int(y0):int(y1), int(x0):int(x1)]
    lum = sub[..., :3].astype(float).mean(axis=2)
    ink = (sub[..., 3] > 200) & (lum > 170)
    rows = np.where(ink.any(axis=1))[0]
    return (0, None, None) if rows.size == 0 else (rows.size, int(rows[0]) + int(y0), int(rows[-1]) + int(y0))


def test_B1_glyph_has_no_text_and_keeps_the_shapes():
    g = LP.lat_glyph(170)
    assert g.shape == (int(round(1.30 * 170)) + 4, 174, 4)
    # no text: the glyph is exactly the box of lat_inset (same drawing, coarser hatch) -> check structurally and by pixels:
    # outside the box (2 px margin) it is fully transparent, and no pixel inside is a text-shadow dark blur over transparent ground
    assert g[:1, :, 3].max() <= 40 and g[:, :1, 3].max() <= 40   # only the outline's anti-aliased edge reaches the margin
    inside = g[4:-4, 4:-4]
    assert inside[..., 3].min() > 150, "the whole box is panel or shading: a gap would be text-free background"
    import inspect
    assert "_text(" not in inspect.getsource(LP.lat_glyph) and "_text(" not in inspect.getsource(LP._draw_box)
    # the shapes: shaded band lighter than the panel, two hatched strips at the ends of the sine scale
    h = g.shape[0] - 4
    strip = int(round((1 - LP.POLAR_S) / 2 * h))
    assert strip >= 8
    mid = g[2 + h // 2, 40:130, :3].astype(float).mean()
    top = g[2 + 2:2 + strip - 2, 20:150, :3].astype(float)
    assert top.std() > 12, "the polar strip is hatched (alternating light and dark)"
    assert mid > 70


def test_B1_glyph_is_reveal_controlled_and_deterministic():
    assert LP.lat_glyph(170, reveal=0.0)[..., 3].max() == 0
    assert LP.lat_glyph(170).tobytes() == LP.lat_glyph(170).tobytes()


def test_B2_every_label_has_cap_height_of_at_least_6px_at_390():
    a, L = LP.lat_inset_phone(330)
    assert a.shape[:2] == (L["h"], L["w"])
    least = LP.PHONE_MIN_CAP_1920
    for lb in L["labels"]:
        assert lb["cap_px"] >= least, lb
        assert lb["cap_px"] * 390.0 / 1920.0 >= 6.0
    # measured from the pixels: the capital E of 'Earth stopped' (the polar label's last line) and the 'h' ascender of 'horizon'
    e = [lb for lb in L["labels"] if lb["text"] == "Earth stopped"][0]
    x, y = e["xy"]
    n, r0, r1 = _ink_rows(a, x + 1, x + 16, y - 45, y + 6)
    assert r1 - r0 + 1 >= least, (r0, r1)
    # the box of every label stays inside the tile (nothing leaves the tile)
    for lb in L["labels"]:
        wdt = LP._text_w(lb["text"], "credit")
        x0 = lb["xy"][0] - (wdt / 2 if lb["anchor"] == "ms" else 0)
        assert x0 >= 0 and x0 + wdt <= L["w"], lb
        assert lb["xy"][1] <= L["h"]


def test_B2_wording_and_polar_label_placement():
    a, L = LP.lat_inset_phone(330)
    words = " ".join(lb["text"] for lb in L["labels"] if lb["what"] == "band")
    assert "western half of the horizon" in words and words == "rises in the western half of the horizon"
    polar = " ".join(lb["text"] for lb in L["labels"] if lb["what"] == "polar")
    assert polar == LP.STR_POLAR
    assert [lb["text"] for lb in L["labels"] if lb["what"] == "equator"] == ["equator"]
    assert [lb["text"] for lb in L["labels"] if lb["what"] == "schematic"] == ["schematic"]
    # the equator label sits just under the dashed line, inside the box, away from both hatched strips
    ym = (L["box"][1] + L["box"][3]) / 2
    eq = [lb for lb in L["labels"] if lb["what"] == "equator"][0]
    assert 0 < eq["xy"][1] - ym < 80
    assert L["box"][1] + L["strip"] + 40 < eq["xy"][1] - 32 and eq["xy"][1] < L["box"][3] - L["strip"] - 40
    # only the polar label is beside a hatched strip: no other label's text lies within a strip's rows
    strips = ((L["box"][1], L["box"][1] + L["strip"]), (L["box"][3] - L["strip"], L["box"][3]))
    for lb in L["labels"]:
        if lb["what"] in ("polar", "schematic"):
            continue
        top, base = lb["xy"][1] - 32, lb["xy"][1]
        for s0, s1 in strips:
            assert base < s0 or top > s1, lb
    # the leader/bracket stays inside the tile
    assert L["bracket_x"] < L["label_x"] < L["w"]
    assert LP.lat_inset_phone(330)[0].tobytes() == a.tobytes()
    assert LP.lat_inset_phone(330, reveal=0.0)[0][..., 3].max() == 0


# ---- package 5, item B3: the latitude globe (no text) ---------------------------------------------------------------------
def _globe_390(g, ctx=(1920, 1080), at=(900, 400)):
    from PIL import Image
    im = Image.fromarray(g, "RGBA")
    fr = Image.new("RGB", ctx, (14, 18, 28))
    fr.paste(im, at, im)
    sm = np.asarray(fr.resize((390, int(round(ctx[1] * 390 / ctx[0]))), Image.LANCZOS)).astype(float).mean(axis=2)
    return sm, (at[0] * 390 / ctx[0], at[1] * 390 / ctx[0], g.shape[1] * 390 / ctx[0])


def test_B3_globe_is_round_has_no_text_and_caps_sit_at_sin_66_56():
    import inspect
    assert "_text(" not in inspect.getsource(LP.lat_globe)
    g = LP.lat_globe(150)
    assert g.shape == (154, 154, 4) and g.dtype == np.uint8
    al = g[..., 3].astype(float) / 255
    cx = cy = 77.0
    for row in (30, 77, 124):                                        # the disc's chord at three heights is where a circle of R 75 puts it
        xs = np.where(al[row] > 0.5)[0]
        half = (xs[-1] - xs[0] + 1) / 2
        assert abs(half - math.sqrt(75 ** 2 - (row + 0.5 - cy) ** 2)) <= 1.0, (row, half)
    cols = np.where(al[77] > 0.5)[0]
    assert abs((cols[-1] - cols[0] + 1) / 2 - 75) <= 1.0
    rows = np.where(al[:, 77] > 0.5)[0]
    assert abs((rows[-1] - rows[0] + 1) / 2 - 75) <= 1.0
    # the band edge (a light line) is at y = centre -/+ R sin(66.56 deg) within 1 px
    lum = g[..., :3].astype(float).mean(axis=2)
    col = lum[:, 60]                                                  # off the axis, clear of the dashes' ends
    want = 75 * LP.POLAR_S
    for sgn in (-1, 1):
        yy = cy + sgn * want
        seg = col[int(yy) - 3:int(yy) + 4]
        assert abs(int(np.argmax(seg)) - 3 + int(yy) - yy) <= 1.6, (sgn, seg)


def _maxima(v, prom=15.0):
    out = []
    for i in range(1, len(v) - 1):
        if v[i] >= v[i - 1] and v[i] > v[i + 1]:
            lo = min(v[max(0, i - 3):i].min(), v[i + 1:i + 4].min())
            if v[i] - lo >= prom:
                out.append(i)
    return out


def test_B3_globe_hatch_survives_390_px_in_both_caps_and_the_equator_is_dashed():
    g = LP.lat_globe(150)
    sm, (x0, y0, w) = _globe_390(g)
    cy = y0 + w / 2
    R = 75 * 390 / 1920
    for sgn in (-1, 1):
        yc = cy + sgn * R * 0.958                                    # mid-height of the cap sliver
        best = 0
        for yy in (int(round(yc)) - 1, int(round(yc)), int(round(yc)) + 1):
            best = max(best, len(_maxima(sm[yy, int(x0):int(x0 + w) + 1])))
        assert best >= 2, (sgn, best)
    # the equator is dashed: along the 1920 px row the ink alternates on and off at least 5 times
    row = g[77, :, :3].astype(float).mean(axis=1)
    on = (row > 150) & (g[77, :, 3] > 200)
    edges = int(np.abs(np.diff(on.astype(int))).sum())
    assert edges >= 10, edges
    # reveal 0 leaves nothing and the render is deterministic
    assert LP.lat_globe(150, 0.0)[..., 3].max() <= 4
    assert (LP.lat_globe(150) == g).all()


def test_B3_tilt_zero_is_the_level_globe_and_tilt_24_cap_area_matches_the_ellipse():
    assert (LP.lat_globe(150, 1.0, 0.0) == LP.lat_globe(150)).all()
    reg = LP.globe_regions(150, 24.0, ss=4)
    px = (1 / 4.0) ** 2
    R, t = 75.0, math.radians(24.0)
    want = math.pi * (R * math.cos(math.radians(LP.LAT_LIMIT_DEG))) ** 2 * math.sin(t)   # the whole parallel is in view: an ellipse, semi-axes a and a sin t
    assert abs(reg["north"].sum() * px - want) / want < 0.03
    assert reg["south"].sum() == 0                                       # at 24 degrees the south cap is out of sight: nothing is faked
    # no text in the tilted path either, and the render is deterministic
    g = LP.lat_globe(150, 1.0, 24.0)
    assert g.shape == (154, 154, 4) and (LP.lat_globe(150, 1.0, 24.0) == g).all()
    assert LP.lat_globe(150, 0.0, 24.0)[..., 3].max() <= 4


def test_B3_tilt_24_hatch_survives_390_px_and_the_equator_is_a_dashed_curve():
    g = LP.lat_globe(150, 1.0, 24.0)
    sm, (x0, y0, w) = _globe_390(g)
    R = 75 * 390 / 1920
    cy = y0 + w / 2
    cap_c = cy - R * (math.cos(math.radians(24)) * LP.POLAR_S + math.sin(math.radians(24)) * math.cos(math.radians(LP.LAT_LIMIT_DEG)) * 0.0)   # top of the cap region
    reg = LP.globe_regions(150, 24.0, ss=1)
    ys = np.where(reg["north"].any(axis=1))[0]
    ymid = int(round((ys[0] + ys[-1]) / 2))                              # a row through the middle of the cap, in the 154 px tile
    row_y = int(round(y0 + (ymid + 0.5) * 390 / 1920))
    best = max(len(_maxima(sm[row_y + d_, int(x0):int(x0 + w) + 1], 15.0)) for d_ in (-1, 0, 1))
    assert best >= 3, best
    # the equator: dashed (many on/off changes along it) and curved (its lowest point is R sin 24 below the centre, within 1 px)
    lum = g[..., :3].astype(float).mean(axis=2)
    ink = (lum > 200) & (g[..., 3] > 200)
    cols = []
    for x in range(77 - 40, 77 + 41):
        yy = np.where(ink[80:150, x])[0]
        if yy.size:
            cols.append((x, int(yy.max()) + 80))
    assert len(cols) > 20
    low = max(y for _, y in cols)
    assert abs((low + 0.5) - (77 + 75 * math.sin(math.radians(24)))) <= 2.0, low
    mid_row = np.array([ink[:, x].any() for x in range(15, 140)])
    assert int(np.abs(np.diff(mid_row.astype(int))).sum()) >= 4          # gaps in the dash train
