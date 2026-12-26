"""yield-report (eav/yieldreport.py): what a title's reviewed candidates cost and whether a second seed helps.

Counting, the concordance arithmetic, the 30-subject floor under any advice and the null denominators are tested on
small synthetic title roots; one test reads a real title root when the checkout has it and asserts only that nothing is
raised and nothing is written."""
import hashlib
import json
from pathlib import Path

import pytest

from eav import yieldreport
from tests.test_cli import run

REPO = Path(__file__).resolve().parents[4]
REAL = REPO / "production" / "audiovisual" / "bharat-crossroads" / "series-ch01"


def sha(job, key, c) -> str:
    return hashlib.sha256(f"{job}/{key}/{c}".encode()).hexdigest()


def title(root: Path, jobs: dict, reviews: dict, picks=(), frozen=(), ledger=None, slug="alpha") -> Path:
    """A title root. `jobs` {job id: (job kind, {key: candidates})}; `reviews` {(job, key, c): "high" | "medium" | "low" |
    "clean"}; `picks` [(job, key, c)] as pick events; `frozen` [(job, key, c)] in refs/refs.json; `ledger` rows."""
    arts, records, events = [], {}, []
    for job, (kind, keys) in jobs.items():
        folder = "sheets" if kind == "sheets" else "stills"
        for key, n in keys.items():
            for c in range(1, n + 1):
                arts.append({"kind": "sheets" if kind == "sheets" else kind, "path": f"{folder}/{job}/{key}--c{c}.png",
                             "sha256": sha(job, key, c), "bytes": 1, "meta": {"job_id": job, "job_kind": kind}})
        arts.append({"kind": "colab_job", "path": f"jobs/{job}/build-manifest.json", "sha256": sha(job, "", 0), "bytes": 1,
                     "meta": {"job_id": job, "job_kind": kind}})    # never a candidate
    for (job, key, c), what in reviews.items():
        records[sha(job, key, c)] = {
            "key": f"{key}--c{c}", "kind": "anchor", "verdict": "clean" if what == "clean" else "defect",
            "defects": [] if what == "clean" else [{"severity": what, "kind": "identity", "detail": "x", "source": "review"}],
            "reviewer": "test", "at": "2026-12-16T00:00:00Z"}
    for job, key, c in picks:
        events.append({"at": "2026-12-16T00:00:00Z", "stage": "pick", "result": "recorded",
                       "detail": {"job_id": job, "choices": {key: c}}})
    root.mkdir(parents=True)
    (root / "record.json").write_text(json.dumps(
        {"schema": "earnalism.audiovisual_record.v1", "title_slug": slug, "ledger": "ledger.json" if ledger is not None else None, "artifacts": arts,
         "events": events}), encoding="utf-8")
    (root / "review").mkdir()
    (root / "review" / "still-review.json").write_text(json.dumps({"schema": "x", "records": records}), encoding="utf-8")
    if frozen:
        (root / "refs").mkdir()
        (root / "refs" / "refs.json").write_text(json.dumps(
            {"anchors": {f"{k}-{c}": {"sha256": sha(j, k, c)} for j, k, c in frozen}, "plates": {}}), encoding="utf-8")
    if ledger is not None:
        (root / "ledger.json").write_text(json.dumps(ledger), encoding="utf-8")
    return root


def tree(root: Path) -> list:
    return sorted((str(p.relative_to(root)), p.stat().st_mtime_ns, p.stat().st_size) for p in root.rglob("*"))


JOBS = {"sheets-1": ("sheets", {"a": 3, "b": 3}), "edit-1": ("edit", {"s1": 2}), "stills-2": ("stills", {"t": 2})}
REVIEWS = {("sheets-1", "a", 1): "high", ("sheets-1", "a", 2): "high", ("sheets-1", "a", 3): "clean",
           ("sheets-1", "b", 1): "clean", ("sheets-1", "b", 2): "medium",            # b--c3 was never reviewed
           ("edit-1", "s1", 1): "high", ("edit-1", "s1", 2): "low"}
LEDGER = [
    {"job_id": "sheets-1", "title": "alpha", "state": "settled", "units": 1.5},
    {"job_id": "sheets-1", "title": "alpha", "state": "settled", "units": 0, "usd": 0.2},
    {"job_id": "sheets-1", "title": "alpha", "state": "reserved", "units": 9.0},     # a reservation is not spend
    {"job_id": "sheets-1", "title": "another", "state": "settled", "units": 50.0},   # another title's job of that id
    {"job_id": "edit-1", "title": "alpha", "state": "reserved", "units": 2.0},
    {"modal_spend": "2026-12", "rows": []},
]


def by(rows, name, value):
    return next(r for r in rows if r[name] == value)


