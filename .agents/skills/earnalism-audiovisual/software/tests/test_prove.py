"""prove: the production acceptance protocol (PROVE) and the publication measurement plan (MEASURE).

Every test works in a temporary folder with generic fixture names; nothing under production/ is read or written and no
network, GPU or paid call is made."""
import contextlib
import copy
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import cli, indreview, prove, sections

NOW = "2026-12-16T10:00:00Z"
LATER = "2026-12-16T11:30:00Z"
OWNER = "Accepted as the acceptance copy after watching the whole master."


def sha(n) -> str:
    return f"{n:064x}"


def contract() -> dict:
    """A valid unfrozen contract v1 for a made-up title: two mandatory requirements, one hypothesis, one rejection."""
    doc = prove.skeleton("sample-title", "A four-minute film of the sample story for adult readers")
    doc["audience"] = {"who": "adult readers of short fiction"}
    doc["promise"] = "The whole story, told once, with nothing invented."
    doc["journey"] = ["hook", "turn", "ending"]
    doc["requirements"] = [
        {"id": "R-fact-1", "area": "fact", "text": "Every stated fact is in the source text.", "kind": "objective",
         "mandatory": True, "threshold": "0 unsupported claims", "procedure": "claims audit against the source"},
        {"id": "R-visual-1", "area": "visual", "text": "No frame shows a malformed hand.", "kind": "subjective",
         "mandatory": True, "threshold": "0 frames", "procedure": "contact sheet of every shot, read at full size"},
        {"id": "R-aud-1", "area": "audience", "text": "Viewers stay past the first 30 seconds.", "kind": "hypothesis",
         "mandatory": False, "threshold": "", "procedure": ""},
    ]
    doc["rejection_criteria"] = [{"id": "X-watermark", "text": "A visible watermark in any frame."}]
    doc["scenes"] = [{"scene": "s001", "expectation": "The street at dusk.", "must_show": ["the lamp"],
                      "must_not_show": ["overhead wires"]}]
    doc["budget"] = {"iterations_max": 3, "colab_cu_max": 100, "modal_usd_max": 10, "hosted_credits_max": 0,
                     "wall_hours_max": 24}
    return doc


def put_contract(root, doc) -> Path:
    path = prove.contract_path(root, doc["version"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def edit_contract(root, version, change) -> None:
    """Edit a contract file on disk the way a hand would, leaving its frozen block as it is."""
    path = prove.contract_path(root, version)
    doc = json.loads(path.read_text(encoding="utf-8"))
    change(doc)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def all_scores(value) -> dict:
    return {d[0]: value for d in prove.DEFAULT_DIMENSIONS}


DIMENSIONS = [d[0] for d in prove.DEFAULT_DIMENSIONS]
# The cumulative spend a version is registered with: a budget figure with no recorded spend holds the verdict.
SPENT = {"colab_cu": 0, "modal_usd": 0, "hosted_credits": 0, "wall_hours": 0}
DEVIATION = {"id": "D-01", "unit": "s001-t01", "edition": "the old house", "spoken": "the old houses",
             "approved_by": "owner", "approved_at": "2026-12-12", "evidence": "decisions.jsonl 2026-12-12 item a"}
DEVIATION_2 = {"id": "D-02", "expected": "was it not?", "actual": "was it not, then?", "approved_by": "owner",
               "approved_at": "2026-12-12", "evidence": "decisions.jsonl 2026-12-12 item e"}


def contract_with_deviations() -> dict:
    doc = contract()
    doc["requirements"][0]["approved_deviations"] = [dict(DEVIATION), dict(DEVIATION_2)]
    return doc
INSPECTED = {"frames": 120, "audio_heard": True, "full_master": True, "not_inspected": []}
DEAF = {"frames": 120, "audio_heard": False, "full_master": True, "not_inspected": ["audio"]}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "title"
        self.root.mkdir()

    def refused(self, match, fn, *a, **kw):
        with self.assertRaises(prove.Refused) as caught:
            fn(*a, **kw)
        self.assertIn(match, str(caught.exception))

    def frozen(self, doc=None) -> dict:
        """Contract v1 frozen and film v1 registered under it."""
        put_contract(self.root, doc or contract())
        prove.freeze(self.root, 1, "root", NOW)
        prove.register_version(self.root, "v1", sha(1), by="root", duration_s=240.0, spend=SPENT, now=NOW)
        return prove.load_contract(self.root, 1)

    def evidence(self, rel="review/sheet-v1.png") -> str:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"evidence")
        return rel

    def accept_everything(self, version="v1", score=9.5, scores=None, inspected=None, independent=True,
                          negative=False) -> None:
        """Every mandatory requirement and the rejection criterion PASS, every gate satisfied, one review."""
        ev = self.evidence(f"review/sheet-{version}.png")
        for n, rid in enumerate(("R-fact-1", "R-visual-1", "X-watermark"), 1):
            prove.record_test(self.root, f"T-{n}", rid, version, "none found", "none found", ev, "PASS", "root",
                              negative=negative, now=NOW)
        for gate in prove.load_contract(self.root)["gates"]:
            prove.record_gate(self.root, gate["id"], version, True, ev, "root",
                              owner_quote=OWNER if gate["owner_only"] else None, now=NOW)
        prove.record_score(self.root, version, "reviewer-a", scores or all_scores(score), dict(inspected or INSPECTED),
                           independent=independent, now=NOW)


class ContractTests(Base):
    def test_skeleton_carries_the_defaults_and_needs_requirements(self):
        doc = prove.skeleton("sample-title", "a film")
        self.assertEqual(doc["schema"], "eav.prove-contract/1")
        self.assertEqual((doc["version"], doc["frozen"], doc["scorecard"]["threshold"]), (1, None, 90))
        self.assertEqual(sum(d["weight"] for d in doc["scorecard"]["dimensions"]), 100)
        self.assertEqual([d["id"] for d in doc["scorecard"]["dimensions"]],
                         ["story", "hook", "visual", "fact", "audio", "animation", "originality", "accessibility",
                          "platform", "ending"])
        self.assertEqual([g["id"] for g in doc["gates"] if g["owner_only"]], ["human"])
        self.assertEqual(len(doc["gates"]), 7)
        self.assertEqual(len(prove.AREAS), 15)
        self.assertEqual(prove.validate_contract(doc), ["the contract has no requirement"])
        self.assertEqual(prove.validate_contract(contract()), [])

    def test_weights_must_be_positive_and_sum_to_100(self):
        doc = contract()
        doc["scorecard"]["dimensions"][0]["weight"] = 14
        self.assertIn("scorecard weights sum to 99, not 100", prove.validate_contract(doc))
        doc["scorecard"]["dimensions"][0]["weight"] = 0
        self.assertTrue(any("dimension story: weight must be a positive number" in p for p in prove.validate_contract(doc)))

    def test_a_hypothesis_is_never_mandatory(self):
        doc = contract()
        doc["requirements"][2]["mandatory"] = True
        doc["requirements"][2].update(threshold="70% retention", procedure="read the retention graph")
        self.assertEqual(prove.validate_contract(doc),
                         ["requirement R-aud-1: a hypothesis is not verified and cannot be mandatory"])

    def test_a_mandatory_requirement_needs_threshold_and_procedure(self):
        doc = contract()
        doc["requirements"][0]["threshold"] = " "
        doc["requirements"][1]["procedure"] = ""
        problems = prove.validate_contract(doc)
        self.assertIn("requirement R-fact-1: a mandatory requirement needs a threshold", problems)
        self.assertIn("requirement R-visual-1: a mandatory requirement needs a procedure", problems)

    def test_ids_are_unique_and_well_formed(self):
        doc = contract()
        doc["requirements"].append(dict(doc["requirements"][0]))
        doc["requirements"][1]["id"] = "visual one"
        doc["rejection_criteria"].append({"id": "R-wrong", "text": "x"})
        doc["gates"].append(dict(doc["gates"][0]))
        problems = prove.validate_contract(doc)
        self.assertIn("requirement id R-fact-1 is used twice", problems)
        self.assertIn("requirement id 'visual one' is not of the form R-<name>", problems)
        self.assertIn("rejection criterion id 'R-wrong' is not of the form X-<name>", problems)
        self.assertIn("gate id fact is used twice", problems)

    def test_area_kind_budget_and_gates_are_checked(self):
        doc = contract()
        doc["requirements"][0]["area"] = "marketing"
        doc["requirements"][1]["kind"] = "wish"
        doc["budget"]["modal_usd_max"] = -1
        doc["budget"]["iterations_max"] = 0
        doc["gates"] = []
        problems = prove.validate_contract(doc)
        self.assertTrue(any(p.startswith("requirement R-fact-1: area 'marketing' is not one of") for p in problems))
        self.assertTrue(any(p.startswith("requirement R-visual-1: kind 'wish' is not one of") for p in problems))
        self.assertIn("budget modal_usd_max must be a number that is not negative", problems)
        self.assertIn("budget iterations_max must be a whole number of at least 1", problems)
        self.assertIn("the contract has no gate", problems)

    def test_notes_and_supersedes_are_optional_and_an_unknown_key_is_a_problem(self):
        doc = contract()
        doc["notes"] = ["Version 1 of the film was made before this contract was written."]
        self.assertEqual(prove.validate_contract(doc), [])
        doc["notes"] = "one string"
        self.assertEqual(prove.validate_contract(doc), ["notes must be a list of strings"])
        doc = contract()
        doc["treshold"] = 90
        doc["Budget"] = {}
        self.assertEqual(prove.validate_contract(doc), ["unknown top-level key 'Budget'", "unknown top-level key 'treshold'"])
        doc = contract()
        doc["version"] = 2
        doc["supersedes"] = {"version": 1, "sha256": sha(7), "reason": "tighter", "by": "root", "at": NOW}
        self.assertEqual(prove.validate_contract(doc), [])
        doc["supersedes"]["version"] = 5
        self.assertEqual(prove.validate_contract(doc), ["supersedes must name contract v1, the version before v2"])

    def test_a_requirement_may_list_owner_approved_deviations(self):
        doc = contract_with_deviations()
        self.assertEqual(prove.validate_contract(doc), [])
        self.assertEqual(prove.approved_deviations(doc["requirements"][0]), ["D-01", "D-02"])
        self.assertEqual(prove.approved_deviations(doc["requirements"][1]), [])
        first = doc["requirements"][0]["approved_deviations"][0]
        first.update(approved_by="root", note="agreed in chat")
        doc["requirements"][0]["approved_deviations"][1]["id"] = "D-01"
        self.assertEqual(prove.validate_contract(doc), [
            "requirement R-fact-1: approved deviation id D-01 is used twice",
            "requirement R-fact-1: approved deviation D-01: unknown key 'note'",
            "requirement R-fact-1: approved deviation D-01: approved_by must be \"owner\", not 'root'"])
        doc = contract_with_deviations()
        doc["requirements"][0]["approved_deviations"] = [{"edition": "a", "spoken": "b", "approved_at": "2026-12-12"}]
        self.assertEqual(prove.validate_contract(doc), [
            "requirement R-fact-1: an approved deviation has no id",
            "requirement R-fact-1: approved deviation None: approved_by must be \"owner\", not None",
            "requirement R-fact-1: approved deviation None: the evidence of the approval is empty"])
        doc = contract()
        doc["requirements"][0]["treshold"] = "0"
        self.assertEqual(prove.validate_contract(doc), ["requirement R-fact-1: unknown key 'treshold'"])

    def test_a_deviation_not_approved_by_the_owner_cannot_be_frozen(self):
        doc = contract_with_deviations()
        doc["requirements"][0]["approved_deviations"][1]["approved_by"] = "reviewer-a"
        put_contract(self.root, doc)
        self.refused("approved deviation D-02: approved_by must be \"owner\", not 'reviewer-a'", prove.freeze, self.root,
                     1, "root", NOW)
        self.assertIsNone(prove.load_contract(self.root, 1)["frozen"])

    def test_the_digest_changes_when_the_approved_deviations_change(self):
        plain, listed, other = contract(), contract_with_deviations(), contract_with_deviations()
        other["requirements"][0]["approved_deviations"][1]["actual"] = "was it not, though?"
        digests = {prove.contract_sha256(d) for d in (plain, listed, other)}
        self.assertEqual(len(digests), 3)
        self.frozen(contract_with_deviations())                      # the list is closed at the freeze
        edit_contract(self.root, 1, lambda d: d["requirements"][0]["approved_deviations"].append(
            dict(DEVIATION, id="D-03", spoken="the older houses")))
        self.assertEqual(prove.check_frozen(self.root, 1), ["contract v1 changed after it was frozen"])
        self.refused("contract v1 changed after it was frozen", prove.record_test, self.root, "T-1", "R-fact-1", "v1",
                     "e", "a", "seen in the caption file", "PASS", "root", deviations=["D-03"])

    def test_the_hash_is_of_the_canonical_document_without_its_frozen_block(self):
        doc = contract()
        body = {k: v for k, v in doc.items() if k != "frozen"}
        want = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
                                         ensure_ascii=False).encode("utf-8")).hexdigest()
        self.assertEqual(prove.contract_sha256(doc), want)
        doc["frozen"] = {"at": NOW, "by": "root", "sha256": want}
        self.assertEqual(prove.contract_sha256(doc), want)
        doc["promise"] += " "
        self.assertNotEqual(prove.contract_sha256(doc), want)

    def test_freeze_writes_the_block_once_and_refuses_an_invalid_contract(self):
        bad = contract()
        bad["scorecard"]["dimensions"][0]["weight"] = 1
        put_contract(self.root, bad)
        self.refused("scorecard weights sum to 86, not 100", prove.freeze, self.root, 1, "root", NOW)
        self.assertIsNone(prove.load_contract(self.root, 1)["frozen"])
        prove.contract_path(self.root, 1).unlink()
        put_contract(self.root, contract())
        self.assertEqual(prove.check_frozen(self.root, 1), ["contract v1 is not frozen"])
        doc = prove.freeze(self.root, 1, "root", NOW)
        self.assertEqual(doc["frozen"], {"at": NOW, "by": "root", "sha256": prove.contract_sha256(contract())})
        self.assertEqual(prove.load_contract(self.root, 1), doc)
        self.assertEqual(prove.check_frozen(self.root, 1), [])
        self.refused("contract v1 is frozen already", prove.freeze, self.root, 1, "root", LATER)

    def test_a_frozen_contract_edited_afterwards_is_reported(self):
        self.frozen()
        edit_contract(self.root, 1, lambda d: d["scorecard"].update(threshold=60))
        self.assertEqual(prove.check_frozen(self.root, 1), ["contract v1 changed after it was frozen"])
        self.refused("contract v1 changed after it was frozen", prove.governing, self.root)


