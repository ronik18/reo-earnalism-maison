"""sheetlint: the sheet brief rules (references/sheet-brief-rules.json), the lint of a sheets spec, the advisory side
file of a sheets build, the backtest against reviewed jobs and the predictions for jobs not yet run.

Why (16 Dec 2026): 7 of 366 reference sheet candidates were clean, and when a subject's first candidate had a high
defect no other seed of the same prompt was clean (0 of 156): the defect is asked for by the brief. Every test here
works in a temporary folder; nothing under production/ is read or written."""
import copy
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from eav import cli, defects, sheetlint
from tests.test_cli import SOURCE, run

REFERENCES = Path(__file__).resolve().parents[2] / "references"
BACKTEST = REFERENCES / "calibration" / "sheet-lint-backtest-20261216.json"
PREDICTIONS = REFERENCES / "calibration" / "sheet-lint-predictions-20261216.json"
IDS = ("back-view-on-sheet", "weapon-on-anchor", "light-source-word", "meta-word", "being-word-on-plate",
       "facial-hair-on-anchor")
RATES = {"sheets": {"s_per_step": 1.0, "units_per_hour": 10.0, "decode_s": 30, "export_s": 20, "steps": 50},
         "film_clips": {"units_per_hour_a100": 9.0}}


def item(key, prompt, **kw):
    return {"key": key, "prompt": prompt, "seed": 1, "candidates": 3, "width": 1328, "height": 1328, **kw}


def spec_of(*items, **kw):
    return {"target": "refs", "min_vram_gib": 70, "items": list(items), **kw}


def rule(**kw):
    return {"id": "r1", "scope": ["anchor"], "fields": ["prompt"], "pattern": "rifles?", "predicts": "prop_object",
            "level": "advice", "why": "seen on 3 subjects of 2 titles, 15 Dec 2026", "instead": "leave the weapon out",
            "evidence": {"incidents": 3, "titles": 2}, **kw}


def rules_doc(*rules):
    return {"schema": sheetlint.SCHEMA, "version": 1, "about": "test rules", "rules": list(rules) or [rule()],
            "changes": [{"version": 1, "date": "2026-12-16", "what": "first rules"}]}


def fired(found):
    return sorted({(f["key"], f["rule"], f["field"]) for f in found})


def tree(root) -> dict:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


# ---- the rule file ----------------------------------------------------------------------------------------------------

def test_the_shipped_rules_load_and_validate():
    doc = sheetlint.load_rules()
    assert doc["schema"] == "eav.sheet-brief-rules/1" and doc["version"] >= 1
    assert sheetlint.validate_rules(doc, defects.kinds()) == []
    assert tuple(r["id"] for r in doc["rules"]) == IDS
    assert doc["changes"][-1]["version"] == doc["version"]
    for r in doc["rules"]:
        assert r["predicts"] in defects.kinds(), r["id"]
        assert any(ch.isdigit() for ch in r["why"]), f"{r['id']}: the evidence carries its counts"
        assert set(r["evidence"]) == {"incidents", "titles"}


@pytest.mark.parametrize("change, said", [
    ({"predicts": "candles"}, "not a kind"),
    ({"pattern": "(rifle"}, "regular expression"),
    ({"detail": "(beard"}, "regular expression"),
    ({"scope": ["still"]}, "scope"),
    ({"scope": []}, "scope"),
    ({"fields": ["negative"]}, "fields"),
    ({"level": "block"}, "level"),
    ({"why": " "}, "why"),
    ({"instead": ""}, "instead"),
    ({"evidence": {"incidents": 3}}, "evidence"),
    ({"evidence": {"incidents": 1, "titles": 2}}, "evidence"),
    ({"evidence": {"incidents": True, "titles": 1}}, "evidence"),
    ({"note": "extra"}, "unknown field"),
])
def test_a_malformed_rule_is_a_problem_and_the_file_is_refused(tmp_path, change, said):
    doc = rules_doc(rule(**change))
    problems = sheetlint.validate_rules(doc, defects.kinds())
    assert len(problems) == 1 and said in problems[0] and "r1" in problems[0], problems
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="r1"):
        sheetlint.load_rules(p)


