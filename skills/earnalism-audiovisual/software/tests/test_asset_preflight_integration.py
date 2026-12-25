"""Check the real parser, new-record default and refusal before dispatch."""
import json
import os
from pathlib import Path
from unittest.mock import Mock

import pytest
from eav import cli


@pytest.mark.parametrize("flags", [{}, {"commercial": True, "private_test": True}])
def test_unpinned_film_stops_before_render(tmp_path, flags, monkeypatch, capsys):
    for key in list(os.environ):
        if key.startswith("EAV_RIGHTS_"):
            monkeypatch.delenv(key)
    src = tmp_path / "garden.json"
    root = tmp_path / "garden"
    src.write_text(json.dumps({
        "language": "en", "edition_id": "e-1", "revision_id": "r-1",
        "content_sha256": "c" * 64, "rights": {"reader": ["preview", "read"]},
        "public_domain_evidence": True, "state": "live", "assets": [], "timing_maps": [],
        "units": [{"unit_id": "u-1", "title": "One", "paragraphs": [
            {"anchor_id": "a", "kind": "paragraph", "text": "The sun has set."}]}], **flags
    }), encoding="utf-8")
    assert cli.main(["init", str(src), "--root", str(root)]) == 0
    assert json.loads((root / "record.json").read_text())["rights_preflight"] is True
    capsys.readouterr()
    render = Mock(side_effect=AssertionError("unguarded film"))
    monkeypatch.setitem(cli.COMMANDS, "film", render)
    assert cli.main(["film", "--root", str(root), "--film", "1", "--logo", "mark.png",
                     "--end-card", "end.png"]) == 2
    render.assert_not_called()
    assert "policy pin" in capsys.readouterr().out


def test_installed_controller_checks_match():
    software = Path(__file__).resolve().parents[1]
    root = software.parents[2]
    if root.name == ".agents":
        root = root.parent
    mirror = root / ".agents/skills/earnalism-audiovisual/software"
    video = root / "skills/earnalism-video/software"
    canonical = root / "skills/earnalism-audiovisual/software"
    if mirror.is_dir() and canonical.is_dir():
        for file in ("../SKILL.md", "eav/ASSET_PREFLIGHT.md", "eav/asset_preflight.py",
                     "eav/cli.py", "eav/colab_jobs.py", "eav/refsheets.py"):
            assert (mirror / file).read_bytes() == (canonical / file).read_bytes(), file
    if video.is_dir():
        for file in ("asset_preflight.py", "ASSET_PREFLIGHT.md"):
            assert (video / file).read_bytes() == (software / "eav" / file).read_bytes(), file
