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


def test_a_film_never_previews_another_line(tmp_path):
    es.check_line("earth", "What If the Ocean Turned Fresh Overnight?")
    es.check_line("story", "ঠাকুর্দ্দা")
    for line, title in (("earth", "ঠাকুর্দ্দা"), ("story", "What If the Ocean Turned Fresh Overnight?")):
        with pytest.raises(ValueError):
            es.check_line(line, title)
    with pytest.raises(SystemExit, match="another line"):
        es.main(["--language", "en", "--line", "earth", "--next-title", "The Selfish Giant", "--glimpse", "x.mp4",
                 "--glimpse-of", "next", "--out", str(tmp_path / "end.mp4")])
    assert not (tmp_path / "end.mp4").exists()


@pytest.mark.skipif(not _browser(), reason="node with playwright is needed to shape the text")
@pytest.mark.parametrize("fmt,size,of", [("16:9", "640x360", "this"), ("9:16", "360x640", "next")])
def test_build(tmp_path, fmt, size, of):
    ff("-f", "lavfi", "-i", "testsrc=s=320x180:r=12:d=1", "-pix_fmt", "yuv420p", str(tmp_path / "g.mp4"))
    sine_wav(tmp_path / "score.wav", 20, amp=0.1)
    out = tmp_path / "end.mp4"
    line, title = (("earth", "What If the Ocean Turned Fresh Overnight?") if of == "this" else ("story", "ঠাকুর্দ্দা"))
    crop = ["--glimpse-crop", "160:180:80:0"] if of == "this" else []
    if of == "next":
        ff("-i", str(tmp_path / "g.mp4"), "-frames:v", "1", str(tmp_path / "s.png"))
    es.main(["--language", "bn", "--format", fmt, "--size", size, "--fps", "12", "--line", line, "--next-title", title,
             "--glimpse", str(tmp_path / ("s.png" if of == "next" else "g.mp4")), "--glimpse-of", of, *crop, "--score", str(tmp_path / "score.wav"),
             "--hold", str(tmp_path / "g.mp4"), "--out", str(out)])
    rec = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    frames = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
                             "stream=nb_read_frames", "-of", "csv=p=0", str(out)], capture_output=True, text=True)
    assert int(frames.stdout) == rec["output"]["frames"] == sum(s["frames"] for s in es.plan(fmt, 12, True))
    assert rec["output"]["sha256"] == es.sha256(out)
    roles = {s["role"] for s in rec["sources"]}
    assert {"logo_video", "glimpse", "score", "hold_frame_of", "contract", "next_videos"} <= roles
    assert rec["next"]["card"] == "coming_next"
    assert all(len(s["sha256"]) == 64 for s in rec["sources"])
    assert rec["website_shown"] is False
    assert "logo" not in rec["logo_watermark"]["lay_on"] and rec["logo_watermark"]["drawn"] is False


@pytest.mark.skipif(not _browser(), reason="node with playwright is needed to shape the text")
def test_no_mark_over_a_hold_with_text(tmp_path):
    pytest.importorskip("cv2")
    from PIL import Image, ImageDraw, ImageFont
    from eav import filmcheck
    card = Image.new("RGB", (1920, 1080), (8, 10, 20))
    font = ImageFont.load_default(size=44)
    for row in range(6):
        ImageDraw.Draw(card).text((200, 60 + 60 * row), "Credits: maps and photographs, NASA Earth Observatory " * 2,
                                  font=font, fill="white")
    card.save(tmp_path / "card.png")
    ff("-loop", "1", "-i", str(tmp_path / "card.png"), "-t", "1", "-r", "12", "-pix_fmt", "yuv420p",
       str(tmp_path / "hold.mp4"))
    Image.new("RGB", (1920, 1080), (10, 40, 90)).save(tmp_path / "next.png")
    sine_wav(tmp_path / "score.wav", 20, amp=0.1)
    out = tmp_path / "end.mp4"
    es.main(["--language", "en", "--size", "1920x1080", "--fps", "12", "--line", "earth", "--next-title",
             "What If the Ocean Turned Fresh Overnight?", "--glimpse", str(tmp_path / "next.png"), "--glimpse-of",
             "next", "--score", str(tmp_path / "score.wav"), "--hold", str(tmp_path / "hold.mp4"), "--out", str(out)])
    off = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))["logo_watermark"]["off_frames"]
    assert "0-23" in off
    args = {"picture": [str(out)], "mark_off": off}
    assert filmcheck.watermark_clear(args)[0] == []
