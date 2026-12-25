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

Until then this is an open release item. The existing version 7 build and both records are kept; nothing was
reassembled, sent to a model, uploaded or published for this check.
