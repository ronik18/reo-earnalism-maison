"""viewer-coverage: which rubric rows have left a record for a title. Coverage only, never a score."""
import json
import re
from pathlib import Path

import pytest

from eav import cli, record, viewer_coverage as vc

EAV = Path(vc.__file__).resolve().parent


def _root(tmp_path, events=(), artifacts=(), files=()):
    (tmp_path / "record.json").write_text(json.dumps({
        "schema": record.SCHEMA, "title_slug": "a-title", "source": {}, "ledger": [],
        "events": [{"at": at, "stage": s, "result": r, "detail": {}} for at, s, r in events],
        "artifacts": [{"kind": k} for k in artifacts]}), encoding="utf-8")
    for rel in files:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}", encoding="utf-8")
    return tmp_path


def _by_id(report):
    return {r["id"]: r for r in report["rows"]}


def test_every_probe_names_something_the_toolkit_writes():
    """A probe for a stage or artifact kind nothing writes would report 'no evidence' for ever."""
    source = "\n".join(p.read_text(encoding="utf-8") for p in sorted(EAV.glob("*.py")) if p.name != "viewer_coverage.py")
    for table in (vc.COMMAND_PROBES, vc.SITTING_PROBES):
        for name, probes in table.items():
            assert probes, name
            for probe in probes:
                assert probe[0] in ("event", "artifact", "file"), probe
                if probe[0] == "file":
                    assert not probe[1].startswith("/") and ".." not in probe[1], probe
                else:
                    assert f'"{probe[1]}"' in source, f"{name}: nothing in eav writes {probe[1]!r}"


def test_every_probed_command_is_a_real_subcommand_or_sitting_of_the_rubric():
    rubric = vc.load_rubric()
    clis = {c for row in rubric["criteria"] for c in row["enforced_by"].get("cli") or []}
    sittings = {row["enforced_by"].get("sitting") for row in rubric["criteria"] if row["enforced_by"]["type"] == "human"}
    assert set(vc.COMMAND_PROBES) <= clis, sorted(set(vc.COMMAND_PROBES) - clis)
    assert set(vc.SITTING_PROBES) <= sittings, sorted(set(vc.SITTING_PROBES) - sittings)


def test_an_empty_title_has_no_evidence_and_says_what_it_cannot_see(tmp_path):
    report = vc.coverage(_root(tmp_path))
    rows = _by_id(report)
    assert report["counts"]["evidence"] == 0 and sum(report["counts"].values()) == len(report["rows"]) == len(rows)
    assert rows["narrative.exact_text"]["status"] == "no_evidence"            # import-take is tracked: nothing ran
    assert rows["audience_fit.clearance"]["status"] == "not_tracked"          # no probe: never read as missing
    assert rows["audience_fit.clearance"]["untracked"] == ["owner_clearance"]
    assert rows["visual.appeal"]["status"] == "proposed"                      # the rubric says nothing enforces it
    assert all(r["status"] != "not_applicable" for r in report["rows"])       # no category asked for: every row
    assert "not that it passed" in report["notice"] and "viewer score" in report["notice"]


def test_events_artifacts_and_files_are_evidence_and_a_failed_check_is_still_only_coverage(tmp_path):
    root = _root(tmp_path, events=[("2026-12-01T00:00:00+00:00", "qc", "fail"), ("2026-12-03T00:00:00+00:00", "qc", "fail"),
                                   ("2026-12-02T00:00:00+00:00", "import", "takes_checked")],
                 artifacts=["touchup"], files=["review/check-job-a.json"])
    rows = _by_id(vc.coverage(root))
    qc = rows["audio.voice_margin"]
    assert qc["status"] == "evidence"                                          # two failed qc runs are a record, not a pass
    assert qc["found"][0] == {"by": "qc", "probe": "event qc", "count": 2, "last": "2026-12-03T00:00:00+00:00",
                              "results": {"fail": 2}}
    assert rows["narrative.exact_text"]["found"][0]["probe"] == "event import/takes_checked"
    assert rows["visual.heal_eligibility"]["found"] == [{"by": "touchup", "probe": "artifact touchup", "count": 1}]
    assert rows["visual.check_line"]["found"][0] == {"by": "check-candidates", "probe": "file review/check-*.json", "count": 1}
    assert rows["visual.shot_score"]["status"] == "no_evidence"
    text = "\n".join(vc.lines(vc.coverage(root)))
    assert "event qc x2 (fail 2), last 2026-12-03" in text and "no evidence (" in text and "not tracked (" in text
    assert not re.search(r"\bpass(ed)?\b", text.replace("not that it passed", ""))   # the report never claims a pass


def test_a_row_with_one_untracked_command_and_no_record_is_not_called_missing(tmp_path):
    rows = _by_id(vc.coverage(_root(tmp_path)))
    faces = rows["visual.faces"]                                               # qc is tracked, facegate is not
    assert faces["status"] == "not_tracked" and faces["untracked"] == ["facegate"]
    rows = _by_id(vc.coverage(_root(tmp_path, events=[("2026-12-01T00:00:00+00:00", "qc", "pass")])))
    assert rows["visual.faces"]["status"] == "evidence" and rows["visual.faces"]["untracked"] == ["facegate"]


def test_a_category_leaves_the_other_categories_rows_out(tmp_path):
    rubric = vc.load_rubric()
    report = vc.coverage(_root(tmp_path), "short_reel")
    for row, crit in zip(report["rows"], rubric["criteria"]):
        assert (row["status"] == "not_applicable") == ("short_reel" not in crit["categories"]), row["id"]
    assert report["counts"]["not_applicable"] > 0
    assert "not applicable (" not in "\n".join(vc.lines(report))               # counted in the first line, not listed
    with pytest.raises(ValueError, match="is not one of"):
        vc.coverage(tmp_path, "feature_film")
    with pytest.raises(ValueError, match="does not exist"):
        vc.coverage(tmp_path / "nowhere")


def test_the_command_prints_the_report_and_writes_nothing(tmp_path, capsys):
    root = _root(tmp_path, events=[("2026-12-01T00:00:00+00:00", "qc", "fail")])
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert cli.main(["viewer-coverage", "--root", str(root), "--category", "literary_film"]) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"viewer-coverage {root} (category literary_film)") and "Coverage only" in out
    assert cli.main(["viewer-coverage", "--root", str(root), "--json"]) == 0
    assert json.loads(capsys.readouterr().out.split("\nNext:")[0])["counts"]["evidence"] >= 1
    assert cli.main(["viewer-coverage", "--root", str(root), "--category", "nope"]) == 2
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before
