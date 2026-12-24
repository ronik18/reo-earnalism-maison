"""The P6 pilot (a dry, offline, end-to-end rehearsal of one synthetic title in en and bn): the harness hooks it needs.

Task 2: the hooks (frames=, real_caps=, the setup list, act(), the spoken-closing act). Task 3: leg B, the walk of the
export with translations[bn] from the first make run to the owner's G6 (pilot_walk, the module fixture `piloted`). The
audit, the classification, leg A and the report are later tasks. No spend, no network (tests/conftest.py blocks the network for every test_make* module)."""
import json
import re
from collections import Counter
from pathlib import Path

import pytest

from eav import budget, cli, compose, eleven, langtext, make, makequote, makestate, narrorder
from eav.record import Record

from tests import _media
from tests._makeharness import FIXTURES, OWNER, REPO, REPO_AV, Harness, network_blocked
from tests._pilotlegs import leg_a_walk, pilot_harness, words_walk
from tests._media import skip_unless_recorded_toolchain, toolchain_fingerprint
from tests._pilotreport import (AUTOMATION, CANNOT_PROVE, CLASSES, DESIGNED_TOUCHES, FINDINGS, GAPS, HITM_CATEGORIES,
                                STANDINS, VERDICTS, category, classify, diff, hidden_acts, human_touches, render,
                                role_of, setup_rows, snapshot, via_of)
from tests.test_make_golden import (MEASURED, OTHER_BUILD, assert_matches_golden, mask_measured, pattern_of,
                                    tree_hashes, update_requested)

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
    h = Harness(tmp_path, PILOT, ["en", "bn"], p4=True, real_caps=True, frames=FRAMES_PILOT, p6=True)
    placed = {p.relative_to(h.d).as_posix() for p in h.d.rglob("*") if p.is_file()}
    assert placed == {s["path"] for s in h.setup}
    assert {s["role"] for s in h.setup} <= {"operator", "root", "harness"}


def test_real_caps_are_read_not_typed(tmp_path):
    before = (REPO_AV / "rates.json").read_bytes()
    h = Harness(tmp_path, PILOT, ["en", "bn"], real_caps=True, frames=FRAMES_PILOT, p6=True)
    prod, tmp = json.loads(before), json.loads(h.rates.read_text())
    for k in ("modal_month_cap_usd", "modal_title_cap_usd", "eleven_redo_share"):
        assert tmp[k] == prod[k]
    assert (REPO_AV / "rates.json").read_bytes() == before


def test_frames_without_closing_waits_on_the_operator(tmp_path):
    h = Harness(tmp_path, PILOT, ["en", "bn"], p4=True, real_caps=True, frames=FRAMES_PILOT, p6=True)
    assert "closing" not in json.loads((h.root / "orchestrate.json").read_text())
    rows = h.drive(until_gate="G3", stop=lambda r: "spoken closing words" in r["next"])
    assert rows[-1]["waiting_on"] == "operator" and rows[-1]["gate"] is None
    assert rows[-1]["stage"] == "quote" and not [r for r in rows if r["gate"] == "G2"]   # P6: before the first G2
    assert h.actors.operator_acts(rows[-1]["next"]) and h.log[-1]["what"] == "closing"


# ------------------------------------------------------------------------------------------------ Task 3: leg B
LEG_B = "mx"   # leg B: the Maison export carrying translations[bn] (leg A, the text front door, is "text"; Task 6)
G6_END = ("publish", "G6", "owner", None)   # the staged bundle awaiting the owner: nothing past it runs
# the owner's waits as design section 4.7 orders them for an en source with a derived bn: the three P3 confirms, G2 on
# the provisional quote, G3, G2 again on the measured quote, the stills pick, G5; then bn's own G3 and G5 (no standing
# approval); then G6. Hard-coded here, never read from a golden.
# F2 (P6 Task 3, FIXED by root's ruling, make asks the closing first): the operator's spoken-closing wait used to come
# after the first G2, and the closing's characters raised the quote so G2 reopened before order 1. A P6-aware title
# (Harness(p6=True), make/p6_aware) now waits on the operator for the closing after the three confirms and before the
# first G2, at stage "quote", so the first quote prices it and G2 is decided once before order 1
# (test_leg_b_g2_does_not_reopen_for_the_closing).
# F6b (root's F6 ruling, second half, NAMED FINDING for root): at the shot-plan approval point make re-prices the film's
# paid jobs on the approved shot plans at the router's worst case. The pilot's approved plans (52 shots, one HD Wan
# shot per scene at the decided 2 takes) come to US$8.06 incl. reserve against the US$4.40 decided at the measured G2
# (the R1-minimum plan, no Wan clip), so G2 reopens once more by the drift rule (the third "G2" below) before any paid
# job is built. It cannot be avoided honestly: no bound knowable at G2 from the timing and the planning rules stays
# under the US$6 title cap (task-f6b-report.md), and the decided figure is never padded.
# Pinned by test_g2_reopens_once_at_the_shot_plan_approval.
# the waits a person or a reviewer meets, in design order (G4's plan review apart). Since 24 December 2026 no person is
# asked about creative work: the confirms, G3, the pick and G5 are a reviewer's; only the spend (G2) and the release (G6)
# stay the owner's.
DESIGNED_ORDER = ["confirm", "confirm", "confirm", "G2", "G3", "G2", "G2", "pick", "G5", "G3 bn", "G5 bn", "G6"]
OWNER_ORDER = ["G2", "G2", "G2", "G6"]
REPRICE_REOPEN = "the approved shot plans' worst case"
CLOSING_WAIT = "The operator writes the spoken closing words"
OWNER_EVENTS = (make.QUOTE_EVENT, make.INPUT_EVENT, ("episodes", "owner_approved"), ("film_estimate", "owner_decided"))


def proj(row) -> tuple:
    """What a wait is: where make stopped, on whom, for which language, and the exact Next text it printed."""
    return row["stage"], row["gate"], row["waiting_on"], row.get("lang"), row["next"]


def pilot_owner_waits(rows, who=("owner",)) -> list:
    """The owner's waits in walk order (or `who`'s), named by gate or, for a wait with no gate, by what is confirmed,
    picked or decided; a derived language's wait carries its code ("G3 bn")."""
    out = []
    for r in rows:
        if r["waiting_on"] not in who:
            continue
        name = r["gate"] or ("confirm" if "make-confirm --root" in r["next"] else
                             "pick" if "eav.cli pick" in r["next"] else
                             "promo" if "--slot promo" in r["next"] else
                             "estimate" if "film-estimate --root" in r["next"] else "?")
        out.append(f"{name} {r['lang']}" if r.get("lang") else name)
    return out


def designed_waits(rows) -> list:
    """The designed gates' waits, the owner's and the reviewer's, in walk order (the reviewer's G4 plan review apart)."""
    return pilot_owner_waits([r for r in rows if r.get("gate") not in ("G4",)], ("owner", "reviewer"))


def quote_basis(detail) -> str:
    """The basis of a recorded quote decision, read as make reads a quote (make._quote_block over its films)."""
    return make._quote_block(detail)["basis"]


def watched_real() -> list:
    """The real files and trees a no-spend walk must leave byte-identical."""
    return [Path(eleven.ROSTER), REPO_AV / "allowance-ledger.json", REPO_AV / "elevenlabs-ledger.json",
            REPO_AV / "rates.json", REPO_AV / "title-caps.json", REPO_AV / "modal-requests", REPO / "contracts",
            Path(compose.KIT)]


def owner_marks(h) -> tuple:
    """Everything only the owner or a reviewer writes, across the title root and each derived language's root: the
    events naming who (detail.by) and their files (_pilotreport.role_of) with their sha256."""
    events = []
    for lang in h.langs:
        rp = h.root_of(lang) / "record.json"
        if rp.is_file():
            events += [(lang, e["stage"], e["result"], e["at"]) for e in Record.load(h.root_of(lang)).data["events"]
                       if isinstance(e.get("detail"), dict) and e["detail"].get("by")]
    files = {p: s for p, s in snapshot(h.d).items() if role_of(p) in ("owner", "reviewer")}
    return events, files


