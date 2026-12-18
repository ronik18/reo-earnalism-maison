"""intelligence: the production-intelligence ledger, its checker and its query (eav/intelligence.py).

Each rule has a failing fixture built in a temporary repository; one test runs the checker on the real ledger. No
network, no paid call, nothing written outside the temporary folder."""
import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import cli, intelligence as I

SKILL = Path(__file__).resolve().parents[2]
REPO = SKILL.parents[1]
LEDGER = SKILL / "references" / "intelligence" / "ledger.jsonl"
SCHEMA = SKILL / "references" / "intelligence" / "schema.json"


def entry(n=1, **kw) -> dict:
    e = {"id": f"PI-{n:04d}", "kind": "technique", "stage": "narration", "profiles": ["all"],
         "learned_on": ["earth-stops"], "statement": "Do the thing.", "applies_when": "When it applies.",
         "status": "validated", "default_eligible": True, "automation": "none", "automation_ref": None,
         "evidence": [{"path": "evidence.md", "kind": "independent_review", "pointer": "section 1"}],
         "cheapest_adequate": "unknown", "cost_note": None, "supersedes": None, "superseded_by": None, "notes": None}
    for k, v in kw.items():
        e[k] = v
    return {k: e[k] for k in I.KEYS}


class Repo:
    """A temporary repository holding one evidence file, one script and a fake eav command."""

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        (root / "evidence.md").write_text("# section 1\n", encoding="utf-8")
        (root / "tool.py").write_text("print(1)\n", encoding="utf-8")
        eav = root / "skills" / "earnalism-audiovisual" / "software" / "eav"
        eav.mkdir(parents=True)
        (eav / "cli.py").write_text('COMMANDS = {"release-gate": None}\n', encoding="utf-8")
        self.root = root
        return root

    def __exit__(self, *a):
        self._tmp.cleanup()


def problems(*entries):
    with Repo() as root:
        return I.problems(list(entries), root)


