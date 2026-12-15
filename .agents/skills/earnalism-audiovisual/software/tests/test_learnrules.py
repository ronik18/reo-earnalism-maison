"""learnrules: durable rules (prompt guards, shotlint rules, review lines, threshold proposals) from learning/defects.jsonl."""
import json

from eav import cli, defects, edgegate, identitygate, learnrules


def row(kind, key, subject="Kailas holding a brass lamp", source="review", **kw):
    shot = {"subject": subject, "framing": "medium", "bible_refs": ["kailas"]}
    return {"kind": kind, "key": key, "source": source, "at": "2026-12-14T10:00:00+00:00",
            "features": defects.features(shot), **kw}


def test_shape():
    r = learnrules.derive([row("hands", "a")])
    assert r["schema"] == "eav.learned-rules/1"
    assert set(r) == {"schema", "guards", "lint", "review_lines", "calibrate", "registry", "basis"}   # basis: 15 Dec 2026
    assert set(r["guards"]["hands"]) == {"positive", "negative"}   # refsheets refuses any other key in a guard
    e = r["registry"][0]
    assert e["id"] is None and e["status"] == "open" and e["gate"] is None and e["covers"] == []   # review M9
    assert e["defect_kind"] == "hands" and e["named_gate"] == defects.gate_of("hands") and e["what"] and e["evidence"]
    assert r["review_lines"] and all(isinstance(x, str) for x in r["review_lines"])
    json.dumps(r)


def test_one_hit_is_advice_two_hits_hard():
    one = learnrules.derive([row("hands", "a")])
    hold = [x for x in one["lint"] if x["kind"] == "hands" and x["words"] == ["hold"]]
    assert hold == [{"kind": "hands", "words": ["hold"], "hits": 1, "level": "advice"}]
    two = learnrules.derive([row("hands", "a"), row("hands", "b", subject="a servant holds a tray")])
    hold = [x for x in two["lint"] if x["kind"] == "hands" and x["words"] == ["hold"]]
    assert hold == [{"kind": "hands", "words": ["hold"], "hits": 2, "level": "hard"}]


def test_guards_for_hands_and_blood():
    rules = learnrules.derive([row("hands", "a"), row("blood_violence", "b", subject="a red stain on the floor")])
    g = learnrules.guards_for(rules)
    assert set(g) == {"positive", "negative"}
    assert "each hand has five fingers and joins its arm at the wrist" in g["positive"]
    assert "extra fingers, fused fingers, missing hand" in g["negative"]
    assert "blood, red stain, wound" in g["negative"]
    only = learnrules.guards_for(rules, ["blood_violence"])
    assert "five fingers" not in only["positive"] and "blood" in only["negative"]
    assert learnrules.guards_for(rules, ["hand"]) == learnrules.guards_for(rules, ["hands"])   # aliases name kinds
    assert learnrules.guards_for({"guards": {}}) == {"positive": "", "negative": ""}
    fio = learnrules.derive([row("face_in_object", "c")])
    assert "no faces or figures on coins, windows or fabric" in learnrules.guards_for(fio)["positive"]


def test_calibrate_never_loosens():
    loosen = row("edge_tear", "a", threshold={"gate": "edgegate", "name": "loss_review",
                                              "proposed": edgegate.LOSS_REVIEW - 0.1})
    assert learnrules.derive([loosen])["calibrate"] == []
    loosen_id = row("identity", "b", threshold={"gate": "identitygate", "name": "ear_ratio_fail",
                                                "proposed": identitygate.THRESHOLDS["ear_ratio_fail"] + 1})
    assert learnrules.derive([loosen_id])["calibrate"] == []
    unknown = row("identity", "c", threshold={"gate": "identitygate", "name": "who_knows", "proposed": 1})
    assert learnrules.derive([unknown])["calibrate"] == []                  # an unknown direction is never proposed
    tighten = row("edge_tear", "d", threshold={"gate": "edgegate", "name": "loss_review",
                                               "proposed": edgegate.LOSS_REVIEW + 0.1})
    cal = learnrules.derive([tighten, loosen])["calibrate"]
    assert len(cal) == 1 and cal[0]["gate"] == "edgegate" and "loss_review" in cal[0]["proposal"]


def test_global_and_title_rows_merge(tmp_path):
    title, glob = tmp_path / "title", tmp_path / "global"
    defects.append(title, row("hands", "a"))
    defects.append(glob, row("hands", "b", subject="a priest holds a conch"))
    defects.append(glob, row("hands", "a"))                         # the same row in both counts once
    rows = learnrules.rows_of(title, glob)
    assert len(rows) == 2
    r = learnrules.derive(rows)
    assert [x for x in r["lint"] if x["words"] == ["hold"]][0]["level"] == "hard"
    assert len(learnrules.rows_of(title)) == 1


