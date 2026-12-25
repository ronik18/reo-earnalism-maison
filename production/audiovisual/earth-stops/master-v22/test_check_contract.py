"""No render. Copies of the title's contracts in a temporary folder; the real ones are never written."""
import hashlib
import json
import shutil
from pathlib import Path

import check_contract as C
from eav import prove

E = Path(__file__).resolve().parent.parent


def title(tmp_path, draft_or_frozen=None, tamper=False):
    shutil.copytree(E / "prove", tmp_path / "prove")
    if draft_or_frozen:
        p = tmp_path / "prove/contract-v16.json"
        doc = json.loads(p.read_text())
        doc.pop("frozen", None)
        if draft_or_frozen == "frozen":
            old = json.loads((tmp_path / "prove/contract-v15.json").read_text())
            doc["frozen"] = {"at": "2026-12-25T00:00:00Z", "by": "test", "sha256": prove.contract_sha256(doc),
                             "relaxations": prove.validate_supersession(old, doc), "owner_quote": "test"}
        if tamper:
            doc["budget"]["iterations_max"] = 9
        p.write_text(json.dumps(doc))
    return tmp_path


def pin(root, version):
    path = f"prove/contract-v{version}.json"
    sha = hashlib.sha256((root / path).read_bytes()).hexdigest()
    f = root / "build-inputs.json"
    f.write_text(json.dumps({"files": {"contract": {"path": path, "sha256": sha}}}))
    return f


def test_an_intact_v15_pin_is_refused_for_the_sixth_revision(tmp_path):
    root = title(tmp_path)
    assert "allows 5" in C.problems(root, pin(root, 15))[0]


def test_a_v16_draft_is_refused(tmp_path):
    root = title(tmp_path, "draft")
    assert "not frozen" in C.problems(root, pin(root, 16))[0]


def test_a_changed_frozen_v16_is_refused(tmp_path):
    root = title(tmp_path, "frozen", tamper=True)
    assert "changed after it was frozen" in C.problems(root, pin(root, 16))[0]


def test_a_frozen_v16_pin_passes(tmp_path):
    root = title(tmp_path, "frozen")
    assert C.problems(root, pin(root, 16)) == []
