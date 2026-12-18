"""intelligence: the production-intelligence ledger, its checker and its query (eav/intelligence.py).

Each rule has a failing fixture built in a temporary repository; the promotion rules (findings WSG-01 to WSG-03) are
attacked through the checker, through `query` and through the CLI. One test runs the checker on the real ledger. No
network, no paid call, nothing written outside the temporary folder."""
import contextlib
import copy
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from eav import cli, intelligence as I

SKILL = Path(__file__).resolve().parents[2]
REPO = SKILL.parents[1]
LEDGER = SKILL / "references" / "intelligence" / "ledger.jsonl"
SCHEMA = SKILL / "references" / "intelligence" / "schema.json"

REVIEW = ("# Review of shot 1\n"
          "Verdict: shot 1 ACCEPTED as built, no open defect.\n"
          "Producer self-report: FAILED, not independently accepted.\n"
          "Shot 2 FIT AFTER FIXES on its cue.\n")
ROWS = [
    {"at": "2026-01-01T00:00Z", "kind": "independent_review", "what": "Independent review of shot 1",
     "outcome": "Shot 1 ACCEPTED as a clip by the reviewer. Shot 2 FIT AFTER FIXES on its cue."},
    {"at": "2026-01-01T00:00Z", "kind": "maker_handback", "what": "Maker hand-back of shot 1",
     "outcome": "Shot 1 ACCEPTED by the maker's own check."},
    {"at": "2026-01-02T00:00Z", "kind": "independent_review", "what": "Independent review of shot 3",
     "outcome": "Shot 3 accepted on the cue, pending a hearing with sound."},
]
DECISIONS = "decisions.jsonl"


def row_line(i) -> bytes:
    return json.dumps(ROWS[i]).encode("utf-8")


def row_promotion(i, quote, **kw) -> dict:
    r = ROWS[i]
    p = {"record": DECISIONS, "row_at": r["at"], "row_kind": r["kind"],
         "row_sha256": hashlib.sha256(row_line(i)).hexdigest(), "file_sha256": None, "verdict_quote": quote,
         "scope": "Shot 1 as a clip at proof size; sound and the film are not covered."}
    p.update(kw)
    return {k: p[k] for k in I.PROMOTION_KEYS}


def file_promotion(path, quote, text=REVIEW, **kw) -> dict:
    p = {"record": path, "row_at": None, "row_kind": None, "row_sha256": None,
         "file_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "verdict_quote": quote,
         "scope": "Shot 1 as built; sound and the film are not covered."}
    p.update(kw)
    return {k: p[k] for k in I.PROMOTION_KEYS}


def entry(n=1, **kw) -> dict:
    e = {"id": f"PI-{n:04d}", "kind": "technique", "stage": "narration", "profiles": ["all"],
         "learned_on": ["earth-stops"], "statement": "Do the thing.", "applies_when": "When it applies.",
         "status": "validated", "default_eligible": False, "promotion": None, "automation": "none",
         "automation_ref": None,
         "evidence": [{"path": "evidence.md", "kind": "independent_review", "pointer": "section 1"}],
         "cheapest_adequate": "unknown", "cost_note": None, "supersedes": None, "superseded_by": None, "notes": None}
    for k, v in kw.items():
        e[k] = v
    return {k: e[k] for k in I.KEYS}


def row_default(n=1, i=0, quote="Shot 1 ACCEPTED as a clip by the reviewer", **kw) -> dict:
    """A default bound to row i of the fixture's decisions.jsonl."""
    ev = [{"path": DECISIONS, "kind": "independent_review", "pointer": f"{ROWS[i]['at']} {ROWS[i]['kind']}"}]
    return entry(n, default_eligible=True, promotion=row_promotion(i, quote), evidence=ev, **kw)