class RefreezeTests(Base):
    """A frozen contract is frozen once. Taking its "frozen" block out by hand does not open it for a second freeze,
    and each film version carries the sha256 of the contract it was registered under (review of 16 Dec 2026)."""

    def unfreeze(self, version=1, change=None) -> None:
        def by_hand(d):
            d["frozen"] = None
            if change:
                change(d)
        edit_contract(self.root, version, by_hand)

    def test_a_contract_a_film_is_registered_under_is_not_frozen_again(self):
        self.frozen()
        self.accept_everything(score=5.0)
        self.assertEqual(prove.verdict(self.root, "v1")["reasons"], ["median weighted score 50 is below the threshold 90"])
        self.unfreeze(change=lambda d: d["scorecard"].update(threshold=10))
        self.refused("film v1 is registered under it", prove.freeze, self.root, 1, "root", LATER)
        self.refused("contract v1 cannot be frozen again", prove.freeze, self.root, 1, "root", LATER,
                     owner_quote="Lower it to 10.")                # the owner's words go with a new version, not this
        self.assertIsNone(prove.load_contract(self.root, 1)["frozen"])
        self.refused("no frozen contract", prove.verdict, self.root, "v1")

    def test_a_failing_requirement_is_not_dropped_by_a_second_freeze(self):
        self.frozen()
        self.accept_everything()
        prove.record_test(self.root, "T-2", "R-visual-1", "v1", "0 frames", "3 frames", self.evidence(), "FAIL", "root", now=LATER)
        self.assertEqual(prove.verdict(self.root, "v1")["verdict"], "REJECTED")
        self.unfreeze(change=lambda d: d["requirements"].pop(1))
        self.refused("contract v1 cannot be frozen again", prove.freeze, self.root, 1, "root", LATER)
        self.refused("no frozen contract", prove.verdict, self.root, "v1")

    def test_ledger_rows_show_that_a_contract_was_frozen(self):
        put_contract(self.root, contract())
        prove.register_version(self.root, "v1", sha(1), by="root", predates_contract=True, spend=SPENT, now=NOW)
        prove.add_defect(self.root, "v1", "visual", "low", "A soft frame.", "assembly", "reviewer-a", now=NOW)
        prove.freeze(self.root, 1, "root", NOW)      # a first freeze: a predating film and its defects do not stop it
        self.assertEqual(prove.version_entry(self.root, "v1")["contract_sha256"], None)
        prove.record_gate(self.root, "rights", "v1", False, "The music licence has not been read.", "root", now=NOW)
        self.unfreeze(change=lambda d: d["gates"].pop(1))
        self.refused("gates.jsonl", prove.freeze, self.root, 1, "root", LATER)
        self.assertIsNone(prove.load_contract(self.root, 1)["frozen"])

    def test_a_contract_a_later_one_supersedes_is_not_frozen_again(self):
        put_contract(self.root, contract())
        prove.freeze(self.root, 1, "root", NOW)
        prove.new_version(self.root, "tighter", "root", LATER)
        self.unfreeze(change=lambda d: d["scorecard"].update(threshold=10))
        self.refused("contract v2 was written after it", prove.freeze, self.root, 1, "root", LATER)

    def test_a_version_carries_the_sha256_of_the_contract_it_was_registered_under(self):
        doc = self.frozen()
        self.assertEqual(prove.version_entry(self.root, "v1")["contract_sha256"], doc["frozen"]["sha256"])
        self.accept_everything(score=5.0)
        ev = self.evidence()

        def frozen_again_by_hand(d):
            d["scorecard"]["threshold"] = 10
            d["frozen"] = {"at": LATER, "by": "root", "sha256": prove.contract_sha256(d)}
        edit_contract(self.root, 1, frozen_again_by_hand)
        problems = prove.check_frozen(self.root, 1)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("contract v1 is not the contract film v1 was registered under", problems[0])
        self.assertIn(doc["frozen"]["sha256"], problems[0])
        for fn, args in ((prove.governing, ()), (prove.verdict, ("v1",)), (prove.test_summary, ("v1",)),
                         (prove.report, ("v1",))):
            self.refused("is not the contract film v1 was registered under", fn, self.root, *args)
        self.refused("is not the contract film v1 was registered under", prove.record_test, self.root, "T-9",
                     "R-fact-1", "v1", "e", "a", ev, "PASS", "root")
        code, out = run("prove-check", "--root", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("is not the contract film v1 was registered under", out)
        code, out = run("prove-verdict", "--root", self.root, "--version", "v1")
        self.assertEqual(code, 2, out)
        self.assertNotIn("ACCEPTED", out)

    def test_a_version_entry_without_the_contract_sha256_is_read_as_not_recorded(self):
        self.frozen()
        self.accept_everything()
        path = prove.versions_path(self.root)
        doc = json.loads(path.read_text(encoding="utf-8"))
        del doc["versions"][0]["contract_sha256"]              # an entry written before the field existed
        path.write_text(json.dumps(doc), encoding="utf-8")
        self.assertEqual(prove.check_frozen(self.root, 1), [])
        self.assertEqual(run("prove-check", "--root", self.root)[0], 0)
        self.assertEqual(prove.verdict(self.root, "v1")["verdict"], "ACCEPTED")
        doc["versions"][0]["contract_sha256"] = sha(9)         # present and different: a problem
        path.write_text(json.dumps(doc), encoding="utf-8")
        self.assertIn("is not the contract film v1 was registered under", prove.check_frozen(self.root, 1)[0])
        self.refused("is not the contract film v1 was registered under", prove.verdict, self.root, "v1")

    def test_a_version_under_an_earlier_contract_still_reads_under_a_later_one(self):
        self.frozen()
        self.accept_everything()
        prove.new_version(self.root, "tighter", "root", LATER)
        edit_contract(self.root, 2, lambda d: d["scorecard"].update(threshold=92))
        prove.freeze(self.root, 2, "root", LATER)              # ledger rows under v1 do not stop the freeze of v2
        self.assertEqual(prove.check_frozen(self.root, 2), [])
        self.assertEqual(prove.verdict(self.root, "v1")["contract_version"], 2)
        prove.register_version(self.root, "v2", sha(2), by="root", spend=SPENT, now=LATER)
        entries = prove.versions(self.root)
        self.assertEqual([e["contract_version"] for e in entries], [1, 2])
        self.assertEqual([e["contract_sha256"] for e in entries],
                         [prove.load_contract(self.root, n)["frozen"]["sha256"] for n in (1, 2)])

    def test_a_film_registered_under_a_contract_that_is_no_longer_frozen_stops_everything(self):
        self.frozen()
        prove.new_version(self.root, "tighter", "root", LATER)
        edit_contract(self.root, 2, lambda d: d["scorecard"].update(threshold=95))
        prove.freeze(self.root, 2, "root", LATER)
        prove.register_version(self.root, "v2", sha(2), by="root", spend=SPENT, now=LATER)
        self.assertEqual(prove.governing(self.root)["version"], 2)
        self.unfreeze(2)                                       # v1 is frozen still and would govern
        self.refused("contract v2 changed after it was frozen: a film version was registered under it and it is not "
                     "frozen now", prove.governing, self.root)
        self.refused("it is not frozen now", prove.verdict, self.root, "v1")
        self.refused("film v2 is registered under it", prove.freeze, self.root, 2, "root", LATER)


class SupersessionTests(Base):
    def test_new_version_copies_the_frozen_contract_unfrozen(self):
        self.refused("no frozen contract", prove.new_version, self.root, "tighter", "root", NOW)
        old = self.frozen()
        new = prove.new_version(self.root, "the review asked for a caption requirement", "root", LATER)
        self.assertEqual((new["version"], new["frozen"]), (2, None))
        self.assertEqual(new["supersedes"], {"version": 1, "sha256": old["frozen"]["sha256"],
                                             "reason": "the review asked for a caption requirement", "by": "root",
                                             "at": LATER})
        self.assertEqual(new["requirements"], old["requirements"])
        self.assertEqual(prove.load_contract(self.root, 2), new)
        self.assertEqual(prove.load_contract(self.root, 1), old)                  # v1 is left as it was
        self.assertEqual(prove.governing(self.root)["version"], 1)                # a draft governs nothing
        self.refused("contract v2 is a draft already", prove.new_version, self.root, "again", "root", LATER)

    def test_every_drop_of_a_standard_is_named(self):
        old, new = contract(), contract()
        self.assertEqual(prove.validate_supersession(old, new), [])
        new["scorecard"]["threshold"] = 85
        new["requirements"] = [r for r in new["requirements"] if r["id"] != "R-fact-1"]
        new["requirements"][0]["mandatory"] = False
        new["rejection_criteria"] = []
        new["gates"] = [g for g in new["gates"] if g["id"] != "rights"]
        new["gates"][-1]["owner_only"] = False
        new["budget"]["modal_usd_max"] = 25
        self.assertEqual(prove.validate_supersession(old, new), [
            "scorecard threshold lowered from 90 to 85",
            "mandatory requirement R-fact-1 removed",
            "mandatory requirement R-visual-1 turned non-mandatory",
            "rejection criterion X-watermark removed",
            "gate rights removed",
            "gate human is no longer owner-only",
            "budget modal_usd_max raised from 10 to 25"])

    def test_every_change_to_an_existing_standard_is_named(self):
        old, new = contract_with_deviations(), contract_with_deviations()
        fact, visual, aud = new["requirements"]
        fact.update(threshold="5 unsupported claims", procedure="skim the script")
        fact["approved_deviations"] = [dict(DEVIATION_2, actual="was it not, though?"),
                                       dict(DEVIATION, id="D-03", spoken="the older houses")]
        visual.update(area="animation", kind="objective", text="Few frames show a malformed hand.")
        aud["text"] = "Viewers stay."                               # not mandatory: free to change
        aud["approved_deviations"] = [dict(DEVIATION, id="D-04")]   # but an approved deviation is never free
        new["rejection_criteria"][0]["text"] = "A watermark larger than the frame."
        new["scenes"][0]["must_not_show"] = []
        new["scenes"].append({"scene": "s002", "must_show": ["the river"], "must_not_show": []})   # a new scene: free
        dims = new["scorecard"]["dimensions"]
        dims[0]["weight"], dims[1]["name"] = 20, "Opening"
        del dims[-1]
        new["gates"][0]["name"] = "Any file exists"
        new["gates"][1]["owner_only"] = True
        self.assertEqual(prove.validate_supersession(old, new), [
            'scorecard dimension story changed: weight 15 -> 20',
            'scorecard dimension hook changed: name "Hook and attention" -> "Opening"',
            'scorecard dimension ending removed',
            'mandatory requirement R-fact-1 changed: threshold "0 unsupported claims" -> "5 unsupported claims", '
            'procedure "claims audit against the source" -> "skim the script"',
            'requirement R-fact-1: approved deviation D-02 changed',
            'requirement R-fact-1: approved deviation D-03 added',
            'requirement R-fact-1: approved deviation D-01 removed',
            'mandatory requirement R-visual-1 changed: area "visual" -> "animation", kind "subjective" -> "objective", '
            'text "No frame shows a malformed hand." -> "Few frames show a malformed hand."',
            'requirement R-aud-1: approved deviation D-04 added',
            'rejection criterion X-watermark changed: text "A visible watermark in any frame." -> '
            '"A watermark larger than the frame."',
            'scene s001 changed: must_not_show ["overhead wires"] -> []',
            'gate fact changed: name "Factual and source verification" -> "Any file exists"',
            'gate rights turned owner-only'])
        added = contract()
        added["scenes"] = []
        added["scorecard"]["dimensions"][0]["weight"] = 10
        added["scorecard"]["dimensions"].append({"id": "pace", "name": "Pace", "weight": 5})
        self.assertEqual(prove.validate_supersession(contract(), added), [
            "scorecard dimension story changed: weight 15 -> 10", "scorecard dimension pace added",
            "scene s001 removed"])

    def test_no_change_to_an_existing_standard_freezes_without_the_owners_words(self):
        def req(d, rid):
            return next(r for r in d["requirements"] if r["id"] == rid)

        def fewer_dimensions(d):
            keep = [x for x in d["scorecard"]["dimensions"] if x["id"] in ("originality", "platform")]
            keep[0]["weight"] = keep[1]["weight"] = 50
            d["scorecard"]["dimensions"] = keep
        changes = {
            "approved deviation D-99 added": lambda d: req(d, "R-fact-1").update(approved_deviations=[
                dict(DEVIATION, id="D-99", edition="did not know", spoken="knew")]),
            "mandatory requirement R-visual-1 changed: threshold": lambda d: req(d, "R-visual-1").update(
                threshold="at most 500 frames"),
            "mandatory requirement R-visual-1 changed: procedure": lambda d: req(d, "R-visual-1").update(
                procedure="glance at one frame"),
            "mandatory requirement R-fact-1 changed: area": lambda d: req(d, "R-fact-1").update(
                area="audience", kind="subjective"),
            "rejection criterion X-watermark changed: text": lambda d: d["rejection_criteria"][0].update(
                text="A watermark larger than the whole frame."),
            "scene s001 removed": lambda d: d.update(scenes=[]),
            "scorecard dimension story removed": fewer_dimensions,
            "gate fact changed: name": lambda d: d["gates"][0].update(name="Any file exists"),
        }
        for named, change in changes.items():
            with self.subTest(named):
                tmp = tempfile.TemporaryDirectory()
                self.addCleanup(tmp.cleanup)
                self.root = Path(tmp.name) / "title"
                self.root.mkdir()
                self._draft(change)
                self.assertEqual(prove.validate_contract(prove.load_contract(self.root, 2)), [])
                self.refused(named, prove.freeze, self.root, 2, "root", LATER)
                self.assertIsNone(prove.load_contract(self.root, 2)["frozen"])
                self.assertEqual(prove.governing(self.root)["version"], 1)
                doc = prove.freeze(self.root, 2, "root", LATER, owner_quote="Yes, change it for this film.")
                self.assertTrue(any(named in item for item in doc["frozen"]["relaxations"]), doc["frozen"])
                self.assertEqual(prove.check_frozen(self.root, 2), [])

    def _draft(self, change):
        self.frozen()
        prove.new_version(self.root, "after the first review", "root", LATER)
        edit_contract(self.root, 2, change)

    def test_a_lower_threshold_is_refused_without_the_owners_words(self):
        self._draft(lambda d: d["scorecard"].update(threshold=80))
        self.refused("scorecard threshold lowered from 90 to 80", prove.freeze, self.root, 2, "root", LATER)
        self.refused("owner", prove.freeze, self.root, 2, "root", LATER, owner_quote="  ")
        self.assertIsNone(prove.load_contract(self.root, 2)["frozen"])

    def test_a_dropped_mandatory_requirement_is_refused(self):
        self._draft(lambda d: d["requirements"].pop(0))
        self.refused("mandatory requirement R-fact-1 removed", prove.freeze, self.root, 2, "root", LATER)

    def test_a_raised_budget_is_recorded_with_the_owners_words(self):
        self._draft(lambda d: d["budget"].update(colab_cu_max=250))
        self.refused("budget colab_cu_max raised from 100 to 250", prove.freeze, self.root, 2, "root", LATER)
        doc = prove.freeze(self.root, 2, "root", LATER, owner_quote="Raise the Colab budget to 250 units for this title.")
        self.assertEqual(doc["frozen"]["relaxations"], ["budget colab_cu_max raised from 100 to 250"])
        self.assertEqual(doc["frozen"]["owner_quote"], "Raise the Colab budget to 250 units for this title.")
        self.assertEqual(prove.check_frozen(self.root, 2), [])
        self.assertEqual(prove.governing(self.root)["version"], 2)

    def test_a_stricter_contract_freezes_without_a_quote(self):
        def stricter(d):
            d["scorecard"]["threshold"] = 92
            d["budget"]["modal_usd_max"] = 5
            d["requirements"].append({"id": "R-cap-1", "area": "captions", "text": "Captions match the narration.",
                                      "kind": "objective", "mandatory": True, "threshold": "0 mismatched lines",
                                      "procedure": "diff the caption file against the narration script"})
        self._draft(stricter)
        doc = prove.freeze(self.root, 2, "root", LATER)
        self.assertNotIn("relaxations", doc["frozen"])
        self.assertEqual(prove.check_frozen(self.root, 2), [])

    def test_a_relaxation_frozen_by_hand_or_a_changed_predecessor_is_reported(self):
        self._draft(lambda d: d["scorecard"].update(threshold=70))

        def by_hand(d):
            d["frozen"] = {"at": LATER, "by": "root", "sha256": prove.contract_sha256(d)}
        edit_contract(self.root, 2, by_hand)
        self.assertTrue(prove.check_frozen(self.root, 2)[0].startswith(
            "contract v2 relaxes v1 without the owner's recorded words: scorecard threshold lowered from 90 to 70"))
        edit_contract(self.root, 1, lambda d: d.update(promise="another promise"))
        self.assertIn("contract v1 changed after it was frozen", prove.check_frozen(self.root, 2))


class VersionTests(Base):
    def test_versions_are_registered_in_order_and_the_baseline_is_v1(self):
        put_contract(self.root, contract())
        prove.freeze(self.root, 1, "root", NOW)
        self.refused("the next version is v1", prove.register_version, self.root, "v2", sha(2), by="root", now=NOW)
        self.refused("is not a sha256", prove.register_version, self.root, "v1", "abc", by="root", now=NOW)
        first = prove.register_version(self.root, "v1", sha(1), by="root", film_path="masters/film-v1.mp4",
                                       duration_s=241.5, note="the film as it stood", now=NOW)
        self.assertEqual(first, {"version": "v1", "film_sha256": sha(1), "film_path": "masters/film-v1.mp4",
                                 "duration_s": 241.5, "registered_at": NOW, "by": "root", "contract_version": 1,
                                 "contract_sha256": prove.load_contract(self.root, 1)["frozen"]["sha256"],
                                 "predates_contract": False, "manifest": [], "spend": {},
                                 "note": "the film as it stood"})
        self.refused("the same film as v1", prove.register_version, self.root, "v2", sha(1), by="root", now=LATER)
        prove.register_version(self.root, "v2", sha(2), by="root", now=LATER)
        doc = json.loads((self.root / "prove" / "versions.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "eav.prove-versions/1")
        self.assertEqual([v["version"] for v in doc["versions"]], ["v1", "v2"])
        self.assertEqual(prove.version_entry(self.root, "baseline"), first)
        self.refused("v3 is not registered", prove.version_entry, self.root, "v3")

    def test_a_registered_version_is_immutable(self):
        self.frozen()
        before = (self.root / "prove" / "versions.json").read_bytes()
        self.refused("v1 is immutable", prove.register_version, self.root, "v1", sha(9), by="root", now=LATER)
        again = prove.register_version(self.root, "v1", sha(1), by="someone else", note="a new note", now=LATER)
        self.assertEqual((again["by"], again["note"], again["registered_at"]), ("root", "", NOW))
        self.assertEqual((self.root / "prove" / "versions.json").read_bytes(), before)

    def test_manifest_paths_are_hashed_from_disk_and_a_missing_one_is_refused(self):
        put_contract(self.root, contract())
        prove.freeze(self.root, 1, "root", NOW)
        (self.root / "plan.json").write_bytes(b"{}")
        self.refused("manifest path not found: cuts/missing.json", prove.register_version, self.root, "v1", sha(1),
                     by="root", manifest=["plan.json", "cuts/missing.json"], now=NOW)
        self.refused("outside the root", prove.register_version, self.root, "v1", sha(1), by="root",
                     manifest=["../elsewhere.json"], now=NOW)
        self.assertEqual(prove.versions(self.root), [])
        entry = prove.register_version(self.root, "v1", sha(1), by="root", manifest=["plan.json"], now=NOW)
        self.assertEqual(entry["manifest"], [{"path": "plan.json", "sha256": hashlib.sha256(b"{}").hexdigest()}])

    def test_a_film_file_on_disk_must_match_the_given_hash(self):
        put_contract(self.root, contract())
        prove.freeze(self.root, 1, "root", NOW)
        (self.root / "film.mp4").write_bytes(b"not really a film")
        self.refused("does not match", prove.register_version, self.root, "v1", sha(1), by="root",
                     film_path="film.mp4", now=NOW)
        real = hashlib.sha256(b"not really a film").hexdigest()
        self.assertEqual(prove.register_version(self.root, "v1", real, by="root", film_path="film.mp4",
                                                now=NOW)["film_sha256"], real)

    def test_a_version_needs_a_frozen_contract_unless_it_predates_it(self):
        put_contract(self.root, contract())
        self.refused("no frozen contract", prove.register_version, self.root, "v1", sha(1), by="root", now=NOW)
        entry = prove.register_version(self.root, "v1", sha(1), by="root", predates_contract=True, now=NOW)
        self.assertEqual((entry["predates_contract"], entry["contract_version"]), (True, None))


class TestLedgerTests(Base):
    def test_a_test_needs_a_frozen_contract_a_known_requirement_and_a_registered_version(self):
        put_contract(self.root, contract())
        ev = self.evidence()
        self.refused("no frozen contract", prove.record_test, self.root, "T-1", "R-fact-1", "v1", "e", "a", ev, "PASS", "root")
        prove.freeze(self.root, 1, "root", NOW)
        self.refused("v1 is not registered", prove.record_test, self.root, "T-1", "R-fact-1", "v1", "e", "a", ev, "PASS", "root")
        prove.register_version(self.root, "v1", sha(1), by="root", now=NOW)
        self.refused("R-nothing is not a requirement or rejection criterion of contract v1", prove.record_test,
                     self.root, "T-1", "R-nothing", "v1", "e", "a", ev, "PASS", "root")
        self.refused("is not of the form T-<name>", prove.record_test, self.root, "one", "R-fact-1", "v1", "e", "a", ev,
                     "PASS", "root")
        self.refused("result 'OK' is not one of", prove.record_test, self.root, "T-1", "R-fact-1", "v1", "e", "a", ev,
                     "OK", "root")
        row = prove.record_test(self.root, "T-1", "X-watermark", "baseline", "no watermark", "none in 96 frames", ev,
                                "PASS", "root", now=NOW)
        self.assertEqual(row, {"test_id": "T-1", "requirement": "X-watermark", "version": "v1",
                               "expected": "no watermark", "actual": "none in 96 frames", "evidence": ev,
                               "result": "PASS", "negative": False, "by": "root", "at": NOW})
        self.refused("T-1 is recorded against X-watermark", prove.record_test, self.root, "T-1", "R-fact-1", "v1", "e",
                     "a", ev, "PASS", "root")

    def test_pass_or_fail_without_actual_or_evidence_is_refused(self):
        self.frozen()
        for result in ("PASS", "FAIL"):
            self.refused("needs the evidence", prove.record_test, self.root, "T-1", "R-fact-1", "v1", "e", "seen", "",
                         result, "root")
            self.refused("needs the actual result", prove.record_test, self.root, "T-1", "R-fact-1", "v1", "e", "  ",
                         self.evidence(), result, "root")
        self.assertFalse((self.root / "prove" / "tests.jsonl").exists())

    def test_an_evidence_path_that_does_not_exist_is_refused(self):
        self.frozen()
        for missing in ("review/nothing.png", "nothing.json", "review/nothing.png#frame-12", "../outside.png"):
            self.refused("evidence not found", prove.record_test, self.root, "T-1", "R-fact-1", "v1", "e", "a", missing,
                         "PASS", "root")
        ev = self.evidence()
        prove.record_test(self.root, "T-1", "R-fact-1", "v1", "e", "a", ev + "#frame-12", "PASS", "root", now=NOW)
        prove.record_test(self.root, "T-2", "R-visual-1", "v1", "e", "a",
                          "words: Read all 48 frames of the contact sheet at full size; no hand has six fingers.",
                          "PASS", "root", now=NOW)
        self.assertEqual(len(prove.tests(self.root, "v1")), 2)

    def test_not_tested_needs_a_reason(self):
        self.frozen()
        self.refused("NOT TESTED needs the reason", prove.record_test, self.root, "T-1", "R-fact-1", "v1", "e", "", "",
                     "NOT TESTED", "root")
        row = prove.record_test(self.root, "T-1", "R-fact-1", "v1", "e", "the source scan was not available", "",
                                "NOT TESTED", "root", now=NOW)
        self.assertEqual(row["result"], "NOT TESTED")

    def test_the_ledger_is_append_only_and_the_latest_row_wins(self):
        self.frozen()
        ev = self.evidence()
        prove.record_test(self.root, "T-1", "R-fact-1", "v1", "0 claims", "2 unsupported claims", ev, "FAIL", "root", now=NOW)
        first = (self.root / "prove" / "tests.jsonl").read_text(encoding="utf-8")
        self.assertEqual(prove.test_summary(self.root, "v1")["requirements"]["R-fact-1"]["status"], "FAIL")
        prove.record_test(self.root, "T-1", "R-fact-1", "v1", "0 claims", "0 unsupported claims", ev, "PASS", "root", now=LATER)
        text = (self.root / "prove" / "tests.jsonl").read_text(encoding="utf-8")
        self.assertTrue(text.startswith(first) and len(text.splitlines()) == 2)
        self.assertEqual([r["result"] for r in prove.tests(self.root, "v1")], ["PASS"])

    def test_a_requirement_with_no_test_is_not_tested_never_passed(self):
        self.frozen()
        ev = self.evidence()
        prove.record_test(self.root, "T-1", "R-fact-1", "v1", "e", "a", ev, "PASS", "root", now=NOW)
        prove.record_test(self.root, "T-2", "R-fact-1", "v1", "e", "a", ev, "PASS", "root", now=NOW)
        summary = prove.test_summary(self.root, "v1")
        self.assertEqual({k: v["status"] for k, v in summary["requirements"].items()},
                         {"R-fact-1": "PASS", "R-visual-1": "NOT TESTED", "R-aud-1": "NOT TESTED"})
        self.assertEqual(summary["requirements"]["R-fact-1"]["tests"], ["T-1", "T-2"])
        self.assertEqual(summary["rejections"]["X-watermark"]["status"], "NOT TESTED")
        self.assertEqual(summary["counts"], {"PASS": 1, "FAIL": 0, "NOT TESTED": 3})
        prove.record_test(self.root, "T-3", "R-fact-1", "v1", "e", "one claim has no source line", ev, "FAIL", "root", now=NOW)
        self.assertEqual(prove.test_summary(self.root, "v1")["requirements"]["R-fact-1"]["status"], "FAIL")
        prove.record_test(self.root, "T-3", "R-fact-1", "v1", "e", "the reviewer left", "", "NOT TESTED", "root", now=LATER)
        self.assertEqual(prove.test_summary(self.root, "v1")["requirements"]["R-fact-1"]["status"], "NOT TESTED")

    def test_a_test_row_names_only_the_listed_approved_deviations(self):
        self.frozen(contract_with_deviations())
        ev = self.evidence()
        self.refused("D-09 is not an approved deviation of R-fact-1 in contract v1", prove.record_test, self.root,
                     "T-1", "R-fact-1", "v1", "e", "a", ev, "PASS", "root", deviations=["D-01", "D-09"])
        self.refused("D-01 is not an approved deviation of R-visual-1", prove.record_test, self.root, "T-2",
                     "R-visual-1", "v1", "e", "a", ev, "PASS", "root", deviations=["D-01"])
        self.refused("D-01 is not an approved deviation of X-watermark", prove.record_test, self.root, "T-3",
                     "X-watermark", "v1", "e", "a", ev, "PASS", "root", deviations=["D-01"])
        self.assertFalse((self.root / "prove" / "tests.jsonl").exists())
        row = prove.record_test(self.root, "T-1", "R-fact-1", "v1", "the edition's text", "2 differences, both approved",
                                ev, "PASS", "root", deviations=["D-02", "D-01", "D-02"], now=NOW)
        self.assertEqual(row["deviations"], ["D-02", "D-01"])
        self.assertNotIn("deviations", prove.record_test(self.root, "T-2", "R-visual-1", "v1", "e", "a", ev, "PASS",
                                                         "root", now=NOW))
        item = prove.test_summary(self.root, "v1")["requirements"]["R-fact-1"]
        self.assertEqual((item["status"], item["approved_deviations"], item["deviations"]),
                         ("PASS", ["D-01", "D-02"], ["D-01", "D-02"]))
        self.assertEqual(prove.result_label("PASS", item["deviations"]), "PASS (2 approved deviations: D-01, D-02)")
        self.assertEqual(prove.result_label("PASS", ["D-01"]), "PASS (1 approved deviation: D-01)")
        self.assertEqual(prove.result_label("FAIL", []), "FAIL")
        text = prove.report(self.root, "v1")
        self.assertIn("| review/sheet-v1.png | PASS (2 approved deviations: D-02, D-01)\n", text)
        self.assertIn("R-fact-1 PASS (2 approved deviations: D-01, D-02) (mandatory)", text)
        self.assertIn('R-fact-1 approved deviation D-01 (s001-t01): "the old house" is delivered as "the old houses"; '
                      "approved by owner on 2026-12-12", text)
        self.assertIn('R-fact-1 approved deviation D-02: "was it not?" is delivered as "was it not, then?"', text)

    def test_negative_tests_alone_leave_a_requirement_not_tested(self):
        self.frozen()
        ev = self.evidence()
        prove.record_test(self.root, "T-neg", "R-fact-1", "v1", "the check rejects a script with an invented date",
                          "rejected", ev, "PASS", "root", negative=True, now=NOW)
        prove.record_test(self.root, "T-xneg", "X-watermark", "v1", "the check rejects a watermarked frame",
                          "rejected", ev, "PASS", "root", negative=True, now=NOW)
        summary = prove.test_summary(self.root, "v1")
        self.assertEqual(summary["requirements"]["R-fact-1"]["status"], "NOT TESTED")   # the film itself was not tested
        self.assertEqual(summary["rejections"]["X-watermark"]["status"], "NOT TESTED")
        self.assertEqual(summary["negative_coverage"]["fact"], True)
        prove.record_test(self.root, "T-1", "R-fact-1", "v1", "0 claims", "0 claims", ev, "PASS", "root", now=NOW)
        self.assertEqual(prove.test_summary(self.root, "v1")["requirements"]["R-fact-1"]["status"], "PASS")
        prove.record_test(self.root, "T-neg", "R-fact-1", "v1", "the check rejects a script with an invented date",
                          "the check let it through", ev, "FAIL", "root", negative=True, now=LATER)
        self.assertEqual(prove.test_summary(self.root, "v1")["requirements"]["R-fact-1"]["status"], "FAIL")

    def test_evidence_of_a_pass_is_a_file_under_the_root_or_marked_words(self):
        self.frozen()
        ev, other = self.evidence(), self.evidence("review/sheet-b.png")
        outside = self.root.parent / "outside.png"
        outside.write_bytes(b"x")

        def record(evidence, result="PASS"):
            return prove.record_test(self.root, "T-1", "R-fact-1", "v1", "e", "a", evidence, result, "root", now=NOW)
        for bad, why in (("x y", "names no file"), ("looked at it again", "names no file"), ("checked", "names no file"),
                         ("https://example.com/report", "names no file"),
                         ("review/nothing.png (trust me)", "evidence not found: review/nothing.png"),
                         (f"{ev} and review/nothing.png", "evidence not found: review/nothing.png"),
                         ("words:", "evidence is empty"), ("words: see review/nothing.png", "evidence not found"),
                         (str(outside), "evidence not found under the root")):
            self.refused(why, record, bad)
        self.assertFalse(prove.tests_path(self.root).exists())
        for good in (ev, ev + "#frame-12", str(self.root / ev), f"{ev} and {other}", f"the sheet is {ev}.",
                     f"{ev}: 27 groups read (12:48, 3:36); e.g. the audio/picture sync and/or the lamp",
                     "words: Read all 48 frames of the contact sheet at full size.",
                     "Words: https://example.com/report was opened and read in full"):
            self.assertEqual(record(good)["evidence"], good)
        self.assertEqual(record("looked at it again; two claims have no source line", "FAIL")["result"], "FAIL")
        self.refused("evidence not found: review/nothing.png", record, "review/nothing.png shows two claims", "FAIL")
        self.refused("names no file", prove.record_gate, self.root, "fact", "v1", True, "The claims audit was read.", "root")
        self.assertEqual(prove.record_gate(self.root, "fact", "v1", True, "words: The claims audit was read in full.",
                                           "root", now=NOW)["satisfied"], True)

    def test_negative_coverage_is_reported_per_mandatory_area(self):
        self.frozen()
        ev = self.evidence()
        self.assertEqual(prove.test_summary(self.root, "v1")["negative_coverage"], {"fact": False, "visual": False})
        prove.record_test(self.root, "T-neg", "R-visual-1", "v1", "the check rejects a frame with a six-finger hand",
                          "rejected", ev, "PASS", "root", negative=True, now=NOW)
        self.assertEqual(prove.test_summary(self.root, "v1")["negative_coverage"], {"fact": False, "visual": True})

    def test_a_contract_edited_after_the_freeze_stops_the_test_ledger(self):
        self.frozen()
        ev = self.evidence()
        edit_contract(self.root, 1, lambda d: d["requirements"][0].update(threshold="5 unsupported claims"))
        self.refused("contract v1 changed after it was frozen", prove.record_test, self.root, "T-1", "R-fact-1", "v1",
                     "e", "a", ev, "PASS", "root")
        self.refused("contract v1 changed after it was frozen", prove.test_summary, self.root, "v1")


class DefectTests(Base):
    def add(self, **kw):
        row = dict(version="v1", modality="visual", severity="high", description="The lamp post bends in the pan.",
                   root_cause="generation_algorithm", found_by="reviewer-a", t_start=41.0, t_end=44.5, scene="s003",
                   now=NOW)
        row.update(kw)
        return prove.add_defect(self.root, **row)

    def test_defects_get_the_next_id_and_known_values_only(self):
        self.frozen()
        first = self.add()
        self.assertEqual(first, {"id": "D-001", "version": "v1", "t_start": 41.0, "t_end": 44.5, "scene": "s003",
                                 "modality": "visual", "severity": "high",
                                 "description": "The lamp post bends in the pan.",
                                 "root_cause": "generation_algorithm", "systemic": False, "found_by": "reviewer-a",
                                 "status": "open", "resolution": None, "at": NOW})
        self.assertEqual(self.add(t_start=None, t_end=None, systemic=True)["id"], "D-002")
        self.refused("modality 'smell' is not one of", self.add, modality="smell")
        self.refused("severity 'bad' is not one of", self.add, severity="bad")
        self.refused("root cause 'bad luck' is not one of", self.add, root_cause="bad luck")
        self.refused("v4 is not registered", self.add, version="v4")
        self.refused("t_end is before t_start", self.add, t_start=50, t_end=10)
        self.refused("past the end of the master", self.add, t_start=900, t_end=901)
        self.assertEqual(len(prove.ROOT_CAUSES), 14)
        self.assertEqual(len(prove.MODALITIES), 7)
        self.assertEqual([d["id"] for d in prove.defects(self.root)], ["D-001", "D-002"])

    def test_fixed_needs_the_version_the_evidence_and_the_regression_check(self):
        self.frozen()
        self.add()
        prove.register_version(self.root, "v2", sha(2), by="root", now=LATER)
        ev = self.evidence("review/fix-v2.png")
        good = {"fixed_in": "v2", "evidence": ev, "regression_checked": True}
        for key, bad in (("fixed_in", None), ("fixed_in", "v1"), ("fixed_in", "v7"), ("evidence", ""),
                         ("evidence", "review/nothing.png"), ("regression_checked", False),
                         ("regression_checked", "yes")):
            with self.assertRaises(prove.Refused, msg=f"{key}={bad!r}"):
                prove.resolve_defect(self.root, "D-001", "fixed", dict(good, **{key: bad}), "root", LATER)
        self.refused("D-009 is not in the defect ledger", prove.resolve_defect, self.root, "D-009", "fixed", good, "root", LATER)
        before = (self.root / "prove" / "defects.jsonl").read_text(encoding="utf-8")
        row = prove.resolve_defect(self.root, "D-001", "fixed", good, "root", LATER)
        self.assertEqual((row["status"], row["resolution"]), ("fixed", dict(good, by="root")))
        after = (self.root / "prove" / "defects.jsonl").read_text(encoding="utf-8")
        self.assertTrue(after.startswith(before) and len(after.splitlines()) == 2)     # a new row; nothing rewritten
        self.assertEqual([d["id"] for d in prove.open_defects(self.root, "v1")], ["D-001"])   # v1 still has it
        self.assertEqual(prove.open_defects(self.root, "v2"), [])

    def test_an_accepted_critical_defect_needs_the_owners_words(self):
        self.frozen()
        self.add(severity="critical")
        self.add(severity="low")
        for status in ("accepted", "wontfix"):
            self.refused("only the owner", prove.resolve_defect, self.root, "D-001", status,
                         {"reason": "it is brief"}, "root", LATER)
        self.refused("needs a reason", prove.resolve_defect, self.root, "D-002", "accepted", {}, "root", LATER)
        low = prove.resolve_defect(self.root, "D-002", "wontfix", {"reason": "one frame, not visible at speed"}, "root", LATER)
        self.assertEqual(low["status"], "wontfix")
        row = prove.resolve_defect(self.root, "D-001", "accepted", {"reason": "it is brief"}, "root", LATER,
                                   owner_quote="Leave the lamp as it is.")
        self.assertEqual(row["resolution"], {"reason": "it is brief", "owner_quote": "Leave the lamp as it is.", "by": "root"})
        self.assertEqual(prove.open_defects(self.root, "v1"), [])


    def test_a_high_defect_is_left_only_by_the_owner_or_as_a_duplicate_of_an_open_one(self):
        self.frozen()
        self.add()                                                           # D-001 high
        self.add(severity="medium")                                          # D-002
        self.add(description="The same lamp post, reported again.")          # D-003 high
        why = {"reason": "the same finding as D-003"}
        for status in ("accepted", "wontfix"):
            self.refused("D-001 is high: only the owner", prove.resolve_defect, self.root, "D-001", status,
                         {"reason": "fine as it is"}, "root", LATER)
        self.refused("D-009 is not in the defect ledger", prove.resolve_defect, self.root, "D-001", "wontfix", why,
                     "root", LATER, duplicate_of="D-009")
        self.refused("a duplicate of itself", prove.resolve_defect, self.root, "D-001", "wontfix", why, "root",
                     LATER, duplicate_of="D-001")
        self.refused("D-002 is medium, less severe than high", prove.resolve_defect, self.root, "D-001", "wontfix", why,
                     "root", LATER, duplicate_of="D-002")
        self.refused("duplicate_of goes with wontfix", prove.resolve_defect, self.root, "D-001", "accepted", why,
                     "root", LATER, duplicate_of="D-003")
        self.assertEqual(len(prove._rows(prove.defects_path(self.root))), 3)
        row = prove.resolve_defect(self.root, "D-001", "wontfix", why, "root", LATER, duplicate_of="D-003")
        self.assertEqual(row["resolution"], {"reason": "the same finding as D-003", "duplicate_of": "D-003", "by": "root"})
        self.assertEqual([d["id"] for d in prove.open_defects(self.root, "v1")], ["D-002", "D-003"])
        self.refused("D-001 is wontfix, not open", prove.resolve_defect, self.root, "D-003", "wontfix",
                     {"reason": "the same finding as D-001"}, "root", LATER, duplicate_of="D-001")
        medium = prove.resolve_defect(self.root, "D-002", "wontfix",               # as the command line passes it
                                      {"reason": "seen with D-003", "duplicate_of": "D-003"}, "root", LATER)
        self.assertEqual(medium["resolution"]["duplicate_of"], "D-003")
        prove.register_version(self.root, "v2", sha(2), by="root", spend=SPENT, now=LATER)
        self.add(version="v2", t_start=None, t_end=None)                     # D-004 high, found only in v2
        self.refused("D-004 was found in v2, after v1", prove.resolve_defect, self.root, "D-003", "wontfix", why,
                     "root", LATER, duplicate_of="D-004")
        row = prove.resolve_defect(self.root, "D-003", "accepted", {"reason": "it is brief"}, "root", LATER,
                                   owner_quote="Leave the lamp post.")
        self.assertEqual(row["resolution"]["owner_quote"], "Leave the lamp post.")
        self.assertIn("duplicate_of D-003", prove.report(self.root, "v1"))

    def test_a_row_written_before_the_rule_still_loads(self):
        self.frozen()
        first = self.add()
        prove._append(prove.defects_path(self.root),               # a high defect left with a reason only, as it was
                      dict(first, status="wontfix", resolution={"reason": "same finding as D-137", "by": "root"}, at=LATER))
        self.assertEqual([(d["id"], d["status"]) for d in prove.defects(self.root)], [("D-001", "wontfix")])
        self.assertEqual(prove.open_defects(self.root, "v1"), [])
        self.assertIn("Status: wontfix", prove.report(self.root, "v1"))


class ScoreAndGateTests(Base):
    def test_every_dimension_key_is_needed_and_a_score_is_0_to_10(self):
        self.frozen()
        missing = all_scores(8)
        del missing["ending"]
        self.refused("dimension ending is missing", prove.record_score, self.root, "v1", "reviewer-a", missing,
                     dict(INSPECTED))
        self.refused("dimension hook: 11 is not a score from 0 to 10", prove.record_score, self.root, "v1",
                     "reviewer-a", dict(all_scores(8), hook=11), dict(INSPECTED))
        self.refused("dimension hook: True is not a score from 0 to 10", prove.record_score, self.root, "v1",
                     "reviewer-a", dict(all_scores(8), hook=True), dict(INSPECTED))
        self.refused("charm is not a dimension", prove.record_score, self.root, "v1", "reviewer-a",
                     dict(all_scores(8), charm=9), dict(INSPECTED))
        self.refused("inspected", prove.record_score, self.root, "v1", "reviewer-a", all_scores(8), {"frames": 3})
        self.assertFalse((self.root / "prove" / "scores.jsonl").exists())

    def test_a_null_score_needs_the_dimension_listed_as_not_inspected(self):
        doc = self.frozen()
        scores = dict(all_scores(9), audio=None)
        self.refused("dimension audio: a null score needs 'audio' in inspected.not_inspected", prove.record_score,
                     self.root, "v1", "reviewer-a", scores, dict(INSPECTED, audio_heard=False))
        self.assertFalse((self.root / "prove" / "scores.jsonl").exists())
        row = prove.record_score(self.root, "v1", "reviewer-a", scores, dict(DEAF), now=NOW)
        self.assertEqual(row, {"version": "v1", "reviewer": "reviewer-a", "independent": False, "scores": scores,
                               "inspected": DEAF, "notes": "", "at": NOW})
        summary = prove.score_summary(self.root, doc, "v1")
        self.assertEqual((summary["unscored"], summary["median"], summary["reviewers"][0]["score"]), (["audio"], None, None))
        self.assertEqual((summary["dimension_medians"]["audio"], summary["dimension_medians"]["story"]), (None, 9))
        self.assertEqual(summary["not_inspected"], ["audio"])
        prove.record_score(self.root, "v1", "reviewer-b", dict(all_scores(9), audio=8, story=None),
                           dict(INSPECTED, not_inspected=["story"]), now=NOW)
        summary = prove.score_summary(self.root, doc, "v1")                 # each dimension: those who scored it
        self.assertEqual((summary["unscored"], summary["median"]), ([], 89.0))
        self.assertEqual((summary["dimension_medians"]["audio"], summary["dimension_medians"]["story"]), (8, 9))
        self.assertEqual([r["score"] for r in summary["reviewers"]], [None, None])

    def test_the_summary_takes_each_dimensions_median_and_weights_the_total(self):
        doc = self.frozen()
        prove.record_score(self.root, "v1", "reviewer-a", all_scores(10), dict(INSPECTED), independent=True, now=NOW)
        prove.record_score(self.root, "v1", "reviewer-b", dict(all_scores(8), story=6, fact=10),
                           dict(INSPECTED, audio_heard=False, not_inspected=["captions"]), now=NOW)
        prove.record_score(self.root, "v1", "reviewer-c", all_scores(5),
                           dict(INSPECTED, not_inspected=["captions", "thumbnail"]), now=NOW)
        prove.record_score(self.root, "v1", "reviewer-c", all_scores(6),
                           dict(INSPECTED, not_inspected=["captions", "thumbnail"]), now=LATER)   # the latest row wins
        summary = prove.score_summary(self.root, doc, "v1")
        self.assertEqual([(r["reviewer"], r["score"]) for r in summary["reviewers"]],
                         [("reviewer-a", 100.0), ("reviewer-b", 80.0), ("reviewer-c", 60.0)])
        self.assertEqual((summary["dimension_medians"]["story"], summary["dimension_medians"]["fact"],
                          summary["dimension_medians"]["hook"]), (6, 10, 8))
        self.assertEqual((summary["median"], summary["independent_reviewers"], summary["unscored"]), (80.0, 1, []))
        self.assertEqual(summary["not_inspected"], [])              # reviewer-a inspected everything

    def test_what_no_reviewer_inspected_is_listed(self):
        doc = self.frozen()
        self.assertEqual(prove.score_summary(self.root, doc, "v1"),
                         {"version": "v1", "reviewers": [], "median": None, "independent_reviewers": 0,
                          "independent_medians": dict.fromkeys(DIMENSIONS), "independent_median": None,
                          "dimension_medians": dict.fromkeys(DIMENSIONS), "unscored": DIMENSIONS,
                          "not_inspected": ["visual", "audio", "full_master"]})
        prove.record_score(self.root, "v1", "reviewer-a", all_scores(9),
                           {"frames": 40, "audio_heard": False, "full_master": False,
                            "not_inspected": ["captions", "music level"]}, now=NOW)
        prove.record_score(self.root, "v1", "reviewer-b", all_scores(9),
                           {"frames": 12, "audio_heard": False, "full_master": True, "not_inspected": ["captions"]}, now=NOW)
        self.assertEqual(prove.score_summary(self.root, doc, "v1")["not_inspected"], ["audio", "captions"])

    def test_an_owner_only_gate_needs_the_owners_words(self):
        doc = self.frozen()
        ev = self.evidence()
        self.refused("only the owner", prove.record_gate, self.root, "human", "v1", True, ev, "root")
        self.refused("only the owner", prove.record_gate, self.root, "human", "v1", True, ev, "root", owner_quote=" ")
        self.refused("needs the evidence", prove.record_gate, self.root, "fact", "v1", True, "", "root")
        self.refused("evidence not found", prove.record_gate, self.root, "fact", "v1", True, "review/none.json", "root")
        self.refused("gate mood is not a gate of contract v1", prove.record_gate, self.root, "mood", "v1", True, ev, "root")
        self.assertFalse(prove.gate_status(self.root, doc, "v1")["human"]["satisfied"])
        row = prove.record_gate(self.root, "human", "v1", True, ev, "root", owner_quote=OWNER, now=NOW)
        self.assertEqual(row, {"gate": "human", "version": "v1", "satisfied": True, "evidence": ev, "by": "root",
                               "owner_quote": OWNER, "at": NOW})
        prove.record_gate(self.root, "fact", "v1", True, ev, "root", now=NOW)
        prove.record_gate(self.root, "fact", "v1", False, "The claims audit found a date with no source line.", "root", now=LATER)
        status = prove.gate_status(self.root, doc, "v1")
        self.assertEqual((status["human"]["satisfied"], status["fact"]["satisfied"], status["rights"]["satisfied"]),
                         (True, False, False))
        self.assertEqual(len((self.root / "prove" / "gates.jsonl").read_text(encoding="utf-8").splitlines()), 3)


    def test_a_satisfied_owner_gate_row_without_the_owners_words_does_not_count(self):
        doc = self.frozen()
        self.accept_everything()
        self.assertEqual(prove.verdict(self.root, "v1")["verdict"], "ACCEPTED")
        ev = self.evidence()
        for quote in (None, "  "):                    # a row no command writes: appended by hand
            prove._append(prove.gates_path(self.root), {"gate": "human", "version": "v1", "satisfied": True,
                                                        "evidence": ev, "by": "root", "owner_quote": quote, "at": LATER})
            self.assertFalse(prove.gate_status(self.root, doc, "v1")["human"]["satisfied"])
            got = prove.verdict(self.root, "v1")
            self.assertEqual((got["verdict"], got["reasons"]),
                             ("ACCEPTANCE PENDING", ["gate human (Owner's publish decision) is not satisfied"]))
        prove._append(prove.gates_path(self.root), {"gate": "fact", "version": "v1", "satisfied": True, "evidence": ev,
                                                    "by": "root", "owner_quote": None, "at": LATER})
        self.assertTrue(prove.gate_status(self.root, doc, "v1")["fact"]["satisfied"])   # not the owner's gate


    def test_the_older_human_viewer_gate_takes_an_independent_review_of_that_master(self):
        """Owner, 24 December 2026: no person is asked to watch; the review is cited, never the owner's words."""
        old = contract()
        for gate in old["gates"]:
            if gate["id"] == "human":
                gate["name"] = prove.PERSON_VIEWING_GATE
        doc = self.frozen(old)
        ev = self.evidence()
        self.refused("needs no person", prove.record_gate, self.root, "human", "v1", True, ev, "root")
        review = self.root / indreview.DIR / "watch.json"
        review.parent.mkdir(parents=True, exist_ok=True)
        review.write_text(json.dumps({
            "schema": indreview.SCHEMA, "reviewer": "reviewer-agent", "reviewer_kind": "agent", "maker": "root",
            "at": NOW, "verdict": "accept", "subjects": [{"kind": "film_master", "sha256": sha(1)}],
            "checked": ["the whole master"], "findings": [], "listening": "nobody"}), encoding="utf-8")
        row = prove.record_gate(self.root, "human", "v1", True, ev, "root", now=NOW)
        self.assertEqual((row["owner_quote"], row["independent_review"]["reviewer"]), (None, "reviewer-agent"))
        self.assertTrue(prove.gate_status(self.root, doc, "v1")["human"]["satisfied"])
        review.unlink()                                   # the cited review is gone: the gate is open again
        self.assertFalse(prove.gate_status(self.root, doc, "v1")["human"]["satisfied"])


class VerdictTests(Base):
    def test_negative_tests_alone_do_not_accept_a_film(self):
        self.frozen()
        self.accept_everything(negative=True)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"]),
                         ("ACCEPTANCE PENDING", ["mandatory requirement R-fact-1 is NOT TESTED",
                                                 "mandatory requirement R-visual-1 is NOT TESTED",
                                                 "rejection criterion X-watermark is NOT TESTED: no test shows the film is free of it"]))

    def test_acceptance_needs_an_independent_reviewer_who_inspected_the_whole_master(self):
        self.frozen()
        self.accept_everything(independent=False)                       # the maker scores the whole master at 95
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["score"]), ("ACCEPTANCE PENDING", 95.0))
        self.assertEqual(len(got["reasons"]), 1)
        self.assertTrue(got["reasons"][0].startswith("no independent reviewer inspected the whole master"))
        prove.record_score(self.root, "v1", "reviewer-b", all_scores(9.5), dict(INSPECTED, full_master=False),
                           independent=True, now=LATER)                 # independent, but of samples only
        got = prove.verdict(self.root, "v1")
        self.assertEqual(len(got["reasons"]), 1)
        self.assertTrue(got["reasons"][0].startswith("no independent reviewer inspected the whole master"))
        prove.record_score(self.root, "v1", "reviewer-b", all_scores(9.5), dict(INSPECTED), independent=True, now=LATER)
        self.assertEqual(prove.verdict(self.root, "v1")["verdict"], "ACCEPTED")

    def test_a_maker_who_inspected_nothing_cannot_score_a_film_to_acceptance(self):
        doc = self.frozen()
        self.accept_everything(independent=False, score=10,
                               inspected={"frames": 0, "audio_heard": False, "full_master": False,
                                          "not_inspected": ["everything"]})
        card = prove.score_summary(self.root, doc, "v1")
        self.assertEqual((card["unscored"], card["median"]), (["visual", "audio"], None))
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["score"]), ("ACCEPTANCE PENDING", None))
        self.assertEqual(got["reasons"][:2], ["dimension visual has no score: no reviewer inspected it",
                                              "dimension audio has no score: no reviewer inspected it"])
        self.assertTrue(got["reasons"][2].startswith("no independent reviewer inspected the whole master"))
        self.assertEqual(got["reasons"][3:], ["not inspected by any reviewer: everything"])

    def test_maker_and_sample_marks_do_not_lift_the_score(self):
        self.frozen()
        self.accept_everything(score=8.8)                               # the independent whole-master reviewer: 88
        for name in ("maker-1", "maker-2"):
            prove.record_score(self.root, "v1", name, all_scores(10), dict(INSPECTED), now=LATER)
        prove.record_score(self.root, "v1", "sampler", all_scores(10), dict(INSPECTED, full_master=False),
                           independent=True, now=LATER)
        got = prove.verdict(self.root, "v1")
        self.assertEqual(got["verdict"], "ACCEPTANCE PENDING")
        self.assertTrue(got["reasons"][0].startswith("the independent whole-master score 88 is below"), got["reasons"])

    def test_rounding_does_not_carry_a_score_over_the_pass_mark(self):
        card = {"scorecard": {"dimensions": [{"id": k, "weight": w} for k, w in
                                             (("a", 25), ("b", 20), ("c", 20), ("d", 15), ("e", 10), ("f", 10))]}}
        values = dict({k: 9 for k in "bcdef"}, a=8.999)                        # exactly 89.9975
        self.assertEqual(prove._weighted(card, values), 90.0)                   # what is shown
        self.assertEqual(prove._short_of(card, values, 90), 89.9975)            # what the pass mark is held against
        self.assertIsNone(prove._short_of(card, {k: 9 for k in "abcdef"}, 90))  # exactly the mark passes

    def test_a_voice_or_music_score_needs_a_reviewer_who_heard_it(self):
        row = {"inspected": {"frames": 10, "audio_heard": False, "full_master": True, "not_inspected": []}}
        self.assertFalse(prove._inspected(row, "voice_music_captions"))
        self.assertTrue(prove._inspected(row, "motion_continuity"))
        self.assertFalse(prove._inspected({"inspected": dict(row["inspected"], frames=0)}, "motion_continuity"))

    def test_what_no_reviewer_inspected_holds_the_verdict(self):
        self.frozen()
        self.accept_everything(inspected=dict(INSPECTED, not_inspected=["captions"]))
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"]),
                         ("ACCEPTANCE PENDING", ["not inspected by any reviewer: captions"]))
        prove.record_score(self.root, "v1", "reviewer-b", all_scores(9.5), dict(INSPECTED), now=LATER)
        self.assertEqual(prove.verdict(self.root, "v1")["verdict"], "ACCEPTED")

    def test_an_audio_score_from_a_reviewer_who_did_not_hear_it_is_no_score(self):
        doc = self.frozen()
        self.accept_everything(inspected=dict(INSPECTED, audio_heard=False))     # audio scored 9.5 without hearing it
        card = prove.score_summary(self.root, doc, "v1")
        self.assertEqual((card["dimension_medians"]["audio"], card["unscored"], card["not_inspected"]),
                         (None, ["audio"], ["audio"]))
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"]),
                         ("ACCEPTANCE PENDING", ["dimension audio has no score: no reviewer inspected it"]))
        prove.record_score(self.root, "v1", "listener", dict(all_scores(None), audio=9),
                           {"frames": 0, "audio_heard": True, "full_master": True,
                            "not_inspected": [d for d in DIMENSIONS if d != "audio"]},
                           independent=True, now=LATER)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["score"]), ("ACCEPTED", 94.5))

    def test_iterations_are_counted_from_the_registered_versions(self):
        doc = contract()
        doc["budget"]["iterations_max"] = 1
        self.frozen(doc)
        for n in (2, 3):
            prove.register_version(self.root, f"v{n}", sha(n), by="root", spend=SPENT, now=LATER)
            self.accept_everything(f"v{n}")
        self.assertEqual(prove.verdict(self.root, "v2")["verdict"], "ACCEPTED")      # one version after the baseline
        got = prove.verdict(self.root, "v3")                                         # nothing was declared for it
        self.assertEqual((got["verdict"], got["reasons"]),
                         ("ACCEPTANCE PENDING", ["spend iterations 2 is over the budget iterations_max 1: v3 is 2 "
                                                 "versions after the baseline"]))

    def test_a_declared_iteration_count_above_the_counted_one_is_taken(self):
        put_contract(self.root, contract())
        prove.freeze(self.root, 1, "root", NOW)
        prove.register_version(self.root, "v1", sha(1), by="root", spend=dict(SPENT, iterations=4), now=NOW)
        self.accept_everything()
        self.assertEqual(prove.verdict(self.root, "v1")["reasons"], ["spend iterations 4 is over the budget iterations_max 3"])

    def test_a_budget_figure_with_no_recorded_spend_holds_the_verdict(self):
        put_contract(self.root, contract())
        prove.freeze(self.root, 1, "root", NOW)
        prove.register_version(self.root, "v1", sha(1), by="root", spend={"modal_usd": 2}, now=NOW)
        self.accept_everything()
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"]), ("ACCEPTANCE PENDING", [
            "spend colab_cu is not recorded for v1: the budget colab_cu_max 100 is not shown to hold",
            "spend hosted_credits is not recorded for v1: the budget hosted_credits_max 0 is not shown to hold",
            "spend wall_hours is not recorded for v1: the budget wall_hours_max 24 is not shown to hold"]))

    def test_accepted_only_when_everything_holds(self):
        self.frozen()
        got = prove.verdict(self.root, "v1")
        self.assertEqual(got["verdict"], "ACCEPTANCE PENDING")
        self.assertIn("no reviewer score is recorded", got["reasons"])
        self.accept_everything()
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"], got["score"], got["threshold"]), ("ACCEPTED", [], 95.0, 90))
        self.assertTrue(all(g["satisfied"] for g in got["gates"].values()))
        self.assertEqual(got["open_defects"], {"critical": [], "high": [], "medium": [], "low": []})
        self.assertEqual(got["tests"]["requirements"]["R-aud-1"], "NOT TESTED")     # a hypothesis does not block

    def test_a_requirement_with_no_test_blocks_acceptance(self):
        self.frozen()
        self.accept_everything()
        prove.register_version(self.root, "v2", sha(2), by="root", spend=SPENT, now=LATER)
        ev = self.evidence("review/sheet-v2.png")
        for gate in prove.load_contract(self.root)["gates"]:
            prove.record_gate(self.root, gate["id"], "v2", True, ev, "root",
                              owner_quote=OWNER if gate["owner_only"] else None, now=LATER)
        prove.record_score(self.root, "v2", "reviewer-a", all_scores(9.8), dict(INSPECTED), independent=True, now=LATER)
        prove.record_test(self.root, "T-1", "R-fact-1", "v2", "e", "a", ev, "PASS", "root", now=LATER)
        got = prove.verdict(self.root, "v2")                       # v1's tests do not carry over to v2
        self.assertEqual(got["verdict"], "ACCEPTANCE PENDING")
        self.assertEqual(got["reasons"], ["mandatory requirement R-visual-1 is NOT TESTED",
                                          "rejection criterion X-watermark is NOT TESTED: no test shows the film is free of it"])
        self.assertEqual(got["tests"]["rejections_not_tested"], ["X-watermark"])

    def test_a_rejection_criterion_nobody_tested_holds_the_verdict(self):
        self.frozen()
        self.accept_everything()
        self.assertEqual(prove.verdict(self.root, "v1")["verdict"], "ACCEPTED")
        prove.register_version(self.root, "v2", sha(2), by="root", spend=SPENT, now=LATER)
        ev = self.evidence("review/sheet-v2.png")
        for gate in prove.load_contract(self.root)["gates"]:
            prove.record_gate(self.root, gate["id"], "v2", True, ev, "root",
                              owner_quote=OWNER if gate["owner_only"] else None, now=LATER)
        prove.record_score(self.root, "v2", "reviewer-a", all_scores(9.8), dict(INSPECTED), independent=True, now=LATER)
        for n, rid in enumerate(("R-fact-1", "R-visual-1"), 1):         # every requirement, but not the criterion
            prove.record_test(self.root, f"T-{n}", rid, "v2", "e", "a", ev, "PASS", "root", now=LATER)
        got = prove.verdict(self.root, "v2")
        self.assertEqual((got["verdict"], got["reasons"]), ("ACCEPTANCE PENDING", ["rejection criterion X-watermark is NOT TESTED: no test shows the film is free of it"]))
        prove.record_test(self.root, "T-3", "X-watermark", "v2", "no watermark", "none in 96 frames", ev, "PASS", "root",
                          now=LATER)
        self.assertEqual(prove.verdict(self.root, "v2")["verdict"], "ACCEPTED")

    def test_a_high_score_never_overrides_a_failed_gate(self):
        self.frozen()
        self.accept_everything(score=9.9)
        prove.record_gate(self.root, "rights", "v1", False, "The music licence has not been read.", "root", now=LATER)
        got = prove.verdict(self.root, "v1")
        self.assertEqual(got["score"], 99.0)
        self.assertNotEqual(got["verdict"], "ACCEPTED")
        self.assertEqual(got["verdict"], "ACCEPTANCE PENDING")
        self.assertEqual(got["reasons"], ["gate rights (Copyright and commercial-use compliance) is not satisfied"])

    def test_an_unscored_dimension_blocks_acceptance_when_all_else_passes(self):
        self.frozen()
        self.accept_everything(scores=dict(all_scores(10), audio=None), inspected=DEAF)
        got = prove.verdict(self.root, "v1")
        self.assertTrue(all(g["satisfied"] for g in got["gates"].values()))
        self.assertEqual((got["verdict"], got["score"]), ("ACCEPTANCE PENDING", None))
        self.assertEqual(got["reasons"], ["dimension audio has no score: no reviewer inspected it"])
        prove.add_defect(self.root, "v1", "visual", "critical", "A frame is black.", "assembly", "reviewer-a", now=NOW)
        self.assertEqual(prove.verdict(self.root, "v1")["verdict"], "REJECTED")
        prove.resolve_defect(self.root, "D-001", "wontfix", {"reason": "a fade"}, "root", LATER, owner_quote="It is a fade.")
        prove.record_score(self.root, "v1", "listener", dict(all_scores(None), audio=9),
                           {"frames": 0, "audio_heard": True, "full_master": True,
                            "not_inspected": [d for d in DIMENSIONS if d != "audio"]}, independent=True, now=LATER)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"], got["score"]), ("ACCEPTED", [], 99.0))

    def test_an_open_critical_defect_rejects_and_an_open_high_one_holds(self):
        self.frozen()
        self.accept_everything()
        prove.add_defect(self.root, "v1", "audio", "high", "A click at the cut.", "assembly", "reviewer-a", now=NOW)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["open_defects"]["high"]), ("ACCEPTANCE PENDING", ["D-001"]))
        prove.add_defect(self.root, "v1", "visual", "critical", "The lead has two left hands for 3 s.",
                         "generation_algorithm", "reviewer-a", t_start=12, t_end=15, now=NOW)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["open_defects"]["critical"]), ("REJECTED", ["D-002"]))
        self.assertIn("open critical defect(s): D-002", got["reasons"])
        prove.add_defect(self.root, "v1", "caption", "low", "A comma is missing.", "assembly", "reviewer-a", now=NOW)
        self.assertEqual(prove.verdict(self.root, "v1")["open_defects"]["low"], ["D-003"])

    def test_a_mandatory_fail_or_a_met_rejection_criterion_rejects(self):
        self.frozen()
        self.accept_everything()
        ev = self.evidence()
        prove.record_test(self.root, "T-3", "X-watermark", "v1", "no watermark", "a watermark at 00:12", ev, "FAIL", "root", now=LATER)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"]), ("REJECTED", ["rejection criterion X-watermark has a FAIL test"]))
        prove.record_test(self.root, "T-3", "X-watermark", "v1", "no watermark", "none", ev, "PASS", "root", now=LATER)
        prove.record_test(self.root, "T-1", "R-fact-1", "v1", "0 claims", "1 unsupported claim", ev, "FAIL", "root", now=LATER)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"]), ("REJECTED", ["mandatory requirement R-fact-1 is FAIL"]))

    def test_a_score_below_the_threshold_or_a_spend_over_budget_holds(self):
        put_contract(self.root, contract())
        prove.freeze(self.root, 1, "root", NOW)
        self.refused("spend key 'gpu' is not one of", prove.register_version, self.root, "v1", sha(1), by="root",
                     spend={"gpu": 1}, now=NOW)
        prove.register_version(self.root, "v1", sha(1), by="root", spend=dict(SPENT, modal_usd=12.5, iterations=2),
                               now=NOW)
        self.accept_everything(score=8.9)
        got = prove.verdict(self.root, "v1")
        self.assertEqual(got["verdict"], "ACCEPTANCE PENDING")
        self.assertEqual(got["reasons"], ["median weighted score 89 is below the threshold 90",
                                          "spend modal_usd 12.5 is over the budget modal_usd_max 10"])

    def test_no_verdict_on_a_contract_changed_after_the_freeze(self):
        self.frozen()
        self.accept_everything()
        edit_contract(self.root, 1, lambda d: d["scorecard"].update(threshold=10))
        self.refused("contract v1 changed after it was frozen", prove.verdict, self.root, "v1")
        self.refused("contract v1 changed after it was frozen", prove.report, self.root, "v1")

    def test_compare_detects_a_regression_and_a_superior_version(self):
        self.frozen()
        self.accept_everything(score=8.0)
        prove.add_defect(self.root, "v1", "visual", "high", "The lamp post bends.", "generation_algorithm", "reviewer-a", now=NOW)
        prove.register_version(self.root, "v2", sha(2), by="root", now=LATER)
        ev = self.evidence("review/sheet-v2.png")
        prove.resolve_defect(self.root, "D-001", "fixed", {"fixed_in": "v2", "evidence": ev, "regression_checked": True}, "root", LATER)
        prove.record_score(self.root, "v2", "reviewer-a", dict(all_scores(8.0), visual=9.5), dict(INSPECTED), now=LATER)
        prove.record_test(self.root, "T-1", "R-fact-1", "v2", "e", "a", ev, "PASS", "root", now=LATER)
        prove.record_test(self.root, "T-2", "R-visual-1", "v2", "0 frames", "a new smear in shot 4", ev, "FAIL", "root", now=LATER)
        got = prove.compare(self.root, "v1", "v2")
        self.assertEqual(got["tests_regressed"], ["T-2", "T-3"])              # T-3 was PASS in v1 and is not tested in v2
        self.assertEqual((got["defects_fixed"], got["defects_new"]), (["D-001"], []))
        self.assertEqual(got["dimensions"]["visual"], {"a": 8.0, "b": 9.5, "delta": 1.5})
        self.assertEqual(got["dimensions"]["story"]["delta"], 0.0)
        self.assertEqual((got["superior"], got["result"]), (False, "regressed"))
        prove.record_test(self.root, "T-2", "R-visual-1", "v2", "0 frames", "0 frames", ev, "PASS", "root", now=LATER)
        prove.record_test(self.root, "T-3", "X-watermark", "v2", "none", "none", ev, "PASS", "root", now=LATER)
        got = prove.compare(self.root, "baseline", "v2")
        self.assertEqual((got["tests_regressed"], got["superior"], got["result"]), ([], True, "superior"))
        prove.add_defect(self.root, "v2", "audio", "critical", "The narration drops out.", "assembly", "reviewer-a", now=LATER)
        got = prove.compare(self.root, "v1", "v2")
        self.assertEqual((got["defects_new"], got["superior"]), (["D-002"], False))
        self.refused("a later version", prove.compare, self.root, "v2", "v1")

    def test_compare_without_any_improvement_is_not_superior(self):
        self.frozen()
        self.accept_everything()
        prove.register_version(self.root, "v2", sha(2), by="root", now=LATER)
        self.accept_everything("v2")
        got = prove.compare(self.root, "v1", "v2")
        self.assertEqual((got["superior"], got["result"], got["improvements"]), (False, "not superior", []))


class TraceabilityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        for rel in ("skills/tool/software/eav/prove.py", "skills/tool/software/tests/test_prove.py",
                    "production/audiovisual/sample-title/prove/report-v2.md"):
            (self.repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / rel).write_text("x", encoding="utf-8")

    def row(self, **kw) -> dict:
        row = {"id": "E-1", "requirement": "A film is accepted only against a frozen contract.",
               "implementation": ["skills/tool/software/eav/prove.py"],
               "evidence": ["skills/tool/software/tests/test_prove.py::VerdictTests"],
               "runtime_behaviour": "prove-verdict refuses a changed contract",
               "acceptance_test": "tests/test_prove.py", "result": "all passed",
               "status": "VERIFIED THROUGH SEPARATE TESTING"}
        row.update(kw)
        return row

    def check(self, *rows) -> list:
        return prove.validate_traceability({"schema": "eav.prove-traceability/1", "rows": list(rows)}, self.repo)

    def test_the_seven_statuses(self):
        self.assertEqual(prove.STATUSES, ("VERIFIED IN REAL PRODUCTION", "VERIFIED THROUGH SEPARATE TESTING",
                                          "IMPLEMENTED — VALIDATION PENDING", "PARTIALLY VERIFIED", "FAILED",
                                          "NOT EXERCISED", "BLOCKED"))
        self.assertEqual(self.check(self.row()), [])
        self.assertEqual(self.check(self.row(status="DONE")), ["row E-1: status 'DONE' is not one of the seven statuses"])
        self.assertEqual(self.check(self.row(), self.row()), ["row id E-1 is used twice"])
        self.assertEqual(prove.validate_traceability({"schema": "other", "rows": []}, self.repo),
                         ["schema is not eav.prove-traceability/1", "the file has no row"])

    def test_implementation_paths_must_exist(self):
        got = self.check(self.row(implementation=["skills/tool/software/eav/prove.py", "skills/tool/software/eav/gone.py"]))
        self.assertEqual(got, ["row E-1: implementation path not found: skills/tool/software/eav/gone.py"])
        self.assertEqual(self.check(self.row(implementation=[])), ["row E-1: no implementation path"])

    def test_verified_in_production_needs_a_production_path(self):
        row = self.row(status="VERIFIED IN REAL PRODUCTION")
        self.assertEqual(self.check(row), ["row E-1: VERIFIED IN REAL PRODUCTION needs evidence that names an existing "
                                           "path under production/"])
        row["evidence"] = ["the second film passed, see production/audiovisual/sample-title/prove/report-v9.md"]
        self.assertEqual(len(self.check(row)), 1)
        row["evidence"] = ["the verdict in production/audiovisual/sample-title/prove/report-v2.md (ACCEPTED)."]
        self.assertEqual(self.check(row), [])

    def test_verified_by_testing_needs_a_tests_file(self):
        for evidence in ([], ["all tests pass"], ["skills/tool/software/tests/test_gone.py"],
                         ["production/audiovisual/sample-title/prove/report-v2.md"]):
            self.assertEqual(self.check(self.row(evidence=evidence)),
                             ["row E-1: VERIFIED THROUGH SEPARATE TESTING needs evidence that names an existing tests/ file"])

    def test_blocked_and_failed_need_a_result(self):
        for status in ("BLOCKED", "FAILED"):
            self.assertEqual(self.check(self.row(status=status, result=" ")),
                             [f"row E-1: {status} needs a result that says why"])
            self.assertEqual(self.check(self.row(status=status, result="no GPU session was available")), [])
        for status in ("IMPLEMENTED — VALIDATION PENDING", "PARTIALLY VERIFIED", "NOT EXERCISED"):
            self.assertEqual(self.check(self.row(status=status, evidence=[], result="")), [])


