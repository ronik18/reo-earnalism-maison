"""P4 Task 7: `make` drives the source language's narration through the loop (narrloop.next_action) and stops at the
owner. It splits the takes, writes the order in-process (narrorder.write, journalled make/narration_ordered), waits while
root does the ElevenLabs work, runs `score <job> --root R`, orders redo takes within the approved redo share and the take
cap, and stops at the owner's listen (G3) or the owner's `--accept-score`. It never reserves, issues, settles, imports,
accepts or approves.

The root here is a minimal stand-in for root's provider step (Task 12 moves it into the harness): for each open order it
runs the real `eleven.reserve(..., order=)`, `issue` and `settle` on the harness's tmp ElevenLabs ledger (zero real
credits) and the real `import-take` of synthetic takes. The score is the real `score` command with the measurement
replaced by a scripted one (a truncation on the takes the test names, for as many takes as it names), so a fault is
injected without real speech.

A title is P4-aware only when the P4-aware make ran it first with no narration (make/p4_aware, journalled before its
record exists). The committed goldens and the Task 1 pins walk titles as they stood before P4 (Harness(p4=False)), so their
narration waits stay exactly as frozen; `test_pre_p4_*` prove a P4-aware make leaves such titles alone. No network."""
import ast
import json
import shutil
from pathlib import Path
from unittest import mock

import numpy as np
import pytest

from eav import cli, eleven, indreview, make, makestate, narrorder, orchestrate, quality
from eav.record import Record

from tests._makeharness import Harness, _in_process, no_network  # noqa: F401  (no_network: the fixture)
from tests.test_eleven_import import CPS, RATE, _floor, _voiced, write_wav
from tests.test_p4_characterization import frozen
from tests.test_make_golden import pattern_of

GIANT = "the-selfish-giant"
CLOSING = "The end"
EAV = Path(make.__file__).resolve().parent
G3_TEXT = ("An independent reviewer that did not make the narration takes of {job} checks them and records it "
           "(review/independent/*.json, eav.independent-review/1, subject narration_takes; {job}: narration_takes "
           "{digest}); no person is asked to listen")


def g3_text(h) -> str:
    rec = Record.load(h.root)
    job = cli._latest_job(rec, "narration", "film-01")
    return G3_TEXT.format(job=job["job_id"], digest=cli._takes_now(rec, job))
CLEAN, FAULTY = 92.0, 62.0


