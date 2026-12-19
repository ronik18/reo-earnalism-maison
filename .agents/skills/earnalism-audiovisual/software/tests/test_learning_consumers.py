"""The four places the toolkit reads what a title has learned, each run through the command line (no behaviour is changed
here; these tests hold the wiring): a composed shot-edit prompt takes the learned guard clause (`refpipe-compose`), a hard
learned lint rule refuses a paper edit's approval and is named (`plan-shots --approve`), and a generation job's build
refreshes learning/rules.json from the defect ledger first (`job`). The fourth, the film score held while a lesson is
owed, is in tests/test_film_score_cli.py, which has the assembled film.

Each test fails when its consumer stops reading the rules: compose with `guards = None`, plan-shots with `learned = []`,
the job build without its `_learn_first` call."""
import json
import tempfile
import unittest
from pathlib import Path

from eav import defects, learnrules, refpolicy
from tests import test_refsheets as rs
from tests.test_chunks import NARR, STILLS
from tests.test_cli import SOURCE, run
from tests.test_learnrules import row
from tests.test_shotplan import FIX, _title


def norm(text: str) -> str:
    return " ".join(str(text).lower().split())


class ComposeGuardTests(rs.RefBase):
    """`refpipe-compose` without --guards: the title's own learned guards go into every shot edit that shows the kind."""

    def setUp(self):
        super().setUp()
        self.freeze_all()
        self.shots = self.tmp / "shots.json"
        self.shots.write_text(json.dumps([rs.shot(1, ["giant-winter"])]), encoding="utf-8")
        self.positive, self.negative = learnrules.GUARDS["hands"]

    def compose(self, name="composed.json"):
        dest = self.tmp / name
        code, out = run("refpipe-compose", "--root", self.root, "--shots", self.shots, "--out", dest)
        self.assertEqual(code, 0, out)
        return json.loads(dest.read_text(encoding="utf-8"))

    def assert_guarded(self, composed):
        item = composed["pass1"]["items"][0]
        self.assertIn(norm(self.positive), norm(item["instruction"]))
        terms = [t.strip() for t in item["negative"].split(",")]
        for t in (x.strip() for x in self.negative.split(",")):
            self.assertIn(t, terms)
        self.assertEqual(composed["guards"]["pass1"][item["key"]]["applied"], ["hands"])

    def test_without_anything_learned_the_prompt_carries_no_guard(self):
        composed = self.compose()
        item = composed["pass1"]["items"][0]
        self.assertNotIn(norm(self.positive), norm(item["instruction"]))
        self.assertEqual(composed["guards"]["pass1"][item["key"]]["applied"], [])
        self.assertFalse(learnrules.path_of(self.root).exists())

    def test_a_guard_in_rules_json_is_in_the_composed_prompt(self):
        learnrules.write(self.root, learnrules.derive([row("hands", "f01s001-1")]))
        self.assertFalse(defects.ledger_path(self.root).exists())   # rules.json alone: nothing derives it again here
        self.assert_guarded(self.compose())

    def test_a_ledger_row_becomes_a_guard_in_the_composed_prompt(self):
        self.assertTrue(defects.append(self.root, row("hands", "f01s001-1")))
        self.assertFalse(learnrules.path_of(self.root).exists())    # compose derives the rules itself, then reads them
        self.assert_guarded(self.compose())
        self.assertIn("hands", learnrules.load(self.root)["guards"])


