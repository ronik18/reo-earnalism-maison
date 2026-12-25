"""`eav film-check`: each registered check fails on the fault its lesson names and passes on the cured fixture."""
import hashlib
import json
import subprocess

import pytest

from eav import cli, filmcheck, lessons_registry


def _clip(path, frames):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=s=32x32:r=24", "-frames:v", str(frames),
                    "-c:v", "mpeg4", str(path)], check=True)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path, doc):
    path.write_text(json.dumps(doc), encoding="utf-8")
    return str(path)


def _manifest(tmp_path, sha, **kw):
    clip = {"file": "shot-06-finished.mp4", "sha256": sha, "frames": 6, "slot_frames": 4, **kw}
    return _json(tmp_path / "m.json", {"assets": [{"id": "A", "head": 1, "tail": 1, "j_in": 10, "j_out": 13,
                                                   "clip": clip}]})


def _only(name, **inputs):
    return getattr(filmcheck, name)({k: inputs.get(k) for k in filmcheck.INPUTS})


def test_every_film_check_is_registered_with_a_stage():
    assert lessons_registry.problems() == []
    names = {f.__name__ for s in filmcheck.STAGES for _, f in filmcheck.registered(s)}
    assert names == {"handoff_match", "accept_hash", "set_complete", "plan_name", "paint_box", "edit_current",
                     "watermark_clear", "quiet_gaps", "record_files", "screen_text", "rights_rows", "baseline_intact",
                     "inputs_rights_cleared"}


def test_handoff_match(tmp_path):
    sha = _clip(tmp_path / "shot-06-finished.mp4", 6)
    assert _only("handoff_match", manifest=[_manifest(tmp_path, sha)])[0] == []
    bad = _only("handoff_match", manifest=[_manifest(tmp_path, "0" * 64, frames=7)])[0]
    assert any("sha256" in p for p in bad) and any("slot 4 + head 1" in p for p in bad) and any("decodes to 6" in p for p in bad)
    assert "slot 3 is not frames" in _only("handoff_match", manifest=[_manifest(tmp_path, sha, slot_frames=3)])[0][0]
    (tmp_path / "shot-06-finished.mp4").unlink()
    assert "unverified" in _only("handoff_match", manifest=[_manifest(tmp_path, sha)])[0][0]


def test_accept_hash(tmp_path):
    m = _manifest(tmp_path, "ab" * 32)
    review = tmp_path / "r.md"
    review.write_text("Accepted: `abababababab`", encoding="utf-8")        # a prefix does not bind the bytes
    assert len(_only("accept_hash", manifest=[m], review=[str(review)])[0]) == 1
    review.write_text(f"Accepted: `{'ab' * 32}`", encoding="utf-8")
    assert _only("accept_hash", manifest=[m], review=[str(review)])[0] == []


def test_set_complete(tmp_path):
    a, b, old = "a" * 64, "b" * 64, "c" * 64
    s = _json(tmp_path / "s.json", {"sets": [{"name": "k", "members": [a, b], "withdrawn": [old]}]})
    part = _json(tmp_path / "p.json", {"laid": [a, old]})
    assert len(_only("set_complete", set=[s], laid=[part])[0]) == 2
    for laid in ([a, b], []):
        assert _only("set_complete", set=[s], laid=[_json(tmp_path / "l.json", {"laid": laid})])[0] == []


def test_plan_name(tmp_path):
    plan = tmp_path / "plan.py"
    plan.write_text('SHOT_FILE = re.compile(r"^shot-(\\d{1,2})(?:-finished)?\\.(mov|mp4)$")\n', encoding="utf-8")
    ok = _manifest(tmp_path, "0" * 64)
    assert _only("plan_name", manifest=[ok], plan=str(plan))[0] == []
    r2 = _manifest(tmp_path, "0" * 64, file="shot-06-r2.mp4")
    assert "shot-06-r2.mp4" in _only("plan_name", manifest=[r2], plan=str(plan))[0][0]


