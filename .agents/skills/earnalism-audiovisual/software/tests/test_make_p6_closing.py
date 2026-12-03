"""P6 root ruling: for a P6-aware title (`make/p6_aware`) `make` asks the operator for the spoken closing words before the
owner's first quote decision (G2), so the first quote already prices the closing's characters and G2 never reopens for
them. A title without the marker keeps its frames wait after G2 exactly as before (every committed golden walks such a
title). No spend, no network (tests/conftest.py blocks the network for every test_make* module)."""
import json

from eav import make, makequote
from eav.record import Record

from tests._makeharness import FIXTURES, Harness

PILOT = "pilot-lantern-ferry"
FRAMES_PILOT = {k: v for k, v in json.loads((FIXTURES / PILOT / "frames.json").read_text(encoding="utf-8")).items()
                if k != "closing"}   # title and author only: the spoken closing is the operator's wait
CLOSING_WAIT = "The operator writes the spoken closing words"


def pilot(tmp_path, p6):
    return Harness(tmp_path, PILOT, ["en", "bn"], p4=True, p6=p6, real_caps=True, frames=FRAMES_PILOT)


def is_g2(row) -> bool:
    return row["gate"] == "G2" and row["waiting_on"] == "owner"


def decided(h) -> list:
    return [e["detail"] for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.QUOTE_EVENT]


def quote_now(h) -> dict:
    return json.loads((h.root / "make" / "quote.json").read_text(encoding="utf-8"))


def test_p6_title_waits_for_the_closing_before_any_quote_decision(tmp_path):
    h = pilot(tmp_path, p6=True)
    rows = h.drive(until_gate="G2", stop=lambda r: CLOSING_WAIT in r["next"])
    last = rows[-1]
    assert CLOSING_WAIT in last["next"], [r["next"] for r in rows]
    assert (last["stage"], last["gate"], last["waiting_on"]) == ("quote", None, "operator")
    assert "\n" not in last["next"] and "Next:" not in last["next"]
    assert not any(is_g2(r) for r in rows) and not decided(h)
    assert "closing" in " ".join(quote_now(h).get("missing") or [])   # the quote on disk lacks it: nobody decides it yet
    again = h.step()   # re-run with nobody acting: the identical wait
    assert again["next"] == last["next"] and again["waiting_on"] == "operator" and not decided(h)


def test_p6_first_quote_prices_the_closing_and_g2_never_reopens_for_it(tmp_path):
    h = pilot(tmp_path, p6=True)
    rows = h.drive(until_gate="G3", stop=lambda r: "voices order" in r["next"])
    assert "voices order" in rows[-1]["next"], [r["next"] for r in rows]
    waits = [r for r in rows if CLOSING_WAIT in r["next"] or is_g2(r)]
    assert [("closing" if CLOSING_WAIT in r["next"] else "G2") for r in waits] == ["closing", "G2"]
    assert [r["stage"] for r in waits] == ["quote", "quote"]
    d = decided(h)
    assert len(d) == 1
    q = quote_now(h)
    assert not any("closing" in m for m in q.get("missing") or [])
    assert q["eleven"]["credits"] == d[0]["credits"] and q["eleven"].get("reserve") == d[0].get("reserve")
    assert makequote.drift(d[0], q) == []


def test_title_without_the_p6_marker_keeps_the_closing_wait_after_g2(tmp_path):
    """The pre-P6 order, exactly: G2 on the quote without the closing, then the operator's frames wait at narration."""
    h = pilot(tmp_path, p6=False)
    rows = h.drive(until_gate="G3", stop=lambda r: CLOSING_WAIT in r["next"])
    last = rows[-1]
    assert (last["stage"], last["gate"], last["waiting_on"]) == ("narration", None, "operator")
    assert last["next"].endswith("then make splits the takes of film-01")
    assert any(is_g2(r) for r in rows) and len(decided(h)) == 1
    assert not [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.P6_AWARE_EVENT]


def test_p6_marker_written_once_and_never_after_a_quote_decision_or_an_earlier_run(tmp_path):
    bare, quoted, rerun = tmp_path / "bare", tmp_path / "quoted", tmp_path / "rerun"
    for root in (bare, quoted):
        Record.create(root, "stub", {"language": "en"})
    Record.load(quoted).event(*make.QUOTE_EVENT, {"sha256": "0" * 64})
    make._mark_p6_aware(bare, run_id="r1")
    make._mark_p6_aware(quoted, run_id="r1")
    assert make._p6_applies(Record.load(bare)) and not make._p6_applies(Record.load(quoted))
    make._mark_p6_aware(bare, run_id="r1")   # once only
    assert len([e for e in Record.load(bare).data["events"] if (e["stage"], e["result"]) == make.P6_AWARE_EVENT]) == 1
    jr = make.Journal(rerun)
    jr.emit("run_started", {"run_id": "r0"})
    make._mark_p6_aware(rerun, run_id="r1")   # an earlier make run of the title: never marked
    assert not [e for e in jr.events() if (e["stage"], e["result"]) == make.P6_AWARE_EVENT]


def test_p6_wait_and_marker_carry_no_title_literal():
    text = open(make.__file__, encoding="utf-8").read()
    for lit in ("Lantern", "lantern-ferry", "The end."):
        assert lit not in text
