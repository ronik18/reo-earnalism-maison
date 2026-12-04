"""The pilot's text front door (leg A, rows tagged "text") and the words-cell variant (rows tagged "asr").

Rows have the pilot_walk shape {leg, run, stage, gate, waiting_on, lang, next}. Dry and offline: every act is the
harness's scripted actor (the owner stand-in is labelled in h.log), never `make`. Task 7 merges these rows into the
pilot's all_rows."""
import json

from tests._makeharness import FIXTURES, Harness

PILOT = "pilot-lantern-ferry"
FRAMES_PILOT = {k: v for k, v in json.loads((FIXTURES / PILOT / "frames.json").read_text(encoding="utf-8")).items()
                if k != "closing"}   # title and author only: the spoken closing is the operator's wait
LANGS = ["en", "bn"]


def tag(leg, row):
    return {"leg": leg, "run": row["run"], "stage": row["stage"], "gate": row["gate"],
            "waiting_on": row["waiting_on"], "lang": row.get("lang"), "next": row["next"]}


def pilot_harness(tmp_path, source_kind="maison_export") -> Harness:
    return Harness(tmp_path, PILOT, LANGS, source_kind=source_kind, p4=True, real_caps=True, frames=FRAMES_PILOT,
                   p6=True)


def leg_a(tmp_path) -> list:
    """`make <owner>/pilot.md` with no --rights: G1 waits on the owner, a re-run does not move it, the scripted owner
    (stand-in) writes the evidence, the next run passes G1 and stops at the first make-confirm wait."""
    return leg_a_walk(tmp_path)[1]


def leg_a_walk(tmp_path):
    """(harness, rows) of leg_a."""
    h = pilot_harness(tmp_path, "text")
    rows = [tag("text", h.step()), tag("text", h.step())]   # the wait, then the unmoved re-run
    assert rows[0]["gate"] == rows[1]["gate"] == "G1" and rows[0]["waiting_on"] == "owner"
    h.actors.owner("G1")
    rows.append(tag("text", h.step()))
    return h, rows


def words_walk(tmp_path):
    """(harness, rows): the en-source narration loop with an `asr` rate in the tmp rates.json: the rows from run 1 up to the first
    wait the words cell causes (or the first wait no script covers)."""
    h = pilot_harness(tmp_path)
    rates = json.loads(h.rates.read_text(encoding="utf-8"))
    rates["asr"] = {"stub": True}
    h.rates.write_text(json.dumps(rates), encoding="utf-8")
    rows = h.drive(until_gate="G3", stop=lambda r: r["stage"] == "narration" and "words cell" in r["next"])
    return h, [tag("asr", r) for r in rows]


def words_variant(tmp_path) -> list:
    """The rows of words_walk (leg "asr")."""
    return words_walk(tmp_path)[1]
