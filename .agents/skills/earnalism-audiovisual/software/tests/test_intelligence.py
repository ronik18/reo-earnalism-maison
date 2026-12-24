"""intelligence: the production-intelligence ledger, its checker and its query (eav/intelligence.py).

Each rule has a failing fixture built in a temporary repository; the default rules (findings WSG-01 to WSG-03, the
re-attack C742-01 to C742-03 and WSG-B-01) are attacked through the checker, through `query` and through the CLI. One
test runs the checker on the real ledger. No network, no paid call, nothing written outside the temporary folder."""
import contextlib
import copy
import hashlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from eav import cli, intelligence as I

SKILL = Path(__file__).resolve().parents[2]
REPO = SKILL.parents[1]
INTEL = SKILL / "references" / "intelligence"
LEDGER = INTEL / "ledger.jsonl"
SCHEMA = INTEL / "schema.json"
DSCHEMA = INTEL / "disposition.schema.json"

REVIEW = ("# Review of shot 1\n"
          "Verdict: shot 1 ACCEPTED as built, no open defect.\n"
          "Producer self-report: FAILED, not independently accepted.\n"
          "Shot 2 FIT AFTER FIXES on its cue.\n")
# Codex's outcome phrases (C742-01): hash-bound independent rows that do not accept anything.
REFUSALS = ("The technique was rejected by the reviewer.", "The technique has not been validated by the reviewer.",
            "The technique is unapproved by the reviewer.", "No acceptance has been recorded for the technique.",
            "The reviewer cannot recommend the technique.")
ROWS = [
    {"at": "2026-01-01T00:00Z", "kind": "independent_review", "what": "Independent review of shot 1",
     "outcome": "Shot 1 ACCEPTED as a clip by the reviewer. Shot 2 FIT AFTER FIXES on its cue."},
    {"at": "2026-01-01T00:00Z", "kind": "maker_handback", "what": "Maker hand-back of shot 1",
     "outcome": "Shot 1 ACCEPTED by the maker's own check."},
    {"at": "2026-01-02T00:00Z", "kind": "independent_review", "what": "Independent review of shot 3",
     "outcome": "Shot 3 accepted on the cue, pending a hearing with sound."},
] + [{"at": f"2026-01-0{3 + i}T00:00Z", "kind": "independent_review", "what": f"Independent review {i}",
      "outcome": text} for i, text in enumerate(REFUSALS)]
REFUSAL_ROWS = range(3, 3 + len(REFUSALS))
DECISIONS = "decisions.jsonl"
MIRROR_TEXT = ".agents/skills/earnalism-audiovisual/references/lessons.md"


def row_line(i) -> bytes:
    return json.dumps(ROWS[i]).encode("utf-8")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def row_candidate(i, quote, **kw) -> dict:
    r = ROWS[i]
    p = {"record": DECISIONS, "row_at": r["at"], "row_kind": r["kind"], "row_sha256": sha(row_line(i)),
         "file_sha256": None, "verdict_quote": quote,
         "scope": "Shot 1 as a clip at proof size; sound and the film are not covered."}
    p.update(kw)
    return {k: p[k] for k in I.CANDIDATE_KEYS}


def file_candidate(path, quote, text=REVIEW, **kw) -> dict:
    p = {"record": path, "row_at": None, "row_kind": None, "row_sha256": None,
         "file_sha256": sha(text.encode("utf-8")), "verdict_quote": quote,
         "scope": "Shot 1 as built; sound and the film are not covered."}
    p.update(kw)
    return {k: p[k] for k in I.CANDIDATE_KEYS}


def row_source(i, quote) -> dict:
    r = ROWS[i]
    return {"record": DECISIONS, "row_at": r["at"], "row_kind": r["kind"], "row_sha256": sha(row_line(i)),
            "file_sha256": None, "quote": quote}


def entry(n=1, **kw) -> dict:
    e = {"id": f"PI-{n:04d}", "kind": "technique", "stage": "narration", "profiles": ["all"],
         "learned_on": ["earth-stops"], "statement": "Do the thing.", "applies_when": "When it applies.",
         "status": "validated", "default_eligible": False, "promotion": None, "automation": "none",
         "automation_ref": None,
         "evidence": [{"path": "evidence.md", "kind": "independent_review", "pointer": "section 1"}],
         "cheapest_adequate": "unknown", "cost_note": None, "supersedes": None, "superseded_by": None, "notes": None}
    for k, v in kw.items():
        e[k] = v
    return {k: e[k] for k in I.KEYS if k in e}