# ------------------------------------------------------------------------------------------------ root's stand-in
class Root:
    """Root's ElevenLabs step bound to make's open order: reserve --order, issue, settle (tmp ledger, credits equal to the
    billed characters), synthetic takes, then the real import-take (with --redo-of for a redo order). `faults`:
    {take_id: n} makes the scripted score flag a truncation on the units of that take for its first n takes."""

    def __init__(self, h, faults=None):
        self.h, self.faults, self.used, self.orders = h, dict(faults or {}), 0, []
        self.audio = h.d / "eleven-audio"
        self.audio.mkdir()
        h.runner.effects["score"] = self.score
        h.providers.eleven = self.fulfil   # Harness.drive's narration/root act

    def plan(self):
        p = self.h.root / narrorder.DIR / "takes-film-01" / "takes-plan.json"
        return p, json.loads(p.read_text(encoding="utf-8"))

    def fulfil(self, h=None):
        h = self.h
        rec = Record.load(h.root)
        op = narrorder.open_order(h.root, eleven._load(h.eleven_ledger)["rows"], rec)
        assert op is not None, "root acts only on an open order make wrote"
        self.orders.append(op["n"])
        plan_path, plan = self.plan()
        assert op["takes_plan"]["path"] == plan_path.relative_to(h.root).as_posix()
        batch = h.d / f"scripts-order-{op['n']:03d}"   # the order's takes only: reserve --order refuses any other
        for t in op["takes"]:
            rel = f"frames/{t['take_id'][6:]}.txt" if t["take_id"].startswith("frame-") else f"{t['take_id']}.txt"
            (batch / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(plan_path.parent / rel, batch / rel)
        with mock.patch.object(eleven, "ROSTER", h.roster):
            r = eleven.reserve(h.eleven_ledger, plan_path, batch, eleven.MONTHLY_CREDITS - self.used,
                               order=Path(op["order_path"]), monthly_credits=eleven.MONTHLY_CREDITS)
        for tid, sha in r["new"]:
            row = next(x for x in eleven._load(h.eleven_ledger)["rows"] if x["take_id"] == tid
                       and x["script_sha256"] == sha and x["status"] == "reserved")
            eleven.issue(h.eleven_ledger, tid, sha=sha)
            self.used += row["chars"]
            eleven.settle(h.eleven_ledger, tid, f"gen-{tid}-{row['round']}", "flow-1", "session-1", row["chars"],
                          self.used, sha=sha)
        entries = {e["take_id"]: e for e in list(plan["takes"]) + list(plan["frames"])}
        for t in op["takes"]:
            self.write(entries[t["take_id"]], seed=7 * op["n"])
        extra = ["--redo-of", op["redo_of"]] if op.get("redo_of") else []
        h.actors._cli("import-take", "film-01", "--root", h.root, "--manifest", plan_path, "--scripts", plan_path.parent,
                      "--audio", self.audio, "--engine", "elevenlabs", "--model", "eleven_v3", "--eleven-ledger",
                      h.eleven_ledger, *extra)
        return op["n"]

    def write(self, entry, seed):
        """<take_id>.wav: one voiced tone per piece with breaths between (a frame: one tone)."""
        if entry["take_id"].startswith("frame-"):
            parts = [_voiced(max(len(entry["text"]) / CPS, 0.6), 190.0, seed + 4)]
        else:
            plan = json.loads((self.h.root / "plan.json").read_text(encoding="utf-8"))
            sc = next(s for s in plan["plan"]["films"][0]["scenes"] if s["scene_id"] == entry["scene"])
            text, ps = eleven._pieces(sc, plan["language"], {})
            at = {(p["unit_key"], p["segment"]): text[p["start"]:p["end"]] for p in ps}
            parts = []
            for i, s in enumerate(entry["spans"]):
                if i:
                    parts.append(_floor(int(0.35 * RATE), seed + 10 + i))
                parts.append(_voiced(len(at[(s["unit_key"], s["segment"])].strip()) / CPS, 190.0, seed + 20 + i))
        x = np.concatenate([_floor(int(0.12 * RATE), seed + 1), *parts, _floor(int(0.12 * RATE), seed + 2)])
        write_wav(self.audio / f"{entry['take_id']}.wav", x)

    def takes_made(self, tid) -> int:
        return sum(r["take_id"] == tid and r["status"] == "generated" for r in eleven._load(self.h.eleven_ledger)["rows"])

    def scripted(self, units, wav_dir, voices, expressive, engine="parler", pause_units=()):
        """quality.score_narration's result shape: a truncation on every unit of a faulty take, else clean."""
        bad = [u for u in units if any(self.takes_made(s.get("take_id")) <= self.faults.get(s.get("take_id"), 0)
                                       for s in u.get("segments") or [])]
        return {"schema": quality.SCHEMA, "score": FAULTY if bad else CLEAN,
                "categories": {c: float(w) for c, w in quality.WEIGHTS.items()}, "flagged_per_category": {},
                "lines": len(units), "minutes": 1.0, "expressive": bool(expressive), "quality_min": quality.QUALITY_MIN,
                "voice_medians": {}, "flagged": [
                    {"unit_key": u["unit_key"], "voice": u.get("voice"), "chars": len(u.get("text") or ""), "rate": 20.0,
                     "flags": [{"category": "truncation", "detail": "speech 1.9x the voice's median (scripted fault)"}],
                     "action": "redo"} for u in bad]}

    def score(self, argv):
        """make's `score <job> --root R`: the real command, its measurement scripted."""
        assert argv[0] == "score" and [a for a in argv if a.startswith("--")] == ["--root"], argv
        with mock.patch.object(quality, "score_narration", self.scripted), mock.patch.object(eleven, "ROSTER", self.h.roster):
            code, out = _in_process(argv)
        assert code == 0, out


def giant(tmp_path, share=None, faults=None, p4=True) -> tuple:
    """The Giant fixture as a P4-aware root (or not), its spoken closing words in orchestrate.json, the redo share in its
    tmp rates.json (the owner decides it with the quote), walked to the owner's G2 and decided."""
    h = Harness(tmp_path, GIANT, ["en"], p4=p4)
    cfg = json.loads((h.root / "orchestrate.json").read_text(encoding="utf-8"))
    (h.root / "orchestrate.json").write_text(json.dumps({**cfg, "closing": CLOSING}), encoding="utf-8")
    if share is not None:
        rates = json.loads(h.rates.read_text(encoding="utf-8"))
        h.rates.write_text(json.dumps({**rates, "eleven_redo_share": share}), encoding="utf-8")
    root = Root(h, faults)
    rows = h.drive(until_gate="G2")
    assert rows[-1]["gate"] == "G2" and rows[-1]["waiting_on"] == "owner", rows[-1]
    h.actors.owner("G2")
    return h, root


def narrate(h, root, max_runs=10) -> list:
    """make runs; root fulfils each open order it waits on; stop at any other wait."""
    rows = []
    for _ in range(max_runs):
        row = h.step()
        rows.append(row)
        if row["stage"] == "narration" and row["waiting_on"] == "root" and "voices order" in row["next"]:
            root.fulfil()
            continue
        break
    return rows


def proj(rows) -> list:
    return [(r["stage"], r["gate"], r["waiting_on"]) for r in rows]


def orders(h) -> list:
    return [d for d, _ in narrorder.read_all(h.root)]


def events(h, stage, result) -> list:
    return [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == (stage, result)]


def job_id(h) -> str:
    return cli._latest_job(Record.load(h.root), "narration", "film-01")["job_id"]


def first_take(h) -> str:
    return json.loads((h.root / narrorder.DIR / "takes-film-01" / "takes-plan.json").read_text(
        encoding="utf-8"))["takes"][0]["take_id"]


# ------------------------------------------------------------------------------------------------ the loop's flow
def test_order_then_root_then_score_then_g3(tmp_path, no_network):
    h, root = giant(tmp_path)
    rows = narrate(h, root)
    assert proj(rows) == [("narration", None, "root"), ("voice_listen", "G3", "reviewer")]
    assert "order make/narration/order-001.json" in rows[0]["next"] and "make never reserves" in rows[0]["next"]
    jid = job_id(h)
    assert rows[1]["next"] == g3_text(h)   # the frozen G3 sentence
    assert [o["n"] for o in orders(h)] == [1] and orders(h)[0]["kind"] == "first" and root.orders == [1]
    assert sorted(p.name for p in (h.root / narrorder.DIR).glob("order-*")) == ["order-001.json", "order-001.sha256"]
    ordered = events(h, *make.ORDER_EVENT)
    assert len(ordered) == 1 and ordered[0]["detail"]["n"] == 1 and ordered[0]["detail"]["kind"] == "first"
    assert set(ordered[0]["detail"]) - {"jid", "replayed"} == {"lang", "n", "sha256", "kind", "takes", "max_credits"}
    assert ordered[0]["detail"]["sha256"] == narrorder.load(h.root / narrorder.DIR / "order-001.json")[1]
    scored = events(h, "quality", "scored")
    assert len(scored) == 1 and scored[0]["detail"]["job_id"] == jid and scored[0]["detail"]["score"] == CLEAN
    assert [c for c in h.runner.calls if c[0] == "score"] == [["score", jid, "--root", str(h.root)]]
    split = [c for c in h.runner.calls if c[0] == "split-takes"]
    assert len(split) == 1 and split[0][split[0].index("--closing") + 1] == CLOSING
    assert not events(h, "quality", "accepted")
    st = makestate.load(h.root)
    assert st["gates"]["G3"]["status"] == "waiting" and st["narration"]["en"]["action"] == "listen"
    assert st["narration"]["en"]["job"] == jid and st["narration"]["en"]["order"] == 1
    h.actors.owner("G3")   # the owner's listen moves the title on
    assert h.step()["stage"] == "film"


def test_an_independent_review_of_the_takes_passes_g3_and_says_nobody_listened(tmp_path, no_network, monkeypatch):
    """Owner, 24 December 2026: no person is asked to listen. With no validated hearer for the language the gate records
    the review as such; a review of other bytes does not pass."""
    monkeypatch.setattr(indreview, "hearers", lambda lang="en", policy=None: [])
    h, root = giant(tmp_path)
    rows = narrate(h, root)
    assert proj(rows)[-1] == ("voice_listen", "G3", "reviewer")
    rec = Record.load(h.root)
    job = cli._latest_job(rec, "narration", "film-01")
    review = h.root / indreview.DIR / "takes.json"
    review.parent.mkdir(parents=True, exist_ok=True)
    doc = {"schema": indreview.SCHEMA, "reviewer": "reviewer-agent", "reviewer_kind": "agent", "maker": "root",
           "at": "2026-12-24T00:00:00+00:00", "verdict": "accept",
           "subjects": [{"kind": "narration_takes", "sha256": "0" * 64}], "checked": ["the take records"],
           "findings": [], "listening": "nobody"}
    review.write_text(json.dumps(doc), encoding="utf-8")
    assert h.step()["gate"] == "G3"
    doc["subjects"][0]["sha256"] = cli._takes_now(rec, job)
    review.write_text(json.dumps(doc), encoding="utf-8")
    assert h.step()["stage"] == "film"
    g3 = makestate.load(h.root)["gates"]["G3"]
    assert (g3["status"], g3["evidence"]["result"], g3["evidence"]["listening"]) == ("passed", "independent_review",
                                                                                  "nobody")


def test_redo_round_then_g3(tmp_path, no_network):
    h, root = giant(tmp_path, share=0.5)
    h.step()   # make splits and writes order 1
    take = first_take(h)
    root.faults[take] = 1   # the first take of it is truncated; the redo is clean
    root.fulfil()
    rows = narrate(h, root)
    assert proj(rows) == [("narration", None, "root"), ("voice_listen", "G3", "reviewer")]
    assert "order make/narration/order-002.json" in rows[0]["next"] and f"--redo-of {job_id(h)}" in rows[0]["next"]
    o2 = orders(h)[1]
    assert (o2["n"], o2["kind"], o2["redo_of"]) == (2, "redo", job_id(h))
    assert [(t["take_id"], t["round"], t["reason"]) for t in o2["takes"]] == [(take, 2, "auto:score-truncation")]
    assert root.orders == [1, 2] and root.takes_made(take) == 2
    assert [e["detail"]["score"] for e in events(h, "quality", "scored")] == [FAULTY, CLEAN]
    assert rows[1]["next"] == g3_text(h)


def test_cap_reached_waits_owner_accept(tmp_path, no_network):
    h, root = giant(tmp_path, share=1.0)
    h.step()
    take = first_take(h)
    root.faults[take] = 99   # every take of it is truncated
    root.fulfil()
    rows = narrate(h, root)
    assert proj(rows) == [("narration", None, "root"), ("narration", None, "root"), ("voice_listen", None, "owner")]
    assert [o["n"] for o in orders(h)] == [1, 2, 3] and root.orders == [1, 2, 3]
    assert [[t["round"] for t in o["takes"]] for o in orders(h)[1:]] == [[2], [3]]
    nxt = rows[-1]["next"]
    assert f"--accept-score {FAULTY:.1f}" in nxt and "bundle-audio" in nxt and "make accepts and approves nothing" in nxt
    assert not (h.root / narrorder.DIR / "order-004.json").exists()
    rows_ledger = [r for r in eleven._load(h.eleven_ledger)["rows"] if r["take_id"] == take]
    assert sorted(r["round"] for r in rows_ledger) == [1, 2, 3] and all(r["status"] == "generated" for r in rows_ledger)
    again = h.step()   # make runs again: still the owner's, nothing ordered
    assert (again["stage"], again["gate"], again["waiting_on"]) == ("voice_listen", None, "owner")
    assert len(orders(h)) == 3 and not events(h, "quality", "accepted")
    assert makestate.load(h.root)["gates"]["G3"]["status"] != "passed"


# ------------------------------------------------------------------------------------------------ never the owner's acts
def _calls(tree):
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call)]


