# The Selfish Giant: reference-sheets job on RunPod, 22 December 2026

Status: **BUILT AND RESERVED, NOT DISPATCHED.** The job is requested on the RunPod backend and its worst case is
reserved in both ledgers. RunPod has not been contacted and no pod exists. The dispatch is the commit and push of
the files listed in section 7, and it is the integration owner's step.

Job id: `sheets-selfish-giant-lift-20261222` (title `the-selfish-giant`, title root
`production/audiovisual/selfish-giant-ref`, pipeline reference-v1).

## 1. Authority

- Owner answer of 22 December 2026, section AE of `docs/media-studio/OWNER_AMENDMENTS_20261222.md`: "Use RunPod
  in cap". This title's reference sheets run on RunPod without the six Colab attempts first, inside the existing
  US$15 managed-GPU part, through the runpod-jobs workflow only, with the worst case reserved in the one ledger
  before dispatch and no purchase or raised ceiling.
- The integration owner's rulings on the two blocks reported earlier the same day: the briefs become v3 (section
  2); the `sheets` row of `production/audiovisual/rates.json` takes the slowest measured picture time in place of
  the 14 December forecast (section 3); one job of 21 pictures; the reservation may be up to US$7.50 and the
  expected cost must stay at or under US$2.50.
- The freeze of any sheet still follows section AA (an independent FV-1 review with no open high defect).

## 2. Input: v3 of the briefs

`docs/media-studio/direction/selfish-giant/sheets-in-v3.json`, sha256
`493e9f95b8b35444b8071725a70e8d80d75c20e6b85dc59b73fff2a3eb81bfbd`, 7 briefs, 3 candidates each, 21 pictures,
all 1328×1328. It is the reviewed v2 (`sheets-in-v2.json`, sha256
`bacc7203d5775b39f8ba2588ca5617ede8b2969e08847efa077b4fec3c99c0c7`) with exactly three changes. Every other field
of every other brief, the seeds included, is byte for byte the same.

| # | Brief | What changed from v2 | Why |
|---|---|---|---|
| a | `anchor-scale-palmseat`, negative | 1,199 characters and 106 terms become 779 characters and 70 terms. Only repeats were removed: each term's first occurrence is kept in its place and its later occurrences are dropped. No distinct term is lost, so every prohibition on hands, finger count, the boy's clothing and pose, extra figures, text and borders is still there. | The builder refuses a negative of more than 900 characters. |
| b | `plate-corner-winter-day`, prompt | "trunk whose crown runs out of the top of the picture" becomes "trunk whose upper branches run out of the top of the picture" (1,218 to 1,226 characters). Nothing else. | The builder's hazard list refuses "crown" (it draws a royal crown). |
| c | `anchor-linnet-default` | Taken out of this job. | Held for a second job by the integration owner's ruling; it is not dropped from the title. |

The 36 repeated terms removed in (a), in the order they stood in v2: six fingers; frame; border; vignette border;
background scenery; window; furniture; room; interior wall; floorboards; doorway; crop marks; guide lines; text;
letters; writing; words; numbers; signboard; notice board; watermark; logo; caption; extra fingers; six fingers;
fused fingers; missing fingers; mitten hands; deformed hands; extra limbs; extra people; photograph;
photorealistic; 3d render; blurry; low quality. Each of them still appears once in v3. No generic style negative
had to be dropped to get under the limit.

The seven briefs and their seeds: `anchor-giant-primeopen` 97101, `anchor-gianthand-palm` 97201,
`anchor-gianthand-back` 97202, `anchor-boy-plain` 97301, `anchor-scale-palmseat` 97403,
`anchor-gianthand-shotview` 97204, `plate-corner-winter-day` 97501.

v3 has not been read by an independent reviewer as a file; its three differences from the reviewed v2 are the
ones the integration owner ruled.

## 3. The `sheets` row of `rates.json`

Only this row was edited, and in it only three fields.

