"""The V10 globe revision's tide geometry (independent retest finding V10-B1, docs/media-studio/direction/earth/
v10-globe-clip-retest-20261223.md): the Moon's flat ring must fit the globe under it. Two rules are held so the fault cannot return:

  the Moon's track stays inside its real latitude limit (about 28.7 degrees), i.e. the plate's view axis is that close to the planet's;
  the coast marker's pulse is in phase: the Moon (and the far-side tip, half a turn on) is over the marker's meridian when the tip passes.

Only specs, plate cameras and the timing file are read: no picture is opened, so these run without the title's media.
"""
import copy
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import rev_v10_globe as G      # noqa: E402
import rev_v10_plates as PLT   # noqa: E402

B, C, E = G.B, G.C, G.E


def load(n):
    s = E.load(n, G.VARIANT.get(n))
    E.band_for(s)
    return s


@pytest.fixture()
def v10():
    with G.v10():
        yield


def test_the_context_puts_everything_back():
    timing, path = C.TIMING, B.spec_path
    with G.v10():
        assert C.TIMING == G.TIMING7 and B.spec_path is G.spec_path
    assert C.TIMING == timing and B.spec_path is path and not B._CONT and not E._PASS


@pytest.mark.parametrize("n", G.TIDE_SHOTS)
def test_every_tide_shot_stands_on_a_plate_that_keeps_the_moon_inside_its_latitude_limit(v10, n):
    s = load(n)
    tilt = PLT.ring_tilt_deg(G.plate_shot_file(s["plate"]["id"]))
    assert tilt <= PLT.MOON_LATITUDE_LIMIT, (n, s["plate"]["id"], tilt)
    assert tilt < 0.01, (n, s["plate"]["id"], tilt)              # as built: pole-on, the ring is the equator's plane
    assert G.geometry_problems(s) == []


def test_the_limit_is_the_moons_and_a_plate_beyond_it_is_refused(v10):
    assert PLT.MOON_LATITUDE_LIMIT == 28.7
    s = load(43)                                                  # a ring and no coast marker: rule (a) alone
    inside = PLT.make("t", 1, "", 90.0 - 28.0, 0.0, 0.0, 6.0)
    beyond = PLT.make("t", 1, "", 90.0 - 29.5, 0.0, 0.0, 6.0)
    assert abs(PLT.ring_tilt_deg(inside) - 28.0) < 1e-6 and abs(PLT.ring_tilt_deg(beyond) - 29.5) < 1e-6
    assert G.geometry_problems(s, shot_file=inside) == []
    errs = G.geometry_problems(s, shot_file=beyond)
    assert len(errs) == 1 and "29.5 degrees of latitude" in errs[0]


@pytest.mark.parametrize("n", (45, 46))
def test_the_coast_marker_stands_on_its_coast_and_the_moon_passes_over_its_meridian(v10, n):
    s = load(n)
    assert s["plate"]["id"] == "PL-17"
    assert G.geometry_problems(s) == []
    coast = json.loads((G.PLATE_FILES / G.COAST_FILE["PL-17"]).read_text(encoding="utf-8"))
    sf = G.plate_shot_file("PL-17")
    ang, _ = PLT.screen_angle(sf, coast["lat"], coast["lon"])
    assert abs(ang - PLT.COAST_ANGLE) < 0.01                       # where the marker stood on PL-6: the Moon's angles and cues are unchanged
    for turn in (0.0, 180.0):
        lat, lon = PLT.moon_sub_point(sf, ang + turn)
        assert abs(lat) < 0.01 and G._away(lon, coast["lon"] + turn) < 0.05, (turn, lat, lon)


def test_both_tip_pulses_of_shot_45_come_with_the_moon_over_the_coasts_meridian(v10):
    s = load(45)
    rows = {r["tip"]: r for r in G.tip_table(s)}
    assert set(rows) == {"near", "far"} and all("t" in r for r in rows.values())
    step = max(abs(B.moon_angle(s, r["t"] + 1.0 / B.FPS) - B.moon_angle(s, r["t"])) for r in rows.values())
    assert rows["near"]["degrees_from_the_coast_meridian"] <= step
    assert rows["far"]["degrees_from_the_coast_meridian_plus_half_a_turn"] <= step
    assert rows["near"]["t"] < rows["far"]["t"] and all(abs(r["moon_over"]["lat"]) < 0.01 for r in rows.values())


def test_the_first_build_on_the_oblique_plate_is_refused(v10, monkeypatch):
    """The shot 45 that was sent back: PL-14, 33 degrees off the axis, the Moon 43 degrees of longitude from the marker."""
    monkeypatch.setattr(G, "ROUND2", ())                           # spec_path then names the first round's files
    G._forget()
    s = load(45)
    assert s["plate"]["id"] == "PL-14"
    errs = G.geometry_problems(s)
    assert any("33.0 degrees of latitude" in e for e in errs)
    assert any("43.1 degrees of longitude" in e and "near tip" in e for e in errs)
    assert any("pulse comes at" in e for e in errs)
    with pytest.raises(RuntimeError, match="degrees of latitude"):
        G.build(45, Path("/nonexistent"))                          # refused before anything is drawn


def test_a_marker_moved_off_its_coast_or_a_turned_camera_is_refused(v10):
    s = load(45)
    moved = copy.deepcopy(s)
    for e in moved["elements"]:
        if e.get("type") == "marker" and "plate_xy" in e:
            e["plate_xy"] = [e["plate_xy"][0] + 40, e["plate_xy"][1]]
    assert any("plate px from" in e for e in G.geometry_problems(moved))
    # the same picture with the record naming a coast 20 degrees of longitude away: the pulse would be out of phase
    coast = json.loads((G.PLATE_FILES / G.COAST_FILE["PL-17"]).read_text(encoding="utf-8"))
    wrong = dict(coast, lon=coast["lon"] + 20.0)
    errs = G.geometry_problems(s, coast=wrong)
    assert any("plate px from" in e for e in errs) and any("pulse comes at" in e for e in errs)