def file_default(n=1, quote="shot 1 ACCEPTED as built, no open defect", path="review.md", **kw) -> dict:
    ev = [{"path": path, "kind": "independent_review", "pointer": "# Review of shot 1"}]
    return entry(n, default_eligible=True, promotion=file_promotion(path, quote), evidence=ev, **kw)


class Repo:
    """A temporary repository: evidence and review files, a decisions log, a skill reference text, one script and a
    fake eav command."""

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        (root / "evidence.md").write_text("# section 1\nA line of evidence.\n", encoding="utf-8")
        (root / "review.md").write_text(REVIEW, encoding="utf-8")
        (root / DECISIONS).write_bytes(b"".join(row_line(i) + b"\n" for i in range(len(ROWS))))
        (root / "tool.py").write_text("print(1)\n", encoding="utf-8")
        eav = root / "skills" / "earnalism-audiovisual" / "software" / "eav"
        eav.mkdir(parents=True)
        (eav / "cli.py").write_text('COMMANDS = {"release-gate": None}\n', encoding="utf-8")
        refs = root / "skills" / "earnalism-audiovisual" / "references"
        refs.mkdir(parents=True)
        (refs / "lessons.md").write_text(REVIEW, encoding="utf-8")
        self.root = root
        return root

    def __exit__(self, *a):
        self._tmp.cleanup()


def problems(*entries, setup=None):
    with Repo() as root:
        if setup:
            setup(root)
        return I.problems(list(entries), root)


def defaults(*entries, setup=None):
    with Repo() as root:
        if setup:
            setup(root)
        return [r["id"] for r in I.query(list(entries), defaults_only=True, repo_root=root)]


def run_cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


def cli_query(*entries, setup=None, extra=("--defaults-only",)):
    """intelligence-query on a ledger written inside a fixture repository."""
    with Repo() as root:
        if setup:
            setup(root)
        ledger = root / "ledger.jsonl"
        ledger.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
        return run_cli("intelligence-query", "--ledger", str(ledger), "--stage", "narration", *extra)


class Case(unittest.TestCase):
    def assertProblem(self, found, fragment):
        self.assertTrue(any(fragment in p for p in found), f"{fragment!r} not in {found}")


class TestRules(Case):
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
        del e["promotion"]
        self.assertProblem(problems(e), "keys missing ['promotion']")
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
        e = entry(evidence=[{"path": "evidence.md", "kind": "test", "pointer": "section 1"}])
        self.assertProblem(problems(e), "validated needs evidence")
        e["evidence"][0]["kind"] = "decision"
        self.assertProblem(problems(e), "validated needs evidence")
        e["evidence"][0]["kind"] = "measurement"
        self.assertEqual(problems(e), [])

    def test_failed_needs_an_attempt_review_or_measurement(self):
        e = entry(status="failed", evidence=[{"path": "evidence.md", "kind": "decision", "pointer": "section 1"}])
        self.assertProblem(problems(e), "failed needs evidence")

    def test_superseded_names_its_successor(self):
        self.assertProblem(problems(entry(status="superseded")), "a superseded entry must name superseded_by")

    def test_supersede_links_resolve_and_are_mutual(self):
        a = entry(1, status="failed", superseded_by="PI-0002",
                  evidence=[{"path": "evidence.md", "kind": "failed_attempt", "pointer": "section 1"}])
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
        self.assertProblem(problems(entry(automation="script", automation_ref="./tool.py")), "normal form")
        self.assertEqual(problems(entry(automation="eav_command", automation_ref="eav release-gate --verify")), [])
        self.assertProblem(problems(entry(automation="eav_command", automation_ref="eav publish-now")),
                           "does not exist: publish-now")
        self.assertProblem(problems(entry(automation="eav_command", automation_ref="make it")), "must read 'eav")
        self.assertProblem(problems(entry(automation="script", automation_ref=None)), "needs automation_ref")
        self.assertProblem(problems(entry(automation_ref="tool.py")), "automation none must have")

    def test_cheapest_level_needs_accepted_work(self):
        e = entry(status="proposed", cheapest_adequate="cheap_model",
                  evidence=[{"path": "evidence.md", "kind": "decision", "pointer": "section 1"}])
        self.assertProblem(problems(e), "cheapest_adequate other than unknown")


