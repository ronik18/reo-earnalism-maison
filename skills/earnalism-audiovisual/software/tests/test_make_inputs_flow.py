"""`eav make` P3: it proposes the treatment with its style pack, the cast and the score arc, and waits for the owner's
sha-bound confirmation of each (three steps, in CONFIRM_ORDER) before the quote. make never confirms, never chooses,
never runs make-confirm. No network, no spend: the harness's stub providers and the fixture roster only."""
import ast
import json
import shutil
from unittest import mock
from pathlib import Path

import pytest

from eav import cli, eleven, make, makeinputs, makestate, orchestrate, treatment
from eav.record import Record

from tests._makeharness import FIXTURES, OWNER, Harness
from tests.test_make import InProc, fresh, snapshot

SLUG = "the-selfish-giant"
MAKE_PY = Path(make.__file__)


def wait_of(h):
    st = makestate.load(h.root)
    return st["waiting"]


def inputs_dir(h):
    return sorted(p.name for p in (h.root / "make" / "inputs").glob("*.json")) \
        if (h.root / "make" / "inputs").is_dir() else []


def step_to(h, slot):
    """Run (and let the scripted owner confirm what is asked) until the wait is the owner's wait for `slot`."""
    for _ in range(12):
        row = h.step()
        w = wait_of(h)
        if w["on"] == "reviewer" and w.get("input") == slot:
            return row
        assert w["on"] == "reviewer" and w.get("input"), f"unexpected wait before {slot}: {row}"
        h.actors.owner_confirms_input(row["next"])
    raise AssertionError(f"never reached the {slot} wait")


def confirm_until_g2(h):
    rows = []
    for _ in range(12):
        row = h.step()
        rows.append(row)
        if row["gate"] == "G2":
            return rows
        h.actors.owner_confirms_input(row["next"])
    raise AssertionError("never reached G2")


def sha_of(h, slot):
    return makeinputs.read_proposal(h.root, slot)[1]


# ------------------------------------------------------------------------------------------------ the order of waits
def test_every_slot_waits_on_owner_before_g2(tmp_path):
    h = Harness(tmp_path, SLUG)
    seen = []
    for _ in range(12):
        row = h.step()
        w = wait_of(h)
        seen.append((row["stage"], w["on"], row["gate"], w.get("input")))
        if row["gate"] == "G2":
            break
        assert (w["on"], row["gate"]) == ("reviewer", None) and w["input"] in makestate.INPUT_SLOTS
        assert row["next"].count("make-confirm --root") == 2 and "--record --sha " in row["next"]
        assert "a proposal, not a decision" in row["next"] or "it is a proposal" in row["next"]
        assert "\n" not in row["next"] and "Next:" not in row["next"]
        h.actors.owner_confirms_input(row["next"])
    inputs = [x[3] for x in seen if x[3]]
    assert inputs == ["treatment", "cast", "score_arc"]   # R7: one step for the treatment and its style pack
    assert [makestate.CONFIRM_ORDER.index(s) for s in inputs] == sorted(makestate.CONFIRM_ORDER.index(s) for s in inputs)
    assert seen[-1][:3] == ("quote", "owner", "G2")   # only then the quote
    assert makestate.CONFIRM_ORDER.index("style_pack") < makestate.CONFIRM_ORDER.index("cast")
    # every proposal sits on disk, every confirmation is the owner's own event bound to its sha
    assert inputs_dir(h) == ["cast.json", "score-arc.json", "style-pack.json", "treatment.json"]
    rec = Record.load(h.root)
    confs = [e for e in rec.data["events"] if (e["stage"], e["result"]) == makeinputs.EVENT]
    assert [e["detail"]["slot"] for e in confs] == ["treatment", "cast", "score_arc"]
    assert all(e["detail"]["by"] == OWNER for e in confs)
    st = makestate.load(h.root)
    assert [st["inputs"][s]["status"] for s in makestate.INPUT_SLOTS] == ["confirmed"] * 4
    assert [(x["actor"], x["what"].split()[0]) for x in h.log] == [("owner", "confirm")] * 3
    proposed = [e["detail"]["slot"] for e in rec.data["events"] if (e["stage"], e["result"]) == make.PROPOSED_EVENT]
    assert proposed == ["treatment", "style_pack", "cast", "score_arc"]


