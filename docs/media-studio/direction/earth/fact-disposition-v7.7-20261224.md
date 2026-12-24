# Earth script v7.7: factual disposition (pass 14) for R-CLASSES, R-A3, R-A5, R-A7, 24 December 2026

By an AI model (Claude Sonnet 5.6) that wrote neither the script nor `sources.md`. Pages read about 12:58 to 13:00 UTC. It changes no
record, script or contract, and is not editorial approval, originality, ownership, legal clearance or film acceptance.

## Bindings (computed here)

- Script `script-v7.7.md`: sha256 `c43fea7908e2a3b6bae604a26c39f3cc52ee5496a2373f628900686dd4fd07e0`, as stated. `check-script-v7.7.py`: exit 0;
  77 sentences, 53 factual (S 16, D 23, P 12, M 2), 3 unknown. Ledger `sources.md`: `563d9331a6eaf3af35c82a0afadc5175d5afcfd089bf236c3e14e0d5b990830a`.
- The four rows are identical in contract v5 and v10.
- Narration: `narration-master-v7.wav`, sha256 `e8040f400b4327772896d8f1ab071928ec1512b29533f3e234e814ce4cb51bb7`, the one master v15
  (`0db88f85ca8a94ad6f29eb340d1ebefaa59be675e851e2ca72015c7151d629a5`) names. All 12 takes match the record's hashes and decode to the
  samples in the wav (edge fades excluded). The 12 texts of `passages-v8.json` are the script's 77 sentences in order.
- What is heard (records, not re-run; I listened to nothing): two recognisers, 12 of 12 passages CLEAN; Scribe transcripts of p08, p11
  and p12 carry S46, S64, S73 and S74. The mix 6 README records no word check, so this binds the narration master, not the mix.

## Read by me

| Source | sha256 (first 16) | What it gives |
|---|---|---|
| NASA magnetosphere page (science.nasa.gov) | `541bf66f42f05fda` | "Nearly all of Earth's geomagnetic field originates in the fluid outer core"; moving metal "generates electrical currents" |
| NASA ICON "dent" page (nasa.gov) | `878722f27cbb51d7` | currents "produce the magnetic field"; "the bulk of the field comes from the core" |
| USNO `deltat.data`; `finals2000A.data` | `7396fcfdad33856b`; `1b8bb5d91334cde7` | S73 figures below; the Delta T product is defined as TT - UT1 on `products/deltaT` |
| NASA June 30 leap-second article | `afa67690bac32839` | "slowing down on average, the length of each individual day varies in an unpredictable way" |
| USNO `what-is-eop`; `ser7.dat` | `c3fa58565e4039f6`; `e81e20035e7cd9a4` | "essentially unpredictable"; prediction error 0.0014 s at 10 days to 0.0040 s at 40 |
| NASA Earth fact sheet | `1b06e3ec31249d06` | mass, radii, 0.3308, 23.9345 h |
| arXiv 2207.00438 (table) | `078694b989fa6858` | Elatina, 0.620 Ga: 22.27 ± 0.23 h and 20.56 ± 0.02 h |
| arXiv 2506.08414 | `98108db94ce7f00e` | "around 648 exajoules of energy per year", citing IEA 2025 |

Not read: ESA Swarm, the KPMG copy of the Energy Institute report and A&A (refused by the network settings); NOAA NCEI (refused); USGS
and energyinst.org (HTTP 403); Wikipedia energy page (429). None was worked around. The ESA page and the report's printed pages 13 and 14
in pull request 136 comment 8033307019 are a submission: ESA is not relied on; 592.22 EJ rests on the ledger's F-28.3 receipt.

## Arithmetic run again

- S73, annual mean excess over 86,400 s, ms (Delta T differences; the daily file agrees to 0.002): 2015 +1.25616; 2020 −0.00492;
  2021 −0.17781; 2022 −0.24822; 2023 −0.07863; 2024 −0.10246; 2025 −0.07616. 2016 to 2019 were longer; 2026 (350 days) +0.514.
- S64: E = 2.137e29 J (mean radius 2.132e29); ÷ 592.22 EJ a year = 361 (360) million years; the six fuel lines sum to 592.22.
  At 648 EJ it is 330 million; at the 606 EJ (2019) of row F-28.2, 353 million.

## Disposition

| Row | Verdict | Basis |
|---|---|---|
| R-CLASSES | **PASS** | Checker rerun; class-by-class review taken from `independent-reads-v7.7-20261222.md` |
| R-A3 | **PASS** | Every case below has its class support or a recorded exception; the other sentences are taken from the 22 December read |
| R-A5 | **PASS** | Script unchanged since the 22 December read, whose table I take: all 13 sentences state a limit, paraphrase a source or frame; S15, S33, S52 heard by both recognisers |
| R-A7 | **PASS** | 22 December read of all 77 sentences: no unsupported claim, no high finding (taken from the record, kept in the title's flagship folder); S46, S73, S74, S64 and S20 spot-checked here, none unsupported |

R-A3 case by case:

- **S46** ("most"): PASS. Mechanism: NASA (reopened) and, from the record, lecture notes and Wikipedia. "Most" rests on NASA alone ("nearly
  all"); I read that as the row's NASA reference statement, not a measured constant. A stricter reading needs a second institution or an
  exception. Keep the sentence's dynamo wording; the field figure is today's Earth, not a stopped one.
- **S73**, both clauses: PASS **by exception** (F-42, F-44; principal, 22 December, pass 13 and decisions log 12:46:56Z), not by two
  independent sources. Annual averages, not forecasts; no text may say days are shorter now. Description v7 has no such line.
- **S74**: PASS on two institutions (NASA and USNO, both reopened). "Exactly" is needed: part of the variation is periodic and modelled.
- **S64**: PASS **by exception** only (decisions log 22 December 16:04:52Z). No second source; I did not see the report. The 648 EJ figure
  is a passing second-hand remark without year or basis, so it neither confirms nor overturns, but it shows the figure depends on the
  accounting basis. Suggested to the principal, not made: description say "on the Energy Institute's basis".
- **S20**: PASS **by exception** (same entry, one lineage); "by one estimate" and "about" must stay.

Open low items, none blocking these rows: S69 says "would send" where S23 says "would tend to" (the owner's to change); S41, S50 and
S51 rest on one institution on the 22 December reader's reading; IERS C04 is still unread at its own host.

## Proposed `factual_verification` entry (not applied)

Factual verification of the script text is supported, on the exceptions and readings above. Proposed for `rights/script-clearance.json`:

```json
"factual_verification": {
  "status": "PASS",
  "by": "model-factcheck-claude-sonnet-5-6",
  "at": "2026-12-24T13:05:00Z",
  "evidence": [
    "@repo/docs/media-studio/flagship/earth-stops/script-v7.7.md",
    "@repo/docs/media-studio/flagship/earth-stops/sources.md",
    "@repo/docs/media-studio/flagship/earth-stops/independent-reads-v7.7-20261222.md",
    "@repo/docs/media-studio/flagship/earth-stops/s64-s74-register-review-20261223.md",
    "@repo/docs/media-studio/direction/earth/fact-disposition-v7.7-20261224.md"
  ],
  "open": []
}
```

**Applying it will not clear the gate.** `eav/releasegate.py` also wants a registered, hash-bound `eav.release-review/1` record (item
`factual_verification`, script hash, same reviewer id) and refuses cited prose carrying limit wording. No such record exists or was made
here; that is the integration owner's step, without trimming the limits to get through. `decisions_v4` and the file's `note` need the same
update. Originality, ownership, legal release and editorial approval stay HOLD, untouched.
