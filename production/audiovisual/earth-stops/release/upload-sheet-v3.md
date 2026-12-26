# Earth, revision 5: upload sheet v3 (prepared, 25 December 2026)

**Do not upload from this sheet until the publish verdict on the exact file says PUBLISH and the release gate passes.**
Nothing here is reviewed. `release/repin_final.py` fills the capitalised placeholders. Paths are under
`production/audiovisual/earth-stops/`.

| Item | Value |
|---|---|
| Master file | `master-v20/media/private-master-v20.mp4` |
| Master sha256 | `199c8c2a65e08283872dcf7e4be2c1a9704a85ade8ca7ce71ec410c876642551` |
| Video ID | none (no upload made) |
| Title | `What Would Happen If Earth Stopped Rotating?` |
| Description | `release/description-youtube-v9.md`, the text between PASTE-BEGIN and PASTE-END only |
| Description file sha256 | `9f92e52e73a48afa8b3616c2a16754dd67f51ae988ac3bbe96ea481063294147` |
| Thumbnail | `release/media/thumb-1-if-earth-stopped.jpg`, 1280 x 720 |
| Thumbnail sha256 | `841bc1132ae1276af860a1dc05aa5bf9806c94126be0a0b1e5002caf2a2c200e` |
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
- `release/check_package_v9.py` must pass.
- Look at the re-made thumbnails against the master.
- Release gate, rights rows and the independent review of the exact file.