def _names(node) -> set:
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            out.add(n.value)
    return out


WRITERS = ("write_text", "write_bytes", "write", "open", "_atomic_write", "emit", "event", "unlink", "mkdir",
           "copyfile", "replace", "rename", "link")


def test_make_never_accepts_or_approves_narration():
    for name in ("make.py", "narrloop.py", "narrorder.py"):
        tree = ast.parse((EAV / name).read_text(encoding="utf-8"))
        for c in _calls(tree):
            fn = c.func.attr if isinstance(c.func, ast.Attribute) else getattr(c.func, "id", "")
            args = [*c.args, *(k.value for k in c.keywords)]
            if fn in WRITERS:   # no writer is ever handed the owner's approval file or the owner's record
                seen = set().union(set(), *(_names(a) for a in [*args, c.func]))
                assert not seen & {"APPROVAL_FILE", "OWNER_RECORD", "narration-only-approval.json",
                                   "OWNER_TASKS.md"}, (name, ast.unparse(c))
            if fn in ("event", "emit"):
                consts = [a.value for a in c.args if isinstance(a, ast.Constant)]
                assert "accepted" not in consts and "owner_approved" not in consts, (name, ast.unparse(c))
        for n in ast.walk(tree):   # no built argv carries an --accept flag
            if isinstance(n, ast.List):
                for e in n.elts:
                    assert not (isinstance(e, ast.Constant) and isinstance(e.value, str)
                                and e.value.startswith("--accept")), (name, ast.unparse(n))
    for argv in (["bundle-audio", "--root", "R", "--out", "o", "--review"], ["score", "x", "--redo"],
                 ["score", "x", "--root", "R", "--rates", "r.json"],
                 ["import-take", "film-01", "--root", "R", "--manifest", "m"],
                 ["eleven", "reserve", "--ledger", "l", "--plan", "p", "--order", "o"],
                 ["split-takes", "--root", "R", "--assign-voices"], ["split-takes", "--root", "R", "--assign"],
                 ["adopt", "--spec", "s", "--root", "R", "--reason", "x"],
                 ["score", "x", "--root", "R", "--accept-score", "70.0"]):
        with pytest.raises(ValueError):
            make.check_argv(argv)
    make.check_argv(["score", "job-1", "--root", "R"])
    make.check_argv(["split-takes", "film-01", "--root", "R", "--out", "o", "--closing", "c"])
    make.check_argv(["split-takes", "--root", "R", "--assign-voices"], confirmed_cast=True)
    assert set(make.MAKE_ALLOWED) == {"init", "plan", "split-takes", "score", "lang-root", "adopt"}
    assert {"--redo", "import-take", "eleven", "bundle-audio"} <= set(make.MAKE_REFUSED)