def row_evidence(*idx) -> list:
    return [{"path": DECISIONS, "kind": "independent_review", "pointer": f"{ROWS[i]['at']} {ROWS[i]['kind']}"}
            for i in idx]


def candidate_entry(n=1, i=0, quote="Shot 1 ACCEPTED as a clip by the reviewer", **kw) -> dict:
    """An entry carrying hash-bound candidate evidence from row i, and no disposition."""
    kw.setdefault("evidence", row_evidence(i))
    return entry(n, candidate_evidence=[row_candidate(i, quote)], **kw)


def disposition(e, **kw) -> dict:
    d = {"schema": I.DISPOSITION_SCHEMA, "entry_id": e["id"], "claim_sha256": I.claim_sha256(e),
         "verdict": "ACCEPT_DEFAULT",
         "scope": {"applies_to": ["shot 1 as a clip at proof size"], "excludes": ["sound", "the film"],
                   "excludes_none_stated": False},
         "sources": [row_source(0, "Shot 1 ACCEPTED as a clip by the reviewer")],
         "reviewer": {"role": "independent_reviewer", "label": "independent clip reviewer",
                      "independent_of_ledger_maker": True},
         "at": "2026-01-09T00:00Z"}
    d.update(kw)
    return d


def default(n=1, edit=None, raw=None, path=None, recorded=None, **kw):
    """(entry, files): a flagged entry whose promotion names a disposition file. `edit` changes the disposition dict,
    `raw` replaces its bytes, `path` its place and `recorded` the sha256 the entry records."""
    kw.setdefault("evidence", row_evidence(0))
    e = entry(n, default_eligible=True, **kw)
    d = disposition(e)
    if edit:
        edit(d)
    data = raw if raw is not None else json.dumps(d, indent=1).encode("utf-8")
    path = path or f"{I.DISPOSITIONS_DIR}/{e['id']}.json"
    e["promotion"] = {"disposition": path, "sha256": recorded or sha(data)}
    return e, {path: data}


class Repo:
    """A temporary repository: evidence and review files, a decisions log, the skill's and the mirror's reference
    text, one script, a fake eav command and any files given (dispositions)."""

    def __init__(self, files=None, setup=None):
        self.files, self.setup = files or {}, setup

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
        for rel in ("skills/earnalism-audiovisual/references/lessons.md", MIRROR_TEXT):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(REVIEW, encoding="utf-8")
        for rel, data in self.files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(data)
        if self.setup:
            self.setup(root)
        self.root = root
        return root

    def __exit__(self, *a):
        self._tmp.cleanup()


def problems(*entries, setup=None, files=None):
    with Repo(files, setup) as root:
        return I.problems(list(entries), root)


def defaults(*entries, setup=None, files=None):
    with Repo(files, setup) as root:
        return [r["id"] for r in I.query(list(entries), defaults_only=True, repo_root=root)]


def run_cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = cli.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


def cli_query(*entries, setup=None, files=None, extra=("--defaults-only",)):
    """intelligence-query on a ledger written inside a fixture repository."""
    with Repo(files, setup) as root:
        ledger = root / "ledger.jsonl"
        ledger.write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8")
        return run_cli("intelligence-query", "--ledger", str(ledger), "--stage", "narration", *extra)


