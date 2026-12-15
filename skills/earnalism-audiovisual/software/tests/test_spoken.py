"""Spoken forms (eav.spoken): a respelling sent to ElevenLabs only, and an owner-chosen caption reading.

Owner feedback of 12 Dec 2026 (Thakurda items 8a, 8b, 8e). No network, no credits."""
import json
import unittest

from eav import eleven, film, spoken

from tests.test_eleven import LedgerTest, _sha, run


def _doc(*forms):
    return {"schema": spoken.SCHEMA, "forms": [dict({"why": "owner 12 Dec 2026"}, **f) for f in forms]}


TOIL = {"scene": "f01s002", "take_id": "f01s002-t01", "book": "তৈল", "spoken": "তৈলো"}
ZAMINDAR = {"scene": "f01s001", "take_id": "f01s001-t01", "book": "জমিদারের এককালে",
            "spoken": "জমিদারেরা এককালে", "caption": "জমিদারেরা এককালে"}


class SpokenFormsTest(unittest.TestCase):
    def test_apply_replaces_whole_words_outside_tags(self):
        s = "[wry] নিজের তৈল নিজে, তৈলের দাম [তৈল] তৈল।"
        self.assertEqual(spoken.apply(s, [TOIL]), "[wry] নিজের তৈলো নিজে, তৈলের দাম [তৈল] তৈলো।")

    def test_apply_refuses_a_form_whose_book_text_is_missing(self):
        with self.assertRaisesRegex(ValueError, "not in the tagged script"):
            spoken.apply("[wry] তৈলের দাম", [TOIL])

    def test_validate_refuses_bad_forms(self):
        for bad, msg in ((dict(TOIL, take_id="f01s003-t01"), "not a take of scene"),
                         (dict(TOIL, spoken="[softly] তৈলো"), "audio tag"),
                         (dict(TOIL, spoken="তৈল"), "changes nothing"),
                         ({k: v for k, v in TOIL.items() if k != "book"}, "no book")):
            with self.subTest(msg=msg), self.assertRaisesRegex(ValueError, msg):
                spoken.validate(_doc(bad))
        with self.assertRaisesRegex(ValueError, "no why"):
            spoken.validate({"schema": spoken.SCHEMA, "forms": [TOIL]})
        with self.assertRaisesRegex(ValueError, "repeats"):
            spoken.validate(_doc(TOIL, TOIL))

    def test_caption_units_apply_only_captioned_forms_of_their_scene(self):
        units = [{"unit_key": "f01s001-001", "text": "প্রথম পরিচ্ছেদ।"},
                 {"unit_key": "f01s001-002", "text": "নয়নজোড়ের জমিদারের এককালে বাবু বলিয়া"},
                 {"unit_key": "f01s002-001", "text": "নিজের তৈল নিজে"},
                 {"unit_key": "f01s009-001", "text": "নয়নজোড়ের জমিদারের এককালে"}]
        out = spoken.caption_units(units, _doc(ZAMINDAR, TOIL))
        self.assertEqual([u["text"] for u in out], ["প্রথম পরিচ্ছেদ।", "নয়নজোড়ের জমিদারেরা এককালে বাবু বলিয়া",
                                                    "নিজের তৈল নিজে", "নয়নজোড়ের জমিদারের এককালে"])
        self.assertEqual(units[1]["text"], "নয়নজোড়ের জমিদারের এককালে বাবু বলিয়া")   # the input is not changed
        self.assertIs(spoken.caption_units(units, None), units)
        srt = film.subtitles([{"unit_key": "f01s001-002", "start": 0.0, "end": 3.0}], out)
        self.assertIn("জমিদারেরা এককালে", srt)
        with self.assertRaisesRegex(ValueError, "no caption text of scene f01s001"):
            spoken.caption_units(units[2:], _doc(ZAMINDAR))

    def test_caption_follows_only_a_form_the_current_voice_says(self):
        units = [{"unit_key": "f01s001-002", "text": "নয়নজোড়ের জমিদারের এককালে বাবু"}]
        self.assertIs(spoken.caption_units(units, _doc(ZAMINDAR), voiced=set()), units)   # not voiced yet
        out = spoken.caption_units(units, _doc(ZAMINDAR),
                                   voiced={("f01s001-t01", "জমিদারের এককালে", "জমিদারেরা এককালে")})
        self.assertEqual(out[0]["text"], "নয়নজোড়ের জমিদারেরা এককালে বাবু")

    def test_voiced_forms_reads_the_take_in_force_of_the_current_job(self):
        from unittest import mock
        from eav import cli
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        gen = lambda forms: {"generation": {"spoken": {"forms": forms}} if forms else {"generation": {}}}
        (d / "a.json").write_text(json.dumps({"takes": [{"take_id": "f01s001-t01", **gen([])},
                                                        {"take_id": "f01s005-t03", **gen([])}]}))
        (d / "b.json").write_text(json.dumps({"takes": [{"take_id": "f01s001-t01", **gen(
            [{"book": "জমিদারের এককালে", "spoken": "জমিদারেরা এককালে"}])}]}))
        src = {"job_id": "n1", "manifest": d / "a.json", "redo": None, "imported": True, "retired": False, "order": 1}
        redo = {"job_id": "n1-u1", "manifest": d / "b.json", "redo": {"source_job_id": "n1"}, "imported": True,
                "retired": False, "order": 2}
        with mock.patch.object(cli, "_latest_job", return_value=src), mock.patch.object(cli, "_jobs",
                                                                                      return_value=[src, redo]):
            self.assertEqual(cli._voiced_forms(None, "film-01"),
                             {("f01s001-t01", "জমিদারের এককালে", "জমিদারেরা এককালে")})
            redo["retired"] = True
            self.assertEqual(cli._voiced_forms(None, "film-01"), set())


