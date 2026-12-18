"""Colour handling of the encode (18 December 2026): BT.709 matrix, limited range, tagged. Uses the encoder's own flag list."""
import json
import pathlib
import subprocess

import numpy as np

import finish as F

HERE = pathlib.Path(__file__).resolve().parents[1]


def _encode(tmp_path, rgb):
    out = tmp_path / "card.mp4"
    fr = np.zeros((1080, 1920, 3), np.uint8)
    fr[:] = rgb
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "24", "-i", "-",
                    "-frames:v", "3", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", *F.ENC_TAGS, "-pix_fmt", "yuv420p",
                    str(out)], input=fr.tobytes() * 3, check=True)
    return out


def test_a_freshly_encoded_clip_carries_the_four_bt709_tags(tmp_path):
    out = _encode(tmp_path, (0x5B, 0xB8, 0xF0))
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=color_space,color_primaries,color_transfer,color_range,pix_fmt", "-of", "json", str(out)],
                       capture_output=True, text=True, check=True)
    s = json.loads(p.stdout)["streams"][0]
    assert (s["color_space"], s["color_primaries"], s["color_transfer"], s["color_range"]) == ("bt709", "bt709", "bt709", "tv")
    assert s["pix_fmt"] == "yuv420p"


def test_flat_sky_blue_decodes_to_the_bt709_limited_range_code_values(tmp_path):
    out = _encode(tmp_path, (0x5B, 0xB8, 0xF0))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8)
    Y, U, V = float(a[1920 * 540 + 960]), float(a[1920 * 1080 + 480 * 270 + 480]), float(a[1920 * 1080 + 960 * 540 + 480 * 270 + 480])
    r, g, b = 0x5B, 0xB8, 0xF0
    yl = 0.2126 * r + 0.7152 * g + 0.0722 * b
    want = (16 + 219 * yl / 255, 128 + 224 * (b - yl) / 255 / 1.8556, 128 + 224 * (r - yl) / 255 / 1.5748)
    assert max(abs(Y - want[0]), abs(U - want[1]), abs(V - want[2])) <= 1.0, ((Y, U, V), want)


def test_every_encoder_in_the_lane_uses_the_conversion():
    for name, needle in (("pictures.py", "F.ENC_TAGS"), ("finish.py", "*ENC_TAGS"), ("grounds.py", "out_color_matrix=bt709")):
        assert needle in (HERE / name).read_text(), name