def test_the_file_itself_is_checked():
    kinds = defects.kinds()
    assert sheetlint.validate_rules(rules_doc(), kinds) == []
    assert sheetlint.validate_rules({**rules_doc(), "schema": "eav.other/1"}, kinds)
    assert sheetlint.validate_rules({**rules_doc(), "version": True}, kinds)
    assert sheetlint.validate_rules({**rules_doc(), "version": 2}, kinds)          # no line of `changes` for version 2
    assert sheetlint.validate_rules(rules_doc(rule(), rule()), kinds)              # an id twice
    assert sheetlint.validate_rules({**rules_doc(), "rules": "none"}, kinds)


def test_hard_needs_two_incidents_in_two_titles():
    kinds = defects.kinds()

    def problems(level, incidents, titles):
        return sheetlint.validate_rules(rules_doc(rule(level=level, evidence={"incidents": incidents, "titles": titles})),
                                        kinds)
    assert problems("hard", 2, 2) == [] and problems("hard", 40, 3) == []
    for incidents, titles in ((16, 1), (1, 1), (0, 0)):   # one title's experience never blocks
        got = problems("hard", incidents, titles)
        assert len(got) == 1 and "hard" in got[0] and "advice" in got[0], got
        assert problems("advice", incidents, titles) == []


def test_no_shipped_rule_is_hard_on_one_titles_evidence():
    for r in sheetlint.load_rules()["rules"]:
        if r["level"] == "hard":
            assert r["evidence"]["incidents"] >= 2 and r["evidence"]["titles"] >= 2, r["id"]


# ---- the lint ---------------------------------------------------------------------------------------------------------

def test_a_finding_carries_exactly_its_fields():
    spec = spec_of(item("anchor-guard-default", "a guard with a Rifle slung on his shoulder"))
    found = sheetlint.lint_spec(spec, rules_doc())
    assert found == [{"rule": "r1", "level": "advice", "key": "anchor-guard-default", "scope": "anchor",
                      "field": "prompt", "match": "rifle", "predicts": "prop_object", "instead": "leave the weapon out"}]
    assert sheetlint.lint_spec(spec, rules_doc()["rules"]) == found          # the rules list alone is taken too


def test_a_pattern_is_word_bounded_scoped_and_reads_only_its_fields():
    doc = rules_doc()
    assert sheetlint.lint_spec(spec_of(item("anchor-cook-default", "a cook with a trifle and riflemen far off")), doc) == []
    assert sheetlint.lint_spec(spec_of(item("plate-armoury-day", "a rack of rifles on the wall")), doc) == []
    quiet = item("anchor-cook-default", "a cook in an apron", negative="rifle, gun, sword")
    assert sheetlint.lint_spec(spec_of(quiet), doc) == []                    # the negative prompt is never read
    two = sheetlint.lint_spec(spec_of(item("anchor-guard-default", "two rifles, one rifle each, a RIFLE on the wall")), doc)
    assert [f["match"] for f in two] == ["rifles, rifle"]                    # each matched wording once, in order


def test_the_in_form_and_the_built_form_give_the_same_findings():
    entries = {"anchors": [{"name": "guard", "state": "default", "prompt": "a guard with a rifle", "seed": 1}],
               "plates": [{"location": "yard", "tod": "day", "prompt": "a yard", "seed": 2}]}
    built = spec_of(item("anchor-guard-default", "a guard with a rifle"), item("plate-yard-day", "a yard"))
    assert sheetlint.lint_spec(entries, rules_doc()) == sheetlint.lint_spec(built, rules_doc())
    assert fired(sheetlint.lint_spec(entries, rules_doc())) == [("anchor-guard-default", "r1", "prompt")]


def test_lint_changes_nothing_and_refuses_what_is_not_a_spec():
    spec = spec_of(item("anchor-guard-default", "a guard with a rifle"))
    before = copy.deepcopy(spec)
    sheetlint.lint_spec(spec, rules_doc())
    assert spec == before
    for bad in (None, [], {"items": "x"}, {"items": [{"prompt": "no key"}]}, {"anchors": [{"name": "guard"}]}):
        with pytest.raises(ValueError):
            sheetlint.lint_spec(bad, rules_doc())