class Case(unittest.TestCase):
    def assertProblem(self, found, fragment):
        self.assertTrue(any(fragment in p for p in found), f"{fragment!r} not in {found}")

    def assertNoDefault(self, e, files=None, fragment=None):
        """Not a default by the checker, by query and by the command (which refuses the ledger)."""
        found = problems(e, files=files)
        self.assertTrue(found)
        if fragment:
            self.assertProblem(found, fragment)
        self.assertEqual(defaults(e, files=files), [])
        rc, out, err = cli_query(e, files=files)
        self.assertEqual((rc, out), (1, ""), err)
        if fragment:
            self.assertIn(fragment, err)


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
        e = candidate_entry()
        e = {k: e[k] for k in e if k != "candidate_evidence"} | {"candidate_evidence": e["candidate_evidence"]}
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
    """Every evidence, candidate, disposition and source path: normal form, spelled as listed, inside, no symlink."""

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
            e = entry(evidence=[{"path": "alias.md", "kind": "independent_review", "pointer": "# Review"}],
                      candidate_evidence=[file_candidate("alias.md", "shot 1 ACCEPTED as built, no open defect")])
            self.assertProblem(problems(e, setup=links), "symlink")

    def test_dot_slash_cannot_dodge_the_skill_text_rule(self):
        path = "./skills/earnalism-audiovisual/references/lessons.md"
        e = entry(evidence=[{"path": path, "kind": "independent_review", "pointer": "# Review"}],
                  candidate_evidence=[file_candidate(path, "shot 1 ACCEPTED as built, no open defect")])
        self.assertProblem(problems(e), "normal form")

    def test_case_alias_is_refused_by_the_listing_walk(self):
        """C742-02, proven on a case-sensitive host: the listing has `skills`, the caller asks for `Skills`, and an
        exists stub says the file is there (as a case-insensitive filesystem would)."""
        alias = "Skills/earnalism-audiovisual/references/lessons.md"
        asked = []

        def listing(d):
            asked.append(Path(d).name)
            return os.listdir(d)
        with Repo() as root:
            repo = I._Repo(root, listdir=listing, exists=lambda p: True)
            self.assertIn("skills", os.listdir(root))
            rel, why = repo.norm(alias)
            self.assertIsNone(rel)
            self.assertIn("not spelled as the directory listing spells it", why)
            self.assertTrue(asked)
            self.assertEqual(repo.norm("skills/earnalism-audiovisual/references/lessons.md")[1], None)
            e = entry(evidence=[{"path": alias, "kind": "independent_review", "pointer": "# Review"}],
                      candidate_evidence=[file_candidate(alias, "shot 1 ACCEPTED as built, no open defect")])
            found = I.problems([e], root, _repo=repo)
            self.assertTrue(any("not spelled" in p for p in found), found)
            d, files = default(evidence=[{"path": alias, "kind": "independent_review", "pointer": "# Review"}],
                               edit=lambda x: x.update(sources=[{"record": alias, "row_at": None, "row_kind": None,
                                                                 "row_sha256": None,
                                                                 "file_sha256": sha(REVIEW.encode()),
                                                                 "quote": "shot 1 ACCEPTED as built"}]))
            for rel_, data in files.items():
                (root / rel_).parent.mkdir(parents=True, exist_ok=True)
                (root / rel_).write_bytes(data)
            self.assertEqual(I.query([d], defaults_only=True, _repo=repo), [])
            self.assertTrue(any("not spelled" in p for p in I.problems([d], root, _repo=repo)))

    def test_skill_text_test_is_casefolded_and_covers_the_mirror(self):
        for rel in ("skills/earnalism-audiovisual/references/lessons.md", MIRROR_TEXT,
                    "SKILLS/Earnalism-Audiovisual/References/x.md", ".Agents/skills/earnalism-audiovisual/REFERENCES/y"):
            with self.subTest(rel=rel):
                self.assertTrue(I.is_skill_text(rel))
        self.assertFalse(I.is_skill_text("docs/review.md"))
        ev = [{"path": MIRROR_TEXT, "kind": "independent_review", "pointer": "# Review"}]
        e = entry(evidence=ev, candidate_evidence=[file_candidate(MIRROR_TEXT, "shot 1 ACCEPTED as built")])
        self.assertProblem(problems(e), "one of the skill's own texts")
        src = {"record": MIRROR_TEXT, "row_at": None, "row_kind": None, "row_sha256": None,
               "file_sha256": sha(REVIEW.encode()), "quote": "shot 1 ACCEPTED as built"}
        d, files = default(evidence=ev, edit=lambda x: x.update(sources=[src]))
        self.assertNoDefault(d, files, "one of the skill's own texts")


class TestPointers(Case):
    """Every pointer must resolve, default or not."""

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