def test_nothing_after_the_inputs_runs_before_they_are_confirmed(tmp_path):
    h = Harness(tmp_path, SLUG)
    for _ in range(3):
        row = h.step()
        assert row["stage"] == "quote" and row["gate"] is None   # never narration, voice or film
        w = wait_of(h)
        assert w["input"] == "treatment"                        # nothing moves until the owner confirms
    assert not any(c[0] in ("cue", "film", "scene-voice", "qc") for c in h.runner.calls)


def test_full_confidence_still_waits(tmp_path, monkeypatch):
    real = treatment.classify

    def forced(doc, kind, packs):
        out = real(doc, kind, packs)
        out["proposed"]["pack"] = "fable"
        out["proposed"]["scores"] = {k: (1.0 if k == "fable" else 0.0) for k in packs}
        return out
    monkeypatch.setattr(treatment, "classify", forced)
    h = Harness(tmp_path, SLUG)
    row = h.step()
    w = wait_of(h)
    assert (w["on"], w["gate"], w["input"]) == ("reviewer", None, "treatment")
    assert "style pack fable" in row["next"] and "--choose" not in row["next"]
    doc = makeinputs.read_proposal(h.root, "treatment")[0]
    assert doc["proposed"]["pack"] == "fable" and doc["proposed"]["scores"]["fable"] == 1.0
    assert doc["status"] == "proposal" and doc["decision"] is None
    assert makeinputs.confirmation(Record.load(h.root), h.root, "treatment") is None
    assert makestate.load(h.root)["inputs"]["treatment"]["status"] == "proposed"
    assert h.step()["next"] == row["next"]   # and again: a full score never confirms itself


def test_forged_state_never_confirms(tmp_path):
    h = Harness(tmp_path, SLUG)
    h.step()
    st = makestate.load(h.root)
    for slot in makestate.INPUT_SLOTS:   # a valid state that says everything is confirmed, with no events behind it
        st["inputs"][slot] = {"schema": makestate.INPUT_SCHEMAS[slot], "path": f"make/inputs/{slot}.json",
                              "sha256": "a" * 64, "version": "1", "status": "confirmed"}
    makestate.write(h.root, st)
    assert not [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == makeinputs.EVENT]
    d = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root))
    assert (d["waiting"]["on"], d["waiting"]["input"], d["waiting"]["gate"]) == ("reviewer", "treatment", None)
    assert d["stage"] == "quote" and d["gates"]["G2"]["status"] != "passed"
    assert d["inputs"]["treatment"]["status"] == "proposed" and d["inputs"]["cast"] is None   # from files and record
    row = h.step()
    assert wait_of(h)["input"] == "treatment"
    assert makestate.load(h.root)["inputs"]["cast"] is None and "make-confirm" in row["next"]


# ------------------------------------------------------------------------------------------------ an incomplete cast
def test_incomplete_cast_names_what_is_missing(tmp_path):
    h = Harness(tmp_path, SLUG)
    roster = json.loads(h.roster.read_text(encoding="utf-8"))
    del roster["en"]["narrator"]["rights"]
    h.roster.write_text(json.dumps(roster, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    row = step_to(h, "cast")
    w = wait_of(h)
    assert (w["on"], w["gate"], w["input"]) == ("reviewer", None, "cast")
    assert "no qualifying voice" in row["next"] and "en narrator" in row["next"] and "rights" in row["next"]
    assert "voices-elevenlabs.json" in row["next"] and "--choose" in row["next"]
    doc = makeinputs.read_proposal(h.root, "cast")[0]
    assert doc["complete"] is False and doc["missing"] and doc["decision"] is None
    with pytest.raises(ValueError, match="incomplete"):   # not confirmable until the roster or the owner fills it
        makeinputs.record_confirmation(Record.load(h.root), h.root, "cast", sha_of(h, "cast"), OWNER, "ok",
                                       roster_path=h.roster)


# ------------------------------------------------------------------------------------------------ drift reopens
def test_edited_proposal_is_proposed_again(tmp_path):
    h = Harness(tmp_path, SLUG)
    step_to(h, "cast")
    p = makeinputs.path(h.root, "treatment")
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["reasons"] = doc["reasons"] + ["edited by hand"]
    makeinputs.write_proposal(h.root, "treatment", doc)
    d = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root))
    assert (d["waiting"]["on"], d["waiting"]["input"]) == ("nobody", "treatment")   # a proposal to build, not a decision
    assert d["inputs"]["treatment"]["status"] == "proposed"
    h.step()   # make writes the proposal again, bytes as derived: the one the owner confirmed, so that step stands
    assert json.loads(p.read_text(encoding="utf-8")) == make._proposal_for(
        h.root, "treatment", Record.load(h.root), h.langs)
    assert wait_of(h)["input"] == "cast"
    doc["reasons"] = doc["reasons"] + ["a different proposal"]
    doc["proposed"]["period"] = "another period"
    makeinputs.write_proposal(h.root, "treatment", doc)   # the owner's confirmation binds the old sha only
    assert makeinputs.confirmation(Record.load(h.root), h.root, "treatment") is None