def test_counts_per_reviewed_job_and_per_kind(tmp_path):
    root = title(tmp_path / "alpha", JOBS, REVIEWS, picks=[("edit-1", "s1", 2)], frozen=[("sheets-1", "a", 3)])
    got = yieldreport.title_yield(root, ledger_rows=LEDGER)
    assert got["schema"] == "eav.yield-report/1" and got["title"] == "alpha"
    assert [j["job"] for j in got["jobs"]] == ["edit-1", "sheets-1"]              # only jobs with a reviewed candidate
    assert got["jobs_not_reviewed"] == ["stills-2"]
    s = by(got["jobs"], "job", "sheets-1")
    assert {k: s[k] for k in ("kind", "made", "reviewed", "high", "no_high", "clean", "picked")} == {
        "kind": "sheets", "made": 6, "reviewed": 5, "high": 2, "no_high": 3, "clean": 2, "picked": 1}
    assert (s["units"], s["usd"], s["units_equivalent"]) == (1.5, 0.2, 3.5)       # settled rows of this title only
    assert s["units_per_clean"] == 1.75 and s["units_per_no_high"] == round(3.5 / 3, 3)
    e = by(got["jobs"], "job", "edit-1")
    assert {k: e[k] for k in ("kind", "made", "reviewed", "high", "no_high", "clean", "picked")} == {
        "kind": "edit", "made": 2, "reviewed": 2, "high": 1, "no_high": 1, "clean": 0, "picked": 1}
    assert e["units"] is None and e["units_equivalent"] is None                   # reserved only: nothing settled
    assert e["units_per_clean"] is None and e["units_per_no_high"] is None
    k = by(got["kinds"], "kind", "sheets")
    assert (k["jobs"], k["jobs_in_ledger"], k["made"], k["reviewed"], k["clean"]) == (1, 1, 6, 5, 2)
    assert k["units_equivalent"] == 3.5 and k["units_per_clean"] == 1.75
    assert [r["kind"] for r in got["kinds"]] == ["edit", "sheets"]
    assert any("reserved" in n for n in got["notes"])


def test_concordance_arithmetic(tmp_path):
    """Only subjects whose candidates were all reviewed and number 2 or more; the first is the lowest candidate number;
    the pairs are pooled."""
    jobs = {"sheets-1": ("sheets", {"a": 3, "b": 3, "c": 3, "d": 3, "e": 1})}
    reviews = {("sheets-1", "a", 1): "high", ("sheets-1", "a", 2): "high", ("sheets-1", "a", 3): "clean",
               ("sheets-1", "b", 1): "high", ("sheets-1", "b", 2): "high", ("sheets-1", "b", 3): "high",
               ("sheets-1", "c", 1): "low", ("sheets-1", "c", 2): "clean", ("sheets-1", "c", 3): "high",
               ("sheets-1", "d", 1): "clean", ("sheets-1", "d", 2): "clean",                     # d--c3 not reviewed
               ("sheets-1", "e", 1): "high"}                                                     # one candidate only
    got = yieldreport.title_yield(title(tmp_path / "alpha", jobs, reviews), ledger_rows=[])
    want = {"subjects": 3, "first_high": 2, "first_no_high": 1,
            "after_high": {"pairs": 4, "no_high": 1, "p": 0.25},
            "after_no_high": {"pairs": 2, "no_high": 1, "p": 0.5}}
    assert by(got["jobs"], "job", "sheets-1")["concordance"] == want
    assert by(got["kinds"], "kind", "sheets")["concordance"] == want


def test_null_denominators(tmp_path):
    jobs = {"sheets-1": ("sheets", {"a": 2}), "sheets-2": ("sheets", {"a": 2})}
    reviews = {("sheets-1", "a", 1): "high", ("sheets-1", "a", 2): "high",
               ("sheets-2", "a", 1): "clean", ("sheets-2", "a", 2): "clean"}
    ledger = [{"job_id": "sheets-1", "state": "settled", "units": 2.0}]
    got = yieldreport.title_yield(title(tmp_path / "alpha", jobs, reviews), ledger_rows=ledger)
    one = by(got["jobs"], "job", "sheets-1")
    assert one["units_equivalent"] == 2.0 and one["units_per_clean"] is None and one["units_per_no_high"] is None
    assert one["concordance"]["after_high"] == {"pairs": 1, "no_high": 0, "p": 0.0}
    assert one["concordance"]["after_no_high"] == {"pairs": 0, "no_high": 0, "p": None}
    two = by(got["jobs"], "job", "sheets-2")
    assert two["units"] is None and two["units_per_clean"] is None                # the ledger shows nothing for it
    k = by(got["kinds"], "kind", "sheets")
    # a kind's units are divided by the candidates of the jobs the ledger shows, never by the other jobs' candidates
    assert (k["jobs"], k["jobs_in_ledger"], k["clean"], k["units_equivalent"], k["units_per_clean"]) == (2, 1, 2, 2.0, None)
    assert any("1 of 2" in n for n in got["notes"])
    for line in yieldreport.lines(got):
        assert "None" not in line


