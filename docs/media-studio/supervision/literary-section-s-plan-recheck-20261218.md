# Mechanical re-check: corrected Section S paper plans, Thakurda V2 f01s008 shot 4

Checked: commit `9d13f1fd301eed12f2d712e3b8379ca2fa715d58` on `codex/literary-v2-20261217`, against base `734f6992`
(previously reviewed in `docs/media-studio/supervision/literary-section-s-plan-review-20261218.md`).

How it was checked: read from git objects only (`git show`, `git diff`, `git archive` of the planner). No checkout of
the branch, no repository edit, no paid or provider call.

This is a paper check. It is not media acceptance and not permission to dispatch.

## Verdicts

| Plan | Plan file sha256 (reproduced) | Canonical shots sha256 (reproduced) | Verdict |
| --- | --- | --- | --- |
| A, the neighbour | `f302d2f75302328c61b34f2ec0b632deea52d8a6e2cad714ba0254770c1271cf` | `f21722f8fb8354fdd7c0ab0bf4f7f7e5f9099e70538dee47cd5d23466f6dbf38` | **READY FOR ROOT'S APPROVAL BY THESE EXACT HASHES** |
| B, the principal | `865b2257704a757f85d62ce43aa41bfb71e5723cbd5617316ad040f24dd97b70` | `7d88eb3335504558cd34e968db7e71db4edaea74964ba06dcc319b724c678bc8` | **READY FOR ROOT'S APPROVAL BY THESE EXACT HASHES** |

The inputs and rows these plans are built from:

| | Input sha256 | Rows sha256 |
| --- | --- | --- |
| A | `ff38ad0b02add51ece98042550011b2f05e4b8b66c5ef24244b38444deec26d9` | `dad164bda1d6593f27806b8a3e9cdde7c8a7d95f312887c870fbc8a52b634362` |
| B | `c5462eb57d10f879e26eef1e9e84d74963d7e65d5d2827dff463b76e0a00adb2` | `1edd67f0fbf578e80d2258d08a20c68d07b520bac4427e684768e2604768fc49` |

These match `NEW_PLAN_APPROVAL_REQUEST.json`, which binds the input, rows, file and canonical hashes for each plan and
carries status `CORRECTED_PREPARED_NOT_APPROVED`.

## 1. What changed

`git diff --name-status 734f6992 9d13f1fd` shows 20 modified files, nothing added or deleted:

- 19 files under `production/audiovisual/thakurda/proposals/section-s-20261219/`:
  - both plans, inputs, rows, candidates and guarded-patches files;
  - `FORECAST_AND_DISPATCH_HOLD.json`, `FREE_REUSE_CONTINUITY_MATRIX.json`, `NEW_PLAN_APPROVAL_REQUEST.json`,
    `PAIRED_PAPER_PROPOSAL.json`, `PEER_MECHANICAL_VALIDATION.json`, `PLANNER_EXECUTION_CHECKS.json`,
    `PREPARATION_VALIDATION.json`, `README.md` and `SOURCE_PINS.json`.
- `production/audiovisual/thakurda/decisions.jsonl`:
  - numstat 1 added, 0 removed;
  - its first 665 lines are byte-identical to 734f6992 (`cmp`);
  - line 666 is the numbered paper edit `G1-7852639719` ("eyebrows lifted" → "eyebrows raised" in both proposal sets,
    citing PR 142 comment 7852639719, `learned_rules_changed: false`, `existing_still_regenerated: false`).
- Unchanged at 9d13f1fd: the default scene input (`e26300ad…`), the approved plan (`76fa8931…`, approval `bec22920…`),
  the timing (`4f744c29…`), the default rows (`dbaee95e…`), the world bible (`e9431d17…`), the source (`16b9e37b…`),
  the refs (`862cddd8…`) and the frozen contract (`76fc5a4c…`).
- No diff under `sheets/`, `refs/`, `prove/`, `voice/` or `skills/`.
- The planner, the title plan and the learned rules are unchanged since 734f6992.
- `FIXED_SECTION4_CRITERIA.md` is unchanged and still sha256 `9aba910a…fa9a`.

## 2. Reproduction and lint

I used the planner extracted at the same commit (`shotplan.py` `59edba15…`, `callouts.py` `4dd72ee7…`) and called
`shotplan.plan()` the way `cmd_plan_shots` does, with the scene text from the title plan at that commit. The output was
serialised the way `shotplan.write` does it.