| Field | Before | After |
|---|---|---|
| `s_per_step` | 10.0 (500 s a picture at 50 steps; the edit row's figure, copied as a forecast on 14 December) | 1.668 (83.4 s a picture at 50 steps) |
| `source` | "FORECAST 2026-12-14: …" | "MEASURED 14-15 Dec 2026, recorded 22 Dec 2026: …" with the evidence below |
| `basis` | "unmeasured; edit rate as forecast (14 Dec 2026)" | says the per-picture time is measured and the load and export allowances are still the forecast |

Unchanged in the row: `units_per_hour` 3.2, `steps` 50, `decode_s` 1500 (the load allowance) and `export_s` 120.
Unchanged everywhere else: every other row, every price ceiling, cap and safety factor, and `budget.py`.

Evidence, from `model.seconds_per_image` in each title's `record.json` (Qwen/Qwen-Image, bf16, 50 steps):

- Slowest picture on record: 83.4 s, twice, both 1328×1328 on an NVIDIA A100-SXM4-80GB in Colab and both the
  first picture of their job: `anchor-narrator-default--c1` of `sheets-thakurda-redo-20261215-l1of4` and
  `anchor-mini-default--c1` of `sheets-kabuliwala-20261215-l1of5`.
- All 228 pictures of the 21 sheets jobs on that card took 69.7 to 83.4 s (14 and 15 December: eight Thakurda
  legs, three Selfish Giant legs, five Kabuliwala legs, five Bharat chapter 1 legs).
- The 96 GB RTX PRO 6000 Blackwell was faster on 15 and 16 December: 159 pictures in 17 jobs, 44.3 to 51.3 s.

What is not measured: no sheets job has run on RunPod. The card there (A100 80GB PCIe in the nine edit jobs of 16
and 17 December) is not the Colab card, and a fresh pod's download and load of this model is unmeasured, which is
why the 1,500 s allowance stays.

Pins checked before the edit: the file's sha256 is quoted nowhere in the repository; Thakurda's section S run
definition reads only the `edit` row; film estimates read the stills and clip rows; older notebooks carry their
own baked figures. No frozen plan, pinned ledger or authority hash of another title includes this row.

## 4. Tests

Run from `skills/earnalism-audiovisual/software` after the edit, 22 test files (budget, title literals, sheets
job, Colab jobs, film estimate, quotes, Modal guards, kinds and ledger, pilot fixture and report, reference gates,
score arc, shot plan, skill files, RunPod route and envelope, chunks, title overrides, reference sheets, sheet
lint): **872 passed, 3 failed.** `tests/test_release_origin.py`, which also reads the rates file, was run on its
own: 141 passed.

- `tests/test_sheets_job.py::SheetsBuildTests::test_rates_json_has_a_sheets_forecast` and
  `::test_forecast_basis_is_carried_and_shown` fail **because of this edit**: both pin the production row as the
  14 December forecast (the exact `basis` text, `s_per_step` equal to the edit row's, a `source` that starts with
  FORECAST). They are code, so they were not changed here. Until they are updated in the canonical file and its
  mirror under `.agents/`, the skill-tests job of the checks workflow fails on the push that carries the new row.
  A two-test update was drafted and run outside the repository against the edited row (15 of 15 tests in that
  file pass with it; it applies cleanly): the first test asserts a MEASURED source, `s_per_step` 1.668 and the
  three unchanged allowances; the second keeps proving that a forecast row is shown as a forecast, using the 14
  December row as its fixture.
- `tests/test_skill_files.py::SkillFileTests::test_mirror_identical` fails on `eav/publication_contract.py`,
  another workstream's uncommitted change that was in the checkout before this work. It is not caused by this job.

## 5. Build, gates and what the job pins

1. `refpipe-sheets-spec` from v3 wrote `jobs/sheets-selfish-giant-lift-20261222.spec.json` (sha256
   `9cedb095490e766628c7a1056dc32dac2e0583dc1c19e7b9de5d12bca05afbc8`): 7 sheets and plates, 3 candidates each.
2. `sheet-lint`: 7 subjects, 1 finding, 0 hard. The finding is advice on `anchor-giant-primeopen` ("beard" in the
   prompt predicts an off-canon face); the brief was approved with that wording, and a missed beard on an
   otherwise accepted sheet is corrected by a masked edit, not by another seed.
3. `job sheets` built the job: `sheets.ipynb` sha256
   `cf24eb7d345f2ff8fdc08ce83d58fe1144903a6ec91a9887d398bc7b70661dac`, `inputs.zip` sha256
   `7d62e7898aef5132393ca91d4aa0548545867c1c2ce0030d4d2beb90060228d8` (44,781 bytes; held in the private store,
   not in git), time budget 3,877 s, forecast 4.85 Colab units reserved and then released by the request because
   the job moves to RunPod (`--colab-units 0`).
4. Pins, as the builder sets them and unchanged here: Qwen/Qwen-Image (`QwenImagePipeline`, diffusers 0.37.0),
   licence apache-2.0 on an allowlist of apache-2.0 only, bf16, 50 steps, guidance 4.0, 3 candidates a brief (the
   default, not raised), at least 70 GiB of GPU memory, 1328×1328. The model revision is resolved and recorded at
   run time.

## 6. Money

| Figure | Value | How |
|---|---|---|
| Worst case | US$7.4557, reserved as **US$7.46** | The tool's formula: (watchdog 4,777 s + start 1,500 s + slack 600 s + sweep lag 1,200 s) ÷ 3,600 × (US$3.00, the dearest ceiling of the three GPU classes A100-80GB, H100-80GB and H200, + 150 GB of disk) × 1.10. Every safety factor kept. |
| Cap check | US$7.47 counted before + US$7.46 = **US$14.93 of US$15.00** | `provider-spend status` before and after; the tool's own check accepted it. |
| Integration owner's limit on the reservation | US$7.50 | US$7.46 is inside it. |
| Expected cost | about **US$1.30 to US$1.70**; at most about US$2.00 on a slow start | 21 × 83.4 s = 1,751 s of generation, plus 400 to 600 s of pod start, download and load (the three shortest RunPod edit jobs of 16 and 17 December finished in 438, 520 and 669 s in all, their pictures included, on a model of similar size), so about 2,150 to 2,350 s at about US$2.11 an hour, the rate those jobs' estimates work out to. If the RunPod card is 30 per cent slower than the Colab card: about 2,900 s, US$1.70. Inside the US$2.50 limit. |
| If it ran to the hard stop on an A100 | about US$2.80 to US$3.00 | 4,777 s. Not the expectation; it would mean the job stalled. |

- Provider ledger key: `sheets-selfish-giant-lift-20261222#1`, attempt 1 of the 2 the policy allows for a
  request id. The 80 US cents of headroom left under the part cannot carry a second attempt until this one is
  settled at its estimate.
- The tool printed "expected not known": `rates.json` has no measured RunPod rate for this kind, so the expected
  figure above is this record's arithmetic, not the tool's.
- RunPod balance: not read here (this session holds no RunPod key, by design); covers the reservation: not known.
  The workflow's preflight reads it before any pod and refuses the request unless it covers 1.25 times the worst
  case of every open RunPod request, which is US$9.32 for this job alone. No balance figure is written anywhere.
- No purchase, recharge, plan change or raised ceiling was needed or made.

Risk worth knowing: the notebook's time budget is 3,877 s for download, load and 21 pictures. At the measured
speed the job needs about 2,300 s. A card much slower than the Colab one, or a load far over the allowance, ends
the job at the budget with a partial result; finishing it would take a second request, which the remaining
headroom cannot carry before this attempt is settled.

## 7. Dispatch (the integration owner's step) and the files it commits

Commit these and push to the work branch; the push of the request file starts the "RunPod GPU jobs" workflow.
There is no manual trigger and nothing else to run.

1. `production/audiovisual/modal-requests/sheets-selfish-giant-lift-20261222.json` (the request, status
   `requested`)
2. `production/audiovisual/allowance-ledger.json` (the title ledger)
3. `docs/media-studio/spend/provider-ledger.jsonl` (one new `reserve` row and nothing else against the last
   commit)
4. `docs/media-studio/spend/provider-ledger.jsonl.anchor` (unchanged by an append; listed because the ledger and
   its anchor travel together)
5. `production/audiovisual/selfish-giant-ref/jobs/sheets-selfish-giant-lift-20261222.spec.json`
6. `production/audiovisual/selfish-giant-ref/jobs/sheets-selfish-giant-lift-20261222/` (`sheets.ipynb`,
   `build-manifest.json`, `brief-lint.json`, `.media.json`; `inputs.zip` is ignored by git and is in the private
   store, verified by read-back when the request was made)
7. `production/audiovisual/selfish-giant-ref/record.json`
8. `production/audiovisual/selfish-giant-ref/decisions.jsonl` (one `compute` row for this job)
9. `production/audiovisual/rates.json` (the `sheets` row)
10. `docs/media-studio/direction/selfish-giant/sheets-in-v3.json`
11. `docs/media-studio/direction/selfish-giant/sheets-job-20261222.md` (this record)

With them, or before them: the two-test update of section 4 in `tests/test_sheets_job.py` and its mirror, or the
checks workflow fails on this push. That failure does not stop the RunPod workflow, which is a separate workflow.

Checked on all of the above (the new files whole, the changed files by their added lines): no machine path, no
balance figure, no private store name and no account id. The request's `inputs.key` is a content hash path.

## 8. After the run

1. The workflow pushes the request file back with its end status, the pod's seconds and the card. On the runner
   the tool records a **provisional amount automatically**: the estimate from the measured pod seconds (priced at
   the higher of the pod's own cost and the catalogue price) goes on the title ledger. The provider ledger row
   still counts the full US$7.46 at that point.
2. Fetch: `eav modal-fetch sheets-selfish-giant-lift-20261222 --root <title root>`. It downloads the job folder
   from the private store and checks every file's sha256 against the request. If the request was refused before
   any pod existed, this step frees the open provider row.
3. Import: `eav import sheets-selfish-giant-lift-20261222 --root <title root> --from <the fetched folder>`. It
   records the 21 pictures and settles the provider row at the title ledger's estimate rounded up to the cent,
   marked not reconciled. A run that did not end ok keeps its worst case.
4. Settle: `eav modal-settle sheets-selfish-giant-lift-20261222 --root <title root> --usd <billed> --run
   sheets-selfish-giant-lift-20261222#1`. It needs one thing the tool cannot read: the amount RunPod's console
   billed for this job, which is the owner's to read. Until then the row stays unreconciled and is counted at its
   estimate, like the nine edit rows of 16 and 17 December.
5. Then the reference pipeline's own steps on the pictures: `gate-candidates`, `check-candidates`, the sheet
   review, and the freeze by section AA. A picture made is not a sheet accepted.
6. The first measured RunPod run of this kind should replace the row's remaining forecast (the load allowance)
   and give `runpod_measured` a per-picture figure, so the next request prints an expected cost.

## 9. Not verified

- The RunPod balance (not readable here; the workflow reads it).
- The speed of this model on RunPod's cards and the time a fresh pod takes to download and load it.
- That an A100 will be available; the request allows the two dearer classes, which the reservation already
  prices.
- The linnet brief is not in this job.
- Nothing was dispatched, so nothing about the run itself is known.
