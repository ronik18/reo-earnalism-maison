"""Shot 07, revision shot-07-r2 (timing v7): the overlay's timing after the independent clip review of 22 December 2026 (C07-01 to C07-04,
C07-07). Every label is whole for the look spec's 1.5 s and still enters on its word; no two elements arrive on one frame; the shared panel
does not grow in one frame; the east arrow is gone before the equator line is drawn and the line is whole before the cut; a record never
holds a build folder's path. Revision 1's spec is kept by hash, shows the review's findings by the same measure, and a spec without the new
keys draws as it did."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import rev7 as R        # noqa: E402
import limbshots as L   # noqa: E402

M = R.M
FPS = R.FPS
R1_SPEC_SHA256 = "2bd39c3a1dc0fcc64bf9674cdcb029fafd4e9bbf5844fdccbc0af113a68c43bc"     # as revision 1's manifest names it
NEW_KEYS = {"gnd": {"out": "grounds"}, "air": {"out": "kmh"}, "east": {"out": "equator"}, "fig": {"panel_grow_s": 0.25},
            "lapse": {"delay_s": 0.5}, "equator": {"sweep_s": 0.3}}


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()


@pytest.fixture(scope="module")
def spec2():
    with R.v7():
        s = R.load(7)
    return s


@pytest.fixture
def spec(spec2):
    """Revision 2's spec with moving.py bound to timing v7 for this one test; the binding is put back when the test ends."""
    with R.v7():
        yield spec2


@pytest.fixture(scope="module")
def spec1():
    return M.load(7)            # revision 1: the lane's own spec and binding, untouched


def by_id(table):
    return {r["id"]: r for r in table}


def test_revision_1_spec_is_kept_and_revision_2_changes_only_the_six_timing_keys():
    r1p = HERE / "shots/shot-07.json"
    assert hashlib.sha256(r1p.read_bytes()).hexdigest() == R1_SPEC_SHA256
    r1 = json.loads(r1p.read_text(encoding="utf-8"))
    r2 = json.loads(R.spec_path7(7).read_text(encoding="utf-8"))
    assert r2["revision"] == "shot-07-r2" and "revision" not in r1
    for k in r1:
        if k not in ("elements", "notes", "plan_row"):
            assert r2[k] == r1[k], k                      # cues, source, window, unit lines, required lines, case tag: revision 1's
    assert [e["id"] for e in r2["elements"]] == [e["id"] for e in r1["elements"]]
    for e1, e2 in zip(r1["elements"], r2["elements"]):
        want = dict(e1, **NEW_KEYS[e1["id"]]) if e1["id"] in NEW_KEYS else e1
        assert e2 == want, e1["id"]                       # strings, places, colours, sizes: revision 1's


def test_the_binding_is_timing_v7_and_is_put_back(spec2):
    before = (M.spec_path, M.C.TIMING, M.CONTRACT)
    with R.v7():
        assert M.C.TIMING == R.TIMING7 and M.spec_path(7).name == "shot-07-r2.json" and M.CONTRACT.name == "contract-v5.json"
    assert (M.spec_path, M.C.TIMING, M.CONTRACT) == before
    assert int(spec2["frames"]) == 226 and spec2["timing_row"]["start_frame"] == 1158
    assert spec2["forced_moves"] == [] and spec2["retime_log"] == []


def test_every_cue_is_on_its_word_and_is_revision_1s(spec, spec1):
    assert [(c["action"], c["anchor"], c["t"]) for c in spec["cues"]] == [(c["action"], c["anchor"], c["t"]) for c in spec1["cues"]]
    for c in spec["cues"]:
        assert c["word_t"] is not None and abs(c["t"] - c["word_t"]) * FPS <= 2.0 and c["t"] == c["word_t"]
    t2, t1 = by_id(R.whole_table(spec)), by_id(R.whole_table(spec1))
    for k in ("gnd", "air", "east", "old", "fig", "equator"):          # every entry is where revision 1 had it: nothing moved off its word
        assert t2[k]["first_shown_frame"] == t1[k]["first_shown_frame"], k
    for k in ("gnd", "air", "old", "fig"):
        assert t2[k]["first_whole_frame"] == t1[k]["first_whole_frame"], k


def test_c07_01_and_c07_02_every_label_is_whole_for_the_reading_time(spec, spec1):
    t2, t1 = by_id(R.whole_table(spec)), by_id(R.whole_table(spec1))
    assert (t1["gnd"]["first_whole_frame"], t1["gnd"]["last_whole_frame"]) == (23, 28)          # the review's own counts on revision 1
    assert (t1["air"]["first_whole_frame"], t1["air"]["last_whole_frame"]) == (41, 71)
    assert (t2["gnd"]["first_whole_frame"], t2["gnd"]["last_whole_frame"]) == (23, 71)
    assert (t2["air"]["first_whole_frame"], t2["air"]["last_whole_frame"]) == (41, 115)
    for r in t2.values():
        if r["kind"] == "text":
            assert r["seconds_whole"] >= R.READ_S, r["element"]
    assert t2["gnd"]["seconds_whole"] >= 2.0 and t2["air"]["seconds_whole"] >= 3.0


