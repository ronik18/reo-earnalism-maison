"""The NASA inputs (round 6): the fetch script pins what was fetched and fails on any mismatch, the registry holds no estimated
cloud map or Commons-derived day map, every shot uses only registered maps, and assets.md carries the record each texture needs.
No network is used: the fetcher is run against synthetic bytes.
"""
import hashlib
import glob
import io
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.dirname(HERE)
sys.path.insert(0, RENDER)
import earth_spec as ES  # noqa: E402
import fetch_earth_map as F  # noqa: E402

ASSETS = open(os.path.join(RENDER, "assets.md"), encoding="utf-8").read()


def test_registry_has_no_estimated_cloud_map_and_no_commons_day_map():
    names = " ".join(ES.DATA_FILES.values())
    assert "clouds_map" not in names and "land_shallow_topo" not in names and "clouds_r5" not in ES.DATA_FILES and "day_4k" not in ES.DATA_FILES
    assert ES.DATA_FILES["clouds"] == "cloud_combined_2048.tif" and ES.DATA_FILES["day_21k"].startswith("world.200401.3x21600x10800")
    for old in ("clouds_r5", "day_4k"):
        raw = {"name": "x", "camera": {"position": [0, -5, 0], "target": [0, 0, 0]}, "sun": {"direction": [0, -1, 0]},
               "frames": {"start": 1, "end": 1}, "render": {"width": 128, "height": 72}, "maps": {"clouds" if "cloud" in old else "day": old}}
        with pytest.raises(ES.SpecError):
            ES.validate(raw, require_files=False)


def test_every_shot_names_only_registered_maps_and_no_cloud_estimate():
    for path in sorted(glob.glob(os.path.join(RENDER, "shots", "*.json"))):
        v = ES.load(path, require_files=False)
        # round 9: only ref-r04-close names the 8192 composite derived on the second host (registry 'clouds_8k', not NASA's layer)
        assert v["maps"]["clouds"] == ("clouds_8k" if path.endswith("ref-r04-close.json") else "clouds") and v["maps"]["day"] in ES.DAY_MAPS, path
        assert v["clouds"]["detail_strength"] == 0.0 or not v["layers"]["clouds"], path      # no invented cloud detail


def test_fetch_pins_are_nasa_hosts_https_and_match_assets_md():
    assert len(F.FILES) == 4          # round 7: the June 2004 day map joined the three round-6 files (PL-6, decision 1)
    for name, url, size, px, sha in F.FILES:
        assert url.startswith("https://assets.science.nasa.gov/"), url
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and size > 1000 and px[0] == 2 * px[1]
        assert sha in ASSETS and url in ASSETS and f"{size:,}" in ASSETS, name         # the ledger records each pin
    assert "wikimedia" not in open(os.path.join(RENDER, "fetch_earth_map.py"), encoding="utf-8").read().split('"""')[2].lower()


def test_pixel_size_readers():
    from PIL import Image
    for fmt, name in (("JPEG", "a.jpg"), ("TIFF", "a.tif")):
        buf = io.BytesIO()
        Image.new("RGB", (40, 20), (1, 2, 3)).save(buf, format=fmt)
        assert F.pixel_size(name, buf.getvalue()) == (40, 20)
    assert F.pixel_size("a.jpg", b"not an image") is None


def _png_like(fmt, size=(40, 20)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", size, (9, 9, 9)).save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
def one_file(monkeypatch):
    data = _png_like("JPEG")
    pin = ("t.jpg", "https://assets.science.nasa.gov/x/t.jpg", len(data), (40, 20), hashlib.sha256(data).hexdigest())
    monkeypatch.setattr(F, "FILES", [pin])
    return data, pin


def test_check_reports_every_kind_of_mismatch(one_file):
    data, (name, _, size, px, sha) = one_file
    assert F.check(name, data, size, px, sha) == ""
    assert "sha256" in F.check(name, data + b"x", size, px, sha)
    assert "sha256" in F.check(name, data, size + 1, px, sha)
    assert "pixel size" in F.check(name, data, size, (80, 40), sha)


def test_fetch_exits_zero_on_a_match_and_nonzero_on_a_mismatch(one_file, tmp_path, monkeypatch, capsys):
    data, pin = one_file
    monkeypatch.setattr(sys, "argv", ["fetch_earth_map.py", str(tmp_path)])
    monkeypatch.setattr(F, "fetch", lambda url: data)
    assert F.main() == 0 and (tmp_path / "t.jpg").read_bytes() == data
    (tmp_path / "t.jpg").unlink()
    monkeypatch.setattr(F, "fetch", lambda url: data + b"tampered")
    assert F.main() == 1 and not (tmp_path / "t.jpg").exists()          # a mismatching file is not kept
    assert "MISMATCH" in capsys.readouterr().err
    def boom(url):
        raise OSError("connection reset")
    monkeypatch.setattr(F, "fetch", boom)
    assert F.main() == 1 and "FAIL" in capsys.readouterr().err


def test_a_stale_file_on_disk_is_fetched_again(one_file, tmp_path, monkeypatch):
    data, pin = one_file
    (tmp_path / "t.jpg").write_bytes(b"stale")
    monkeypatch.setattr(sys, "argv", ["fetch_earth_map.py", str(tmp_path)])
    calls = []
    monkeypatch.setattr(F, "fetch", lambda url: calls.append(url) or data)
    assert F.main() == 0 and calls and (tmp_path / "t.jpg").read_bytes() == data


def test_assets_md_records_each_nasa_texture_fully():
    for must in ("clearance: recorded, decided in the rights ledger (P0-12)", "United States copyright position only",
                 "rendered by Earnalism from NASA data", "No NASA logo", "no endorsement",
                 "generally are not subject to copyright in the United States",
                 "NASA should be acknowledged as the source of the material.",
                 "HTTP 200", "fetched 2026-12-17", "cloud_combined_8192.tif"):
        assert must in ASSETS, must
    for name, url, size, px, sha in F.FILES:
        sec = ASSETS[ASSETS.index(name):]
        assert f"{px[0]} x {px[1]}" in ASSETS, name
    assert "Page that lists it" in ASSETS or "page that lists it" in ASSETS


def test_no_render_is_described_as_nasa_imagery():
    for line in ASSETS.splitlines():
        low = line.lower()
        if "render" in low and "nasa imagery" in low:
            assert "not" in low or "never" in low, line
