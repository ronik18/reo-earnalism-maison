"""The viewer-experience rubric (references/viewer-rubric.json) is held against the code it names.

The rubric adds no check of its own: every criterion points at an existing command, module and gate, at a named human
sitting, or says plainly that nothing enforces it. These tests keep that true: a hard gate is always enforced by
something, every CLI subcommand named really is in eav.cli's parser, every module and attribute exists, every
quality-rubric id it reconciles with exists, and the readable document lists every criterion.
"""
import argparse
import json
import re
from pathlib import Path

import pytest

from eav import cli

SKILL = Path(__file__).resolve().parents[2]
RUBRIC = SKILL / "references" / "viewer-rubric.json"
DOC = SKILL / "references" / "viewer-experience.md"
QUALITY = SKILL / "references" / "quality-rubric.json"
EAV = SKILL / "software" / "eav"

SCHEMA = "eav.viewer-rubric/1"
DIMENSIONS = ["narrative", "visual", "audio", "educational", "audience_fit"]
KINDS = ["hard_gate", "scored"]
TYPES = ["check", "human", "none"]
PROPOSED = "PROPOSED (not implemented)"
ID = re.compile(r"^([a-z_]+)\.([a-z0-9_]+)$")
ROW = r"^\| `([a-z_]+\.[a-z0-9_]+)` \| (hard_gate|scored) \|"     # a row of the document's criteria tables
CRITERION_KEYS = {"id", "dimension", "categories", "kind", "judges", "enforced_by"}
OPTIONAL_KEYS = {"quality_rubric", "status", "note"}


@pytest.fixture(scope="module")
def doc():
    return json.loads(RUBRIC.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def criteria(doc):
    return doc["criteria"]


@pytest.fixture(scope="module")
def subcommands():
    """Every subcommand of the real parser, the lane commands included (they register when the parser is built)."""
    parser = cli._parser()
    found = set()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            found.update(action.choices)
    assert found, "eav.cli has no subcommands to check against"
    return found


def _module_defines(module: str, attr: str) -> bool:
    """True when eav/<module>.py binds `attr` at module level (a def, a class or an assignment); read, never imported."""
    text = (EAV / f"{module}.py").read_text(encoding="utf-8")
    name = re.escape(attr)
    return bool(re.search(rf"^(?:def|class)\s+{name}\b|^{name}\s*(?::[^=\n]+)?=", text, re.M))


def test_schema_and_vocabulary(doc):
    assert doc["schema"] == SCHEMA
    assert isinstance(doc["version"], str) and doc["version"].strip()
    assert doc["dimensions"] == DIMENSIONS
    assert doc["kinds"] == KINDS
    assert doc["enforcement_types"] == TYPES
    assert doc["proposed_status"] == PROPOSED
    assert doc["categories"] and all({"label", "what", "recipe", "packs"} <= set(c) for c in doc["categories"].values())
    assert doc["sittings"] and all(isinstance(v, str) and v.strip() for v in doc["sittings"].values())
    assert isinstance(doc["criteria"], list) and doc["criteria"]


def test_the_notice_says_what_a_score_is_not(doc):
    notice = doc["notice"]
    assert "not human satisfaction" in notice
    assert "never replaces" in notice
    assert "retention" in notice and "revenue" in notice


def test_category_recipes_and_packs_exist(doc):
    for key, category in doc["categories"].items():
        assert (SKILL / category["recipe"]).is_file(), f"{key}: {category['recipe']}"
        for pack in category["packs"]:
            assert (SKILL / "references" / "style-packs" / f"{pack}.json").is_file(), f"{key}: style pack {pack}"


def test_ids_are_unique_and_shaped(criteria):
    ids = [c["id"] for c in criteria]
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})
    for c in criteria:
        match = ID.match(c["id"])
        assert match, c["id"]
        assert match.group(1) == c["dimension"], c["id"]


def test_every_criterion_is_complete(doc, criteria):
    for c in criteria:
        assert CRITERION_KEYS <= set(c), c.get("id")
        assert set(c) <= CRITERION_KEYS | OPTIONAL_KEYS, (c["id"], sorted(set(c) - CRITERION_KEYS - OPTIONAL_KEYS))
        assert c["dimension"] in DIMENSIONS, c["id"]
        assert c["kind"] in KINDS, c["id"]
        assert isinstance(c["judges"], str) and len(c["judges"].strip()) >= 20, c["id"]
        assert c["categories"] and set(c["categories"]) <= set(doc["categories"]), c["id"]
        assert len(c["categories"]) == len(set(c["categories"])), c["id"]
        assert c["enforced_by"].get("type") in TYPES, c["id"]


