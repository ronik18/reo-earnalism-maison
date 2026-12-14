"""shotlint, reference-v1: the V1?-V5? (renamed from R1?-R5? by Task R: shotplan owns R1-R14) shot design rules and the learned L1xx rules; a legacy plan lints exactly as before."""
from eav import shotlint


def shot(n, start, end, subject, layer="present", tr="cut", move="push_in", refs=(), sfx=(), motion="glide", framing="medium"):
    return {"n": n, "start": start, "end": end, "subject": subject, "layer": layer, "transition_in": tr, "motion": motion,
            "camera": {"move": move}, "bible_refs": list(refs), "sound": {"sfx": list(sfx)}, "framing": framing}


FIXTURE = {"shots": [shot(1, 0, 5, "Kailas holding a brass lamp in his hands", refs=["kailas"]),
                     shot(2, 5, 10, "four men and two women argue in a courtyard", move="drift"),
                     shot(3, 10, 15, "Three Horses pull the carriage down a lane", move="pull_out"),
                     shot(4, 15, 20, "a dark damp patch on the floor beside a signboard", move="drift"),
                     shot(5, 20, 25, "a soldier with a rifle pointed at the door", move="push_in", refs=["sepoy"]),
                     shot(6, 25, 30, "a flock of pigeons over the roofs", move="pull_out")], "seconds": 30}
# the output of shotlint.lint at HEAD a63ba22 (before reference-v1), recorded verbatim
LEGACY = [("L5?", "shot 1: a visible flame with no flame sound"),
          ("L3?", "shot 4: names something that carries letters; say it is plain or unlettered"),
          ("L14?", "shot 6: a flock, swarm or crowd of small things: FLUX draws torn shapes, not birds or fish; draw two or "
                   "three large ones, or the empty place they left")]
LEGACY_NAMED = LEGACY[:2] + [("L12?", "shot 1: asks for a face or a real person's likeness (documentary craft draws maps, "
                                      "papers, objects and silhouettes)")] + LEGACY[2:]
LEARNED = [{"kind": "hands", "words": ["hold"], "hits": 2, "level": "hard"},
           {"kind": "lettering", "words": ["read"], "hits": 1, "level": "advice"}]


def ref(*shots, learned=()):
    sp = {"shots": list(shots), "seconds": shots[-1]["end"]}
    return [c for c, _ in shotlint.lint(sp, pipeline="reference-v1", learned=learned)]


def one(subject, **kw):
    return ref(shot(1, 0, 5, subject, **kw))


def test_legacy_lint_output_unchanged():
    assert shotlint.lint(FIXTURE) == LEGACY
    assert shotlint.lint(FIXTURE, pipeline=None) == LEGACY
    assert shotlint.lint(FIXTURE, names=("Kailas Babu",)) == LEGACY_NAMED
    assert shotlint.lint(FIXTURE, (), None, LEARNED) == LEGACY           # learned rules are reference-v1 only
    assert shotlint.lint(FIXTURE, pipeline="legacy") == LEGACY


def test_reference_adds_codes_after_the_legacy_ones():
    out = shotlint.lint(FIXTURE, pipeline="reference-v1")
    assert out[:len(LEGACY)] == LEGACY
    codes = [c for c, _ in out[len(LEGACY):]]
    assert {"V1?", "V2", "V3", "V4", "V5?"} <= set(codes)


def test_r1_hands_in_action_need_a_close_shot():
    assert "V1?" in one("Kailas holding a brass lamp in his hands", refs=["kailas"])
    assert "V1?" in one("Kailas clasps the letter", refs=["kailas"])
    assert "V1?" not in one("one hand holding a brass lamp", refs=["kailas"], framing="close-up of one hand")
    assert "V1?" not in one("Kailas sits with his hands resting in his lap", refs=["kailas"])
    assert "V1?" not in one("Kailas with his hands out of frame", refs=["kailas"])
    assert "V1?" not in one("Two Horses pull the carriage, side view")