| | A | B |
| --- | --- | --- |
| Plan object equals the delivered file | yes | yes |
| File and canonical hashes | as in the table above | as in the table above |
| `approved` key present | no | no |
| `check()` | `[]` | `[]` |
| `_stale_timing` (CLI's own function) | none | none |
| `unheard_splits` | `[]` | `[]` |

`shotlint.lint(pipeline="reference-v1", learned=<title rules>)` gives **no hard code** in either plan. All codes are
advisories:

- `L12?` on shots 2, 3 and 7;
- `L106?` on shots 1 and 8 ("raise");
- `L107?` and `L110?` on shot 3 ("tie");
- `L103?` on shot 6 ("hold").

The codes are the same in both plans. B no longer raises `L12?` on shot 4.

The guarded patches (now 11 operations on the input, including `/fidelity` and `/shots/7/subject`, and 10 on the rows)
reproduce both corrected inputs and rows exactly from the default files, with every `test` guard holding.

## 3. Corrections

| Item | Status | Changed text |
| --- | --- | --- |
| A1 | Done | "the black-moustached neighbour, a man of about 45 …" |
| A2 | Done | "in head-and-shoulders close-up, grinning warmly with his mouth open mid-speech as he addresses …" |
| A3 | Done | A's fidelity note gains: "Section S paper edit: shot 4 shows one neighbour naming him as a plan choice that stands for "পাড়ার লোকে"; the source names no individual." |
| B1 | Done | framing "medium close-up"; subject "seen waist-up in three-quarter view, the carved chouki's edge in frame" |
| B2 | Done | "toward the neighbours off screen" |
| B3 | Done | "a quiet, touched half-smile, chin level" |
| B4 | Done | B's fidelity note reads "neighbours in shots 3, 7 and 9" (the only deletion is "4, ") and gains: "Section S paper edit: shot 4 shows the person named, receiving the neighbourhood's address, as a plan choice; this alternative supersedes the 16 December "neighbour close-up on the quoted line"." |
| Prompt cleanup | Done | Both prompts are now the subject plus "Exactly one visible face; preserve the reference illustration line, palette and identity cues." None of the three governance sentences remains. |
| Candidate files | Unchanged apart from the corrections | Each subject equals its input's shot 4 subject. Negatives, conditioning (A: the crop only; B: the anchor and room plate only) and parameters are unchanged. B's framing is now "medium close-up". |
| G1 | Done | Shot 8 reads "…drawing himself up, eyebrows raised, breaking into a pleased smile…" in both inputs, both rows and both plans |
| Reuse matrix | Done | shot 5 `669dbc9d`: "Kailas seated small, centre-left" (both rows) |

## 4. Shot by shot

I compared every shot structurally with the default input, rows and approved plan:

- Shots 1, 2, 3, 5, 6, 7, 9 and 10 are equal in both plans.
- Shot 8 differs only by "lifted" → "raised".
- Shot 4 differs only in subject, framing and bible_refs/cast:
  - A: `["neighbours"]` / `["neighbours-default"]`;
  - B: `["kailas"]` / `["kailas-everyday"]`.
- The only other difference is the fidelity sentence in each input and plan, plus the removed `approved` block in the
  plans.
- Timing, beats, camera, sound, `breath_min` and the narration are unchanged.

## 5. Job-packet sentences

Both are now present in `FORECAST_AND_DISPATCH_HOLD.json`:

- `conditions`: "Colab first; failover only if no GPU was allocated and no model was loaded; no started run is
  re-dispatched on another host".
- `one_run_guard`: "… If only one image is returned, the exception is still spent and the missing alternative is not
  generated later."

Reservation is `NONE`, the forecast is `UNKNOWN_PENDING…`, and there are 0 generation dispatches.

## 6. Rerun, resize and approval claims

- Each candidate is `"images": 1` with one seed.
- Every record forbids a reroll, an extra seed, a pilot image, resubmission or a third method.
- The native size is bound as 1328×1328. The route request requires the decoded PNG to be verified at that size
  "without fit_back/upscale" and to "fail on silent resize". Nothing permits resizing a candidate.
- No file claims an approval:
  - the plans carry no `approved` block;
  - the approval request, the peer record and the self-checks all say PENDING or self-check;
  - `PEER_MECHANICAL_VALIDATION.json` now marks its own 734f6992 check as historical.
- One wording to tidy, not blocking: `EXISTING_ROUTE_OWNERSHIP_REQUEST.json` (unchanged since 734f6992) refers to "the
  same approved f01s008-4". That becomes true only once root approves one of these hashes.

## Open items (none block a plan approval)

1. **Root's own approval run.** Run the full `plan-shots … --approve --by … --reviewer …` command against the chosen
   input in the owned tree, and confirm it writes exactly the canonical hash above. The pure planner run here does not
   replace the CLI's record checks.
2. **Shot 8 in the default input.** On adoption, G1 must also be applied to the default input and rows, once only. The
   guarded patches already carry G1 and warn against applying it twice.
3. **The cited PR comment.** PR 142 comment 7852639719 (root's G1 ruling and the correction authority) was not read in
   this check: no network beyond git. Root can confirm it from its own record.
4. **Dispatch prerequisites.** These remain owed and are outside this paper check:
   - the four existing-route changes (pinned model revision, native 1328 size, crop admission, paired variants);
   - the forecast and ledger reservation;
   - the independent media review against section 4.