def test_forged_accepted_event_does_not_move_the_wait(tmp_path, no_network):
    """A quality/accepted event not written by the owner's --accept-score (no command or by, an unknown command, another
    by) never counts: the wait stays the owner's accept, it does not move on to G3, and G3 itself reads only the approval."""
    h, root = giant(tmp_path)   # no redo share: a fault goes to the owner, never voiced again by make
    h.step()
    root.faults[first_take(h)] = 99
    root.fulfil()
    row = h.step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("voice_listen", None, "owner")
    accept_next = row["next"]
    assert f"--accept-score {FAULTY:.1f}" in accept_next
    rec = Record.load(h.root)
    job = cli._latest_job(rec, "narration", "film-01")
    st = cli._quality_state(rec, job)
    base = {"job_id": job["job_id"], "score": st["score"], "takes_set_sha256": st["digest"]}
    for extra in ({}, {"command": "film film-01"}, {"by": cli.QUALITY_ACCEPT_BY},
                  {"command": "film film-01", "by": "make"}, {"command": "score", "by": cli.QUALITY_ACCEPT_BY}):
        rec.event("quality", "accepted", {**base, **extra})
        for _ in range(2):
            row = h.step()
            assert (row["stage"], row["gate"], row["waiting_on"]) == ("voice_listen", None, "owner"), extra
            assert row["next"] == accept_next
    with mock.patch.object(eleven, "ROSTER", h.roster):
        st = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root), orchestrate.utcnow,
                         rates_path=h.rates)
    assert st["gates"]["G3"]["status"] != "done" and st["stage"] == "voice_listen"
    assert cli._approved_voice(Record.load(h.root), h.root, "film-01") is None   # G3 reads only the owner's approval
    assert len(orders(h)) == 1 and not (h.root / "maison").exists()