class TestPaths(Case):
    """Rule 1: every evidence path is checked in its normal form, inside the repository, with no symlink."""

    def ev(self, path, pointer="section 1"):
        return entry(evidence=[{"path": path, "kind": "independent_review", "pointer": pointer}])

    def test_missing_and_malformed_paths(self):
        self.assertProblem(problems(self.ev("missing.md")), "does not exist in the repository")
        for bad, why in (("./evidence.md", "normal form"), ("../evidence.md", "normal form"),
                         ("sub/../evidence.md", "normal form"), ("a//evidence.md", "normal form"),
                         ("/etc/hostname", "repository-relative"), ("evidence.md\\x", "repository-relative"),
                         ("C:/evidence.md", "repository-relative")):
            with self.subTest(path=bad):
                self.assertProblem(problems(self.ev(bad)), why)
        self.assertProblem(problems(entry(evidence=[])), "evidence must be a non-empty list")
        e = entry(evidence=[{"path": "evidence.md", "kind": "rumour", "pointer": "section 1"}])
        self.assertProblem(problems(e), "kind 'rumour' is not one of")

    def test_symlinks_are_refused(self):
        with tempfile.TemporaryDirectory() as elsewhere:
            (Path(elsewhere) / "x.md").write_text("section 1\n", encoding="utf-8")

            def links(root):
                os.symlink(root / "evidence.md", root / "alias.md")
                os.symlink(elsewhere, root / "outside")
            self.assertProblem(problems(self.ev("alias.md"), setup=links), "symlink")
            self.assertProblem(problems(self.ev("outside/x.md"), setup=links), "symlink")
            e = file_default(path="alias.md")
            self.assertProblem(problems(e, setup=links), "symlink")

    def test_dot_slash_cannot_dodge_the_skill_text_rule(self):
        e = file_default(path="./skills/earnalism-audiovisual/references/lessons.md")
        self.assertProblem(problems(e), "normal form")
        self.assertEqual(defaults(e), [])


class TestPointers(Case):
    """Rule 2: every pointer must resolve, default or not."""

    def ev(self, path, pointer, **kw):
        return entry(evidence=[{"path": path, "kind": "measurement", "pointer": pointer}], **kw)

    def test_markdown_pointer_must_occur_verbatim(self):
        self.assertEqual(problems(self.ev("evidence.md", "A line of evidence.")), [])
        self.assertProblem(problems(self.ev("evidence.md", "section 9")), "does not occur verbatim")
        self.assertProblem(problems(self.ev("evidence.md", "whole file")), "does not occur verbatim")

    def test_jsonl_pointer_names_exactly_one_row(self):
        self.assertEqual(problems(self.ev(DECISIONS, "2026-01-02T00:00Z")), [])
        self.assertProblem(problems(self.ev(DECISIONS, "2026-01-01T00:00Z")), "names 2 rows")
        self.assertEqual(problems(self.ev(DECISIONS, "2026-01-01T00:00Z maker_handback")), [])
        self.assertEqual(problems(self.ev(DECISIONS, "2026-01-01T00:00Z maker_handback | Maker hand-back")), [])
        self.assertProblem(problems(self.ev(DECISIONS, "2026-01-01T00:00Z maker_handback | no such text")),
                           "names 0 rows")
        self.assertProblem(problems(self.ev(DECISIONS, "2030-01-01T00:00Z")), "names 0 rows")
        self.assertProblem(problems(self.ev(DECISIONS, "2026-01-01T00:00")), "names 0 rows")

    def test_an_unresolved_pointer_of_a_non_default_entry_is_still_a_problem(self):
        e = self.ev("evidence.md", "nowhere", status="proposed")
        self.assertProblem(problems(e), "does not occur verbatim")


