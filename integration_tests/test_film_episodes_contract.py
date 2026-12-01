"""The film episode cue list contract (earnalism.audiovisual-film-episodes.v1) is complete and self-consistent.

Episodic films plan Task 0a (docs/superpowers/plans/2026-12-01-episodic-films.md; design §7.4 of
docs/superpowers/specs/2026-11-30-episodic-films-design.md). The cue list is the only coupling between eav (writer),
operations (staging), library (validator) and the client (player), so this module pins the three contract files:

  contracts/film-episodes.schema.json    JSON Schema 2020-12 plus the cross-field rules under "x-rules"
  contracts/film-episodes.example.json   golden: 3 episodes, no acts (like The Selfish Giant)
  contracts/film-episodes.cases.json     [{"case", "doc", "rule"}]: rule null = valid, else the one code it breaks

Standard library only, so it runs both ways:
  python3 -m unittest integration_tests.test_film_episodes_contract
  MAISON_ENV=test ... python manage.py test integration_tests.test_film_episodes_contract   (no database is used)

`structural_errors` walks exactly the schema keywords in SUBSET; `rule_errors` is the reference implementation of
the x-rules that the eav, library and client validators must agree with, case by case. Bounds are counted in Unicode
code points (Python `len`; `[...s].length` in TypeScript), never UTF-16 units or graphemes.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "contracts/film-episodes.schema.json"
EXAMPLE = "contracts/film-episodes.example.json"
CASES = "contracts/film-episodes.cases.json"
SCHEMA_ID = "earnalism.audiovisual-film-episodes.v1"
RULES = {"E-NUMBERING", "E-CONTIGUOUS", "E-LENGTH", "E-ACTS", "E-RECAP", "E-TITLE"}
SHAPE = "E-SHAPE"  # any other schema violation; validators report it before the cross-field rules
SUBSET = {
    "$schema", "$id", "title", "description", "x-rules", "type", "required", "properties", "additionalProperties",
    "items", "minItems", "minimum", "maximum", "minLength", "maxLength", "pattern", "const", "anyOf", "null",
}
EPISODE_MS = (150_000, 360_000)
RECAP_MS = (10_000, 15_000)


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def keywords(schema):
    """Every keyword used by a schema node and its subschemas (property names are not keywords)."""
    found = set(schema)
    for sub in schema.get("properties", {}).values():
        found |= keywords(sub)
    for key in ("items", "additionalProperties"):
        if isinstance(schema.get(key), dict):
            found |= keywords(schema[key])
    for sub in schema.get("anyOf", []):
        found |= keywords(sub)
    return found


def _type_ok(value, name):
    return {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "integer": type(value) is int,
        "null": value is None,
    }[name]


def structural_errors(doc, schema=None, path=""):
    """[(path, keyword)] for every violation of the SUBSET keywords; [] when the document has the schema's shape."""
    schema = load(SCHEMA) if schema is None else schema
    if "anyOf" in schema:
        if all(structural_errors(doc, sub, path) for sub in schema["anyOf"]):
            return [(path, "anyOf")]
        return []
    if "const" in schema and doc != schema["const"]:
        return [(path, "const")]
    if "type" in schema and not _type_ok(doc, schema["type"]):
        return [(path, "type")]
    errors = []
    if isinstance(doc, dict):
        props = schema.get("properties", {})
        errors += [(path, "required") for key in schema.get("required", []) if key not in doc]
        if schema.get("additionalProperties") is False:
            errors += [(f"{path}/{key}", "additionalProperties") for key in doc if key not in props]
        for key, sub in props.items():
            if key in doc:
                errors += structural_errors(doc[key], sub, f"{path}/{key}")
    if isinstance(doc, list):
        if len(doc) < schema.get("minItems", 0):
            errors.append((path, "minItems"))
        for index, item in enumerate(doc):
            errors += structural_errors(item, schema.get("items", {}), f"{path}/{index}")
    if isinstance(doc, str):
        if len(doc) < schema.get("minLength", 0):
            errors.append((path, "minLength"))
        if "maxLength" in schema and len(doc) > schema["maxLength"]:
            errors.append((path, "maxLength"))
        if "pattern" in schema and not re.fullmatch(schema["pattern"], doc):
            errors.append((path, "pattern"))
    if type(doc) is int:
        if "minimum" in schema and doc < schema["minimum"]:
            errors.append((path, "minimum"))
        if "maximum" in schema and doc > schema["maximum"]:
            errors.append((path, "maximum"))
    return errors


def rule_errors(doc):
    """The set of rule codes a document breaks; set() when it is valid. Reference for every lane's validator."""
    structural = structural_errors(doc)
    codes = {"E-TITLE" if path.endswith("/title") else SHAPE for path, _ in structural}
    if SHAPE in codes:
        return codes  # the cross-field rules need the shape
    acts, episodes, duration = doc["acts"], doc["episodes"], doc["duration_ms"]
    act_numbers = {act["n"] for act in acts}
    if (
        [act["n"] for act in acts] != list(range(1, len(acts) + 1))
        or [ep["n"] for ep in episodes] != list(range(1, len(episodes) + 1))
        or any((ep["act"] is not None) if not acts else (ep["act"] not in act_numbers) for ep in episodes)
    ):
        codes.add("E-NUMBERING")
    if (
        episodes[0]["start_ms"] != 0
        or any(a["end_ms"] != b["start_ms"] for a, b in zip(episodes, episodes[1:]))
        or episodes[-1]["end_ms"] != duration
    ):
        codes.add("E-CONTIGUOUS")
    if any(not EPISODE_MS[0] <= ep["end_ms"] - ep["start_ms"] <= EPISODE_MS[1] for ep in episodes):
        codes.add("E-LENGTH")
    if acts:
        starts = [act["start_ms"] for act in acts]
        boundaries = {ep["start_ms"] for ep in episodes}
        crossed = [sum(ep["start_ms"] < s < ep["end_ms"] for s in starts) for ep in episodes]
        inside_one = all(
            s in boundaries
            or any(ep["start_ms"] < s < ep["end_ms"] and n <= 1 for ep, n in zip(episodes, crossed))
            for s in starts
        )
        if starts[0] != 0 or any(a >= b for a, b in zip(starts, starts[1:])) or not inside_one:
            codes.add("E-ACTS")
    for k, ep in enumerate(episodes):
        recap = ep["recap"]
        if recap is None:
            continue
        inside_earlier = any(
            e["start_ms"] <= recap["start_ms"] and recap["end_ms"] <= e["end_ms"] for e in episodes[:k]
        )
        if k == 0 or not RECAP_MS[0] <= recap["end_ms"] - recap["start_ms"] <= RECAP_MS[1] or not inside_earlier:
            codes.add("E-RECAP")
    return codes