def _set_source_fault(h):
    """Script the score's fault on the shortest narrator take of the source's open first order (round 1 only), after
    checking the plan's precondition: the redo of that take fits the owner's redo reserve, ceil(first pass *
    eleven_redo_share) with production's share. Returns (take_id, None), or (None, why) when the precondition fails:
    the fixture text is then to be shortened (Task 1), never the share, and the walk stops there."""
    rec = Record.load(h.root)
    op = narrorder.open_order(h.root, eleven._load(make._eleven_ledger(rec))["rows"], rec)
    assert op is not None and op["n"] == 1 and op["kind"] == "first", op
    takes = [t for t in op["takes"] if not t["take_id"].startswith("frame-")]
    shortest = min(takes, key=lambda t: (t["chars_untagged"], t["take_id"]))
    first_pass = sum(t["chars_untagged"] for t in op["takes"])
    reserve = makequote.redo_reserve(first_pass, json.loads(h.rates.read_text(encoding="utf-8")))
    if reserve is None or shortest["chars_untagged"] > reserve:
        return None, (f"{PRECONDITION}: the shortest narrator take {shortest['take_id']} ({shortest['chars_untagged']} "
                      f"characters) does not fit the en redo reserve {reserve} (ceil({first_pass} first-pass credits x "
                      f"production's eleven_redo_share)); shorten the fixture text, never the share")
    h.providers.faults = {shortest["take_id"]: "truncate"}
    return shortest["take_id"], None


PRECONDITION = "fixture precondition"


def _events(h) -> dict:
    """lang -> the events of that language's record.json (the title root and each derived child root), as written."""
    out = {}
    for lang in h.langs:
        p = h.root_of(lang) / "record.json"
        if p.is_file():
            out[lang] = json.loads(p.read_text(encoding="utf-8")).get("events", [])
    return out


def _new_events(a, b) -> list:
    """The events recorded from `a` to `b` (_events), as {lang, stage, result, by}; `by` is detail.by or None."""
    out = []
    for lang, evs in b.items():
        old = a.get(lang, [])
        new = evs[len(old):] if evs[:len(old)] == old else [e for e in evs if e not in old]
        for e in new:
            d = e.get("detail") if isinstance(e.get("detail"), dict) else {}
            out.append({"lang": lang, "stage": e["stage"], "result": e["result"], "by": d.get("by")})
    return out


class _Audit:
    """The per-act file audit of one walk. `cut()` closes a window (make's step, or the re-check): the files changed
    (_pilotreport.diff of snapshots of h.d) and the record events added since the last cut. Inside an act window
    (begin/end), every h.log entry opens a new act and closes the one before; StubProviders.compute logs a job after
    fulfilling it, so a compute entry closes its own writes. What changed while no act was open is `unlogged`."""

    AFTER_WRITE = ("compute",)

    def __init__(self, h):
        self.h, self.snap, self.ev = h, snapshot(h.d), _events(h)
        self.acts, self.text = None, ""

    def cut(self):
        snap, ev = snapshot(self.h.d), _events(self.h)
        out = diff(self.snap, snap), _new_events(self.ev, ev)
        self.snap, self.ev = snap, ev
        return out

    def begin(self, text=""):
        self.text = text   # the wait text the act answers (an operator's logged `what` is its first 60 characters)
        wrote, events = self.cut()   # nothing is expected between make's cut and here: anything is unlogged
        self.start, self.start_ev = self.snap, self.ev
        self.acts, self.open, self.unlogged, self.unlogged_events = [], None, list(wrote), list(events)

    def _close(self, wrote, events):
        if self.open is not None:
            self.open["wrote"], self.open["events"] = wrote, events
        else:
            self.unlogged += wrote
            self.unlogged_events += events

    def entry(self, actor, what):
        if self.acts is None:   # an entry outside an act window (none is expected: make never logs)
            return
        wrote, events = self.cut()
        act = {"actor": actor, "what": what, "via": via_of(what, self.text), "wrote": [], "events": []}
        self.acts.append(act)
        if actor in self.AFTER_WRITE:
            self.open = act
            self._close(wrote, events)
            self.open = None
        else:
            self._close(wrote, events)
            self.open = act

    def end(self) -> dict:
        self._close(*self.cut())
        out = {"acts": self.acts, "act_window_wrote": diff(self.start, self.snap),
               "act_events": _new_events(self.start_ev, self.ev), "unlogged": sorted(set(self.unlogged)),
               "unlogged_events": self.unlogged_events}
        self.acts = None
        return out


class _AuditLog(list):
    """h.log, with each append (an actor's or provider's note) opening an act in the audit."""

    def __init__(self, audit):
        super().__init__()
        self.audit = audit

    def append(self, entry):
        self.audit.entry(entry["actor"], entry["what"])
        super().append(entry)


def _audited(h) -> _Audit:
    """Attach the audit to a fresh harness: h.log becomes an _AuditLog, and the harness's as_imported stand-in (run at
    the source's G5 before the owner acts) is its own act, actor "harness" (it is not an actor's note: h.log keeps
    only what the actors and providers log)."""
    audit = _Audit(h)
    h.log = _AuditLog(audit)
    imported = h.as_imported

    def as_imported():
        audit.entry("harness", "as_imported")
        return imported()
    h.as_imported = as_imported
    return audit


def pilot_walk(tmp_path, max_runs=160) -> dict:
    """Leg B: Harness.step, then the actor the row names (Harness.act), from the first make run to the owner's G6 wait.
    At every owner wait before G6, make is run once more first with nobody acting: that run must print the identical
    wait and leave every owner event and owner file as it was (counted in `rechecked`; the re-check rows are not in
    `rows`). The source's scripted fault (the shortest narrator take of order 1, round 1) is set on the row that asks
    root to voice order 1 and cleared at the source's G3, so the bn lane runs clean.

    The walk stops at the first blocking row: the fault's precondition failing, or a wait no script covers (no actor
    is invented for it). `blocked` is then {"run", "row", "why"} (the row is the last of `rows`, not acted on), else
    None.

    Every row also carries its audit (Task 4, _Audit): make_wrote/make_events (its make run), recheck_wrote/
    recheck_events (the re-check at an owner wait), acts [{actor, what, via, wrote, events}], act_window_wrote/
    act_events (the whole act window) and unlogged/unlogged_events (changed while no act was open).

    Returns {"h", "rows", "acts", "rechecked", "fault_take", "blocked"}: each row {leg, run, stage, gate, waiting_on,
    lang, next, + the audit}; acts[run] the h.log entries the act on that row logged (an owner act follows its re-check run, so its
    after_run is the re-check's run number; it is still keyed by the row it answers)."""
    h = Harness(tmp_path, PILOT, ["en", "bn"], p4=True, real_caps=True, frames=FRAMES_PILOT, p6=True)
    audit = _audited(h)
    rows, acts, rechecked, fault_take, cleared, blocked = [], {}, 0, None, False, None
    none = {"acts": [], "act_window_wrote": [], "act_events": [], "unlogged": [], "unlogged_events": []}
    for _ in range(max_runs):
        row = {"leg": LEG_B, "lang": None, **h.step()}
        row["make_wrote"], row["make_events"] = audit.cut()
        row.update(recheck_wrote=[], recheck_events=[], **none)
        rows.append(row)
        if proj(row)[:4] == G6_END:
            break
        if row["waiting_on"] in ("owner", "reviewer"):
            before = owner_marks(h)
            again = h.step()
            row["recheck_wrote"], row["recheck_events"] = audit.cut()
            assert proj(again) == proj(row), f"run {row['run']}: the owner's wait moved with nobody acting: {again}"
            assert owner_marks(h) == before, f"run {again['run']}: make wrote an owner's or reviewer's event or file"
            rechecked += 1
        if fault_take is None and row["stage"] == "narration" and row["waiting_on"] == "root" \
                and row["lang"] is None and "voices order" in row["next"]:
            fault_take, why = _set_source_fault(h)
            if why:
                blocked = {"run": row["run"], "row": row, "why": why}
                break
        if not cleared and row["lang"] is None and row["gate"] == "G3" and row["waiting_on"] == "reviewer":
            h.providers.faults, cleared = {}, True
        n = len(h.log)
        audit.begin(row["next"])
        ok = h.act(row)
        row.update(audit.end())
        acts[row["run"]] = list(h.log[n:])
        if not ok:
            blocked = {"run": row["run"], "row": row, "why": "no script covers this wait"}
            break
    else:
        pytest.fail(f"leg B did not reach the owner's G6 in {max_runs} runs; last {rows[-1]}")
    return {"h": h, "rows": rows, "acts": acts, "rechecked": rechecked, "fault_take": fault_take, "blocked": blocked}