class ApproveLintTests(unittest.TestCase):
    """`plan-shots --approve` on a reference-v1 title: a learned rule at two incidents is hard and refuses the approval."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root, self.run = _title(Path(t.name))
        p = self.root / "record.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        data["pipeline"] = refpolicy.PIPELINE
        p.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        # a shot of the scene whose subject holds an action word a hands rule can be made of
        allowed = learnrules.KIND_WORDS["hands"]
        self.shot, self.word = next((s, w) for s in FIX["input"]["shots"]
                                    for w in defects.features(s)["action_words"] if w in allowed)
        self.plan = self.root / "film" / "film-01" / "shots" / "f01s014.json"

    def approve(self):
        return self.run("plan-shots", "--root", self.root, "--film", 1, "--scene", "f01s014", "--approve",
                        "--by", "claude", "--reviewer", "rev")

    def learn(self, incidents):
        for n in range(incidents):
            self.assertTrue(defects.append(self.root, {
                "kind": "hands", "key": f"f09s00{n}-1", "source": "review", "at": "2026-12-14T10:00:00+00:00",
                "features": defects.features(self.shot)}))
        code, out = self.run("learn", "--root", self.root)
        self.assertEqual(code, 0, out)
        return [r for r in learnrules.load(self.root)["lint"] if r["words"] == [self.word] and r["kind"] == "hands"]

    def test_the_scene_is_approved_while_nothing_is_learned(self):
        code, out = self.approve()
        self.assertEqual(code, 0, out)
        self.assertIn("approved", json.loads(self.plan.read_text(encoding="utf-8")))

    def test_a_rule_at_one_incident_is_advice_and_the_scene_is_approved(self):
        [rule] = self.learn(1)
        self.assertEqual(rule["level"], "advice")
        code, out = self.approve()
        self.assertEqual(code, 0, out)
        self.assertIn("L101?", out)
        self.assertIn("approved", json.loads(self.plan.read_text(encoding="utf-8")))

    def test_a_hard_learned_rule_refuses_the_approval_and_is_named(self):
        [rule] = self.learn(learnrules.HARD_AT)
        self.assertEqual(rule, {"kind": "hands", "words": [self.word], "hits": learnrules.HARD_AT, "level": "hard"})
        code, out = self.approve()
        self.assertEqual(code, 2, out)
        self.assertIn("not approved: the reference-v1 shot rules fail", out)
        refusal = out.split("not approved:", 1)[1]
        self.assertRegex(refusal, r"\bL101\b(?!\?)")
        self.assertIn(f"learned rule (hands, {learnrules.HARD_AT} hit(s)): {self.word} in the subject", refusal)
        self.assertIn("the paper edit must reframe", refusal)
        if self.plan.is_file():
            self.assertNotIn("approved", json.loads(self.plan.read_text(encoding="utf-8")))


class JobLearnsFirstTests(unittest.TestCase):
    """`job <a picture kind>`: learning/rules.json is derived again from the title's defect ledger before the build."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.root = self.d / "titles" / "selfish-giant"
        src = self.d / "selfish-giant.json"
        src.write_text(json.dumps(SOURCE), encoding="utf-8")
        self.rates = self.d / "rates.json"
        self.rates.write_text(json.dumps({"narration": NARR, "stills": {**STILLS, "s_per_step": 1.0, "decode_s": 1,
                                                                        "export_s": 1}}), encoding="utf-8")
        self.assertEqual(run("init", "--pipeline", "legacy", src, "--root", self.root)[0], 0)
        self.assertEqual(run("plan", "--root", self.root)[0], 0)
        scene = json.loads((self.root / "plan.json").read_text())["plan"]["films"][0]["scenes"][0]["scene_id"]
        self.spec = self.d / "stills.json"
        self.spec.write_text(json.dumps({"items": [{"key": f"{scene}-01", "prompt": "a still", "seed": 1}]}),
                             encoding="utf-8")

    def build(self):
        code, out = run("job", "stills", "--root", self.root, "--rates", self.rates, "--spec", self.spec)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(list((self.root / "jobs").iterdir())), 1, out)

    def test_a_title_without_a_ledger_gets_no_rules(self):
        self.build()
        self.assertFalse(learnrules.path_of(self.root).exists())

    def test_the_build_writes_the_rules_of_the_ledger(self):
        self.assertTrue(defects.append(self.root, row("hands", "a")))
        self.assertFalse(learnrules.path_of(self.root).exists())
        self.build()
        self.assertEqual(learnrules.load(self.root), learnrules.derive(learnrules.rows_of(self.root)))
        self.assertIn("hands", learnrules.load(self.root)["guards"])

    def test_the_build_replaces_rules_that_are_older_than_the_ledger(self):
        self.assertTrue(defects.append(self.root, row("hands", "a")))
        learnrules.write(self.root, learnrules.derive(learnrules.rows_of(self.root)))
        self.assertTrue(defects.append(self.root, row("hands", "b", subject="a servant holds a tray")))
        self.assertTrue(defects.append(self.root, row("lettering", "c", subject="a signboard over a shop")))
        stale = learnrules.load(self.root)
        self.assertNotIn("lettering", stale["guards"])
        self.build()
        fresh = learnrules.load(self.root)
        self.assertNotEqual(fresh, stale)
        self.assertEqual(fresh, learnrules.derive(learnrules.rows_of(self.root)))
        self.assertIn("lettering", fresh["guards"])
        self.assertEqual([r["level"] for r in fresh["lint"] if r["kind"] == "hands" and r["words"] == ["hold"]], ["hard"])