def test_the_style_line_is_read_where_the_builder_puts_it():
    light = rule(id="light", scope=["anchor", "plate"], fields=["prompt", "style"], pattern="candle-?warm|lamp-?lit")
    doc = rules_doc(light)
    items = (item("anchor-cook-default", "a cook"), item("plate-kitchen-day", "a kitchen"))
    # a style line of the whole spec is the confirmed pack's prefix: the builder puts it on plates only
    got = sheetlint.lint_spec(spec_of(*items, style="Period rooms, candle-warm amber light."), doc)
    assert fired(got) == [("plate-kitchen-day", "light", "style")] and got[0]["match"] == "candle-warm"
    # by scope, and an item's own line wins
    by_scope = sheetlint.lint_spec(spec_of(*items, style={"anchor": "lamplit", "plate": "clear daylight"}), doc)
    assert fired(by_scope) == [("anchor-cook-default", "light", "style")]
    own = sheetlint.lint_spec(spec_of(items[0], {**items[1], "style": "clear daylight"}, style="candle-warm light"), doc)
    assert own == []
    both = sheetlint.lint_spec(spec_of(item("plate-kitchen-day", "a lamplit kitchen"), style="candle-warm light"), doc)
    assert fired(both) == [("plate-kitchen-day", "light", "prompt"), ("plate-kitchen-day", "light", "style")]


@pytest.mark.parametrize("rule_id, key, risky, safe", [
    ("back-view-on-sheet", "anchor-fighter-y1947", "a hill fighter seen only from behind, his face never shown",
     "a hill fighter standing, front and three-quarter views"),
    ("weapon-on-anchor", "anchor-soldier-default", "an infantry soldier, a bolt-action rifle slung on his shoulder",
     "an infantry soldier in a greatcoat, a trifle tired"),
    ("weapon-on-anchor", "anchor-constables-default", "two constables with short bamboo staffs",
     "two constables, the office staff behind the counter"),
    ("light-source-word", "plate-room-night", "a small lamplit room, a bed and a shelf",
     "a small room, a brass lamp on the shelf, warm light from the left"),
    ("meta-word", "anchor-trader-wool", "a character reference sheet of a wool trader",
     "a wool trader, a folded bed sheet under his arm"),
    ("meta-word", "anchor-trader-wool", "a wool trader, labelled turnaround", "a wool trader standing alone"),
    ("being-word-on-plate", "plate-lane-day", "a narrow brick lane, empty of people",
     "a narrow brick lane, the doors shut, bare paving"),
    ("being-word-on-plate", "plate-garden-day", "the giant's walled garden where the children play",
     "a walled garden, twelve peach trees in blossom"),
    ("facial-hair-on-anchor", "anchor-father-default", "a tall man of sixty with a clean-shaven face",
     "a tall man of sixty in a white dhoti"),
])
def test_each_shipped_rule_fires_on_its_wording_and_not_on_the_safe_one(rule_id, key, risky, safe):
    doc = sheetlint.load_rules()
    assert rule_id in {f["rule"] for f in sheetlint.lint_spec(spec_of(item(key, risky)), doc)}
    assert rule_id not in {f["rule"] for f in sheetlint.lint_spec(spec_of(item(key, safe)), doc)}


def test_shipped_rules_keep_to_their_scope_and_never_read_the_negative():
    doc = sheetlint.load_rules()
    plate = spec_of(item("plate-barracks-day", "a barracks yard seen from behind the gate, rifles stacked, a bearded flag"))
    assert not {f["rule"] for f in sheetlint.lint_spec(plate, doc)} & {"back-view-on-sheet", "weapon-on-anchor",
                                                                      "facial-hair-on-anchor"}
    anchor = spec_of(item("anchor-crowd-default", "a crowd of villagers standing together"))
    assert "being-word-on-plate" not in {f["rule"] for f in sheetlint.lint_spec(anchor, doc)}
    quiet = spec_of(item("plate-lane-day", "a narrow brick lane, the doors shut",
                         negative="person, people, candle, lamplit, rifle, beard, caption, label, reference sheet"))
    assert sheetlint.lint_spec(quiet, doc) == []
    style = spec_of(item("plate-lane-day", "a narrow brick lane, the doors shut"),
                    style="Period interior and street scenes, candle-warm amber light, deep umber palette.")
    assert fired(sheetlint.lint_spec(style, doc)) == [("plate-lane-day", "light-source-word", "style")]


