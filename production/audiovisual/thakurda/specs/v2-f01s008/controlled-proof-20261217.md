# Thakurda f01s008 — controlled shot 4 proof proposal

WS-B2; base and ownership 71f4ed83. No sixth paid retry, no pick or sign-off.
This proposal is not proof that the scene or the proposed composite is accepted.

## Evidence and root-cause separation

Round 5's actual recorded candidate is
`49e06eab62ec028fe3871c6a158a2bcf289b45dc1ca2954ad9686d0ad7a400d8`.
`round5-results-20261217.json` records 1 high, 6 medium, 4 low defects. The
foreground neighbour reads about 30 with black hair rather than the intended
45-year-old grey-haired man. Wrong costume, room/window/bed structure, expression
and flat style remain; changing hair colour alone cannot accept the shot.

The frozen neighbour sheet
`97fe41471f64bb60e68c4999e46598edccf78b5af5f7d7499c1f8028e5af4ba2`
contains **three different men**. `appearance-drafts.json` explicitly identifies
the right-hand man as about 45 with grey hair and a black moustache, and warns
that the group sheet supplies no individually anchored face. The round 5 spec
still supplies the full group sheet and requests a side-view man without an
explicit right-hand-person crop. Its full-frame composition request also lets
the model redraw room geometry, clothing and lighting.

Verified specification-level causes: ambiguous individual reference selection,
multiple character/room constraints in one generative composition, and no
spatially locked room outside a character region. Hypothesis awaiting actual
pixel inspection: the model selected/blended the left, young black-haired man.
No internal model mechanism or visual examination is claimed by that hypothesis.
The previous negative wording already includes black/dark hair; more wording is
not an evidenced solution. Existing eighteen frozen sheets remain untouched.

## Zero-provider-cost proof first

1. Recover the frozen room plate, Kailas everyday anchor and neighbour group
   sheet, plus round 4/5 candidates and their reviews by hash. Verify original
   hashes against the frozen references before processing.
2. Make a **new derivative** crop of only the right-hand neighbour. Manually
   establish a precise bounding polygon on the real image; retain the source
   hash and crop coordinates. Do not invent coordinates from absent pixels or
   edit the frozen sheet to remove its other figures. Preserve facial/age/hair
   features exactly in the derivative. Record carried reference defects.
3. Test a deterministic layered composition on the approved room plate using
   this single neighbour and the existing Kailas reference. Lock all pixels
   outside explicit character/occlusion regions. Compare lighting, scale,
   eyelines, floor contact, colour, texture and edges at native size. If their
   poses cannot form a faithful shot, reject the composite rather than warp a
   face or manufacture hidden anatomy.
4. A faithful alternative is a motivated reaction insert or shot/reverse-shot
   using the correct single person, with the original narrative/dialogue and
   scene order preserved. Record the paper-edit change and seek the applicable
   independent plan review; it is not permission to omit a source beat.
5. Produce one contact/proof package with original hashes, derivative masks,
   exact outside-pixel result, native-size views and all known defects. Claude
   independently judges identity, age, hair, source action, scene continuity
   and artistic suitability before any motion or scene-wide scale-up.

At most two deterministic composition alternatives, one review revision each,
four outputs total. Estimated worst case: one CPU process, 512 MiB working RAM,
eight minutes processing and under 200 MB derivative stills. These are planning
estimates, not measured resource receipts. **Zero hosted/GPU calls, zero new
provider expenditure or reservations.** Run no encode/generation merely to
demonstrate activity. Any later paid targeted edit or motion test needs a new
bounded specification and the integration owner's applicable authorization and
canonical reservation; the owner's one round-5 retry is exhausted.

## Acceptance before scaling

- Correct right-hand neighbour, about 45, short ash-grey hair, curled black
  moustache and the intended expression; no identity/age high defect.
- Kailas and room remain faithful to frozen references and source; no new
  costume, anatomy, spatial, lighting, style or source-fidelity defect.
- Zero changed pixels outside the authorized regions, every source/mask/output
  hash bound, no frozen asset mutation or sidecar selected as a candidate.
- Actual scene needs natural acting/motion, expressive aligned narration, music,
  caption and full temporal/listening review under the frozen contract. A clean
  still, deterministic camera move, document or unit test does not prove this.
- Nine shots with no high candidate still have defects; they are not clean.
  Reconcile all ten shots and clear the scene before full-film scaling.

Current blocker: private pixels not available to Codex. No proof image has been
made or reviewed, no new paid run started, and the scene remains HELD. The shared
29-row traceability matrix remains owned by Claude; this package does not edit it.

## Recovered-byte proof, 17 December 2026

Personally viewed frozen neighbour 97fe4147..., original room a48d434b... and actual round5 shot4 49e06eab.... The round5 foreground man uses the young left neighbour’s dark hair and face, rather than the ash-grey-haired, black-moustached right neighbour requested in the spec. The multi-person reference is an ambiguous conditioning input; this is a supported root-cause hypothesis, not a measured model-internal cause.

`prepare_identity_reference.py` isolates the intended right head at native coordinates [865,295,1130,615]. Its 265x320 output is an exact decoded crop, personally viewed; original bytes remain unchanged. Four checks pass: idempotent crop, wrong-source refusal, source-as-output refusal and different-existing-output refusal. Hashes are in `identity-proof-receipt.json`. This is a clearer conditioning reference, NOT a completed or accepted shot; no flip, warp, generation or pose fabrication. The pilot remains HOLD pending a faithful controlled composition and reciprocal full-scene acceptance. No sixth paid retry is authorised here.

Current CHECK_VERSION 3 rerun: 16/17 original reports, 90 exact candidate hashes, 50 masked patch rows with exact outside preservation. The in-job release report remains blocked by missing evidence. The original `review/revalidation-20261217.json` is preserved as historical evidence but nine v2 before-hash/version entries were wrong. Use `review/revalidation-provenance-correction-20261218.json` (SHA256 6cfe25caa43d3270762dcf9602695ce0532850db4ce7b7eb70ed2a669008f2d4) for the corrected before/after provenance against `b3a61bc4e1c17ab08f89ff411fa97adac39b5a6a`; the append-only decisions correction binds all16reruns to code `973f765f071bb667b17ae35cd371f6356ef36229`. Principal ruling at `9b89ed9e`, `docs/media-studio/supervision/CODEX_FINDINGS.md` (literary hand-back, 2026-12-18T04:37Z), accepts LR-03 as closed: true-before hashes and append-only supersession conditions are met, and this correction is the provenance version of record. No import report was rewritten by this correction; no media acceptance follows. The 18 frozen references were not modified or re-approved. Real patch observations remain VALIDATION PENDING: all matched historical labels are defective and no accepted-patch set is established. In particular a4752dce... has obvious facial patch distortion on native crop inspection yet no automatic flags; changed-patch human review remains mandatory.