class TestRules(unittest.TestCase):
    def assertProblem(self, found, fragment):
        self.assertTrue(any(fragment in p for p in found), f"{fragment!r} not in {found}")

    def test_sound_entry_has_no_problem(self):
        self.assertEqual(problems(entry()), [])

    def test_unknown_enum_values_are_refused(self):
        for key, bad in (("kind", "trick"), ("stage", "mixing"), ("status", "maybe"), ("automation", "magic"),
                         ("cheapest_adequate", "free_model")):
            with self.subTest(key=key):
                self.assertProblem(problems(entry(**{key: bad})), f"{key} {bad!r} is not one of")

    def test_keys_missing_extra_or_out_of_order(self):
        e = entry()
        del e["notes"]
        self.assertProblem(problems(e), "keys missing ['notes']")
        e = entry()
        e["extra"] = 1
        self.assertProblem(problems(e), "unknown ['extra']")
        e = entry()
        e = {"kind": e.pop("kind"), **e}
        self.assertProblem(problems(e), "not in the order")

    def test_profiles(self):
        self.assertProblem(problems(entry(profiles=["all", "what-if"])), "profiles must be")
        self.assertProblem(problems(entry(profiles=["cooking"])), "profiles must be")
        self.assertProblem(problems(entry(profiles=[])), "profiles must be a non-empty list")
        self.assertEqual(problems(entry(profiles=["earth-flagship", "what-if"])), [])

    def test_statement_at_most_two_sentences_and_condition_one(self):
        self.assertProblem(problems(entry(statement="One. Two. Three.")), "statement has more than 2")
        self.assertProblem(problems(entry(applies_when="When A. When B.")), "applies_when has more than 1")
        self.assertProblem(problems(entry(statement="")), "statement must be a non-empty string")

    def test_ids_unique_and_rising(self):
        self.assertProblem(problems(entry(1), entry(1)), "is used again")
        self.assertProblem(problems(entry(2), entry(1)), "is not above")
        self.assertProblem(problems(entry(1, id="X-1")), "id must look like PI-0001")
        self.assertEqual(problems(entry(1), entry(3)), [])

    def test_validated_needs_review_acceptance_or_measurement(self):
        e = entry(default_eligible=False, evidence=[{"path": "evidence.md", "kind": "test", "pointer": "t"}])
        self.assertProblem(problems(e), "validated needs evidence")
        e = entry(default_eligible=False, evidence=[{"path": "evidence.md", "kind": "decision", "pointer": "d"}])
        self.assertProblem(problems(e), "validated needs evidence")
        e["evidence"][0]["kind"] = "measurement"
        self.assertEqual(problems(e), [])

    def test_default_needs_validated_and_independent_review_or_acceptance(self):
        e = entry(evidence=[{"path": "evidence.md", "kind": "measurement", "pointer": "m"}])
        self.assertProblem(problems(e), "default_eligible needs evidence of kind independent_review or acceptance")
        e["evidence"][0]["kind"] = "acceptance"
        self.assertEqual(problems(e), [])

    def test_default_needs_a_primary_record_not_the_skill_text(self):
        retold = {"path": "skills/earnalism-audiovisual/references/lessons.md", "kind": "independent_review",
                  "pointer": "a lesson"}
        e = entry(evidence=[retold])
        self.assertProblem(problems(e), "not only from the skill's reference texts")
        e["evidence"].append({"path": "evidence.md", "kind": "independent_review", "pointer": "the review itself"})
        self.assertFalse([x for x in problems(e) if "reference texts" in x])

    def test_failed_or_proposed_is_never_a_default(self):
        for status, kind in (("failed", "failed_attempt"), ("proposed", "decision")):
            with self.subTest(status=status):
                e = entry(status=status, evidence=[{"path": "evidence.md", "kind": kind, "pointer": "p"},
                                                   {"path": "evidence.md", "kind": "independent_review",
                                                    "pointer": "r"}])
                self.assertProblem(problems(e), f"a {status} entry is never default_eligible")
                e["default_eligible"] = False
                self.assertEqual(problems(e), [])

    def test_failed_needs_an_attempt_review_or_measurement(self):
        e = entry(status="failed", default_eligible=False,
                  evidence=[{"path": "evidence.md", "kind": "decision", "pointer": "d"}])
        self.assertProblem(problems(e), "failed needs evidence")

    def test_superseded_names_its_successor(self):
        e = entry(status="superseded", default_eligible=False)
        self.assertProblem(problems(e), "a superseded entry must name superseded_by")

    def test_evidence_paths_exist(self):
        e = entry(evidence=[{"path": "missing.md", "kind": "independent_review", "pointer": "x"}])
        self.assertProblem(problems(e), "path missing.md does not exist")
        e = entry(evidence=[{"path": "../evidence.md", "kind": "independent_review", "pointer": "x"}])
        self.assertProblem(problems(e), "does not exist")
        self.assertProblem(problems(entry(evidence=[])), "evidence must be a non-empty list")
        e = entry(evidence=[{"path": "evidence.md", "kind": "rumour", "pointer": "x"}])
        self.assertProblem(problems(e), "kind 'rumour' is not one of")

    def test_supersede_links_resolve_and_are_mutual(self):
        a = entry(1, status="failed", default_eligible=False, superseded_by="PI-0002",
                  evidence=[{"path": "evidence.md", "kind": "failed_attempt", "pointer": "f"}])
        b = entry(2, supersedes="PI-0001")
        self.assertEqual(problems(a, b), [])
        self.assertProblem(problems(a, entry(2)), "is not mutual")
        self.assertProblem(problems(entry(1), b), "is not mutual")
        self.assertProblem(problems(entry(1, supersedes="PI-0009")), "not in the ledger")
        self.assertProblem(problems(entry(1, supersedes="PI-0001")), "names itself")

    def test_automation_ref_exists(self):
        self.assertEqual(problems(entry(automation="script", automation_ref="tool.py")), [])
        self.assertEqual(problems(entry(automation="contract_row", automation_ref="evidence.md#R-1")), [])
        self.assertProblem(problems(entry(automation="script", automation_ref="gone.py")), "does not exist")
        self.assertEqual(problems(entry(automation="eav_command", automation_ref="eav release-gate --verify")), [])
        self.assertProblem(problems(entry(automation="eav_command", automation_ref="eav publish-now")),
                           "does not exist: publish-now")
        self.assertProblem(problems(entry(automation="eav_command", automation_ref="make it")), "must read 'eav")
        self.assertProblem(problems(entry(automation="script", automation_ref=None)), "needs automation_ref")
        self.assertProblem(problems(entry(automation_ref="tool.py")), "automation none must have")

    def test_cheapest_level_needs_accepted_work(self):
        e = entry(status="proposed", default_eligible=False, cheapest_adequate="cheap_model",
                  evidence=[{"path": "evidence.md", "kind": "decision", "pointer": "d"}])
        self.assertProblem(problems(e), "cheapest_adequate other than unknown")