def test_every_dimension_and_category_is_covered(doc, criteria):
    assert {c["dimension"] for c in criteria} == set(DIMENSIONS)
    for key in doc["categories"]:
        covered = {c["dimension"] for c in criteria if key in c["categories"]}
        assert covered == set(DIMENSIONS), f"{key} has no criterion for {sorted(set(DIMENSIONS) - covered)}"


def test_a_hard_gate_is_always_enforced(criteria):
    unenforced = [c["id"] for c in criteria if c["kind"] == "hard_gate" and c["enforced_by"]["type"] == "none"]
    assert not unenforced, f"hard gates that nothing enforces: {unenforced}"


def test_unenforced_criteria_are_labelled_proposed_and_only_those(criteria):
    for c in criteria:
        if c["enforced_by"]["type"] == "none":
            assert c.get("status") == PROPOSED, c["id"]
            assert set(c["enforced_by"]) == {"type"}, c["id"]
        else:
            assert "status" not in c, f"{c['id']} is enforced, so it carries no proposed status"


def test_checks_name_real_cli_subcommands(criteria, subcommands):
    for c in criteria:
        enforced = c["enforced_by"]
        if enforced["type"] != "check":
            continue
        assert enforced.get("cli"), f"{c['id']} names no command"
        missing = [name for name in enforced["cli"] if name not in subcommands]
        assert not missing, f"{c['id']} names commands that eav.cli does not have: {missing}"


def test_checks_name_real_modules_and_attributes(criteria):
    for c in criteria:
        enforced = c["enforced_by"]
        if enforced["type"] != "check":
            continue
        assert set(enforced) == {"type", "cli", "module", "attr", "gate"}, c["id"]
        assert enforced["gate"].strip(), c["id"]
        package, _, module = enforced["module"].partition(".")
        assert package == "eav" and module, c["id"]
        assert (EAV / f"{module}.py").is_file(), f"{c['id']}: no eav/{module}.py"
        assert _module_defines(module, enforced["attr"]), f"{c['id']}: eav/{module}.py defines no {enforced['attr']}"


def test_human_criteria_name_a_declared_sitting(doc, criteria):
    for c in criteria:
        enforced = c["enforced_by"]
        if enforced["type"] != "human":
            continue
        assert set(enforced) == {"type", "sitting"}, c["id"]
        assert enforced["sitting"] in doc["sittings"], f"{c['id']}: unknown sitting {enforced['sitting']}"
    used = {c["enforced_by"]["sitting"] for c in criteria if c["enforced_by"]["type"] == "human"}
    assert used == set(doc["sittings"]), f"sittings no criterion uses: {sorted(set(doc['sittings']) - used)}"


def test_quality_rubric_ids_exist_and_are_referenced_once(criteria):
    quality = {item["id"] for item in json.loads(QUALITY.read_text(encoding="utf-8"))["items"]}
    seen = []
    for c in criteria:
        refs = c.get("quality_rubric", [])
        assert isinstance(refs, list)
        unknown = [r for r in refs if r not in quality]
        assert not unknown, f"{c['id']} names quality-rubric ids that do not exist: {unknown}"
        seen.extend(refs)
    assert len(seen) == len(set(seen)), sorted({r for r in seen if seen.count(r) > 1})


def test_the_document_lists_every_criterion_and_no_other(doc, criteria):
    text = DOC.read_text(encoding="utf-8")
    listed = {row[0] for row in re.findall(ROW, text, re.M)}
    ids = {c["id"] for c in criteria}
    assert listed == ids, {"missing from the document": sorted(ids - listed), "not in the json": sorted(listed - ids)}
    for sitting in doc["sittings"]:
        assert f"`{sitting}`" in text, f"the document does not explain the sitting {sitting}"


def test_the_document_states_the_limits_of_a_score(doc):
    text = " ".join(DOC.read_text(encoding="utf-8").split())
    assert "Automated scores are not human satisfaction" in text
    assert "never replaces one" in text
    assert "No score here predicts retention, reach or revenue" in text
    assert SCHEMA in text and "quality-rubric.json" in text


def test_the_document_marks_kind_and_proposals_as_the_json_does(criteria):
    text = DOC.read_text(encoding="utf-8")
    rows = {}
    for match in re.finditer(ROW + r".*$", text, re.M):
        assert match.group(1) not in rows, f"{match.group(1)} has two rows in the criteria tables"
        rows[match.group(1)] = match
    for c in criteria:
        match = rows[c["id"]]
        assert match.group(2) == c["kind"], f"{c['id']}: the document gives another kind"
        assert (PROPOSED in match.group(0)) == (c["enforced_by"]["type"] == "none"), c["id"]
        named = set(re.findall(r"`([a-z]+\.[a-z_]+)`", match.group(0).rsplit("|", 2)[1]))
        assert named == set(c.get("quality_rubric", [])), f"{c['id']}: the document names other quality-rubric ids"