def test_a_label_that_leaves_is_gone_before_the_next_one_begins_to_arrive(spec):
    gnd, air, old, fig = (next(e for e in spec["elements"] if e["id"] == k) for k in ("gnd", "air", "old", "fig"))
    for i in range(226):
        t = i / FPS
        assert not (M.alpha_of(spec, gnd, t) > 0.003 and M.alpha_of(spec, old, t) > 0.003)      # 'ground: stopped' leaves on [ground's]
        assert not (M.alpha_of(spec, air, t) > 0.003 and M.alpha_of(spec, fig, t) > 0.003)      # the air label leaves on [1,674]


def test_c07_03_no_two_elements_arrive_on_one_frame_or_within_0_4_s(spec, spec1):
    ff1 = R.first_frames(R.whole_table(spec1))
    assert any(set(ids) == {"fig", "lapse"} for _, ids in ff1)                                  # revision 1: the two on one frame
    ff = R.first_frames(R.whole_table(spec))
    assert all(len(ids) == 1 for _, ids in ff)
    assert min(b - a for (a, _), (b, _) in zip(ff, ff[1:])) / FPS >= M.RU.EVENT_GAP
    t2 = by_id(R.whole_table(spec))
    assert t2["lapse"]["first_shown_frame"] - t2["fig"]["first_shown_frame"] == 12              # half a second after the readout
    assert t2["lapse"]["delay_after_cue_s"] == 0.5 and t2["lapse"]["seconds_whole"] >= 3.5
    assert M.timing_problems(spec) == []
    close = json.loads(json.dumps(spec))
    next(e for e in close["elements"] if e["id"] == "lapse")["delay_s"] = 0.2
    assert "two arrivals closer than 0.4 s (look spec 7)" in M.timing_problems(close)           # the lane's rule sees a staggered entry
    late = json.loads(json.dumps(spec))
    next(e for e in late["elements"] if e["id"] == "lapse")["delay_s"] = 3.0
    assert any("is not whole for 1.5 s before the end" in p for p in M.timing_problems(late))


def test_the_time_lapse_rate_is_on_screen_with_the_readout(spec):
    """Contract v5, es03: 'with the time-lapse rate where the ground's speed is read out (shot 07)'."""
    t2 = by_id(R.whole_table(spec))
    both = min(t2["fig"]["last_whole_frame"], t2["lapse"]["last_whole_frame"]) - max(t2["fig"]["first_whole_frame"], t2["lapse"]["first_whole_frame"]) + 1
    assert both / FPS >= 3.5 and t2["lapse"]["whole_to_the_cut"] and t2["fig"]["whole_to_the_cut"]
    lapse = next(e for e in spec["elements"] if e["id"] == "lapse")
    assert " ".join(lapse["lines"]) == M.TIME_LAPSE_LABEL


def test_c07_03_the_shared_panel_does_not_grow_in_one_frame(spec, spec1):
    assert R.panel_steps(spec1)["oldspeed"]["largest_edge_move_px"] == pytest.approx(58.0, abs=1.0)     # revision 1: a whole line in one frame
    st = R.panel_steps(spec)
    assert 0 < st["oldspeed"]["largest_edge_move_px"] <= 16.0
    assert all(v["largest_edge_move_px"] <= 16.0 for v in st.values())
    box = lambda s, i: next(b for eid, b, a in M.panels(s, i / FPS) if eid == "oldspeed")          # noqa: E731
    assert box(spec, 119) == pytest.approx(box(spec1, 119))                                        # before: revision 1's one-line box
    assert box(spec, 126) == pytest.approx(box(spec1, 126), abs=1e-6)                              # after six frames: revision 1's two-line box
    hs = [box(spec, i)[3] for i in range(119, 127)]
    assert all(b >= a for a, b in zip(hs, hs[1:])) and hs[0] < hs[3] < hs[-1]                      # it only grows, and by steps


def test_a_spec_without_the_new_keys_draws_as_it_did(spec1):
    old = next(e for e in spec1["elements"] if e["id"] == "old")
    fig = next(e for e in spec1["elements"] if e["id"] == "fig")
    eq = next(e for e in spec1["elements"] if e["id"] == "equator")
    assert M.arrival_delay(fig) == 0.0 and M.arrivals(spec1) == sorted(c["t"] for c in spec1["cues"])
    for i in (100, 121, 122, 130):
        t = i / FPS
        live = [(e, M.alpha_of(spec1, e, t)) for e in (old, fig)]
        live = [(e, a) for e, a in live if a >= 0.003]
        want = M.panel_box([p for e, _ in live for p in M.element_prims(spec1, e, t)], 16)
        assert M.group_box(spec1, live, t) == want                                                 # the box of every member on screen, as before
    t = 215 / FPS
    t0 = M.cue(spec1, "equator")
    assert M.sweep(spec1, "equator", "end", t) == M.P.ease((t - t0) / (226 / FPS - t0))
    assert M.sweep(spec1, "equator", "end", t, None) == M.sweep(spec1, "equator", "end", t)
    assert M.sweep(spec1, "equator", "end", t0 + 0.3, 0.3) == 1.0 and eq.get("sweep_s") is None


