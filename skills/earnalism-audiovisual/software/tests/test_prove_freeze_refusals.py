"""prove-freeze refuses a draft with no spending ceiling or with open holds; the attribute procedure is held word for
word; prove-check warns about a zero budget. Temporary folders only; nothing under production/ is read or written."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import cli, prove, sections
from tests.test_prove import Base, LATER, REFROW, as_attributes, contract, put_contract, with_ref

ZERO = {"iterations_max": 1, "colab_cu_max": 0, "modal_usd_max": 0, "hosted_credits_max": 0, "wall_hours_max": 0}


class FreezeRefusals(Base):
    def draft(self, **over) -> dict:
        doc = contract()
        doc.update(over)
        put_contract(self.root, doc)
        return doc

    def untouched(self):
        self.assertIsNone(prove.load_contract(self.root, 1)["frozen"])

    def test_a_budget_with_every_ceiling_zero_is_refused_and_nothing_is_written(self):
        self.draft(budget=dict(ZERO))
        before = prove.contract_path(self.root, 1).read_bytes()
        self.refused("no spending ceiling", prove.freeze, self.root, 1, "root", LATER)
        self.assertEqual(prove.contract_path(self.root, 1).read_bytes(), before)

    def test_one_positive_ceiling_freezes(self):
        for key in ("colab_cu_max", "modal_usd_max", "hosted_credits_max", "wall_hours_max"):
            with self.subTest(key):
                self.setUp()
                self.draft(budget=dict(ZERO, **{key: 0.5}))
                self.assertTrue(prove.freeze(self.root, 1, "root", LATER)["frozen"])

    def test_a_non_empty_open_holds_list_is_refused(self):
        for key in ("open_holds", "holds"):
            with self.subTest(key):
                self.setUp()
                self.draft(**{key: ["rights for the music are not cleared"]})
                before = prove.contract_path(self.root, 1).read_bytes()
                self.refused(f"open holds: {key} lists 1", prove.freeze, self.root, 1, "root", LATER)
                self.assertEqual(prove.contract_path(self.root, 1).read_bytes(), before)
                self.untouched()

    def test_an_empty_holds_list_freezes_and_a_malformed_one_is_a_problem(self):
        self.draft(open_holds=[], holds=[])
        self.assertTrue(prove.freeze(self.root, 1, "root", LATER)["frozen"])
        self.setUp()
        self.draft(open_holds="none")
        self.assertIn("open_holds must be a list of strings", prove.validate_contract(prove.load_contract(self.root, 1)))
        self.refused("open_holds must be a list of strings", prove.freeze, self.root, 1, "root", LATER)

    def test_there_is_no_override_flag(self):
        self.draft(budget=dict(ZERO))
        with self.assertRaises(TypeError):
            prove.freeze(self.root, 1, "root", LATER, owner_quote="Freeze it anyway.", force=True)
        self.refused("no spending ceiling", prove.freeze, self.root, 1, "root", LATER, owner_quote="Freeze it anyway.")

    def test_an_already_frozen_zero_budget_contract_is_still_read(self):
        doc = self.draft()
        prove.freeze(self.root, 1, "root", LATER)
        for edit in (lambda d: d.update(budget=dict(ZERO)), ):      # a historical contract frozen before the rule
            path = prove.contract_path(self.root, 1)
            d = json.loads(path.read_text(encoding="utf-8"))
            edit(d)
            d["frozen"]["sha256"] = prove.contract_sha256(d)
            path.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
        self.assertEqual(prove.validate_contract(prove.load_contract(self.root, 1)), [])
        self.assertEqual(prove.check_frozen(self.root, 1), [])


class AttributeProcedure(Base):
    def test_a_tampered_attribute_procedure_is_a_problem_and_freeze_refuses(self):
        doc = with_ref(as_attributes(REFROW, procedure=sections.REFERENCE_PROCEDURE_ATTRIBUTES + " (skim only)"))
        problems = prove.validate_contract(doc)
        self.assertEqual(len([p for p in problems if "procedure" in p]), 1, problems)
        self.assertIn("an attribute comparison keeps the attribute procedure unchanged", " ".join(problems))
        put_contract(self.root, doc)
        self.refused("keeps the attribute procedure unchanged", prove.freeze, self.root, 1, "root", LATER)

    def test_the_canonical_row_and_a_matched_view_row_are_clean(self):
        self.assertEqual(prove.validate_contract(with_ref(as_attributes(REFROW))), [])
        self.assertEqual(prove.validate_contract(with_ref()), [])

    def test_a_tampered_threshold_is_still_a_problem(self):
        doc = with_ref(as_attributes(REFROW, threshold="verdict BELOW is fine"))
        self.assertTrue(any("keeps the reference threshold unchanged" in p for p in prove.validate_contract(doc)))


class CheckWarning(Base):
    def check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["prove-check", "--root", str(self.root), "--contract", "1"])
        return code, out.getvalue()

    def test_a_zero_budget_warns_without_changing_the_exit_code(self):
        doc = contract()
        doc["budget"] = dict(ZERO)
        put_contract(self.root, doc)
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("no problem", out)
        self.assertIn("warning: the budget sets no spending ceiling above zero (colab_cu_max, modal_usd_max, hosted_credits_max, wall_hours_max are all zero); prove-freeze will refuse this contract", out)

    def test_a_positive_budget_prints_no_warning(self):
        put_contract(self.root, contract())
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertNotIn("warning", out)

    def test_open_holds_warn_too(self):
        doc = contract()
        doc["open_holds"] = ["rights open"]
        put_contract(self.root, doc)
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("warning: open holds: open_holds lists 1; prove-freeze will refuse this contract", out)


if __name__ == "__main__":
    unittest.main()
