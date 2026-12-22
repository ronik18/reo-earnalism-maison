"""The narration verifier's form rule: two writings of the same number are a form; two different numbers never are.

Finding VN-01 (independent audit, 17 December 2026): the earlier rule called any two number phrases a form of each
other, so a take in which both recognisers heard "100" for "1674" was reported CLEAN. No audio is used here."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

VOICE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify_narration", VOICE / "verify_narration.py")
vn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vn)


@pytest.mark.parametrize("a,b", [
    ("1674", "100"), ("100", "1000"), ("1674", "one thousand six hundred seventy five"),
    ("1674 kilometres", "1674 metres"), ("21 kilometres", "21 kilometres an hour"), ("178", "-178"),
    ("minus 178", "178"), ("13.7", "thirteen point six"), ("3.8 centimetres", "three point eight millimetres"),
    ("30000", "thirty"), ("twenty nine", "29 th"), ("times ten to the twenty ninth", "x 10 28"),
    ("two", "to"), ("four", "for"), ("a", "the"), ("one", "a"), ("1969", "nineteen sixty nine"),
    ("2020", "twenty twenty"), ("40", "twenty twenty"), ("29.5", "twenty nine"), ("percent", "degrees"),
    ("six hundred", "six thousand"), ("12", "twenty"), ("3 4", "34"), ("ten", "10 th"),
])
def test_different_quantities_are_not_a_form(a, b):
    assert vn.is_form(a, b) is False
    assert vn.is_form(b, a) is False


@pytest.mark.parametrize("a,b", [
    ("117", "one hundred seventeen"), ("12", "twelve"), ("13.7", "thirteen point seven"),
    ("1674 kilometres", "one thousand six hundred seventy four kilometers"),
    ("1674 kilometres", "one thousand six hundred and seventy four kilometers"),
    ("1184 kilometres", "one thousand one hundred eighty four kilometers"),
    ("3.8 centimetres", "three point eight centimeters"), ("30000", "thirty thousand"), ("centimetres", "cm"),
    ("forty five", "45"), ("kilometres", "kilometers"), ("kilometres an hour", "km h"), ("minus 178", "-178"),
    ("plus 117", "+117"), ("one", "1"), ("organise", "organize"), ("percent", "per cent"), ("six hundred", "600"),
    ("times ten to the twenty ninth", "x 10 29"), ("twenty ninth", "29 th"),
    ("twenty one kilometres", "21 kilometers"), ("twenty nine and a half", "29.5"), ("243", "two hundred forty three"),
])
def test_same_quantity_written_two_ways_is_a_form(a, b):
    assert vn.is_form(a, b) is True
    assert vn.is_form(b, a) is True


def test_both_recognisers_hearing_another_number_is_a_content_difference():
    diffs, _ = vn.differences("The speed is 1674 kilometres an hour.", "The speed is 100 kilometres an hour.")
    assert [d["class"] for d in diffs] == ["content"]
    diffs, _ = vn.differences("The speed is 100 kilometres an hour.", "The speed is 1000 kilometres an hour.")
    assert [d["class"] for d in diffs] == ["content"]
    diffs, _ = vn.differences("The speed is 1674 kilometres an hour.",
                              "The speed is one thousand six hundred seventy four kilometers an hour.")
    assert [d["class"] for d in diffs] == ["form"]


def test_every_form_difference_in_the_stored_reports_is_one_quantity_written_two_ways():
    """The stored reports' form rows were classed by the old rule; each must still be a form under the strict one."""
    for name in ("narration-verification-v2.json", "narration-verification-v3.json"):
        report = json.loads((VOICE / "takes-20261217" / name).read_text())
        rows = []

        def walk(o):
            if isinstance(o, dict):
                if o.get("class") == "form":
                    rows.append((o["script"], o["heard"]))
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(report)
        assert rows, name
        assert [r for r in rows if not vn.is_form(*r)] == [], name


@pytest.mark.parametrize("script,heard,expected", [
    ("In 2015 the average day", "In twenty fifteen the average day", "year"),
    ("In 2015 the average day", "In twenty fifty the average day", "content"),
    ("In 2015 the average day", "In twenty sixteen the average day", "content"),
    ("In 2015 the average day", "In nineteen fifteen the average day", "content"),
    ("It took 2015 days", "It took twenty fifteen days", "content"),
])
def test_a_year_heard_as_its_two_halves_is_not_a_different_number(script, heard, expected):
    diffs, _ = vn.differences(script, heard)
    assert {d["class"] for d in diffs} == {expected}