def test_reconfirming_treatment_reopens_downstream(tmp_path):
    h = Harness(tmp_path, SLUG)
    confirm_until_g2(h)
    before = {s: sha_of(h, s) for s in ("style_pack", "cast", "score_arc")}
    pack_before = makeinputs.resolved(Record.load(h.root), h.root, "style_pack")["pack"]
    assert pack_before != "history"
    sha = makeinputs._step_sha(h.root, "treatment")
    h.actors._cli("make-confirm", "--root", h.root, "--slot", "treatment+style_pack", "--record", "--sha", sha, "--by",
                  OWNER, "--quote", "history instead (scripted)", "--choose", "history")
    assert makeinputs.resolved(Record.load(h.root), h.root, "style_pack")["pack"] == "history"
    row = h.step()
    assert (wait_of(h)["on"], wait_of(h)["input"], row["gate"]) == ("reviewer", "cast", None)   # not G2, not the arc
    assert sha_of(h, "cast") != before["cast"]
    h.actors.owner_confirms_input(row["next"])
    row = h.step()
    assert (wait_of(h)["on"], wait_of(h)["input"]) == ("reviewer", "score_arc")
    assert sha_of(h, "score_arc") != before["score_arc"]
    cast = makeinputs.read_proposal(h.root, "cast")[0]
    assert cast["bound"]["style_pack"] == makeinputs._canon_pack("history", makeinputs.stylepacks.DIR)
    h.actors.owner_confirms_input(row["next"])
    assert h.step()["gate"] == "G2"
    # the style-pack proposal file is the treatment's own (the owner's choice lives in the confirmation event)
    assert sha_of(h, "style_pack") == before["style_pack"]


