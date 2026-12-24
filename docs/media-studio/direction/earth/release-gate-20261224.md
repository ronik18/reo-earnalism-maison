# Earth V14: release gate and rights evidence, 24 December 2026

Master `822418adf58a9efdc8df70fc33122f0d28818f522186111444ef6f5568c6d33e` (private draft V14). By a model agent that made
no part of the film. **Not legal advice, not a clearance, not a release decision. Verdict: HOLD. Do not publish.**

`eav.releasegate.decide(..., write=False)` was used, so nothing was written under `release/`. All eleven gates are HOLD,
all six regions are HELD, and no gate is FAIL. Asset rows with no open item: 9 of 77 (the nine font rows), up from 0.

## Gates

| gate | why it holds | what clears it | who |
|---|---|---|---|
| prove.verdict | V14 is not a registered film version; the sidecar says NOT A RELEASE MASTER (24 shots with no independent clip acceptance); no `rights/publication-contract.json` | clip verdicts, a release master, the whole-film review and the contract's human rows, then the publication contract binding master, captions, thumbnail, title, description and accounts | film reviewer; production; listener; release preparer |
| script.facts | v7.7 not read whole by a non-author; the added S73 clause and R-A5 sections owed | one independent read with sources, and a registered record (zero spend) | independent reader |
| script.originality | popular treatments (Esri article, explainers, video transcripts) not compared; v7.6 and v7.7 changes not read | the comparison and a registered record | independent reader |
| script.ownership | API-key or console use not recorded; copyright in machine-drafted text unsettled | owner's statement; lawyer's advice | owner, lawyer |
| assets.rights | NASA rows: the guidelines speak of United States copyright only; non-endorsement not reviewed; NASA source and derived-map bytes are not under the title; logo, logo-animation and AI-image rows unreviewed | see "Rows" below | lawyer, independent reviewer, production, owner |
| voice.licence | terms read (paid users may use output commercially; free users may not); plan at generation on 17, 18 and 22 December not evidenced; the Magellan voice owner's conditions are shown only inside the service; no independent review | owner sends the invoice and the voice's conditions; then independent review | owner, reviewer |
| music.licence | model-output commercial use not reviewed; no platform copyright check; no hearing | private upload check; listener; independent review | owner, listener, reviewer |
| sound.licence | no named reviews or creation verification; no platform copyright check; the end-button sounds cite no generating script or owner's words | reviews and verification; the same private upload; production adds the script and words to the end-button row | reviewer, owner, production |
| narration.verification | the record is bound to script v7.5; no hearing recorded | rebuild `voice/narration-verification.json` for v7.7 and narration master v7 (two recognisers, local); a listener or authorised audio model hears it | voice lane, listener |
| regions.eligibility | NOAA agency-name clause; text ownership; synthetic-content rules per region; editorial approval of the whole v7.7 text not recorded | lawyer; owner approves the v7.7 text | lawyer, owner |
| disclosure.attribution | label decided ON (owner, section BQ); four items open: hedged draft wording in `note`, `synthetic_or_altered_picture` and `drafted_by`, and no publication contract | reword and review against the final master | release preparer, reviewer |

## Rows

* Cleared (asset_rights, model review, records in `rights/reviews-20261224/`): six Inter rows, Marcellus, Cormorant
  Garamond, DM Sans. Font bytes equal the published package or installed file; OFL 1.1 text read.
* NASA maps, ISS photograph, 2012 composite, night lights: bytes re-downloaded and equal. Held for a lawyer (use outside
  the United States and worldwide platforms; the rows list the six regions although the ISS note says United States only),
  a non-endorsement review, and source bytes kept under the title. Night lights also use a Wikimedia reduction, outside the
  owner's NASA-source rule: production can re-render shots 26, 27 and 29 from the NASA-host file, or the owner accepts it.
* Narration takes (and `model-elevenlabs-v4`): held for the owner's provider evidence above.
* Music (18 stems, the set matches mix 5) and ACE-Step: model card re-fetched, equal (Apache 2.0). Held as above.
* AI still (next-film image): Apache 2.0 text of FLUX.1 schnell saved from the maker's GitHub; Cloudflare's documentation
  says the customer owns outputs (excerpt only). Held: agreements not read, no named reviews, territory.
* Logo lockup and logo videos: bytes equal the repository files; who made them is not on file. Held for the owner.
* Render, diagram, plate and derived-map rows: derivation receipts or bytes missing and no review. Production.

## Checked, no action

Shot 24 and shot 34 captions, shot 39 source line (as amendment 4 gives it) and the closing card were read on decoded
frames. The next-film image is labelled "AI-generated". The emblem covers no text in the frames viewed. Real-time picture
and sound are UNTESTED. `release/check_package_v5.py` passes; `release/tests` has one failure, on the superseded v1
description. `disclosure.json`: the shot 39 wording was corrected.

## Read after the owner allowed the hosts (24 December, about 05:18 UTC)

* ElevenLabs non-EEA Terms (9 October 2026), Voice Library Addendum (21 December 2026, later than the 17 and 18 December
  takes) and Prohibited Use Policy (9 October 2026), and YouTube's GenAI disclosure help page. Excerpts and hashes are in
  `rights/pages/`; full copies are in the private media store (`rights/pages/.media.json`).
* Not loaded: the `help.elevenlabs.io` publishing article (HTTP 403, a browser challenge from the site; not retried).
* YouTube lists AI-generated music among the examples needing disclosure. Its setting is named "AI use" (under
  Attributes). The owner decided it is on; it is applied at upload and nothing has been uploaded.

## For the release preparer (not edited here)

* Use `release/synthetic-disclosure-v8.md`; v7 is wrong for V14 (it says no generative picture model is used).
* The description's credits do not name the music model (it says "AI-generated music").

## Owner's actions

1. Send the ElevenLabs invoice covering 17 to 22 December and a screenshot of the Magellan voice's conditions.
2. Say whether any script session used an API key or the console rather than the personal plan.
3. Say who made the logo and its animation, and that Earnalism owns them.
4. Approve the v7.7 narration text.
5. When a release master exists: upload it as Private in YouTube Studio, set "AI use" to Yes and send the Checks result.
6. Engage a lawyer for: NASA material outside the United States, NOAA's name in credits, script ownership, AI music and
   image rights, and the six regions plus worldwide social posting.

Zero spend: public downloads and local CPU only. Evidence: `production/audiovisual/earth-stops/rights/release-check-20261224.json`.
Any change to the master or a cited file makes this stale.
