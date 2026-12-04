"""The narration order (`eav.narration-order/1`): make's work item for root's ElevenLabs step. Pure documents over a
takes plan, a room, a label and a quote sha; no ledger, no network, nothing spent."""
import json
import re
from pathlib import Path

import pytest

from eav import eleven, narrorder
from eav.makestate import AI_LABEL

from tests.test_eleven import _plan, _sentences

QSHA = "ab" * 32
TEXT = _sentences(2)
LEN = len(TEXT)


def room(n, ledger=10 ** 6, settled=0, open_=0):
    return {"allowance": n + settled + open_, "settled": settled, "open": open_, "ledger_available": ledger}


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "root"
    d = root / "make" / "narration" / "takes-film-01"
    d.mkdir(parents=True)
    plan = d / "takes-plan.json"
    plan.write_text(json.dumps(_plan([("f01s001-t01", TEXT), ("f01s001-t02", TEXT)], frames=[("closing", "সমাপ্ত")]),
                               ensure_ascii=False), encoding="utf-8")
    return root, plan


def mk(env, takes=None, rm=None, **kw):
    root, plan = env
    a = dict(lang="bn", role="source", target="film-01", kind="first", takes_plan_path=plan,
             takes=takes or [{"take_id": "f01s001-t01", "round": 1, "reason": "first"}], redo_of=None,
             room=rm or room(LEN), quote_sha=QSHA)
    a.update(kw)
    return narrorder.build(root, **a)


def files(root):
    d = root / narrorder.DIR
    return sorted(p.name for p in d.iterdir() if p.name.startswith(("order-", "."))) if d.is_dir() else []


def test_order_never_over_room(env):
    root, _ = env
    both = [{"take_id": "f01s001-t01", "round": 1, "reason": "first"}, {"take_id": "f01s001-t02", "round": 1, "reason": "first"}]
    with pytest.raises(ValueError, match=r"room of %d" % (2 * LEN - 1)):
        mk(env, both, room(2 * LEN - 1))
    assert files(root) == []
    doc = mk(env, both, room(2 * LEN))       # exactly the room is allowed
    assert doc["max_credits"] == 2 * LEN
    # the ledger can narrow the room below the title's allowance
    with pytest.raises(ValueError, match="room"):
        mk(env, both, room(10 ** 6, ledger=2 * LEN - 1))
    # write refuses an order that was edited over its own room
    doc["takes"][0]["chars_untagged"] += 1
    with pytest.raises(ValueError, match="over its room"):
        narrorder.write(root, doc)
    assert files(root) == []


def test_order_round_over_cap_refused(env):
    root, _ = env
    with pytest.raises(ValueError, match="eleven.MAX_ROUND"):
        mk(env, [{"take_id": "f01s001-t01", "round": eleven.MAX_ROUND + 1, "reason": "auto:words"}], kind="redo", redo_of="job-1")
    ok = mk(env, [{"take_id": "f01s001-t01", "round": eleven.MAX_ROUND, "reason": "auto:words"}], kind="redo", redo_of="job-1")
    assert ok["takes"][0]["round"] == 3
    assert files(root) == []


def test_order_reason_never_owner(env):
    with pytest.raises(ValueError, match="owner"):
        mk(env, [{"take_id": "f01s001-t01", "round": 2, "reason": "owner:x"}], kind="redo", redo_of="job-1")
    with pytest.raises(ValueError, match="first"):          # a first order carries 'first' only
        mk(env, [{"take_id": "f01s001-t01", "round": 1, "reason": "auto:words"}])
    ok = mk(env, [{"take_id": "f01s001-t01", "round": 2, "reason": "auto:score-truncation+pacing"}], kind="redo", redo_of="job-1")
    assert ok["takes"][0]["reason"].startswith("auto:")


def test_translation_order_is_labelled(env):
    doc = mk(env, role="translation", lang="en")
    assert doc["label"] == AI_LABEL
    doc["label"] = None
    with pytest.raises(ValueError, match="label"):
        narrorder.write(env[0], doc)
    with pytest.raises(ValueError, match="label"):          # a source order is not labelled
        narrorder.write(env[0], dict(mk(env), label=AI_LABEL))