def test_cast_change_after_g2_reopens_cast(tmp_path):
    h = Harness(tmp_path, SLUG)
    confirm_until_g2(h)
    h.actors.owner("G2")
    assert h.step()["stage"] == "narration"   # decided: the title moves on
    roster = json.loads(h.roster.read_text(encoding="utf-8"))
    extra = json.loads(json.dumps(roster["bn"]["female"][0]))   # a roster voice added for the en cast
    extra["voice_id"] = "ExtraVoiceId0001"
    roster["en"]["female"].append(extra)
    h.roster.write_text(json.dumps(roster, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    row = h.step()
    w = wait_of(h)
    assert (w["on"], w["gate"], w["input"]) == ("reviewer", None, "cast") and row["stage"] == "quote"
    h.actors.owner_confirms_input(row["next"])
    assert h.step()["stage"] != "quote" or wait_of(h).get("input") is None   # confirmed again: nothing else reopened


# ------------------------------------------------------------------------------------------------ make never decides
def test_make_never_runs_make_confirm_or_choose():
    with pytest.raises(ValueError):
        make.check_argv(["make-confirm", "--root", "r", "--slot", "cast", "--record"])
    with pytest.raises(ValueError):
        make.check_argv(["plan", "--choose", "x"])
    with pytest.raises(ValueError):
        make.check_argv(["plan", "--record"])
    assert "make-confirm" not in make.MAKE_ALLOWED
    assert {"make-confirm", "--choose", "--record"} <= set(make.MAKE_REFUSED)
    banned = {"--record", "--choose", "make-confirm"}
    tree = ast.parse(MAKE_PY.read_text(encoding="utf-8"))
    for node in ast.walk(tree):   # an argv is a list: none of make's lists carries an owner's flag or command
        if isinstance(node, ast.List):
            assert not banned & {e.value for e in node.elts if isinstance(e, ast.Constant)}, ast.dump(node)[:120]
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("record_confirmation", "cmd_make_confirm"):
            raise AssertionError("make never calls the owner's confirmation")
    src = MAKE_PY.read_text(encoding="utf-8")
    assert "record_confirmation" not in src and "cmd_make_confirm" not in src and "input_confirmed\"," not in src


def test_make_run_never_calls_the_owner_commands(tmp_path):
    h = Harness(tmp_path, SLUG)
    confirm_until_g2(h)
    flat = [a for argv in h.runner.calls for a in argv]
    assert not {"make-confirm", "--choose", "--record", "--approve"} & set(flat)
    assert [c[0] for c in h.runner.calls] == ["init", "plan"]   # the proposals are in-process, never a command
    started = [e["detail"]["argv"] for e in Record.load(h.root).data["events"]
               if (e["stage"], e["result"]) == ("make", "stage_started")]
    assert ["propose", "treatment"] in started and ["propose", "cast"] in started and ["propose", "score_arc"] in started


# ------------------------------------------------------------------------------------------------ who writes what
def test_proposals_written_only_by_run(tmp_path):
    h = Harness(tmp_path, SLUG)
    h.step()
    first = inputs_dir(h)
    assert first == ["style-pack.json", "treatment.json"]   # the step reached: treatment with its style pack
    before = snapshot(h.root)
    d = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root))
    assert d["waiting"]["input"] == "treatment" and snapshot(h.root) == before   # derive writes nothing
    row = h.step()
    h.actors.owner_confirms_input(row["next"])
    shot = snapshot(h.root)
    d = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root))
    assert (d["waiting"]["on"], d["waiting"]["input"]) == ("nobody", "cast") and snapshot(h.root) == shot   # a proposal to build
    h.step()
    assert inputs_dir(h) == ["cast.json", "style-pack.json", "treatment.json"]


def test_quote_only_writes_no_proposal(tmp_path, monkeypatch):
    src, root, rates = fresh(tmp_path)
    monkeypatch.setattr(orchestrate, "subprocess_runner", InProc())
    make.run(root, src, ["en"], rates_path=rates, runner=InProc())
    shutil.rmtree(root / "make" / "inputs")
    out = make.quote_only(root, src, ["en"], rates_path=rates, config={})
    assert out["exit"] == 0 and out["state"]["waiting"]["input"] == "treatment"
    assert not (root / "make" / "inputs").exists()
    assert out["state"]["inputs"]["treatment"] is None
    assert cli.main(["make", str(src), "--root", str(root), "--langs", "en", "--rates", str(rates), "--quote"]) == 0
    assert not (root / "make" / "inputs").exists()


def test_existing_inputs_proposed_unchanged(tmp_path):
    h = Harness(tmp_path, SLUG)
    h.step()
    plan = json.loads((h.root / "plan.json").read_text(encoding="utf-8"))
    sids = [s["scene_id"] for f in plan["plan"]["films"] for s in f["scenes"]]
    specs = h.root / "specs"
    specs.mkdir(exist_ok=True)
    (specs / "cast-voices.json").write_text((FIXTURES.parent / "stylepacks" / "cast-voices.frozen.json").read_text(
        encoding="utf-8"), encoding="utf-8")
    for sid in sids:
        (specs / f"{sid}.cue.json").write_text(json.dumps({"scene": sid, "hand_made": True}), encoding="utf-8")
    watched = {p: p.read_bytes() for d in (specs, h.root / "music") if d.is_dir() for p in d.rglob("*") if p.is_file()}
    row = step_to(h, "cast")
    cast = makeinputs.read_proposal(h.root, "cast")[0]
    assert cast["proposed"]["source"] == "existing" and cast["proposed"]["path"] == "specs/cast-voices.json"
    assert wait_of(h)["on"] == "reviewer" and "existing specs/cast-voices.json unchanged" in row["next"]
    h.actors.owner_confirms_input(row["next"])
    row = step_to(h, "score_arc")
    arc = makeinputs.read_proposal(h.root, "score_arc")[0]
    assert arc["route"] == "existing" and sorted(arc["skip_scenes"]) == sorted(sids)
    assert wait_of(h)["on"] == "reviewer" and "existing route" in row["next"]
    assert {p: p.read_bytes() for d in (specs, h.root / "music") if d.is_dir() for p in d.rglob("*") if p.is_file()} \
        == watched   # nothing under specs/ or music/ changed


