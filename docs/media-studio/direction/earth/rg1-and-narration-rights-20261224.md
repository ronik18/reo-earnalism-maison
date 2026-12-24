# Earth flagship: R-G1 and narration rights check (24 December 2026)

Independent record check by a model that made none of the film or these records. No paid call, no account or billing read.
Not acceptance, legal advice or a rights clearance. Paths are under `production/audiovisual/earth-stops/` unless shown.

## A. R-G1 (contract v10): **NOT SHOWN. The row does not pass.**

| Clause | Finding | Evidence |
|---|---|---|
| v1 registered by sha256 before any correction (`prove-version`) | **NOT SHOWN. The registration is missing.** No `prove/versions.json` exists, here or in git history. Do not create a backdated one. | `prove/` |
| Contemporaneous record of the first complete render (not a registration) | Exists. Private master v7, sha256 `b74621fb40b54131daccbf24505f3edecfc90fe7b8e7e78a05602fa2eb8eb064`, committed 2026-12-22T17:31:56Z (48b095ec), before the v8 inputs (20:26Z) and build (21:15Z). Earlier rehearsals were incomplete. | `decisions.jsonl` (`private_master_built`), `master-v7/records/check-master-v7.json`, `master-v7/media/.media.json` |
| Every defect recorded with a timestamp | **NOT SHOWN in full.** Full-master reviews mostly give times; some rows name only shots or records, and clip reviews go by shot. There is no `prove/defects.jsonl`. | `docs/media-studio/direction/earth/fv1-full-master-review-*.md`, `full-master-review-0db88f85ca8a-20261224.md` |
| Every correction revalidated | **Not met today.** The V15 review lists findings OPEN and UNTESTED; the V16 fixes are unaccepted. | same V15 review; `docs/media-studio/direction/earth/v16-fix-handoff-20261224.md` |

**Budgets: recorded.** Frozen contracts v1 to v10 carry the same block: `iterations_max` 3, `colab_cu_max` 60,
`modal_usd_max` 0, `hosted_credits_max` 11,700, `wall_hours_max` 96 (`prove/contract-v10.json`).
**Spend against them is not recorded in the prove files.** Open point for the integration owner: nine complete private
masters exist (v7 to v15). If each counts as a film version, that is eight iterations against a maximum of three.

## B. Narration in master V15

Chain: narration master v7 `e8040f40…1bb7` (`voice/narration-master-v7.json`) → mix 5 stem `f24d9e8c…6dbf` → mix 6
`a44fa7e4…75d3` → master V15 `0db88f85…29a5`. Master v7, mix 6 and V15 were re-hashed; the stem hash is as recorded.
Twelve passages, made from **14 generations**. `p08-t07` = `p08-t05` + `p08-s44-t01`; `p12-t04` = `p12-t02` + `p12-s71-t02`.

All 14: model `eleven_v4`, the same voice, as recorded in `rights/generation/voice-<take>.json`. For each,
the file's sha256 equals its `rights/assets.json` row, and the row's generation-record and terms-excerpt hashes match.

| Take | File sha256 (first 16) | Generated (UTC, from the file) | Time in title records | Addendum copy saved (21 Dec) | Row |
|---|---|---|---|---|---|
| p01-t01 | 708a3cbf687e63d6 | 17 Dec 07:57:11 | yes | later than take | HOLD |
| p02-t01 | d3b5da6c2e8458d7 | 17 Dec 07:57:23 | yes | later than take | HOLD |
| p03-t02 | 8cd7977e4ca8862e | 17 Dec 16:16:24 | log date only | later than take | HOLD |
| p04-t02 | 268e21f45c06f7a2 | 17 Dec 15:56:04 | log date only | later than take | HOLD |
| p05-t01 | 1970b2f3476ddcfc | 17 Dec 07:57:25 | yes | later than take | HOLD |
| p06-t03 | 1dd8e8b2f7799c73 | 17 Dec 15:56:11 | log date only | later than take | HOLD |
| p07-t03 | 445d15407b1f4f3a | 18 Dec 03:23:45 | log date only | later than take | HOLD |
| p08-t05 | cc997e1ee5ab87ef | 17 Dec 19:19:31 | log date only | later than take | HOLD |
| p08-s44-t01 | 95eb4a446057ef29 | 22 Dec 05:22:55 | date only | predates take | HOLD |
| p09-t02 | 17ed27f9b9b0ea20 | 17 Dec 15:56:05 | log date only | later than take | HOLD |
| p10-t01 | be076d7265b8530c | 17 Dec 07:53:21 | yes | later than take | HOLD |
| p11-t01 | f2d0b7d4a600320d | 17 Dec 07:53:19 | yes | later than take | HOLD |
| p12-t02 | c4d8a9f597f2a385 | 17 Dec 15:56:19 | log date only | later than take | HOLD |
| p12-s71-t02 | e9195867f680fc04 | 22 Dec 08:58:33 | date only | predates take | HOLD |

