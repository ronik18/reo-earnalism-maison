# The Selfish Giant: result of the reference-sheets job, 22 December 2026

Status: **RAN, COLLECTED, GATED AND PACKED FOR INDEPENDENT REVIEW. NOTHING IS PICKED, REVIEWED OR FROZEN.**

Job id: `sheets-selfish-giant-lift-20261222` (title `the-selfish-giant`, title root
`production/audiovisual/selfish-giant-ref`). The build and the reservation are in
`docs/media-studio/direction/selfish-giant/sheets-job-20261222.md`; this file is what happened after dispatch.

This file holds counts, machine results and hashes. It holds no opinion of the pictures and no ranking: the
maker's notes are sealed with the review packet (section 5) and are opened only after the independent reviewer
has answered. A sheet is frozen only by that review (owner amendment section AA).

## 1. The run

| | |
|---|---|
| Backend | RunPod, through the runpod-jobs workflow only (owner amendment section AE: "Use RunPod in cap") |
| Workflow result | success; request status `done`; result merged as commit `2bee6562` |
| Run date | 22 December 2026: pod contacted 07:17:09Z, finished 07:57:18Z |
| Card | NVIDIA A100 80GB PCIe, 80 GiB |
| Sessions | 1; run manifest status `COMPLETE` |
| Pod time | 2,365.05 s |
| Notebook time | 2,125.3 s of a 3,877 s budget |
| Per picture | 89.1 to 90.7 s (50 steps; about 1.81 s a step at the slowest) |
| Model load | about 236 s before the first step (first picture done at about 326 s) |
| Pictures | 21 PNG, each 1328×1328 RGB, 8 bits; 7 briefs × 3 candidates |

The slowest picture of this run (90.7 s) is slower than the 83.4 s that the `sheets` row of
`production/audiovisual/rates.json` carries as the slowest measured. The row is not changed here; the integration
owner decides whether the next forecast should use this run's figure.

## 2. Collection and verification

- `modal-fetch` collected 25 files of the done request (21 pictures, the input zip, the run manifest, the progress
  and session logs). Each was checked against the request's sha256 and byte count: 25 of 25 equal.
- The run manifest (sha256 `24375436390afdfb1845bdfb2865a889f46fb22fa7f1db2c91f2e7675bb37871`) names
  `input_zip_sha256` `7d62e7898aef5132393ca91d4aa0548545867c1c2ce0030d4d2beb90060228d8`, equal to the build. Its
  21 output hashes equal the 21 files: 21 of 21.
- `import` recorded the 21 verified candidates in the title's `record.json`.
- The PNG files carry no text chunk (only `IHDR`, `IDAT`, `IEND`): no prompt, seed or tool name travels inside a
  picture.

## 3. Model, for the licence row

| | |
|---|---|
| Model | `Qwen/Qwen-Image`, `QwenImagePipeline`, bf16, 50 steps, true CFG scale 4.0 |
| Resolved revision | `75e0b4be04f60ec59a75f475837eced720f823b6` |
| Resolved on | 22 December 2026 (the run above) |
| Licence the run read from the model card | `apache-2.0` |
| Equal to the pinned licence snapshot? | Yes: the same revision as the snapshot in section 5.1 of `sheet-evaluation-kit-20261222.md` (LICENSE sha256 `832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e`, model card sha256 `c70f9851b364e5d6209305d6f07e065086126132ecc24805c652de45d3d92ca8`) |
| Packages | diffusers 0.37.0, torch 2.9.1+cu128, transformers 5.24.1, accelerate 1.16.0, huggingface_hub 1.33.0, safetensors 0.8.0 |

This is the evidence for a licence row. It is not a rights clearance: that row is filled, and judged, in the
release gate.

## 4. Money