def test_write_validates_and_has_schema(tmp_path):
    p = learnrules.write(tmp_path, learnrules.derive([row("lettering", "a", subject="a signboard over a shop")]))
    assert p == tmp_path / "learning" / "rules.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    assert doc["schema"] == "eav.learned-rules/1"


def test_learn_cli_writes_rules_json(tmp_path, capsys):
    title, glob = tmp_path / "title", tmp_path / "global"
    defects.append(title, row("hands", "a"))
    defects.append(glob, row("hands", "b", subject="a priest holds a conch"))
    assert cli.main(["learn", "--root", str(title), "--global-root", str(glob)]) == 0
    doc = json.loads((title / "learning" / "rules.json").read_text(encoding="utf-8"))
    assert doc["schema"] == "eav.learned-rules/1"
    assert [x for x in doc["lint"] if x["words"] == ["hold"]][0]["hits"] == 2
    out = capsys.readouterr().out
    assert "rules.json" in out
    assert cli.main(["learn", "--root", str(tmp_path / "empty")]) == 0      # no defects yet: empty rules, no error
    assert json.loads((tmp_path / "empty" / "learning" / "rules.json").read_text())["lint"] == []


def test_register_skips_a_name_another_command_holds(capsys):
    import argparse
    import pytest
    from eav import cli_checkloop
    sub = argparse.ArgumentParser().add_subparsers()

    def add(name, **kw):
        s = sub.add_parser(name, **kw)
        s.add_argument("--root")
        return s

    held = lambda a: 0                                           # noqa: E731
    commands = {"learn": held}
    cli_checkloop.register(add, commands)                        # review M13: warn and skip, never break the CLI
    assert commands["learn"] is held                             # the other command keeps its name
    assert "check-candidates" in commands and "fix-next" in commands
    assert "WARNING" in capsys.readouterr().err and "learn" in commands


def test_red_blouse_repro_makes_no_hard_rule():
    # review C2: three candidates of one shot failing blood_red on a red blouse are one incident, and "walk" and "hold"
    # say nothing about blood; two owner pronunciation flags never make a picture rule
    from eav import shotlint
    subj = "Sarala walks to the well holding a brass pot"
    rows = [row("blood_violence", "f01s004-2", subject=subj, source="gate", detector="blood_red", sha256=str(i) * 64)
            for i in range(3)]
    rows += [row("pronunciation", k, subject="Kailas walks to the ghat", source="owner") for k in ("f01s005-1", "f01s006-1")]
    rules = learnrules.derive(rows)
    assert rules["lint"] == []
    assert "blood_violence (seen 1x)" in " ".join(rules["review_lines"])
    sp = {"shots": [{"n": 1, "start": 0, "end": 5, "subject": "The Giant walks through the garden", "bible_refs": ["g"]}],
          "seconds": 5}
    assert not [c for c, _ in shotlint.lint(sp, pipeline="reference-v1", learned=rules["lint"]) if c.startswith("L1")]


def test_hits_are_incidents_not_rows():
    three = [row("hands", "s1-1", source=s, detector=str(i)) for i, s in enumerate(("gate", "gate", "review"))]
    hold = [x for x in learnrules.derive(three)["lint"] if x["words"] == ["hold"]]
    assert hold == [{"kind": "hands", "words": ["hold"], "hits": 1, "level": "advice"}]
    other_title = [{**r, "_origin": "/titles/b"} for r in three[:1]]
    hold = [x for x in learnrules.derive(three + other_title)["lint"] if x["words"] == ["hold"]]
    assert hold[0]["hits"] == 2 and hold[0]["level"] == "hard"   # the same key in another title is another incident


def test_identity_and_sound_kinds_make_no_lint_rule():
    rows = [row(k, key) for k in ("identity", "pronunciation", "pacing", "audio") for key in ("a", "b")]
    assert learnrules.derive(rows)["lint"] == []


def test_retired_rows_do_not_count(tmp_path):
    first, second = row("hands", "a"), row("hands", "b", subject="a servant holds a tray")
    for r in (first, second):
        defects.append(tmp_path, r)
    assert [x["level"] for x in learnrules.derive(learnrules.rows_of(tmp_path))["lint"] if x["words"] == ["hold"]] == ["hard"]
    defects.retire(tmp_path, first, "the reviewer misread it", "2026-12-14T12:00:00+00:00", source="review")
    hold = [x for x in learnrules.derive(learnrules.rows_of(tmp_path))["lint"] if x["words"] == ["hold"]]
    assert hold == [{"kind": "hands", "words": ["hold"], "hits": 1, "level": "advice"}]
