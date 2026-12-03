"""The P6 pilot (a dry, offline, end-to-end rehearsal of one synthetic title in en and bn): the harness hooks it needs.

Task 2 covers the hooks only (frames=, real_caps=, the setup list, act(), the spoken-closing act); the walk, the audit
and the report are later tasks. No spend, no network (tests/conftest.py blocks the network for every test_make* module)."""
import json

from tests._makeharness import FIXTURES, REPO_AV, Harness
from tests.test_make_golden import assert_matches_golden

PILOT = "pilot-lantern-ferry"
FRAMES_PILOT = {k: v for k, v in json.loads((FIXTURES / PILOT / "frames.json").read_text(encoding="utf-8")).items()
                if k != "closing"}   # title and author only: the spoken closing is the operator's wait


def test_drive_is_step_plus_act(tmp_path):
    h = Harness(tmp_path, "the-selfish-giant")
    rows = []
    for _ in range(80):
        row = h.step()
        rows.append(row)
        if row["gate"] == "G6" and row["waiting_on"] == "owner" or not h.act(row):
            break
    assert_matches_golden(h, rows)   # the committed golden, unchanged


def test_setup_lists_every_preplaced_file(tmp_path):
    h = Harness(tmp_path, PILOT, ["en", "bn"], p4=True, real_caps=True, frames=FRAMES_PILOT)
    placed = {p.relative_to(h.d).as_posix() for p in h.d.rglob("*") if p.is_file()}
    assert placed == {s["path"] for s in h.setup}
    assert {s["role"] for s in h.setup} <= {"operator", "root", "harness"}


def test_real_caps_are_read_not_typed(tmp_path):
    before = (REPO_AV / "rates.json").read_bytes()
    h = Harness(tmp_path, PILOT, ["en", "bn"], real_caps=True, frames=FRAMES_PILOT)
    prod, tmp = json.loads(before), json.loads(h.rates.read_text())
    for k in ("modal_month_cap_usd", "modal_title_cap_usd", "eleven_redo_share"):
        assert tmp[k] == prod[k]
    assert (REPO_AV / "rates.json").read_bytes() == before


def test_frames_without_closing_waits_on_the_operator(tmp_path):
    h = Harness(tmp_path, PILOT, ["en", "bn"], p4=True, real_caps=True, frames=FRAMES_PILOT)
    assert "closing" not in json.loads((h.root / "orchestrate.json").read_text())
    rows = h.drive(until_gate="G3", stop=lambda r: "spoken closing words" in r["next"])
    assert rows[-1]["waiting_on"] == "operator" and rows[-1]["gate"] is None
    assert h.actors.operator_acts(rows[-1]["next"]) and h.log[-1]["what"] == "closing"
