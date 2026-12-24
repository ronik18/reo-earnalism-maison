"""P6 Task 6: the pilot's text front door (leg A, G1) and the words-cell variant. Dry, offline, no spend
(tests/conftest.py blocks the network for every test_make* module). Rows come from tests/_pilotlegs.py."""

from eav import cli, langtext, makestate
from tests._makeharness import Harness
from tests._pilotlegs import FRAMES_PILOT, PILOT, leg_a, pilot_harness, words_walk

ROW_KEYS = {"leg", "run", "stage", "gate", "waiting_on", "lang", "next"}


def proj(row):
    return row["stage"], row["gate"], row["waiting_on"]


def test_text_leg_g1_waits_on_the_owner_until_evidence(tmp_path):
    h = Harness(tmp_path, PILOT, ["en", "bn"], source_kind="text", p4=True, real_caps=True, frames=FRAMES_PILOT,
                p6=True)
    for _ in range(2):
        assert proj(h.step()) == ("source", "G1", "owner")
    assert not (h.root / "record.json").exists() and h.log == []
    h.actors.owner("G1")
    row = h.step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("quote", None, "reviewer") and "make-confirm" in row["next"]
    st = makestate.load(h.root)
    assert st["gates"]["G1"]["status"] == "passed" and st["source"]["rights"]["basis"] == "public_domain"
    bn = next(x for x in st["langs"] if x["lang"] == "bn")
    # the finding: a text source cannot carry translations[bn]. The hold itself (held_no_text) is decided only when the
    # derived lane starts, after the source narration; at the first confirm wait bn is still pending_p4.
    assert bn["status"] == "pending_p4"
    assert langtext.translation(cli._json(h.root / "source.json"), "bn") is None


def test_leg_a_rows(tmp_path):
    rows = leg_a(tmp_path)
    assert all(set(r) == ROW_KEYS and r["leg"] == "text" for r in rows)
    assert [proj(r) for r in rows[:2]] == [("source", "G1", "owner")] * 2
    assert rows[-1]["waiting_on"] == "reviewer" and "make-confirm" in rows[-1]["next"]


def test_words_cell_is_an_operator_step_when_an_asr_rate_exists(tmp_path):
    h, rows = words_walk(tmp_path)
    assert makestate.load(h.root)["narration"]["en"]["action"] == "words"
    assert all(set(r) == ROW_KEYS and r["leg"] == "asr" for r in rows)
    last = rows[-1]
    assert (last["stage"], last["waiting_on"]) == ("narration", "operator") and "words cell" in last["next"]
    assert not any("words cell" in r["next"] for r in rows[:-1])


def test_without_an_asr_rate_the_loop_never_waits_on_words(tmp_path):
    h = pilot_harness(tmp_path)
    rows = h.drive(until_gate="G3", stop=lambda r: "words cell" in r["next"])
    assert not any("words cell" in r["next"] for r in rows) and rows[-1]["gate"] == "G3"
