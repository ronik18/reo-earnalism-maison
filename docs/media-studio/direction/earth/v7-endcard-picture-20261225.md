# Earth v7 end card: "Picture from the next film" (25 December 2026)

Asked on pull request 136 (comment 8073356414). Checked by the assembler session (the maker of the build, so this is a
record of fact, not an independent review).

| Side | Result |
|---|---|
| The six-second preview against the Earth project's source picture | **MET.** `earth-end-sequence-v11.mp4` uses `glimpse-ocean-render.mp4` (sha256 `8db3f8ef…`), a slow push of `ocean-glimpse-earth-render-v1.png` (sha256 `fe96db37…`, hash read again). A frame 2 s into the preview shows the same globe, whole and uncropped, scaled down above the title. |
| Credit | The rights row's line: pictures rendered and drawn by Earnalism from satellite data. No photograph and no image generator. |
| The preview against the Ocean film's current shot 43 | **HELD, not verified.** The pull-request note says the selected 05:24 picture has changed. The current shot is not in this repository, so it could not be compared here. |

**What the claim rests on.** `docs/media-studio/preproduction/backlog-20261222/what-if-1.md` commits the Ocean film to
open its act 4 on this exact file, and says the shot may not be dropped or replaced once the Earth film is out.

**To clear it, one of:**

1. The Ocean film keeps (or restores) that exact file in its shot, and whoever holds its timeline records the file's
   sha256 there. Earth does not change.
2. The Ocean film really uses a different picture. Then Earth's preview or its caption must change before Earth is
   published, which needs a new end sequence and build.

## Update: the Ocean side differs (25 December 2026)

A later note on pull request 136 (comment 8073573803, from the owner's account) reports that the current Ocean edit input
records sha256 `d4fad3a15ab7da1d11dcb8dd912cd889cc64832ec977b7a95a536b2db019395f`, not `fe96db37…`, and that the owner chose
to restore the exact picture in Ocean only (option 1), keep its earlier records and retest Ocean. The Ocean side is
therefore **not met** until that restoration is recorded and retested. Earth version 7 is not changed.

**The exact original.** `media-check` found it missing from the private media store; the only copy seen was in the
assembler's temporary container. It was saved there on 25 December and both files of `stills/` are now listed as present.
The repository records that go with it: `production/audiovisual/ocean-turned-fresh/stills/.media.json`,
`ocean-glimpse-earth-render-v1.json` and `.spec.json`, and the rights row `render-earth-still-ocean-glimpse` in
`production/audiovisual/earth-stops/rights/assets.json`. Whether the Ocean controller can read and rehash it from that
store was **not checked**: only its holder can.

Until then this is an open release item. The existing version 7 build and both records are kept; nothing was
reassembled, sent to a model, uploaded or published for this check.

## Closed: Ocean restored the exact picture (25 December 2026)

Mac Codex, as holder of the Ocean timeline, reported on pull request 136 (comment 8074505641):

- the picture read `fe96db37f6972bf2c0b4df8e7d2ad4c035231e00d0c420407179d97ff548fcdc`;
- the Ocean working edit input at 05:24 records the same sha256;
- its Ocean continuity retest passed: the 72 frames of 05:24 to 05:27 match the insert made from that picture, no watermark
  collision in the insert, the rest of the cut, sound and subtitles unchanged, earlier records kept.

The preview on Earth's end card therefore shows the picture the Ocean cut now uses. This rests on Codex's own readback and
retest; no independent reviewer saw the Ocean edit, and it is not an acceptance of the Ocean film. Earth is unchanged.
