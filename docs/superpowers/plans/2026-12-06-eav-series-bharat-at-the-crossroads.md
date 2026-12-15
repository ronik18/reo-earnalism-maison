# eav series build ("Bharat at the Crossroads") Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the eav skill the small set of data files, gates and commands it lacks to turn a book manuscript into a series of chapter films (one film per chapter), and prepare the pilot chapter's paper artifacts, without spending, publishing or calling any provider.

**Architecture:** Reuse what exists: `series.py` (outline + cited scripts + reviewer fact-check + owner script sign-off), `season.py`, `facegate.py`, `shotlint.py`, `stylepacks.py`, `sourcerights.py`, `analytics.py`, `scripts/decide.py`. Add one data pack, one gate mode, one lint rule, and four small modules (`claims`, `bookseries`, `seriespack`, plus a `season` extension), each with a thin lazy CLI wrapper like `cmd_evolve`. Everything is advisory-or-hold: no module approves, schedules, uploads, pays or calls a service.

**Tech Stack:** Python 3 stdlib, OpenCV (already used by `facegate`), pytest. Skill root `skills/earnalism-audiovisual/` (called `S` below); code in `S/software/eav/`, tests in `S/software/tests/`, references in `S/references/`.

**Spec:** `docs/superpowers/specs/2026-12-06-eav-series-bharat-at-the-crossroads-design.md` (owner approved 6 Dec 2026). Read it and `AGENTS.md` first. Where this plan and the spec differ, the Rulings below record why.

## Terms (the spec conflated two words)

- **Episode (series)** = one chapter film = an eav **film** (`film-NN`). `season.py` already maps `episodes[].film`.
- **eav `episodes`** = the 3-5 minute parts that `episodes --plan` cuts *inside* a film (gate E1-E4 stays untouched; a 12-minute chapter film simply has 3-4 parts).
- **Title** = one eav title record for the whole book, slug `bharat-crossroads` (data, not code).

## Rulings (author's calls, to be checked by the owner)

