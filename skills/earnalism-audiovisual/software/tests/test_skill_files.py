"""The skill text: frontmatter, references, stage-skill delegation and the byte-identical mirror."""
import json
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
REPO = next(p for p in SKILL.parents if (p / "AGENTS.md").is_file())
MIRROR = REPO / ".agents" / "skills" / "earnalism-audiovisual"
CANONICAL = REPO / "skills" / "earnalism-audiovisual"
STAGE_SKILLS = ("earnalism-book-production", "earnalism-audiobook-go-live",
                "earnalism-audiobook-score", "earnalism-video", "earnalism-covers",
                "earnalism-book-audiovisual")
REFERENCES = ("earnalism-voice.md", "film-recipe.md", "reel-recipe.md", "free-stack.md",
              "compute-budget.md", "production-record.md", "publishing.md", "pressure-tests.md",
              "colab-exchange.md", "modal-route.md", "choose.md", "reference-pipeline.md")


def _frontmatter(text: str) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise AssertionError("SKILL.md has no frontmatter")
    out = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def _files(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): p for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


class DeletedModalCommandDocsTests(unittest.TestCase):
    """The HTTPS Modal route was deleted (review M1): SKILL.md names none of its commands or options."""

    def test_skill_md_names_no_deleted_modal_command(self):
        text = (CANONICAL / "SKILL.md").read_text(encoding="utf-8")
        for gone in ("modal-https-run", "modal-status", "job --via", "--via modal"):
            self.assertNotIn(gone, text)
        for line in text.splitlines():
            if "`close`" in line:
                self.assertNotIn("--usd` for", line)   # close has no --usd; modal-settle does

    def test_close_really_has_no_usd_option(self):
        from eav import cli
        with self.assertRaises(SystemExit):
            cli._parser().parse_args(["close", "j", "--root", "r", "--reason", "x", "--usd", "1"])


class ModalCapDocsTests(unittest.TestCase):
    def test_docs_name_the_configured_cap(self):
        rates = json.loads((CANONICAL.parents[1] / "production" / "audiovisual" / "rates.json").read_text(encoding="utf-8"))
        month, title = float(rates["modal_month_cap_usd"]), float(rates["modal_title_cap_usd"])
        for rel in ("SKILL.md", "references/modal-route.md", "references/new-title-runbook.md"):
            text = " ".join((CANONICAL / rel).read_text(encoding="utf-8").split())
            self.assertIn(f"US${title:g}", text, f"{rel}: the title cap in rates.json")
        for rel in ("SKILL.md", "references/modal-route.md", "references/new-title-runbook.md"):
            text = " ".join((CANONICAL / rel).read_text(encoding="utf-8").split())
            self.assertIn(f"US${month:.2f}", text, rel)   # the docs follow rates.json, never the other way round
            self.assertIn("modal_month_cap_usd", text, rel)
            for old in ("refuses past US$100", "hard cap US$100", "US$100 a month)"):
                self.assertNotIn(old, text, f"{rel}: {old}")

    def test_no_module_level_cap_constant_in_the_code(self):
        """One cap source (owner decision of 29 Nov 2026): every Modal cap is read from rates.json
        (modal_month_cap_usd, modal_title_cap_usd); no code names a module-level dollar cap."""
        for p in (CANONICAL / "software" / "eav").glob("*.py"):
            src = p.read_text(encoding="utf-8")
            for name in ("MODAL_MONTH_CAP_USD", "MODAL_TITLE_CAP_USD"):
                self.assertNotIn(name, src, p.name)


