"""The PCM joins and the records of narration master v7. No media is needed."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

VOICE = Path(__file__).resolve().parents[1]
TAKES = VOICE / "takes-20261217"


def load(name):
    spec = importlib.util.spec_from_file_location(name, VOICE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


J = load("join_pickups_v7")
doc = lambda f: json.loads((VOICE / f).read_text(encoding="utf-8"))


def noise(seconds, level, seed):
    return (np.random.default_rng(seed).standard_normal(int(seconds * J.SR)) * level).astype(np.float32)


def test_a_splice_changes_no_level_and_no_sample_outside_its_crossfades():
    q = lambda s: noise(0.5, 1e-5, s)
    base = np.concatenate([noise(1, .06, 1), q(2), noise(2, .06, 3), q(4), noise(1, .06, 5)])
    pick = np.concatenate([q(6)[:4800], noise(3, .05, 7), q(8)[:4800]])
    y, a, e, b, on, off = J.splice(base, pick, (1.5, 3.5))
    x = J.XF
    assert np.array_equal(y[:a], base[:a]) and np.array_equal(y[e:], base[b:]) and np.array_equal(y[a + x:e - x], pick[x:-x])
    assert a + on == int(1.5 * J.SR) and len(y) == len(base) + len(pick) - (b - a)
    with pytest.raises(SystemExit):                    # a splice point inside speech is refused
        J.splice(base, pick, (0.5, 3.5))


def test_the_record_the_words_and_the_passages_agree():
    m, takes, joins = doc("narration-master-v7.json"), doc("takes-20261217/takes-v7.json"), doc("joins-v7.json")["joins"]
    texts = {p["id"]: p["text"] for p in doc("passages-v8.json")["passages"]}
    old = {p["id"]: p["text"] for p in doc("passages-v7.json")["passages"]}
    assert [p for p in texts if texts[p] != old[p]] == ["p12"]
    for p, t in takes["selected"].items():
        words = [w["text"] for w in doc(f"takes-20261217/{p}-{t}.scribe.json")["words"] if w.get("type", "word") == "word"]
        assert len(words) == len(texts[p].split())
    assert m["checks"]["samples"] == m["master_frames"] * 2000 and m["checks"]["unchanged_passages_largest_difference_from_v5_and_v6"] == 0
    for name, j in joins.items():
        assert j["gain_db"] == 0 and j["sha256"] == takes["additional_takes"][name]["sha256"]
        assert max(m["joins"][name[:3]]["outside_the_new_sentence_against_master_v5_max_difference"]) == 0


def test_every_fill_of_the_master_lies_at_its_takes_floor_and_does_not_repeat():
    r = doc("narration-master-v7.json")["room_tone"]
    for k, g in r["after_v7"].items():
        assert g.get("repetition", 0) < 0.5
        if k != "end":                                 # the end is measured while it fades
            assert g["noise_dbfs"] == pytest.approx(r["take_floor_dbfs"][k], abs=1.0)
