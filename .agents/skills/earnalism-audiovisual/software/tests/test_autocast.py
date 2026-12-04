"""Auto-cast: roster voices by gender, age and role; only with a rights note; a proposal the owner confirms.

No network, no credits, no clock. The roster, plan and cast are a fixture (tests/fixtures/stylepacks)."""
import ast
import copy
import hashlib
import json
import shutil
from pathlib import Path
from unittest import mock

import pytest

from eav import autocast, eleven, stylepacks

SOFTWARE = Path(__file__).resolve().parents[1]
FIX = Path(__file__).resolve().parent / "fixtures" / "stylepacks"
LABEL = "AI translation"


def _json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _put(p, doc):
    Path(p).write_text(json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


@pytest.fixture
def pack():
    return stylepacks.load("fable")


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "title"
    (r / "specs").mkdir(parents=True)
    for name, dest in (("plan.json", "plan.json"), ("record.json", "record.json"), ("source.json", "source.json"),
                       ("cast.json", "specs/cast.json")):
        shutil.copy(FIX / name, r / dest)
    return r


@pytest.fixture
def roster_path(tmp_path):
    p = tmp_path / "voices-elevenlabs.json"
    shutil.copy(FIX / "roster.json", p)
    return p


@pytest.fixture(autouse=True)
def fixture_roster(roster_path):
    with mock.patch.object(eleven, "ROSTER", roster_path):
        yield


def _roster(roster_path):
    return _json(roster_path)


def _label_of(p, who, lang="bn"):
    return p["proposed"][lang]["speakers"][who]["label"]


def test_only_roster_voices_are_proposed(root, pack, roster_path):
    p = autocast.propose(root, ["bn", "en"], pack, roster_path)
    ids = set()
    for block in p["proposed"].values():
        ids.add(block["narrator"]["voice_id"])
        ids |= {v["voice_id"] for v in block["speakers"].values()}
    roster = _roster(roster_path)
    known = {v["voice_id"] for lang in ("bn", "en") for k in ("male", "female") for v in roster[lang][k]}
    known |= {roster[lang]["narrator"]["voice_id"] for lang in ("bn", "en")}
    assert ids and ids <= known
    assert p["bound"]["roster"] == hashlib.sha256(Path(roster_path).read_bytes()).hexdigest()
    assert p["status"] == "proposal" and p["decision"] is None and p["complete"] is True
    for block in p["proposed"].values():       # every proposed voice carries its rights note
        for v in [block["narrator"], *block["speakers"].values()]:
            assert set(v["rights"]) == set(eleven.RIGHTS_KEYS)


def test_voice_without_rights_never_proposed(root, pack, roster_path):
    p = autocast.propose(root, ["bn"], pack, roster_path)
    no_rights = _roster(roster_path)["bn"]["female"][1]["voice_id"]
    assert no_rights not in {v["voice_id"] for v in p["proposed"]["bn"]["speakers"].values()}
    assert no_rights not in {e["voice_id"] for e in autocast.eligible(_roster(roster_path), "bn")}
    roster = _roster(roster_path)           # the only female voice has no rights note
    del roster["bn"]["female"][0]["rights"]
    _put(roster_path, roster)
    p = autocast.propose(root, ["bn"], pack, roster_path)
    assert p["complete"] is False
    mother = p["proposed"]["bn"]["speakers"]["The Mother"]
    assert mother["voice_id"] is None and mother["why"].startswith("no qualifying voice: ")
    assert "female-1" in mother["why"] and "rights" in mother["why"]
    assert any(m["speaker"] == "The Mother" and "rights" in m["missing"] for m in p["missing"])


def test_roster_without_any_rights_proposes_nothing(root, pack, roster_path):
    roster = _roster(roster_path)
    for lang in ("bn", "en"):
        for v in [roster[lang]["narrator"], *roster[lang]["male"], *roster[lang]["female"]]:
            v.pop("rights", None)
    _put(roster_path, roster)
    p = autocast.propose(root, ["bn", "en"], pack, roster_path)
    assert p["complete"] is False
    assert all(v["voice_id"] is None for b in p["proposed"].values() for v in [b["narrator"], *b["speakers"].values()])
    assert autocast.eligible(roster, "bn") == []


def test_unknown_or_malformed_voice_id_not_eligible(roster_path):
    roster = _roster(roster_path)
    roster["bn"]["male"][0]["voice_id"] = "x"
    assert "male-1" not in {e["label"] for e in autocast.eligible(roster, "bn")}


def test_character_voice_needs_its_age(root, pack, roster_path):
    roster = _roster(roster_path)
    del roster["bn"]["female"][0]["traits"]
    _put(roster_path, roster)
    p = autocast.propose(root, ["bn"], pack, roster_path)
    assert p["complete"] is False and "traits.age" in p["proposed"]["bn"]["speakers"]["The Mother"]["why"]


def test_age_and_role_drive_the_choice(root, pack, roster_path):
    p = autocast.propose(root, ["bn"], pack, roster_path)
    assert _label_of(p, "The Elder") == "male-2"        # elder mentor: the elder voice (the pack has no mentor role)
    assert _label_of(p, "The Boy") == "male-3"          # a child takes the young voice
    assert _label_of(p, "The Rival") == "male-1"        # adult antagonist: sly, low
    assert _label_of(p, "The Mother") == "female-1"
    other = copy.deepcopy(pack)
    other["voices"]["roles"]["antagonist"] = ["bright"]
    q = autocast.propose(root, ["bn"], other, roster_path)
    assert _label_of(q, "The Rival") == "male-4"
    assert q["bound"]["style_pack"] != p["bound"]["style_pack"]


def _no_elder_roster(roster_path):
    roster = _roster(roster_path)
    roster["bn"]["male"][1]["traits"]["age"] = "adult"        # male-2 was the only elder voice
    _put(roster_path, roster)


def test_elder_character_without_elder_voice_gets_no_qualifying_voice(root, pack, roster_path):
    _no_elder_roster(roster_path)
    p = autocast.propose(root, ["bn"], pack, roster_path)
    elder = p["proposed"]["bn"]["speakers"]["The Elder"]
    assert elder["voice_id"] is None and elder["label"] is None and elder["rights"] is None
    assert elder["why"] == "no qualifying voice: age elder"
    assert p["complete"] is False
    assert {"lang": "bn", "speaker": "The Elder", "gender": "male", "missing": "age elder"} in p["missing"]
    assert "bn The Elder: no qualifying voice: age elder" in p["reasons"]
    assert not any(a["speaker"] == "The Elder" for a in p["alternatives"])


def test_elder_character_with_elder_voice_is_proposed_it(root, pack, roster_path):
    p = autocast.propose(root, ["bn"], pack, roster_path)
    elder = p["proposed"]["bn"]["speakers"]["The Elder"]
    assert elder["label"] == "male-2" and "elder voice" in elder["why"] and p["complete"] is True


def test_young_and_adult_ranking_unchanged(root, pack, roster_path):
    base = autocast.propose(root, ["bn"], pack, roster_path)
    _no_elder_roster(roster_path)
    q = autocast.propose(root, ["bn"], pack, roster_path)
    for who in ("The Boy", "The Rival", "The Mother"):      # young and adult characters: same proposal as before
        assert q["proposed"]["bn"]["speakers"][who] == base["proposed"]["bn"]["speakers"][who]
    assert _label_of(q, "The Boy") == "male-3" and _label_of(q, "The Rival") == "male-1"
    assert _label_of(q, "The Mother") == "female-1"
    assert q["proposed"]["bn"]["narrator"] == base["proposed"]["bn"]["narrator"]


def test_never_the_narrators_voice(root, pack, roster_path):
    p = autocast.propose(root, ["bn", "en"], pack, roster_path)
    for lang, block in p["proposed"].items():
        assert block["narrator"]["label"] == "narrator"
        assert all(v["label"] != block["narrator"]["label"] for v in block["speakers"].values())
        assert all(v["voice_id"] != block["narrator"]["voice_id"] for v in block["speakers"].values())
    roster = _roster(roster_path)               # a character slot that is the narrator's own voice is refused
    roster["bn"]["male"][0]["voice_id"] = roster["bn"]["narrator"]["voice_id"]
    _put(roster_path, roster)
    q = autocast.propose(root, ["bn"], pack, roster_path)
    assert all(v["label"] != "male-1" for v in q["proposed"]["bn"]["speakers"].values())


def test_alternating_same_gender_speakers_differ(root, pack, roster_path):
    cast = _json(root / "specs" / "cast.json")      # both adult, no role: the same preference
    for who in ("The Boy", "The Elder", "The Rival"):
        cast["characters"][who].update(age="adult")
        cast["characters"][who].pop("role", None)
    _put(root / "specs" / "cast.json", cast)
    roster = _roster(roster_path)
    for v in roster["bn"]["male"]:
        v["traits"]["age"] = "adult"
        v["archetypes"] = ["same"]
    _put(roster_path, roster)
    p = autocast.propose(root, ["bn"], pack, roster_path)
    sp = p["proposed"]["bn"]["speakers"]
    assert sp["The Boy"]["label"] != sp["The Elder"]["label"]       # the Boy, Elder and Rival speak one after another
    assert sp["The Elder"]["label"] != sp["The Rival"]["label"]
    assert p["complete"] is True
    roster["bn"]["male"] = roster["bn"]["male"][:1]                 # one voice only: adjacent speakers cannot differ
    _put(roster_path, roster)
    q = autocast.propose(root, ["bn"], pack, roster_path)
    assert q["complete"] is False
    assert any("adjacent" in m["missing"] for m in q["missing"])


def test_existing_cast_voices_is_proposed_unchanged(root, pack, roster_path):
    target = root / "specs" / "cast-voices.json"
    shutil.copy(FIX / "cast-voices.frozen.json", target)
    before = target.read_bytes()
    p = autocast.propose(root, ["bn", "en"], pack, roster_path)
    assert p == {"source": "existing", "path": "specs/cast-voices.json",
                 "sha256": hashlib.sha256(before).hexdigest()}
    assert target.read_bytes() == before


def test_translation_row_labelled(root, pack, roster_path):
    p = autocast.propose(root, ["bn", "en"], pack, roster_path)
    assert p["proposed"]["en"]["label"] == LABEL == autocast.AI_LABEL
    assert p["proposed"]["bn"]["label"] is None
    assert p["proposed"]["en"]["speakers"] == {}
    assert any("narrator-only" in r for r in p["proposed"]["en"]["reasons"])


def test_roster_change_reopens_cast(root, pack, roster_path):
    a = autocast.propose(root, ["bn"], pack, roster_path)
    roster = _roster(roster_path)
    extra = copy.deepcopy(roster["bn"]["male"][0])
    extra["voice_id"] = "FixtureExtra0001"
    roster["bn"]["male"].append(extra)
    _put(roster_path, roster)
    b = autocast.propose(root, ["bn"], pack, roster_path)
    assert a["bound"]["roster"] != b["bound"]["roster"]
    assert autocast.sha256(a) != autocast.sha256(b)


def test_deterministic(root, pack, roster_path):
    a = autocast.propose(root, ["bn", "en"], pack, roster_path)
    b = autocast.propose(root, ["bn", "en"], pack, roster_path)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True) and autocast.sha256(a) == autocast.sha256(b)


