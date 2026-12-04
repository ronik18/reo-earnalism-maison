"""The critique advisory (proposal): story.critique_expectations reads make/critique/report.json. Advisory, waivable,
listed only when make/critique exists, passes only on a `met` report with no judged item not_run, changes nothing else."""
import copy
import json

from eav import rubric
from tests import _rubricfix as fx

IID = "story.critique_expectations"


def _write(root, doc):
    p = root / "make" / "critique" / "report.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc), encoding="utf-8")


def _report(verdict="met", stops="met", rounds=None):
    return {"schema": "eav.critique-report/1", "film": 1, "verdict": verdict, "stops": stops,
            "rounds": rounds if rounds is not None else [{"round": 1, "findings": [], "checks": [
                {"id": "judged:mood_fit", "status": "pass"}, {"id": "shot_length_band", "status": "pass"}]}]}


def _ready(tmp_path):
    root = tmp_path / "title"
    fx.build(root, mp4="meta", bible=fx.BIBLE)
    return root


def test_item_is_advisory_waivable_and_listed_only_with_a_critique_folder(tmp_path):
    doc = rubric.load()
    assert rubric.validate(doc) == []
    it = next(i for i in doc["items"] if i["id"] == IID)
    assert it["reads"] == "critique" and it["when"] == "critique" and it["blocking"] is False and it["waivable"] is True
    assert "proposal" in it["fix"]["text"]
    root = _ready(tmp_path)
    before = fx.evaluate(root)
    assert IID not in {i["id"] for i in before["items"]}
    (root / "make" / "critique").mkdir(parents=True)
    rep = fx.evaluate(root)
    assert fx.item(rep, IID)["status"] == "advisory"          # no report yet: never a pass, never a fail
    assert rep["verdict"] == before["verdict"] == "ready_for_owner"
    assert rep["dimensions"] == before["dimensions"]
    assert [i for i in rep["items"] if i["id"] != IID] == before["items"]   # no other item moved


def test_pass_only_on_met_with_no_judged_item_not_run(tmp_path):
    root = _ready(tmp_path)
    _write(root, _report())
    assert fx.item(fx.evaluate(root), IID)["status"] == "pass"
    held = _report(rounds=[{"round": 1, "findings": [], "checks": [{"id": "judged:mood_fit", "status": "not_run"}]}])
    _write(root, held)
    it = fx.item(fx.evaluate(root), IID)
    assert it["status"] == "advisory" and "judged:mood_fit" in it["measured"] and not it["blocking"]
    # an earlier round's not_run does not count once the last round answered it
    _write(root, _report(rounds=[{"round": 1, "checks": [{"id": "judged:mood_fit", "status": "not_run"}]},
                                 {"round": 2, "checks": [{"id": "judged:mood_fit", "status": "pass"}]}]))
    assert fx.item(fx.evaluate(root), IID)["status"] == "pass"


def test_open_stops_and_bad_reports_are_advice_never_a_block(tmp_path):
    root = _ready(tmp_path)
    for stop in ("round_limit", "no_progress", "over_reserve_or_cap", "needs_owner", "needs_root", "needs_operator"):
        _write(root, _report(verdict="open", stops=stop))
        rep = fx.evaluate(root)
        it = fx.item(rep, IID)
        assert it["status"] == "advisory" and stop in it["measured"], stop
        assert rep["verdict"] == "ready_for_owner" and rep["blocking_fails"] == []
    _write(root, _report(verdict="open", stops={"reason": "needs_root"}))
    assert "needs_root" in fx.item(fx.evaluate(root), IID)["measured"]
    p = root / "make" / "critique" / "report.json"
    for bad in ("not json", json.dumps({"schema": "other/1", "verdict": "met"}), json.dumps([1])):
        p.write_text(bad, encoding="utf-8")
        assert fx.item(fx.evaluate(root), IID)["status"] == "advisory"


def test_a_met_verdict_is_not_an_approval(tmp_path):
    root = _ready(tmp_path)
    _write(root, _report())
    rep = fx.evaluate(root)
    flat = json.dumps(rep)
    assert "approved" not in flat.replace("owner_approved", "") and fx.item(rep, IID)["blocking"] is False


def test_a_pack_may_tighten_it_never_loosen(tmp_path):
    doc = copy.deepcopy(rubric.load())
    doc["packs"] = {"fable@1": {IID: {"blocking": True}}}
    assert rubric.validate(doc) == []
    doc["packs"] = {"fable@1": {IID: {"blocking": False}}}
    assert any("only tighten" in e for e in rubric.validate(doc))
