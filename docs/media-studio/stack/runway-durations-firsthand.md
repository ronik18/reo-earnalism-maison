# Runway API: durations and output sizes per model, read first-hand

- Read: 16 December 2026, 15:14 UTC, by the principal, with curl on the allowed host `docs.dev.runwayml.com`. No API call
  was made and no key was used: these are public documentation pages.
- Pages: `https://docs.dev.runwayml.com/api/` (HTTP 200, 3,565,724 bytes, sha256 `d004837f…7be35817`) and
  `https://docs.dev.runwayml.com/guides/models/` (HTTP 200, 304,301 bytes, sha256 `aec4a49f…be9fc6c`).
- Method: the API reference page carries the request schema of every endpoint. Each model's entry was decoded from the
  page and its `duration`, `ratio`, `resolution` and `audio` fields printed. The values below are the schema's own. Nothing
  here was tested by generating a clip, so "documented" is what the page says, not what an account will accept.
- Prices are not on this page. They stay in `runway-prices-firsthand.md`.

## Video models in the benchmark plan (`/v1/text_to_video` and `/v1/image_to_video`)

| Model | Duration, seconds | Output size options that matter here | Audio field | Consequence for the plan |
|---|---|---|---|---|
| `gen4.5` | integer 2 to 10 (required) | `1280:720`, `720:1280`; image-to-video also `1104:832`, `960:960`, `832:1104`, `1584:672` | none | 3 s and 6 s are offered; 720p class |
| `gen4_turbo` | integer 2 to 10 | `1280:720`, `720:1280`, `1104:832`, `832:1104`, `960:960`, `1584:672`; image-to-video only | none | 3 s and 6 s are offered; needs a start image |
| `kling_4` | integer 3 to 30 | `1280:720` … up to 4K; `auto_720p`, `auto_1080p`, `auto_4k` | none | 3 s and 6 s are offered |
| `wan3` | integer 2 to 30 | `1280:720`, 480p and 1080p sizes; `auto_720p` for keyframe requests | `audio` boolean, no default stated | 3 s and 6 s are offered. Whether audio changes the price is not stated on the price page |
| `happywan` | integer 2 to 45 | `1280:720`, 480p and 1080p sizes; `auto_720p` | `audio` boolean, no default stated | 3 s and 6 s are offered; same open point on audio |
| `hailuo3` | integer 5 to 15 | `resolution` `768p` or `2k`; `ratio` `16:9` and others | reference audio only | **3 s is not offered.** The shortest clip is 5 s |
| `veo3.1_fast` | 4, 6 or 8 only | `1280:720`, `720:1280`, `1920:1080`, `1080:1920` | `audio` boolean, **default true**, "Audio inclusion affects pricing" | **5 s is not offered.** The no-audio rate applies only when `audio` is sent as false |
| `gemini_omni_flash_1.2` | integer 3 to 15, or `auto` | `640:360` to `3840:2160`, including `1280:720` | none | 3 s and 6 s are offered; `auto` must not be used (the length would be the model's choice) |

The only whole-second length that all eight document is 6 s or 8 s: `hailuo3` starts at 5 and `veo3.1_fast` has no 5.

## Models left out of the plan, for the record

| Model | Duration, seconds | Note |
|---|---|---|
| `seedance2_5` | integer 4 to 30, or `auto` | 3 s is not offered, so its screening clip would be 4 s |
| `veo3.1` | 4, 6 or 8 only | as `veo3.1_fast` |
| `kling_4_5` | integer 3 to 45, or `auto` | image-to-video sizes are `auto_480p` and `auto_1080p` only: no 720p tier, as the price page also shows |

## Video editing

`aleph2` (`/v1/video_to_video`): the request requires `videoUri` and `model` and has **no duration field**; `ratio` is
marked deprecated. The billed length therefore follows the input clip. The input clip's length limits were not read,
so the plan keeps this offer as "not documented".

## Not read

- Image models' size and quality tiers (`gpt_image_2_6_flare` and the others).
- Rate limits, concurrency and the tier page were not re-read here.
- The account's own billing page. A documented offer can still be refused for an account or tier.