class TestPromotion(Case):
    """Rule 3: a default is legal only with a promotion bound to an independent reviewer's acceptance."""

    def test_a_valid_promotion_passes_and_is_returned(self):
        for e in (row_default(), file_default()):
            with self.subTest(record=e["promotion"]["record"]):
                self.assertEqual(problems(e), [])
                self.assertEqual(defaults(e), ["PI-0001"])
                rc, out, err = cli_query(e)
                self.assertEqual(rc, 0, err)
                self.assertEqual([json.loads(l)["id"] for l in out.splitlines()], ["PI-0001"])

    def test_the_flag_without_a_promotion_is_refused(self):
        e = entry(default_eligible=True)
        self.assertProblem(problems(e), "needs a promotion")
        self.assertEqual(defaults(e), [])
        e = entry(promotion=file_promotion("review.md", "shot 1 ACCEPTED as built, no open defect"),
                  evidence=[{"path": "review.md", "kind": "independent_review", "pointer": "# Review of shot 1"}])
        self.assertProblem(problems(e), "only recorded on a default_eligible entry")

    def test_failed_or_proposed_with_the_flag_is_refused_everywhere(self):
        for status, kind in (("failed", "failed_attempt"), ("proposed", "decision")):
            with self.subTest(status=status):
                e = row_default(status=status)
                e["evidence"].append({"path": "evidence.md", "kind": kind, "pointer": "section 1"})
                self.assertProblem(problems(e), f"a {status} entry is never default_eligible")
                self.assertEqual(defaults(e), [])
                rc, out, err = cli_query(e)
                self.assertEqual((rc, out), (1, ""))
                self.assertIn("never default_eligible", err)

    def test_a_self_report_labelled_independent_review_cannot_promote(self):
        e = file_default(quote="Producer self-report: FAILED, not independently accepted.")
        self.assertProblem(problems(e), "words of non-acceptance")
        self.assertEqual(defaults(e), [])
        rc, out, err = cli_query(e)
        self.assertEqual((rc, out), (1, ""))
        e = file_default(quote="not independently accepted")   # the sentence around it still says self-report
        self.assertProblem(problems(e), "self-report")

    def test_deny_words_in_the_quote_or_its_sentence(self):
        self.assertProblem(problems(file_default(quote="Shot 2 FIT AFTER FIXES on its cue.")), "AFTER FIXES")
        e = row_default(i=2, quote="Shot 3 accepted on the cue")   # same sentence: "pending a hearing"
        self.assertProblem(problems(e), "pending")
        self.assertEqual(defaults(e), [])
        # A deny word in the next sentence of the same row does not refuse the quote.
        self.assertEqual(problems(row_default(quote="Shot 1 ACCEPTED as a clip by the reviewer")), [])

    def test_the_quote_must_occur_verbatim(self):
        e = row_default(quote="Shot 1 ACCEPTED without reservation")
        self.assertProblem(problems(e), "does not occur verbatim in the row's outcome")
        self.assertEqual(defaults(e), [])
        e = file_default(quote="shot 1 accepted as built")   # case differs
        self.assertProblem(problems(e), "does not occur verbatim in review.md")
        self.assertProblem(problems(file_default(quote="ACCEPTED")), "at least 3 words")

    def test_a_row_kind_outside_the_allow_list_cannot_promote(self):
        e = row_default(i=1, quote="Shot 1 ACCEPTED by the maker's own check")
        self.assertProblem(problems(e), "is not an independent reviewer's kind")
        self.assertEqual(defaults(e), [])
        rc, out, err = cli_query(e)
        self.assertEqual((rc, out), (1, ""))

    def test_a_record_changed_after_binding_breaks_the_promotion(self):
        def edit_file(root):
            (root / "review.md").write_text(REVIEW + "A later line.\n", encoding="utf-8")

        def edit_row(root):
            changed = dict(ROWS[0], outcome=ROWS[0]["outcome"] + " Amended.")
            lines = [json.dumps(changed).encode("utf-8")] + [row_line(i) for i in range(1, len(ROWS))]
            (root / DECISIONS).write_bytes(b"\n".join(lines) + b"\n")
        self.assertProblem(problems(file_default(), setup=edit_file), "changed after binding")
        self.assertEqual(defaults(file_default(), setup=edit_file), [])
        self.assertProblem(problems(row_default(), setup=edit_row), "changed after binding, or never existed")
        self.assertEqual(defaults(row_default(), setup=edit_row), [])
        rc, out, err = cli_query(row_default(), setup=edit_row)
        self.assertEqual((rc, out), (1, ""))

    def test_the_record_must_be_a_primary_record(self):
        e = file_default(path="skills/earnalism-audiovisual/references/lessons.md")
        self.assertProblem(problems(e), "one of the skill's own texts")
        self.assertEqual(defaults(e), [])
        e = file_default()
        e["evidence"] = [{"path": "evidence.md", "kind": "independent_review", "pointer": "section 1"}]
        self.assertProblem(problems(e), "is not among the entry's evidence")

    def test_promotion_shape(self):
        e = file_default()
        e["promotion"] = dict(e["promotion"], row_kind="independent_review")
        self.assertProblem(problems(e), "row_at, row_kind and row_sha256 null")
        e = row_default()
        e["promotion"] = dict(e["promotion"], row_sha256="abc")
        self.assertProblem(problems(e), "64 lowercase hex")
        e = row_default()
        e["promotion"] = {k: v for k, v in e["promotion"].items() if k != "scope"}
        self.assertProblem(problems(e), "exactly the keys")
        e = row_default()
        e["promotion"] = dict(e["promotion"], scope="One. Two.")
        self.assertProblem(problems(e), "scope must be one sentence")


