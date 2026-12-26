# Earth upload checklist, 24 December 2026

**Superseded by `upload-checklist-20261224-v2.md`.** This one is bound to V14 and uploads Unlisted. Do not follow it.

**Do not release yet.** The release gate is HOLD on all eleven gates
(`docs/media-studio/direction/earth/release-gate-20261224.md`), V14 is a private draft and not a release master, and
there is no owner release decision. Every step under "Upload" waits for "Before release". Nothing here was uploaded.

`[OWNER]` = only the owner can do it. `[TEAM]` = an agent or reviewer can. Paths are under `production/audiovisual/earth-stops/`.

## Files (bound to V14, sha256 `822418adf58a9efdc8df70fc33122f0d28818f522186111444ef6f5568c6d33e`)

| Film and website | sha256 |
|---|---|
| `master-v14/media/private-master-v14.mp4` (private store) | `822418adf58a9efdc8df70fc33122f0d28818f522186111444ef6f5568c6d33e` |
| `release/earth-stops.en.srt` | `cfa0a9c5c0aa37d73b8e46bad3f777e92b7058d4f0bbbc2a4b5eaec525eb47a6` |
| `release/description-youtube-v6.md` | `077de9184bca0cbe93d665888635e497e31b9c989b9bd78251e3ca46b84e46b3` |
| `release/metadata/youtube-film.json` | `fa3db294072095af3d6d2de159204fe9ead6e9b22da3a0eb4a34eb2b752bb735` |
| `release/media/thumb-1-if-earth-stopped.jpg` | `8df50d05a6f490d21539da82f521e78b941f434da39d033028121172dfbf4729` |
| `release/media/thumb-2-no-spin-left.jpg` | `d7079c9bacd6ea327133d3eb8f5a902798a0dffefaf7732e4b18516ca01c580d` |
| `release/media/thumb-3-three-ways.jpg` | `3e2ad3d917cebb6133eecf9c3f67ad82b9de0ce077133bf01a8ad4785d164ef4` |
| `release/web/poster.jpg` | `924ce56410f7f7a906aca96d6b1611e98351b8a5b8528ebafdc2e447ee37aace` |
| `release/web/metadata.json` | `693b62010123e96a0c8f7a544e5957d43b384b1828c5c386e3a204de1c7de02a` |

| Shorts and Instagram | sha256 |
|---|---|
| `release/media/earth-short-1.mp4` | `c016c9ac78d860a4e76f92c8cd170a2fe97eb2f155f7e37694812568cd99195f` |
| `release/media/cover-short-1.jpg` | `b46a94dd858abfb5d90e624df2e9208d8454ffa788022af1612b579ce1cfb2d7` |
| `release/metadata/youtube-short-1.json` | `70455a4a3737f52c4567b9705d6db216d0b698c53e11814135ea2d5fa1a21798` |
| `release/metadata/instagram-reel-1.json` | `40afb3c783ace10c4eadbb615853f1300d051b1ec244c46f2b404ed0c95279b1` |
| `release/media/earth-short-2.mp4` | `12e9eac6dfbc6ab864be61c323a28d460be4d2bb3fcbcf7020a4bf216547087e` |
| `release/media/cover-short-2.jpg` | `fe7d0309d77e0717d547e252b304e4323af6196f12d4a9b0ec04877d8a26b633` |
| `release/metadata/youtube-short-2.json` | `eeaed5f2d2f107e1f11f2a81151599b69127b12c1e3393f13feda0438abe46db` |
| `release/metadata/instagram-reel-2.json` | `816e7207b2aae04caa86dcc791d2c11ff83ab82fdd861c9242a2756fa8c3c4cb` |

The Shorts were cut from V13. Their source frames and the sound are the same in V14 (`release/short-equivalence-v14.json`).

## Before release

1. [TEAM] Independent clip acceptance, movement included, for the 24 shots without one. Build the release master without
   unreviewed clips, pinning `release/description-youtube-v6.md` (V14 pins v5).
2. [TEAM] Whole-film review with real-time viewing and listening, not by the maker; native-English caption read.
3. [TEAM] Re-pin this pack to that master (`make_thumbnails.py`, `make_pack.py`; re-cut a Short only if its shots change)
   and have it reviewed by someone other than its maker.
4. [OWNER] The remaining owner's actions in the release-gate record (ElevenLabs terms, invoice and voice conditions; API-key
   statement; logo ownership; approve the v7.7 text; lawyer; private-upload Checks). The YouTube label is already
   decided: ON (`docs/media-studio/OWNER_AMENDMENTS_20261223.md` section BQ).
5. [OWNER] Release decision and publication authorisation for these exact files.

## Upload: YouTube film, then the Learn page

1. [OWNER] YouTube Studio, Create, Upload videos: the accepted master.
2. [OWNER] Title `What Would Happen If Earth Stopped Rotating?`; paste the block between PASTE-BEGIN and PASTE-END of
   `release/description-youtube-v6.md`; thumbnail `thumb-1-if-earth-stopped.jpg`.
3. [OWNER] Audience: **No, it's not made for kids**. Altered or synthetic content: **Yes** (your decision of 24 December). **Allow embedding: on.**
   Language: English.
4. [OWNER] Subtitles: upload `release/earth-stops.en.srt` (with timing), English.
5. [OWNER] Visibility: **Unlisted**. Not Public, not Scheduled. Read the Checks tab; stop on any claim.
6. [OWNER] Send the video link. [TEAM] Put its id and `web/poster.jpg` into the Learn-page player (separate website
   task; `release/web/metadata.json` has the text). The site keeps no copy of the film.
7. [OWNER and TEAM] Check on the Learn page, on a phone and a computer: plays, captions turn on, poster, disclosure line.
   An embedded unlisted film on a live page is already public to its visitors, so this comes after "Before release".
8. [OWNER] Visibility: **Public**.

## Upload: YouTube Shorts (two to four days after the film)

1. [OWNER] Upload `earth-short-1.mp4`, later `earth-short-2.mp4`; title and description from each
   `metadata/youtube-short-N.json`; cover if Studio offers it.
2. [OWNER] Not made for kids; altered or synthetic content Yes (label on); Related video: the film. Then Public.

## Upload: Instagram Reels

1. [OWNER] New reel with the same two MP4 files; cover `cover-short-N.jpg`; caption from `metadata/instagram-reel-N.json`.
2. [OWNER] Turn the AI label on; check the preview does not hide the burned-in captions; share.

## Website notes for the website task

- The site's content security policy allows no YouTube frame today (`operations/middleware.py`, `frame-src`); the player
  task must add `https://www.youtube-nocookie.com`.
- `contracts/public-site.json` still says `website_public: false`, so the YouTube text carries no website link. Changing
  that is the owner's.
