import json
import unittest
from pathlib import Path

from eav import cli
from eav.scenes import plan_film
from eav.voice import CLAUSE_PAUSE_MS, MAX_UNIT_CHARS, block_parts, split_unit, voice_units

PRESET = {"profile_id": "p1", "description": "A warm, steady narrator."}


class VoiceTests(unittest.TestCase):
    def test_voice_description_is_preset_byte_for_byte(self):
        scene = {"scene_id": "s1", "text": "One. Two."}
        units = voice_units(scene, PRESET, None)
        self.assertTrue(units)
        for u in units:
            self.assertEqual(u["description"], PRESET["description"])

    def test_clause_appended(self):
        units = voice_units({"scene_id": "s1", "text": "One."}, PRESET, "Slower, softer.")
        self.assertEqual(units[0]["description"], PRESET["description"] + " Slower, softer.")

    def test_clause_over_12_words_rejected(self):
        clause = " ".join(["word"] * 13)
        with self.assertRaises(ValueError):
            voice_units({"scene_id": "s1", "text": "One."}, PRESET, clause)

    def test_voice_units_cover_text_exactly(self):
        text = "First sentence. Second one?\n\nNew paragraph here!  Done."
        units = voice_units({"scene_id": "s1", "text": text}, PRESET, None)
        self.assertEqual(" ".join(u["text"] for u in units), " ".join(text.split()))
        self.assertEqual(len({u["unit_key"] for u in units}), len(units))

    def test_pauses(self):
        scene = {"scene_id": "s1", "text": "Title\n\nA one. A two.\n\nB one.",
                 "blocks": [{"anchor_id": "h", "kind": "heading", "text": "Title"},
                            {"anchor_id": "a", "kind": "paragraph", "text": "A one. A two."},
                            {"anchor_id": "b", "kind": "paragraph", "text": "B one."}]}
        units = voice_units(scene, PRESET, None)
        self.assertEqual([u["pause_after_ms"] for u in units], [1200, 400, 800, 800])

    def test_reel_lines_pause_400_ms(self):
        """R20: reel pacing is Squint pacing, 400 ms between lines (not the film's 800 ms)."""
        from eav import cli
        script = {"language": "en", "hook": "One line.", "loop_close": "Three. Four.",
                  "lines": ["One line.", "Two line.", "Three. Four."]}
        units = voice_units(cli._reel_scene(script, 1), PRESET, None)
        self.assertEqual([u["pause_after_ms"] for u in units], [400, 400, 400, 400])

    def test_plan_film_scene_feeds_voice(self):
        src = {"language": "en", "units": [{"unit_id": "u", "title": "T", "paragraphs": [
            {"anchor_id": "h", "kind": "heading", "text": "Chapter"},
            {"anchor_id": "a", "kind": "paragraph", "text": "Hello there. Goodbye."}]}]}
        scene = plan_film(src)["films"][0]["scenes"][0]
        units = voice_units(scene, PRESET, None)
        self.assertEqual(units[0]["pause_after_ms"], 1200)


EXPRESSIVE = {"group": True, "pauses": True, "direct": True}
STORY = ("The giant came home. He was tired. The garden was empty. "
         "He sat down by the wall and looked at the bare trees for a very long time, until the night fell.")


def para(text, anchor="a"):
    return {"scene_id": "s1", "blocks": [{"anchor_id": anchor, "kind": "paragraph", "text": text}]}