class TestQuery(unittest.TestCase):
    ENTRIES = [entry(1, stage="sound"),
               entry(2, stage="sound", profiles=["stories-that-stay"]),
               entry(3, stage="sound", status="failed"),
               entry(4, stage="sound", status="superseded", superseded_by="PI-0005"),
               entry(5, stage="sound", status="proposed"),
               entry(6, stage="review")]

    def ids(self, **kw):
        return [r["id"] for r in I.query(self.ENTRIES, **kw)]

    def test_compact_records(self):
        rec = I.query(self.ENTRIES, stage="review")[0]
        self.assertEqual(list(rec), list(I.COMPACT))

    def test_stage_profile_and_status(self):
        self.assertEqual(self.ids(stage="sound"), ["PI-0001", "PI-0002", "PI-0003", "PI-0005"])
        self.assertEqual(self.ids(stage="sound", profile="earth-flagship"), ["PI-0001", "PI-0003", "PI-0005"])
        self.assertEqual(self.ids(stage="sound", status="failed"), ["PI-0003"])
        self.assertEqual(self.ids(stage="sound", status=["superseded", "proposed"]), ["PI-0004", "PI-0005"])

    def test_defaults_only_fails_closed_on_the_flag_alone(self):
        flagged = [dict(e, default_eligible=True) for e in self.ENTRIES]   # flag true, no promotion, any status
        with Repo() as root:
            self.assertEqual(I.query(flagged, stage="sound", defaults_only=True, repo_root=root), [])
            good = [row_default(7, stage="sound")]
            self.assertEqual([r["id"] for r in I.query(flagged + good, stage="sound", defaults_only=True,
                                                       repo_root=root)], ["PI-0007"])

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

    def test_real_ledger_keeps_failures_and_every_default_is_promoted(self):
        entries = I.load(LEDGER)
        self.assertTrue(any(e["status"] == "failed" for e in entries))
        flagged = [e["id"] for e in entries if e["default_eligible"]]
        self.assertTrue(flagged)
        self.assertTrue(all(e["status"] == "validated" and e["promotion"] for e in entries if e["default_eligible"]))
        self.assertEqual([r["id"] for r in I.query(entries, defaults_only=True, repo_root=REPO)], flagged)

    def test_schema_matches_the_module(self):
        s = json.loads(SCHEMA.read_text(encoding="utf-8"))
        props = s["properties"]
        self.assertEqual(s["required"], list(I.KEYS))
        self.assertEqual(list(props), list(I.KEYS))
        for key, values in (("kind", I.KINDS), ("stage", I.STAGES), ("status", I.STATUSES),
                            ("automation", I.AUTOMATION), ("cheapest_adequate", I.CHEAPEST)):
            self.assertEqual(props[key]["enum"], list(values), key)
        self.assertEqual(props["evidence"]["items"]["properties"]["kind"]["enum"], list(I.EVIDENCE_KINDS))
        self.assertEqual(props["profiles"]["anyOf"][1]["items"]["enum"], list(I.PROFILES))
        promo = props["promotion"]["anyOf"][1]
        self.assertEqual(promo["required"], list(I.PROMOTION_KEYS))
        self.assertEqual(list(promo["properties"]), list(I.PROMOTION_KEYS))
        self.assertEqual(promo["oneOf"][0]["properties"]["row_kind"]["enum"], list(I.INDEPENDENT_ROW_KINDS))

    def test_readme_lists_the_allow_list_and_the_deny_words(self):
        text = (SKILL / "references" / "intelligence" / "README.md").read_text(encoding="utf-8")
        for kind in I.INDEPENDENT_ROW_KINDS:
            self.assertIn(f"`{kind}`", text)
        for word in I.DENY_WORDS:
            self.assertIn(word, text)

    def test_profiles_are_the_section_profiles(self):
        sections = json.loads((SKILL / "references" / "section-profiles.json").read_text(encoding="utf-8"))
        self.assertEqual(tuple(p["id"] for p in sections["profiles"]), I.PROFILES)


