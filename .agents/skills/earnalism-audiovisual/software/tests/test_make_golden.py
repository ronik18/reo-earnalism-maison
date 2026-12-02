"""Dry-run goldens of `eav make`: The Selfish Giant (en) and ঠাকুর্দ্দা (bn, with the English AI translation) walked from
`make` to the owner's G6 wait with stub providers, no network and no spend, every owner wait met by a scripted owner.

The goldens (tests/fixtures/make/<slug>/golden.json) are the transcript of waits `make` printed, in order. They are
rewritten only by `EAV_UPDATE_GOLDENS=1`, which fails under CI; read a rewritten golden against design section 4.7 (the gate
order) before keeping it. The fixture sources are the first paragraphs of the production exports (public domain,
read once; edition_id e-fixture-<slug>, a recomputed content_sha256, no assets or timing maps)."""
import hashlib
import json
import os
import re
import threading
from pathlib import Path

import pytest

from eav import cli, make, makequote, makestate, scenes
from eav.record import Record

from tests._makeharness import FIXTURES, OWNER, Harness, StubRunner

CASES = {"the-selfish-giant": ["en"], "thakurda": ["bn", "en"]}
ROOT_TOKEN, SHA_TOKEN = "@@ROOT@@", "@@SHA@@"
OWNER_ORDER = ["G2", "G3", "G2", "pick", "G5", "G6"]   # the owner's waits, in design section 4.7 order (see test below)


# ------------------------------------------------------------------------------------------------ golden plumbing
def update_requested() -> bool:
    """EAV_UPDATE_GOLDENS=1 asks to rewrite the goldens; it is refused under CI (a CI run only ever compares)."""
    if os.environ.get("EAV_UPDATE_GOLDENS") != "1":
        return False
    if os.environ.get("CI"):
        pytest.fail("EAV_UPDATE_GOLDENS=1 is not allowed under CI: goldens are rewritten by hand, read, and committed")
    return True


def pattern_of(text, root) -> str:
    """A regex for one `next` text: the root path and any 64-hex sha become placeholders, the rest is literal."""
    t = re.sub(r"[0-9a-f]{64}", SHA_TOKEN, str(text).replace(str(root), ROOT_TOKEN))
    return re.escape(t).replace(ROOT_TOKEN, "<ROOT>").replace(SHA_TOKEN, "[0-9a-f]{64}")


def matches(pattern, text, root) -> bool:
    return re.fullmatch(pattern.replace("<ROOT>", re.escape(str(root))), text) is not None


def golden_doc(h, rows) -> dict:
    q = h.first_quote
    return {"slug": h.slug, "langs": h.langs,
            "quote": {"credits": q["eleven"]["credits"], "complete": q["complete"],
                      "basis": make._quote_block(q)["basis"]},
            "transcript": [{"stage": r["stage"], "gate": r["gate"], "waiting_on": r["waiting_on"],
                            "next_pattern": pattern_of(r["next"], h.root)} for r in rows]}


def golden_path(slug) -> Path:
    return FIXTURES / slug / "golden.json"


def load_golden(slug) -> dict:
    return json.loads(golden_path(slug).read_text(encoding="utf-8"))


def walk(tmp_path, slug):
    """The harness walked from the first make run to the owner's G6 wait."""
    h = Harness(tmp_path, slug, CASES[slug])
    return h, h.drive(until_gate="G6")


@pytest.fixture(scope="module")
def walked(tmp_path_factory):
    """Each golden title walked once for the module: {slug: (harness, transcript rows)} (the walks take seconds each;
    the tests that change the run build their own)."""
    cache = {}

    def get(slug):
        if slug not in cache:
            cache[slug] = walk(tmp_path_factory.mktemp(slug), slug)
        return cache[slug]
    return get


def assert_matches_golden(h, rows):
    g = load_golden(h.slug)
    assert [r["stage"] for r in rows] == [t["stage"] for t in g["transcript"]]
    for n, (r, t) in enumerate(zip(rows, g["transcript"]), 1):
        assert (r["stage"], r["gate"], r["waiting_on"]) == (t["stage"], t["gate"], t["waiting_on"]), f"row {n}"
        assert matches(t["next_pattern"], r["next"], h.root), f"row {n}: {r['next']!r} vs {t['next_pattern']!r}"
    assert len(rows) == len(g["transcript"])
    doc = golden_doc(h, rows)
    assert (doc["slug"], doc["langs"], doc["quote"]) == (g["slug"], g["langs"], g["quote"])


def owner_waits(h, rows) -> list:
    """The owner's waits in transcript order, named by gate or, for a wait with no gate, by what is picked or decided."""
    out = []
    for r in rows:
        if r["waiting_on"] == "owner":
            out.append(r["gate"] or ("pick" if "eav.cli pick" in r["next"] else "estimate"))
    return out