def test_edit_current(tmp_path):
    old, new = "a" * 64, "b" * 64
    base = _json(tmp_path / "base.json", {"rows": [{"shot": 6, "file": "o.mp4", "sha256": old, "accepted_by": "r"}]})
    fix = _json(tmp_path / "fix.json", {"rows": [{"shot": 6, "file": "n.mp4", "sha256": new, "accepted_by": "r",
                                                  "replaces": {"sha256": old}}]})

    def edl(sha):
        return _json(tmp_path / "edl.json", {"shots": [{"shot": 6, "source": {"sha256": sha}}]})

    assert "the newest accepted clip is bbbbbbbbbbbb" in _only("edit_current", manifest=[base, fix], edl=edl(old))[0][0]
    assert _only("edit_current", manifest=[base, fix], edl=edl(new))[0] == []
    other = _json(tmp_path / "other.json", {"rows": [{"shot": 6, "file": "x.mp4", "sha256": "c" * 64, "accepted_by": "r"}]})
    assert "not one newest" in _only("edit_current", manifest=[base, fix, other], edl=edl(new))[0][0]


def test_paint_box(tmp_path):
    from PIL import Image
    pic = Image.new("RGB", (20, 20))
    pic.save(tmp_path / "a.png")
    pic.putpixel((5, 5), (255, 0, 0))
    pic.save(tmp_path / "b.png")
    kw = {"source": str(tmp_path / "a.png"), "painted": str(tmp_path / "b.png")}
    assert _only("paint_box", box=["4,4,8,8"], **kw)[0] == []
    assert "1 pixel(s) changed outside" in _only("paint_box", box=["10,10,12,12"], **kw)[0][0]


def test_the_command_exits_by_what_ran(tmp_path, capsys):
    assert cli.main(["film-check", "--stage", "master"]) == 2                  # nothing ran is not a pass
    assert "NOT RUN" in capsys.readouterr().out
    m, review = _manifest(tmp_path, "ab" * 32), tmp_path / "r.md"
    review.write_text("ab" * 32, encoding="utf-8")
    sha = _clip(tmp_path / "shot-06-finished.mp4", 6)
    m = _manifest(tmp_path, sha)
    review.write_text(sha, encoding="utf-8")
    assert cli.main(["film-check", "--stage", "master", "--manifest", m, "--review", str(review)]) == 0
    review.write_text("no hash", encoding="utf-8")
    assert cli.main(["film-check", "--stage", "master", "--manifest", m, "--review", str(review)]) == 1
    assert "LR-032" in capsys.readouterr().out


def _film(path, frames):
    """A clip from PIL stills, lossless, at their size."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "x".join(map(str, frames[0].size)),
                          "-r", "24", "-i", "-", "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv420p", str(path)],
                         stdin=subprocess.PIPE)
    for im in frames:
        p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    return str(path)


def _frame(text=None, at=(0, 0), fill=(235, 235, 235), ground=(4, 6, 12)):
    """A still with a soft cloud under the mark's place (not lettering), and `text` at `at`."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    im = Image.new("RGB", (1920, 1080), ground)
    d = ImageDraw.Draw(im)
    d.ellipse((1350, -90, 1950, 195), fill=tuple(min(255, c + 90) for c in ground))
    im = im.filter(ImageFilter.GaussianBlur(21))
    if text:
        ImageDraw.Draw(im).text(at, text, fill=fill, font=ImageFont.load_default(size=42))
    return im


def test_watermark_clear(tmp_path):
    clean, under, away = _frame(), _frame("35,786 km", (1702, 80)), _frame("35,786 km", (90, 750))
    dark_on_light = _frame("Case 2", (1750, 80), fill=(20, 20, 20), ground=(225, 220, 210))
    film = _film(tmp_path / "a.mp4", [clean] * 30 + [under] * 10 + [away] * 30)
    bad, what = _only("watermark_clear", picture=[film])
    assert "frames 30-39" in bad[0] and "--off-frames 18-51" in bad[1] and "70 frame(s)" in what
    assert _only("watermark_clear", picture=[film], mark_off=["30-39"])[0] == []
    assert _only("watermark_clear", picture=[_film(tmp_path / "b.mp4", [clean, away] * 3)])[0] == []
    assert _only("watermark_clear", picture=[_film(tmp_path / "c.mp4", [dark_on_light] * 3)])[0]
    assert _only("watermark_clear") is None


