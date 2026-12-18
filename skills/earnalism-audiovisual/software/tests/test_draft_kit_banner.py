"""The posting kit `eav social` writes is a draft: every text in it opens with the draft line (CR-01, 18 Dec 2026).

The cleared copy of a post comes only from `release-gate --verify --export-package`; the kit is written before any
release decision, so a text taken from it must say on its first line that it carries no publication clearance.
"""
import inspect
import unittest

from eav import cli, social


class DraftKitBannerTests(unittest.TestCase):
    def test_a_kit_text_opens_with_the_checklists_draft_line(self):
        text = cli._draft_kit_text("The Selfish Giant — Oscar Wilde\n\nbody")
        first = text.splitlines()[0]
        self.assertEqual(first, social.UPLOAD_CHECKLIST.splitlines()[0])
        self.assertTrue(first.startswith("DRAFT"))
        self.assertIn("no publication clearance", first)
        self.assertIn("release-gate --verify --export-package", first)
        self.assertTrue(text.endswith("The Selfish Giant — Oscar Wilde\n\nbody"))   # the post itself is unchanged

    def test_every_post_text_the_command_writes_goes_through_the_draft_line(self):
        source = inspect.getsource(cli.cmd_social)
        writes = [line for line in source.splitlines() if "path.write_text(" in line]
        self.assertEqual(len(writes), 2, writes)   # the film description and the reel post
        for line in writes:
            self.assertIn("_draft_kit_text(", line)
        self.assertIn("social.upload_checklist(", source)   # the checklist carries the same line from its template
        self.assertIn("DRAFT, no publication clearance", source)   # and the command says so when it ends

    def test_the_draft_description_makes_no_rights_claim(self):
        source = inspect.getsource(cli.cmd_social)   # CR3-04: no rights wording that no current PASS produced
        credit = next(line for line in source.splitlines() if 'f"Text: {args.author}' in line)
        self.assertIn('f"Text: {args.author}."', credit)
        for claim in ("public domain", "cleared", "licensed", "copyright-free", "royalty-free"):
            self.assertNotIn(claim, credit.lower())


if __name__ == "__main__":
    unittest.main()