class TestCommands(unittest.TestCase):
    def test_check_on_the_real_ledger(self):
        rc, out, _ = run_cli("intelligence-check")
        self.assertEqual(rc, 0, out)
        self.assertIn("no problem", out)

    def test_check_exits_1_and_lists_problems(self):
        bad = copy.deepcopy(I.load(LEDGER)[:2])
        bad[1]["id"] = bad[0]["id"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ledger.jsonl"
            p.write_text("".join(json.dumps(e) + "\n" for e in bad), encoding="utf-8")
            rc, out, _ = run_cli("intelligence-check", "--ledger", str(p))
        self.assertEqual(rc, 1)
        self.assertIn("is used again", out)

    def test_query_prints_one_compact_line_per_promoted_entry(self):
        rc, out, err = run_cli("intelligence-query", "--stage", "composite", "--defaults-only")
        self.assertEqual(rc, 0, err)
        lines = [json.loads(l) for l in out.splitlines()]
        self.assertTrue(lines)
        full = {e["id"]: e for e in I.load(LEDGER)}
        for rec in lines:
            self.assertEqual(list(rec), list(I.COMPACT))
            e = full[rec["id"]]
            self.assertTrue(e["default_eligible"] and e["promotion"] and e["stage"] == "composite")

    def test_query_refuses_every_query_on_a_ledger_with_a_problem(self):
        bad = entry(3, evidence=[{"path": "evidence.md", "kind": "measurement", "pointer": "nowhere"}])
        for extra in ((), ("--defaults-only",), ("--status", "validated")):
            with self.subTest(extra=extra):
                rc, out, err = cli_query(entry(2), bad, extra=extra)
                self.assertEqual((rc, out), (1, ""))
                self.assertIn("does not occur verbatim", err)

    def test_query_refuses_an_unknown_stage(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(["intelligence-query", "--stage", "lunch"])


if __name__ == "__main__":
    unittest.main()