class ExpressiveVoiceTests(unittest.TestCase):
    """Owner 2026-11-24: natural storytelling (grouping, direction, varied pauses)."""

    def test_default_style_is_unchanged(self):
        scene = para(STORY)
        self.assertEqual(voice_units(scene, PRESET, None), voice_units(scene, PRESET, None, "en", style=None))
        self.assertEqual(len(voice_units(scene, PRESET, None)), 4)

    def test_grouping_merges_short_sentences_and_keeps_text_exact(self):
        units = voice_units(para(STORY), PRESET, None, "en", style=EXPRESSIVE)
        self.assertEqual(" ".join(u["text"] for u in units), " ".join(STORY.split()))
        self.assertLess(len(units), 4)
        self.assertEqual(units[0]["text"], "The giant came home. He was tired. The garden was empty.")
        self.assertEqual([u["unit_key"] for u in units], [f"s1-{i:03d}" for i in range(1, len(units) + 1)])

    def test_grouping_is_capped_and_never_splits_a_sentence(self):
        long = " ".join(["Word"] * 20) + ". " + " ".join(["Next"] * 20) + "."
        units = voice_units(para(long), PRESET, None, "en", style=EXPRESSIVE)
        self.assertEqual(len(units), 2)
        huge = " ".join(["Word"] * 40) + "."
        self.assertEqual([u["text"] for u in voice_units(para(huge), PRESET, None, "en", style=EXPRESSIVE)],
                         [huge])
        from eav.voice import MAX_GROUP_WORDS
        many = " ".join(["One two three."] * 30)
        for u in voice_units(para(many), PRESET, None, "en", style=EXPRESSIVE):
            self.assertLessEqual(len(u["text"].split()), MAX_GROUP_WORDS)

    def test_grouping_never_crosses_paragraphs_headings_or_turns(self):
        scene = {"scene_id": "s1", "blocks": [
            {"anchor_id": "h", "kind": "heading", "text": "One. Two."},
            {"anchor_id": "a", "kind": "paragraph", "text": "He came. He sat."},
            {"anchor_id": "b", "kind": "paragraph",
             "text": "She looked up. \u201cWho are you?\u201d \u201cA giant.\u201d He smiled. He laughed."}]}
        texts = [u["text"] for u in voice_units(scene, PRESET, None, "en", style=EXPRESSIVE)]
        self.assertEqual(texts, ["One.", "Two.", "He came. He sat.", "She looked up.",
                                 "\u201cWho are you?\u201d", "\u201cA giant.\u201d", "He smiled. He laughed."])

    def test_one_speech_across_sentences_groups(self):
        text = "\u201cCome here. Sit down.\u201d"
        units = voice_units(para(text), PRESET, None, "en", style=EXPRESSIVE)
        self.assertEqual([u["text"] for u in units], [text])

    def test_property_concatenation_equals_source(self):
        import random
        rnd = random.Random(7)
        pool = ["He ran.", "Why?", "\u201cStop!\u201d", "The long road wound on and on past the hills.",
                "Wait\u2026", "\u0986\u09ae\u09bf \u098f\u09b2\u09be\u09ae\u0964", "She said \u2014", "Yes!"]
        for _ in range(200):
            paras = [" ".join(rnd.choice(pool) for _ in range(rnd.randint(1, 9))) for _ in range(rnd.randint(1, 4))]
            scene = {"scene_id": "x", "blocks": [{"anchor_id": f"p{i}", "kind": "paragraph", "text": t}
                                                 for i, t in enumerate(paras)]}
            units = voice_units(scene, PRESET, None, "bn", style=EXPRESSIVE)
            self.assertEqual(" ".join(u["text"] for u in units), " ".join(" ".join(paras).split()))
            from eav.voice import unit_anchors
            anchors = unit_anchors(scene, "bn", EXPRESSIVE)
            self.assertEqual(len(anchors), len(units))
            for i, t in enumerate(paras):
                self.assertEqual(" ".join(u["text"] for u, a in zip(units, anchors) if a == f"p{i}"),
                                 " ".join(t.split()))

    def test_direction_defaults_narration_and_conversation(self):
        scene = para("He looked up. \u201cWho are you?\u201d")
        units = voice_units(scene, PRESET, None, "en", style=EXPRESSIVE)
        self.assertEqual(units[0]["description"], PRESET["description"] + " A speaks in a narration tone.")
        self.assertEqual(units[1]["description"],
                         PRESET["description"] + " A speaks in a conversation tone.")
        named = dict(PRESET, speaker="Arjun")
        self.assertTrue(voice_units(scene, named, None, "en", style=EXPRESSIVE)[0]["description"]
                        .endswith(" Arjun speaks in a narration tone."))

    def test_direction_applies_emotion_and_clause(self):
        scene = para("He looked up. \u201cWho are you?\u201d")
        d = {"s1-002": {"emotion": "Fear", "clause": "Hushed, trembling, slower."}}
        units = voice_units(scene, dict(PRESET, speaker="Arjun"), "Global clause.", "en",
                            style=EXPRESSIVE, directions=d)
        self.assertEqual(units[1]["description"], PRESET["description"]
                         + " Arjun speaks in a fear tone. Hushed, trembling, slower.")
        self.assertTrue(units[0]["description"].endswith(" narration tone. Global clause."))

    def test_directions_validated(self):
        from eav.voice import validate_directions
        units = voice_units(para("One. Two."), PRESET, None, "en", style=EXPRESSIVE)
        validate_directions({"s1-001": {"emotion": "Sad"}}, units)
        for bad in ({"s1-099": {"emotion": "Sad"}}, {"s1-001": {"emotion": "Melancholy"}},
                    {"s1-001": {"emotion": "Sad", "clause": " ".join(["w"] * 13)}},
                    {"s1-001": {"emotion": "Sad", "pitch": "high"}}, {"s1-001": "Sad"}, []):
            with self.assertRaises(ValueError):
                validate_directions(bad, units)
        with self.assertRaises(ValueError):  # directions need the direction mode
            voice_units(para("One."), PRESET, None, "en", directions={"s1-001": {"emotion": "Sad"}})

    def test_expressive_pauses(self):
        from eav.voice import (DIALOGUE_TURN_PAUSE_MS, QUESTION_PAUSE_MS, SUSPENSE_PAUSE_MS,
                               SCENE_PAUSE_MS, PARAGRAPH_PAUSE_MS, HEADING_PAUSE_MS)
        scene = {"scene_id": "s1", "blocks": [
            {"anchor_id": "h", "kind": "heading", "text": "Title"},
            {"anchor_id": "a", "kind": "paragraph",
             "text": " ".join(["Word"] * 25) + ". Was it gone? " + " ".join(["Word"] * 25)
             + " and then... " + " ".join(["Word"] * 25) + ". \u201cHello.\u201d He waited."},
            {"anchor_id": "b", "kind": "paragraph", "text": "The end."}]}
        units = voice_units(scene, PRESET, None, "en", style=EXPRESSIVE)
        self.assertEqual([u["pause_after_ms"] for u in units],
                         [HEADING_PAUSE_MS, QUESTION_PAUSE_MS, SUSPENSE_PAUSE_MS,
                          DIALOGUE_TURN_PAUSE_MS, DIALOGUE_TURN_PAUSE_MS, PARAGRAPH_PAUSE_MS,
                          SCENE_PAUSE_MS])
        self.assertTrue(400 < QUESTION_PAUSE_MS < SUSPENSE_PAUSE_MS < PARAGRAPH_PAUSE_MS
                        < HEADING_PAUSE_MS <= SCENE_PAUSE_MS)
        self.assertTrue(400 < DIALOGUE_TURN_PAUSE_MS < PARAGRAPH_PAUSE_MS)

    def test_reel_lines_unchanged_in_expressive_style(self):
        from eav import cli
        script = {"language": "en", "hook": "One line.", "loop_close": "Three. Four?",
                  "lines": ["One line.", "Two line!", "Three. Four?"]}
        units = voice_units(cli._reel_scene(script, 1), PRESET, None, "en", style=EXPRESSIVE)
        self.assertEqual([u["text"] for u in units], ["One line.", "Two line!", "Three.", "Four?"])
        self.assertEqual([u["pause_after_ms"] for u in units], [400, 400, 400, 400])

    def test_continuous_take_style_adds_only_the_scene_end_pause(self):
        """ElevenLabs takes carry their own pauses: none inside a scene, 1200 ms at its end."""
        from eav.voice import CONTINUOUS, TAKE_SCENE_PAUSE_MS
        scene = {"scene_id": "s1", "text": "Title\n\nA one. A two?\n\nB one...",
                 "blocks": [{"anchor_id": "h", "kind": "heading", "text": "Title"},
                            {"anchor_id": "a", "kind": "paragraph", "text": "A one. A two?"},
                            {"anchor_id": "b", "kind": "paragraph", "text": "B one..."}]}
        plain = voice_units(scene, PRESET, None)
        units = voice_units(scene, PRESET, None, "en", style=CONTINUOUS)
        self.assertEqual(TAKE_SCENE_PAUSE_MS, 1200)
        self.assertEqual([u["unit_key"] for u in units], [u["unit_key"] for u in plain])
        self.assertEqual([u["text"] for u in units], [u["text"] for u in plain])  # never grouped
        self.assertEqual([u["pause_after_ms"] for u in units], [0, 0, 0, 1200])

    def test_continuous_reel_take_adds_no_pause(self):
        from eav import cli
        from eav.voice import CONTINUOUS
        script = {"language": "en", "hook": "One line.", "loop_close": "Three. Four?",
                  "lines": ["One line.", "Two line!", "Three. Four?"]}
        units = voice_units(cli._reel_scene(script, 1), PRESET, None, "en", style=CONTINUOUS)
        self.assertEqual([u["pause_after_ms"] for u in units], [0, 0, 0, 0])

    def test_continuous_excludes_the_parler_storyteller_modes(self):
        for other in ("group", "pauses", "direct"):
            with self.assertRaises(ValueError):
                voice_units(para("One. Two."), PRESET, None, "en", style={"continuous": True, other: True})

    def test_unknown_style_key_refused(self):
        with self.assertRaises(ValueError):
            voice_units(para("One."), PRESET, None, "en", style={"group": True, "loud": True})

    def test_audition_units(self):
        from eav.voice import audition_units
        passages = {"narration": "The giant came home. He was tired.",
                    "dialogue": "\u201cWho are you?\u201d he asked.",
                    "emotional": "She wept. The garden was gone."}
        variants = [("control", PRESET, None),
                    ("arjun-storyteller", dict(PRESET, speaker="Arjun"), EXPRESSIVE)]
        units = audition_units(passages, variants, "en", {"emotional-001": {"emotion": "Sad"}})
        keys = [u["unit_key"] for u in units]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all("__" in k for k in keys))
        self.assertIn("control__narration-001", keys)
        self.assertIn("arjun-storyteller__emotional-001", keys)
        for name, _, _ in variants:
            for pk, text in passages.items():
                got = " ".join(u["text"] for u in units if u["unit_key"].startswith(f"{name}__{pk}-"))
                self.assertEqual(got, " ".join(text.split()))
        sad = next(u for u in units if u["unit_key"] == "arjun-storyteller__emotional-001")
        self.assertIn("sad tone", sad["description"])
        ctrl = next(u for u in units if u["unit_key"] == "control__emotional-001")
        self.assertEqual(ctrl["description"], PRESET["description"])