@pytest.fixture(scope="module")
def leg_b(tmp_path_factory):
    """Leg B walked once for the module, under network_blocked(), with the watched real files hashed around it.
    `all_rows` holds every leg's rows (leg B's tagged LEG_B here; later tasks add leg A and the words variant)."""
    before = {str(w): tree_hashes(w) for w in watched_real()}
    with network_blocked():
        out = pilot_walk(tmp_path_factory.mktemp("pilot-legb"))
    out["before"], out["after"] = before, {str(w): tree_hashes(w) for w in watched_real()}
    out["all_rows"] = [*setup_rows(out["h"].setup, LEG_B), *out["rows"]]
    return out


@pytest.fixture(scope="module")
def other_legs(tmp_path_factory):
    """Leg A (the text front door, "text", with its harness's setup rows) and the words variant ("asr"), walked once for
    the module (a few seconds; tests/_pilotlegs.py). The asr variant is leg B's title with an asr rate: no setup rows."""
    with network_blocked():
        ha, text = leg_a_walk(tmp_path_factory.mktemp("pilot-lega"))
        hw, asr = words_walk(tmp_path_factory.mktemp("pilot-asr"))
    placed = pilot_harness(tmp_path_factory.mktemp("pilot-lega-setup"), "text").setup
    return {"rows": [*setup_rows(placed, "text"), *text, *asr], "harnesses": {"text": ha, "asr": hw}}


@pytest.fixture(scope="module")
def piloted(leg_b, other_legs):
    """The walk the leg B tests read: a walk that reached the owner's G6. A blocking row fails every leg B test with
    its run, row and reason (no xfail: the walk is unblocked since P6 Task 3c)."""
    b = leg_b["blocked"]
    assert b is None, f"leg B blocked at run {b['run']} ({proj(b['row'])[:4]}): {b['why']}\n{b['row']['next']}"
    return {**leg_b, "all_rows": [*leg_b["all_rows"], *other_legs["rows"]],
            "harnesses": {LEG_B: leg_b["h"], **other_legs["harnesses"]}}


# Findings the walk met and the fixture fixed, so leg B reaches G6 (each pinned by a test so it cannot come back):
# F1 (Task 3b): the shortest en narrator take over the redo reserve at production's 0.15 share
#   (test_pilot_fixture.test_pilot_redo_reserve_covers_the_shortest_narrator_take);
# F3 (Task 3b): scene 2's Wan beat needing a two-clip chain, so film_clips split into two Colab sessions and the second
#   went to an owner Colab batch over the US$6 title cap (test_no_job_goes_to_an_owner_colab_batch);
# F2 (root's ruling, make asks the closing before the first quote): test_leg_b_g2_does_not_reopen_for_the_closing;
# F5 (Task 3c): bn sentences with fewer beats than their en sentence, so langedit.derive_input collapsed shots and the
#   bn lane was held on root; then, with more bn than en beats, derived shots holding over 6 s (R1) and the peak below
#   70 % (R3) at the bn reviewer's G4. The bn text now has each en sentence's beat count
#   (test_pilot_fixture.test_pilot_bn_sentences_have_at_least_the_en_beats).
def test_no_job_goes_to_an_owner_colab_batch(piloted):
    assert piloted["fault_take"] and [d["kind"] for d, _ in narrorder.read_all(piloted["h"].root)] == ["first", "redo"]
    assert not [r for r in piloted["rows"] if "Colab batch" in r["next"]]


def test_leg_b_g2_does_not_reopen_for_the_closing(leg_b):
    """F2 fixed (root's ruling): on the P6-aware pilot the operator's closing wait sits after the three confirms and
    before the first G2, at stage "quote"; the owner decides G2 exactly once before the source's order 1 and no
    quote drift reopens it."""
    rows = leg_b["rows"]
    o1 = next(i for i, r in enumerate(rows)
              if r["lang"] is None and r["stage"] == "narration" and "voices order" in r["next"])
    head = rows[:o1]
    closing = [i for i, r in enumerate(head) if CLOSING_WAIT in r["next"]]
    g2 = [i for i, r in enumerate(head) if r["gate"] == "G2" and r["waiting_on"] == "owner"]
    confirms = [i for i, r in enumerate(head) if r["waiting_on"] == "reviewer" and "make-confirm --root" in r["next"]]
    assert len(closing) == 1 and len(g2) == 1 and len(confirms) == 3, [proj(r)[:4] for r in head]
    assert max(confirms) < closing[0] < g2[0]
    assert proj(head[closing[0]])[:4] == ("quote", None, "operator", None)
    assert designed_waits(head) == DESIGNED_ORDER[:4]
    assert not [r for r in head if "The quote changed since the owner decided it" in r["next"]]


# the leg B tests
def test_pilot_reaches_the_staged_bundle_at_g6(piloted):
    h, rows = piloted["h"], piloted["rows"]
    assert (rows[-1]["stage"], rows[-1]["gate"], rows[-1]["waiting_on"], rows[-1]["lang"]) == ("publish", "G6", "owner", None)
    for lang in ("en", "bn"):
        assert (h.root_of(lang) / "maison" / cli.EVIDENCE_DRAFT).is_file()
    assert makestate.load(h.root)["gates"]["G6"]["status"] == "waiting"


def test_owner_waits_in_design_order(piloted):
    assert designed_waits(piloted["rows"]) == DESIGNED_ORDER
    assert pilot_owner_waits(piloted["rows"]) == OWNER_ORDER   # money (G2) and the release (G6) only


def test_g2_reopens_once_at_the_shot_plan_approval(piloted):
    """F6b: the third G2 is the drift reopen of the re-price, right after the reviewer's approval of the last shot plan
    and before the first paid job; its one Next line names the re-priced worst case beside the decided figure, and the
    owner's re-decision binds it (nothing reopens after)."""
    rows = piloted["rows"]
    g2 = [i for i, r in enumerate(rows) if r["gate"] == "G2" and r["waiting_on"] == "owner" and r["lang"] is None]
    assert len(g2) == 3
    r = rows[g2[2]]
    assert r["stage"] == "quote" and REPRICE_REOPEN in r["next"]
    assert "The quote changed since the owner decided it" in r["next"]
    assert not [x for x in rows if REPRICE_REOPEN in x["next"] and x is not r]
    before = rows[:g2[2]]
    assert any(a["actor"] == "reviewer" for x in before for a in x["acts"])   # the reviewer approved the shot plans
    assert not [a for x in before for a in x["acts"] if a["actor"] == "compute"]   # no paid job ran before it
    d = [e["detail"] for e in Record.load(piloted["h"].root).data["events"]
         if (e["stage"], e["result"]) == make.QUOTE_EVENT]
    sp = d[-1]["films"][0]["shotplan"]
    assert sp["fits"] and sp["worst_usd"] > d[-2]["films"][0]["worst_usd"]
    assert f"US${sp['worst_usd']:g}" in r["next"] and f"US${d[-2]['films'][0]['worst_usd']:g}" in r["next"]


def test_owner_wait_does_not_move_without_the_owner(piloted):
    assert piloted["rechecked"] == len([r for r in piloted["rows"] if r["waiting_on"] in ("owner", "reviewer")]) - 1


