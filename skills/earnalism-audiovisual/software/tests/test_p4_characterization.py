"""Characterization of what `eav make` P4 must not change: the waits of the four P3 goldens (row for row), each quote's
sha256 and credits (thakurda 1414, the Giant 1191) with the language rows and the exact `missing` lines, the redo
history over a scored fixture and its take cap, the ElevenLabs redo commands, the `eleven reserve` refusals, the narration
and G3 waits `make.derive` prints, the quality step's next-action texts, and the `film --shots` argv of the source
language. The expected values are in fixtures/p4/frozen.json, computed on the code before any P4 change by a one-off
helper that is not committed. These tests call the real functions and pin what they return; they are not red-green.
Tasks 2-13 keep them passing. Editing this file's literal or the frozen file is a reviewed change, never a fix."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pytest

from eav import cli, eleven, make, makequote, orchestrate, quality
from eav.record import Record

from tests._makeharness import FIXTURES, Harness, network_blocked
from tests.test_eleven import ROSTER, _plan, _sentences
from tests import _media
from tests.test_make_golden import CASES, GOLDENS_TOOLCHAIN, KINDS, load_golden, mask_measured_tree, pattern_of

HERE = Path(__file__).resolve().parent
FROZEN = HERE / "fixtures" / "p4" / "frozen.json"
SCORED = HERE / "fixtures" / "p4" / "scored"
# re-pinned 24 Dec 2026 (owner: no person in the review loop): only the creative waits, their texts and
# the take-cap refusal's wording changed; quotes, credits, redo history and reserve amounts are unchanged
FROZEN_SHA256 = "fcfca4da867ff5d65640bb2ec5efe5c43eb0deead0b7dae0ed4f833a8628ba0f"   # the sha256 of fixtures/p4/frozen.json as committed (test_frozen_file_is_unchanged)
SLUGS = sorted(CASES)
EXPORTS = ("the-selfish-giant", "thakurda")   # their quote sha256 does not depend on the temp dir (an adapter source's does)
QUOTED_AT = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)   # a quote carries its month; the frozen sha256s are December's
GIANT = "the-selfish-giant"
ROOT_TAG, TMP_TAG = "<ROOT>", "<TMP>"
JOB = "narration-elevenlabs-0000aaaa"
CAP_REASON = "take cap reached (3 takes): an independent review decides"


def frozen() -> dict:
    return json.loads(FROZEN.read_text(encoding="utf-8"))


def scored(name: str) -> dict:
    return json.loads((SCORED / f"{name}.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ the computations
def walk(tmp: Path, slug: str) -> dict:
    """The title walked live from the first run to the owner's G6 wait: the (stage, gate, waiting_on, next pattern) of
    every row, the argv of every `film --shots --scene` the stub runner recorded (root path made a tag), and, at the
    narration and G3 waits, make.derive's waiting block and make.next_text."""
    h = Harness(tmp, slug, CASES[slug], source_kind=KINDS[slug])
    seen = {}
    real_step = h.step

    def step():
        row = real_step()
        if row["stage"] in ("narration", "voice_listen") and row["stage"] not in seen:
            with mock.patch.object(eleven, "ROSTER", h.roster):   # as Harness.step runs make
                st = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root), orchestrate.utcnow)
            seen[row["stage"]] = {"waiting": {k: st["waiting"].get(k) for k in ("on", "gate", "stage")},
                                  "next": pattern_of(make.next_text(st), h.root, h.d)}
        return row

    h.step = step
    with network_blocked():
        rows = h.drive(until_gate="G6")
    film = [[a.replace(str(h.root), ROOT_TAG).replace(str(h.d), TMP_TAG) for a in c] for c in h.runner.calls
            if c[0] == "film" and "--shots" in c and "--scene" in c]
    return {"rows": rows, "waits": [[r["stage"], r["gate"], r["waiting_on"], pattern_of(r["next"], h.root, h.d)]
                                    for r in rows], "film_argv": film, "derive": seen}


def quote_block(tmp: Path, slug: str) -> dict:
    """makequote.quote over the title at its first G2 wait (the quote the owner first reads)."""
    h = Harness(tmp, slug, CASES[slug], source_kind=KINDS[slug])
    with network_blocked():
        h.drive(until_gate="G2")
    q = makequote.quote(h.root, h.langs, h.rates, eleven_ledger=h.eleven_ledger, now=QUOTED_AT)
    return {"sha256": q["sha256"], "credits": q["eleven"]["credits"], "langs": q["langs"], "missing": q["missing"],
            "complete": q["complete"]}