def test_quiet_gaps(tmp_path):
    def sound(name, gap):
        out = tmp_path / name
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=4", "-af",
                        f"volume=0:enable='between(t,1,{1 + gap})'", str(out)], check=True)
        return str(out)
    assert _only("quiet_gaps", master=[sound("ok.wav", 0.5)])[0] == []
    assert "from 1.0" in _only("quiet_gaps", master=[sound("gap.wav", 2)])[0][0]


def test_record_files(tmp_path):
    (tmp_path / "t.jpg").write_bytes(b"thumb")
    (tmp_path / "m.mp4").write_bytes(b"master")
    sha, master = (hashlib.sha256(x).hexdigest() for x in (b"thumb", b"master"))
    doc = {"master_sha256": master, "images": [{"file": "t.jpg", "sha256": sha}]}
    ok = _json(tmp_path / "r.json", doc)
    assert _only("record_files", record=[ok], master=[str(tmp_path / "m.mp4")])[0] == []
    doc = {"master_sha256": "0" * 64, "images": [{"file": "t.jpg", "sha256": "1" * 64}, {"file": "gone", "sha256": sha}]}
    bad = _only("record_files", record=[_json(tmp_path / "r.json", doc)], master=[str(tmp_path / "m.mp4")])[0]
    assert len(bad) == 3 and "not the recorded" in bad[0] and "unverified" in bad[1] and "master_sha256" in bad[2]


def test_screen_text(tmp_path):
    ok = tmp_path / "ok.txt"
    ok.write_text("-178 \u00b0C\n5\u00b0 N\n1,674 km/h\n20 Seconds\nabout a third of a per cent\n", encoding="utf-8")
    assert _only("screen_text", strings=[str(ok)])[0] == []
    bad = _json(tmp_path / "s.json", {"plan_row": "400 N", "cues": [{"text": "-178 C"}, {"text": "5 per cent"}],
                                      "case_tag": "above 5 N", "lines": ["0.3 percent"]})
    got = _only("screen_text", strings=[bad])[0]
    assert len(got) == 3 and "-178 C" in got[0] and "5 N" in got[1] and "both spellings" in got[2]


def test_rights_rows(tmp_path):
    (tmp_path / "rights").mkdir()
    (tmp_path / "f.bin").write_bytes(b"x")
    real, kept = hashlib.sha256(b"x").hexdigest(), "c" * 64
    rows = [{"id": "a", "date": "2026-12-24", "sha256": kept, "notes": f"from {kept} and {real}"},
            {"id": "b", "read": "read 17 December 2026", "notes": "none"}]
    ledger = tmp_path / "rights" / "assets.json"
    assert _only("rights_rows", rights=[_json(ledger, {"assets": rows})])[0] == []
    rows.append({"id": "c", "notes": "sha256 " + "d" * 64})
    bad = _only("rights_rows", rights=[_json(ledger, {"assets": rows})])[0]
    assert len(bad) == 2 and "c: no date" in bad[0] and "dddddddddddd" in bad[1]


def test_baseline_intact(tmp_path):
    (tmp_path / "prove").mkdir()
    (tmp_path / "film.mp4").write_bytes(b"v1")
    sha = hashlib.sha256(b"v1").hexdigest()
    v = _json(tmp_path / "prove" / "versions.json", {"versions": [
        {"version": "v1", "film_path": "film.mp4", "film_sha256": sha, "manifest": [{"path": "film.mp4", "sha256": sha}]}]})
    assert _only("baseline_intact", versions=[v])[0] == []
    (tmp_path / "film.mp4").write_bytes(b"v2")
    assert len(_only("baseline_intact", versions=[v])[0]) == 2
