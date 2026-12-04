"""sourcerights: the owner's rights evidence, verified against the policy whitelist. Nothing here writes a rights file
outside tmp_path copies, and nothing infers a basis."""
import hashlib
import io
import json
import shutil
import tokenize
from pathlib import Path

import pytest

from eav import sourcerights
from eav.record import sha256_file
from tests._makeharness import no_network  # noqa: F401  (fixture)

FIX = Path(__file__).resolve().parent / "fixtures" / "sources"
INPUT = hashlib.sha256(b"the selfish giant input\n").hexdigest()
WHITELIST = ["IN", "US", "GB", "SG", "PH", "TH"]


@pytest.fixture
def src(tmp_path):
    d = tmp_path / "sources"
    shutil.copytree(FIX, d)
    return d


def _edit(path, fn):
    data = json.loads(path.read_text())
    fn(data)
    path.write_text(json.dumps(data))
    return path


def _check(src, name="rights-pd.json", **kw):
    return sourcerights.check(src / name, INPUT, policy_path=src / "policy.json", **kw)


def _said(res, word):
    return any(word in r for r in res["reasons"])


def test_pd_evidence_passes_and_binds_shas(src):
    res = _check(src)
    assert res["ok"] and res["reasons"] == []
    c = res["clearance"]
    assert c["schema"] == sourcerights.CLEARANCE_SCHEMA
    assert c["basis"] == "public_domain"
    assert c["evidence_sha256"] == sha256_file(src / "rights-pd.json")
    assert c["evidence_path"] == str(src / "rights-pd.json")
    assert c["input_sha256"] == INPUT
    assert c["regions"] == WHITELIST
    assert c["ignored_regions"] == []
    assert c["policy_sha256"] == sha256_file(src / "policy.json")
    assert c["by"] and c["at"]


@pytest.mark.parametrize("mode", ["drop", "null", "empty", "unknown"])
def test_missing_basis_is_refused_not_defaulted(src, mode):
    def f(d):
        if mode == "drop":
            del d["basis"]
        else:
            d["basis"] = {"null": None, "empty": "", "unknown": "fair_use"}[mode]
    _edit(src / "rights-pd.json", f)
    res = _check(src)
    assert not res["ok"] and res["clearance"] is None and _said(res, "basis")


def test_basis_required_mismatch_refused(src):
    res = _check(src, basis_required="owned_original")
    assert not res["ok"] and _said(res, "owned_original")
    assert _check(src, basis_required="public_domain")["ok"]


def test_unreadable_and_wrong_schema_refused(src):
    res = sourcerights.check(src / "absent.json", INPUT, policy_path=src / "policy.json")
    assert not res["ok"] and res["clearance"] is None
    (src / "bad.json").write_text("{not json")
    assert not sourcerights.check(src / "bad.json", INPUT, policy_path=src / "policy.json")["ok"]
    _edit(src / "rights-pd.json", lambda d: d.update(schema="eav.source-rights/2"))
    res = _check(src)
    assert not res["ok"] and _said(res, "schema")


@pytest.mark.parametrize("edit", [
    lambda d: d.update(status="DRAFT_PENDING_OWNER_APPROVAL"),
    lambda d: d["regions"]["IN"].update(note="DRAFT"),
    lambda d: d.update(by=""),
    lambda d: d.update(quote=""),
    lambda d: d.update(at=""),
    lambda d: d.update(owner_approval=""),
])
def test_draft_markers_refused(src, edit):
    _edit(src / "rights-pd.json", edit)
    res = _check(src)
    assert not res["ok"] and res["clearance"] is None


def test_input_sha_must_match(src):
    off = INPUT[:-1] + ("0" if INPUT[-1] != "0" else "1")
    res = sourcerights.check(src / "rights-pd.json", off, policy_path=src / "policy.json")
    assert not res["ok"] and _said(res, INPUT) and _said(res, off)


def test_every_whitelist_region_required(src):
    _edit(src / "rights-pd.json", lambda d: d["regions"].pop("TH"))
    res = _check(src)
    assert not res["ok"] and _said(res, "TH") and res["clearance"] is None


def test_extra_regions_ignored_not_clearance(src):
    def f(d):
        d["regions"]["BR"] = {"status": "public_domain"}
        d["regions"]["MY"] = {"status": "public_domain"}
        d["regions"].pop("PH")
    p = _edit(src / "rights-pd.json", f)
    res = _check(src)
    assert not res["ok"] and _said(res, "PH")
    d = json.loads(p.read_text())
    d["regions"]["PH"] = {"status": "public_domain"}
    p.write_text(json.dumps(d))
    res = _check(src)
    assert res["ok"]
    assert res["clearance"]["ignored_regions"] == ["BR", "MY"]
    assert res["clearance"]["regions"] == WHITELIST


def test_region_status_matches_basis(src):
    _edit(src / "rights-pd.json", lambda d: d["regions"]["IN"].update(status="licensed"))
    res = _check(src)
    assert not res["ok"] and _said(res, "IN")


