"""The end sequence (references/bookends.md): offline, synthetic sources, a tiny frame."""
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests._media import ff, sine_wav

_spec = importlib.util.spec_from_file_location("end_sequence", Path(__file__).parents[1] / "scripts/end_sequence.py")
es = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(es)


def _browser():
    return shutil.which("node") and subprocess.run(["node", "-e", "require('playwright')"],
                                                   capture_output=True).returncode == 0


def test_plan_follows_the_rule():
    wide = es.plan("16:9", 24, True)
    assert [(s["step"], s["seconds"]) for s in wide] == [("hold", 2), ("glimpse", 6), ("logo", 3), ("cta", 8)]
    assert sum(s["seconds"] for s in wide[1:]) == 17     # inside YouTube's last 20 s
    assert [s["seconds"] for s in es.plan("9:16", 24, False)] == [2, 3, 3]


def test_size_must_match_the_format():
    assert es.parse_size("1920x1080", "16:9") == (1920, 1080)
    with pytest.raises(ValueError):
        es.parse_size("1920x1080", "9:16")


@pytest.mark.skipif(not _browser(), reason="node with playwright is needed to shape the text")
@pytest.mark.parametrize("fmt,size,clip", [("16:9", "640x360", True), ("9:16", "360x640", False)])
def test_build(tmp_path, fmt, size, clip):
    ff("-f", "lavfi", "-i", "testsrc=s=320x180:r=12:d=1", "-pix_fmt", "yuv420p", str(tmp_path / "g.mp4"))
    sine_wav(tmp_path / "score.wav", 20, amp=0.1)
    out = tmp_path / "end.mp4"
    es.main(["--language", "bn", "--format", fmt, "--size", size, "--fps", "12", "--next-title", "ঠাকুর্দ্দা",
             "--glimpse", str(tmp_path / "g.mp4") if clip else "none", "--score", str(tmp_path / "score.wav"),
             "--hold", str(tmp_path / "g.mp4"), "--out", str(out)])
    rec = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    frames = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                             "stream=nb_read_frames", "-of", "csv=p=0", str(out)], capture_output=True, text=True)
    assert int(frames.stdout) == rec["output"]["frames"] == sum(s["frames"] for s in es.plan(fmt, 12, True))
    assert rec["output"]["sha256"] == es.sha256(out)
    roles = {s["role"] for s in rec["sources"]}
    assert {"logo_video", "score", "hold_frame_of", "contract"} <= roles
    assert ("glimpse" in roles) == clip
    assert rec["next"]["card"] == ("glimpse" if clip else "more_stories_soon")
    assert all(len(s["sha256"]) == 64 for s in rec["sources"])
    assert rec["website_shown"] is False
    assert "logo" not in rec["logo_watermark"]["lay_on"] and rec["logo_watermark"]["drawn"] is False