HYPOTHESES = [{"id": "H-1", "decision": "Open on the turn of the story, not the title card.",
               "metric": "retention_30s", "direction": "up", "comparison": "the channel's last film",
               "comparison_value": 0.62},
              {"id": "H-2", "decision": "A single-figure thumbnail.", "metric": "ctr", "direction": "up",
               "comparison": "the channel's 28-day average"}]


class MeasureTests(Base):
    def test_the_plan_fixes_windows_metrics_and_hypotheses(self):
        self.frozen()
        self.assertEqual(prove.WINDOWS, ("24h", "72h", "7d", "28d", "90d"))
        self.assertEqual(len(prove.METRICS), 12)
        self.refused("metric 'likes' is not one of", prove.measure_plan, self.root, "v1",
                     [dict(HYPOTHESES[0], metric="likes")], NOW)
        self.refused("direction 'sideways' is not up or down", prove.measure_plan, self.root, "v1",
                     [dict(HYPOTHESES[0], direction="sideways")], NOW)
        self.refused("needs the comparison", prove.measure_plan, self.root, "v1", [dict(HYPOTHESES[1], comparison="")], NOW)
        self.refused("no hypothesis", prove.measure_plan, self.root, "v1", [], NOW)
        plan = prove.measure_plan(self.root, "v1", HYPOTHESES, NOW)
        self.assertEqual(plan, {"schema": "eav.measure-plan/1", "version": "v1", "windows": list(prove.WINDOWS),
                                "metrics": list(prove.METRICS), "hypotheses": HYPOTHESES, "written_at": NOW})
        self.assertEqual(json.loads((self.root / "prove" / "measure-plan.json").read_text(encoding="utf-8")), plan)
        self.assertEqual(prove.measure_plan(self.root, "v1", HYPOTHESES, LATER), plan)    # the same plan: unchanged
        self.refused("is not rewritten", prove.measure_plan, self.root, "v1", HYPOTHESES[:1], LATER)

    def test_an_observation_needs_known_metrics_a_window_and_a_source(self):
        self.frozen()
        self.refused("no measure plan", prove.measure_record, self.root, "v1", "7d", {"views": 10}, "export.csv", "root")
        prove.measure_plan(self.root, "v1", HYPOTHESES, NOW)
        self.refused("metric 'likes' is not one of", prove.measure_record, self.root, "v1", "7d", {"likes": 4}, "export.csv", "root")
        self.refused("window '14d' is not one of", prove.measure_record, self.root, "v1", "14d", {"views": 4}, "export.csv", "root")
        self.refused("needs the source", prove.measure_record, self.root, "v1", "7d", {"views": 4}, " ", "root")
        self.refused("no metric", prove.measure_record, self.root, "v1", "7d", {}, "export.csv", "root")
        self.refused("is not a number", prove.measure_record, self.root, "v1", "7d", {"views": "many"}, "export.csv", "root")
        row = prove.measure_record(self.root, "v1", "7d", {"views": 310, "ctr": 0.041}, "studio-export-7d.csv", "root", LATER)
        self.assertEqual(row, {"version": "v1", "window": "7d", "metrics": {"views": 310, "ctr": 0.041},
                               "source": "studio-export-7d.csv", "by": "root", "at": LATER})

    def test_the_commercial_verdict_stays_pending_until_the_data_exists(self):
        self.frozen()
        got = prove.measure_verdict(self.root, "v1", videos_published=0)
        self.assertEqual(got["commercial"], "PENDING")
        self.assertEqual(got["reasons"], ["no measure plan is written for v1", "no 28d observation is recorded",
                                          "0 of 10 videos are published"])
        prove.measure_plan(self.root, "v1", HYPOTHESES, NOW)
        prove.measure_record(self.root, "v1", "7d", {"views": 310, "retention_30s": 0.7}, "studio-export-7d.csv", "root", LATER)
        got = prove.measure_verdict(self.root, "v1", videos_published=25)
        self.assertEqual((got["commercial"], got["reasons"]),
                         ("PENDING", ["no 28d observation is recorded (the longest window recorded is 7d)"]))
        prove.measure_record(self.root, "v1", "28d", {"views": 900, "retention_30s": 0.58}, "studio-export-28d.csv", "root", LATER)
        got = prove.measure_verdict(self.root, "v1", videos_published=9)
        self.assertEqual((got["commercial"], got["reasons"]), ("PENDING", ["9 of 10 videos are published"]))
        self.assertEqual(prove.measure_verdict(self.root, "v1", min_videos=5, videos_published=9)["commercial"],
                         "EVIDENCE AVAILABLE")

    def test_evidence_is_reported_as_numbers_never_as_success(self):
        self.frozen()
        prove.measure_plan(self.root, "v1", HYPOTHESES, NOW)
        prove.measure_record(self.root, "v1", "28d", {"views": 900, "retention_30s": 0.58}, "studio-export-28d.csv", "root", LATER)
        got = prove.measure_verdict(self.root, "v1", videos_published=10)
        self.assertEqual((got["commercial"], got["reasons"]), ("EVIDENCE AVAILABLE", []))
        first, second = got["hypotheses"]
        self.assertEqual((first["observed"], first["comparison_value"], first["outcome"], first["matches_direction"]),
                         (0.58, 0.62, "down", False))
        self.assertEqual((second["observed"], second["outcome"], second["matches_direction"]), (None, "not observed", None))
        prove.measure_record(self.root, "v1", "28d", {"retention_30s": 0.66, "ctr": 0.05}, "studio-export-28d-b.csv", "root", LATER)
        first, second = prove.measure_verdict(self.root, "v1", videos_published=10)["hypotheses"]
        self.assertEqual((first["outcome"], first["matches_direction"]), ("up", True))
        self.assertEqual((second["observed"], second["outcome"], second["matches_direction"]),
                         (0.05, "no comparison value", None))
        self.assertNotIn("success", json.dumps(prove.measure_verdict(self.root, "v1", videos_published=10)).lower())


