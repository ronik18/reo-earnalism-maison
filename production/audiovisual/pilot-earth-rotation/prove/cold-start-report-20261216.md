# Fixture: "What would happen if Earth stopped rotating?" through earnalism-audiovisual

Run of 16 Dec 2026, in this session's checkout of `/home/user/reo-earnalism-maison`, title root
`production/audiovisual/pilot-earth-rotation`. Nothing under `skills/`, `.agents/`, `AGENTS.md` or another title's root
was edited. Nothing was committed or pushed. No job was built, no ledger row was written, no provider was called.

**Furthest stage reached: stage 1 of 9 (`source`), gate G1, waiting on the reviewer's fact-check.** Behind that sits
the owner's script sign-off, also at G1. `init` runs only after G1, so no later stage could be run at all.

**The claims are not verified to the standard the brief set.** Every direct page fetch was refused by the session's
network settings, so no source page was opened. Each claim rests on what a web search quoted or summarised from the
page. Hosts that must be allowed before a real fact-check: `www.esri.com`, `www.astronomy.com`,
`nssdc.gsfc.nasa.gov`, `www.space.com` (four were tried; I stopped there as the tool instructs).

## 1. Reading cost before the first command

| File | Words |
|---|---|
| `AGENTS.md` | 944 |
| `skills/earnalism-audiovisual/SKILL.md` | 8,202 |
| `references/make.md` | 6,221 |
| `references/sources.md` | 1,688 |
| `references/autonomy.md` | 2,385 |
| `references/new-title-runbook.md` | 2,451 |
| `references/style-packs.md` | 2,032 |
| `references/series-build.md` | 4,604 |
| `references/distribution-strategy.md` | 1,012 |
| `references/style-packs/science-explainer.json` | 290 |
| **10 files** | **about 29,800** |

On top of that I had to read things the documents do not give:

- the `series-tides` test fixture (outline, script, fact-check, sign-off), to see a worked series;
- `software/eav/series.py` (244 lines), to learn how `anchor_index` is counted;
- the docstring of `scripts/decide.py`.

After the stop I skimmed about 1,500 words of `references/reference-pipeline.md`, a few lines of
`viewer-experience.md` and the header of `eav/callouts.py`, only for sections 3, 5 and 6 below.

The route for a non-book source is one clause inside the `make` paragraph of SKILL.md. Nothing in the first 8,000
words says "an original cited script is a one-episode series".

## 2. Stages

Logs are in `(session scratch logs, not kept)/`. `R` is the title root. Every `eav` command was run
from `skills/earnalism-audiovisual/software` as `python -m eav.cli`.