class SkillFileTests(unittest.TestCase):
    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_skill_frontmatter(self):
        fm = _frontmatter(self.text)
        self.assertEqual(fm["name"], "earnalism-audiovisual")
        self.assertTrue(fm["description"].startswith(
            "Use when the owner names a book (English or Bengali) and wants its audiobook film, "
            "story reels or audiovisual package"))
        self.assertLessEqual(len(fm["description"]), 1024)
        self.assertLess(len(self.text.splitlines()), 260)

    def test_scene_voice_is_documented(self):
        for word in ("scene-voice", "film-estimate", "stills_candidates"):
            self.assertIn(word, self.text)

    def test_skill_mentions_every_stage_skill(self):
        for name in STAGE_SKILLS:
            self.assertIn(f"`{name}`", self.text, name)

    def test_references_exist_and_are_linked(self):
        for name in REFERENCES:
            self.assertTrue((SKILL / "references" / name).is_file(), name)
            self.assertIn(f"references/{name}", self.text, name)

    def test_stop_conditions_named(self):
        low = self.text.lower()
        for phrase in ("no cleared source", "budget exceeded", "import held", "qc failure",
                       "stream", "public-domain"):
            self.assertIn(phrase, low, phrase)

    def test_narration_only_is_documented(self):
        for phrase in ("--narration-only", "narration-only-approval.json",
                       "the owner approved the exact take set", "score gate still applies",
                       "`Next:` line", "attach_audiovisual_audio stage"):
            self.assertIn(phrase, self.text, phrase)
        pub = (SKILL / "references" / "publishing.md").read_text(encoding="utf-8")
        for phrase in ("--narration-only", "narration_only_release", "dry_narration",
                       "future design change"):
            self.assertIn(phrase, pub, phrase)

    def test_reel_recipe_documents_clips_spec(self):
        text = (SKILL / "references" / "reel-recipe.md").read_text(encoding="utf-8")
        self.assertIn("## Clips spec", text)
        for key in ("art_dir", "prior_attempt_evidence", "shots", '"id"', '"image"', '"seed"',
                    '"prompt"', "l4-balanced-v2"):
            self.assertIn(key, text, key)

    def test_pressure_results_recorded(self):
        text = (SKILL / "references" / "pressure-tests.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("Observed with the skill (2026-11-23): PASS"), 3)

    def test_mirror_identical(self):
        canon, mirror = _files(CANONICAL), _files(MIRROR)
        self.assertTrue(canon, "canonical skill folder is empty")
        self.assertEqual(sorted(canon), sorted(mirror))
        for rel, path in canon.items():
            self.assertEqual(path.read_bytes(), mirror[rel].read_bytes(), rel)

    def test_colab_exchange_documented_and_never_committed(self):
        text = (SKILL / "references" / "colab-exchange.md").read_text(encoding="utf-8")
        for phrase in ("RUN = True", "exchange-stage", "presign_colab_exchange", "--signed",
                       "exchange-collect", "Render one-off job", "never in record.json",
                       "reel_clips"):
            self.assertIn(phrase, text, phrase)
        self.assertIn("exchange", self.text.lower())
        ignored = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("production/**/exchange.json", ignored)

    def test_english_voice_tables_mirrored(self):
        # spec 2026-11-29 section 7: the English voices and expressive table, beside the Bengali ones
        for name in ("voices.json", "voices-en.json", "expressive.json", "expressive-en.json"):
            canon = CANONICAL / "references" / name
            self.assertTrue(canon.is_file(), name)
            self.assertEqual(canon.read_bytes(), (MIRROR / "references" / name).read_bytes(), name)
        voice = (SKILL / "references" / "earnalism-voice.md").read_text(encoding="utf-8")
        for phrase in ("references/voices-en.json", "references/expressive-en.json",
                       "Thoma, Raghav, Kabir", "Mary, Tisha, Priya"):
            self.assertIn(phrase, voice, phrase)
        self.assertIn("references/voices-en.json", self.text)

    def test_pipeline_doc_points_to_entry_point(self):
        doc = (REPO / "docs" / "EARNALISM_AUDIOVISUAL_PIPELINE.md").read_text(encoding="utf-8")
        self.assertIn("`earnalism-audiovisual`", doc)

    def test_publishing_says_staging_needs_the_film_profile_for_now(self):
        text = " ".join((SKILL / "references" / "publishing.md").read_text(encoding="utf-8").split())
        self.assertIn("attach_audiovisual_audio", text)
        self.assertRegex(text, r"--profile film[^.]*until[^.]*interface note")


    def _ref(self, name):
        return " ".join((SKILL / "references" / name).read_text(encoding="utf-8").split())

    def test_film_recipe_states_rules_r1_to_r11(self):
        text = self._ref("film-recipe.md")
        for n in range(1, 12):
            self.assertRegex(text, rf"\bR{n}\b", f"R{n}")
        for phrase in ("plan-shots", "no holds", "6 s", "24 fps", "--shots", "glide", "film_clips",
                       "reference scene", "scene 14", "J- or L-cut", "1.5 dBTP", "17 dB"):
            self.assertIn(phrase.lower(), text.lower(), phrase)

    def test_cheap_film_limit_is_documented_as_r12(self):
        """Owner, 29 Nov 2026 ("C plus B"): Wan clips for key beats only. R1-R11 are taken, so the limit is R12."""
        recipe, runbook = self._ref("film-recipe.md"), self._ref("new-title-runbook.md")
        for text in (recipe, runbook):
            for phrase in ("R12", "max_wan_shots_per_scene", "film_max_wan_shots_per_scene", "--allow-wan-over", "--reason"):
                self.assertIn(phrase, text, phrase)
        for phrase in ("US$", "glide", "scene 14", "not re-judged", "6 s", "batching lowers it", "only the owner",
                       "four clips", "not clips"):
            self.assertIn(phrase.lower(), recipe.lower(), phrase)
        for phrase in ("R12", "--allow-wan-over", "film_max_wan_shots_per_scene"):
            self.assertIn(phrase, self.text, phrase)

    def test_voice_reference_names_v4_and_redo_gate(self):
        text = self._ref("earnalism-voice.md")
        for phrase in ("Eleven v4", "passage", "retime", "voicecheck", "--profile",
                       "redo", "voicecheck-profile.json", "24 November 2026", "eleven_v3",
                       "never open a passage on a bare"):
            self.assertIn(phrase, text, phrase)

    def test_free_stack_excludes_depth_base_large(self):
        text = self._ref("free-stack.md")
        self.assertIn("Depth-Anything-V2-Small", text)
        self.assertRegex(text, r"Base and Large[^.]*(non-commercial|excluded|refused)")
        for phrase in ("Wan 2.2 TI2V-5B", "MediaPipe", "OWLv2", "Whisper", "MIT"):
            self.assertIn(phrase, text, phrase)

    def test_free_stack_names_dinov2_not_clip(self):
        text = self._ref("free-stack.md")
        self.assertIn("DINOv2", text)
        self.assertRegex(text, r"CLIP[^.]*(excluded|out of scope|not used)")
        table = "\n".join(l for l in (SKILL / "references" / "free-stack.md").read_text(
            encoding="utf-8").splitlines() if l.startswith("|"))
        self.assertNotIn("CLIP-image", table)

    def test_skill_md_stage_order(self):
        order = ["voice", "retime", "voicecheck", "scene-timing", "plan-shots", "stills", "pick", "film_clips",
                 "music", "cue", "film --shots", "qc", "owner review"]   # C3: the route Next: walks
        flow = next(l for l in self.text.splitlines() if "plan-shots" in l and "film_clips" in l
                    and "owner review" in l)
        pos = [flow.index(k) for k in order]
        self.assertEqual(pos, sorted(pos), flow)
        self.assertNotIn("a fixed 60 CU", self.text)
        self.assertIn("title-caps.json", self.text)
        self.assertNotIn("fixed 60 CU", self._ref("compute-budget.md"))

    def test_pressure_tests_cover_cinematic_scenarios(self):
        text = self._ref("pressure-tests.md")
        for phrase in ("hold", "regenerate", "9 s glide", "split", "music borrowed",
                       "one cue per scene", "T5", "voicecheck", "country-limited"):
            self.assertIn(phrase, text, phrase)
        self.assertEqual(text.count("Observed with the skill (2026-11-23): PASS"), 3)


    def test_docs_claim_nothing_beyond_the_code(self):
        voice = self._ref("earnalism-voice.md")
        # Task 13 is built: the docs describe the route and keep no "not yet built" for it
        self.assertNotRegex(voice, r"(?i)(passage|v4)[^.]*not yet built")
        self.assertIn("Built (Task 13)", voice)
        for phrase in ("split-passages", "voice.json", "model_id", "A scene\nwith a failed passage is not joined".replace("\n", " "), "passages_checked", "median measured rate",
                       "40 ms equal-power crossfades", "unchanged", "0.85 s in", "--accept", "3 different takes",
                       "calibrated_limits", "never a redo"):
            self.assertIn(phrase, voice, phrase)
        self.assertIn("eleven_v3", voice)
        self.assertIn("film/film-NN/voice/<scene>.wav", voice)
        # Task 14 is built: the voice reference describes the word check and keeps no "not yet built" for it
        self.assertNotRegex(voice, r"(?i)(whisper|word check)[^.]*not yet built")
        self.assertIn("Word check (built, Task 14; failure code `words`)", voice)
        for phrase in ("words_cell.py.txt", "--transcripts", "--sources", "words_cer_median", "0.15", "provisional",
                       '"not_run": ["words"]', "different file bytes", "WARNING", "ZWNJ/ZWJ", "not a job kind"):
            self.assertIn(phrase, voice, phrase)
        self.assertTrue((SKILL / "software" / "eav" / "templates" / "words_cell.py.txt").is_file())
        self.assertIn("failing takes", voice)
        self.assertIn("same-named", voice)
        recipe = self._ref("film-recipe.md")
        # I8: the motion gate is built; the docs describe it as built and list the command
        self.assertNotRegex(recipe, r"(?i)motion gate[^.]*not yet built")
        self.assertIn("Per-clip motion gate (built", recipe)
        self.assertIn("`motiongate`", self.text)
        self.assertIn("`scene-timing`", self.text)
        # I8: the rules table says what is enforced and what is reviewer only, never "all enforced"
        self.assertNotIn("all enforced", recipe)
        self.assertIn("reviewer only (not enforced)", recipe)
        for gap in ("4 s minimum", "day/night match", "eye colour, mole, jewellery, sari border", "Layer grades"):
            self.assertIn(gap, recipe, gap)
        # the passage crossfades are 40 ms, never the old 10 ms (main's room-tone beds keep their own 10 ms fades)
        self.assertNotRegex(recipe, r"10 ms (equal-power )?crossfade")
        self.assertNotRegex(self._ref("earnalism-voice.md"), r"10 ms (equal-power )?crossfade")
        self.assertIn("film_clips notebooks are inert", self.text)
        self.assertNotIn("Task 14", self._ref("free-stack.md"))
        self.assertRegex(self._ref("free-stack.md"), r"Whisper.*words_cell\.py\.txt.*--transcripts")
        self.assertNotIn("Task 14", self._ref("model-licences.md"))
        self.assertIn("apache-2.0", self._ref("model-licences.md").split("**Whisper**")[1][:700])
        self.assertNotIn("held still", recipe)
        sec5 = recipe[recipe.index("## 5. Voice first"):recipe.index("## 6.")]
        self.assertRegex(sec5, r"`split-passages film-NN`")
        self.assertRegex(sec5, r"Still available: one `eleven_v3` take per scene via `import-take`")
        self.assertIn("40 ms", sec5)
        self.assertNotIn("Task 13", sec5)
        self.assertNotIn("stills share a file hash", recipe)
        self.assertNotIn("stills share a file hash", self._ref("pressure-tests.md"))
        self.assertNotIn("one tagged take per 15", self.text)
        self.assertNotRegex(self.text, r"not yet built[^|]*Task 13")
        self.assertIn("`split-passages film-NN`", self.text)
        self.assertNotIn("Task 13", self._ref("production-record.md"))
        row4 = next(l for l in self.text.splitlines() if l.startswith("| 4 |"))
        self.assertEqual(row4.count("|"), 5)
        self.assertIn("earnalism-video", row4)
        self.assertRegex(self._ref("model-licences.md"), r"MediaPipe.{0,80}declared")

    def test_references_promise_no_on_screen_ai_credit(self):
        """R9 (owner, 28 Nov 2026): no AI notice is shown on screen in any film or reel; the disclosure lives in
        the file metadata and on Maison. Final review Important 2: a licence doc still promised an end-card credit."""
        for name in sorted(p.name for p in (SKILL / "references").glob("*.md")):
            text = " ".join(self._ref(name).split())
            self.assertNotRegex(text, r"(?i)credit[^.]{0,80}AI-generated[^.]{0,80}end card", name)
            self.assertNotRegex(text, r"(?i)end card[^.]{0,80}AI-generated", name)
        licences = " ".join(self._ref("model-licences.md").split())
        self.assertIn("the AI disclosure lives off-screen, written into each media file's metadata", licences)

    def test_runbook_names_only_real_commands(self):
        from eav import cli
        text = (SKILL / "references" / "new-title-runbook.md").read_text(encoding="utf-8")
        used = set(re.findall(r"python3 -m eav\.cli ([a-z][a-z-]*)", text))
        self.assertTrue(used)
        self.assertLessEqual(used, set(cli.COMMANDS), used - set(cli.COMMANDS))
        for must in ("lookbook-check", "plan-shots", "cost-report", "film", "qc", "adopt", "import"):
            self.assertIn(must, used, must)
        self.assertIn("references/new-title-runbook.md", self.text)
        self.assertRegex(text, r"(?i)estimate")
        self.assertIn("বিচারক scene 14", text)

    def test_docs_quote_the_done_guard_and_the_naming_rule_as_the_code_says_them(self):
        """Owner, 29 Nov 2026: the already-done guard and "-r1 means a fix" are worded in the docs as in the code."""
        from eav import budget, cli
        import inspect
        code = inspect.getsource(cli._refuse_done) + inspect.getsource(cli._require_fix_base)
        done = ("A finished job is never built or staged again (a second run is billed again); nothing was built, "
                "reserved, uploaded or staged.")
        self.assertIn(done.split(" (a second")[0], code)
        budget_md = " ".join((SKILL / "references" / "compute-budget.md").read_text(encoding="utf-8").split())
        self.assertIn(done, budget_md)
        self.assertIn("holds a settled entry for it (<units> CU settled)", budget_md)
        self.assertIn("record.json shows it imported and collected", budget_md)
        for name in ("SKILL.md", "references/new-title-runbook.md", "references/compute-budget.md"):
            text = " ".join((SKILL / name).read_text(encoding="utf-8").split())
            self.assertIn(budget.FIRST_ATTEMPT_RULE, text, name)
        self.assertNotIn("counts every id carrying", (SKILL / "references" / "new-title-runbook.md").read_text())
        self.assertNotIn("Re-run convention: every id carrying -rN", inspect.getsource(budget))

    def test_minute_anomaly_checklist_and_face_gate_documented(self):
        """Owner request 28 Nov 2026: the operator goes through a minute anomaly checklist before sending any cut,
        on the face close-up sheet the face gate draws."""
        sec = " ".join(self.text[self.text.index("## Minute anomaly review"):self.text.index("## Stop conditions")].split())
        for item in ("**Eyes**", "**Hands and fingers**", "**Faces**", "**Jewellery and costume**", "**Background**",
                     "**Objects**"):
            self.assertIn(f"- [ ] {item}", sec, item)
        for phrase in ("pupil", "fingers", "moles", "age", "glows", "LEDs", "text", "numbers", "wires",
                       "modern objects", "duplicated", "melting", "qc/<scene>-faces.jpg", "`film --shots`",
                       "faces:<key>", "facegate <clip|still|folder>", "unassessed"):
            self.assertIn(phrase, sec, phrase)
        self.assertIn("`facegate`", self.text)
        recipe = self._ref("film-recipe.md")
        for phrase in ("eav/facegate.py", "double pupil", "missing pupil", "not_run:faces", "faces:<key>",
                       "Identity and age drift is not measured", "f01s014-9p"):
            self.assertIn(phrase, recipe, phrase)
        self.assertRegex(self._ref("model-licences.md"), r"face and eye gate.{0,120}\*\*no model\*\*")


if __name__ == "__main__":
    unittest.main()


class FinalFixWaveDocsTests(unittest.TestCase):
    """The final fix wave of the autonomy upgrade (29 Nov 2026): I-B, I-C, I-D and the held film row."""

    def _flat(self, path):
        return " ".join(path.read_text(encoding="utf-8").split())

    def test_one_checkout_rule_is_in_the_runbook_and_coordination(self):
        runbook = self._flat(CANONICAL / "references" / "new-title-runbook.md")
        coord = self._flat(REPO / "docs" / "COORDINATION.md")
        spending = coord.split("## Spending")[1].split("## ")[0]
        for text in (runbook, spending):
            for phrase in ("Colab bookings through orchestrate happen in one checkout at a time",
                           "git pull", "production/audiovisual/allowance-ledger.json", "before `orchestrate --run`",
                           "commit and push the ledger right after"):
                self.assertIn(phrase, text, phrase)

    def test_runbook_title_limit_only_lowers_and_used_prompts_stay(self):
        runbook = self._flat(CANONICAL / "references" / "new-title-runbook.md")
        recipe = self._flat(CANONICAL / "references" / "film-recipe.md")
        for text in (runbook, recipe):
            self.assertIn("may only lower", text)
            self.assertNotIn("value wins", text)
        self.assertIn("A used prompt stays in codex-prompts/ until its jobs are imported or closed", runbook)
        self.assertIn("Do not hand it over again", runbook)
        self.assertNotIn("waiting for the Codex run in", runbook)
        self.assertIn("built outside orchestrate", runbook)

    def test_skill_md_held_film_row_states_the_29_november_facts(self):
        text = self._flat(CANONICAL / "SKILL.md")
        self.assertNotIn("Maison film path not built yet", text)
        row = next(ln for ln in (CANONICAL / "SKILL.md").read_text(encoding="utf-8").splitlines()
                   if "attach_audiovisual_film" in ln)
        for phrase in ("no film player", "private-R2 film grant", "attach_audiovisual_film", "VIDEO_PROVIDER",
                       "film-score", "qc", "private review copy", "stage nothing on Maison", "video clearance",
                       "Yes, on Watch", "Cloudflare Stream", "full film", "public", "unsigned or long-lived R2 URL"):
            self.assertIn(phrase, row, phrase)


class MakeDocsTests(unittest.TestCase):
    def test_make_is_documented(self):
        skill = (CANONICAL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`make`", skill)
        self.assertIn("(references/make.md)", skill)
        self.assertLess(len(skill.splitlines()), 260)
        ref = (CANONICAL / "references" / "make.md").read_text(encoding="utf-8")
        for phrase in ("eav.make-state/1", "make-quote --record", "AI translation", "modal_title_cap_usd",
                       "title-caps.json", "MONTHLY_CREDITS"):
            self.assertIn(phrase, ref, phrase)


    def test_closing_key_of_orchestrate_json_is_documented(self):
        ref = " ".join((CANONICAL / "references" / "make.md").read_text(encoding="utf-8").split())
        self.assertIn('### The `"closing"` key of `orchestrate.json`', ref)
        for phrase in ('"closing"', "split-takes", "never invents", "--closing"):
            self.assertIn(phrase, ref, phrase)

class SourceDocsTests(unittest.TestCase):
    def test_sources_are_documented(self):
        skill = (CANONICAL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/sources.md", skill)
        self.assertLess(len(skill.splitlines()), 260)
        src = (CANONICAL / "references" / "sources.md").read_text(encoding="utf-8")
        for phrase in ("eav.source-rights/1", "public_domain", "owner_licence", "owned_original",
                       "contracts/publication-policy.json", "a URL is never a source", "rebase-source",
                       "AI translation"):
            self.assertIn(phrase, src, phrase)
        mk = (CANONICAL / "references" / "make.md").read_text(encoding="utf-8")
        for phrase in ('"text"', '"series"', "is_idle"):
            self.assertIn(phrase, mk, phrase)


class StylePackDocsTests(unittest.TestCase):
    def test_style_packs_are_documented(self):
        skill = (CANONICAL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/style-packs.md", skill)
        self.assertLess(len(skill.splitlines()), 260)
        doc = (CANONICAL / "references" / "style-packs.md").read_text(encoding="utf-8")
        for phrase in ("eav.style-pack/1", "make-confirm", "a proposal is never a decision", "rights",
                       "owned-composition", "AI translation"):
            self.assertIn(phrase, doc, phrase)
        mk = (CANONICAL / "references" / "make.md").read_text(encoding="utf-8")
        for phrase in ("input_confirmed", "waiting.input", "make-confirm"):
            self.assertIn(phrase, mk, phrase)


class LanguagesDocsTests(unittest.TestCase):
    def test_languages_documented(self):
        skill = (CANONICAL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/languages.md", skill)
        self.assertLess(len(skill.splitlines()), 260)
        doc = (CANONICAL / "references" / "languages.md").read_text(encoding="utf-8")
        for phrase in ("translations[lang]", "AI translation", "R13", "adopt", "never translated"):
            self.assertIn(phrase, doc, phrase)
        mk = (CANONICAL / "references" / "make.md").read_text(encoding="utf-8")
        for phrase in ("eav.narration-order/1", "eleven reserve --order", "--accept-score", "waiting.lang",
                       "held_no_text"):
            self.assertIn(phrase, mk, phrase)


class RubricAndPromoDocsTests(unittest.TestCase):
    def _read(self, *parts):
        return (CANONICAL.joinpath(*parts)).read_text(encoding="utf-8")

    def test_rubric_and_promo_documented(self):
        skill = self._read("SKILL.md")
        self.assertIn("references/quality-rubric.md", skill)
        self.assertIn("references/promo.md", skill)
        self.assertLess(len(skill.splitlines()), 260)
        rubric = " ".join(self._read("references", "quality-rubric.md").split())
        for phrase in ("eav.rubric-report/1", "not_run", "make-review", "never waivable", "a proposal"):
            self.assertIn(phrase, rubric, phrase)
        promo = " ".join(self._read("references", "promo.md").split())
        for phrase in ("eav.promo-draft/1", "AI translation", "soft", "nothing is uploaded", "R14"):
            self.assertIn(phrase, promo, phrase)
        make = " ".join(self._read("references", "make.md").split())
        for phrase in ("waiting.review", "make/p5_aware", "make-review",
                       "## The rubric and the promotional drafts (P5)"):
            self.assertIn(phrase, make, phrase)

    def test_every_rubric_item_is_listed_with_its_status(self):
        import json
        doc = json.loads(self._read("references", "quality-rubric.json"))
        text = self._read("references", "quality-rubric.md")
        rows = {}
        for line in text.splitlines():
            m = re.match(r"\| `([a-z_]+\.[a-z_]+)` \|", line)
            if m:
                rows[m.group(1)] = line
        self.assertEqual(sorted(rows), sorted(i["id"] for i in doc["items"]))
        for item in doc["items"]:
            line = rows[item["id"]]
            self.assertIn("blocking" if item["blocking"] else "advisory", line, item["id"])
            self.assertIn("waivable" if item["waivable"] else "never waivable", line, item["id"])
            for key in ("min", "max", "range", "target"):
                if key in item:
                    self.assertIn(item[key], line, item["id"])

    def test_promo_docs_state_the_rules(self):
        promo = " ".join(self._read("references", "promo.md").split())
        for phrase in ("LETTERBOXED", "never burned in", "never cropped", "film-01", "G5", "G6", "never invents",
                       "a hook only", "make-review --root R --slot promo", "blocked"):
            self.assertIn(phrase, promo, phrase)