class ReportTests(Base):
    def test_the_report_has_the_exact_table_header_and_every_section(self):
        self.frozen()
        ev = self.evidence()
        prove.record_test(self.root, "T-1", "R-fact-1", "v1", "0 unsupported | claims", "0 found", ev, "PASS", "root", now=NOW)
        prove.add_defect(self.root, "v1", "visual", "high", "The lamp post bends.", "generation_algorithm", "reviewer-a",
                         t_start=41, t_end=44.5, scene="s003", now=NOW)
        prove.add_defect(self.root, "v1", "audio", "medium", "A click at the cut.", "assembly", "reviewer-a",
                         t_start=3, t_end=3.2, now=NOW)
        prove.record_score(self.root, "v1", "reviewer-a", dict(all_scores(9), audio=None),
                           {"frames": 48, "audio_heard": False, "full_master": False, "not_inspected": ["audio", "captions"]},
                           now=NOW)
        text = prove.report(self.root, "v1")
        self.assertIn("\nTEST ID | REQUIREMENT | EXPECTED RESULT | ACTUAL RESULT | EVIDENCE | PASS/FAIL/NOT TESTED\n", text)
        self.assertIn("T-1 | R-fact-1 | 0 unsupported \\| claims | 0 found | review/sheet-v1.png | PASS", text)
        self.assertIn("(no test) | R-visual-1 |", text)
        for heading in ("## Contract", "## Versions", "## Tests", "## Defects by timestamp", "## Scores", "## Gates",
                        "## Verdict", "## Not inspected"):
            self.assertIn(heading, text)
        self.assertIn(prove.load_contract(self.root, 1)["frozen"]["sha256"], text)
        self.assertLess(text.index("A click at the cut."), text.index("The lamp post bends."))   # by timestamp
        self.assertIn("ACCEPTANCE PENDING", text)
        self.assertIn("mandatory requirement R-visual-1 is NOT TESTED", text)
        self.assertIn("dimension audio has no score: no reviewer inspected it", text)
        tail = text[text.index("## Not inspected"):]
        for item in ("audio", "captions", "full_master"):
            self.assertIn(item, tail)
        self.assertEqual(text, prove.report(self.root, "v1"))                 # the same ledgers give the same report


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