def test_forged_state_never_passes_g3(tmp_path, no_network):
    h, root = giant(tmp_path)
    narrate(h, root)
    p = h.root / "make" / "state.json"
    st = json.loads(p.read_text(encoding="utf-8"))
    st["narration"] = {"en": {"action": "done", "job": job_id(h)}}
    st["gates"]["G3"] = {"status": "passed", "evidence": {"stage": "voice_listen", "result": "owner_approved", "at": "x"}}
    st["stage"] = "film"
    p.write_text(json.dumps(st), encoding="utf-8")
    row = h.step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("voice_listen", "G3", "reviewer")
    assert makestate.load(h.root)["gates"]["G3"]["status"] == "waiting"


# ------------------------------------------------------------------------------------------------ titles before P4
def test_pre_p4_title_keeps_its_narration_wait(tmp_path, no_network):
    """A title an earlier (pre-P4) make walked to the narration wait keeps root's wait exactly when a P4-aware make runs
    it: no marker, no split, no order."""
    h, _ = giant(tmp_path, p4=False)
    first = h.step()
    assert (first["stage"], first["gate"], first["waiting_on"]) == ("narration", None, "root")
    h.p4 = True   # the P4-aware make runs the same title now
    row = h.step()
    want = frozen()["derive"]["narration"]
    assert (row["stage"], row["gate"], row["waiting_on"]) == tuple(want["waiting"][k] for k in ("stage", "gate", "on"))
    assert pattern_of(row["next"], h.root, h.d) == want["next"] == pattern_of(first["next"], h.root, h.d)
    assert not events(h, *make.P4_AWARE_EVENT) and not (h.root / narrorder.DIR).exists()
    assert not [c for c in h.runner.calls if c[0] in ("split-takes", "score")]