class TestQuery(unittest.TestCase):
    ENTRIES = [entry(1, stage="sound"),
               entry(2, stage="sound", profiles=["stories-that-stay"]),
               entry(3, stage="sound", status="failed", default_eligible=False),
               entry(4, stage="sound", status="superseded", default_eligible=False, superseded_by="PI-0005"),
               entry(5, stage="sound", status="proposed", default_eligible=False),
               entry(6, stage="review")]

    def ids(self, **kw):
        return [r["id"] for r in I.query(self.ENTRIES, **kw)]

    def test_compact_records(self):
        rec = I.query(self.ENTRIES, stage="review")[0]
        self.assertEqual(list(rec), list(I.COMPACT))

    def test_stage_profile_status_and_defaults(self):
        self.assertEqual(self.ids(stage="sound"), ["PI-0001", "PI-0002", "PI-0003", "PI-0005"])
        self.assertEqual(self.ids(stage="sound", profile="earth-flagship"), ["PI-0001", "PI-0003", "PI-0005"])
        self.assertEqual(self.ids(stage="sound", defaults_only=True), ["PI-0001", "PI-0002"])
        self.assertEqual(self.ids(stage="sound", status="failed"), ["PI-0003"])
        self.assertEqual(self.ids(stage="sound", status=["superseded", "proposed"]), ["PI-0004", "PI-0005"])

    def test_load_refuses_a_bad_line(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "l.jsonl"
            p.write_text(json.dumps(entry()) + "\n[1]\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "line 2"):
                I.load(p)
            p.write_text(json.dumps(entry()) + "\n{nope\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "line 2: not JSON"):
                I.load(p)


class TestRealLedger(unittest.TestCase):
    def test_real_ledger_has_no_problem(self):
        entries = I.load(LEDGER)
        self.assertGreaterEqual(len(entries), 100)
        self.assertEqual(I.problems(entries, REPO), [])

    def test_real_ledger_keeps_failures_and_no_failed_default(self):
        entries = I.load(LEDGER)
        self.assertTrue(any(e["status"] == "failed" for e in entries))
        self.assertFalse(any(e["default_eligible"] and e["status"] != "validated" for e in entries))

    def test_schema_enums_match_the_module(self):
        s = json.loads(SCHEMA.read_text(encoding="utf-8"))
        props = s["properties"]
        self.assertEqual(s["required"], list(I.KEYS))
        self.assertEqual(list(props), list(I.KEYS))
        for key, values in (("kind", I.KINDS), ("stage", I.STAGES), ("status", I.STATUSES),
                            ("automation", I.AUTOMATION), ("cheapest_adequate", I.CHEAPEST)):
            self.assertEqual(props[key]["enum"], list(values), key)
        self.assertEqual(props["evidence"]["items"]["properties"]["kind"]["enum"], list(I.EVIDENCE_KINDS))
        self.assertEqual(props["profiles"]["anyOf"][1]["items"]["enum"], list(I.PROFILES))

    def test_profiles_are_the_section_profiles(self):
        sections = json.loads((SKILL / "references" / "section-profiles.json").read_text(encoding="utf-8"))
        self.assertEqual(tuple(p["id"] for p in sections["profiles"]), I.PROFILES)


class TestCommands(unittest.TestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli.main(list(argv))
        return rc, out.getvalue()

    def test_check_on_the_real_ledger(self):
        rc, out = self.run_cli("intelligence-check")
        self.assertEqual(rc, 0, out)
        self.assertIn("no problem", out)

    def test_check_exits_1_and_lists_problems(self):
        bad = copy.deepcopy(I.load(LEDGER)[:2])
        bad[1]["id"] = bad[0]["id"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ledger.jsonl"
            p.write_text("".join(json.dumps(e) + "\n" for e in bad), encoding="utf-8")
            rc, out = self.run_cli("intelligence-check", "--ledger", str(p))
        self.assertEqual(rc, 1)
        self.assertIn("is used again", out)

    def test_query_prints_one_compact_line_per_entry(self):
        rc, out = self.run_cli("intelligence-query", "--stage", "narration", "--defaults-only")
        self.assertEqual(rc, 0)
        lines = [json.loads(l) for l in out.splitlines()]
        self.assertTrue(lines)
        for rec in lines:
            self.assertEqual(list(rec), list(I.COMPACT))
        full = {e["id"]: e for e in I.load(LEDGER)}
        self.assertTrue(all(full[r["id"]]["default_eligible"] and full[r["id"]]["stage"] == "narration"
                            for r in lines))

    def test_query_refuses_an_unknown_stage(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(["intelligence-query", "--stage", "lunch"])


if __name__ == "__main__":
    unittest.main()