def test_proposal_is_never_a_decision(root, pack, roster_path):
    p = autocast.propose(root, ["bn", "en"], pack, roster_path)
    assert p["status"] == "proposal" and p["decision"] is None
    for key in ("by", "quote", "approved"):
        assert key not in p
    assert not (root / "make").exists() and not (root / "specs" / "cast-voices.json").exists()


def test_autocast_never_reads_cast_speakers():
    src = (SOFTWARE / "eav" / "autocast.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | \
            {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not {"SPEAKERS", "VOICES", "VOICES_EN", "voices_path", "load_voices"} & names
    strings = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    assert not any(Path(s).name in ("voices.json", "voices-en.json") for s in strings)


def test_credits_sum_to_the_scene_text(root, pack, roster_path):
    p = autocast.propose(root, ["bn", "en"], pack, roster_path)
    rows = autocast.credits_by_voice(root, p, ["bn"])
    plan = _json(root / "plan.json")
    total = sum(len(eleven.scene_text(sc, "bn")[0]) for f in plan["plan"]["films"] for sc in f["scenes"])
    from eav import makequote      # the spoken frames are quoted exactly as makequote quotes them
    spoken, _ = makequote._frames(_json(root / "source.json"), {}, "bn")
    frames = sum(len(v) for v in spoken.values())
    assert sum(r["credits"] for r in rows) == total + frames
    by = {r["label"]: r for r in rows}
    boy = len("Come in and sit by the fire, said the boy।")
    assert by["male-3"]["credits"] == boy and by["male-3"]["voice_id"] == p["proposed"]["bn"]["speakers"]["The Boy"]["voice_id"]
    assert by["narrator"]["credits"] > 0


def test_credits_refuses_an_incomplete_proposal(root, pack, roster_path):
    roster = _roster(roster_path)
    del roster["bn"]["female"][0]["rights"]
    _put(roster_path, roster)
    p = autocast.propose(root, ["bn"], pack, roster_path)
    with pytest.raises(ValueError, match="incomplete"):
        autocast.credits_by_voice(root, p, ["bn"])


# ---------------------------------------------------------------------------------------------- assign_voices
def _confirmed(root, pack, roster_path):
    p = autocast.propose(root, ["bn"], pack, roster_path)
    assert p["complete"]
    return p


def test_assign_voices_from_confirmed(root, pack, roster_path):
    p = _confirmed(root, pack, roster_path)
    data = eleven.assign_voices(root, confirmed=p)
    want = {who: v["label"] for who, v in p["proposed"]["bn"]["speakers"].items()}
    assert data["speakers"] == want and data["cast_proposal_sha256"] == autocast.sha256(p)
    assert _json(root / "specs" / "cast-voices.json") == data
    with pytest.raises(ValueError, match="already exists"):
        eleven.assign_voices(root, confirmed=p)


def test_assign_voices_refuses_unconfirmable(root, pack, roster_path):
    p = _confirmed(root, pack, roster_path)
    bad = copy.deepcopy(p)
    bad["proposed"]["bn"]["speakers"]["The Boy"]["voice_id"] = "NotInTheRoster1"
    with pytest.raises(ValueError, match="not a voice of the bn roster"):
        eleven.assign_voices(root, confirmed=bad)
    stale = copy.deepcopy(p)
    stale["bound"]["roster"] = "0" * 64
    with pytest.raises(ValueError, match="another roster"):
        eleven.assign_voices(root, confirmed=stale)
    short = copy.deepcopy(p)
    del short["proposed"]["bn"]["speakers"]["The Boy"]
    with pytest.raises(ValueError, match="speakers"):
        eleven.assign_voices(root, confirmed=short)
    unrighted = copy.deepcopy(p)       # the roster slot lost its rights note after the proposal: refused, nothing written
    roster = _roster(roster_path)
    del roster["bn"]["male"][0]["rights"]
    _put(roster_path, roster)
    unrighted["bound"]["roster"] = hashlib.sha256(Path(roster_path).read_bytes()).hexdigest()
    unrighted["proposed"]["bn"]["speakers"]["The Rival"].update(label="male-1",
                                                                 voice_id=roster["bn"]["male"][0]["voice_id"])
    with pytest.raises(ValueError, match="rights"):
        eleven.assign_voices(root, confirmed=unrighted)
    assert not (root / "specs" / "cast-voices.json").exists()
    existing = {"source": "existing", "path": "x", "sha256": "0" * 64}
    with pytest.raises(ValueError, match="cast-proposal"):
        eleven.assign_voices(root, confirmed=existing)


def test_assign_voices_without_confirmed_is_unchanged(root):
    eleven.assign_voices(root)
    assert (root / "specs" / "cast-voices.json").read_bytes() == (FIX / "cast-voices.frozen.json").read_bytes()


# ---------------------------------------------------------------------------------------------- the real roster
def test_real_roster_schema_valid():
    roster = _json(Path(__file__).resolve().parents[2] / "references" / "voices-elevenlabs.json")
    eleven.check_roster_fields(roster)
    with mock.patch.object(eleven, "ROSTER", Path(__file__).resolve().parents[2] / "references" /
                           "voices-elevenlabs.json"):
        eleven._roster()
    for lang in ("bn", "en"):
        got = autocast.eligible(roster, lang)
        for e in got:      # only voices whose rights the owner or root has recorded; never invented here
            assert e["rights"] == next(v for lbl, v in autocast._entries(roster, lang) if lbl == e["label"])["rights"]


@pytest.mark.parametrize("field,value", [("traits", {"age": "child", "register": "x"}), ("traits", "adult"),
                                         ("archetypes", "warm"), ("archetypes", [1]), ("rights", {"basis": "x"})])
def test_roster_field_types_validated(field, value):
    roster = _json(FIX / "roster.json")
    roster["bn"]["male"][0][field] = value
    with pytest.raises(ValueError, match=field):
        eleven.check_roster_fields(roster)


def test_roster_without_new_fields_still_valid():
    roster = _json(FIX / "roster.json")
    for lang in ("bn", "en"):
        for v in [roster[lang]["narrator"], *roster[lang]["male"], *roster[lang]["female"]]:
            for k in ("traits", "archetypes", "rights"):
                v.pop(k, None)
    eleven.check_roster_fields(roster)
