"""Registration of the maps in one plate carree frame (round 6): the day map, the water mask, the night-lights map and the cloud map
must put longitude -180..180 left to right and north at the top, and the render path must read them the same way. The checker is
check_registration.py; these tests (1) prove it catches a half-map shift and a vertical flip on a synthetic world, (2) tie the
shader's and the numpy pass's texture mapping to longitude and latitude, (3) run it on the real files when EARTH_DATA_DIR is set.
  EARTH_DATA_DIR=<data dir> python -m pytest -p no:cacheprovider --basetemp=<scratch dir> docs/media-studio/render/tests
"""
import math
import os
import sys

import pytest

np = pytest.importorskip("numpy")
HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
import atmosphere_pass as A  # noqa: E402
import check_registration as CR  # noqa: E402
import earth_spec as ES  # noqa: E402

CLASS_RGB = {"sea": (2, 5, 20), "forest": (24, 36, 11), "desert": (201, 170, 122), "ice": (245, 245, 245), "brown": (144, 120, 85)}


def synthetic_world(w=720, h=360):
    """A 2:1 world painted only where the checker looks, with what the checker expects there."""
    day = np.zeros((h, w, 3)); day[...] = CLASS_RGB["sea"]
    mask = np.full((h, w), 255.0)
    night = np.zeros((h, w, 3)); night[...] = (4, 7, 38)
    clouds = np.full((h, w), 0.3)
    def paint(arr, lon, lat, val, r=6):
        x, y = CR._px(arr, lon, lat)
        arr[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1] = val
    for name, lon, lat, cls in CR.DAY_POINTS:
        paint(day, lon, lat, CLASS_RGB[cls])
        paint(mask, lon, lat, 255.0 if cls == "sea" else 0.0)
    for name, lon, lat in CR.NIGHT_LIT:
        paint(night, lon, lat, (230, 215, 160))
    for name, lo0, lo1, la0, la1 in CR.CLOUD_DRY:
        for (a, b, c, d) in ((lo0, lo1, la0, la1),):
            x0, y0 = CR._px(clouds, a, d); x1, y1 = CR._px(clouds, b, c)
            clouds[y0:y1, x0:x1] = 0.01
    return {"day": day, "water_mask": mask, "night": night, "clouds": clouds}


def test_the_synthetic_world_is_registered():
    assert CR.run(synthetic_world()) == []


def test_a_half_map_shift_is_caught_in_every_map():
    w = synthetic_world()
    for k in w:
        bad = CR.run({**w, k: np.roll(w[k], w[k].shape[1] // 2, axis=1)})
        assert bad, f"a 180 degree longitude shift of the {k} map was not caught"


def test_a_vertical_flip_is_caught_in_every_map():
    w = synthetic_world()
    for k in w:
        bad = CR.run({**w, k: w[k][::-1]})
        assert bad, f"a vertical flip of the {k} map was not caught"


def test_a_mirror_in_longitude_is_caught_too():
    w = synthetic_world()
    for k in ("day", "night"):
        assert CR.run({**w, k: w[k][:, ::-1]}), k


def test_pixel_frame_corners():
    a = np.zeros((100, 200))
    assert CR._px(a, -180.0, 90.0) == (0, 0)                       # top left: west edge, north
    assert CR._px(a, 0.0, 0.0) == (100, 50)                        # the centre is longitude 0, latitude 0
    assert CR._px(a, 179.99, -89.99) == (199, 99)                  # bottom right: east edge, south


def test_tables_avoid_places_a_flip_or_a_shift_cannot_move():
    pts = [(lo, la) for _, lo, la, _ in CR.DAY_POINTS if _ != "sea"] + [(lo, la) for _, lo, la in CR.NIGHT_LIT]
    assert sum(1 for lo, la in pts if abs(la) > 10) >= 7             # most land and city points are off the equator
    assert not any(abs(lo) in (0.0, 180.0) and la == 0 for lo, la in pts)


def test_the_shader_and_the_pass_map_longitude_and_latitude_to_u_and_v():
    """earth_scene.py: u = atan2(y, x) / 2 pi + 0.5, v = asin(z) / pi + 0.5 of the object-space direction (local +X = longitude 0,
    +Y = 90 E, +Z = north), image rows run top to bottom. Longitude -180..180 must therefore be u 0..1 and latitude +90 the top."""
    for lon, lat in ((0.0, 0.0), (90.0, 0.0), (-90.0, 0.0), (22.0, 35.0), (-120.0, -40.0), (179.0, 60.0)):
        x, y, z = ES.geo_to_local(lon, lat)
        assert math.atan2(y, x) / (2 * math.pi) + 0.5 == pytest.approx((lon + 180.0) / 360.0)
        assert math.asin(z) / math.pi + 0.5 == pytest.approx((lat + 90.0) / 180.0)


def test_cloud_cover_reads_the_map_in_the_same_frame(tmp_path):
    """One lit texel at (lon 22 E, lat 35 N) in a synthetic cloud map: the pass sees it there and not at the mirrored, flipped or
    half-shifted places."""
    from PIL import Image
    h, w = 90, 180
    g = np.zeros((h, w), dtype=np.uint8)
    x, y = CR._px(g, 22.0, 35.0)
    g[y - 1:y + 2, x - 1:x + 2] = 255
    v = ES.load(os.path.join(RENDER, "shots", "ref-r01.json"), require_files=False)
    Image.fromarray(g).save(tmp_path / ES.DATA_FILES[v["maps"]["clouds"]], format="TIFF")
    cc = A.CloudCover(v, str(tmp_path))
    q = lambda lon, lat: np.array([ES.geo_to_local(lon, lat)])
    assert cc.alpha(q(22.0, 35.0))[0] > 0.9
    for lon, lat in ((22.0, -35.0), (-22.0, 35.0), (22.0 - 180.0, 35.0), (-158.0, -35.0)):
        assert cc.alpha(q(lon, lat))[0] == 0.0, (lon, lat)


# ---- the real files (set EARTH_DATA_DIR; the data stay out of the repository) ----
DATA = os.environ.get("EARTH_DATA_DIR", "")
needs_data = pytest.mark.skipif(not (DATA and os.path.isdir(DATA)), reason="EARTH_DATA_DIR not set: the NASA files are not in the repository")


@pytest.fixture(scope="module")
def real():
    return CR.load(DATA)


@needs_data
def test_real_maps_are_registered(real):
    assert CR.run(real) == []


@needs_data
def test_real_maps_fail_when_shifted_or_flipped(real):
    for k in real:
        assert CR.run({**real, k: np.roll(real[k], real[k].shape[1] // 2, axis=1)}), f"shift of {k} not caught"
        assert CR.run({**real, k: real[k][::-1]}), f"flip of {k} not caught"


@needs_data
def test_real_files_are_the_pinned_sizes_and_the_8k_copy_is_the_same_world():
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    sizes = {"day_5k": (5400, 2700), "day_8k": (8192, 4096), "clouds": (2048, 1024), "night": (3840, 1920)}
    for k, sz in sizes.items():
        assert Image.open(os.path.join(DATA, ES.DATA_FILES[k])).size == sz, k
    a = np.asarray(Image.open(os.path.join(DATA, ES.DATA_FILES["day_5k"])).convert("RGB").resize((256, 128), Image.BOX), dtype=float)
    b = np.asarray(Image.open(os.path.join(DATA, ES.DATA_FILES["day_8k"])).convert("RGB").resize((256, 128), Image.BOX), dtype=float)
    assert np.abs(a - b).mean() < 1.0                              # same picture: the working copy is a downscale of the same NASA map
