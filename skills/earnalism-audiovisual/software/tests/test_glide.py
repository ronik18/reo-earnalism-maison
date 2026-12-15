"""Layered depth glide: frame count, overscan, easing, flat mode, drain."""
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
import pytest

from eav import glide

W, H = 1920, 1080


@pytest.fixture(scope="module")
def still(tmp_path_factory):
    d = tmp_path_factory.mktemp("glide")
    xs = np.linspace(0, 255, 1344, dtype=np.float32)[None, :].repeat(768, 0)
    ys = np.linspace(255, 0, 768, dtype=np.float32)[:, None].repeat(1344, 1)
    img = np.stack([xs, ys, (xs + ys) / 2], -1).astype(np.uint8)
    cv2.circle(img, (672, 384), 150, (40, 60, 220), -1)
    img = cv2.GaussianBlur(img, (0, 0), 4)  # soft detail keeps the x264 loss small for the PSNR check
    cv2.imwrite(str(d / "still.png"), img)
    ramp = np.linspace(0, 1, 1344, dtype=np.float32)[None, :].repeat(768, 0)
    cv2.imwrite(str(d / "depth.png"), (ramp * 65535).astype(np.uint16))
    np.save(d / "depth.npy", ramp)
    return d


def frames(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def mad(a, b):
    return float(np.abs(a.astype(np.float32) - b.astype(np.float32)).mean())


def run(still, name, **kw):
    out = still / f"{name}.mp4"
    res = glide.render(still / "still.png", still / "depth.png", out, 1.0, **kw)
    return res, out


def test_frame_count_matches_seconds_at_24fps(still):
    res, out = run(still, "count")
    assert res["frames"] == 24
    probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                            "-show_entries", "stream=nb_read_frames,r_frame_rate", "-of", "json", str(out)],
                           check=True, capture_output=True, text=True).stdout
    s = json.loads(probe)["streams"][0]
    assert int(s["nb_read_frames"]) == 24 and s["r_frame_rate"] == "24/1"


def inside(ext):
    return all(x0 >= 0 and x1 <= W - 1 and y0 >= 0 and y1 <= H - 1 for x0, x1, y0, y1 in ext.values())


def test_pan_never_samples_outside_source():
    """Codec-independent: the warp maps stay inside the source, with a negative control."""
    assert glide.overscan(300, 0) >= 1.03 + 2 * 300 * 1.2 / 1920
    for px, py in ((300, 0), (-300, 200), (300, -200), (0, 250)):
        for e in (0.0, 0.5, 1.0):
            assert inside(glide.sample_extent(e, pan_x=px, pan_y=py)), (px, py, e)
    assert not inside(glide.sample_extent(1.0, pan_x=300, base=1.03))  # too little overscan reaches outside


def test_overscan_refuses_too_large_move():
    with pytest.raises(ValueError):
        glide.overscan(900, 0)
    with pytest.raises(ValueError):
        glide.overscan(0, 500)


def test_render_reports_the_overscan_it_uses(still):
    res, _ = run(still, "pan", pan_x=300)
    assert res["base_overscan"] == glide.overscan(300, 0)


def test_ease_out_ends_at_rest(still):
    _, out = run(still, "out", ease="out", pan_x=60)
    f = frames(out)
    assert mad(f[-1], f[-2]) < 0.25 * mad(f[10], f[11])


def test_ease_in_leaves_moving(still):
    _, out = run(still, "in", ease="in", pan_x=60)
    f = frames(out)
    assert mad(f[-1], f[-2]) > 0.5 * mad(f[10], f[11])


def test_flat_mode_has_no_parallax(still):
    _, out = run(still, "flat", flat=True, zoom=0.12)
    last = frames(out)[-1]
    img = glide.cover(cv2.imread(str(still / "still.png")), W, H)
    z = 1.03 * 1.12
    M = np.float32([[z, 0, W / 2 - z * W / 2], [0, z, H / 2 - z * H / 2]])
    ref = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    mse = float(((last.astype(np.float32) - ref.astype(np.float32)) ** 2).mean())
    assert 10 * np.log10(255 ** 2 / max(mse, 1e-9)) > 40


def test_drain_ends_greyer(still):
    _, out = run(still, "drain", drain=True)
    f = frames(out)

    def sat(x):
        return float(cv2.cvtColor(x, cv2.COLOR_BGR2HSV)[..., 1].mean())
    assert sat(f[-1]) < 0.5 * sat(f[0])