def history(name: str, rounds: dict, engine="elevenlabs") -> dict:
    """The scored fixture with the record's redo history applied under the engine's take cap."""
    return quality.apply_redo_history(scored(name), rounds, {}, **cli._redo_cap({"engine": engine}))


def redo_block() -> dict:
    res = history("redo", {"s01-001": 0, "s01-002": 1, "s01-003": 2, "s01-004": 3})
    return {"cap": cli._redo_cap({"engine": "elevenlabs"}), "parler_cap": cli._redo_cap({"engine": "parler"}),
            "lines": [[f["unit_key"], f["action"], f.get("reason"), f["redo_rounds"]] for f in res["flagged"]],
            "redo_keys": quality.redo_keys(res)}


def stub_rec_job(tmp: Path):
    """A record with no events and a v2 elevenlabs job stand-in (the real functions read its events and chunks)."""
    rec = Record.create(tmp / "rec", "garden-book", {"x": 1})
    return rec, {"job_id": JOB, "target": "film-01", "engine": "elevenlabs", "chunks": [{"job_id": JOB}]}


UNIT_TAKES = {"s01-001": ["t01"], "s01-002": ["t02", "t06"], "s01-003": ["t03"], "s01-004": ["t04"], "s01-005": ["t05"]}
UNIT_ROWS = {k: {"unit_key": k, "segments": [{"take_id": f"f01-{t}"} for t in ts]} for k, ts in UNIT_TAKES.items()}


def eleven_redo_block(tmp: Path) -> dict:
    rec, job = stub_rec_job(tmp)
    rows = UNIT_ROWS
    out = {}
    for label, rounds in (("fresh", {}), ("history", {"s01-001": 0, "s01-002": 1, "s01-003": 2, "s01-004": 3})):
        res = history("redo", rounds)
        with mock.patch.object(cli, "_job_units", lambda rec_, job_: (rows, None)):
            out[label] = [c.replace(str(rec.root), ROOT_TAG) for c in cli._eleven_redo_commands(rec, job, res)]
    return out


def quality_next_block(tmp: Path) -> dict:
    """cli._quality_next over each scored fixture, the history read from the record's events (unit_replaced rounds):
    the step with no film command (score or redo) and with one (the owner's accept)."""
    rec, job = stub_rec_job(tmp)
    for k in ("s01-003", "s01-004"):   # two imported redo rounds: three takes, the cap
        for _ in range(2):
            rec.event("narration", "unit_replaced", {"source_job_id": JOB, "unit_key": k, "job_id": f"{JOB}-u1"})
    out = {}
    for name in ("pass", "redo", "capped", "words"):
        res = quality.apply_redo_history(scored(name), *cli._redo_history(rec, job), **cli._redo_cap(job))
        st = {"fresh": True, "passed": quality.passed(res["score"]), "accepted": False, "score": res["score"],
              "result": res, "voicecheck": {"failed": []}}
        with mock.patch.object(cli, "_quality_state", lambda rec_, job_, actual=False: st), \
                mock.patch.object(cli, "_job_units", lambda rec_, job_: (UNIT_ROWS, None)):
            out[name] = {"plain": cli._quality_next(rec, job, "--root R"),
                         "film": cli._quality_next(rec, job, "--root R", "eav film film-01 --root R")}
    return json.loads(json.dumps(out).replace(str(rec.root), ROOT_TAG))


class Ledger:
    """A tmp ElevenLabs ledger driven through the real eleven.reserve, issue and settle."""

    def __init__(self, tmp: Path):
        self.d = tmp
        self.path = tmp / "ledger.json"
        self.text = _sentences(2)
        self.n = 0

    def plan(self, tag: str):
        d = self.d / f"p{self.n}"
        self.n += 1
        d.mkdir()
        plan = d / "takes-plan.json"
        plan.write_text(json.dumps(_plan([("f01s001-t01", self.text)], job=JOB), ensure_ascii=False), encoding="utf-8")
        (d / "f01s001-t01.txt").write_text(f"[{tag}] {self.text}\n", encoding="utf-8")
        return plan, d

    def reserve(self, tag, remaining=300000, **kw):
        plan, d = self.plan(tag)
        kw.setdefault("monthly_credits", 441650)
        return eleven.reserve(self.path, plan, d, remaining, **kw)

    def generate(self, tag, n, redo=None):
        """reserve, issue and settle one take, at usage 50000 credits."""
        script = f"[{tag}] {self.text}"
        self.reserve(tag, redo=redo)
        eleven.issue(self.path, "f01s001-t01", sha=eleven.script_sha256(script))
        eleven.settle(self.path, "f01s001-t01", f"gen-{n}", "flow-1", "sess-1", len(script), 50000,
                       sha=eleven.script_sha256(script))