**New evidence on dates.** Each of the 14 mp3s carries an Eleven Labs C2PA manifest with a DigiCert time-stamp token,
marked AI-generated, and a generation id. The id equals the title record for 13; `p03-t02` has none recorded (the file
carries one). Times and ids were read from the bytes; **the signatures were not verified**. The manifests
showed no voice id or model, and no plan.

### Saved terms (`rights/pages/`, excerpts only; fetched 24 December)

| Page | Page's own date | What the excerpt supports | Coverage of the takes |
|---|---|---|---|
| Terms of Service, non-EEA | 9 October 2026 | Paid users may use the services commercially, free users only non-commercially; as between the parties the user keeps rights in Output; voice restrictions shown in the service also apply | Dated before all 14. Which regional version applies to the account is not shown |
| Prohibited Use Policy | 9 October 2026 | No commercial use on a free plan; AI disclosure where law requires or silence would mislead | Dated before all 14 |
| Voice Library Addendum | 21 December 2026 | Output made before a voice's notice period ends stays available for use | Covers the two 22 December takes. For the other 12, the 18 December capture (`01858838…`, catalogue only) is not on this host and no reading of it is recorded |

The excerpts state **no notice period** and nothing about removal by the provider. A live read of the public addendum on
24 December (same page date; **not saved evidence**, bytes not matched to the saved copy) adds: the voice owner picks the
period and can lengthen but not shorten it; users who added the voice keep it until the period ends; the provider may
remove any library voice at any time, with or without notice. It grants no commercial right by itself.

**Reported, not shown:** the owner's side reports that paid-plan coverage of the generation dates, and the voice's identity
and notice period, were verified privately in the billing portal. No saved evidence here shows either, so no row changes.

### Still missing

Every one of the 14 rows (all `commercial_use: unverified`, no regions):

1. Paid-plan coverage at that take's time: a saved, redacted, hash-bound entitlement record with an independent PASS.
   The earliest in-repo account read (`rights/voice-entitlement-check-20261218.json`, 18 Dec 04:43Z) postdates the
   17 December takes and `p07-t03`.
2. This voice's own conditions as shown inside the service (notice period, restrictions), saved and hash-bound.
3. For the 12 takes of 17 and 18 December, a reading of the addendum in force then.
4. An independent rights review after the 24 December terms reading. The only reviews (`rights/reviews-20261223/`) are
   HOLD and predate it.
5. Territory and commercial-use decision for the six regions. No model version string is recorded.
6. Full terms pages: in the private store only; not opened or re-hashed by this check.

Joined and summary rows, also HOLD:

- `p08-t07`, `p12-t04`, `voice-narration-master-v7`: inherit all of the above.
- `voice-narration-master-v7` is stale: it says "not in any mix", but mix 6 and V15 use it. Its creation check is HOLD.
- `model-elevenlabs-v4` pins `takes-v5.json`, so it omits the two 22 December generations; it should bind `takes-v7.json`.
- The stored generation records could now take the file-borne times above, after the signatures are verified.

## C. Corroboration reported by the owner's side (24 December; not verified here, not clearance evidence)

Reported from the logged-in paid workspace: it is listed as owner of the generation flow recorded in `takes-v7.json`;
the narration voice is visible there; the twelve passage openings and the two final pickup lines (S46, S73) match that
flow; the 14 source records match the selected take manifests (output hashes, sessions, nodes); 13 generation ids match
the title records. `p03-t02`'s generation id is absent from both title files; its hash and 81.44 s duration are in
`decisions.jsonl` (2026-12-17T16:18:21Z). Five original records have exact generation timestamps. Provider event ids
and the original audio bytes were not recovered independently. No row changes on this report.

## D. R-G1: the failure and the recovery path

**Failure.** No `prove-version` registration exists for the first complete render, not every defect carries a time,
and later corrections are not all revalidated. Nine complete private masters also sit against `iterations_max` 3.
The registration cannot be made good afterwards: a row written now would postdate the corrections.

**What can still be done honestly, without changing the contract:** register the next master under today's date; write
`prove/defects.jsonl` from the dated full-master reviews, each row saying when it was entered; revalidate every
correction in the whole-film retest. R-G1's "registered before any correction" clause still does not pass.

**What would let it pass:** a new contract version, on the owner's own words, that restates the baseline (the next
registered master, with the v7 history recorded as it happened) and states how the earlier private masters count
against `iterations_max`. Without that, the frozen contract's verdict cannot be ACCEPTED.
