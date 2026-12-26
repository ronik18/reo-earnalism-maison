"""makeinputs: the proposal files and the owner's make-confirm. A proposal is never a decision; only the owner's
sha-bound command records one. No network, no spend, no clock: fixtures and tmp_path copies only."""
import ast
import contextlib
import io
import json
import shutil
from pathlib import Path
from unittest import mock

import pytest

from eav import autocast, cli, record, eleven, make, makeinputs, makestate, scorearc, sources, stylepacks
from eav.record import Record

SOFTWARE = Path(__file__).resolve().parents[1]
FIX = Path(__file__).resolve().parent / "fixtures" / "stylepacks"
BY, WORDS = "the owner", "I have read it and I confirm it"
MOTHER = "The Mother"


def _json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _put(p, doc):
    Path(p).write_text(json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def _src_doc():
    blocks = sources.parse_markdown((FIX / "stub-text.md").read_text("utf-8"))
    units = [{"title": "u", "paragraphs": [{"kind": b["kind"], "text": b["text"]} for b in blocks]}]
    return sources.emit(units, kind="text", slug="stub", language="en", input_sha="0" * 64, clearance=None,
                        adapter={"id": "text"})


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "title"
    (r / "specs").mkdir(parents=True)
    for name, dest in (("plan.json", "plan.json"), ("record.json", "record.json"), ("source.json", "source.json"),
                       ("cast.json", "specs/cast.json")):
        shutil.copy(FIX / name, r / dest)
    doc = _json(r / "record.json")
    doc["schema"] = record.SCHEMA            # the shared fixture record predates the live schema name
    _put(r / "record.json", doc)
    return r


@pytest.fixture
def roster_path(tmp_path):
    p = tmp_path / "voices-elevenlabs.json"
    shutil.copy(FIX / "roster.json", p)
    return p


@pytest.fixture(autouse=True)
def _roster(roster_path):
    with mock.patch.object(eleven, "ROSTER", roster_path):
        yield


def rec(root):
    return Record.load(root)


def sha(root, slot):
    return makeinputs._step_sha(root, makeinputs.STEP[slot])


def propose_treatment_step(root):
    makeinputs.propose_treatment(root, _src_doc(), "text")
    makeinputs.propose_style_pack(root)


def confirm_treatment(root, **kw):
    return makeinputs.record_confirmation(rec(root), root, "treatment", sha(root, "treatment"), BY, WORDS, **kw)


def propose_cast(root, roster_path, pack="fable"):
    makeinputs.propose_cast(root, ["bn"], stylepacks.load(pack), roster_path)


def confirm_cast(root, **kw):
    return makeinputs.record_confirmation(rec(root), root, "cast", sha(root, "cast"), BY, WORDS, **kw)


def ready_cast(root, roster_path):
    propose_treatment_step(root)
    confirm_treatment(root)
    propose_cast(root, roster_path)


def no_rights(roster_path):
    roster = _json(roster_path)
    del roster["bn"]["female"][0]["rights"]
    _put(roster_path, roster)


def events(root):
    return [e for e in rec(root).data["events"] if (e["stage"], e["result"]) == makeinputs.EVENT]


# ------------------------------------------------------------------------------------------------ the binding
def test_confirmation_binds_proposal_sha(root, roster_path):
    ready_cast(root, roster_path)
    detail = confirm_cast(root)
    assert makeinputs.confirmation(rec(root), root, "cast")["proposal_sha256"] == detail["proposal_sha256"] == sha(root, "cast")
    doc = _json(makeinputs.path(root, "cast"))
    doc["reasons"] = doc["reasons"] + ["a later edit"]
    makeinputs.write_proposal(root, "cast", doc)
    assert sha(root, "cast") != detail["proposal_sha256"]
    assert makeinputs.confirmation(rec(root), root, "cast") is None
    assert makeinputs.resolved(rec(root), root, "cast") is None


def test_edited_proposal_reopens(root, roster_path):
    ready_cast(root, roster_path)
    confirm_cast(root)
    p = makeinputs.path(root, "cast")
    p.write_bytes(p.read_bytes().replace(b"proposal", b"propasal", 1))     # one byte
    assert makeinputs.confirmation(rec(root), root, "cast") is None


def test_confirmation_is_the_latest_one_matching_the_current_file(root, roster_path):
    ready_cast(root, roster_path)
    first = confirm_cast(root)
    doc = _json(makeinputs.path(root, "cast"))
    doc["reasons"] = ["edited"]
    makeinputs.write_proposal(root, "cast", doc)
    assert makeinputs.confirmation(rec(root), root, "cast") is None
    doc["reasons"] = autocast.propose(root, ["bn"], stylepacks.load("fable"), roster_path)["reasons"]
    makeinputs.write_proposal(root, "cast", doc)         # back to the bytes the owner read
    assert makeinputs.confirmation(rec(root), root, "cast")["proposal_sha256"] == first["proposal_sha256"]


def test_single_confirm_binds_treatment_and_style_pack(root):
    propose_treatment_step(root)
    detail = confirm_treatment(root)
    assert len(events(root)) == 1                        # one owner approval, one event
    assert detail["proposal_sha256"] == makeinputs.read_proposal(root, "treatment")[1]
    assert detail["style_pack_sha256"] == makeinputs.read_proposal(root, "style_pack")[1]
    assert detail["pack"] == "fable" and detail["pack_sha256"] == stylepacks.sha256("fable")
    for slot in ("treatment", "style_pack"):
        assert makeinputs.confirmation(rec(root), root, slot) is not None
    assert makeinputs.resolved(rec(root), root, "style_pack")["pack"] == "fable"
    # either proposal changing reopens both
    sdoc = _json(makeinputs.path(root, "style_pack"))
    sdoc["reasons"] = ["edited"]
    makeinputs.write_proposal(root, "style_pack", sdoc)
    assert [makeinputs.confirmation(rec(root), root, s_) for s_ in ("treatment", "style_pack")] == [None, None]


def test_changed_treatment_reopens_the_one_confirm(root):
    propose_treatment_step(root)
    confirm_treatment(root)
    tdoc = _json(makeinputs.path(root, "treatment"))
    tdoc["reasons"] = ["edited"]
    makeinputs.write_proposal(root, "treatment", tdoc)
    assert [makeinputs.confirmation(rec(root), root, s) for s in ("treatment", "style_pack")] == [None, None]


def test_changed_pack_file_reopens(root, tmp_path):
    packs = tmp_path / "packs"
    shutil.copytree(stylepacks.DIR, packs)
    makeinputs.propose_treatment(root, _src_doc(), "text", packs)
    makeinputs.propose_style_pack(root, packs)
    sha_ = makeinputs._step_sha(root, "treatment")
    makeinputs.record_confirmation(rec(root), root, "treatment", sha_, BY, WORDS, packs_dir=packs)
    assert makeinputs.confirmation(rec(root), root, "style_pack", packs) is not None
    f = packs / "fable.json"
    f.write_bytes(f.read_bytes() + b"\n")
    assert makeinputs.confirmation(rec(root), root, "style_pack", packs) is None


def test_a_confirmation_never_comes_from_the_state_file(root):
    propose_treatment_step(root)
    state = makestate.new("s", "e", "dry_run", {"kind": "maison_export", "adapter": None}, [{"lang": "en"}])
    makestate.write(root, state)
    makestate.set_input(root, "treatment", makeinputs.path(root, "treatment"), makestate.INPUT_SCHEMAS["treatment"], "1",
                        status="confirmed")
    makestate.set_input(root, "style_pack", makeinputs.path(root, "style_pack"), makestate.INPUT_SCHEMAS["style_pack"],
                        "1", status="confirmed")
    assert makeinputs.confirmation(rec(root), root, "treatment") is None


# ------------------------------------------------------------------------------------------------ refusals
@pytest.mark.parametrize("bad", ["wrong-sha", "", "  "])
def test_record_refuses_wrong_sha(root, roster_path, bad):
    ready_cast(root, roster_path)
    with pytest.raises(ValueError):
        makeinputs.record_confirmation(rec(root), root, "cast", bad, BY, WORDS)
    assert len(events(root)) == 1          # only the treatment confirmation


@pytest.mark.parametrize("by,quote", [("", WORDS), (BY, ""), ("  ", WORDS), (BY, "  "),
                                      (BY, "DRAFT_PENDING_OWNER_APPROVAL"), ("DRAFT", WORDS),
                                      (BY, "text DRAFT text")])
def test_record_refuses_empty_or_draft_words(root, roster_path, by, quote):
    ready_cast(root, roster_path)
    with pytest.raises(ValueError):
        makeinputs.record_confirmation(rec(root), root, "cast", sha(root, "cast"), by, quote)
    assert len(events(root)) == 1
    assert makeinputs.confirmation(rec(root), root, "cast") is None


def test_record_refuses_a_stale_sha_after_the_proposal_changed(root, roster_path):
    ready_cast(root, roster_path)
    read = sha(root, "cast")
    doc = _json(makeinputs.path(root, "cast"))
    doc["reasons"] = ["changed after the owner read it"]
    makeinputs.write_proposal(root, "cast", doc)
    with pytest.raises(ValueError, match="changed since it was read"):
        makeinputs.record_confirmation(rec(root), root, "cast", read, BY, WORDS)


def test_treatment_step_refuses_a_sha_of_one_file_only(root):
    propose_treatment_step(root)
    only = makeinputs.read_proposal(root, "treatment")[1]       # the treatment file's sha is not the step's sha
    with pytest.raises(ValueError, match="changed since it was read"):
        makeinputs.record_confirmation(rec(root), root, "treatment", only, BY, WORDS)
    assert events(root) == []


def test_steps_follow_the_confirm_order(root, roster_path):
    propose_treatment_step(root)
    propose_cast(root, roster_path)
    with pytest.raises(ValueError, match="confirm the treatment\\+style_pack first"):
        confirm_cast(root)
    confirm_treatment(root)
    propose_cast(root, roster_path)
    plan = _json(root / "plan.json")
    arc = scorearc.propose(root, stylepacks.load("fable"), plan, None, "ed1")
    makeinputs.write_proposal(root, "score_arc", arc)
    with pytest.raises(ValueError, match="confirm the cast first"):
        makeinputs.record_confirmation(rec(root), root, "score_arc", sha(root, "score_arc"), BY, WORDS)


def test_no_proposal_to_confirm(root):
    with pytest.raises(ValueError, match="no treatment\\+style_pack proposal"):
        makeinputs.record_confirmation(rec(root), root, "treatment", "a" * 64, BY, WORDS)


# ------------------------------------------------------------------------------------------------ choose
def null_treatment(root):
    makeinputs.propose_treatment(root, _src_doc(), "text")
    doc = _json(makeinputs.path(root, "treatment"))
    doc["proposed"]["pack"], doc["proposed"]["genre"] = None, None
    makeinputs.write_proposal(root, "treatment", doc)
    makeinputs.propose_style_pack(root)


def test_null_treatment_needs_choose(root):
    null_treatment(root)
    assert _json(makeinputs.path(root, "style_pack"))["proposed"]["pack"] is None
    with pytest.raises(ValueError, match="--choose"):
        confirm_treatment(root)
    assert events(root) == []
    d = confirm_treatment(root, choose="history")
    assert d["chosen"] == "history" and d["pack"] == "history"
    assert makeinputs.resolved(rec(root), root, "treatment")["pack"] == "history"
    assert makeinputs.resolved(rec(root), root, "style_pack")["pack"] == "history"
    assert makeinputs.resolved(rec(root), root, "style_pack")["definition"] == stylepacks.load("history")


def test_choose_unknown_pack_refused(root):
    null_treatment(root)
    with pytest.raises(ValueError, match="not a style pack"):
        confirm_treatment(root, choose="no-such-pack")
    with pytest.raises(ValueError):
        makeinputs.parse_choose("style_pack", "history", None)
    assert events(root) == []


def test_owner_may_override_a_proposed_pack(root):
    propose_treatment_step(root)
    d = confirm_treatment(root, choose="history")
    assert d["chosen"] == "history" and makeinputs.resolved(rec(root), root, "treatment")["pack"] == "history"


def test_choose_unknown_voice_refused(root, roster_path):
    no_rights(roster_path)
    ready_cast(root, roster_path)
    with pytest.raises(ValueError, match="roster") as e:
        confirm_cast(root, choose=f"{MOTHER}=male-9")
    assert "male-9" in str(e.value)
    with pytest.raises(ValueError, match="roster"):                  # a voice without a rights note is not eligible either
        confirm_cast(root, choose=f"{MOTHER}=female-1")
    with pytest.raises(ValueError, match="does not lack"):
        confirm_cast(root, choose="Nobody=male-1")
    assert len(events(root)) == 1


def test_incomplete_cast_refused(root, roster_path):
    no_rights(roster_path)
    ready_cast(root, roster_path)
    assert _json(makeinputs.path(root, "cast"))["complete"] is False
    with pytest.raises(ValueError) as e:
        confirm_cast(root)
    assert MOTHER in str(e.value) and "rights" in str(e.value) and "--choose" in str(e.value)
    assert makeinputs.confirmation(rec(root), root, "cast") is None


def test_choose_fills_the_missing_speaker_with_an_eligible_voice(root, roster_path):
    no_rights(roster_path)
    ready_cast(root, roster_path)
    d = confirm_cast(root, choose=f"{MOTHER}=male-1")
    voice = d["chosen"]["bn"][MOTHER]
    eligible = {e["label"]: e for e in autocast.eligible(_json(roster_path), "bn")}
    assert voice["label"] == "male-1" and voice["voice_id"] == eligible["male-1"]["voice_id"]
    whole = makeinputs.resolved_doc(rec(root), root, "cast")
    assert whole["complete"] is True and whole["missing"] == []
    assert whole["proposed"]["bn"]["speakers"][MOTHER]["voice_id"] == voice["voice_id"]
    assert makeinputs.resolved(rec(root), root, "cast")["bn"]["speakers"][MOTHER]["label"] == "male-1"
    # the file on disk is still the proposal: the owner's pick lives in the event only
    assert _json(makeinputs.path(root, "cast"))["decision"] is None


def test_owner_can_still_choose_a_voice_for_an_elder_speaker(root, roster_path):
    roster = _json(roster_path)
    roster["bn"]["male"][1]["traits"]["age"] = "adult"        # no elder voice: the proposal refuses The Elder
    _put(roster_path, roster)
    ready_cast(root, roster_path)
    doc = _json(makeinputs.path(root, "cast"))
    assert doc["proposed"]["bn"]["speakers"]["The Elder"]["why"] == "no qualifying voice: age elder"
    d = confirm_cast(root, choose="The Elder=male-3")        # male-3 is a young voice: the owner's explicit choice
    assert d["chosen"]["bn"]["The Elder"]["label"] == "male-3"
    whole = makeinputs.resolved_doc(rec(root), root, "cast")
    assert whole["complete"] is True
    assert whole["proposed"]["bn"]["speakers"]["The Elder"]["label"] == "male-3"
    assert _json(makeinputs.path(root, "cast"))["proposed"]["bn"]["speakers"]["The Elder"]["voice_id"] is None


def test_choose_on_a_complete_cast_is_refused(root, roster_path):
    ready_cast(root, roster_path)
    with pytest.raises(ValueError, match="complete"):
        confirm_cast(root, choose=f"{MOTHER}=female-1")


def test_roster_change_refuses_the_confirm(root, roster_path):
    ready_cast(root, roster_path)
    roster = _json(roster_path)
    roster["bn"]["male"][0]["voice_name"] = "renamed"
    _put(roster_path, roster)
    with pytest.raises(ValueError, match="another roster"):
        confirm_cast(root)


def test_cast_made_for_another_pack_is_refused(root, roster_path):
    propose_treatment_step(root)
    confirm_treatment(root)
    propose_cast(root, roster_path, pack="history")
    with pytest.raises(ValueError, match="another style pack"):
        confirm_cast(root)


def test_existing_cast_is_confirmed_unchanged(root, roster_path):
    shutil.copy(FIX / "cast-voices.frozen.json", root / "specs" / "cast-voices.json")
    ready_cast(root, roster_path)
    doc = _json(makeinputs.path(root, "cast"))
    assert doc["status"] == "proposal" and doc["proposed"]["source"] == "existing" and doc["complete"] is True
    confirm_cast(root)
    assert makeinputs.resolved(rec(root), root, "cast")["source"] == "existing"
    (root / "specs" / "cast-voices.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="changed since it was proposed"):
        confirm_cast(root)


def test_score_arc_confirm_and_route_choice(root, roster_path):
    ready_cast(root, roster_path)
    confirm_cast(root)
    plan = _json(root / "plan.json")
    cast = eleven._cast(root, rec(root).data, plan)[0]       # the cast file the proposer binds (make._proposal_for)
    arc = scorearc.propose(root, stylepacks.load("fable"), plan, cast, "ed1")
    makeinputs.write_proposal(root, "score_arc", arc)
    with pytest.raises(ValueError, match="not a score route"):
        makeinputs.record_confirmation(rec(root), root, "score_arc", sha(root, "score_arc"), BY, WORDS, choose="suno")
    d = makeinputs.record_confirmation(rec(root), root, "score_arc", sha(root, "score_arc"), BY, WORDS, choose="ace-step")
    assert d["chosen"] == "ace-step"
    assert makeinputs.resolved(rec(root), root, "score_arc")["route"] == "ace-step"
    assert makeinputs.resolved(rec(root), root, "score_arc")["motif"] == arc["motif"]
    assert _json(makeinputs.path(root, "score_arc"))["route"] == arc["route"]


def test_score_arc_made_for_another_pack_is_refused(root, roster_path):
    ready_cast(root, roster_path)
    confirm_cast(root)
    arc = scorearc.propose(root, stylepacks.load("history"), _json(root / "plan.json"), None, "ed1")
    makeinputs.write_proposal(root, "score_arc", arc)
    with pytest.raises(ValueError, match="another style pack"):
        makeinputs.record_confirmation(rec(root), root, "score_arc", sha(root, "score_arc"), BY, WORDS)


# ------------------------------------------------------------------------------------------------ write_proposal
@pytest.mark.parametrize("patch", [{"decision": "yes"}, {"status": "confirmed"}, {"by": "owner"}, {"quote": "q"},
                                   {"approved": True}, {"schema": "eav.cast-proposal/1"}])
def test_write_proposal_refuses_a_decision(root, patch):
    makeinputs.propose_treatment(root, _src_doc(), "text")
    doc = _json(makeinputs.path(root, "treatment")) | patch
    before = makeinputs.path(root, "treatment").read_bytes()
    with pytest.raises(ValueError):
        makeinputs.write_proposal(root, "treatment", doc)
    assert makeinputs.path(root, "treatment").read_bytes() == before


def test_write_proposal_is_idempotent_and_enters_the_slot_as_proposed(root):
    state = makestate.new("s", "e", "dry_run", {"kind": "maison_export", "adapter": None}, [{"lang": "en"}])
    makestate.write(root, state)
    makeinputs.propose_treatment(root, _src_doc(), "text")
    p = makeinputs.path(root, "treatment")
    ns = p.stat().st_mtime_ns
    makeinputs.propose_treatment(root, _src_doc(), "text")
    assert p.stat().st_mtime_ns == ns
    slot = makestate.load(root)["inputs"]["treatment"]
    assert slot["status"] == "proposed" and slot["sha256"] == makeinputs.read_proposal(root, "treatment")[1]


def test_status_is_confirmed_only_by_make_confirm(root, roster_path):
    state = makestate.new("s", "e", "dry_run", {"kind": "maison_export", "adapter": None}, [{"lang": "en"}])
    makestate.write(root, state)
    propose_treatment_step(root)
    assert {makestate.load(root)["inputs"][s]["status"] for s in ("treatment", "style_pack")} == {"proposed"}
    confirm_treatment(root)
    assert {makestate.load(root)["inputs"][s]["status"] for s in ("treatment", "style_pack")} == {"confirmed"}
    tdoc = _json(makeinputs.path(root, "treatment"))
    tdoc["reasons"] = ["edited"]
    makeinputs.write_proposal(root, "treatment", tdoc)         # a changed proposal is proposed again
    assert makestate.load(root)["inputs"]["treatment"]["status"] == "proposed"


def test_refused_confirmation_leaves_the_state_proposed(root):
    state = makestate.new("s", "e", "dry_run", {"kind": "maison_export", "adapter": None}, [{"lang": "en"}])
    makestate.write(root, state)
    null_treatment(root)
    with pytest.raises(ValueError):
        confirm_treatment(root)
    assert {makestate.load(root)["inputs"][s]["status"] for s in ("treatment", "style_pack")} == {"proposed"}


# ------------------------------------------------------------------------------------------------ who may write
def _call_strings(node):
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def test_only_makeinputs_writes_input_confirmed():
    hits = []
    for f in sorted((SOFTWARE / "eav").glob("*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        parents = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "event"):
                continue
            args = [a for a in node.args] + [k.value for k in node.keywords]
            names = {n.attr if isinstance(n, ast.Attribute) else n.id for a in args for n in ast.walk(a)
                     if isinstance(n, (ast.Attribute, ast.Name))}
            strings = {s for a in args for s in _call_strings(a)}
            if "input_confirmed" in strings or (f.name != "makeinputs.py" and "EVENT" in names
                                                and any(isinstance(n, ast.Attribute) and n.attr == "EVENT"
                                                        and getattr(n.value, "id", "") == "makeinputs"
                                                        for a in args for n in ast.walk(a))) \
                    or (f.name == "makeinputs.py" and "EVENT" in names):
                fn = node
                while fn in parents and not isinstance(fn, ast.FunctionDef):
                    fn = parents[fn]
                hits.append((f.name, getattr(fn, "name", None)))
    assert hits == [("makeinputs.py", "record_confirmation")], hits
    for f in (SOFTWARE / "eav").glob("*.py"):       # the event name is written nowhere else, not even as a literal
        if f.name != "makeinputs.py":
            assert "input_confirmed" not in f.read_text(encoding="utf-8"), f.name


def test_make_never_runs_make_confirm_or_choose():
    for argv in (["make-confirm", "--root", "R", "--slot", "cast"],
                 ["make-confirm", "--root", "R", "--slot", "cast", "--record"]):
        with pytest.raises(ValueError):
            make.check_argv(argv)
    for bad in (["plan", "--choose", "x"], ["plan", "--choose=history"], ["init", "--choos", "x"]):
        with pytest.raises(ValueError):
            make.check_argv(bad)
    assert "make-confirm" in make.MAKE_REFUSED and "--choose" in make.MAKE_REFUSED
    assert "make-confirm" not in make.MAKE_ALLOWED and make.MAKE_REFUSED[-2:] == ("--record", "--quote")
    src = (SOFTWARE / "eav" / "make.py").read_text(encoding="utf-8")
    assert "record_confirmation" not in src


def test_the_proposal_writers_hold_no_owner_word():
    src = (SOFTWARE / "eav" / "makeinputs.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    writes = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "event"]
    assert len(writes) == 1


# ------------------------------------------------------------------------------------------------ the command
def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


def test_cli_print_is_read_only(root, roster_path):
    ready_cast(root, roster_path)
    before = snapshot(root)
    code, out = run("make-confirm", "--root", root, "--slot", "cast")
    assert code == 0, out
    nexts = [ln for ln in out.splitlines() if ln.startswith("Next:")]
    assert len(nexts) == 1 and f"--slot cast --record --sha {sha(root, 'cast')}" in nexts[0], out
    assert "--independent-review" in nexts[0] and "--quote" not in nexts[0] and "--choose" not in nexts[0]
    assert snapshot(root) == before


def test_cli_treatment_step_prints_both_proposals_and_one_sha(root):
    propose_treatment_step(root)
    before = snapshot(root)
    code, out = run("make-confirm", "--root", root, "--slot", "treatment+style_pack")
    assert code == 0, out
    nexts = [ln for ln in out.splitlines() if ln.startswith("Next:")]
    step = sha(root, "treatment")
    assert len(nexts) == 1 and f"--slot treatment+style_pack --record --sha {step}" in nexts[0]
    for slot in ("treatment", "style_pack"):
        assert makeinputs.read_proposal(root, slot)[1] in out
    assert snapshot(root) == before


def test_cli_names_choose_when_the_owner_must_pick(root):
    null_treatment(root)
    code, out = run("make-confirm", "--root", root, "--slot", "treatment")
    assert code == 0 and "--choose <" in out


@pytest.mark.parametrize("flags", [("--by", "x"), ("--quote", "x"), ("--sha", "a" * 64), ("--choose", "history")])
def test_cli_record_flags_need_record(root, roster_path, flags):
    ready_cast(root, roster_path)
    before = snapshot(root)
    code, out = run("make-confirm", "--root", root, "--slot", "cast", *flags)
    assert code == 2 and "--record" in out
    assert snapshot(root) == before


def test_cli_record_needs_sha_by_and_quote(root, roster_path):
    ready_cast(root, roster_path)
    s = sha(root, "cast")
    for extra in (("--by", BY, "--quote", WORDS), ("--sha", s, "--quote", WORDS), ("--sha", s, "--by", BY)):
        code, out = run("make-confirm", "--root", root, "--slot", "cast", "--record", *extra)
        assert code == 2 and "--sha" in out, out
    assert len(events(root)) == 1


def test_cli_record_wrong_sha_refused(root, roster_path):
    ready_cast(root, roster_path)
    code, out = run("make-confirm", "--root", root, "--slot", "cast", "--record", "--sha", "b" * 64, "--by", BY,
                    "--quote", WORDS)
    assert code == 2 and "STOP" in out and len(events(root)) == 1


def test_cli_record_end_to_end(root, roster_path):
    propose_treatment_step(root)
    code, out = run("make-confirm", "--root", root, "--slot", "treatment+style_pack", "--record", "--sha",
                    sha(root, "treatment"), "--by", BY, "--quote", WORDS)
    assert code == 0, out
    assert len([ln for ln in out.splitlines() if ln.startswith("Next:")]) == 1
    e = events(root)
    assert len(e) == 1 and e[0]["detail"]["by"] == BY and e[0]["detail"]["quote"] == WORDS
    assert makeinputs.confirmation(rec(root), root, "style_pack") is not None


def test_cli_no_proposal_yet(root):
    code, out = run("make-confirm", "--root", root, "--slot", "cast")
    assert code == 2 and "no cast proposal" in out


# ------------------------------------------------------------------------------------------------ a confirmation is bound to everything its proposal was
def _confirmed_chain(root, roster_path):
    """treatment+style pack, cast and score arc all proposed from the current inputs and confirmed."""
    ready_cast(root, roster_path)
    confirm_cast(root)
    arc = make._proposal_for(root, "score_arc", rec(root), ["bn"])
    makeinputs.write_proposal(root, "score_arc", arc)
    makeinputs.record_confirmation(rec(root), root, "score_arc", sha(root, "score_arc"), BY, WORDS)
    for slot in ("treatment", "style_pack", "cast", "score_arc"):
        assert makeinputs.confirmation(rec(root), root, slot) is not None, slot


def _confirm_other_pack(root, pack):
    """The owner re-confirms the treatment step with another style pack (--choose), proposals unchanged."""
    makeinputs.record_confirmation(rec(root), root, "treatment", sha(root, "treatment"), BY, WORDS, choose=pack)


def test_unchanged_inputs_keep_confirmations(root, roster_path):
    _confirmed_chain(root, roster_path)
    again = rec(root)
    assert [makeinputs.confirmation(again, root, s) is not None for s in makeinputs.FILES] == [True] * 4
    assert makeinputs.binding_changes(again, root, "cast") == []
    assert makeinputs.binding_changes(again, root, "score_arc") == []


def test_reconfirming_pack_invalidates_cast_and_arc_confirmations(root, roster_path):
    _confirmed_chain(root, roster_path)
    other = next(p for p in stylepacks.ids() if p != "fable")
    _confirm_other_pack(root, other)
    now = rec(root)
    assert makeinputs.confirmation(now, root, "treatment") is not None
    assert makeinputs.confirmation(now, root, "cast") is None
    assert makeinputs.confirmation(now, root, "score_arc") is None
    for slot in ("cast", "score_arc"):
        with pytest.raises(makeinputs.Unconfirmed, match="style_pack") as e:
            makeinputs.require(now, root, slot)
        assert "make-confirm" in e.value.command and f"--slot {makeinputs.STEP_ARG[slot]}" in e.value.command


def test_plan_change_invalidates_confirmations(root, roster_path):
    _confirmed_chain(root, roster_path)
    plan = _json(root / "plan.json")
    plan["a_plan_change"] = True
    _put(root / "plan.json", plan)
    now = rec(root)
    assert makeinputs.confirmation(now, root, "cast") is None
    assert makeinputs.confirmation(now, root, "score_arc") is None
    with pytest.raises(makeinputs.Unconfirmed, match="plan"):
        makeinputs.require(now, root, "score_arc")


def test_cast_file_edit_invalidates_arc_confirmation(root, roster_path):
    _confirmed_chain(root, roster_path)
    cast = _json(root / "specs" / "cast.json")
    cast["an_edit"] = "x"
    _put(root / "specs" / "cast.json", cast)
    now = rec(root)
    assert makeinputs.confirmation(now, root, "score_arc") is None
    assert makeinputs.confirmation(now, root, "cast") is None
    assert "cast" in makeinputs.binding_changes(now, root, "score_arc")
