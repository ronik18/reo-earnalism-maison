"""Look spec v1 (finishing pass, grounds, type and colour grammar, scale labels): tests for what the look proof added."""
import copy
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

import spec as S
import tokens as K
import grounds as G
import finish as F

VEC = Path(__file__).resolve().parents[1]
PROOF = (11, 14, 21)
FONT_DIR = Path("/usr/share/fonts/opentype/inter")
FONT_FILES = ("Inter-Regular.otf", "Inter-Medium.otf", "Inter-SemiBold.otf", "Inter-Bold.otf",
              "InterDisplay-SemiBold.otf", "InterDisplay-Bold.otf")
HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def spec(n):
    return S.load(S.spec_path(n))


# ---- type system and colour grammar (look spec 4 and 5)

def test_hero_cap_height_is_9_to_11_per_cent():
    cap = K.ROLE_SIZE["hero"] * K.CAP_PX_PER_FS / K.HEIGHT_PX
    assert K.HERO_CAP_MIN <= cap <= K.HERO_CAP_MAX


def test_unit_is_055_of_hero_and_never_below_body_floor():
    assert K.ROLE_SIZE["unit"] == round(K.ROLE_SIZE["hero"] * K.UNIT_SCALE)
    assert K.UNIT_MIN_FS * K.CAP_PX_PER_FS / K.HEIGHT_PX >= K.CAP_BODY_MIN


def test_floors_raised_never_lowered():
    assert K.CAP_BODY_MIN >= 0.032 and K.CAP_CREDIT_MIN >= 0.024 and K.MIN_DWELL_S >= 1.5 and K.CLEAR_PX >= 12
    for role, fs in K.ROLE_SIZE.items():
        floor = K.CAP_CREDIT_MIN if role == "credit" else K.CAP_BODY_MIN
        assert fs * K.CAP_PX_PER_FS / K.HEIGHT_PX >= floor - 1e-9, role


def test_faces_are_inter_and_inter_display():
    assert K.FONT == "Inter" and K.FONT_DISPLAY == "Inter Display"
    assert K.ROLE_FACE["hero"] == ("Inter Display", "BOLD")
    assert K.ROLE_FACE["unit"] == ("Inter", "MEDIUM") and K.ROLE_FACE["label"] == ("Inter", "MEDIUM")
    assert K.ROLE_FACE["credit"] == ("Inter", "NORMAL") and K.ROLE_FACE["eyebrow"] == ("Inter", "SEMIBOLD")
    assert K.MINUS == "\u2212" and K.THIN_SPACE == "\u2009"


@pytest.mark.skipif(not FONT_DIR.exists(), reason="Inter not installed here")
def test_font_files_recorded_by_sha256_in_readme():
    readme = (VEC / "README.md").read_text(encoding="utf-8")
    for f in FONT_FILES:
        h = hashlib.sha256((FONT_DIR / f).read_bytes()).hexdigest()
        assert h in readme and f in readme, f


def test_colour_grammar_one_meaning_each():
    meanings = {"ink": K.INK, "motion": K.SKY, "data": K.DATA, "takeaway": K.TAKEAWAY, "sun": K.SUN, "stopped": K.STOPPED}
    assert len(set(v.upper() for v in meanings.values())) == len(meanings)
    assert K.TAKEAWAY == K.AMBER


# ---- scale labels (plan v4 amendment 1) and allowed strings

def test_amendment_rules_read_from_the_amendment():
    strings, shots = S.amendment_rules()
    assert strings == {"not to scale", "schematic, not to scale", "zoomed"} and shots == {12, 21, 25, 62}


def test_scale_label_refused_in_an_unnamed_shot_without_citation():
    d = copy.deepcopy(spec(9))
    d["plan_text"].append("not to scale")
    d["notes"] = "no citation"
    assert any("scale label" in p for p in S.problems(d))
    d["notes"] = "uses " + S.AMENDMENT_CITE
    assert not any("scale label" in p for p in S.problems(d))


@pytest.mark.parametrize("n", PROOF)
def test_proof_strings_allowed(n):
    d = spec(n)
    assert S.problems(d) == []
    for k, v in d["strings"].items():
        assert v in d["plan_text"]


def test_scale_rule_on_the_proof_shots():
    d11 = spec(11)
    v = {b["id"]: b["value"] for b in d11["chart"]["bars"]}
    assert v["escape"] / v["ground"] == 24 and d11["strings"]["ratio"] == "24 x"        # drawn to scale
    assert "not to scale" in spec(21)["strings"].values()                              # Sun distance and size
    assert "schematic, not to scale" in spec(14)["strings"].values()                    # layers and arrow lengths
    assert S.AMENDMENT_CITE in spec(14)["notes"]