| | |
|---|---|
| Forecast worst case, reserved before dispatch | US$7.46 |
| Recorded at import | US$1.39 (the workflow's estimate from the measured pod seconds, US$1.3868, rounded up to the cent) |
| Reconciled with the console bill? | No. The row is provisional until the owner's bill reading; `modal-settle` was not run |
| Shared ledger, RunPod part, after import | counted US$8.86 of the US$15 limit for the month; nothing reserved, nothing open |
| Attempts used | 1 of 2. No retry was made and none is authorised by this file |

The figures above are the ledger's and the job's own. No account balance is written here.

## 5. Machine gates

These are detectors' results, not a review. A `REVIEW` is not a pass and not a defect: it says the detector could
not judge and a person must look.

**Stills gate** (`gate-candidates`, pinned MediaPipe hand and face models, sha256 beginning `fbc2a300` and
`64184e22`): 21 of 21 judged by both checks: **6 pass, 15 REVIEW**. The result is the same for all three
candidates of every brief.

| Brief | Candidates | Stills gate | Why |
|---|---|---|---|
| `anchor-boy-plain` | 3 | pass | |
| `plate-corner-winter-day` | 3 | pass | |
| `anchor-giant-primeopen` | 3 | REVIEW | no hand was found to judge (and on one, no face) |
| `anchor-gianthand-palm` | 3 | REVIEW | no hand or no face found to judge |
| `anchor-gianthand-back` | 3 | REVIEW | no hand or no face found to judge |
| `anchor-gianthand-shotview` | 3 | REVIEW | no hand or no face found to judge |
| `anchor-scale-palmseat` | 3 | REVIEW | no face found, or the hands found lie outside the figure of any face |

The landmark models are trained on photographs. On these drawings they found no hand in 11 pictures, which is a
limit of the detector on this style and says nothing about how the hands are drawn. Fingers are counted by the
reviewer.

**Check line** (`check-candidates`, record `production/audiovisual/selfish-giant-ref/review/check-sheets-selfish-giant-lift-20261222.json`):
**0 of 21 clean**, as expected before any review: every candidate is `unreviewed`.

| Check | pass | review | unreviewed |
|---|---|---|---|
| lettering (OCR) | 21 (0 letters read on each) | 0 | 0 |
| black bands at the edges | 21 | 0 | 0 |
| blood-like red area | 7 | 14 (a red area of 0.4 per cent of the frame or more; the tool asks "red clothing or blood?") | 0 |
| extra figure | 0 | 21 (0 faces found for a cast of 0; a flag, never a pass) | 0 |
| identity | 3 (the plates: no character) | 0 | 18 (the six character subjects are not in this title's world bible, so there is nothing to compare with) |
| hands, attached or detached | 6 | 0 | 15 |
| faces | 8 | 0 | 13 |
| independent still review | 0 | 0 | 21 |

The check was run twice. The first run could not run the face detector because its pinned weights were not in
the checkout; they were fetched with `fetch-models` (sha256 verified by the tool, free, git-ignored) and the
check was run again in the environment that has the detectors. The record in the repository is the complete
second run.

The first-pass measurements of the evaluation kit (`tools/eval_sheets.py` with `tools/sheet-expectations-v3.json`,
sha256 `ae0a02d1dffcf22acf84f9d842299e2f5897feb8e874e014ec1a3bfa3e52f3eb`) were taken on all 21 pictures. They
are measurements for the maker and are sealed with the packet; they are not given here.

## 6. Packed for the independent FV-1 review

Packed with `tools/pack_fv1.py` from the 21 imported pictures and the job's own `inputs.zip` (so the reviewer
reads the exact words each picture was made from).

| | |
|---|---|
| Packet | `SGS-LIFT-20261222`, schema `sg.fv1-sheet-packet/1`, 21 pictures of 7 briefs |
| Reviewer set | 24 files: 21 pictures under neutral names (a letter for the brief, a number for the picture; letters and order shuffled), `manifest.json`, `INSTRUCTIONS.md`, `answers-template.json` |
| Reviewer manifest sha256 | `ccd59199ce821367450b2c7e3950f3156cd8d1e412851d1904fbb26555b42fc6` |
| Instructions sha256 | `97c138466c4f29272fa38041eff255ef81efb3f786daae273888955d9676a30c` |
| Answer form sha256 | `39d5c319660a09cd4fdb0f40ee0d5a8d41a39fef20a489b8da72dc5538ce0833` |
| Reviewer set as one zip (stored, no compression) | sha256 `5843400367d7e7d8e433dc2c5011045417dc0df1cd905121d55cec4e8837421b`, 28,644,537 bytes |
| Sealed mapping, commitment | sha256 `912b47c537a4a18d3db3b058ac8736f1cee0b2dd1bf52e039ae7bb2b67160d51` |
| Sealed notes, commitment | sha256 `d11f61502db9fd92d74f7295c45ba307eb672a4ea2e2aa13211e6ad13b6fee42` |

Checked after packing: each of the 21 reviewer pictures is byte for byte the imported picture (sha256 equal to
the reviewer manifest and to the sealed mapping); the reviewer's three text files name no candidate number, no
generation seed, no job name and no machine result; the zip holds the reviewer set only.

The sealed part stays with the maker: the mapping from neutral names to files, the kit's measurements and the
maker's own notes on each picture, written before packing. The two commitments above are in the reviewer
manifest, so what was sealed cannot be changed after the verdict.

The packet is private media. It is not in this repository. It reaches the reviewer by the private hand-over, and
it counts as received only on the reviewer's own sha256 of the zip.

## 7. Who may review, and what happens next

1. The reviewer is independent of the maker: not the integration owner, not an agent of the integration owner.
   Under section AA this is Codex's FV-1 review. The reviewer answers `answers-template.json` before seeing
   anything sealed, and attests to that in the form.
2. The answers come back; `pack_fv1.py --unseal` checks them against the manifest and the two commitments and
   writes the results in the form `still-review record --results` reads, with every finding classed OPEN.
3. The integration owner records the review with the skill's commands. A sheet with no open high defect may be
   frozen; a brief with no such candidate is not frozen and goes back to direction. A held or rejected proof does
   not go on to production.
4. If a brief has to be made again, it is a new job with its own forecast, reservation and authority. The same
   words with new seeds are not a second approach: a brief that failed is changed before it is run again.

## 8. Files this step changed in the repository

Written by the skill's tools, not by hand:

- `production/audiovisual/selfish-giant-ref/record.json` (import)
- `production/audiovisual/selfish-giant-ref/decisions.jsonl` (one `compute` row for the outcome)
- `production/audiovisual/selfish-giant-ref/sheets/sheets-selfish-giant-lift-20261222/*.gate.json` (21 files)
- `production/audiovisual/selfish-giant-ref/review/check-sheets-selfish-giant-lift-20261222.json`
- `production/audiovisual/allowance-ledger.json` and `docs/media-studio/spend/provider-ledger.jsonl` (the job's
  reservation settled at the estimate)

Written by hand: this file only.

Ownership: the title's record, decisions and `review/` paths belong to workstream WS-B1 in
`docs/media-studio/WORKSTREAMS.json`. They were written here only through the tool, as the build was, by the
integration owner's ruling for this job. The pictures themselves are git-ignored private media.