def refusal(fn, *a, **kw) -> str:
    with pytest.raises(ValueError) as e:
        fn(*a, **kw)
    return str(e.value)


def reserve_block(tmp: Path) -> dict:
    with mock.patch.object(eleven, "ROSTER", _roster(tmp)):
        three = Ledger(tmp / "three")
        three.d.mkdir()
        for n, tag in enumerate(("sad", "happy", "warmly"), 1):
            three.generate(tag, n, redo=None if n == 1 else {"f01s001-t01": "owner:take"})
        round_four = refusal(three.reserve, "calm", redo={"f01s001-t01": "x"})
        stale = refusal(three.reserve, "calm", 400000, redo={"f01s001-t01": "x"})
        fresh = Ledger(tmp / "fresh")
        fresh.d.mkdir()
        floor = refusal(fresh.reserve, "sad", eleven.FLOOR + 10)
        again = Ledger(tmp / "again")
        again.d.mkdir()
        again.generate("sad", 1)
        no_redo = refusal(again.reserve, "happy")
        never = Ledger(tmp / "never")
        never.d.mkdir()
        never = refusal(never.reserve, "sad", redo={"f01s001-t01": "x"})
        return {"round_four": round_four, "stale_remaining": stale, "floor": floor, "generated_needs_redo": no_redo,
                "redo_never_generated": never,
                "rounds": [r["round"] for r in json.loads(three.path.read_text(encoding="utf-8"))["rows"]],
                "reasons": [r["reason"] for r in json.loads(three.path.read_text(encoding="utf-8"))["rows"]]}


def _roster(tmp: Path) -> Path:
    p = tmp / "voices-elevenlabs.json"
    p.write_text(json.dumps(ROSTER, ensure_ascii=False), encoding="utf-8")
    return p


# ------------------------------------------------------------------------------------------------ the pins
@pytest.fixture(scope="module")
def walked(tmp_path_factory):
    cache = {}

    def get(slug):
        if slug not in cache:
            cache[slug] = walk(tmp_path_factory.mktemp(slug), slug)
        return cache[slug]
    return get


def test_frozen_file_is_unchanged():
    assert hashlib.sha256(FROZEN.read_bytes()).hexdigest() == FROZEN_SHA256
    assert sorted(frozen()) == ["derive", "eleven_redo_commands", "film_argv", "quality_next", "quote", "redo",
                                "reserve", "waits"]


@pytest.mark.parametrize("slug", SLUGS)
def test_p3_waits_frozen(walked, slug):
    """The (stage, gate, waiting_on) and the next text (a pattern: paths and shas made tags) of every row. The texts
    carry figures measured on the synthetic media (the measured quote, the episode score): pinned exactly on the
    goldens' recorded toolchain, masked on another numpy/ffmpeg build (test_make_golden.mask_measured)."""
    got = walked(slug)["waits"]
    pin = (lambda x: x) if _media.on_recorded_toolchain(GOLDENS_TOOLCHAIN) else mask_measured_tree
    assert pin(got) == pin(frozen()["waits"][slug])
    assert [r[:3] for r in got] == [[t["stage"], t["gate"], t["waiting_on"]] for t in load_golden(slug)["transcript"]]
    assert pin([r[3] for r in got]) == pin([t["next_pattern"] for t in load_golden(slug)["transcript"]])   # the golden
    assert [r[3] for r in frozen()["waits"][slug]] == [t["next_pattern"] for t in load_golden(slug)["transcript"]]
    assert len(got) == len(frozen()["waits"][slug]) > 8   # never an empty pin


@pytest.mark.parametrize("slug", SLUGS)
def test_p3_waits_hold_on_another_build(walked, slug, monkeypatch):
    """Off the recorded toolchain the same pin compares the waits with their measured figures masked: this build's
    walk passes it too (the masks hide only those figures)."""
    from tests.test_make_golden import OTHER_BUILD
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: OTHER_BUILD)
    assert not _media.on_recorded_toolchain(GOLDENS_TOOLCHAIN)
    test_p3_waits_frozen(walked, slug)