def test_c07_04_the_arrow_is_gone_before_the_line_and_the_line_is_whole_before_the_cut(spec, spec1):
    east, eq = (next(e for e in spec["elements"] if e["id"] == k) for k in ("east", "equator"))
    e1, q1 = (next(e for e in spec1["elements"] if e["id"] == k) for k in ("east", "equator"))
    assert any(R.strength(spec1, e1, i / FPS) > 0.5 and R.strength(spec1, q1, i / FPS) > 0.5 for i in range(226))     # revision 1: the line over the arrow
    for i in range(226):
        assert not (R.strength(spec, east, i / FPS) > R.DRAWN and R.strength(spec, eq, i / FPS) > R.DRAWN), i
    t2, t1 = by_id(R.whole_table(spec)), by_id(R.whole_table(spec1))
    assert t2["east"]["first_whole_frame"] == t1["east"]["first_whole_frame"] and t2["east"]["seconds_whole"] >= 5.0
    assert t2["equator"]["first_shown_frame"] == t1["equator"]["first_shown_frame"]               # still drawn from its word
    assert t2["equator"]["whole_to_the_cut"] and t2["equator"]["frames_whole"] >= 10 > t1["equator"]["frames_whole"]


def test_the_reviews_findings_by_this_measure_revision_1_has_them_and_revision_2_has_none(spec, spec1):
    f1 = R.timing_findings(spec1)
    assert any(s.startswith("'ground: stopped' is whole for") for s in f1)
    assert any(s.startswith("'air: drifting east, illustrative' is whole for") for s in f1)
    assert any("first show on the same frame" in s for s in f1) and any(s.startswith("panel oldspeed moves an edge") for s in f1)
    assert R.timing_findings(spec) == []


def test_never_more_than_five_text_items_and_the_strings_are_the_plan_rows(spec, spec1):
    assert M.densest(spec)["items"] <= M.RU.MAX_LINES
    texts = lambda s: [" ".join(e["lines"]) for e in s["elements"] if e.get("lines")]             # noqa: E731
    assert texts(spec) == texts(spec1) == ["ground: stopped", "air: drifting east, illustrative", "the ground's old speed", "1,674 km/h",
                                           "time-lapse: about 1,400 times real speed"]
    assert spec["case_tag"] == spec1["case_tag"] == "Case 1: the ground stops"
    assert M.P.tag_box({"strings": {}, "case_tag": spec["case_tag"]}) == M.P.tag_box({"strings": {}, "case_tag": spec1["case_tag"]})


def test_c07_07_a_record_never_holds_a_build_folders_path(tmp_path):
    inside = M.ROOT / "production/audiovisual/earth-stops/media/composite-moving-mv2-shot07-r2/shot-07.mov"
    assert M.clip_record_path(inside) == "production/audiovisual/earth-stops/media/composite-moving-mv2-shot07-r2/shot-07.mov"
    out = M.clip_record_path(tmp_path / "build" / "shot-07.mov")
    assert out == "shot-07.mov" and "/" not in out


MV2 = pytest.mark.skipif(not M.MV2_DIR.exists() or not any(M.MV2_DIR.glob("mv-2-*frames-*.tar")), reason="the MV-2 tars are not in this checkout")


@MV2
def test_the_whole_check_passes_and_the_plate_is_untouched_away_from_the_overlay(spec):
    if M.mv2_missing(spec):
        pytest.skip("not every MV-2 frame of the shot is in this checkout")
    assert R.check(spec) == []
    r = M.integrity(spec, [0, 50, 100, 123, 137, 204, 212, 225])
    assert r["differing_pixels"] == 0 and r["max_diff"] == 0


@MV2
def test_the_pixels_agree_with_the_builder_on_a_label(spec):
    """The table read from pictures gives the builder's whole frames for 'ground: stopped' (frames 14 to 80 rendered, the rest taken as the plate)."""
    if M.mv2_missing(spec):
        pytest.skip("not every MV-2 frame of the shot is in this checkout")

    def frames():
        for i in range(226):
            yield M.render_frame(spec, i) if 14 <= i <= 80 else M.plate_layer(spec, i)
    px = by_id(R.pixel_table(spec, frames()))
    assert (px["gnd"]["first_whole_frame"], px["gnd"]["last_whole_frame"]) == (23, 71)