class CliTests(Base):
    def write(self, name, data) -> str:
        path = self.root.parent / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return str(path)

    def fill(self) -> None:
        """What a person adds to the skeleton before the freeze: requirements, rejection criteria and a budget."""
        made = contract()
        edit_contract(self.root, 1, lambda d: d.update(requirements=made["requirements"], budget=made["budget"],
                                                       rejection_criteria=made["rejection_criteria"]))

    def test_the_lane_is_registered(self):
        self.assertIn("cli_prove", cli.LANE_MODULES)
        cli._parser()
        for name in ("prove-init", "prove-check", "prove-freeze", "prove-new-version", "prove-version", "prove-test",
                     "prove-defect", "prove-resolve", "prove-score", "prove-gate", "prove-verdict", "prove-compare",
                     "prove-report", "prove-trace", "measure-plan", "measure-record", "measure-verdict"):
            self.assertIn(name, cli.COMMANDS)
            self.assertEqual(cli.COMMANDS[name].__module__, "eav.cli_prove")

    def test_round_trip_to_an_accepted_verdict(self):
        r = self.root
        code, out = run("prove-init", "--root", r, "--title", "sample-title", "--prompt", "A four-minute film")
        self.assertEqual(code, 0, out)
        self.assertIn("contract-v1.json", out)
        self.assertEqual(run("prove-init", "--root", r, "--title", "sample-title", "--prompt", "again")[0], 2)
        code, out = run("prove-check", "--root", r)
        self.assertEqual(code, 1)
        self.assertIn("the contract has no requirement", out)
        self.assertEqual(run("prove-freeze", "--root", r, "--by", "root")[0], 2)
        self.fill()
        self.assertEqual(run("prove-check", "--root", r)[0], 0)
        code, out = run("prove-freeze", "--root", r, "--by", "root")
        self.assertEqual(code, 0, out)
        self.assertIn("contract v1 frozen", out)
        self.assertEqual(run("prove-freeze", "--root", r, "--by", "root")[0], 2)

        (r / "plan.json").write_text("{}", encoding="utf-8")
        self.assertEqual(run("prove-version", "--root", r, "--version", "v1", "--film-sha256", sha(1), "--duration", "240",
                             "--manifest", "plan.json", "--note", "first cut", "--spend", self.write("spend.json", SPENT),
                             "--by", "root")[0], 0)
        code, out = run("prove-version", "--root", r, "--version", "v1", "--film-sha256", sha(5), "--by", "root")
        self.assertEqual(code, 2)
        self.assertIn("v1 is immutable", out)
        self.assertEqual(run("prove-verdict", "--root", r, "--version", "v1")[0], 1)

        ev = self.evidence()
        self.assertEqual(run("prove-test", "--root", r, "--test-id", "T-1", "--requirement", "R-fact-1", "--version", "v1",
                             "--expected", "0 claims", "--actual", "0 claims", "--evidence", "review/none.png",
                             "--result", "PASS", "--by", "root")[0], 2)
        for n, rid in enumerate(("R-fact-1", "R-visual-1", "X-watermark"), 1):
            code, out = run("prove-test", "--root", r, "--test-id", f"T-{n}", "--requirement", rid, "--version", "v1",
                            "--expected", "none", "--actual", "none", "--evidence", ev, "--result", "PASS", "--by", "root")
            self.assertEqual(code, 0, out)
        self.assertEqual(run("prove-test", "--root", r, "--test-id", "T-9", "--requirement", "R-aud-1", "--version", "v1",
                             "--expected", "retention", "--actual", "not published", "--evidence", "",
                             "--result", "NOT TESTED", "--negative", "--by", "root")[0], 0)

        code, out = run("prove-defect", "--root", r, "--version", "v1", "--modality", "audio", "--severity", "critical",
                        "--description", "The narration drops out.", "--root-cause", "assembly", "--found-by",
                        "reviewer-a", "--t-start", "12", "--t-end", "14.5", "--scene", "s002", "--systemic")
        self.assertEqual(code, 0, out)
        self.assertIn("D-001", out)
        code, out = run("prove-verdict", "--root", r, "--version", "v1")
        self.assertEqual(code, 1)
        self.assertIn("REJECTED", out)
        self.assertEqual(run("prove-resolve", "--root", r, "--id", "D-001", "--status", "accepted", "--reason", "brief",
                             "--by", "root")[0], 2)
        self.assertEqual(run("prove-resolve", "--root", r, "--id", "D-001", "--status", "accepted", "--reason", "brief",
                             "--owner-quote", "Leave it.", "--by", "root")[0], 0)

        scores = self.write("scores.json", {"scores": all_scores(9.5), "inspected": INSPECTED, "notes": "whole master"})
        self.assertEqual(run("prove-score", "--root", r, "--version", "v1", "--reviewer", "reviewer-a", "--scores", scores,
                             "--independent")[0], 0)
        self.assertEqual(run("prove-score", "--root", r, "--version", "v1", "--reviewer", "reviewer-b", "--scores",
                             self.write("flat.json", all_scores(9)))[0], 2)
        self.assertEqual(run("prove-gate", "--root", r, "--gate", "human", "--version", "v1", "--satisfied", "yes",
                             "--evidence", ev, "--by", "root")[0], 2)
        for gate in prove.DEFAULT_GATES:
            argv = ["prove-gate", "--root", r, "--gate", gate[0], "--version", "v1", "--satisfied", "yes", "--evidence",
                    ev, "--by", "root"] + (["--owner-quote", OWNER] if gate[2] else [])
            self.assertEqual(run(*argv)[0], 0)
        code, out = run("prove-verdict", "--root", r, "--version", "v1")
        self.assertEqual(code, 0, out)
        self.assertIn("ACCEPTED", out)

        target = r.parent / "report-v1.md"
        code, out = run("prove-report", "--root", r, "--version", "v1", "--out", target)
        self.assertEqual(code, 0, out)
        self.assertIn("TEST ID | REQUIREMENT | EXPECTED RESULT | ACTUAL RESULT | EVIDENCE | PASS/FAIL/NOT TESTED",
                      target.read_text(encoding="utf-8"))
        code, out = run("prove-report", "--root", r, "--version", "v1")
        self.assertIn("## Verdict", out)

    def test_a_changed_contract_stops_prove_test_and_prove_verdict(self):
        self.frozen()
        ev = self.evidence()
        edit_contract(self.root, 1, lambda d: d["scorecard"].update(threshold=50))
        code, out = run("prove-test", "--root", self.root, "--test-id", "T-1", "--requirement", "R-fact-1", "--version",
                        "v1", "--expected", "e", "--actual", "a", "--evidence", ev, "--result", "PASS", "--by", "root")
        self.assertEqual(code, 2)
        self.assertIn("contract v1 changed after it was frozen", out)
        self.assertFalse((self.root / "prove" / "tests.jsonl").exists())
        code, out = run("prove-verdict", "--root", self.root, "--version", "v1")
        self.assertEqual(code, 2)
        self.assertIn("contract v1 changed after it was frozen", out)
        code, out = run("prove-check", "--root", self.root)
        self.assertEqual(code, 1)
        self.assertIn("contract v1 changed after it was frozen", out)

    def test_new_version_compare_and_a_relaxation_from_the_command_line(self):
        self.frozen()
        self.accept_everything(score=8.0)
        code, out = run("prove-new-version", "--root", self.root, "--reason", "lower the bar", "--by", "root")
        self.assertEqual(code, 0, out)
        edit_contract(self.root, 2, lambda d: d["scorecard"].update(threshold=75))
        code, out = run("prove-check", "--root", self.root)
        self.assertEqual(code, 1)
        self.assertIn("scorecard threshold lowered from 90 to 75", out)
        self.assertEqual(run("prove-freeze", "--root", self.root, "--by", "root")[0], 2)
        code, out = run("prove-freeze", "--root", self.root, "--by", "root", "--owner-quote", "Use 75 for this film.")
        self.assertEqual(code, 0, out)
        self.assertIn("1 relaxation(s) recorded with the owner's words", out)
        self.assertEqual(run("prove-check", "--root", self.root)[0], 0)
        self.assertEqual(run("prove-verdict", "--root", self.root, "--version", "v1")[0], 0)   # 80 against 75

        self.assertEqual(run("prove-version", "--root", self.root, "--version", "v2", "--film-sha256", sha(2), "--by",
                             "root")[0], 0)
        code, out = run("prove-compare", "--root", self.root, "--a", "v1", "--b", "v2")
        self.assertEqual(code, 1)
        self.assertIn("regressed", out)
        self.assertIn("T-1", out)

    def test_deviations_from_the_command_line_and_beside_a_trace_row(self):
        self.frozen(contract_with_deviations())
        ev = self.evidence()
        base = ["prove-test", "--root", self.root, "--test-id", "T-1", "--requirement", "R-fact-1", "--version", "v1",
                "--expected", "the edition's text", "--actual", "2 differences, both approved", "--evidence", ev,
                "--result", "PASS", "--by", "root", "--deviations"]
        code, out = run(*base, "D-01,D-07")
        self.assertEqual(code, 2)
        self.assertIn("D-07 is not an approved deviation of R-fact-1", out)
        code, out = run(*base, "D-01, D-02")
        self.assertEqual(code, 0, out)
        self.assertIn("T-1 PASS (2 approved deviations: D-01, D-02) for R-fact-1 on v1", out)
        code, out = run("prove-report", "--root", self.root, "--version", "v1")
        self.assertIn("R-fact-1 PASS (2 approved deviations: D-01, D-02)", out)

        repo = self.root.parent / "repo"
        (repo / "tests").mkdir(parents=True)
        (repo / "tests" / "test_x.py").write_text("x", encoding="utf-8")
        rows = [{"id": "E-1", "requirement": "R-fact-1: the film keeps the edition's text.",
                 "implementation": ["tests/test_x.py"], "evidence": ["tests/test_x.py"], "runtime_behaviour": "b",
                 "acceptance_test": "t", "result": "passed", "status": "VERIFIED THROUGH SEPARATE TESTING"},
                {"id": "E-2", "requirement": "Hands are well formed (R-visual-1) and R-unknown-9 is ignored.",
                 "implementation": ["tests/test_x.py"], "evidence": [], "runtime_behaviour": "b",
                 "acceptance_test": "t", "result": "", "status": "NOT EXERCISED"}]
        trace = self.write("trace.json", {"schema": "eav.prove-traceability/1", "rows": rows})
        code, out = run("prove-trace", "--root", self.root, "--file", trace, "--repo", repo)
        self.assertEqual(code, 0, out)
        self.assertIn("E-1 [VERIFIED THROUGH SEPARATE TESTING] R-fact-1: the film keeps the edition's text.: "
                      "R-fact-1 PASS (2 approved deviations: D-01, D-02)", out)
        self.assertIn("R-visual-1 NOT TESTED", out)
        self.assertNotIn("R-unknown-9 ", out.split("E-2")[1].split(": R-visual-1")[1])
        self.assertEqual(run("prove-trace", "--root", self.root, "--file", trace, "--repo", repo, "--version", "v4")[0], 2)

    def test_prove_trace_and_the_measure_commands(self):
        repo = self.root.parent / "repo"
        (repo / "tests").mkdir(parents=True)
        (repo / "eav.py").write_text("x", encoding="utf-8")
        (repo / "tests" / "test_x.py").write_text("x", encoding="utf-8")
        row = {"id": "E-1", "requirement": "r", "implementation": ["eav.py"], "evidence": ["tests/test_x.py"],
               "runtime_behaviour": "b", "acceptance_test": "t", "result": "passed",
               "status": "VERIFIED THROUGH SEPARATE TESTING"}
        good = self.write("trace.json", {"schema": "eav.prove-traceability/1", "rows": [row]})
        bad = self.write("trace-bad.json", {"schema": "eav.prove-traceability/1",
                                            "rows": [dict(row, status="VERIFIED IN REAL PRODUCTION")]})
        self.assertEqual(run("prove-trace", "--root", self.root, "--file", good, "--repo", repo)[0], 0)
        code, out = run("prove-trace", "--root", self.root, "--file", bad, "--repo", repo)
        self.assertEqual(code, 1)
        self.assertIn("needs evidence that names an existing path under production/", out)

        self.frozen()
        hyp = self.write("hyp.json", HYPOTHESES)
        self.assertEqual(run("measure-record", "--root", self.root, "--version", "v1", "--window", "7d", "--metrics",
                             self.write("m.json", {"views": 12}), "--source", "export.csv", "--by", "root")[0], 2)
        self.assertEqual(run("measure-plan", "--root", self.root, "--version", "v1", "--hypotheses", hyp)[0], 0)
        self.assertEqual(run("measure-record", "--root", self.root, "--version", "v1", "--window", "28d", "--metrics",
                             self.write("m.json", {"views": 12, "retention_30s": 0.7}), "--source", "export.csv",
                             "--by", "root")[0], 0)
        self.assertEqual(run("measure-record", "--root", self.root, "--version", "v1", "--window", "28d", "--metrics",
                             self.write("m2.json", {"applause": 12}), "--source", "export.csv", "--by", "root")[0], 2)
        code, out = run("measure-verdict", "--root", self.root, "--version", "v1", "--videos-published", "3")
        self.assertEqual(code, 0, out)
        self.assertIn("commercial verdict PENDING", out)
        self.assertIn("3 of 10 videos are published", out)
        code, out = run("measure-verdict", "--root", self.root, "--version", "v1", "--videos-published", "10")
        self.assertEqual(code, 0, out)
        self.assertIn("EVIDENCE AVAILABLE", out)
        self.assertIn("H-1", out)
        self.assertNotIn("success", out.lower())