def test_lines_say_the_level_the_subject_the_rule_the_words_and_what_to_write():
    hard = rule(id="r2", level="hard", pattern="sword")
    found = sheetlint.lint_spec(spec_of(item("anchor-guard-default", "a guard with a rifle and a sword")),
                                rules_doc(rule(), hard))
    text = sheetlint.lines(found)
    assert len(text) == 2
    assert text[0].startswith("advice") and "anchor-guard-default" in text[0] and "r1" in text[0]
    assert '"rifle"' in text[0] and "leave the weapon out" in text[0] and "prop_object" in text[0]
    assert text[1].startswith("HARD") and "r2" in text[1]


# ---- the command ------------------------------------------------------------------------------------------------------

def test_sheet_lint_command_reads_only_and_exits_1_on_a_hard_finding(tmp_path):
    spec = tmp_path / "sheets.json"
    spec.write_text(json.dumps(spec_of(item("anchor-guard-default", "a guard with a rifle and a sword"),
                                       item("plate-yard-day", "a yard"))), encoding="utf-8")
    soft, hard = tmp_path / "soft.json", tmp_path / "hard.json"
    soft.write_text(json.dumps(rules_doc()), encoding="utf-8")
    hard.write_text(json.dumps(rules_doc(rule(), rule(id="r2", level="hard", pattern="sword"))), encoding="utf-8")
    root = tmp_path / "root"
    root.mkdir()
    before = tree(tmp_path)
    code, out = run("sheet-lint", "--root", root, "--spec", spec, "--rules", soft)
    assert code == 0, out
    assert "advice" in out and "anchor-guard-default" in out and "r1" in out and "leave the weapon out" in out
    assert "2 subject(s)" in out and "1 finding(s)" in out and "0 hard" in out and "1 subject(s) with no finding" in out
    code, out = run("sheet-lint", "--root", root, "--spec", spec, "--rules", hard)
    assert code == 1, out
    assert "HARD" in out and "r2" in out and "1 hard" in out
    code, out = run("sheet-lint", "--root", root, "--spec", spec)            # the shipped rules
    assert code in (0, 1) and "weapon-on-anchor" in out
    assert tree(tmp_path) == before                                         # nothing written anywhere
    code, out = run("sheet-lint", "--root", root, "--spec", tmp_path / "absent.json")
    assert code == 2 and "Refused" in out
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(rules_doc(rule(level="hard", evidence={"incidents": 9, "titles": 1}))), encoding="utf-8")
    code, out = run("sheet-lint", "--root", root, "--spec", spec, "--rules", bad)
    assert code == 2 and "hard" in out


# ---- the sheets build: advisory only -----------------------------------------------------------------------------------

RISKY = spec_of(item("anchor-guard-default", "a guard seen only from behind, a rifle slung on his shoulder"),
                item("plate-yard-day", "a parade yard, empty of people", seed=2), job_id="sheets-lint-1")


def build(tmp_path, name, spec=RISKY):
    d = tmp_path / name
    root, src, rates, spec_p = d / "titles" / "selfish-giant", d / "src.json", d / "rates.json", d / "sheets.json"
    d.mkdir()
    src.write_text(json.dumps(SOURCE), encoding="utf-8")
    rates.write_text(json.dumps(RATES), encoding="utf-8")
    spec_p.write_text(json.dumps(spec), encoding="utf-8")
    assert run("init", "--pipeline", "reference-v1", src, "--root", root)[0] == 0
    assert run("plan", "--root", root)[0] == 0
    code, out = run("job", "sheets", "--root", root, "--rates", rates, "--spec", spec_p)
    return code, out, root / "jobs" / spec["job_id"]


def hashes(job: Path) -> dict:
    with zipfile.ZipFile(job / "inputs.zip") as z:
        job_json = z.read("job.json")
    return {"job_json": hashlib.sha256(job_json).hexdigest(),
            "inputs_zip": hashlib.sha256((job / "inputs.zip").read_bytes()).hexdigest(),
            "notebook": hashlib.sha256((job / "sheets.ipynb").read_bytes()).hexdigest()}