# ------------------------------------------------------------------------------------------------ titles from before P3
def test_title_past_the_quote_before_p3_keeps_its_waits(tmp_path):
    """A title whose quote was decided before any proposal existed is not reopened by the new waits."""
    h = Harness(tmp_path, SLUG)
    confirm_until_g2(h)
    h.actors.owner("G2")
    shutil.rmtree(h.root / "make" / "inputs")   # as if it had been decided before P3 existed
    ev = [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == makeinputs.EVENT]
    assert ev   # (the confirmations stay in the record: the title now counts as P3-aware)
    d = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root))
    assert d["waiting"].get("input") == "treatment"
    old = json.loads(Path(h.root / "record.json").read_text(encoding="utf-8"))
    old["events"] = [e for e in old["events"] if (e["stage"], e["result"]) not in (makeinputs.EVENT, make.P3_AWARE_EVENT)]
    Path(h.root / "record.json").write_text(json.dumps(old), encoding="utf-8")
    d = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root))
    assert d["waiting"].get("input") is None and d["stage"] == "narration"   # legacy: its waits are as they were
    assert not (h.root / "make" / "inputs").exists()


def _to_first_input_wait(h):
    """What `start_before_p3` does up to the owner's G2 act, without stripping anything: G1 answered, then the first
    input wait, with no proposal file on disk yet."""
    for _ in range(6):
        row = h.step()
        if row["gate"] == "G1" and row["waiting_on"] == "owner":
            h.actors.owner("G1")
        elif row["gate"] == "G1" and row["waiting_on"] == "reviewer":
            h.actors.reviewer.write_factcheck()
        else:
            break
    shutil.rmtree(h.root / "make" / "inputs", ignore_errors=True)   # no proposal exists yet


def test_quote_only_then_record_cannot_skip_p3_confirms(tmp_path):
    """A title started by a P3-aware make stays P3-aware: `make --quote`, then the owner's `make-quote --record`, before
    any proposal exists, must not turn it into a pre-P3 title that skips the three confirmations."""
    h = Harness(tmp_path, SLUG)
    _to_first_input_wait(h)
    cfg = orchestrate.load_config(h.root)
    with mock.patch.object(make, "check_mode"):   # the mode guard is the harness's business, not this test's
        res = make.quote_only(h.root, h._spec(), h.langs, rates_path=h.rates, config=cfg, mode="dry_run")
    assert res["exit"] == 0
    h.actors._note("owner", "G2")
    read = h.actors._cli("make-quote", "--root", h.root, "--rates", h.rates, "--langs", ",".join(h.langs))
    import re
    sha = re.search(r"Quote sha256 ([0-9a-f]{64})", read).group(1)
    h.actors._cli("make-quote", "--root", h.root, "--rates", h.rates, "--langs", ",".join(h.langs), "--record",
                  "--sha", sha, "--by", OWNER, "--quote", "go (scripted)",
                  *(["--accept-incomplete"] if "INCOMPLETE" in read else []))
    assert [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.QUOTE_EVENT]
    d = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root))
    assert d["waiting"].get("input") == "treatment", d["waiting"]
    assert d["stage"] != "narration"


def test_pre_p3_title_keeps_old_waits(tmp_path):
    """The frozen P2 walk: a title whose record carries no marker (decided before P3) keeps P2's waits row for row, and
    a make or a quote-only run over it adds no marker, so it never becomes P3-aware by being looked at."""
    h = Harness(tmp_path, SLUG)
    rows = h.walk_before_p3()
    assert rows[-1]["gate"] == "G6" and not (h.root / "make" / "inputs").exists()
    assert not [e for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.P3_AWARE_EVENT]