def test_pre_p4_title_with_root_imported_job_unchanged(tmp_path, no_network):
    """A title whose narration root imported before P4 (no order): the first owner wait is G3 exactly as before, and a
    P4-aware make orders, splits and scores nothing for it."""
    h, _ = giant(tmp_path, p4=False)
    h.providers = type(h.providers)(h)   # root's pre-P4 import (the harness's stub narration job), not an order
    assert h.step()["waiting_on"] == "root"
    jid = h.providers.eleven()
    h.p4 = True
    row = h.step()
    want = frozen()["derive"]["voice_listen"]
    assert (row["stage"], row["gate"], row["waiting_on"]) == tuple(want["waiting"][k] for k in ("stage", "gate", "on"))
    assert row["next"] == g3_text(h)
    assert pattern_of(row["next"], h.root, h.d) == want["next"]
    assert not events(h, *make.P4_AWARE_EVENT) and not (h.root / narrorder.DIR).exists()
    assert not [c for c in h.runner.calls if c[0] in ("split-takes", "score")]


def test_p4_marker_written_once_on_the_first_run(tmp_path, no_network):
    h, _ = giant(tmp_path)
    marks = events(h, *make.P4_AWARE_EVENT)
    assert len(marks) == 1 and marks[0]["detail"].get("replayed") is True   # journalled before the record existed
    h.step()
    assert len(events(h, *make.P4_AWARE_EVENT)) == 1