class TestCandidates(Case):
    """Candidate evidence is verified like any source and never makes a default (C742-01)."""

    def test_a_sound_candidate_passes_but_is_not_a_default(self):
        for e in (candidate_entry(),
                  entry(evidence=[{"path": "review.md", "kind": "independent_review", "pointer": "# Review"}],
                        candidate_evidence=[file_candidate("review.md", "shot 1 ACCEPTED as built, no open defect")])):
            with self.subTest(record=e["candidate_evidence"][0]["record"]):
                self.assertEqual(problems(e), [])
                self.assertEqual(defaults(e), [])
                rc, out, err = cli_query(e)
                self.assertEqual((rc, out), (0, ""))
                self.assertEqual(err.strip(), I.NO_DEFAULT)

    def test_a_flagged_entry_with_a_clean_hash_bound_row_and_no_disposition_is_not_a_default(self):
        """The absence of bad words is not an acceptance."""
        e = candidate_entry(default_eligible=True)
        self.assertNoDefault(e, fragment="needs a promotion naming a typed independent disposition")

    def test_codex_refusal_rows_never_promote(self):
        for i in REFUSAL_ROWS:
            quote = ROWS[i]["outcome"].rstrip(".")
            with self.subTest(outcome=ROWS[i]["outcome"]):
                e = candidate_entry(i=i, quote=quote)
                self.assertProblem(problems(e), "words of non-acceptance")
                self.assertEqual(defaults(e), [])
                self.assertNoDefault(candidate_entry(i=i, quote=quote, default_eligible=True),
                                     fragment="words of non-acceptance")

    def test_deny_words_in_the_quote_or_its_sentence(self):
        e = entry(evidence=[{"path": "review.md", "kind": "independent_review", "pointer": "# Review"}],
                  candidate_evidence=[file_candidate("review.md", "Shot 2 FIT AFTER FIXES on its cue.")])
        self.assertProblem(problems(e), "AFTER FIXES")
        e["candidate_evidence"] = [file_candidate("review.md", "not independently accepted")]
        self.assertProblem(problems(e), "self-report")
        self.assertProblem(problems(candidate_entry(i=2, quote="Shot 3 accepted on the cue")), "pending")

    def test_the_quote_must_occur_verbatim_and_the_kind_be_a_reviewers(self):
        self.assertProblem(problems(candidate_entry(quote="Shot 1 ACCEPTED without reservation")),
                           "does not occur verbatim in the row's outcome")
        self.assertProblem(problems(candidate_entry(quote="ACCEPTED")), "at least 3 words")
        self.assertProblem(problems(candidate_entry(i=1, quote="Shot 1 ACCEPTED by the maker's own check")),
                           "is not an independent reviewer's kind")

    def test_a_record_changed_after_binding_is_a_problem(self):
        def edit_row(root):
            changed = dict(ROWS[0], outcome=ROWS[0]["outcome"] + " Amended.")
            lines = [json.dumps(changed).encode("utf-8")] + [row_line(i) for i in range(1, len(ROWS))]
            (root / DECISIONS).write_bytes(b"\n".join(lines) + b"\n")

        def edit_file(root):
            (root / "review.md").write_text(REVIEW + "A later line.\n", encoding="utf-8")
        self.assertProblem(problems(candidate_entry(), setup=edit_row), "changed after binding, or never existed")
        e = entry(evidence=[{"path": "review.md", "kind": "independent_review", "pointer": "# Review"}],
                  candidate_evidence=[file_candidate("review.md", "shot 1 ACCEPTED as built")])
        self.assertProblem(problems(e, setup=edit_file), "changed after binding (sha256 differs)")

    def test_candidate_shape(self):
        e = candidate_entry()
        e["candidate_evidence"] = []
        self.assertProblem(problems(e), "non-empty list when present")
        e = candidate_entry()
        e["candidate_evidence"][0]["scope"] = "One. Two."
        self.assertProblem(problems(e), "scope must be one sentence")
        e = candidate_entry()
        e["candidate_evidence"][0] = {k: v for k, v in e["candidate_evidence"][0].items() if k != "scope"}
        self.assertProblem(problems(e), "must have exactly the keys")
        e = candidate_entry(evidence=[{"path": "evidence.md", "kind": "independent_review", "pointer": "section 1"}])
        self.assertProblem(problems(e), "is not among the entry's evidence")


