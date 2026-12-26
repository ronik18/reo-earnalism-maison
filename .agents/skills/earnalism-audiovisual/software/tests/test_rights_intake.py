"""Rights first: an input no row clears, or made from one that is not cleared, is refused."""
import hashlib
import json

import pytest

from eav import filmcheck, rightsintake


def _file(tmp_path, name, data):
    p = tmp_path / name
    p.write_bytes(data)
    return p, hashlib.sha256(data).hexdigest()


def _row(ident, digest=None, use="yes", **more):
    return {"id": ident, "sha256": digest, "commercial_use": use, "licence": "terms", "licence_evidence": {"url": "u"},
            "dependencies": [], **more}


def test_a_cleared_file_and_its_cleared_sources_pass(tmp_path):
    f, sha = _file(tmp_path, "map.png", b"m")
    rows = [_row("src", "a" * 64), _row("map", sha, dependencies=["src"], inputs=[{"sha256": "a" * 64}])]
    assert rightsintake.problems(rows, [f]) == []


def test_a_file_with_no_row_is_refused(tmp_path):
    f, _ = _file(tmp_path, "new.png", b"n")
    assert "no rights row" in rightsintake.problems([_row("other", "a" * 64)], [f])[0]


@pytest.mark.parametrize("use", ["unverified", "no", None, "Yes "])
def test_anything_but_a_recorded_yes_is_refused(tmp_path, use):
    f, sha = _file(tmp_path, "map.png", b"m")
    assert rightsintake.problems([_row("map", sha, use)], [f])


def test_a_yes_without_licence_evidence_is_refused(tmp_path):
    f, sha = _file(tmp_path, "map.png", b"m")
    assert rightsintake.problems([_row("map", sha, licence_evidence=None)], [f])


def test_a_file_made_from_an_uncleared_source_is_refused(tmp_path):
    f, sha = _file(tmp_path, "derived.png", b"d")
    bad = _row("mirror-map", "b" * 64, "unverified")
    for derived in (_row("d", sha, dependencies=["mirror-map"]), _row("d", sha, inputs=[{"sha256": "b" * 64}]),
                    _row("d", sha, dependencies=[{"id": "mirror-map"}])):
        assert any("mirror-map" in p for p in rightsintake.problems([bad, derived], [f]))


def test_an_unrecorded_source_and_two_rows_for_one_file_are_refused(tmp_path):
    f, sha = _file(tmp_path, "d.png", b"d")
    assert rightsintake.problems([_row("d", sha, dependencies=["ghost"])], [f])
    assert rightsintake.problems([_row("d", sha, inputs=[{"file_name": "ghost.jpg", "sha256": "c" * 64}])], [f])
    assert rightsintake.problems([_row("d", sha), _row("d2", sha, "unverified")], [f])
    assert rightsintake.problems([_row("d", sha, dependencies=["d"])], [f]) == []  # a cycle ends


def test_require_and_the_stage_check(tmp_path):
    f, sha = _file(tmp_path, "map.png", b"m")
    rights = tmp_path / "assets.json"
    rights.write_text(json.dumps({"assets": [_row("map", sha, "unverified")]}))
    with pytest.raises(SystemExit):
        rightsintake.require(rights, [f])
    with pytest.raises(SystemExit):
        rightsintake.require(rights, [])
    for stage in ("picture", "assembly"):
        code, lines = filmcheck.run(stage, rights=[str(rights)], input=[str(f)])
        assert code == 1 and any(x.startswith("FAIL") and "inputs_rights_cleared" in x for x in lines)
    rights.write_text(json.dumps({"assets": [_row("map", sha)]}))
    rightsintake.require(rights, [f])


@pytest.mark.parametrize("claim", [{"licence": "UNVERIFIED"}, {"licence_evidence": "none"}, {"licence_evidence": {"note": "x"}},
                                   {"source_url": "https://upload.wikimedia.org/a.jpg"},
                                   {"licence_evidence": {"url": "https://commons.wikimedia.org/wiki/File:a"}},
                                   {"dependencies": None}])
def test_a_bare_claim_is_not_clearance(tmp_path, claim):
    f, sha = _file(tmp_path, "map.png", b"m")
    assert rightsintake.problems([_row("map", sha, **claim)], [f])


def test_a_transformation_of_an_uncleared_file_is_refused_and_a_recorded_copy_is_found(tmp_path):
    f, sha = _file(tmp_path, "out.wav", b"o")
    bad = _row("raw", "b" * 64, "unverified")
    row = _row("mix", "c" * 64, transformations=[{"input_sha256": "b" * 64, "output_sha256": sha}])
    assert any("raw" in p for p in rightsintake.problems([bad, row], [f]))
    copy = _row("plate", "d" * 64, working_copy={"sha256": sha})
    assert rightsintake.problems([copy], [f]) == []


def test_a_stage_that_names_no_input_fails(tmp_path):
    rights = tmp_path / "assets.json"
    rights.write_text(json.dumps({"assets": [_row("x", "a" * 64, "unverified")]}))
    for stage in ("picture", "assembly"):
        assert filmcheck.run(stage)[0] == 1
        assert filmcheck.run(stage, rights=[str(rights)])[0] == 1
    assert filmcheck.run("clip")[0] == 2