def test_order_has_no_owner_fields(env):
    root, _ = env
    doc = mk(env, pauses={"sentence": 0.5, "comma": 0.25})

    def keys(n):
        if isinstance(n, dict):
            for k, v in n.items():
                yield k
                yield from keys(v)
        elif isinstance(n, list):
            for v in n:
                yield from keys(v)

    assert not {"by", "quote", "approved", "decision"} & set(keys(doc))
    for bad in ({"approved": True}, {"takes": [dict(doc["takes"][0], by="O")]}, {"room": dict(doc["room"], decision="x")},
                {"pauses": {"quote": 1}}):
        with pytest.raises(ValueError, match="owner field"):
            narrorder.write(root, dict(doc, **bad))
    assert files(root) == []


def test_order_comes_from_the_plan(env):
    doc = mk(env, [{"take_id": "frame-closing", "round": 1, "reason": "first"}], room(50))
    assert doc["takes"] == [{"take_id": "frame-closing", "voice": "narrator", "round": 1, "chars_untagged": len("সমাপ্ত"),
                             "reason": "first"}]
    assert (doc["title_slug"], doc["edition_id"], doc["takes_plan"]["job_draft"]) == ("t", "ed-t", "narration-elevenlabs-0000aaaa")
    assert doc["takes_plan"]["path"] == "make/narration/takes-film-01/takes-plan.json"
    with pytest.raises(ValueError, match="not in"):
        mk(env, [{"take_id": "nope", "round": 1, "reason": "first"}])
    with pytest.raises(ValueError, match="chars_untagged"):   # the characters are the plan's, never the caller's
        mk(env, [{"take_id": "f01s001-t01", "round": 1, "reason": "first", "chars_untagged": 1}])


def test_write_is_atomic_numbered_and_never_a_rewrite(env):
    root, _ = env
    p1, s1 = narrorder.write(root, mk(env))
    p2, s2 = narrorder.write(root, mk(env))
    assert (p1.name, p2.name) == ("order-001.json", "order-002.json")
    assert json.loads(p2.read_text(encoding="utf-8"))["n"] == 2
    assert re.fullmatch(r"[0-9a-f]{64}", s1) and s1 != s2
    before = p1.read_bytes()
    narrorder.write(root, mk(env))
    assert p1.read_bytes() == before
    assert not [n for n in files(root) if n.startswith(".")]          # no temp file left
    assert [(d["n"], s) for d, s in narrorder.read_all(root)] == [(1, s1), (2, s2), (3, narrorder.read_all(root)[2][1])]
    # a number claimed by a sidecar alone is never reused
    (root / narrorder.DIR / "order-004.sha256").write_text("x\n")
    assert narrorder.write(root, mk(env))[0].name == "order-005.json"


def test_load_checks_the_recorded_sha(env):
    root, _ = env
    p, sha = narrorder.write(root, mk(env))
    assert narrorder.load(p)[1] == sha
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["max_credits"] = 10 ** 6
    p.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="recorded"):
        narrorder.load(p)
    assert narrorder.read_all(root) == []                           # a tampered order is never offered
    p.with_suffix(".sha256").unlink()
    with pytest.raises(ValueError, match="no recorded sha256"):
        narrorder.load(p)


def test_open_order_is_the_latest_unfinished(env):
    root, _ = env
    assert narrorder.open_order(root, [], None) is None
    p, sha = narrorder.write(root, mk(env))
    got = narrorder.open_order(root, [], None)
    assert (got["order_sha256"], got["n"]) == (sha, 1)
    row = {"order_sha256": sha, "take_id": "f01s001-t01", "status": "generated", "settled_at": "2026-12-03T10:00:00+00:00"}

    class Rec:
        data = {"events": [{"at": "2026-12-03T09:00:00+00:00", "stage": "cli", "result": "job_target",
                            "detail": {"job_id": "j1", "takes_plan_sha256": got["takes_plan"]["sha256"]}},
                           {"at": "2026-12-03T09:30:00+00:00", "stage": "import", "result": "takes_checked",
                            "detail": {"job_id": "j1", "takes": {"f01s001-t01": "x"}}}]}

    assert narrorder.open_order(root, [row], Rec) is not None       # imported before it settled: still open
    Rec.data["events"][1]["at"] = "2026-12-03T11:00:00+00:00"
    assert narrorder.open_order(root, [row], Rec) is None
    assert narrorder.open_order(root, [dict(row, status="released")], Rec) is not None
