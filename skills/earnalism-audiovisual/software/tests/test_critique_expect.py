"""The critique expectations: the shipped file, the validation rules and the threshold references."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from eav import critique_expect as ce


def _doc():
    return json.loads(ce.PATH.read_text(encoding="utf-8"))


class ShippedFileTests(unittest.TestCase):
    def test_loads_and_covers_every_dimension(self):
        items = ce.load()
        self.assertEqual({e["dimension"] for e in items}, set(ce.DIMENSIONS))
        for e in items:
            self.assertIn(e["how"], ce.HOW)

    def test_every_threshold_resolves(self):
        n = 0
        for e in ce.load():
            for ref in e.get("thresholds", {}).values():
                n += 1
                ce.resolve_ref(ref, lang="en")
        self.assertGreater(n, 5)

    def test_labels_are_blocking(self):
        labels = [e for e in ce.load() if e["label"]]
        self.assertTrue(labels)
        self.assertTrue(all(e["blocking"] and e["dimension"] == "labels" for e in labels))

    def test_judged_items_ask_a_question_and_machine_items_use_known_checks(self):
        for e in ce.load():
            if e["how"] == "judged":
                self.assertTrue(all(c.startswith("judged:") for c in e["checks"]))
                self.assertTrue(e["ask"])
            else:
                self.assertTrue(set(e["checks"]) <= set(ce.MACHINE_CHECKS))


class ValidationTests(unittest.TestCase):
    def _bad(self, mutate, needle):
        doc = copy.deepcopy(_doc())
        mutate(doc)
        with self.assertRaises(ValueError) as cm:
            ce.validate(doc)
        self.assertIn(needle, str(cm.exception))

    def _first(self, doc, how="machine"):
        return next(e for e in doc["expectations"] if e["how"] == how)

    def test_unknown_key(self):
        self._bad(lambda d: d["expectations"][0].update(extra=1), "unknown key")
        self._bad(lambda d: d.update(extra=1), "unknown top-level")

    def test_unknown_dimension(self):
        self._bad(lambda d: d["expectations"][0].update(dimension="vibes"), "unknown dimension")

    def test_duplicated_id(self):
        self._bad(lambda d: d["expectations"].append(copy.deepcopy(d["expectations"][0])), "duplicated expectation id")

    def test_label_not_blocking(self):
        def m(d):
            e = next(e for e in d["expectations"] if e["label"])
            e["blocking"] = False
        self._bad(m, "must be blocking")

    def test_bare_number_threshold(self):
        def m(d):
            self._first(d).update(thresholds={"x": 0.8})
        self._bad(m, "reference string")
        self._bad(lambda d: self._first(d).update(thresholds={"x": "0.8"}), "reference string")
        self._bad(lambda d: self._first(d).update(thresholds={"x": "qc.NOPE"}), "unknown threshold reference")

    def test_unknown_check_id(self):
        self._bad(lambda d: self._first(d).update(checks=["made_up_check"]), "neither a known check")

    def test_judged_and_machine_do_not_mix(self):
        self._bad(lambda d: self._first(d).update(checks=["judged:something"]), "judged check but how")
        self._bad(lambda d: self._first(d, "judged").update(checks=["ending_line"]), "machine check but how")
        self._bad(lambda d: self._first(d, "judged").update(checks=["judged:Bad Name"]), "malformed judged")

    def test_missing_dimension(self):
        def m(d):
            d["expectations"] = [e for e in d["expectations"] if e["dimension"] != "captions"]
        self._bad(m, "no expectation for dimension")

    def test_wrong_schema_and_bad_json(self):
        self._bad(lambda d: d.update(schema="x/1"), "schema must be")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.json"
            p.write_text("{nope", encoding="utf-8")
            with self.assertRaises(ValueError):
                ce.load(p)

    def test_load_reads_a_given_path(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.json"
            p.write_text(json.dumps(_doc()), encoding="utf-8")
            self.assertEqual(ce.load(p), ce.load())


class ResolveRefTests(unittest.TestCase):
    def test_rubric_and_extra_refs(self):
        from eav import qc, retention
        self.assertEqual(ce.resolve_ref("qc.MARGIN_RANGE"), qc.MARGIN_RANGE)
        self.assertEqual(ce.resolve_ref("retention.COLD_OPEN_MAX_S"), retention.COLD_OPEN_MAX_S)

    def test_bad_refs_raise(self):
        for bad in (0.5, True, None, "nope.NOPE", "languages.caption_cps"):
            with self.assertRaises(ValueError):
                ce.resolve_ref(bad)


if __name__ == "__main__":
    unittest.main()
