# Earth, revision 5: upload sheet v3 (prepared, 25 December 2026)

**Do not upload from this sheet until the publish verdict on the exact file says PUBLISH and the release gate passes.**
Nothing here is reviewed. `release/repin_final.py` fills the capitalised placeholders. Paths are under
`production/audiovisual/earth-stops/`.

| Item | Value |
|---|---|
| Master file | `FINAL_MASTER_FILE` |
| Master sha256 | `FINAL_MASTER_SHA256` |
| Video ID | none (no upload made) |
| Title | `What Would Happen If Earth Stopped Rotating?` |
| Description | `release/description-youtube-v9.md`, the text between PASTE-BEGIN and PASTE-END only |
| Description file sha256 | `FINAL_DESCRIPTION_SHA256` |
| Thumbnail | `release/media/thumb-1-if-earth-stopped.jpg`, 1280 x 720 |
| Thumbnail sha256 | `FINAL_THUMBNAIL_SHA256` |
| Captions | `release/earth-stops.en.srt` (a copy of `captions/earth-stops-v7.6.en.srt`), English |
| Captions sha256 | `4e5ff8d8f02dbd4645fbf739c02132fab72d38f37fe728ad38c5a3edd54c5cea` |

## Settings

- Channel: theearnalism, `UCw-UnAXdRzqij8_B2TlgQjQ`.
- Visibility: **Private** first. One upload, one video ID.
- Audience: **not** made for kids.
- Altered or synthetic content ("AI use"): **Yes**.
- Allow embedding: yes.
- Video language: English.

## Open before this sheet can be used

- Build the master, run the re-pin, check chapter times and captions against the file.
- `release/check_package_v9.py` must pass (the rows of the two Commons-derived maps are still demanded as credits).
- Look at the re-made thumbnails against the master.
- Release gate, rights rows and the independent review of the exact file.
