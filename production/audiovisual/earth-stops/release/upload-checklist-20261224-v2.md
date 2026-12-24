# Earth upload checklist v2: private first, one video ID

**Do not upload yet.** No release master is registered and stage 1 is not met. Authority:
`docs/media-studio/OWNER_AMENDMENTS_20261223.md` section CH (the film only). Paths are under
`production/audiovisual/earth-stops/`.

A platform check exists only after an upload, so the order has three stages. The private upload for that check is
allowed by section BR item 6 (Private only, never Unlisted, Public or Scheduled) and section BT.

## Stage 1: everything that can be checked before an upload (all must pass)

1. Release build of the master, preserved by sha256 and registered as the v11 baseline.
2. Independent FV-1 result of 95 or more for that sha256: one designated scorecard, sound heard and picture watched,
   all six dimensions, no required gap, exact sum at least 95 before rounding, each dimension at least 8.
3. Every contract v11 row and gate that does not need a video ID, the X-C5 and X-C7 review evidence included. No paid
   call. X-C7's platform check and returned identity are completed in stage 2.
4. Rights rows, script clearance and narration takes off HOLD, platform rows excepted.
5. The pack re-pinned to the master and checked by someone other than its maker (the V14 files in `release/metadata/`
   are stale): final sha256 of video, audio, captions, thumbnail, title and description, and the exact private metadata.
6. A written decision that names the file and these hashes and says: fit for a **Private platform check only**.
   The release gate stays HOLD for public release.

## Stage 2: private platform check (ChatGPT only, YouTube Studio on the owner's computer)

1. Confirm the channel: theearnalism, `UCw-UnAXdRzqij8_B2TlgQjQ`.
2. Reconcile first: the channel's uploads, drafts and scheduled items, the release journal and any other release
   writer. If an Earth upload exists or is in doubt, stop and report it.
3. Check the local file's sha256, then upload it once with visibility **Private**: title
   `What Would Happen If Earth Stopped Rotating?`, description, thumbnail, English captions, not made for kids, altered
   or synthetic content **Yes**, allow embedding, language English.
4. Record the single returned video ID and channel, then each platform check as read. Bind each row that needs it to
   that real evidence. Any claim, restriction or unknown result holds. Nothing is filled in before it has been read.

## Stage 3: public, on the same video ID

The wording list grows when the verdict changes and again with every later gate record, so the order matters.

1. Finish all substantive evidence for this package and video ID: the private checks, the reviewed public payload,
   every remaining row, and `rights/publication-contract.json` bound to the exact files and ID.
2. Write the verdict for that package (PUBLISH or DO NOT PUBLISH: what was checked, by what, what nobody judged).
3. Only if every condition of section CH holds, record the gates that need the owner's words (`human` and `c7`), quoting
   CH exactly and naming who actually records them. They are not filled earlier.
4. Recompute the release gate to get the final wording list. An independent reader who did not produce the package reads
   that list, opens every listed file that is not text and records `rights/wording-read.json`. Write nothing else to the
   gate's ledgers afterwards.
5. Recompute once more: package unchanged, wording read current, gate PASS. Otherwise stop.
6. Re-read the channel, the video and the settings, then change that one video to **Public**. Never upload a second copy.
7. Record who did it (ChatGPT, under CH), when, the video ID and the file's sha256. Do not record that the owner
   watched or pressed. No held result is relabelled, no read is backdated.

The Learn-page player, Shorts and Instagram are not covered by CH.
