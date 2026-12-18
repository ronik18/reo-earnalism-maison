"""The written-forms table of r_c1_forms.py: value-preserving rewrites are made and logged, anything that changes a value, a word or the order is still an error."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import r_c1_forms as f  # noqa: E402


def mapped(script, heard):
    r = f.score(script, heard)
    return r["mapped_errors"], r


def test_forms_of_the_same_words_cost_nothing_but_are_logged_and_strict_still_counts_them():
    cases = [("moving at about one thousand six hundred seventy four kilometres an hour today", "moving at about 1674 km/h today"),
             ("it is twenty four times faster", "it is 24 times faster"),
             ("a day lasts about twenty nine and a half days", "a day lasts about 29.5 days"),
             ("from minus 178 to plus 117 degrees", "from -178 to +117 degrees"),
             ("six hundred million years ago", "600 million years ago"),
             ("one third of a percent", "one third of a %"),
             ("forty five degrees", "45 degrees"),
             ("ten kilometres", "ten kilometers"),
             ("the well known case", "the wellknown case"),
             ("times ten metres", "x 10 meters"),
             ("the twenty ninth day", "the 29th day")]
    for script, heard in cases:
        e, r = mapped(script, heard)
        assert e == 0, (script, heard, r["remaining_differences"])
        if r["strict_errors"]:
            assert r["rewrites"], (script, heard)
        for w in r["rewrites"]:
            assert w["rules"] and w["to"]


def test_a_changed_value_word_or_order_is_still_an_error():
    for script, heard in [("lasts twenty nine and a half days", "lasts 29 days"),
                          ("lasts twenty nine and a half days", "lasts 29.6 days"),
                          ("about thirty thousand years", "about thirteen thousand years"),
                          ("about thirty thousand years", "about 30 years"),
                          ("two hundred kilometres away", "two hundred miles away"),
                          ("from minus 178 to plus 117", "from 178 to plus 117"),
                          ("minus 178 degrees", "plus 178 degrees"),
                          ("forty five degrees", "54 degrees"),
                          ("the brakes on the bus", "the breaks on the bus"),
                          ("one thousand six hundred kilometres", "1066 kilometres"),
                          ("a lunar day lasts long", "a long day lunar lasts")]:
        e, r = mapped(script, heard)
        assert e > 0, (script, heard)
        assert not any("rules" in w and w["to"] == w["from"] for w in r["rewrites"])


def test_a_rewrite_only_where_the_script_has_that_form_and_nothing_is_added():
    e, r = mapped("it is twenty four degrees", "it is twenty four degrees now")           # an added word stays an error
    assert e == 1 and not r["rewrites"]
    e, r = mapped("it is 24 degrees", "it is twenty four degrees")                          # digits in the script are the script's form
    assert e == 0 and r["rewrites"][0]["to"] == "24"


def test_decision_rules():
    base = {"strict_wer": .05, "strict_errors": 5, "reference_words": 100, "rewrites": [], "mapped_wer": .01, "mapped_errors": 1, "remaining_differences": []}
    ok = {"whisper": {"master": base, "narration": base}, "parakeet": {"master": base, "narration": base}}
    assert f.decide(ok)["passes"]
    over = dict(base, mapped_wer=0.031)
    assert not f.decide({"whisper": {"master": over, "narration": base}, "parakeet": {"master": base, "narration": base}})["passes"]
    new = dict(base, remaining_differences=[{"script_position": 5, "script": "core sea", "heard": "", "context": ""}])
    d = f.decide({"whisper": {"master": base, "narration": base}, "parakeet": {"master": new, "narration": base}})
    assert not d["passes"] and d["seen_by_only_one_recogniser_for_a_listener"]
    same = f.decide({"whisper": {"master": new, "narration": new}, "parakeet": {"master": new, "narration": new}})
    assert same["passes"] and not same["seen_by_only_one_recogniser_for_a_listener"]       # in both recognisers and already in the narration alone