@pytest.mark.parametrize("slug", sorted(CASES))
def test_goldens_are_written_only_on_request(walked, slug):
    """The one place a golden is rewritten: EAV_UPDATE_GOLDENS=1, never under CI. Without it this test compares."""
    h, rows = walked(slug)
    if update_requested():
        golden_path(slug).write_text(json.dumps(golden_doc(h, rows), indent=1, ensure_ascii=False) + "\n",
                                     encoding="utf-8")
    assert_matches_golden(h, rows)


def test_update_is_refused_under_ci(monkeypatch):
    monkeypatch.setenv("CI", "true")
    monkeypatch.setenv("EAV_UPDATE_GOLDENS", "1")
    with pytest.raises(pytest.fail.Exception, match="not allowed under CI"):
        update_requested()
    monkeypatch.delenv("CI")
    assert update_requested() is True
    monkeypatch.delenv("EAV_UPDATE_GOLDENS")
    assert update_requested() is False


# ------------------------------------------------------------------------------------------------ the required tests
@pytest.mark.parametrize("slug", sorted(CASES))
def test_fixture_sources_are_clean_cuts_that_plan_to_two_scenes(slug):
    src_path = FIXTURES / slug / "source.json"
    src = cli._validate_export(src_path)   # init's own checks
    assert src["edition_id"] == f"e-fixture-{slug}" and src["public_domain_evidence"] is True
    assert src["assets"] == [] and src["timing_maps"] == [] and len(src["units"]) == 1
    digest = hashlib.sha256(json.dumps(src["units"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    assert src["content_sha256"] == digest   # recomputed for the cut text, not the export's
    films = scenes.plan_film(src, wpm=120)["films"]
    assert [len(f["scenes"]) for f in films] == [2]   # two scenes in one film



def test_selfish_giant_reaches_first_owner_wait(tmp_path):
    row = Harness(tmp_path, "the-selfish-giant").step()
    assert (row["stage"], row["waiting_on"], row["gate"]) == ("quote", "owner", "G2")


def test_selfish_giant_transcript_matches_golden(walked):
    h, rows = walked("the-selfish-giant")
    assert h.langs == ["en"]
    assert_matches_golden(h, rows)
    assert owner_waits(h, rows) == OWNER_ORDER
    assert rows[-1]["gate"] == "G6" and rows[-1]["waiting_on"] == "owner"


def test_thakurda_transcript_matches_golden(walked):
    h, rows = walked("thakurda")
    q = h.first_quote
    assert q["complete"] is False
    en = next(x for x in q["langs"] if x["lang"] == "en")
    assert (en["status"], en["credits"], en["ai_translation"], en["label"]) == ("pending_p4", None, True, "AI translation")
    assert next(x for x in q["langs"] if x["lang"] == "bn")["credits"] > 0
    assert any("the en text (the AI translation, P4)" in m for m in q["missing"])
    assert "AI translation" in "\n".join(makequote.text_lines(q))
    state = makestate.load(h.root)
    assert [(x["lang"], x["label"]) for x in state["langs"]] == [("bn", None), ("en", "AI translation")]
    events = [e["detail"] for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.QUOTE_EVENT]
    assert events[0]["accepted_incomplete"] is True and events[0]["langs"] == ["bn"]   # the owner accepted it incomplete
    assert [x["what"] for x in h.log if x["actor"] == "owner"][:2] == ["G2", "G3"]   # the owner, not make, decided it
    assert_matches_golden(h, rows)
    assert owner_waits(h, rows) == OWNER_ORDER


@pytest.mark.parametrize("slug", sorted(CASES))
def test_every_owner_wait_is_reached_by_make_not_skipped(walked, slug):
    h, rows = walked(slug)
    assert owner_waits(h, rows) == OWNER_ORDER   # none skipped, none reordered: the quote, the listen, ..., the rights
    owner_acts = [x for x in h.log if x["actor"] == "owner"]
    assert [x["what"].split()[0] for x in owner_acts] == ["G2", "G3", "G2", "pick", "G5"]
    for i, r in enumerate(rows):
        if r["waiting_on"] != "owner":
            continue
        mine = [x for x in owner_acts if x["after_run"] == r["run"]]
        if r is rows[-1]:   # G6: the owner's wait is where the walk ends; nothing runs past it
            assert not mine
            continue
        assert len(mine) == 1, f"row {r['run']} ({r['gate']}): the owner did not act before the next run"
        nxt = rows[i + 1]
        assert (nxt["stage"], nxt["gate"], nxt["next"]) != (r["stage"], r["gate"], r["next"]), "the wait did not move"
    # and no owner act happened without make having waited on the owner at that run
    waiting_runs = {r["run"] for r in rows if r["waiting_on"] == "owner"}
    assert {x["after_run"] for x in owner_acts} <= waiting_runs
    # the gates in the record were passed only by owner events (never by make)
    events = Record.load(h.root).data["events"]
    owner_events = [e for e in events if (e["stage"], e["result"]) in (make.QUOTE_EVENT, ("episodes", "owner_approved"),
                                                                         ("film_estimate", "owner_decided"))]
    assert owner_events and all(e["detail"].get("by") for e in owner_events)
    # the film-estimate hold was decided by the owner, in the same act that re-recorded the measured quote
    holds = [e for e in events if (e["stage"], e["result"]) == ("film_estimate", "owner_decided")]
    assert len(holds) == 1 and holds[0]["detail"]["by"] == OWNER
    assert [e["detail"]["by"] for e in events if (e["stage"], e["result"]) == make.QUOTE_EVENT] == [OWNER] * len(
        [e for e in events if (e["stage"], e["result"]) == make.QUOTE_EVENT])
    assert not [e for e in events if e["stage"] == "make" and e["result"] != "quote_decided" and "by" in e["detail"]]
    st = makestate.load(h.root)
    assert st["gates"]["G2"]["status"] == st["gates"]["G3"]["status"] == st["gates"]["G5"]["status"] == "passed"
    assert st["gates"]["G6"]["status"] == "waiting"


class Interrupt(StubRunner):
    """A run killed (Ctrl-C) once, inside the plan stage."""
    fired = False

    def __call__(self, argv):
        if argv[0] == "plan" and not self.fired:
            self.fired = True
            raise KeyboardInterrupt
        return super().__call__(argv)


def test_resume_mid_transcript(tmp_path):
    h = Harness(tmp_path, "the-selfish-giant", ["en"])
    h.runner = Interrupt(h)
    with pytest.raises(KeyboardInterrupt):
        h.step()
    events = Record.load(h.root).data["events"] if (h.root / "record.json").is_file() else []
    started = [e for e in Record.load(h.root).data["events"] if e["stage"] == "make" and e["result"] == "stage_started"
               and e["detail"]["stage"] == "plan"]
    assert len(started) == 1 and not (h.root / "plan.json").exists() and events   # killed after the plan stage started
    rows = h.drive(until_gate="G6")
    assert_matches_golden(h, rows)
    plans = [e for e in Record.load(h.root).data["events"] if e["stage"] == "make" and e["result"] == "stage_started"
             and e["detail"]["stage"] == "plan"]
    assert len(plans) == 2 and plans[1]["detail"].get("rerun_of") == plans[0]["detail"]["run_id"]   # rerun once
    assert [c[0] for c in h.runner.calls].count("plan") == 1   # the killed call raised before it was counted


class Slow(StubRunner):
    """Holds a make inside its plan stage until the test lets it go."""

    def __init__(self, harness):
        super().__init__(harness)
        self.inside, self.release, self.plans = threading.Event(), threading.Event(), 0

    def __call__(self, argv):
        if argv[0] == "plan":
            self.plans += 1
            self.inside.set()
            assert self.release.wait(30)
        return super().__call__(argv)


def test_concurrent_make_in_harness(tmp_path):
    h = Harness(tmp_path, "the-selfish-giant", ["en"])
    h.runner = slow = Slow(h)
    first = {}
    t = threading.Thread(target=lambda: first.update(row=h.step()))
    t.start()
    try:
        assert slow.inside.wait(30)
        row = h.step()   # the second make on the same root, while the first holds it inside `plan`
        assert row["waiting_on"] == "operator" and "another make holds" in row["next"] and row["gate"] is None
        assert "Next:" not in row["next"] and "\n" not in row["next"]
    finally:
        slow.release.set()
        t.join(30)
    assert first["row"]["gate"] == "G2" and slow.plans == 1   # exactly one ran
    assert len([e for e in Record.load(h.root).data["events"] if e["stage"] == "make" and e["result"] == "run_started"]) == 1
    h.runs = 0
    rows = h.drive(until_gate="G6")
    assert_matches_golden(h, rows)


# ------------------------------------------------------------------------------------------------ Task 8: no idle rows
# The waits of the P1 goldens (owner, reviewer, root, compute), frozen from the committed goldens before the idle rows
# were tidied away: (stage, gate, waiting_on) in transcript order. Both titles walk the same gates.
P1_WAITS = [("quote", "G2", "owner"), ("narration", None, "root"), ("voice_listen", "G3", "owner"),
            ("quote", "G2", "owner"), ("film", "G4", "reviewer"), ("film", "G4", "reviewer"),
            ("film", None, "compute"), ("film", None, "root"), ("film", None, "owner"), ("film", None, "compute"),
            ("film", None, "root"), ("film", None, "compute"), ("watch", "G5", "owner"), ("publish", "G6", "owner")]


@pytest.mark.parametrize("slug", sorted(CASES))
def test_no_golden_row_is_idle(slug):
    for n, r in enumerate(load_golden(slug)["transcript"]):
        assert r["waiting_on"] != "nobody", f"row {n}"
        assert "nobody waits on it" not in r["next_pattern"].replace("\\", ""), f"row {n}"
        assert not re.search(r"run.*make.*again", r["next_pattern"].replace("\\", "")), f"row {n}"


@pytest.mark.parametrize("slug", sorted(CASES))
def test_goldens_keep_every_wait_of_p1(slug):
    rows = load_golden(slug)["transcript"]
    kept = [(r["stage"], r["gate"], r["waiting_on"]) for r in rows
            if r["waiting_on"] in ("owner", "reviewer", "root", "compute")]
    assert kept == P1_WAITS