class SpokenReserveTest(LedgerTest):
    def _forms(self, *forms):
        p = self.tmp / "spoken-forms.json"
        p.write_text(json.dumps(_doc(*forms), ensure_ascii=False), encoding="utf-8")
        return p

    def test_reserve_bills_and_keys_the_sent_text_and_keeps_the_book_script_hash(self):
        text = "বহু-বর্ত্তিকা-বিশিষ্ট প্রদীপের মত নিজের তৈল নিজে অল্পকালে নিঃশেষ করিয়া দিত।"
        script = "[wry] " + text
        plan, d = self._write("a", [("f01s002-t01", text)], {"f01s002-t01": script})
        forms = self._forms(TOIL)
        code, out = self._reserve(plan, d, 300000, "--spoken-forms", forms)
        self.assertEqual(code, 0, out)
        row, = self._rows()
        sent = script.replace("তৈল", "তৈলো")
        self.assertEqual(row["script_sha256"], _sha(script))      # issue/settle/import-take match the tagged file
        self.assertEqual(row["chars"], len(sent))
        self.assertEqual(row["spoken"]["sent_script_sha256"], _sha(sent))
        self.assertEqual(row["spoken"]["forms"], [{"book": "তৈল", "spoken": "তৈলো"}])
        self.assertEqual(row["key"], eleven.ledger_key("eleven_v3", row["voice_id"], {}, sent))
        code, out = run("eleven", "spoken", "--spoken-forms", forms, "--scripts", d, "--take", "f01s002-t01")
        self.assertEqual(code, 0, out)
        self.assertIn(sent, out)
        self.assertIn(_sha(sent), out)
        code, out = run("eleven", "issue", "--ledger", self.ledger, "--take", "f01s002-t01", "--script",
                        d / "f01s002-t01.txt")
        self.assertEqual(code, 0, out)

    def test_reserve_without_forms_is_unchanged_and_a_stale_form_is_refused(self):
        text = "নিজের তৈল নিজে শেষ করিয়া দিত।"
        plan, d = self._write("a", [("f01s002-t01", text)])
        code, out = self._reserve(plan, d, 300000, "--spoken-forms",
                                  self._forms(dict(TOIL, book="প্রদীপের", spoken="প্রোদীপের")))
        self.assertNotEqual(code, 0)
        self.assertIn("not in the tagged script", out)
        self.assertEqual(self._rows() if self.ledger.exists() else [], [])
        code, out = self._reserve(plan, d)
        self.assertEqual(code, 0, out)
        row, = self._rows()
        self.assertNotIn("spoken", row)
        self.assertEqual(row["chars"], len(text))


if __name__ == "__main__":
    unittest.main()