class FilmEpisodesContract(unittest.TestCase):
    def test_schema_declares_id_and_rule_codes(self):
        s = load(SCHEMA)
        self.assertEqual(s["$id"], SCHEMA_ID)
        self.assertEqual(s["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(set(s["x-rules"]), RULES)
        self.assertTrue(all(isinstance(text, str) and text.strip() for text in s["x-rules"].values()))
        self.assertEqual(s["properties"]["schema"]["const"], SCHEMA_ID)

    def test_schema_uses_only_the_subset_keywords(self):  # so the stdlib subset check below is complete
        self.assertLessEqual(keywords(load(SCHEMA)), SUBSET)

    def test_schema_closes_every_object_and_anchors_every_pattern(self):
        def walk(node):
            if node.get("type") == "object":
                yield node
            for sub in [*node.get("properties", {}).values(), *node.get("anyOf", [])]:
                yield from walk(sub)
            if isinstance(node.get("items"), dict):
                yield from walk(node["items"])

        objects = list(walk(load(SCHEMA)))
        self.assertEqual(len(objects), 4)  # document, act, episode, recap
        for node in objects:
            self.assertIs(node["additionalProperties"], False)
            self.assertEqual(set(node["required"]), set(node["properties"]))
        for pattern in re.findall(r'"pattern": "([^"]*)"', (ROOT / SCHEMA).read_text(encoding="utf-8")):
            self.assertTrue(pattern.startswith("^") and pattern.endswith("$"), pattern)

    def test_example_is_structurally_valid(self):
        self.assertEqual(structural_errors(load(EXAMPLE)), [])

    def test_example_passes_every_rule_with_three_episodes_and_no_acts(self):
        example = load(EXAMPLE)
        self.assertEqual(rule_errors(example), set())
        self.assertEqual((len(example["episodes"]), example["acts"]), (3, []))

    def test_every_case_names_a_known_rule_or_none(self):
        for c in load(CASES):
            self.assertEqual(set(c), {"case", "doc", "rule"}, c.get("case"))
            self.assertIn(c["rule"], {None, SHAPE, *load(SCHEMA)["x-rules"]}, c["case"])

    def test_case_names_are_unique(self):
        names = [c["case"] for c in load(CASES)]
        self.assertEqual(len(names), len(set(names)))

    def test_cases_cover_every_rule_and_the_bengali_title(self):
        cases = load(CASES)
        self.assertTrue({c["rule"] for c in cases} >= set(load(SCHEMA)["x-rules"]) | {None, SHAPE})
        self.assertIn("title_61_code_points", {c["case"] for c in cases})
        self.assertIn("title_60_bengali_code_points_valid", {c["case"] for c in cases})

    def test_each_case_breaks_exactly_its_rule(self):
        for c in load(CASES):
            with self.subTest(case=c["case"]):
                self.assertEqual(rule_errors(c["doc"]), set() if c["rule"] is None else {c["rule"]})

    def test_title_bounds_are_code_points(self):
        cases = {c["case"]: c["doc"] for c in load(CASES)}
        titles = [ep["title"] for ep in cases["title_60_bengali_code_points_valid"]["episodes"]]
        self.assertIn(60, [len(t) for t in titles])
        self.assertTrue(any(re.search("[ঀ-৿]", t) and len(t) == 60 for t in titles))
        self.assertIn(61, [len(ep["title"]) for ep in cases["title_61_code_points"]["episodes"]])

    def test_plan_cases_are_present(self):  # Task 0a step 3 list, by meaning
        names = {c["case"] for c in load(CASES)}
        for name in (
            "valid_three_episodes_no_acts", "valid_two_acts_golden", "valid_two_acts_merged_short_act",
            "gap_between_episodes", "overlap_between_episodes", "first_start_not_zero", "last_end_not_duration",
            "episode_149999_ms", "episode_360001_ms", "recap_on_episode_1", "recap_9999_ms",
            "recap_in_a_later_episode", "act_start_not_on_a_boundary_second_heading_in_one_episode",
            "title_61_code_points", "title_60_bengali_code_points_valid", "title_empty", "extra_key",
        ):
            self.assertIn(name, names)

    def test_boundary_values_are_inclusive(self):
        by_name = {c["case"]: c for c in load(CASES)}
        for name in ("episode_150000_ms_valid", "episode_360000_ms_valid", "recap_10000_ms_valid", "recap_15000_ms_valid"):
            self.assertIsNone(by_name[name]["rule"], name)


if __name__ == "__main__":
    unittest.main()