- R-1 Cap and records: one title record holds 16 films. Owner, 6 Dec 2026: the US$10 cap is **per film** (record it per film in `title-caps.json` when a film's jobs begin; no task here does). **No task here runs a paid or Modal job.**
- R-2 Pilot uses the existing free stack only. Hosted-model routing is a separate design and plan; the owner has asked root to propose figures (900 vidIQ credits per film, 3,600 per month) and has not yet approved them.
- R-9 Owner, 6 Dec 2026: **English only** for this series (no Bengali or Hindi); the manuscript text is **final** (ignore `book.json`'s draft status); the subscription lives in all six active regions (IN, US, GB, SG, PH, TH); the sensitivity checklist and a wording audit run with the pilot's release pack at no cost, and any paid legal review waits for the owner.
- R-3 Spoken text is the book's own sentences, verbatim. Connective lines (promise at ~50 s, re-hooks, next-episode pointer) are `<!-- story -->` blocks in the script, signed off by the owner through the existing script sign-off. No new sign-off gate.
- R-4 Scope: this plan = tooling + the pilot chapter's paper artifacts. Narration audio, shot plans (they need measured narration timing), `film-estimate`, stills and clips wait for owner decisions 1-3. Later chapters and the series trailer (episode 0) are separate plans.
- R-5 The next-episode pointer names the next chronological chapter; whether it is published yet is flagged in the season file for the owner at upload.
- R-6 Face and likeness: the hard gate is `facegate --expect-no-face` on picked stills and clips; `shotlint` L12 is advice like every `L?` rule (the reviewer's plan approval is the human gate).
- R-7 The analytics link is limited to logging the weekly decision in the title's decision log. Feeding `evolve` is out of scope: `evolve` tunes only the pick judge's policy, not packaging or retention templates.
- R-8 Legal and sensitivity: the release pack can only be `held` or `ready_for_owner_review`, never approved; it stays held without a verified clearance and a completed sensitivity checklist.

## Global Constraints

- Language `en` only; the six active regions are IN, US, GB, SG, PH, TH (`contracts/publication-policy.json`).
- Branch `claude/wonderful-bardeen-s9k90x`; never run git reset/stash/force-push/delete; never commit `production/audiovisual/*.lock`; no PR.
- Skill files live in `skills/earnalism-audiovisual/` and must be **byte-identical** to `.agents/skills/earnalism-audiovisual/` in the same commit (`tests/test_skill_files.py` enforces; copy every changed or new file, including tests and references).
- `S/SKILL.md` must stay under 260 lines and is at 259: do **not** add lines; edit an existing line in place if a mention is needed. New documentation goes in `S/references/series-build.md` (created in Task 1; later tasks append a section).
- No title literal in eav code or style packs (`tests/test_title_literals.py`); "a new genre is a new pack file, never code"; packs carry only positive wording and no priced key (`stylepacks.validate`).
- New CLI commands are thin lazy wrappers in `eav/cli.py` (import inside the function), with the logic in their own module; errors map to `Stop(reason, next_step, code=...)` like `cmd_facegate`.
- Tests: `cd skills/earnalism-audiovisual/software && python3 -m pytest -q -p no:cacheprovider --basetemp=<scratchpad>/<task> <files>`. Never run the full suite. After each task also run `tests/test_skill_files.py tests/test_title_literals.py`.
- No spending, publishing, scheduling, provider or network call, and no `--override-fail`, `packaging-pick`, `review`, `episodes --approve`, `make-quote`, `make-confirm` or rights signing (all owner-only). If a constraint turns out impossible, STOP and report rather than working around it.
- Commit message ends with the attribution lines the session's system reminder gives. Do not name a model in code or commits.

## Review Focus

Inputs the spec implies but a first draft would miss (each has a test in the task named):

1. Chapter text with curly quotes, non-breaking spaces or Bengali digits: the verbatim check must compare after NFC and whitespace collapse only, never after quote or digit folding (Task 5).
2. A cited sentence with the book's graded wording ("reportedly", "claimed", "according to"): a claim that states the figure without the hedge must fail (Task 4).
3. A `release_order` that repeats, omits or invents a chapter must be refused, and the pointer must still name n+1 (Task 6).
4. A still that cannot be read, or has no `.face.json`, must count as **not** faceless; a back-of-head silhouette must pass (Tasks 2 and 7).
5. A release pack with no clearance, or with an unticked sensitivity item, must say `held` with the reason, and must never carry an approval key (Task 7).

---

### Task 1: Documentary style pack and the series reference page

**Files:**
- Create: `S/references/style-packs/political-history-documentary.json`
- Create: `S/references/series-build.md`
- Modify: `S/software/tests/test_stylepacks.py` (and any test that lists the shipped pack ids: `grep -rn "science-explainer" S/software/tests` first)
- Mirror all of them under `.agents/`.

**Interfaces:**
- Consumes: `stylepacks.validate(doc, stem) -> list`, `stylepacks.ids() -> tuple`, `stylepacks.load(pack_id) -> dict`; the shape of `S/references/style-packs/history.json` (copy its key layout; a pack cannot "extend" another).
- Produces: pack id `political-history-documentary`, selectable with `make --choose political-history-documentary`.

- [ ] **Step 1: Write failing tests** in `test_stylepacks.py`:
  - `test_documentary_pack_is_valid`: `stylepacks.validate(stylepacks.load("political-history-documentary"), "political-history-documentary") == []`.
  - `test_documentary_pack_asks_for_no_faces`: no string in the pack's `visual` block contains any of `face, faces, portrait, smiling, expression, eyes, likeness`, and `visual.anchors.framing` contains the words `maps` and `documents`.
  - `test_documentary_pack_does_not_hijack_history`: `treatment` ranking of an existing history fixture text (reuse the one in `test_treatment.py`) still proposes `history`; and for a `series` source whose text carries prime-minister and parliament cues the documentary pack outranks `history`. Set `classifier.source_kinds` to `["series"]` and weight its own cues, so a Maison export is unaffected.
- [ ] **Step 2:** run them; expect FAIL (pack missing).
- [ ] **Step 3:** Write the pack JSON. Visual prefix: archival maps with animated routes, period papers and documents, objects (a rifle, a wireless set, a briefcase), architecture, landscapes, hands and the backs of heads at a distance, silhouettes, instruments, timelines; muted ochre, ink-blue and newsprint grey; wide frames. Pacing hint `[5.0, 8.0]`, transitions `cut` and `dissolve`. Score palette and voices follow `history.json` with a slower tempo. Keep the prompt prefix under the T5 limit (`stylepacks.CONTENT_MIN_TOKENS` stays free). Update every test that enumerates the shipped ids.
- [ ] **Step 4:** Create `series-build.md` with a title, a one-paragraph purpose, the Terms section above, and a "Documentary pack" section (what it allows, that reconstructions are labelled on screen, and that the pack is chosen by the owner with `make-confirm`).
- [ ] **Step 5:** Run `tests/test_stylepacks.py tests/test_treatment.py tests/test_make_golden.py tests/test_skill_files.py tests/test_title_literals.py`; expect PASS.
- [ ] **Step 6:** Commit `feat(series): documentary style pack and series build page`.

### Task 2: `facegate --expect-no-face`

**Files:**
- Modify: `S/software/eav/facegate.py` (`judge` at ~615, `check` ~678, `gate` ~861), `S/software/eav/cli.py` (`cmd_facegate` ~6546, its parser ~11718 and the usage text at ~271)
- Test: `S/software/tests/test_facegate.py`
- Mirror under `.agents/`.

**Interfaces:**
- Consumes: the existing `expect_face: bool` plumbing through `judge`, `check`, `gate`, and `gate`'s cache key (`old.get("expect_face")`).
- Produces: `judge(frames, kind, thresholds=None, fps=24.0, expect_face=False, expect_no_face=False)`, the same new keyword on `check` and `gate`; a result carries `"expect_no_face": bool` and `"faces_found": int`; `pass` is False with a note `"a face was found where none is allowed"` when `faces_found > 0`; passing both `expect_face` and `expect_no_face` raises `ValueError`; the cached verdict is reused only when `expect_no_face` matches. CLI flag `--expect-no-face`.

- [ ] **Step 1: Write failing tests** reusing `test_facegate.py`'s own synthetic face fixture: `test_expect_no_face_fails_a_still_with_a_face` (`gate(path, expect_no_face=True)["pass"] is False`, `faces_found >= 1`); `test_expect_no_face_passes_a_map_like_image` (plain drawn lines, `pass` True, `faces_found == 0`); `test_back_of_head_silhouette_passes` (dark oval on a light ground); `test_unreadable_file_is_not_faceless` (a zero-byte png: result `pass` False, note says it could not be judged); `test_both_expectations_raise`; `test_cache_not_reused_across_expect_no_face`.
- [ ] **Step 2:** run; expect FAIL.
- [ ] **Step 3:** Implement in `judge`/`check`/`gate`: count the frames in which the existing detector finds a face (the same notion `judge` already uses to decide `face_frames`); read `judge()` first and reuse its variable, do not add a second detector. Add the CLI flag and usage text; the CLI line prints `faces_found` when the flag is set.
- [ ] **Step 4:** Append a "Faceless gate" section to `series-build.md` (command line, what a pass proves: no face was *found*, not that none exists; the owner's pick and review stay the gate).
- [ ] **Step 5:** Run `tests/test_facegate.py tests/test_cli.py` plus the two hygiene tests; expect PASS.
- [ ] **Step 6:** Commit `feat(facegate): expect-no-face mode for faceless documentary stills`.

### Task 3: Shot-plan lint L12 (face or likeness requested)

**Files:**
- Modify: `S/software/eav/shotlint.py` (`lint` at ~56; add constants beside `PERSON`/`GARBLE`), `S/software/tests/test_shotlint.py`
- Mirror under `.agents/`.

**Interfaces:**
- Consumes: the shot dict keys `subject`, `n`.
- Produces: `lint(sp, names=()) -> list[(code, message)]` where `names` is a tuple of real-person names; a new advice code `"L12?"`. Calling `lint(sp)` returns what it returns today plus any L12 lines (no existing test may change except by adding L12 expectations).

- [ ] **Step 1: Write failing tests**: `test_l12_flags_face_words` (subject "a close portrait of a smiling minister" yields one `L12?`); `test_l12_flags_a_named_person_in_names` (`lint(sp, names=("Atal Bihari Vajpayee",))` flags a subject containing "Vajpayee" case-insensitively by any whole name token of 4+ letters); `test_l12_quiet_on_maps_and_silhouettes` ("an aerial map with a red route, a silhouette at a window, the back of a head" yields no `L12?`); `test_lint_default_args_unchanged`.
- [ ] **Step 2:** run; expect FAIL. **Step 3:** implement with `FACE_WORDS = ("face", "faces", "portrait", "likeness", "lookalike", "smiling", "frowning", "grimacing", "expression", "eyes", "close-up of a man", "close-up of a woman")` matched on whole words through the existing `_has`/`_words` helpers, plus the `names` token rule. Message: `shot N: asks for a face or a real person's likeness (documentary craft draws maps, papers, objects and silhouettes)`.
- [ ] **Step 4:** Run `tests/test_shotlint.py tests/test_shotplan.py` and the hygiene tests; PASS. **Step 5:** Commit `feat(shotlint): L12 advice for faces and likenesses`.

### Task 4: Claims ledger and `claims` command

**Files:**
- Create: `S/software/eav/claims.py`, `S/software/tests/test_claims.py`
- Modify: `S/software/eav/cli.py` (thin `cmd_claims`, parser `claims`), `S/references/series-build.md` (section)
- Mirror under `.agents/`.

**Interfaces:**
- Consumes: `shotplan.paths(film_dir, scene_id) -> dict` (read it for where the approved shot plan sits), `shotlint.lint(sp, names=())` (Task 3), the layout of a film directory (`production/audiovisual/<slug>/film/…`; read an existing title such as the one under `production/audiovisual/` for the real paths).
- Produces: schema `eav.claims/1` at `<film_dir>/claims.json`:
  `{"schema","film":int,"source":{"path":str,"sha256":str},"people":[str],"claims":[{"id":str,"shot":"<scene_id>-<n>","kind":"date|number|quote|label","text":str,"cite":str,"hedge":str|null}]}`;
  `HEDGES: tuple[str,...]` (`reported, reportedly, claimed, alleged, according to, estimated, said to, about, nearly, roughly`);
  `onscreen_literals(subject: str) -> list[str]` (digit runs of 3+ characters, with commas or dots inside, and double-quoted spans);
  `norm(text: str) -> str` (NFC, whitespace collapsed, nothing else folded);
  `check(doc: dict, chapter_text: str, shot_plans: list[dict]) -> list[str]` (empty means pass);
  CLI `claims --root R --film N` prints one line per problem, prints the `L12?` lines for the film's shot plans using `people`, exits through `Stop(..., code=5)` when `check` is non-empty.

- [ ] **Step 1: Write failing tests** in `test_claims.py` (build `doc`, chapter text and shot plans inline):
  - `test_cite_must_be_verbatim_in_chapter`: a cite not in the chapter text fails with `claim <id>: cite not found in the chapter`.
  - `test_text_must_appear_in_its_cite`: text `"1998"` with a cite that lacks it fails.
  - `test_missing_hedge_fails` (Review Focus 2): cite "reportedly 3,000 were killed", `hedge` null, text "3,000" fails with `drops the book's hedge "reportedly"`; the same entry with `hedge: "reportedly"` passes.
  - `test_every_onscreen_literal_needs_a_claim`: a shot subject "a ledger page dated 1971" with no claim for that shot fails `shot <id>: on-screen 1971 has no claim`.
  - `test_curly_quote_and_nbsp_survive_norm` (Review Focus 1): `norm("“a b”") == "“a b”"`; a cite written with straight quotes against curly-quote chapter text fails (no folding).
  - `test_clean_ledger_passes`.
- [ ] **Step 2:** run; expect FAIL. **Step 3:** implement `claims.py` with the signatures above; `check` also rejects an unknown `kind`, a duplicate `id`, a claim whose `shot` is not in `shot_plans`, and a `source.sha256` that differs from `sha256(chapter_text.encode())`. **Step 4:** add `cmd_claims` and parser; add a CLI test with a tmp title root that proves exit non-zero on a bad ledger. **Step 5:** append a "Claims ledger" section to `series-build.md` (schema, hedge rule, that the skill never adds a fact the book lacks).
- [ ] **Step 6:** run `tests/test_claims.py tests/test_cli.py` and hygiene; PASS. **Step 7:** Commit `feat(series): claims ledger gate`.

### Task 5: Manuscript to series scaffold

**Files:**
- Create: `S/software/eav/bookseries.py`, `S/software/tests/test_bookseries.py`
- Modify: `S/software/eav/cli.py` (thin `cmd_series_scaffold`, parser `series-scaffold`), `S/references/series-build.md`
- Mirror under `.agents/`.

**Interfaces:**
- Consumes: `series.parse_outline(path) -> dict`, `series.parse_script(text, sources_by_n, name) -> (blocks, cites)`, `series.build_series(outline_path, *, slug, language, rights_path, policy_path) -> dict` (read `parse_script` for the exact citation-marker and `<!-- story -->` syntax before writing the scripts), `claims.norm` (Task 4).
- Produces: `@dataclass Chapter(n: int, title: str, text: str)`; `split_chapters(text: str, heading_re: str) -> list[Chapter]` (the regex has named groups `n` and `title`; raises `ValueError` when no heading matches or numbers do not strictly increase; text before the first heading is returned by `front_matter(text, heading_re) -> str`); `scaffold(chapters: list[Chapter], out_dir, *, title: str, language: str, source_ref: str, story: dict[int, list[str]] | None = None, only: set[int] | None = None) -> dict` writing `outline.md` (front matter `eav.series-outline/1`, one source per chapter `{"n": chapter n, "ref": f"{source_ref}#chapter-{n}"}`) and `episodes/NN.md`, returning `{"episodes": [n, ...], "outline": path}`; `verbatim_problems(script_text: str, chapter_text: str) -> list[str]`; CLI `series-scaffold --manuscript FILE --heading-re RE --title T --language en --source-ref REF --out DIR [--only N ...] [--story FILE.json]`.
- Each chapter's paragraphs are written verbatim, each ending with that chapter's citation marker; `story[n]` lines become `<!-- story -->` blocks after the first paragraph (promise) and between sections (re-hooks) and at the end (pointer); the scaffold never writes `factcheck.json` or a rights file.

- [ ] **Step 1: Write failing tests** with a synthetic 3-chapter manuscript fixture (curly quotes, an NBSP, a Bengali-digit line, one very short chapter):
  - `test_split_chapters_numbers_and_titles`; `test_split_refuses_decreasing_numbers`; `test_front_matter_is_not_a_chapter`.
  - `test_scaffold_round_trips_through_series`: after `scaffold`, `series.parse_outline` accepts the outline and `series.build_series(outline, slug="x-test", language="en", rights_path=None)["gate"]["on"] == "reviewer"` (no fact-check yet) and the emitted spoken text contains no `[` marker.
  - `test_only_writes_just_that_chapter` (with `only={2}` the outline lists one episode, `n == 2`).
  - `test_verbatim_problems_flags_an_edited_paragraph` and `test_verbatim_ignores_story_blocks`; `test_verbatim_does_not_fold_quotes` (Review Focus 1).
  - `test_scaffold_never_writes_factcheck_or_rights` (directory listing after `scaffold` has no `factcheck.json`, no rights file).
- [ ] **Step 2:** run; expect FAIL. **Step 3:** implement. If `series.parse_outline` rejects an outline whose episode numbers are not `1..N` (read the code: today it only needs unique integers), STOP and report. **Step 4:** add the CLI wrapper and a CLI test. **Step 5:** append a "Scaffold" section to `series-build.md`.
- [ ] **Step 6:** run `tests/test_bookseries.py tests/test_series.py tests/test_cli.py` and hygiene; PASS. **Step 7:** Commit `feat(series): manuscript to series scaffold`.

### Task 6: Season release order

**Files:**
- Modify: `S/software/eav/season.py` (`plan` at ~63, docstring at the top), `S/software/tests/test_season.py`, `S/references/series-build.md`
- Mirror under `.agents/`.

**Interfaces:**
- Consumes: `season.plan(inp) -> dict` with `eav.season-input/1` (episodes numbered `1..N`, per-language `slots`).
- Produces: an optional input key `"release_order": [n, ...]` (a permutation of `1..N`). Without it nothing changes. With it, the weekly slot date of episode `n` is `first + (position of n in release_order) weeks`; every output episode gains `"release_index": int` (1-based position) and `"pointer_unreleased": bool` (true when its `next` episode is released later than it is); `next` stays `n + 1` and the `ends_on` rules of `check_short` are unchanged. Playlist `episodes` list stays chronological.

- [ ] **Step 1: Write failing tests**: `test_release_order_moves_dates_not_numbers` (N=3, order `[2,3,1]`: episode 2 has the first slot date, episode 1 the third, `n` unchanged, playlist `[1,2,3]`); `test_pointer_unreleased_flag` (episode 1 released last: `pointer_unreleased` false; episode 3 released second while its `next` is None: false; episode 1 released first with next episode 2 released second: true); `test_release_order_must_be_a_permutation` (repeat, omission, invented 9 each raise `ValueError` naming the problem) (Review Focus 3); `test_without_release_order_output_is_unchanged` (compare against the existing expectation).
- [ ] **Step 2:** run; FAIL. **Step 3:** implement; also thread the key through `cmd_season` input reading if it reads a JSON file (read it first). **Step 4:** document the key in `series-build.md` and in `season.py`'s docstring (the spec's release order is a hypothesis the owner and analytics revise).
- [ ] **Step 5:** run `tests/test_season.py tests/test_reel.py` and hygiene; PASS. **Step 6:** Commit `feat(season): optional release order`.

### Task 7: Release pack with the legal and sensitivity hold

**Files:**
- Create: `S/software/eav/seriespack.py`, `S/software/tests/test_seriespack.py`, `S/references/series-sensitivity.json`
- Modify: `S/software/eav/cli.py` (thin `cmd_series_pack`, parser `series-pack`), `S/references/series-build.md`
- Mirror under `.agents/`.

**Interfaces:**
- Consumes: `claims.check` (Task 4), the `.face.json` files `facegate.gate` writes beside each picked still or clip (Task 2 adds `expect_no_face`, `faces_found`), `sourcerights.verify_clearance(clearance: dict, *, policy_path=POLICY) -> list[str]` (empty list = verified; read it for the clearance file's shape), `contracts/publication-policy.json`.
- Produces: `references/series-sensitivity.json` = `{"schema":"eav.series-sensitivity/1","items":[{"id","text"}]}` with items covering: contested figures keep the book's graded wording; no private conversation is dramatised; no partisan framing of a living leader; Kashmir, 1984, the Emergency and communal violence use the book's wording only; reconstructions are labelled on screen; platform synthetic-media disclosure is the owner's step at upload; the active regions' (IN, US, GB, SG, PH, TH) defamation and speech-law read is the owner's clearance. `build(root, film_no: int, *, clearance_path: str | None = None, sensitivity_path: str | None = None) -> dict` returns and writes `<film_dir>/release-pack.json` (`eav.release-pack/1`) with keys `status` (`"held"` or `"ready_for_owner_review"`), `reasons: list[str]`, `claims_ok`, `faceless_ok`, `sensitivity` (item id to `"open"`/`"cleared"`, read from the owner's `sensitivity.json` `{"cleared":[ids],"by","quote"}`), `clearance_ok`. CLI `series-pack --root R --film N [--clearance F] [--sensitivity F]`. The module never writes an `approved`, `published` or `scheduled` key and never edits the owner's files.

- [ ] **Step 1: Write failing tests** (tmp title root with a minimal film dir): `test_no_clearance_is_held_with_reason` (reason contains "clearance"); `test_open_sensitivity_item_holds`; `test_unreadable_still_is_not_faceless` and `test_missing_face_json_is_not_faceless` (Review Focus 4); `test_all_green_is_ready_for_owner_review_only` (status string exactly `ready_for_owner_review`, and `set(pack) ∩ {"approved","published","scheduled"} == set()`) (Review Focus 5); `test_claims_failure_holds`.
- [ ] **Step 2:** run; FAIL. **Step 3:** implement; `clearance_ok` is `verify_clearance(...) == []`, failing closed when the file is absent or malformed. **Step 4:** CLI wrapper plus a CLI test. **Step 5:** append a "Release pack and hold" section to `series-build.md`.
- [ ] **Step 6:** run `tests/test_seriespack.py tests/test_sourcerights.py tests/test_cli.py` and hygiene; PASS. **Step 7:** Commit `feat(series): release pack with legal and sensitivity hold`.

### Task 8: `analytics --record`

**Files:**
- Modify: `S/software/eav/analytics.py` (`cmd_analytics` at ~160, `report` at ~112), `S/software/tests/test_analytics.py`, `S/references/series-build.md`
- Mirror under `.agents/`.

**Interfaces:**
- Consumes: `analytics.report(text, signups=None, week=None) -> dict` (its decision field: read it), the row shape of `S/software/scripts/decide.py` (`at`, `kind`, `scene`, `what`, `evidence`, `reviewer`, `outcome`, `authority`).
- Produces: flag `--record --root R` that writes the report to `<root>/analytics/<week>.json` and appends one row to `<root>/decisions.jsonl` with `kind: "other"` (decide.py's list has no analytics kind; do not edit decide.py), `what: "analytics <week>: <keep|repackage|stop>"`, `evidence: <report path>`. Without `--record` nothing is written. Re-running the same week does not append a second row.

- [ ] **Step 1: Write failing tests**: `test_record_writes_report_and_one_row`; `test_record_is_idempotent_per_week`; `test_without_record_writes_nothing`; `test_under_ten_videos_row_says_noise_caution` (the row's `what` carries the noise caution when the report has it).
- [ ] **Step 2:** run; FAIL. **Step 3:** implement (append with the same JSON-lines writer style as `decide.py`; guard the read of `decisions.jsonl` for the idempotence check). **Step 4:** document in `series-build.md` ("Feedback loop": the owner exports the Studio CSV, root runs `analytics --record`, lessons are still written by root; `evolve` is not fed, see R-7).
- [ ] **Step 5:** run `tests/test_analytics.py` and hygiene; PASS. **Step 6:** Commit `feat(analytics): record the weekly decision in the title log`.

### Task 9: Pilot chapter paper build (execution task, no code)

This task is run by root with disposable sub-agents under the orchestration skill; it produces artifacts and logs, and calls no provider. It starts only after Tasks 1-8 are committed and the evolution loop's final review is done.

**Files:** `production/audiovisual/bharat-crossroads/` (title folder), `…/source/` (pinned chapter text copy), `…/series/outline.md`, `…/series/episodes/14.md`, `…/film-14/claims.json`, `…/film-14/packaging-candidates.json`, `…/film-14/release-pack.json`, `…/rights-evidence.unsigned.json`, `decisions.jsonl` rows. Check `.gitignore` before committing anything under `production/audiovisual/`.

**Interfaces:** consumes every module above and `eav.packaging` (`default_options`, `build`, `check_title`), `scripts/decide.py`.

- [ ] **Step 1:** Fetch the manuscript text file from the public library repository (`add_repo`, anonymous read) into the scratchpad; record its sha256 and the repository commit. The owner says the text is final; do not wait on `book.json`'s draft flag. Read its chapter-heading layout and pick the heading regex; log the choice with `decide.py --kind tooling`.
- [ ] **Step 2:** Run `series-scaffold --only 14` into `series/` (chapter 14, Vajpayee: Pokhran, the Lahore bus, Kargil). If `series.build_series` or `season` cannot take a lone chapter numbered 14, STOP and report.
- [ ] **Step 3:** A writer sub-agent drafts the `story` lines for chapter 14 (promise by about 50 s, a re-hook within every 180 s of narration at about 150 words per minute, a pointer to chapter 15's crossroad). Rule: only facts present in the book; each line short; no invented dialogue; no outrage framing. An independent reviewer sub-agent checks the lines against the chapter and the anti-goals in spec section 2; log the review.
- [ ] **Step 4:** Draft `claims.json` for every date, number, quotation and map label the film's opening shots may carry, each with a verbatim cite; run `claims` (it will lack shot plans, so run `check` on the ledger alone and say so).
- [ ] **Step 5:** Write `packaging-candidates.json`: five event-first title candidates (no clickbait, true to the episode) run through `packaging.check_title`; the owner picks later with `packaging-pick`. No vidIQ call (each costs credits).
- [ ] **Step 6:** Write `rights-evidence.unsigned.json` as an `eav.source-rights/1` template with the script sha256 filled and every owner field (`by`, `quote`, `at`, `owner_approval`) left empty and a top-level note "unsigned: owner only".
- [ ] **Step 7:** Run `series-pack --film 14`; expect `held` with reasons (no fact-check, no clearance, open sensitivity items). Save it.
- [ ] **Step 8:** Log each judgement call with `decide.py` (`--kind tooling` or `other`), commit the title folder files that are not git-ignored, push, and report the held reasons to the owner as the next owner actions (script sign-off, fact-check by the reviewer, owner decisions 1-5).

## Self-review notes

- Spec coverage: 6.1 series record (Terms, Task 5, 9); 6.2 pack and gates (1, 2, 3); 6.3 claims ledger (4); 6.4 retention (Task 9 story lines; no code, by design); 6.5 packaging (9); 6.6 release order (6); 6.7 feedback loop (8); 6.8 cost shape (outside this plan, R-2, R-4); 6.9 sensitivity and platform (7). Open decisions 1-5 stay open and block only the later plans.
- Owner answers of 6 Dec 2026 are folded in (R-1, R-9, Task 9 step 1); the only owner decisions still open are the hosted-routing figures and the documentary narrator voice (audition spend), and they block only later plans.
- Gaps accepted: the series trailer (episode 0) and everything needing narration timing wait for later plans; `evolve` is not fed (R-7).