class TestDisposition(Case):
    """A default needs a typed ACCEPT_DEFAULT disposition bound to the claim (C742-01, C742-03)."""

    def test_a_valid_disposition_is_a_default_with_its_scope_and_provenance(self):
        e, files = default()
        self.assertEqual(problems(e, files=files), [])
        with Repo(files) as root:
            recs = I.query([e], defaults_only=True, repo_root=root)
        self.assertEqual([r["id"] for r in recs], ["PI-0001"])
        rc, out, err = cli_query(e, files=files)
        self.assertEqual((rc, err), (0, ""))
        (rec,) = [json.loads(line) for line in out.splitlines()]
        self.assertEqual(list(rec), list(I.COMPACT))
        self.assertIs(rec["default_eligible"], True)
        self.assertEqual(rec["scope"], {"applies_to": ["shot 1 as a clip at proof size"],
                                        "excludes": ["sound", "the film"]})
        path = f"{I.DISPOSITIONS_DIR}/PI-0001.json"
        self.assertEqual(rec["provenance"], {
            "disposition": path, "sha256": sha(files[path]),
            "sources": [{"record": DECISIONS, "row_at": ROWS[0]["at"], "sha256": sha(row_line(0))}]})

    def test_a_non_default_record_says_so(self):
        rc, out, err = cli_query(entry(), extra=())
        (rec,) = [json.loads(line) for line in out.splitlines()]
        self.assertEqual((rec["default_eligible"], rec["scope"], rec["provenance"]), (False, None, None))

    def test_verdicts_other_than_accept_default(self):
        for verdict, fragment in (("HOLD", "only ACCEPT_DEFAULT makes a default"),
                                  ("REJECT", "only ACCEPT_DEFAULT makes a default"),
                                  ("ACCEPT", "is not one of ACCEPT_DEFAULT, HOLD, REJECT"),
                                  (None, "is not one of")):
            with self.subTest(verdict=verdict):
                e, files = default(edit=lambda d: d.update(verdict=verdict))
                self.assertNoDefault(e, files, fragment)

    def test_missing_field_or_unreadable_file(self):
        e, files = default(edit=lambda d: d.pop("at"))
        self.assertNoDefault(e, files, "must have exactly the keys")
        e, files = default(raw=b"{not json")
        self.assertNoDefault(e, files, "is not a JSON object")
        e, files = default(edit=lambda d: d["scope"].pop("excludes_none_stated"))
        self.assertNoDefault(e, files, "scope must have exactly the keys")

    def test_reviewer_must_be_independent_and_typed(self):
        e, files = default(edit=lambda d: d["reviewer"].update(independent_of_ledger_maker=False))
        self.assertNoDefault(e, files, "independent_of_ledger_maker must be true")
        e, files = default(edit=lambda d: d["reviewer"].update(independent_of_ledger_maker="true"))
        self.assertNoDefault(e, files, "independent_of_ledger_maker must be true")
        e, files = default(edit=lambda d: d["reviewer"].update(role="maker"))
        self.assertNoDefault(e, files, "reviewer role 'maker'")

    def test_a_claim_edited_after_the_disposition_voids_it(self):
        e, files = default()
        e["statement"] = "Do the thing on every shot."
        self.assertNoDefault(e, files, "claim_sha256 does not match")
        e, files = default()
        e["applies_when"] = "Always."
        self.assertNoDefault(e, files, "claim_sha256 does not match")

    def test_a_changed_disposition_file_is_refused(self):
        e, files = default()
        path = next(iter(files))
        files = {path: files[path].replace(b"proof size", b"any size")}
        self.assertNoDefault(e, files, "changed after the promotion recorded it")

    def test_a_disposition_outside_the_dispositions_folder(self):
        e, files = default(path="disposition.json")
        self.assertNoDefault(e, files, "one file per entry in the dispositions folder")
        e, files = default(path=f"{I.DISPOSITIONS_DIR}/PI-0002.json")
        self.assertNoDefault(e, files, "one file per entry in the dispositions folder")
        e, files = default(edit=lambda d: d.update(entry_id="PI-0002"))
        self.assertNoDefault(e, files, "entry_id 'PI-0002' is not PI-0001")

    def test_a_source_quote_holding_a_refusal_phrase(self):
        for i in REFUSAL_ROWS:
            with self.subTest(outcome=ROWS[i]["outcome"]):
                e, files = default(evidence=row_evidence(0, i),
                                   edit=lambda d, i=i: d.update(sources=[row_source(i, ROWS[i]["outcome"])]))
                self.assertNoDefault(e, files, "words of non-acceptance")
        e, files = default(evidence=row_evidence(2),
                           edit=lambda d: d.update(sources=[row_source(2, "Shot 3 accepted on the cue")]))
        self.assertNoDefault(e, files, "pending")

    def test_scope_and_sources_are_typed(self):
        e, files = default(edit=lambda d: d["scope"].update(excludes=[]))
        self.assertNoDefault(e, files, "excludes may be empty only with excludes_none_stated true")
        e, files = default(edit=lambda d: d["scope"].update(excludes=[], excludes_none_stated=True))
        self.assertEqual(problems(e, files=files), [])
        e, files = default(edit=lambda d: d["scope"].update(applies_to=[]))
        self.assertNoDefault(e, files, "applies_to must be a non-empty list")
        e, files = default(edit=lambda d: d.update(sources=[]))
        self.assertNoDefault(e, files, "sources must be a non-empty list")
        e, files = default(edit=lambda d: d.update(sources=[row_source(1, "Shot 1 ACCEPTED by the maker's own")]),
                           evidence=row_evidence(0, 1))
        self.assertNoDefault(e, files, "is not an independent reviewer's kind")
        e, files = default(edit=lambda d: d.update(at="yesterday"))
        self.assertNoDefault(e, files, "at must be a UTC time")
        e, files = default(edit=lambda d: d.update(schema="eav.intelligence-disposition/2"))
        self.assertNoDefault(e, files, "schema must be")

    def test_the_flag_needs_a_validated_entry_and_a_promotion_needs_the_flag(self):
        for status, kind in (("failed", "failed_attempt"), ("proposed", "decision")):
            with self.subTest(status=status):
                e, files = default(status=status)
                e["evidence"].append({"path": "evidence.md", "kind": kind, "pointer": "section 1"})
                self.assertNoDefault(e, files, f"a {status} entry is never default_eligible")
        e, files = default()
        e["default_eligible"] = False
        self.assertProblem(problems(e, files=files), "only recorded on a default_eligible entry")
        e, files = default()
        e["promotion"] = {"disposition": e["promotion"]["disposition"]}
        self.assertNoDefault(e, files, "promotion must have exactly the keys")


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

    def test_the_flag_alone_never_reports_a_default(self):
        flagged = [dict(e, default_eligible=True) for e in self.ENTRIES]   # flag true, no promotion, any status
        good, files = default(7, stage="sound")
        with Repo(files) as root:
            self.assertEqual(I.query(flagged, stage="sound", defaults_only=True, repo_root=root), [])
            recs = I.query(flagged + [good], stage="sound", repo_root=root)
            self.assertEqual([(r["id"], r["default_eligible"]) for r in recs],
                             [("PI-0001", False), ("PI-0002", False), ("PI-0003", False), ("PI-0005", False),
                              ("PI-0007", True)])
            self.assertEqual(I.defaults(flagged + [good], root), ["PI-0007"])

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
    def test_real_ledger_evidence_is_tracked(self):
        """A cited file that is only on this disk passes here and fails in a fresh checkout (PI-0226)."""
        got = subprocess.run(["git", "-C", str(REPO), "ls-files"], capture_output=True, text=True)
        if got.returncode or not got.stdout:
            self.skipTest("not a git checkout")
        tracked = set(got.stdout.splitlines())
        rows = [json.loads(line) for line in (SKILL / "references/intelligence/ledger.jsonl").read_text("utf-8").splitlines()]
        self.assertEqual([(r["id"], e["path"]) for r in rows for e in r["evidence"] if e["path"] not in tracked], [])

    def test_real_ledger_has_no_problem_and_zero_defaults(self):
        entries = I.load(LEDGER)
        self.assertGreaterEqual(len(entries), 100)
        self.assertEqual(I.problems(entries, REPO), [])
        self.assertTrue(any(e["status"] == "failed" for e in entries))
        self.assertEqual([e["id"] for e in entries if e["default_eligible"] or e["promotion"]], [])
        self.assertEqual(I.query(entries, defaults_only=True, repo_root=REPO), [])
        self.assertTrue(any(e.get("candidate_evidence") for e in entries))

    def test_schema_matches_the_module(self):
        s = json.loads(SCHEMA.read_text(encoding="utf-8"))
        props = s["properties"]
        self.assertEqual(list(props), list(I.KEYS))
        self.assertEqual(s["required"], [k for k in I.KEYS if k not in I.OPTIONAL_KEYS])
        for key, values in (("kind", I.KINDS), ("stage", I.STAGES), ("status", I.STATUSES),
                            ("automation", I.AUTOMATION), ("cheapest_adequate", I.CHEAPEST)):
            self.assertEqual(props[key]["enum"], list(values), key)
        self.assertEqual(props["evidence"]["items"]["properties"]["kind"]["enum"], list(I.EVIDENCE_KINDS))
        self.assertEqual(props["profiles"]["anyOf"][1]["items"]["enum"], list(I.PROFILES))
        promo = props["promotion"]["anyOf"][1]
        self.assertEqual(promo["required"], list(I.PROMOTION_KEYS))
        self.assertEqual(list(promo["properties"]), list(I.PROMOTION_KEYS))
        self.assertIn(I.DISPOSITIONS_DIR, promo["properties"]["disposition"]["pattern"])
        cand = props["candidate_evidence"]["items"]
        self.assertEqual(cand["required"], list(I.CANDIDATE_KEYS))
        self.assertEqual(list(cand["properties"]), list(I.CANDIDATE_KEYS))
        self.assertEqual(cand["oneOf"][0]["properties"]["row_kind"]["enum"], list(I.INDEPENDENT_ROW_KINDS))

    def test_disposition_schema_matches_the_module(self):
        d = json.loads(DSCHEMA.read_text(encoding="utf-8"))
        p = d["properties"]
        self.assertEqual(d["required"], list(I.DISPOSITION_KEYS))
        self.assertEqual(list(p), list(I.DISPOSITION_KEYS))
        self.assertEqual(p["schema"]["const"], I.DISPOSITION_SCHEMA)
        self.assertEqual(p["verdict"]["enum"], list(I.VERDICTS))
        self.assertEqual(p["scope"]["required"], list(I.SCOPE_KEYS))
        self.assertEqual(p["sources"]["items"]["required"], list(I.SOURCE_KEYS))
        self.assertEqual(p["sources"]["items"]["properties"]["row_kind"]["anyOf"][1]["enum"],
                         list(I.INDEPENDENT_ROW_KINDS))
        self.assertEqual(p["reviewer"]["required"], list(I.REVIEWER_KEYS))
        self.assertEqual(p["reviewer"]["properties"]["role"]["enum"], list(I.REVIEWER_ROLES))
        self.assertIs(p["reviewer"]["properties"]["independent_of_ledger_maker"]["const"], True)

    def test_readme_lists_the_enums_the_row_kinds_and_the_refusal_words(self):
        text = " ".join((INTEL / "README.md").read_text(encoding="utf-8").split())
        for word in (I.INDEPENDENT_ROW_KINDS + I.VERDICTS + I.REVIEWER_ROLES + I.DISPOSITION_KEYS + I.SCOPE_KEYS
                     + I.SOURCE_KEYS + I.REVIEWER_KEYS + (I.DISPOSITION_SCHEMA,)):
            self.assertIn(f"`{word}`", text)
        for word in I.DENY_WORDS:
            self.assertIn(word, text)
        self.assertIn("Metadata cannot authenticate who the reviewer was", text)
        self.assertIn("zero defaults", text)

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

    def test_defaults_only_on_the_real_ledger_says_there_is_none(self):
        rc, out, err = run_cli("intelligence-query", "--stage", "composite", "--defaults-only")
        self.assertEqual((rc, out, err), (0, "", I.NO_DEFAULT + "\n"))

    def test_query_prints_compact_records_with_the_verified_answer(self):
        rc, out, err = run_cli("intelligence-query", "--stage", "composite")
        self.assertEqual((rc, err), (0, ""))
        lines = [json.loads(line) for line in out.splitlines()]
        self.assertTrue(lines)
        for rec in lines:
            self.assertEqual(list(rec), list(I.COMPACT))
            self.assertEqual((rec["default_eligible"], rec["scope"], rec["provenance"]), (False, None, None))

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
