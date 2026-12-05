"""The growth engine's rubric advisories (proposal): retention, packaging, benchmark. Advisory, never blocking, never
moving a dimension score down, existing items unchanged, and a pack may still only tighten them."""
import copy
import hashlib

from PIL import Image

from eav import packaging, retention, rubric
from tests import _rubricfix as fx
from tests.test_retention import good_input, plans

GROWTH = {"picture.packaging": "packaging", "story.rehook_spacing": "retention", "story.chapter_cards": "retention",
          "story.benchmark": "benchmark"}


def test_items_are_advisory_waivable_and_by_reference():
    doc = rubric.load()
    assert rubric.validate(doc) == []
    by_id = {i["id"]: i for i in doc["items"]}
    for iid, reads in GROWTH.items():
        assert by_id[iid]["reads"] == reads and by_id[iid]["blocking"] is False and by_id[iid]["waivable"] is True
        assert "proposal" in by_id[iid]["fix"]["text"]
    assert by_id["story.rehook_spacing"]["max"] == "retention.REHOOK_MAX_S"
    assert by_id["story.chapter_cards"]["range"] == "retention.CHAPTER_S"
    assert rubric.resolve_ref("retention.REHOOK_MAX_S") == retention.REHOOK_MAX_S
    assert rubric.resolve_ref("retention.CHAPTER_S") == retention.CHAPTER_S
    # the earlier items are unchanged in kind: still 18 of them, 17 blocking, the label items never waivable
    old = [i for i in doc["items"] if i["id"] not in GROWTH and i.get("when") != "critique"]
    assert len(old) == 18 and sum(i["blocking"] for i in old) == 17
    assert all(by_id[i]["when"] == "growth" for i in GROWTH)
    assert all(i["waivable"] is False for i in old if i["dimension"] == "label")


def test_a_pack_may_tighten_a_growth_item_never_loosen():
    doc = copy.deepcopy(rubric.load())
    doc["packs"] = {"fable@1": {"story.rehook_spacing": {"blocking": True}}}
    assert rubric.validate(doc) == []
    doc["packs"] = {"fable@1": {"story.rehook_spacing": {"blocking": False}}}
    assert any("only tighten" in e for e in rubric.validate(doc))


def test_only_a_growth_title_gets_the_items(tmp_path):
    root = tmp_path / "title"
    fx.build(root, mp4="meta", bible=fx.BIBLE)
    before = fx.evaluate(root)
    assert not {i["id"] for i in before["items"]} & set(GROWTH)   # every other title's report is unchanged
    (root / "make" / "season").mkdir(parents=True)
    rep = fx.evaluate(root)
    for iid in GROWTH:
        assert fx.item(rep, iid)["status"] == "advisory", iid
    assert rep["verdict"] == before["verdict"] == "ready_for_owner"
    assert rep["dimensions"] == before["dimensions"]
    assert rep["dimensions"]["story"]["score"] == 100 and rep["dimensions"]["picture"]["score"] == 100


def test_growth_items_read_the_artifacts(tmp_path):
    root = tmp_path / "title"
    fx.build(root, mp4="meta", bible=fx.BIBLE)
    retention.write(root, retention.plan(good_input(), plans()))
    still = root / "still.png"
    Image.new("RGB", (64, 36), (90, 60, 40)).save(still)
    doc = packaging.build(1, "en", "The Selfish Giant", "This giant built a wall against children.", [still],
                          subjects=["the giant"])
    _, sha = packaging.write(root, doc)
    packaging.record_pick(root, 1, title=1, thumbnail_n=1, by="Owner", quote="this one", options_sha256=sha)
    rep = fx.evaluate(root)
    assert fx.item(rep, "story.rehook_spacing")["status"] == "pass"
    assert fx.item(rep, "story.chapter_cards")["status"] == "pass"
    assert fx.item(rep, "picture.packaging")["status"] == "pass"
    bench = fx.item(rep, "story.benchmark")
    # this fixture has no shot plans or scene mixes, so parallax_depth and ambience_bed cannot be measured:
    # a target not measured is never a pass
    assert bench["status"] == "advisory" and "8 of 10" in bench["measured"] and "not proven" in bench["measured"]
    # a failing retention plan is advice, never a block
    retention.write(root, retention.plan(good_input(beats=[]), plans()))
    rep = fx.evaluate(root)
    it = fx.item(rep, "story.rehook_spacing")
    assert it["status"] == "advisory" and "flagged" in it["measured"] and not it["blocking"]
    assert fx.item(rep, "story.benchmark")["status"] == "advisory"   # its rehook target now fails: advice only
    assert rep["verdict"] == "ready_for_owner"
    (root / "make" / "packaging" / "film-01" / "pick.json").unlink()
    assert fx.item(fx.evaluate(root), "picture.packaging")["status"] == "advisory"   # no owner pick: never a pass


def test_the_rubric_file_sha_moves_with_the_items():
    assert rubric.sha256() == hashlib.sha256(rubric.PATH.read_bytes()).hexdigest()