@pytest.mark.parametrize("n", PROOF)
def test_proof_shots_have_a_finish_block_with_their_ground(n):
    # look proof v2 (look spec 11): each shot stands on a rendered picture; the star field without a limb behind it
    want = {11: ("G-space", "earth-escape"), 14: ("G-space", "cutaway"), 21: ("G-space", "earth-orbit")}[n]
    fin = spec(n)["finish"]
    assert (fin["ground"], fin["picture"]) == want and fin["camera"]


def test_finish_block_refuses_unknown_keys():
    d = copy.deepcopy(spec(11))
    d["finish"]["zoom"] = 2
    d["finish"]["camera"][0]["roll"] = 1
    pr = S.problems(d)
    assert any("finish: unknown key" in p for p in pr) and any("finish camera: unknown key" in p for p in pr)


# ---- camera

@pytest.mark.parametrize("n", PROOF)
def test_camera_always_moves_and_stays_gentle(n):
    d = spec(n)
    keys = F.camera_keys(d)
    params = G.load_params()
    prev = None
    for i in range(int(d["frames"])):
        cam = F.camera_at(keys, i / 24, float(d["duration"]), float(params["camera_base_push"]))
        assert 0.97 <= cam[0] <= 1.08
        if prev is not None:
            assert cam != prev, i
        prev = cam


# ---- grounds

@pytest.mark.parametrize("name", G.NAMES)
def test_grounds_move_every_frame(name):
    params = G.load_params()
    n = 6
    frames = [G.view(name, params, i, n) for i in range(n)]
    for a, b in zip(frames, frames[1:]):
        assert a.shape == (G.H, G.W, 3)
        assert float(np.abs(a - b).mean()) > 1e-6


def test_ground_drift_is_1_to_3_per_cent_of_frame():
    for name, gp in G.load_params()["grounds"].items():
        d = max(abs(gp["drift"][0]), abs(gp["drift"][1]))
        assert 0.01 <= d <= 0.03, name


# ---- compositor determinism and frame count

def _synthetic(n):
    for i in range(n):
        a = np.zeros((G.H, G.W, 4), np.uint8)
        a[400:600, 300 + 10 * i:1400 + 10 * i] = (230, 230, 220, 255)
        a[700:720, 300:1600] = (91, 184, 240, 200)
        yield a


@pytest.mark.skipif(not HAVE_FFMPEG, reason="needs ffmpeg")
def test_compositor_is_deterministic_and_exact_in_frames(tmp_path):
    d = {"duration": 4 / 24, "frames": 4, "cues": [{"t": 0.0, "anchor": "t", "action": "x"}],
         "finish": {"ground": "G-deep", "camera": [{"t": 0, "scale": 1.0}, {"t": "end", "scale": 1.03, "look": [0.5, 0.2]}]}}
    params = G.load_params()
    outs = []
    for k in range(2):
        p = tmp_path / f"o{k}.mp4"
        F.compose(d, params, _synthetic(4), 4, {}, p)
        r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                            "stream=nb_read_frames,width,height,r_frame_rate", "-of", "json", str(p)],
                           capture_output=True, text=True, check=True)
        st = json.loads(r.stdout)["streams"][0]
        assert (int(st["nb_read_frames"]), st["width"], st["height"], st["r_frame_rate"]) == (4, 1920, 1080, "24/1")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        outs.append(hashlib.sha256(raw).hexdigest())
    assert outs[0] == outs[1]


def test_grain_changes_every_frame_from_a_fixed_seed():
    params = G.load_params()
    a0, a1, b0 = F.grain(params, 0), F.grain(params, 1), F.grain(params, 0)
    assert np.array_equal(a0, b0) and not np.array_equal(a0, a1)
    assert abs(float(a0.std()) - params["grain"]["luma_sigma"]) < 0.002


def test_finish_check_refuses_a_missing_layer(tmp_path):
    errs = F.check(spec(11), G.load_params(), tmp_path / "none.mov", tmp_path / "none.json")
    assert any("diagram layer missing" in e for e in errs)


def test_one_parameter_file_for_all_shots():
    p = G.load_params()
    assert p["shadow"]["blur_px"] and p["bloom"]["blurs_px"] and p["grain"]["seed"] and p["vignette"]["strength"]
    assert set(p["grounds"]) == set(G.NAMES)