def test_a_risky_brief_still_builds_and_the_built_bytes_are_those_of_a_build_without_the_lint(tmp_path, monkeypatch):
    code, out, job = build(tmp_path, "with")
    assert code == 0 and "Built sheets job sheets-lint-1" in out, out
    said = [line for line in out.splitlines() if line.startswith("brief-lint:")]
    assert any("anchor-guard-default" in line and "back-view-on-sheet" in line for line in said), out
    assert any("plate-yard-day" in line and "being-word-on-plate" in line for line in said), out
    side = json.loads((job / "brief-lint.json").read_text(encoding="utf-8"))
    assert set(side) == {"schema", "rules_version", "findings"}
    assert side["schema"] == "eav.brief-lint/1"
    assert side["rules_version"] == sheetlint.version_of(sheetlint.load_rules())
    assert ("anchor-guard-default", "back-view-on-sheet", "prompt") in fired(side["findings"])
    assert sorted(p.name for p in job.iterdir()) == ["brief-lint.json", "build-manifest.json", "inputs.zip",
                                                    "sheets.ipynb"]
    monkeypatch.setattr(cli, "_brief_lint", lambda *a, **kw: None)        # the same build with the lint disabled
    code2, out2, job2 = build(tmp_path, "without")
    assert code2 == 0 and "brief-lint" not in out2
    assert not (job2 / "brief-lint.json").exists()
    assert hashes(job) == hashes(job2)
    assert [line for line in out.splitlines() if not line.startswith("brief-lint:")] \
        == [line.replace("/without/", "/with/") for line in out2.splitlines()]