def test_no_ledger_is_said_and_nothing_is_guessed(tmp_path):
    root = title(tmp_path / "alpha", JOBS, REVIEWS)                               # record.json pins no ledger
    got = yieldreport.title_yield(root)
    assert all(j["units"] is None and j["units_per_clean"] is None for j in got["jobs"])
    assert any("ledger" in n and "not" in n for n in got["notes"])
    pinned = title(tmp_path / "beta", JOBS, REVIEWS, ledger=LEDGER)               # the record's own ledger, read
    assert by(yieldreport.title_yield(pinned)["jobs"], "job", "sheets-1")["units_equivalent"] == 3.5


def many(n, later="high"):
    jobs = {"sheets-1": ("sheets", {f"k{i:02d}": 3 for i in range(n)})}
    reviews = {}
    for i in range(n):
        reviews[("sheets-1", f"k{i:02d}", 1)] = "high"
        reviews[("sheets-1", f"k{i:02d}", 2)] = later
        reviews[("sheets-1", f"k{i:02d}", 3)] = "high"
    return jobs, reviews


def test_advice_needs_30_subjects(tmp_path):
    got = yieldreport.title_yield(title(tmp_path / "a", *many(29)), ledger_rows=[])
    assert yieldreport.advice(got) == ["sheets: not enough reviewed subjects (29)"]
    got = yieldreport.title_yield(title(tmp_path / "b", *many(30)), ledger_rows=[])
    said = yieldreport.advice(got)
    assert len(said) == 1 and said[0].startswith(
        "more seeds of the same prompt rarely help for sheets: revise the brief instead of adding candidates")
    assert "0 of 60" in said[0] and "30 subjects" in said[0]
    got = yieldreport.title_yield(title(tmp_path / "c", *many(30, later="clean")), ledger_rows=[])
    said = yieldreport.advice(got)                                                # 30 of 60 = 0.5: no such advice
    assert len(said) == 1 and "rarely help" not in said[0] and "30 of 60" in said[0]


def test_advice_is_empty_for_an_empty_title_and_never_divides_by_zero(tmp_path):
    got = yieldreport.title_yield(title(tmp_path / "a", {}, {}), ledger_rows=[])
    assert got["jobs"] == [] and got["kinds"] == [] and yieldreport.advice(got) == []
    jobs = {"sheets-1": ("sheets", {f"k{i:02d}": 2 for i in range(30)})}          # 30 subjects, no first candidate high
    reviews = {("sheets-1", f"k{i:02d}", c): "clean" for i in range(30) for c in (1, 2)}
    said = yieldreport.advice(yieldreport.title_yield(title(tmp_path / "b", jobs, reviews), ledger_rows=[]))
    assert len(said) == 1 and "rarely help" not in said[0] and "no first candidate" in said[0]


def test_a_root_without_a_record_is_refused(tmp_path):
    with pytest.raises(ValueError, match="record.json"):
        yieldreport.title_yield(tmp_path)


def test_yield_report_command_reads_only(tmp_path):
    root = title(tmp_path / "alpha", JOBS, REVIEWS, picks=[("edit-1", "s1", 2)], frozen=[("sheets-1", "a", 3)],
                 ledger=LEDGER)
    before = tree(tmp_path)
    code, out = run("yield-report", "--root", root)
    assert code == 0, out
    assert "sheets-1" in out and "edit-1" in out and "per job kind" in out
    assert "sheets: not enough reviewed subjects (1)" in out and "1.75" in out
    code, out = run("yield-report", "--root", root, "--json")
    assert code == 0, out
    doc = json.loads(out.split("\nNext:")[0])        # cli.main adds its Next: line after every lane command
    assert doc["schema"] == "eav.yield-report/1" and doc["advice"] == yieldreport.advice(doc)
    assert by(doc["jobs"], "job", "sheets-1")["units_equivalent"] == 3.5
    other = tmp_path / "other-ledger.json"
    other.write_text(json.dumps([{"job_id": "sheets-1", "state": "settled", "units": 7.0}]), encoding="utf-8")
    before = tree(tmp_path)
    code, out = run("yield-report", "--root", root, "--ledger", other, "--json")  # a named ledger is read, not pinned
    assert code == 0 and by(json.loads(out.split("\nNext:")[0])["jobs"], "job", "sheets-1")["units_equivalent"] == 7.0
    code, out = run("yield-report", "--root", tmp_path / "absent")
    assert code == 2 and "Refused" in out
    assert tree(tmp_path) == before                                               # nothing written anywhere


@pytest.mark.skipif(not (REAL / "record.json").is_file(), reason="the real title root is not in this checkout")
def test_a_real_title_root_is_read_and_nothing_is_written():
    """Read-only on a real root: no number is asserted, only that nothing is raised and no file is made or changed."""
    ledger = REAL.parents[1] / "allowance-ledger.json"
    before = (tree(REAL), ledger.stat().st_mtime_ns if ledger.is_file() else None)
    got = yieldreport.title_yield(REAL)
    yieldreport.advice(got)
    assert yieldreport.lines(got)
    code, out = run("yield-report", "--root", REAL)
    assert code == 0, out
    assert (tree(REAL), ledger.stat().st_mtime_ns if ledger.is_file() else None) == before