def test_r2_four_faces_hard():
    assert "V2" in one("four men argue in a courtyard")
    assert "V2" in one("Kailas and Nayanjor watch two servants", refs=["kailas", "nayanjor"])
    assert "V2" in one("a crowd gathers at the gate")
    assert "V2" not in one("Kailas and a servant at the gate", refs=["kailas"])
    assert "V2" not in one("three villagers at the well")
    assert "V2" not in one("a crowd of silhouettes at the gate")           # crowds as silhouettes or backs
    assert "V2" not in one("the backs of a crowd at the gate")


def test_r3_case_insensitive_animals():
    codes = one("Two Horses pull the carriage")
    assert "V3" not in codes and "V5?" in codes
    assert "V3" in one("Three Horses pull the carriage, side view")
    assert "V3" in one("a herd of cattle on the road")
    assert "V3" in one("a FLOCK of goats by the pond")
    assert "V3" in one("4 dogs in the lane")
    assert "V3" not in one("a pair of bullocks at the plough")


def test_r4_dark_damp_patch_on_floor():
    assert "V4" in one("a dark damp patch on the floor")
    assert "V4" in one("a red stain on his kurta")
    assert "V4" in one("a soldier with a rifle pointed at the door")
    assert "V4" in one("a wound on the old man's arm")
    assert "V4" in one("Blood on the steps")
    assert "V4" in one("a signboard over the shop")
    assert "V4" not in one("a plain blank signboard over the shop")
    assert "V4" not in one("a red sari drying on a line")
    assert "V4" not in one("a rifle leaning against the wall")
    assert "V4" not in one("a dark damp patch on the ceiling")


def test_r5_horse_and_carriage_side_view_and_count():
    assert "V5?" not in one("two horses pull the carriage, side view")
    assert "V5?" not in one("a horse and carriage in side view")
    assert "V5?" in one("horses pull the carriage in side view")             # no count
    assert "V5?" in one("a horse and carriage on the road")                  # no side view
    assert "V5?" in one("two horses pull the carriage", framing="wide")
    assert "V5?" not in one("two horses pull the carriage", framing="wide side view")


def test_learned_rule_hard_after_two_hits():
    codes = ref(shot(1, 0, 5, "a servant holds a tray", refs=["s"], framing="close-up"),
                shot(2, 5, 10, "Kailas reading by the window", refs=["kailas"], move="drift"), learned=LEARNED)
    assert "L101" in codes and "L101?" not in codes                         # hard: no question mark
    assert "L102?" in codes                                                  # advice at one hit
    out = dict(shotlint.lint({"shots": [shot(1, 0, 5, "a servant holds a tray", refs=["s"])], "seconds": 5},
                             pipeline="reference-v1", learned=LEARNED))
    assert "hands" in out["L101"]
    assert "L101" not in ref(shot(1, 0, 5, "a brass tray on a stool"), learned=LEARNED)


def test_reference_rules_take_the_learned_list_from_rules_json_shape():
    from eav import defects, learnrules
    rows = [{"kind": "hands", "key": k, "source": "review", "at": "2026-12-14T00:00:00+00:00",
             "features": defects.features({"subject": s})} for k, s in (("a", "a man grips a rope"),
                                                                        ("b", "a woman grips a pot"))]
    rules = learnrules.derive(rows)
    assert "L101" in ref(shot(1, 0, 5, "a boy gripping a kite string", refs=["boy"], framing="close"),
                         learned=rules["lint"])


def test_r3_r4_ordinary_words_do_not_fire_hard():
    # review I3: each of these is an ordinary word, not an animal group or lettering
    for subject in ("Kailas drove the cart to the ghat", "a pack on his back, he climbs the steps",
                    "Troops of children run along the lane", "the children flock back to the courtyard",
                    "the boy herds two goats to the pond"):
        assert "V3" not in one(subject), subject
    for subject in ("Nayanjor takes no notice of the servant", "a man signs the ledger with a reed pen",
                    "the words hang in the air between them", "dark patches of bare earth on the ground"):
        assert "V4" not in one(subject), subject
    assert "V4?" in one("a man signs the ledger with a reed pen")          # ambiguous: advice only
    assert "V4?" in one("a bundle of letters on the desk")
    assert "V4?" not in one("a bundle of plain letters on the desk")
    assert "V3" in one("a flock of pigeons over the roofs")
    assert "V3" in one("a drove of mules on the road")
    assert "V3?" in one("a murmuration of shapes over the river")          # a group of a thing: advice
    assert "V3?" in one("goats graze by the pond")                         # a plural animal with no number: advice
    assert "V3?" not in one("two goats graze by the pond")
    assert "V4" not in one("an axe leaning on the woodpile") and "V4" not in one("a raised spear at rest")
    assert "V4" in one("a sepoy with a rifle aimed at the door")
    assert "V4" in one("a dark damp patch spreading on the floor")
    assert "V4" in one("a red stain on the old man's shirt")