def _norm(text: str) -> str:
    return " ".join(text.split())


def _production_root():
    """<repo>/production/audiovisual above this skill copy (either mirror), or None."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "production" / "audiovisual").is_dir():
            return parent / "production" / "audiovisual"
    return None


def _rejoin(pairs) -> str:
    return "".join(p + sep for p, sep in pairs)


def _parts(pairs) -> list:
    return [p for p, _ in pairs]


class SplitTests(unittest.TestCase):
    """V1: every unit fits Parler's ~30 s output cap (<= 200 chars), losslessly, at clause marks."""

    def assert_lossless(self, text, pairs):
        self.assertEqual(_rejoin(pairs), text)  # byte for byte, with the recorded separators
        self.assertEqual(pairs[-1][1], "")
        for p, sep in pairs:
            self.assertTrue(p)
            self.assertLessEqual(len(p), MAX_UNIT_CHARS)
            self.assertEqual(p, p.strip())
            self.assertEqual(sep.strip(), "")

    def test_limit_values(self):
        self.assertEqual(MAX_UNIT_CHARS, 200)
        self.assertEqual(CLAUSE_PAUSE_MS, 150)

    def test_short_sentence_is_one_unit(self):
        self.assertEqual(split_unit("A short one."), [("A short one.", "")])
        self.assertEqual(split_unit("x" * 200), [("x" * 200, "")])

    def test_english_splits_at_the_comma_closest_to_the_middle(self):
        a = "The children came back to the garden after school every single day of the long year"
        b = "and they played among the flowers and the peach trees until the evening light faded"
        c = "while the selfish giant was far away visiting his friend"
        text = f"{a}, {b}, {c}."
        pairs = split_unit(text)
        self.assert_lossless(text, pairs)
        self.assertEqual(pairs, [(f"{a},", " "), (f"{b}, {c}.", "")])

    def test_clause_punctuation_beats_a_more_central_space(self):
        text = ("word " * 30) + "end; " + ("tail " * 10) + "stop."
        pairs = split_unit(text)
        self.assert_lossless(text, pairs)
        self.assertTrue(pairs[0][0].endswith("end;"))

    def test_dashes_and_colons_are_clause_points(self):
        for mark in ("—", "–", ":"):
            text = ("alpha " * 25) + mark + " " + ("beta " * 20) + "end."
            pairs = split_unit(text)
            self.assert_lossless(text, pairs)
            self.assertTrue(pairs[0][0].endswith(mark), (mark, pairs))

    def test_clause_mark_without_a_space_splits_after_the_whole_run(self):
        a = " ".join(["ছায়া-যবনিকা পড়িয়া গেল"] * 5)
        b = " ".join(["এখানে আর কেহ নাই"] * 6)
        for run in (";—", ",—", "—", ","):
            text = f"{a}{run}{b}।"
            pairs = split_unit(text)
            self.assert_lossless(text, pairs)
            self.assertEqual(pairs, [(f"{a}{run}", ""), (f"{b}।", "")], run)

    def test_clause_split_with_recursion_beats_a_whitespace_split_that_fits(self):
        # no single clause point leaves both pieces <= 200 but the middle space would; that space
        # cuts a clause in two, so the clause marks are used with recursion: three natural pieces
        clause = " ".join(["কেমন করিয়া অদৃশ্য হইয়া গেল"] * 4)
        text = ",—".join([clause] * 3) + "।"
        middle = text.index(" ", len(text) // 2)
        self.assertLessEqual(max(middle, len(text) - middle - 1), MAX_UNIT_CHARS)
        self.assertGreater(len(text) - len(clause) - 2, MAX_UNIT_CHARS)
        pairs = split_unit(text)
        self.assert_lossless(text, pairs)
        self.assertEqual(pairs, [(clause + ",—", ""), (clause + ",—", ""), (clause + "।", "")])

    def test_whitespace_only_inside_a_clause_longer_than_the_limit(self):
        long_clause = " ".join(["পড়িয়া গেল আর"] * 20)  # 279 chars, no clause mark
        short = "তখন সে ফিরিল"
        text = f"{short}, {long_clause}।"
        pairs = split_unit(text)
        self.assert_lossless(text, pairs)
        self.assertEqual(pairs[0], (f"{short},", " "))
        self.assertEqual(len(pairs), 3)  # the long clause alone is cut at its middle space

    def test_no_punctuation_splits_at_whitespace_near_the_middle(self):
        text = " ".join(f"w{i:03d}" for i in range(60))  # 299 chars
        pairs = split_unit(text)
        self.assert_lossless(text, pairs)
        self.assertEqual(len(pairs), 2)
        self.assertLess(abs(len(pairs[0][0]) - len(pairs[1][0])), 6)

    def test_very_long_word_run_recurses(self):
        text = " ".join(["running"] * 300)  # 2399 chars, no punctuation
        pairs = split_unit(text)
        self.assert_lossless(text, pairs)
        self.assertGreaterEqual(len(pairs), 12)

    def test_never_splits_inside_a_word_or_a_number(self):
        word = "অ" * 150
        text = f"{word} {word}।"
        self.assertEqual(split_unit(text), [(word, " "), (word + "।", "")])
        with self.assertRaises(ValueError):
            split_unit("x" * 201)
        text = "sum " * 40 + "1,000,000 and 10:30 " + "more " * 20 + "end."
        pairs = split_unit(text)
        self.assert_lossless(text, pairs)
        self.assertFalse(any(p[-1].isdigit() and sep == "" for p, sep in pairs[:-1]))

    def test_bengali_danda_inside_a_sentence(self):
        a = " ".join(["তিনি বাগানে ফিরে এলেন"] * 6)
        b = " ".join(["শিশুরা খেলা করছিল"] * 6)
        for mark in ("॥", ","):
            text = f"{a}{mark} {b}।"
            pairs = split_unit(text)
            self.assert_lossless(text, pairs)
            self.assertEqual(_parts(pairs), [f"{a}{mark}", f"{b}।"])

    def test_clause_mark_before_a_closing_quote(self):
        a = " ".join(["he said the garden was his own"] * 4)
        text = f"“{a},” " + ("and then he built a wall " * 4) + "around it."
        pairs = split_unit(text)
        self.assert_lossless(text, pairs)
        self.assertEqual(pairs[0], (f"“{a},”", " "))

    def test_long_bengali_paragraph_units_and_pauses(self):
        clause = "তিনি অনেক দিন পরে বাগানে ফিরে এসে দেখলেন যে শিশুরা সেখানে খেলা করছে"
        long_sentence = ",—".join([clause] * 8) + "।"
        text = f"ছোট বাক্য। {long_sentence} শেষ।"
        scene = {"scene_id": "s1", "blocks": [{"anchor_id": "a", "kind": "paragraph", "text": text}]}
        units = voice_units(scene, PRESET, None, "bn")
        parts = block_parts(text, "bn")
        self.assertEqual([u["text"] for u in units], [p for p, _, _ in parts])
        self.assertEqual("".join(u["text"] + j for u, (_, _, j) in zip(units, parts)), text)
        self.assertTrue(all(len(u["text"]) <= MAX_UNIT_CHARS for u in units))
        self.assertGreater(len(units), 3)
        self.assertEqual([u["unit_key"] for u in units],
                         [f"s1-{i:03d}" for i in range(1, len(units) + 1)])
        pauses = [u["pause_after_ms"] for u in units]
        self.assertEqual(pauses[0], 400)  # "ছোট বাক্য।" ends its sentence
        self.assertEqual(pauses[-2], 400)  # last part of the long sentence keeps the sentence rule
        self.assertEqual(pauses[-1], 800)  # paragraph end
        self.assertEqual(set(pauses[1:-2]), {CLAUSE_PAUSE_MS})

    def test_split_last_part_of_a_heading_keeps_the_heading_pause(self):
        text = ", ".join(["a long heading phrase that goes on"] * 10)
        scene = {"scene_id": "s1", "blocks": [{"anchor_id": "h", "kind": "heading", "text": text}]}
        pauses = [u["pause_after_ms"] for u in voice_units(scene, PRESET, None)]
        self.assertEqual(pauses[-1], 1200)
        self.assertEqual(set(pauses[:-1]), {CLAUSE_PAUSE_MS})


class ProductionSourceTests(unittest.TestCase):
    """Every real title (read-only): units fit the limit and reproduce the book's text exactly."""

    def test_every_production_source_fits_and_is_lossless(self):
        root = _production_root()
        if root is None:  # V1 M-5: inside the repository checkout the data must be there
            here = Path(__file__).resolve().parents
            repo = next((p for p in here if (p / ".git").exists()
                         and (p / "skills" / "earnalism-audiovisual").is_dir()), None)
            if repo is not None:
                self.fail(f"{repo} has no production/audiovisual: the real-data check cannot run")
            self.skipTest("not inside the repository checkout (a copy of the skill on its own)")
        sources = sorted(root.glob("*/source.json"))
        self.assertTrue(sources)
        for src_path in sources:
            with self.subTest(title=src_path.parent.name):
                source = json.loads(src_path.read_text(encoding="utf-8"))
                lang = source["language"]
                plan_path = src_path.parent / "plan.json"
                preset = (json.loads(plan_path.read_text(encoding="utf-8"))["voice"]
                          if plan_path.is_file() else cli._story_preset(lang))
                self.assertEqual(preset["description"], cli._story_preset(lang)["description"])
                block_texts = []
                for f in plan_film(source)["films"]:
                    for sc in f["scenes"]:
                        units = voice_units(sc, preset, None, lang)
                        parts = [p for b in sc["blocks"] for p in block_parts(b["text"], lang)]
                        self.assertEqual([u["text"] for u in units], [p for p, _, _ in parts])
                        k = 0
                        for b in sc["blocks"]:  # every block rebuilt byte for byte
                            n = len(block_parts(b["text"], lang))
                            said = "".join(u["text"] + j for u, (_, _, j)
                                           in zip(units[k:k + n], parts[k:k + n]))
                            self.assertEqual(said, _norm(b["text"]))
                            block_texts.append(said)
                            k += n
                        for u in units:
                            self.assertLessEqual(len(u["text"]), MAX_UNIT_CHARS, u["unit_key"])
                            self.assertEqual(u["description"], preset["description"])
                        self.assertEqual([u["unit_key"] for u in units],
                                         [f"{sc['scene_id']}-{i:03d}"
                                          for i in range(1, len(units) + 1)])
                paragraphs = [_norm(p["text"]) for u in source["units"] for p in u["paragraphs"]]
                self.assertEqual(" ".join(block_texts), " ".join(paragraphs))


if __name__ == "__main__":
    unittest.main()
