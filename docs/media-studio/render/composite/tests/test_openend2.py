"""Opening revisions, second pass (openend2.py, revision oe2): shots 02 and 04 after the independent review of the oe1 builds.

What is pinned here: the second context leaves openend.py as it found it and the oe1 specs unread for shots 02 and 04 only; the oe1
specs whose builds stand (01, 03, 65) are the files those builds were made from; shot 02's disclosure '(arrows: schematic)' arrives with
the line above it, stands 40 frames or more and keeps clear of the cloud leader, and nothing else of shot 02 moved; in shot 04 every
frame of a moving Earth is the same kind of mix (RV-20), the cut lands on the whole slate (RV-21), and what the review confirmed stays.
Nothing here accepts a picture: that is a reviewer's."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import openend2 as Q    # noqa: E402
import composite as C   # noqa: E402
import limbshots as L   # noqa: E402

O = Q.O
FPS = 24
SHOTS_DIR = HERE / "shots"
TIMING = json.loads(Path(C.TIMING).read_text(encoding="utf-8"))
FRAMES = {r["shot"]: int(r["frames"]) for r in TIMING["shots"]}
# the oe1 specs the standing builds of shots 01, 03 and 65 were made from (their manifests' spec sha256)
OE1_SPECS = {1: "2211dffd0fe6430f3a398e297aa3a45878f456c5bdf144a6f9956e34e2300599"}


def _raw(n, rev):
    return json.loads((SHOTS_DIR / f"shot-{n:02d}-{rev}.json").read_text(encoding="utf-8"))


def _have_mv1():
    try:
        O.mv1(1)
        O.mv1(O.MV1_LAST)
        return True
    except Exception:
        return False


HAVE_MV1 = _have_mv1()
L.unregister_roles()                                   # nothing loaded at import may leave the kit's pinned type tables changed


@pytest.fixture(scope="module", autouse=True)
def _roles():
    L.register_roles()
    yield
    L.unregister_roles()                               # the kit's pinned type tables are left as they were


@pytest.fixture(scope="module")
def s2():
    return Q.load(2)


@pytest.fixture(scope="module")
def s4():
    return Q.load(4)


# ------------------------------------------------------------------ isolation
def test_the_second_context_puts_openend_back():
    before = (O.rev_path, O.REV, O.earth_position, O.earth_tile)
    with Q.second():
        assert O.REV == "oe2" and O.rev_path(2).name == "shot-02-oe2.json" and O.rev_path(4).name == "shot-04-oe2.json"
        assert [O.rev_path(n).name for n in (1, 3, 65)] == ["shot-01-oe1.json", "shot-03-oe1.json", "shot-65-oe1.json"]
    assert (O.rev_path, O.REV, O.earth_position, O.earth_tile) == before
    assert not hasattr(O, "REV_FIRST")
    assert O.rev_path(2).name == "shot-02-oe1.json" and O.load(4)["revision"] == "oe1"


def test_only_shots_02_and_04_have_a_second_pass():
    assert Q.SHOTS == (2, 4)
    with pytest.raises(ValueError):
        Q.load(1)
    assert sorted(p.name for p in SHOTS_DIR.glob("*-oe2.json")) == ["shot-02-oe2.json", "shot-04-oe2.json"]


def test_shot_02_still_carries_its_first_labels_from_the_first_pass_spec_of_shot_01(s2):
    assert s2["carry_source"]["shot_01_spec_sha256"] == OE1_SPECS[1]
    assert hashlib.sha256((SHOTS_DIR / "shot-01-oe1.json").read_bytes()).hexdigest() == OE1_SPECS[1]


@pytest.mark.parametrize("n", [2, 4])
def test_frame_counts_are_timing_v5s(n):
    assert int(Q.load(n)["frames"]) == FRAMES[n]


@pytest.mark.parametrize("n", [2, 4])
def test_the_checks_of_both_passes_are_clean(n):
    assert Q.check(Q.load(n)) == []


@pytest.mark.parametrize("n", [2, 4])
def test_the_tags_are_the_first_passs(n):
    assert _raw(n, "oe2")["tags"] == _raw(n, "oe1")["tags"]


# ------------------------------------------------------------------ shot 02 (RV-13, RV-16)
def test_shot_02_changes_only_the_second_status_cue_and_the_disclosure_line():
    a, b = _raw(2, "oe1"), _raw(2, "oe2")
    same = set(a) - {"revision", "revises", "findings", "notes", "cues", "elements"}
    assert all(a[k] == b[k] for k in same)
    assert set(b) - set(a) == {"min_full_frames", "leader_clear_px"}
    ca, cb = {c["action"]: c for c in a["cues"]}, {c["action"]: c for c in b["cues"]}
    assert {k for k in ca if ca[k] != cb[k]} == {"air"} and cb["air"]["anchor"] == "and"
    ea, eb = {e["id"]: e for e in a["elements"]}, {e["id"]: e for e in b["elements"]}
    assert list(ea) == list(eb) and {k for k in ea if ea[k] != eb[k]} == {"seaschem"}
    assert eb["seaschem"]["lines"] == ["(arrows: schematic)"] == ea["seaschem"]["lines"]
    assert eb["seaschem"]["cue"] == eb["air"]["cue"] == "air" and "start_t" not in eb["seaschem"]


def test_shot_02_the_second_status_cue_is_the_spoken_and_before_the_air(s2):
    words = [(O.RU.RT.norm(w), t) for w, t in s2["shot_words"]]
    t_and = next(t for w, t in words if w == "and")
    t_air = next(t for w, t in words if w == "air")
    c = next(c for c in s2["cues"] if c["action"] == "air")
    assert c["t"] == pytest.approx(t_and, abs=1e-3) and t_and < t_air
    assert s2["forced_moves"] == [] and s2["retime_log"] == []


def test_shot_02_the_disclosure_stands_with_the_line_above_it_for_40_frames_or_more(s2):
    with Q.second():
        air, dis, ground = (O.full_frames(s2, k) for k in ("air", "seaschem", "ground"))
        first = Q.load(2) and None
    assert dis == air >= 40
    assert ground == 71                                # 'ground: stopped' is where the first pass left it
    with O.revision():                                 # the first pass, for the figure the review measured
        assert O.full_frames(O.load(2), "seaschem") == 16


def test_shot_02_keeps_three_text_blocks_at_most(s2):
    with Q.second():
        br = O.block_report(s2)
    assert br["max_blocks"] <= 3 and br["frames_over_limit"] == 0


def test_shot_02_the_cloud_leader_keeps_clear_of_the_disclosure_line(s2):
    lc = Q.leader_clearance(s2)
    assert lc["frames_together"] >= 44 and lc["least_px"] >= 10
    with Q.second():
        with O.revision():
            box = next(O.P.text_box(q) for q in O.V.text_prims(s2, 80 / FPS) if q["key"].startswith("seaschem"))
            cap = O.P.cap_px(next(e for e in s2["elements"] if e["id"] == "seaschem")["role"])
    assert cap >= O.P.CAP["credit"] and box[0] >= O.P.SAFE[0]


# ------------------------------------------------------------------ shot 04 (RV-20)
def test_kernel_weights_are_a_mix_centred_on_the_position():
    for kernel in ("pair", "bspline2"):
        for p in np.linspace(100.0, 103.0, 61):
            ws = Q.weights(kernel, float(p))
            assert all(w >= -1e-12 for _, w in ws)
            assert sum(w for _, w in ws) == pytest.approx(1.0)
            assert sum(n * w for n, w in ws) == pytest.approx(float(p))
    assert Q.weights("single", 283.0) == [(283, 1.0)]
    with pytest.raises(ValueError):
        Q.weights("single", 283.5)


def test_the_bspline_kernel_has_one_second_moment_at_every_phase_and_the_plain_pair_does_not():
    ps = [float(p) for p in np.linspace(200.0, 201.0, 41)]
    m_b = [Q.second_moment(Q.weights("bspline2", p), p) for p in ps]
    m_p = [Q.second_moment(Q.weights("pair", p), p) for p in ps]
    assert max(m_b) - min(m_b) < 1e-12 and m_b[0] == pytest.approx(Q.BSPLINE2_SECOND_MOMENT)
    assert max(m_p) - min(m_p) == pytest.approx(0.25)  # the first pass: a pure frame (0) beside a half mix (0.25)


def test_shot_04_the_stopping_earth_is_the_same_pair_on_every_frame(s4):
    e1 = s4["earths"]["items"][0]
    assert e1["kernel"] == "pair" and e1["phase"] == 0.25 and e1["drift_files_per_frame"] == 0.5
    sig = {tuple(sorted(round(w, 6) for _, w in Q.earth_weights(s4, e1, j))) for j in range(FRAMES[4])}
    assert sig == {(0.25, 0.75)}
    fe = Q.rest_frame(s4, e1)
    ps = [Q.earth_position(s4, e1, j) for j in range(FRAMES[4])]
    assert {round(b - a, 9) for a, b in zip(ps[:fe], ps[1:fe + 1])} == {1.0}          # the render's own rate until the ground is at rest
    assert {round(b - a, 9) for a, b in zip(ps[fe:], ps[fe + 1:])} == {0.5}           # then one even drift, no hold and no jump
    assert min(n for j in range(fe, FRAMES[4]) for n, _ in Q.earth_weights(s4, e1, j)) == O.MV1_STOPPED
    assert max(n for n, _ in Q.earth_weights(s4, e1, FRAMES[4] - 1)) == O.MV1_LAST


def test_shot_04_the_ground_comes_to_rest_inside_the_word_dead(s4):
    e1 = s4["earths"]["items"][0]
    words = [(O.RU.RT.norm(w), t) for w, t in s4["shot_words"]]
    k = next(i for i, (w, _) in enumerate(words) if w == "dead")
    assert words[k][1] * FPS <= Q.rest_frame(s4, e1) <= words[k + 1][1] * FPS
    brake0 = Q.rest_frame(s4, e1) - (O.MV1_STOPPED + e1["phase"] - O.MV1_LAST_TURNING)
    assert brake0 >= words[k - 1][1] * FPS                                             # the brake starts no earlier than 'stopping'


def test_shot_04_the_fading_earth_uses_three_frames_of_the_steady_turn_and_never_repeats(s4):
    e2 = s4["earths"]["items"][1]
    rows = [Q.earth_weights(s4, e2, j) for j in range(FRAMES[4])]
    assert e2["kernel"] == "bspline2"
    assert max(n for ws in rows for n, _ in ws) <= O.MV1_LAST_TURNING and min(n for ws in rows for n, _ in ws) >= 1
    ps = [Q.earth_position(s4, e2, j) for j in range(FRAMES[4])]
    assert all(b > a for a, b in zip(ps, ps[1:]))
    assert all(a != b for a, b in zip(rows, rows[1:]))
    m2 = [Q.second_moment(ws, p) for ws, p in zip(rows, ps)]
    assert max(m2) - min(m2) < 1e-9
    f0 = O.V.word_t(s4, e2["fade_word"]) * FPS
    with Q.second():
        assert O.earth_rate(s4, e2, int(f0)) == 1.0 and O.earth_rate(s4, e2, FRAMES[4] - 1) < 0.15


def test_shot_04_the_still_earth_is_one_rendered_frame(s4):
    e3 = s4["earths"]["items"][2]
    assert e3["kernel"] == "single" and {tuple(Q.earth_weights(s4, e3, j)) for j in range(FRAMES[4])} == {((e3["file"], 1.0),)}


@pytest.mark.skipif(not HAVE_MV1, reason="the MV-1 frames are not in this checkout")
def test_shot_04_each_moving_earth_keeps_one_sharpness_from_frame_to_frame(s4):
    e1, e2, _ = s4["earths"]["items"]
    first = O.load(4)
    f1, f2, _ = first["earths"]["items"]
    frames = range(150, 170)
    with Q.second():
        new1 = [Q.edge_measure(O.earth_tile(s4, e1, j)[0]) for j in frames]
        new2 = [Q.edge_measure(O.earth_tile(s4, e2, j)[0]) for j in frames]
    old1 = [Q.edge_measure(O.earth_tile(first, f1, j)[0]) for j in frames]
    old2 = [Q.edge_measure(O.earth_tile(first, f2, j)[0]) for j in frames]

    def swing(v):
        return (max(v) - min(v)) / (sum(v) / len(v))

    assert swing(old1) > 0.08 and swing(old2) > 0.08   # the finding: a tenth of the edge strength came and went
    assert swing(new1) < 0.01                          # the pair: the same mix, mirrored
    assert swing(new2) < 0.035                         # the three-frame kernel: equal to second order


# ------------------------------------------------------------------ shot 04 (RV-21) and what the review confirmed
def test_shot_04_the_cut_lands_on_the_whole_slate(s4):
    assert Q.first_frame_problems(s4) == []
    assert s4["earths"]["rings_cue"] is None
    with Q.second():
        assert O.full_frames(s4, "three") >= 48
        with O.revision():
            head = next(e for e in O.V.text_elements(s4) if e["id"] == "three")
            assert O.V.alpha_of(s4, head, 0.0) == pytest.approx(1.0)
            assert O.V.alpha_of(s4, head, (O.V.cue(s4, "solid") * FPS + 26) / FPS) < 0.02     # it leaves as in the first pass
        assert [tx for tx, s in O.tag_states(s4, "review", 0.0) if s > 0.99] == ["The question"]


def test_shot_04_changes_nothing_else():
    a, b = _raw(4, "oe1"), _raw(4, "oe2")
    same = set(a) - {"revision", "revises", "findings", "notes", "source", "earths", "elements"}
    assert set(a) == set(b) and all(a[k] == b[k] for k in same)
    assert {k: v for k, v in a["source"].items() if k != "admission"} == {k: v for k, v in b["source"].items() if k != "admission"}
    ea, eb = {e["id"]: e for e in a["elements"]}, {e["id"]: e for e in b["elements"]}
    assert list(ea) == list(eb) and {k for k in ea if ea[k] != eb[k]} == {"three"}
    assert {k: v for k, v in ea["three"].items() if k not in ("cue", "text_cue")} == {k: v for k, v in eb["three"].items() if k not in ("cue", "text_cue")}
    assert {k: v for k, v in a["earths"].items() if k not in ("items", "rings_cue")} == {k: v for k, v in b["earths"].items() if k not in ("items", "rings_cue")}
    for x, y in zip(a["earths"]["items"], b["earths"]["items"]):
        assert {k for k in set(x) | set(y) if x.get(k) != y.get(k)} <= {"kernel", "phase", "drift_files_per_frame", "stop_after_frames", "end_file"}
        assert x["centre"] == y["centre"] and x["cue"] == y["cue"] and x["mode"] == y["mode"]


def test_shot_04_the_case_tiles_and_the_hold_are_the_first_passs(s4):
    first = O.load(4)
    with Q.second():
        new = [O.full_frames(s4, k) for k in ("t1", "t2", "t3")]
    assert new == [O.full_frames(first, k) for k in ("t1", "t2", "t3")]
    assert new[2] >= 36                                # all three tiles together for 1.5 s or more