EDITION = "Once the old house stood by the river. Nobody came. It was the end, was it not? The lamp went out."
SPOKEN = "Once the old houses stood by the river.\nNobody came. It was the end, was it not, then? The lamp went out."
SRT = ("1\n00:00:01,000 --> 00:00:03,000\nA title card\n\n"
       "2\n00:00:05,000 --> 00:00:08,000\nOnce the old houses stood\nby the river.\n\n"
       "3\n00:00:08,500 --> 00:00:12,000\nNobody came. It was the end, was it not, then?\n\n"
       "4\n00:00:12,500 --> 00:00:14,000\nThe lamp went out.\n\n"
       "5\n00:00:20,000 --> 00:00:22,000\nA closing card\n")


class ExactText(Base):
    """The spoken text against the edition: only the contract's approved deviations may differ (16 Dec 2026)."""
    DEVS = [DEVIATION, DEVIATION_2]

    def test_the_approved_deviations_and_nothing_else_pass(self):
        got = prove.exact_text(EDITION, SPOKEN, self.DEVS)
        self.assertEqual((got["result"], got["approved_found"], got["approved_missing"], got["other_differences"]),
                         ("PASS", ["D-01", "D-02"], [], []))
        self.assertEqual(prove.exact_text(EDITION, EDITION)["result"], "PASS")

    def test_spacing_and_punctuation_are_not_compared_but_every_letter_is(self):
        self.assertEqual(prove.exact_text("Was it? No.", "was it\nNo", [])["result"], "FAIL")      # W against w
        self.assertEqual(prove.exact_text("Was it? No.", "Was it\n -- No", [])["result"], "PASS")

    def test_the_same_change_without_an_approval_fails(self):
        got = prove.exact_text(EDITION, SPOKEN, [])
        self.assertEqual(got["result"], "FAIL")
        self.assertEqual(len(got["other_differences"]), 2)
        self.assertEqual(prove.exact_text(EDITION, SPOKEN, [DEVIATION])["result"], "FAIL")

    def test_one_letter_removed_fails_beside_the_approved_deviations(self):
        got = prove.exact_text(EDITION, prove.one_letter_removed(SPOKEN), self.DEVS)
        self.assertEqual(got["result"], "FAIL")
        self.assertEqual(got["approved_found"], ["D-01", "D-02"])
        self.assertEqual(len(got["other_differences"]), 1)

    def test_an_approved_deviation_that_is_not_spoken_fails(self):
        got = prove.exact_text(EDITION, EDITION.replace("old house", "old houses"), self.DEVS)
        self.assertEqual((got["result"], got["approved_missing"]), ("FAIL", ["D-02"]))

    def test_a_deviation_whose_words_recur_in_the_edition_has_no_known_place(self):
        twice = "Once the old house. Then the old house again."
        first, second = "Once the old houses. Then the old house again.", "Once the old house. Then the old houses again."
        for spoken in (first, second, "Once the old houses. Then the old houses again."):
            got = prove.exact_text(twice, spoken, [DEVIATION])
            self.assertEqual((got["result"], got["approved_found"], got["approved_missing"]), ("FAIL", [], ["D-01"]))
            self.assertEqual(len(got["deviation_problems"]), 1)
            self.assertIn("approved deviation D-01: its edition text occurs 2 times in the edition",
                          got["deviation_problems"][0])
        placed = dict(DEVIATION, edition="Once the old house", spoken="Once the old houses")   # more words: one place
        got = prove.exact_text(twice, first, [placed])
        self.assertEqual((got["result"], got["approved_found"], got["deviation_problems"]), ("PASS", ["D-01"], []))
        got = prove.exact_text(twice, second, [placed])
        self.assertEqual((got["result"], got["approved_missing"]), ("FAIL", ["D-01"]))
        self.assertEqual(len(got["other_differences"]), 1)
        other = {"id": "D1", "edition": "ab", "spoken": "ac"}
        self.assertEqual(prove.exact_text("ab q ab", "ab q ac", [other])["result"], "FAIL")    # the other occurrence
        self.assertEqual(prove.exact_text("no no yes", "no yes", [{"id": "D1", "edition": "no", "spoken": "—"}])["result"], "FAIL")
        self.assertEqual(prove.exact_text("aaa", "aba", [{"id": "D1", "edition": "aa", "spoken": "ab"}])["result"], "FAIL")
        self.assertEqual(prove.exact_text("xx ab yy", "xx ac yy", [other])["deviation_problems"], [])

    def test_a_deviation_needs_letters_in_the_edition_to_say_where_it_goes(self):
        dash = {"id": "D-05", "edition": "—", "spoken": "uh"}
        for spoken in ("aa bb uh cc", "uh aa bb cc", "aa bb cc"):
            got = prove.exact_text("aa bb cc", spoken, [dash])
            self.assertEqual((got["result"], got["approved_found"], got["approved_missing"]), ("FAIL", [], ["D-05"]))
            self.assertIn("approved deviation D-05: the text asked for has no letter", got["deviation_problems"][0])
        doc = contract_with_deviations()
        doc["requirements"][0]["approved_deviations"][0]["edition"] = " — "
        self.assertEqual(prove.validate_contract(doc), [
            "requirement R-fact-1: approved deviation D-01: the text asked for has no letter or digit, so nothing "
            "says where the delivered text goes"])

    def test_overlapping_deviations_are_refused(self):
        got = prove.exact_text("ac", "xab", [{"id": "D0", "edition": "c", "spoken": ""},
                                             {"id": "D1", "edition": "ac", "spoken": "xab"}])
        self.assertEqual((got["result"], got["approved_found"], got["approved_missing"]), ("FAIL", [], ["D0", "D1"]))
        self.assertEqual(got["deviation_problems"], ["approved deviations D1 and D0 overlap in the edition"])
        both = [{"id": "D1", "edition": "abc", "spoken": "aXc"}, {"id": "D2", "edition": "cde", "spoken": "cYe"}]
        self.assertEqual(prove.exact_text("abcde", "aXcYe", both)["result"], "FAIL")
        beside = [{"id": "D1", "edition": "ab", "spoken": "aX"}, {"id": "D2", "edition": "cd", "spoken": "cY"}]
        got = prove.exact_text("abcd", "aXcY", beside)                # side by side is not overlapping
        self.assertEqual((got["result"], got["approved_found"]), ("PASS", ["D1", "D2"]))
        twice = [{"id": "D1", "edition": "ab", "spoken": "ax"}, {"id": "D1", "edition": "cd", "spoken": "cy"}]
        got = prove.exact_text("ab cd", "ax cy", twice)
        self.assertEqual((got["result"], got["deviation_problems"]), ("FAIL", ["approved deviation id D1 is used twice"]))

    def test_a_pass_means_every_deviation_was_made_once_at_its_only_place(self):
        import itertools
        import random
        rng = random.Random(16)
        passes = 0
        for _ in range(4000):
            a = "".join(rng.choice("abc") for _ in range(rng.randint(0, 8)))
            devs = [(f"D{i}", "".join(rng.choice("abc") for _ in range(rng.randint(0, 3))),
                     "".join(rng.choice("abcx") for _ in range(rng.randint(0, 3)))) for i in range(rng.randint(0, 3))]
            real = [d for d in devs if d[1] != d[2]]
            made = a                                             # a text made from the edition by some of them, in turn
            for _, e, s in rng.sample(real, len(real)):
                at = [p for p in range(len(made) - len(e) + 1) if made[p:p + len(e)] == e]
                if at and rng.random() < 0.8:
                    p = rng.choice(at)
                    made = made[:p] + s + made[p + len(e):]
            b = made if rng.random() < 0.7 else "".join(rng.choice("abcx") for _ in range(rng.randint(0, 9)))
            got = prove.exact_text(a, b, [{"id": i, "edition": e, "spoken": s} for i, e, s in devs])
            if got["result"] != "PASS":
                continue
            passes += 1
            places = [[p for p in range(len(a) - len(e) + 1) if a[p:p + len(e)] == e] for _, e, _ in real]
            self.assertTrue(all(e and len(at) == 1 for (_, e, _), at in zip(real, places)), (a, b, devs))
            spans = sorted((at[0], at[0] + len(e), s) for (_, e, s), at in zip(real, places))
            self.assertTrue(all(x[1] <= y[0] for x, y in itertools.pairwise(spans)), (a, b, devs))
            want = a
            for p, q, s in reversed(spans):
                want = want[:p] + s + want[q:]
            self.assertEqual(b, want, (a, devs))
            self.assertEqual(got["approved_found"], sorted(i for i, _, _ in real))
        self.assertGreater(passes, 300)

    def test_caption_text_takes_the_cues_inside_the_window(self):
        self.assertEqual(prove.caption_text(SRT, 4, 15),
                         "Once the old houses stood by the river. Nobody came. It was the end, was it not, then? "
                         "The lamp went out.")
        self.assertIn("A title card", prove.caption_text(SRT))
        self.assertEqual(prove.exact_text(EDITION, prove.caption_text(SRT, 4, 15), self.DEVS)["result"], "PASS")
        self.assertEqual(prove.exact_text(EDITION, prove.caption_text(SRT), self.DEVS)["result"], "FAIL")

    def test_edition_text_reads_units_and_refuses_another_shape(self):
        doc = {"units": [{"paragraphs": [{"text": "One. "}, {"text": "Two."}]}, {"paragraphs": [{"text": " Three."}]}]}
        self.assertEqual(prove.edition_text(doc), "One. Two. Three.")
        self.refused("units[].paragraphs[].text", prove.edition_text, {"chapters": []})

    def files(self):
        (self.root / "source.json").write_text(json.dumps(
            {"units": [{"paragraphs": [{"text": EDITION}]}]}), encoding="utf-8")
        (self.root / "film.srt").write_text(SRT, encoding="utf-8")
        return ["--edition", self.root / "source.json", "--spoken", self.root / "film.srt", "--from", 4, "--to", 15,
                "--requirement", "R-fact-1"]

    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main([str(a) for a in argv])
        return code, out.getvalue()

    def test_the_command_records_a_pass_with_the_deviations_and_a_negative_test(self):
        self.frozen(contract_with_deviations())
        args = self.files()
        code, out = self.run_cli("prove-exact-text", "--root", self.root, *args, "--test-id", "T-text", "--version",
                                 "v1", "--by", "root", "--out", self.root / "prove/evidence/text.json")
        self.assertEqual(code, 0, out)
        self.assertIn("PASS (2 approved deviations: D-01, D-02)", out)
        code, out = self.run_cli("prove-exact-text", "--root", self.root, *args, "--negative", "--test-id",
                                 "T-text-neg", "--version", "v1", "--by", "root", "--out",
                                 self.root / "prove/evidence/text-neg.json")
        self.assertEqual(code, 0, out)
        rows = {r["test_id"]: r for r in prove.tests(self.root, "v1")}
        self.assertEqual((rows["T-text"]["result"], rows["T-text"]["deviations"], rows["T-text"]["negative"]),
                         ("PASS", ["D-01", "D-02"], False))
        self.assertEqual((rows["T-text-neg"]["result"], rows["T-text-neg"]["negative"]), ("PASS", True))
        self.assertNotIn("deviations", rows["T-text-neg"])
        saved = json.loads((self.root / "prove/evidence/text-neg.json").read_text(encoding="utf-8"))
        self.assertEqual((saved["result"], saved["negative"]), ("FAIL", True))

    def test_the_command_fails_and_records_a_fail_when_nothing_is_approved(self):
        self.frozen()                                              # the same requirement with no approved deviation
        code, out = self.run_cli("prove-exact-text", "--root", self.root, *self.files(), "--test-id", "T-text",
                                 "--version", "v1", "--by", "root", "--out", self.root / "prove/evidence/text.json")
        self.assertEqual(code, 1, out)
        row = prove.tests(self.root, "v1")[-1]
        self.assertEqual(row["result"], "FAIL")
        self.assertNotIn("deviations", row)

    def test_the_command_reads_only_without_a_test_id_and_refuses_evidence_outside_the_root(self):
        put_contract(self.root, contract_with_deviations())        # a draft: the check can be run before the freeze
        code, out = self.run_cli("prove-exact-text", "--root", self.root, *self.files())
        self.assertEqual(code, 0, out)
        self.assertFalse(prove.tests_path(self.root).exists())
        self.assertNotIn("Next:", out)
        code, out = self.run_cli("prove-exact-text", "--root", self.root, *self.files(), "--test-id", "T-text")
        self.assertEqual(code, 2, out)                             # recording needs a frozen contract
        self.assertIn("STOP:", out)
        code, out = self.run_cli("prove-exact-text", "--root", self.root, *self.files(), "--requirement", "R-none")
        self.assertEqual(code, 2, out)