def test_r2_a_named_character_is_not_counted_twice():
    # review I4: an appositive or a name after the people word is the bible character again
    assert shotlint.faces({"subject": "Kailas, an old man, and his wife Sarala sit on the veranda",
                           "bible_refs": ["kailas", "sarala"]}) == 2
    assert shotlint.faces({"subject": "Kailas and his wife watch their son eat",
                           "bible_refs": ["kailas", "wife", "son"]}) == 3
    assert "V2" not in one("Kailas, an old man, and his wife Sarala sit on the veranda", refs=["kailas", "sarala"])
    assert shotlint.faces({"subject": "Kailas and a servant watch two boys", "bible_refs": ["kailas"]}) == 4
    assert shotlint.faces({"subject": "a crowd at the far gate, a man in silhouettes", "bible_refs": []}) == 5
    assert shotlint.faces({"subject": "Kailas, the servant Hari and a priest", "bible_refs": ["kailas", "hari"]}) == 3
    # review M8: silhouettes or backs make only the group next to them faceless
    assert shotlint.faces({"subject": "two soldiers face a crowd of silhouettes", "bible_refs": []}) == 2


def test_r1_rest_counts_only_near_a_hand():
    # review M8: "resting" cancels V1? only next to a hand word
    assert "V1?" in one("a resting dog while Kailas grips the long oar", refs=["kailas"])
    assert "V1?" not in one("Kailas sits with his hands resting in his lap", refs=["kailas"])


def test_cli_imports_and_legacy_lint_holds_without_defect_kinds(tmp_path):
    # review I2: a missing references/defect-kinds.json never breaks importing shotlint or the CLI
    import json
    import subprocess
    import sys
    from pathlib import Path
    code = ("import json, sys\nfrom pathlib import Path\nimport eav.defects as d\n"
            f"d.PATH = Path({str(tmp_path / 'missing.json')!r})\n"
            "from eav import cli, shotlint\ncli._parser()\nsp = json.loads(sys.argv[1])\n"
            "print(json.dumps([shotlint.lint(sp), [c for c, _ in shotlint.lint(sp, pipeline='reference-v1')]]))\n")
    res = subprocess.run([sys.executable, "-c", code, json.dumps(FIXTURE)], capture_output=True, text=True,
                         cwd=Path(__file__).resolve().parents[1])
    assert res.returncode == 0, res.stderr
    legacy, codes = json.loads(res.stdout.strip().splitlines()[-1])
    assert [tuple(x) for x in legacy] == LEGACY
    assert "V2" in codes


def test_r4_a_weapon_raised_or_thrust_at_a_person():
    # re-review N3: the I3 fix must not drop real violence; harmless raise and thrust stay out
    for subject in ("a knife thrust at him", "the soldier thrusts his bayonet at the boy",
                    "a sword raised over the kneeling boy", "he raises the axe over the sleeping man",
                    "a dagger held to her throat"):
        assert "V4" in one(subject), subject
    assert "V4" in one("the dacoit raises his lathi over Kailas", refs=["kailas"])   # a bible name is a person
    for subject in ("Kailas raised his hand in blessing", "he thrust the door open", "a raised spear at rest",
                    "the woodcutter raises his axe over the log", "an axe leaning on the woodpile",
                    "a sepoy holding his rifle at his side", "a sepoy with a rifle over his shoulder"):
        assert "V4" not in one(subject, refs=["kailas"]), subject