def test_gates_passed_only_by_owner_events(piloted):
    ev = Record.load(piloted["h"].root).data["events"]
    money = [e for e in ev if (e["stage"], e["result"]) in (make.QUOTE_EVENT, ("film_estimate", "owner_decided"))]
    assert money and {e["detail"]["by"] for e in money} == {OWNER}
    # the creative gates were passed by the independent reviewer, recorded as itself: never as the owner, never quoted
    creative = [e for e in ev if (e["stage"], e["result"]) in (make.INPUT_EVENT, ("episodes", "review_approved"))]
    assert creative and all(e["detail"]["by"] == "stub-reviewer-agent" and e["detail"]["independent_review"]
                            and "quote" not in e["detail"] for e in creative)
    assert not [e for e in ev if (e["stage"], e["result"]) == ("episodes", "owner_approved")]


def test_quote_provisional_then_measured_within_real_caps(piloted):
    h = piloted["h"]
    assert make._quote_block(h.first_quote)["basis"] == "provisional"
    decided = [e["detail"] for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.QUOTE_EVENT]
    assert len(decided) == 3   # F6b: the third is the re-decision on the shot plans' re-price
    assert [quote_basis(d) for d in decided] == ["provisional", "measured", "measured"]
    rates = json.loads(h.rates.read_text())
    q = json.loads((h.root / "make" / "quote.json").read_text())
    cap = budget.modal_title_cap(rates, h.slug, budget.known_title_slugs(h.av))
    assert q["modal"]["usd"] <= cap <= rates["modal_month_cap_usd"]


def test_narration_loop_redo_within_the_reserve(piloted):
    h = piloted["h"]
    orders = [d for d, _ in narrorder.read_all(h.root)]
    assert [o["kind"] for o in orders] == ["first", "redo"]
    assert orders[1]["takes"][0]["reason"].startswith("auto:score-")
    assert [t["take_id"] for t in orders[1]["takes"]] == [piloted["fault_take"]]
    led = eleven._load(make._eleven_ledger(Record.load(h.root)))["rows"]
    shas = {o["n"]: s for o, s in narrorder.read_all(h.root)}
    for o in orders:
        assert sum(r["chars"] for r in led if r["order_sha256"] == shas[o["n"]]) <= o["max_credits"]
    bn = [d for d, _ in narrorder.read_all(h.root_of("bn"))]
    assert [o["kind"] for o in bn] == ["first"] and all(o["label"] == makestate.AI_LABEL for o in bn)


def test_bn_lane_shares_the_pictures_and_keeps_the_label(piloted):
    h = piloted["h"]
    crec = Record.load(h.root_of("bn"))
    assert not [j for j in cli._jobs(crec) if j["kind"] in ("stills", "film_clips", "music") and not j["adopted"]]
    assert crec.data["source"]["label"] == makestate.AI_LABEL and cli._film_label(crec) == makestate.AI_LABEL
    assert all(r["next"].startswith("bn (AI translation): ") for r in piloted["rows"] if r["lang"] == "bn")


def test_pilot_spends_nothing_and_touches_no_real_file(piloted):
    assert piloted["after"] == piloted["before"]   # tree_hashes of the watched real files, taken around the walk
    before = piloted["before"]   # the real rates and contracts exist (the comparison bites; a sparse checkout may lack
    assert before[str(REPO_AV / "rates.json")] and before[str(REPO / "contracts")]   # modal-requests/ or the kit)


def test_all_rows_carry_leg_b(piloted):
    assert [r for r in piloted["all_rows"] if r["leg"] == LEG_B and not r.get("setup")] == piloted["rows"]
    assert {r["leg"] for r in piloted["rows"]} == {LEG_B}
    # every row was acted on but the last: the owner's G6 wait, where the walk stops (nothing past it runs)
    assert set(piloted["acts"]) == {r["run"] for r in piloted["rows"][:-1]}


# ------------------------------------------------------------------------------------------------ Task 4: the audit
# Who acts on every row: pilot_walk snapshots the fake checkout (h.d) around make's window (step) and around every act
# (each h.log entry opens one; the harness's as_imported stand-in is its own act), and diffs every root's record.json
# events across the same windows. Each row carries make_wrote/make_events (its make run), recheck_wrote/recheck_events
# (the re-check run at an owner wait), acts [{actor, what, via, wrote, events}], act_window_wrote/act_events (the
# whole act window) and unlogged (files changed in the act window that no act was open for).
PERSON_ROLES = ("owner", "reviewer", "root", "operator")


def _all_acts(rows):
    return [(r, a) for r in rows for a in r["acts"]]


def test_no_unlogged_writes(piloted):
    for r in piloted["rows"]:
        if r["act_window_wrote"]:
            assert r["acts"], f"run {r['run']}: files changed with no logged act: {r['act_window_wrote']}"
        assert not r["unlogged"], f"run {r['run']}: files changed while no act was open: {r['unlogged']}"
        assert sorted({p for a in r["acts"] for p in a["wrote"]}) == r["act_window_wrote"], r["run"]
        assert not r["unlogged_events"], (r["run"], r["unlogged_events"])


# the files of a person's role make writes in its own window, reconciled with the real walk (P6 Task 4; run numbers +2
# since F6b, the re-price G2 wait and its re-check): the derived
# lane derives bn's paper edits and world bible from the source's (langedit.derive_input) and copies the source's
# cue and fx specs, so no operator act writes them in bn. Pinned: a new one needs a reviewed test edit.
MAKE_WRITES_FOR_A_PERSON = [
    (40, "production/audiovisual/<SLUG>/langs/bn/film/film-01/shots/f01s001.input.json", "operator"),
    (40, "production/audiovisual/<SLUG>/langs/bn/specs/world-bible.json", "operator"),
    (42, "production/audiovisual/<SLUG>/langs/bn/film/film-01/shots/f01s002.input.json", "operator"),
    (45, "production/audiovisual/<SLUG>/langs/bn/specs/f01s001.cue.json", "operator"),
    (45, "production/audiovisual/<SLUG>/langs/bn/specs/f01s002.cue.json", "operator"),
    (45, "production/audiovisual/<SLUG>/langs/bn/specs/f01s002.fx.json", "operator"),
]


def test_make_writes_only_in_its_own_window(piloted):
    """make runs only inside step, so every file changed outside its runs is an act's (test_no_unlogged_writes); in
    its runs make records no event carrying a `by`, writes no owner, reviewer or root file and no compute media, and
    writes an operator's file only where the derived lane derives it (pinned above). The re-check at an owner wait
    writes make's own files only (its run_started/run_finished events and state)."""
    slug = piloted["h"].slug
    got = []
    for r in piloted["rows"]:
        got += [(r["run"], p.replace(slug, "<SLUG>"), role_of(p)) for p in r["make_wrote"] if role_of(p) != "make"]
        assert not [p for p in r["recheck_wrote"] if role_of(p) != "make"], (r["run"], r["recheck_wrote"])
        for key in ("make_events", "recheck_events"):
            assert not [e for e in r[key] if e.get("by")], (r["run"], key)
        assert {(e["stage"], e["result"]) for e in r["recheck_events"]} <= {("make", "run_started"),
                                                                           ("make", "run_finished")}, r["run"]
    assert got == MAKE_WRITES_FOR_A_PERSON


def test_owner_files_written_only_in_owner_acts(piloted):
    for r in piloted["rows"]:
        for a in r["acts"]:
            owner_paths = [p for p in a["wrote"] if role_of(p) == "owner"]
            assert not owner_paths or a["actor"] == "owner", (r["run"], a, owner_paths)
            if a["actor"] == "owner":
                assert r["waiting_on"] == "owner"
        assert not [p for p in r["make_wrote"] if role_of(p) == "owner"]
        assert not [e for e in r["make_events"] if e.get("by")]