def test_a_failure_inside_the_lint_never_fails_the_build(tmp_path, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("rules unreadable")
    monkeypatch.setattr(sheetlint, "lint_spec", boom)
    code, out, job = build(tmp_path, "broken")
    assert code == 0 and "Built sheets job sheets-lint-1" in out, out
    assert "brief-lint: not run (rules unreadable)" in out
    assert (job / "inputs.zip").is_file() and not (job / "brief-lint.json").exists()


def test_a_brief_with_no_finding_says_so_and_still_writes_the_side_file(tmp_path):
    clean = spec_of(item("anchor-cook-default", "a cook in a white apron, front and three-quarter views"),
                    job_id="sheets-lint-2")
    code, out, job = build(tmp_path, "clean", clean)
    assert code == 0, out
    assert "brief-lint: no finding" in out
    assert json.loads((job / "brief-lint.json").read_text(encoding="utf-8"))["findings"] == []


# ---- the backtest and the predictions, on a small invented title --------------------------------------------------------

def title(root: Path, jobs: dict, reviews: dict, imported=(), ended=()):
    """A title root: jobs {job id: spec}, each spec written under specs/ by the job's own tokens; an imported job gets
    three candidate artifacts per item, reviewed as `reviews` {key: [per candidate: [(severity, kind, detail)]]}."""
    artifacts, events, records = [], [], {}
    (root / "specs").mkdir(parents=True)
    (root / "review").mkdir()
    for n, (job, (stem, spec)) in enumerate(jobs.items()):
        (root / "specs" / f"{stem}.json").write_text(json.dumps(spec), encoding="utf-8")
        artifacts.append({"kind": "colab_job", "path": f"jobs/{job}/sheets.ipynb", "sha256": f"{n:064x}", "bytes": 1,
                          "meta": {"job_id": job, "job_kind": "sheets", "forecast_units": 1.0,
                                   "inputs_zip": f"jobs/{job}/inputs.zip", "manifest": f"jobs/{job}/build-manifest.json"}})
        events.append({"at": "2026-12-15T00:00:00+00:00", "stage": "cli", "result": "job_target",
                       "detail": {"job_id": job, "target": "refs", "kind": "sheets"}})
        if job in ended:
            events.append({"at": "2026-12-15T01:00:00+00:00", "stage": "job", "result": "superseded",
                           "detail": {"job_id": job}})
        if job not in imported:
            continue
        events.append({"at": "2026-12-15T02:00:00+00:00", "stage": "import", "result": "accepted", "detail": {"job_id": job}})
        for it in spec["items"]:
            for c in (1, 2, 3):
                digest = hashlib.sha256(f"{job}/{it['key']}/{c}".encode()).hexdigest()
                artifacts.append({"kind": "sheets", "path": f"sheets/{job}/{it['key']}--c{c}.png", "sha256": digest,
                                  "bytes": 1, "meta": {"job_id": job, "job_kind": "sheets"}})
                found = [{"severity": s, "kind": k, "detail": d, "source": "review"}
                         for s, k, d in (reviews.get((job, it["key"])) or [[], [], []])[c - 1]]
                records[digest] = {"key": f"{it['key']}--c{c}", "kind": "still", "verdict": "defect" if found else "clean",
                                   "defects": found, "reviewer": "canon-review-subagent", "at": "2026-12-15T03:00:00Z"}
    (root / "record.json").write_text(json.dumps({"schema": "earnalism.audiovisual_record.v1", "title_slug": root.name,
                                                  "pipeline": "reference-v1", "artifacts": artifacts, "events": events}),
                                      encoding="utf-8")
    (root / "review" / "still-review.json").write_text(json.dumps({"schema": "eav.still-review/1", "records": records}),
                                                       encoding="utf-8")
    return root


FACE = ("high", "off-canon", "left view shows the face in profile; the brief says seen only from behind")
BEARD = ("medium", "off-canon", "a grey beard; the brief says clean-shaven")
WIRES = ("high", "object", "overhead wires cross the sky")
BACK = rule(id="back", pattern="from behind", predicts="off_canon", detail="face", instead="draw the front view")
GUN = rule(id="gun", pattern="rifles?", predicts="prop_object", detail="rifle", level="advice")


def two_titles(tmp_path):
    first = spec_of(item("anchor-fighter-default", "a fighter seen from behind with a rifle"),
                    item("anchor-cook-default", "a cook in an apron"),
                    item("anchor-scout-default", "a scout seen from behind"))
    redo = spec_of(item("anchor-fighter-default", "a fighter, front view, a rifle on his back"))
    a = title(tmp_path / "prod" / "alpha",
              {"sheets-alpha-20261214-l1of1": ("sheets-l1of1", first),
               "sheets-alpha-redo-20261215-l1of1": ("sheets-redo-l1of1", redo),
               "sheets-alpha-redo2-20261216-l1of1": ("sheets-redo2-l1of1", redo),
               "sheets-alpha-redo2-20261216-l2of2": ("sheets-redo2-l2of2", first)},
              {("sheets-alpha-20261214-l1of1", "anchor-fighter-default"): [[FACE], [FACE, BEARD], []],
               ("sheets-alpha-20261214-l1of1", "anchor-cook-default"): [[WIRES], [], []],
               ("sheets-alpha-20261214-l1of1", "anchor-scout-default"): [[BEARD], [], []],
               ("sheets-alpha-redo-20261215-l1of1", "anchor-fighter-default"): [[], [], []]},
              imported=("sheets-alpha-20261214-l1of1", "sheets-alpha-redo-20261215-l1of1"),
              ended=("sheets-alpha-redo2-20261216-l2of2",))
    b = title(tmp_path / "prod" / "series" / "beta",
              {"beta-sheets-l1of1": ("sheets-l1of1", spec_of(item("anchor-monk-default", "a monk seen from behind")))},
              {("beta-sheets-l1of1", "anchor-monk-default"): [[], [FACE], []]}, imported=("beta-sheets-l1of1",))
    return a, b


def test_backtest_counts_fired_hits_misses_and_splits_by_title(tmp_path):
    a, b = two_titles(tmp_path)
    got = sheetlint.backtest([a, b], rules_doc(BACK, GUN))
    assert got["schema"] == "eav.sheet-lint-backtest/1" and "not a validation" in got["reading"]
    assert got["rules_version"] == "eav.sheet-brief-rules/1#1"
    assert got["titles"] == ["alpha", "series/beta"]
    assert got["subjects_reviewed"] == 5 and got["candidates_reviewed"] == 15
    assert got["jobs"] == 3 and got["jobs_without_a_spec"] == []
    back = got["rules"]["back"]
    # fired on the fighter (first round), the scout and the monk; the fighter and the monk have a high off_canon defect
    assert (back["fired"], back["true_positive"], back["false_positive"]) == (3, 2, 1)
    assert back["precision"] == round(2 / 3, 3) and back["recall"] == 1.0
    assert back["missed"] == [] and back["not_fired"] == 2 and back["base_rate_not_fired"] == 0.0
    assert back["named"] == {"true_positive": 2, "false_positive": 1, "missed": 0, "precision": round(2 / 3, 3),
                             "recall": 1.0, "titles": 2}
    assert back["by_title"]["alpha"] == {"fired": 2, "true_positive": 1, "false_positive": 1, "missed": 0,
                                         "precision": 0.5, "recall": 1.0}
    assert back["by_title"]["series/beta"]["fired"] == 1 and back["by_title"]["series/beta"]["precision"] == 1.0
    gun = got["rules"]["gun"]
    # fired on the fighter in both rounds; no high prop_object on either, and the cook's wires are the one it missed
    assert (gun["fired"], gun["true_positive"], gun["false_positive"]) == (2, 0, 2)
    assert gun["precision"] == 0.0 and gun["recall"] == 0.0
    assert gun["missed"] == ["alpha/sheets-alpha-20261214-l1of1/anchor-cook-default"]
    assert gun["named"]["true_positive"] == 0 and gun["named"]["titles"] == 0
    rows = {(s["title"], s["job"], s["key"]): s for s in got["subjects"]}
    fighter = rows[("alpha", "sheets-alpha-20261214-l1of1", "anchor-fighter-default")]
    assert fighter["spec"] == "specs/sheets-l1of1.json" and fighter["fired"] == ["back", "gun"]
    assert fighter["high_kinds"] == ["off_canon"] and fighter["named"] == ["back"]


def test_backtest_names_a_job_whose_spec_cannot_be_told(tmp_path):
    a, _ = two_titles(tmp_path)
    (a / "specs" / "sheets-l1of1.json").unlink()          # only the whole-title files would match by name now
    got = sheetlint.backtest([a], rules_doc(BACK))
    assert got["jobs_without_a_spec"] == ["alpha/sheets-alpha-20261214-l1of1"]
    assert got["subjects_reviewed"] == 1                  # the redo's fighter


def test_predictions_cover_only_jobs_built_and_not_yet_run(tmp_path):
    a, b = two_titles(tmp_path)
    before = tree(tmp_path)
    got = sheetlint.predictions([a, b], rules_doc(BACK, GUN), commit="c0ffee")
    assert tree(tmp_path) == before
    assert got["schema"] == "eav.sheet-lint-predictions/1" and got["commit"] == "c0ffee"
    assert got["note"] == "recorded before these jobs ran; compare with their still reviews"
    assert [(j["title"], j["job"]) for j in got["jobs"]] == [("alpha", "sheets-alpha-redo2-20261216-l1of1")]
    job = got["jobs"][0]
    spec_bytes = (a / "specs" / "sheets-redo2-l1of1.json").read_bytes()
    assert job["spec"] == "specs/sheets-redo2-l1of1.json" and job["spec_sha256"] == hashlib.sha256(spec_bytes).hexdigest()
    assert job["subjects"] == [{"key": "anchor-fighter-default", "scope": "anchor", "predicted": [
        {"rule": "gun", "level": "advice", "predicts": "prop_object", "field": "prompt", "match": "rifle"}]}]
    assert job["no_finding"] == [] and job["counts"] == {"subjects": 1, "with_a_finding": 1, "no_finding": 1 - 1,
                                                        "by_rule": {"gun": 1}}


# ---- the saved calibration files ---------------------------------------------------------------------------------------

def test_the_shipped_evidence_is_the_saved_backtests_own_count():
    saved = json.loads(BACKTEST.read_text(encoding="utf-8"))
    doc = sheetlint.load_rules()
    assert saved["schema"] == "eav.sheet-lint-backtest/1" and saved["rules_version"] == sheetlint.version_of(doc)
    assert "written after these reviews were read" in saved["reading"] and "not a validation" in saved["reading"]
    for r in doc["rules"]:
        row = saved["rules"][r["id"]]
        assert r["evidence"] == {"incidents": row["named"]["true_positive"], "titles": row["named"]["titles"]}, r["id"]
        assert row["level"] == r["level"] and row["predicts"] == r["predicts"]
        assert row["fired"] == row["true_positive"] + row["false_positive"]


def test_the_saved_predictions_say_what_they_read_and_that_they_are_pending():
    saved = json.loads(PREDICTIONS.read_text(encoding="utf-8"))
    assert saved["schema"] == "eav.sheet-lint-predictions/1"
    assert saved["note"] == "recorded before these jobs ran; compare with their still reviews"
    assert len(saved["commit"]) == 40 and saved["jobs"]
    for job in saved["jobs"]:
        assert len(job["spec_sha256"]) == 64 and job["spec"].startswith("specs/")
        assert job["counts"]["subjects"] == len(job["subjects"])
        assert job["counts"]["no_finding"] == len(job["no_finding"])