| Stage | Command(s) run | Result | Evidence |
|---|---|---|---|
| Create the title root | `mkdir`, then `status --root R` | done (a folder; there is no record until `init`) | `logs/01-status-before.txt` |
| Research and script | hand-written `outline.md`, `episodes/01.md` (449 words with the title, about 241 s at the roster's 10.4 characters a second, about 180 s at 150 words a minute) | done with warnings: sources read as search extracts only | `R/outline.md`, `R/episodes/01.md` |
| Claims ledger with sources | hand-written | done with warnings: the skill has no schema for it, so no command reads it; 0 claims verified from an opened page | `R/research/claims-ledger.json` |
| `make`, first pass | `make R/outline.md --series --root R --slug pilot-earth-rotation --source-lang en --langs en` | failed: Python traceback, exit 1 (`the measured rates.json is not named`) | `logs/02-make-no-factcheck.txt` |
| `make`, with rates | same, plus `--rates production/audiovisual/rates.json` | stopped: G1 waits on the reviewer (no `factcheck.json`), exit 2 | `logs/03-make-G1-reviewer.txt` |
| The skill's fact-check | hand-written `factcheck.json`, 16 (paragraph, citation) pairs, every verdict `unclear`; then `make` again | stopped: G1 still waits on the reviewer (`anchor 1 [1] is unclear; ...`), exit 2. Not passed, on purpose | `R/factcheck.json`, `logs/04-make-G1-factcheck-unclear.txt` |
| Rights and clearance | none | stopped: owner only. `eav.source-rights/1`, basis `owned_original`, is never written by Claude | `references/sources.md`, "The owner's rights evidence" |
| AI disclosure, not made for kids | none | not offered by the skill before a film exists (mp4 metadata and `social`'s checklist come after assembly; both toggles are the owner's upload step). Stated only in the outline's unspoken notes | `R/outline.md` |
| `init`, scene plan | `plan --root R` | stopped: G1 (`STOP: no production record`) | `logs/07-downstream-refusals.txt` |
| Treatment, style pack, cast, score arc proposals | none | stopped: G1 (they are made inside `make` after `plan`) | `references/make.md` |
| Whole-run quote | `make --root R --rates ... --quote`, `make-quote --root R` | failed: traceback, exit 1, both | `logs/05-make-quote-before-init.txt`, `logs/07-...` |
| Narration plan | `split-takes film-01 --root R` | stopped: G1 (needs the record and `--out`); no speech synthesised | `logs/07-...` |
| Shot plan (paper edit) | `plan-shots --root R --film 1 --scene f01s001` | stopped: G1. Past G1 it would stop again: it needs measured narration timing, which needs a hosted or GPU voice job | `logs/07-...` |
| Reference sheet briefs and specs | `refpipe-sheets-spec --root R` | stopped: G1 (asks for `--input`; the anchors and plates come from a world bible that does not exist yet) | `logs/07-...` |
| Job files | none | not run: `job <kind>` reserves compute units on the shared ledger when it builds, which the brief forbids | SKILL.md, "the ledger reserves before anything is written" |
| Lints and plan reviews | `claims --root R --film 1`, `series-pack --root R --film 1` | stopped: G1 (`no production record`). `shotlint`, `lookbook-check`, `speclint` and the plan review all need a plan | `logs/07-...` |
| Estimate | `film-estimate --root R --film 1 --rates ...` | stopped: G1 | `logs/07-...` |
| Decisions log | `scripts/decide.py`, 6 rows | done | `R/decisions.jsonl` |

## 3. Friction points

Count by class: instructions 5, source 4, creative 3, tooling 3, gate 4, learning 1, other 2. Total 22.

| # | Class | What happened (command and text, or the passage) | General fix, one line | Scope |
|---|---|---|---|---|
| 1 | gate | After the fact-check, G1 needs the owner's `owned_original` sign-off, and `init` runs only after G1. `plan`, the pack proposal, the quote, shot plans, lints and the estimate all answer `STOP: no production record`. There is no unsigned draft mode. | Let `make` run `init`, `plan`, the proposals and the quote on an unsigned source, and require G1 before the first paid job and before publish. | General |
| 2 | gate | The fact-check gate checks only shape: `role` equals `reviewer`, a non-empty `by`, a verdict per pair. It would have accepted `supported` verdicts written by the script's own author with no page opened. No reviewer brief exists for it (`references/briefs/` has paper-edit, review, apply-review, choose, drive-fetch). | Add `briefs/factcheck.md`; make each verdict carry the URL opened, a quotation and the date; refuse a `by` that is the script's author. | General |
| 3 | source | The skill's claims ledger (`eav.claims/1`, series-build section 3) binds on-screen literals to a book chapter: the cite must occur verbatim in `chapters/NN.txt`, bound by a manifest that `series-scaffold` writes from a manuscript. The outline's `sources` hold only `{n, ref}`. Nothing records a URL, what the source says or the date read. | Give outline sources `url`, `says`, `read_at`, `access`, and have the fact-check gate read them. | General for any non-book script |
| 4 | other | A shot plan needs measured narration timing (`make.md`: "on a real title no shot plan meets R1-R3 on provisional timing"). So the paper edit, every lint on it and the estimate sit behind a hosted voice call or a GPU voice job. With no paid or hosted call allowed, planning is unreachable even past G1. | Allow a provisional paper edit and `shotlint` on estimated timing, marked provisional and re-timed after the voice. | General |
| 5 | tooling | `make` without `--rates`, `make --root R --quote` and `make-quote --root R` print a traceback ending `eav.cli.Stop: ...` and exit 1. Cause: run as `-m eav.cli` the module is `__main__`; `make.py` imports `eav.cli` a second time and raises that copy's `Stop`, which `main()`'s `except Stop` does not catch. SKILL.md reads exit 1 as "a check ran and found failures". | Define `Stop` in one small module both import (or alias `eav.cli` to `__main__` at start). | General |
| 6 | instructions | `status --root R` and every refusal before `init` print `Next: python3 -m eav.cli init <source.json> --root R --slug <maison-edition-slug>`, while `make` says the reviewer writes `factcheck.json`. SKILL.md says the CLI's `Next:` line "is the only next step"; here there are two. `make --root R --quote` adds "make needs the cleared Maison export". | When there is no record, have `status` read `make/state.json` and print make's wait. | General |
| 7 | source | SKILL.md is written for a book. Its description triggers on "names a book"; the stop table says for no cleared source "Route to `earnalism-book-production`" and never "type the text yourself"; Non-negotiables say "Film narration speaks the book's exact text". Read literally, writing an original script is forbidden. | Add a short "which source route" table at the top: Maison export, cleared text, original cited script (series), and who may write each. | General |
| 8 | source | The release pack cannot pass for an original script: `series-pack` requires `manifest.json` and `chapters/NN.txt` from a manuscript, and every item of `series-sensitivity.json` (Kashmir, 1984, the Emergency, living leaders) must be cleared by the owner. Read from series-build section 6; not run. | Let an `owned_original` script be its own bound source, and make the sensitivity list a per-pack data file. | General for non-book series |
| 9 | creative | No guidance for an explainer's hook, structure or beat. `series-build` covers a book split by chapter. `retention` rules need a film. `viewer-experience.md` says of `science-explainer`: "no title in `production/audiovisual/` uses either, so they have no category rubric here". | Add an explainer recipe (question hook, claim, picture, number beat, re-hook, close) and a rubric category for it. | General for explainers |
| 10 | creative | The house picture rules fight an explainer's pictures. reference-v1's hard rule V4 refuses lettering; the anomaly review bans "text, numbers or letters" in the background; `HOUSE_STYLE` adds "expressive faces" to every stills prompt; sheets are character anchors and location plates. Numbers and labels can appear only as callouts (24 characters, 3 a shot). Read from the references; not run. | Add a composited diagram and number overlay layer that the claims gate reads, and a sheet type with no character. | General for explainers |
| 11 | creative | The brief says phone-first and 3 to 4 minutes. The film is landscape 1920x1080; vertical exists only as 60 s or 120 s reels. Nothing says what phone-first means for a film. | Add an aspect option to the film route, or state that phone-first means landscape with caption and callout sizes for a phone. | General |
| 12 | instructions | About 29,800 words in 10 files before the first command, plus a test fixture and one source file. SKILL.md packs commands into paragraphs of 300 words and more. | Put a 20-line route table and a first-ten-commands list at the top of SKILL.md; move the command catalogue to a reference. | General |
| 13 | instructions | Caps disagree. `AGENTS.md` (8 Dec): per-title US$10 stands, month ceiling US$100. SKILL.md: US$100000 a month and a title, "no cap in practice". `make.md`, Cap sources: US$100 and US$10. `autonomy.md`: US$10 and US$100. `rates.json`: 100000 for both. SKILL.md says `AGENTS.md` wins. | State caps once, by pointing at `rates.json`, and bring `AGENTS.md` and the references into line (owner's amendment needed for `AGENTS.md`). | General |
| 14 | instructions | The runbook, step 4, writes `scene-timing --root R --film film-01` and `plan-shots --root R --film film-01`. Both answer `error: argument --film: invalid int value: 'film-01'`. | Write `--film 1` in the runbook. | General |
| 15 | instructions | `make.md`'s command table gives the text and series form with no `--rates`, and says the default is the rates file `orchestrate.json` names. A new title has no `orchestrate.json`, so the first run fails (see 5). | Default to `production/audiovisual/rates.json`, or show `--rates` in the first-run form. | General |
| 16 | gate | AI disclosure and "not made for kids" have no record before a film. The disclosure is mp4 metadata and `social`'s checklist, written after assembly; the YouTube toggles are the owner's at upload. An agent can fill nothing at the script stage. | Have `init` write a title-level disclosure record (AI voice, AI pictures, audience) that `social` and the rubric read. | General |
| 17 | gate | The brief says a global audience. The rights file and the policy cover six regions (IN, US, GB, SG, PH, TH); `distribution-strategy.md` section 7 leaves YouTube availability outside them to the owner. | Record the intended availability in the title and have `social` print the region restriction. | General for YouTube titles |
| 18 | source | A single film as a series of one works at the adapter, but no document says so. The adapter emits the episode title as a heading; whether it is narrated ("1. What would happen...") could not be checked. | Say in `sources.md` that a standalone film is a one-episode series, and how its heading is voiced. | General |
| 19 | learning | No lesson fired, and none could: none of the 29 entries of `lessons-registry.json` covers the script stage (a search for fact-check, citation, claims ledger found nothing). A rule such as "a claim read only from a search extract is `unclear`" has no home. | Add script-stage entries to the registry, each naming the fact-check gate. | General |
| 20 | tooling | `scripts/decide.py` writes `"authority": "standing delegation, owner, 5 Dec 2026"` on every row unless an owner quotation is passed. Six rows of a test run now carry the owner's delegation. I put "Fixture test" in each `--what`. | Add `--authority`. | General |
| 21 | other | Environment, not the skill: every page fetch was refused (`getaddrinfo ENOTFOUND` for the four hosts above). The skill also has no step that saves what a source said (`sources.md`: a URL in evidence "is never opened"), so a fact-check cannot be reproduced later. | Add an evidence capture step: a saved extract with its sha256 per source. | General |
| 22 | tooling | Not run, read from the data: the English narrator in `voices-elevenlabs.json` has `traits` and `rights` but no `archetypes`, while the science pack matches narrators on "explainer, bright, clear". The cast proposal may come back incomplete. Unverified. | Add `archetypes` to the roster's narrators, or let a pack fall back to the language's narrator. | General |

## 4. Claims ledger summary

File: `production/audiovisual/pilot-earth-rotation/research/claims-ledger.json`. Date read: 16 Dec 2026.

| | Count |
|---|---|
| Claims in the script | 24 |
| Verified from an opened page | **0** |
| Supported by a search extract of the cited page | 22 (18 quoted, 4 summarised) |
| Derived by arithmetic from two supported figures ("more than twenty times") | 1 |
| Labelled uncertain in the narration (would the magnetic field fade?) | 1 |
| Removed | 11 (9 for doubt, 2 for length) |

Removed for doubt: NASA's "practically zero" probability; 1,100 mph winds scouring the surface; "no known force could
stop it"; "faster than a passenger jet"; Earth becoming a near-perfect sphere; "billions of years to stop"; the sunset
line; "the surface turns toward the east" (only implied); "Esri is a mapping-software firm" (my own description).
Removed for length: the 24-hour turn, the 21 km equatorial bulge.

The weakest claim kept is "The air and the oceans would keep moving as well" (source 12, a summary, not a quotation).

Sources (all read as search extracts; none opened):

1. NASA Space Place, "Launch a rocket from a spinning planet": https://spaceplace.nasa.gov/launch-windows/en/
2. NASA StarChild, Question of the Month: https://starchild.gsfc.nasa.gov/docs/StarChild/questions/question14.html
3. NASA Cosmicopia, "Ask Us: Earth and Moon": https://cosmicopia.gsfc.nasa.gov/qa_earth.html
4. NASA NSSDCA, Earth Fact Sheet: https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html
5. Witold Fraczek, "If the Earth Stood Still", Esri ArcUser, 2010: https://www.esri.com/news/arcuser/0610/nospin.html
6. Space.com, "What would happen if Earth stopped spinning?": https://www.space.com/what-would-happen-if-earth-stopped-spinning
7. NASA Eclipse Web Site, "Secular Acceleration of the Moon": https://eclipse.gsfc.nasa.gov/SEcat5/secular.html
8. NASA JPL, podcast transcript on Earth's rotation: https://www.jpl.nasa.gov/nmp/podcasts/transcripts/061030_earth_rotation.html
9. University of Wisconsin-Madison News, on Meyers and Malinverno, PNAS 2018: https://news.wisc.edu/thank-the-moon-for-earths-lengthening-day
10. USGS Volcano Watch: https://www.usgs.gov/news/volcano-watch-earths-spinning-core-provides-magnetic-protection-and-disaster-movie-material ; NASA Science, "Earth's Magnetosphere": https://science.nasa.gov/science-research/earth-science/earths-magnetosphere-protecting-our-planet-from-harmful-space-energy/
11. NOAA AOML Hurricane FAQ: https://www.aoml.noaa.gov/hrd-faq/ ; NOAA NHC Mariner's Tropical Cyclone Guide: https://www.nhc.noaa.gov/marinersguide.pdf
12. BBC Science Focus, "The thought experiment": https://www.sciencefocus.com/planet-earth/the-thought-experiment-what-would-happen-if-the-earth-stopped-spinning/

## 5. What a GPU run of this title would need next

The skill's estimators gave no figure: `film-estimate` and `make --quote` both need a record, which needs G1. What
follows is read from the references, not printed by the tool.

Before any job:

1. A reviewer with network access opens the 12 sources and rewrites `factcheck.json` (16 pairs).
2. The owner writes the `owned_original` rights file for `scripts_sha256`
   `b7f6347c183eba79bb85fb9673552bc2b894b1df2251e3db0aacd7a2fb30cd14`, with all six regions `owned` and an evidence file.
3. `make` then runs `init` and `plan`; the owner confirms the pack, the cast and the score arc, then the quote.
4. The operator writes the spoken closing words in `orchestrate.json`.
5. Narration: about 2,500 characters of ElevenLabs credits (root's step), then the owner's listen (G3).
6. Scene timing, the paper edit of each scene, an independent plan review, approval.

Jobs, on the reference-v1 pipeline that `init` now defaults to:

| Job | Size for this film | Rate the guide gives |
|---|---|---|
| `job sheets` (Qwen-Image plates and anchors, 3 candidates each) | a handful of plates (globe, equator coast, polar sea, Moon and tides) | not read |
| Pilot edit job | at most 6 shots | as below |
| `job edit` shot stills (Qwen-Image-Edit) | 41 to 60 shots: 241 s cut at least every 6 s (rule R1), or at the pack's 2.5 to 4.5 s hint up to 96 | about US$0.12 and 185 s a candidate, plus about 200 s of model load a job, on a RunPod A100 at about US$2.11 an hour |
| Depth-only `film_clips` job (glide depth maps) | one | not read |
| Hosted motion | at most 1 shot in 10, so 4 to 6 | vidIQ credits; not read |
| Music | VCSL local route, 0 CU and US$0, or ace-step at about US$0.05 to 0.08 a scene | `style-packs.md` |

My own arithmetic, not the estimator's: 41 to 60 stills at one candidate each is about US$5 to US$7 before sheets,
fixes and the 25 % reserve. Under the US$10 per-title cap of `AGENTS.md` that is tight; under `rates.json` it is not
(see friction 13).

## 6. Judgement

1. No. Today the skill carries a non-book explainer to a cited script and a shape-checked fact-check file, then stops
   at G1 before any plan exists.
2. The parts that would matter for an explainer are present as untested data only: a `science-explainer` pack with no
   rubric category, callouts of 24 characters, and house rules that ban lettering and add faces.
3. Change one: a draft mode in which `init`, `plan`, the proposals, the quote and a provisional paper edit run before
   the owner's sign-off and before any voice, with G1 held in front of spend and publish.
4. Change two: a research ledger and a real fact-check (URL, quotation, date, a reviewer who is not the author, a
   brief), replacing the book-bound claims ledger for original scripts.
5. Change three: an explainer recipe and picture grammar (hook and beat structure, a diagram and number overlay, a
   sheet type without characters, a stated meaning of phone-first), plus the `Stop` traceback fix so that `Next:` can
   be trusted.

## Files created under the title root

`outline.md`, `episodes/01.md`, `factcheck.json`, `research/claims-ledger.json`, `decisions.jsonl`, and written by
`make`: `make/state.json`, `make/journal.jsonl`, `.make.lock` (gitignored). About 60 KB, text and JSON only.

## Things I was unsure I was allowed to do, and did not do

- Write `supported` verdicts in `factcheck.json`. I am the script's author and opened no page, so every verdict is
  `unclear` and the gate stays shut.
- Write the owner's rights file or its evidence file, even as a draft (`sources.md` forbids it).
- Run `job sheets` or any `job` build: it reserves compute units on the shared ledger.
- Fetch the sources from the attached Mac instead: the session's instructions say a blocked public site is reported,
  not fetched from the user's machine.
- Call the skill's Python modules directly (the treatment classifier, `shotlint`) to preview later stages: that would
  be working around the gate with a one-off script.