def test_owner_events_only_in_owner_acts(piloted):
    """Every event carrying the owner's `by` was recorded inside an owner act, on a row waiting on the owner."""
    seen = 0
    for r in piloted["rows"]:
        for a in r["acts"]:
            mine = [e for e in a["events"] if e.get("by") == OWNER]
            assert not mine or (a["actor"] == "owner" and r["waiting_on"] == "owner"), (r["run"], a["what"], mine)
            seen += len(mine)
    assert seen == len([e for e in Record.load(piloted["h"].root).data["events"]
                        if isinstance(e.get("detail"), dict) and e["detail"].get("by") == OWNER]) + len(
        [e for e in Record.load(piloted["h"].root_of("bn")).data["events"]
         if isinstance(e.get("detail"), dict) and e["detail"].get("by") == OWNER])


# the owner-authored files of the walk: none. The creative approvals that used to be the owner's files are review
# records and reviewer's picks; the export carries G1, so no rights file is written
OWNER_FILES = set()


def test_owner_authored_files_are_only_the_designed_ones(piloted):
    h = piloted["h"]
    wrote = {p for _, a in _all_acts(piloted["rows"]) for p in a["wrote"] if role_of(p) == "owner"}
    norm = {re.sub(r"^choices-.+\.json$", "choices-<JOB>.json", p.replace(h.slug, "<SLUG>")) for p in wrote}
    assert norm == OWNER_FILES and len(wrote) == len(OWNER_FILES)
    reviewed = {p for _, a in _all_acts(piloted["rows"]) for p in a["wrote"] if role_of(p) == "reviewer"}
    assert any("/review/independent/narration_takes-" in p for p in reviewed)
    assert any("/review/independent/film_master-" in p for p in reviewed)


def test_every_written_file_has_a_role(piloted):
    """Every file an act wrote has an authoring role in ROLE_OF (`make` stands for the tools' own files)."""
    roles = {role_of(p) for _, a in _all_acts(piloted["rows"]) for p in a["wrote"]}
    assert roles <= {"owner", "reviewer", "root", "operator", "compute", "make"}


def test_every_act_has_a_via(piloted):
    unclassified = [(r["run"], a["actor"], a["what"]) for r, a in _all_acts(piloted["rows"]) if not a["via"]]
    assert not unclassified
    assert all(a["via"] == via_of(a["what"], r["next"]) for r, a in _all_acts(piloted["rows"]))


def test_every_logged_act_is_audited(piloted):
    """The audit's acts are h.log's entries, in order (plus the harness's as_imported stand-in), keyed by the row."""
    logged = [(a["actor"], a["what"]) for _, a in _all_acts(piloted["rows"]) if a["actor"] != "harness"]
    assert logged == [(e["actor"], e["what"]) for e in piloted["h"].log]
    for r in piloted["rows"]:
        assert [(a["actor"], a["what"]) for a in r["acts"] if a["actor"] != "harness"] == [
            (e["actor"], e["what"]) for e in piloted["acts"].get(r["run"], [])]


def test_role_of_every_written_file(piloted):
    """A file one role authors, written inside another role's act, is a hidden act (reported, pinned)."""
    assert hidden_acts(piloted["rows"], piloted["h"].slug) == EXPECTED_HIDDEN
