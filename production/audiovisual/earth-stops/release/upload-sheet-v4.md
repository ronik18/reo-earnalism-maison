# Earth, version 7: upload sheet v4 (25 December 2026)

**Do not upload yet.** Earth is held (owner, section CX). Use this sheet only when `v7-readiness.md` shows nothing BLOCKED.
Paths are under `production/audiovisual/earth-stops/`.

| Item | Value |
|---|---|
| Master file | `PENDING_MASTER_FILE` |
| Master sha256 | `PENDING_MASTER_SHA256` |
| Video ID | none (no upload made) |
| Title | `What Would Happen If Earth Stopped Rotating?` |
| Description | `release/description-youtube-v11.md`, the text between PASTE-BEGIN and PASTE-END only |
| Description file sha256 | `ea2d2ef8f792f248ea47aaecdf74b04d2e395a1d21e8ef70e99c1f423623b654` |
| Chapter times | in the description; check: PENDING_CHAPTER_CHECK |
| Thumbnail | `release/media/v7/thumb-1-if-earth-stopped.jpg`, 1280 x 720 |
| Thumbnail sha256 | `PENDING_THUMBNAIL_SHA256` |
| Captions | `release/earth-stops.en.srt`, English (the same cues as `release/earth-stops.en.vtt`) |
| Captions sha256 | srt `4e5ff8d8f02dbd4645fbf739c02132fab72d38f37fe728ad38c5a3edd54c5cea`; vtt `70421ae41cb7f25eb160a21e5164e86a218aac982ee5663be5e64a38a7f61ea1` |
| Tags | what would happen if Earth stopped rotating, what if Earth stopped spinning, Earth rotation, thought experiment, Earth science, physics, magnetic field, tides, Moon, satellites, Coriolis effect, space |

## Settings

- Channel: theearnalism, `UCw-UnAXdRzqij8_B2TlgQjQ`.
- Visibility: **Private** first. One upload, one video ID.
- Audience: **No, it is not made for kids.**
- Altered or synthetic content ("AI use"): **Yes**.
- Category: Science & Technology. Video language: English. Allow embedding: yes.

## Pending, after the build (about two minutes; from the repository root)

```
python3 -B production/audiovisual/earth-stops/release/repin_final.py sha
python3 -B production/audiovisual/earth-stops/release/repin_final.py chapters
python3 -B production/audiovisual/earth-stops/release/repin_final.py thumbnail
python3 -B production/audiovisual/earth-stops/release/check_package_v10.py
```

`repin_final.py all` runs all four. `thumbnail` needs Pillow and ffmpeg. Then look at the thumbnails.

## After the Private upload

Wait for YouTube's Checks and read them before anything goes Public; replace or remove whatever is claimed (section CV).
