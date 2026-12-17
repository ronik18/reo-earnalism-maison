"""Round 8e (README "Earth scene, round 8e"): PL-13's opt-in sea-ice composite on the January base (review S5, S6), PL-10's water
lift off (S7), and the round 8e records. Specs only, plus the derived file's presence when EARTH_DATA_DIR is set."""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
import earth_spec as ES  # noqa: E402

SHOTS = os.path.join(RENDER, "shots")
DATA = os.environ.get("EARTH_DATA_DIR", "")
needs_data = pytest.mark.skipif(not (DATA and os.path.isdir(DATA)), reason="EARTH_DATA_DIR not set: the NASA files are not in the repository")
CREDIT = ("Sea ice: NASA Blue Marble (2002) land, ocean and sea-ice composite, laid over NASA Blue Marble Next Generation (January 2004). "
          "The ice shows that 2002 composite, not the measured January sea-ice extent. Imagery NASA Goddard Space Flight Center; "
          "no NASA endorsement implied.")


def shot(name):
    return ES.validate(json.load(open(os.path.join(SHOTS, name + ".json"), encoding="utf-8")), require_files=False)


def test_january_ice_map_is_registered_beside_the_june_one():
    assert ES.DATA_FILES["day_8k_ice"] == "day_8192_ice.png" and "day_8k_ice" in ES.DAY_MAPS
    assert ES.DATA_FILES["day_8k"] == "day_8192.png" and ES.DATA_FILES["day_8k_june_ice"] == "day_8192_june_ice.png"   # unchanged


def test_only_pl13_and_pl6_use_an_ice_map():
    for f in sorted(os.listdir(SHOTS)):
        if not f.endswith(".json"):
            continue
        day = shot(f[:-5])["maps"]["day"]
        if f == "pl-13.json":
            assert day == "day_8k_ice", f
        elif f == "pl-06.json":
            assert day == "day_8k_june_ice", f
        else:
            assert "ice" not in day, f


def test_pl13_carries_the_dither_and_the_exact_credit():
    v = shot("pl-13")
    assert v["atmosphere_pass"]["dither_8bit"]
    assert CREDIT in v["notes"] and "not January's measured extent" in v["notes"]
    text = open(os.path.join(RENDER, "assets.md"), encoding="utf-8").read()
    assert " ".join(CREDIT.split()) in " ".join(text.replace("\n", " ").split())


def test_pl10_water_lift_is_off_and_the_rest_of_its_grade_kept():
    sf = shot("pl-10")["surface"]
    r01 = shot("ref-r01")["surface"]
    assert sf["water_value"] == 1.0 and sf["water_saturation"] == 1.0
    assert {k: x for k, x in sf.items() if not k.startswith("water_")} == {k: x for k, x in r01.items() if not k.startswith("water_")}


@needs_data
def test_january_ice_map_is_in_the_data_folder():
    p = os.path.join(DATA, ES.DATA_FILES["day_8k_ice"])
    assert os.path.isfile(p)
    from PIL import Image
    assert Image.open(p).size == (8192, 4096)