# The hidden acts of the walk (a file one role authors, written inside another role's act), reconciled with the real
# walk (P6 Task 4; run numbers +2 since F6b); each is printed in the report. The plan expected root's episode names
# and turn review inside the operator's episodes act: in en the names come with the operator's stills-specs act (Actors.write_specs plans the
# episodes first) and root's turn review with root's own adherence review (not hidden); in bn both come with the
# operator's episodes act. Also: the operator's zero-spend import copies the music make composed locally (from the
# VCSL samples) into music/<job>/. The harness's as_imported stand-in no longer rewrites the source's Wan takes at the
# G5 (P6 Task 7, the F7 harness residual): the stub compute leaves them in their imported form before the source's
# shot-score, so as_imported only records them (test_derived_episode_score_equals_the_source_score).
EXPECTED_HIDDEN = [
    (24, "operator", "production/audiovisual/<SLUG>/film/film-01/episode-names.json", "root"),
    (33, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s001/f01s001-drone-2721894598.wav", "compute"),
    (33, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s001/f01s001-phrase-2721894600.wav", "compute"),
    (33, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s001/f01s001-solo-2721894599.wav", "compute"),
    (33, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s001/licences.json", "compute"),
    (34, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s002/f01s002-drone-2721894598.wav", "compute"),
    (34, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s002/f01s002-end_sting.wav", "compute"),
    (34, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s002/f01s002-phrase-2721894600.wav", "compute"),
    (34, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s002/f01s002-solo-2721894599.wav", "compute"),
    (34, "operator", "production/audiovisual/<SLUG>/music/<SLUG>-music-f01s002/licences.json", "compute"),
    (44, "operator", "production/audiovisual/<SLUG>/langs/bn/film/film-01/episode-names.json", "root"),
    (44, "operator", "production/audiovisual/<SLUG>/langs/bn/quality/episode-review-01.json", "root"),
]


# ------------------------------------------------------------------------------------------------ Task 5: the classes
# Every row of every leg (leg B "mx", leg A "text", the words variant "asr", and each harness's setup rows, run 0)
# classifies to one class (_pilotreport.classify); every human-in-the-middle, re-run and setup row maps to a category
# with its gap (GAPS). KNOWN_HITM is the walk's count of each (leg, category, lang), reconciled with the real walk
# (P6 Task 5); it is hard-coded here (never read from a golden), so a new human step needs a reviewed test edit.
# Differences from the plan's expected table, each a finding in the task report:
# - setup:rates and setup:roster: root's rates/caps file and the ElevenLabs roster are placed by the harness as root's
#   config (Harness.setup); the plan's table names only orchestrate.json and title-caps. setup:orchestrate counts its
#   three operator files (orchestrate.json, the logo and the end card it names).
# - episodes:plan en is 0: the scripted operator plans the en episodes inside its stills-specs act (run 20, the hidden
#   act EXPECTED_HIDDEN pins), so make never waits on it in en; bn waits once (run 38).
# - rerun is 0: no leg B row stops after an orchestrate hand-over ("nobody waits on it") in this walk.
# - words appears only in the asr variant (leg "asr"), once, as planned; leg A ("text") meets no operator wait before
#   its first confirm.
KNOWN_HITM = {
    ("mx", "setup:orchestrate", None): 3, ("mx", "setup:title-caps", None): 1, ("mx", "setup:rates", None): 1,
    ("mx", "setup:roster", None): 1,
    ("mx", "frames:closing", None): 1,
    ("mx", "paper-edit", None): 2,
    ("mx", "specs:stills", None): 1, ("mx", "specs:film_clips", None): 1, ("mx", "specs:music", None): 1,
    ("mx", "import:local-music", None): 2,
    ("mx", "episodes:plan", "bn"): 1,
    ("mx", "bundle-audio", None): 1, ("mx", "bundle-audio", "bn"): 1,
    ("text", "setup:orchestrate", None): 3, ("text", "setup:title-caps", None): 1, ("text", "setup:rates", None): 1,
    ("text", "setup:roster", None): 1,
    ("asr", "frames:closing", None): 1, ("asr", "words", None): 1,
}
# the human touches per title (_pilotreport.human_touches; the task report and the P6 report read them)
TOUCHES = {
    "mx": {"owner designed": 4, "owner hitm": 0, "reviewer": 12, "root": 5, "compute": 2, "operator": 11,
           "rerun": 0, "setup": 6, "hidden": 2},
    "text": {"owner designed": 1, "owner hitm": 0, "reviewer": 1, "root": 0, "compute": 0, "operator": 0,
             "rerun": 0, "setup": 6, "hidden": 0},
}


def test_all_rows_hold_every_leg(piloted):
    rows = piloted["all_rows"]
    assert [r for r in rows if r["leg"] == LEG_B and not r.get("setup")] == piloted["rows"]
    assert {r["leg"] for r in rows} == {LEG_B, "text", "asr"}
    assert {r["leg"] for r in rows if r.get("setup")} == {LEG_B, "text"}   # the asr variant is leg B's title


def test_every_row_has_exactly_one_class(piloted):
    for r in piloted["all_rows"]:
        assert classify(r) in CLASSES, (r["leg"], r["run"])


def test_every_operator_row_is_reported(piloted):
    for r in piloted["all_rows"]:
        if r["waiting_on"] == "operator":
            assert classify(r) in ("hitm", "rerun", "setup") and category(r), (r["leg"], r["run"], r["next"][:80])


def test_every_hitm_rerun_setup_row_has_a_category_with_a_gap(piloted):
    for r in piloted["all_rows"]:
        if classify(r) in ("hitm", "rerun", "setup"):
            assert category(r) in HITM_CATEGORIES and GAPS[category(r)].strip(), (r["leg"], r["run"])


def test_hitm_set_is_pinned(piloted):
    got = Counter((r["leg"], category(r), r["lang"]) for r in piloted["all_rows"]
                  if classify(r) in ("hitm", "rerun", "setup"))
    assert got == Counter(KNOWN_HITM)


def test_every_category_names_its_gap():
    assert {c for _, c, _ in KNOWN_HITM} <= set(GAPS) and all(GAPS[c].strip() for c in GAPS)


def test_designed_rows_are_only_owner_and_reviewer(piloted):
    """A designed gate waits on the owner or the reviewer, and only that person acts on it; the one other act the
    walk shows on a designed row is the harness's as_imported stand-in at the source's G5 (STANDINS), no person."""
    for r in piloted["all_rows"]:
        if classify(r) == "designed-gate":
            assert r["waiting_on"] in ("owner", "reviewer")
            assert all(a["actor"] == r["waiting_on"] or (a["actor"], a["what"]) == ("harness", "as_imported")
                       for a in r.get("acts", ())), (r["leg"], r["run"], r["acts"])


def test_handoff_rows_are_acted_on_by_their_role(piloted):
    for r in piloted["rows"][:-1]:
        kind = classify(r)
        if kind.startswith("handoff-"):
            assert [a["actor"] for a in r["acts"]] == [kind.split("-", 1)[1]], (r["run"], r["acts"])


def test_every_stub_is_declared(tmp_path):
    h = Harness(tmp_path, PILOT, ["en", "bn"], frames=FRAMES_PILOT)
    declared = set(STANDINS)
    assert {f"runner:{k}" for k in h.runner.effects} | {"providers:eleven_order", "providers:compute",
            "harness:as_imported", "actors:operator_bundles"} == declared


STANDINS_NOT_REACHED = set()   # every declared stand-in runs in leg B


def test_the_walk_uses_only_declared_standins(piloted):
    """Every stand-in the leg B walk actually ran is in STANDINS, and every STANDINS entry the walk can reach ran."""
    h, acts = piloted["h"], [a for r in piloted["rows"] for a in r["acts"]]
    used = {f"runner:{c[0]}" for c in h.runner.calls if c[0] in h.runner.effects}
    used |= {"providers:eleven_order" for a in acts if a["actor"] == "root" and a["what"].startswith("order ")}
    used |= {"providers:compute" for a in acts if a["actor"] == "compute"}
    used |= {"harness:as_imported" for a in acts if a["actor"] == "harness"}
    used |= {"actors:operator_bundles" for a in acts if a["actor"] == "operator" and "bundles the audio" in a["what"]}
    assert used <= set(STANDINS)
    assert set(STANDINS) - used == STANDINS_NOT_REACHED


def test_human_touches_per_title(piloted):
    for leg, want in TOUCHES.items():
        assert human_touches([r for r in piloted["all_rows"] if r["leg"] == leg]) == want, leg


# ------------------------------------------------------------------------------------------------ the F7 harness residual
def _episode_scores(root) -> tuple:
    from eav import episodes as episodes_mod
    doc = json.loads(episodes_mod.score_path(root, 1).read_text(encoding="utf-8"))
    return doc["score"], [(e["n"], e["total"], e["E1"]["points"], e["E2"]["points"]) for e in doc["episodes"]]


def test_derived_episode_score_equals_the_source_score(piloted):
    """F7's harness residual fixed: the stub compute leaves each Wan take in its imported form before the source's
    shot-score runs, so bn adopts the very picture en scored and its episode score reads the source's shot scores
    (E1 hook, E2 strength). The two lanes' computed scores are compared; no figure is typed."""
    h = piloted["h"]
    assert _episode_scores(h.root_of("bn")) == _episode_scores(h.root)
    bn = json.loads((h.root_of("bn") / "quality" / "episodes-01.json").read_text(encoding="utf-8"))
    assert not [f for e in bn["episodes"] for f in e["findings"] if "not the picture the source scored" in str(f)]


# ------------------------------------------------------------------------------------------------ Task 7: golden, report
# The pilot golden (schema eav.make-pilot/1) and the generated report. Both are written only by
# EAV_UPDATE_GOLDENS=1 (refused under CI, test_make_golden.update_requested) and compared byte for byte otherwise. The
# golden's `figures` (credits, the measured Modal figure, the films' seconds) depend on the generated media, so they
# are compared only on the toolchain that recorded them (the golden's top-level `toolchain`); the report holds none of
# them. The same holds for the measured quote and score figures the transcript's waits print (root's ruling,
# compare_pilot_doc): exact on the recorded toolchain, masked on another build, every other field exact.
FX = FIXTURES / PILOT
GOLDEN = FX / "golden.json"
SKILL = Path(__file__).resolve().parents[2]
REPORT = SKILL / "references" / "pilot" / "pilot-report.md"
LEGS = (LEG_B, "text", "asr")


def _masks(h, title):
    """(mask, pattern) for one leg's harness: `mask` a plain text (root, checkout, any 64-hex sha, a checkout path cut
    short at the end of an operator's 60-character note, the slug and the title as tokens); `pattern` a wait text
    as test_make_golden.pattern_of makes it, with the <SLUG> and <TITLE> tokens."""
    root, base = str(h.root), str(h.d)

    def mask(t):
        t = re.sub(r"[0-9a-f]{64}", "<SHA>", str(t).replace(root, "<ROOT>").replace(base, "<TMP>"))
        # a review record is named after the first 12 hex of the file it reviewed, whose bytes differ by ffmpeg build
        t = re.sub(r"(review/independent/[a-z_]+-)[0-9a-f]{12}(?=\.json)", r"\1<SHA12>", t)
        for k in range(len(base), 1, -1):
            if t.endswith(base[:k]):
                t = t[:-k] + "<TMP>..."
                break
        return t.replace(h.slug, "<SLUG>").replace(title, "<TITLE>")

    def pattern(t):
        return pattern_of(t, h.root, h.d).replace(re.escape(h.slug), "<SLUG>").replace(re.escape(title), "<TITLE>")
    return mask, pattern


def _owner_wait_name(r, mask) -> str:
    name = pilot_owner_waits([r])[0]
    gate = name.split()[0]
    if gate == "confirm":
        return mask(next(a["what"] for a in r["acts"] if a["actor"] == "owner"))
    if gate == "G2":
        why = ("reopened: the approved shot plans' worst case" if REPRICE_REOPEN in r["next"] else
               "reopened: the measured quote" if "The quote changed since the owner decided it" in r["next"] else
               "the provisional quote")
        return f"{name} ({why})"
    if gate == "G6":
        return "G6 (the staged bundle awaiting the owner's clearance)"
    return {"pick": "pick (the stills)"}.get(name, name)


def _hidden_rows(rows, slug) -> list:
    got = {}
    for run, actor, path, role in hidden_acts(rows, slug):
        kind = next((k for k in ("stills", "film_clips", "music") if f"/{k}/" in f"/{path}"), None)
        f = f"{kind} media" if role == "compute" and kind else path.rsplit("/", 1)[-1]
        got.setdefault((actor, role, f, "bn" if "/langs/bn/" in path else "en"), set()).add(run)
    return [{"actor": a, "role": r, "file": f, "lang": lang, "n": len(runs)}
            for (a, r, f, lang), runs in sorted(got.items())]


def _credits(h, lang) -> int:
    root = h.root_of(lang)
    shas = {s for _, s in narrorder.read_all(root)}
    led = eleven._load(make._eleven_ledger(Record.load(root)))["rows"]
    return sum(r["chars"] for r in led if r["order_sha256"] in shas)


def _observed(piloted) -> dict:
    """What the walk shows for each named finding (_pilotreport.FINDINGS): booleans and counts, no figure."""
    h, rows = piloted["h"], piloted["rows"]
    g2 = [i for i, r in enumerate(rows) if r["gate"] == "G2" and r["waiting_on"] == "owner" and r["lang"] is None]
    closing = [i for i, r in enumerate(rows) if CLOSING_WAIT in r["next"]]
    decided = [e["detail"] for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.QUOTE_EVENT]
    measured = [d for d in decided if quote_basis(d) == "measured"]
    sp = decided[-1]["films"][0].get("shotplan") or {}
    rates = json.loads(h.rates.read_text(encoding="utf-8"))
    cap = budget.modal_title_cap(rates, h.slug, budget.known_title_slugs(h.av))
    split = sp.get("split") or {}
    orders = [d for d, _ in narrorder.read_all(h.root)]
    shas = {o["n"]: s for o, s in narrorder.read_all(h.root)}
    led = eleven._load(make._eleven_ledger(Record.load(h.root)))["rows"]
    text_src = piloted["harnesses"]["text"].root / "source.json"
    bn_g4 = [r for r in rows if r["lang"] == "bn" and r["gate"] == "G4"]
    hidden = hidden_acts(rows, h.slug)
    return {
        "closing_before_first_g2": bool(closing and g2 and closing[0] < g2[0]),
        "measured_quote_bounds_worst_case": bool(measured) and all(
            f.get("worst_usd", 0) >= f["figure_usd"] > 0 for d in measured for f in d["films"]),
        "derived_episode_score_equals_source": _episode_scores(h.root_of("bn")) == _episode_scores(h.root),
        "shotplan_reprice_reopens": len([r for r in rows if REPRICE_REOPEN in r["next"]]),
        "shotplan_total_over_cap_modal_share_within": bool(sp) and sp["worst_usd"] > cap and (
            split.get("modal_usd", 0) + sp.get("reserve_usd", 0) <= cap),
        "text_source_carries_bn": langtext.translation(cli._json(text_src), "bn") is not None,
        "hidden_acts": "{} acts: {} write another person's file, {} write compute media".format(
            len({(run, a) for run, a, _, _ in hidden}), len({(run, a) for run, a, _, role in hidden if role in PERSON_ROLES}),
            len({(run, a) for run, a, _, role in hidden if role == "compute"})),
        "make_writes_for_a_person": len([p for r in rows for p in r["make_wrote"] if role_of(p) not in ("make",)]),
        "redo_within_reserve": [o["kind"] for o in orders] == ["first", "redo"] and all(
            sum(x["chars"] for x in led if x["order_sha256"] == shas[o["n"]]) <= o["max_credits"] for o in orders),
        "no_owner_colab_batch": not [r for r in rows if "Colab batch" in r["next"]],
        "bn_shot_plans_approved": bool(bn_g4) and all(a["actor"] == "reviewer" for r in bn_g4 for a in r["acts"])
                                  and proj(rows[-1])[:4] == G6_END,
    }


def pilot_doc(piloted) -> dict:
    """The pilot golden (schema eav.make-pilot/1) of the walk: every leg's rows with their class, category and acts
    (paths, shas, the slug and the title masked), the owner's waits, the counts, the human touches, the automation
    verdicts, the hidden acts, the findings' observations and (toolchain-gated) the figures."""
    h, rows, title = piloted["h"], piloted["rows"], json.loads((FX / "frames.json").read_text(encoding="utf-8"))["title"]
    masks = {lg: _masks(piloted["harnesses"][lg], title) for lg in LEGS}
    transcript = []
    for r in piloted["all_rows"]:
        mask, pattern = masks[r["leg"]]
        transcript.append({
            "leg": r["leg"], "stage": r["stage"], "gate": r["gate"], "waiting_on": r["waiting_on"], "lang": r["lang"],
            "next_pattern": pattern(r["next"]), "class": classify(r), "category": category(r),
            "acts": [{"actor": a["actor"], "what": mask(a["what"]), "via": a["via"],
                      "wrote": [mask(p) for p in a["wrote"]]} for a in r.get("acts", ())]})
    b_all = [r for r in piloted["all_rows"] if r["leg"] == LEG_B]
    kinds = Counter(classify(r) for r in b_all)
    hitm = Counter((r["leg"], category(r), r["lang"] or "en") for r in piloted["all_rows"]
                   if classify(r) in ("hitm", "rerun", "setup"))
    who = {}
    for r in piloted["all_rows"]:
        if classify(r) in ("hitm", "rerun", "setup"):
            who.setdefault(category(r), set()).add(r["waiting_on"])
    touches = {lg: human_touches([r for r in piloted["all_rows"] if r["leg"] == lg]) for lg in LEGS}
    automation = [{"touch": c, "rows": sum(n for (lg, cat, _), n in hitm.items() if lg == LEG_B and cat == c),
                   "verdict": AUTOMATION[c][0], "why": AUTOMATION[c][1]} for c in HITM_CATEGORIES]
    automation += [{"touch": b, "rows": touches[LEG_B][b], "verdict": v, "why": why}
                   for b, (v, why) in DESIGNED_TOUCHES.items()]
    mask_b = masks[LEG_B][0]
    return {
        "schema": "eav.make-pilot/1", "slug": "<SLUG>", "langs": list(h.langs),
        "toolchain": toolchain_fingerprint(),   # what the measured figures below depend on (compare_pilot_doc)
        "legs": [{"leg": lg, "rows": len([r for r in piloted["all_rows"] if r["leg"] == lg and not r.get("setup")])}
                 for lg in LEGS],
        "transcript": transcript,
        "owner_order": pilot_owner_waits(rows),
        "owner_waits": [{"name": _owner_wait_name(r, mask_b), "stage": r["stage"], "class": classify(r)}
                        for r in rows if r["waiting_on"] == "owner"],
        "counts": {"make_runs": len(rows) + piloted["rechecked"], "rows": len(rows), "rechecks": piloted["rechecked"],
                   "owner": len([r for r in rows if r["waiting_on"] == "owner"]),
                   "reviewer": len([r for r in rows if r["waiting_on"] == "reviewer"]),
                   "root": kinds["handoff-root"], "compute": kinds["handoff-compute"], "hitm": kinds["hitm"],
                   "rerun": kinds["rerun"], "setup": kinds["setup"]},
        "hitm": [{"category": c, "who": ", ".join(sorted(who.get(c, ()))),
                  "n": {f"{lg}:{lang}": n for (lg, cat, lang), n in sorted(hitm.items()) if cat == c}}
                 for c in HITM_CATEGORIES],
        "hidden": _hidden_rows(rows, h.slug),
        "touches": touches,
        "automation": automation,
        "handoffs": [{"stage": r["stage"], "lang": r["lang"] or "en", "to": classify(r).split("-", 1)[1],
                      "act": "; ".join(mask_b(a["what"]) for a in r["acts"])}
                     for r in rows if classify(r).startswith("handoff-")],
        "observed": _observed(piloted),
        "figures": {"credits_en": _credits(h, "en"),
                    "credits_bn": _credits(h, "bn"),
                    "modal_usd_measured": [d["modal_usd"] for d in
                                           [e["detail"] for e in Record.load(h.root).data["events"]
                                            if (e["stage"], e["result"]) == make.QUOTE_EVENT]
                                           if quote_basis(d) == "measured"],
                    "film_seconds": {lang: sum(e["seconds"] for e in json.loads(
                        (h.root_of(lang) / "quality" / "episodes-01.json").read_text(encoding="utf-8"))["episodes"])
                        for lang in h.langs}},
    }


def _masked_transcript(transcript) -> list:
    return [{**t, "next_pattern": mask_measured(t["next_pattern"])} for t in transcript]


def compare_pilot_doc(doc, golden):
    """A pilot_doc against the golden in everything but the toolchain-gated `figures`. On the toolchain that recorded
    the golden (its top-level `toolchain`) every key is compared exactly, the transcript's measured quote and score
    figures included; on another numpy/ffmpeg build those figures (test_make_golden.MEASURED) are masked on both sides
    and everything else (every stage, gate, wait, lang, class, category, act and every other figure) stays exact."""
    assert golden["schema"] == doc["schema"]
    assert set(doc) == set(golden)
    exact = _media.on_recorded_toolchain(golden["toolchain"])
    for k in doc:
        if k in ("figures", "toolchain"):
            continue
        if k == "transcript" and not exact:
            assert _masked_transcript(doc[k]) == _masked_transcript(golden[k]), k
        else:
            assert doc[k] == golden[k], k


def assert_matches_pilot_golden(piloted, golden):
    """The walk's pilot_doc against the golden (compare_pilot_doc). Off the recorded toolchain the walk's measured
    figures are not pinned, so the doc must also come out identical when built again from the walk (determinism; the
    report, which carries no figure, is compared byte for byte by its own test)."""
    doc = pilot_doc(piloted)
    compare_pilot_doc(doc, golden)
    if not _media.on_recorded_toolchain(golden["toolchain"]):
        assert pilot_doc(piloted) == doc


def test_pilot_golden_and_report_written_only_on_request(piloted):
    doc = pilot_doc(piloted)
    text = render(doc)
    if update_requested():                            # EAV_UPDATE_GOLDENS=1; pytest.fail under CI
        GOLDEN.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        REPORT.parent.mkdir(exist_ok=True)
        REPORT.write_text(text, encoding="utf-8")
    assert text == REPORT.read_text(encoding="utf-8")
    assert_matches_pilot_golden(piloted, json.loads(GOLDEN.read_text(encoding="utf-8")))   # figures gated


def _perturb_measured(golden) -> dict:
    """A copy of the golden with every measured figure of its transcript another number (another build's walk)."""
    out = json.loads(json.dumps(golden))
    for t in out["transcript"]:
        t["next_pattern"] = MEASURED.sub(lambda m: m.group(1) + r"97\.125", t["next_pattern"])
    return out


def test_pilot_measured_figures_pinned_only_on_the_recorded_toolchain(monkeypatch):
    """The root ruling: on the toolchain that recorded the pilot golden its measured quote figures are pinned exactly;
    on another numpy/ffmpeg build they may differ, and everything else (every gate, wait, owner order, act and any
    figure not measured) is still compared exactly."""
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    recorded = g["toolchain"]
    other = _perturb_measured(g)
    changed = [n for n, (a, b) in enumerate(zip(g["transcript"], other["transcript"])) if a != b]
    assert changed == [15, 19, 30, 36]
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: dict(recorded))
    with pytest.raises(AssertionError):
        compare_pilot_doc(g, other)          # the recorded toolchain: the figures are pinned
    compare_pilot_doc(g, g)
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: dict(OTHER_BUILD))
    compare_pilot_doc(g, other)              # another build: only the measured figures may differ
    breaks = {
        "an owner wait order": lambda d: d["owner_order"].__setitem__(0, "G6"),
        "a gate": lambda d: d["transcript"][19].__setitem__("gate", "G3"),
        "who is waited on": lambda d: d["transcript"][19].__setitem__("waiting_on", "operator"),
        "a credit count": lambda d: d["transcript"][11].__setitem__(
            "next_pattern", d["transcript"][11]["next_pattern"].replace("1368", "1369")),
        "the words of a quote wait": lambda d: d["transcript"][19].__setitem__(
            "next_pattern", d["transcript"][19]["next_pattern"].replace("worst", "best")),
        "an act": lambda d: d["transcript"][13]["acts"][0].__setitem__("actor", "operator"),
        "a class": lambda d: d["transcript"][15].__setitem__("class", "hitm"),
        "a count": lambda d: d["counts"].__setitem__("owner", d["counts"]["owner"] + 1),
    }
    for what, brk in breaks.items():
        bad = json.loads(json.dumps(other))
        brk(bad)
        assert bad != other, what
        with pytest.raises(AssertionError):
            compare_pilot_doc(g, bad)
            pytest.fail(f"structural mode let {what} through")   # (never reached when the comparison bites)


def test_pilot_golden_holds_in_structural_mode_on_this_walk(piloted, monkeypatch):
    """This build's walk also passes the structural comparison (the masks hide only measured figures), and the
    walk's doc is the same when built twice (determinism; a second ~2-minute walk is not run for it)."""
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: dict(OTHER_BUILD))
    assert_matches_pilot_golden(piloted, json.loads(GOLDEN.read_text(encoding="utf-8")))


def test_pilot_golden_records_its_toolchain_at_the_top():
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert set(g["toolchain"]) == set(toolchain_fingerprint()) and "toolchain" not in g["figures"]


def test_pilot_figures_pin_is_toolchain_gated(piloted):
    g = json.loads(GOLDEN.read_text(encoding="utf-8"))
    skip_unless_recorded_toolchain(g["toolchain"])
    assert pilot_doc(piloted)["figures"] == g["figures"]


def test_report_has_no_title_path_sha_or_date():
    text = REPORT.read_text(encoding="utf-8")
    title = json.loads((FX / "frames.json").read_text())["title"]
    assert title not in text and PILOT not in text and "/tmp" not in text and str(REPO) not in text
    assert not re.search(r"[0-9a-f]{64}|\b20\d\d-\d\d-\d\d\b", text)
    rest = text
    for line in CANNOT_PROVE:   # the plan's verbatim list names the US$6 title cap; nothing else carries a figure
        rest = rest.replace(line, "")
    assert not re.search(r"US\$\s*\d|\d\s*CU\b|\d+(\.\d+)?\s*s\b|credits? \d", rest)   # no cost, credit or duration


def test_report_lists_every_hitm_row_and_cannot_prove():
    text = REPORT.read_text(encoding="utf-8")
    for _, cat, _ in KNOWN_HITM:
        assert f"`{cat}`" in text
    for line in CANNOT_PROVE:
        assert line in text
    assert "## Human-in-the-middle steps" in text and "## What this pilot cannot prove offline" in text


def test_report_carries_touches_automation_and_findings():
    text = REPORT.read_text(encoding="utf-8")
    for h in ("## Human touches per leg", "## Which touches could be automated", "## Findings from the pilot"):
        assert h in text
    for fid, *_ in FINDINGS:
        assert f"| {fid} |" in text
    assert "NOT as expected" not in text   # every finding's observation is as its status says
    assert {v for v in VERDICTS if v in text} == set(VERDICTS)


def test_report_update_refused_under_ci(monkeypatch):
    monkeypatch.setenv("CI", "true")
    monkeypatch.setenv("EAV_UPDATE_GOLDENS", "1")
    with pytest.raises(pytest.fail.Exception, match="not allowed under CI"):
        update_requested()


def test_update_writes_only_the_pilot_golden_and_the_report():
    """The update helper of this module writes GOLDEN and REPORT and no other golden or frozen file."""
    import inspect
    src = inspect.getsource(test_pilot_golden_and_report_written_only_on_request)
    assert re.findall(r"(\w+)\.write_text", src) == ["GOLDEN", "REPORT"]
    assert GOLDEN.parent.name == PILOT and REPORT.name == "pilot-report.md"


# ------------------------------------------------------------------------------------------------ Task 8: docs
def test_pilot_doc_is_linked_and_skill_md_unchanged_in_length():
    make_md = (SKILL / "references" / "make.md").read_text(encoding="utf-8")
    assert "references/pilot.md" in make_md or "pilot.md" in make_md
    assert (SKILL / "references" / "pilot.md").is_file()
    assert len((SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines()) == 254
    pilot = (SKILL / "references" / "pilot.md").read_text(encoding="utf-8")
    assert "pilot/pilot-report.md" in pilot and "EAV_UPDATE_GOLDENS=1" in pilot and PILOT not in pilot
    assert json.loads((FX / "frames.json").read_text(encoding="utf-8"))["title"] not in pilot