@pytest.mark.parametrize("slug", SLUGS)
def test_quote_sha_and_credits_frozen(tmp_path, slug):
    got = quote_block(tmp_path, slug)
    want = frozen()["quote"][slug]
    if slug in EXPORTS:   # the quote's source sha256 of an adapter source names its temp folder: only the rest is pinned
        assert got["sha256"] == want["sha256"]
    else:
        assert re.fullmatch(r"[0-9a-f]{64}", got["sha256"]) and want["sha256"] is None
    assert {k: v for k, v in got.items() if k != "sha256"} == {k: v for k, v in want.items() if k != "sha256"}


def test_quote_credits_and_the_untranslated_language(tmp_path):
    thakurda, giant = quote_block(tmp_path / "t", "thakurda"), quote_block(tmp_path / "g", GIANT)
    assert (thakurda["credits"], giant["credits"]) == (1414, 1191)
    en = next(r for r in thakurda["langs"] if r["lang"] == "en")
    assert en == {"lang": "en", "role": "translation", "ai_translation": True, "label": "AI translation",
                  "credits": None, "status": "pending_p4"}
    assert "the en text (the AI translation, P4): its credits are not quoted" in thakurda["missing"]
    assert [r["lang"] for r in giant["langs"]] == ["en"] and giant["langs"][0]["credits"] == 1191
    assert not any("AI translation" in m for m in giant["missing"])


def test_redo_history_frozen():
    got = redo_block()
    assert got == frozen()["redo"]
    lines = {k: (a, r, n) for k, a, r, n in got["lines"]}
    assert got["cap"] == {"max_rounds": eleven.REDO_ROUNDS, "reason": CAP_REASON} and eleven.REDO_ROUNDS == 2
    assert lines["s01-001"][0] == lines["s01-002"][0] == "redo"
    assert lines["s01-003"] == ("listen", CAP_REASON, 2) and lines["s01-004"] == ("listen", CAP_REASON, 3)
    assert lines["s01-005"] == ("listen", None, 0)   # a level flag is no redo category
    assert got["redo_keys"] == ["s01-001", "s01-002"]


def test_eleven_redo_commands_frozen(tmp_path):
    got = eleven_redo_block(tmp_path)
    assert got == frozen()["eleven_redo_commands"]
    assert len(got["fresh"]) == len(got["history"]) == 1
    assert "f01-t01=owner:score-dropout+pacing" in got["fresh"][0] and "f01-t06=owner:score-dropout" in got["fresh"][0]
    assert "f01-t03" not in got["history"][0] and "f01-t04" not in got["history"][0]   # at the cap: the owner listens
    assert "owner:score-" in got["history"][0] and "reason" not in got["history"][0]


def test_quality_next_frozen(tmp_path):
    got = quality_next_block(tmp_path)
    assert got == frozen()["quality_next"]
    assert got["pass"] == {"plain": None, "film": None}
    assert got["redo"]["plain"].startswith("Quality 62.5/100 is below 80: voice the flagged lines again")
    assert "--accept-score 70.0" in got["capped"]["film"] and "--accept-score 74.0" in got["words"]["film"]


def test_reserve_refusals_frozen(tmp_path):
    got = reserve_block(tmp_path)
    assert got == frozen()["reserve"]
    assert "at most 3 takes" in got["round_four"] and "round 4" in got["round_four"]
    assert f"the {eleven.FLOOR} floor" in got["floor"] and "nothing was reserved" in got["floor"]
    assert "stale input" in got["stale_remaining"] and got["rounds"] == [1, 2, 3]


def test_narration_and_g3_text_frozen(walked):
    got = walked(GIANT)["derive"]
    assert got == frozen()["derive"]
    assert got["narration"]["waiting"] == {"on": "root", "gate": None, "stage": "narration"}
    assert got["voice_listen"]["waiting"] == {"on": "reviewer", "gate": "G3", "stage": "voice_listen"}


def test_source_film_argv_frozen(walked):
    got = walked(GIANT)["film_argv"]
    assert got == frozen()["film_argv"]
    scene1 = [a for a in got if a[a.index("--scene") + 1] == "f01s001"]
    assert scene1 and all("--label" not in a and "--label-from-record" not in a for a in got)   # no label flag today
    assert all(a[0] == "film" and "--shots" in a for a in got)
