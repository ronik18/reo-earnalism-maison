"""The real ElevenLabs roster (references/voices-elevenlabs.json), read-only: the seven owner-confirmed voices carry
age/register traits and rights (owner confirmation of 3 Dec 2026). No network, no spend; the file is never written."""
import json
import shutil
from pathlib import Path
from unittest import mock

import pytest

from eav import autocast, eleven, stylepacks

ROSTER = Path(__file__).resolve().parents[2] / "references" / "voices-elevenlabs.json"
FIX = Path(__file__).resolve().parent / "fixtures" / "stylepacks"
CONFIRMED = "3 Dec 2026"
EN_NARRATOR_DECIDED = "owner, 7 Dec 2026"   # "We already decided the voice to be Magellan-Deep-Documentary-Narrator"


def _voices(roster):
    return [(f"{lang}.{label}", v) for lang in ("bn", "en") for label, v in autocast._entries(roster, lang)]


@pytest.fixture(scope="module")
def roster():
    return json.loads(ROSTER.read_text(encoding="utf-8"))


def test_roster_rights_are_non_empty_and_name_the_owner_confirmation_date(roster):
    voices = _voices(roster)
    assert len(voices) == 7
    for where, v in voices:
        assert set(v["rights"]) == set(eleven.RIGHTS_KEYS), where
        for k in eleven.RIGHTS_KEYS:
            assert v["rights"][k].strip(), f"{where}.rights.{k}"
        # en.narrator is Magellan since the owner's decision of 7 Dec 2026 (60d6687): its basis names that decision,
        # its licence and consent the Voice Library terms the owner confirmed on 3 Dec 2026
        dates = {"basis": EN_NARRATOR_DECIDED} if where == "en.narrator" else {}
        for k in ("basis", "licence", "consent"):      # recorded_by names the workspace and voice, not a date
            assert dates.get(k, CONFIRMED) in v["rights"][k], f"{where}.rights.{k}"
        assert v["rights"]["recorded_by"].startswith("ElevenLabs Voice Library workspace " if where != "en.narrator"
                                                     else "ElevenLabs Voice Library, voice "), where
        assert v["voice_name"].split(" ")[0] in v["rights"]["recorded_by"], where
        assert v["voice_id"] in v["rights"]["recorded_by"] or where != "en.narrator", where
    eleven.check_roster_fields(roster)


def test_roster_traits_present_for_all_seven(roster):
    want = {"bn.narrator": ("young", "warm, unhurried folk-tale storyteller"),
            "bn.male-1": ("young", "deep, confident, cinematic"),
            "bn.male-2": ("young", "warm, natural conversational"),
            "bn.female-1": ("young", "warm, calm, expressive"),
            "bn.female-2": ("young", "dramatic, emotionally deep"),
            "bn.female-3": ("adult", None),
            "en.narrator": ("adult", "deep, grounded documentary narrator, calm authority, clear diction, "
                                     "unhurried")}   # Magellan (owner, 7 Dec 2026; 60d6687)
    got = dict(_voices(roster))
    assert set(got) == set(want)
    for where, (age, register) in want.items():
        t = got[where]["traits"]
        assert t["age"] == age and t["age"] in eleven.AGE_BANDS, where
        assert (register is None and t["register"].startswith("energetic, animated")) or t["register"] == register, where


def test_no_elder_voice_in_roster(roster):
    assert all(v["traits"]["age"] != "elder" for _, v in _voices(roster))


def test_indrani_note_present(roster):
    indrani = roster["bn"]["female"][2]
    assert indrani["voice_name"].startswith("Indrani K")
    assert "patri" in indrani["traits"]["register"] and "re-tested before use" in indrani["traits"]["register"]


def test_autocast_proposes_for_a_young_narrator_and_reports_no_elder(tmp_path):
    root = tmp_path / "title"
    (root / "specs").mkdir(parents=True)
    for name, dest in (("plan.json", "plan.json"), ("record.json", "record.json"), ("source.json", "source.json"),
                       ("cast.json", "specs/cast.json")):
        shutil.copy(FIX / name, root / dest)
    before = ROSTER.read_bytes()
    with mock.patch.object(eleven, "ROSTER", ROSTER):
        p = autocast.propose(root, ["bn"], stylepacks.load("fable"), ROSTER)
    assert ROSTER.read_bytes() == before
    block = p["proposed"]["bn"]
    assert block["narrator"]["voice_id"] and set(block["narrator"]["rights"]) == set(eleven.RIGHTS_KEYS)
    for who in ("The Mother", "The Rival", "The Boy"):    # adult and young characters get a proposal
        assert block["speakers"][who]["voice_id"], who
    # the roster has no elder voice: an elder character is refused, never given a young voice
    elder = block["speakers"]["The Elder"]
    assert elder["voice_id"] is None and elder["why"] == "no qualifying voice: age elder"
    assert p["complete"] is False
    assert {"lang": "bn", "speaker": "The Elder", "gender": "male", "missing": "age elder"} in p["missing"]