def test_sweep_and_npy_depth(still):
    out = still / "sweep.mp4"
    res = glide.render(still / "still.png", still / "depth.npy", out, 0.5, sweep="down-right")
    assert res["frames"] == 12
    assert glide.load_depth(still / "depth.npy").dtype == np.float32
    d = glide.load_depth(still / "depth.png")
    assert d.dtype == np.float32 and 0 <= d.min() and d.max() <= 1
    with pytest.raises(ValueError):
        glide.render(still / "still.png", still / "depth.png", out, 1.0, ease="bogus")


def test_cli_glide_runs_without_a_record(still):
    from eav import cli
    out = still / "cli.mp4"
    assert cli.main(["glide", str(still / "still.png"), "-", str(out), "--seconds", "0.25", "--flat"]) == 0
    assert frames(out).shape[0] == 6
    assert cli.main(["glide", str(still / "still.png"), str(still / "depth.png"), str(out),
                     "--seconds", "0.25", "--ease", "out", "--sweep", "down-left"]) == 0
    assert cli.main(["glide", str(still / "missing.png"), "-", str(out), "--seconds", "1"]) == 2


# --- portrait output and the 9:16 pan window (the $0 reel picture source) -------------------------
def probe_size(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                        "stream=width,height,nb_read_frames", "-of", "json", str(path)],
                       check=True, capture_output=True, text=True).stdout
    s = json.loads(r)["streams"][0]
    return int(s["width"]), int(s["height"]), int(s["nb_read_frames"])


def raw(path, w, h):
    data = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                          check=True, capture_output=True).stdout
    return np.frombuffer(data, np.uint8).reshape(-1, h, w, 3)


def test_default_size_is_the_film_frame():
    assert (glide.W, glide.H) == (1920, 1080)
    assert glide.overscan(300, 0) == glide.overscan(300, 0, size=(1920, 1080))


def test_overscan_and_extent_follow_a_portrait_size():
    size = (1080, 1920)
    assert glide.overscan(100, 0, size=size) == pytest.approx(1.03 / (1 - 2 * 100 * 1.2 / 1080))
    with pytest.raises(ValueError):
        glide.overscan(450, 0, size=size)   # fine on the 1920 frame, too much on the 1080 one
    for e in (0.0, 0.5, 1.0):
        ext = glide.sample_extent(e, pan_x=100, pan_y=-150, size=size)
        assert all(x0 >= 0 and x1 <= 1079 and y0 >= 0 and y1 <= 1919 for x0, x1, y0, y1 in ext.values())


def test_portrait_render_is_1080x1920(tmp_path):
    img = np.zeros((1280, 720, 3), np.uint8)
    img[:, :360] = (30, 90, 200)
    cv2.circle(img, (360, 500), 120, (220, 200, 40), -1)
    cv2.imwrite(str(tmp_path / "portrait.png"), cv2.GaussianBlur(img, (0, 0), 3))
    out = tmp_path / "portrait.mp4"
    res = glide.render(tmp_path / "portrait.png", None, out, 0.25, flat=True, zoom=0.04, size=(1080, 1920))
    assert res["frames"] == 6 and res["size"] == [1080, 1920]
    assert probe_size(out) == (1080, 1920, 6)


def test_pan_window_slides_a_9x16_window_across_a_landscape_still(still, tmp_path):
    out = tmp_path / "pan.mp4"
    res = glide.pan_window(still / "still.png", out, 0.5, x0=0.0, x1=1.0, size=(270, 480), ease="none")
    assert res["frames"] == 12 and res["window"] == [432, 768] and res["left_px"] == [0.0, 912.0]
    assert probe_size(out)[:2] == (270, 480)
    f = raw(out, 270, 480)
    src = cv2.imread(str(still / "still.png"))
    first = cv2.resize(src[:, :432], (270, 480), interpolation=cv2.INTER_AREA)
    last = cv2.resize(src[:, 912:], (270, 480), interpolation=cv2.INTER_AREA)
    assert mad(f[0], first) < 4 and mad(f[-1], last) < 4
    assert mad(f[0], last) > 20   # the window really travelled


def test_pan_window_refusals(still, tmp_path):
    portrait = tmp_path / "narrow.png"
    cv2.imwrite(str(portrait), np.zeros((800, 300, 3), np.uint8))
    with pytest.raises(ValueError, match="narrower"):
        glide.pan_window(portrait, tmp_path / "x.mp4", 0.5, x0=0, x1=1)
    for x0, x1 in ((-0.1, 0.5), (0.2, 1.5)):
        with pytest.raises(ValueError, match="between 0 and 1"):
            glide.pan_window(still / "still.png", tmp_path / "x.mp4", 0.5, x0=x0, x1=x1)
    with pytest.raises(ValueError, match="ease"):
        glide.pan_window(still / "still.png", tmp_path / "x.mp4", 0.5, x0=0, x1=1, ease="bogus")
    assert not (tmp_path / "x.mp4").exists()