def test_empty_evidence_list_and_bad_evidence_sha_refused(src):
    p = src / "rights-pd.json"
    orig = p.read_text()
    _edit(p, lambda d: d.update(evidence=[]))
    assert _said(_check(src), "evidence")
    p.write_text(orig)
    (src / "evidence-pd.txt").write_text("changed")
    res = _check(src)
    assert not res["ok"] and _said(res, "evidence-pd.txt")


def test_owner_licence_needs_licence_file_sha(src):
    assert _check(src, "rights-licence.json")["ok"]
    (src / "licence.txt").write_text("edited licence")
    res = _check(src, "rights-licence.json")
    assert not res["ok"] and _said(res, "licence")
    _edit(src / "rights-licence.json", lambda d: d.pop("licence"))
    assert not _check(src, "rights-licence.json")["ok"]


def test_policy_missing_fails_closed(tmp_path):
    with pytest.raises(ValueError):
        sourcerights.active_regions(tmp_path / "nope.json")
    for bad in ('{"whitelist": []}', '{"whitelist": ["IND"]}', '{"x": 1}', "[]", "not json"):
        (tmp_path / "p.json").write_text(bad)
        with pytest.raises(ValueError):
            sourcerights.active_regions(tmp_path / "p.json")
    with pytest.raises(ValueError):
        sourcerights.check(FIX / "rights-pd.json", INPUT, policy_path=tmp_path / "nope.json")


def test_verify_clearance_clean(src):
    c = _check(src)["clearance"]
    assert sourcerights.verify_clearance(c, policy_path=src / "policy.json") == []


def test_policy_change_reopens(src):
    c = _check(src)["clearance"]
    pol = src / "policy.json"
    pol.write_text(json.dumps({"whitelist": WHITELIST + ["ID"]}))
    reasons = sourcerights.verify_clearance(c, policy_path=pol)
    assert any("policy_sha256" in r for r in reasons) and any("ID" in r for r in reasons)


def test_evidence_file_edit_reopens(src):
    c = _check(src)["clearance"]
    p = src / "rights-pd.json"
    p.write_bytes(p.read_bytes() + b" ")
    reasons = sourcerights.verify_clearance(c, policy_path=src / "policy.json")
    assert any("evidence_sha256" in r for r in reasons)


def test_verify_clearance_rejects_forged_block(src):
    c = _check(src)["clearance"]
    assert sourcerights.verify_clearance({}, policy_path=src / "policy.json")
    assert sourcerights.verify_clearance(dict(c, evidence_path=str(src / "gone.json")), policy_path=src / "policy.json")
    assert sourcerights.verify_clearance(dict(c, basis="owned_original"), policy_path=src / "policy.json")
    assert sourcerights.verify_clearance(dict(c, input_sha256="0" * 64), policy_path=src / "policy.json")


def _snapshot(*dirs):
    return {str(p): p.read_bytes() for d in dirs for p in sorted(Path(d).rglob("*")) if p.is_file()}


def test_reads_only_and_no_network(src, no_network):
    def f(d):
        d["evidence"][0]["ref"] = "https://example.org/never-opened"
    _edit(src / "rights-pd.json", f)
    before = _snapshot(src)
    res = _check(src)
    assert res["ok"]
    assert sourcerights.verify_clearance(res["clearance"], policy_path=src / "policy.json") == []
    assert _snapshot(src) == before


def test_real_policy_whitelist_is_read_not_typed():
    pol = json.loads(sourcerights.POLICY.read_text())
    regions, sha = sourcerights.active_regions()
    assert regions == pol["whitelist"] and sha == sha256_file(sourcerights.POLICY)
    codes = set(pol["whitelist"])
    src_text = Path(sourcerights.__file__).read_text()
    for tok in tokenize.generate_tokens(io.StringIO(src_text).readline):
        if tok.type == tokenize.STRING:
            assert tok.string.strip("'\"") not in codes, tok
    assert sourcerights.TEMPLATE_FIELDS and "basis" in sourcerights.TEMPLATE_FIELDS


def test_evidence_path_is_stored_resolved(src, tmp_path):
    link_dir = tmp_path / "linkdir"
    link_dir.symlink_to(src)
    res = sourcerights.check(link_dir / "rights-pd.json", INPUT, policy_path=src / "policy.json")
    assert res["ok"], res["reasons"]
    c = res["clearance"]
    assert c["evidence_path"] == str((src / "rights-pd.json").resolve())
    assert "linkdir" not in c["evidence_path"]
    assert c["evidence_sha256"] == sha256_file(src / "rights-pd.json")


def test_evidence_symlink_escape_refused(src, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    shutil.copy(src / "rights-pd.json", outside / "rights-pd.json")
    folder = tmp_path / "evidence-folder"
    folder.mkdir()
    for f in src.iterdir():
        if f.is_file():
            shutil.copy(f, folder / f.name)
    (folder / "rights-pd.json").unlink()
    (folder / "rights-pd.json").symlink_to(outside / "rights-pd.json")
    res = sourcerights.check(folder / "rights-pd.json", INPUT, policy_path=src / "policy.json")
    assert not res["ok"] and res["clearance"] is None
    assert _said(res, "symlink") and _said(res, "rights-pd.json")
