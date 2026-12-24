# Earth, revision 2: upload sheet v2 (draft, 24 December 2026)

**Do not upload from this sheet yet.** The revision 2 master is not built. No row here is accepted or reviewed. The order
of stages is `upload-checklist-20261224-v2.md`. Paths are under `production/audiovisual/earth-stops/`.

| Item | Value |
|---|---|
| Master file | **PENDING** (revision 2 not built) |
| Master sha256 | **PENDING** |
| Video ID | **PENDING** (no upload made) |
| Title | `What Would Happen If Earth Stopped Rotating?` |
| Description | `release/description-youtube-v8.md`, the text between PASTE-BEGIN and PASTE-END only |
| Description file sha256 | `4f296f8f799462ef079d62d06e02b425577413d2723e6609977bfa0efc2c43e1` |
| Thumbnail | `release/media/thumb-1-if-earth-stopped.jpg`, 1280 x 720, derived from master V14 |
| Thumbnail sha256 | `8df50d05a6f490d21539da82f521e78b941f434da39d033028121172dfbf4729` |
| Captions | `captions/earth-stops-v7.6.en.srt`, English. Not `release/earth-stops.en.srt`, which is the older v7.5 |
| Captions sha256 | `4e5ff8d8f02dbd4645fbf739c02132fab72d38f37fe728ad38c5a3edd54c5cea` |

## Settings

- Channel: theearnalism, `UCw-UnAXdRzqij8_B2TlgQjQ`.
- Visibility: **Private** first. One upload, one video ID.
- Audience: **not** made for kids.
- Altered or synthetic content ("AI use"): **Yes**.
- Allow embedding: yes.
- Video language: English.

## Open before this sheet can be used

- Build the master; fill its sha256 here; check the chapter times and the captions against it.
- `release/check_package_v8.py` reports one problem: the new night-lights credit line is in no rights row, so its agency
  initials are refused. The line has to be recorded as a description credit of the night-lights rights row by whoever
  holds `rights/`; the checker was not loosened.
- Compare the thumbnail with the built master.
- Rights, release gate and publication rows stay as the checklist and the latest review record them.