def floored(floor=80) -> dict:
    doc = contract()
    doc["scorecard"]["dimension_floor_pct"] = floor
    return doc


class DimensionFloorTests(Base):
    def test_a_dimension_under_the_floor_refuses_acceptance_although_the_total_passes(self):
        self.frozen(floored())
        scores = all_scores(10)
        scores["audio"] = 7.9                                           # total 97.9, but 79% of its maximum
        self.accept_everything(scores=scores)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["score"]), ("ACCEPTANCE PENDING", 97.9))
        self.assertEqual(got["reasons"], ["dimension audio median 7.9 is below the floor 8 (80% of 10)"])

    def test_every_dimension_at_or_over_the_floor_is_accepted(self):
        self.frozen(floored())
        scores = all_scores(10)
        scores["audio"] = 8
        self.accept_everything(scores=scores)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["reasons"]), ("ACCEPTED", []))

    def test_a_floor_names_every_dimension_under_it(self):
        self.frozen(floored(95))
        scores = all_scores(10)
        scores.update(story=9, hook=9.4)
        self.accept_everything(scores=scores)
        got = prove.verdict(self.root, "v1")
        self.assertEqual(got["reasons"], ["dimension story median 9 is below the floor 9.5 (95% of 10)",
                                          "dimension hook median 9.4 is below the floor 9.5 (95% of 10)"])

    def test_a_contract_without_a_floor_is_judged_as_before(self):
        self.frozen()
        scores = all_scores(10)
        scores["audio"] = 1                                             # 91 in all: over the threshold, no floor set
        self.accept_everything(scores=scores)
        got = prove.verdict(self.root, "v1")
        self.assertEqual((got["verdict"], got["score"], got["reasons"]), ("ACCEPTED", 91.0, []))

    def test_the_floor_is_a_number_from_0_to_100(self):
        for bad in (-1, 101, "80", True, None):
            doc = floored(bad)
            self.assertTrue(any("dimension_floor_pct" in p for p in prove.validate_contract(doc)), bad)
        for good in (0, 80, 100, 79.5):
            self.assertEqual(prove.validate_contract(floored(good)), [], good)

    def test_the_floor_is_part_of_the_frozen_hash(self):
        self.assertNotEqual(prove.contract_sha256(contract()), prove.contract_sha256(floored()))

    def test_a_lowered_or_removed_floor_is_a_relaxation_and_a_raised_or_added_one_is_not(self):
        old = floored(80)
        lowered, removed, raised, none = floored(70), contract(), floored(90), contract()
        self.assertEqual(prove.validate_supersession(old, lowered),
                         ["scorecard dimension_floor_pct lowered from 80 to 70"])
        self.assertEqual(prove.validate_supersession(old, removed), ["scorecard dimension_floor_pct 80 removed"])
        self.assertEqual(prove.validate_supersession(old, raised), [])
        self.assertEqual(prove.validate_supersession(old, floored(80)), [])
        self.assertEqual(prove.validate_supersession(none, floored(80)), [])
        self.assertEqual(prove.validate_supersession(none, none), [])

    def test_a_new_version_that_lowers_the_floor_freezes_only_with_the_owners_words(self):
        self.frozen(floored(80))
        prove.new_version(self.root, "ease the floor", "root", LATER)
        edit_contract(self.root, 2, lambda d: d["scorecard"].update(dimension_floor_pct=60))
        self.refused("dimension_floor_pct lowered from 80 to 60", prove.freeze, self.root, 2, "root", LATER)
        got = prove.freeze(self.root, 2, "root", LATER, owner_quote=OWNER)
        self.assertEqual(got["frozen"]["relaxations"], ["scorecard dimension_floor_pct lowered from 80 to 60"])
        self.assertEqual(prove.check_frozen(self.root, 2), [])

    def test_the_frozen_thakurda_contract_still_validates_and_its_hash_holds(self):
        path = Path(__file__).resolve().parents[4] / "production" / "audiovisual" / "thakurda" / "prove" \
            / "contract-v1.json"
        if not path.is_file():
            self.skipTest("the Thakurda contract is not in this checkout")
        doc = json.loads(path.read_text(encoding="utf-8"))
        self.assertNotIn("dimension_floor_pct", doc["scorecard"])
        self.assertEqual(prove.validate_contract(doc), [])
        self.assertEqual(prove.contract_sha256(doc), doc["frozen"]["sha256"])


class SectionCliTests(Base):
    def test_prove_init_section_writes_the_profile_and_its_hash(self):
        from eav import sections
        code, out = run("prove-init", "--root", self.root, "--title", "sample-title", "--prompt", "A short film",
                        "--section", "mythology")
        self.assertEqual(code, 0, out)
        self.assertIn("for section mythology", out)
        doc = prove.load_contract(self.root, 1)
        self.assertEqual(doc["section"], "mythology")
        self.assertEqual(doc["section_profiles"], {"version": 1, "sha256": sections.sha256()})
        self.assertEqual(doc["scorecard"]["threshold"], 90)
        self.assertEqual(doc["scorecard"]["dimension_floor_pct"], 80)
        self.assertEqual(sum(d["weight"] for d in doc["scorecard"]["dimensions"]), 100)
        self.assertEqual([r["id"] for r in doc["requirements"]], [f"R-ref-M0{n}" for n in (1, 2, 3, 4)])
        self.assertIn("X-MY-H7", [x["id"] for x in doc["rejection_criteria"]])
        self.assertEqual([g["id"] for g in doc["gates"] if g["owner_only"]], ["human", "c7"])
        self.assertEqual(prove.validate_contract(doc), [])
        code, out = run("prove-check", "--root", self.root)
        self.assertEqual((code, "no problem" in out), (0, True), out)

    def test_a_seeded_contract_freezes_and_a_floor_holds_in_its_verdict(self):
        run("prove-init", "--root", self.root, "--title", "sample-title", "--prompt", "A short film",
            "--section", "earth-flagship")
        self.assertEqual(run("prove-freeze", "--root", self.root, "--by", "root")[0], 2)      # the skeleton budget is zero
        edit_contract(self.root, 1, lambda d: d["budget"].update(wall_hours_max=24))
        self.assertEqual(run("prove-freeze", "--root", self.root, "--by", "root")[0], 0)
        self.assertEqual(prove.check_frozen(self.root, 1), [])

    def test_without_section_the_contract_is_the_skeleton_as_before(self):
        run("prove-init", "--root", self.root, "--title", "sample-title", "--prompt", "A short film")
        doc = prove.load_contract(self.root, 1)
        self.assertEqual(doc, prove.skeleton("sample-title", "A short film"))
        for key in ("section", "section_profiles"):
            self.assertNotIn(key, doc)
        self.assertNotIn("dimension_floor_pct", doc["scorecard"])

    def test_an_unknown_section_is_refused_by_the_parser_and_by_the_function(self):
        with self.assertRaises(SystemExit):
            run("prove-init", "--root", self.root, "--prompt", "A short film", "--section", "cooking")
        self.refused("is not a section", prove.skeleton, "t", "p", "cooking")
        self.assertEqual(prove.contract_versions(self.root), [])

    def test_a_malformed_profiles_file_is_one_stop_line(self):
        from eav import sections
        bad = self.root / "bad.json"
        bad.write_text("{}", encoding="utf-8")
        old = sections.PATH
        sections.PATH = bad
        try:
            code, out = run("prove-init", "--root", self.root, "--prompt", "A short film", "--section", "what-if")
        finally:
            sections.PATH = old
        self.assertEqual(code, 2)
        self.assertTrue(out.startswith("STOP: "), out)
        self.assertEqual(len(out.strip().splitlines()), 1)
        self.assertEqual(prove.contract_versions(self.root), [])


REFROW = {"id": "R-ref-R02", "area": "reference", "kind": "subjective", "mandatory": True,
          "text": "meets or exceeds reference R02 for: cloud texture and terminator light",
          "threshold": "verdict COMPARABLE or EXCEEDS; BELOW and INSUFFICIENT EVIDENCE do not pass",
          "procedure": "side-by-side at matched view and resolution, independent reviewer"}


def with_ref(row=None) -> dict:
    doc = contract()
    doc["requirements"].append(copy.deepcopy(row or REFROW))
    return doc


def as_attributes(row, names=("cloud texture", "terminator light"), **over) -> dict:
    new = copy.deepcopy(row)
    new.update(comparison="attributes", framing="the film's own shot at its own framing",
               attributes=[{"name": n, "mandatory": True, "needs_motion": False} for n in names],
               procedure=sections.REFERENCE_PROCEDURE_ATTRIBUTES, authority="Approved by the owner, 18 December 2026.")
    new.update(over)
    return new


class ComparisonMethodTests(Base):
    """Owner, 18 Dec 2026: a reference requirement is compared at a matched view (default) or by attributes."""

    def test_a_requirement_without_the_field_is_matched_view_and_validates_as_before(self):
        self.assertEqual(prove.comparison_of(REFROW), "matched_view")
        self.assertEqual(prove.validate_contract(with_ref()), [])

    def test_the_two_forms_validate_and_each_refusal_is_named(self):
        ok = with_ref(as_attributes(REFROW))
        self.assertEqual(prove.validate_contract(ok), [])

        def problems(**over):
            return prove.validate_contract(with_ref(as_attributes(REFROW, **over)))
        self.assertTrue(any("comparison 'sideways'" in p for p in problems(comparison="sideways")))
        self.assertTrue(any("needs attributes" in p for p in problems(attributes=[])))
        self.assertTrue(any("needs a framing" in p for p in problems(framing="")))
        self.assertTrue(any("keeps the reference threshold unchanged" in p for p in problems(threshold="verdict EXCEEDS")))
        self.assertTrue(any("'terminator light' is not named in the text" in p
                            for p in problems(text="meets reference R02 for cloud texture")))
        stray = with_ref(dict(REFROW, framing="the film's own shot"))
        self.assertTrue(any("belongs to comparison" in p for p in prove.validate_contract(stray)))

    def test_matched_view_to_attributes_needs_the_owners_words_and_an_authority(self):
        self.frozen(with_ref())
        prove.new_version(self.root, "compare R02 by attributes", "root", LATER)
        edit_contract(self.root, 2, lambda d: d["requirements"].__setitem__(
            -1, as_attributes(REFROW, authority="")))
        self.refused("without an authority", prove.freeze, self.root, 2, "root", LATER, owner_quote=OWNER)
        edit_contract(self.root, 2, lambda d: d["requirements"].__setitem__(-1, as_attributes(REFROW)))
        self.refused("relaxes v1", prove.freeze, self.root, 2, "root", LATER)
        got = prove.freeze(self.root, 2, "root", LATER, owner_quote=OWNER)
        self.assertTrue(any("R-ref-R02 changed" in r and "comparison" in r for r in got["frozen"]["relaxations"]))
        self.assertEqual(prove.check_frozen(self.root, 2), [])

    def test_a_threshold_changed_with_the_method_and_a_dropped_attribute_are_refused(self):
        self.frozen(with_ref())
        prove.new_version(self.root, "compare R02 by attributes", "root", LATER)
        weaker = as_attributes(REFROW, threshold="verdict COMPARABLE, EXCEEDS or INSUFFICIENT EVIDENCE")
        edit_contract(self.root, 2, lambda d: d["requirements"].__setitem__(-1, weaker))
        self.assertTrue(any("threshold" in p for p in
                            prove.method_problems(prove.load_contract(self.root, 1), prove.load_contract(self.root, 2))))
        self.refused("keeps the reference threshold unchanged", prove.freeze, self.root, 2, "root", LATER,
                     owner_quote=OWNER)
        loud = as_attributes(REFROW, text="meets reference R02 for cloud texture")
        edit_contract(self.root, 2, lambda d: d["requirements"].__setitem__(-1, loud))
        self.refused("'terminator light' is not named in the text", prove.freeze, self.root, 2, "root", LATER,
                     owner_quote=OWNER)

    def test_the_command_check_names_the_missing_authority(self):
        self.frozen(with_ref())
        prove.new_version(self.root, "compare R02 by attributes", "root", LATER)
        edit_contract(self.root, 2, lambda d: d["requirements"].__setitem__(-1, as_attributes(REFROW, authority="")))
        code, out = run("prove-check", "--root", self.root)
        self.assertEqual(code, 1)
        self.assertIn("without an authority", out)


if __name__ == "__main__":
    unittest.main()
